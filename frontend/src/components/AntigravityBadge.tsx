import { useEffect, useRef, useState } from 'react';

const AUTO_HIDE_MS = 6000;
const FADE_OUT_MS = 450;

function AntigravityLogo() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="ag-grad" x1="3" y1="21" x2="21" y2="3" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#4285F4" />
          <stop offset="50%" stopColor="#7C5CFF" />
          <stop offset="100%" stopColor="#10B981" />
        </linearGradient>
      </defs>
      <path
        d="M12 3.2c1.1 0 1.9.7 2.4 1.8l6 13.4c.5 1.1-.4 2.2-1.5 1.9-2.2-.6-3.7-1.9-4.7-3.4-.9-1.3-1.4-2.1-2.2-2.1s-1.3.8-2.2 2.1c-1 1.5-2.5 2.8-4.7 3.4-1.1.3-2-.8-1.5-1.9l6-13.4C10.1 3.9 10.9 3.2 12 3.2Z"
        fill="url(#ag-grad)"
      />
    </svg>
  );
}

export function AntigravityBadge() {
  const [open, setOpen] = useState(false);
  const [fading, setFading] = useState(false);
  const [hidden, setHidden] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open) {
      setFading(false);
      return;
    }

    const fadeTimer = window.setTimeout(() => {
      setFading(true);
    }, AUTO_HIDE_MS);

    const hideTimer = window.setTimeout(() => {
      setHidden(true);
    }, AUTO_HIDE_MS + FADE_OUT_MS);

    return () => {
      window.clearTimeout(fadeTimer);
      window.clearTimeout(hideTimer);
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;

    function handleClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [open]);

  if (hidden) return null;

  return (
    <div
      ref={containerRef}
      className={`ag-badge-widget${fading ? ' ag-badge-fading' : ''}`}
      aria-live="polite"
    >
      {open && (
        <div role="dialog" aria-label="Built with Antigravity" className="ag-badge-popover">
          <AntigravityLogo />
          <p className="ag-badge-text">
            Made with <strong>Antigravity</strong> for <strong>BuilderSpace 2026</strong>
          </p>
          <button
            type="button"
            className="ag-badge-close"
            aria-label="Close badge"
            onClick={() => setOpen(false)}
          >
            ×
          </button>
        </div>
      )}

      <button
        type="button"
        className="ag-badge-button"
        aria-expanded={open}
        aria-label="Made with Antigravity for BuilderSpace 2026"
        onClick={() => setOpen((prev) => !prev)}
      >
        <AntigravityLogo />
      </button>
    </div>
  );
}
