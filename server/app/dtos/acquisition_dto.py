from marshmallow import EXCLUDE, Schema, fields, validate

from .base import ACQUISITION_STATUSES, NAME_VALIDATE
from .rig_configuration_dto import RigConfigurationEmojisSchema
from .scenario_dto import ScenarioSummarySchema


class CalibrationLinkedAcquisitionSchema(Schema):
    class Meta:
        ordered = True

    id = fields.Integer(required=True)
    name = fields.String(required=True)


class AcquisitionListQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE
        ordered = True

    artifactId = fields.Integer(required=True, validate=validate.Range(min=1))


class AcquisitionReadSchema(Schema):
    class Meta:
        ordered = True

    id = fields.Integer(required=True)
    name = fields.String(required=True)
    artifactId = fields.Integer(required=True, allow_none=True)
    calibrationId = fields.Integer(required=True, allow_none=True)
    rigConfigurationId = fields.Integer(required=True)
    rigConfiguration = fields.Nested(RigConfigurationEmojisSchema, required=True)
    profileId = fields.Integer(required=True, allow_none=True)
    withPoseAutofocus = fields.Boolean(required=True)
    automaticPoseChange = fields.Boolean(required=True)
    status = fields.String(required=True, validate=validate.OneOf(ACQUISITION_STATUSES))
    isoValue = fields.Float(required=True)
    absoluteShutterSpeedValue = fields.Float(required=True)
    apertureValue = fields.Float(required=True)
    isCalibration = fields.Boolean(required=True)
    createdAt = fields.DateTime(required=True)
    updatedAt = fields.DateTime(required=True)
    thumbnail = fields.String(required=True, allow_none=True)
    scenario = fields.Nested(ScenarioSummarySchema, required=True)
    acquisitions = fields.List(fields.Nested(CalibrationLinkedAcquisitionSchema), required=False)
    imagesCount = fields.Integer(required=True, dump_default=0)
    sizeBytes = fields.Integer(required=True, dump_default=0)


class AcquisitionImageReadSchema(Schema):
    class Meta:
        ordered = True

    id = fields.Integer(required=True)
    imageUrl = fields.String(required=True)
    acquisitionId = fields.Integer(required=True)
    poseIndex = fields.Integer(required=True)
    ledValue = fields.String(required=True, allow_none=True)
    ledPowerRelative = fields.Float(required=True, allow_none=True)
    shutterSpeedRelative = fields.Float(required=True, allow_none=True)


class AcquisitionDetailSchema(AcquisitionReadSchema):
    images = fields.Nested(AcquisitionImageReadSchema, many=True, required=True)


class AcquisitionRunStartSchema(Schema):
    class Meta:
        ordered = True

    jobId = fields.String(required=True)
    acquisitionId = fields.Integer(required=True)


class AcquisitionRunCancelSchema(Schema):
    class Meta:
        ordered = True

    jobId = fields.String(required=True)


class AcquisitionCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE
        ordered = True

    name = fields.String(required=True, validate=NAME_VALIDATE, pre_load=str.strip)
    artifactId = fields.Integer(required=True, validate=validate.Range(min=1))
    scenarioId = fields.Integer(required=True, allow_none=True, validate=validate.Range(min=1))
    calibrationId = fields.Integer(required=True, allow_none=True, validate=validate.Range(min=1))
    withPoseAutofocus = fields.Boolean(required=True)
    automaticPoseChange = fields.Boolean(required=True)


class AcquisitionCreateReturnSchema(Schema):
    class Meta:
        ordered = True

    id = fields.Integer(required=True)


class CalibrationListQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE
        ordered = True

    onlyCurrentRigConfiguration = fields.Boolean(load_default=False)
    status = fields.String(load_default=None, allow_none=True, validate=validate.OneOf(ACQUISITION_STATUSES))


class CalibrationCompatibilityQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE
        ordered = True

    scenarioId = fields.Integer(required=True)


class CalibrationCompatibilitySchema(Schema):
    class Meta:
        ordered = True

    id = fields.Integer(required=True)
    sameLedPowers = fields.Boolean(required=True)
    sameShutterSpeeds = fields.Boolean(required=True)
    samePosesCount = fields.Boolean(required=True)


class CalibrationCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE
        ordered = True

    name = fields.String(required=True, validate=NAME_VALIDATE, pre_load=str.strip)
    scenarioId = fields.Integer(required=True, allow_none=True, validate=validate.Range(min=1))
    withPoseAutofocus = fields.Boolean(required=True)
    automaticPoseChange = fields.Boolean(required=True)


class AcquisitionDownloadSchema(Schema):
    class Meta:
        unknown = EXCLUDE
        ordered = True

    acquisitionIds = fields.List(
        fields.Integer(validate=validate.Range(min=1)),
        required=True,
        validate=validate.Length(min=1),
    )
