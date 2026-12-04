import { memo, useState } from 'react';
import { Lightbulb, LightbulbOff, RotateCcw, RotateCw } from 'lucide-react';
import { toast } from 'sonner';
import { useSetRigLed, useTurnRig } from '@/api/mutations/rig.mutations';
import { useGetRigState } from '@/api/queries/rig.queries';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';

// LEDs drawn on a circle around the plate, LED 1 at the top, clockwise. Schematic: not the physical layout.
const RING_RADIUS_PERCENT = 42;

function ledPosition(index: number, count: number) {
  const angle = (2 * Math.PI * index) / count - Math.PI / 2;
  return {
    left: `${50 + RING_RADIUS_PERCENT * Math.cos(angle)}%`,
    top: `${50 + RING_RADIUS_PERCENT * Math.sin(angle)}%`,
  };
}

interface RigPanelProps {
  isLocked: boolean;
}

const RigPanel = memo(function RigPanel({ isLocked }: RigPanelProps) {
  const { data: state, isError } = useGetRigState();
  const [degrees, setDegrees] = useState('30');

  const { mutate: setLed } = useSetRigLed({
    onError: () => {
      toast.error('Impossible de piloter les LEDs.');
    },
  });
  const { mutate: turn, isPending: isTurning } = useTurnRig({
    onError: () => {
      toast.error('Impossible de tourner le plateau.');
    },
  });

  const step = Number(degrees);
  const isStepValid = Number.isInteger(step) && step >= 1 && step <= 360;
  const isMoving = isTurning || state?.turntable.moving === true;
  const isDisabled = !state || isLocked;
  const litCount = state?.leds.filter((value) => value > 0).length ?? 0;

  return (
    <div className="flex w-full flex-col gap-4">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-semibold text-gray-950">Banc</h3>
        <div className="flex gap-2">
          <Button disabled={isDisabled} onClick={() => setLed({ on: true })} size="sm" type="button" variant="outline">
            <Lightbulb className="size-4" />
            Tout allumer
          </Button>
          <Button disabled={isDisabled} onClick={() => setLed({ on: false })} size="sm" type="button" variant="outline">
            <LightbulbOff className="size-4" />
            Tout éteindre
          </Button>
        </div>
      </div>

      {isError && <p className="text-sm text-red-600">État du banc indisponible.</p>}

      <div className="relative mx-auto aspect-square w-full max-w-96">
        <div className="absolute inset-[22%] flex flex-col items-center justify-center rounded-full border-2 border-gray-300 bg-gray-50">
          {/* Marker turning with the plate: shows where its 0° reference currently points. */}
          <div
            className="absolute inset-0 transition-transform duration-1000"
            style={{ transform: `rotate(${state?.turntable.angle ?? 0}deg)` }}
          >
            <div className="bg-brand-600 absolute top-1 left-1/2 h-4 w-1 -translate-x-1/2 rounded-full" />
          </div>
          <span className="text-2xl font-semibold text-gray-900">{state ? `${state.turntable.angle}°` : '–'}</span>
          {state?.turntable.connected === false && !isMoving ? (
            // Turning stays possible: it retries the connection.
            <span className="text-xs font-medium text-red-600">Plateau non connecté</span>
          ) : (
            <span className="text-xs text-gray-500">{isMoving ? 'En rotation…' : 'À l’arrêt'}</span>
          )}
        </div>

        {state?.leds.map((value, index) => {
          const isOn = value > 0;
          const label = `LED ${index + 1} : ${isOn ? 'allumée' : 'éteinte'}`;
          return (
            <button
              aria-label={label}
              aria-pressed={isOn}
              disabled={isLocked}
              className={cn(
                'absolute flex size-9 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-60',
                isOn
                  ? 'border-amber-400 bg-amber-300 text-amber-950 shadow-[0_0_12px_rgba(251,191,36,0.8)]'
                  : 'border-gray-300 bg-white text-gray-500 hover:bg-gray-100'
              )}
              key={index}
              // Only this LED on, unless it already is the only one lit: then off.
              onClick={() => setLed({ index: index + 1, on: !(isOn && litCount === 1) })}
              style={ledPosition(index, state.leds.length)}
              title={label}
              type="button"
            >
              {index + 1}
            </button>
          );
        })}
      </div>

      <div className="flex items-center justify-center gap-2">
        <Button
          aria-label="Tourner dans le sens antihoraire"
          disabled={isDisabled || isMoving || !isStepValid}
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
          disabled={isDisabled || isMoving || !isStepValid}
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

export default RigPanel;
