import re
import sys
import json
import config
import logging

from datetime import datetime
from time import sleep, mktime
from getpass import getpass
from typing import Dict, List, Callable, Optional, Awaitable

import splunklib.client as client
import splunklib.results as results
from splunklib.binding import AuthenticationError, HTTPError

from spacecraft import Spacecraft
from station import Station

telem_types = ['min_latency', 'avg_latency', 'max_latency', 'bit_rate', 'record_count']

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
        self.unique_tlm_stream_ids = []
        self.unique_trk_stream_ids = []
        self.tlm_stream_ids_dict = {}
        self.trk_stream_ids_dict = {}
        self.tlm_station_latency_dict = {}
        self.trk_station_latency_dict = {}
        self.jobs_in_progress = {}
        self.shutting_down = False
        self.logger = logging.getLogger('fovea.model')
        self.__initialize_model()

    def __initialize_model(self):
        for station in self.__load_stations():
            self.stations_dict[station.id] = station
        for spacecraft in self.__load_spacecrafts():
            self.spacecrafts_dict[spacecraft.id] = spacecraft
            self.__initialize_channel_data(spacecraft.id)
            for station_id in spacecraft.station:
                self.stations_dict[station_id].add_scid(spacecraft['id'])
            self.spacecrafts_dict[spacecraft.id] = spacecraft

    def __get_credentials(self):
        """
        Get Splunk application credentials.

        Future implementation may use something like keyring to securely store
        the credentials. For now, the user has to enter the password.
        """
        cred = {}
        cred['user'] = config.SPLUNK_USER
        cred['pass'] = getpass(
            f"Enter password for Splunk user '{config.SPLUNK_USER}':\t")
        return cred

    def connect_service(self) -> bool:
        """
        Connect to Splunk host and update connected status.
        """
        cred = self.__get_credentials()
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
        self.shutting_down = True
        self.stop_jobs()

    def stop_jobs(self):
        self.logger.debug('Stopping search jobs in progress...')
        for query_type in self.jobs_in_progress:
            if self.jobs_in_progress[query_type]:
                try:
                    for job in self.service.jobs:
                        if self.jobs_in_progress[query_type] == job.content['sid']:
                            self.logger.debug(f'Found job ID {self.jobs_in_progress[query_type]}')
                            job.cancel()
                            break
                except HTTPError:
                    self.logger.debug(f'Job ID {self.jobs_in_progress[query_type]} not found.')
                self.jobs_in_progress[query_type] = None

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

    def do_query(self, query_type, search_query):
        job = self.service.jobs.create(search_query, exec_mode="normal")
        self.logger.debug(f'Waiting for search job {job.sid} to finish...')
        self.jobs_in_progress[query_type] = job.sid

    def do_saved_search(self, query_type, search_name):
        current_search = self.service.saved_searches[search_name]
        job = current_search.dispatch()
        self.logger.debug(f'Waiting for search job {job.sid} to finish...')
        self.jobs_in_progress[query_type] = job.sid

    def update_station(self, stid, key, datum):
        if stid not in self.stations_dict:
            self.stations_dict[stid] = Station(id=stid)
        if key == 'scid':
            self.stations_dict[stid].update_scid_list(datum)
        elif key == 'latency':
            self.stations_dict[stid].update_latency(datum)

    async def update_stream(self, stream_id, stream_data, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        lat_rate_data = \
            [tlm_item.strip() for tlm_item in stream_data['MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount'].split(',')]
        timestamp = mktime(datetime.strptime(stream_data['msgTime'], '%Y-%m-%dT%H:%M:%S').timetuple())
        if stream_id not in self.streams_dict:
            self.streams_dict[stream_id] = {}
        for idx, val in enumerate(lat_rate_data):
            telem_type = telem_types[idx]
            datum = {'msg_time': timestamp, 'telem_type': telem_type, 'data': float(val)}
            if telem_type not in self.streams_dict[stream_id]:
                self.streams_dict[stream_id][telem_type] = [datum]
                if cb is not None:
                    self.logger.debug(
                        f'Triggering callback for updating {stream_id}...')
                    await cb(stream_id, datum)
                else:
                    self.logger.debug(
                        f'No callback passed for updating {stream_id}...')
            else:
                duplicate = False
                for model_datum in self.streams_dict[stream_id][telem_type]:
                    if timestamp == model_datum['msg_time']:
                        duplicate = True
                        break
                if not duplicate:
                    datum_string = repr(datum)
                    self.logger.info(
                        f'New datum for {stream_id}: {datum_string}')
                    self.streams_dict[stream_id][telem_type].append(datum)
                    if cb is not None:
                        self.logger.debug(
                            f'Triggering callback for updating {stream_id}...')
                        await cb(stream_id, datum)
                    else:
                        self.logger.debug(
                            f'No callback passed for updating {stream_id}...')

    def update_station_latency(self, stid, stream_type, stream_data):
        lat_rate_data = \
            [tlm_item.strip() for tlm_item in stream_data['MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount'].split(',')]
        for idx, val in enumerate(lat_rate_data):
            if telem_types[idx] == 'max_latency':
                latency = val
                if stream_type == 'tlm' and stid in self.tlm_station_latency_dict:
                    station_latency = self.tlm_station_latency_dict[stid]
                elif stream_type == 'trk' and stid in self.trk_station_latency_dict:
                    station_latency = self.trk_station_latency_dict[stid]
                else:
                    station_latency = {'cfdp': 0, 'complete': 0, 'expedited': 0, 'hsf': 0}
                if float(latency) > station_latency[stream_data['dataRoute']]:
                    station_latency[stream_data['dataRoute']] = float(latency)
                if stream_type == 'tlm':
                    self.tlm_station_latency_dict[stid] = station_latency
                elif stream_type == 'trk':
                    self.trk_station_latency_dict[stid] = station_latency

    def merge_station_latency(self):
        merged_station_latency = {}
        for stid in self.tlm_station_latency_dict.keys():
            if stid in self.trk_station_latency_dict:
                for data_route in self.tlm_station_latency_dict[stid].keys():
                    if self.tlm_station_latency_dict[stid][data_route] < self.trk_station_latency_dict[stid][data_route]:
                        self.tlm_station_latency_dict[stid][data_route] = self.trk_station_latency_dict[stid][data_route]
            merged_station_latency[stid] = self.tlm_station_latency_dict[stid]
        for stid in self.trk_station_latency_dict.keys():
            if stid not in self.tlm_station_latency_dict:
                merged_station_latency[stid] = self.trk_station_latency_dict[stid]
        for stid in merged_station_latency.keys():
            self.update_station(stid, 'latency', merged_station_latency[stid])

    def update_sc_list(self):
        """
        Query spacecraft connected to each station and update station model data.
        """
        if 'sc_list' in self.jobs_in_progress and self.jobs_in_progress['sc_list']:
            for job in self.service.jobs:
                if self.jobs_in_progress['sc_list'] == job.content['sid']:
                    if job.content['isDone'] == '1':
                        for result in results.ResultsReader(job.results(count=0)):
                            stid = re.sub(r'.*\@', '', result['msgSrc']).lower()
                            self.update_station(stid, 'scid', result['scId'])
                            for scid in result['scId']:
                                if scid not in self.spacecrafts_dict:
                                    self.spacecrafts_dict[scid] = Spacecraft(id=scid, name=f'spacecraft{scid}')
                                self.spacecrafts_dict[scid].add_station(stid)
                            self.logger.info(f'Updated spacecraft list for station {stid}.')
                    if job.content['isDone'] == '1' or job.content['isFailed'] == '1':
                        job.cancel()
                        self.jobs_in_progress['sc_list'] = None
                    break
        else:
            self.logger.debug('Querying spacecraft list...')
            search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log earliest=-30m' \
                + ' | stats values(scId) as scId by msgSrc'
            self.do_query('sc_list', search_query)

    async def update_tlm_stream_data(self, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        """
        Query aggregate telemetry stream stats and update telemetry model data.
        """
        if 'tlm_stream' in self.jobs_in_progress and self.jobs_in_progress['tlm_stream']:
            for job in self.service.jobs:
                if self.jobs_in_progress['tlm_stream'] == job.content['sid']:
                    if job.content['isDone'] == '1':
                        unique_ids = []
                        self.tlm_stream_ids_dict = {}
                        for key in self.tlm_station_latency_dict.keys():
                            self.tlm_station_latency_dict[key] = {'cfdp': 0, 'complete': 0, 'expedited': 0, 'hsf': 0}
                        for result in list(results.ResultsReader(job.results(count=0))):
                            stid = re.sub(r'.*\@', '', result['msgSrc']).lower()
                            st_sc_id = '.'.join((stid, result['scId'])).lower()
                            stream_id = '.'.join((
                                result['scId'],
                                result['msgSrc'],
                                result['dssId'],
                                result['equipId'],
                                result['vsId'],
                                result['vcId'],
                                result['pcId']
                            )).lower()
                            unique_ids.append(stream_id)
                            self.spacecrafts_dict[result['scId']].add_stream(stream_id)
                            if st_sc_id not in self.tlm_stream_ids_dict:
                                self.tlm_stream_ids_dict[st_sc_id] = [stream_id]
                            elif stream_id not in self.tlm_stream_ids_dict[st_sc_id]:
                                self.tlm_stream_ids_dict[st_sc_id].append(stream_id)
                            if 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' in result:
                                await self.update_stream(stream_id, result, cb)
                                self.update_station_latency(stid, 'tlm', result)
                            self.logger.info(f'Updated data for telemetry stream ID {stream_id}.')
                        self.unique_tlm_stream_ids = list(set(unique_ids))
                        self.merge_station_latency()
                    if job.content['isDone'] == '1' or job.content['isFailed'] == '1':
                        job.cancel()
                        self.jobs_in_progress['tlm_stream'] = None
                    break
        else:
            self.logger.debug('Querying tlm stream list...')
            search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log earliest=-30m' \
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
            self.do_query('tlm_stream', search_query)

    async def update_trk_stream_data(self, cb: Optional[Callable[[str, dict], Awaitable[None]]] = None):
        """
        Query aggregate tracking stream stats and update tracking model data.
        """
        if 'trk_stream' in self.jobs_in_progress and self.jobs_in_progress['trk_stream']:
            for job in self.service.jobs:
                if self.jobs_in_progress['trk_stream'] == job.content['sid']:
                    if job.content['isDone'] == '1':
                        unique_ids = []
                        self.tlm_stream_ids_dict = {}
                        for key in self.trk_station_latency_dict.keys():
                            self.trk_station_latency_dict[key] = {'cfdp': 0, 'complete': 0, 'expedited': 0, 'hsf': 0}
                        for result in list(results.ResultsReader(job.results(count=0))):
                            stid = re.sub(r'.*\@', '', result['msgSrc']).lower()
                            st_sc_id = '.'.join((stid, result['scId'])).lower()
                            stream_id = '.'.join((
                                result['scId'],
                                result['msgSrc'],
                                result['dssId'],
                                result['trkType'],
                                result['trkSubType'],
                                result['trkChanNum']
                            )).lower()
                            unique_ids.append(stream_id)
                            self.spacecrafts_dict[result['scId']].add_stream(stream_id)
                            if st_sc_id not in self.tlm_stream_ids_dict:
                                self.tlm_stream_ids_dict[st_sc_id] = [stream_id]
                            elif stream_id not in self.tlm_stream_ids_dict[st_sc_id]:
                                self.tlm_stream_ids_dict[st_sc_id].append(stream_id)
                            if 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' in result:
                                await self.update_stream(stream_id, result, cb)
                                self.update_station_latency(stid, 'trk', result)
                            self.logger.info(f'Updated data for tracking stream ID {stream_id}.')
                        self.unique_tlm_stream_ids = list(set(unique_ids))
                        self.merge_station_latency()
                    if job.content['isDone'] == '1' or job.content['isFailed'] == '1':
                        job.cancel()
                        self.jobs_in_progress['trk_stream'] = None
                    break
        else:
            self.logger.debug('Querying tracking stream list...')
            search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log earliest=-30m' \
                + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
                + ' | where !like(msgType,"%End") and like(msgType,"trk%Series")' \
                + ' | eval EndTime = strptime(trim(replace(seriesEndTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
                + ' | eval StartTime = strptime(trim(replace(seriesStartTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
                + ' | eval seriesInterval=EndTime-StartTime' \
                + ' | eval bitRate=(seriesBytes*8)/seriesInterval' \
                + ' | eval MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount=' \
                + 'seriesMinLatency+","+seriesAvgLatency+","+seriesMaxLatency+","+bitRate+","+seriesSfduCount' \
                + ' | table scId msgSrc dssId trkType trkSubType trkChanNum dataStartTime msgTime msgType MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' \
                + ' | dedup scId msgSrc dssId trkType trkSubType trkChanNum dataStartTime msgTime' \
                + ' | where like(scId,"%") and like(msgSrc,"%")' \
                + ' | sort msgTime'
            self.do_query('trk_stream', search_query)
