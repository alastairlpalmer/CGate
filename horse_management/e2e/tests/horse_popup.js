// A horse's record in the pop-up sheet, over the Locations page
// (docs/HORSE_POPUP_PLAN.md). Select a location, then a horse in it: the
// record opens in the sheet, and the Locations page stays under it. The
// arrows in the sheet go to the horse before and after it in the list.
//   python e2e/run.py horse_popup
// No location on the map of the test data has a horse, so the test makes
// its own: a field on a site of its own (Popup Farm), on the map, with
// three horses in it. They are horses that no other test of its lane uses
// (e2e/seed.py). After that it only reads the screens.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

// The field (pk, site), with three horses in it.
const [locPk, site] = db([
  'from core.models import Location, Placement',
  "shape = Location.objects.filter(boundary__isnull=False).first()",
  "loc, _ = Location.objects.get_or_create(name='Popup Paddock', site='Popup Farm', defaults={'boundary': shape.boundary, 'boundary_source': shape.boundary_source, 'location_type': 'field', 'capacity': 4})",
  "ids = Placement.objects.filter(end_date__isnull=True, horse__is_active=True).exclude(horse_id__lte=21).exclude(horse_id__in=[41, 50, 59, 68]).order_by('-horse_id').values_list('pk', flat=True)[:3]",
  'Placement.objects.filter(pk__in=list(ids)).update(location=loc)',
  "print(f'{loc.pk}|{loc.site}')",
].join('\n')).split('|');

// A click from a script: on a phone the tab bar can lie over a row.
const tap = (locator) => locator.evaluate((el) => el.click());

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  // The map tiles are a stand-in (lib.js).
  const { browser, page, errors } = await open(kind);
  const shot = (name) => page.screenshot({ path: `${OUT}/horse-popup-${kind}-${name}.png` });
  const isOpen = () => page.evaluate(() => Alpine.store('popup').open);

  await page.goto(`${BASE}/locations/?view=map&site=${encodeURIComponent(site)}`);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(600);

  // 1. Open the location, then the horse.
  const scope = kind === 'phone' ? '[data-phone-map]' : '.loc-board';
  const all = page.locator(`${scope} [data-loc-kind="all"]`);
  if (await all.count()) { await tap(all.first()); }
  await tap(page.locator(`${scope} [data-loc-row][data-pk="${locPk}"]`).first());
  const rows = page.locator('[data-testid="loc-horse-row"]:visible');
  await rows.first().waitFor({ timeout: 8000 });
  // The row shows before htmx has wired it; a click then is a plain link.
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(400);
  // The horses in the order of the list: the arrows keep this order.
  const horses = await rows.evaluateAll((els) => els.map((el) => ({ name: el.dataset.popupTitle, pk: el.getAttribute('href').match(/\d+/)[0] })));
  check(t('the field lists three horses'), horses.length === 3, JSON.stringify(horses));
  const [{ name: horseName, pk: horsePk }] = horses;
  const row = rows.first();
  const before = page.url();
  await tap(row);
  await page.waitForSelector(`#popup-body [data-preview-for="${horsePk}"]`, { timeout: 8000 });
  await page.waitForTimeout(500);

  check(t('the record of the horse opens in the sheet'), await isOpen());
  check(t('the title of the sheet is the name of the horse'), (await page.textContent('#popup-title')).trim() === horseName, await page.textContent('#popup-title'));
  check(t('the address of the page does not change'), page.url() === before, page.url());
  check(t('the Locations page is still under the sheet'), await page.locator(`${scope} [data-loc-row][data-pk="${locPk}"]`).count() > 0);
  const full = page.locator('#popup-body [data-testid="horse-popup-footer"] a', { hasText: 'Open full profile' });
  check(t('the foot of the sheet has Open full profile, to the horse page'), (await full.getAttribute('href')) === `/horses/${horsePk}/`);
  check(t('a horse with no photo has no large empty photo block'), (await page.locator('#popup-body .preview-hero.is-empty').count()) === 0);
  await shot('open');

  // 2. The arrows: the horse before and after, in the order of the list.
  const place = () => page.textContent('[data-testid="popup-step-place"]');
  const arrow = (step) => page.locator(`[data-testid="popup-stepper"] [data-step="${step}"]`);
  const landed = async (n) => {
    await page.waitForSelector(`#popup-body [data-preview-for="${horses[n].pk}"]`, { timeout: 8000 });
    await page.waitForTimeout(300);
    return (await page.textContent('#popup-title')).trim() === horses[n].name && (await place()).trim() === `${n + 1} of 3`;
  };
  check(t('the sheet shows the arrows and "1 of 3"'), (await arrow('next').isVisible()) && (await place()).trim() === '1 of 3', await place());
  check(t('the first horse has no horse before it'), await arrow('prev').isDisabled());
  await arrow('next').click();
  check(t('the next arrow opens the second horse of the list'), await landed(1), await page.textContent('#popup-title'));
  check(t('after a step, the address is the same'), page.url() === before, page.url());
  if (kind === 'desktop') {
    check(t('focus stays on the arrow'), await page.evaluate(() => document.activeElement.dataset.step === 'next'));
    check(t('the names of the horses before and after are on the arrows'), (await arrow('prev').innerText()).includes(horses[0].name) && (await arrow('next').innerText()).includes(horses[2].name));
    await page.keyboard.press('ArrowRight');
  } else {
    await arrow('next').click();
  }
  check(t(kind === 'desktop' ? 'the → key opens the third horse' : 'the next arrow opens the third horse'), await landed(2), await page.textContent('#popup-title'));
  check(t('the last horse has no horse after it'), await arrow('next').isDisabled());
  await arrow('prev').click();
  check(t('the previous arrow goes back to the second horse'), await landed(1), await page.textContent('#popup-title'));
  await shot('step');

  // 3. Close goes back to the same page, with the location still open.
  await page.locator('#popup-body [data-testid="horse-popup-footer"] button', { hasText: 'Close' }).click();
  await page.waitForTimeout(400);
  check(t('Close closes the sheet'), !(await isOpen()));
  check(t('after Close, the address is the same'), page.url() === before, page.url());
  check(t('after Close, the horses of the location still show'), await row.isVisible());

  // 4. An action in the record loads into the same sheet, with no arrows.
  await tap(row);
  await page.waitForSelector(`#popup-body [data-preview-for="${horsePk}"]`);
  const move = page.locator('#popup-body a, #popup-body button').filter({ hasText: /^\s*Move\s*$/ }).first();
  if (await move.count()) {
    await move.click();
    await page.waitForSelector('#popup-body form', { timeout: 8000 });
    check(t('Move opens its form in the same sheet'), (await isOpen()) && page.url() === before, page.url());
    check(t('the form has no arrows'), !(await arrow('next').isVisible()));
    await shot('move');
  }

  // 5. On a phone, Back closes the sheet and stays on the page.
  if (kind === 'phone') {
    await page.goBack();
    await page.waitForTimeout(500);
    check(t('Back closes the sheet'), !(await isOpen()));
    check(t('after Back, the page is still Locations'), page.url().includes('/locations/'), page.url());
  } else {
    await page.keyboard.press('Escape');
    await page.waitForTimeout(400);
  }

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  check('the test has a field on the map', Boolean(locPk && site), `${locPk}|${site}`);
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['desktop', 'phone'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
