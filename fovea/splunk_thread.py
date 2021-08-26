import sys
import logging
import mariadb
import splunklib.client as client
import splunklib.results as results
from time import sleep
from threading import Thread
from splunklib.binding import HTTPError

import config
import schema

# 45 min session ID inactivity window
inactive_window = '0:45:0'

class SplunkThread(Thread):
    """
    Thread to fetch station, spacecraft, and stream data from splunk
    """
    def __init__(self, flag, service):
        Thread.__init__(self)
        self.flag = flag
        self.service = service
        self.db_conn = None
        self.tlm_timestamp = None
        self.trk_timestamp = None
        self.logger = logging.getLogger('fovea.splunk_thread')

    def __get_db_conn(self):
        """
        Get MariaDB credentials.

        Future implementation may use something like keyring to securely store
        the credentials.
        """
        try:
            with open(config.DB_CREDENTIALS_FILE, 'r') as f:
                user, password = f.read().splitlines()
                print(f'DB user is "{user}".')
                db_conn = mariadb.connect(
                    user=user,
                    password=password,
                    host=config.DB_HOST,
                    port=config.DB_PORT,
                )
        except IOError:
            print(f"DB credentials not found. Provide {config.DB_CREDENTIALS_FILE}.")
            sys.exit(1)
        return db_conn

    def __get_splunk_credentials(self):
        """
        Get Splunk application credentials.

        Future implementation may use something like keyring to securely store
        the credentials. For now, the user has to enter the password.
        """
        cred = {}
        with open(config.SPLUNK_CREDENTIALS_FILE, 'r') as f:
            cred['user'], cred['pass'] = f.read().splitlines()
            print(f'Splunk user is "{cred["user"]}".')
        return cred

    def __get_splunk_service(self):
        """
        Get connection to Splunk Service
        """
        cred = self.__get_splunk_credentials()
        service = client.connect(
            host=config.SPLUNK_HOST,
            port=config.SPLUNK_PORT,
            username=cred['user'],
            password=cred['pass'],
            app=config.SPLUNK_APP
        )
        return service

    def __init_timestamps(self):
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        cursor.execute("SELECT MAX(msgTime) FROM tlm_stream_data_table")
        self.tlm_timestamp = cursor.fetchone()[0]
        cursor.execute("SELECT MAX(msgTime) FROM trk_stream_data_table")
        self.trk_timestamp = cursor.fetchone()[0]

    def __do_export_search(self, search_query, time_window):
        kwargs_export = {
            'earliest_time': time_window,
            'latest_time': 'now',
            'search_mode': 'normal'
        }
        try:
            return self.service.jobs.export(search_query, **kwargs_export)
        except HTTPError as e:
            self.logger.debug(e)
            sleep(60)
            return None
        except (ConnectionResetError, TimeoutError):
            self.service = self.__get_splunk_service()
            return self.service.jobs.export(search_query, **kwargs_export)

    def __clear_session_ids(self):
        delete_cmd = "DELETE FROM session_id_table WHERE msgTime < SUBTIME(UTC_TIMESTAMP(), %s)"
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        cursor.execute(delete_cmd, (inactive_window, ))
        self.db_conn.commit()

    def __update_sc_list(self):
        search_query = schema.SPLUNK_SC_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        job_results = self.__do_export_search(search_query, '-45m')
        if job_results:
            result_reader = results.ResultsReader(job_results)
            cursor.execute("TRUNCATE TABLE st_sc_list_table")
            for result in result_reader:
                if isinstance(result, dict) and len(result) == 2:
                    if type(result['scId']) == list:
                        scId = ','.join(result['scId'])
                    else:
                        scId = result['scId']
                    cursor.execute(schema.DB_ST_SC_INSERT, (result['msgSrc'], scId, scId))
            self.db_conn.commit()

    def __update_stream_data(self, stream_type):
        if stream_type == 'telemetry':
            search_query = schema.SPLUNK_TLM_STREAM_QUERY
            insert_cmd = schema.DB_TLM_STREAM_INSERT
            data_timestamp = self.tlm_timestamp
            cols = schema.DB_TLM_STREAM_COLS
        else:
            search_query = schema.SPLUNK_TRK_STREAM_QUERY
            insert_cmd = schema.DB_TRK_STREAM_INSERT
            data_timestamp = self.trk_timestamp
            cols = schema.DB_TRK_STREAM_COLS
        cursor = self.db_conn.cursor(buffered=True)
        cursor.execute("USE %s" % schema.DB_NAME)
        job_results = self.__do_export_search(search_query, '-5m')
        if job_results:
            for result in results.ResultsReader(job_results):
                if isinstance(result, dict) and result['msgTime'] > data_timestamp:
                    if len(result.items()) != cols:
                        result['minLatency'] = '0'
                        result['avgLatency'] = '0'
                        result['maxLatency'] = '0'
                        result['bitRate'] = '0'
                        result['recordCount'] = '0'
                    if stream_type == 'telemetry' and ('dsoc' in result['msgSrc'].lower() or 'ecc' in result['msgSrc'].lower()):
                        if 'cap' in result['msgType'].lower() and result['dataType'] == 'dsntlm' and result['dataRoute'] == 'complete':
                            cursor.execute(schema.DB_SESSION_ID_INSERT, (result['sessionId'], result['msgSrc'], result['msgTime'], result['msgTime']))
                        else:
                            cursor.execute("SELECT * FROM session_id_table WHERE sessionId = %s AND msgSrc = %s", (result['sessionId'], result['msgSrc']))
                            if cursor.rowcount > 0:
                                result['dataRoute'] = 'complete'
                    values = tuple(result.values())
                    cursor.execute(insert_cmd, values)
            self.db_conn.commit()
        if stream_type == 'telemetry':
            cursor.execute("SELECT MAX(msgTime) FROM tlm_stream_data_table")
            self.tlm_timestamp = cursor.fetchone()[0]
        else:
            cursor.execute("SELECT MAX(msgTime) FROM trk_stream_data_table")
            self.trk_timestamp = cursor.fetchone()[0]

    def run(self):
        self.db_conn = self.__get_db_conn()
        self.__init_timestamps()
        while not self.flag.wait(config.SPLUNK_INTERVAL):
            self.__update_sc_list()
            self.__update_stream_data('telemetry')
            self.__update_stream_data('tracking')
            self.__clear_session_ids()
        self.logger.debug('Shutting down splunk thread...')
        self.db_conn.close()
