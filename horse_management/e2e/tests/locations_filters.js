// The Locations page: the top bar, All sites and the Fields | Barns | All
// filter (docs/LOCATIONS_FILTERS_PLAN.md), which sits at the top of the
// rail on a computer and on the map on a phone, and shows only its kind on
// the map (docs/LOCATIONS_COMPACT_PLAN.md).
//   python e2e/run.py locations_filters
// e2e/seed.py gives it two sites with a map, Brook Farm and Hilltop, and a
// barn on Hilltop. It changes no record.
const { BASE, OUT, open, check, summary, db } = require('../lib.js');

// A map tile of one clear pixel, so that the test does not need the
// internet and no failed tile is an error in the console.
const PIXEL = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
const MAPPED = ['Brook Farm', 'Hilltop'];

// The kinds of the rows that show in a list.
const kindsShown = (rows) => rows.evaluateAll((els) => els.filter((el) => el.offsetParent).map((el) => el.dataset.kind));
// The badges on a map that a person can see, by the kind of their row.
const badgeKinds = (page, scope) => page.evaluate((sel) => {
  const kindOf = {};
  document.querySelectorAll(`${sel} [data-loc-row]`).forEach((r) => { kindOf[r.dataset.pk] = r.dataset.kind; });
  return [...document.querySelectorAll(`${sel} .location-map-badge`)]
    .filter((b) => !b.hidden && b.offsetParent)
    .map((b) => kindOf[b.dataset.mapBadge] || '?');
}, scope);
// The shapes on a map that a person can see: the other kind's are clear.
const shapesSeen = (page, scope) => page.evaluate((sel) => [...document.querySelectorAll(`${sel} .leaflet-overlay-pane path`)]
  .filter((x) => Number(x.getAttribute('stroke-opacity') || 1) > 0 || Number(x.getAttribute('fill-opacity') || 0) > 0).length, scope);
// The names of the badges that are inside the map's frame.
const inFrame = (page, scope) => page.evaluate((sel) => {
  const map = document.querySelector(`${sel} .location-map`).getBoundingClientRect();
  return [...document.querySelectorAll(`${sel} .location-map-badge`)].filter((b) => {
    if (b.hidden) return false;
    const r = b.getBoundingClientRect();
    return r.width && r.left >= map.left && r.right <= map.right && r.top >= map.top && r.bottom <= map.bottom;
  }).map((b) => b.getAttribute('aria-label').split(':')[0]).sort().join(', ');
}, scope);
// How far in the map is, as Leaflet writes it: a larger number is closer.
const mapScale = (page, scope) => page.evaluate((sel) => Number(
  /scale\(([\d.]+)\)/.exec(document.querySelector(`${sel} .leaflet-proxy`).style.transform)[1]), scope);
// The kinds of the cards that the filter keeps. With `open`, only the cards
// a person can see: a closed fold keeps a layout box in Chromium, so
// offsetParent does not tell.
const cardKinds = (page, open) => page.locator('[data-card-site] [data-kind]').evaluateAll((els, inOpen) => els
  .filter((el) => !el.hidden && !el.closest('[hidden]') && (!inOpen || el.closest('details').open))
  .map((el) => el.dataset.kind), open);

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const { browser, context, page, errors } = await open(kind);
  await context.route('**/tile.openstreetmap.org/**', (route) => route.fulfill({ status: 200, contentType: 'image/png', body: PIXEL }));
  const shot = (name) => page.screenshot({ path: `${OUT}/locations-${kind}-${name}.png` });
  const label = (scope) => page.locator(`${scope} .location-map-site`).textContent();

  await page.goto(`${BASE}/locations/?view=map&site=_all`);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(800);

  if (kind === 'desktop') {
    // 1. One bar: the title, the site choice and the three views.
    check(t('the site button says All sites'), (await page.locator('[data-testid="site-button"]').innerText()).includes('All sites'));
    const views = await page.locator('[data-testid="view-switch"] a').allInnerTexts();
    check(t('the view switch is Map | Cards | Usage'), views.map((v) => v.trim()).join('|') === 'Map|Cards|Usage', views.join('|'));
    const parts = await page.locator('.loc-board .loc-part-head').allInnerTexts();
    check(t('the list has a part for each site'), MAPPED.every((site) => parts.some((p) => p.startsWith(site))), parts.join(' / '));
    await shot('1-all-sites');

    // 2. The map shows one site close up, and moves to a site you point at.
    const first = (await label('.loc-board')).trim();
    check(t('the map opens on one site that has a map'), MAPPED.includes(first), first);
    const other = MAPPED.find((site) => site !== first);
    const row = page.locator(`.loc-board [data-loc-row][data-site="${other}"]`).first();
    await row.scrollIntoViewIfNeeded();
    await row.hover();
    await page.waitForTimeout(1600);
    check(t('pointing at a row of the other site moves the map there'), (await label('.loc-board')).trim() === other, await label('.loc-board'));
    await page.mouse.move(1400, 880);

    // 3. The filter is at the top of the rail. Barns shows the barns only,
    // in the list and on the map, and the page remembers it. The seed's
    // barn is not on the map: no shape shows, and a line says so.
    const kindBar = '.loc-board .loc-rail-head .loc-kind';
    check(t('the filter is at the top of the rail'), await page.locator(kindBar).isVisible());
    check(t('the map has no filter'), (await page.locator('.loc-board .loc-board-map [data-kind-filter]').count()) === 0);
    check(t('All: the map has badges of fields'), (await badgeKinds(page, '.loc-board')).includes('field'));
    check(t('All: the map shows shapes'), (await shapesSeen(page, '.loc-board')) > 0);
    await page.locator(`${kindBar} [data-loc-kind="barn"]`).click();
    await page.waitForTimeout(1200);
    let shown = await kindsShown(page.locator('.loc-board [data-loc-row]'));
    check(t('Barns: the list shows barns only'), shown.length > 0 && shown.every((k) => k === 'barn'), shown.join(','));
    const badges = await badgeKinds(page, '.loc-board');
    check(t('Barns: the map shows no badge of a field'), !badges.includes('field'), badges.join(','));
    const seen = await shapesSeen(page, '.loc-board');
    check(t('Barns: the map shows no shape of a field'), seen === 0, seen);
    check(t('Barns: the map says no barn is on it'), await page.locator('.loc-board [data-map-none="barn"]').isVisible());
    await shot('2-barns');
    await page.reload();
    await page.waitForLoadState('networkidle');
    check(t('after a reload the filter is still on Barns'), (await page.locator(`${kindBar} [data-loc-kind="barn"]`).getAttribute('aria-pressed')) === 'true');

    // 4. The cards use the same choice.
    await page.locator('[data-testid="view-switch"] a', { hasText: 'Cards' }).click();
    await page.waitForURL(/view=cards/);
    await page.waitForLoadState('networkidle');
    const tools = '[data-cards-kind]';
    check(t('the cards open on Barns too'), (await page.locator(`${tools} [data-loc-kind="barn"]`).getAttribute('aria-pressed')) === 'true');
    // Hilltop has no horse, so its fold opens closed: the filter opens it.
    shown = await cardKinds(page, true);
    check(t('Barns: the cards show barns only, in an open fold'), shown.length > 0 && shown.every((k) => k === 'barn'), shown.join(','));
    await page.locator(`${tools} [data-loc-kind="all"]`).click();
    await page.waitForTimeout(300);
    shown = await cardKinds(page, false);
    check(t('All: the cards hold fields and barns'), shown.includes('field') && shown.includes('barn'), shown.join(','));
    check(t('All: the fold that Barns opened is closed again'), !(await page.locator('[data-fold-key="locations:Hilltop"]').evaluate((d) => d.open)));

    // 5. The site menu: All sites first, and a pick keeps the view.
    await page.locator('[data-testid="site-button"]').click();
    const items = await page.locator('#loc-site-dd a.loc-site-item').allInnerTexts();
    check(t('the site menu starts with All sites'), items.length > 2 && items[0].includes('All sites'), items.join(' / '));
    await shot('3-site-menu');
    await page.locator('#loc-site-dd a.loc-site-item', { hasText: 'Hilltop' }).click();
    await page.waitForURL(/site=Hilltop/);
    await page.waitForLoadState('networkidle');
    check(t('a site from the menu keeps the view'), page.url().includes('view=cards'), page.url());
    check(t('the site button says the site'), (await page.locator('[data-testid="site-button"]').innerText()).includes('Hilltop'));

    // 6. Usage of one site: its fields, with no site heading.
    await page.locator('[data-testid="view-switch"] a', { hasText: 'Usage' }).click();
    await page.waitForURL(/view=usage/);
    await page.waitForLoadState('networkidle');
    check(t('Usage lists the fields of the site'), (await page.locator('[data-testid="usage-fields"] h2').innerText()).trim() === 'Fields');
    check(t('Usage of one site has no site heading'), (await page.locator('[data-testid="usage-site-title"]').count()) === 0);
    await shot('4-usage');
  } else {
    // 1. The phone map of All sites: a tap on a row of the other site moves the map.
    const first = (await label('[data-phone-map]')).trim();
    check(t('the map opens on one site that has a map'), MAPPED.includes(first), first);
    // The label is in view, under the app bar, not behind it.
    const place = await page.evaluate(() => {
      const bar = document.querySelector('.app-bar, header');
      const tag = document.querySelector('[data-phone-map] .location-map-site');
      return { scroll: window.scrollY, bar: bar ? Math.round(bar.getBoundingClientRect().bottom) : 0, top: Math.round(tag.getBoundingClientRect().top), shown: !tag.hidden };
    });
    check(t('the site label shows under the app bar'), place.shown && place.top >= place.bar, JSON.stringify(place));
    await shot('0-first');
    const other = MAPPED.find((site) => site !== first);
    // The handle opens the sheet: at peek the Sort row is under the tab bar.
    await page.locator('[data-loc-sheet] .loc-sheet-handle').click();
    await page.waitForTimeout(400);
    await page.locator(`[data-phone-map] [data-loc-row][data-site="${other}"]:not([data-unmapped])`).first().click();
    await page.waitForTimeout(1600);
    check(t('a tap on a row of the other site moves the map there'), (await label('[data-phone-map]')).trim() === other, await label('[data-phone-map]'));
    const lit = await page.evaluate(() => {
      const badge = document.querySelector('[data-phone-map] .is-highlight');
      const sheet = document.querySelector('[data-loc-sheet]').getBoundingClientRect();
      return badge ? { bottom: Math.round(badge.getBoundingClientRect().bottom), sheet: Math.round(sheet.top), hidden: badge.hidden } : null;
    });
    check(t('the picked field shows above the sheet'), lit && !lit.hidden && lit.bottom < lit.sheet, JSON.stringify(lit));
    await shot('1-tap-other-site');

    // 2. The filter is on the map, and the sheet has none.
    await page.goto(`${BASE}/locations/?view=map&site=_all`);
    await page.waitForLoadState('networkidle');
    check(t('the sheet has no filter of its own'), (await page.locator('[data-loc-sheet] [data-kind-filter]').count()) === 0);
    const kindBar = '[data-phone-map] .loc-phone-map .loc-map-kind';
    check(t('the filter is on the map'), await page.locator(kindBar).isVisible());
    await page.locator(`${kindBar} [data-loc-kind="barn"]`).click();
    await page.waitForTimeout(1200);
    const shown = await kindsShown(page.locator('[data-phone-map] [data-loc-row]'));
    check(t('Barns: the sheet shows barns only'), shown.length > 0 && shown.every((k) => k === 'barn'), shown.join(','));
    const badges = await badgeKinds(page, '[data-phone-map]');
    check(t('Barns: the map shows no badge of a field'), !badges.includes('field'), badges.join(','));
    const seen = await shapesSeen(page, '[data-phone-map]');
    check(t('Barns: the map shows no shape of a field'), seen === 0, seen);
    await shot('2-barns');
    const sheet = await page.evaluate(() => { const s = document.querySelector('[data-loc-sheet]'); return s.scrollWidth - s.clientWidth; });
    check(t('the sheet is not wider than the phone'), sheet <= 0, sheet);
  }

  // Last. With a barn on the map, the map frames the kind that is chosen,
  // both ways and with no reload (docs/LOCATIONS_COMPACT_PLAN.md 11).
  const barn = "from core.models import Location; Location.objects.filter(site='Hilltop', name='Hilltop Barn')";
  db(`${barn}.update(latitude='51.5535', longitude='-2.1960')`);
  try {
    const scope = kind === 'desktop' ? '.loc-board' : '[data-phone-map]';
    const pick = async (value) => {
      await page.locator(`${scope} [data-kind-filter]:visible [data-loc-kind="${value}"]`).click();
      await page.waitForTimeout(500);
    };
    await page.goto(`${BASE}/locations/?view=map&site=Hilltop&save=0`);
    await page.waitForLoadState('networkidle');
    await pick('all');
    const every = 'Hilltop Barn, Ridge Field, Spring Field';
    check(t('All: every location is in the frame'), (await inFrame(page, scope)) === every, await inFrame(page, scope));
    const wide = await mapScale(page, scope);
    await pick('barn');
    check(t('Barns: the map moves in to the barn'), (await inFrame(page, scope)) === 'Hilltop Barn' && (await mapScale(page, scope)) > wide, await inFrame(page, scope));
    await shot('5-barns-framed');
    // The page opens on the last choice: a close view of the barn.
    await page.reload();
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
    check(t('Barns after a reload: only the barn'), (await inFrame(page, scope)) === 'Hilltop Barn', await inFrame(page, scope));
    await pick('all');
    check(t('Barns to All: every location comes back'), (await inFrame(page, scope)) === every && (await mapScale(page, scope)) === wide, await inFrame(page, scope));
    await shot('6-all-again');
    await pick('barn');
    await pick('field');
    check(t('Barns to Fields: every field, and no barn'), (await inFrame(page, scope)) === 'Ridge Field, Spring Field', await inFrame(page, scope));
    await pick('all');
  } finally {
    db(`${barn}.update(latitude=None, longitude=None)`);
  }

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
