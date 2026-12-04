import { memo, useEffect, useState } from 'react';
import { useFormContext } from 'react-hook-form';
import type { UpsertScenarioPayload } from '@/schemas/scenario.schemas';
import type { LedValue } from '@/types/led.types';
import type { RelativeLedPowerValueOption } from '@/types/relative-led-power-value.types';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import { cn } from '@/lib/utils';
import { getLedValueLabel } from '@/types/led.types';

export interface LedColumnProps {
  ledValue: LedValue;
  powerOptions: Array<RelativeLedPowerValueOption>;
  disabled?: boolean;
  isSelected: boolean;
  relativePowerId: number;
  fieldIndex?: number;
  onToggle: (checked: boolean, relativePowerId: number) => void;
  /** Trial mode of the LED section: clicking the column or moving its slider tries this LED. */
  isTrying: boolean;
  isTried: boolean;
  canTry: boolean;
  onTry: () => void;
}

const SHORT_LABELS: Partial<Record<LedValue, string>> = { ALL_LEDS: 'Toutes', NO_LED: 'Aucune' };

const LedColumn = ({
  ledValue,
  powerOptions,
  disabled = false,
  isSelected,
  relativePowerId,
  fieldIndex,
  onToggle,
  isTrying,
  isTried,
  canTry,
  onTry,
}: LedColumnProps) => {
  const form = useFormContext<UpsertScenarioPayload>();
  // The hardware cannot dim all LEDs at once: "Toutes" has a fixed level, like "Aucune".
  const hasSlider = ledValue !== 'NO_LED' && ledValue !== 'ALL_LEDS';

  const [powerIndex, setPowerIndex] = useState<number | null>(null);
  const activeIndex =
    powerIndex ??
    Math.max(
      0,
      powerOptions.findIndex((option) => option.id === relativePowerId)
    );
  const selectedOption = powerOptions[activeIndex] ?? powerOptions[0];

  useEffect(() => {
    if (isSelected) setPowerIndex(powerOptions.findIndex((option) => option.id === relativePowerId));
  }, [isSelected, relativePowerId, powerOptions]);

  const tryIt = () => {
    if (isTrying && canTry && !isTried) onTry();
  };

  return (
    <div
      className={cn(
        'flex w-14 flex-col items-center gap-3 rounded-lg border px-1 py-3 transition-colors',
        isSelected ? 'border-brand-600 bg-brand-50' : 'border-gray-200',
        isTrying && canTry && 'cursor-pointer',
        isTrying && !canTry && 'cursor-not-allowed opacity-50',
        isTried && 'ring-warning-600 bg-warning-50 ring-3'
      )}
      onClick={tryIt}
    >
      <button
        aria-label={isTrying ? `Essayer : ${getLedValueLabel(ledValue)}` : getLedValueLabel(ledValue)}
        className={cn('text-sm font-medium text-gray-700', !isTrying && 'cursor-default')}
        disabled={!isTrying || !canTry}
        title={getLedValueLabel(ledValue)}
        type="button"
      >
        {SHORT_LABELS[ledValue] ?? ledValue}
      </button>

      <div className="flex h-40 justify-center">
        {hasSlider && (
          <Slider
            aria-label={`Puissance relative : ${getLedValueLabel(ledValue)}`}
            disabled={disabled}
            max={powerOptions.length - 1}
            min={0}
            orientation="vertical"
            rangeBgColor={isSelected ? 'bg-brand-600' : 'bg-brand-600/50'}
            step={1}
            value={[activeIndex]}
            onValueChange={(v) => {
              setPowerIndex(v[0] ?? 0);
              tryIt();
            }}
            onValueCommit={(v) => {
              const nextOption = powerOptions[v[0] ?? 0];
              if (fieldIndex === undefined) return;
              form.setValue(`leds.${fieldIndex}.relativePowerId`, nextOption.id, {
                shouldDirty: true,
                shouldValidate: true,
              });
            }}
          />
        )}
      </div>
      <span className="h-4 text-xs text-gray-500">
        {hasSlider ? `×${Number(selectedOption.value).toFixed(1)}` : ''}
      </span>

      {/* The switch edits the scenario, even while trying: it must not also try the LED. */}
      <span onClick={(event) => event.stopPropagation()}>
        <Switch
          aria-label={`Utiliser : ${getLedValueLabel(ledValue)}`}
          className="data-[state=checked]:bg-brand-600"
          checked={isSelected}
          disabled={disabled}
          onCheckedChange={(checked) => onToggle(checked, selectedOption.id)}
        />
      </span>
    </div>
  );
};

export default memo(
  LedColumn,
  (prev, next) =>
    prev.ledValue === next.ledValue &&
    prev.powerOptions === next.powerOptions &&
    prev.disabled === next.disabled &&
    prev.isSelected === next.isSelected &&
    prev.relativePowerId === next.relativePowerId &&
    prev.fieldIndex === next.fieldIndex &&
    prev.isTrying === next.isTrying &&
    prev.isTried === next.isTried &&
    prev.canTry === next.canTry
);
