import os
import logging
import sqlite3
import config

import splunklib.results as results
from threading import Thread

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

    def __initialize_db(self):
        """
        Set up sqlite tables if not already done.

        st_sc_data_table columns:
        ['msgSrc', 'scId']

        tlm_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount']

        trk_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount']
        """
        if not os.path.exists(config.DB_PATH):
            os.makedirs(config.DB_PATH)
        db_conn = sqlite3.connect(os.path.join(config.DB_PATH, config.DB_FILE))
        with db_conn:
            cursor = db_conn.cursor()
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS st_sc_list_table(msgSrc char(20) PRIMARY KEY, scId char(4))"
            )
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS tlm_stream_data_table( \
                    scId char(4), msgSrc char(20), dssId char(3), equipId char(3), vsId char(3), vcId char(3), pcId char(3), \
                    dlBand char(3), dataType char(16), dataRoute char(16), dataStartTime char(30), \
                    msgTime char(30), msgType char(24), 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' char(50) \
                )"
            )
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS trk_stream_data_table( \
                    scId char(4), msgSrc char(20), dssId char(3), trkType char(8), trkSubType char(6), trkChanNum char(3), \
                    dataRoute char(16), dataStartTime char(30), msgTime char(30), msgType char(24), \
                    'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' char(50) \
                )"        
            )
        return db_conn

    def run(self):
        self.db_conn = self.__initialize_db()
        while not self.flag.wait(config.SPLUNK_INTERVAL):
            self.update_sc_list()
            self.update_tlm_stream_data()
            self.update_trk_stream_data()
        self.logger.debug('Shutting down splunk thread...')

    def do_export_search(self, search_query):
        kwargs_export = {
            'earliest_time': '-5m',
            'latest_time': 'now',
            'search_mode': 'normal'
        }
        search_results = self.service.jobs.export(search_query, **kwargs_export)
        return search_results

    def update_sc_list(self):
        search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
            + ' | stats values(scId) as scId by msgSrc'
        with self.db_conn:
            cursor = self.db_conn.cursor()
            for result in results.ResultsReader(self.do_export_search(search_query)):
                if isinstance(result, dict) and len(result) == 2:
                    if type(result['scId']) == list:
                        values = (result['msgSrc'], ','.join(result['scId']))
                    else:
                        values = (result['msgSrc'], (result['scId']))
                    cursor.execute(
                        "INSERT INTO st_sc_list_table(msgSrc,scId) VALUES(?,?) ON CONFLICT(msgSrc) DO UPDATE SET scId=excluded.scId;",
                        values
                    )
            self.db_conn.commit()

    def update_tlm_stream_data(self):
        search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
            + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
            + ' | where !like(msgType,"%End") and like(msgType,"tlm%Series")' \
            + ' | eval EndTime = strptime(trim(replace(seriesEndTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval StartTime = strptime(trim(replace(seriesStartTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval seriesInterval=EndTime-StartTime' \
            + ' | eval bitRate=(seriesBytes*8)/seriesInterval' \
            + ' | eval MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount=' \
            + 'seriesMinLatency+","+seriesAvgLatency+","+seriesMaxLatency+","+bitRate+","+seriesSfduCount' \
            + ' | table scId msgSrc dssId equipId vsId vcId pcId dlBand dataType dataRoute dataStartTime msgTime msgType MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' \
            + ' | dedup scId msgSrc dssId equipId vsId vcId pcId dlBand dataType dataRoute dataStartTime msgTime' \
            + ' | where like(scId,"%") and like(msgSrc,"%")' \
            + ' | sort msgTime'
        with self.db_conn:
            cursor = self.db_conn.cursor()
            for result in results.ResultsReader(self.do_export_search(search_query)):
                if isinstance(result, dict) and len(result) == 14:
                    if not self.tlm_timestamp:
                        self.tlm_timestamp = result['msgTime']
                    if result['msgTime'] > self.tlm_timestamp:
                        values = tuple(result.values())
                        cursor.execute("INSERT INTO tlm_stream_data_table VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", values)
            self.db_conn.commit()
            cursor.execute("SELECT MAX(msgTime) FROM tlm_stream_data_table")
            self.tlm_timestamp = cursor.fetchone()[0]

    def update_trk_stream_data(self):
        search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
            + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
            + ' | where !like(msgType,"%End") and like(msgType,"trk%Series")' \
            + ' | eval EndTime = strptime(trim(replace(seriesEndTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval StartTime = strptime(trim(replace(seriesStartTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval seriesInterval=EndTime-StartTime' \
            + ' | eval bitRate=(seriesBytes*8)/seriesInterval' \
            + ' | eval MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount=' \
            + 'seriesMinLatency+","+seriesAvgLatency+","+seriesMaxLatency+","+bitRate+","+seriesSfduCount' \
            + ' | table scId msgSrc dssId trkType trkSubType trkChanNum dataRoute dataStartTime msgTime msgType MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' \
            + ' | dedup scId msgSrc dssId trkType trkSubType trkChanNum dataRoute dataStartTime msgTime' \
            + ' | where like(scId,"%") and like(msgSrc,"%")' \
            + ' | sort msgTime'
        with self.db_conn:
            cursor = self.db_conn.cursor()
            for result in results.ResultsReader(self.do_export_search(search_query)):
                if isinstance(result, dict) and len(result) == 11:
                    if not self.trk_timestamp:
                        self.trk_timestamp = result['msgTime']
                    elif result['msgTime'] > self.trk_timestamp:
                        values = tuple(result.values())
                        cursor.execute("INSERT INTO trk_stream_data_table VALUES(?,?,?,?,?,?,?,?,?,?,?)", values)
            self.db_conn.commit()
            cursor.execute("SELECT MAX(msgTime) FROM trk_stream_data_table")
            self.trk_timestamp = cursor.fetchone()[0]

