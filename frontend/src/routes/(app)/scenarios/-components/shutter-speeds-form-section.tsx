import { useEffect, useMemo, useRef, useState } from 'react';
import { useFormContext, useWatch } from 'react-hook-form';
import { useScenarioInspectMode, useScenarioInspectModeTarget } from './scenario-inspect-mode-context';
import InspectModeToggle from './inspect-mode-toggle';
import type { UpsertScenarioPayload } from '@/schemas/scenario.schemas';
import { FormLabel } from '@/components/ui/form';
import { cn, formatNumberAsFractionOrDecimal } from '@/lib/utils';
import { useGetRelativeShutterSpeedValues } from '@/api/queries/relative-shutter-speed-value.queries';
import { RELATIVE_SHUTTER_SPEED_REFERENCE } from '@/types/relative-shutter-speed-value.types';

interface ShutterSpeedsFormSectionProps {
  disabled?: boolean;
}

const ShutterSpeedsFormSection = ({ disabled = false }: ShutterSpeedsFormSectionProps) => {
  const { data: options = [], isLoading } = useGetRelativeShutterSpeedValues();
  const { setShutterSpeedPreviewValue } = useScenarioInspectMode();
  const { isInspectMode, toggleInspectMode } = useScenarioInspectModeTarget('shutter-speeds');
  const prevIsInspectMode = useRef(isInspectMode);

  const referenceIndex = Math.max(
    0,
    options.findIndex((option) => option.value === RELATIVE_SHUTTER_SPEED_REFERENCE)
  );
  const [inspectIndex, setInspectIndex] = useState(referenceIndex);

  const form = useFormContext<UpsertScenarioPayload>();
  const relativeShutterSpeedIdsWatch = useWatch({
    control: form.control,
    name: 'relativeShutterSpeedIds',
  });

  const valueById = useMemo(() => new Map(options.map((option) => [option.id, option.value])), [options]);
  const sortRelativeShutterSpeedIdsByValue = (ids: Array<number>) =>
    [...ids].filter((id) => valueById.has(id)).sort((a, b) => (valueById.get(a) ?? 0) - (valueById.get(b) ?? 0));

  // A locked scenario can only be tried with its own shutter speeds (like its LEDs and poses, which are frozen).
  const canTry = (id: number) => !disabled || relativeShutterSpeedIdsWatch.includes(id);

  const tryShutterSpeed = (index: number) => {
    setInspectIndex(index);
    setShutterSpeedPreviewValue(options[index].value);
  };

  useEffect(() => {
    if (isInspectMode && !prevIsInspectMode.current) {
      const firstTriable = options.findIndex((option) => canTry(option.id));
      tryShutterSpeed(canTry(options[referenceIndex].id) || firstTriable < 0 ? referenceIndex : firstTriable);
    }
    prevIsInspectMode.current = isInspectMode;
  });

  const toggleShutterSpeed = (id: number) => {
    if (disabled) return;

    if (relativeShutterSpeedIdsWatch.includes(id)) {
      if (relativeShutterSpeedIdsWatch.length <= 1) return;
      form.setValue(
        'relativeShutterSpeedIds',
        relativeShutterSpeedIdsWatch.filter((currentId) => currentId !== id),
        { shouldValidate: true, shouldDirty: true, shouldTouch: true }
      );
      return;
    }

    form.setValue(
      'relativeShutterSpeedIds',
      sortRelativeShutterSpeedIdsByValue([...relativeShutterSpeedIdsWatch, id]),
      {
        shouldValidate: true,
        shouldDirty: true,
        shouldTouch: true,
      }
    );
  };

  if (isLoading || options.length === 0) {
    return (
      <div className="flex w-3/4 flex-col gap-8 rounded-lg bg-white p-6 shadow-lg">
        <h3 className="text-brand-600">Gestion des temps de pose</h3>
        <p className="text-muted-foreground text-sm">Chargement des temps de pose disponibles…</p>
      </div>
    );
  }

  return (
    <div
      className={cn(
        'flex w-3/4 flex-col gap-8 rounded-lg border border-transparent bg-white p-6 shadow-lg transition-colors',
        isInspectMode && 'border-warning-400 bg-warning-50/50'
      )}
    >
      <div className="flex items-center justify-between gap-4">
        <h3 className="text-brand-600">Gestion des temps de pose</h3>
        <div className="flex items-center gap-4">
          <InspectModeToggle active={isInspectMode} onToggle={toggleInspectMode} />
        </div>
      </div>
      <div className="flex flex-col gap-3">
        <FormLabel>
          {isInspectMode
            ? 'Cliquez sur un temps de pose pour l’essayer'
            : 'Veuillez sélectionner au moins un temps de pose'}
        </FormLabel>
        <div
          className="flex overflow-hidden rounded-xl border border-gray-200"
          role="group"
          aria-label="Temps de pose disponibles"
        >
          {options.map((option, index) => {
            const isSelected = relativeShutterSpeedIdsWatch.includes(option.id);
            const isInspectPreview = isInspectMode && inspectIndex === index;

            return (
              <button
                key={option.id}
                aria-label={formatNumberAsFractionOrDecimal(option.value)}
                aria-pressed={isSelected}
                className={cn(
                  'flex flex-1 items-center justify-center border-r border-gray-200 px-2 py-3 text-xs font-medium last:border-r-0',
                  'focus-visible:ring-brand-600 focus-visible:ring-2 focus-visible:ring-offset-1 focus-visible:outline-none',
                  'disabled:cursor-not-allowed disabled:opacity-50',
                  isSelected && isInspectPreview && 'bg-[#8d5893] text-white',
                  !isSelected && isInspectPreview && 'bg-warning-200',
                  isInspectPreview &&
                    'ring-warning-600 ring-5 ring-inset first:rounded-l-xl last:rounded-r-xl disabled:opacity-100',
                  !isInspectPreview && isSelected && 'bg-brand-600 text-white',
                  !isInspectPreview && !isSelected && 'bg-white text-gray-600 hover:bg-gray-100'
                )}
                // While trying, a click applies the shutter speed to the camera instead of editing the scenario.
                disabled={isInspectMode ? !canTry(option.id) : disabled}
                type="button"
                onClick={() => (isInspectMode ? tryShutterSpeed(index) : toggleShutterSpeed(option.id))}
              >
                {formatNumberAsFractionOrDecimal(option.value)}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default ShutterSpeedsFormSection;
