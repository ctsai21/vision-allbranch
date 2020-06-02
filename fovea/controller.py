import logging
import sys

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
        self.connected = self.model.connect_service()

    def shutdown(self):
        """
        Set shutdown flag.

        This function is currently not being used,
        but may be necessary for future implementation of clean exit.
        """
        self.logger.debug('Shutting down controller...')
        self.shutting_down = True
        self.model.shutdown()

    async def broadcast(self, channel, data):
        """
        Broadcast data on a particular channel.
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

    async def update_all_data(self):
        self.model.update_sc_list()
        self.model.update_tlm_stream_data()
        self.model.update_trk_stream_data()
        await self.broadcast_streams(self.model.unique_tlm_stream_ids)
        await self.broadcast_streams(self.model.unique_tlm_stream_ids)
