from sqlalchemy.orm import Session

from . import driver_values_seed, relative_led_power_values_seed, relative_shutter_speed_values_seed


def run_seeds(session: Session) -> None:
    relative_led_power_values_seed.seed(session)
    relative_shutter_speed_values_seed.seed(session)
    driver_values_seed.seed(session)
    session.commit()
