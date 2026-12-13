import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { ChevronDown, LoaderCircle, MapPin, Minus, Navigation, Plus } from '../icons';
import type { useGeolocation } from '../hooks/useGeolocation';
import { translations, type Language } from '../i18n/translations';
import { searchLocations } from '../services/api';
import type { DietaryCondition, LocationSuggestion, MetaResponse, PlanRequest, ZoneId } from '../types/api';
import { formatPkr } from '../utils/formatters';

export interface PlannerValues extends Pick<PlanRequest, 'days' | 'headcount' | 'meals_per_day' | 'dietary_conditions'> {
  budget_pkr: number | null;
  zone_id: ZoneId;
}

interface PlannerFormProps {
  language: Language;
  values: PlannerValues;
  onChange: (patch: Partial<PlannerValues>) => void;
  zones: MetaResponse['zones'];
  dietaryOptions: MetaResponse['dietary_options'];
  location: Pick<ReturnType<typeof useGeolocation>, 'status' | 'requestLocation' | 'selectArea' | 'selectManualZone' | 'location_label'>;
  preferences: string;
  onPreferencesChange: (value: string) => void;
  isSubmitting: boolean;
  errorAlert?: ReactNode;
  onSubmit: (budget: number) => void;
  children: ReactNode;
}

interface StepperProps {
  label: string;
  count: number;
  max: number;
  addLabel: string;
  removeLabel: string;
  onChange: (count: number) => void;
}

const budgetPresets = [3000, 5000, 8000];
const budgetFormat = new Intl.NumberFormat('en-PK', { maximumFractionDigits: 20 });

function Stepper({ label, count, max, addLabel, removeLabel, onChange }: StepperProps) {
  return (
    <div className="field" role="group" aria-label={label}>
      <span className="field-label">{label}</span>
      <div className="stepper">
        <button type="button" aria-label={removeLabel} disabled={count <= 1} onClick={() => onChange(count - 1)}>
          <Minus aria-hidden="true" size={17} />
        </button>
        <output aria-label={label}>{count}</output>
        <button type="button" aria-label={addLabel} disabled={count >= max} onClick={() => onChange(count + 1)}>
          <Plus aria-hidden="true" size={17} />
        </button>
      </div>
    </div>
  );
}

function validateBudget(budget: PlannerValues['budget_pkr']) {
  if (budget === null) return 'budgetRequired';
  if (!Number.isSafeInteger(budget) || budget < 500) return 'budgetInvalid';
  return null;
}

export function PlannerForm({
  language, values, onChange, zones, dietaryOptions, location, preferences, onPreferencesChange, isSubmitting, errorAlert, onSubmit, children,
}: PlannerFormProps) {
  const t = translations[language];
  const budgetInput = useRef<HTMLInputElement>(null);
  const stepHeading = useRef<HTMLHeadingElement>(null);
  const previousStep = useRef(1);
  const [budgetError, setBudgetError] = useState<ReturnType<typeof validateBudget>>(null);
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [locationQuery, setLocationQuery] = useState(location.location_label ?? '');
  const [locationSuggestions, setLocationSuggestions] = useState<LocationSuggestion[]>([]);
  const [activeLocationIndex, setActiveLocationIndex] = useState(0);
  const [isSearchingLocations, setIsSearchingLocations] = useState(false);
  const [locationSearchFailed, setLocationSearchFailed] = useState(false);
  const [dietaryOpen, setDietaryOpen] = useState(values.dietary_conditions.length > 0);
  const [preferencesOpen, setPreferencesOpen] = useState(preferences.trim().length > 0);
  const isLocating = location.status === 'locating';
  const hasPreciseLocation = location.status === 'granted' || location.status === 'selected';
  const hasGps = location.status === 'granted';
  const budget = values.budget_pkr;

  useEffect(() => {
    if (previousStep.current !== step) {
      stepHeading.current?.focus();
      previousStep.current = step;
    }
  }, [step]);

  useEffect(() => {
    if (step === 3 && values.dietary_conditions.length > 0) setDietaryOpen(true);
    if (step === 3 && preferences.trim().length > 0) setPreferencesOpen(true);
  }, [step, values.dietary_conditions.length, preferences]);

  useEffect(() => {
    if (locationSuggestions.length > 0) {
      document.getElementById(`islamabad-area-option-${activeLocationIndex}`)?.scrollIntoView({ block: 'nearest' });
    }
  }, [activeLocationIndex, locationSuggestions.length]);

  useEffect(() => {
    if (location.status === 'selected' || locationQuery.trim().length < 3) {
      setLocationSuggestions([]);
      setIsSearchingLocations(false);
      setLocationSearchFailed(false);
      return;
    }

    const controller = new AbortController();
    const timeout = window.setTimeout(() => {
      setIsSearchingLocations(true);
      setLocationSearchFailed(false);
      void searchLocations(locationQuery.trim(), controller.signal)
        .then((suggestions) => {
          if (!controller.signal.aborted) {
            setLocationSuggestions(suggestions);
            setActiveLocationIndex(0);
          }
        })
        .catch((error: unknown) => {
          if (controller.signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) return;
          setLocationSuggestions([]);
          setLocationSearchFailed(true);
        })
        .finally(() => {
          if (!controller.signal.aborted) setIsSearchingLocations(false);
        });
    }, 250);
    return () => {
      window.clearTimeout(timeout);
      controller.abort();
    };
  }, [location.status, locationQuery]);

  function updateBudget(budget_pkr: number | null) {
    setBudgetError(null);
    onChange({ budget_pkr });
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isLocating || isSubmitting) return;

    if (step === 1) {
      const error = validateBudget(budget);
      if (error || budget === null) {
        setBudgetError(error);
        budgetInput.current?.focus();
        return;
      }
      setStep(2);
      return;
    }

    if (step === 2) {
      setStep(3);
      return;
    }

    const error = validateBudget(budget);
    if (error || budget === null) {
      setBudgetError(error);
      setStep(1);
      return;
    }
    onSubmit(budget);
  }

  function toggleDietaryCondition(condition: DietaryCondition, checked: boolean) {
    const selected = new Set(values.dietary_conditions);
    if (checked) {
      selected.add(condition);
      if (condition === 'high_bp') selected.delete('low_bp');
      if (condition === 'low_bp') selected.delete('high_bp');
    } else {
      selected.delete(condition);
    }
    onChange({ dietary_conditions: [...selected] });
  }

  function chooseLocation(suggestion: LocationSuggestion) {
    location.selectArea(suggestion);
    setLocationQuery(suggestion.label);
    setLocationSuggestions([]);
    setActiveLocationIndex(0);
  }

  return (
    <div className="planner-layout">
      <form onSubmit={handleSubmit} noValidate aria-busy={isSubmitting} className="planner-form">
        <div className="planner-progress" aria-label={t.plannerProgress}>
          <div className="planner-progress-copy">
            <h2 ref={stepHeading} tabIndex={-1}>{step === 1 ? t.stepHousehold : step === 2 ? t.stepLocation : t.stepNeeds}</h2>
            <p>{step === 3 ? t.optionalStepHint : t.stepHint}</p>
          </div>
          <div className="step-progress-track" role="progressbar" aria-valuemin={1} aria-valuemax={3} aria-valuenow={step} aria-label={t.plannerProgress}>
            <span style={{ width: `${(step / 3) * 100}%` }} />
          </div>
        </div>
        <fieldset disabled={isSubmitting} className="planner-fields">
          {step === 1 && <div className="planner-step" key="household">
          <div className="field">
            <label htmlFor="budget" className="field-label">{t.budget}</label>
            <div className="budget-control">
              <span className="budget-prefix" aria-hidden="true">Rs.</span>
              <input
                ref={budgetInput}
                id="budget"
                name="budget_pkr"
                type="number"
                inputMode="numeric"
                min={500}
                step={1}
                required
                value={budget ?? ''}
                placeholder={t.budgetPlaceholder}
                onBlur={() => setBudgetError(validateBudget(budget))}
                onChange={(event) => {
                  const amount = event.currentTarget.valueAsNumber;
                  updateBudget(Number.isNaN(amount) ? null : amount);
                }}
                aria-invalid={budgetError !== null}
                aria-describedby={budgetError ? 'budget-error' : undefined}
                className={budget === null ? 'budget-input' : 'budget-input has-value'}
              />
              {budget !== null && <span className="budget-display" aria-hidden="true">{budgetFormat.format(budget)}</span>}
            </div>
            {budgetError && <p id="budget-error" role="alert" className="field-error">{t[budgetError]}</p>}
            <div role="group" aria-label={t.budgetPresets} className="budget-presets">
              {budgetPresets.map((amount) => (
                <button key={amount} type="button" aria-pressed={amount === budget} onClick={() => updateBudget(amount)}>
                  {formatPkr(amount)}
                </button>
              ))}
            </div>
          </div>

          <div className="household-controls">
            <Stepper label={t.days} count={values.days} max={14} addLabel={t.increaseDays} removeLabel={t.decreaseDays} onChange={(days) => onChange({ days })} />
            <Stepper label={t.headcount} count={values.headcount} max={15} addLabel={t.increaseHeadcount} removeLabel={t.decreaseHeadcount} onChange={(headcount) => onChange({ headcount })} />
          </div>

          <fieldset className="field">
            <legend className="field-label">{t.mealsPerDay}</legend>
            <div className="meal-control">
              {([2, 3] as const).map((meals) => (
                <label key={meals}>
                  <input type="radio" className="sr-only" name="meals_per_day" value={meals} checked={values.meals_per_day === meals}
                    onChange={() => onChange({ meals_per_day: meals })} aria-label={meals === 2 ? t.twoMeals : t.threeMeals} />
                  <span>{meals === 2 ? t.twoMealsShort : t.threeMealsShort}</span>
                </label>
              ))}
            </div>
          </fieldset>
          </div>}

          {step === 2 && <div className="planner-step" key="location">
          <div className="field">
            <label htmlFor="islamabad-area" className="field-label">{t.searchIslamabadArea}</label>
            <input
              id="islamabad-area"
              className="text-input"
              type="search"
              autoComplete="off"
              value={locationQuery}
              placeholder={t.searchAreaPlaceholder}
              role="combobox"
              aria-autocomplete="list"
              aria-expanded={locationSuggestions.length > 0}
              aria-label={t.searchIslamabadArea}
              aria-controls={locationQuery.trim().length >= 3 && location.status !== 'selected' ? 'islamabad-area-results' : undefined}
              aria-activedescendant={locationSuggestions.length > 0 ? `islamabad-area-option-${activeLocationIndex}` : undefined}
              onKeyDown={(event) => {
                if (locationSuggestions.length > 0 && event.key === 'ArrowDown') {
                  event.preventDefault();
                  setActiveLocationIndex((index) => (index + 1) % locationSuggestions.length);
                } else if (locationSuggestions.length > 0 && event.key === 'ArrowUp') {
                  event.preventDefault();
                  setActiveLocationIndex((index) => (index - 1 + locationSuggestions.length) % locationSuggestions.length);
                } else if (locationSuggestions.length > 0 && event.key === 'Enter') {
                  event.preventDefault();
                  chooseLocation(locationSuggestions[activeLocationIndex]);
                } else if (event.key === 'Escape') {
                  setLocationQuery('');
                  setLocationSuggestions([]);
                }
              }}
              onChange={(event) => {
                if (hasPreciseLocation) location.selectManualZone(values.zone_id);
                setLocationSuggestions([]);
                setActiveLocationIndex(0);
                setIsSearchingLocations(false);
                setLocationSearchFailed(false);
                setLocationQuery(event.currentTarget.value);
              }}
            />
            {locationQuery.trim().length >= 3 && location.status !== 'selected' && (
              <div className="location-search-results">
                {isSearchingLocations && <p className="field-hint" role="status">{t.searchingAreas}</p>}
                {locationSearchFailed && <p className="field-hint" role="status">{t.locationSearchUnavailable}</p>}
                {!isSearchingLocations && !locationSearchFailed && locationSuggestions.length === 0 && (
                  <p className="field-hint" role="status">{t.noAreasFound}</p>
                )}
                <ul id="islamabad-area-results" role="listbox" aria-label={t.searchIslamabadArea}>
                  {locationSuggestions.map((suggestion, index) => (
                    <li id={`islamabad-area-option-${index}`} key={suggestion.label + ':' + suggestion.lat + ':' + suggestion.lng}
                      role="option" aria-selected={index === activeLocationIndex} className="location-search-option"
                      onMouseDown={(event) => event.preventDefault()} onClick={() => chooseLocation(suggestion)}>
                      <MapPin aria-hidden="true" size={16} />
                      <span>{suggestion.label}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <div className="manual-area-field">
              <label htmlFor="zone" className="field-label">{t.manualAreaFallback}</label>
            <div className="select-control has-leading-icon">
              <MapPin className="select-leading" aria-hidden="true" />
              <select id="zone" name="zone_id" value={hasPreciseLocation ? '' : values.zone_id}
                onChange={(event) => {
                  const selection = zones.find((zone) => zone.zone_id === event.currentTarget.value);
                  if (selection) {
                    setLocationQuery('');
                    location.selectManualZone(selection.zone_id);
                    onChange({ zone_id: selection.zone_id });
                  }
                }}
                aria-describedby={hasPreciseLocation || location.status === 'fallback' ? 'location-hint' : undefined}
              >
                {hasPreciseLocation && <option value="" disabled>{t.selectZone}</option>}
                {zones.map((zone) => <option key={zone.zone_id} value={zone.zone_id}>{language === 'en' ? zone.name_en : zone.name_ur}</option>)}
              </select>
              <ChevronDown className="select-chevron" aria-hidden="true" />
            </div>
            </div>
            <button className="button button-soft location-button" type="button" disabled={isLocating} onClick={() => { setLocationQuery(''); location.requestLocation(); }}>
              {isLocating ? <LoaderCircle aria-hidden="true" className="motion-safe:animate-spin" /> : <Navigation aria-hidden="true" />}
              {isLocating ? t.locating : t.useMyLocation}
            </button>
            <div aria-live="polite">
              {hasGps && <p id="location-hint" className="field-hint">{t.gpsActive}</p>}
              {location.status === 'selected' && location.location_label && <p id="location-hint" className="field-hint">{t.selectedArea}: {location.location_label}</p>}
              {location.status === 'fallback' && <p id="location-hint" className="field-hint">{t.locationUnavailable}</p>}
            </div>
          </div>
          </div>}

          {step === 3 && <div className="planner-step" key="needs">
          <details className="dietary-details" open={dietaryOpen} onToggle={(event) => setDietaryOpen(event.currentTarget.open)}>
            <summary>{t.dietaryRestrictions}</summary>
          <fieldset className="field dietary-field" aria-describedby="dietary-hint">
            <legend className="field-label">{t.dietaryRestrictions}</legend>
            <p id="dietary-hint" className="field-hint">{t.dietaryRestrictionsHint}</p>
            <ul className="dietary-options">
              {dietaryOptions.map((option) => (
                <li key={option.condition_id}>
                  <label>
                    <input
                      type="checkbox"
                      name="dietary_conditions"
                      value={option.condition_id}
                      checked={values.dietary_conditions.includes(option.condition_id)}
                      onChange={(event) => toggleDietaryCondition(option.condition_id, event.currentTarget.checked)}
                    />
                    <span>{language === 'en' ? option.name_en : option.name_ur}</span>
                  </label>
                </li>
              ))}
            </ul>
          </fieldset>
          </details>

          {children}

          <details className="preferences-details" open={preferencesOpen} onToggle={(event) => setPreferencesOpen(event.currentTarget.open)}>
            <summary>{t.preferences}</summary>
          <label className="field">
            <span className="field-label">{t.preferences}</span>
            <input className="text-input" type="text" name="preferences_text" value={preferences}
              onChange={(event) => onPreferencesChange(event.currentTarget.value)} placeholder={t.preferencesPlaceholder} />
          </label>
          </details>
          </div>}
        </fieldset>

        {errorAlert}
        <span role="status" className="sr-only">{isSubmitting ? t.planning : ''}</span>
        <div className="planner-step-footer">
          {step > 1 && <button type="button" className="button button-outline" disabled={isSubmitting} onClick={() => setStep((current) => (current === 3 ? 2 : 1))}>
            {t.back}
          </button>}
          <button type="submit" className="button button-primary generate-button" disabled={isSubmitting || isLocating}>
            {isSubmitting && <LoaderCircle aria-hidden="true" className="motion-safe:animate-spin" />}
            {isSubmitting ? t.planning : step === 3 ? t.generatePlan : t.continue}
          </button>
        </div>
      </form>
    </div>
  );
}
