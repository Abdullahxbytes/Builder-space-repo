import { useEffect, useState } from 'react';
import {
  ArrowRight, ArrowUpRight, CheckCircle2, ChevronDown, ClipboardCopy, Coins, Drumstick, Droplet, Package,
  Scale, ShoppingCart, Star, Truck, TriangleAlert, Wheat, X,
} from 'lucide-react';
import { translations, type Language } from '../i18n/translations';
import type { PlanResponse, StorePackItem, StoreRanking } from '../types/api';
import { formatPkr, formatWhatsAppList } from '../utils/formatters';

interface StoreProps {
  store: StoreRanking;
  language: Language;
  budgetPkr: number;
}

function budgetStatus(store: StoreRanking, budgetPkr: number, language: Language) {
  const t = translations[language];
  const delta = Math.round((budgetPkr - store.total_cost_pkr) * 100) / 100;
  return {
    over: delta < 0,
    label: delta === 0 ? t.onBudget : (delta > 0 ? t.budgetLeft : t.overBudget).replace('{amount}', formatPkr(Math.abs(delta))),
  };
}

function StoreLink({ store, language, externalIcon = false }: Pick<StoreProps, 'store' | 'language'> & { externalIcon?: boolean }) {
  const t = translations[language];
  const Icon = externalIcon ? ArrowUpRight : ArrowRight;
  let url: URL | undefined;
  try {
    const candidate = new URL(store.store_url);
    if (candidate.protocol === 'https:' || candidate.protocol === 'http:') url = candidate;
  } catch {
    // The API may leave a store's link blank.
  }
  return url ? (
    <a className="button button-lime" href={url.href} target="_blank" rel="noopener noreferrer">
      {t.visitStore}<Icon aria-hidden="true" />
    </a>
  ) : (
    <button className="button button-lime" disabled type="button">{t.storeUnavailable}</button>
  );
}

export function BudgetHero({ store, budgetPkr, language }: StoreProps) {
  const t = translations[language];
  const status = budgetStatus(store, budgetPkr, language);
  const storeName = language === 'en' ? store.name_en : store.name_ur;
  const storeLocation = /^(.*) \(([^()]+)\)$/.exec(storeName);
  const percent = Math.min(100, Math.max(0, 100 * store.total_cost_pkr / budgetPkr));

  return (
    <section className="budget-hero" aria-labelledby="best-store-title">
      <div className="hero-store">
        <p className="best-value"><Star aria-hidden="true" />{t.bestValue}</p>
        <div className="hero-store-name">
          <ShoppingCart aria-hidden="true" />
          <div>
            <h2 id="best-store-title">{storeLocation?.[1] ?? storeName}</h2>
            {storeLocation && <p>({storeLocation[2]})</p>}
          </div>
        </div>
      </div>
      <dl className="hero-total">
        <div><dt>{t.checkoutTotal}</dt><dd>{formatPkr(store.total_cost_pkr)}</dd></div>
      </dl>
      <dl className="hero-breakdown">
        <div><dt><Coins aria-hidden="true" />{t.budgetShort}</dt><dd>{formatPkr(budgetPkr)}</dd></div>
        <div><dt><ShoppingCart aria-hidden="true" />{t.groceriesShort}</dt><dd>{formatPkr(store.items_subtotal_pkr)}</dd></div>
        <div><dt><Truck aria-hidden="true" />{t.deliveryShort}</dt><dd>{store.delivery_fee_pkr === 0 ? t.freeDelivery : formatPkr(store.delivery_fee_pkr)}</dd></div>
      </dl>
      <div className="hero-actions">
        <BudgetBadge status={status} />
        <StoreLink store={store} language={language} />
      </div>
      <div className="budget-track" role="meter" aria-label={t.budgetUsed} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(percent)}
        aria-valuetext={`${formatPkr(store.total_cost_pkr)} / ${formatPkr(budgetPkr)}`}>
        <span style={{ width: `${percent}%` }} className={status.over ? 'over-budget' : undefined} />
      </div>
    </section>
  );
}

function BudgetBadge({ status }: { status: ReturnType<typeof budgetStatus> }) {
  const Icon = status.over ? TriangleAlert : CheckCircle2;
  return <span className={`budget-badge${status.over ? ' warning-badge' : ''}`}><Icon aria-hidden="true" />{status.label}</span>;
}

interface StoreComparisonProps {
  stores: StoreRanking[];
  selectedId: string;
  budgetPkr: number;
  language: Language;
  isDemo: boolean;
  onSelect: (id: string) => void;
}

export function StoreComparison({ stores, selectedId, budgetPkr, language, isDemo, onSelect }: StoreComparisonProps) {
  const t = translations[language];
  const cheapest = stores[0];

  return (
    <section className="panel dashboard-panel" aria-labelledby="compare-stores">
      <div className="panel-heading">
        <h2 id="compare-stores" className="section-title"><ShoppingCart aria-hidden="true" />{t.compareStores}</h2>
        {isDemo && <span className="demo-badge">{t.demoPrices}</span>}
      </div>
      <table className="store-table">
        <thead><tr><th scope="col">#</th><th scope="col">{t.store}</th><th scope="col">{t.groceriesShort}</th><th scope="col">{t.deliveryShort}</th><th scope="col">{t.checkout}</th></tr></thead>
        <tbody>
          {stores.map((store, index) => {
            const selected = store.store_id === selectedId;
            const name = language === 'en' ? store.name_en : store.name_ur;
            const delta = store.total_cost_pkr - cheapest.total_cost_pkr;
            const status = budgetStatus(store, budgetPkr, language);
            return (
              <tr className={index === 0 ? 'top-store-row' : undefined} key={store.store_id}>
                <td><span className="store-rank">{index + 1}</span></td>
                <th scope="row">
                  <button type="button" className="store-select" aria-pressed={selected} onClick={() => onSelect(store.store_id)}>
                    {name.replace(/ \([^()]+\)$/, '')}
                    {selected && index > 0 && <CheckCircle2 size={14} aria-hidden="true" />}
                  </button>
                </th>
                <td>{formatPkr(store.items_subtotal_pkr)}</td>
                <td>{store.delivery_fee_pkr === 0 ? t.freeDelivery : formatPkr(store.delivery_fee_pkr)}</td>
                <td className="store-total">
                  <strong>{formatPkr(store.total_cost_pkr)}</strong>
                  {delta > 0 && <span className="store-difference">+{formatPkr(delta)}</span>}
                  {status.over && <span className="store-over-budget"><TriangleAlert size={12} aria-hidden="true" />{status.label}</span>}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}

function formatQuantity(quantity: number, unit: StorePackItem['unit']) {
  if (quantity >= 1000 && unit === 'g') return `${quantity / 1000} kg`;
  if (quantity >= 1000 && unit === 'ml') return `${quantity / 1000} L`;
  if (unit === 'pcs') return String(quantity);
  return `${quantity} ${unit}`;
}

const ingredientIcons = { cooking_oil: Droplet, basmati_rice: Wheat, chicken: Drumstick } as const;

function GroceryItem({ item, language, disabled, onExclude }: { item: StorePackItem; language: Language; disabled: boolean; onExclude: () => void }) {
  const t = translations[language];
  const name = language === 'en' ? item.name_en : item.name_ur;
  const Icon = ingredientIcons[item.sku_id as keyof typeof ingredientIcons] ?? Package;
  const purchased = item.pack_size * item.pack_count;
  const shortfall = Math.round((item.required_qty - purchased) * 100) / 100;

  return (
    <li className="panel grocery-card">
      <div className="grocery-item-main">
        <span className="ingredient-icon"><Icon aria-hidden="true" /></span>
        <div className="ingredient-description">
          <h2>{name}</h2>
          <p>{t.requiredQuantity}: {formatQuantity(item.required_qty, item.unit)}</p>
        </div>
        <strong>{formatPkr(item.line_total_pkr)}</strong>
      </div>
      <div className="grocery-item-actions">
        <details className="pack-details">
          <summary>{t.buyPacks}: {item.pack_label} × {item.pack_count}<ChevronDown aria-hidden="true" /></summary>
          <p>{t.purchasedQuantity}: {formatQuantity(purchased, item.unit)}</p>
          <p>{t.pricePerPack}: {formatPkr(item.unit_price_pkr)}</p>
        </details>
        <button type="button" className="text-button grocery-exclude" disabled={disabled} aria-label={`${t.alreadyHave} ${name}`} onClick={onExclude}>
          {t.alreadyHave}
        </button>
      </div>
      {item.tolerance_applied && (
        <p className="stretch-notice" title={t.packTolerance}>
          <Scale aria-hidden="true" />{t.stretch}
          {shortfall > 0 && <> / {t.shortfall.replace('{quantity}', formatQuantity(shortfall, item.unit))}</>}
        </p>
      )}
    </li>
  );
}

interface ShoppingListProps extends StoreProps {
  stores: StoreRanking[];
  exclusions: PlanResponse['effective_excluded_skus'];
  zone: PlanResponse['resolved_zone'];
  days: number;
  headcount: number;
  isRecalculating: boolean;
  onPantryChange: (skuId: string, excluded: boolean) => void;
  onSelect: (id: string) => void;
}

export function ShoppingList({
  store, stores, budgetPkr, language, exclusions, zone, days, headcount, isRecalculating, onPantryChange, onSelect,
}: ShoppingListProps) {
  const t = translations[language];
  const nameKey = language === 'en' ? 'name_en' : 'name_ur';
  const [copyStatus, setCopyStatus] = useState<'copied' | 'failed' | null>(null);

  useEffect(() => {
    if (!copyStatus) return;
    const timeout = window.setTimeout(() => setCopyStatus(null), 3000);
    return () => window.clearTimeout(timeout);
  }, [copyStatus]);

  async function copyList() {
    setCopyStatus(null);
    try {
      await navigator.clipboard.writeText(formatWhatsAppList({ store, zone, days, headcount, budgetPkr, language }));
      setCopyStatus('copied');
    } catch {
      setCopyStatus('failed');
    }
  }

  return (
    <div className="shopping-layout">
      <div className="shopping-main">
        <div className="select-control store-picker">
          <ShoppingCart className="select-leading" aria-hidden="true" />
          <label htmlFor="shopping-store">{t.selectedStore}</label>
          <select id="shopping-store" value={store.store_id} onChange={(event) => { setCopyStatus(null); onSelect(event.currentTarget.value); }}>
            {stores.map((option) => <option key={option.store_id} value={option.store_id}>{option[nameKey]}</option>)}
          </select>
          <ChevronDown className="select-chevron" aria-hidden="true" />
        </div>

        {exclusions.length > 0 && (
          <details className="panel excluded-panel">
            <summary>{t.excludedItems} ({exclusions.length})<ChevronDown aria-hidden="true" /></summary>
            <ul className="pantry-chips">
              {exclusions.map((item) => (
                <li key={item.sku_id}>
                  <button type="button" disabled={isRecalculating} aria-label={`${t.includeItem} ${item[nameKey]}`}
                    onClick={() => onPantryChange(item.sku_id, false)}>{item[nameKey]} <X size={14} aria-hidden="true" /></button>
                </li>
              ))}
            </ul>
          </details>
        )}

        {store.items.length === 0 ? <p className="panel empty-panel">{t.emptyGroceryList}</p> : (
          <ul className="grocery-list">
            {store.items.map((item, index) => (
              <GroceryItem key={`${item.sku_id}-${item.pack_size}-${index}`} item={item} language={language}
                disabled={isRecalculating} onExclude={() => onPantryChange(item.sku_id, true)} />
            ))}
          </ul>
        )}
      </div>

      <aside className="checkout-rail" aria-label={t.estimatedCheckout}>
        <div className="checkout-card">
          <div className="checkout-total"><ShoppingCart aria-hidden="true" /><span>{t.estimatedCheckout}</span><strong>{formatPkr(store.total_cost_pkr)}</strong></div>
          <p className="checkout-breakdown">{t.groceriesShort}: {formatPkr(store.items_subtotal_pkr)} <span aria-hidden="true">·</span> {t.deliveryShort}: {store.delivery_fee_pkr === 0 ? t.freeDelivery : formatPkr(store.delivery_fee_pkr)}</p>
          <BudgetBadge status={budgetStatus(store, budgetPkr, language)} />
          <StoreLink store={store} language={language} externalIcon />
        </div>
        <button type="button" className="button button-outline copy-button" onClick={copyList}><ClipboardCopy aria-hidden="true" />{t.copyWhatsAppList}</button>
        <p role="status" className={copyStatus ? 'copy-status' : 'sr-only'}>
          {copyStatus === 'copied' ? t.copiedToast : copyStatus === 'failed' ? t.copyFailedToast : ''}
        </p>
      </aside>
    </div>
  );
}
