from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

class Base(DeclarativeBase):
    pass


class StationSpacecraft(Base):
    __tablename__ = "st_sc_list_table"
    msgSrc: Mapped[str] = mapped_column(primary_key=True)
    scId: Mapped[str]
