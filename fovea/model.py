import re
import sys
import json
import config
import logging

from datetime import datetime
from time import sleep, mktime
from getpass import getpass

import splunklib.client as client
import splunklib.results as results
from splunklib.binding import AuthenticationError, HTTPError

class FoveaModel:
    """
    Application model
    """
    def __init__(self):
        with open(config.CHANNELS_JSON_PATH) as json_file:
            self.channels = json.load(json_file)
        self.channel_data = {}
        self.spacecrafts = None
        self.stations_dict = None
        self.spacecrafts_dict = {}
        self.streams_dict = {}
        self.unique_tlm_stream_ids = []
        self.unique_trk_stream_ids = []
        self.tlm_stream_ids_dict = {}
        self.trk_stream_ids_dict = {}
        self.jobs_in_progress = {}
        self.shutting_down = False
        self.logger = logging.getLogger('fovea.model')
        self.__initialize_model()

    def __initialize_model(self):
        stations_dict = {station['id']: station for station in self.__load_stations()}
        self.spacecrafts = self.__load_spacecrafts()
        for spacecraft in self.spacecrafts:
            self.__initialize_channel_data(spacecraft['id'])
            if 'station' in spacecraft:
                for station_id in spacecraft['station']:
                    stations_dict[station_id]['spacecraft'].append(spacecraft)
            self.spacecrafts_dict[spacecraft['id']] = spacecraft
        self.stations_dict = stations_dict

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
    def __load_stations():
        """
        Load stations data from JSON file.
        """
        with open(config.STATIONS_JSON_PATH) as json_file:
            return [dict(station, spacecraft=[]) for station in json.load(json_file)]

    @staticmethod
    def __load_spacecrafts():
        """
        Load spacecrafts data from JSON file.
        """
        with open(config.SPACECRAFT_JSON_PATH) as json_file:
            return json.load(json_file)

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
            self.stations_dict[stid] = {}
        self.stations_dict[stid][key] = datum

    def update_stream(self, stream_id, stream_data):
        data_keys = ['min_latency', 'avg_latency', 'max_latency', 'bit_rate', 'record_count']
        lat_rate_data = \
            [tlm_item.strip() for tlm_item in stream_data['MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount'].split(',')]
        timestamp = mktime(datetime.strptime(stream_data['msgTime'], '%Y-%m-%dT%H:%M:%S').timetuple())
        if stream_id not in self.streams_dict:
            self.streams_dict[stream_id] = {}
        for idx, val in enumerate(lat_rate_data):
            key = data_keys[idx]
            datum = {'msg_time': timestamp, 'data': val}
            if key not in self.streams_dict[stream_id]:
                self.streams_dict[stream_id][key] = [datum]
            else:
                duplicate = False
                for model_datum in self.streams_dict[stream_id][key]:
                    if timestamp == model_datum['msg_time']:
                        duplicate = True
                        break
                if not duplicate:
                    self.streams_dict[stream_id][key].append(datum)

    def update_sc_list(self):
        """
        Query spacecraft connected to each station and update station model data.
        """
        if 'sc_list' in self.jobs_in_progress and self.jobs_in_progress['sc_list']:
            for job in self.service.jobs:
                if self.jobs_in_progress['sc_list'] == job.content['sid']:
                    if job.content['isDone'] == '1':
                        for result in results.ResultsReader(job.results()):
                            stid = re.sub(r'.*\@', '', result['msgSrc']).lower()
                            self.update_station(stid, 'scid', result['scId'])
                            self.logger.info(f'Updated spacecraft list for station {stid}.')
                    if job.content['isDone'] == '1' or job.content['isFailed'] == '1':
                        job.cancel()
                        self.jobs_in_progress['sc_list'] = None
                    break
        else:
            self.logger.debug('Querying spacecraft list...')
            search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log earliest=-24h' \
                + ' | stats values(scId) as scId by msgSrc'
            self.do_query('sc_list', search_query)

    def update_tlm_stream_data(self):
        """
        Query aggregate telemetry stream stats and update telemetry model data.
        """
        if 'tlm_stream' in self.jobs_in_progress and self.jobs_in_progress['tlm_stream']:
            for job in self.service.jobs:
                if self.jobs_in_progress['tlm_stream'] == job.content['sid']:
                    if job.content['isDone'] == '1':
                        unique_ids = []
                        self.tlm_stream_ids_dict = {}
                        for result in results.ResultsReader(job.results()):
                            st_sc_id = '.'.join((re.sub(r'.*\@', '', result['msgSrc']), result['scId'])).lower()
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
                            if st_sc_id not in self.tlm_stream_ids_dict:
                                self.tlm_stream_ids_dict[st_sc_id] = [stream_id]
                            elif stream_id not in self.tlm_stream_ids_dict[st_sc_id]:
                                self.tlm_stream_ids_dict[st_sc_id].append(stream_id)
                            if 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' in result:
                                self.update_stream(stream_id, result)
                            self.logger.info(f'Updated data for telemetry stream ID {stream_id}.')
                        self.unique_tlm_stream_ids = list(set(unique_ids))
                    if job.content['isDone'] == '1' or job.content['isFailed'] == '1':
                        job.cancel()
                        self.jobs_in_progress['tlm_stream'] = None
                    break
        else:
            self.logger.debug('Querying tlm stream list...')
            search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log earliest=-24h' \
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
                + ' | where like(scId,"%") and like(msgSrc,"%")'
            self.do_query('tlm_stream', search_query)

    def update_trk_stream_data(self):
        """
        Query aggregate tracking stream stats and update tracking model data.
        """
        if 'trk_stream' in self.jobs_in_progress and self.jobs_in_progress['trk_stream']:
            for job in self.service.jobs:
                if self.jobs_in_progress['trk_stream'] == job.content['sid']:
                    if job.content['isDone'] == '1':
                        unique_ids = []
                        self.tlm_stream_ids_dict = {}
                        for result in results.ResultsReader(job.results()):
                            st_sc_id = '.'.join((re.sub(r'.*\@', '', result['msgSrc']), result['scId'])).lower()
                            stream_id = '.'.join((
                                result['scId'],
                                result['msgSrc'],
                                result['dssId'],
                                result['trkType'],
                                result['trkSubType'],
                                result['trkChanNum']
                            )).lower()
                            unique_ids.append(stream_id)
                            if st_sc_id not in self.tlm_stream_ids_dict:
                                self.tlm_stream_ids_dict[st_sc_id] = [stream_id]
                            elif stream_id not in self.tlm_stream_ids_dict[st_sc_id]:
                                self.tlm_stream_ids_dict[st_sc_id].append(stream_id)
                            if 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' in result:
                                self.update_stream(stream_id, result)
                            self.logger.info(f'Updated data for tracking stream ID {stream_id}.')
                        self.unique_tlm_stream_ids = list(set(unique_ids))
                    if job.content['isDone'] == '1' or job.content['isFailed'] == '1':
                        job.cancel()
                        self.jobs_in_progress['trk_stream'] = None
                    break
        else:
            self.logger.debug('Querying tracking stream list...')
            search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log earliest=-24h' \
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
                + ' | where like(scId,"%") and like(msgSrc,"%")'
            self.do_query('trk_stream', search_query)
