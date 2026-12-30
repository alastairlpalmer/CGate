// Yard staff at a stable with a weak signal: the role "Yard staff" adds a
// note and a photo to a horse, the preview of a horse does not load and has
// Try again, and a save that fails says so and does not lose the entries.
// Horses 24 (phone) and 25 (computer).
//   python e2e/run.py weak_signal
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');

const injuries = (horse, name) => Number(db(`from health.models import MedicalCondition as M; print(M.objects.filter(horse_id=${horse}, name='${name}').count())`));
const photosOf = (horse) => Number(db(`from core.models import HorsePhoto as P; print(P.objects.filter(horse_id=${horse}).count())`));
const NAME = '#popup-body input[name="name"]';

async function run(kind) {
  const horse = kind === 'phone' ? 24 : 25;
  const t = (name) => `[${kind}] ${name}`;
  const { browser, context, page, errors } = await open(kind, 'yardhand', 'QaPass12345!');
  page.setDefaultTimeout(15000);
  const shot = (name) => page.screenshot({ path: `${OUT}/weak-${kind}-${name}.png` });
  const goHorse = async () => { await page.goto(`${BASE}/horses/${horse}/`); await page.waitForLoadState('networkidle'); };
  // The Injury tile: on a phone it is in the sheet behind More.
  const tapInjury = async (before) => {
    if (kind === 'phone') {
      await page.locator('.qa-strip .qa-tile', { hasText: 'More' }).click();
      await page.waitForSelector('[data-testid="record-actions"]');
      await page.waitForTimeout(400);
    }
    if (before) { await before(); }
    await page.locator('[data-testid="record-injury-tile"]:visible').click();
  };
  const openInjury = async () => {
    await tapInjury();
    await page.waitForSelector(NAME);
    await page.waitForTimeout(300);
  };

  const preview = async () => {
    await page.goto(`${BASE}/horses/`);
    await page.waitForLoadState('networkidle');
    await context.setOffline(true);
    await page.locator('[data-horse-link]:visible').nth(1).click();
    const failed = page.locator('[data-preview-failed]');
    await failed.waitFor();
    await shot('3-preview');
    check(t('the preview says that there is no signal'), /No signal/.test(await failed.innerText()));
    await failed.locator('button', { hasText: 'Try again' }).click();
    await page.waitForTimeout(800);
    check(t('Try again with no signal keeps the message'), await failed.count() === 1);
    await context.setOffline(false);
    await failed.waitFor({ state: 'detached' });
    check(t('the preview loads when the signal is back'), (await page.locator('#horse-preview-body').innerText()).trim().length > 20);
  };

  // 1. A note and a photo.
  await goHorse();
  const card = page.locator('[data-testid="diary-card"]');
  await card.locator('textarea[name="text"]').fill(`Left some hay (${kind}).`);
  await card.locator('[data-testid="diary-add"]').click();
  const note = page.locator('[data-testid="diary-note"]', { hasText: 'Left some hay' });
  await note.waitFor();
  check(t('yard staff add a note to a horse'), await note.count() === 1);
  await card.scrollIntoViewIfNeeded();
  await shot('1-note');
  const before = photosOf(horse);
  await page.locator(`a[href*="/horses/${horse}/photos/add"]:visible`).first().click();
  await page.waitForSelector('#popup-body form');
  await page.waitForTimeout(300);
  await shot('2-photo-form');
  const words = await page.locator('#popup-body').innerText();
  check(t('the photo form has no profile picture choice'), !/profile/i.test(words), words);
  await page.locator('#popup-body input[type="file"][multiple]:not([name])').setInputFiles(`${A}/small.jpg`);
  await page.waitForTimeout(1500);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => !document.querySelector('#popup-body form'));
  check(t('yard staff add a photo to a horse'), photosOf(horse) === before + 1, photosOf(horse));

  // 2. A form that does not open, and (computer only) the preview beside
  // the list of horses.
  await goHorse();
  await tapInjury(() => context.setOffline(true));
  const again = page.locator('#popup-body button', { hasText: 'Try again' });
  await again.waitFor();
  await shot('3-form');
  await again.click();
  await page.waitForTimeout(800);
  check(t('Try again in the sheet with no signal keeps the message'), await again.count() === 1);
  await context.setOffline(false);
  await again.click();
  await page.waitForSelector(NAME);
  check(t('Try again in the sheet opens the form'), true);
  if (kind === 'desktop') { await preview(); }

  // 3. A save with no signal: the message, then close, then Restore.
  await goHorse();
  await openInjury();
  await page.fill(NAME, 'Weak signal');
  await context.setOffline(true);
  await page.locator('#popup-body button[type="submit"]').click();
  const error = page.locator('[data-save-error]');
  await error.waitFor();
  await shot('4-not-saved');
  check(t('a save with no signal says Not saved'), (await error.innerText()).startsWith('Not saved. There is no signal.'), await error.innerText());
  await page.keyboard.press('Escape');
  const banner = page.locator('[data-draft-offer]');
  await banner.waitFor();
  await page.waitForTimeout(900);
  await shot('5-kept');
  const inView = () => banner.evaluate((el) => {
    const box = el.getBoundingClientRect();
    const hit = document.elementFromPoint(box.left + box.width / 2, box.top + 12);
    return box.top >= 0 && box.bottom <= window.innerHeight && el.contains(hit);
  });
  check(t('the message about the entries is in view'), await inView());
  check(t('to close the form does not ask to discard'), !(await page.locator('#confirm-panel').isVisible()));
  check(t('the page says that the entries are kept'), /did not go through/.test(await banner.innerText()));
  await banner.locator('button', { hasText: 'Restore' }).click();
  await page.waitForTimeout(1000);
  check(t('Restore with no signal keeps the entries'), await banner.isVisible());
  await context.setOffline(false);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(500);
  if (await page.locator('#popup-body form').count() === 0) {
    if (await page.locator('#popup-body').isVisible()) { await page.keyboard.press('Escape'); await page.waitForTimeout(500); }
    await banner.locator('button', { hasText: 'Restore' }).click();
  }
  await page.waitForFunction((s) => (document.querySelector(s) || {}).value === 'Weak signal', NAME);
  check(t('Restore fills the form again'), true);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'));
  check(t('the restored form saves one injury'), injuries(horse, 'Weak signal') === 1, injuries(horse, 'Weak signal'));
  check(t('the banner is gone after the save'), await banner.count() === 0);

  // 4. The signal stops during the save: the save arrived, no answer came.
  await openInjury();
  await page.fill(NAME, 'Lost answer');
  await page.route('**/health/injuries/**', async (route) => {
    if (route.request().method() === 'POST') { await route.fetch(); await route.abort('connectionreset'); } else { route.continue(); }
  });
  await page.locator('#popup-body button[type="submit"]').click();
  await error.waitFor();
  check(t('a save with no answer says that it is not known'), /We do not know if this is saved/.test(await error.innerText()), await error.innerText());
  await shot('6-unknown');
  await page.unroute('**/health/injuries/**');
  await page.keyboard.press('Escape');
  await banner.waitFor();
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(900);
  await shot('7-look-first');
  check(t('the message to look first is in view'), await inView());
  check(t('the page shows the record that arrived'), (await page.locator('#main-content').innerText()).includes('Lost answer'));
  check(t('the page says to look first'), /Look for the record here first/.test(await banner.innerText()));
  await banner.locator('button', { hasText: 'Discard' }).click();
  check(t('Discard takes the banner off'), await banner.count() === 0);
  check(t('the record is there one time'), injuries(horse, 'Lost answer') === 1);

  const real = errors.filter((e) => !/Failed to load resource|net::ERR|htmx:sendError|htmx:afterRequest/.test(e));
  check(t('no other error in the browser or from the server'), real.length === 0, real.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n').slice(0, 3).join(' ')); }
  }
  process.exit(summary() ? 1 : 0);
})();
