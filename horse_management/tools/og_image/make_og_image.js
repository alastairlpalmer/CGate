// Makes the share picture of the public site: static/marketing/og-image.png,
// 1200 x 630 (docs/MARKETING_SITE_PLAN.md, item S6). The design is in
// og_image.html, next to this file. Change it there, then run, from
// horse_management/:
//
//   node tools/og_image/make_og_image.js
//
// It needs Playwright with Chromium (npm install playwright, then
// npx playwright install chromium). The picture must stay under 150 KB.
//
// The page is served from a made-up address, not from file://: Chromium
// does not load a font from a file:// page. Each path is read from
// horse_management/, so the font paths in og_image.html work in both.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..', '..');
const ORIGIN = 'http://og-image.invalid';
const PAGE = '/tools/og_image/og_image.html';
const OUT = path.join(ROOT, 'static', 'marketing', 'og-image.png');
const TYPES = { '.html': 'text/html', '.woff2': 'font/woff2' };
const MAX_BYTES = 150 * 1024;

(async () => {
    const browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
    await page.route(`${ORIGIN}/**`, (route) => {
        const file = path.join(ROOT, decodeURIComponent(new URL(route.request().url()).pathname));
        if (!file.startsWith(ROOT + path.sep) || !fs.existsSync(file)) {
            return route.fulfill({ status: 404, body: '' });
        }
        return route.fulfill({ body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] });
    });
    await page.goto(ORIGIN + PAGE);
    await page.evaluate(() => document.fonts.ready);
    const loaded = await page.evaluate(() => [...document.fonts].map((font) => `${font.family}: ${font.status}`));
    if (!loaded.every((line) => line.endsWith('loaded'))) {
        console.error('A font did not load:', loaded.join(', '));
        process.exit(1);
    }
    fs.mkdirSync(path.dirname(OUT), { recursive: true });
    await page.locator('.card').screenshot({ path: OUT });
    await browser.close();
    const size = fs.statSync(OUT).size;
    console.log(`${path.relative(ROOT, OUT)}: ${Math.round(size / 1024)} KB`);
    if (size > MAX_BYTES) {
        console.error('Over 150 KB: make the design simpler (fewer soft gradients).');
        process.exit(1);
    }
})();
