import { useState } from 'react';
import { ChevronDown } from '../icons';
import { translations, type Language } from '../i18n/translations';
import type { MetaResponse } from '../types/api';

interface PantryDrawerProps {
  language: Language;
  staples: MetaResponse['pantry_staples'];
  selectedIds: string[];
  text: string;
  onSave: (ids: string[], text: string) => void;
}

export function PantryDrawer({ language, staples, selectedIds, text, onSave }: PantryDrawerProps) {
  const t = translations[language];
  const nameKey = language === 'en' ? 'name_en' : 'name_ur';
  const [isOpen, setIsOpen] = useState(false);
  const [draftIds, setDraftIds] = useState(selectedIds);
  const [draftText, setDraftText] = useState(text);
  const selectedCount = staples.filter((item) => selectedIds.includes(item.sku_id)).length;
  const summary = selectedCount > 0
    ? text.trim()
      ? t.pantryItemsAndNote.replace('{count}', String(selectedCount))
      : t.pantrySelectedCount.replace('{count}', String(selectedCount))
    : text.trim() ? t.morePantry : t.addPantry;

  return (
    <section className="pantry-field" aria-labelledby="pantry-label">
      <h3 id="pantry-label" className="sr-only">{t.pantry}</h3>
      <details className="pantry-details" open={isOpen} onToggle={(event) => {
        const open = event.currentTarget.open;
        setIsOpen(open);
        if (open) {
          setDraftIds(selectedIds);
          setDraftText(text);
        }
      }}>
        <summary>
          <span className="pantry-title">{t.pantry}</span>
          <span className="pantry-summary-state">{summary}</span>
          <ChevronDown aria-hidden="true" />
        </summary>
        <div className="pantry-detail-content">
          <p className="field-hint">{t.pantryStaples}</p>
          <ul className="pantry-options" aria-label={t.pantryStaples}>
            {staples.map((item) => (
              <li key={item.sku_id}>
                <label>
                  <input type="checkbox" checked={draftIds.includes(item.sku_id)}
                    onChange={(event) => {
                      const checked = event.currentTarget.checked;
                      setDraftIds((ids) => checked ? [...ids, item.sku_id] : ids.filter((id) => id !== item.sku_id));
                    }} />
                  {item[nameKey]}
                </label>
              </li>
            ))}
          </ul>
          <label className="field">
            <span className="field-label">{t.alreadyAtHomeText}</span>
            <input type="text" className="text-input" name="pantry_text" value={draftText}
              onKeyDown={(event) => { if (event.key === 'Enter') event.preventDefault(); }}
              onChange={(event) => setDraftText(event.currentTarget.value)} placeholder={t.alreadyAtHomePlaceholder} />
          </label>
          <button type="button" className="button button-primary pantry-save" onClick={() => {
            onSave(draftIds, draftText);
            setIsOpen(false);
          }}>{t.savePantry}</button>
        </div>
      </details>
    </section>
  );
}
