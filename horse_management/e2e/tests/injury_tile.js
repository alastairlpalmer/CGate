// After the correction: the Injury tile and the pointer on the vet visit form.
//   python e2e/run.py injury_tile
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');
const GALLERY = '#popup-body input[type="file"][multiple]:not([name])';

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  // A horse with no note and no condition, not used by an earlier test.
  const horse = kind === 'phone' ? { pk: 12 } : { pk: 13 };
  horse.name = db(`from core.models import Horse; print(Horse.objects.get(pk=${horse.pk}).name)`);
  const plain = db(`from core.models import Horse; h = Horse.objects.get(pk=${horse.pk}); print(h.notes == '' and h.breeding == '' and h.medical_conditions.count() == 0)`);
  const { browser, page, errors } = await open(kind);
  const shot = (name, full) => page.screenshot({ path: `${OUT}/fix-${kind}-${name}.png`, fullPage: !!full });
  await page.goto(`${BASE}/horses/${horse.pk}/`);
  await page.waitForLoadState('networkidle');
  check(t('the horse has no note and no condition, and no Notes & conditions card'), plain === 'True' && (await page.locator('#notes-conditions').count()) === 0, plain);

  // 1. What the owner did: Vet visit first. The form now says where the injury form is.
  await page.locator('.qa-tile:visible', { hasText: 'Vet visit' }).first().click();
  await page.waitForSelector('#popup-body form');
  await page.waitForTimeout(400);
  await shot('1-vet-visit-hint');
  const hint = page.locator('#popup-body [data-testid="injury-hint"]');
  check(t('the vet visit form says where the injury form is'), await hint.isVisible() && (await hint.innerText()).includes('Record an injury'));
  const linkBox = await hint.locator('a').boundingBox();
  check(t('the link is easy to tap (44 px high or more on a phone)'), kind !== 'phone' || (linkBox && linkBox.height >= 44), linkBox && linkBox.height);
  check(t('the vet visit form is not wider than the sheet'), (await page.evaluate(() => { const b = document.querySelector('#popup-body'); return b.scrollWidth - b.clientWidth; })) <= 0);
  await hint.locator('a').click();
  await page.waitForSelector('#popup-body form[action*="/health/injuries/"]');
  await page.waitForTimeout(400);
  check(t('the link puts the injury form in the same sheet, with its title'), (await page.locator('body').innerText()).includes(`Injury for ${horse.name}`));
  await shot('2-injury-form-from-hint');
  await page.fill('#popup-body input[name="name"]', 'Kick on the hock');
  await page.selectOption('#popup-body select[name="body_part"]', 'off_hind');
  await page.setInputFiles(GALLERY, [`${A}/small.jpg`, `${A}/day2.jpg`]);
  await page.waitForFunction(() => [...document.querySelectorAll('#popup-body span')].some((s) => s.offsetParent && s.textContent.trim() === '2 photos ready'), null, { timeout: 30000 });
  await page.check('#popup-body input[name="vet_visit"]');
  await page.selectOption('#popup-body select[name="vet"]', { index: 1 });
  await page.fill('#popup-body textarea[name="treatment"]', 'Cold hosing twice a day.');
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 30000 });
  await page.waitForTimeout(900);
  const text = await page.locator('body').innerText();
  check(t('one save: the injury, the vet visit and 2 photos'), text.includes(`Injury recorded for ${horse.name}: Kick on the hock.`) && text.includes('Vet visit recorded.') && text.includes('2 photos saved'), (text.match(/Injury recorded[^\n]*/) || [''])[0]);
  const counts = db(`from health.models import MedicalCondition as M, VetVisit as V, ConditionPhoto as P; print(M.objects.filter(horse_id=${horse.pk}, kind='injury').count(), V.objects.filter(horse_id=${horse.pk}).count(), P.objects.filter(condition__horse_id=${horse.pk}).count())`);
  check(t('the records: 1 injury, 1 vet visit, 2 photos'), counts === '1 1 2', counts);
  const card = page.locator('#notes-conditions');
  check(t('the page beneath now has Notes & conditions with the injury, with no reload'), (await card.count()) === 1 && (await card.innerText()).includes('Kick on the hock') && (await card.innerText()).includes('2 photos'));
  await shot('3-after-save', true);

  // 2. The Injury tile.
  await page.goto(`${BASE}/horses/${horse.pk}/`);
  await page.waitForLoadState('networkidle');
  if (kind === 'phone') {
    await page.locator('.qa-strip .qa-tile', { hasText: 'More' }).click();
    await page.waitForSelector('[data-testid="record-actions"]');
    await page.waitForTimeout(400);
    await shot('4-all-sheet');
  } else {
    await page.locator('[data-testid="record-injury-tile"]:visible').scrollIntoViewIfNeeded();
    await shot('4-record-card');
  }
  const tile = page.locator('[data-testid="record-injury-tile"]:visible');
  check(t('the Record tiles have Injury'), (await tile.count()) === 1);
  const labels = await page.locator(kind === 'phone' ? '[data-testid="record-actions"] .qa-tile-label' : '.qa-tile:visible .qa-tile-label').allTextContents();
  check(t('Injury is in the group of the vet: Vet visit, Vaccination, Injury, Condition'), labels.slice(0, 4).join(',') === 'Vet visit,Vaccination,Injury,Condition', labels.join(', '));
  const box = await tile.boundingBox();
  check(t('the tile is 44 px high or more on a phone, and the size of the other tiles on a computer'), box && box.height >= (kind === 'phone' ? 44 : 40), box && box.height);
  await tile.click();
  await page.waitForSelector('#popup-body form[action*="/health/injuries/"]');
  await page.waitForTimeout(300);
  check(t('the tile opens the injury form in the sheet'), (await page.locator('body').innerText()).includes(`Injury for ${horse.name}`) && await page.locator('#popup-body [data-testid="injury-photos"]').isVisible());
  await shot('5-form-from-tile');

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  const kinds = process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'];
  for (const kind of kinds) await run(kind);
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); summary(); process.exit(2); });
