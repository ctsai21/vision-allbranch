from typing import List, Optional

class Spacecraft(object):
    """
    Spacecraft model
    """

    def __init__(self, id: str, name: str, display_name: Optional[str] = None, image: Optional[str] = None, operator: Optional[List[str]]= None):
        self.id = id
        self.name = name
        self.display_name = display_name if display_name is not None else name
        self.image = image
        self.operator = operator if operator else []
        self.streams = []
        self.station = []

    def add_stream(self, id: str):
        """
        Associate a stream with spacecraft
        """
        if id not in self.streams:
            self.streams.append(id)

    def remove_stream(self, id: str):
        """
        Remove a stream from spacecraft
        """
        if id not in self.streams:
            self.streams.append(id)

    @classmethod
    def from_json(cls, data):
        """
        Used to deserialize Spacecraft objects from JSON
        """
        return cls(**data)
