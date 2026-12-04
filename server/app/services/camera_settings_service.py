from __future__ import annotations

from sqlalchemy.orm import Session

from .exposure_service import nearest_row
from ..constants.leds import LEDS_COUNT
from ..models.absolute_led_power import AbsoluteLedPower
from ..models.aperture_value import ApertureValue
from ..models.camera_settings import CameraSettings
from ..models.iso_value import IsoValue
from ..models.led_power_value import LedPowerValue
from ..models.shutter_speed_value import ShutterSpeedValue
from ... import camera

# Camera setting name -> (table of its values, column of `CameraSettings`).
_SETTINGS = {
    'shutterspeed': (ShutterSpeedValue, 'absolute_shutter_speed_value_id'),
    'iso': (IsoValue, 'iso_value_id'),
    'aperture': (ApertureValue, 'aperture_value_id'),
}


def _current_ids_from_camera(session: Session) -> dict[str, int]:
    """Rows of the values the camera is currently set to (only used to create the first settings row)."""
    settings = camera.get().get_settings()
    ids = {}
    for setting, (model, column) in _SETTINGS.items():
        row = session.query(model).filter(model.raw_value == settings[setting]['current']).one_or_none()
        if row is None:
            row = session.query(model).order_by(model.id).first()
        if row is None:
            raise ValueError('camera-not-initialized')
        ids[column] = row.id
    return ids


def _get_or_create_current(session: Session) -> CameraSettings:
    current = (
        session.query(CameraSettings)
        .filter(CameraSettings.is_current.is_(True))
        .order_by(CameraSettings.id.asc())
        .first()
    )
    if current is not None:
        return current

    current = CameraSettings(
        **_current_ids_from_camera(session),
        is_current=True,
        absolute_led_powers=[
            AbsoluteLedPower(led_index=index, led_power_value=nearest_row(session, LedPowerValue, 1.0))
            for index in range(1, LEDS_COUNT + 1)
        ],
    )
    session.add(current)
    session.flush()
    return current


def get_current_camera_settings(session: Session) -> CameraSettings:
    """Retourne la ligne courante des réglages caméra en DB."""
    return _get_or_create_current(session)


def _values(session: Session, model: type) -> list[float]:
    return [float(row.value) for row in session.query(model).order_by(model.value).all()]


def get_camera_settings(session: Session) -> dict:
    """Retourne les listes de valeurs et les réglages courants depuis la DB."""
    current = _get_or_create_current(session)
    return {
        'apertureValues': _values(session, ApertureValue),
        'currentApertureValue': float(current.aperture_value.value),
        'isoValues': _values(session, IsoValue),
        'currentIsoValue': float(current.iso_value.value),
        'shutterSpeedValues': _values(session, ShutterSpeedValue),
        'currentShutterSpeedValue': float(current.absolute_shutter_speed_value.value),
        'ledPowerValues': _values(session, LedPowerValue),
        'absoluteLedPowers': [power.led_power_value.value for power in current.absolute_led_powers],
    }


def set_camera_setting(session: Session, setting: str, value: float) -> None:
    """Sets the camera to the offered value closest to `value` and stores it in the current settings."""
    model, column = _SETTINGS[setting]
    row = nearest_row(session, model, value)
    camera.get().set_setting(setting, row.raw_value)
    setattr(_get_or_create_current(session), column, row.id)


def set_absolute_led_power(session: Session, led_index: int, value: float) -> None:
    """Sets the absolute power of LED `led_index` (1..N) in the current settings, to the closest offered power."""
    current = _get_or_create_current(session)
    power = next(power for power in current.absolute_led_powers if power.led_index == led_index)
    power.led_power_value = nearest_row(session, LedPowerValue, value)


def snapshot_current_camera_settings(session: Session) -> CameraSettings:
    """Duplique la ligne courante pour figer les réglages d'une acquisition."""
    current = _get_or_create_current(session)
    snapshot = CameraSettings(
        aperture_value_id=current.aperture_value_id,
        iso_value_id=current.iso_value_id,
        absolute_shutter_speed_value_id=current.absolute_shutter_speed_value_id,
        is_current=False,
        absolute_led_powers=[
            AbsoluteLedPower(led_index=power.led_index, led_power_value_id=power.led_power_value_id)
            for power in current.absolute_led_powers
        ],
    )
    session.add(snapshot)
    session.flush()
    return snapshot


def refresh_available_camera_values(session: Session) -> None:
    """Vide puis remplit les tables de valeurs caméra depuis l'appareil connecté."""
    for model, _ in _SETTINGS.values():
        session.query(model).delete()
    session.flush()

    settings = camera.get().get_settings()
    for setting, (model, _) in _SETTINGS.items():
        for value, raw_value in settings[setting]['choices']:
            session.add(model(value=float(value), raw_value=raw_value))
