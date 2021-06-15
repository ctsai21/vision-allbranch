import os
import re
import sys
import json
import logging
import mariadb
import copy

from time import sleep
from getpass import getpass
from calendar import timegm
from datetime import datetime, timedelta
from typing import Dict, List, Callable, Optional, Awaitable

import splunklib.client as client
from splunklib.binding import AuthenticationError

import config
import schema
from spacecraft import Spacecraft
from station import Station

from threading import Event
from splunk_thread import SplunkThread

telem_types = ['min_latency', 'avg_latency', 'max_latency', 'bit_rate', 'record_count']
def_latency = {'hsf': {'latency': 0, 'timestamp': 0},
               'hrll': {'latency': 0, 'timestamp': 0},
               'expedited': {'latency': 0, 'timestamp': 0},
               'cfdp': {'latency': 0, 'timestamp': 0},
               'complete': {'latency': 0, 'timestamp': 0},
               'offline': {'latency': 0, 'timestamp': 0}}
# 45 min stream inactivity window
inactive_window = '0:45:0'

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
        self.station_latency_dict = {}
        self.temp_station_latency_dict = {}
        self.station_latency_only_dict = {}
        self.shutting_down = False
        self.logger = logging.getLogger('fovea.model')
        self.__initialize_model()
        self.worker = None
        self.flag = None
        self.tlm_timestamp = None
        self.trk_timestamp = None
        self.db_cred = self.__get_db_credentials()

    def __initialize_model(self):
        for station in self.__load_stations():
            self.stations_dict[station.id] = station
        for spacecraft in self.__load_spacecrafts():
            self.spacecrafts_dict[spacecraft.id] = spacecraft
            self.__initialize_channel_data(spacecraft.id)
            for station_id in spacecraft.station:
                self.stations_dict[station_id].add_scid(spacecraft['id'])
            self.spacecrafts_dict[spacecraft.id] = spacecraft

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
            self.logger.warning('Splunk credentials not found.')
            cred['user'] = config.SPLUNK_USER
            cred['pass'] = getpass(
                f"Enter password for Splunk user '{config.SPLUNK_USER}':\t")
        return cred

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
        db_conn = mariadb.connect(
            user=self.db_cred['user'],
            password=self.db_cred['pass'],
            host=config.DB_HOST,
            port=config.DB_PORT,
        )
        return db_conn

    def connect_service(self) -> bool:
        """
        Connect to Splunk host and update connected status.
        """
        cred = self.__get_splunk_credentials()
        successful = True
        try:
            self.service = client.connect(
                host=config.SPLUNK_HOST,
                port=config.SPLUNK_PORT,
                username=cred['user'],
                password=cred['pass'],
                app=config.SPLUNK_APP
            )
        except AuthenticationError:
            self.logger.error(f'Splunk authentication error.')
            successful = False
        return successful

    def shutdown(self):
        """
        Set shutdown flag.
        Stop any jobs in progress.
        """
        self.logger.debug('Shutting down model...')
        self.flag.set()
        self.shutting_down = True

    def start_worker(self):
        self.flag = Event()
        self.worker = SplunkThread(self.flag, self.service)
        self.worker.daemon = True
        self.worker.start()
        sleep(1)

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

    def update_station(self, stid, key, datum):
        if stid not in self.stations_dict:
            self.stations_dict[stid] = Station(id=stid)
        if key == 'scid':
            self.stations_dict[stid].update_scid_list(datum)
        elif key == 'latency':
            self.stations_dict[stid].update_latency(datum)

    async def update_stream(self, stream_id, lat_rate_data, msg_time, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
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

    def update_station_latency(self, stid, latency, data_route, timestamp):
        if stid in self.temp_station_latency_dict:
            station_latency = self.temp_station_latency_dict[stid]
        else:
            station_latency = copy.deepcopy(def_latency)
        if float(latency) > station_latency[data_route]['latency']:
            station_latency[data_route]['latency'] = float(latency)
            station_latency[data_route]['timestamp'] = timestamp
            self.temp_station_latency_dict[stid] = copy.deepcopy(station_latency)

    def merge_station_latency(self):
        """
        Merge temporary station latency dictionary with the master station latency dictionary.

        First, if stid does not exist in the master dictionary, simply copy that stid over.

        Otherwise, check if latency is greater, or if the current value is too old (2min), and overwrite if either are true.
        """
        for stid, stid_dict in self.temp_station_latency_dict.items():
            if stid not in self.station_latency_dict:
                self.station_latency_dict[stid] = copy.deepcopy(stid_dict)
                continue
            for data_route, route_dict in stid_dict.items():
                if route_dict['latency'] == 0:
                    continue
                if self.station_latency_dict[stid][data_route]['timestamp'] == 0:
                    self.station_latency_dict[stid][data_route] = copy.deepcopy(route_dict)
                    continue
                if route_dict['latency'] > self.station_latency_dict[stid][data_route]['latency']:
                    self.station_latency_dict[stid][data_route] = copy.deepcopy(route_dict)
                elif datetime.strptime(self.station_latency_dict[stid][data_route]['timestamp'], '%Y-%m-%dT%H:%M:%S') < datetime.utcnow() - timedelta(minutes=2):
                    self.station_latency_dict[stid][data_route] = copy.deepcopy(route_dict)

        self.temp_station_latency_dict = {}
        # Copy latencies to smaller dictionary to match station format
        for stid, stid_dict in self.station_latency_dict.items():
            self.station_latency_only_dict[stid] = {}
            for data_route, route_dict in stid_dict.items():
                self.station_latency_only_dict[stid][data_route] = route_dict['latency']

    def push_station_latency(self):
        self.merge_station_latency()
        for stid, stid_dict in self.station_latency_only_dict.items():
            self.update_station(stid, 'latency', stid_dict)

    def update_sc_list(self):
        """
        Fetch data from MariaDB st_sc_data_table and post-process it.
        """
        self.logger.debug('Querying spacecraft list...')
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        cursor.execute("SELECT * FROM st_sc_list_table")
        for row in cursor.fetchall():
            msgsrc = row[0]
            scids = row[1].split(',')
            stid = re.sub(r'.*\@', '', msgsrc).lower()
            self.update_station(stid, 'scid', scids)
            for scid in scids:
                if scid not in self.spacecrafts_dict:
                    self.spacecrafts_dict[scid] = Spacecraft(id=scid, name=f'spacecraft{scid}')
                self.spacecrafts_dict[scid].add_station(stid)
            self.logger.info(f'Updated spacecraft list for station {stid}.')
        db_conn.close()

    def clear_sc_streams(self):
        """
        Remove streams associated with all spacecraft
        """
        for scid, sc in self.spacecrafts_dict.items():
            sc.remove_all_streams()
            self.spacecrafts_dict[scid] = sc

    def clear_latency(self):
        """
        Clear latency dictionaries. First, clear the temp dictionary. Then, clear out the old dictionary entries (5 min)
        """
        for key in self.temp_station_latency_dict.keys():
            self.temp_station_latency_dict[key] = copy.deepcopy(def_latency)

        for stid in self.station_latency_dict.keys():
            for data_route, route_dict in self.station_latency_dict[stid].items():
                if route_dict['timestamp'] == 0:
                    route_dict['latency'] = 0
                    continue
                if datetime.strptime(route_dict['timestamp'], '%Y-%m-%dT%H:%M:%S')  < datetime.utcnow() - timedelta(minutes=5):
                    self.station_latency_dict[stid][data_route]['latency'] = 0
                    self.station_latency_dict[stid][data_route]['timestamp'] = 0

    async def update_tlm_stream_data(self, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        """
        Fetch data from MariaDB tlm_stream_data_table and post-process it.

        tlm_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

        tlm streamId:
        'tlm.<scId>.<msgSrc>.<dssId>.<equipId>.<vsId>.<vcId>.<pcId>.<dlBand>.<dataType>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        self.logger.debug('Querying tlm stream list...')
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        cursor.execute(
            "SELECT * FROM tlm_stream_data_table \
            WHERE msgTime > SUBTIME(UTC_TIMESTAMP(), %s) \
            ORDER BY msgTime",
            (inactive_window, ),
        )
        self.tlm_stream_ids_dict = {}
        for row in cursor.fetchall():
            if not self.tlm_timestamp:
                self.tlm_timestamp = row[-3]
            stid = re.sub(r'.*\@', '', row[1]).lower()
            stream_id = '.'.join((
                'tlm', row[0], row[1], row[2], row[3], row[4],
                row[5], row[6], row[7], row[8], row[9],
                row[10].rsplit('.', 1)[0], row[12], row[13]
            )).lower()
            stream_info = {
                'stream_id': stream_id,
                'stream_type': 'telemetry',
                'msg_type': row[12],
                'cap_or_dlv': 'capture' if 'cap' in row[12].lower() else 'delivery',
                'data_route': row[9],
                'sc_id': row[0],
                'msg_src': row[1],
                'dss_id': row[2],
                'session_id': row[13],
                'start_time': row[10],
                'equip_id': row[3],
                'vs_id': row[4],
                'vc_id': row[5],
                'pc_id': row[6],
                'dl_band': row[7],
                'data_type': row[8],
                'trk_type': None,
                'trk_subtype': None,
                'trk_chan_num': None
            }
            self.spacecrafts_dict[row[0]].add_stream(stream_info)
            msg_time = row[11]
            if msg_time > self.tlm_timestamp:
                await self.update_stream(stream_id, [row[-5], row[-4], row[-3], row[-2], row[-1]], msg_time, cb)
                self.update_station_latency(stid, row[-3], row[9], msg_time)
                self.logger.info(f'Updated data for telemetry stream ID {stream_id}.')
        cursor.execute("SELECT MAX(msgTime) FROM tlm_stream_data_table")
        self.tlm_timestamp = cursor.fetchone()[0]
        self.push_station_latency()
        db_conn.close()

    async def update_trk_stream_data(self, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        """
        Fetch data from MariaDB trk_stream_data_table and post-process it.

        trk_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

        trk streamId:
        'trk.<scId>.<msgSrc>.<dssId>.<trkType>.<trkSubType>.<trkChanNum>.<dataRoute>.<dataStartTime>.<msgType>.<sessionId>'
        """
        self.logger.debug('Querying tracking stream list...')
        db_conn = self.__get_db_connection()
        cursor = db_conn.cursor()
        cursor.execute("USE %s" % schema.DB_NAME)
        cursor.execute(
            "SELECT * FROM trk_stream_data_table \
            WHERE msgTime > SUBTIME(UTC_TIMESTAMP(), %s) \
            ORDER BY msgTime",
            (inactive_window, ),
        )
        self.trk_stream_ids_dict = {}
        for row in cursor.fetchall():
            if not self.trk_timestamp:
                self.trk_timestamp = row[-3]
            stid = re.sub(r'.*\@', '', row[1]).lower()
            stream_id = '.'.join((
                'trk', row[0], row[1], row[2], row[3], row[4],
                row[5], row[6], row[7].rsplit('.', 1)[0], row[9], row[10]
            )).lower()
            stream_info = {
                'stream_id': stream_id,
                'stream_type': 'tracking',
                'msg_type': row[9],
                'cap_or_dlv': 'capture' if 'cap' in row[9].lower() else 'delivery',
                'data_route': row[6],
                'sc_id': row[0],
                'msg_src': row[1],
                'dss_id': row[2],
                'session_id': row[10],
                'start_time': row[7],
                'equip_id': None,
                'vs_id': None,
                'vc_id': None,
                'pc_id': None,
                'dl_band': None,
                'data_type': None,
                'trk_type': row[3],
                'trk_subtype': row[4],
                'trk_chan_num': row[5]
            }
            self.spacecrafts_dict[row[0]].add_stream(stream_info)
            msg_time = row[8]
            if msg_time > self.trk_timestamp:
                await self.update_stream(stream_id, [row[-5], row[-4], row[-3], row[-2], row[-1]], msg_time, cb)
                self.update_station_latency(stid, row[-3], row[6], msg_time)
                self.logger.info(f'Updated data for tracking stream ID {stream_id}.')
        cursor.execute("SELECT MAX(msgTime) FROM trk_stream_data_table")
        self.trk_timestamp = cursor.fetchone()[0]
        self.push_station_latency()
        db_conn.close()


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
        tlm_query = "SELECT * FROM tlm_stream_data_table \
            WHERE msgTime >= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s') AND msgTime <= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s')"
        trk_query = "SELECT * FROM trk_stream_data_table \
            WHERE msgTime >= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s') AND msgTime <= DATE_FORMAT(?, '%Y-%m-%dT%H:%i:%s')"
        start_date = start_date.split('T')[0] + 'T00:00:00'
        end_date = end_date.split('T')[0] + 'T23:59:59'
        tlm_params = [start_date, end_date]
        trk_params = [start_date, end_date]
        if st_id:
            tlm_query += " AND msgSrc LIKE ?"
            trk_query += " AND msgSrc LIKE ?"
            tlm_params.append('%'+st_id.lower()+'%')
            trk_params.append('%'+st_id.lower()+'%')
        if sc_id:
            tlm_query += " AND scId = ?"
            trk_query += " AND scId = ?"
            tlm_params.append(sc_id)
            trk_params.append(sc_id)
        if cap_or_dlv:
            if 'capture' in cap_or_dlv and 'delivery' not in cap_or_dlv:
                tlm_query += " AND msgType LIKE ?"
                trk_query += " AND msgType LIKE ?"
                tlm_params.append('%cap%')
                trk_params.append('%cap%')
            elif 'delivery' in cap_or_dlv and 'capture' not in cap_or_dlv:
                tlm_query += " AND msgType LIKE ?"
                trk_query += " AND msgType LIKE ?"
                tlm_params.append('%dlv%')
                trk_params.append('%dlv%')
        if data_route:
            tlm_query += " AND dataRoute IN (%s)" % ','.join('?'*len(data_route.split(',')))
            trk_query += " AND dataRoute IN (%s)" % ','.join('?'*len(data_route.split(',')))
            tlm_params.extend(data_route.split(','))
            trk_params.extend(data_route.split(','))
        if dss:
            tlm_query += " AND dssId = ?"
            trk_query += " AND dssId = ?"
            tlm_params.append(dss)
            trk_params.append(dss)
        if pc_id:
            tlm_query += " AND pcId = ?"
            tlm_params.append(pc_id)
        if vc_id:
            tlm_query += " AND vcId = ?"
            tlm_params.append(vc_id)
        if vs_id:
            tlm_query += " AND vsId = ?"
            tlm_params.append(vs_id)
        if dl_band:
            tlm_query += " AND dlBand = ?"
            tlm_params.append(dl_band.upper())
        if trk_channel:
            trk_query += " AND trkChanNum = ?"
            trk_params.append(trk_channel)
        if trk_type:
            trk_query += " AND trkType = ?"
            trk_params.append(trk_type)
        if trk_subtype:
            trk_query += " AND trkSubType = ?"
            trk_params.append(trk_subtype.upper())
        tlm_query += " ORDER BY msgTime"
        trk_query += " ORDER BY msgTime"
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
        Fetch filtered stream data from MariaDB tlm_stream_data_table and trk_stream_data_table

        tlm_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
        'dataStartTime', 'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

        trk_stream_data_table columns:
        ['scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
        'msgTime', 'msgType', 'sessionId', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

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
                stream_id = '.'.join((
                    'tlm', row[0], row[1], row[2], row[3], row[4],
                    row[5], row[6], row[7], row[8], row[9],
                    row[10].rsplit('.', 1)[0], row[12], row[13]
                )).lower()
                if not stream_id in streams_dict:
                    streams_dict[stream_id] = {
                        'stream_id': stream_id,
                        'stream_type': 'telemetry',
                        'msg_type': row[12],
                        'cap_or_dlv': 'capture' if 'cap' in row[12].lower() else 'delivery',
                        'data_route': row[9],
                        'sc_id': row[0],
                        'msg_src': row[1],
                        'dss_id': row[2],
                        'session_id': row[13],
                        'start_time': row[10],
                        'equip_id': row[3],
                        'vs_id': row[4],
                        'vc_id': row[5],
                        'pc_id': row[6],
                        'dl_band': row[7],
                        'data_type': row[8],
                        'trk_type': None,
                        'trk_subtype': None,
                        'trk_chan_num': None,
                        'data': {
                            'min_latency': [],
                            'avg_latency': [],
                            'max_latency': [],
                            'bit_rate': [],
                            'record_count': [],
                        },
                    }
                self.__update_series_data(streams_dict[stream_id]['data'], [row[-5], row[-4], row[-3], row[-2], row[-1]], row[11])
        if not stream_type or 'tracking' in stream_type:
            cursor.execute(trk_query, trk_params)
            for row in cursor.fetchall():
                stream_id = '.'.join((
                    'trk', row[0], row[1], row[2], row[3], row[4],
                    row[5], row[6], row[7].rsplit('.', 1)[0], row[9], row[10]
                )).lower()
                if not stream_id in streams_dict:
                    streams_dict[stream_id] = {
                        'stream_id': stream_id,
                        'stream_type': 'tracking',
                        'msg_type': row[9],
                        'cap_or_dlv': 'capture' if 'cap' in row[9].lower() else 'delivery',
                        'data_route': row[6],
                        'sc_id': row[0],
                        'msg_src': row[1],
                        'dss_id': row[2],
                        'session_id': row[10],
                        'start_time': row[7],
                        'equip_id': None,
                        'vs_id': None,
                        'vc_id': None,
                        'pc_id': None,
                        'dl_band': None,
                        'data_type': None,
                        'trk_type': row[3],
                        'trk_subtype': row[4],
                        'trk_chan_num': row[5],
                        'data': {
                            'min_latency': [],
                            'avg_latency': [],
                            'max_latency': [],
                            'bit_rate': [],
                            'record_count': [],
                        },
                    }
                self.__update_series_data(streams_dict[stream_id]['data'], [row[-5], row[-4], row[-3], row[-2], row[-1]], row[8])
        db_conn.close()
        return list(streams_dict.values())
