// The screens where the test on a real phone found faults (December 2026):
// the tabs of the Health page, the quick view of a horse, and the vet visit
// sheet. This test reads the screens and records nothing.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

// The place of each element on the screen, with its text, and if the text is cut.
const places = (locator, textOf = '') => locator.evaluateAll((els, inner) => els.map((el) => {
  const r = el.getBoundingClientRect();
  const text = inner ? el.querySelector(inner) : el;
  return { name: text.innerText.trim(), cut: text.scrollWidth > text.clientWidth, top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right) };
}), textOf);
const tops = (list) => new Set(list.map((x) => x.top)).size;
const names = (list) => list.map((x) => x.name).join(',');

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const [pk, horse] = db("from core.models import Horse; h = Horse.objects.filter(is_active=True, placements__end_date__isnull=True).order_by('pk').first(); print(f'{h.pk}|{h.name}')").split('|');
  const services = (category) => Number(db(`from billing.models import ServiceItem; print(ServiceItem.objects.yard().filter(is_active=True, category='${category}').count())`));
  const vetServices = services('vet');
  const farrierServices = services('farrier');
  const { browser, page, errors } = await open(kind);
  const width = page.viewportSize().width;

  // 1. The Vet page (the tabs of Health were six in one line, and went off
  //    the side of a phone; they are now on Health, Vet and Conditions).
  //    An old address of a Health tab goes to the page of that tab.
  await page.goto(`${BASE}/health/?type=vet_visits`);
  await page.waitForLoadState('networkidle');
  check(t('the old address opens the Vet page'), new URL(page.url()).pathname === '/health/vet/', page.url());
  const nav = page.locator('nav[aria-label="Health tabs"]');
  const tabs = await places(nav.locator('button'));
  check(t('the Vet page has two tabs'), names(tabs) === 'Vet Visits,Vaccinations', names(tabs));
  check(t('the tabs do not move to the side'), (await nav.evaluate((n) => n.scrollWidth - n.clientWidth)) <= 0);
  check(t('each tab is on the screen, with all its text'), tabs.every((x) => x.left >= 0 && x.right <= width && !x.cut), JSON.stringify(tabs));
  check(t('the page is not wider than the screen'), await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  if (kind === 'phone') {
    check(t('on a phone the tabs are one line'), tops(tabs) === 1, JSON.stringify(tabs.map((x) => x.top)));
    check(t('each tab is 44 px high or more'), tabs.every((x) => x.bottom - x.top >= 44), JSON.stringify(tabs.map((x) => x.bottom - x.top)));
  } else {
    check(t('on a computer the tabs are one line'), tops(tabs) === 1, JSON.stringify(tabs.map((x) => x.top)));
  }
  check(t('the open tab is marked'), (await nav.locator('[aria-current="page"]').innerText()).trim() === 'Vet Visits');
  const [add] = await places(page.locator('#health-table-area a', { hasText: 'Add Vet Visit' }).first());
  const lowest = Math.max(...tabs.map((x) => x.bottom));
  check(t('the Add button does not touch the tabs'), add.top - lowest >= 8, `${add.top} ${lowest}`);
  await page.screenshot({ path: `${OUT}/screens-${kind}-health.png` });
  // The mark moves at the tap. The content and the address come with the answer of the server.
  await Promise.all([
    page.waitForResponse((answer) => answer.url().includes('type=vaccinations')),
    nav.locator('button', { hasText: 'Vaccinations' }).click(),
  ]);
  await page.waitForURL(/type=vaccinations/);
  const marked = (await nav.locator('[aria-current="page"]').innerText()).trim();
  check(t('a tap on a tab opens that tab and marks it'), marked === 'Vaccinations' && (await page.locator('#health-table-area').innerText()).trim().length > 0, `${marked} ${page.url()}`);

  // The Conditions page: Worming and egg counts is one tab, with a switch.
  await page.goto(`${BASE}/health/conditions-and-worming/?type=worming`);
  await page.waitForLoadState('networkidle');
  const conditionTabs = await places(nav.locator('button'));
  check(t('the Conditions page has two tabs, on the screen'), names(conditionTabs) === 'Conditions,Worming and egg counts' && conditionTabs.every((x) => x.left >= 0 && x.right <= width && !x.cut), JSON.stringify(conditionTabs));
  await Promise.all([
    page.waitForResponse((answer) => answer.url().includes('type=egg_counts')),
    page.locator('#health-table-area .segmented-item', { hasText: 'Egg counts' }).click(),
  ]);
  await page.waitForURL(/type=egg_counts/);
  check(t('the switch opens the egg counts and the tab stays marked'), (await nav.locator('[aria-current="page"]').innerText()).trim() === 'Worming and egg counts' && (await page.locator('#health-table-area').innerText()).includes('Egg Count'), page.url());

  // 2. The quick view of a horse, from the search. Four buttons took two
  //    lines, and the menu of "Add record" opened where nobody saw it.
  const search = page.locator('[data-search-input]:visible').first();
  await search.click();
  await search.pressSequentially(horse);
  const found = page.locator('[data-popup-title="Quick view"]:visible').first();
  await found.waitFor();
  await found.click();
  await page.waitForSelector('[data-quick-view]');
  await page.waitForTimeout(600);
  await page.locator('.quick-view-actions').scrollIntoViewIfNeeded();
  const tiles = await places(page.locator('.quick-view-actions .qa-tile'), '.qa-tile-label');
  check(t('the quick view has Move, Edit, Photos, Add record'), names(tiles) === 'Move,Edit,Photos,Add record', names(tiles));
  check(t('the four actions are on one line, each with all its text'), tops(tiles) === 1 && tiles.every((x) => !x.cut), JSON.stringify(tiles));
  check(t('each action is 44 px high or more'), tiles.every((x) => x.bottom - x.top >= 44), JSON.stringify(tiles.map((x) => x.bottom - x.top)));
  const [footer] = await places(page.locator('#popup-body .popup-footer'));
  check(t('the actions are above the buttons at the bottom of the sheet'), tiles[0].bottom <= footer.top, `${tiles[0].bottom} ${footer.top}`);
  await page.screenshot({ path: `${OUT}/screens-${kind}-quick-view.png` });
  await page.locator('.quick-view-actions .qa-tile', { hasText: 'Add record' }).click();
  await page.waitForSelector('#popup-body [data-testid="record-actions"]');
  await page.waitForTimeout(400);
  const records = await places(page.locator('[data-testid="record-actions"] .qa-tile'), '.qa-tile-label');
  check(t('Add record opens the Record tiles in the sheet, with Injury'), ['Vet visit', 'Vaccination', 'Injury', 'Farrier', 'Weight'].every((x) => names(records).split(',').includes(x)), names(records));
  check(t('the first Record tile is on the screen'), records[0].top >= 0 && records[0].bottom <= page.viewportSize().height, JSON.stringify(records[0]));
  await page.screenshot({ path: `${OUT}/screens-${kind}-add-record.png` });

  // 3. The vet visit sheet. The vet was under "More details", and the
  //    Service box had "Other" only: a person looked for the vet in it.
  await page.locator('[data-testid="record-actions"] .qa-tile', { hasText: /^\s*Vet visit\s*$/ }).click();
  await page.waitForSelector('#popup-body form select[name="vet"]');
  await page.waitForTimeout(400);
  const form = page.locator('#popup-body form');
  check(t('the vet visit sheet is for this horse'), (await page.locator('body').innerText()).includes(`Vet visit for ${horse}`));
  check(t('the Vet box shows with "More details" closed'), (await form.locator('select[name="vet"]').isVisible()) && !(await form.locator('details.popup-more').evaluate((el) => el.open)));
  const order = await form.locator('[name="date"], [name="vet"], [name="reason"]').evaluateAll((els) => els.map((el) => el.name));
  check(t('the order is the date, the vet, the reason'), order.join(',') === 'date,vet,reason', order.join(','));
  const vets = (await form.locator('select[name="vet"] option').allTextContents()).slice(1).map((x) => x.includes('(Veterinarian)'));
  check(t('the vets are first in the Vet box'), vets[0] === true && vets.lastIndexOf(true) < (vets.includes(false) ? vets.indexOf(false) : vets.length), JSON.stringify(vets));
  check(t('a Service box with no service to choose is not in the vet visit sheet'), (await form.locator('[name="service_item"]').count()) === (vetServices ? 1 : 0), `${vetServices} services`);
  await page.screenshot({ path: `${OUT}/screens-${kind}-vet-visit.png` });

  // The Service box stays in a sheet that has a service to choose.
  await page.goto(`${BASE}/horses/${pk}/`);
  await page.waitForLoadState('networkidle');
  await page.locator(kind === 'phone' ? '.qa-strip .qa-tile' : '#quick-actions .qa-tile', { hasText: /^\s*Farrier\s*$/ }).click();
  await page.waitForSelector('#popup-body form [name="work_done"]');
  check(t('the farrier sheet has the Service box when the yard has a farrier service'), (await page.locator('#popup-body form [name="service_item"]').count()) === (farrierServices ? 1 : 0), `${farrierServices} services`);

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
