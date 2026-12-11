import { useRef, useState, type FormEvent, type ReactNode } from 'react';
import { ArrowRight, CalendarDays, ChevronDown, LoaderCircle, MapPin, Minus, Navigation, Plus, Sparkles } from 'lucide-react';
import type { useGeolocation } from '../hooks/useGeolocation';
import { translations, type Language } from '../i18n/translations';
import type { MetaResponse, PlanRequest, ZoneId } from '../types/api';
import { formatPkr } from '../utils/formatters';

export interface PlannerValues extends Pick<PlanRequest, 'days' | 'headcount' | 'meals_per_day'> {
  budget_pkr: number | null;
  zone_id: ZoneId;
}

interface PlannerFormProps {
  language: Language;
  values: PlannerValues;
  onChange: (patch: Partial<PlannerValues>) => void;
  zones: MetaResponse['zones'];
  location: Pick<ReturnType<typeof useGeolocation>, 'status' | 'requestLocation'>;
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
  language, values, onChange, zones, location, preferences, onPreferencesChange, isSubmitting, errorAlert, onSubmit, children,
}: PlannerFormProps) {
  const t = translations[language];
  const budgetInput = useRef<HTMLInputElement>(null);
  const [budgetError, setBudgetError] = useState<ReturnType<typeof validateBudget>>(null);
  const isLocating = location.status === 'locating';
  const hasGps = location.status === 'granted';
  const budget = values.budget_pkr;
  const personDays = values.days * values.headcount;
  const servings = personDays * values.meals_per_day;
  const validBudget = validateBudget(budget) === null;

  function updateBudget(budget_pkr: number | null) {
    setBudgetError(null);
    onChange({ budget_pkr });
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isLocating || isSubmitting) return;

    const error = validateBudget(budget);
    if (error || budget === null) {
      setBudgetError(error);
      budgetInput.current?.focus();
      return;
    }
    onSubmit(budget);
  }

  return (
    <div className="planner-layout">
      <form onSubmit={handleSubmit} noValidate className="planner-form panel">
        <fieldset disabled={isSubmitting} className="planner-fields">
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
                  <span>{meals}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <div className="field">
            <label htmlFor="zone" className="field-label">{t.zone}</label>
            <div className="select-control has-leading-icon">
              <MapPin className="select-leading" aria-hidden="true" />
              <select id="zone" name="zone_id" value={hasGps ? '' : values.zone_id}
                onChange={(event) => {
                  const selection = zones.find((zone) => zone.zone_id === event.currentTarget.value);
                  if (selection) onChange({ zone_id: selection.zone_id });
                }}
                aria-describedby={hasGps || location.status === 'fallback' ? 'location-hint' : undefined}
              >
                {hasGps && <option value="" disabled>{t.selectZone}</option>}
                {zones.map((zone) => <option key={zone.zone_id} value={zone.zone_id}>{language === 'en' ? zone.name_en : zone.name_ur}</option>)}
              </select>
              <ChevronDown className="select-chevron" aria-hidden="true" />
            </div>
            <button className="button button-soft location-button" type="button" disabled={isLocating} onClick={location.requestLocation}>
              {isLocating ? <LoaderCircle aria-hidden="true" className="motion-safe:animate-spin" /> : <Navigation aria-hidden="true" />}
              {isLocating ? t.locating : t.useMyLocation}
            </button>
            <div aria-live="polite">
              {hasGps && <p id="location-hint" className="field-hint">{t.gpsActive}</p>}
              {location.status === 'fallback' && <p id="location-hint" className="field-hint">{t.locationUnavailable}</p>}
            </div>
          </div>

          {children}

          <label className="field">
            <span className="field-label">{t.preferences}</span>
            <input className="text-input" type="text" name="preferences_text" value={preferences}
              onChange={(event) => onPreferencesChange(event.currentTarget.value)} placeholder={t.preferencesPlaceholder} />
          </label>
        </fieldset>

        {errorAlert}
        <button type="submit" className="button button-primary generate-button" disabled={isSubmitting || isLocating}>
          {isSubmitting ? <LoaderCircle aria-hidden="true" className="motion-safe:animate-spin" /> : <Sparkles aria-hidden="true" />}
          {isSubmitting ? t.planning : t.generatePlan}
          {!isSubmitting && <ArrowRight aria-hidden="true" />}
        </button>
      </form>

      <aside className="panel planner-summary" aria-labelledby="summary-title">
        <h2 id="summary-title" className="section-title"><CalendarDays aria-hidden="true" />{t.summary}</h2>
        <dl>
          <div><dt>{t.budgetShort}</dt><dd>{validBudget && budget !== null ? formatPkr(budget) : '—'}</dd></div>
          <div><dt>{t.servings}</dt><dd>{servings}</dd></div>
          <div><dt>{t.perPersonDay}</dt><dd>{validBudget && budget !== null ? formatPkr(budget / personDays) : '—'}</dd></div>
          <div><dt>{t.perPersonMeal}</dt><dd>{validBudget && budget !== null ? formatPkr(budget / servings) : '—'}</dd></div>
        </dl>
      </aside>
    </div>
  );
}
