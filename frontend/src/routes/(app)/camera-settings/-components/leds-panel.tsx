import { memo, useState } from 'react';
import { Lightbulb, LightbulbOff } from 'lucide-react';
import { toast } from 'sonner';
import { useUpdateAbsoluteLedPower } from '@/api/mutations/camera.mutations';
import { useSetRigLed } from '@/api/mutations/rig.mutations';
import { useGetRigState } from '@/api/queries/rig.queries';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { cn } from '@/lib/utils';

interface LedColumnProps {
  index: number;
  power: number;
  powerValues: Array<number>;
  isOn: boolean;
  disabled: boolean;
  onToggle: () => void;
}

function LedColumn({ index, power, powerValues, isOn, disabled, onToggle }: LedColumnProps) {
  // The slider moves along the powers the driver offers. Local while dragging, saved on release.
  const [draft, setDraft] = useState<number | null>(null);
  const { mutate: updateAbsoluteLedPower } = useUpdateAbsoluteLedPower({
    onError: () => {
      toast.error(`Impossible de régler la puissance de la LED ${index}.`);
    },
    onSettled: () => setDraft(null),
  });
  const position = draft ?? Math.max(0, powerValues.indexOf(power));
  const value = powerValues[position] ?? power;
  const label = `LED ${index} : ${isOn ? 'allumée' : 'éteinte'}`;

  return (
    // Fixed width: otherwise each column is as wide as its value, and changing one shifts all the others.
    <div className="flex w-10 flex-col items-center gap-2">
      <span className="text-sm font-medium text-gray-700">{index}</span>
      <div className="flex h-32 justify-center">
        <Slider
          aria-label={`Puissance absolue de la LED ${index}`}
          disabled={disabled}
          max={Math.max(0, powerValues.length - 1)}
          min={0}
          orientation="vertical"
          step={1}
          value={[position]}
          onValueChange={(v) => setDraft(v[0] ?? 0)}
          onValueCommit={(v) => updateAbsoluteLedPower({ index, value: powerValues[v[0] ?? 0] ?? 0 })}
        />
      </div>
      <span className="text-xs text-gray-500 tabular-nums">{value.toFixed(2)}</span>
      <button
        aria-label={label}
        aria-pressed={isOn}
        className={cn(
          'flex size-8 items-center justify-center rounded-full border transition-colors disabled:cursor-not-allowed disabled:opacity-60',
          isOn
            ? 'border-amber-400 bg-amber-300 text-amber-950 shadow-[0_0_12px_rgba(251,191,36,0.8)]'
            : 'border-gray-300 bg-white text-gray-500 hover:bg-gray-100'
        )}
        disabled={disabled}
        onClick={onToggle}
        title={label}
        type="button"
      >
        <Lightbulb className="size-4" />
      </button>
    </div>
  );
}

interface LedsPanelProps {
  absoluteLedPowers: Array<number>;
  ledPowerValues: Array<number>;
  isLocked: boolean;
}

/** Each LED's absolute power (a scenario LED is asked this power × its relative power, like shutter speeds) and a
 * button to switch it on or off right away. */
const LedsPanel = memo(function LedsPanel({ absoluteLedPowers, ledPowerValues, isLocked }: LedsPanelProps) {
  const { data: state } = useGetRigState();
  const { mutate: setLed } = useSetRigLed({
    onError: () => {
      toast.error('Impossible de piloter les LEDs.');
    },
  });

  const isDisabled = !state || isLocked;
  const litCount = state?.leds.filter((value) => value > 0).length ?? 0;

  return (
    <div className="flex w-full flex-col gap-3">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-semibold text-gray-950">LEDs</h3>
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
      <p className="text-xs text-gray-500">
        Puissances absolues, multipliées par les puissances relatives des scénarios. Pas encore appliquées au matériel :
        les LEDs s’allument à fond.
      </p>
      <div className="flex justify-between gap-1">
        {absoluteLedPowers.map((power, i) => {
          const isOn = (state?.leds[i] ?? 0) > 0;
          return (
            <LedColumn
              disabled={isDisabled}
              index={i + 1}
              isOn={isOn}
              key={i}
              // Only this LED on, unless it already is the only one lit: then off.
              onToggle={() => setLed({ index: i + 1, on: !(isOn && litCount === 1) })}
              power={power}
              powerValues={ledPowerValues}
            />
          );
        })}
      </div>
    </div>
  );
});

export default LedsPanel;
