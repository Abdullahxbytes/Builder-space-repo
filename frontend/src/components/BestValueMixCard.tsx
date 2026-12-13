import { ArrowUpRight, MapPin, ShoppingBasket } from '../icons';
import { translations, type Language } from '../i18n/translations';
import type { BestValueMix, BestValueMixStop } from '../types/api';
import { formatPkr } from '../utils/formatters';

interface BestValueMixCardProps {
  mix: BestValueMix | null;
  language: Language;
}

function channelLabel(stop: BestValueMixStop, language: Language) {
  const t = translations[language];
  if (stop.channel === 'supermarket') return t.mixBigMart;
  return t.mixNearbyShop;
}

export function BestValueMixCard({ mix, language }: BestValueMixCardProps) {
  const t = translations[language];
  const nameKey = language === 'en' ? 'name_en' : 'name_ur';
  const pricedItemCount = mix?.stops.reduce((count, stop) => count + stop.items.length, 0) ?? 0;
  const requiredItemCount = pricedItemCount + (mix?.unpriced_items.length ?? 0);

  return (
    <section className="panel best-mix-panel" aria-labelledby="best-mix-title">
      <div className="best-mix-heading">
        <h2 id="best-mix-title" className="section-title"><ShoppingBasket aria-hidden="true" />{t.bestValueMix}</h2>
        {mix?.total_mix_cost_pkr !== null && mix?.total_mix_cost_pkr !== undefined && (
          <strong className="best-mix-total">{formatPkr(mix.total_mix_cost_pkr)}</strong>
        )}
      </div>
      {!mix || mix.stops.length === 0 ? (
        <p className="best-mix-unavailable" role="status">{t.mixUnavailable}</p>
      ) : (
        <>
          {mix.is_complete && mix.savings_vs_best_single_store_pkr !== null ? (
            <p className={`best-mix-savings${mix.savings_vs_best_single_store_pkr < 0 ? ' costs-more' : ''}`}>
              {mix.savings_vs_best_single_store_pkr >= 0
                ? t.mixSavings.replace('{amount}', formatPkr(mix.savings_vs_best_single_store_pkr))
                : t.mixCostsMore.replace('{amount}', formatPkr(Math.abs(mix.savings_vs_best_single_store_pkr)))}
            </p>
          ) : (
            <p className="best-mix-partial-notice">
              {t.mixPartialNotice.replace('{priced}', String(pricedItemCount)).replace('{total}', String(requiredItemCount))}
            </p>
          )}
          {!mix.is_complete && mix.unpriced_items.length > 0 && (
            <details className="best-mix-unpriced">
              <summary>{t.mixUnpricedItems} ({mix.unpriced_items.length})</summary>
              <p>{mix.unpriced_items.map((item) => item[nameKey]).join(', ')}</p>
            </details>
          )}
          <div className="best-mix-stops">
            {mix.stops.map((stop) => (
              <article className="best-mix-stop" key={`${stop.channel}-${stop.name}`}>
                <div className="best-mix-stop-heading">
                  <div>
                    <span className="best-mix-channel">{channelLabel(stop, language)}</span>
                    <h3>{stop.name}</h3>
                    <p className="best-mix-address">{stop.address}</p>
                  </div>
                  {stop.items.length > 0 ? (
                    <strong>
                      {!mix.is_complete && <small className="best-mix-subtotal-label">{t.mixPricedSubtotal}</small>}
                      {formatPkr(stop.subtotal_pkr)}
                    </strong>
                  ) : <span className="best-mix-no-priced-items">{t.mixNoPricedItems}</span>}
                </div>
                <div className="best-mix-stop-meta">
                  <span><MapPin aria-hidden="true" />{t.mixDistance.replace('{distance}', stop.distance_km.toFixed(1))}</span>
                  <a href={stop.maps_url} target="_blank" rel="noopener noreferrer">
                    {t.mixOpenMap}<span className="sr-only">{t.opensNewTab}</span><ArrowUpRight aria-hidden="true" />
                  </a>
                </div>
                {stop.items.length > 0 && (
                  <details className="best-mix-items">
                    <summary>{t.mixItems.replace('{count}', String(stop.items.length))}</summary>
                    <ul>
                      {stop.items.map((item) => (
                        <li key={item.sku_id}>
                          <span>
                            <span>{item[nameKey]}</span>
                            <small>{item.pack_label}</small>
                          </span>
                          <strong>{formatPkr(item.line_total_pkr)}</strong>
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </article>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
