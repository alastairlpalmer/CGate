// EquiTab brand colours (tailwind.config.js and static/css/marketing.input.css; docs/EQUITAB_BRAND.md).
// One place for the scene, the screens and the pop-out cards, so the hero matches the site.
export const CG = {
  teal: '#1C4A4A',      // Teal (forest): buttons, headings
  teal2: '#245858',     // Teal
  sage: '#88B4A5',      // Sage
  sageText: '#4A7468',  // sage text
  sage50: '#F3F7F5', sage100: '#E4EEEA', sage200: '#D3E4DD', sage300: '#B4D0C5',
  gold: '#88B4A5',      // Sage accent (on teal only)
  goldDeep: '#4A7468',
  sand: '#DCE8E3', sand50: '#F5F9F7', sand100: '#EDF4F1',
  ivory: '#F7F7F7',     // app body (parchment)
  chrome: '#ECEFEE',    // app window bar
  charcoal: '#101A1A', charcoalLight: '#4A5656',
  meadow: '#3F7A4F',    // "add a record" green
  rust: '#A0522D',      // due, overdue, unbilled
  info: '#246A87',
  pillBg: '#E3F1E8', pillFg: '#2F6B4F', // "done" pill in the app mock-ups
  // muted greens for grass, trees and hedges: sage, not bright green
  lawn: '#6f8b72', tree: ['#4f6a56', '#58735e', '#617c66'], hedge: '#4c6752',
};

// Feature tile colours (marketing/content.py FEATURE_TILES "tint"): each pop-out card uses the colour of
// the tile for that part of C-Gate, so the hero and the Features page look the same.
export const TILE = {
  horses: '#1C4A4A',
  locations: '#2F6B4F',
  health: '#6E3B2A',
  feed: '#5A6430',
  racing: '#6B4A1A',     // Door tags (racing yards)
  owners: '#7A4A1E',
  updates: '#4A3B5C',
  extras: '#7A3B4E',
  finances: '#24405A',   // Invoices and Xero
  rota: '#2E5A5E',
  notifications: '#3D5A63',
  portal: '#4A3B5C',
  accounts: '#2C4650',
};
