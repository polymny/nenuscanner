from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .absolute_led_power import AbsoluteLedPower
from .absolute_shutter_speed_value import AbsoluteShutterSpeedValue
from .aperture_value import ApertureValue
from .iso_value import IsoValue
from ...db import Base


class CameraSettings(Base):
    __tablename__ = 'camera_settings'

    id: Mapped[int] = mapped_column(primary_key=True)

    aperture_value_id: Mapped[int] = mapped_column(
        ForeignKey('aperture_value.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    iso_value_id: Mapped[int] = mapped_column(
        ForeignKey('iso_value.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    absolute_shutter_speed_value_id: Mapped[int] = mapped_column(
        ForeignKey('absolute_shutter_speed_value.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )

    # Il doit exister au plus une ligne "courante" à un instant T (garanti par la logique applicative).
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    aperture_value: Mapped[ApertureValue] = relationship(foreign_keys=[aperture_value_id], lazy='joined')
    iso_value: Mapped[IsoValue] = relationship(foreign_keys=[iso_value_id], lazy='joined')
    absolute_shutter_speed_value: Mapped[AbsoluteShutterSpeedValue] = relationship(
        foreign_keys=[absolute_shutter_speed_value_id],
        lazy='joined',
    )
    # One row per LED, always: created with the settings (see `camera_settings_service`).
    absolute_led_powers: Mapped[list[AbsoluteLedPower]] = relationship(
        cascade='all, delete-orphan',
        lazy='selectin',
        order_by=AbsoluteLedPower.led_index,
    )

    def absolute_led_power(self, led_index: int) -> float:
        """Absolute power of LED `led_index` (1..N)."""
        return next(power.value for power in self.absolute_led_powers if power.led_index == led_index)

    def __repr__(self) -> str:
        return (
            f'CameraSettings(id={self.id!r}, is_current={self.is_current!r}, '
            f'iso_value_id={self.iso_value_id!r}, aperture_value_id={self.aperture_value_id!r}, '
            f'absolute_shutter_speed_value_id={self.absolute_shutter_speed_value_id!r})'
        )
