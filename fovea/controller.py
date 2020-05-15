import re
import json
import math
import random
import config
import splunklib.client as client
import splunklib.results as results
from splunklib.binding import AuthenticationError
import logging
import sys

from time import sleep, monotonic, time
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
                password=cred['pass']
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

    def update_sc_list(self):
        self.logger.debug('Querying spacecraft list...')
        search_query = "search index=dsn_dcd earliest=-30d | " \
            + "stats values(scId) as scId by msgSrc"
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
            if job['isDone'] == '1':
                break
        for result in results.ResultsReader(job.results()):
            stid = re.sub(r'.*\@', '', result['msgSrc'])
            self.update_station_data(stid, 'scid', result['scId'])
            self.logger.info("Updated data for station '%s'." % stid)
        job.cancel()
