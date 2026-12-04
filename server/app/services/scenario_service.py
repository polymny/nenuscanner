from sqlalchemy import func
from sqlalchemy.orm import Session

from . import exposure_service
from .camera_settings_service import get_current_camera_settings
from ..models.acquisition import Acquisition
from ..models.scenario import (
    Scenario,
    ScenarioLED,
    ScenarioShutterSpeed,
)


def scenario_summary_dto(scenario: Scenario) -> dict:
    return {
        'id': scenario.id,
        'name': scenario.name,
        'leds': [{'value': led.led_value, 'relativePowerId': led.relative_led_power_value_id} for led in scenario.leds],
        'posesCount': scenario.poses_count,
        'relativeShutterSpeedIds': [ss.relative_shutter_speed_value_id for ss in scenario.shutter_speeds],
    }


def apply_scenario_payload(scenario: Scenario, payload: dict) -> None:
    scenario.name = payload['name']

    scenario.leds = [
        ScenarioLED(led_value=led['value'], relative_led_power_value_id=led['relativePowerId'])
        for led in payload['leds']
    ]
    scenario.shutter_speeds = [
        ScenarioShutterSpeed(relative_shutter_speed_value_id=relative_shutter_speed_id)
        for relative_shutter_speed_id in payload['relativeShutterSpeedIds']
    ]
    scenario.poses_count = payload['posesCount']

    scenario.updated_at = func.now()


def scenarios_have_same_led_values(a: Scenario, b: Scenario) -> bool:
    values_a = sorted(led.led_value for led in a.leds)
    values_b = sorted(led.led_value for led in b.leds)
    return values_a == values_b


def scenarios_have_same_relative_led_power_values(a: Scenario, b: Scenario) -> bool:
    powers_by_led_value_a = {led.led_value: led.relative_led_power_value_id for led in a.leds}
    powers_by_led_value_b = {led.led_value: led.relative_led_power_value_id for led in b.leds}
    return powers_by_led_value_a == powers_by_led_value_b


def scenarios_have_same_shutter_speeds(a: Scenario, b: Scenario) -> bool:
    shutter_speeds_a = sorted(ss.relative_shutter_speed_value_id for ss in a.shutter_speeds)
    shutter_speeds_b = sorted(ss.relative_shutter_speed_value_id for ss in b.shutter_speeds)
    return shutter_speeds_a == shutter_speeds_b


def scenarios_have_same_poses_count(a: Scenario, b: Scenario) -> bool:
    return a.poses_count == b.poses_count


def scenario_compatibility(reference: Scenario, other: Scenario) -> dict:
    return {
        'id': other.id,
        'sameRelativeLedPowerValues': scenarios_have_same_relative_led_power_values(reference, other),
        'sameShutterSpeeds': scenarios_have_same_shutter_speeds(reference, other),
        'samePosesCount': scenarios_have_same_poses_count(reference, other),
    }


def compatible_scenarios_details(reference: Scenario, all_scenarios: list[Scenario]) -> list[dict]:
    return [
        scenario_compatibility(reference, other)
        for other in all_scenarios
        if other.id != reference.id and scenarios_have_same_led_values(reference, other)
    ]


# def compatible_scenario_ids(scenario: Scenario, all_scenarios: list[Scenario]) -> set[int]:
#     return {
#         other.id for other in all_scenarios if other.id != scenario.id and scenarios_are_compatible(scenario, other)
#     }


# def scenarios_are_compatible(a: Scenario, b: Scenario) -> bool:
#     return (
#         scenarios_have_same_leds(a, b)
#         and scenarios_have_same_shutter_speeds(a, b)
#         and scenarios_have_same_poses_count(a, b)
#     )


def duplicate_scenario(source: Scenario, new_name: str) -> Scenario:
    duplicated = Scenario(name=new_name, is_custom=True, poses_count=source.poses_count)

    duplicated.leds = [
        ScenarioLED(led_value=led.led_value, relative_led_power_value_id=led.relative_led_power_value_id)
        for led in source.leds
    ]
    duplicated.shutter_speeds = [
        ScenarioShutterSpeed(relative_shutter_speed_value_id=ss.relative_shutter_speed_value_id)
        for ss in source.shutter_speeds
    ]

    duplicated.updated_at = func.now()
    return duplicated


def calibrations_compatibility(session: Session, scenario: Scenario, calibrations: list[Acquisition]) -> list[dict]:
    """How each calibration with the same LEDs as `scenario` matches an acquisition of it started now: same effective
    LED powers and shutter speeds as its images (per LED: shutter speeds depend on it), same number of poses."""
    current = get_current_camera_settings(session)
    led_powers = {(led.led_value, exposure_service.led_power(session, current, led).id) for led in scenario.leds}
    shutter_speeds = {
        (led.led_value, exposure_service.shutter_speed(session, current, led, shutter_speed).id)
        for led in scenario.leds
        for shutter_speed in scenario.shutter_speeds
    }
    result = []
    for calibration in calibrations:
        if not scenarios_have_same_led_values(scenario, calibration.scenario):
            continue
        images = [image for image in calibration.images if image.scenario_led is not None]
        result.append(
            {
                'id': calibration.id,
                'sameLedPowers': led_powers
                == {(image.scenario_led.led_value, image.effective_led_power_value_id) for image in images},
                'sameShutterSpeeds': shutter_speeds
                == {(image.scenario_led.led_value, image.effective_shutter_speed_value_id) for image in images},
                'samePosesCount': calibration.scenario.poses_count == scenario.poses_count,
            }
        )
    return result
