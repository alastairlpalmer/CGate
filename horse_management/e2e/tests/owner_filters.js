// The Filter menu in the bar of the owner table (core/owner_filters.py):
// choices in more than one group with the menu open, the short address,
// Clear, Back, a filter that matches nobody. It adds one owner with no horses.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const { browser, page, errors } = await open(kind);
  const panel = page.locator('.owner-filter-panel');
  const button = page.getByTestId('owner-filter-button');
  const title = async () => (await page.locator('#owner-bar-text h2').innerText()).trim();
  const query = () => new URL(page.url()).search;
  const choose = async (name, value) => {
    const answer = page.waitForResponse((r) => r.url().includes('/owners/') && r.request().headers()['hx-target'] === 'owner-rows');
    await panel.locator(`label:has(input[name="${name}"][value="${value}"])`).click();
    await answer;
    await page.waitForTimeout(250);
  };

  await page.goto(BASE + '/owners/');
  await page.waitForLoadState('networkidle');
  const all = await title();
  check(t('the menu is closed at first'), !(await panel.isVisible()));
  await page.screenshot({ path: `${OUT}/owner_filters-${kind}-closed.png` });
  await button.click();
  await page.waitForTimeout(250);
  const box = await panel.boundingBox();
  const view = page.viewportSize();
  check(t('the open menu fits the screen'), box && box.x >= 0 && box.y >= 0
    && box.x + box.width <= view.width && box.y + box.height <= view.height, JSON.stringify({ box, view }));

  await choose('horses', 'yes');
  check(t('one choice filters the list and the menu stays open'), (await title()) !== all && await panel.isVisible(), await title());
  check(t('the address is short'), query() === '?horses=yes', query());
  await choose('balance', 'clear');
  check(t('a second group works with the first'), query() === '?balance=clear&horses=yes', query());
  check(t('the button shows 2'), (await page.locator('.owner-filter-badge').innerText()).startsWith('2'));
  check(t('the bar says what is on'), (await page.getByTestId('owner-filter-summary').innerText()) === 'Nothing owed · With horses');
  check(t('the page is not wider than the screen'),
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  await page.screenshot({ path: `${OUT}/owner_filters-${kind}-open.png` });

  await page.getByTestId('owner-filter-done').click();
  await page.waitForTimeout(250);
  check(t('the button at the foot closes the menu'), !(await panel.isVisible()));
  await page.screenshot({ path: `${OUT}/owner_filters-${kind}-on.png` });

  await page.goBack();
  await page.waitForTimeout(500);
  check(t('Back goes to the choice before'), query() === '?horses=yes'
    && (await page.getByTestId('owner-filter-summary').innerText()) === 'With horses', query());

  // A sort made while a filter is on, then another choice: both stay.
  await page.goto(BASE + '/owners/?horses=yes&sort=name');
  await button.click();
  await choose('horses', '');
  check(t('Any takes the filter off and keeps the sort'), query() === '?sort=name' && (await title()) === all, query());

  // Nobody can match: no horses, and a horse at this site. The other tests
  // of the lane add owners, so a mix of the other groups can match one.
  const site = await page.locator('#owner-filter-site option').nth(1).getAttribute('value');
  await page.goto(BASE + '/owners/?horses=no&site=' + encodeURIComponent(site));
  check(t('no match says so, and the menu is still there'),
    await page.getByText('No owner matches this filter.').isVisible() && await button.isVisible());
  await page.screenshot({ path: `${OUT}/owner_filters-${kind}-none.png` });
  await button.click();
  await page.getByTestId('owner-filter-clear').click();
  await page.waitForFunction(() => location.search === '');
  await page.waitForTimeout(300);
  check(t('Clear filters shows everyone'), (await title()) === all, await title());

  check(t('no errors'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  db(`from core.models import Owner
Owner.objects.get_or_create(name='Filter Test', defaults={'phone': '07700 900999'})
print('ok')`);
  await Promise.all([run('desktop'), run('phone')]);
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
