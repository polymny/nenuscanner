from sqlalchemy.orm import Session

from ..app.constants.relative_led_power import get_relative_led_power_values
from ..app.models.relative_led_power_value import RelativeLedPowerValue


def seed(session: Session) -> None:
    if session.query(RelativeLedPowerValue).count() > 0:
        return

    for value in get_relative_led_power_values():
        session.add(RelativeLedPowerValue(value=value))
