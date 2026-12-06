// The Record tiles in groups, at phone size and at computer size.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');
// Treatment: care that the yard gives itself (docs/INJURY_CARE_PLAN.md, 2.2).
const EXPECT = ['VET AND HEALTH', 'Vet visit', 'Vaccination', 'Injury', 'Condition', 'Treatment', 'WORMS', 'Worming', 'Egg count', 'OTHER', 'Farrier', 'Weight'];
// The tiles in the first group: the first tile of the second group comes after them.
const FIRST_GROUP = EXPECT.indexOf('WORMS') - 1;

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const mare = db("from core.models import Horse; print(Horse.objects.filter(is_active=True, sex='mare').order_by('pk').first().pk)");
  const { browser, page, errors } = await open(kind);
  await page.goto(`${BASE}/horses/${mare}/`);
  await page.waitForLoadState('networkidle');
  let scope;
  if (kind === 'phone') {
    const row = await page.locator('.qa-strip:visible .qa-tile-label').allTextContents();
    check(t('the row below the name: Vet visit, Vaccination, Farrier, More'), row.join(',') === 'Vet visit,Vaccination,Farrier,More', row.join(','));
    await page.locator('.qa-strip:visible').scrollIntoViewIfNeeded();
    await page.screenshot({ path: `${OUT}/groups-${kind}-row.png` });
    await page.locator('.qa-strip .qa-tile', { hasText: 'More' }).click();
    await page.waitForSelector('[data-testid="record-actions"]');
    await page.waitForTimeout(500);
    scope = page.locator('[data-testid="record-actions"]');
    await page.screenshot({ path: `${OUT}/groups-${kind}-sheet.png` });
  } else {
    scope = page.locator('#quick-actions');
    await scope.scrollIntoViewIfNeeded();
    await scope.screenshot({ path: `${OUT}/groups-${kind}-card.png` });
    await page.screenshot({ path: `${OUT}/groups-${kind}-page.png` });
  }
  const items = await scope.locator('[data-testid="record-group"], .qa-tile-label').evaluateAll((els) => els.map((e) => (e.tagName === 'H3' ? e.textContent.trim().toUpperCase() : e.textContent.trim())));
  check(t('the groups and their tiles are in the correct order'), items.slice(0, EXPECT.length).join('|') === EXPECT.join('|'), items.join('|'));
  check(t('the last group has the other records of this role'), ['Covering', 'Foaling'].some((x) => items.includes(x)) && items.includes('Training') && items.includes('Photo') && items.includes('Other charge'), items.slice(EXPECT.length).join('|'));
  // Each heading is on a line of its own, across the two columns; each pair of tiles is on one line.
  const geometry = await scope.evaluate((root) => {
    const box = (el) => { const r = el.getBoundingClientRect(); return { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) }; };
    const grid = root.matches('.grid') ? root : root.querySelector('.grid');
    return { grid: box(grid), heads: [...grid.querySelectorAll('h3')].map(box), tiles: [...grid.querySelectorAll('.qa-tile')].map(box), overflow: grid.scrollWidth - grid.clientWidth };
  });
  check(t('each heading goes across the two columns'), geometry.heads.length === 3 && geometry.heads.every((h) => h.w > geometry.grid.w * 0.85), JSON.stringify(geometry.heads));
  check(t('the first two tiles of a group are side by side, below their heading'), geometry.tiles[0].y === geometry.tiles[1].y && geometry.tiles[0].y > geometry.heads[0].y && geometry.tiles[FIRST_GROUP].y === geometry.tiles[FIRST_GROUP + 1].y && geometry.tiles[FIRST_GROUP].y > geometry.heads[1].y, JSON.stringify(geometry.tiles.slice(0, FIRST_GROUP + 2)));
  check(t('the tiles are not wider than their card or sheet'), geometry.overflow <= 0, geometry.overflow);
  check(t('each tile is 44 px high or more on a phone, 40 px on a computer'), geometry.tiles.every((b) => b.h >= (kind === 'phone' ? 44 : 40)), Math.min(...geometry.tiles.map((b) => b.h)));
  const headingFont = await scope.locator('h3').first().evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
  // A computer page uses the smaller text of the app: the heading is the size of the tile labels there.
  const labelFont = await scope.locator('.qa-tile-label').first().evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
  check(t('the heading text is 12 px or more on a phone, and not smaller than the tile labels'), headingFont >= (kind === 'phone' ? 12 : 10.5) && headingFont >= labelFont, `${headingFont} ${labelFont}`);
  // A tile of each group still opens its form.
  for (const [label, title] of [['Vaccination', 'Vaccination for'], ['Egg count', 'Egg count for'], ['Injury', 'Injury for']]) {
    if (kind === 'phone') {
      await page.goto(`${BASE}/horses/${mare}/`);
      await page.waitForLoadState('networkidle');
      await page.locator('.qa-strip .qa-tile', { hasText: 'More' }).click();
      await page.waitForSelector('[data-testid="record-actions"]');
      await page.locator('[data-testid="record-actions"] .qa-tile', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).click();
    } else {
      await page.goto(`${BASE}/horses/${mare}/`);
      await page.waitForLoadState('networkidle');
      await page.locator('#quick-actions .qa-tile', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).click();
    }
    await page.waitForSelector('#popup-body form');
    await page.waitForTimeout(300);
    check(t(`the ${label} tile opens its form`), (await page.locator('body').innerText()).includes(title));
  }
  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();

  // A role with no Full on Health: its tiles, and no heading.
  const other = await open(kind, 'nohealth', 'QaPass12345!');
  await other.page.goto(`${BASE}/horses/${mare}/`);
  await other.page.waitForLoadState('networkidle');
  check(t('a role with no Health access gets no group heading'), (await other.page.locator('[data-testid="record-group"]:visible').count()) === 0);
  await other.browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
