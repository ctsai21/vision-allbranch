import os
import sys
import time
import tarfile
import mariadb
import splunklib.client as client
import splunklib.results as results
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
        os.system("mysqldump -u %s -p%s --databases %s > %s" % (cred['user'], cred['pass'], self.db_name, export_sql))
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
        'dataStartTime', 'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

        trk_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']
        """
        cursor = self.db_conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS %s" % self.db_name)
        cursor.execute("USE %s" % self.db_name)
        cursor.execute(schema.DB_ST_SC_TABLE)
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
        except TimeoutError:
            self.splunk_service = self.__get_splunk_service()
            return self.splunk_service.jobs.export(search_query, **kwargs_export)

    def __update_sc_list(self):
        search_query = schema.SPLUNK_SC_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % self.db_name)
        row_num = 0
        for result in results.ResultsReader(self.__do_export_search(search_query, '-45m', 'now')):
            if isinstance(result, dict) and len(result) == 2:
                if type(result['scId']) == list:
                    scId = ','.join(result['scId'])
                else:
                    scId = result['scId']
                cursor.execute(
                    "INSERT INTO st_sc_list_table VALUES (%s,%s) ON DUPLICATE KEY UPDATE scId=%s",
                    (result['msgSrc'], scId, scId)
                )
                row_num += 1
                sys.stdout.write("\rProcessed %s rows" % row_num)
                sys.stdout.flush()
        self.db_conn.commit()
        print("\r")

    def __update_tlm_stream_data(self):
        search_query = schema.SPLUNK_TLM_STREAM_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % self.db_name)
        row_num = 0
        start_time = datetime.now() - timedelta(days=config.SPLUNK_MIGRATE_WINDOW)
        while start_time < datetime.now():
            start = start_time.strftime('%Y-%m-%dT%H:%M:%S')
            end = (start_time + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S')
            job_results = self.__do_export_search(search_query, start, end)
            if job_results:
                for result in results.ResultsReader(job_results):
                    if isinstance(result, dict) and len(result) == 18:
                        values = tuple(result.values())
                        cursor.execute("INSERT INTO tlm_stream_data_table VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values)
                        row_num += 1
                        sys.stdout.write("\rCurrently at hour starting: %s. Processed %s total rows." % (start, row_num))
                        sys.stdout.flush()
                self.db_conn.commit()
            start_time += timedelta(hours=1)
        print("\r")

    def __update_trk_stream_data(self):
        search_query = schema.SPLUNK_TRK_STREAM_QUERY
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % self.db_name)
        row_num = 0
        start_time = datetime.now() - timedelta(days=config.SPLUNK_MIGRATE_WINDOW)
        while start_time < datetime.now():
            start = start_time.strftime('%Y-%m-%dT%H:%M:%S')
            end = (start_time + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S')
            job_results = self.__do_export_search(search_query, start, end)
            if job_results:
                for result in results.ResultsReader(job_results):
                    if isinstance(result, dict) and len(result) == 15:
                        values = tuple(result.values())
                        cursor.execute("INSERT INTO trk_stream_data_table VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values)
                        row_num += 1
                        sys.stdout.write("\rCurrently at hour starting: %s. Processed %s total rows." % (start, row_num))
                        sys.stdout.flush()
                self.db_conn.commit()
            start_time += timedelta(hours=1)
        print("\r")

    def setup_db(self):
        print(f"Exporting {self.db_name} sql dump")
        self.__dump_tar()
        print(f"Dropping current {self.db_name} db")
        self.__drop_db()
        print(f"Initializing new {self.db_name} db")
        self.__initialize_db()

    def populate_db(self):
        print("Updating st_sc_list_table (stations and their connected spacecraft)")
        self.__update_sc_list()
        print("Updating tlm_stream_data_table (accountability data for telemetry streams)")
        self.__update_tlm_stream_data()
        print("Updating trk_stream_data_table (accountability data for tracking streams)")
        self.__update_trk_stream_data()

if __name__ == '__main__':
    migrate = MigrateDB()
    migrate.setup_db()
    migrate.populate_db()
