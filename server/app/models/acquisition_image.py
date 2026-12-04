from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .acquisition import Acquisition
from .led_power_value import LedPowerValue
from .scenario import ScenarioLED, ScenarioShutterSpeed
from .shutter_speed_value import ShutterSpeedValue
from ...db import Base


class AcquisitionImage(Base):
    __tablename__ = 'acquisition_image'

    id: Mapped[int] = mapped_column(primary_key=True)
    preview_path: Mapped[str] = mapped_column(String(512), nullable=False)
    raw_path: Mapped[str] = mapped_column(String(512), nullable=False)
    acquisition_id: Mapped[int] = mapped_column(
        ForeignKey('acquisition.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    pose_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default='0')
    scenario_shutter_speed_id: Mapped[int | None] = mapped_column(
        ForeignKey('scenario_shutter_speed.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    scenario_led_id: Mapped[int | None] = mapped_column(
        ForeignKey('scenario_led.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    effective_shutter_speed_value_id: Mapped[int] = mapped_column(
        ForeignKey('shutter_speed_value.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    # Power applied by the LED driver: the one closest to absolute × relative; 0 for NO_LED, 1 for ALL_LEDS.
    effective_led_power_value_id: Mapped[int] = mapped_column(
        ForeignKey('led_power_value.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )

    acquisition: Mapped[Acquisition] = relationship(back_populates='images')
    scenario_shutter_speed: Mapped[ScenarioShutterSpeed | None] = relationship()
    scenario_led: Mapped[ScenarioLED | None] = relationship()
    effective_shutter_speed_value: Mapped[ShutterSpeedValue] = relationship()
    effective_led_power_value: Mapped[LedPowerValue] = relationship()

    def __repr__(self) -> str:
        return (
            f'AcquisitionImage(id={self.id!r}, acquisition_id={self.acquisition_id!r}, '
            f'preview_path={self.preview_path!r}, raw_path={self.raw_path!r})'
        )
