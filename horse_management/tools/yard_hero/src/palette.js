// C-Gate brand colours (tailwind.config.js and static/css/marketing.input.css in the C-Gate repo).
// One place for the scene, the screens and the pop-out cards, so the hero matches the site.
export const CG = {
  teal: '#1E4A4C',      // Deep Teal (forest): buttons, sidebar, headings
  teal2: '#28595A',     // Teal
  sage: '#A9BCB2',      // Sage
  sageText: '#4F7270',  // sage text
  sage50: '#F2F5F3', sage100: '#E5EBE8', sage200: '#D4DED8', sage300: '#BFCEC6',
  gold: '#D9C393',      // gold (on teal only)
  goldDeep: '#A98E57',
  sand: '#E8DBBE', sand50: '#F9F6EF', sand100: '#F4EDDF',
  ivory: '#F5F3EB',     // app body (parchment)
  chrome: '#EEEAE0',    // app window bar
  charcoal: '#2A3435', charcoalLight: '#555D5D',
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
  horses: '#1E4A4C',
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
