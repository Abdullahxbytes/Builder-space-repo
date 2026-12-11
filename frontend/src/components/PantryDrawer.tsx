import { useRef, useState } from 'react';
import { Check, Pencil, X } from 'lucide-react';
import { BrandMark } from './Header';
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
  const dialog = useRef<HTMLDialogElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const [draftIds, setDraftIds] = useState(selectedIds);
  const [draftText, setDraftText] = useState(text);
  const selected = staples.filter((item) => selectedIds.includes(item.sku_id));
  const hasSelection = selected.length > 0 || text.trim().length > 0;

  function openPantry() {
    setDraftIds(selectedIds);
    setDraftText(text);
    dialog.current?.showModal();
  }

  return (
    <section className="pantry-field" aria-labelledby="pantry-label">
      <div className="pantry-heading">
        <h2 id="pantry-label" className="field-label">{t.pantry}</h2>
        <button ref={trigger} type="button" className="text-button" onClick={openPantry}
          aria-label={hasSelection ? t.editPantry : t.addPantry} aria-haspopup="dialog">
          <Pencil size={15} aria-hidden="true" /> {hasSelection ? t.edit : t.addPantry}
        </button>
      </div>

      {selected.length > 0 && (
        <ul className="pantry-chips">
          {selected.map((item) => <li key={item.sku_id}><Check size={14} aria-hidden="true" />{item[nameKey]}</li>)}
        </ul>
      )}
      {text.trim() && <p className="field-hint">{t.morePantry}</p>}

      <dialog ref={dialog} className="pantry-dialog" aria-labelledby="pantry-dialog-title" aria-describedby="pantry-description"
        onClose={() => trigger.current?.focus()}
        onClick={(event) => { if (event.target === event.currentTarget) event.currentTarget.close(); }}
      >
        <div className="pantry-sheet">
          <button type="button" autoFocus className="dialog-close" aria-label={t.close} onClick={() => dialog.current?.close()}><X size={20} aria-hidden="true" /></button>
          <div className="pantry-dialog-heading">
            <BrandMark />
            <div>
              <h2 id="pantry-dialog-title" className="section-title">{t.pantry}</h2>
              <p id="pantry-description">{t.pantryStaples}</p>
            </div>
          </div>
          <ul className="pantry-options">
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
            <input type="text" className="text-input" name="already_at_home_text" value={draftText}
              onKeyDown={(event) => { if (event.key === 'Enter') event.preventDefault(); }}
              onChange={(event) => setDraftText(event.currentTarget.value)} placeholder={t.alreadyAtHomePlaceholder} />
          </label>
          <button type="button" className="button button-primary pantry-save" onClick={() => {
            onSave(draftIds, draftText);
            dialog.current?.close();
          }}>{t.savePantry}</button>
        </div>
      </dialog>
    </section>
  );
}
