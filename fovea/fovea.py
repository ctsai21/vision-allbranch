"""
Fovea

Vision test server
"""

import json
import atexit
import math
import random
import re
# from pprint import pprint
from time import sleep, monotonic, time
from getpass import getpass
from flask import Flask
from flask_cors import CORS
from flask_sockets import Sockets
from threading import Thread, Event

import splunklib.client as client
import splunklib.results as results

STATIONS_JSON_PATH = "stations.json"
SPACECRAFT_JSON_PATH = "spacecraft.json"
CHANNELS_JSON_PATH = "channels.json"

app = Flask(__name__)
CORS(app)
sockets = Sockets(app)

THREAD_INTERVAL = 5.0
THREAD_SEPARATION = 0.5

SPLUNK_HOST = 'splunk.jpl.nasa.gov'
SPLUNK_PORT = 8089
SPLUNK_USER = 'dsn_dcd-application'


class FoveaModel:
    """
    Application model
    """
    def __init__(self):
        with open(CHANNELS_JSON_PATH) as json_file:
            self.channels = json.load(json_file)
        self.channel_data = {}
        self.spacecrafts = None
        self.stations_dict = None
        self.spacecrafts_dict = {}
        self.__initialize_model()

    def __initialize_model(self):
        stations_dict = {station['id']: station for station in self.__load_stations()}
        self.spacecrafts = self.__load_spacecrafts()
        for spacecraft in self.spacecrafts:
            self.__initialize_channel_data(spacecraft['id'])
            for station_id in spacecraft['station']:
                stations_dict[station_id]['spacecraft'].append(spacecraft)
            self.spacecrafts_dict[spacecraft['id']] = spacecraft
        self.stations_dict = stations_dict

    @staticmethod
    def __load_stations():
        """
        Load stations data from JSON file.
        """
        with open(STATIONS_JSON_PATH) as json_file:
            return [dict(station, spacecraft=[]) for station in json.load(json_file)]

    @staticmethod
    def __load_spacecrafts():
        """
        Load spacecrafts data from JSON file.
        """
        with open(SPACECRAFT_JSON_PATH) as json_file:
            return json.load(json_file)

    def __initialize_channel_data(self, scid):
        """
        Initialize data store for a specific spacecraft.
        """
        for channel in self.channels:
            self.channel_data[scid + '.' + channel['id']] = []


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
        cred['user'] = SPLUNK_USER
        cred['pass'] = getpass(
            f"Enter password for Splunk user '{SPLUNK_USER}':\t")
        return cred

    def connect_service(self):
        cred = self.__get_credentials()
        self.service = client.connect(
            host= SPLUNK_HOST,
            port= SPLUNK_PORT,
            username=cred['user'],
            password=cred['pass']
        )

    def start_workers(self):
        """Start pumping fake spacecraft data"""
        for spacecraft in self.model.spacecrafts:
            sleep(THREAD_SEPARATION)
            self.start_worker('sc', scid=spacecraft['id'])
        self.start_worker('sclist')

    def start_worker(self, w_type, **kwargs):
        """Start worker to generate data for spacecraft"""
        if w_type == 'sc':
            self.stop_flags[kwargs['scid']] = Event()
            self.workers[kwargs['scid']] = SpacecraftThread(
                event=self.stop_flags[kwargs['scid']],
                scid=kwargs['scid'],
                thread_interval=THREAD_INTERVAL
            )
            print("Starting '%s' worker..." % (kwargs['scid']))
            self.workers[kwargs['scid']].start()
        elif w_type == 'sclist':
            self.stop_flags[w_type] = Event()
            self.workers[w_type] = SpacecraftListThread(
                event=self.stop_flags[w_type],
                service=self.service,
                thread_interval=THREAD_INTERVAL
            )
            print("Starting '%s' worker..." % (w_type))
            self.workers[w_type].start()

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
        if not web_socket.closed:
            web_socket.send(json.dumps(data))
        else:
            if isinstance(data, dict):
                self.remove_subscription(web_socket, data['channel'])
            print("Unabled to send %s because socket is closed." % (repr(data)))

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


class SpacecraftThread(Thread):
    """
    Thread to generate data for a single spacecraft
    """
    def __init__(self, event, scid, thread_interval):
        Thread.__init__(self)
        self.thread_interval = thread_interval
        self.stopped = event
        self.scid = scid

    def run(self):
        while not self.stopped.wait(self.thread_interval):
            self.update_spacecraft()
        print("'%s' thread stopped!" % (self.scid))

    def update_spacecraft(self):
        """Add data to spacecraft"""
        t = monotonic()
        t2 = time()
        y = 2*math.sin(t/10) + random.uniform(-1, 1)
        y2 = 2*math.cos(t/10) + random.uniform(-1, 1)
        fovea.add_rt_data(self.scid, [t2, y])
        fovea.add_telem_data(self.scid, [t2, y2])
        print("Added data to '%s'." % (self.scid))

class SpacecraftListThread(Thread):
    """
    Thread to generate data for a single spacecraft
    """
    def __init__(self, event, service, thread_interval):
        Thread.__init__(self)
        self.thread_interval = thread_interval
        self.stopped = event
        self.service = service
        self.search_query = "search index=dsn_dcd earliest=-30d | " \
            + "stats values(scId) as scId by msgSrc"

    def run(self):
        while not self.stopped.wait(self.thread_interval):
            self.update_sc_list()
        print("'%s' thread stopped!" % ('sclist'))

    def update_sc_list(self):
        job = self.service.jobs.create(self.search_query, exec_mode="blocking")
        for result in results.ResultsReader(job.results()):
            stid = re.sub(r'.*\@', '', result['msgSrc'])
            fovea.update_station_data(stid, 'scid', result['scId'])
            print("Updated data for '%s'." % stid)
        job.cancel()

fovea = FoveaController()
atexit.register(fovea.interrupt)

@sockets.route('/ws')
def data_socket(web_socket):
    """Main data socket"""
    while not web_socket.closed:
        msg = web_socket.receive()
        print('Received %s from client.' % (msg))
        if not msg is None:
            command = json.loads(msg)
            if 'type' in command:
                if command['type'] == 'subscribe':
                    fovea.add_subscription(web_socket, command['message'])
                if command['type'] == 'unsubscribe':
                    fovea.remove_subscription(web_socket, command['message'])
        sleep(1.0)

@app.route('/stations')
def get_stations():
    """Stations list REST endpoint"""
    return fovea.model.stations_dict

@app.route('/station/<stid>')
def get_station(stid):
    """Station info REST endpoint"""
    if stid in fovea.model.stations_dict:
        return fovea.model.stations_dict[stid]
    return {"error": "Station not found."}

@app.route('/spacecraft/<scid>')
def get_spacecraft(scid):
    """Spacecraft info REST endpoing"""
    if scid in fovea.model.spacecrafts_dict:
        return fovea.model.spacecrafts_dict[scid]
    return {"error": "Spacecraft not found."}

@app.route('/')
def hello():
    """Placeholder that is unused"""
    return 'Hello, World!'

if __name__ == "__main__":
    from gevent import pywsgi
    from geventwebsocket.handler import WebSocketHandler
    server = pywsgi.WSGIServer(
        ('0.0.0.0', 9090), app, handler_class=WebSocketHandler)
    server.serve_forever()
