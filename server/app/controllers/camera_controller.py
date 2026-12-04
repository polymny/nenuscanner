import logging
import subprocess
from datetime import datetime

from flask.views import MethodView
from flask_smorest import Blueprint, abort

from ..constants.leds import LEDS_COUNT
from ..dtos.camera_dto import (
    CameraAbsoluteLedPowerUpdateSchema,
    CameraFocusAreaUpdateSchema,
    CameraSettingsSchema,
    CameraSettingUpdateSchema,
)
from ..models.shutter_speed_value import ShutterSpeedValue
from ..paths import SERVER_ROOT
from ..services.acquisition_service import running_acquisition_id
from ..services.camera_settings_service import (
    get_camera_settings,
    get_current_camera_settings,
    refresh_available_camera_values,
    set_absolute_led_power,
    set_camera_setting,
)
from ... import camera, config
from ...db import db_session

logger = logging.getLogger(__name__)

blp = Blueprint('camera', __name__, description='Réglages caméra')


@blp.route('/settings')
class CameraSettingsController(MethodView):
    @blp.response(200, CameraSettingsSchema)
    def get(self):
        """Retourne les réglages ISO, temps de pose et ouverture de la caméra."""
        try:
            return get_camera_settings(db_session)
        except ValueError as error:
            abort(400, message=str(error))

    @blp.arguments(CameraSettingUpdateSchema)
    @blp.response(204)
    def patch(self, payload):
        """Applique un réglage caméra (ISO, temps de pose ou ouverture) et persiste l'état courant en DB."""
        try:
            set_camera_setting(db_session, payload['setting'], payload['value'])
            db_session.commit()

        except ValueError as error:
            db_session.rollback()
            abort(400, message=str(error))
        except Exception:
            db_session.rollback()
            raise


@blp.route('/absolute-led-powers/<int:index>')
class CameraAbsoluteLedPowerController(MethodView):
    @blp.arguments(CameraAbsoluteLedPowerUpdateSchema)
    @blp.response(204)
    def put(self, payload, index):
        """Règle la puissance absolue de la LED n° `index` (1..N), que multiplie la puissance relative des scénarios."""
        if running_acquisition_id() is not None:
            abort(409, message='acquisition-running')
        if not 1 <= index <= LEDS_COUNT:
            abort(404, message='led-not-found')
        try:
            set_absolute_led_power(db_session, index, payload['value'])
            db_session.commit()
        except ValueError as error:
            db_session.rollback()
            abort(400, message=str(error))


@blp.route('/change')
class CameraChangeController(MethodView):
    @blp.response(204)
    def post(self):
        """Réinitialise les valeurs caméra disponibles depuis l'appareil connecté."""
        try:
            refresh_available_camera_values(db_session)
            db_session.commit()
        except ValueError as error:
            db_session.rollback()
            abort(400, message=str(error))
        except Exception:
            db_session.rollback()
            raise


@blp.route('/autofocus')
class CameraAutofocusController(MethodView):
    @blp.response(204)
    def post(self):
        """Déclenche l'autofocus de la caméra."""
        camera.get().autofocus()


@blp.route('/focus-area')
class CameraFocusAreaController(MethodView):
    @blp.arguments(CameraFocusAreaUpdateSchema)
    @blp.response(204)
    def post(self, payload):
        """Déplace la zone AF (format 3:2) puis déclenche l'autofocus."""
        camera.get().set_focus_area(payload['x'], payload['y'])


@blp.route('/calibration-capture')
class CameraCalibrationCaptureController(MethodView):
    @blp.response(200)
    def post(self):
        """Capture une photo pour chaque temps de pose disponible sur la caméra."""
        try:
            current = get_current_camera_settings(db_session)
        except ValueError as error:
            abort(400, message=str(error))
        shutter_speeds = db_session.query(ShutterSpeedValue).order_by(ShutterSpeedValue.value).all()

        session_dir = SERVER_ROOT / 'data' / 'camera_calibration' / datetime.now().strftime('%Y%m%d-%H%M%S')
        session_dir.mkdir(parents=True, exist_ok=True)

        cam = camera.get()
        images: list[dict] = []

        for index, shutter_speed in enumerate(shutter_speeds, start=1):
            label = f'{float(shutter_speed.value):g}'.replace('.', '_')
            base = f'{index:03d}-shutter-{label}'
            raw_path = session_dir / f'{base}.{cam.raw_extension}'
            preview_path = session_dir / f'{base}.jpg'

            cam.capture(
                str(raw_path),
                str(preview_path),
                shutterspeed=shutter_speed.raw_value,
                iso=current.iso_value.raw_value,
                aperture=current.aperture_value.raw_value,
            )

            images.append(
                {
                    'shutterSpeed': float(shutter_speed.value),
                    'rawPath': str(raw_path.relative_to(SERVER_ROOT)),
                    'previewPath': str(preview_path.relative_to(SERVER_ROOT)),
                }
            )

        return {
            'directory': str(session_dir.relative_to(SERVER_ROOT)),
            'images': images,
        }


@blp.route('/restart-stream')
class CameraRestartStreamController(MethodView):
    @blp.response(204)
    def post(self):
        """Redémarre MediaMTX, qui diffuse le flux live de la caméra."""
        # None in local dev, where MediaMTX is not a systemd unit (the default keeps the Pi's config.py unchanged).
        command = getattr(config, 'MEDIAMTX_RESTART_COMMAND', ['systemctl', '--user', 'restart', 'mediamtx'])
        if command is None:
            return
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as error:
            logger.error('MediaMTX restart failed: %s', error)
            abort(500, message='stream-restart-failed')
        if result.returncode != 0:
            logger.error('MediaMTX restart failed: %s', result.stderr.strip())
            abort(500, message='stream-restart-failed')
