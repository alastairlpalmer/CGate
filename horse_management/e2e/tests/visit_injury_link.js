// The link from a vet visit to an injury, at phone size and at computer size.
//   python e2e/run.py visit_injury_link
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');
const GALLERY = '#popup-body input[type="file"][multiple]:not([name])';

const overflow = (page) => page.evaluate(() => { const b = document.querySelector('#popup-body'); return b ? b.scrollWidth - b.clientWidth : -1; });

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const horse = kind === 'phone' ? { pk: 8 } : { pk: 9 };
  horse.name = db(`from core.models import Horse; print(Horse.objects.get(pk=${horse.pk}).name)`);
  const state = () => db(`from health.models import VetVisit as V, MedicalCondition as M; print(V.objects.filter(horse_id=${horse.pk}).count(), V.objects.filter(horse_id=${horse.pk}, condition__isnull=False).count(), M.objects.filter(horse_id=${horse.pk}).count())`);
  const { browser, page, errors } = await open(kind);
  const shot = (name, full) => page.screenshot({ path: `${OUT}/link-${kind}-${name}.png`, fullPage: !!full });
  const openTile = async (label) => {
    await page.goto(`${BASE}/horses/${horse.pk}/`);
    await page.waitForLoadState('networkidle');
    if (kind === 'phone' && label !== 'Vet visit') {
      await page.locator('.qa-strip .qa-tile', { hasText: 'More' }).click();
      await page.waitForSelector('[data-testid="record-actions"]');
      await page.locator('[data-testid="record-actions"] .qa-tile', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).click();
    } else {
      await page.locator('.qa-tile:visible', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).first().click();
    }
    await page.waitForSelector('#popup-body form');
    await page.waitForTimeout(400);
  };
  const saveVisit = async () => {
    await page.locator('#popup-body .popup-footer button[type="submit"]').first().click();
  };

  // 1. What the owner did: the vet visit first.
  await openTile('Vet visit');
  // The box is always there: a horse with no condition can get a new one (docs/INJURY_CARE_PLAN.md, 2.3).
  const choices = await page.locator('#popup-body select[name="condition"] option').allTextContents();
  check(t('a horse with no condition: the box has only "none" and "New injury or condition…"'),
    choices.map((c) => c.trim()).join('|') === 'Not for an injury or condition|New injury or condition…', choices.join('|'));
  await page.fill('#popup-body input[name="reason"]', 'Lame near fore');
  await page.fill('#popup-body input[name="cost"]', '60');
  await saveVisit();
  await page.waitForFunction(() => !document.querySelector('#popup-body form'), null, { timeout: 20000 });
  await page.waitForTimeout(600);
  check(t('the vet visit is saved, joined to nothing'), state() === '1 0 0', state());

  // 2. Then the injury: the form offers the visit.
  await openTile('Injury');
  const offered = page.locator('#popup-body [data-testid="injury-existing-visits"]');
  await offered.scrollIntoViewIfNeeded();
  await page.waitForTimeout(200);
  await shot('1-injury-form-offers-visit');
  check(t('the injury form lists the vet visit that is recorded'), await offered.isVisible() && (await offered.innerText()).includes('Lame near fore'));
  check(t('the visit is not ticked for the person'), !(await offered.locator('input[type="checkbox"]').first().isChecked()));
  check(t('the tick for a new visit says that it is for a visit that is not recorded'), (await page.locator('#popup-body').innerText()).includes('A vet saw the horse, and that visit is not recorded'));
  const tickBox = await offered.locator('label').first().boundingBox();
  check(t('the row of the visit is easy to tap (44 px on a phone)'), kind !== 'phone' || (tickBox && tickBox.height >= 44), tickBox && tickBox.height);
  check(t('the injury form is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));
  await page.fill('#popup-body input[name="name"]', 'Cut on the knee');
  await page.selectOption('#popup-body select[name="body_part"]', 'near_fore');
  await page.setInputFiles(GALLERY, [`${A}/small.jpg`]);
  await page.waitForFunction(() => [...document.querySelectorAll('#popup-body span')].some((s) => s.offsetParent && s.textContent.trim() === '1 photo ready'), null, { timeout: 30000 });
  await offered.locator('input[type="checkbox"]').first().check();
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 30000 });
  await page.waitForTimeout(900);
  let text = await page.locator('body').innerText();
  check(t('the message says that the visit is joined'), text.includes('1 vet visit joined.') && !text.includes('Vet visit recorded.'), (text.match(/Injury recorded[^\n]*/) || [''])[0]);
  check(t('one visit, joined to the injury; no second visit'), state() === '1 1 1', state());

  // 3. The Timeline names the injury on the visit, and the link opens the injury.
  const onVisit = page.locator('[data-testid="visit-condition"] a').first();
  check(t('the Timeline row of the visit says "For Cut on the knee"'), (await onVisit.count()) === 1 && (await onVisit.innerText()) === 'Cut on the knee');
  await onVisit.scrollIntoViewIfNeeded();
  await shot('2-timeline');
  await onVisit.click();
  await page.waitForSelector('#popup-body [data-injury]');
  await page.waitForTimeout(400);
  await shot('3-popout-visits');
  let visits = page.locator('#popup-body [data-testid="injury-visit"]');
  check(t('the injury shows its vet visit, with the reason'), (await visits.count()) === 1 && (await visits.first().innerText()).includes('Lame near fore'));
  check(t('the injury shows its photo also'), (await page.locator('#popup-body [data-testid="injury-days"] img').count()) === 1);
  check(t('the pop-out is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));

  // 4. Add a vet visit from the injury: a recheck.
  const add = page.locator('#popup-body [data-testid="injury-add-visit"]');
  const addBox = await add.boundingBox();
  check(t('"Add a vet visit" is easy to tap (44 px on a phone)'), kind !== 'phone' || (addBox && addBox.height >= 44), addBox && addBox.height);
  await add.click();
  await page.waitForSelector('#popup-body form select[name="condition"]');
  await page.waitForTimeout(400);
  await shot('4-add-visit-form');
  const chosen = await page.locator('#popup-body select[name="condition"] option:checked').innerText();
  check(t('the vet visit form opens with the injury chosen'), chosen.startsWith('Cut on the knee (injury'), chosen);
  check(t('the reason is the name of the injury'), (await page.inputValue('#popup-body input[name="reason"]')) === 'Cut on the knee (near fore)');
  check(t('the box for the injury shows before More details'), await page.locator('#popup-body select[name="condition"]').isVisible());
  check(t('the vet visit form is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));
  await page.fill('#popup-body input[name="reason"]', 'Recheck: stitches out');
  await saveVisit();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('Vet visit recorded.'); }, null, { timeout: 20000 });
  await page.waitForTimeout(500);
  await shot('5-popout-two-visits');
  visits = page.locator('#popup-body [data-testid="injury-visit"]');
  check(t('after the save the sheet shows the injury again, with 2 visits'), (await visits.count()) === 2 && (await page.locator('#popup-body').innerText()).includes('Recheck: stitches out'));
  check(t('the records: 2 visits, the 2 joined'), state() === '2 2 1', state());
  // The X of the sheet: on a phone the pop-out has no Close button (docs/INJURY_CARE_PLAN.md, 2.2).
  await page.locator('button[aria-label="Close"]:visible').first().click();
  await page.waitForTimeout(900);
  check(t('the page beneath has the 2 visits with the injury, with no reload'), (await page.locator('[data-testid="visit-condition"]').count()) === 2);

  // 5. A visit that is recorded for nothing, then Join in the injury.
  await openTile('Vet visit');
  const box = page.locator('#popup-body select[name="condition"]');
  check(t('now the horse has an injury: the vet visit form has the box, on "Not for an injury or condition"'),
    await box.isVisible() && (await box.locator('option:checked').innerText()) === 'Not for an injury or condition');
  await shot('6-vet-visit-form-with-box');
  await page.fill('#popup-body input[name="reason"]', 'Swelling again');
  await saveVisit();
  await page.waitForFunction(() => !document.querySelector('#popup-body form'), null, { timeout: 20000 });
  await page.waitForTimeout(600);
  check(t('a visit for nothing is saved with no injury'), state() === '3 2 1', state());
  await page.locator('#notes-conditions [data-testid="injury-open"]').first().click();
  await page.waitForSelector('#popup-body [data-injury]');
  await page.waitForTimeout(400);
  const loose = page.locator('#popup-body [data-testid="injury-loose-visits"]');
  await loose.scrollIntoViewIfNeeded();
  await shot('7-popout-join');
  check(t('the injury offers the visit that is not joined'), await loose.isVisible() && (await loose.innerText()).includes('Swelling again'));
  const join = loose.getByRole('button', { name: /Join/ }).first();
  const joinBox = await join.boundingBox();
  check(t('Join is easy to tap (44 px on a phone)'), kind !== 'phone' || (joinBox && joinBox.height >= 44), joinBox && joinBox.height);
  await join.click();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('Vet visit joined.'); }, null, { timeout: 20000 });
  await page.waitForTimeout(400);
  check(t('Join joins it: 3 visits in the injury, and nothing left to join'), (await page.locator('#popup-body [data-testid="injury-visit"]').count()) === 3 && (await page.locator('#popup-body [data-testid="injury-loose-visits"]').count()) === 0);
  check(t('the records: 3 visits, the 3 joined'), state() === '3 3 1', state());

  // 6. Edit from the injury: take a visit out again.
  await page.locator('#popup-body [data-testid="injury-visit"]').last().locator('a', { hasText: 'Edit' }).click();
  await page.waitForSelector('#popup-body form select[name="condition"]');
  await page.waitForTimeout(400);
  await shot('8-edit-visit');
  await page.selectOption('#popup-body select[name="condition"]', '');
  await saveVisit();
  await page.waitForFunction(() => !document.querySelector('#popup-body form'), null, { timeout: 20000 });
  await page.waitForTimeout(700);
  check(t('Edit with "Not for an injury or condition" takes the visit out'), state() === '3 2 1', state());

  // 7. Health, Vet visits.
  await page.goto(`${BASE}/health/vet-visits/?horse=${horse.pk}`);
  await page.waitForLoadState('networkidle');
  await shot('9-vet-visits-list');
  check(t('Health, Vet visits says the injury on the 2 joined visits'), (await page.locator('[data-testid="visit-condition"]:visible').count()) === 2, await page.locator('[data-testid="visit-condition"]:visible').count());

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  const kinds = process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'];
  for (const kind of kinds) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
