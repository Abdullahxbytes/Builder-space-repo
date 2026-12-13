import type { Language } from '../i18n/translations';
import type { PlanResponse, StoreRanking } from '../types/api';

const pkrNumberFormat = new Intl.NumberFormat('en-PK', {
  maximumFractionDigits: 2,
});

export function formatPkr(amount: number): string {
  return `Rs. ${pkrNumberFormat.format(amount)}`;
}

interface WhatsAppListOptions {
  store: Pick<StoreRanking, 'name_en' | 'name_ur' | 'items' | 'delivery_fee_pkr' | 'total_cost_pkr'>;
  zone: Pick<PlanResponse['resolved_zone'], 'name_en' | 'name_ur'>;
  days: number;
  headcount: number;
  budgetPkr: number;
  language?: Language;
}

const copyLabels = {
  en: { zone: 'Zone', day: 'Day', days: 'Days', person: 'Person', people: 'People', delivery: 'Delivery fee', total: 'Total', onBudget: 'On budget!', under: 'under budget', over: 'over budget' },
  ur: { zone: 'Ilaqa', day: 'din', days: 'din', person: 'shakhs', people: 'log', delivery: 'Delivery ka kharcha', total: 'Kul kharcha', onBudget: 'Budget ke barabar', under: 'budget se kam', over: 'budget se zyada' },
} as const;

export function formatWhatsAppList({
  store,
  zone,
  days,
  headcount,
  budgetPkr,
  language = 'en',
}: WhatsAppListOptions): string {
  const nameKey = language === 'ur' ? 'name_ur' : 'name_en';
  const labels = copyLabels[language];
  const dayLabel = days === 1 ? labels.day : labels.days;
  const peopleLabel = headcount === 1 ? labels.person : labels.people;
  const budgetDelta = Math.round((budgetPkr - store.total_cost_pkr) * 100) / 100;

  let budgetStatus: string = labels.onBudget;
  if (budgetDelta > 0) {
    budgetStatus = `${formatPkr(budgetDelta)} ${labels.under}`;
  } else if (budgetDelta < 0) {
    budgetStatus = `${formatPkr(-budgetDelta)} ${labels.over}`;
  }

  const itemLines = store.items.map(
    (item) => `• ${item[nameKey]} — ${item.pack_label} (${formatPkr(item.line_total_pkr)})`,
  );

  return [
    `RationSmart — ${store[nameKey]}`,
    `${labels.zone}: ${zone[nameKey]} | ${days} ${dayLabel}, ${headcount} ${peopleLabel}`,
    ...itemLines,
    `${labels.delivery}: ${formatPkr(store.delivery_fee_pkr)}`,
    `${labels.total}: ${formatPkr(store.total_cost_pkr)} (${budgetStatus})`,
  ].join('\n');
}
