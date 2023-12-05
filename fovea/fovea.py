"""
Fovea app

Vision test server
"""

import sys
import signal
import logging
import os
import uvicorn
import json
import config

from time import sleep
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi_utils.tasks import repeat_every
from starlette.websockets import WebSocketDisconnect
from typing import Optional
from controller import FoveaController
from model import FoveaModel

app = FastAPI()

origins = [
    'http://localhost:4200',
    'http://vision.jpl.nasa.gov:4200',
    'http://vision.jpl.nasa.gov',
    'https://vision.jpl.nasa.gov',
    'https://vision',
    'http://vision'
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*']
)

logger = logging.getLogger('fovea')
app_path = os.path.abspath(__file__)
app_dir = os.path.dirname(app_path)
os.chdir(app_dir)

# logging configuration
if (config.ENABLE_LOGGING == 1) or ('FOVEA_ENV' in os.environ and os.environ['FOVEA_ENV'].lower() == 'dev'):
    with open(config.LOGGING_JSON_PATH) as json_file:
        log = json.load(json_file)
    logging.config.dictConfig(log)

fovea = FoveaController()
# if not fovea.connected:
#     logger.info("Couldn't reach data source. Fovea startup aborted.")
#     sys.exit(0)

def signal_handler(signum: int, frame):
    logger.info('Shutting down Fovea...')
    sys.exit(0)
signal.signal(signal.SIGINT, signal_handler)

@app.websocket('/ws')
async def data_socket(web_socket: WebSocket):
    await web_socket.accept()
    while True:
        try:
            msg = await web_socket.receive_json()
            logger.debug('Received %s from client.' % (msg))
            if not msg is None:
                command = msg
                if 'type' in command:
                    if command['type'] == 'subscribe':
                        fovea.add_subscription(web_socket, command['message'])
                    if command['type'] == 'unsubscribe':
                        fovea.remove_subscription(web_socket, command['message'])
        except (WebSocketDisconnect, RuntimeError):
            await web_socket.close()
            fovea.remove_socket(web_socket)
            logger.debug('Web socket(s) unexpectedly disconnected.')
            break

@app.get('/stations')
async def get_stations():
    """Stations list REST endpoint"""
    return fovea.model.stations_dict

@app.get('/station/{stid}')
async def get_station(stid: str):
    """Station info REST endpoint"""
    if stid in fovea.model.stations_dict:
        return fovea.model.stations_dict[stid]
    return {"error": "Station not found."}

@app.get('/spacecrafts')
async def get_spacecrafts():
    """Spacecraft list REST endpoint"""
    return fovea.model.spacecrafts_dict

@app.get('/spacecraft/{scid}')
async def get_spacecraft(scid: str):
    """Spacecraft info REST endpoint"""
    if scid in fovea.model.spacecrafts_dict:
        return fovea.model.spacecrafts_dict[scid]
    return {"error": "Spacecraft not found."}

@app.get('/stream/{stream_id}')
async def get_stream(stream_id: str):
    """Stream data REST endpoint"""
    if stream_id in fovea.model.streams_dict:
        return fovea.model.streams_dict[stream_id]
    return {"error": "Stream ID not found."}

@app.get('/streams')
async def get_filtered_streams(
    start_date: str,
    end_date: str,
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
    trk_subtype: Optional[str] = None,
    trk_type: Optional[str] = None,
):
    return fovea.model.get_filtered_streams(
        start_date,
        end_date,
        st_id = st_id,
        sc_id = sc_id,
        stream_type = stream_type,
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

@app.get('/')
def hello():
    """Placeholder that is unused"""
    return 'Hello, World!'

@app.on_event('startup')
@repeat_every(seconds=30)
async def update_all_data() -> None:
    await fovea.update_all_data()

@app.on_event('startup')
@repeat_every(seconds=60)
async def notif_all_data() -> None:
    if(config.EMAIL_NOTIF == 1):
        await fovea.notif_all_data()

@app.on_event('startup')
# @repeat_every(seconds=60 * 60 * 24)
@repeat_every(seconds=20)
async def clear_notif_streams() -> None:
    if(config.EMAIL_NOTIF == 1):
        await fovea.clear_notif_streams()

if __name__ == "__main__":
    uvicorn.run(app, host='localhost', port=9090)
