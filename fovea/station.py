from typing import Dict, List, Optional

class Station(object):
    """
    Station model
    """

    def __init__(
        self,
        id: str,
        name: Optional[str] = None,
        country: Optional[str] = None
    ):
        self.id = id
        self.name = id.upper() if name is None else name
        self.country = 'us' if country is None else country
        self.scid = []
        self.bitrate = {'capture': 0, 'delivery': 0}
        self.latency = {
            'telemetry': {'hsf': 0, 'hrll':0, 'expedited': 0, 'cfdp': 0, 'complete': 0, 'offline': 0},
            'tracking': {'hsf': 0, 'hrll':0, 'expedited': 0, 'cfdp': 0, 'complete': 0, 'offline': 0},
        }

    def add_scid(self, scid: str):
        """
        Add spacecraft ID to connected spacecraft ID list for station
        """        
        if scid not in self.scid:
            self.scid.append(scid)

    def remove_scid(self, scid: str):
        """
        Remove spacecraft ID from connected spacecraft ID list for station
        """        
        if scid in self.scid:
            self.scid.remove(scid)

    def update_scid_list(self, scid_list: List[str]):
        """
        Update connected spacecraft ID list for station
        """
        self.scid = scid_list

    def update_bitrate(self, bitrate: Dict[str, float]):
        """
        Update aggregate capture/delivery bitrates for station
        """
        self.bitrate = bitrate

    def update_latency(self, latency: Dict[str, float]):
        """
        Update max values for several latency types for station
        """
        self.latency = latency

    @classmethod
    def from_json(cls, data):
        """
        Used to deserialize Station objects from JSON
        """
        return cls(**data)