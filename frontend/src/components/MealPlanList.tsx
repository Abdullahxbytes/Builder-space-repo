import { Coffee, Moon, Sun, Utensils } from '../icons';
import { translations, type Language } from '../i18n/translations';
import type { MealSlot, MetaResponse, PlanResponse } from '../types/api';

interface MealPlanListProps {
  plan: PlanResponse['meal_plan'];
  recipes: MetaResponse['dish_catalog'];
  language: Language;
}

const mealIcons = { breakfast: Coffee, lunch: Sun, dinner: Moon };
const mealOrder: Record<MealSlot['slot'], number> = { breakfast: 0, lunch: 1, dinner: 2 };
const tierDetails = {
  economy: { en: 'Economy', ur: 'Kam Kharch' },
  mid: { en: 'Mid', ur: 'Darmiyani' },
  treat: { en: 'Treat', ur: 'Khaas' },
};

export function MealPlanList({ plan, recipes, language }: MealPlanListProps) {
  const t = translations[language];
  const tiers = new Map(recipes.map(({ recipe_id, tier }) => [recipe_id, tier]));
  tiers.set('breakfast_staples', 'economy');

  return (
    <section className="full-meal-plan" aria-labelledby="meal-plan-title">
      <h2 id="meal-plan-title" className="section-title"><Utensils aria-hidden="true" />{t.mealPlan}</h2>
      <p className="meal-rationale">{language === 'en' ? plan.summary_en : plan.summary_ur}</p>
      <ol className="meal-days">
        {plan.schedule.map(({ day, meals }) => (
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
                      <p className="slot-label">{t[meal.slot]}</p>
                      <p className="dish-name">{language === 'en' ? meal.name_en : meal.name_ur}</p>
                    </div>
                    {tier && <span className={`meal-tier ${tier}`}>{tierDetails[tier][language]}</span>}
                  </li>
                );
              })}
            </ul>
          </li>
        ))}
      </ol>
    </section>
  );
}
