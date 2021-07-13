import sys
import logging
import mariadb
import splunklib.results as results
from threading import Thread

import config
import schema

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
        search_results = self.service.jobs.export(search_query, **kwargs_export)
        return search_results

    def __update_sc_list(self):
        search_query = schema.SPLUNK_SC_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        result_reader = results.ResultsReader(self.__do_export_search(search_query, '-45m'))
        cursor.execute("TRUNCATE TABLE st_sc_list_table")
        for result in result_reader:
            if isinstance(result, dict) and len(result) == 2:
                if type(result['scId']) == list:
                    scId = ','.join(result['scId'])
                else:
                    scId = result['scId']
                cursor.execute(schema.DB_ST_SC_INSERT, (result['msgSrc'], scId, scId))
        self.db_conn.commit()

    def __update_tlm_stream_data(self):
        search_query = schema.SPLUNK_TLM_STREAM_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        for result in results.ResultsReader(self.__do_export_search(search_query, '-5m')):
            if isinstance(result, dict) and result['msgTime'] > self.tlm_timestamp:
                if result['recordCount'] == '0':
                    result["minLatency"] = '0'
                    result["avgLatency"] = '0'
                    result["maxLatency"] = '0'
                values = tuple(result.values())
                cursor.execute(schema.DB_TLM_STREAM_INSERT, values)
        self.db_conn.commit()
        cursor.execute("SELECT MAX(msgTime) FROM tlm_stream_data_table")
        self.tlm_timestamp = cursor.fetchone()[0]

    def __update_trk_stream_data(self):
        search_query = schema.SPLUNK_TRK_STREAM_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        for result in results.ResultsReader(self.__do_export_search(search_query, '-5m')):
            if isinstance(result, dict) and result['msgTime'] > self.trk_timestamp:
                if result['recordCount'] == '0':
                    result['minLatency'] = '0'
                    result['avgLatency'] = '0'
                    result['maxLatency'] = '0'
                values = tuple(result.values())
                cursor.execute(schema.DB_TRK_STREAM_INSERT, values)
        self.db_conn.commit()
        cursor.execute("SELECT MAX(msgTime) FROM trk_stream_data_table")
        self.trk_timestamp = cursor.fetchone()[0]

    def run(self):
        self.db_conn = self.__get_db_conn()
        self.__init_timestamps()
        while not self.flag.wait(config.SPLUNK_INTERVAL):
            self.__update_sc_list()
            self.__update_tlm_stream_data()
            self.__update_trk_stream_data()
        self.logger.debug('Shutting down splunk thread...')
        self.db_conn.close()
