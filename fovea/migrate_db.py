import os
import sys
import time
import tarfile
import mariadb
import subprocess
import splunklib.client as client
import splunklib.results as results

from mariadb import IntegrityError
from splunklib.binding import AuthenticationError, HTTPError
from getpass import getpass
from datetime import datetime, timedelta

import config
import schema

class MigrateDB:

    def __init__(self) -> None:
        self.db_conn = self.__get_db_connection()
        self.splunk_service = self.__get_splunk_service()
        self.db_name = schema.DB_NAME
        self.tlm_row_num = 0
        self.trk_row_num = 0
        self.tlm_timestamp = '2000-01-01T00:00:00'
        self.trk_timestamp = '2000-01-01T00:00:00'

    def __get_db_credentials(self):
        """
        Get MariaDB credentials.

        Future implementation may use something like keyring to securely store
        the credentials.
        """
        cred = {}
        try:
            with open(config.DB_CREDENTIALS_FILE, 'r') as f:
                cred['user'], cred['pass'] = f.read().splitlines()
                print(f'DB user is "{cred["user"]}".')
        except IOError:
            print(f"DB credentials not found. Provide {config.DB_CREDENTIALS_FILE}.")
            sys.exit(1)
        return cred

    def __get_db_connection(self):
        """
        Get connection to MariaDB
        """
        cred = self.__get_db_credentials()
        conn = mariadb.connect(
            user=cred['user'],
            password=cred['pass'],
            host=config.DB_HOST,
            port=config.DB_PORT,
        )
        return conn

    def __get_splunk_credentials(self):
        """
        Get Splunk application credentials.

        Future implementation may use something like keyring to securely store
        the credentials. For now, the user has to enter the password.
        """
        cred = {}
        try:
            with open(config.SPLUNK_CREDENTIALS_FILE, 'r') as f:
                cred['user'], cred['pass'] = f.read().splitlines()
                print(f'Splunk user is "{cred["user"]}".')
        except IOError:
            print("Splunk credentials not found.")
            cred['user'] = config.SPLUNK_USER
            cred['pass'] = getpass(f"Enter password for Splunk user '{config.SPLUNK_USER}':\t")
        return cred

    def __get_splunk_service(self):
        """
        Get connection to Splunk Service
        """
        cred = self.__get_splunk_credentials()
        try:
            service = client.connect(
                host=config.SPLUNK_HOST,
                port=config.SPLUNK_PORT,
                username=cred['user'],
                password=cred['pass'],
                app=config.SPLUNK_APP
            )
            return service
        except AuthenticationError:
            print(f'Splunk authentication error.')
            sys.exit(1)

    def __dump_tar(self):
        path = config.DB_PATH
        if not os.path.exists(path):
            os.makedirs(path)
        cred = self.__get_db_credentials()
        export_sql = self.db_name + '.sql'
        export_file = self.db_name + '_' + 'db' + '_' + time.strftime('%Y-%m-%dT%H%M%S') + '.tgz'
        export_file = os.path.join(path, export_file)

        if os.path.isfile(export_sql):
            os.remove(export_sql)
        with open (export_sql, 'w') as f:
            subprocess.run(['mysqldump', '-u', cred['user'], '-p'+cred['pass'], self.db_name], stdout=f)
        tar = tarfile.open(export_file, 'w:gz')
        tar.add(export_sql)
        tar.close()
        os.remove(export_sql)

    def __drop_db(self):
        cursor = self.db_conn.cursor()
        cursor.execute("DROP DATABASE IF EXISTS %s" % self.db_name)

    def __initialize_db(self):
        """
        Set up MariaDB DB and tables if not done already

        st_sc_data_table columns:
        ['msgSrc', 'scId']

        tlm_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

        trk_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']
        """
        cursor = self.db_conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS %s" % self.db_name)
        cursor.execute("USE %s" % self.db_name)
        cursor.execute(schema.DB_ST_SC_TABLE)
        cursor.execute(schema.DB_SESSION_ID_TABLE)
        cursor.execute(schema.DB_TLM_STREAM_TABLE)
        cursor.execute(schema.DB_TRK_STREAM_TABLE)

    def __do_export_search(self, search_query, start_time, end_time):
        kwargs_export = {
            'earliest_time': start_time,
            'latest_time': end_time,
            'search_mode': 'normal',
        }
        try:
            return self.splunk_service.jobs.export(search_query, **kwargs_export)
        except HTTPError as e:
            print("\rError at start_time: %s, end_time: %s" % (start_time, end_time))
            print(e)
            return None
        except (ConnectionResetError, TimeoutError):
            self.splunk_service = self.__get_splunk_service()
            return self.splunk_service.jobs.export(search_query, **kwargs_export)

    def __update_sc_list(self):
        search_query = schema.SPLUNK_SC_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % self.db_name)
        row_num = 0
        job_results = self.__do_export_search(search_query, '-45m', 'now')
        if job_results:
            for result in results.ResultsReader(job_results):
                if isinstance(result, dict) and len(result) == 2:
                    if type(result['scId']) == list:
                        scId = ','.join(result['scId'])
                    else:
                        scId = result['scId']
                    cursor.execute(schema.DB_ST_SC_INSERT, (result['msgSrc'], scId, scId))
                    row_num += 1
                    sys.stdout.write("\rProcessed %s rows" % row_num)
                    sys.stdout.flush()
            self.db_conn.commit()
        print("\r")

    def __update_stream_data(self, stream_type, start_time, end_time):
        search_query = schema.SPLUNK_TLM_STREAM_QUERY if stream_type == 'telemetry' else schema.SPLUNK_TRK_STREAM_QUERY
        insert_cmd = schema.DB_TLM_STREAM_INSERT if stream_type == 'telemetry' else schema.DB_TRK_STREAM_INSERT
        cols = schema.DB_TLM_STREAM_COLS if stream_type == 'telemetry' else schema.DB_TRK_STREAM_COLS
        data_timestamp = self.tlm_timestamp if stream_type == 'telemetry' else self.trk_timestamp
        cursor = self.db_conn.cursor(buffered=True)
        cursor.execute("USE %s" % self.db_name)
        job_results = self.__do_export_search(search_query, start_time, end_time)
        if job_results:
            for result in results.ResultsReader(job_results):
                if isinstance(result, dict) and result['msgTime'] > data_timestamp:
                    try:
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
                        if stream_type == 'telemetry':
                            self.tlm_row_num += 1
                        else:
                            self.trk_row_num += 1
                        sys.stdout.write(
                            "\rCurrently at hour starting: %s. Processed %s telemetry rows, %s tracking rows" 
                            % (start_time, self.tlm_row_num, self.trk_row_num)
                        )
                        sys.stdout.flush()
                    except IntegrityError:
                        pass
            self.db_conn.commit()
            if stream_type == 'telemetry':
                cursor.execute("SELECT MAX(msgTime) FROM tlm_stream_data_table")
                self.tlm_timestamp = cursor.fetchone()[0]
            else:
                cursor.execute("SELECT MAX(msgTime) FROM trk_stream_data_table")
                self.trk_timestamp = cursor.fetchone()[0]

    def setup_db(self):
        print(f"Exporting {self.db_name} sql dump")
        self.__dump_tar()
        print(f"Dropping current {self.db_name} db")
        self.__drop_db()
        print(f"Initializing new {self.db_name} db")
        self.__initialize_db()

    def populate_db(self, st_time=None):
        if st_time:
            start_time = st_time
        else:
            start_time = datetime.now() - timedelta(days=config.SPLUNK_MIGRATE_WINDOW)
        print("""Updating tlm_stream_data_table and trk_stream_data_table
        (accountability data for telemetry and tracking streams)""")
        while start_time < datetime.now():
            start = start_time.strftime('%Y-%m-%dT%H:%M:%S')
            end = (start_time + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S')
            self.__update_stream_data('telemetry', start, end)
            self.__update_stream_data('tracking', start, end)
            start_time += timedelta(hours=1)
        print("\r")
        print("Updating st_sc_list_table (stations and their connected spacecraft)")
        self.__update_sc_list()

if __name__ == '__main__':
    migrate = MigrateDB()
    migrate.setup_db()
    migrate.populate_db()
