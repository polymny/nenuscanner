import type { VariantProps } from 'class-variance-authority';
import type { RigConfigurationEmojis } from './rig-configuration.types';
import type { LedValue } from './led.types';
import type { ScenarioSummary } from './scenario.types';
import type { badgeVariants } from '@/components/ui/badge';

export const ACQUISITION_STATUSES = ['PENDING', 'RUNNING', 'PAUSED', 'COMPLETED', 'FAILED'] as const;
export type AcquisitionStatus = (typeof ACQUISITION_STATUSES)[number];

export const acquisitionStatusBadges: Record<
  AcquisitionStatus,
  { badgeVariant: VariantProps<typeof badgeVariants>; label: string }
> = {
  FAILED: { badgeVariant: { variant: 'error' }, label: 'Échoué' },
  RUNNING: { badgeVariant: { variant: 'warning' }, label: 'En cours' },
  PAUSED: { badgeVariant: { variant: 'warning' }, label: 'En pause' },
  PENDING: { badgeVariant: { variant: 'default' }, label: 'En attente' },
  COMPLETED: { badgeVariant: { variant: 'success' }, label: 'Terminée' },
};

export interface Acquisition {
  id: number;
  name: string;
  thumbnail: string | null;
  artifactId: number | null;
  scenario: ScenarioSummary;
  calibrationId: number | null;
  rigConfigurationId: number;
  rigConfiguration: RigConfigurationEmojis;
  withPoseAutofocus: boolean;
  automaticPoseChange: boolean;
  status: AcquisitionStatus;
  isoValue: number;
  absoluteShutterSpeedValue: number;
  apertureValue: number;
  isCalibration: boolean;
  acquisitions?: Array<{ id: number; name: string }>;
  imagesCount: number;
  sizeBytes: number;
  createdAt: string;
  updatedAt: string;
}

export interface AcquisitionImage {
  id: number;
  imageUrl: string;
  acquisitionId: number;
  poseIndex: number;
  ledValue: LedValue | null;
  ledPowerRelative: number | null;
  shutterSpeedRelative: number | null;
}

export interface AcquisitionDetail extends Acquisition {
  images: Array<AcquisitionImage>;
}

export interface AcquisitionRunStartOrResumeResponse {
  jobId: string;
  acquisitionId: number;
}

export interface ScenarioProgressEvent {
  total: number;
  imageUrl?: string;
  step: number;
  poseIndex: number;
  poseTotal: number;
  hasMultiplePoses: boolean;
  ledIndex: number;
  ledTotal: number;
  ledValue: LedValue;
  ledPowerRelative: number;
  shutterSpeedIndex: number;
  shutterSpeedTotal: number;
  shutterSpeedRelative: number;
}
