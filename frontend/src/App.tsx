import { useEffect, useRef, useState } from 'react';
import { ArrowRight, CalendarDays, CircleAlert, Info, MapPin, Pencil, ShoppingBasket, TriangleAlert, UsersRound, Utensils } from 'lucide-react';
import { BachatBanner } from './components/BachatBanner';
import { handlePageLink, Header, Navigation, readPage, type Page } from './components/Header';
import { LoadingSkeleton } from './components/LoadingSkeleton';
import { MealPlanList } from './components/MealPlanList';
import { PantryDrawer } from './components/PantryDrawer';
import { PlannerForm, type PlannerValues } from './components/PlannerForm';
import { BudgetHero, ShoppingList, StoreComparison } from './components/StoreCard';
import { useGeolocation } from './hooks/useGeolocation';
import { useLocalStorage } from './hooks/useLocalStorage';
import { translations, type Language } from './i18n/translations';
import { MOCK_META_RESPONSE } from './mocks/planResponse';
import { ApiError, fetchMeta, generatePlan, recalculatePlan } from './services/api';
import type { MetaResponse, PlanResponse, RecalculateRequest } from './types/api';
import { formatPkr } from './utils/formatters';

const defaultValues: PlannerValues = {
  budget_pkr: 6000,
  days: 5,
  headcount: 4,
  meals_per_day: 2,
  zone_id: 'G_SECTORS',
};

type PlanInputs = Pick<RecalculateRequest, 'budget_pkr' | 'days' | 'headcount' | 'meals_per_day'>;
type Results = { plan: PlanResponse; inputs: PlanInputs };
type ResultNotice = 'pantryUpdatedToast' | 'swapAppliedToast';
type RecalculationFailure = { error: unknown; request: RecalculateRequest; success: ResultNotice };

const errorMessageKeys = {
  timeout: 'apiTimeout',
  network: 'apiNetwork',
  validation: 'apiValidation',
  server: 'apiServer',
  http: 'apiHttp',
  invalid_response: 'apiInvalidResponse',
} as const satisfies Record<ApiError['code'], keyof typeof translations.en>;

const validationFieldLabels = new Map<string, keyof typeof translations.en>([
  ['budget_pkr', 'budget'], ['days', 'days'], ['headcount', 'headcount'], ['meals_per_day', 'mealsPerDay'],
  ['zone_id', 'zone'], ['lat', 'location'], ['lng', 'location'], ['excluded_sku_ids', 'pantry'],
  ['already_at_home_text', 'alreadyAtHomeText'], ['preferences_text', 'preferences'], ['schedule', 'mealPlan'],
]);

interface RequestAlertProps {
  error: unknown;
  language: Language;
  title: 'planFailedToast' | 'recalculateFailedToast';
  onRetry?: () => void;
  retryDisabled?: boolean;
}

function RequestAlert({ error, language, title, onRetry, retryDisabled }: RequestAlertProps) {
  const t = translations[language];
  const detail = error instanceof ApiError ? t[errorMessageKeys[error.code]] : undefined;
  const fieldLabels = new Set<string>();
  if (error instanceof ApiError && error.code === 'validation') {
    for (const { field } of error.validationDetails) {
      const label = validationFieldLabels.get(field.split('.')[0]);
      if (label) fieldLabels.add(t[label]);
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2.5 rounded-xl border border-red-200 bg-red-50 p-3 text-red-900">
      <div role="alert" className="flex min-w-0 flex-1 gap-2 text-sm">
        <CircleAlert aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
        <div>
          <p className="font-semibold">{t[title]}</p>
          {detail && <p className="mt-0.5">{detail}</p>}
          {fieldLabels.size > 0 && <p className="mt-0.5 font-medium">{[...fieldLabels].join(', ')}</p>}
        </div>
      </div>
      <button
        type={onRetry ? 'button' : 'submit'}
        onClick={onRetry}
        disabled={retryDisabled}
        className="inline-flex min-h-[44px] shrink-0 items-center rounded-lg border border-red-200 bg-white px-3 text-sm font-semibold hover:bg-red-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-700 disabled:opacity-60"
      >
        {t.retry}
      </button>
    </div>
  );
}

function savedCount(value: number | undefined, max: number, fallback: number): number {
  return typeof value === 'number' && Number.isInteger(value) && value >= 1 && value <= max ? value : fallback;
}

export default function App() {
  const [savedLanguage, setLanguage] = useLocalStorage<Language>('rationsmart_lang', 'en');
  const [storedValues, setStoredValues] = useLocalStorage<PlannerValues>('rationsmart_form', defaultValues);
  const location = useGeolocation();
  const [metadata, setMetadata] = useState<MetaResponse>(MOCK_META_RESPONSE);
  const [excludedIds, setExcludedIds] = useState<string[]>([]);
  const [pantryText, setPantryText] = useState('');
  const [preferences, setPreferences] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [planFailure, setPlanFailure] = useState<{ error: unknown } | null>(null);
  const [result, setResult] = useState<Results | null>(null);
  const [page, setPage] = useState<Page>(readPage);
  const [selectedStoreId, setSelectedStoreId] = useState<string | null>(null);
  const [isRecalculating, setIsRecalculating] = useState(false);
  const [resultNotice, setResultNotice] = useState<ResultNotice | null>(null);
  const [recalculationFailure, setRecalculationFailure] = useState<RecalculationFailure | null>(null);
  const activeRecalculation = useRef<symbol | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const focusOnNavigation = useRef(false);

  useEffect(() => {
    let mounted = true;
    void fetchMeta().then((data) => {
      if (mounted) setMetadata(data);
    }).catch(() => {
      // The bundled metadata keeps the form usable when the API is unavailable.
    });
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    function onPopState() {
      focusOnNavigation.current = true;
      setPage(readPage());
    }

    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    if (focusOnNavigation.current && heading.current) {
      focusOnNavigation.current = false;
      heading.current.focus({ preventScroll: true });
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
  }, [page, isSubmitting]);

  const values: PlannerValues = {
    budget_pkr: storedValues?.budget_pkr === null || Number.isFinite(storedValues?.budget_pkr)
      ? storedValues.budget_pkr
      : defaultValues.budget_pkr,
    days: savedCount(storedValues?.days, 14, defaultValues.days),
    headcount: savedCount(storedValues?.headcount, 15, defaultValues.headcount),
    meals_per_day: storedValues?.meals_per_day === 3 ? 3 : 2,
    zone_id: MOCK_META_RESPONSE.zones.find((zone) => zone.zone_id === storedValues?.zone_id)?.zone_id ?? defaultValues.zone_id,
  };
  const language = savedLanguage === 'ur' ? 'ur' : 'en';
  const t = translations[language];
  const nameKey = language === 'en' ? 'name_en' : 'name_ur';
  const zones = MOCK_META_RESPONSE.zones.map((fallback) => metadata.zones.find((zone) => zone.zone_id === fallback.zone_id) ?? fallback);
  const usingGps = location.status === 'granted';
  const stores = [...(result?.plan.stores_ranked ?? [])]
    .sort((a, b) => (a.total_cost_pkr - b.total_cost_pkr) || (a.rank - b.rank));
  const topStore = stores[0];
  const selectedStore = stores.find((store) => store.store_id === selectedStoreId) ?? topStore;
  const isDemo = import.meta.env.VITE_USE_MOCK_API !== 'false';
  const pageTitle = {
    '/plan': t.planTitle,
    '/results': t.resultsTitle,
    '/meals': t.navMeals,
    '/shopping': t.shoppingTitle,
  }[page];

  useEffect(() => {
    document.documentElement.lang = language === 'en' ? 'en' : 'ur-Latn';
  }, [language]);

  function navigate(nextPage: Page) {
    if (nextPage === readPage()) return;
    window.history.pushState(null, '', nextPage);
    focusOnNavigation.current = true;
    setResultNotice(null);
    setPage(nextPage);
  }

  function updateValues(patch: Partial<PlannerValues>) {
    if (patch.zone_id) location.selectManualZone(patch.zone_id);
    setStoredValues({ ...values, ...patch });
  }

  async function submitPlan(budget: number) {
    setPlanFailure(null);
    activeRecalculation.current = null;
    setIsRecalculating(false);
    setRecalculationFailure(null);
    setResultNotice(null);
    setIsSubmitting(true);

    const inputs: PlanInputs = {
      budget_pkr: budget,
      days: values.days,
      headcount: values.headcount,
      meals_per_day: values.meals_per_day,
    };
    try {
      const plan = await generatePlan({
        ...inputs,
        zone_id: usingGps ? null : values.zone_id,
        lat: usingGps ? location.lat : null,
        lng: usingGps ? location.lng : null,
        excluded_sku_ids: excludedIds,
        already_at_home_text: pantryText.trim(),
        preferences_text: preferences.trim(),
      });
      if (!plan?.stores_ranked?.length) throw new ApiError('invalid_response', 'The plan contains no ranked stores.');
      setSelectedStoreId(null);
      setResult({ plan, inputs });
      navigate('/results');
    } catch (error) {
      setPlanFailure({ error });
    } finally {
      setIsSubmitting(false);
    }
  }

  function updateResults(
    changes: Partial<Pick<RecalculateRequest, 'excluded_sku_ids' | 'schedule'>>,
    success: ResultNotice,
  ) {
    if (!result) return;
    const { plan, inputs } = result;
    void applyRecalculation({
      ...inputs,
      zone_id: plan.resolved_zone.zone_id,
      excluded_sku_ids: changes.excluded_sku_ids ?? plan.effective_excluded_skus.map(({ sku_id }) => sku_id),
      schedule: changes.schedule ?? plan.meal_plan.schedule.map(({ day, meals }) => ({
        day,
        meals: meals.map(({ slot, recipe_id }) => ({ slot, recipe_id })),
      })),
    }, success);
  }

  async function applyRecalculation(request: RecalculateRequest, success: ResultNotice) {
    if (!result || isSubmitting || activeRecalculation.current) return;

    const requestId = Symbol();
    activeRecalculation.current = requestId;
    setIsRecalculating(true);
    setResultNotice(null);
    setRecalculationFailure(null);
    const { inputs } = result;

    try {
      const updatedPlan = await recalculatePlan(request);

      if (activeRecalculation.current !== requestId) return;
      if (!updatedPlan?.stores_ranked?.length) throw new ApiError('invalid_response', 'The recalculated plan contains no ranked stores.');
      setResult({ plan: updatedPlan, inputs });
      setSelectedStoreId((id) => updatedPlan.stores_ranked.some((store) => store.store_id === id) ? id : null);
      setResultNotice(success);
    } catch (error) {
      if (activeRecalculation.current === requestId) setRecalculationFailure({ error, request, success });
    } finally {
      if (activeRecalculation.current === requestId) {
        activeRecalculation.current = null;
        setIsRecalculating(false);
      }
    }
  }

  function updatePantry(skuId: string, excluded: boolean) {
    if (!result) return;
    const ids = new Set(result.plan.effective_excluded_skus.map(({ sku_id }) => sku_id));
    if (excluded) ids.add(skuId);
    else ids.delete(skuId);
    updateResults({ excluded_sku_ids: [...ids] }, 'pantryUpdatedToast');
  }

  const isUpdating = isRecalculating || isSubmitting;
  const showResult = result && topStore && selectedStore;
  const showEdit = page === '/results' && showResult;
  const overBudget = showResult && topStore.total_cost_pkr > result.inputs.budget_pkr;
  const showBachat = overBudget && result.plan.bachat_advisor.triggered
    && Boolean(language === 'en' ? result.plan.bachat_advisor.tip_en : result.plan.bachat_advisor.tip_ur);

  return (
    <div className="app-shell">
      <Navigation language={language} page={page} navigate={navigate} />
      <div className={`app-content${showEdit ? ' has-result-tools' : ''}`}>
        <Header language={language} onLanguageChange={setLanguage} action={showEdit && (
          <a href="/plan" className="button button-outline edit-plan" onClick={(event) => handlePageLink(event, '/plan', navigate)}>
            <Pencil aria-hidden="true" />{t.editPlan}
          </a>
        )} />
        <main>
          <div className="page-heading">
            <h1 ref={heading} tabIndex={-1}>
              {page === '/shopping' && <ShoppingBasket aria-hidden="true" />}
              {pageTitle}
            </h1>
            {page === '/plan' && <p>{t.planSubtitle}</p>}
            {page === '/shopping' && showResult && <p>{t.shoppingSubtitle}</p>}
            {page === '/results' && showResult && (
              <ul className="plan-metadata">
                <li><CalendarDays aria-hidden="true" />{result.inputs.days === 1 ? t.singleDaySummary : t.durationSummary.replace('{count}', String(result.inputs.days))}</li>
                <li><UsersRound aria-hidden="true" />{result.inputs.headcount === 1 ? t.singlePersonSummary : t.peopleSummary.replace('{count}', String(result.inputs.headcount))}</li>
                <li><Utensils aria-hidden="true" />{t.mealsSummary.replace('{count}', String(result.inputs.meals_per_day))}</li>
                <li><MapPin aria-hidden="true" />{result.plan.resolved_zone[nameKey]}</li>
              </ul>
            )}
          </div>

          {page === '/plan' ? (
            isSubmitting ? <LoadingSkeleton language={language} /> : (
              <PlannerForm
                language={language} values={values} onChange={updateValues} zones={zones} location={location}
                preferences={preferences} onPreferencesChange={setPreferences} isSubmitting={isSubmitting}
                onSubmit={submitPlan}
                errorAlert={planFailure && (
                  <RequestAlert error={planFailure.error} language={language} title="planFailedToast" retryDisabled={location.status === 'locating'} />
                )}
              >
                <PantryDrawer
                  language={language} staples={metadata.pantry_staples} selectedIds={excludedIds} text={pantryText}
                  onSave={(ids, text) => { setExcludedIds(ids); setPantryText(text); }}
                />
              </PlannerForm>
            )
          ) : showResult ? (
            <div className="result-body">
              {recalculationFailure && (
                <RequestAlert error={recalculationFailure.error} language={language} title="recalculateFailedToast"
                  onRetry={() => void applyRecalculation(recalculationFailure.request, recalculationFailure.success)} retryDisabled={isUpdating} />
              )}
              <div role="status" className={isRecalculating || isSubmitting || resultNotice ? 'result-status' : 'sr-only'}>
                {isRecalculating ? t.recalculating : isSubmitting ? t.planning : resultNotice && t[resultNotice]}
              </div>
              {page === '/results' && (
                <>
                  <BudgetHero store={topStore} budgetPkr={result.inputs.budget_pkr} language={language} />
                  {showBachat && (
                    <BachatBanner advisor={result.plan.bachat_advisor} schedule={result.plan.meal_plan.schedule} language={language}
                      isRecalculating={isUpdating} onApplySwap={(schedule) => updateResults({ schedule }, 'swapAppliedToast')} />
                  )}
                  {overBudget && !showBachat && (
                    <p className="result-warning"><TriangleAlert size={18} aria-hidden="true" />{t.overBudget.replace('{amount}', formatPkr(topStore.total_cost_pkr - result.inputs.budget_pkr))}</p>
                  )}
                  <div className="dashboard-grid">
                    <StoreComparison stores={stores} selectedId={selectedStore.store_id} budgetPkr={result.inputs.budget_pkr} language={language}
                      isDemo={isDemo} onSelect={setSelectedStoreId} />
                    <MealPlanList plan={result.plan.meal_plan} recipes={metadata.recipes} language={language} previewDays={5} days={result.inputs.days} navigate={navigate} />
                  </div>
                  <div className="dashboard-actions">
                    {result.plan.ai_used === false && <span className="offline-label"><Info aria-hidden="true" />{t.offlinePlanner}</span>}
                    <a href="/shopping" className="button button-outline" onClick={(event) => handlePageLink(event, '/shopping', navigate)}>
                      {t.reviewList}<ArrowRight aria-hidden="true" />
                    </a>
                  </div>
                </>
              )}
              {page === '/meals' && <MealPlanList plan={result.plan.meal_plan} recipes={metadata.recipes} language={language} days={result.inputs.days} navigate={navigate} />}
              {page === '/shopping' && (
                <ShoppingList store={selectedStore} stores={stores} language={language} exclusions={result.plan.effective_excluded_skus}
                  zone={result.plan.resolved_zone} days={result.inputs.days} headcount={result.inputs.headcount} budgetPkr={result.inputs.budget_pkr}
                  isRecalculating={isUpdating} onPantryChange={updatePantry} onSelect={setSelectedStoreId} />
              )}
            </div>
          ) : isSubmitting ? (
            <LoadingSkeleton language={language} />
          ) : (
            <section className="panel empty-panel">
              <p>{t.emptyResult}</p>
              <a href="/plan" className="button button-primary" onClick={(event) => handlePageLink(event, '/plan', navigate)}>
                {t.returnToPlan}<ArrowRight aria-hidden="true" />
              </a>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
