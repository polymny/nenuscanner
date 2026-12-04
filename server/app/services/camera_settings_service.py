from __future__ import annotations

from sqlalchemy.orm import Session

from ..constants.leds import LEDS_COUNT
from ..models.absolute_led_power import AbsoluteLedPower
from ..models.absolute_shutter_speed_value import AbsoluteShutterSpeedValue
from ..models.aperture_value import ApertureValue
from ..models.camera_settings import CameraSettings
from ..models.iso_value import IsoValue
from ... import camera


def _nearest_value_id(session: Session, model: type, value: float) -> int:
    rows = session.query(model).all()
    if not rows:
        raise ValueError('camera-not-initialized')
    nearest = min(rows, key=lambda row: abs(float(row.value) - float(value)))
    return int(nearest.id)


def _current_ids_from_camera(session: Session) -> dict[str, int]:
    settings = camera.get().get_settings()
    return {
        'aperture_value_id': _nearest_value_id(session, ApertureValue, settings['currentApertureValue']),
        'iso_value_id': _nearest_value_id(session, IsoValue, settings['currentIsoValue']),
        'absolute_shutter_speed_value_id': _nearest_value_id(
            session, AbsoluteShutterSpeedValue, settings['currentShutterSpeedValue']
        ),
    }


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
        absolute_led_powers=[AbsoluteLedPower(led_index=index, value=1.0) for index in range(1, LEDS_COUNT + 1)],
    )
    session.add(current)
    session.flush()
    return current


def get_current_camera_settings(session: Session) -> CameraSettings:
    """Retourne la ligne courante des réglages caméra en DB."""
    return _get_or_create_current(session)


def get_camera_settings(session: Session) -> dict:
    """Retourne les listes de valeurs et les réglages courants depuis la DB."""
    current = _get_or_create_current(session)
    return {
        'apertureValues': [
            float(row.value) for row in session.query(ApertureValue).order_by(ApertureValue.id.asc()).all()
        ],
        'currentApertureValue': float(current.aperture_value.value),
        'isoValues': [float(row.value) for row in session.query(IsoValue).order_by(IsoValue.id.asc()).all()],
        'currentIsoValue': float(current.iso_value.value),
        'shutterSpeedValues': [
            float(row.value)
            for row in session.query(AbsoluteShutterSpeedValue).order_by(AbsoluteShutterSpeedValue.id.asc()).all()
        ],
        'currentShutterSpeedValue': float(current.absolute_shutter_speed_value.value),
        'absoluteLedPowers': [power.value for power in current.absolute_led_powers],
    }


def persist_current_camera_settings(session: Session) -> None:
    """Met à jour la ligne courante en DB depuis la caméra (crée la ligne si besoin)."""
    current = _get_or_create_current(session)
    ids = _current_ids_from_camera(session)
    current.aperture_value_id = ids['aperture_value_id']
    current.iso_value_id = ids['iso_value_id']
    current.absolute_shutter_speed_value_id = ids['absolute_shutter_speed_value_id']


def set_absolute_led_power(session: Session, led_index: int, value: float) -> None:
    """Sets the absolute power of LED `led_index` (1..N) in the current settings."""
    current = _get_or_create_current(session)
    next(power for power in current.absolute_led_powers if power.led_index == led_index).value = value


def snapshot_current_camera_settings(session: Session) -> CameraSettings:
    """Duplique la ligne courante pour figer les réglages d'une acquisition."""
    current = _get_or_create_current(session)
    snapshot = CameraSettings(
        aperture_value_id=current.aperture_value_id,
        iso_value_id=current.iso_value_id,
        absolute_shutter_speed_value_id=current.absolute_shutter_speed_value_id,
        is_current=False,
        absolute_led_powers=[
            AbsoluteLedPower(led_index=power.led_index, value=power.value) for power in current.absolute_led_powers
        ],
    )
    session.add(snapshot)
    session.flush()
    return snapshot


def refresh_available_camera_values(session: Session) -> None:
    """Vide puis remplit les tables de valeurs caméra depuis l'appareil connecté."""
    session.query(ApertureValue).delete()
    session.query(IsoValue).delete()
    session.query(AbsoluteShutterSpeedValue).delete()
    session.flush()

    settings = camera.get().get_settings()
    for model, values_key in (
        (ApertureValue, 'apertureValues'),
        (IsoValue, 'isoValues'),
        (AbsoluteShutterSpeedValue, 'shutterSpeedValues'),
    ):
        for index, value in enumerate(settings.get(values_key, [])):
            session.add(model(value=float(value), api_key=str(index + 1)))
