from sqlalchemy.orm import Session

from .. import leds, turntable
from ..app.models.led_power_value import LedPowerValue
from ..app.models.turntable_increment import TurntableIncrement


def seed(session: Session) -> None:
    """Values published by the LED and turntable drivers (camera values come from `/camera/change`)."""
    if session.query(LedPowerValue).count() == 0:
        session.add_all(LedPowerValue(value=value, raw_value=raw) for value, raw in leds.get().power_values())
    if session.query(TurntableIncrement).count() == 0:
        session.add_all(TurntableIncrement(value=value, raw_value=raw) for value, raw in turntable.get().increments())
