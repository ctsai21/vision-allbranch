import json
import config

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
        self.tlm_stream_ids_dict = {}
        self.trk_stream_ids_dict = {}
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