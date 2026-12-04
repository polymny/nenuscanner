from sqlalchemy.orm import Session

from .acquisition_service import running_acquisition_id
from .camera_settings_service import get_current_camera_settings
from ..models.acquisition import Acquisition, AcquisitionStatus
from ... import camera, config, leds, turntable


class AcquisitionRunningError(Exception):
    pass


def _assert_no_running_acquisition(session: Session) -> None:
    if session.query(Acquisition.id).filter(Acquisition.status == AcquisitionStatus.RUNNING).first() is not None:
        raise AcquisitionRunningError('acquisition-running')


def set_led_inspect_mode(session: Session, led_value: str) -> None:
    _assert_no_running_acquisition(session)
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

    led_uuid = int(config.LEDS_UUIDS[int(led_value) - 1])
    gpio_leds.get_by_uuid(led_uuid).on()


def set_shutter_speed_inspect_mode(session: Session, relative_value: float) -> None:
    _assert_no_running_acquisition(session)
    gpio_leds = leds.get()
    gpio_leds.on()

    camera_settings = get_current_camera_settings(session)
    target_shutter_speed = float(camera_settings.absolute_shutter_speed_value.value) * float(relative_value)

    # TODO : correction temporaire
    # target_shutter_speed /= LEDS_COUNT

    camera.get().set_setting('shutterspeed', target_shutter_speed)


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
    _assert_no_running_acquisition(session)
    turntable.get().turn(round(360 / poses_count))
