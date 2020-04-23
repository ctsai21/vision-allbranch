"""
Fovea app

Vision test server
"""

import json
import atexit
from time import sleep
from flask import Flask
from flask_cors import CORS
from flask_sockets import Sockets
from controller import FoveaController

app = Flask(__name__)
CORS(app)
sockets = Sockets(app)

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
