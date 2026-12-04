from marshmallow import Schema, fields


class RelativeLedPowerValueReadSchema(Schema):
    class Meta:
        ordered = True

    id = fields.Integer(required=True)
    value = fields.Float(required=True)
