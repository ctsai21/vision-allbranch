import enum

from sqlalchemy import Integer, String, ForeignKey, Enum, DateTime, DECIMAL
from sqlalchemy.dialects.mysql import (MEDIUMINT, SMALLINT, TINYINT)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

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


class MetricMessage(Base):
    acct_id = mapped_column(Integer, primary_key=True)
    stream_id: Mapped[Integer]
    msgTime: Mapped[DateTime]
    minLatency: Mapped[DECIMAL(precision=14, scale=3)]
    avgLatency: Mapped[DECIMAL(precision=14, scale=3)]
    maxLatency: Mapped[DECIMAL(precision=14, scale=3)]
    bitRate: Mapped[Integer(display_width=10, unsigned=True)]
    recordCount: Mapped[Integer(unsigned=True)]

class TelemMetricMessage(MetricMessage):
    __tablename__ = "tlm_metrics_data_table"
    msgType: Mapped[Enum(TelemMessageType)]

class TrackingMetricMessage(MetricMessage):
    __tablename__ = "trk_metrics_data_table"
    msgType: Mapped[Enum(TrackingMessageType)]