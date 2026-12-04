from __future__ import annotations

from sqlalchemy import CheckConstraint, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from ...db import Base


class TurntableIncrement(Base):
    """A rotation the turntable driver can make exactly, published by the driver (`turntable.Turntable.increments`).
    An acquisition turns by the one closest to 360° / poses."""

    __tablename__ = 'turntable_increment'
    __table_args__ = (CheckConstraint('value > 0 AND value <= 360'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Degrees.
    value: Mapped[float] = mapped_column(Float, nullable=False, unique=True)
    # What the turntable driver is given to make it (motor steps on the FT232H plate).
    raw_value: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    def __repr__(self) -> str:
        return f'TurntableIncrement(id={self.id!r}, value={self.value!r}, raw_value={self.raw_value!r})'
