// A tap on a link in the Timeline opens that page (December 2026).
//
// The Timeline loads after the page, into a box. The box kept the loader's
// hx-target="this", and each link in the Timeline took it: a tap on a
// horse, or on "Movements", loaded that page inside the Timeline box, and
// the address did not change. This test taps the links on the dashboard
// (the Yard and Office pages went: docs/SECTION_DASHBOARDS_PLAN.md 11). It
// records nothing.
const { BASE, OUT, open, check, summary } = require('../lib.js');

const PAGES = ['/'];

async function timeline(page, path) {
  await page.goto(BASE + path);
  await page.waitForLoadState('networkidle');
  await page.locator('[data-testid="timeline-zone"] .log-event').first().waitFor({ timeout: 15000 });
}

// Tap the link and wait for the new address (a tap goes by HTMX, not by a
// new page load).
async function tap(page, link, path) {
  const href = await link.getAttribute('href');
  await Promise.all([
    page.waitForURL((url) => url.pathname + url.search !== path, { timeout: 10000 }).catch(() => {}),
    link.click(),
  ]);
  await page.waitForLoadState('networkidle');
  const url = new URL(page.url());
  return {
    href,
    at: url.pathname + url.search,
    inside: await page.locator('[data-testid="timeline-zone"] h1').count(),
    titles: await page.locator('h1').count(),
  };
}

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const { browser, page, errors } = await open(kind);

  for (const path of PAGES) {
    await timeline(page, path);
    const name = page.locator('[data-testid="timeline-zone"] a.log-name:visible').first();
    const horse = await tap(page, name, path);
    check(t(`${path}: a tap on a horse in the Timeline opens the horse's page`),
      horse.at === horse.href && horse.inside === 0 && horse.titles === 1, JSON.stringify(horse));

    await timeline(page, path);
    const movements = page.locator('[data-testid="timeline-zone"] a', { hasText: 'Movements' }).first();
    if (await movements.count()) {
      const moves = await tap(page, movements, path);
      check(t(`${path}: a tap on Movements opens the Horses page`),
        moves.at === moves.href && moves.inside === 0 && moves.titles === 1, JSON.stringify(moves));
    }
  }

  // After "This did not load" and "Try again", the links still open their page.
  let fail = true;
  await page.route('**/dashboard/activity/**', (route) => (fail ? route.fulfill({ status: 503, body: '' }) : route.continue()));
  await page.goto(BASE + '/');
  await page.locator('[data-testid="timeline-zone"] [data-lazy-failed]').waitFor({ timeout: 15000 });
  check(t('a Timeline that did not load says so'), true);
  fail = false;
  await page.locator('[data-testid="timeline-zone"] [data-lazy-failed] button').click();
  await page.locator('[data-testid="timeline-zone"] .log-event').first().waitFor({ timeout: 15000 });
  await page.unroute('**/dashboard/activity/**');
  const again = await tap(page, page.locator('[data-testid="timeline-zone"] a.log-name:visible').first(), '/');
  check(t('after Try again, a tap on a horse opens its page'),
    again.at === again.href && again.inside === 0, JSON.stringify(again));
  await page.screenshot({ path: `${OUT}/timeline-links-${kind}.png` });

  // The 503 above was made by this test.
  const real = errors.filter((e) => !e.includes('/dashboard/activity/') && !e.includes('503'));
  check(t('no error in the browser or from the server'), real.length === 0, real.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
