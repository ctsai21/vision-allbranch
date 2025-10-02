import enum

from datetime import datetime
from sqlalchemy import Integer, Enum, DateTime, Float, ForeignKey
from sqlalchemy import func
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import column_property

class TelemMessageType(enum.Enum):
    tlmCompleteDlvSeries = 1
    tlmTimelyDlvSeries = 2
    tlmCapSeries = 3

class TrackingMessageType(enum.Enum):
    trkCompleteDlvSeries = 1
    trkTimelyDlvSeries = 2
    trkCapSeries = 3

class Base(DeclarativeBase):
    pass

class TelemMetricMessage(Base):
    __tablename__ = "tlm_metrics"
    acct_id: Mapped[int] = mapped_column(primary_key=True)
    stream_id: Mapped[int]
    msgTime: Mapped[datetime]
    msgTimeString = column_property(func.to_char(datetime, 'YYYY-MM-DD HH24:MI:SS'))
    minLatency: Mapped[float]
    avgLatency: Mapped[float]
    maxLatency: Mapped[float]
    bitRate: Mapped[int]
    recordCount: Mapped[int]
    msgType: Mapped[TelemMessageType]
    stream_id: Mapped[int] = mapped_column(ForeignKey("tlm_stream.stream_id"))

class TrackingMetricMessage(Base):
    __tablename__ = "trk_metrics"
    acct_id: Mapped[int] = mapped_column(primary_key=True)
    stream_id: Mapped[int]
    msgTime: Mapped[datetime]
    msgTimeString = column_property(func.to_char(datetime, 'YYYY-MM-DD HH24:MI:SS'))
    minLatency: Mapped[float]
    avgLatency: Mapped[float]
    maxLatency: Mapped[float]
    bitRate: Mapped[int]
    recordCount: Mapped[int]
    msgType: Mapped[TrackingMessageType]
    stream_id: Mapped[int] = mapped_column(ForeignKey("trk_stream.stream_id"))