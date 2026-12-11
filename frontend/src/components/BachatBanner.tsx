import { ArrowRightLeft, TriangleAlert } from 'lucide-react';
import { translations, type Language } from '../i18n/translations';
import type { BachatAdvisor, MealDay, RecalculateRequest } from '../types/api';
import { formatPkr } from '../utils/formatters';

interface BachatBannerProps {
  advisor: BachatAdvisor;
  schedule: MealDay[];
  language: Language;
  isRecalculating: boolean;
  onApplySwap: (schedule: RecalculateRequest['schedule']) => void;
}

export function BachatBanner({ advisor, schedule, language, isRecalculating, onApplySwap }: BachatBannerProps) {
  if (!advisor.triggered) return null;

  const t = translations[language];
  const swap = advisor.suggested_swap;

  function applySwap() {
    if (!swap) return;

    let changed = false;
    const nextSchedule = schedule.map(({ day, meals }) => ({
      day,
      meals: meals.map(({ slot, recipe_id }) => {
        if (day === swap.day && slot === swap.slot && recipe_id === swap.remove_recipe_id) {
          changed = true;
          return { slot, recipe_id: swap.add_recipe_id };
        }
        return { slot, recipe_id };
      }),
    }));

    if (changed) onApplySwap(nextSchedule);
  }

  return (
    <aside aria-labelledby="bachat-title" className="bachat-banner">
      <div className="flex items-start gap-3">
        <span className="bachat-icon">
          <TriangleAlert aria-hidden="true" className="h-5 w-5" />
        </span>
        <div className="min-w-0">
          <h2 id="bachat-title" className="font-bold">{t.bachatAdvisor}</h2>
          <p className="mt-1 text-sm leading-relaxed">{language === 'en' ? advisor.tip_en : advisor.tip_ur}</p>
        </div>
      </div>
      {swap && (
        <button
          type="button"
          disabled={isRecalculating}
          onClick={applySwap}
          className="button button-warning"
        >
          <ArrowRightLeft aria-hidden="true" className="h-4 w-4 shrink-0" />
          {t.applySwap.replace('{amount}', formatPkr(swap.estimated_savings_pkr))}
        </button>
      )}
    </aside>
  );
}
