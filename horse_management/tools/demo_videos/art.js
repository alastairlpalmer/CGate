// The still parts of a finished video, drawn by the browser so that they use
// the site's own fonts and colours: the background with the app's window,
// and one picture for each label. finish.py puts the recording into the
// window and the labels at the foot.
//
//   node art.js <folder>      (reads <folder>/log.json, writes <folder>/art/)
//
// The sizes here and in finish.py must agree: see LAYOUT.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const LAYOUT = {
  width: 1920, height: 1200,
  // The window: a bar, then the app at 1664 x 1040 (1440 x 900 at 1.156).
  window: { x: 128, y: 40, width: 1664, bar: 34, content: 1040, radius: 18 },
  // The middle of the label, from the top.
  labelY: 1157,
};
const FONTS = path.resolve(__dirname, '../../static/fonts');
const FACES = `
  @font-face { font-family: "DM Sans"; src: url("file://${FONTS}/DMSans-Variable.woff2") format("woff2"); font-weight: 400 700; }
  @font-face { font-family: "Source Sans 3"; src: url("file://${FONTS}/SourceSans3-Variable.woff2") format("woff2"); font-weight: 400 700; }`;

const folder = process.argv[2];
const { title, log } = JSON.parse(fs.readFileSync(path.join(folder, 'log.json'), 'utf8'));
const out = path.join(folder, 'art');
fs.mkdirSync(out, { recursive: true });

// The colours of the marketing site's hero (tailwind.config.js): forest,
// a lighter forest, and a fine grid.
const w = LAYOUT.window;
const BACKGROUND = `<!doctype html><html><head><style>${FACES}
  body { margin: 0; width: ${LAYOUT.width}px; height: ${LAYOUT.height}px; overflow: hidden;
    background: linear-gradient(135deg, #4F727D 0%, #3D5A63 48%, #2E454C 100%); font-family: "Source Sans 3"; }
  .grid { position: absolute; inset: 0; opacity: .07;
    background-image: linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px);
    background-size: 48px 48px; }
  .window { position: absolute; left: ${w.x}px; top: ${w.y}px; width: ${w.width}px; height: ${w.bar + w.content}px;
    border-radius: ${w.radius}px; background: #F5F2EA; overflow: hidden;
    box-shadow: 0 34px 80px rgba(16, 30, 34, .45), 0 0 0 1px rgba(255, 255, 255, .08); }
  .bar { height: ${w.bar}px; background: #fff; border-bottom: 1px solid #E6E1D1; display: flex; align-items: center; gap: 8px; padding: 0 16px; }
  .dot { width: 11px; height: 11px; border-radius: 50%; background: #E6E1D1; }
  .name { margin: 0 auto; transform: translateX(-30px); padding: 3px 14px; border-radius: 7px; background: #F5F2EA;
    color: #56737A; font-size: 14px; }
</style></head><body><div class="grid"></div>
  <div class="window"><div class="bar"><span class="dot"></span><span class="dot"></span><span class="dot"></span>
  <span class="name">Cgate · Hill Farm Livery · example data</span></div></div></body></html>`;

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
