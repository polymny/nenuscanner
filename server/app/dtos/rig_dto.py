from marshmallow import Schema, fields, validate


class RigTurntableStateSchema(Schema):
    class Meta:
        ordered = True

    angle = fields.Integer(required=True)
    moving = fields.Boolean(required=True)
    # False when the plate does not answer (unplugged, powered off).
    connected = fields.Boolean(required=True)


class RigStateSchema(Schema):
    class Meta:
        ordered = True

    # Brightness in [0, 1] of LEDs 1..N.
    leds = fields.List(fields.Float(), required=True)
    turntable = fields.Nested(RigTurntableStateSchema, required=True)
    # The rig must not be touched while an acquisition runs.
    runningAcquisitionId = fields.Integer(required=True, allow_none=True)


class RigLedUpdateSchema(Schema):
    class Meta:
        ordered = True

    on = fields.Boolean(required=True)


class RigTurnSchema(Schema):
    class Meta:
        ordered = True

    # Firmware range; 0 is meaningless.
    degrees = fields.Integer(
        required=True, validate=[validate.Range(min=-360, max=360), validate.NoneOf([0], error='zero-degrees')]
    )
