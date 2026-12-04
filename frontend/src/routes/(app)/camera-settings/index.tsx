import { Link, createFileRoute } from '@tanstack/react-router';
import { Camera, Lock } from 'lucide-react';
import { toast } from 'sonner';
import CameraLivePreview from './-components/camera-live-preview';
import CameraSettingsForm from './-components/camera-settings-form';
import LedsPanel from './-components/leds-panel';
import TurntablePanel from './-components/turntable-panel';
import type { AxiosError } from 'axios';
import type { ApiError } from '@/lib/api-types';
import { useChangeCamera } from '@/api/mutations/camera.mutations';
import { useGetCameraSettings } from '@/api/queries/camera.queries';
import { useGetRigState } from '@/api/queries/rig.queries';
import InitializeCameraDialog, { isCameraNotInitialized } from '@/components/initialize-camera-dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { useMediamtxPlayerUrl } from '@/lib/mediamtx';

export const Route = createFileRoute('/(app)/camera-settings/')({
  component: RouteComponent,
});

function RouteComponent() {
  const playerUrl = useMediamtxPlayerUrl();
  const { data, error, isPending, isError } = useGetCameraSettings();
  const runningAcquisitionId = useGetRigState().data?.runningAcquisitionId ?? null;
  const isLocked = runningAcquisitionId !== null;
  const { mutate: changeCamera } = useChangeCamera({
    onSuccess: () => {
      toast.success('Caméra mise à jour.');
    },
    onError: () => {
      toast.error('Impossible de mettre à jour la caméra.');
    },
  });
  const settings = data ?? {
    apertureValues: [],
    currentApertureValue: 0,
    currentIsoValue: 0,
    absoluteLedPowers: [],
    ledPowerValues: [],
    currentShutterSpeedValue: 0,
    isoValues: [],
    shutterSpeedValues: [],
  };
  const showInitializeDialog = isCameraNotInitialized(error as AxiosError<ApiError> | null);

  return (
    <div className="bg-gray-25 flex h-full w-full flex-col items-start gap-6 px-20 py-8">
      <div className="flex w-full items-center justify-between gap-6">
        <h2 className="font-semibold text-gray-950">Réglages caméra</h2>
        <Button disabled={true} onClick={() => changeCamera()} size="sm" type="button" variant="outline">
          <Camera className="size-4" />
          Changer de caméra
        </Button>
      </div>
      {isLocked && (
        <Alert variant="warning">
          <Lock className="size-4" />
          <AlertDescription>
            Une acquisition est en cours : les réglages et le banc sont verrouillés jusqu&apos;à sa fin.{' '}
            <Link
              className="font-medium underline"
              params={{ 'acquisition-id': String(runningAcquisitionId) }}
              to="/acquisitions/$acquisition-id"
            >
              Voir l&apos;acquisition
            </Link>
          </AlertDescription>
        </Alert>
      )}
      <div className="mt-16 flex w-full flex-1 gap-6">
        <div className="flex w-1/2 flex-col gap-10 p-10">
          <TurntablePanel isLocked={isLocked} />
          <LedsPanel
            absoluteLedPowers={settings.absoluteLedPowers}
            isLocked={isLocked}
            ledPowerValues={settings.ledPowerValues}
          />
        </div>
        <Separator orientation="vertical" />

        <div className="flex w-1/2 flex-col items-center gap-10 p-10">
          <CameraLivePreview isLocked={isLocked} playerUrl={playerUrl} />
          <CameraSettingsForm
            isError={isError && !showInitializeDialog}
            isLocked={isLocked}
            isPending={isPending}
            settings={settings}
          />
        </div>
      </div>
      <InitializeCameraDialog open={showInitializeDialog} />
    </div>
  );
}
