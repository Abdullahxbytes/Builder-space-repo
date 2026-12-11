/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: 'var(--primary)',
          50: 'var(--canvas)',
          100: 'var(--soft-green)',
          200: 'var(--border)',
          700: 'var(--primary)',
          800: 'var(--brand)',
          900: 'var(--brand)',
          950: 'var(--heading)',
        },
        accent: 'var(--accent)',
      },
      fontFamily: { sans: 'var(--font-body)', heading: 'var(--font-heading)' },
    },
  },
};
