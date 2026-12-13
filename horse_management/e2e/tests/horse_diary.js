// The Diary card of the horse page (December 2026): a dated note about a
// horse, with the name of the person. A note from Telegram is saved here
// too (docs/MESSAGING_CAPTURE_PLAN.md). The test adds a note to horse 6
// and deletes it again, on a phone and on a computer.
const { BASE, OUT, open, check, summary } = require('../lib.js');

const HORSE = 6;

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const { browser, page, errors } = await open(kind);
  const text = `Did not eat up this morning (${kind}).`;

  await page.goto(`${BASE}/horses/${HORSE}/`);
  await page.waitForLoadState('networkidle');
  const card = page.locator('[data-testid="diary-card"]');
  check(t('the horse page has a Diary card'), await card.count() === 1);
  const before = await card.locator('[data-testid="diary-note"]').count();

  await card.locator('textarea[name="text"]').fill(text);
  await card.locator('[data-testid="diary-add"]').click();
  await page.locator('[data-testid="diary-note"]', { hasText: text }).waitFor({ timeout: 10000 });
  await page.waitForLoadState('networkidle');
  const note = page.locator('[data-testid="diary-note"]', { hasText: text });
  check(t('the new note is on the card'), await note.count() === 1);
  check(t('the note has the date'), /\d{4}, \d{2}:\d{2}/.test(await note.locator('.dt-label').innerText()));
  // The Timeline is the full record (docs/HORSE_TIMELINE_RECORD.md): the note is a row of it.
  const row = page.locator('[data-testid="timeline-note"]', { hasText: text });
  check(t('the note is on the Timeline'), await row.count() === 1);
  const pill = page.locator('[data-testid="timeline-filters"] button', { hasText: 'Notes & photos' });
  check(t('the Timeline has the filter Notes & photos'), await pill.count() === 1);
  await pill.click();
  check(t('the filter shows the note'), await row.isVisible());
  await row.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/horse-timeline-note-${kind}.png` });
  await page.locator('[data-testid="timeline-filters"] button', { hasText: 'All' }).click();
  const wide = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  check(t('the page does not scroll sideways'), !wide);
  await card.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/horse-diary-${kind}.png` });

  await note.locator('button', { hasText: 'Delete' }).click();
  // The app's own confirm sheet (static/js/popup.js): the last button says yes.
  await page.locator('#confirm-panel').waitFor({ state: 'visible', timeout: 5000 });
  check(t('Delete asks first'), (await page.locator('#confirm-text').innerText()).includes('Delete this note?'));
  await page.locator('#confirm-panel button').last().click();
  await page.waitForLoadState('networkidle');
  await page.waitForFunction((n) => document.querySelectorAll('[data-testid="diary-note"]').length === n, before, { timeout: 10000 }).catch(() => {});
  check(t('Delete takes the note off the card'),
    await page.locator('[data-testid="diary-note"]', { hasText: text }).count() === 0);

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
