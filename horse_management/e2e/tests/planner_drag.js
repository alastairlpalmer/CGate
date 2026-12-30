// Training planner, phase 2 (docs/TRAINING_PLANNER_PLAN.md, 4.4): drag a
// horse between lots, Undo, tap then tap onto a rider, drag into a grid
// cell; on a phone no drag, tap then tap, and no sideways scroll.
//   python e2e/run.py planner_drag
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

// Its own lots, riders and horses, on a date no other test uses.
function make(kind) {
  const tag = kind === 'phone' ? 'P' : 'D';
  const out = db(`
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model
from core.models import Horse
from training import board, services
from training.models import Lot, Rider, WorkType
day = timezone.localdate() + timedelta(days=${kind === 'phone' ? 41 : 40})
canter, _ = WorkType.objects.get_or_create(name='Canter', defaults={'kind': 'ridden', 'effort': 2})
a = Lot.objects.create(name='Plan ${tag} A', usual_work_type=canter, position=90)
b = Lot.objects.create(name='Plan ${tag} B', usual_work_type=canter, position=91)
ra = Rider.objects.create(name='Rider ${tag}1', position=90)
rb = Rider.objects.create(name='Rider ${tag}2', position=91)
horses = [Horse.objects.create(name=f'Planner ${tag}{i}') for i in range(4)]
services.add_to_lot(a, horses[:2]); services.add_to_lot(b, horses[2:])
for h in horses: services.set_defaults(h, rider=ra)
admin = get_user_model().objects.get(username='admin')
board.add_lot_to_board(a, day, user=admin); board.add_lot_to_board(b, day, user=admin)
print(day.isoformat(), a.days.get(date=day).pk, b.days.get(date=day).pk, ra.pk, rb.pk, *[h.pk for h in horses])
`).split(' ');
  return { day: out[0], lotA: out[1], lotB: out[2], riderA: out[3], riderB: out[4], horses: out.slice(5) };
}

function row(horse, day) {
  return db(`from training.models import Activity; a = Activity.objects.get(horse_id=${horse}, date='${day}'); print(a.lot_day_id, a.rider_id or '')`);
}

// A drag as a hand does it: the target can move while the horse passes over
// other lists (a lot grows with the preview), so look at it again on the way.
async function drag(page, handle, target) {
  const g = await handle.boundingBox();
  await page.mouse.move(g.x + g.width / 2, g.y + g.height / 2);
  await page.mouse.down();
  await page.mouse.move(g.x + g.width / 2 + 5, g.y + g.height / 2 + 5, { steps: 3 });
  for (let i = 0; i < 3; i += 1) {
    const t = await target.boundingBox();
    await page.mouse.move(t.x + Math.min(60, t.width / 2), t.y + Math.min(12, t.height / 2), { steps: 15 });
    await page.waitForTimeout(120);
  }
  await page.mouse.up();
}

async function settle(page) {
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(600);
}

// By rider, a horse can have three tags (Done, "leads", its lot): the name
// must show. A long name can end with "…", but not after one or two letters.
async function namesShow(page) {
  const cut = await page.locator('[data-item] .planner-chip-name').evaluateAll((els) => els
    .filter((el) => el.clientWidth < Math.min(60, el.scrollWidth))
    .map((el) => `${el.textContent.trim()}: ${el.clientWidth} px`));
  const count = await page.locator('[data-item] .planner-chip-name').count();
  return { ok: count >= 4 && cut.length === 0, detail: `${count} names; ${cut.join(', ')}` };
}

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const d = make(kind);
  const { browser, page, errors } = await open(kind);
  const shot = (name) => page.screenshot({ path: `${OUT}/planner-${kind}-${name}.png` });
  const [h0, h1] = d.horses;
  const board = (view) => page.goto(`${BASE}/training/board/${d.day}/?view=${view}`);

  if (kind === 'desktop') {
    // 1. By lot: drag a horse from lot A into lot B.
    await board('lot');
    await page.waitForFunction(() => window.Sortable && window.TrainingPlanner);
    const listA = page.locator(`[data-drop][data-lot-day="${d.lotA}"]`);
    const listB = page.locator(`[data-drop][data-lot-day="${d.lotB}"]`);
    await listB.scrollIntoViewIfNeeded();
    const history = await page.evaluate(() => window.history.length);
    await drag(page, listA.locator(`[data-item]`).first().locator('[data-grip]'), listB.locator('[data-item]').first());
    await settle(page);
    check(t('a drag puts the horse in the other lot'), row(h0, d.day).split(' ')[0] === d.lotB, row(h0, d.day));
    const toast = page.locator('#toast-container');
    check(t('a message says where it went, with Undo'), (await toast.innerText()).includes(': Plan D B') && await toast.locator('button', { hasText: 'Undo' }).isVisible());
    check(t('a move adds no entry to the browser history'), await page.evaluate(() => window.history.length) === history);
    check(t('after a move the focus is on the moved horse'), await page.evaluate(() => {
      const el = document.activeElement;
      return !!(el && el.matches('[data-grip]') && el.closest('[data-item]').textContent.includes('Planner D0'));
    }));
    check(t('the board is not left dimmed'), await page.evaluate(() => !document.querySelector('[data-planner].is-saving')));
    await shot('1-dragged');
    await toast.locator('button', { hasText: 'Undo' }).click();
    await settle(page);
    check(t('Undo puts it back in its lot'), row(h0, d.day).split(' ')[0] === d.lotA, row(h0, d.day));

    // 2. By rider: the names show, also when lot B is Done.
    db(`from training.models import Activity; Activity.objects.filter(lot_day_id=${d.lotB}).update(status='done')`);
    await board('rider');
    await settle(page);
    const names = await namesShow(page);
    await shot('2-names');
    db(`from training.models import Activity; Activity.objects.filter(lot_day_id=${d.lotB}).update(status='planned')`);
    check(t('By rider shows the name of each horse'), names.ok, names.detail);

    // Tap the grip, then Put here on the other rider.
    await board('rider');
    await settle(page);
    const item = page.locator(`[data-item][data-row]`, { has: page.locator(`text=Planner D1`) }).first();
    await item.locator('[data-grip]').click();
    await item.locator('[data-grip]').click();
    check(t('a second tap on the same grip stops the choice'), (await page.locator('[data-put], [data-choose-hint]').count()) === 0);
    await item.locator('[data-grip]').click();
    check(t('the choice is said in the planner, not as a message'), await page.locator('[data-choose-hint]').isVisible());
    const put = page.locator(`[data-drop][data-who="${d.riderB}"] + [data-put]`);
    check(t('tap on the grip shows Put here on each rider'), await put.isVisible() && (await page.locator('[data-put]').count()) > 2);
    await shot('2-choosing');
    await put.click();
    await settle(page);
    check(t('tap then tap gives the horse to the other rider, in its lot'), row(h1, d.day) === `${d.lotA} ${d.riderB}`, row(h1, d.day));

    // 3. Riders × lots: drag into the cell of lot B and rider 1.
    await board('grid');
    await page.waitForFunction(() => window.Sortable);
    const source = page.locator(`[data-item]`, { has: page.locator('text=Planner D0') }).first();
    const cell = page.locator(`td [data-drop][data-lot-day="${d.lotB}"][data-who="${d.riderB}"]`);
    await cell.scrollIntoViewIfNeeded();
    await drag(page, source.locator('[data-grip]'), cell);
    await settle(page);
    check(t('a drag into a grid cell sets the lot and the rider'), row(h0, d.day) === `${d.lotB} ${d.riderB}`, row(h0, d.day));
    await shot('3-grid');

    // 4. Phase 3: + New lot for this day only, then drag a horse into it.
    await board('lot');
    await settle(page);
    await page.locator('a', { hasText: '+ New lot' }).click();
    await page.waitForSelector('#popup-body form');
    await page.fill('#popup-body input[name="name"]', 'Plan D one day');
    await page.selectOption('#popup-body select[name="work_type"]', { label: 'Canter' });
    await page.locator('#popup-body button[type="submit"]').click();
    await settle(page);
    const oneDay = db(`from training.models import Lot; l = Lot.objects.get(name='Plan D one day'); print(l.one_day, l.days.get(date='${d.day}').pk)`).split(' ');
    check(t('+ New lot makes a lot for this day only, on this board'), oneDay[0] === 'True', oneDay.join(' '));
    const newList = page.locator(`[data-drop][data-lot-day="${oneDay[1]}"]`);
    check(t('the new lot shows "This day only" and takes a drop'), await page.locator('text=This day only').first().isVisible() && await newList.count() === 1);
    await page.waitForFunction(() => window.Sortable);
    const bound = await newList.evaluate((el) => !!window.Sortable.get(el));
    check(t('after the sheet saves, the new lot takes a drag with no reload'), bound);
    await newList.scrollIntoViewIfNeeded();
    const h2 = d.horses[2];
    const from = page.locator(`[data-item]`, { has: page.locator('text=Planner D2') }).first();
    await drag(page, from.locator('[data-grip]'), newList);
    await settle(page);
    check(t('a drag into the new, empty lot puts the horse there'), row(h2, d.day).split(' ')[0] === oneDay[1], row(h2, d.day));
    await shot('4-new-lot');
  } else {
    await board('lot');
    await settle(page);
    await page.waitForTimeout(300);
    const live = await page.evaluate(() => [...document.querySelectorAll('[data-drop]')].some((l) => {
      const s = window.Sortable && window.Sortable.get(l);
      return s && !s.option('disabled');
    }));
    check(t('no drag on a phone (PL4)'), !live);
    const listA = page.locator(`[data-drop][data-lot-day="${d.lotA}"]`);
    const grip = listA.locator('[data-item]').first().locator('[data-grip]');
    const box = await grip.boundingBox();
    check(t('the grip is easy to tap (44 px high or more)'), box && box.height >= 44, box && box.height);
    await grip.click();
    const put = page.locator(`[data-drop][data-lot-day="${d.lotB}"] + [data-put]`);
    await put.scrollIntoViewIfNeeded();
    check(t('tap on the grip shows Put here on the other lot'), await put.isVisible());
    await shot('1-choosing');
    await put.click();
    await settle(page);
    check(t('tap then tap puts the horse in the other lot'), row(h0, d.day).split(' ')[0] === d.lotB, row(h0, d.day));
    for (const view of ['lot', 'rider']) {
      await board(view);
      await settle(page);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      check(t(`${view} view: the page does not scroll sideways`), wide <= 0, wide);
    }
    const names = await namesShow(page);
    check(t('By rider shows the name of each horse'), names.ok, names.detail);
    check(t('the phone does not offer Riders × lots'), !(await page.locator('.segmented-item', { hasText: 'Riders × lots' }).isVisible()));
  }

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  const kinds = process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'];
  for (const kind of kinds) await run(kind);
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); summary(); process.exit(2); });
