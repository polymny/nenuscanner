from flask.views import MethodView
from flask_smorest import Blueprint, abort

from ..dtos.rig_dto import RigLedUpdateSchema, RigStateSchema, RigTurnSchema
from ..services.acquisition_service import running_acquisition_id
from ... import config, leds, turntable

blp = Blueprint('rig', __name__, description='État et pilotage direct du banc')


def _abort_if_acquisition_running() -> None:
    if running_acquisition_id() is not None:
        abort(409, message='acquisition-running')


@blp.route('/state')
class RigStateController(MethodView):
    @blp.response(200, RigStateSchema)
    def get(self):
        """Retourne la luminosité des LEDs et l'état du plateau (angle compté depuis le démarrage du serveur)."""
        plate = turntable.get()
        return {
            'leds': leds.get().values(),
            'turntable': {'angle': plate.angle, 'moving': plate.moving, 'connected': plate.connected},
            'runningAcquisitionId': running_acquisition_id(),
        }


@blp.route('/leds')
class RigLedsController(MethodView):
    @blp.arguments(RigLedUpdateSchema)
    @blp.response(204)
    def put(self, payload):
        """Allume ou éteint toutes les LEDs."""
        _abort_if_acquisition_running()
        if payload['on']:
            leds.get().on()
        else:
            leds.get().off()


@blp.route('/leds/<int:index>')
class RigLedController(MethodView):
    @blp.arguments(RigLedUpdateSchema)
    @blp.response(204)
    def put(self, payload, index):
        """Allume la LED n° `index` (1..N) seule, ou l'éteint."""
        _abort_if_acquisition_running()
        if not 1 <= index <= len(config.LEDS_UUIDS):
            abort(404, message='led-not-found')
        led = leds.get().get_by_uuid(int(config.LEDS_UUIDS[index - 1]))
        if payload['on']:
            # One LED, all or none, like the scenarios: never a mix.
            leds.get().off()
            led.on()
        else:
            led.off()


@blp.route('/turntable/turn')
class RigTurnController(MethodView):
    @blp.arguments(RigTurnSchema)
    @blp.response(204)
    def post(self, payload):
        """Tourne le plateau et attend la fin du mouvement."""
        _abort_if_acquisition_running()
        try:
            turntable.get().turn(payload['degrees'])
        except RuntimeError as error:
            abort(503, message=str(error))
