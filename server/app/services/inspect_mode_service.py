from sqlalchemy.orm import Session

from . import exposure_service
from .acquisition_service import running_acquisition_id
from .camera_settings_service import get_current_camera_settings
from ..models.led_power_value import LedPowerValue
from ..models.relative_led_power_value import RelativeLedPowerValue
from ..models.shutter_speed_value import ShutterSpeedValue
from ... import camera, config, leds, turntable


class AcquisitionRunningError(Exception):
    pass


def _assert_no_running_acquisition() -> None:
    # In memory rather than the RUNNING status in DB, which stays stuck after a restart during an acquisition.
    if running_acquisition_id() is not None:
        raise AcquisitionRunningError('acquisition-running')


def set_led_inspect_mode(session: Session, led_value: str, relative_power_id: int | None) -> None:
    _assert_no_running_acquisition()
    # if config.CAMERA == 'real':
    #     camera_settings = get_current_camera_settings(session)

    #     # TODO : correction temporaire
    #     target_shutter_speed = float(camera_settings.absolute_shutter_speed_value.value) / LEDS_COUNT
    #     set_camera_setting('shutterspeed', target_shutter_speed)

    gpio_leds = leds.get()

    if led_value == 'ALL_LEDS':
        gpio_leds.on()
        return

    gpio_leds.off()

    if led_value == 'NO_LED':
        return

    # Like in an acquisition: absolute × relative power. A LED outside the scenario has no relative power yet.
    relative = session.get(RelativeLedPowerValue, relative_power_id) if relative_power_id is not None else None
    absolute = get_current_camera_settings(session).absolute_led_power(int(led_value))
    led_uuid = int(config.LEDS_UUIDS[int(led_value) - 1])
    power = exposure_service.nearest_row(session, LedPowerValue, absolute * (relative.value if relative else 1.0))
    gpio_leds.get_by_uuid(led_uuid).set_power(power.raw_value)


def set_shutter_speed_inspect_mode(session: Session, relative_value: float) -> None:
    _assert_no_running_acquisition()
    gpio_leds = leds.get()
    gpio_leds.on()

    camera_settings = get_current_camera_settings(session)
    target_shutter_speed = float(camera_settings.absolute_shutter_speed_value.value) * float(relative_value)

    # TODO : correction temporaire
    # target_shutter_speed /= LEDS_COUNT

    shutter_speed = exposure_service.nearest_row(session, ShutterSpeedValue, target_shutter_speed)
    camera.get().set_setting('shutterspeed', shutter_speed.raw_value)


def leave_inspect_mode(session: Session) -> None:
    # Leaving a page during an acquisition must not switch its LEDs off: it would not switch them back on.
    if running_acquisition_id() is not None:
        return
    leds.get().off()

    # if config.CAMERA == 'real':
    #     camera_settings = get_current_camera_settings(session)

    #     # TODO : correction temporaire
    #     target_shutter_speed = float(camera_settings.absolute_shutter_speed_value.value) / LEDS_COUNT

    #     set_camera_setting('shutterspeed', target_shutter_speed)

    turntable.get().power_off()


def turn_inspect_mode_pose(session: Session, poses_count: int) -> None:
    _assert_no_running_acquisition()
    turntable.get().turn_increment(exposure_service.turntable_increment(session, poses_count).raw_value)
