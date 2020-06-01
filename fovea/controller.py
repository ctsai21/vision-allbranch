import re
import json
import math
import random
import urllib
import config
import splunklib.client as client
import splunklib.results as results
from splunklib.binding import AuthenticationError
import logging
import sys

from time import sleep, monotonic, time, mktime
from datetime import datetime
from getpass import getpass
from model import FoveaModel

class FoveaController:
    """
    Application controller
    """
    def __init__(self):
        self.shutting_down = False
        self.stop_flags = {}
        self.subscriptions = {}
        self.logger = logging.getLogger('fovea.controller')
        self.connect_service()
        self.model = FoveaModel()

    def shutdown(self):
        self.logger.debug('Shutting down controller...')
        self.shutting_down = True

    def __get_credentials(self):
        """
        Get Splunk application credentials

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
        Connect to Splunk host and update 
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
        self.connected = successful
        return successful

    async def broadcast(self, channel, data):
        """
        Broadcast data on a particular channel
        """
        if channel in self.subscriptions:
            for web_socket in self.subscriptions[channel]:
                await web_socket.send_json({
                    "channel": channel,
                    "data": data
                })

    async def broadcast_streams(self, stream_list):
        for stream_id in stream_list:
            await self.broadcast(stream_id, self.model.streams_dict[stream_id])

    def add_subscription(self, web_socket, channel):
        """
        Subscribe a socket to specified channel.
        """
        if not channel in self.subscriptions:
            self.subscriptions[channel] = [web_socket]
        else:
            if not web_socket in self.subscriptions[channel]:
                self.subscriptions[channel].append(web_socket)
        self.logger.info("New subscriber added to %s (%d)." % (
            channel, len(self.subscriptions[channel])))

    def remove_subscription(self, web_socket, channel):
        """
        Unsubscribe a socket from specified channel.
        """
        if channel in self.subscriptions:
            if web_socket in self.subscriptions[channel]:
                self.subscriptions[channel].remove(web_socket)
                print("Removed from %s (%d)." % (
                    channel, len(self.subscriptions[channel])))

    async def add_rt_data(self, scid, datum):
        """
        Add datum to a spacecraft's real-time channel.
        """
        channel_key = scid + '.rt'
        self.model.channel_data[channel_key].append(datum)
        await self.broadcast(channel_key, datum)

    async def add_telem_data(self, scid, datum):
        """
        Add datum to a spacecraft's telem channel.
        """
        channel_key = scid + '.telem'
        self.model.channel_data[channel_key].append(datum)
        await self.broadcast(channel_key, datum)

    def update_station_data(self, stid, key, datum):
        if stid not in self.model.stations_dict:
            self.model.stations_dict[stid] = {}
        self.model.stations_dict[stid][key] = datum

    async def send_sc_list(self, web_socket, stid):
        """Send list of spacecraft connected to station"""
        if stid in self.model.stations_dict:
            await web_socket.send_json(self.model.stations_dict[stid].keys())

    async def update_sc(self, scid):
        """Add data to spacecraft"""
        t = monotonic()
        t2 = time()
        y = 2*math.sin(t/10) + random.uniform(-1, 1)
        y2 = 2*math.cos(t/10) + random.uniform(-1, 1)
        await self.add_rt_data(scid, [t2, y])
        await self.add_telem_data(scid, [t2, y2])
        self.logger.info("Added data to spacecraft '%s'." % (scid))

    async def update_sc_data(self):
        for spacecraft in self.model.spacecrafts:
            sleep(config.DATA_GEN_SEPARATION)
            await self.update_sc(spacecraft['id'])

    def udpate_stream_data(self, stream_id, stream_data):
        data_keys = ['min_latency', 'avg_latency', 'max_latency', 'bit_rate', 'record_count']
        lat_rate_data = \
            [tlm_item.strip() for tlm_item in stream_data['MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount'].split(',')]
        timestamp = mktime(datetime.strptime(stream_data['msgTime'], '%Y-%m-%dT%H:%M:%S').timetuple())
        if stream_id not in self.model.streams_dict:
            self.model.streams_dict[stream_id] = {}
        for idx, val in enumerate(lat_rate_data):
            key = data_keys[idx]
            datum = {'msg_time': timestamp, 'data': val}
            if key not in self.model.streams_dict[stream_id]:
                self.model.streams_dict[stream_id][key] = [datum]
            else:
                duplicate = False
                for model_datum in self.model.streams_dict[stream_id][key]:
                    if timestamp == model_datum['msg_time']:
                        duplicate = True
                        break
                if not duplicate:
                    self.model.streams_dict[stream_id][key].append(datum)

    def update_sc_list(self):
        self.logger.debug('Querying spacecraft list...')
        search_query = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log earliest=-24h' \
            + ' | stats values(scId) as scId by msgSrc'
        job = self.service.jobs.create(search_query, exec_mode="normal")
        self.logger.debug(f'Waiting for job {job.name} to finish...')
        while True:
            while not job.is_ready():
                if self.shutting_down:
                    self.logger.debug(f'Aborting job {job.name}...')
                    job.cancel()
                    self.logger.debug(f'Job {job.name} cancelled. Exiting...')
                    sys.exit(0)
                sleep(2)
            if job['isDone'] == '1' or job['isFailed'] == '1':
                self.logger.debug(f'Job {job.name} finished')
                break
        if job['isDone'] == '1':
            for result in results.ResultsReader(job.results()):
                stid = re.sub(r'.*\@', '', result['msgSrc']).lower()
                self.update_station_data(stid, 'scid', result['scId'])
                self.logger.info("Updated data for station '%s'." % stid)
        job.cancel()

    async def update_tlm_stream_data(self):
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
        job = self.service.jobs.create(search_query, exec_mode="normal")
        self.logger.debug(f'Waiting for job {job.name} to finish...')
        while True:
            while not job.is_ready():
                if self.shutting_down:
                    self.logger.debug(f'Aborting job {job.name}...')
                    job.cancel()
                    self.logger.debug(f'Job {job.name} cancelled. Exiting...')
                    sys.exit(0)
                sleep(2)
            if job['isDone'] == '1' or job['isFailed'] == '1':
                self.logger.debug(f'Job {job.name} finished')
                break
            sleep(2)
        if job['isDone'] == '1':
            broadcast_list = []
            self.model.tlm_stream_ids_dict = {}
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
                broadcast_list.append(stream_id)
                if st_sc_id in self.model.tlm_stream_ids_dict:
                    self.model.tlm_stream_ids_dict[st_sc_id].append(stream_id)
                else:
                    self.model.tlm_stream_ids_dict[st_sc_id] = [stream_id]
                if 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' in result:
                    self.udpate_stream_data(stream_id, result)
                self.logger.info("Updated data for tlm stream ID '%s'." % stream_id)
            await self.broadcast_streams(list(set(broadcast_list)))
            job.cancel() 

    async def update_trk_stream_data(self):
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
        job = self.service.jobs.create(search_query, exec_mode="normal")
        self.logger.debug(f'Waiting for job {job.name} to finish...')
        while True:
            while not job.is_ready():
                if self.shutting_down:
                    self.logger.debug(f'Aborting job {job.name}...')
                    job.cancel()
                    self.logger.debug(f'Job {job.name} cancelled. Exiting...')
                    sys.exit(0)
                sleep(2)
            if job['isDone'] == '1' or job['isFailed'] == '1':
                self.logger.debug(f'Job {job.name} finished')
                break
            sleep(2)
        if job['isDone'] == '1':
            broadcast_list = []
            self.model.trk_stream_ids_dict = {}
            for result in results.ResultsReader(job.results()):
                st_sc_id = '.'.join((re.sub(r'.*\@', '', result['msgSrc']), result['scId']))
                stream_id = '.'.join((
                    result['scId'],
                    result['msgSrc'],
                    result['dssId'],
                    result['trkType'],
                    result['trkSubType'],
                    result['trkChanNum']
                ))
                broadcast_list.append(stream_id)
                if st_sc_id in self.model.trk_stream_ids_dict:
                    self.model.trk_stream_ids_dict[st_sc_id].append(stream_id)
                elif stream_id not in self.model.trk_stream_ids_dict[st_sc_id]:
                    self.model.trk_stream_ids_dict[st_sc_id] = [stream_id]
                if 'MinLatency/AvgLatency/MaxLatency/BitRate/RecordCount' in result:
                    self.udpate_stream_data(stream_id, result)
                self.logger.info("Updated data for track stream ID '%s'." % stream_id)
            await self.broadcast_streams(list(set(broadcast_list)))
            job.cancel()
