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
      // The EquiTab brand (brand guidelines v1.0, 18 December 2026, page
      // 10; docs/EQUITAB_BRAND.md). Token names are the old ones, so every
      // class takes the brand: forest/brim = Teal, sage = Sage, sand/crown
      // = Mist tints, gold = Sage accents, charcoal = Ink, parchment and
      // ivory = Paper. The marketing pages use the same colours
      // (static/css/marketing.input.css).
      // Meadow green: the Record button on the horse pane, the one place a
      // green says "add a record". White text on it is 5.1:1.
      meadow: {
        DEFAULT: '#3F7A4F',
        dark: '#346842',
      },
      // Teal #1C4A4A, the primary colour; #245858 for hover. White text on
      // it is 9.9:1, on the hover colour 8.0:1. deep is Deep Teal #123535,
      // the sidebar: Sage text on it is 5.8:1.
      forest: {
        DEFAULT: '#1C4A4A',
        light: '#245858',
        deep: '#123535',
      },
      brim: {
        DEFAULT: '#1C4A4A',
        light: '#245858',
      },
      // Sage. The brand's Sage #88B4A5 is too light for text, so DEFAULT
      // is Sage Deep #4A7468: 5.3:1 on white, 4.9:1 on Paper (WCAG AA for
      // small text). The scale is Sage tints; 100 is Mist.
      sage: {
        DEFAULT: '#4A7468',
        50: '#F3F7F5',
        100: '#E4EEEA',
        200: '#D3E4DD',
        300: '#B4D0C5',
        400: '#88B4A5',
        light: '#88B4A5',
      },
      // Mist #E4EEEA tints, for light panels (these were Gold tints).
      sand: {
        DEFAULT: '#DCE8E3',
        50: '#F5F9F7',
        100: '#EDF4F1',
        200: '#E4EEEA',
        light: '#E9F1ED',
      },
      crown: {
        DEFAULT: '#DCE8E3',
        light: '#E9F1ED',
      },
      // Sage for small accents on Teal or Deep Teal (it was Gold). On a
      // light surface use gold-deep (Sage Deep, 5.3:1 on white).
      gold: {
        DEFAULT: '#88B4A5',
        deep: '#4A7468',
      },
      ivory: '#F7F7F7',
      // Ink #101A1A. light is #4A5656: 7.6:1 on white.
      charcoal: {
        DEFAULT: '#101A1A',
        light: '#4A5656',
      },
      parchment: '#F7F7F7',
      // Saddle rust: not a brand colour, kept as the status colour for
      // "needs attention" (due, overdue, unbilled). The main button is
      // Teal (.btn-primary in input.css).
      saddle: {
        DEFAULT: '#A0522D',
        dark: '#86431F',
        50: '#FDF5F0',
        100: '#F5E0D3',
      },
      'light-sage': '#E4EEEA',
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
        heading: ['"Montserrat"', '"Montserrat Fallback"', 'system-ui', 'sans-serif'],
        body: ['"Inter"', '"Inter Fallback"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      borderRadius: {
        btn: '6px',
        card: '12px',
        sm: '4px',
      },
      // Teal-tinted shadows: black shadows look muddy on the Paper page.
      boxShadow: {
        card: '0 1px 2px rgba(16, 26, 26, 0.04), 0 4px 12px -4px rgba(28, 74, 74, 0.12)',
        float: '0 8px 24px -8px rgba(28, 74, 74, 0.25)',
      },
    },
  },
  plugins: [],
}
