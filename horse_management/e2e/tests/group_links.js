// A click on a sidebar group's name opens the group's first page
// (docs/SECTION_DASHBOARDS_PLAN.md, section 11). The Yard, Office and
// Manage pages went: Yard opens Horses, Manage opens Training and Office
// opens Owners, or the next page that the role can open. The chevron only
// opens or closes the list. It adds one user (grpbooks) and changes no
// record.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

const BOOKS = 'grpbooks';
const PASSWORD = 'QaPass12345!';

function addBookkeeper() {
  db(`from django.contrib.auth import get_user_model
from core.roles_testutils import make_user_with_access
if not get_user_model().objects.filter(username='${BOOKS}').exists():
    make_user_with_access('${BOOKS}', password='${PASSWORD}', dashboard='full', invoices='full')
print('ok')`);
}

async function clickName(page, label, path) {
  await Promise.all([
    page.waitForURL((url) => url.pathname === path, { timeout: 10000 }).catch(() => {}),
    page.locator(`aside a[title="${label}"]`).click(),
  ]);
  await page.waitForLoadState('networkidle');
  return new URL(page.url()).pathname;
}

async function desktop() {
  const t = (name) => `[desktop] ${name}`;
  const { browser, page, errors } = await open('desktop');

  const cases = [['Yard', '/horses/', 'horses'], ['Manage', '/training/', 'training'], ['Office', '/owners/', 'owners']];
  for (const [label, path, key] of cases) {
    await page.goto(BASE + '/');
    const at = await clickName(page, label, path);
    const active = await page.locator('aside nav a.nav-link-active').evaluateAll((links) => links.map((a) => a.dataset.nav));
    const open = await page.locator(`#nav-group-${label.toLowerCase()}`).isVisible();
    check(t(`${label} opens ${path}, marks ${key} and opens its list`),
      at === path && active.length === 1 && active[0] === key && open, JSON.stringify({ at, active, open }));
  }

  // The chevron closes the list and stays on the page.
  const before = new URL(page.url()).pathname;
  await page.locator('aside button[aria-controls="nav-group-office"]').click();
  await page.waitForTimeout(400);
  check(t('the chevron closes the list and the page stays'),
    !(await page.locator('#nav-group-office').isVisible()) && new URL(page.url()).pathname === before);

  // The rail: a click on the Yard icon opens Horses and widens the sidebar.
  await page.goto(BASE + '/');
  await page.locator('[data-sidebar-toggle]').first().click();
  const narrow = await page.evaluate(() => document.documentElement.classList.contains('sidebar-collapsed'));
  const at = await clickName(page, 'Yard', '/horses/');
  const wide = await page.evaluate(() => !document.documentElement.classList.contains('sidebar-collapsed'));
  check(t('on the rail, Yard opens Horses and widens the sidebar'), narrow && at === '/horses/' && wide,
    JSON.stringify({ narrow, at, wide }));

  // Old addresses open the first page.
  for (const [old, path] of [['/yard/', '/horses/'], ['/office/', '/owners/'], ['/manage/', '/training/'], ['/finances/', '/']]) {
    await page.goto(BASE + old);
    check(t(`${old} opens ${path}`), new URL(page.url()).pathname === path, page.url());
  }
  // The charts of the old Finances and Office pages are on the Dashboard.
  await page.goto(BASE + '/');
  await page.waitForLoadState('networkidle');
  const charts = await page.locator('[data-testid="charts-zone"] canvas').count();
  check(t('the Dashboard shows the revenue and capacity charts'), charts >= 2, String(charts));
  await page.screenshot({ path: `${OUT}/group-links-desktop.png`, fullPage: true });
  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();

  // A role with one group: the Dashboard first, and Office opens Invoices.
  addBookkeeper();
  const books = await open('desktop', BOOKS, PASSWORD);
  const home = new URL(books.page.url()).pathname;
  const dashboardLink = await books.page.locator('aside a[data-nav="dashboard"]').count();
  check(t('a bookkeeper opens on the Dashboard, with its link'), home === '/' && dashboardLink === 1,
    JSON.stringify({ home, dashboardLink }));
  const invoices = await clickName(books.page, 'Office', '/invoicing/');
  check(t('for a bookkeeper, Office opens Invoices'), invoices === '/invoicing/', invoices);
  check(t('a bookkeeper has no Yard and no Manage group'),
    (await books.page.locator('aside a[title="Yard"], aside a[title="Manage"]').count()) === 0);
  check(t('[bookkeeper] no error in the browser or from the server'), books.errors.length === 0, books.errors.join(' | '));
  await books.browser.close();
}

async function phone() {
  const t = (name) => `[phone] ${name}`;
  const { browser, page, errors } = await open('phone');
  await page.goto(BASE + '/');
  const first = await page.locator('#mobile-tab-bar a').first().getAttribute('data-nav');
  check(t('the first tab is the Dashboard'), first === 'dashboard', first);
  await page.locator('#more-tab').click();
  await page.locator('#more-sheet').waitFor({ state: 'visible', timeout: 5000 });
  const sheet = await page.locator('#more-sheet').innerText();
  const headings = await page.locator('#more-sheet p.uppercase').allInnerTexts();
  check(t('the More sheet names the groups, with no Overview link'),
    !sheet.includes('Overview') && ['YARD', 'MANAGE', 'OFFICE'].every((h) => headings.map((x) => x.toUpperCase()).includes(h)),
    JSON.stringify(headings));
  await page.screenshot({ path: `${OUT}/group-links-phone.png` });
  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  try { await desktop(); } catch (e) { check('[desktop] the test ran to its end', false, e.message.split('\n')[0]); }
  try { await phone(); } catch (e) { check('[phone] the test ran to its end', false, e.message.split('\n')[0]); }
  process.exit(summary() ? 1 : 0);
})();
