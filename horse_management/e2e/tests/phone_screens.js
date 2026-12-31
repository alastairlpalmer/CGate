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

  // 1. The Health page: one page with six tabs. In one line they went off
  //    the side of a phone, so there they are two lines of three.
  //    An old address of a list opens its tab.
  await page.goto(`${BASE}/health/vet/`);
  await page.waitForLoadState('networkidle');
  check(t('the old address opens the Vet visits tab'), page.url() === `${BASE}/health/?type=vet_visits`, page.url());
  const nav = page.locator('nav.hub-tabs');
  const tabs = await places(nav.locator('a'));
  check(t('the Health page has its six tabs'), names(tabs) === 'Overview,Vet visits,Vaccinations,Farrier,Worming,Conditions', names(tabs));
  check(t('the tabs do not move to the side'), (await nav.evaluate((n) => n.scrollWidth - n.clientWidth)) <= 0);
  check(t('each tab is on the screen, with all its text'), tabs.every((x) => x.left >= 0 && x.right <= width && !x.cut), JSON.stringify(tabs));
  if (kind === 'phone') {
    check(t('on a phone the tabs are two lines'), tops(tabs) === 2, JSON.stringify(tabs.map((x) => x.top)));
    check(t('each tab is 44 px high or more'), tabs.every((x) => x.bottom - x.top >= 44), JSON.stringify(tabs.map((x) => x.bottom - x.top)));
  } else {
    check(t('on a computer the tabs are one line'), tops(tabs) === 1, JSON.stringify(tabs.map((x) => x.top)));
    check(t('the sidebar has one Health link and no Farrier, Vet or Conditions'), (await page.locator('aside a[data-nav="health"]').count()) === 1 && (await page.locator('aside a[title="Farrier"], aside a[title="Vet"], aside a[title="Conditions"]').count()) === 0);
  }
  await page.screenshot({ path: `${OUT}/screens-${kind}-health.png` });
  // Each tab: a tap opens it, marks it and shows its own Add button.
  const top = tabs[0].top;
  const adds = { 'Vet visits': 'Add Vet Visit', Vaccinations: 'Add Vaccination', Farrier: 'Add a record', Worming: 'Add Treatment', Conditions: 'Add Condition', Overview: '' };
  for (const [label, add] of Object.entries(adds)) {
    await nav.locator('a', { hasText: label }).click();
    await page.waitForFunction((name) => document.querySelector('.hub-tabs [aria-current="page"]')?.innerText.trim() === name, label);
    const button = page.locator('.page-header .btn-primary');
    const text = (await button.count()) ? (await button.innerText()).trim() : '';
    check(t(`the ${label} tab opens, with its Add button`), text === add, `${text} ${page.url()}`);
    check(t(`the tabs do not move on the ${label} tab`), Math.abs((await places(nav.locator('a')))[0].top - top) <= 1);
    check(t(`the ${label} tab is not wider than the screen`), await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${OUT}/screens-${kind}-health-${label.toLowerCase().replace(' ', '-')}.png` });
  }
  // Back goes to the tab before.
  await page.goBack();
  await page.waitForFunction(() => document.querySelector('.hub-tabs [aria-current="page"]')?.innerText.trim() === 'Conditions');
  check(t('Back opens the tab before'), page.url().endsWith('?type=conditions'), page.url());

  // Worming and egg counts are one tab, with a switch.
  await nav.locator('a', { hasText: 'Worming' }).click();
  await page.waitForURL(/type=worming/);
  await page.locator('#health-table-area .segmented-item', { hasText: 'Egg counts' }).click();
  await page.waitForURL(/type=egg_counts/);
  await page.locator('.page-header .btn-primary', { hasText: 'Add Egg Count' }).waitFor();
  check(t('the switch opens the egg counts and the Worming tab stays marked'), (await nav.locator('[aria-current="page"]').innerText()).trim() === 'Worming', page.url());
  // The due lists: one line for each due date, which opens to its horses.
  await page.goto(`${BASE}/health/farrier/`);
  const line = page.locator('details.due-line:not([open])').first();
  check(t('a due line with many horses starts closed, with its count'), /\d+ horses/.test(await line.innerText()), await line.innerText());
  await page.locator('#main-content').screenshot({ path: `${OUT}/screens-${kind}-due-closed.png` });
  await page.locator('details.due-line:not([open]) > summary').first().click();
  const horseButton = page.locator('.due-line[open] .due-horse:visible').first();
  const [button] = await places(horseButton);
  check(t('an open due line shows its horses as buttons'), kind !== 'phone' || button.bottom - button.top >= 44, JSON.stringify(button));
  check(t('the page with an open due line is not wider than the screen'), await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  await page.screenshot({ path: `${OUT}/screens-${kind}-due-open.png` });
  await page.goto(`${BASE}/health/`);
  await page.locator('#overdue').scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/screens-${kind}-due-overview.png`, fullPage: true });
  await page.goto(`${BASE}/health/farrier/`);
  await page.locator('details.due-line:not([open]) > summary').first().click();
  await horseButton.click();
  await page.waitForSelector('#popup-body form');
  check(t('a horse in a due line opens its farrier form'), (await page.locator('body').innerText()).includes(`Record farrier visit for ${button.name}`), button.name);
  // A filter changes the list and keeps the tab.
  await page.goto(`${BASE}/health/?type=vaccinations`);
  if (kind === 'phone') await page.locator('.filter-toggle').click();
  await Promise.all([page.waitForURL(/status=overdue/), page.locator('#filter-status').selectOption('overdue')]);
  check(t('a filter keeps the tab'), page.url().includes('type=vaccinations') && (await nav.locator('[aria-current="page"]').innerText()).trim() === 'Vaccinations', page.url());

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
