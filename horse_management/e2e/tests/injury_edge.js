// Edge cases of the injury form: a fault from the server, a double tap, many
// photos, a photo that is too large, no signal, an ended sign-in.
//   python e2e/run.py injury_edge
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');

const iso = (offset) => {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
const GALLERY = '#popup-body input[type="file"][multiple]:not([name])';

const injuries = (horse, name) => Number(db(`from health.models import MedicalCondition as M; print(M.objects.filter(horse_id=${horse}, name='${name}').count())`));
const visits = (horse) => Number(db(`from health.models import VetVisit as V; print(V.objects.filter(horse_id=${horse}).count())`));
const photos = (horse, name) => Number(db(`from health.models import ConditionPhoto as P; print(P.objects.filter(condition__horse_id=${horse}, condition__name='${name}').count())`));

async function ready(page, n) {
  await page.waitForFunction(
    (count) => [...document.querySelectorAll('#popup-body span')].some((s) => s.offsetParent && s.textContent.trim() === (count === 1 ? '1 photo ready' : count + ' photos ready')),
    n, { timeout: 60000 });
}
async function openForm(page, horse) {
  await page.goto(`${BASE}/horses/${horse}/`);
  await page.waitForLoadState('networkidle');
  await page.locator('#notes-conditions a', { hasText: 'Record an injury' }).click();
  await page.waitForSelector('#popup-body form[action*="/health/injuries/"]');
  await page.waitForTimeout(300);
}

async function run(kind) {
  const horse = kind === 'phone' ? 50 : 41;       // Wren, Nutmeg: each has a condition, so the card shows
  const { browser, context, page, errors } = await open(kind);
  const t = (name) => `[${kind}] ${name}`;
  const shot = (name) => page.screenshot({ path: `${OUT}/edge-${kind}-${name}.png` });

  // E1. A fault that only the server finds, with photos chosen.
  await openForm(page, horse);
  await page.fill('#popup-body input[name="name"]', 'Fault test');
  await page.setInputFiles(GALLERY, [`${A}/small.jpg`]);
  await ready(page, 1);
  await page.check('#popup-body input[name="vet_visit"]');
  await page.fill('#popup-body textarea[name="treatment"]', 'Kept text');
  await page.fill('#popup-body input[name="follow_up_date"]', iso(0));      // not after the date of the injury
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.querySelector('#popup-body') && document.querySelector('#popup-body').innerText.includes('must be after the date of the injury'), null, { timeout: 20000 });
  await shot('1-fault');
  let text = await page.locator('#popup-body').innerText();
  check(t('a fault from the server shows in the form'), text.includes('The follow-up date must be after the date of the injury.'));
  check(t('the form says to add the photos again'), text.includes('Add the photos again'));
  check(t('the typed text is kept'), (await page.inputValue('#popup-body input[name="name"]')) === 'Fault test' && (await page.inputValue('#popup-body textarea[name="treatment"]')) === 'Kept text');
  check(t('the vet part stays open'), await page.locator('#popup-body select[name="vet"]').isVisible());
  check(t('nothing was saved'), injuries(horse, 'Fault test') === 0);
  // Correct it and save, with the photo added again.
  await page.fill('#popup-body input[name="follow_up_date"]', iso(7));
  await page.setInputFiles(GALLERY, [`${A}/small.jpg`]);
  await ready(page, 1);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 20000 });
  check(t('after the correction the injury is saved one time, with its photo'), injuries(horse, 'Fault test') === 1 && photos(horse, 'Fault test') === 1, `${injuries(horse, 'Fault test')} ${photos(horse, 'Fault test')}`);

  // E2. A date after today.
  await openForm(page, horse);
  await page.fill('#popup-body input[name="name"]', 'Future test');
  await page.fill('#popup-body input[name="date"]', iso(3));
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForTimeout(1200);
  check(t('a date after today is not saved'), injuries(horse, 'Future test') === 0);
  const dateOk = await page.locator('#popup-body input[name="date"]').evaluate((el) => el.validity.valid).catch(() => null);
  const dateMsg = (await page.locator('#popup-body').innerText().catch(() => '')).includes('cannot have a date after today');
  check(t('the person is told why (the browser stops it, or the server says so)'), dateOk === false || dateMsg, `valid=${dateOk} msg=${dateMsg}`);
  await shot('2-future');

  // E3. Two taps on Save while the request is slow.
  await openForm(page, horse);
  await page.fill('#popup-body input[name="name"]', 'Double tap');
  await page.check('#popup-body input[name="vet_visit"]');
  const before = visits(horse);
  await page.route('**/health/injuries/**', async (route) => { await new Promise((r) => setTimeout(r, 1500)); route.continue(); });
  const save = page.locator('#popup-body button[type="submit"]');
  await save.click();
  await save.click({ timeout: 1000, force: true }).catch(() => {});
  await save.click({ timeout: 1000, force: true }).catch(() => {});
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 30000 });
  await page.waitForTimeout(2500);
  await page.unroute('**/health/injuries/**');
  check(t('three taps on Save make one injury'), injuries(horse, 'Double tap') === 1, injuries(horse, 'Double tap'));
  check(t('three taps on Save make one vet visit'), visits(horse) === before + 1, `${before} -> ${visits(horse)}`);

  // E4. Many photos, a PNG, and a PNG that is too large.
  await openForm(page, horse);
  await page.fill('#popup-body input[name="name"]', 'Many photos');
  const many = [1, 2, 3, 4, 5, 6, 7, 8].map((i) => `${A}/many${i}.jpg`).concat([`${A}/shot.png`, `${A}/huge.png`]);
  await page.setInputFiles(GALLERY, many);
  await ready(page, 10);
  await page.locator('#popup-body [data-testid="injury-photos"]').scrollIntoViewIfNeeded();
  await shot('4-many');
  check(t('ten photos show as ready, with a button to remove each one'), (await page.locator('#popup-body button[aria-label^="Remove "]').count()) === 10);
  await page.locator('#popup-body button[aria-label="Remove many8.jpg"]').click();
  await ready(page, 9);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 90000 });
  await page.waitForTimeout(800);
  text = await page.locator('body').innerText();
  await shot('4-many-saved');
  check(t('9 photos are saved (7 JPEG, 1 PNG, and the 13 MB PNG, which the server makes smaller); the removed one is not sent'), photos(horse, 'Many photos') === 9 && text.includes('9 photos saved'), `${photos(horse, 'Many photos')} | ${(text.match(/Injury recorded[^\n]*/) || [''])[0]}`);

  // E5. No signal when Save is tapped.
  await openForm(page, horse);
  await page.fill('#popup-body input[name="name"]', 'No signal');
  await page.fill('#popup-body textarea[name="notes"]', 'Typed with no signal');
  await page.setInputFiles(GALLERY, [`${A}/small.jpg`]);
  await ready(page, 1);
  await context.setOffline(true);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForTimeout(2500);
  await shot('5-offline');
  text = await page.locator('body').innerText();
  const formStill = await page.locator('#popup-body input[name="name"]').inputValue().catch(() => '');
  check(t('with no signal the form stays, with its text'), formStill === 'No signal' && (await page.inputValue('#popup-body textarea[name="notes"]')) === 'Typed with no signal', formStill);
  check(t('with no signal the person is told that it was not saved'), /not saved|no signal|offline|connection|try again/i.test(text), text.split('\n').filter((l) => /signal|offline|connection|saved|again/i.test(l)).slice(0, 4).join(' | '));
  check(t('with no signal the photo is still ready'), (await page.locator('#popup-body button[aria-label^="Remove "]').count()) === 1);
  await context.setOffline(false);
  await page.waitForTimeout(500);
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 30000 }).catch(() => {});
  check(t('with the signal back, the same form saves one injury with its photo'), injuries(horse, 'No signal') === 1 && photos(horse, 'No signal') === 1, `${injuries(horse, 'No signal')} ${photos(horse, 'No signal')}`);

  // E6. The sign-in ended while the form was open.
  await openForm(page, horse);
  await page.fill('#popup-body input[name="name"]', 'Signed out');
  await context.clearCookies({ name: 'sessionid' });
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForTimeout(3000);
  await shot('6-signed-out');
  text = await page.locator('body').innerText();
  check(t('an ended sign-in saves nothing'), injuries(horse, 'Signed out') === 0);
  check(t('an ended sign-in asks the person to sign in again'), /sign in|log in|signed out|session/i.test(text), text.split('\n').filter((l) => /sign|log in|session/i.test(l)).slice(0, 3).join(' | '));

  const real = errors.filter((e) => !/ERR_INTERNET_DISCONNECTED|Failed to load resource|net::ERR|401|403|htmx:sendError|htmx:afterRequest/.test(e));
  check(t('no other error in the browser or from the server'), real.length === 0, real.join(' | '));
  await browser.close();
}

(async () => {
  const kinds = process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'];
  for (const kind of kinds) await run(kind);
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); summary(); process.exit(2); });
