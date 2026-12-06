// Roles, the Training part, the other ways in, the path of the owner (a vet
// visit first), a browser with no script, the Photos card, Edit and Resolved.
//   python e2e/run.py injury_more
const { chromium, devices } = require('playwright');
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');
const GALLERY = '#popup-body input[type="file"][multiple]:not([name])';

async function ready(page, n) {
  await page.waitForFunction(
    (count) => [...document.querySelectorAll('#popup-body span')].some((s) => s.offsetParent && s.textContent.trim() === (count === 1 ? '1 photo ready' : count + ' photos ready')),
    n, { timeout: 60000 });
}

async function roles(kind) {
  const t = (name) => `[${kind}] roles: ${name}`;
  const injuryHorse = kind === 'phone' ? 68 : 59;
  const injuryPk = db(`from health.models import MedicalCondition as M; print(M.objects.filter(horse_id=${injuryHorse}, kind='injury').first().pk)`);

  // View on Health.
  let s = await open(kind, 'healthview', 'QaPass12345!');
  await s.page.goto(`${BASE}/horses/${injuryHorse}/`);
  await s.page.waitForLoadState('networkidle');
  check(t('View on Health: no "Record an injury"'), (await s.page.getByText('Record an injury', { exact: true }).count()) === 0);
  // Every condition is a link now (docs/INJURY_CARE_PLAN.md, 2.1): the horse has Sweet itch also.
  const link = s.page.locator(`#notes-conditions #condition-${injuryPk} [data-testid="injury-open"]`);
  check(t('View on Health: the name of the injury is a link'), (await link.count()) === 1);
  await link.click();
  await s.page.waitForSelector('#popup-body [data-injury]');
  await s.page.waitForTimeout(300);
  const pop = await s.page.locator('#popup-body').innerText();
  check(t('View on Health: the pop-out shows the photos'), (await s.page.locator('#popup-body [data-testid="injury-days"] img').count()) >= 2);
  check(t('View on Health: no Add photos and no Edit'), !pop.includes('Add photos') && !/\bEdit\b/.test(pop));
  let response = await s.page.request.get(`${BASE}/health/injuries/${injuryHorse}/add/`, { maxRedirects: 0 });
  check(t('View on Health: the injury form is refused (to the dashboard, with a message)'), response.status() === 302 && response.headers()['location'] === '/', response.status());
  response = await s.page.request.get(`${BASE}/health/injuries/${injuryPk}/photos/add/`, { maxRedirects: 0 });
  check(t('View on Health: the add-photos form is refused'), response.status() === 302 && response.headers()['location'] === '/', response.status());
  await s.browser.close();

  // No access to Health.
  s = await open(kind, 'nohealth', 'QaPass12345!');
  await s.page.goto(`${BASE}/horses/${injuryHorse}/`);
  await s.page.waitForLoadState('networkidle');
  check(t('no Health access: the injury is not a link'), (await s.page.locator('[data-testid="injury-open"]').count()) === 0);
  response = await s.page.request.get(`${BASE}/health/injuries/${injuryPk}/`, { maxRedirects: 0 });
  check(t('no Health access: the injury page is refused'), response.status() === 302 && response.headers()['location'] === '/', response.status());
  await s.browser.close();

  // Full on Health, View on Horses, View on Training (the seeded Viewer role).
  const horse = kind === 'phone' ? 32 : 23;
  s = await open(kind, 'viewer', 'ViewPass123!');
  await s.page.goto(`${BASE}/horses/${horse}/`);
  await s.page.waitForLoadState('networkidle');
  await s.page.locator('#notes-conditions a', { hasText: 'Record an injury' }).click();
  await s.page.waitForSelector('#popup-body form[action*="/health/injuries/"]');
  check(t('Full on Health, View on Training: the form has no Training part'), (await s.page.locator('#popup-body input[name="status"]').count()) === 0);
  await s.page.fill('#popup-body input[name="name"]', 'Viewer role injury');
  await s.page.setInputFiles(GALLERY, [`${A}/small.jpg`]);
  await ready(s.page, 1);
  await s.page.locator('#popup-body button[type="submit"]').click();
  await s.page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 30000 });
  check(t('Full on Health, View on Horses: the injury and its photo are saved'),
    db(`from health.models import ConditionPhoto as P; print(P.objects.filter(condition__name='Viewer role injury', condition__horse_id=${horse}).count())`) === '1');
  check(t('roles: no error'), s.errors.length === 0, s.errors.join(' | '));
  await s.browser.close();
}

async function training(kind) {
  const t = (name) => `[${kind}] training: ${name}`;
  const horse = kind === 'phone' ? { pk: 4, name: 'Ghost' } : { pk: 5, name: 'Misty' };
  const { browser, page, errors } = await open(kind);
  // Real boards for yesterday, today and tomorrow, started in the app.
  const day = (offset) => { const d = new Date(); d.setDate(d.getDate() + offset); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
  for (const offset of [-1, 1, 0]) {
    await page.goto(`${BASE}/training/board/${day(offset)}/`);
    await page.waitForLoadState('networkidle');
    const start = page.getByRole('button', { name: 'Start the board' });
    if (await start.count()) {
      await start.click();
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(600);
    }
  }
  const planned = (code) => Number(db(`from training.models import Activity as A; from django.utils import timezone as tz; from datetime import timedelta as td; t = tz.localdate(); print(A.objects.filter(horse_id=${horse.pk}, status='planned', ${code}).count())`));
  const toMark = planned('date__gte=t - td(days=1), date__lte=t');
  const toRemove = planned('date__gt=t');
  check(t('before: the horse has planned work on the boards of yesterday, today and tomorrow'), toMark === 2 && toRemove === 1, `${toMark} ${toRemove}`);
  await page.screenshot({ path: `${OUT}/more-${kind}-board.png`, fullPage: true });
  const entry = page.locator(`a.row-menu-item[href^="/health/injuries/${horse.pk}/add/"]`).first();
  check(t('the board row menu has "Record an injury"'), (await entry.count()) === 1);
  // Open the row menu, then the form.
  const menuButton = entry.locator('xpath=ancestor::*[@x-data][1]').locator('button').first();
  await menuButton.click();
  await page.waitForTimeout(300);
  check(t('"Record an injury" shows when the row menu is open'), await entry.isVisible());
  await page.screenshot({ path: `${OUT}/more-${kind}-board-menu.png` });
  await entry.click();
  await page.waitForSelector('#popup-body form[action*="/health/injuries/"]');
  await page.waitForTimeout(400);
  const part = await page.locator('#popup-body').innerText();
  check(t('the form says the status now, and Box rest is chosen for a horse in work'), part.includes('Now: In work') && await page.locator('#popup-body input[name="status"][value="box_rest"]').isChecked());
  check(t('the review date shows for Box rest'), await page.locator('#popup-body input[name="review_on"]').isVisible());
  await page.fill('#popup-body input[name="name"]', 'Tendon heat');
  await page.locator('#popup-body button', { hasText: 'Yesterday' }).first().click();
  await page.locator('#popup-body input[name="review_on"]').scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/more-${kind}-training-part.png` });
  await page.locator('#popup-body button[type="submit"]').click();
  await page.waitForFunction(() => document.body.innerText.includes('Injury recorded for'), null, { timeout: 30000 });
  await page.waitForTimeout(800);
  const text = await page.locator('body').innerText();
  const message = (text.match(/Injury recorded[^\n]*/) || [''])[0];
  check(t('the message says the new status and what changed on the boards'),
    message.includes('Training status: Box rest.') && /2 planned records marked Did not work/.test(message) && /1 planned day taken off the boards/.test(message), message);
  const state = db(`from training.models import Activity as A, HorseTraining as H; from training.services import training_status, standing_lot; from core.models import Horse; h = Horse.objects.get(pk=${horse.pk}); print(training_status(h), standing_lot(h), sorted(A.objects.filter(horse=h).values_list('status', 'reason')))`);
  check(t('the records: Box rest, 2 Did not work (Lame or sore), no planned day left'),
    state.startsWith('box_rest') && (state.match(/'not_done', 'unsound'/g) || []).length === 2 && !state.includes('planned'), state);
  console.log('     (standing lot after Box rest: ' + state.split(' ').slice(1, 3).join(' ') + ')');
  check(t('the page stays on the board after the save'), page.url().includes('/training/board'));
  await page.screenshot({ path: `${OUT}/more-${kind}-board-after.png`, fullPage: true });

  // The training profile.
  await page.goto(`${BASE}/training/horse/${horse.pk}/`);
  await page.waitForLoadState('networkidle');
  const onProfile = page.locator('a', { hasText: 'Record an injury' }).first();
  check(t('the training profile has "Record an injury"'), (await onProfile.count()) === 1 && await onProfile.isVisible(), page.url());
  check(t('training: no error'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

async function ownerPath(kind) {
  // What the owner did: a vet visit first, on a horse with no note and no condition.
  const t = (name) => `[${kind}] vet visit first: ${name}`;
  const horse = kind === 'phone' ? { pk: 1, name: 'Thunder' } : { pk: 2, name: 'Bella' };
  const { browser, page, errors } = await open(kind);
  await page.goto(`${BASE}/horses/${horse.pk}/`);
  await page.waitForLoadState('networkidle');
  await page.locator('.qa-tile:visible', { hasText: 'Vet visit' }).first().click();
  await page.waitForSelector('#popup-body form');
  await page.fill('#popup-body input[name="reason"]', 'Lame near fore');
  await page.fill('#popup-body input[name="cost"]', '60');
  await page.locator('#popup-body button[type="submit"]:not([name])').first().click();
  await page.waitForFunction(() => /vet visit/i.test(document.body.innerText) && !document.querySelector('#popup-body form'), null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(800);
  const visitsNow = () => Number(db(`from health.models import VetVisit as V; print(V.objects.filter(horse_id=${horse.pk}).count())`));
  check(t('the vet visit is saved'), visitsNow() === 1, visitsNow());
  await page.screenshot({ path: `${OUT}/more-${kind}-after-vet-visit.png`, fullPage: true });
  const findable = await page.getByText('Record an injury', { exact: true }).filter({ visible: true }).count();
  const tiles = await page.locator('.qa-tile:visible .qa-tile-label').allTextContents();
  // The report of the owner: before the correction there was no way from here to the injury form.
  check(t('after a vet visit, the Record tiles of the horse page lead to the injury form'),
    (await page.locator('[data-testid="record-injury-tile"]').count()) >= 1 && (kind === 'phone' || tiles.includes('Injury')), `${findable} | ${tiles.join(',')}`);

  // The form by its address, as a page. The vet visit is there already, so no tick.
  await page.goto(`${BASE}/health/injuries/${horse.pk}/add/`);
  await page.waitForLoadState('networkidle');
  await page.screenshot({ path: `${OUT}/more-${kind}-form-page.png`, fullPage: true });
  await page.fill('input[name="name"]', 'Lame near fore');
  await page.selectOption('select[name="body_part"]', 'near_fore');
  await page.setInputFiles('input[type="file"][multiple]:not([name])', [`${A}/small.jpg`]);
  await page.waitForFunction(() => [...document.querySelectorAll('span')].some((s) => s.offsetParent && s.textContent.trim() === '1 photo ready'), null, { timeout: 30000 });
  await Promise.all([page.waitForURL(`**/horses/${horse.pk}/**`), page.locator('form[action*="/health/injuries/"] button[type="submit"]').click()]);
  await page.waitForLoadState('networkidle');
  const text = await page.locator('body').innerText();
  check(t('the form as a page saves and goes back to the horse'), text.includes(`Injury recorded for ${horse.name}: Lame near fore.`) && text.includes('1 photo saved'));
  check(t('no second vet visit is made'), visitsNow() === 1, visitsNow());
  check(t('the horse page now has Notes & conditions with the injury and its photo'), (await page.locator('#notes-conditions').innerText()).includes('Lame near fore') && (await page.locator('#notes-conditions').innerText()).includes('1 photo'));
  await page.screenshot({ path: `${OUT}/more-${kind}-after-injury.png`, fullPage: true });
  check(t('vet visit first: no error'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

async function noScript(kind) {
  const t = (name) => `[${kind}] no script: ${name}`;
  const horse = kind === 'phone' ? { pk: 3, name: 'Star' } : { pk: 7, name: '' };
  const browser = await chromium.launch();
  const context = await browser.newContext(kind === 'phone'
    ? { ...devices['iPhone 13'], javaScriptEnabled: false }
    : { viewport: { width: 1440, height: 900 }, javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto(`${BASE}/accounts/login/`);
  await page.fill('input[name="username"]', 'admin');
  await page.fill('input[name="password"]', 'AdminPass123!');
  await Promise.all([page.waitForNavigation(), page.click('button[type="submit"]')]);
  await page.goto(`${BASE}/health/injuries/${horse.pk}/add/`);
  check(t('the plain file box shows'), await page.locator('input[name="images"]').isVisible());
  await page.fill('input[name="name"]', 'No script injury');
  await page.setInputFiles('input[name="images"]', [`${A}/small.jpg`, `${A}/day2.jpg`]);
  await page.locator('input[name="vet_visit"]').check({ force: true });
  await Promise.all([page.waitForNavigation(), page.locator('form[action*="/health/injuries/"] button[type="submit"]').click()]);
  const text = await page.locator('body').innerText();
  check(t('the injury, the vet visit and 2 photos are saved'), text.includes('No script injury') && text.includes('Vet visit recorded.') && text.includes('2 photos saved'), (text.match(/Injury recorded[^\n]*/) || [''])[0]);
  const pk = db(`from health.models import MedicalCondition as M; print(M.objects.filter(horse_id=${horse.pk}, name='No script injury').first().pk)`);
  await page.goto(`${BASE}/health/injuries/${pk}/`);
  check(t('the injury page shows the photos'), (await page.locator('[data-testid="injury-days"] img').count()) === 2);
  await page.goto(`${BASE}/health/injuries/${pk}/photos/add/`);
  await page.setInputFiles('input[name="images"]', [`${A}/day5.jpg`]);
  await page.fill('input[name="caption"]', 'Added with no script');
  // With no script the button stays on: it is turned off by the script only.
  const button = page.locator('form[action*="/photos/add/"] button[type="submit"]');
  const disabled = await button.isDisabled();
  check(t('the Save button can be used'), !disabled);
  if (!disabled) {
    await Promise.all([page.waitForNavigation(), button.click()]);
    const after = await page.locator('body').innerText();
    check(t('more photos are saved, and the page of the injury shows them'), after.includes('1 photo saved') && (await page.locator('[data-testid="injury-days"] img').count()) === 3, after.slice(0, 200));
  }
  await browser.close();
}

async function photosCard(kind) {
  const t = (name) => `[${kind}] photos card and Edit: ${name}`;
  const horse = kind === 'phone' ? { pk: 68, injury: 'Cut on the knee' } : { pk: 59, injury: 'Tendon strain' };
  const { browser, page, errors } = await open(kind);
  await page.goto(`${BASE}/horses/${horse.pk}/`);
  await page.waitForLoadState('networkidle');
  const card = page.locator('[data-lightbox-group]').filter({ has: page.locator('img') });
  const body = await page.locator('body').innerText();
  check(t('the Photos card has the photos of the injury'), (await card.count()) >= 4, await card.count());
  check(t('the photos have the label Injury'), /Injury/.test(body));
  const first = page.locator('[data-lightbox-src][data-lightbox-caption*="Injury: ' + horse.injury + '"]').first();
  check(t('the viewer of the Photos card names the injury'), (await first.count()) >= 1, await first.count());

  // Edit, from the pop-out: Resolved.
  await page.locator('#notes-conditions li', { hasText: horse.injury }).locator('[data-testid="injury-open"]').click();
  await page.waitForSelector('#popup-body [data-injury]');
  // The pop-out has an Edit for the injury, and one for each of its vet visits.
  await page.locator(`#popup-body a[aria-label="Edit ${horse.injury}"]`).click();
  await page.waitForSelector('#popup-body form select[name="status"]');
  await page.screenshot({ path: `${OUT}/more-${kind}-edit.png` });
  await page.selectOption('#popup-body select[name="status"]', 'resolved');
  const resolvedDate = page.locator('#popup-body input[name="resolved_date"]');
  if (await resolvedDate.count() && await resolvedDate.isVisible()) {
    const today = new Date(); const iso = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    await resolvedDate.fill(iso);
  }
  await page.locator('#popup-body button[type="submit"]').first().click();
  await page.waitForTimeout(2000);
  await page.screenshot({ path: `${OUT}/more-${kind}-after-edit.png` });
  const status = db(`from health.models import MedicalCondition as M; c = M.objects.get(horse_id=${horse.pk}, name='${horse.injury}'); print(c.status, c.photo_links.count())`);
  check(t('Edit from the pop-out saves Resolved, and the photos stay'), status === 'resolved 4', status);
  await page.goto(`${BASE}/horses/${horse.pk}/`);
  await page.waitForLoadState('networkidle');
  // A resolved condition is under "1 resolved", which opens with a tap.
  await page.locator('#notes-conditions').getByText(/\d+ resolved/).first().click();
  await page.waitForTimeout(300);
  const link = page.locator('[data-testid="injury-open"]', { hasText: horse.injury }).first();
  check(t('a resolved injury can still be opened from the horse page (under "1 resolved")'), (await link.count()) === 1 && await link.isVisible(), await link.count());
  if (await link.count()) {
    await link.click();
    await page.waitForSelector('#popup-body [data-injury]');
    const pop = await page.locator('#popup-body').innerText();
    check(t('the pop-out says Resolved, with no day count'), pop.includes('Resolved') && !/day \d+ today/.test(pop));
    check(t('a resolved injury still takes photos'), pop.includes('Add photos'));
  }
  check(t('photos card: no error'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  const kinds = process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'];
  const only = process.argv[3];
  for (const kind of kinds) {
    for (const [name, fn] of [['roles', roles], ['training', training], ['owner', ownerPath], ['noscript', noScript], ['card', photosCard]]) {
      if (only && only !== name) continue;
      try { await fn(kind); } catch (e) { check(`[${kind}] ${name}: the test ran to its end`, false, e.message.split('\n')[0]); }
    }
  }
  process.exit(summary() ? 1 : 0);
})();
