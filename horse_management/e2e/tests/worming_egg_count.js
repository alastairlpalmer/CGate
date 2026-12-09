// A worming treatment is for an egg count, at phone size and at computer size.
//   python e2e/run.py worming_egg_count
const { BASE, OUT, db, open, check, summary } = require('../lib.js');
const overflow = (page) => page.evaluate(() => { const b = document.querySelector('#popup-body'); return b ? b.scrollWidth - b.clientWidth : -1; });

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const horse = kind === 'phone' ? { pk: 16 } : { pk: 17 };
  horse.name = db(`from core.models import Horse; print(Horse.objects.get(pk=${horse.pk}).name)`);
  const state = () => db(`from health.models import WormEggCount as C, WormingTreatment as W; print(C.objects.filter(horse_id=${horse.pk}).count(), W.objects.filter(horse_id=${horse.pk}).count(), W.objects.filter(horse_id=${horse.pk}, egg_count__isnull=False).count())`);
  const { browser, page, errors } = await open(kind);
  const shot = (name, full) => page.screenshot({ path: `${OUT}/egg-${kind}-${name}.png`, fullPage: !!full });
  const openTile = async (label) => {
    await page.goto(`${BASE}/horses/${horse.pk}/`);
    await page.waitForLoadState('networkidle');
    if (kind === 'phone') {
      await page.locator('.qa-strip .qa-tile', { hasText: 'More' }).click();
      await page.waitForSelector('[data-testid="record-actions"]');
      await page.locator('[data-testid="record-actions"] .qa-tile', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).click();
    } else {
      await page.locator('#quick-actions .qa-tile', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).click();
    }
    await page.waitForSelector('#popup-body form');
    await page.waitForTimeout(400);
  };
  const save = () => page.locator('#popup-body .popup-footer button[type="submit"]').first().click();
  const closed = async () => { await page.waitForFunction(() => !document.querySelector('#popup-body form'), null, { timeout: 20000 }); await page.waitForTimeout(800); };
  const box = () => page.locator('#popup-body select[name="egg_count"]');

  check(t('the horse starts with no egg count and no worming'), state() === '0 0 0', state());

  // 1. A horse with no egg count: the worming form is as before.
  await openTile('Worming');
  check(t('with no egg count, the worming form has no box and no line for it'), (await box().count()) === 0 && (await page.locator('#popup-body [data-testid="last-egg-count"]').count()) === 0);
  await page.locator('#popup-body button', { hasText: 'Cancel' }).click();

  // 2. A high egg count.
  await openTile('Egg count');
  await page.fill('#popup-body input[name="count"]', '450');
  await save();
  await closed();
  let text = await page.locator('body').innerText();
  check(t('a high count says that the horse needs worming'), text.includes(`450 EPG is 200 or more: ${horse.name} needs worming.`), (text.match(/\d+ EPG is[^\n]*/) || [''])[0]);
  await shot('1-after-high-count');

  // 3. The worming form: the last count, and the count chosen.
  await openTile('Worming');
  const line = page.locator('#popup-body [data-testid="last-egg-count"]');
  check(t('the worming form shows the last egg count'), await line.isVisible() && /Last egg count:\s*450 EPG\s*Mild/.test((await line.innerText()).replace(/\s+/g, ' ')), await line.innerText().catch(() => ''));
  check(t('the box "For an egg count" shows, with the high count chosen'), await box().isVisible() && (await box().locator('option:checked').innerText()).startsWith('450 EPG, mild'), await box().locator('option:checked').innerText().catch(() => ''));
  check(t('the box is with the first boxes, before More details'), (await box().evaluate((el) => !el.closest('details'))));
  check(t('the form is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));
  await shot('2-worming-form');
  await page.fill('#popup-body input[name="product_name"]', 'Equest');
  await save();
  await closed();
  check(t('the dose is saved, joined to the count'), state() === '1 1 1', state());
  const onDose = page.locator('[data-testid="worming-count"]:visible').first();
  const onCount = page.locator('[data-testid="count-dose"]:visible').first();
  check(t('the Timeline row of the dose says which egg count it was for'), (await onDose.count()) === 1 && /For the egg count of \d+ \w+: 450 EPG/.test(await onDose.innerText()), await onDose.innerText().catch(() => ''));
  check(t('the Timeline row of the count says the dose'), (await onCount.count()) === 1 && /Wormed \d+ \w+ \d{4}: Equest/.test(await onCount.innerText()), await onCount.innerText().catch(() => ''));
  await onDose.scrollIntoViewIfNeeded();
  await shot('3-timeline');

  // 4. The egg count form shows the last dose. A low count asks for nothing.
  await openTile('Egg count');
  const last = page.locator('#popup-body [data-testid="last-worming"]');
  check(t('the egg count form shows the last worming'), await last.isVisible() && (await last.innerText()).includes('Equest'), await last.innerText().catch(() => ''));
  await shot('4-egg-count-form');
  await page.fill('#popup-body input[name="count"]', '150');
  await save();
  await closed();
  text = await page.locator('body').innerText();
  check(t('a low count does not say that the horse needs worming'), !/150 EPG is/.test(text));

  // 5. A routine dose after a low count: nothing is chosen, and the person can choose.
  await openTile('Worming');
  check(t('after a low count, the box is on "Not for an egg count"'), (await box().locator('option:checked').innerText()) === 'Not for an egg count');
  check(t('the box lists the two counts of the horse'), (await box().locator('option').count()) === 3);
  await page.fill('#popup-body input[name="product_name"]', 'Pramox');
  await box().selectOption({ index: 1 });
  await save();
  await closed();
  check(t('a dose can be joined to a count that the person chooses'), state() === '2 2 2', state());

  // 6. Edit: take the dose out of the count.
  // The Pramox dose (joined to the low count), so that the high count keeps its dose.
  const editPramox = await page.evaluateHandle(() => {
    const links = [...document.querySelectorAll('a[href*="/health/worming/"][href$="/edit/"]')].filter((a) => a.offsetParent);
    return links.find((link) => {
      for (let el = link.parentElement; el; el = el.parentElement) {
        const words = el.innerText || '';
        if (words.includes('Pramox') || words.includes('Equest')) return words.includes('Pramox') && !words.includes('Equest');
      }
      return false;
    });
  });
  await editPramox.asElement().click();
  await page.waitForSelector('#popup-body form');
  await page.waitForTimeout(400);
  await box().selectOption('');
  await save();
  await closed();
  check(t('Edit with "Not for an egg count" takes the dose out'), state() === '2 2 1', state());

  // 7. Health: the lists and the overview.
  await page.goto(`${BASE}/health/worming/?horse=${horse.pk}`);
  await page.waitForLoadState('networkidle');
  check(t('Health, Worming says the egg count of the dose'), (await page.locator('[data-testid="worming-count"]:visible').count()) === 1);
  await page.goto(`${BASE}/health/egg-counts/?horse=${horse.pk}`);
  await page.waitForLoadState('networkidle');
  await shot('5-egg-count-list');
  check(t('Health, Egg counts says the dose of the count'), (await page.locator('[data-testid="count-dose"]:visible').count()) === 1);
  await page.goto(`${BASE}/health/`);
  await page.waitForLoadState('networkidle');
  const overview = await page.locator('body').innerText();
  // Egg counts are one line under Active conditions, and only for a count with no dose yet.
  check(t('the Health overview leaves the count to its list'), !/450 EPG/.test(overview), (overview.match(/450 EPG[^\n]*/) || [''])[0]);

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
