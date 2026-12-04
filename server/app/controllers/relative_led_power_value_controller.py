from flask.views import MethodView
from flask_smorest import Blueprint

from ..dtos.relative_led_power_value_dto import RelativeLedPowerValueReadSchema
from ..models.relative_led_power_value import RelativeLedPowerValue
from ...db import db_session

blp = Blueprint('relative-led-power-value', __name__, description='Valeurs de puissance LED')


def _relative_led_power_value_to_dto(relative_led_power_value: RelativeLedPowerValue) -> dict:
    return {'id': relative_led_power_value.id, 'value': relative_led_power_value.value}


@blp.route('/')
class RelativeLedPowerValueController(MethodView):
    @blp.response(200, RelativeLedPowerValueReadSchema(many=True))
    def get(self):
        """Liste toutes les valeurs de puissance LED disponibles."""
        values = db_session.query(RelativeLedPowerValue).order_by(RelativeLedPowerValue.id.asc()).all()
        return [_relative_led_power_value_to_dto(value) for value in values]
