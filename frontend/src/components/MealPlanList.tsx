import { ArrowRight, Coffee, Moon, Sun, Utensils } from 'lucide-react';
import { handlePageLink, type Page } from './Header';
import { translations, type Language } from '../i18n/translations';
import type { MealSlot, MetaResponse, PlanResponse } from '../types/api';

interface MealPlanListProps {
  plan: PlanResponse['meal_plan'];
  recipes: MetaResponse['recipes'];
  language: Language;
  previewDays?: number;
  days: number;
  navigate: (page: Page) => void;
}

const mealIcons = { breakfast: Coffee, lunch: Sun, dinner: Moon };
const mealOrder: Record<MealSlot['slot'], number> = { breakfast: 0, lunch: 1, dinner: 2 };
const tierDetails = {
  economy: { en: 'Economy', ur: 'Kam Kharch' },
  mid: { en: 'Mid', ur: 'Darmiyani' },
  treat: { en: 'Treat', ur: 'Khaas' },
};

export function MealPlanList({ plan, recipes, language, previewDays, days, navigate }: MealPlanListProps) {
  const t = translations[language];
  const tiers = new Map(recipes.map(({ recipe_id, tier }) => [recipe_id, tier]));
  tiers.set('breakfast_staples', 'economy');
  const preview = previewDays !== undefined;
  const schedule = preview ? plan.schedule.slice(0, previewDays) : plan.schedule;

  return (
    <section className={preview ? 'panel dashboard-panel meal-preview' : 'panel full-meal-plan'} aria-labelledby="meal-plan-title">
      {preview && <h2 id="meal-plan-title" className="section-title"><Utensils aria-hidden="true" />{t.mealPreview.replace('{count}', String(days))}</h2>}
      {!preview && <p id="meal-plan-title" className="meal-rationale">{language === 'en' ? plan.summary_en : plan.summary_ur}</p>}
      <ol className="meal-days">
        {schedule.map(({ day, meals }) => (
          <li className="meal-day" key={day}>
            <h3 className="day-chip">{t.day.replace('{day}', String(day))}</h3>
            <ul className="meal-slots">
              {[...meals].sort((a, b) => mealOrder[a.slot] - mealOrder[b.slot]).map((meal) => {
                const Icon = mealIcons[meal.slot];
                const tier = tiers.get(meal.recipe_id);
                return (
                  <li key={meal.slot}>
                    <Icon aria-hidden="true" />
                    <div>
                      <p className={preview ? 'sr-only' : 'slot-label'}>{t[meal.slot]}</p>
                      <p className="dish-name">{language === 'en' ? meal.name_en : meal.name_ur}</p>
                    </div>
                    {!preview && tier && <span className={`meal-tier ${tier}`}>{tierDetails[tier][language]}</span>}
                  </li>
                );
              })}
            </ul>
          </li>
        ))}
      </ol>
      {preview && schedule.length < plan.schedule.length && (
        <a href="/meals" className="text-button schedule-link" onClick={(event) => handlePageLink(event, '/meals', navigate)}>
          {t.fullSchedule}<ArrowRight size={17} aria-hidden="true" />
        </a>
      )}
    </section>
  );
}
