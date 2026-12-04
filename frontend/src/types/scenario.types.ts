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

export interface ScenarioCompatibility {
  id: number;
  sameRelativeLedPowerValues: boolean;
  sameShutterSpeeds: boolean;
  samePosesCount: boolean;
}
