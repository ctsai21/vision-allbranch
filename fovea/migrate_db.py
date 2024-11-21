import os
import sys
import time
import tarfile
import mariadb
import subprocess
import mysql.connector
import xml.etree.ElementTree as etree

from mariadb import IntegrityError
from getpass import getpass
from datetime import datetime, timedelta

import config
import schema

class MigrateDB:

    def __init__(self) -> None:
        self.db_conn = self.__get_db_connection()
        self.aws_db_conn = self.__get_aws_db_conn()
        self.db_name = schema.DB_NAME
        self.tlm_row_num = 0
        self.trk_row_num = 0
        self.tlm_last_id = 0
        self.trk_last_id = 0
        self.tlm_last_stream_id = 0
        self.trk_last_stream_id = 0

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

    def __get_aws_db_conn(self):
        """
        Get AWS DB credentials and connect.
        Future implementation may use something like keyring to securely store
        the credentials.
        """
        try:
            with open(config.AWS_DB_CREDENTIALS_FILE, 'r') as f:
                user, password = f.read().splitlines()
                print(f'AWS DB user is "{user}".')
                aws_db_conn = mysql.connector.connect(
                    user=user,
                    password=password,
                    host=config.AWS_DB_HOST,
                    database=config.AWS_DB_NAME,
                )
        except IOError:
            print(f"DB credentials not found. Provide {config.AWS_DB_CREDENTIALS_FILE}.")
            sys.exit(1)
        return aws_db_conn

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
        ['stream_id', 'scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'sessionId', 'notif']
        tlm_metrics_data_table columns:
        ['acct_id', 'stream_id', 'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']
        trk_stream_data_table columns:
        ['stream_id', 'scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'sessionId', 'notif']
        trk_metrics_data_table columns:
        ['acct_id', 'stream_id', 'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']
        """
        cursor = self.db_conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS %s" % self.db_name)
        cursor.execute("USE %s" % self.db_name)
        cursor.execute(schema.DB_ST_SC_TABLE)
        cursor.execute(schema.DB_TLM_STREAM_TABLE)
        cursor.execute(schema.DB_TLM_METRICS_TABLE)
        cursor.execute(schema.DB_TRK_STREAM_TABLE)
        cursor.execute(schema.DB_TRK_METRICS_TABLE)

    def __acct_parse(self, id, raw_acct, stream_type, cursor):
        result_stream = {}
        result_metrics = {}
        #sys.stdout.write("Parsing acct message: %s\n" % raw_acct)
        tree = etree.fromstring(raw_acct)
        mainNode = None
        for child in tree:
            #sys.stdout.write("Child Tag: %s, child Text: %s\n" % (child.tag, child.text))
            mainNode = child

        # Get the start and end time delta
        fmt = "%Y-%m-%dT%H:%M:%S"
        end = datetime.strptime(mainNode.find("seriesEndTime").text, fmt)
        start = datetime.strptime(mainNode.find("seriesStartTime").text, fmt)
        delta = end-start

        diff_sec = delta.total_seconds();

        if diff_sec == 0:
            diff_sec = 60

        result_metrics['acct_id'] = str(id)
        result_metrics['msgTime'] = mainNode.find("msgTime").text
        result_metrics['msgType'] = mainNode.tag
        result_metrics['seriesMinLatency'] = mainNode.find("seriesMinLatency").text
        result_metrics['seriesAvgLatency'] = mainNode.find("seriesAvgLatency").text
        result_metrics['seriesMaxLatency'] = mainNode.find("seriesMaxLatency").text
        result_metrics['bitRate'] = str(int((int(mainNode.find("seriesBytes").text)*8)/diff_sec))
        result_metrics['seriesSfduCount'] = mainNode.find("seriesSfduCount").text

        result_stream['scId'] = mainNode.find("scId").text
        result_stream['msgSrc'] = mainNode.find("msgSrc").text
        result_stream['dssId'] = mainNode.find("dssId").text
        if stream_type == 'telemetry':
            result_stream['equipId'] = mainNode.find("equipId").text
            result_stream['vsId'] = mainNode.find("vsId").text
            result_stream['vcId'] = mainNode.find("vcId").text
            result_stream['pcId'] = mainNode.find("pcId").text
            result_stream['dlBand'] = mainNode.find("dlBand").text
            result_stream['dataType'] = mainNode.find("dataType").text
        else:
            result_stream['trkType'] = mainNode.find("trkType").text
            result_stream['trkSubType'] = mainNode.find("trkSubType").text
            result_stream['trkChanNum'] = mainNode.find("trkChanNum").text
        result_stream['dataRoute'] = mainNode.find("dataRoute").text
        result_stream['dataStartTime'] = mainNode.find("dataStartTime").text
        result_stream['sessId'] = mainNode.find("sessId").text

        values_stream = tuple(result_stream.values())
        search_cmd = schema.DB_TLM_STREAM_SEARCH if stream_type == 'telemetry' else schema.DB_TRK_STREAM_SEARCH
        cursor.execute(search_cmd, values_stream)
        stream_id_tuple = cursor.fetchone()

        if stream_id_tuple:
            #returns None for result_stream if stream already exists
            result_stream = None
            result_metrics['stream_id'] = stream_id_tuple[0]
        else:
            if stream_type == 'telemetry':
                self.tlm_last_stream_id += 1
                result_stream['stream_id'] = self.tlm_last_stream_id
                result_metrics['stream_id'] = self.tlm_last_stream_id
            else:
                self.trk_last_stream_id += 1
                result_stream['stream_id'] = self.trk_last_stream_id
                result_metrics['stream_id'] = self.trk_last_stream_id

        return result_stream, result_metrics

    def __update_sc_list(self):
        station_query = schema.AWS_ST_QUERY
        scft_query = schema.AWS_SC_QUERY
        cursor = self.db_conn.cursor()
        awscursor = self.aws_db_conn.cursor()
        start_time = datetime.utcnow() - timedelta(minutes=config.REALTIME_WINDOW)


        cursor.execute("USE %s" % schema.DB_NAME)
        row_num = 0
        awscursor.execute(station_query, ([start_time]))
        stations = awscursor.fetchall()
        # Add these to some sort of logging/logger
        # print("SC AWS ST query: %s" %(awscursor._executed))
        # print("SC AWS ST query returned %d rows" %(awscursor.rowcount))
        for (station) in stations:
            station = station[0]
            #sys.stdout.write("Processing Station: %s\n" % (station))
            #sys.stdout.write("Station type: %s\n" % (type(station)))
            cursor.execute("TRUNCATE TABLE st_sc_list_table")
            awscursor.execute(scft_query, (station ,start_time))
            scft = awscursor.fetchall()
            # print("SC AWS SC query: %s" %(awscursor._executed))
            # print("SC AWS SC query returned %d rows" %(awscursor.rowcount))
            if len(scft) == 0:
                next
            scId = str(scft[0][0])
            if len(scft) > 1:
                for sc in scft[1:]:
                    scId += ','
                    scId += str(sc[0])
            cursor.execute(schema.DB_ST_SC_INSERT, (station, scId, scId))
            row_num += 1
            sys.stdout.write("\rProcessed %s rows" % row_num)
            sys.stdout.flush()
        self.db_conn.commit()
        print("\r")
        awscursor.close()

    def __update_stream_data(self, stream_type, start_time, start_index):
        rows = 0
        lastTime = ""
        search_query = schema.AWS_TLM_STREAM_QUERY_BACKFILL if stream_type == 'telemetry' else schema.AWS_TRK_STREAM_QUERY_BACKFILL
        insert_cmd_stream = schema.DB_TLM_STREAM_INSERT if stream_type == 'telemetry' else schema.DB_TRK_STREAM_INSERT
        insert_cmd_metrics = schema.DB_TLM_METRICS_INSERT if stream_type == 'telemetry' else schema.DB_TRK_METRICS_INSERT
        cursor = self.db_conn.cursor(buffered=True)


        awscursor = self.aws_db_conn.cursor()
        cursor.execute("USE %s" % self.db_name)
        awscursor.execute(search_query, (start_index, start_time))
        # print("Stream AWS query: %s" %(awscursor._executed))
        for (id, raw_acct) in awscursor:
            rows += 1
            result_stream, result_metrics = self.__acct_parse(id, raw_acct, stream_type, cursor)
            #if the stream does not already exists
            if result_stream:
                result_stream['notif'] = '1'
                values_stream = tuple(result_stream.values())
                cursor.execute(insert_cmd_stream, values_stream)
            values_metrics = tuple(result_metrics.values())
            cursor.execute(insert_cmd_metrics, values_metrics)
            if stream_type == 'telemetry':
                self.tlm_row_num += 1
            else:
                self.trk_row_num += 1
            lastTime = result_metrics['msgTime']
            if stream_type == "telemetry":
                if self.tlm_row_num % 100 == 0:
                    self.db_conn.commit()
                    sys.stdout.write(
                        "\rCurrently at time: %s. Processed %s telemetry rows, %s tracking rows" 
                        % (lastTime, self.tlm_row_num, self.trk_row_num)
                    )
                    sys.stdout.flush()
            else:
                if self.trk_row_num % 100 == 0:
                    self.db_conn.commit()
                    sys.stdout.write(
                        "\rCurrently at time: %s. Processed %s telemetry rows, %s tracking rows" 
                        % (lastTime, self.tlm_row_num, self.trk_row_num)
                    )
                    sys.stdout.flush()
        sys.stdout.write(
            "\rCurrently at time: %s. Processed %s telemetry rows, %s tracking rows" 
            % (lastTime, self.tlm_row_num, self.trk_row_num)
        )
        sys.stdout.flush()
        self.db_conn.commit()
        awscursor.close()
        # print("Stream AWS query returned %d rows" %(rows))

    def __update_lastIds(self, stream_type=None):
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        if stream_type == 'telemetry' or not stream_type:
            cursor.execute("SELECT MAX(acct_id) FROM tlm_metrics_data_table")
            self.tlm_last_id = cursor.fetchone()[0]
            if not self.tlm_last_id:
                self.tlm_last_id = 0
        if stream_type == 'tracking' or not stream_type:
            cursor.execute("SELECT MAX(acct_id) FROM trk_metrics_data_table")
            self.trk_last_id = cursor.fetchone()[0]
            if not self.trk_last_id:
                self.trk_last_id = 0
    
    def __update_last_stream_ids(self, stream_type=None):
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        if stream_type == 'telemetry' or not stream_type:
            cursor.execute("SELECT MAX(stream_id) FROM tlm_stream_data_table")
            self.tlm_last_stream_id = cursor.fetchone()[0]
            if not self.tlm_last_stream_id:
                self.tlm_last_stream_id = 0
        if stream_type == 'tracking' or not stream_type:
            cursor.execute("SELECT MAX(stream_id) FROM trk_stream_data_table")
            self.trk_last_stream_id = cursor.fetchone()[0]
            if not self.trk_last_stream_id:
                self.trk_last_stream_id = 0

    def setup_db(self):
        print(f"Exporting {self.db_name} sql dump")
        self.__dump_tar()
        print(f"Dropping current {self.db_name} db")
        self.__drop_db()
        print(f"Initializing new {self.db_name} db")
        self.__initialize_db()

    def populate_db(self, backfill_hours=None):
        if backfill_hours:
            start_time = datetime.utcnow() - timedelta(hours=backfill_hours)
        else:
            start_time = datetime.utcnow() - timedelta(days=config.AWS_DB_MIGRATE_WINDOW)
        if not backfill_hours:
            backfill_hours = config.AWS_DB_MIGRATE_WINDOW*24
        print("""Updating tlm_stream_data_table and trk_stream_data_table
        (accountability data for telemetry and tracking streams)""")
        self.__update_lastIds()
        self.__update_last_stream_ids()
        self.__update_stream_data('telemetry', start_time, self.tlm_last_id)
        self.__update_stream_data('tracking', start_time, self.trk_last_id)
        print("\r")
        print("Updating st_sc_list_table (stations and their connected spacecraft)")
        self.__update_sc_list()

if __name__ == '__main__':
    migrate = MigrateDB()
    migrate.setup_db()
    migrate.populate_db()
    migrate.db_conn.close()
    migrate.aws_db_conn.close()