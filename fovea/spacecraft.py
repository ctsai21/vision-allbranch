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

    def add_stream(self, strid: str):
        """
        Associate a stream with spacecraft
        """
        if strid not in self.streams:
            self.streams.append(strid)

    def remove_stream(self, strid: str):
        """
        Remove a stream from spacecraft
        """
        if strid in self.streams:
            self.streams.remove(strid)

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

    @classmethod
    def from_json(cls, data):
        """
        Used to deserialize Spacecraft objects from JSON
        """
        return cls(**data)
