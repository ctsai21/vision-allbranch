"""
Fovea app

Vision test server
"""

import atexit
from time import sleep
# from flask import Flask
# from flask_cors import CORS
# from flask_sockets import Sockets
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from controller import FoveaController

# app = Flask(__name__)
# CORS(app)
# sockets = Sockets(app)
app = FastAPI()

origins = [
    'http://localhost:4200'
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*']
)

fovea = FoveaController()
atexit.register(fovea.interrupt)

# @sockets.route('/ws')
# def data_socket(web_socket):
#     """Main data socket"""
#     while not web_socket.closed:
#         msg = web_socket.receive()
#         print('Received %s from client.' % (msg))
#         if not msg is None:
#             command = json.loads(msg)
#             if 'type' in command:
#                 if command['type'] == 'subscribe':
#                     fovea.add_subscription(web_socket, command['message'])
#                 if command['type'] == 'unsubscribe':
#                     fovea.remove_subscription(web_socket, command['message'])
#         sleep(1.0)
@app.websocket('/ws')
async def data_socket(web_socket: WebSocket):
    await web_socket.accept()
    while True:
        msg = await web_socket.receive_json()
        print('Received %s from client.' % (msg))
        if not msg is None:
            command = msg
            if 'type' in command:
                if command['type'] == 'subscribe':
                    fovea.add_subscription(web_socket, command['message'])
                if command['type'] == 'unsubscribe':
                    fovea.remove_subscription(web_socket, command['message'])

# @app.route('/stations')
# def get_stations():
#     """Stations list REST endpoint"""
#     return fovea.model.stations_dict
@app.get('/stations')
def get_stations():
    """Stations list REST endpoint"""
    return fovea.model.stations_dict

# @app.route('/station/<stid>')
# def get_station(stid):
#     """Station info REST endpoint"""
#     if stid in fovea.model.stations_dict:
#         return fovea.model.stations_dict[stid]
#     return {"error": "Station not found."}
@app.get('/station/{stid}')
def get_station(stid: str):
    """Station info REST endpoint"""
    if stid in fovea.model.stations_dict:
        return fovea.model.stations_dict[stid]
    return {"error": "Station not found."}

# @app.route('/spacecraft/<scid>')
# def get_spacecraft(scid):
#     """Spacecraft info REST endpoing"""
#     if scid in fovea.model.spacecrafts_dict:
#         return fovea.model.spacecrafts_dict[scid]
#     return {"error": "Spacecraft not found."}
@app.get('/spacecraft/{scid}')
def get_spacecraft(scid: str):
    """Spacecraft info REST endpoing"""
    if scid in fovea.model.spacecrafts_dict:
        return fovea.model.spacecrafts_dict[scid]
    return {"error": "Spacecraft not found."}

# @app.route('/')
# def hello():
#     """Placeholder that is unused"""
#     return 'Hello, World!'
@app.get('/')
def hello():
    """Placeholder that is unused"""
    return 'Hello, World!'

if __name__ == "__main__":
    # from gevent import pywsgi
    # from geventwebsocket.handler import WebSocketHandler
    # server = pywsgi.WSGIServer(
    #     ('0.0.0.0', 9090), app, handler_class=WebSocketHandler)
    # server.serve_forever()
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=9090)
