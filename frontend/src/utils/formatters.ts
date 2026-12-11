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

export function formatWhatsAppList({
  store,
  zone,
  days,
  headcount,
  budgetPkr,
  language = 'en',
}: WhatsAppListOptions): string {
  const nameKey = language === 'ur' ? 'name_ur' : 'name_en';
  const dayLabel = days === 1 ? 'Day' : 'Days';
  const peopleLabel = headcount === 1 ? 'Person' : 'People';
  const budgetDelta = Math.round((budgetPkr - store.total_cost_pkr) * 100) / 100;

  let budgetStatus = 'On budget!';
  if (budgetDelta > 0) {
    budgetStatus = `${formatPkr(budgetDelta)} under budget!`;
  } else if (budgetDelta < 0) {
    budgetStatus = `${formatPkr(-budgetDelta)} over budget!`;
  }

  const itemLines = store.items.map(
    (item) => `• ${item[nameKey]} — ${item.pack_label} x${item.pack_count} (${formatPkr(item.line_total_pkr)})`,
  );

  return [
    `🛒 RationSmart — ${store[nameKey]}`,
    `📍 Zone: ${zone[nameKey]} | ${days} ${dayLabel}, ${headcount} ${peopleLabel}`,
    ...itemLines,
    `🚚 Delivery Fee: ${formatPkr(store.delivery_fee_pkr)}`,
    `💰 Total: ${formatPkr(store.total_cost_pkr)} (${budgetStatus})`,
  ].join('\n');
}
