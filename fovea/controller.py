import logging
import sys
import atexit
import asyncio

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
        self.model = FoveaModel()
        self.model.backfill_db()
        self.model.start_worker()
        self.lock = asyncio.Lock()
        atexit.register(self.shutdown)

    def __clean_channels(self):
        temp_subscriptions = {}
        for channel in self.subscriptions.keys():
            if self.subscriptions[channel]:
                temp_subscriptions[channel] = self.subscriptions[channel]
        self.subscriptions = temp_subscriptions

    def shutdown(self):
        """
        Set shutdown flag.
        Shut down model.
        """
        self.logger.debug('Shutting down controller...')
        self.shutting_down = True
        self.model.shutdown()

    async def broadcast(self, channel, data):
        """
        Broadcast data on a particular channel.
        """
        if channel in self.subscriptions:
            n = len(self.subscriptions[channel])
            self.logger.debug(f'Broadcasting {channel} to {n} clients...')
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
                self.logger.info("Removed from %s (%d)." % (
                    channel, len(self.subscriptions[channel])))

    def remove_socket(self, web_socket):
        for channel in self.subscriptions.keys():
            self.remove_subscription(web_socket, channel)
        self.__clean_channels()

    async def update_all_data(self):
        async with self.lock:
            self.logger.debug('Lock acquired by update_all_data')
            self.model.update_sc_list()
            self.model.clear_sc_streams()
            self.model.clear_bitrate()
            self.model.clear_latency()
            await self.model.update_tlm_stream_data(self.broadcast)
            await self.model.update_trk_stream_data(self.broadcast)
        self.logger.debug('Lock released by update_all_data')

    async def notif_all_data(self):
        await self.model.notif_stream_data(self.broadcast)

    async def clear_notif_streams(self):
        await self.model.clear_notif_streams(self.broadcast)