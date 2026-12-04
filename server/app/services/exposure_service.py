"""What the hardware is asked for an image: each value is the row closest to absolute × relative in the table of the
values its driver offers. Acquisitions apply these rows, and the calibration choice predicts them."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..constants.leds import LEDS_COUNT
from ..models.camera_settings import CameraSettings
from ..models.led_power_value import LedPowerValue
from ..models.scenario import ScenarioLED, ScenarioShutterSpeed
from ..models.shutter_speed_value import ShutterSpeedValue
from ..models.turntable_increment import TurntableIncrement


def nearest_row(session: Session, model: type, value: float):
    rows = session.query(model).all()
    if not rows:
        raise ValueError(f'no-{model.__tablename__.replace("_", "-")}')
    return min(rows, key=lambda row: abs(float(row.value) - float(value)))


def led_power(session: Session, camera_settings: CameraSettings, led: ScenarioLED) -> LedPowerValue:
    if led.led_value == 'NO_LED':
        return nearest_row(session, LedPowerValue, 0.0)
    if led.led_value == 'ALL_LEDS':
        # The hardware cannot dim all LEDs at once.
        return nearest_row(session, LedPowerValue, 1.0)
    absolute = camera_settings.absolute_led_power(int(led.led_value))
    return nearest_row(session, LedPowerValue, absolute * float(led.relative_led_power_value.value))


def shutter_speed(
    session: Session, camera_settings: CameraSettings, led: ScenarioLED, shutter_speed: ScenarioShutterSpeed
) -> ShutterSpeedValue:
    requested = float(camera_settings.absolute_shutter_speed_value.value) * float(
        shutter_speed.relative_shutter_speed_value.value
    )
    # TODO : correction temporaire pour ALL_LEDS
    if led.led_value == 'ALL_LEDS':
        requested /= LEDS_COUNT
    return nearest_row(session, ShutterSpeedValue, requested)


def turntable_increment(session: Session, poses_count: int) -> TurntableIncrement:
    return nearest_row(session, TurntableIncrement, 360 / poses_count)
