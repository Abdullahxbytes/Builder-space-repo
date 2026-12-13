import { ShoppingBasket } from '../icons';
import { translations, type Language } from '../i18n/translations';

export function LoadingSkeleton({ language }: { language: Language }) {
  const t = translations[language];

  return (
    <section className="planning-loader" role="status" aria-live="polite" aria-atomic="true">
      <span className="planning-loader-icon" aria-hidden="true">
        <ShoppingBasket />
      </span>
      <div className="planning-loader-copy">
        <h2>{t.planning}</h2>
        <p>{t.planningDetails}</p>
      </div>
      <div className="planning-loader-track" aria-hidden="true">
        <span />
      </div>
    </section>
  );
}
