import { memo, useState } from 'react';
import { toast } from 'sonner';
import { useUpdateAbsoluteLedPower } from '@/api/mutations/camera.mutations';
import { Slider } from '@/components/ui/slider';

const POWER_STEP = 0.05;

interface AbsoluteLedPowerColumnProps {
  index: number;
  power: number;
  disabled: boolean;
}

function AbsoluteLedPowerColumn({ index, power, disabled }: AbsoluteLedPowerColumnProps) {
  // Local while dragging, saved on release.
  const [draft, setDraft] = useState<number | null>(null);
  const { mutate: updateAbsoluteLedPower } = useUpdateAbsoluteLedPower({
    onError: () => {
      toast.error(`Impossible de régler la puissance de la LED ${index}.`);
    },
    onSettled: () => setDraft(null),
  });
  const value = draft ?? power;

  return (
    // Fixed width: otherwise each column is as wide as its value, and changing one shifts all the others.
    <div className="flex w-10 flex-col items-center gap-2">
      <span className="text-sm font-medium text-gray-700">{index}</span>
      <div className="flex h-32 justify-center">
        <Slider
          aria-label={`Puissance absolue de la LED ${index}`}
          disabled={disabled}
          max={1}
          min={0}
          orientation="vertical"
          step={POWER_STEP}
          value={[value]}
          onValueChange={(v) => setDraft(v[0] ?? 0)}
          onValueCommit={(v) => updateAbsoluteLedPower({ index, value: v[0] ?? 0 })}
        />
      </div>
      <span className="text-xs text-gray-500 tabular-nums">{value.toFixed(2)}</span>
    </div>
  );
}

interface AbsoluteLedPowersProps {
  absoluteLedPowers: Array<number>;
  isLocked: boolean;
}

/** Absolute power of each LED: a scenario LED is asked this power × its relative power, like shutter speeds. */
const AbsoluteLedPowers = memo(function AbsoluteLedPowers({ absoluteLedPowers, isLocked }: AbsoluteLedPowersProps) {
  return (
    <div className="flex w-full flex-col gap-3">
      <div className="flex flex-col gap-1">
        <h3 className="font-semibold text-gray-950">Puissances des LEDs</h3>
        <p className="text-xs text-gray-500">
          Puissances absolues, multipliées par les puissances relatives des scénarios. Pas encore appliquées au matériel
          : les LEDs s’allument à fond.
        </p>
      </div>
      <div className="flex justify-between gap-1">
        {absoluteLedPowers.map((power, i) => (
          <AbsoluteLedPowerColumn disabled={isLocked} index={i + 1} key={i} power={power} />
        ))}
      </div>
    </div>
  );
});

export default AbsoluteLedPowers;
