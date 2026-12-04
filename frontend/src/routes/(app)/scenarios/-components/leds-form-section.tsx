import { useMemo } from 'react';
import { useFieldArray, useFormContext, useWatch } from 'react-hook-form';
import LedColumn from './led-column';
import InspectModeToggle from './inspect-mode-toggle';
import {
  ledInspectModeTarget,
  parseLedValueFromInspectModeTarget,
  useScenarioInspectMode,
} from './scenario-inspect-mode-context';
import type { UpsertScenarioPayload } from '@/schemas/scenario.schemas';
import type { LedValue } from '@/types/led.types';
import { FormLabel } from '@/components/ui/form';
import { Separator } from '@/components/ui/separator';
import { LEDS_COUNT, LED_SPECIAL_VALUES, LED_VALUES } from '@/types/led.types';
import { useGetRelativeLedPowerValues } from '@/api/queries/relative-led-power-value.queries';
import { cn } from '@/lib/utils';

interface LedsFormSectionProps {
  disabled?: boolean;
}

const LedsFormSection = ({ disabled = false }: LedsFormSectionProps) => {
  const { data: powerOptions = [], isLoading } = useGetRelativeLedPowerValues();
  const { activeInspectMode, startInspectMode, clearInspectMode } = useScenarioInspectMode();
  const form = useFormContext<UpsertScenarioPayload>();
  const ledsWatch = useWatch({
    control: form.control,
    name: 'leds',
  });
  const { append: appendLed, remove: removeLed } = useFieldArray({ control: form.control, name: 'leds' });

  const selectedByLedValue = useMemo(() => {
    const map = new Map<string, { index: number; relativePowerId: number }>();
    for (let i = 0; i < ledsWatch.length; i += 1) {
      const ledItem = ledsWatch[i];
      map.set(ledItem.value, { index: i, relativePowerId: ledItem.relativePowerId });
    }
    return map;
  }, [ledsWatch]);

  const triedLed = parseLedValueFromInspectModeTarget(activeInspectMode);
  const isTrying = triedLed !== null;
  // A locked scenario can only be tried with its own LEDs, like its shutter speeds.
  const canTry = (ledValue: LedValue) => !disabled || selectedByLedValue.has(ledValue);

  const toggleTrial = () => {
    if (isTrying) {
      clearInspectMode();
      return;
    }
    const first = LED_VALUES.find((ledValue) => selectedByLedValue.has(ledValue)) ?? LED_VALUES[0];
    startInspectMode(ledInspectModeTarget(first));
  };

  if (isLoading || powerOptions.length === 0) {
    return (
      <div className="flex w-3/4 flex-col gap-8 rounded-lg bg-white p-6 shadow-lg">
        <h3 className="text-brand-600">Gestion des LEDs</h3>
        <p className="text-muted-foreground text-sm">Chargement des puissances LED disponibles…</p>
      </div>
    );
  }

  const minPowerId = powerOptions[0].id;
  const maxPowerId = powerOptions[powerOptions.length - 1].id;

  const renderColumn = (ledValue: LedValue) => {
    const selected = selectedByLedValue.get(ledValue);
    // No slider for these two: "Aucune" is off, "Toutes" is at full power (the hardware cannot dim them all).
    const fixedPowerId = ledValue === 'NO_LED' ? minPowerId : ledValue === 'ALL_LEDS' ? maxPowerId : undefined;

    return (
      <LedColumn
        key={ledValue}
        ledValue={ledValue}
        powerOptions={powerOptions}
        disabled={disabled}
        isSelected={selected !== undefined}
        relativePowerId={selected?.relativePowerId ?? fixedPowerId ?? minPowerId}
        fieldIndex={selected?.index}
        onToggle={(checked, currentPowerId) => {
          if (checked) {
            appendLed({ value: ledValue, relativePowerId: fixedPowerId ?? currentPowerId });
            return;
          }
          if (selected) {
            removeLed(selected.index);
          }
        }}
        isTrying={isTrying}
        isTried={triedLed === ledValue}
        canTry={canTry(ledValue)}
        onTry={() => startInspectMode(ledInspectModeTarget(ledValue))}
      />
    );
  };

  return (
    <div
      className={cn(
        'flex w-3/4 flex-col gap-8 rounded-lg border border-transparent bg-white p-6 shadow-lg transition-colors',
        isTrying && 'border-warning-400 bg-warning-50/50'
      )}
    >
      <div className="flex items-center justify-between gap-4">
        <h3 className="text-brand-600">Gestion des LEDs</h3>
        <InspectModeToggle active={isTrying} onToggle={toggleTrial} />
      </div>
      <div className="flex flex-col gap-3">
        <FormLabel>
          {isTrying ? 'Cliquez sur une LED pour l’essayer' : 'Veuillez sélectionner au moins une LED à utiliser'}
        </FormLabel>
        <p className="text-xs text-gray-500">
          Puissances relatives : chacune multiplie la puissance absolue de la LED, réglée dans l’onglet Caméra.
        </p>
        <div className="flex justify-between gap-2">
          {LED_VALUES.slice(0, LEDS_COUNT).map(renderColumn)}
          <Separator className="mx-1" orientation="vertical" />
          {LED_SPECIAL_VALUES.map(renderColumn)}
        </div>
      </div>
    </div>
  );
};

export default LedsFormSection;
