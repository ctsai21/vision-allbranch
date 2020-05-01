import json
import config
import splunklib.client as client

from time import sleep
from getpass import getpass
from threading import Event
from model import FoveaModel
from spacecraft import SpacecraftThread
from spacecraft_list import SpacecraftListThread

class FoveaController:
    """
    Application controller
    """
    def __init__(self):
        self.workers = {}
        self.stop_flags = {}
        self.subscriptions = {}
        self.connect_service()
        self.model = FoveaModel()
        self.start_workers()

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

    def connect_service(self):
        """Connect to Splunk host"""
        cred = self.__get_credentials()
        self.service = client.connect(
            host=config.SPLUNK_HOST,
            port=config.SPLUNK_PORT,
            username=cred['user'],
            password=cred['pass']
        )

    def start_workers(self):
        """
        Start fetching spacecraft list.
        Start pumping fake spacecraft data.
        """
        self.start_worker('sclist')
        for spacecraft in self.model.spacecrafts:
            sleep(config.THREAD_SEPARATION)
            self.start_worker('sc', scid=spacecraft['id'])

    def start_worker(self, w_type, **kwargs):
        """
        Start worker to fetch spacecraft list or generate data for spacecraft
        """
        if w_type == 'sclist':
            self.stop_flags[w_type] = Event()
            self.workers[w_type] = SpacecraftListThread(
                event=self.stop_flags[w_type],
                service=self.service,
                thread_interval=config.THREAD_INTERVAL,
                controller=self
            )
            print("Starting '%s' worker..." % (w_type))
            self.workers[w_type].start()
        elif w_type == 'sc':
            self.stop_flags[kwargs['scid']] = Event()
            self.workers[kwargs['scid']] = SpacecraftThread(
                event=self.stop_flags[kwargs['scid']],
                scid=kwargs['scid'],
                thread_interval=config.THREAD_INTERVAL,
                controller=self
            )
            print("Starting '%s' worker..." % (kwargs['scid']))
            self.workers[kwargs['scid']].start()


    def interrupt(self):
        """Terminate all threads on termination"""
        for key in self.workers:
            print("Cancelling '%s' thread..." % (key))
            self.stop_flags[key].set()

    def broadcast(self, channel, data):
        """
        Broadcast data on a particular channel
        """
        if channel in self.subscriptions:
            for web_socket in self.subscriptions[channel]:
                self.send_json(web_socket, {
                    "channel": channel,
                    "data": data
                })

    def send_json(self, web_socket, data):
        """Encode data as JSON before sending over websocket"""
        # if not web_socket.closed:
        #     web_socket.send(json.dumps(data))
        # else:
        #     if isinstance(data, dict):
        #         self.remove_subscription(web_socket, data['channel'])
        #     print("Unabled to send %s because socket is closed." % (repr(data)))
        web_socket.send_text(json.dumps(data))


    def add_subscription(self, web_socket, channel):
        """
        Subscribe a socket to specified channel.
        """
        if not channel in self.subscriptions:
            self.subscriptions[channel] = [web_socket]
        else:
            if not web_socket in self.subscriptions[channel]:
                self.subscriptions[channel].append(web_socket)
        print("New subscriber added to %s (%d)." % (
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

    def add_rt_data(self, scid, datum):
        """
        Add datum to a spacecraft's real-time channel.
        """
        channel_key = scid + '.rt'
        self.model.channel_data[channel_key].append(datum)
        self.broadcast(channel_key, datum)

    def add_telem_data(self, scid, datum):
        """
        Add datum to a spacecraft's telem channel.
        """
        channel_key = scid + '.telem'
        self.model.channel_data[channel_key].append(datum)
        self.broadcast(channel_key, datum)

    def update_station_data(self, stid, key, datum):
        if stid not in self.model.stations_dict:
            self.model.stations_dict[stid] = {}
        self.model.stations_dict[stid][key] = datum

    def send_sc_list(self, web_socket, stid):
        """Send list of spacecraft connected to station"""
        if stid in self.model.stations_dict:
            self.send_json(web_socket, self.model.stations_dict[stid].keys())
