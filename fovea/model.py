import os
import re
import sys
import json
import logging
import mariadb
import copy
import smtplib
import ssl
from sqlalchemy import create_engine, URL, select, func
from sqlalchemy.orm import Session
from stream_message import TelemStreamMessage, TrackingStreamMessage
from metric_message import TelemMetricMessage, TrackingMetricMessage
from station_spacecraft import StationSpacecraft

from time import sleep
from getpass import getpass
from calendar import timegm
from datetime import datetime, timedelta, timezone
from threading import Timer
from typing import Dict, List, Callable, Optional, Awaitable

import config
import schema
from spacecraft import Spacecraft
from station import Station
from migrate_db import MigrateDB

from threading import Event
from aws_db_thread import AWSDBThread

from tabulate import tabulate
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

telem_types = ['min_latency', 'avg_latency', 'max_latency', 'bit_rate', 'record_count']
def_latency = {
    'hsf': {'latency': 0, 'timestamp': 0},
    'hrll': {'latency': 0, 'timestamp': 0},
    'expedited': {'latency': 0, 'timestamp': 0},
    'cfdp': {'latency': 0, 'timestamp': 0},
    'complete': {'latency': 0, 'timestamp': 0},
    'offline': {'latency': 0, 'timestamp': 0},
}

# 45 min stream inactivity window
inactive_window = '0:45:0'

engine = None
def init_orm(username, password, host, database, port=3306):
    global engine, session
    connect_url = URL.create(
        "mysql+pymysql",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database
    )
    engine = create_engine(connect_url)
    return engine

class FoveaModel:
    """
    Application model
    """
    def __init__(self):
        with open(config.CHANNELS_JSON_PATH) as json_file:
            self.channels = json.load(json_file)
        self.channel_data = {}
        self.stations_dict: Dict[str, Station] = {}
        self.spacecrafts_dict: Dict[str, Spacecraft] = {}
        self.streams_dict = {}
        self.station_bitrate_dict = {}
        self.station_latency_dict = {}
        self.temp_station_latency_dict = {}
        self.bitrate_timer = Timer(300, self.__push_station_bitrate, [True])
        self.bitrate_timer.setDaemon(True)
        self.bitrate_timer.start()
        self.shutting_down = False
        self.logger = logging.getLogger('fovea.model')
        self.__initialize_model()
        self.worker = None
        self.flag = None
        self.tlm_timestamp = None
        self.trk_timestamp = None
        self.db_cred = self.__get_db_credentials()

        try:
            with open(config.EMAIL_NOTIF_FILE) as emailsFile:
                config.EMAIL_NOTIF = 1
                self.get_notif_streams(emailsFile)
        except:
            self.logger.warning('Email notifications file not found.')

    def get_notif_streams(self, notifFile):
        global tlmEmailStreamsDict
        global trkEmailStreamsDict

        tlmEmailStreamsDict = {}
        trkEmailStreamsDict = {}

        line = notifFile.readline() # the header line

        if line:
            line = notifFile.readline() # the first entry

        while line:
            entries = line.split(",")
            entries[5] = entries[5].strip()

            if(entries[2].upper() == "DSNTLM" or entries[2] == "*"):
                email = entries[0]
                tlmStreamList = copy.deepcopy(tlmEmailStreamsDict.get(email))

                if(tlmStreamList == None):
                    tlmStreamList = []

                tlmStreamList.append(entries[1:])
                tlmEmailStreamsDict.update({email: tlmStreamList})
            if(entries[2].upper() == "MMTRK" or entries[2] == "*"):
                email = entries[0]

                trkStreamList = copy.deepcopy(trkEmailStreamsDict.get(email))

                if(trkStreamList == None):
                    trkStreamList = []

                trkStreamList.append(entries[1:])
                trkEmailStreamsDict.update({email: trkStreamList})

            line = notifFile.readline()


    def __initialize_model(self):
        for station in self.__load_stations():
            self.stations_dict[station.id] = station
        for spacecraft in self.__load_spacecrafts():
            self.spacecrafts_dict[spacecraft.id] = spacecraft
            self.__initialize_channel_data(spacecraft.id)
            for station_id in spacecraft.stations:
                self.stations_dict[station_id].add_scid(spacecraft['id'])
            self.spacecrafts_dict[spacecraft.id] = spacecraft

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

    def __get_db_connection(self):
        init_orm(self.db_cred['user'], self.db_cred['pass'], config.DB_HOST, schema.DB_NAME, config.DB_PORT)
        db_conn = mariadb.connect(
            user=self.db_cred['user'],
            password=self.db_cred['pass'],
            host=config.DB_HOST,
            port=config.DB_PORT,
        )
        return db_conn

    def shutdown(self):
        """
        Set shutdown flag.
        Stop any jobs in progress.
        """
        self.logger.debug('Shutting down model...')
        self.bitrate_timer.cancel()
        self.bitrate_timer = None
        self.flag.set()
        self.shutting_down = True

    def start_worker(self):
        self.flag = Event()
        self.worker = AWSDBThread(self.flag)
        self.worker.daemon = True
        self.worker.start()
        sleep(1)

    def backfill_db(self):
        db_conn = self.__get_db_connection()
        self.__update_timestamps(db_conn)
        migrate = MigrateDB()
        # window = timedelta(hours=config.DB_BACKFILL_WINDOW)
        # if window > datetime.utcnow() - datetime.strptime(self.tlm_timestamp, '%Y-%m-%dT%H:%M:%S'):
        #     window = datetime.utcnow() - datetime.strptime(self.tlm_timestamp, '%Y-%m-%dT%H:%M:%S')
        # backfill_start = datetime.now() - window
        migrate.populate_db(backfill_hours=config.DB_BACKFILL_WINDOW)
        self.__update_timestamps(db_conn)
        db_conn.close()

    @staticmethod
    def __load_stations() -> List[Station]:
        """
        Load stations data from JSON file.
        """
        with open(config.STATIONS_JSON_PATH) as json_file:
            return list(map(Station.from_json, json.load(json_file)))

    @staticmethod
    def __load_spacecrafts() -> List[Spacecraft]:
        """
        Load spacecrafts data from JSON file.
        """
        with open(config.SPACECRAFT_JSON_PATH) as json_file:
            return list(map(Spacecraft.from_json, json.load(json_file)))

    def __initialize_channel_data(self, scid):
        """
        Initialize data store for a specific spacecraft.
        """
        for channel in self.channels:
            self.channel_data[scid + '.' + channel['id']] = []

    def __update_timestamps(self, stream_type=None):
        global engine
        if stream_type == 'telemetry' or not stream_type:
            with engine.connect() as conn:
                result = conn.execute(select(func.strftime(func.max(TelemMetricMessage.msgTime), '%Y-%m-%dT%H:%i:%s')))
                self.tlm_timestamp = result.scalars().one()
        if stream_type == 'tracking' or not stream_type:
            with engine.connect() as conn:
                result = conn.execute(select(func.strftime(func.max(TrackingMetricMessage.msgTime), '%Y-%m-%dT%H:%i:%s')))
                self.trk_timestamp, = result.scalars().one()

    def __update_station(self, stid, key, datum):
        if stid not in self.stations_dict:
            self.stations_dict[stid] = Station(id=stid)
        if key == 'scid':
            self.stations_dict[stid].update_scid_list(datum)
        elif key == 'bitrate':
            self.stations_dict[stid].update_bitrate(datum)
        elif key == 'latency':
            self.stations_dict[stid].update_latency(datum)

    async def __update_stream(self, stream_id, lat_rate_data, msg_time, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        # convert timestamp from seconds to milliseconds
        timestamp = timegm(datetime.strptime(msg_time, '%Y-%m-%dT%H:%M:%S').timetuple()) * 1000
        if stream_id not in self.streams_dict:
            self.streams_dict[stream_id] = {}
        for idx, val in enumerate(lat_rate_data):
            telem_type = telem_types[idx]
            datum = {'msg_time': timestamp, 'telem_type': telem_type, 'data': float(val)}
            if telem_type not in self.streams_dict[stream_id]:
                self.streams_dict[stream_id][telem_type] = [datum]
            else:
                self.streams_dict[stream_id][telem_type].append(datum)
            if cb is not None:
                await cb(stream_id, datum)
    
    def __update_station_bitrate(self, stid, bitrate, cap_or_dlv, timestamp):
        if stid not in self.station_bitrate_dict:
            self.station_bitrate_dict[stid] = {'capture': 0, 'delivery': 0}
        ts_datetime = datetime.strptime(timestamp, '%Y-%m-%dT%H:%M:%S')
        utc_datetime = datetime.utcnow()
        if (ts_datetime >= utc_datetime - timedelta(seconds=119) and
            ts_datetime <= utc_datetime - timedelta(seconds=60)):
            self.station_bitrate_dict[stid][cap_or_dlv] += float(bitrate)

    def __push_station_bitrate(self, timeout=False):
        for stid, bitrate in self.station_bitrate_dict.items():
            if (bitrate['capture'] > 0 and bitrate['delivery'] > 0) or timeout:
                self.__update_station(stid, 'bitrate', bitrate)
                self.bitrate_timer.cancel()
                self.bitrate_timer = Timer(300, self.__push_station_bitrate, [True])
                self.bitrate_timer.setDaemon(True)
                self.bitrate_timer.start()

    def __update_temp_station_latency(self, stid, latency, data_route, timestamp):
        if stid in self.temp_station_latency_dict:
            station_latency = copy.deepcopy(self.temp_station_latency_dict[stid])
        else:
            station_latency = copy.deepcopy(def_latency)
        if float(latency) > station_latency[data_route]['latency']:
            station_latency[data_route]['latency'] = float(latency)
            station_latency[data_route]['timestamp'] = timestamp
            self.temp_station_latency_dict[stid] = copy.deepcopy(station_latency)

    def __merge_station_latency(self, stream_type):
        """
        Merge temporary station latency dictionary with the master station latency dictionary.
        First, if stid does not exist in the master dictionary, simply copy that stid over.
        Otherwise, check if latency is greater, or if the current value is too old (2min), and overwrite if either are true.
        """
        for stid, stid_dict in self.temp_station_latency_dict.items():
            if stid not in self.station_latency_dict:
                self.station_latency_dict[stid] = {}
            if stream_type not in self.station_latency_dict[stid]:
                self.station_latency_dict[stid][stream_type] = copy.deepcopy(stid_dict)
                continue
            for data_route, route_dict in stid_dict.items():
                if route_dict['latency'] == 0:
                    continue
                if self.station_latency_dict[stid][stream_type][data_route]['timestamp'] == 0:
                    self.station_latency_dict[stid][stream_type][data_route] = copy.deepcopy(route_dict)
                    continue
                if route_dict['latency'] > self.station_latency_dict[stid][stream_type][data_route]['latency']:
                    self.station_latency_dict[stid][stream_type][data_route] = copy.deepcopy(route_dict)
                elif (datetime.strptime(self.station_latency_dict[stid][stream_type][data_route]['timestamp'], '%Y-%m-%dT%H:%M:%S') <
                    datetime.utcnow() - timedelta(minutes=2)):
                    self.station_latency_dict[stid][stream_type][data_route] = copy.deepcopy(route_dict)
        self.temp_station_latency_dict = {}

    def __push_station_latency(self, stream_type):
        self.__merge_station_latency(stream_type)
        for stid, stid_dict in self.station_latency_dict.items():
            latency_only_dict = {}
            for s_type in stid_dict.keys():
                if s_type not in latency_only_dict:
                    latency_only_dict[s_type] = {}
                for data_route, route_dict in stid_dict[s_type].items():
                    latency_only_dict[s_type][data_route] = route_dict['latency']
            self.__update_station(stid, 'latency', latency_only_dict)

    def update_sc_list(self):
        """
        Fetch data from MariaDB st_sc_data_table and post-process it to associate spacecraft with stations.
        Refresh stream data for spacecraft that are still associated with any stations.
        """
        self.logger.debug('Querying spacecraft list...')
        with engine.connect() as conn:
            result = conn.execute(select(StationSpacecraft))
            for scid, sc in self.spacecrafts_dict.items():
                sc.remove_all_stations()
            for station_spacecraft in result:
                scids = station_spacecraft.scId.split(',')
                stid = re.sub(r'.*\@', '', station_spacecraft.msgSrc).lower()
                self.__update_station(stid, 'scid', scids)
                for scid in scids:
                    if scid not in self.spacecrafts_dict:
                        self.spacecrafts_dict[scid] = Spacecraft(id=scid, name=f'spacecraft{scid}')
                    self.spacecrafts_dict[scid].add_station(stid)
            temp_streams_dict = {}
            for scid, sc in self.spacecrafts_dict.items():
                if sc.get_all_stations():
                    for stream in sc.get_all_streams():
                        stream_id = stream['stream_id']
                        if stream_id in self.streams_dict:
                            temp_streams_dict[stream_id] = self.streams_dict[stream_id]
            self.streams_dict = temp_streams_dict

    def clear_sc_streams(self):
        """
        Remove streams associated with all spacecraft
        """
        for _, sc in self.spacecrafts_dict.items():
            sc.remove_all_streams()

    def clear_bitrate(self):
        """
        Clear out the old capture and delivery bitrate dictionary entries
        """
        for stid in self.station_bitrate_dict.keys():
            self.station_bitrate_dict[stid] = {'capture': 0, 'delivery': 0}

    def clear_latency(self):
        """
        Clear out the old telemetry and tracking latency dictionary entries for (5 min)
        """
        for stid in self.station_latency_dict.keys():
            for s_type in self.station_latency_dict[stid].keys():
                for data_route, route_dict in self.station_latency_dict[stid][s_type].items():
                    if route_dict['timestamp'] == 0:
                        route_dict['latency'] = 0
                        continue
                    if datetime.strptime(route_dict['timestamp'], '%Y-%m-%dT%H:%M:%S')  < datetime.now(timezone.utc) - timedelta(minutes=5):
                        self.station_latency_dict[stid][s_type][data_route]['latency'] = 0
                        self.station_latency_dict[stid][s_type][data_route]['timestamp'] = 0

    def __parse_stream_info(self, stream, metric):
        """
        'tlm.<scId>.<msgSrc>.<dssId>.<equipId>.<vsId>.<vcId>.<pcId>.<dlBand>.<dataType>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        'trk.<scId>.<msgSrc>.<dssId>.<trkType>.<trkSubType>.<trkChanNum>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        if isinstance(stream, TelemStreamMessage):
            if stream.dlBand == None:
                stream.dlBand = "*"
            stream_id = '.'.join((
                'tlm', stream.scId, stream.msgSrc, stream.dssId, stream.equipId, stream.vsId,
                stream.vcId, stream.pcId, stream.dlBand, stream.dataType, stream.dataRoute,
                stream.dataStartTime.rsplit('.', 1)[0], metric.msgType, stream.sessionId
            )).lower()
            info = {
                'stream_id': stream_id,
                'stream_type': 'telemetry',
                'msg_type': metric.msgType,
                'cap_or_dlv': 'capture' if 'cap' in metric.msgType.lower() else 'delivery',
                'data_route': stream.dataRoute,
                'sc_id': stream.scId,
                'msg_src': stream.msgSrc,
                'dss_id': stream.dssId,
                'session_id': stream.sessionId,
                'start_time': stream.dataStartTime,
                'equip_id': stream.equipId,
                'vs_id': stream.vsId,
                'vc_id': stream.vcId,
                'pc_id': stream.pcId,
                'dl_band': stream.dlBand,
                'data_type': stream.dataType,
                'trk_type': None,
                'trk_subtype': None,
                'trk_chan_num': None,
            }
        elif isinstance(stream, TrackingStreamMessage):
            stream_id = '.'.join((
                'trk', stream.scId , stream.msgSrc, stream.dssId, stream.trkType, stream.trkSubType,
                stream.trkChanNum, stream.dataRoute, stream.dataStartTime.rsplit('.', 1)[0], metric.msgType, stream.sessionId
            )).lower()
            info = {
                'stream_id': stream_id,
                'stream_type': 'tracking',
                'msg_type': metric.msgType,
                'cap_or_dlv': 'capture' if 'cap' in metric.msgType else 'delivery',
                'data_route': stream.dataRoute,
                'sc_id': stream.scId,
                'msg_src': stream.msgSrc,
                'dss_id': stream.dssId,
                'session_id': stream.sessionId,
                'start_time': stream.dataStartTime,
                'equip_id': None,
                'vs_id': None,
                'vc_id': None,
                'pc_id': None,
                'dl_band': None,
                'data_type': None,
                'trk_type': stream.trkType,
                'trk_subtype': stream.trkSubType,
                'trk_chan_num': stream.trkChanNum,
            }
        return info

    async def update_tlm_stream_data(self, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        """
        Fetch data from MariaDB tlm_stream_data_table and tlm_metrics_data_table and post-process it.
        selected columns from join_query:
        ['acct_id', 'scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount', 'notif']
        tlm streamId:
        'tlm.<scId>.<msgSrc>.<dssId>.<equipId>.<vsId>.<vcId>.<pcId>.<dlBand>.<dataType>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        self.logger.debug('Querying tlm stream list...')
        with engine.connect() as conn:
            result = conn.execute(select(TelemStreamMessage))
            for telem_stream in result:
                if not self.tlm_timestamp:
                    self.tlm_timestamp = telem_stream.msgTime
                stid = re.sub(r'.*\@', '', telem_stream.msgSrc).lower()
                for metric in telem_stream.metrics:
                    stream_info = self.__parse_stream_info(telem_stream, metric)
                self.spacecrafts_dict[stream.scId].add_stream(stream_info)
                self.__update_station_bitrate(stid, row[-3], stream_info['cap_or_dlv'], msg_time)
                if msg_time > self.tlm_timestamp:
                    await self.__update_stream(stream_info['stream_id'], [row[-6], row[-5], row[-4], row[-3], row[-2]], msg_time, cb)
                    self.__update_temp_station_latency(stid, row[-4], stream_info['data_route'], msg_time)
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        join_query = "SELECT m.acct_id, s.scId, s.msgSrc, s.dssId, s.equipId, s.vsId, s.vcId, s.pcId, \
                     s.dlBand, s.dataType, s.dataRoute, s.dataStartTime, DATE_FORMAT(m.msgTime, '%Y-%m-%dT%H:%i:%s'), m.msgType, s.sessionId, \
                     m.minLatency, m.avgLatency, m.maxLatency, m.bitRate, m.recordCount, s.notif\
                     FROM tlm_stream_data_table s \
                     INNER JOIN tlm_metrics_data_table m ON s.stream_id = m.stream_id \
                     WHERE m.msgTime > SUBTIME(UTC_TIMESTAMP(), %s) \
                     ORDER BY m.msgTime"
        cursor.execute(
            join_query,
            (inactive_window, ),
        )
        for row in cursor.fetchall():
            row = tuple(str(item) if item is not None else None for item in row)
            msg_time = row[12]
            if not self.tlm_timestamp:
                self.tlm_timestamp = msg_time
            stid = re.sub(r'.*\@', '', row[2]).lower()
            stream_info = self.__parse_stream_info(row, 'telemetry')
            self.spacecrafts_dict[row[1]].add_stream(stream_info)
            self.__update_station_bitrate(stid, row[-3], stream_info['cap_or_dlv'], msg_time)
            if msg_time > self.tlm_timestamp:
                await self.__update_stream(stream_info['stream_id'], [row[-6], row[-5], row[-4], row[-3], row[-2]], msg_time, cb)
                self.__update_temp_station_latency(stid, row[-4], stream_info['data_route'], msg_time)
        self.__push_station_bitrate()
        self.__push_station_latency('telemetry')
        self.__update_timestamps(stream_type='telemetry')
        db_conn.close()

    async def update_trk_stream_data(self, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        """
        Fetch data from MariaDB trk_stream_data_table and trk_metrics_data_table and post-process it.
        selected columns from join_query:
        ['acct_id', 'scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount', 'notif']
        trk streamId:
        'trk.<scId>.<msgSrc>.<dssId>.<trkType>.<trkSubType>.<trkChanNum>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        self.logger.debug('Querying tracking stream list...')
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        join_query = "SELECT m.acct_id, s.scId, s.msgSrc, s.dssId, s.trkType, s.trkSubType, s.trkChanNum, \
                     s.dataRoute, s.dataStartTime, DATE_FORMAT(m.msgTime, '%Y-%m-%dT%H:%i:%s'), m.msgType, s.sessionId, \
                     m.minLatency, m.avgLatency, m.maxLatency, m.bitRate, m.recordCount, s.notif\
                     FROM trk_stream_data_table s \
                     INNER JOIN trk_metrics_data_table m ON s.stream_id = m.stream_id \
                     WHERE m.msgTime > SUBTIME(UTC_TIMESTAMP(), %s) \
                     ORDER BY m.msgTime"
        cursor.execute(
            join_query,
            (inactive_window, ),
        )
        for row in cursor.fetchall():
            row = tuple(str(item) if item is not None else None for item in row)
            msg_time = row[9]
            if not self.trk_timestamp:
                self.trk_timestamp = msg_time
            stid = re.sub(r'.*\@', '', row[2]).lower()
            stream_info = self.__parse_stream_info(row, 'tracking')
            self.spacecrafts_dict[row[1]].add_stream(stream_info)
            self.__update_station_bitrate(stid, row[-3], stream_info['cap_or_dlv'], msg_time)
            if msg_time > self.trk_timestamp:
                await self.__update_stream(stream_info['stream_id'], [row[-6], row[-5], row[-4], row[-3], row[-2]], msg_time, cb)
                self.__update_temp_station_latency(stid, row[-4], stream_info['data_route'], msg_time)
        self.__push_station_bitrate()
        self.__push_station_latency('tracking')
        self.__update_timestamps(db_conn, stream_type='tracking')
        db_conn.close()

    async def notif_stream_data(self, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        self.notif_tlm_stream_data()
        self.notif_trk_stream_data()

    def notif_trk_stream_data(self):
        """
        Fetch data from sqlite trk_stream_data_table and trk_metrics_data_table and post-process it.
        selected columns from join_query:
        ['acct_id', 'scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount', 'notif']
        trk streamId:
        'trk.<scId>.<msgSrc>.<dssId>.<trkType>.<trkSubType>.<trkChanNum>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        join_query = "SELECT m.acct_id, s.scId, s.msgSrc, s.dssId, s.trkType, s.trkSubType, s.trkChanNum, \
                     s.dataRoute, s.dataStartTime, DATE_FORMAT(m.msgTime, '%Y-%m-%dT%H:%i:%s'), m.msgType, s.sessionId, \
                     m.minLatency, m.avgLatency, m.maxLatency, m.bitRate, m.recordCount, s.notif\
                     FROM trk_stream_data_table s \
                     INNER JOIN trk_metrics_data_table m ON s.stream_id = m.stream_id \
                     WHERE m.msgTime > SUBTIME(UTC_TIMESTAMP(), %s) \
                     ORDER BY m.msgTime"
        cursor.execute(
            join_query,
            (inactive_window, ),
        )

        headers = ["streamId", "msgSrc", "msgTime", "scId", "route", "seriesMaxLatency", "threshold", "dssId", "msgType", "trkType", "trkSubType", "trkChanNum", "dataStartTime"]

        tableRouteDict = {}
        streamsByEmail = {}
        for row in cursor.fetchall():
            row = tuple(str(item) if item is not None else None for item in row)
            if row[7] == "complete":
                threshold = 600.0
            elif row[7] == "expedited":
                threshold = 8.0
            elif row[7] == "cfdp":
                threshold = 180.0
            elif row[7] == "hrll" or row[7] == "hsf":
                threshold = 2.0

            maxLatency = row[14]
            scid = row[1]
            notif = row[17]
            route = row[7]
            msgSrc = row[2]
            msgTime = row[9]
            streamId = row[0]

            if(float(maxLatency) >= threshold and int(notif) == 0):
                stream = [streamId, msgSrc, msgTime, scid, route, maxLatency, str(threshold), row[3], row[10], row[4], row[5], row[6], row[8]]
                for email in trkEmailStreamsDict:
                    trkStreamList = trkEmailStreamsDict.get(email)

                    for trkStream in trkStreamList:
                        if((trkStream[0] == "*" or trkStream[0] == scid)
                            and (trkStream[1] == "*" or trkStream[1].upper() == "MMTRK")
                            and (trkStream[2] == "*" or trkStream[2].upper() == route.upper())
                            and (trkStream[3] == "*")
                            and (trkStream[4] == "*" or trkStream[4].upper() == msgSrc.upper())):
                            if(email not in streamsByEmail):
                                streamsByEmail[email] = [stream]
                            else:
                                curStream = streamsByEmail[email]
                                if(stream not in curStream):
                                    curStream.append(stream)
                                streamsByEmail.update({email: curStream})
                            self.update_trk_stream_notif(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10], row[11], row[12], row[13], row[14], row[15], row[16], row[17])

        db_conn.commit()
        for email in streamsByEmail:
            self.send_notif(email, headers, streamsByEmail[email])

        db_conn.close()

    def notif_tlm_stream_data(self):
        """
        Fetch data from MariaDB tlm_stream_data_table and tlm_metrics_data_table and post-process it.
        selected columns from join_query:
        ['acct_id', 'scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount', 'notif']
        tlm streamId:
        'tlm.<scId>.<msgSrc>.<dssId>.<equipId>.<vsId>.<vcId>.<pcId>.<dlBand>.<dataType>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        join_query = "SELECT m.acct_id, s.scId, s.msgSrc, s.dssId, s.equipId, s.vsId, s.vcId, s.pcId, \
                     s.dlBand, s.dataType, s.dataRoute, s.dataStartTime, DATE_FORMAT(m.msgTime, '%Y-%m-%dT%H:%i:%s'), m.msgType, s.sessionId, \
                     m.minLatency, m.avgLatency, m.maxLatency, m.bitRate, m.recordCount, s.notif\
                     FROM tlm_stream_data_table s \
                     INNER JOIN tlm_metrics_data_table m ON s.stream_id = m.stream_id \
                     WHERE m.msgTime > SUBTIME(UTC_TIMESTAMP(), %s) \
                     ORDER BY m.msgTime"
        cursor.execute(
            join_query,
            (inactive_window, ),
        )

        headers = ["streamId", "msgSrc", "msgTime", "scId", "route", "seriesMaxLatency", "threshold", "equipId", "vsId", "vcId", "pcId", "dlBand", "msgType", "dataType", "dataStartTime"]

        tableRouteDict = {}
        streamsByEmail = {}
        for row in cursor.fetchall():
            row = tuple(str(item) if item is not None else None for item in row)
            if row[10] == "complete":
                threshold = 600.0
            elif row[10] == "expedited":
                threshold = 8.0
            elif row[10] == "cfdp":
                threshold = 180.0
            elif row[10] == "hrll" or row[10] == "hsf":
                threshold = 2.0

            maxLatency = row[17]
            scid = row[1]
            msgSrc = row[2]
            msgTime = row[12]
            notif = row[20]
            route = row[10]
            streamId = row[0]
            vsId = row[5]

            if(float(maxLatency) >= threshold and int(notif) == 0):
                stream = [streamId, msgSrc, msgTime, scid, route, maxLatency, str(threshold), row[4], row[5], row[6], row[7], row[8], row[13], row[9], row[11]]
                for email in tlmEmailStreamsDict:
                    tlmStreamList = tlmEmailStreamsDict.get(email)

                    for tlmStream in tlmStreamList:
                        if((tlmStream[0] == "*" or tlmStream[0] == scid)
                            and (tlmStream[1] == "*" or tlmStream[1].upper() == "DSNTLM")
                            and (tlmStream[2] == "*" or tlmStream[2].upper() == route.upper())
                            and (tlmStream[3] == "*" or tlmStream[3] == vsId)
                            and (tlmStream[4] == "*" or tlmStream[4].upper() == msgSrc.upper())):
                            if(email not in streamsByEmail):
                                streamsByEmail[email] = [stream]
                            else:
                                curStream = streamsByEmail[email]
                                if(stream not in curStream):
                                    curStream.append(stream)
                                streamsByEmail.update({email: curStream})
                            self.update_tlm_stream_notif(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10], row[11], row[12], row[13], row[14], row[15], row[16], row[17], row[18], row[19], row[20])

        db_conn.commit()
        for email in streamsByEmail:
            self.send_notif(email, headers, streamsByEmail[email])

        db_conn.close()

    def update_trk_stream_notif(self, id, scId, msgSrc, dssId, trkType, trkSubType, trkChanNum, dataRoute, dataStartTime, msgTime, msgType, sessionId, minLatency, avgLatency, maxLatency, bitRate, recordCount, notif):
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        update_query = "UPDATE trk_stream_data_table SET notif = %s WHERE scId = %s \
            AND msgSrc = %s AND dssId = %s AND trkType = %s AND trkSubType = %s AND trkChanNum = %s \
            AND dataRoute = %s AND dataStartTime = %s AND sessionId = %s \
            AND notif = %s"
        cursor.execute(update_query,
        (1, scId, msgSrc, dssId, trkType, trkSubType, trkChanNum, dataRoute, dataStartTime, sessionId, notif),)
        db_conn.commit()
        db_conn.close()

    def update_tlm_stream_notif(self, id, scId, msgSrc, dssId, equipId, vsId, vcId, pcId, dlBand, dataType, dataRoute, dataStartTime, msgTime, msgType, sessionId, minLatency, avgLatency, maxLatency, bitRate, recordCount, notif):
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        #can i use only stream_id here, why isnt dssid used here
        update_query = "UPDATE tlm_stream_data_table SET notif = %s \
            WHERE scId = %s AND msgSrc = %s AND equipId = %s AND vsId = %s AND vcId = %s AND pcId = %s AND dlBand = %s AND dataType = %s \
            AND dataRoute = %s AND dataStartTime = %s AND sessionId = %s AND notif = %s"
        cursor.execute(update_query,
        (1, scId, msgSrc, equipId, vsId, vcId, pcId, dlBand, dataType, dataRoute, dataStartTime, sessionId, notif),)
        db_conn.commit()
        db_conn.close()

    def send_notif(self, email, headers, streams):
        text = """
        The following streams have exceeded the latency threshold:
        {table}"""

        html = """
        <html><body><p>The following streams have exceeded the latency threshold:</p>
        {table}
        </body></html>"""

        text = text.format(table=tabulate(streams, headers, tablefmt="pretty"))
        html = html.format(table=tabulate(streams, headers, tablefmt="html"))

        smtpObj = smtplib.SMTP('smtp.jpl.nasa.gov', 25)

        message = MIMEMultipart("alternative", None, [MIMEText(text), MIMEText(html,'html')])

        message['Subject'] = "Latency Alert"
        message['From'] = 'donotreply@vision.jpl.nasa.gov'
        message['To'] = email

        sender = 'donotreply@vision.jpl.nasa.gov'
        recipients = email

        try:
            smtpObj.sendmail(sender, recipients, message.as_string())         
        except:
            self.logger.warning("Error: unable to send email")

    def __generate_filter_query(
        self,
        start_date,
        end_date,
        st_id: Optional[str] = None,
        sc_id: Optional[str] = None,
        cap_or_dlv: Optional[str] = None,
        data_route: Optional[str] = None,
        dss: Optional[str] = None,
        pc_id: Optional[str] = None,
        vc_id: Optional[str] = None,
        vs_id: Optional[str] = None,
        dl_band: Optional[str] = None,
        trk_channel: Optional[str] = None,
        trk_type: Optional[str] = None,
        trk_subtype: Optional[str] = None,
    ):
        tlm_query = "SELECT m.acct_id, s.scId, s.msgSrc, s.dssId, s.equipId, s.vsId, s.vcId, s.pcId, \
                     s.dlBand, s.dataType, s.dataRoute, s.dataStartTime, DATE_FORMAT(m.msgTime, '%Y-%m-%dT%H:%i:%s'), m.msgType, s.sessionId, \
                     m.minLatency, m.avgLatency, m.maxLatency, m.bitRate, m.recordCount, s.notif\
                     FROM tlm_stream_data_table s \
                     INNER JOIN tlm_metrics_data_table m ON s.stream_id = m.stream_id \
                     WHERE m.msgTime >= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s') AND m.msgTime <= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s')"
        trk_query = "SELECT m.acct_id, s.scId, s.msgSrc, s.dssId, s.trkType, s.trkSubType, s.trkChanNum, \
                     s.dataRoute, s.dataStartTime, DATE_FORMAT(m.msgTime, '%Y-%m-%dT%H:%i:%s'), m.msgType, s.sessionId, \
                     m.minLatency, m.avgLatency, m.maxLatency, m.bitRate, m.recordCount, s.notif\
                     FROM trk_stream_data_table s \
                     INNER JOIN trk_metrics_data_table m ON s.stream_id = m.stream_id \
                     WHERE m.msgTime >= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s') AND m.msgTime <= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s')"
        start_date = start_date.split('T')[0] + 'T00:00:00'
        end_date = end_date.split('T')[0] + 'T23:59:59'
        tlm_params = [start_date, end_date]
        trk_params = [start_date, end_date]
        if st_id:
            tlm_query += " AND s.msgSrc LIKE ?"
            trk_query += " AND s.msgSrc LIKE ?"
            tlm_params.append('%'+st_id.lower()+'%')
            trk_params.append('%'+st_id.lower()+'%')
        if sc_id:
            tlm_query += " AND s.scId = ?"
            trk_query += " AND s.scId = ?"
            tlm_params.append(sc_id)
            trk_params.append(sc_id)
        if cap_or_dlv:
            if 'capture' in cap_or_dlv and 'delivery' not in cap_or_dlv:
                tlm_query += " AND m.msgType LIKE ?"
                trk_query += " AND m.msgType LIKE ?"
                tlm_params.append('%cap%')
                trk_params.append('%cap%')
            elif 'delivery' in cap_or_dlv and 'capture' not in cap_or_dlv:
                tlm_query += " AND m.msgType LIKE ?"
                trk_query += " AND m.msgType LIKE ?"
                tlm_params.append('%dlv%')
                trk_params.append('%dlv%')
        if data_route:
            tlm_query += " AND s.dataRoute IN (%s)" % ','.join('?'*len(data_route.split(',')))
            trk_query += " AND s.dataRoute IN (%s)" % ','.join('?'*len(data_route.split(',')))
            tlm_params.extend(data_route.split(','))
            trk_params.extend(data_route.split(','))
        if dss:
            tlm_query += " AND s.dssId = ?"
            trk_query += " AND s.dssId = ?"
            tlm_params.append(dss)
            trk_params.append(dss)
        if pc_id:
            tlm_query += " AND s.pcId = ?"
            tlm_params.append(pc_id)
        if vc_id:
            tlm_query += " AND s.vcId = ?"
            tlm_params.append(vc_id)
        if vs_id:
            tlm_query += " AND s.vsId = ?"
            tlm_params.append(vs_id)
        if dl_band:
            tlm_query += " AND s.dlBand = ?"
            tlm_params.append(dl_band.upper())
        if trk_channel:
            trk_query += " AND s.trkChanNum = ?"
            trk_params.append(trk_channel)
        if trk_type:
            trk_query += " AND s.trkType = ?"
            trk_params.append(trk_type)
        if trk_subtype:
            trk_query += " AND s.trkSubType = ?"
            trk_params.append(trk_subtype.upper())
        tlm_query += " ORDER BY m.msgTime"
        trk_query += " ORDER BY m.msgTime"
        return tlm_query, trk_query, tlm_params, trk_params

    def __update_series_data(self, series_data, lat_rate_data, msg_time):
        # convert timestamp from seconds to milliseconds
        timestamp = timegm(datetime.strptime(msg_time, '%Y-%m-%dT%H:%M:%S').timetuple()) * 1000

        for idx, val in enumerate(lat_rate_data):
            telem_type = telem_types[idx]
            datum = {'msg_time': timestamp, 'telem_type': telem_type, 'data': float(val)}
            series_data[telem_type].append(datum)

    def get_filtered_streams(
        self,
        start_date,
        end_date,
        st_id: Optional[str] = None,
        sc_id: Optional[str] = None,
        stream_type: Optional[str] = None,
        cap_or_dlv: Optional[str] = None,
        data_route: Optional[str] = None,
        dss: Optional[str] = None,
        pc_id: Optional[str] = None,
        vc_id: Optional[str] = None,
        vs_id: Optional[str] = None,
        dl_band: Optional[str] = None,
        trk_channel: Optional[str] = None,
        trk_type: Optional[str] = None,
        trk_subtype: Optional[str] = None,
    ):
        """
        Fetch filtered stream data from MariaDB tlm_stream_data_table, tlm_metrics_data_table, trk_stream_data_table, and trk_metrics_data_table
        selected columns from tlm_query:
        ['acct_id', 'scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount', 'notif']
        selected columns from trk_query:
        ['acct_id', 'scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount', 'notif']
        tlm streamId:
        'tlm.<scId>.<msgSrc>.<dssId>.<equipId>.<vsId>.<vcId>.<pcId>.<dlBand>.<dataType>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        trk streamId:
        'trk.<scId>.<msgSrc>.<dssId>.<trkType>.<trkSubType>.<trkChanNum>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        tlm_query, trk_query, tlm_params, trk_params = self.__generate_filter_query(
            start_date,
            end_date,
            st_id = st_id,
            sc_id = sc_id,
            cap_or_dlv = cap_or_dlv,
            data_route = data_route,
            dss = dss,
            pc_id = pc_id,
            vc_id = vc_id,
            vs_id = vs_id,
            dl_band = dl_band,
            trk_channel = trk_channel,
            trk_type = trk_type,
            trk_subtype = trk_subtype,
        )
        streams_dict = {}
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        if not stream_type or 'telemetry' in stream_type:
            cursor.execute(tlm_query, tlm_params)
            for row in cursor.fetchall():
                row = tuple(str(item) if item is not None else None for item in row)
                stream_info = self.__parse_stream_info(row, 'telemetry')
                if not stream_info['stream_id'] in streams_dict:
                    stream_info['data'] = {
                        'min_latency': [],
                        'avg_latency': [],
                        'max_latency': [],
                        'bit_rate': [],
                        'record_count': [],
                    }
                    streams_dict[stream_info['stream_id']] = stream_info
                self.__update_series_data(streams_dict[stream_info['stream_id']]['data'], [row[-6], row[-5], row[-4], row[-3], row[-2]], row[12])
        if not stream_type or 'tracking' in stream_type:
            cursor.execute(trk_query, trk_params)
            for row in cursor.fetchall():
                row = tuple(str(item) if item is not None else None for item in row)
                stream_info = self.__parse_stream_info(row, 'tracking')
                if not stream_info['stream_id'] in streams_dict:
                    stream_info['data'] = {
                        'min_latency': [],
                        'avg_latency': [],
                        'max_latency': [],
                        'bit_rate': [],
                        'record_count': [],
                    }
                    streams_dict[stream_info['stream_id']] = stream_info
                self.__update_series_data(streams_dict[stream_info['stream_id']]['data'], [row[-6], row[-5], row[-4], row[-3], row[-2]], row[9])
        db_conn.close()
        return list(streams_dict.values())