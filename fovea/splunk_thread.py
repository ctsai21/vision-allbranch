import sys
import logging

import config
import mariadb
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
            self.logger.error('DB credentials not found.')
            sys.exit(1)
        return cred

    def __initialize_db(self):
        """
        Set up mariadb tables if not done already

        st_sc_data_table columns:
        ['msgSrc', 'scId']

        tlm_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

        trk_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']
        """
        cred = self.__get_db_credentials()
        db_conn = mariadb.connect(
            user=cred['user'],
            password=cred['pass'],
            host=config.DB_HOST,
            port=config.DB_PORT,
        )
        cursor = db_conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS fovea")
        cursor.execute("USE fovea")
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS st_sc_list_table(msgSrc VARCHAR(20) PRIMARY KEY, scId VARCHAR(100))"
        )
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS tlm_stream_data_table(\
                scId VARCHAR(4), msgSrc VARCHAR(20), dssId VARCHAR(3), equipId VARCHAR(3), vsId VARCHAR(3), vcId VARCHAR(3), pcId VARCHAR(3), \
                dlBand VARCHAR(3), dataType VARCHAR(16), dataRoute VARCHAR(16), dataStartTime VARCHAR(30), msgTime VARCHAR(30), msgType VARCHAR(24), \
                minLatency VARCHAR(10), avgLatency VARCHAR(10), maxLatency VARCHAR(10), bitRate VARCHAR(16), recordCount VARCHAR(10)\
            )"
        )
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS trk_stream_data_table( \
                scId VARCHAR(4), msgSrc VARCHAR(20), dssId VARCHAR(3), trkType VARCHAR(8), trkSubType VARCHAR(6), trkChanNum VARCHAR(3), \
                dataRoute VARCHAR(16), dataStartTime VARCHAR(30), msgTime VARCHAR(30), msgType VARCHAR(24), \
                minLatency VARCHAR(10), avgLatency VARCHAR(10), maxLatency VARCHAR(10), bitRate VARCHAR(16), recordCount VARCHAR(10)\
            )"        
        )
        return db_conn

    def __do_export_search(self, search_query):
        kwargs_export = {
            'earliest_time': '-5m',
            'latest_time': 'now',
            'search_mode': 'normal'
        }
        search_results = self.service.jobs.export(search_query, **kwargs_export)
        return search_results

    def __update_sc_list(self):
        search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
            + ' | stats values(scId) as scId by msgSrc'
        cursor = self.db_conn.cursor()
        for result in results.ResultsReader(self.__do_export_search(search_query)):
            if isinstance(result, dict) and len(result) == 2:
                if type(result['scId']) == list:
                    scId = ','.join(result['scId'])
                else:
                    scId = result['scId']
                cursor.execute(
                    "INSERT INTO fovea.st_sc_list_table VALUES (%s,%s) ON DUPLICATE KEY UPDATE scId=%s",
                    (result['msgSrc'], scId, scId)
                )
        self.db_conn.commit()

    def __update_tlm_stream_data(self):
        search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
            + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
            + ' | where !like(msgType,"%End") and like(msgType,"tlm%Series")' \
            + ' | eval EndTime = strptime(trim(replace(seriesEndTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval StartTime = strptime(trim(replace(seriesStartTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval seriesInterval=EndTime-StartTime' \
            + ' | eval bitRate=(seriesBytes*8)/seriesInterval' \
            + ' | eval minLatency=seriesMinLatency' \
            + ' | eval avgLatency=seriesAvgLatency' \
            + ' | eval maxLatency=seriesMaxLatency' \
            + ' | eval recordCount=seriesSfduCount' \
            + ' | table scId msgSrc dssId equipId vsId vcId pcId dlBand dataType dataRoute dataStartTime msgTime msgType' \
            + ' minLatency avgLatency maxLatency bitRate recordCount' \
            + ' | dedup scId msgSrc dssId equipId vsId vcId pcId dlBand dataType dataRoute dataStartTime msgTime' \
            + ' | where like(scId,"%") and like(msgSrc,"%")' \
            + ' | sort msgTime'
        cursor = self.db_conn.cursor()
        for result in results.ResultsReader(self.__do_export_search(search_query)):
            if isinstance(result, dict) and len(result) == 18:
                if not self.tlm_timestamp:
                    self.tlm_timestamp = result['msgTime']
                if result['msgTime'] > self.tlm_timestamp:
                    values = tuple(result.values())
                    cursor.execute("INSERT INTO fovea.tlm_stream_data_table VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values)
        self.db_conn.commit()
        cursor.execute("SELECT MAX(msgTime) FROM fovea.tlm_stream_data_table")
        self.tlm_timestamp = cursor.fetchone()[0]

    def __update_trk_stream_data(self):
        search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
            + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
            + ' | where !like(msgType,"%End") and like(msgType,"trk%Series")' \
            + ' | eval EndTime = strptime(trim(replace(seriesEndTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval StartTime = strptime(trim(replace(seriesStartTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
            + ' | eval seriesInterval=EndTime-StartTime' \
            + ' | eval bitRate=(seriesBytes*8)/seriesInterval' \
            + ' | eval minLatency=seriesMinLatency' \
            + ' | eval avgLatency=seriesAvgLatency' \
            + ' | eval maxLatency=seriesMaxLatency' \
            + ' | eval recordCount=seriesSfduCount' \
            + ' | table scId msgSrc dssId trkType trkSubType trkChanNum dataRoute dataStartTime msgTime msgType' \
            + ' minLatency avgLatency maxLatency bitRate recordCount' \
            + ' | dedup scId msgSrc dssId trkType trkSubType trkChanNum dataRoute dataStartTime msgTime' \
            + ' | where like(scId,"%") and like(msgSrc,"%")' \
            + ' | sort msgTime'
        cursor = self.db_conn.cursor()
        for result in results.ResultsReader(self.__do_export_search(search_query)):
            if isinstance(result, dict) and len(result) == 15:
                if not self.trk_timestamp:
                    self.trk_timestamp = result['msgTime']
                elif result['msgTime'] > self.trk_timestamp:
                    values = tuple(result.values())
                    cursor.execute("INSERT INTO fovea.trk_stream_data_table VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values)
        self.db_conn.commit()
        cursor.execute("SELECT MAX(msgTime) FROM fovea.trk_stream_data_table")
        self.trk_timestamp = cursor.fetchone()[0]

    def run(self):
        self.db_conn = self.__initialize_db()
        while not self.flag.wait(config.SPLUNK_INTERVAL):
            self.__update_sc_list()
            self.__update_tlm_stream_data()
            self.__update_trk_stream_data()
        self.logger.debug('Shutting down splunk thread...')
        self.db_conn.close()
