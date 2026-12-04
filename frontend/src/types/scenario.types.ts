import type { AcquisitionStatus } from './acquisition.types';
import type { LedValue } from './led.types';

export interface ScenarioLed {
  value: LedValue;
  relativePowerId: number;
}

export interface ScenarioSummary {
  id: number;
  name: string;
  leds: Array<ScenarioLed>;
  posesCount: number;
  relativeShutterSpeedIds: Array<number>;
}

export interface Scenario extends ScenarioSummary {
  acquisitions: Array<{ id: number; name: string }>;
  calibrations: Array<{ id: number; name: string; rigConfigurationId: number; status: AcquisitionStatus }>;
  updatedAt: string;
}

/** Compares two scenarios: their relative values. */
export interface ScenarioCompatibility {
  id: number;
  sameRelativeLedPowerValues: boolean;
  sameShutterSpeeds: boolean;
  samePosesCount: boolean;
}

/** What the compatibility indicators show. */
export interface CompatibilityFlags {
  sameLedPowers: boolean;
  sameShutterSpeeds: boolean;
  samePosesCount: boolean;
}

/** Compares a calibration with an acquisition started now: the effective values of its images with the ones the
 * acquisition would get from the current camera settings. */
export interface CalibrationCompatibility extends CompatibilityFlags {
  id: number;
}
