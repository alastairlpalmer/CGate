// The main injury flow, at phone size and at computer size.
//   python e2e/run.py injury_flow
const { A, BASE, OUT, open, check, summary } = require('../lib.js');

const iso = (offset) => {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
const GALLERY = '#popup-body input[type="file"][multiple]:not([name])';

async function addPhotos(page, files, expectReady) {
  await page.setInputFiles(GALLERY, files.map((f) => `${A}/${f}`));
  await page.waitForFunction(
    (n) => [...document.querySelectorAll('#popup-body span')].some((s) => s.offsetParent && s.textContent.trim() === (n === 1 ? '1 photo ready' : n + ' photos ready')),
    expectReady, { timeout: 30000 });
}

async function popupOverflow(page) {
  return page.evaluate(() => {
    const body = document.querySelector('#popup-body');
    return body ? body.scrollWidth - body.clientWidth : -1;
  });
}

async function run(kind) {
  const horse = kind === 'phone' ? { pk: 68, name: 'Otis' } : { pk: 59, name: 'Fable' };
  const injury = kind === 'phone' ? 'Cut on the knee' : 'Tendon strain';
  const { browser, page, errors } = await open(kind);
  const shot = (name) => page.screenshot({ path: `${OUT}/flow-${kind}-${name}.png` });
  const t = (name) => `[${kind}] ${name}`;

  await page.goto(`${BASE}/horses/${horse.pk}/`);
  await page.waitForLoadState('networkidle');

  // 1. The entry on the horse page.
  const entry = page.locator('#notes-conditions a', { hasText: 'Record an injury' });
  check(t('Notes & conditions has "Record an injury"'), (await entry.count()) === 1 && await entry.isVisible());
  await entry.click();
  await page.waitForSelector('#popup-body form[action*="/health/injuries/"]');
  await page.waitForTimeout(500);
  await shot('1-form');

  // 2. The form.
  check(t('the sheet has the title "Injury for <horse>"'), (await page.locator('body').innerText()).includes(`Injury for ${horse.name}`));
  check(t('the form has a Photos part'), await page.locator('[data-testid="injury-photos"]').isVisible());
  check(t('Take photo and From gallery show'), await page.getByRole('button', { name: 'Take photo' }).isVisible() && await page.getByRole('button', { name: 'From gallery' }).isVisible());
  check(t('Take photo opens the camera on a phone (capture attribute)'), (await page.locator('#popup-body input[type="file"][capture="environment"]').count()) === 1);
  check(t('the form is not wider than the sheet'), (await popupOverflow(page)) <= 0, await popupOverflow(page));
  for (const label of ['Take photo', 'From gallery']) {
    const box = await page.getByRole('button', { name: label }).boundingBox();
    check(t(`${label} is 44 px high or more`), box && box.height >= 44, box && box.height);
  }

  await page.fill('#popup-body input[name="name"]', injury);
  await page.selectOption('#popup-body select[name="body_part"]', 'near_fore');
  await page.fill('#popup-body input[name="date"]', iso(-5));
  await page.fill('#popup-body textarea[name="notes"]', 'Caught on the gate. Sound in walk.');
  await addPhotos(page, ['big.jpg', 'small.jpg'], 2);
  const total = await page.locator('#popup-body span.text-xs.text-sage').filter({ hasText: /KB|MB/ }).first().innerText();
  check(t('a 7 MB photo is made smaller on the device before it is sent'), /KB/.test(total) || parseFloat(total) < 2, total);

  // The vet part.
  check(t('the vet boxes are hidden before the tick'), !(await page.locator('#popup-body select[name="vet"]').isVisible()));
  await page.check('#popup-body input[name="vet_visit"]');
  await page.waitForSelector('#popup-body select[name="vet"]', { state: 'visible' });
  await page.selectOption('#popup-body select[name="vet"]', { index: 1 });
  await page.fill('#popup-body textarea[name="treatment"]', 'Cleaned and dressed. Bute for 3 days.');
  await page.fill('#popup-body input[name="follow_up_date"]', iso(7));
  await page.locator('#popup-body button[type="submit"]').scrollIntoViewIfNeeded();
  await shot('2-form-filled');
  check(t('the filled form is not wider than the sheet'), (await popupOverflow(page)) <= 0, await popupOverflow(page));

  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 30000 });
  await page.waitForTimeout(800);
  await shot('3-saved');
  const text = await page.locator('body').innerText();
  check(t('the message names the injury, the vet visit and the photos'),
    text.includes(`Injury recorded for ${horse.name}: ${injury}.`) && text.includes('Vet visit recorded.') && text.includes('2 photos saved'),
    (text.match(/Injury recorded[^\n]*/) || [''])[0]);
  check(t('the sheet closed after the save'), !(await page.locator('#popup-body form').isVisible().catch(() => false)));

  // 3. The page beneath.
  const row = page.locator('#notes-conditions li', { hasText: injury });
  check(t('the injury is in Notes & conditions with its photo count'), (await row.count()) === 1 && (await row.innerText()).includes('2 photos'), await row.innerText().catch(() => ''));
  check(t('the row says Injury and the part of the body'), /Injury\s*·\s*Near fore/.test(await row.innerText()));

  // 4. The pop-out.
  await row.locator('[data-testid="injury-open"]').click();
  await page.waitForSelector(`#popup-body [data-injury]`);
  await page.waitForTimeout(500);
  await shot('4-popout');
  let pop = await page.locator('#popup-body').innerText();
  check(t('the pop-out shows the kind, the part and the horse'), pop.includes('Injury') && pop.includes('Near fore') && pop.includes(horse.name));
  check(t('the pop-out counts the days'), pop.includes('day 5 today'), (pop.match(/Since[^\n]*/) || [''])[0]);
  check(t('the pop-out shows the notes'), pop.includes('Caught on the gate'));
  // Photos that go with the injury form have the date of today (the day they arrive), not the date of the injury.
  check(t('the pop-out shows the 2 photos in one day group (Day 5: the day they were added)'), pop.includes('Day 5') && !pop.includes('Day 0') && (await page.locator('#popup-body [data-testid="injury-days"] img').count()) === 2);
  check(t('no "First and latest" with photos from one day'), (await page.locator('#popup-body [data-testid="injury-pair"]').count()) === 0);
  const loaded = await page.locator('#popup-body [data-testid="injury-days"] img').evaluateAll((imgs) => Promise.all(imgs.map((img) => img.decode().then(() => img.naturalWidth > 0).catch(() => false))));
  check(t('each photo loads'), loaded.every(Boolean), loaded);
  check(t('the pop-out is not wider than the sheet'), (await popupOverflow(page)) <= 0, await popupOverflow(page));

  // 5. The photo viewer over the pop-out.
  await page.locator('#popup-body [data-testid="injury-days"] a').first().click();
  await page.waitForSelector('#lightbox-panel', { state: 'visible' });
  await page.waitForTimeout(400);
  await shot('5-viewer');
  const viewer = await page.locator('#lightbox-panel').innerText();
  check(t('the viewer names the injury and the day'), viewer.includes(injury) && viewer.includes('Day 5'), viewer.slice(0, 120));
  await page.keyboard.press('Escape');
  await page.waitForSelector('#lightbox-panel', { state: 'hidden' });
  check(t('Escape closes the viewer and the pop-out stays'), await page.locator('#popup-body [data-injury]').isVisible());

  // 6. Add photos for a later day.
  await page.locator('#popup-body a', { hasText: 'Add photos' }).click();
  await page.waitForSelector('#popup-body form[action*="/photos/add/"]');
  await page.waitForTimeout(400);
  check(t('Add photos shows the last photo'), await page.locator('#popup-body [data-testid="last-photo"]').isVisible());
  const dateBox = page.locator('#popup-body input[name="date"]');
  check(t('the date of the photos is today, from the date of the injury to today'),
    (await dateBox.inputValue()) === iso(0) && (await dateBox.getAttribute('min')) === iso(-5) && (await dateBox.getAttribute('max')) === iso(0),
    `${await dateBox.inputValue()} ${await dateBox.getAttribute('min')} ${await dateBox.getAttribute('max')}`);
  check(t('Save is off with no photo'), await page.locator('#popup-body button[type="submit"]').isDisabled());
  await dateBox.fill(iso(-3));
  await page.fill('#popup-body input[name="caption"]', 'Swelling is down');
  await addPhotos(page, ['day2.jpg'], 1);
  await shot('6-add-photos');
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('1 photo saved.'); }, null, { timeout: 30000 });
  await page.waitForTimeout(600);
  await shot('7-popout-two-days');
  pop = await page.locator('#popup-body').innerText();
  check(t('the pop-out shows again with Day 5 and Day 2, newest first'), pop.includes('Day 5') && pop.includes('Day 2') && pop.indexOf('Day 5') < pop.lastIndexOf('Day 2'));
  check(t('the note of the photos shows'), pop.includes('Swelling is down'));
  check(t('"First and latest" shows with photos from two days'), await page.locator('#popup-body [data-testid="injury-pair"]').isVisible());
  check(t('the sheet title is the injury again'), (await page.locator('body').innerText()).includes(injury));

  // 7. A wrong file with a good one.
  await page.locator('#popup-body a', { hasText: 'Add photos' }).click();
  await page.waitForSelector('#popup-body form[action*="/photos/add/"]');
  await addPhotos(page, ['notphoto.jpg', 'day5.jpg'], 2);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('Not saved:'); }, null, { timeout: 30000 });
  pop = await page.locator('#popup-body').innerText();
  check(t('a file that is not a photo is reported, and the good photo is saved'), pop.includes('1 photo saved.') && pop.includes('notphoto.jpg') && pop.includes('Day 5'), (pop.match(/Not saved:[^\n]*\n[^\n]*/) || [''])[0]);

  // 8. Only a wrong file.
  await page.locator('#popup-body a', { hasText: 'Add photos' }).click();
  await page.waitForSelector('#popup-body form[action*="/photos/add/"]');
  await addPhotos(page, ['notphoto.jpg'], 1);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('Nothing was saved:'); }, null, { timeout: 30000 });
  check(t('only a wrong file: the form says that nothing was saved'), true);
  await shot('8-nothing-saved');
  await page.locator('#popup-body a', { hasText: 'Back' }).click();
  await page.waitForSelector('#popup-body [data-injury]');

  // 9. Close, and the page beneath has the new count.
  // The X of the sheet: on a phone the pop-out has no Close button (docs/INJURY_CARE_PLAN.md, 2.2).
  await page.locator('button[aria-label="Close"]:visible').first().click();
  await page.waitForTimeout(900);
  const rowAfter = await page.locator('#notes-conditions li', { hasText: injury }).innerText();
  check(t('the page beneath has the new photo count with no reload'), rowAfter.includes('4 photos'), rowAfter);

  // 10. The Timeline and the Photos card.
  const body = await page.locator('body').innerText();
  check(t('the Timeline has the vet visit of the injury'), body.includes(`${injury} (near fore)`), '');
  const injuryPhotos = await page.locator('img[alt*="Injury" i], [data-lightbox-src]').count();
  check(t('the horse page lists photos'), injuryPhotos >= 4, injuryPhotos);

  // 11. Health, Vet visits.
  await page.goto(`${BASE}/health/vet-visits/`);
  await page.waitForLoadState('networkidle');
  const visits = await page.locator('body').innerText();
  check(t('Health, Vet visits has the visit with the vet and the reason'), visits.includes(`${injury} (near fore)`) && visits.includes(horse.name));
  await page.screenshot({ path: `${OUT}/flow-${kind}-9-vet-visits.png` });

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  const kinds = process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'];
  for (const kind of kinds) await run(kind);
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); summary(); process.exit(2); });
