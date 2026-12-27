// A yard manager records a departure on the page of the horse, at phone
// size and at computer size: the form does not push the page about, and
// the horse goes off the list of what needs doing at once.
//   python e2e/run.py departure
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

// The boxes of the parts that the form must not cover.
const boxes = (page) => page.evaluate(() => {
  const box = (selector) => {
    const e = document.querySelector(selector);
    const r = e && e.getBoundingClientRect();
    return r && r.width ? { left: r.left, right: r.right, top: r.top, bottom: r.bottom } : null;
  };
  return { form: box('[data-testid="hero-depart"]'), name: box('.horse-hero h1'), stay: box('[data-testid="hero-placement"]'), pedigree: box('.horse-hero-ped') };
});
const apart = (a, b) => a.right <= b.left + 1 || b.right <= a.left + 1 || a.bottom <= b.top + 1 || b.bottom <= a.top + 1;

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const pk = kind === 'phone' ? 30 : 31;
  const name = db(`from core.models import Horse, Placement; from django.utils import timezone; Placement.objects.filter(horse_id=${pk}, end_date__isnull=True).update(expected_departure=timezone.localdate()); print(Horse.objects.get(pk=${pk}).name)`);
  const { browser, page, errors } = await open(kind);
  const row = () => page.locator('#notif-panel .notif-row', { hasText: 'Expected to leave' }).filter({ hasText: name });
  // Open the list from the Dashboard, and wait for its answer.
  const openList = async () => {
    await page.goto(`${BASE}/`);
    await page.waitForLoadState('networkidle');
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/notifications/panel/')),
      page.locator('[data-metric="action"]').click(),
    ]);
    await page.waitForSelector('#notif-panel .notif-tabs');
    await page.waitForTimeout(300);
  };

  await openList();
  check(t('the list has the horse that leaves today'), (await row().count()) === 1, await page.locator('#notif-panel').innerText());

  await page.goto(`${BASE}/horses/${pk}/`);
  await page.waitForLoadState('networkidle');
  const before = await boxes(page);
  await page.locator('.horse-hero-actions .more-menu > button').click();
  await page.locator('[role="menuitem"]', { hasText: 'Depart' }).click();
  await page.waitForSelector('[data-testid="hero-depart"]:visible');
  await page.waitForTimeout(400);
  const after = await boxes(page);
  await page.screenshot({ path: `${OUT}/departure-${kind}-form.png` });
  for (const part of ['name', 'stay', 'pedigree']) {
    check(t(`the form does not cover the ${part}`), after[part] && apart(after.form, after[part]), JSON.stringify(after));
    check(t(`the ${part} keeps its width`), Math.abs((after[part].right - after[part].left) - (before[part].right - before[part].left)) < 2, JSON.stringify([before[part], after[part]]));
  }

  await Promise.all([page.waitForNavigation(), page.locator('[data-testid="hero-depart"] button[type="submit"]').click()]);
  await page.waitForSelector(`text=${name} departed from`);
  check(t('the page says that the horse departed'), true);

  await openList();
  check(t('the horse is off the list at once'), (await row().count()) === 0, await page.locator('#notif-panel').innerText());
  await page.screenshot({ path: `${OUT}/departure-${kind}-list.png` });

  check(t('no errors on the page'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  await run('phone');
  await run('desktop');
  process.exit(summary() ? 1 : 0);
})();
