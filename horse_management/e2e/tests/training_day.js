// A trainer records the work of a long lot: Done, Undo done and Did not
// work keep the horse where it is on the screen, and Up on the Lots tab
// keeps it too. A picker with no tick stays open.
//   python e2e/run.py training_day
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

// Its own lot of 16 horses on the board of today.
function make(kind) {
  const tag = kind === 'phone' ? 'P' : 'D';
  db(`
from django.utils import timezone
from django.contrib.auth import get_user_model
from core.models import Horse
from training import board, services
from training.models import Lot, WorkType
canter, _ = WorkType.objects.get_or_create(name='Canter', defaults={'kind': 'ridden', 'effort': 2})
lot = Lot.objects.create(name='Day ${tag}', usual_work_type=canter, position=95)
services.add_to_lot(lot, [Horse.objects.create(name=f'Dayhorse ${tag}{i:02d}') for i in range(16)])
board.add_lot_to_board(lot, timezone.localdate(), user=get_user_model().objects.get(username='admin'))
`);
  return { lot: `Day ${tag}`, horse: `Dayhorse ${tag}10` };
}

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const { lot, horse } = make(kind);
  const { browser, page, errors } = await open(kind, 'healthfull', 'QaPass12345!');
  const focused = () => page.evaluate(() => document.activeElement.getAttribute('aria-label') || document.activeElement.textContent.trim());

  // Put the row in the middle of the screen, save, and look where it is.
  async function stays(name, row, save, saved) {
    await row.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    const before = (await row.boundingBox()).y;
    const scrolled = await page.evaluate(() => window.scrollY);
    await save();
    await saved();
    await page.waitForTimeout(500);   // the page change has an animation
    const after = (await row.boundingBox()).y;
    check(t(`${name}: the row is down the page, so the test is real`), scrolled > 200, scrolled);
    check(t(`${name}: the row stays where it was on the screen`), Math.abs(after - before) < 3, `${before} -> ${after}`);
  }

  await page.goto(`${BASE}/training/board/?view=lot`);
  const row = page.locator(`[data-item][data-name="${horse}"]`);
  const menu = () => row.getByRole('button', { name: `More for ${horse}` }).click();
  const message = (text) => () => page.getByText(text, { exact: true }).first().waitFor();

  await stays('Done', row, () => row.getByRole('button', { name: `Mark ${horse} done` }).click(), message(`${horse} marked Done.`));
  check(t('Done: the focus stays on the horse'), (await focused()).includes(horse), await focused());
  await page.screenshot({ path: `${OUT}/training-day-${kind}-done.png` });
  await menu();
  await stays('Undo done', row, () => row.getByRole('button', { name: 'Undo done' }).click(), message(`${horse} marked Planned again.`));
  await menu();
  await row.getByRole('button', { name: /^Did not work/ }).click();
  await stays('Did not work', row, () => row.getByRole('button', { name: 'Lame or sore' }).click(), message(`${horse} marked Did not work: Lame or sore.`));

  // The picker of the lot for the day.
  const card = page.locator('.lot-day', { hasText: horse });
  await card.getByRole('link', { name: '+ Add horses' }).click();
  await page.locator('#day-horse-search').waitFor();
  await page.locator('#popup-body button[type="submit"]').click();
  await page.locator('#popup-body [role="alert"]').waitFor();
  check(t('no tick: the sheet stays open and says why'),
    (await page.locator('#popup-body [role="alert"]').innerText()).includes('Tick at least one horse')
    && await page.locator('#day-horse-search').isVisible());
  await page.fill('#day-horse-search', 'no such horse');
  const none = page.getByText('No horse has this name.');
  check(t('a search with no answer says so'), await none.waitFor({ timeout: 3000 }).then(() => true, () => false));
  await page.fill('#day-horse-search', horse);
  check(t('a search with an answer does not'), await none.waitFor({ state: 'hidden', timeout: 3000 }).then(() => true, () => false));

  // The Lots tab: Up two times, with the button under the same finger.
  await page.goto(`${BASE}/training/lots/`);
  const member = page.locator('[data-row]', { hasText: horse });
  const up = member.getByRole('button', { name: `Move ${horse} up` });
  for (const n of [10, 9]) {
    await stays(`Up to ${n}`, member, () => up.click(), () => page.waitForFunction(
      ([name, place]) => [...document.querySelectorAll('[data-row]')].some((el) => el.textContent.includes(name) && el.querySelector('span span').textContent.trim() === place),
      [horse, String(n)],
    ));
    check(t(`Up to ${n}: the focus stays on Up`), (await focused()) === `Move ${horse} up`, await focused());
  }

  // Another page still opens at its top.
  await page.evaluate(() => document.querySelector('nav[aria-label="Training"] a[href$="/setup/"]').click());
  await page.waitForURL('**/training/setup/');
  await page.waitForTimeout(500);
  check(t('a link to another page opens it at the top'), (await page.evaluate(() => window.scrollY)) === 0);
  check(t('no script error'), errors.length === 0, errors.join('; '));
  await browser.close();
}

(async () => {
  for (const kind of ['phone', 'desktop']) await run(kind);
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
