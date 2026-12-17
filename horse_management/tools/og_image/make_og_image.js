// Makes the share pictures of the public site, 1200 x 630
// (docs/MARKETING_SITE_PLAN.md, item S6): static/marketing/og-image.png for
// Home, and static/marketing/og/<page>.jpg for each page in PAGES. The
// design is in og_image.html, next to this file. Change it there, then run,
// from horse_management/:
//
//   node tools/og_image/make_og_image.js
//
// It needs Playwright with Chromium (npm install playwright, then
// npx playwright install chromium). Each picture must stay under 150 KB.
// A feature page's picture shows a still from its lead demo video (its
// poster, static/marketing/videos/): make the posters first.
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
const TYPES = { '.html': 'text/html', '.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' };
const POSTERS = '/static/marketing/videos/';
// Each page's words match its title on the site (marketing/content.py).
const PAGES = [
    { out: 'og-image.png' },
    { out: 'og/pricing.jpg', title: 'Pay for each horse', line: 'Basic £1.25 and Pro £1.75 a horse a month. Accountancy add-on.' },
    { out: 'og/about.jpg', title: 'A horse CRM, built by those doing it', line: 'Manage quicker, get paid faster, track costs, and keep staff and owners informed.' },
    { out: 'og/contact.jpg', title: 'Get in touch', line: 'Ask for a demo or a free trial. We reply within 1 working day.' },
    { out: 'og/yard.jpg', title: 'Every horse, field and health job', line: 'Horses, fields on a map, health and feed.', shot: 'locations.jpg' },
    { out: 'og/manage.jpg', title: 'Training and breeding', line: 'Built with yards: join as a design partner.', shot: 'training.jpg' },
    { out: 'og/office.jpg', title: 'Owners, invoices and charges', line: 'Invoices in one click, sent to each owner and to Xero.', shot: 'office.jpg' },
    { out: 'og/xero-for-livery-yards.jpg', title: 'Xero for livery yards', line: 'Invoices to Xero in one click. Payments matched back each night.', shot: 'office.jpg' },
    { out: 'og/livery-yard-invoicing.jpg', title: 'Livery yard invoicing', line: 'Monthly invoices from your records, in one click.', shot: 'charges.jpg' },
    { out: 'og/how-to-choose-livery-yard-software.jpg', title: 'How to choose livery yard software', line: '10 checks for UK yards, and when EquiTab is not the right choice.', shot: 'horses.jpg' },
    { out: 'og/livery-yard-spreadsheet.jpg', title: 'A spreadsheet or livery yard software?', line: 'Compare the two, task by task.', shot: 'office.jpg' },
    { out: 'og/racing-yard-software.jpg', title: 'Racing yard software', line: 'Your barns, stables and owners, in one place.', shot: 'office.jpg' },
    { out: 'og/horse-owner-updates.jpg', title: 'Horse owner updates', line: 'Drafted each week. Your word and photos. Every owner.', shot: 'office.jpg' },
    { out: 'og/horse-co-ownership-billing.jpg', title: 'Billing co-owners of a horse', line: 'Livery and extras split by share. Every penny billed.', shot: 'office.jpg' },
    { out: 'og/your-data.jpg', title: 'Your data', line: 'Backed up every night. A login for each person. Yours to export.' },
    { out: 'og/polo-yard-software.jpg', title: 'Polo yard software', line: 'Your ponies, fields and patrons, in one place.', shot: 'locations.jpg' },
    { out: 'og/help-centre.jpg', title: 'EquiTab help centre', line: 'Step-by-step guides for you and your team.' },
];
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
    for (const item of PAGES) {
        const query = new URLSearchParams();
        if (item.title) { query.set('title', item.title); }
        if (item.line) { query.set('line', item.line); }
        if (item.shot) { query.set('shot', POSTERS + item.shot); }
        await page.goto(`${ORIGIN}${PAGE}?${query}`);
        await page.evaluate(() => document.fonts.ready);
        await page.evaluate(() => Promise.all([...document.images].map((img) => img.decode())));
        const loaded = await page.evaluate(() => [...document.fonts].map((font) => `${font.family}: ${font.status}`));
        if (!loaded.every((line) => line.endsWith('loaded'))) {
            console.error('A font did not load:', loaded.join(', '));
            process.exit(1);
        }
        const out = path.join(ROOT, 'static', 'marketing', item.out);
        fs.mkdirSync(path.dirname(out), { recursive: true });
        const jpeg = out.endsWith('.jpg');
        await page.locator('.card').screenshot({ path: out, type: jpeg ? 'jpeg' : 'png', quality: jpeg ? 84 : undefined });
        const size = fs.statSync(out).size;
        console.log(`${path.relative(ROOT, out)}: ${Math.round(size / 1024)} KB`);
        if (size > MAX_BYTES) {
            console.error('Over 150 KB: make the design simpler (fewer soft gradients).');
            process.exit(1);
        }
    }
    await browser.close();
})();
