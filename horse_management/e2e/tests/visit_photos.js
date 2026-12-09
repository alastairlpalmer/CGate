// Photos on a vet visit, at phone size and at computer size.
//   python e2e/run.py visit_photos
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');
const overflow = (page) => page.evaluate(() => { const b = document.querySelector('#popup-body'); return b ? b.scrollWidth - b.clientWidth : -1; });
const pageOverflow = (page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const horse = kind === 'phone' ? { pk: 18 } : { pk: 19 };
  const other = kind === 'phone' ? { pk: 20 } : { pk: 21 };
  for (const h of [horse, other]) { h.name = db(`from core.models import Horse; print(Horse.objects.get(pk=${h.pk}).name)`); }
  // visits, photos that are joined to a visit, photos with the Vet visit category (of this horse)
  const state = (pk = horse.pk) => db(`from health.models import VetVisit as V, VisitPhoto as P; from core.models import HorsePhoto as H; print(V.objects.filter(horse_id=${pk}).count(), P.objects.filter(visit__horse_id=${pk}).count(), H.objects.filter(horse_id=${pk}, category='vet').count())`);
  check(t('start: the horse has no vet visit and no photo'), state() === '0 0 0', state());

  const { browser, page, errors } = await open(kind);
  const shot = (name, full) => page.screenshot({ path: `${OUT}/photos-${kind}-${name}.png`, fullPage: !!full });
  const horsePage = async (pk = horse.pk) => { await page.goto(`${BASE}/horses/${pk}/`); await page.waitForLoadState('networkidle'); };
  const openTile = async () => {
    await horsePage();
    await page.locator('.qa-tile:visible', { hasText: /^\s*Vet visit\s*$/ }).first().click();
    await page.waitForSelector('#popup-body form');
    await page.waitForTimeout(400);
  };
  const part = () => page.locator('#popup-body [data-testid="visit-photos"]');
  const gallery = () => part().locator('input[type="file"][multiple]:not([name])');
  const camera = () => part().locator('input[type="file"][capture]');
  const ready = (n) => page.waitForFunction((n) => [...document.querySelectorAll('#popup-body [data-testid="visit-photos"] span')].some((s) => s.offsetParent && s.textContent.trim() === (n === 1 ? '1 photo ready' : n + ' photos ready')), n, { timeout: 30000 });
  const saveButton = () => page.locator('#popup-body .popup-footer button[type="submit"]').first();
  const closed = () => page.waitForFunction(() => !document.querySelector('#popup-body form'), null, { timeout: 30000 });
  const settle = async () => { await page.waitForLoadState('networkidle'); await page.waitForTimeout(700); };
  const toasts = async () => (await page.locator('body').innerText());
  const strip = () => page.locator('[data-testid="visit-photo-strip"]:visible');
  const viewer = () => page.locator('#lightbox-panel');
  const closeViewer = async () => { await page.keyboard.press('Escape'); await page.waitForTimeout(400); };
  const editRow = async (reason) => {
    // The Edit link of the Timeline row that has this reason.
    const row = page.locator('div.rounded-lg.border.p-3', { has: page.locator('p.font-medium', { hasText: reason }) }).locator('a[data-popup-title="Edit vet visit"]').first();
    await row.scrollIntoViewIfNeeded();
    await row.click();
    await page.waitForSelector('#popup-body form');
    await page.waitForTimeout(500);
  };

  // ── A. A new vet visit with photos ────────────────────────────────
  await openTile();
  check(t('the vet visit form has a Photos part'), await part().isVisible() && (await part().innerText()).includes('Photos'));
  const take = part().getByRole('button', { name: 'Take photo' });
  const pick = part().getByRole('button', { name: 'From gallery' });
  check(t('it has "Take photo" and "From gallery"'), await take.isVisible() && await pick.isVisible());
  const takeBox = await take.boundingBox();
  const pickBox = await pick.boundingBox();
  check(t('the two buttons are easy to tap (44 px)'), takeBox.height >= 44 && pickBox.height >= 44, `${takeBox.height} ${pickBox.height}`);
  check(t('the form is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));
  const hint = page.locator('#popup-body [data-testid="injury-hint"]');
  check(t('the hint about the injury form does not say that only that form takes photos'), (await hint.count()) === 0 || !(await hint.innerText()).includes('takes photos'));
  check(t('the Photos part says that the photos get the date of the visit'), (await part().innerText()).includes('The photos get the date of the visit.'));
  await part().scrollIntoViewIfNeeded();
  await shot('1-form');

  // Save waits while a large photo is made smaller.
  await page.evaluate(() => {
    const button = document.querySelector('#popup-body .popup-footer button[type="submit"]');
    window.__held = [];
    new MutationObserver(() => window.__held.push(button.disabled)).observe(button, { attributes: true, attributeFilter: ['disabled'] });
  });
  await gallery().setInputFiles([`${A}/big.jpg`]);
  await ready(1);
  await page.waitForTimeout(200);
  const held = await page.evaluate(() => window.__held);
  check(t('Save is held while a photo is made smaller, and free after'), held.includes(true) && held[held.length - 1] === false && !(await saveButton().isDisabled()), JSON.stringify(held));
  await camera().setInputFiles([`${A}/small.jpg`]);
  await ready(2);
  await part().locator('button[aria-label^="Remove"]').first().click();
  await ready(1);
  await gallery().setInputFiles([`${A}/day2.jpg`]);
  await ready(2);
  check(t('photos from the camera and the gallery are ready; one can be removed'), true);
  await part().scrollIntoViewIfNeeded();
  await shot('2-photos-ready');
  check(t('with photos ready the form is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));
  await page.fill('#popup-body input[name="reason"]', 'Lame near fore');
  await saveButton().click();
  await closed();
  await settle();
  // Read the message first: it goes away after some seconds, and a
  // question to the database takes 1 to 3 seconds.
  let text = await toasts();
  check(t('the visit is saved with 2 photos'), state() === '1 2 2', state());
  check(t('the message says "2 photos saved with the vet visit."'), text.includes('2 photos saved with the vet visit.'));
  const today = db(`from core.models import HorsePhoto as H; from django.utils import timezone as tz; print(all(p.taken_on == tz.localdate() for p in H.objects.filter(horse_id=${horse.pk})))`);
  check(t('the photos have the date of the visit (today)'), today === 'True', today);

  // The Timeline row shows the photos.
  check(t('the Timeline row of the visit shows 2 photos, with no reload'), (await strip().count()) === 1 && (await strip().first().locator('a').count()) === 2);
  await strip().first().scrollIntoViewIfNeeded();
  await shot('3-timeline');
  const thumb = await strip().first().locator('a').first().boundingBox();
  check(t('each small photo is easy to tap (44 px on a phone)'), kind !== 'phone' || (thumb.width >= 44 && thumb.height >= 44), `${thumb.width}x${thumb.height}`);
  await strip().first().locator('a').first().click();
  await page.waitForTimeout(700);
  text = await page.locator('body').innerText();
  // The details panel of the viewer has one row for each fact (core.photo_details).
  let rows = await page.locator('#lightbox-panel .lb-panel').innerText();
  check(t('a tap opens the viewer: 1 of 2, with the visit and its reason'), await viewer().isVisible() && text.includes('1 / 2') && /Type\s+Vet visit/.test(rows) && /Date\s+\w{3} \d+ \w{3} \d{4}/.test(rows) && /Reason\s+Lame near fore/.test(rows), rows.replace(/\n+/g, ' | '));
  await shot('4-viewer');
  await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(400);
  check(t('the viewer goes to the next photo of the visit'), (await page.locator('body').innerText()).includes('2 / 2'));
  await closeViewer();
  check(t('the viewer closes'), !(await viewer().isVisible()));

  // The Photos card.
  await horsePage();
  const card = page.locator('.card', { has: page.locator('h2', { hasText: /^Photos$/ }) }).first();
  await card.scrollIntoViewIfNeeded();
  check(t('the Photos card of the horse has the 2 photos, marked "Vet visit"'), (await card.locator('img').count()) === 2 && (await card.locator('span', { hasText: /^Vet visit$/ }).count()) === 2);
  const title = await card.locator('a[data-lightbox-src]').first().getAttribute('data-lightbox-caption');
  check(t('in the Photos card the viewer line gives the reason of the visit'), title.startsWith('Vet visit: Lame near fore ('), title);
  await shot('5-photos-card');
  check(t('the horse page is not wider than the screen'), (await pageOverflow(page)) <= 0, await pageOverflow(page));

  // ── B. Edit: the photos show, and more can be added ───────────────
  await editRow('Lame near fore');
  const saved = page.locator('#popup-body [data-testid="visit-photos-saved"]');
  check(t('Edit shows the photos that the visit has'), await saved.isVisible() && (await saved.innerText()).includes('2 photos with this visit') && (await saved.locator('img').count()) === 2);
  await part().scrollIntoViewIfNeeded();
  await shot('6-edit');
  await saved.locator('a').first().click();
  await page.waitForTimeout(700);
  check(t('a tap on a saved photo opens the viewer above the sheet'), await viewer().isVisible() && (await page.locator('body').innerText()).includes('1 / 2'));
  const onTop = await page.evaluate(() => { const p = document.getElementById('lightbox-panel').getBoundingClientRect(); const el = document.elementFromPoint(p.left + p.width / 2, p.top + p.height / 2); return !!(el && el.closest('#lightbox-panel')); });
  check(t('the viewer is in front of the sheet'), onTop);
  await closeViewer();
  check(t('the sheet is open after the viewer closes'), await page.locator('#popup-body form').isVisible());
  await gallery().setInputFiles([`${A}/many1.jpg`]);
  await ready(1);
  await saveButton().click();
  await closed();
  await settle();
  text = await toasts();
  check(t('one more photo is added to the saved visit'), state() === '1 3 3', state());
  check(t('the message says "1 photo saved with the vet visit."'), text.includes('1 photo saved with the vet visit.'));
  check(t('the Timeline row has 3 photos now'), (await strip().first().locator('a').count()) === 3);

  // ── C. A file that is not a photo does not stop the save ──────────
  await editRow('Lame near fore');
  await gallery().setInputFiles([`${A}/notphoto.jpg`, `${A}/day5.jpg`]);
  await ready(2);
  await saveButton().click();
  await closed();
  await settle();
  text = await toasts();
  check(t('a bad file: the good photo is saved, the visit stays'), state() === '1 4 4', state());
  check(t('the message names the file that was not saved'), text.includes('The photo notphoto.jpg was not saved'), (text.match(/The photo[^\n]*/) || [''])[0]);

  // ── D. A form with a fault ────────────────────────────────────────
  await openTile();
  await page.fill('#popup-body input[name="reason"]', 'Teeth');
  await page.locator('#popup-body [data-testid="more-details"] summary').click();
  const yesterday = db(`from django.utils import timezone as tz; from datetime import timedelta as d; print((tz.localdate() - d(days=1)).isoformat())`);
  await page.fill('#popup-body input[name="follow_up_date"]', yesterday);
  await gallery().setInputFiles([`${A}/small.jpg`]);
  await ready(1);
  await saveButton().click();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('Follow-up date must be after the visit date.'); }, null, { timeout: 20000 });
  await page.waitForTimeout(400);
  text = await page.locator('#popup-body').innerText();
  check(t('a fault in the form: nothing is saved'), state() === '1 4 4', state());
  check(t('the form says to add the photos again'), text.includes('Add the photos again. They were not kept when the form came back.'));
  await part().scrollIntoViewIfNeeded();
  await shot('7-fault');
  await page.fill('#popup-body input[name="follow_up_date"]', '');
  await gallery().setInputFiles([`${A}/small.jpg`]);
  await ready(1);
  await saveButton().click();
  await closed();
  await settle();
  check(t('after the correction the visit is saved with its photo'), state() === '2 5 5', state());

  // ── E. A visit for an injury: the photos are in the injury ────────
  const injuryPk = db(`from health.models import MedicalCondition as M; from django.utils import timezone as tz; from datetime import timedelta as d; print(M.objects.create(horse_id=${horse.pk}, name='Cut on the knee', kind='injury', body_part='near_fore', diagnosed_date=tz.localdate() - d(days=5)).pk)`);
  await horsePage();
  await page.locator('#notes-conditions [data-testid="injury-open"]').first().click();
  await page.waitForSelector('#popup-body [data-injury]');
  await page.waitForTimeout(400);
  await page.locator('#popup-body [data-testid="injury-add-visit"]').click();
  await page.waitForSelector('#popup-body form select[name="condition"]');
  await page.waitForTimeout(400);
  check(t('from the injury, the vet visit form has the Photos part'), await part().isVisible());
  check(t('it says that the photos show in the injury also'), (await part().innerText()).includes('A visit that is for an injury shows its photos in the injury also.'));
  await gallery().setInputFiles([`${A}/day5.jpg`]);
  await ready(1);
  await part().scrollIntoViewIfNeeded();
  await shot('8-injury-visit-form');
  await saveButton().click();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('Vet visit recorded.'); }, null, { timeout: 30000 });
  await page.waitForTimeout(500);
  const row = page.locator('#popup-body [data-testid="injury-visit"]').first();
  check(t('the sheet shows the injury again; the visit says "1 photo, in Photos below"'), (await row.innerText()).includes('1 photo, in Photos below'), await row.innerText());
  const days = page.locator('#popup-body [data-testid="injury-days"]');
  check(t('the photo of the visit is in the photos of the injury, on Day 5, marked "Vet"'), (await days.locator('img').count()) === 1 && (await days.innerText()).includes('Day 5') && (await days.locator('[data-testid="photo-from-visit"]').count()) === 1, await days.innerText());
  await days.scrollIntoViewIfNeeded();
  await shot('9-injury-photos');
  check(t('the injury pop-out is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));
  await days.locator('a').first().click();
  await page.waitForTimeout(700);
  text = await page.locator('body').innerText();
  rows = await page.locator('#lightbox-panel .lb-panel').innerText();
  check(t('in the injury the viewer says the day and "vet visit"'), await viewer().isVisible() && /Day\s+Day 5/.test(rows) && /From\s+Vet visit/.test(rows), rows.replace(/\n+/g, ' | '));
  await closeViewer();
  // The X of the sheet: on a phone the pop-out has no Close button (docs/INJURY_CARE_PLAN.md, 2.2).
  await page.locator('button[aria-label="Close"]:visible').first().click();
  await page.waitForTimeout(900);
  const count = page.locator('#notes-conditions [data-testid="injury-photo-count"]').first();
  check(t('the row of the injury on the horse page says "1 photo"'), (await count.count()) === 1 && (await count.innerText()).trim() === '1 photo', (await count.count()) ? await count.innerText() : 'no count');
  check(t('the records: 3 visits, 6 photos'), state() === '3 6 6', state());
  check(t('the photo of the visit is not stored a second time on the injury'), db(`from health.models import ConditionPhoto as C; print(C.objects.filter(condition_id=${injuryPk}).count())`) === '0');

  // ── F. The photos go with the visit: date and horse ───────────────
  await horsePage();
  await editRow('Teeth');
  const twoBack = db(`from django.utils import timezone as tz; from datetime import timedelta as d; print((tz.localdate() - d(days=2)).isoformat())`);
  await page.fill('#popup-body input[name="date"]', twoBack);
  await saveButton().click();
  await closed();
  await settle();
  const moved = db(`from core.models import HorsePhoto as H; print(','.join(sorted({p.taken_on.isoformat() for p in H.objects.filter(visit_link__visit__reason='Teeth', horse_id=${horse.pk})})))`);
  check(t('a new date of the visit moves the date of its photo'), moved === twoBack, moved);

  await editRow('Teeth');
  await page.selectOption('#popup-body select[name="horse"]', String(other.pk));
  await saveButton().click();
  await closed();
  await settle();
  // Read the message first: it goes away after some seconds.
  const movedText = await toasts();
  check(t('the message says that the photo moved'), movedText.includes(`The 1 photo of this visit moved to ${other.name} also.`), (movedText.match(/The \d photo[^\n]*/) || [''])[0]);
  check(t('a visit that goes to another horse takes its photo: this horse has 2 visits, 5 photos'), state() === '2 5 5', state());
  check(t('the other horse has the visit and the photo'), state(other.pk) === '1 1 1', state(other.pk));
  await horsePage(other.pk);
  check(t('the page of the other horse shows the visit with its photo'), (await strip().count()) === 1 && (await strip().first().locator('a').count()) === 1);

  // ── G. The vet visit lists ────────────────────────────────────────
  await page.goto(`${BASE}/health/?type=vet_visits&horse=${horse.pk}`);
  await settle();
  check(t('Health, Vet Visits: each visit with photos shows them'), (await strip().count()) === 2, await strip().count());
  await strip().first().scrollIntoViewIfNeeded();
  await shot('10-health-list');
  check(t('the Health page is not wider than the screen'), (await pageOverflow(page)) <= 0, await pageOverflow(page));
  await strip().first().locator('a').first().click();
  await page.waitForTimeout(700);
  check(t('a tap in the list opens the viewer'), await viewer().isVisible());
  await closeViewer();
  await page.goto(`${BASE}/health/vet-visits/?horse=${horse.pk}`);
  await settle();
  check(t('the vet visit list page shows the photos'), (await strip().count()) === 2, await strip().count());
  check(t('the vet visit list page is not wider than the screen'), (await pageOverflow(page)) <= 0, await pageOverflow(page));
  await strip().first().scrollIntoViewIfNeeded();
  await shot('10b-list-page');
  await strip().first().locator('a').first().click();
  await page.waitForTimeout(700);
  check(t('a tap in the vet visit list page opens the viewer'), await viewer().isVisible());
  await closeViewer();

  // ── H. The full page form ─────────────────────────────────────────
  await page.goto(`${BASE}/health/vet-visits/add/?horse=${horse.pk}`);
  await settle();
  const full = page.locator('[data-testid="visit-photos"]');
  check(t('the full page form has the Photos part'), await full.isVisible());
  await full.locator('input[type="file"][multiple]:not([name])').setInputFiles([`${A}/small.jpg`, `${A}/day2.jpg`]);
  await page.waitForFunction(() => [...document.querySelectorAll('[data-testid="visit-photos"] span')].some((s) => s.offsetParent && s.textContent.trim() === '2 photos ready'), null, { timeout: 30000 });
  await page.fill('input[name="reason"]', 'Scan of the tendon');
  await full.scrollIntoViewIfNeeded();
  await shot('11-full-page');
  check(t('the full page form is not wider than the screen'), (await pageOverflow(page)) <= 0, await pageOverflow(page));
  await Promise.all([page.waitForURL(`**/horses/${horse.pk}/**`), page.locator('form[enctype="multipart/form-data"] button[type="submit"].btn-primary').click()]);
  await settle();
  check(t('the full page form saves the visit with 2 photos and goes back to the horse'), state() === '3 7 7', state());

  // ── I. Delete a photo, and Undo ───────────────────────────────────
  const scan = () => page.locator('div.rounded-lg.border.p-3', { has: page.locator('p.font-medium', { hasText: 'Scan of the tendon' }) }).locator('[data-testid="visit-photo-strip"] a');
  check(t('the newest visit (Scan of the tendon) shows 2 photos'), (await scan().count()) === 2);
  const photosCard = page.locator('.card', { has: page.locator('h2', { hasText: /^Photos$/ }) }).first();
  await photosCard.scrollIntoViewIfNeeded();
  await photosCard.locator('.photo-menu-btn').first().click();
  await page.waitForTimeout(300);
  await Promise.all([page.waitForLoadState('load'), photosCard.getByRole('menuitem', { name: 'Delete photo' }).first().click()]);
  await settle();
  check(t('a photo that is deleted in the Photos card leaves the visit'), (await scan().count()) === 1, await scan().count());
  const undo = page.getByRole('button', { name: 'Undo' }).first();
  if (await undo.count()) {
    await Promise.all([page.waitForLoadState('load'), undo.click()]);
    await settle();
    check(t('Undo puts the photo back in the visit'), (await scan().count()) === 2, await scan().count());
  } else {
    check(t('Undo puts the photo back in the visit'), false, 'no Undo button');
  }

  check(t('no error in the browser'), errors.length === 0, JSON.stringify(errors).slice(0, 400));
  await browser.close();

  // ── J. Other roles ────────────────────────────────────────────────
  const reader = await open(kind, 'healthview', 'QaPass12345!');
  await reader.page.goto(`${BASE}/horses/${horse.pk}/`);
  await reader.page.waitForLoadState('networkidle');
  const readerStrip = reader.page.locator('[data-testid="visit-photo-strip"]:visible');
  check(t('View on Health: the Timeline shows the photos of the visits'), (await readerStrip.count()) >= 2, await readerStrip.count());
  check(t('View on Health: no Edit on the vet visit'), (await reader.page.locator('a[data-popup-title="Edit vet visit"]:visible').count()) === 0);
  await readerStrip.first().locator('a').first().click();
  await reader.page.waitForTimeout(700);
  check(t('View on Health: a tap opens the viewer'), await reader.page.locator('#lightbox-panel').isVisible());
  const refused = await reader.page.request.get(`${BASE}/health/vet-visits/add/?horse=${horse.pk}`, { maxRedirects: 0 });
  check(t('View on Health: the vet visit form is refused'), refused.status() === 302 || refused.status() === 403, refused.status());
  check(t('View on Health: no error in the browser'), reader.errors.length === 0, JSON.stringify(reader.errors).slice(0, 300));
  await reader.browser.close();

  const groom = await open(kind, 'nohealth', 'QaPass12345!');
  await groom.page.goto(`${BASE}/horses/${horse.pk}/`);
  await groom.page.waitForLoadState('networkidle');
  const groomCard = groom.page.locator('.card', { has: groom.page.locator('h2', { hasText: /^Photos$/ }) }).first();
  const line = await groomCard.locator('a[data-lightbox-src]').first().getAttribute('data-lightbox-caption');
  check(t('no Health access: the Photos card does not give the reason of the visit'), line.startsWith('Vet visit (') && !line.includes('Scan') && !line.includes('Lame'), line);
  check(t('no Health access: no error in the browser'), groom.errors.length === 0, JSON.stringify(groom.errors).slice(0, 300));
  await groom.browser.close();
}

(async () => {
  const kinds = process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'];
  for (const kind of kinds) {
    try { await run(kind); } catch (e) { check(`[${kind}] the script ran to the end`, false, e.stack || e.message); }
  }
  process.exit(summary() ? 1 : 0);
})();
