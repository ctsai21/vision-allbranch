from typing import List, Optional

class Spacecraft(object):
    """
    Spacecraft model
    """

    def __init__(self, id: str, name: str, display_name: Optional[str] = None, image: Optional[str] = None, operator: Optional[List[str]]= None):
        self.id = id
        self.name = name
        self.display_name = name if display_name is None else display_name
        self.image = image
        self.operator = operator if operator else []
        self.streams = []
        self.station = []

    def add_stream(self, str_info):
        """
        Associate a stream with spacecraft
        """
        if not any(stream['stream_id'] == str_info['stream_id'] for stream in self.streams):
            self.streams.append(str_info)

    def remove_stream(self, strid: str):
        """
        Remove a stream from spacecraft
        """
        for stream in self.streams:
            if stream['stream_id'] == strid:
                self.streams.remove(stream)

    def remove_all_streams(self):
        """
        Remove all streams from spacecraft
        """
        self.streams = []

    def add_station(self, stid: str):
        """
        Associate a station with spacecraft
        """
        if stid not in self.station:
            self.station.append(stid)

    def remove_station(self, stid: str):
        """
        Disassociate a station from spacecraft
        """
        if stid in self.station:
            self.station.remove(stid)

    def remove_all_stations(self):
        """
        Disassociate all stations from spacecraft
        """
        self.station = []

    @classmethod
    def from_json(cls, data):
        """
        Used to deserialize Spacecraft objects from JSON
        """
        return cls(**data)
