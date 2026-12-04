from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .led_power_value import LedPowerValue
from ...db import Base


class AbsoluteLedPower(Base):
    """Absolute power of one LED in a camera settings row. A scenario LED is asked absolute × relative power (like
    shutter speeds); the power actually applied is stored per image."""

    __tablename__ = 'absolute_led_power'
    __table_args__ = (
        UniqueConstraint('camera_settings_id', 'led_index'),
        CheckConstraint('led_index >= 1'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    camera_settings_id: Mapped[int] = mapped_column(
        ForeignKey('camera_settings.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    led_index: Mapped[int] = mapped_column(Integer, nullable=False)
    led_power_value_id: Mapped[int] = mapped_column(
        ForeignKey('led_power_value.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )

    led_power_value: Mapped[LedPowerValue] = relationship(lazy='joined')

    def __repr__(self) -> str:
        return f'AbsoluteLedPower(led_index={self.led_index!r}, led_power_value_id={self.led_power_value_id!r})'
