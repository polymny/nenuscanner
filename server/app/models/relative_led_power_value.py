from __future__ import annotations

from sqlalchemy import Float
from sqlalchemy.orm import Mapped, mapped_column

from ...db import Base


class RelativeLedPowerValue(Base):
    __tablename__ = 'relative_led_power_value'

    id: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[float] = mapped_column(Float, nullable=False, unique=True)

    def __repr__(self) -> str:
        return f'RelativeLedPowerValue(id={self.id!r}, value={self.value!r})'
