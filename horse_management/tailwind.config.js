/** @type {import('tailwindcss').Config} */
module.exports = {
  // Tailwind 4 reads only the theme from this file (static/css/input.css
  // loads it with @config). What to scan, and the classes built at runtime
  // that the old `safelist` kept, are listed in input.css (@source).
  theme: {
    // The palette is defined here (not under `extend`) on purpose: Tailwind's
    // default colours (gray-*, red-*, amber-*, …) are switched off, so a class
    // that bypasses the brand tokens generates no CSS and shows up unstyled
    // instead of quietly shifting hue from page to page.
    colors: {
      inherit: 'inherit',
      current: 'currentColor',
      transparent: 'transparent',
      black: '#000',
      white: '#fff',
      // The C-GATE brand (brand pack v1.0, December 2026; the guidelines'
      // page 10). Token names are the old ones, so every class takes the
      // brand: forest/brim = Deep Teal, sage = Sage, sand/crown = Gold
      // tints, charcoal = Charcoal, parchment = Ivory. The marketing pages
      // use the same colours (static/css/marketing.input.css).
      // Meadow green: the Record button on the horse pane, the one place a
      // green says "add a record". White text on it is 5.3:1.
      meadow: {
        DEFAULT: '#3F7A4F',
        dark: '#346842',
      },
      // Deep Teal #1E4A4C, the primary colour. Teal #28595A for hover.
      // Ivory or white text on it is 8.8:1 or better.
      forest: {
        DEFAULT: '#1E4A4C',
        light: '#28595A',
      },
      brim: {
        DEFAULT: '#1E4A4C',
        light: '#28595A',
      },
      // Sage. The brand's Sage #A9BCB2 is too light for text, so DEFAULT
      // is Sage with 65% Deep Teal (#4F7270): 5.3:1 on white, 4.8:1 on
      // Ivory (WCAG AA for small text). The scale is Sage tints.
      sage: {
        DEFAULT: '#4F7270',
        50: '#F2F5F3',
        100: '#E5EBE8',
        200: '#D4DED8',
        300: '#BFCEC6',
        400: '#A9BCB2',
        light: '#A9BCB2',
      },
      // Gold #D9C393 tints, for warm panels and accents. Gold itself is for
      // small accents on Deep Teal only; on a light surface use gold-deep.
      sand: {
        DEFAULT: '#E8DBBE',
        50: '#F9F6EF',
        100: '#F4EDDF',
        200: '#EEE4CE',
        light: '#F0E7D4',
      },
      crown: {
        DEFAULT: '#E8DBBE',
        light: '#F0E7D4',
      },
      gold: {
        DEFAULT: '#D9C393',
        deep: '#A98E57',
      },
      ivory: '#F5F3EB',
      // Charcoal #2A3435. light is Charcoal at 80% on white: 6.8:1.
      charcoal: {
        DEFAULT: '#2A3435',
        light: '#555D5D',
      },
      parchment: '#F5F3EB',
      // Saddle rust: not a brand colour, kept as the status colour for
      // "needs attention" (due, overdue, unbilled). The main button is
      // Deep Teal (.btn-primary in input.css).
      saddle: {
        DEFAULT: '#A0522D',
        dark: '#86431F',
        50: '#FDF5F0',
        100: '#F5E0D3',
      },
      'light-sage': '#E5EBE8',
      'error-red': {
        DEFAULT: '#C0392B',
        50: '#FDF2F1',
        100: '#F5D5D2',
      },
      'info-blue': {
        // #246A87: 4.5:1 or better as small text on white and its tints
        // (#2E86AB was 4.1:1).
        DEFAULT: '#246A87',
        50: '#EFF7FA',
        100: '#D2EAF2',
      },
    },
    extend: {
      // Web fonts are self-hosted (static/fonts, declared in input.css). The
      // fallback faces are metric-matched to Arial so text does not reflow
      // when the real font arrives.
      fontFamily: {
        heading: ['"Jost"', '"Jost Fallback"', 'system-ui', 'sans-serif'],
        body: ['"Inter"', '"Inter Fallback"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      borderRadius: {
        btn: '6px',
        card: '12px',
        sm: '4px',
      },
      // Deep Teal-tinted shadows: black shadows look muddy on the cream page.
      boxShadow: {
        card: '0 1px 2px rgba(42, 52, 53, 0.04), 0 4px 12px -4px rgba(30, 74, 76, 0.12)',
        float: '0 8px 24px -8px rgba(30, 74, 76, 0.25)',
      },
    },
  },
  plugins: [],
}
