import enum

from sqlalchemy import Integer, String, ForeignKey, Enum, DateTime, DECIMAL
from sqlalchemy.dialects.mysql import (MEDIUMINT, SMALLINT, TINYINT)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

class Base(DeclarativeBase):
    pass


class StationSpacecraft(Base):
    __tablename__ = "st_sc_list_table"
    msgSrc = mapped_column(String, primary_key=True)
    scId: Mapped[String]
