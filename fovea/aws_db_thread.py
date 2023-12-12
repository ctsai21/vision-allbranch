import sys
import logging
import mariadb
from time import sleep
from threading import Thread
import mysql.connector
import xml.etree.ElementTree as etree
from datetime import datetime, timedelta

import config
import schema
import os

# 45 min session ID inactivity window
inactive_window = '0:45:0'

class AWSDBThread(Thread):
    """
    Thread to fetch station, spacecraft, and stream data from AWS DB
    """
    def __init__(self, flag):
        Thread.__init__(self)
        self.flag = flag
        self.aws_db_conn = None
        self.db_conn = None
        self.tlm_lastId = None
        self.trk_lastId = None
        self.tlm_last_stream_id = None
        self.trk_last_stream_id = None
        # logger - child of fovea
        self.logger = logging.getLogger('fovea.aws_db_thread')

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
    
    def __get_aws_db_conn(self):
        """
        Get AWS DB credentials and connect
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

    def __update_lastIds(self, stream_type=None):
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        if stream_type == 'telemetry' or not stream_type:
            cursor.execute("SELECT MAX(acct_id) FROM tlm_metrics_data_table")
            self.tlm_last_id = cursor.fetchone()[0]
        if stream_type == 'tracking' or not stream_type:
            cursor.execute("SELECT MAX(acct_id) FROM trk_metrics_data_table")
            self.trk_last_id = cursor.fetchone()[0]
        self.logger.debug('Got Last IDs tlm:%d, trk:%d' %(self.tlm_last_id, self.trk_last_id))

    def __update_last_stream_ids(self, stream_type=None):
        cursor = self.db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        if stream_type == 'telemetry' or not stream_type:
            cursor.execute("SELECT MAX(stream_id) FROM tlm_stream_data_table")
            self.tlm_last_stream_id = cursor.fetchone()[0]
        if stream_type == 'tracking' or not stream_type:
            cursor.execute("SELECT MAX(stream_id) FROM trk_stream_data_table")
            self.trk_last_stream_id = cursor.fetchone()[0]
        self.logger.debug('Got Last STREAM_IDs tlm:%d, trk:%d' %(self.tlm_last_stream_id, self.trk_last_stream_id))

    def __acct_parse(self, id, raw_acct, stream_type, cursor):
        result_stream = {}
        result_metrics = {}
        tree = etree.fromstring(raw_acct)
        mainNode = None
        for child in tree:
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
        self.logger.debug('Updating SC List..')
        station_query = schema.AWS_ST_QUERY
        scft_query = schema.AWS_SC_QUERY
        cursor = self.db_conn.cursor()
        awscursor = self.aws_db_conn.cursor()
        start_time = datetime.utcnow() - timedelta(minutes=config.REALTIME_WINDOW)

        cursor.execute("USE %s" % schema.DB_NAME)
        awscursor.execute(station_query, ([start_time]))
        stations = awscursor.fetchall()
        self.logger.debug("SC AWS ST query: %s" %(awscursor._executed))
        self.logger.debug("SC AWS ST query returned %d rows" %(awscursor.rowcount))
        for (station) in stations:
            station = station[0]
            cursor.execute("TRUNCATE TABLE st_sc_list_table")
            awscursor.execute(scft_query, (station, start_time))
            scft = awscursor.fetchall()
            self.logger.debug("SC AWS SC query: %s" %(awscursor._executed))
            self.logger.debug("SC AWS SC query returned %d rows" %(awscursor.rowcount))
            if len(scft) == 0:
                next
            scId = str(scft[0][0])
            if len(scft) > 1:
                for sc in scft[1:]:
                    scId += ','
                    scId += str(sc[0])
            cursor.execute(schema.DB_ST_SC_INSERT, (station, scId, scId))
            self.db_conn.commit()
        awscursor.close()

    def __update_stream_data(self, stream_type):
        self.logger.debug('Updating Stream Data for %s..' %(stream_type))
        rows = 0
        if stream_type == 'telemetry':
            search_query = schema.AWS_TLM_STREAM_QUERY
            insert_cmd_stream = schema.DB_TLM_STREAM_INSERT
            insert_cmd_metrics = schema.DB_TLM_METRICS_INSERT
            last_id = self.tlm_last_id
        else:
            search_query = schema.AWS_TRK_STREAM_QUERY
            insert_cmd_stream = schema.DB_TRK_STREAM_INSERT
            insert_cmd_metrics = schema.DB_TRK_METRICS_INSERT
            last_id = self.trk_last_id
        cursor = self.db_conn.cursor(buffered=True)
        awscursor = self.aws_db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        awscursor.execute(search_query, ([last_id]))
        self.logger.debug("Stream AWS query: %s" %(awscursor._executed))
        for (id, raw_acct) in awscursor:
            rows += 1
            result_stream, result_metrics = self.__acct_parse(id, raw_acct, stream_type, cursor)
            #if the stream does not already exists
            if result_stream:
                result_stream['notif'] = '0'
                values_stream = tuple(result_stream.values())
                cursor.execute(insert_cmd_stream, values_stream)
            values_metrics = tuple(result_metrics.values())
            cursor.execute(insert_cmd_metrics, values_metrics)
        self.logger.debug("Stream AWS query returned %d rows" %(rows))
        if rows == 0:
            if stream_type == 'telemetry':
                awscursor.execute("SELECT MAX(id) FROM dcdAcct.raw_acct WHERE msg_type LIKE 'tlm%Series' AND seriesSfduCount > 0")
            else:
                awscursor.execute("SELECT MAX(id) FROM dcdAcct.raw_acct WHERE msg_type LIKE 'trk%Series' AND seriesSfduCount > 0")
            self.logger.debug("MAX id in AWS DB = %s" %(awscursor.fetchone()[0]))
        self.db_conn.commit()
        #is this necessary
        self.__update_lastIds(stream_type=stream_type)
        awscursor.close()

    def run(self):
        self.logger.debug('in AWS DB Thread run function..')
        while not self.flag.wait(config.AWS_DB_INTERVAL):
            self.logger.debug('in while loop')
            self.db_conn = self.__get_db_conn()
            self.aws_db_conn = self.__get_aws_db_conn()
            self.__update_sc_list()
            self.__update_lastIds()
            self.__update_last_stream_ids()
            self.__update_stream_data('telemetry')
            self.__update_stream_data('tracking')
            self.aws_db_conn.close()
            self.db_conn.close()
            self.logger.debug('finished while loop')
        self.logger.debug('Shutting down AWS DB thread...')