import { CalendarDays, ChartNoAxesColumnIncreasing, Leaf, MapPin, ShoppingBasket, ShoppingCart, Utensils } from '../icons';
import type { MouseEvent, ReactNode } from 'react';
import { translations, type Language } from '../i18n/translations';

const links = [
  { path: '/plan', label: 'navPlan', short: 'shortPlan', icon: CalendarDays },
  { path: '/results', label: 'navResults', short: 'shortResults', icon: ChartNoAxesColumnIncreasing },
  { path: '/meals', label: 'navMeals', short: 'shortMeals', icon: Utensils },
  { path: '/shopping', label: 'navShopping', short: 'shortShopping', icon: ShoppingCart },
] as const;

export type Page = typeof links[number]['path'];

export function readPage(): Page {
  const path = window.location.pathname.replace(/\/$/, '');
  return links.find((link) => link.path === path)?.path ?? '/plan';
}

export function handlePageLink(event: MouseEvent<HTMLAnchorElement>, page: Page, navigate: (page: Page) => void) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  navigate(page);
}

export function BrandMark() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <ShoppingBasket />
      <Leaf className="brand-leaf" />
    </span>
  );
}

function Brand({ language }: { language: Language }) {
  return (
    <div className="brand">
      <BrandMark />
      <div>
        <span className="brand-name">RationSmart</span>
        <span className="brand-tagline">{translations[language].tagline}</span>
      </div>
    </div>
  );
}

export function Header({ language, onLanguageChange, locationLabel, action }: {
  language: Language;
  onLanguageChange: (language: Language) => void;
  locationLabel: string;
  action?: ReactNode;
}) {
  const t = translations[language];
  return (
    <header className="app-header">
      <div className="mobile-brand"><Brand language={language} /></div>
      <div className="header-location"><MapPin aria-hidden="true" /><span>{locationLabel}</span></div>
      <div role="group" aria-label={t.language} className="language-toggle">
        {(['en', 'ur'] as const).map((option) => (
          <button
            key={option}
            type="button"
            aria-label={option === 'en' ? t.languageEnglish : t.languageRomanUrdu}
            aria-pressed={language === option}
            onClick={() => onLanguageChange(option)}
          >
            {option === 'en' ? 'EN' : t.languageRomanUrdu}
          </button>
        ))}
      </div>
      {action}
    </header>
  );
}

export function Navigation({ language, page, navigate, locationLabel }: {
  language: Language;
  page: Page;
  navigate: (page: Page) => void;
  locationLabel: string;
}) {
  const t = translations[language];
  return (
      <div className="app-sidebar">
      <div className="sidebar-brand">
        <Brand language={language} />
        <div className="sidebar-location"><MapPin aria-hidden="true" /><span>{locationLabel}</span></div>
      </div>
      <nav aria-label={t.navigation} className="app-navigation">
        {links.map(({ path, label, short, icon: Icon }) => (
          <a key={path} href={path} aria-current={page === path ? 'page' : undefined} aria-label={t[label]} onClick={(event) => handlePageLink(event, path, navigate)}>
            <Icon aria-hidden="true" />
            <span className="nav-full">{t[label]}</span>
            <span className="nav-short">{t[short]}</span>
          </a>
        ))}
      </nav>
      </div>
  );
}
