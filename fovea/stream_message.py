import enum
from typing import List

from sqlalchemy import String, Enum
from sqlalchemy.dialects.mysql import (MEDIUMINT, SMALLINT, TINYINT)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from metric_message import TelemMetricMessage, TrackingMetricMessage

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

class TelemStreamMessage(Base):
    __tablename__ = "tlm_stream_data_table"
    stream_id: Mapped[int] = mapped_column(primary_key=True)
    scId: Mapped[int] = MEDIUMINT()
    msgSrc: Mapped[str]
    dssId: Mapped[int] = TINYINT(unsigned=True)
    dataRoute: Mapped[DataRoute]
    dataStartTime: Mapped[str]
    sessionId: Mapped[str]
    notif: Mapped[bool]
    equipId: Mapped[int] = TINYINT(display_width=4)
    vsId: Mapped[int] = SMALLINT(display_width=6)
    vcId: Mapped[int] = SMALLINT(display_width=6)
    pcId: Mapped[int] = TINYINT(display_width=4)
    dlBand: Mapped[DownlinkBand] = Enum(DownlinkBand, values_callabe=lambda x: [i.value for i in x])
    dataType: Mapped[DataType] = Enum(DataType, values_callabe=lambda x: [i.value for i in x])
    metrics: Mapped[List["TelemMetricMessage"]] = relationship()

class TrackingStreamMessage(Base):
    __tablename__ = "trk_stream_data_table"
    stream_id: Mapped[int] = mapped_column(primary_key=True)
    scId: Mapped[int] = MEDIUMINT()
    msgSrc: Mapped[str]
    dssId: Mapped[int] = TINYINT(unsigned=True)
    dataRoute: Mapped[DataRoute]
    dataStartTime: Mapped[str]
    sessionId: Mapped[str]
    notif: Mapped[bool]
    trkType: Mapped[str] = String(8)
    trkSubType: Mapped[TrackingSubType] = Enum(TrackingSubType)
    trkChanNum: Mapped[int] = TINYINT(display_width=3, unsigned=True)
    metrics: Mapped[List["TrackingMetricMessage"]] = relationship()
