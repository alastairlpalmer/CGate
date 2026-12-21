// Makes the PNG files of the EquiTab logo and icons from the SVG files that
// build_brand.py writes (docs/EQUITAB_BRAND.md). Run from horse_management/:
//
//   node tools/equitab_brand/render_png.js
//
// It needs Playwright with Chromium. Each PNG is drawn from its SVG at the
// size below, with a clear background (the icons fill their square).
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..', '..');
const BRAND = 'static/brand/equitab/';
const ICONS = 'static/icons/';

// The icons. "full": the mark on a Teal square that fills the picture, for
// iOS (which rounds the corners itself) and for Android's maskable icons
// (the mark stays inside the middle 60 %, the safe zone).
const TEAL = '#1C4A4A';

const JOBS = [
    { svg: BRAND + 'equitab-logo-horizontal.svg', out: BRAND + 'equitab-logo-horizontal.png', width: 1254 },
    { svg: BRAND + 'equitab-logo-horizontal-reverse.svg', out: BRAND + 'equitab-logo-horizontal-reverse.png', width: 1254 },
    { svg: BRAND + 'equitab-logo.svg', out: BRAND + 'equitab-logo.png', width: 947 },
    { svg: BRAND + 'equitab-logo-reverse.svg', out: BRAND + 'equitab-logo-reverse.png', width: 947 },
    { svg: BRAND + 'equitab-mark-reverse.svg', out: BRAND + 'equitab-mark.png', width: 452, colours: [['#FFFFFF', TEAL]] },
    { svg: BRAND + 'equitab-app-icon.svg', out: BRAND + 'equitab-app-icon-512.png', width: 512 },
    { svg: BRAND + 'equitab-app-icon.svg', out: BRAND + 'equitab-app-icon-180.png', width: 180 },
    { svg: BRAND + 'equitab-app-icon.svg', out: BRAND + 'equitab-app-icon-32.png', width: 32 },
    { svg: BRAND + 'equitab-app-icon.svg', out: BRAND + 'equitab-app-icon-16.png', width: 16 },
    { svg: BRAND + 'equitab-app-icon.svg', out: ICONS + 'icon-512.png', width: 512 },
    { svg: BRAND + 'equitab-app-icon.svg', out: ICONS + 'icon-192.png', width: 192 },
    { svg: BRAND + 'equitab-app-icon.svg', out: ICONS + 'favicon-32.png', width: 32 },
    { svg: BRAND + 'equitab-app-icon.svg', out: ICONS + 'favicon-16.png', width: 16 },
    { full: 0.56, out: ICONS + 'apple-touch-icon.png', width: 180 },
    { full: 0.50, out: ICONS + 'icon-maskable-512.png', width: 512 },
    { full: 0.50, out: ICONS + 'icon-maskable-192.png', width: 192 },
    // the iPhone app's icon (ios-app/scripts/make_images.py makes it opaque)
    { full: 0.56, out: BRAND + 'equitab-app-icon-ios-1024.png', width: 1024 },
];

function fullIcon(share) {
    // The mark, `share` of the width, on a square of Teal with no corners.
    const mark = fs.readFileSync(path.join(ROOT, BRAND, 'equitab-mark-reverse.svg'), 'utf8')
        .replace(/ width="[\d.]+" height="[\d.]+"/, ` width="${share * 100}%"`);
    return `<div style="width:100vw;height:100vh;background:${TEAL};display:grid;place-items:center">${mark}</div>`;
}

(async () => {
    const browser = await chromium.launch();
    const page = await browser.newPage();
    for (const job of JOBS) {
        let body;
        let height = job.width;
        if (job.full) {
            body = fullIcon(job.full);
        } else {
            let svg = fs.readFileSync(path.join(ROOT, job.svg), 'utf8');
            for (const [from, to] of job.colours || []) svg = svg.split(from).join(to);
            const [, w, h] = svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/);
            height = Math.round(job.width * Number(h) / Number(w));
            body = svg.replace(/ width="[\d.]+" height="[\d.]+"/, ` width="${job.width}" height="${height}"`);
        }
        await page.setViewportSize({ width: job.width, height });
        await page.setContent(`<html><body style="margin:0;background:transparent">${body}</body></html>`);
        await page.screenshot({ path: path.join(ROOT, job.out), omitBackground: true, clip: { x: 0, y: 0, width: job.width, height } });
        console.log(job.out, `${job.width} x ${height}`);
    }
    await browser.close();
})();
