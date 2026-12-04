from sqlalchemy import CheckConstraint, Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ...db import Base


class AbsoluteLedPower(Base):
    """Absolute power of one LED in a camera settings row. A scenario LED is asked absolute × relative power (like
    shutter speeds); the power actually applied depends on the LED driver and is stored per image."""

    __tablename__ = 'absolute_led_power'
    __table_args__ = (
        UniqueConstraint('camera_settings_id', 'led_index'),
        CheckConstraint('led_index >= 1'),
        CheckConstraint('value >= 0 AND value <= 1'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    camera_settings_id: Mapped[int] = mapped_column(
        ForeignKey('camera_settings.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    led_index: Mapped[int] = mapped_column(Integer, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)

    def __repr__(self) -> str:
        return f'AbsoluteLedPower(led_index={self.led_index!r}, value={self.value!r})'
