// All of a form is in the pop-up sheet. The sheet has no icon to the full
// page of a form (December 2026).
//
// 1. A sweep: each button on the main pages that opens the sheet. The
//    sheet opens, has no such icon, has no error, and its body scrolls to
//    its last part.
// 2. The forms that show their page in the sheet, because the page has
//    more than the short form (PopupFormMixin.popup_full_page): Edit
//    placement, Edit location, Add charge, Edit charge.
// 3. A vaccination: "Add new vet" in the sheet.
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');

// The pages of the sweep. A function gives the address of the first
// record of a list.
const first = (list, pattern) => async (page) => {
  await page.goto(BASE + list);
  await page.waitForLoadState('networkidle');
  const hrefs = await page.locator('#main-content a[href]').evaluateAll((as) => as.map((a) => a.getAttribute('href')));
  return hrefs.find((h) => pattern.test(h)) || null;
};
const PAGES = [
  '/', '/horses/', first('/horses/', /^\/horses\/\d+\/$/),
  '/locations/', first('/locations/', /^\/locations\/\d+\/$/),
  '/owners/', first('/owners/', /^\/owners\/\d+\/$/),
  '/billing/charges/', '/billing/providers/', '/invoicing/',
  '/health/', '/health/breeding/', '/placements/',
  '/training/', '/training/setup/', '/training/lots/', '/training/log/',
  '/staff/', first('/staff/', /^\/staff\/\d+\/$/),
  '/settings/', '/billing/feed/',
];

const key = (url) => url.replace(/\d+/g, 'N').replace(/\?.*$/, '');

// Open the sheet from one trigger and wait for its content.
async function load(page, index) {
  return page.evaluate((index) => new Promise((resolve) => {
    const el = window.__triggers[index];
    const body = document.getElementById('popup-body');
    let done = false;
    const finish = (result) => { if (!done) { done = true; resolve(result); } };
    const settled = (e) => { if (e.detail.target === body) { cleanup(); setTimeout(() => finish('ok'), 250); } };
    const failed = (e) => { cleanup(); finish('error ' + (e.detail.xhr ? e.detail.xhr.status : '')); };
    const cleanup = () => {
      document.body.removeEventListener('htmx:afterSettle', settled);
      document.body.removeEventListener('htmx:responseError', failed);
    };
    document.body.addEventListener('htmx:afterSettle', settled);
    document.body.addEventListener('htmx:responseError', failed);
    setTimeout(() => { cleanup(); finish('timeout'); }, 8000);
    htmx.trigger(el, 'click');
  }), index);
}

async function closeSheet(page) {
  await page.evaluate(() => { const s = Alpine.store('popup'); if (s.open) s.close(true); });
  await page.waitForSelector('#popup-panel', { state: 'hidden' });
}

// The body of the sheet scrolls to its last part.
async function scrolls(page) {
  return page.evaluate(() => {
    const body = document.getElementById('popup-body');
    const panel = document.getElementById('popup-panel').getBoundingClientRect();
    const style = getComputedStyle(body);
    body.scrollTop = body.scrollHeight;
    const box = body.getBoundingClientRect();
    const reached = body.scrollTop + body.clientHeight >= body.scrollHeight - 1;
    const inside = box.bottom <= panel.bottom + 1 && box.bottom <= window.innerHeight + 1;
    const wide = body.scrollWidth <= body.clientWidth + 1;
    body.scrollTop = 0;
    return { ok: style.overflowY === 'auto' && reached && inside && wide, style: style.overflowY, reached, inside, wide,
      text: body.innerText.trim().length };
  });
}

async function sweep(kind, page, t) {
  const seen = new Set();
  let opened = 0;
  const bad = [];
  for (const entry of PAGES) {
    const address = typeof entry === 'function' ? await entry(page) : entry;
    if (!address) continue;
    // A yard can have a module off: ask first, so that a page that is
    // not there makes no error line in the console.
    const there = await page.request.get(BASE + address);
    if (there.status() !== 200) { console.log(`[${kind}] not there: ${address}`); continue; }
    await page.goto(BASE + address);
    await page.waitForLoadState('networkidle');
    const urls = await page.evaluate(() => {
      window.__triggers = [...document.querySelectorAll('[data-popup-title][hx-get]')]
        .filter((el) => (el.getAttribute('hx-target') || '') === '#popup-body');
      return window.__triggers.map((el) => el.getAttribute('hx-get'));
    });
    for (let i = 0; i < urls.length; i++) {
      if (seen.has(key(urls[i]))) continue;
      // The bar of the ticked horses: its sheets need ticks.
      if (await page.evaluate((i) => window.__triggers[i].hasAttribute(':hx-vals'), i)) continue;
      seen.add(key(urls[i]));
      const result = await load(page, i);
      const name = `${address} -> ${urls[i]}`;
      if (result !== 'ok') { bad.push(`${name}: ${result}`); await closeSheet(page).catch(() => {}); continue; }
      opened++;
      const open = await page.locator('#popup-panel').isVisible();
      const icon = await page.locator('[data-testid="popup-full-form"], #popup-body .popup-full-link').count();
      const link = await page.locator('#popup-body', { hasText: 'Open the full form' }).count();
      const scroll = await scrolls(page);
      if (!open) bad.push(`${name}: the sheet is not open`);
      if (icon || link) bad.push(`${name}: a link to the full form`);
      if (!scroll.ok) bad.push(`${name}: scroll ${JSON.stringify(scroll)}`);
      if (!scroll.text) bad.push(`${name}: the sheet is empty`);
      await closeSheet(page);
      // A page of the sweep is not changed, but a sheet can read it again.
      await page.evaluate(() => {
        window.__triggers = [...document.querySelectorAll('[data-popup-title][hx-get]')]
          .filter((el) => (el.getAttribute('hx-target') || '') === '#popup-body');
      });
      const now = await page.evaluate(() => window.__triggers.map((el) => el.getAttribute('hx-get')));
      if (now.join('|') !== urls.join('|')) break;
    }
  }
  console.log(`[${kind}] the sweep opened ${opened} different sheets`);
  check(t('the sweep found the sheets of the app'), opened >= 25, opened);
  check(t('each sheet opens, scrolls to its end and has no link to the full form'), bad.length === 0, bad.join(' || '));
}

async function openFrom(page, selector) {
  await page.evaluate((selector) => htmx.trigger(document.querySelector(selector), 'click'), selector);
  await page.waitForSelector('#popup-body .popup-page form, #popup-body > form', { state: 'visible' });
  await page.waitForTimeout(400);
}

async function fullPages(kind, page, t) {
  // Edit placement: the page of the form, with "Delete Placement".
  const horse = db("from core.models import Placement; p = Placement.objects.filter(end_date__isnull=True).order_by('pk').first(); print(p.horse_id)");
  await page.goto(`${BASE}/horses/${horse}/`);
  await page.waitForLoadState('networkidle');
  await openFrom(page, '[data-popup-title="Edit placement"]');
  check(t('Edit placement shows its page in the sheet'), (await page.locator('#popup-body .popup-page').count()) === 1);
  const del = page.locator('#popup-body button', { hasText: 'Delete Placement' });
  check(t('Edit placement has Delete Placement'), (await del.count()) === 1);
  await del.scrollIntoViewIfNeeded();
  check(t('Delete Placement is in view after a scroll'), await del.isVisible());
  await page.screenshot({ path: `${OUT}/all-${kind}-placement.png` });
  // A save closes the sheet and stays on the horse.
  await page.fill('#popup-body textarea[name="notes"]', `Panel note ${kind}`);
  await page.locator('#popup-body .form-footer button[type="submit"]').click();
  await page.waitForSelector('#popup-panel', { state: 'hidden' });
  check(t('a save of the placement closes the sheet and stays on the horse'), page.url() === `${BASE}/horses/${horse}/`, page.url());
  check(t('the placement has the note'), db(`from core.models import Placement; print(Placement.objects.filter(horse_id=${horse}, notes='Panel note ${kind}').count())`) === '1');

  // Edit location: Archive and Delete are in the sheet.
  const place = db("from core.models import Location; l = Location.objects.active().order_by('pk').first(); print(l.pk)");
  await page.goto(`${BASE}/locations/${place}/`);
  await page.waitForLoadState('networkidle');
  await openFrom(page, `[hx-get^="/locations/${place}/edit/"][data-popup-title]`);
  check(t('Edit location shows its page in the sheet'), (await page.locator('#popup-body .popup-page').count()) === 1);
  const text = await page.locator('#popup-body').innerText();
  check(t('Edit location has the archive part'), /archive/i.test(text), text.slice(-300));
  check(t('Edit location has the map picker'), (await page.locator('#popup-body [data-coord-picker], #popup-body .coord-picker, #popup-body input[name="coords_text"]').count()) >= 1);
  await page.locator('#popup-body').evaluate((el) => { el.scrollTop = el.scrollHeight; });
  await page.screenshot({ path: `${OUT}/all-${kind}-location.png` });
  const name = await page.inputValue('#popup-body input[name="name"]');
  await page.fill('#popup-body textarea[name="description"]', `Panel text ${kind}`);
  await page.locator('#popup-body .form-footer button[type="submit"]').click();
  await page.waitForSelector('#popup-panel', { state: 'hidden' });
  check(t('a save of the location closes the sheet and stays on the page'), page.url() === `${BASE}/locations/${place}/`, page.url());
  check(t('the location has the text'), db(`from core.models import Location; print(Location.objects.filter(pk=${place}, description='Panel text ${kind}', name=${JSON.stringify(name)}).count())`) === '1');

  // Add charge: tick two horses, a receipt, one save.
  await page.goto(`${BASE}/billing/charges/`);
  await page.waitForLoadState('networkidle');
  await openFrom(page, '[hx-get^="/billing/charges/add/"][data-popup-title]');
  check(t('Add charge shows its page in the sheet'), (await page.locator('#popup-body .popup-page #charge-form').count()) === 1);
  const ticks = page.locator('#popup-body input[name="horses"]');
  check(t('Add charge has the horses to tick'), (await ticks.count()) >= 2);
  await ticks.nth(0).check();
  await ticks.nth(1).check();
  check(t('the count of ticked horses shows'), (await page.locator('#popup-body [data-horse-count]').innerText()).trim() === '2 ticked');
  check(t('Add charge has "Split by ownership"'), (await page.locator('#popup-body input[name="split_by_ownership"]').count()) === 1);
  const types = await page.locator('#popup-body select[name="charge_type"] option').evaluateAll((os) => os.map((o) => o.value).filter(Boolean));
  await page.locator('#popup-body select[name="charge_type"]').selectOption(types[0]);
  const description = `Panel charge ${kind}`;
  await page.fill('#popup-body input[name="description"]', description);
  await page.fill('#popup-body input[name="amount"]', '12.50');
  await page.setInputFiles('#popup-body input[name="receipt_image"]', `${A}/small.jpg`);
  await page.screenshot({ path: `${OUT}/all-${kind}-charge.png` });
  await page.locator('#popup-body .form-footer button[type="submit"]').click();
  await page.waitForSelector('#popup-panel', { state: 'hidden' });
  check(t('a save of the charge closes the sheet and stays on the list'), page.url() === `${BASE}/billing/charges/`, page.url());
  const made = db(`from billing.models import ExtraCharge; q = ExtraCharge.objects.filter(description=${JSON.stringify(description)}); print(q.count(), q.exclude(receipt_image='').count())`);
  check(t('two charges are made, each with the receipt'), made === '2 2', made);

  // Edit charge: the receipt and the history are in the sheet.
  const charge = db(`from billing.models import ExtraCharge; print(ExtraCharge.objects.filter(description=${JSON.stringify(description)}).first().pk)`);
  await page.goto(`${BASE}/billing/charges/`);
  await page.waitForLoadState('networkidle');
  await openFrom(page, `[hx-get^="/billing/charges/${charge}/edit/"][data-popup-title]`);
  check(t('Edit charge has the link to the receipt'), (await page.locator('#popup-body a', { hasText: 'View receipt' }).count()) === 1);
  check(t('Edit charge has the history'), (await page.locator('#popup-body [data-testid="history-panel"]').count()) === 1);
  await page.fill('#popup-body input[name="amount"]', '14.00');
  await page.locator('#popup-body .form-footer button[type="submit"]').click();
  await page.waitForSelector('#popup-panel', { state: 'hidden' });
  check(t('a save of the charge keeps the receipt'), db(`from billing.models import ExtraCharge; c = ExtraCharge.objects.get(pk=${charge}); print(c.amount, bool(c.receipt_image))`) === '14.00 True');
}

async function vet(kind, page, t) {
  const horse = db("from core.models import Horse; print(Horse.objects.filter(is_active=True).order_by('pk').first().pk)");
  await page.goto(`${BASE}/horses/${horse}/`);
  await page.waitForLoadState('networkidle');
  await openFrom(page, '[hx-get^="/health/vaccinations/add/"][data-popup-title]');
  check(t('the vaccination is the short form'), (await page.locator('#popup-body > form').count()) === 1 && (await page.locator('#popup-body .popup-page').count()) === 0);
  await page.locator('#popup-body [data-testid="more-details"] summary').click();
  const add = page.locator('#popup-body button[title="Add new vet"]');
  check(t('the Vet box has "Add new vet"'), (await add.count()) === 1);
  await add.click();
  const name = `Panel Vet ${kind}`;
  await page.fill('#popup-body #new-vet-name', name);
  await page.locator('#popup-body button', { hasText: /^Add$/ }).click();
  await page.waitForFunction((name) => {
    const select = document.querySelector('#popup-body select[name="vet"]');
    return select && select.selectedOptions[0] && select.selectedOptions[0].textContent.includes(name);
  }, name, { timeout: 5000 }).catch(() => {});
  const chosen = await page.locator('#popup-body select[name="vet"]').evaluate((s) => s.selectedOptions[0].textContent);
  check(t('the new vet is made and selected'), chosen.includes(name), chosen);
  await page.screenshot({ path: `${OUT}/all-${kind}-vet.png` });
  await closeSheet(page);
}

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const { browser, page, errors } = await open(kind);
  await sweep(kind, page, t);
  await fullPages(kind, page, t);
  await vet(kind, page, t);
  check(t('no error of the page'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
