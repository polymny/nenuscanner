import { memo, useState } from 'react';
import { RotateCcw, RotateCw } from 'lucide-react';
import { toast } from 'sonner';
import { useTurnRig } from '@/api/mutations/rig.mutations';
import { useGetRigState } from '@/api/queries/rig.queries';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface TurntablePanelProps {
  isLocked: boolean;
}

const TurntablePanel = memo(function TurntablePanel({ isLocked }: TurntablePanelProps) {
  const { data: state, isError } = useGetRigState();
  const [degrees, setDegrees] = useState('30');

  const { mutate: turn, isPending: isTurning } = useTurnRig({
    onError: () => {
      toast.error('Impossible de tourner le plateau.');
    },
  });

  const step = Number(degrees);
  const isStepValid = Number.isInteger(step) && step >= 1 && step <= 360;
  const isMoving = isTurning || state?.turntable.moving === true;
  const isDisabled = !state || isLocked || isMoving || !isStepValid;

  return (
    <div className="flex w-full flex-col gap-4">
      <h3 className="font-semibold text-gray-950">Plateau tournant</h3>

      {isError && <p className="text-sm text-red-600">État du plateau indisponible.</p>}

      <div className="relative mx-auto flex aspect-square w-full max-w-48 flex-col items-center justify-center rounded-full border-2 border-gray-300 bg-gray-50">
        {/* Marker turning with the plate: shows where its 0° reference currently points. */}
        <div
          className="absolute inset-0 transition-transform duration-1000"
          style={{ transform: `rotate(${state?.turntable.angle ?? 0}deg)` }}
        >
          <div className="bg-brand-600 absolute top-1 left-1/2 h-4 w-1 -translate-x-1/2 rounded-full" />
        </div>
        <span className="text-2xl font-semibold text-gray-900">
          {state ? `${Math.round(state.turntable.angle * 100) / 100}°` : '–'}
        </span>
        {state?.turntable.connected === false && !isMoving ? (
          // Turning stays possible: it retries the connection.
          <span className="text-xs font-medium text-red-600">Plateau non connecté</span>
        ) : (
          <span className="text-xs text-gray-500">{isMoving ? 'En rotation…' : 'À l’arrêt'}</span>
        )}
      </div>

      <div className="flex items-center justify-center gap-2">
        <Button
          aria-label="Tourner dans le sens antihoraire"
          disabled={isDisabled}
          onClick={() => turn(-step)}
          size="icon"
          title="Tourner dans le sens antihoraire"
          type="button"
          variant="outline"
        >
          <RotateCcw className="size-4" />
        </Button>
        <div className="flex items-center gap-1">
          <Input
            aria-label="Angle de rotation en degrés"
            disabled={isLocked}
            className="w-20 text-center"
            max={360}
            min={1}
            onChange={(event) => setDegrees(event.target.value)}
            type="number"
            value={degrees}
          />
          <span className="text-sm text-gray-600">°</span>
        </div>
        <Button
          aria-label="Tourner dans le sens horaire"
          disabled={isDisabled}
          onClick={() => turn(step)}
          size="icon"
          title="Tourner dans le sens horaire"
          type="button"
          variant="outline"
        >
          <RotateCw className="size-4" />
        </Button>
      </div>
      <p className="text-center text-xs text-gray-500">
        Angle compté depuis le démarrage du serveur : le plateau n’a pas de capteur de position.
      </p>
    </div>
  );
});

export default TurntablePanel;
