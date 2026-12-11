import { translations, type Language } from '../i18n/translations';

export function LoadingSkeleton({ language }: { language: Language }) {
  return (
    <div className="space-y-4">
      <p role="status" className="text-lg font-semibold text-primary-950">{translations[language].planning}</p>
      <div aria-hidden="true" className="space-y-4 motion-safe:animate-pulse">
        <div className="space-y-5 rounded-2xl border border-primary-100 bg-white p-5 sm:p-6">
          <div className="h-4 w-24 rounded-full bg-primary-100" />
          <div className="h-6 w-3/5 rounded-lg bg-slate-100" />
          <div className="h-10 w-40 rounded-lg bg-primary-100" />
          <div className="grid grid-cols-2 gap-3 border-t border-primary-100 pt-4">
            <div className="h-12 rounded-xl bg-slate-100" />
            <div className="h-12 rounded-xl bg-slate-100" />
          </div>
        </div>
        {[1, 2].map((card) => (
          <div key={card} className="flex items-center gap-3 rounded-2xl border border-primary-100 bg-white p-4">
            <div className="h-10 w-10 shrink-0 rounded-xl bg-primary-100" />
            <div className="h-4 w-2/5 rounded-full bg-slate-100" />
            <div className="ml-auto h-5 w-20 rounded-full bg-slate-100" />
          </div>
        ))}
      </div>
    </div>
  );
}
