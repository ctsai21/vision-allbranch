import enum

from sqlalchemy import Integer, String, ForeignKey, Enum
from sqlalchemy.dialects.mysql import (MEDIUMINT, SMALLINT, TINYINT)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

class DataRoute(enum.Enum):
    complete = 1
    expedited = 2
    cfdp = 3
    hsf = 4
    hrll = 5

class DownlinkBand(enum.Enum):
    Any = "*"
    K = "K"
    Ka = "Ka"
    X = "X"
    S = "S"
    U = "U"
    Empty = ""

class DataType(enum.Enum):
    Telem = "dsntlm"
    Accountability = "dsnacct"
    Beacon = "dsnbcn"
    Misc = "misc"
    Empty = ""

class TrackingSubType(enum.Enum):
    USRP = 1
    UCP = 2
    DCP = 3
    DSRP = 4
    ANGLES = 5
    UPRP = 6
    DPRP = 7

class Base(DeclarativeBase):
    pass

class StreamMessage(Base):
    stream_id = mapped_column(Integer, primary_key=True)
    scId: Mapped[MEDIUMINT]
    msgSrc: Mapped[String(20)]
    dssId: Mapped[TINYINT(unsigned=True)]
    dataRoute: Mapped[Enum(DataRoute)]
    dataStartTime: Mapped[String(30)]
    sessionId: Mapped[String(20)]
    notif: Mapped[bool]

class TelemStreamMessage(StreamMessage):
    __tablename__ = "tlm_stream_data_table"
    equipId: Mapped[TINYINT(display_width=4)]
    vsId: Mapped[SMALLINT(display_width=6)]
    vcId: Mapped[SMALLINT(display_width=6)]
    pcId: Mapped[TINYINT(display_width=4)]
    dlBand: Mapped[Enum(DownlinkBand, values_callabe=lambda x: [i.value for i in x])]
    dataType: Mapped[Enum(DataType, values_callabe=lambda x: [i.value for i in x])]

class TrackingStreamMessage(StreamMessage):
    __tablename__ = "trk_stream_data_table"
    trkType: Mapped[String(8)]
    trkSubType: Mapped[Enum(TrackingSubType)]
    trkChanNum: Mapped[TINYINT(display_width=3, unsigned=True)]
