// The photo viewer (templates/includes/_photo_lightbox.html): a dark stage
// that the photo fills, and a details panel. On a computer the panel is at
// the right side; on a phone it is a sheet at the bottom.
const { A, BASE, OUT, db, open, check, summary } = require('../lib.js');

// A horse that no other test of the lane changes, with three photos: one
// wide, two of the same size as each other.
const HORSE = Number(db('from core.models import Horse; print(Horse.objects.order_by("-pk").first().pk)'));
db(`
from django.core.files import File
from core.models import HorsePhoto
HorsePhoto.all_objects.filter(horse_id=${HORSE}).delete()
for name, category, note in (('day2.jpg', 'arrival', 'Near <i>fore</i>'), ('small.jpg', 'markings', ''), ('many1.jpg', 'other', '')):
    photo = HorsePhoto(horse_id=${HORSE}, category=category, caption=note)
    with open('${A}/' + name, 'rb') as source:
        photo.image.save(name, File(source), save=False)
    photo.save()
print('ok')
`);

const store = (page, expr) => page.evaluate(`(() => { const s = Alpine.store('lightbox'); return ${expr}; })()`);

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const { browser, context, page, errors } = await open(kind);
  const act = (locator) => (kind === 'phone' ? locator.tap() : locator.click());
  await page.goto(`${BASE}/horses/${HORSE}/`);
  await page.waitForLoadState('networkidle');
  const triggers = page.locator('[data-lightbox-group="horse-photos"]:visible');
  check(t('the horse page has the three photos'), (await triggers.count()) === 3, await triggers.count());

  // 1. Open: the parts and where they are.
  await triggers.first().scrollIntoViewIfNeeded();
  await act(triggers.first());
  await page.waitForSelector('#lightbox-panel', { state: 'visible' });
  await page.waitForFunction(() => !Alpine.store('lightbox').loading && Alpine.store('lightbox').transform !== '');
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${OUT}/viewer-${kind}-1.png` });
  const view = page.viewportSize();
  const stage = await page.locator('.lb-stage').boundingBox();
  const panel = await page.locator('.lb-panel').boundingBox();
  if (kind === 'phone') {
    check(t('the stage is as wide as the screen, with the panel below it'), stage.width >= view.width - 1 && panel.y >= stage.y + stage.height - 1 && panel.width >= view.width - 1, JSON.stringify([stage, panel]));
    check(t('Close is on the stage, at the top left'), await page.locator('.lb-stage-close').isVisible() && !(await page.locator('.lb-panel-close').isVisible()));
    check(t('there are no arrow buttons: a swipe does that'), !(await page.locator('.lb-nav-next').isVisible()));
  } else {
    check(t('the panel is at the right of the stage'), panel.x >= stage.x + stage.width && view.width - (panel.x + panel.width) <= 16, JSON.stringify([stage, panel]));
    check(t('the stage and the panel are as tall as the screen'), stage.height >= view.height - 32 && panel.height >= view.height - 32, JSON.stringify([stage, panel]));
    check(t('Close is in the panel only, at the top left'), await page.locator('.lb-panel-close').isVisible() && !(await page.locator('.lb-stage-close').isVisible()));
    check(t('the arrow buttons show'), await page.locator('.lb-nav-prev').isVisible() && await page.locator('.lb-nav-next').isVisible());
  }
  const text = await page.locator('.lb-panel').innerText();
  check(t('the panel names the horse and says "Photo 1 of 3"'), text.includes('Photo 1 of 3'), text.slice(0, 120));
  check(t('the panel shows the type and the date as rows'), /Type\s+Other/.test(text) && /Date\s+\d{1,2} \w{3} \d{4}/.test(text), text.slice(0, 160));
  check(t('the stage shows "1 / 3"'), (await page.locator('.lb-count').innerText()).trim() === '1 / 3');
  check(t('there is one small photo for each photo, and the first is lit'), (await page.locator('.lb-thumb').count()) === 3 && (await page.locator('.lb-thumb.is-active').count()) === 1);

  // 2. The photo fills the stage, and the controls do not move.
  const pic = await page.locator('.lb-pic').boundingBox();
  const img1 = await page.locator('.lb-img').boundingBox();
  const padX = await page.locator('.lb-pic').evaluate((el) => { const c = getComputedStyle(el); return parseFloat(c.paddingLeft) + parseFloat(c.paddingRight); });
  check(t('the photo is as large as the stage lets it be'), Math.abs(img1.width - (pic.width - padX)) <= 2 || Math.abs(img1.height - pic.height) <= 2, JSON.stringify([pic, img1]));
  const closeSel = kind === 'phone' ? '.lb-stage-close' : '.lb-panel-close';
  const before = [await page.locator(closeSel).boundingBox(), await page.locator('.lb-tools').boundingBox()];
  await act(page.locator('.lb-thumb').nth(2));
  await page.waitForFunction(() => !Alpine.store('lightbox').loading);
  await page.waitForTimeout(300);
  const after = [await page.locator(closeSel).boundingBox(), await page.locator('.lb-tools').boundingBox()];
  check(t('a small photo opens that photo'), (await store(page, 's.index')) === 2 && (await page.locator('.lb-count').innerText()).trim() === '3 / 3');
  check(t('Close and the tools stay where they were'), JSON.stringify(before) === JSON.stringify(after), JSON.stringify([before, after]));
  const note = await page.locator('.lb-panel').innerText();
  check(t('a note shows as text, not as HTML'), note.includes('Near <i>fore</i>') && (await page.locator('.lb-panel i').count()) === 0, note.slice(0, 200));

  // 3. Zoom.
  const img = await page.locator('.lb-img').boundingBox();
  const at = { x: img.x + img.width * 0.7, y: img.y + img.height * 0.4 };
  if (kind === 'phone') {
    const cdp = await context.newCDPSession(page);
    const touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
    await touch('touchStart', at.x, at.y); await touch('touchEnd');
    await page.waitForTimeout(500);
    check(t('one tap does not zoom and does not close'), (await store(page, 's.scale')) === 1 && (await store(page, 's.open')) === true);
    await touch('touchStart', at.x, at.y); await touch('touchEnd'); await page.waitForTimeout(90);
    await touch('touchStart', at.x, at.y); await touch('touchEnd'); await page.waitForTimeout(400);
    check(t('a double tap makes the photo larger'), (await store(page, 's.scale')) === 2.5, await store(page, 's.scale'));
    await touch('touchStart', pic.x + 300, pic.y + 200); await touch('touchMove', pic.x + 180, pic.y + 204); await touch('touchMove', pic.x + 60, pic.y + 204); await touch('touchEnd');
    await page.waitForTimeout(400);
    check(t('a drag on a large photo moves it and does not change the photo'), (await store(page, 's.index')) === 2 && (await store(page, 's.tx')) < 0, await store(page, '[s.index, s.tx]'));
    await act(page.locator('[aria-label="Make the photo smaller"]'));
    await act(page.locator('[aria-label="Make the photo smaller"]'));
    await page.waitForTimeout(300);
    check(t('the - button puts the photo back'), (await store(page, 's.scale')) === 1 && (await store(page, 's.tx')) === 0);
    await touch('touchStart', pic.x + 300, pic.y + 200); await touch('touchMove', pic.x + 180, pic.y + 204); await touch('touchMove', pic.x + 60, pic.y + 204); await touch('touchEnd');
    await page.waitForTimeout(500);
    check(t('a swipe at the normal size goes to the next photo'), (await store(page, 's.index')) === 0, await store(page, 's.index'));
  } else {
    await page.mouse.click(at.x, at.y);
    await page.waitForTimeout(400);
    check(t('a click makes the photo larger and does not close the viewer'), (await store(page, 's.scale')) === 2.5 && (await store(page, 's.open')) === true, await store(page, 's.scale'));
    const big = await page.locator('.lb-img').boundingBox();
    check(t('the photo is larger than the stage, and the stage hides the rest'), big.width > pic.width && (await page.locator('.lb-panel').boundingBox()).x === panel.x, JSON.stringify(big));
    await page.screenshot({ path: `${OUT}/viewer-${kind}-zoom.png` });
    const tx = await store(page, 's.tx');
    await page.mouse.move(pic.x + 500, pic.y + 400); await page.mouse.down(); await page.mouse.move(pic.x + 620, pic.y + 430, { steps: 5 }); await page.mouse.up();
    await page.waitForTimeout(200);
    check(t('a drag moves the large photo'), (await store(page, 's.tx')) > tx && (await store(page, 's.scale')) === 2.5, await store(page, '[s.tx, s.scale]'));
    await page.mouse.move(pic.x + 300, pic.y + 300); await page.mouse.down(); await page.mouse.move(pic.x + 9000, pic.y + 9000, { steps: 3 }); await page.mouse.up();
    const far = await page.locator('.lb-img').boundingBox();
    check(t('the photo cannot go off the stage'), far.x <= pic.x + 1 && far.y <= pic.y + 1, JSON.stringify(far));
    await page.keyboard.press('0');
    await page.waitForTimeout(300);
    check(t('the 0 key puts the photo back'), (await store(page, 's.scale')) === 1);
    await page.mouse.move(at.x, at.y); await page.mouse.wheel(0, -600);
    await page.waitForTimeout(300);
    check(t('the wheel makes the photo larger'), (await store(page, 's.scale')) > 1.5, await store(page, 's.scale'));
    await page.keyboard.press('ArrowRight');
    await page.waitForFunction(() => !Alpine.store('lightbox').loading);
    check(t('the next photo starts at the normal size'), (await store(page, 's.index')) === 0 && (await store(page, 's.scale')) === 1, await store(page, '[s.index, s.scale]'));
    for (let i = 0; i < 12; i += 1) { await page.keyboard.press('Tab'); }
    check(t('Tab stays in the viewer'), await page.evaluate(() => !!document.activeElement.closest('#lightbox-panel')));
  }

  // 4. Download, and close.
  const link = page.locator('.lb-tools a[download]');
  check(t('Download has the address of the photo on show'), (await link.getAttribute('href')) === (await store(page, 's.src')) && !!(await store(page, 's.src')));
  if (kind === 'phone') { await act(page.locator('.lb-stage-close')); } else { await page.keyboard.press('Escape'); }
  await page.waitForSelector('#lightbox-panel', { state: 'hidden' });
  check(t('the viewer closes, and the page can scroll again'), await page.evaluate(() => !document.documentElement.classList.contains('overflow-hidden')));
  if (kind !== 'phone') {
    await triggers.nth(1).click();
    await page.waitForSelector('#lightbox-panel', { state: 'visible' });
    await page.mouse.click(4, view.height / 2);
    await page.waitForSelector('#lightbox-panel', { state: 'hidden' });
    check(t('a click outside the stage and the panel closes the viewer'), true);
  }

  // 5. The actions in the panel (stage 3): the same two as the menu on each
  // photo. The phone run and the computer run use the same horse, so each
  // one makes a different photo the profile picture.
  const pick = kind === 'phone' ? 1 : 2;
  const openAt = async (i) => {
    await triggers.nth(i).scrollIntoViewIfNeeded();
    await act(triggers.nth(i));
    await page.waitForSelector('#lightbox-panel', { state: 'visible' });
    await page.waitForFunction(() => !Alpine.store('lightbox').loading);
  };
  const del = page.locator('#lightbox-panel [data-testid="viewer-delete"]');
  const prof = page.locator('#lightbox-panel [data-testid="viewer-profile"]');
  await openAt(pick);
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${OUT}/viewer-${kind}-actions.png` });
  check(t('the panel shows no template code'), !/\{#|#\}|\{%/.test(await page.locator('.lb-panel').innerText()));
  check(t('the panel has Delete and "Use as profile picture"'), await del.isVisible() && await prof.isVisible());
  const delBox = await del.boundingBox();
  const profBox = await prof.boundingBox();
  const foot = await page.locator('.lb-panel-foot').boundingBox();
  check(t('Delete is at the left of the footer, the other button at the right'), delBox.x - foot.x < 40 && foot.x + foot.width - (profBox.x + profBox.width) < 40 && delBox.x + delBox.width <= profBox.x, JSON.stringify([foot, delBox, profBox]));
  check(t('each button is 44px high or more on a phone'), kind !== 'phone' || (delBox.height >= 44 && profBox.height >= 44), JSON.stringify([delBox.height, profBox.height]));
  check(t('the buttons are in the viewer, not off the screen'), profBox.y + profBox.height <= view.height + 1, JSON.stringify([profBox, view]));
  await act(prof);
  await page.waitForSelector('[data-testid="profile-mark"]');
  await page.waitForLoadState('networkidle');
  check(t('"Use as profile picture" closes the viewer and stays on the horse page'), !(await page.locator('#lightbox-panel').isVisible()) && new URL(page.url()).pathname === `/horses/${HORSE}/`, page.url());
  check(t('the page can scroll after the action'), await page.evaluate(() => !document.documentElement.classList.contains('overflow-hidden')));
  const marked = await page.evaluate(() => {
    const list = Array.from(document.querySelectorAll('[data-lightbox-group="horse-photos"]')).filter((el) => el.getClientRects().length);
    return list.findIndex((el) => el.parentElement.querySelector('[data-testid="profile-mark"]'));
  });
  check(t('that photo has the "Profile" mark'), marked === pick, marked);
  await openAt(pick);
  check(t('the profile photo has Delete only'), await del.isVisible() && (await prof.count()) === 0);
  await page.keyboard.press('Escape');
  await page.waitForSelector('#lightbox-panel', { state: 'hidden' });

  // Delete: no confirm step, and Undo on the message.
  await openAt(0);
  await act(del);
  await page.waitForSelector('[data-testid="toast-undo"]');
  await page.waitForLoadState('networkidle');
  check(t('Delete closes the viewer and takes the photo off the page'), !(await page.locator('#lightbox-panel').isVisible()) && (await triggers.count()) === 2, await triggers.count());
  check(t('after Delete the address is the horse page'), new URL(page.url()).pathname === `/horses/${HORSE}/`, page.url());
  await act(page.locator('[data-testid="toast-undo"]').first());
  await page.waitForFunction(() => Array.from(document.querySelectorAll('[data-lightbox-group="horse-photos"]')).filter((el) => el.getClientRects().length).length === 3);
  check(t('Undo puts the photo back'), (await triggers.count()) === 3);
  await page.goBack();
  await page.waitForTimeout(400);
  check(t('Back after the actions does not open the viewer again'), !(await page.locator('#lightbox-panel').isVisible()));

  // 6. The same actions for the photos of an injury. From the page of the
  // injury, an action comes back to that page.
  const INJURY = Number(db(`
from datetime import timedelta
from django.core.files import File
from django.utils import timezone
from core.models import HorsePhoto
from core.photos import photo_time
from health.models import ConditionPhoto, MedicalCondition
today = timezone.localdate()
cut = MedicalCondition.objects.create(horse_id=${HORSE}, name='Viewer cut', kind='injury', diagnosed_date=today - timedelta(days=3))
for back in (3, 0):
    photo = HorsePhoto(horse_id=${HORSE}, category='injury', taken_at=photo_time(today - timedelta(days=back)))
    with open('${A}/small.jpg', 'rb') as source:
        photo.image.save('cut.jpg', File(source), save=False)
    photo.save()
    ConditionPhoto.objects.create(condition=cut, photo=photo)
print(cut.pk)
`));
  try {
    const path = `/health/injuries/${INJURY}/`;
    await page.goto(`${BASE}${path}`);
    await page.waitForLoadState('networkidle');
    const cuts = page.locator(`[data-lightbox-group="injury-${INJURY}"]:visible`);
    check(t('the injury page has the two photos'), (await cuts.count()) === 2, await cuts.count());
    await cuts.first().scrollIntoViewIfNeeded();
    await act(cuts.first());
    await page.waitForSelector('#lightbox-panel', { state: 'visible' });
    await page.waitForFunction(() => !Alpine.store('lightbox').loading);
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT}/viewer-${kind}-injury.png` });
    check(t('the viewer of an injury photo has Delete and "Use as profile picture"'), await del.isVisible() && await prof.isVisible());
    await act(del);
    await page.waitForSelector('[data-testid="toast-undo"]');
    await page.waitForLoadState('networkidle');
    check(t('Delete from the injury comes back to the page of the injury'), new URL(page.url()).pathname === path && !(await page.locator('#lightbox-panel').isVisible()), page.url());
    check(t('the injury has one photo less'), (await cuts.count()) === 1, await cuts.count());
    await act(page.locator('[data-testid="toast-undo"]').first());
    await page.waitForFunction((sel) => Array.from(document.querySelectorAll(sel)).filter((el) => el.getClientRects().length).length === 2, `[data-lightbox-group="injury-${INJURY}"]`);
    check(t('Undo puts the injury photo back, on the page of the injury'), new URL(page.url()).pathname === path, page.url());
    await cuts.first().scrollIntoViewIfNeeded();
    await act(cuts.first());
    await page.waitForSelector('#lightbox-panel', { state: 'visible' });
    await act(prof);
    await page.waitForSelector('#lightbox-panel', { state: 'hidden' });
    await page.waitForLoadState('networkidle');
    check(t('"Use as profile picture" from the injury comes back to the page of the injury'), new URL(page.url()).pathname === path && /profile picture updated/.test(await page.locator('body').innerText()), page.url());

    // The pop-out on the horse page: the action shows the horse page.
    await page.goto(`${BASE}/horses/${HORSE}/`);
    await page.waitForLoadState('networkidle');
    const opener = page.locator('#notes-conditions li', { hasText: 'Viewer cut' }).locator('[data-testid="injury-open"]');
    await opener.scrollIntoViewIfNeeded();
    await act(opener);
    await page.waitForSelector(`#popup-body [data-lightbox-group="injury-${INJURY}"]`);
    const inPop = page.locator(`#popup-body [data-lightbox-group="injury-${INJURY}"]`);
    await page.waitForTimeout(500);
    const popVisible = await inPop.first().isVisible();
    if (popVisible) {
      await inPop.last().scrollIntoViewIfNeeded();
      await act(inPop.last());
      await page.waitForSelector('#lightbox-panel', { state: 'visible' });
      check(t('in the pop-out, the viewer has Delete'), await del.isVisible());
      await act(del);
      await page.waitForSelector('[data-testid="toast-undo"]');
      await page.waitForLoadState('networkidle');
      check(t('Delete from the pop-out shows the horse page, with no viewer and no pop-out'), new URL(page.url()).pathname === `/horses/${HORSE}/` && !(await page.locator('#lightbox-panel').isVisible()) && !(await page.locator('#popup-body [data-lightbox-src]').first().isVisible().catch(() => false)), page.url());
      check(t('the page can scroll after Delete from the pop-out'), await page.evaluate(() => !document.documentElement.classList.contains('overflow-hidden')));
    } else {
      check(t('the pop-out of the injury opens'), false, 'the photos did not show');
    }
  } finally {
    db(`
from core.models import Horse, HorsePhoto
from health.models import MedicalCondition
HorsePhoto.all_objects.filter(condition_link__condition_id=${INJURY}).delete()
MedicalCondition.objects.filter(pk=${INJURY}).delete()
Horse.objects.filter(pk=${HORSE}).update(photo='')
print('ok')
`);
  }

  // 7. The same actions for the photos of a vet visit and of a treatment:
  // the Timeline rows of the horse page, and the form of the visit. An
  // action comes back to the page that the person sees.
  const [VISIT, TREATMENT] = db(`
from django.core.files import File
from django.utils import timezone
from core.models import HorsePhoto
from health.models import Treatment, TreatmentPhoto, VetVisit, VisitPhoto
today = timezone.localdate()
visit = VetVisit.objects.create(horse_id=${HORSE}, date=today, reason='Viewer visit')
care = Treatment.objects.create(horse_id=${HORSE}, date=today, what='Viewer bandage')
for link, owner, category in ((VisitPhoto, {'visit': visit}, 'vet'), (TreatmentPhoto, {'treatment': care}, 'injury')):
    photo = HorsePhoto(horse_id=${HORSE}, category=category)
    with open('${A}/small.jpg', 'rb') as source:
        photo.image.save('strip.jpg', File(source), save=False)
    photo.save()
    link.objects.create(photo=photo, **owner)
print(visit.pk, care.pk)
`).trim().split(/\s+/).map(Number);
  try {
    const horsePath = `/horses/${HORSE}/`;
    await page.goto(`${BASE}${horsePath}`);
    await page.waitForLoadState('networkidle');
    const visible = (group) => page.locator(`[data-lightbox-group="${group}"]:visible`);
    const openStrip = async (group) => {
      await visible(group).first().scrollIntoViewIfNeeded();
      await act(visible(group).first());
      await page.waitForSelector('#lightbox-panel', { state: 'visible' });
      await page.waitForFunction(() => !Alpine.store('lightbox').loading);
    };
    check(t('the Timeline shows the photo of the vet visit and of the treatment'), (await visible(`timeline-visit-${VISIT}`).count()) === 1 && (await visible(`timeline-treatment-${TREATMENT}`).count()) === 1);
    await openStrip(`timeline-treatment-${TREATMENT}`);
    check(t('the viewer of a treatment photo has Delete and "Use as profile picture"'), await del.isVisible() && await prof.isVisible());
    await page.keyboard.press('Escape');
    await page.waitForSelector('#lightbox-panel', { state: 'hidden' });
    await openStrip(`timeline-visit-${VISIT}`);
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT}/viewer-${kind}-visit.png` });
    check(t('the viewer of a vet visit photo has Delete and "Use as profile picture"'), await del.isVisible() && await prof.isVisible());
    await act(del);
    await page.waitForSelector('[data-testid="toast-undo"]');
    await page.waitForLoadState('networkidle');
    check(t('Delete from the Timeline stays on the horse page, and the photo is gone'), new URL(page.url()).pathname === horsePath && (await visible(`timeline-visit-${VISIT}`).count()) === 0, page.url());
    await act(page.locator('[data-testid="toast-undo"]').first());
    await page.waitForSelector(`[data-lightbox-group="timeline-visit-${VISIT}"]`);
    check(t('Undo puts the vet visit photo back'), (await visible(`timeline-visit-${VISIT}`).count()) === 1);

    // The form of the visit, as a page.
    const editPath = `/health/vet-visits/${VISIT}/edit/`;
    await page.goto(`${BASE}${editPath}`);
    await page.waitForLoadState('networkidle');
    await openStrip(`form-visit-${VISIT}`);
    check(t('in the form of the visit, the viewer has Delete'), await del.isVisible());
    await act(del);
    await page.waitForSelector('[data-testid="toast-undo"]');
    await page.waitForLoadState('networkidle');
    check(t('Delete from the form comes back to the form, with no saved photo'), new URL(page.url()).pathname === editPath && (await page.locator('[data-testid="visit-photos-saved"]').count()) === 0, page.url());
  } finally {
    db(`
from core.models import Horse, HorsePhoto
from health.models import Treatment, VetVisit
HorsePhoto.all_objects.filter(visit_link__visit_id=${VISIT}).delete()
HorsePhoto.all_objects.filter(treatment_link__treatment_id=${TREATMENT}).delete()
VetVisit.objects.filter(pk=${VISIT}).delete()
Treatment.objects.filter(pk=${TREATMENT}).delete()
Horse.objects.filter(pk=${HORSE}).update(photo='')
print('ok')
`);
  }
  check(t('no script error and no server error'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
