// A vaccination that the vet gives at a vet visit, at phone size and at computer size.
//   python e2e/run.py visit_vaccinations
const { BASE, OUT, db, open, check, summary } = require('../lib.js');
const overflow = (page) => page.evaluate(() => { const b = document.querySelector('#popup-body'); return b ? b.scrollWidth - b.clientWidth : -1; });

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const horse = kind === 'phone' ? { pk: 14 } : { pk: 15 };
  horse.name = db(`from core.models import Horse; print(Horse.objects.get(pk=${horse.pk}).name)`);
  const state = () => db(`from health.models import VetVisit as V, Vaccination as X; print(V.objects.filter(horse_id=${horse.pk}).count(), X.objects.filter(horse_id=${horse.pk}).count(), X.objects.filter(horse_id=${horse.pk}, vet_visit__isnull=False).count())`);
  const before = state();
  const { browser, page, errors } = await open(kind);
  const shot = (name, full) => page.screenshot({ path: `${OUT}/vax-${kind}-${name}.png`, fullPage: !!full });
  const openTile = async (label) => {
    await page.goto(`${BASE}/horses/${horse.pk}/`);
    await page.waitForLoadState('networkidle');
    if (kind === 'phone' && !['Vet visit', 'Vaccination'].includes(label)) {
      await page.locator('.qa-strip .qa-tile', { hasText: 'More' }).click();
      await page.waitForSelector('[data-testid="record-actions"]');
      await page.locator('[data-testid="record-actions"] .qa-tile', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).click();
    } else {
      await page.locator('.qa-tile:visible', { hasText: new RegExp(`^\\s*${label}\\s*$`) }).first().click();
    }
    await page.waitForSelector('#popup-body form');
    await page.waitForTimeout(400);
  };
  const save = () => page.locator('#popup-body .popup-footer button[type="submit"]').first().click();
  const closed = () => page.waitForFunction(() => !document.querySelector('#popup-body form'), null, { timeout: 20000 });
  const part = () => page.locator('#popup-body [data-testid="visit-vaccinations"]');
  const type = (name) => part().locator('[role="group"] label', { hasText: name });
  const dose = (name) => part().locator('[role="radiogroup"] label', { hasText: name });

  // 1. The vet visit form has the part, closed.
  await openTile('Vet visit');
  check(t('the vet visit form has "The vet vaccinated the horse"'), await part().isVisible() && (await part().innerText()).includes('The vet vaccinated the horse'));
  check(t('the list of vaccinations is closed before the tick'), !(await type('Tetanus').isVisible()));
  await part().scrollIntoViewIfNeeded();
  await shot('1-form-closed');
  const tick = part().locator('label', { hasText: 'The vet vaccinated the horse' });
  const tickBox = await tick.boundingBox();
  check(t('the tick is easy to tap (44 px on a phone)'), kind !== 'phone' || (tickBox && tickBox.height >= 44), tickBox && tickBox.height);

  // A tap on the text of a row must tick that row: the tap areas of a list
  // of ticks must not cover each other. Returns the rows that another row covers.
  const covered = (list) => page.evaluate((selector) => {
    const wrong = [];
    for (const label of document.querySelectorAll(selector)) {
      const text = label.querySelector('span');
      label.scrollIntoView({ block: 'center' });
      const box = text.getBoundingClientRect();
      for (const y of [box.top + 2, box.top + box.height / 2, box.bottom - 2]) {
        const hit = document.elementFromPoint(box.left + 10, y);
        if (!hit || hit.closest('label') !== label) { wrong.push(text.innerText); break; }
      }
    }
    return wrong;
  }, list);
  const checks = '#popup-body [data-testid="visit-checks"] label:has(input[type="checkbox"])';
  check(t('a tap on a check ticks that check, not the one below it'), (await page.locator(checks).count()) === 7 && (await covered(checks)).length === 0, (await covered(checks)).join(', '));

  // Save with nothing in the form: the message is in view, above the foot of the sheet.
  await page.locator('#popup-body').evaluate((body) => { body.scrollTop = 0; });
  await save();
  const reasonError = page.locator('#popup-body .form-error', { hasText: 'Tick what the vet did' });
  await reasonError.waitFor({ timeout: 20000 });
  await page.waitForTimeout(400);
  const errorBox = await reasonError.boundingBox();
  const footBox = await page.locator('#popup-body .popup-footer').first().boundingBox();
  check(t('the message of a fault is in view after Save'), errorBox && footBox && errorBox.y > 0 && errorBox.y + errorBox.height <= footBox.y, JSON.stringify([errorBox, footBox]));

  // 2. The tick with no vaccination is a fault.
  await page.fill('#popup-body input[name="reason"]', 'Annual check');
  await page.fill('#popup-body input[name="cost"]', '45');
  await tick.locator('input').check();
  await page.waitForTimeout(300);
  check(t('the tick opens the list of the vaccinations of the yard'), await type('Equine Influenza').isVisible() && await type('Tetanus').isVisible() && await type('Herpes (EHV)').isVisible());
  for (const [name, list] of [['vaccination', '[role="group"]'], ['dose', '[role="radiogroup"]']]) {
    const rows = `#popup-body [data-testid="visit-vaccinations"] ${list} label`;
    check(t(`a tap on a ${name} ticks that ${name}, not the one below it`), (await covered(rows)).length === 0, (await covered(rows)).join(', '));
  }
  const rowBox = await type('Tetanus').boundingBox();
  check(t('each vaccination is easy to tap (44 px on a phone)'), kind !== 'phone' || (rowBox && rowBox.height >= 44), rowBox && rowBox.height);
  await part().scrollIntoViewIfNeeded();
  await shot('2-form-open');
  check(t('the form is not wider than the sheet'), (await overflow(page)) <= 0, await overflow(page));
  await save();
  await page.waitForFunction(() => { const b = document.querySelector('#popup-body'); return b && b.innerText.includes('Tick each vaccine that the vet gave.') && b.innerText.includes('Choose which dose the vet gave.'); }, null, { timeout: 20000 });
  check(t('the tick with no vaccination: a message, the list stays open, nothing is saved'), await type('Tetanus').isVisible() && state() === before, state());
  check(t('the typed text is kept'), (await page.inputValue('#popup-body input[name="reason"]')) === 'Annual check');

  // 3. Two vaccinations in the same save, with the dose.
  check(t('the doses are the 5 of the yard'), await dose('Annual booster (12 months)').isVisible() && await dose('6 month booster').isVisible() && await dose('Primary course 1').isVisible() && await dose('V2 (21-60 days').isVisible() && await dose('V3 (120-180 days').isVisible());
  await dose('Annual booster (12 months)').locator('input').check();
  await type('Equine Influenza').locator('input').check();
  await type('Tetanus').locator('input').check();
  await save();
  await closed();
  await page.waitForTimeout(900);
  await shot('3-saved', true);
  let text = await page.locator('body').innerText();
  check(t('the message names the vaccinations and their next due dates'), /Vaccinations recorded: Equine Influenza \(next due \d+ \w+ \d{4}\), Tetanus \(next due \d+ \w+ \d{4}\)\./.test(text), (text.match(/Vaccinations? recorded[^\n]*/) || [''])[0]);
  check(t('one visit and two vaccinations, the two joined to the visit'), state() === '1 2 2', state());
  const facts = db(`from health.models import Vaccination as X; print(sorted((x.vaccination_type.name, str(x.cost), x.vet_visit.reason, (x.next_due_date - x.date_given).days > 300) for x in X.objects.filter(horse_id=${horse.pk})))`);
  check(t('each vaccination: no cost, the visit, a next due date from its type'), facts.includes("('Equine Influenza', '0.00', 'Annual check', True)") && facts.includes("('Tetanus', '0.00', 'Annual check', True)"), facts);
  const onVisit = page.locator('[data-testid="visit-vaccinations"]:visible').first();
  check(t('the Timeline row of the visit says "Vaccinated: Equine Influenza, Tetanus"'), (await onVisit.count()) === 1 && (await onVisit.innerText()) === 'Vaccinated: Equine Influenza, Tetanus', await onVisit.innerText().catch(() => ''));
  const timeline = await page.locator('body').innerText();
  check(t('the Timeline has a Vaccination row for each one also'), (timeline.match(/Next due:/g) || []).length >= 2);

  // 4. Edit the visit: it lists its vaccinations, and one more can be added.
  await page.locator('a[aria-label^="Edit vet visit record"]:visible').first().click();
  await page.waitForSelector('#popup-body form');
  await page.waitForTimeout(400);
  const given = page.locator('#popup-body [data-testid="visit-vaccinations-given"]');
  await given.scrollIntoViewIfNeeded();
  await shot('4-edit');
  check(t('Edit lists the 2 vaccinations of the visit, each with Edit'), (await given.locator('li').count()) === 2 && (await given.locator('a', { hasText: 'Edit' }).count()) === 2);
  const more = part().locator('label', { hasText: 'The vet gave one more vaccination' });
  check(t('the tick now says "The vet gave one more vaccination"'), await more.isVisible());
  await more.locator('input').check();
  await dose('Annual booster (12 months)').locator('input').check();
  await type('Herpes (EHV)').locator('input').check();
  await save();
  await closed();
  await page.waitForTimeout(700);
  check(t('one more vaccination is added to the same visit'), state() === '1 3 3', state());

  // 5. The vaccination first, with a batch number, then the visit: one record.
  await openTile('Vet visit');
  await page.fill('#popup-body input[name="reason"]', 'Second visit of the day');
  await part().locator('label', { hasText: 'The vet vaccinated the horse' }).locator('input').check();
  await dose('Annual booster (12 months)').locator('input').check();
  await type('Tetanus').locator('input').check();
  await save();
  await closed();
  await page.waitForTimeout(700);
  text = await page.locator('body').innerText();
  check(t('a vaccination of another visit of that day is not made a second time'), state() === '2 3 3' && text.includes('Tetanus: recorded for this day in another vet visit. Nothing changed.'), `${state()} | ${(text.match(/Tetanus:[^\n]*/) || [''])[0]}`);

  // 6. Health, Vet visits.
  await page.goto(`${BASE}/health/vet-visits/?horse=${horse.pk}`);
  await page.waitForLoadState('networkidle');
  await shot('5-vet-visits-list');
  const listed = await page.locator('[data-testid="visit-vaccinations"]:visible').allInnerTexts();
  check(t('Health, Vet visits says what the vet gave'), listed.length === 1 && listed[0].includes('Equine Influenza') && listed[0].includes('Tetanus') && listed[0].includes('Herpes (EHV)'), listed.join(' | '));

  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
