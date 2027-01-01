// A yard manager types a wrong date for a new arrival, at phone size and
// at computer size: the page says why it did not save, in view, and the
// corrected form saves.
//   python e2e/run.py arrival_dates
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

const inView = (page, selector) => page.evaluate((s) => {
  const e = document.querySelector(s);
  const r = e && e.getBoundingClientRect();
  return !!r && r.height > 0 && r.top >= 0 && r.bottom <= window.innerHeight;
}, selector);

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const name = `Arrival ${kind}`;
  const [location, rate] = db("from core.models import Location, RateType; print(Location.objects.get(name='Ridge Field').pk, RateType.objects.first().pk)").split(' ');
  const { browser, page, errors } = await open(kind);
  await page.goto(`${BASE}/horses/new-arrival/`);
  await page.waitForSelector('#id_arrival_date + .date-quick');

  const days = page.locator('#id_arrival_date + .date-quick button');
  check(t('Tomorrow is off for the arrival'), await days.filter({ hasText: 'Tomorrow' }).isDisabled());
  check(t('Yesterday is on for the arrival'), await days.filter({ hasText: 'Yesterday' }).isEnabled());

  await page.fill('#id_name', name);
  const owner = page.locator('input[placeholder="Type a name"]').first();
  await owner.fill('Alice');
  await page.locator('[role="option"]', { hasText: 'Alice Anderson' }).first().click();
  await page.selectOption('#id_location', location);
  await page.selectOption('#id_rate_type', rate);
  await page.fill('#id_expected_departure', '2020-01-01');
  const save = page.locator('button[type="submit"]', { hasText: 'Create & Arrive' });
  await save.click();
  await page.waitForSelector('[data-testid="new-arrival-errors"]');
  await page.waitForTimeout(400);
  check(t('the reason is in view after the save'), await inView(page, '[data-testid="new-arrival-errors"]'));
  check(t('the reason names the box'), (await page.locator('[data-testid="new-arrival-errors"]').innerText()).includes('Expected departure: This date is before the arrival.'));
  check(t('the reason is beside the box too'), await page.locator('#id_expected_departure_error').isVisible());
  check(t('the name that was typed stays'), (await page.inputValue('#id_name')) === name);
  await page.screenshot({ path: `${OUT}/arrival-dates-${kind}.png` });

  await page.fill('#id_expected_departure', '');
  await save.click();
  await page.waitForSelector(`text=${name} created and arrived at Ridge Field`);
  check(t('the corrected form saves'), true);
  check(t('no errors on the page'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  await run('phone');
  await run('desktop');
  process.exit(summary() ? 1 : 0);
})();
