// The still parts of a finished video, drawn by the browser so that they use
// the site's own fonts and colours: the background under the app,
// and one picture for each label. finish.py puts the recording on the
// background and the labels at the foot.
//
//   node art.js <folder>      (reads <folder>/log.json, writes <folder>/art/)
//
// The sizes here and in finish.py must agree: see LAYOUT.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const LAYOUT = {
  width: 1920, height: 1200,
  // The app fills the whole frame: 1152 x 720 at 1.667 (docs/DESIGN_REVIEW.md,
  // finding 29: in a window on a grid, its text was too small to read).
  window: { x: 0, y: 0, width: 1920, bar: 0, content: 1200, radius: 0 },
  // The middle of the label, from the top.
  labelY: 1136,
};
const FONTS = path.resolve(__dirname, '../../static/fonts');
const FACES = `
  @font-face { font-family: "DM Sans"; src: url("file://${FONTS}/DMSans-Variable.woff2") format("woff2"); font-weight: 400 700; }
  @font-face { font-family: "Source Sans 3"; src: url("file://${FONTS}/SourceSans3-Variable.woff2") format("woff2"); font-weight: 400 700; }`;

const folder = process.argv[2];
const { title, log } = JSON.parse(fs.readFileSync(path.join(folder, 'log.json'), 'utf8'));
const out = path.join(folder, 'art');
fs.mkdirSync(out, { recursive: true });

// The background under the app: the app fills the frame, so only its own
// cream shows. No window bar, gradient or grid.
const BACKGROUND = `<!doctype html><html><head><style>${FACES}
  body { margin: 0; width: ${LAYOUT.width}px; height: ${LAYOUT.height}px; overflow: hidden; background: #F5F2EA; }
</style></head><body></body></html>`;

const LABEL = (text) => `<!doctype html><html><head><style>${FACES}
  body { margin: 0; background: transparent; }
  .pill { display: inline-flex; align-items: center; gap: 14px; margin: 24px; padding: 13px 28px 13px 22px; border-radius: 999px;
    background: #fff; color: #2F4850; font: 600 27px/1.2 "DM Sans"; letter-spacing: -.01em; white-space: nowrap;
    box-shadow: 0 12px 30px rgba(16, 30, 34, .35); }
  .dot { width: 11px; height: 11px; border-radius: 50%; background: #A0522D; }
</style></head><body><span class="pill"><span class="dot"></span>${text.replace(/</g, '&lt;')}</span></body></html>`;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: LAYOUT.width, height: LAYOUT.height } });
  await page.setContent(BACKGROUND, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(out, 'background.png') });

  const labels = [];
  for (const entry of log.filter((e) => e.type === 'label')) {
    const file = `label-${labels.length + 1}.png`;
    await page.setContent(LABEL(entry.text), { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    const pill = page.locator('.pill');
    const box = await pill.boundingBox();
    // The picture keeps the pill's shadow: 24 px around it.
    const clip = { x: box.x - 24, y: box.y - 24, width: box.width + 48, height: box.height + 48 };
    await page.screenshot({ path: path.join(out, file), clip, omitBackground: true });
    labels.push({ file, text: entry.text, t: entry.t });
  }
  fs.writeFileSync(path.join(out, 'art.json'), JSON.stringify({ title, layout: LAYOUT, labels }, null, 2));
  await browser.close();
  console.log(`art: background and ${labels.length} labels`);
})().catch((error) => { console.error(error); process.exit(1); });
