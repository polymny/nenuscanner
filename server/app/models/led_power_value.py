from __future__ import annotations

from sqlalchemy import CheckConstraint, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column

from ...db import Base


class LedPowerValue(Base):
    """A power the LED driver can apply, published by the driver (`leds.Leds.power_values`): the absolute power of
    the camera page and the effective power of each image are picked among them. 0 is "Aucune", 1 is "Toutes"."""

    __tablename__ = 'led_power_value'
    __table_args__ = (CheckConstraint('value >= 0 AND value <= 1'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[float] = mapped_column(Float, nullable=False, unique=True)
    # What the LED driver is given to apply it (digital potentiometer position).
    raw_value: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)

    def __repr__(self) -> str:
        return f'LedPowerValue(id={self.id!r}, value={self.value!r}, raw_value={self.raw_value!r})'
