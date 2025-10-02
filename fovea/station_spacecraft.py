from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

class Base(DeclarativeBase):
    pass


class StationSpacecraft(Base):
    __tablename__ = "station_scft"
    msgSrc: Mapped[str] = mapped_column(primary_key=True)
    scId: Mapped[str]
