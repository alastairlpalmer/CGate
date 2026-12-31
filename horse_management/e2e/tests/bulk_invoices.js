// Bulk invoices, on a phone and on a computer: the list, other dates for one
// client, "Already billed until", the drafts, and the check of each draft up
// to the button that sends the checked ones. It adds four owners, each with
// one horse, and it makes drafts for them only. It first cancels each draft
// that is there already, because the counts must see its own drafts only.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

function addClients(kind) {
  return db(`from datetime import date
from decimal import Decimal
from core.models import Horse, Location, Owner, Placement, RateType
from invoicing.models import Invoice
from invoicing.services import InvoiceService
Invoice.objects.filter(status='draft').update(status='cancelled')
rate, _ = RateType.objects.get_or_create(name='Bulk grass', defaults={'daily_rate': Decimal('10.00')})
place, _ = Location.objects.get_or_create(site='Bulk site', name='Bulk field')
for name in ('Early', 'First', 'Late', 'Plain'):
    owner = Owner.objects.create(name=f'Bulk ${kind} {name}', email='bulk@example.com')
    horse = Horse.objects.create(name=f'${kind} {name} horse')
    Placement.objects.create(horse=horse, owner=owner, location=place, rate_type=rate, start_date=date(2026, 9, 1), expected_departure=date(2026, 10, 5) if name == 'Late' else None)
    if name != 'First':
        InvoiceService.create_invoice(owner, date(2026, 9, 1), date(2026, 9, 30)).mark_as_sent()
print('ok')`);
}

const drafts = (kind, what) => db(`from invoicing.models import Invoice; print(';'.join(f'{i.owner.name[5 + len("${kind}") + 1:]} {${what}}' for i in Invoice.objects.filter(owner__name__startswith='Bulk ${kind}', status='draft').order_by('owner__name')))`);

async function run(kind) {
  const t = (s) => `${kind}: ${s}`;
  addClients(kind);
  const { browser, page, errors } = await open(kind);
  const client = (name) => page.locator('[data-testid=bulk-client]', { hasText: `Bulk ${kind} ${name}` });
  const box = (name) => client(name).locator('input[name=row]');

  // The new page fades in, so a picture waits for the end of that.
  const shot = async (name) => { await page.waitForTimeout(600); await page.screenshot({ path: `${OUT}/bulk_${kind}_${name}.png` }); };

  await page.goto(BASE + '/invoicing/');
  await page.locator('a:has-text("Bulk invoices"):visible').first().click();
  await page.fill('#bulk-until', '2026-10-31');
  await page.click('button:has-text("Show clients")');
  await client('Plain').waitFor({ timeout: 60000 });
  check(t('the page keeps the day'), await page.inputValue('#bulk-until') === '2026-10-31');
  check(t('a plain client has a tick, and red warnings have none'),
    (await Promise.all(['Early', 'First', 'Late', 'Plain'].map((n) => box(n).isChecked()))).join() === 'true,false,false,true');

  await page.click('button:has-text("Tick none")');
  const make = page.locator('[data-testid=make-drafts]');
  await page.locator('[data-testid=make-drafts][disabled]').waitFor({ timeout: 5000 }).catch(() => {});
  check(t('nothing ticked: the button is off'), await make.isDisabled());

  // Other dates for one client: only that row changes, and it gets its tick.
  await client('Early').locator('summary', { hasText: 'See the lines' }).click();
  await client('Early').locator('input[name=end]').fill('2026-10-10');
  await client('Early').locator('button:has-text("Work out again")').click();
  await client('Early').getByText('£100.00').first().waitFor();
  // The bar adds up again a moment after the new row is in.
  await page.waitForFunction((bar) => bar.innerText.includes('£100.00'), await make.locator('..').elementHandle(), { timeout: 5000 }).catch(() => {});
  check(t('the changed row has a tick, and the total counts it'), await box('Early').isChecked() && /1 draft, £100\.00/.test((await make.locator('..').innerText()).replace(/\s+/g, ' ')), await make.locator('..').innerText());

  // Billed in Xero already: the client starts later, with no red warning.
  await client('First').locator('summary', { hasText: 'Billed in Xero already?' }).click();
  await client('First').locator('input[name=billed_until]').fill('2026-10-21');
  await client('First').locator('button:has-text("Save")').click();
  await client('First').getByText('22 Oct 2026').first().waitFor();
  check(t('"Already billed until" moves the first day'), await box('First').isChecked() && /£100\.00/.test(await client('First').innerText()));
  await box('Plain').check();
  await shot('list');
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  check(t('the list fits the screen'), wide <= 0, wide);

  await make.click();
  await page.locator('h1:has-text("Check drafts")').waitFor();
  // There is no background worker here, so the test does its work.
  check(t('the page waits for the drafts'), await page.locator('[data-testid=bulk-progress]').isVisible());
  db("from invoicing.models import BulkInvoiceRun; from invoicing.tasks import make_bulk_drafts; print(make_bulk_drafts(BulkInvoiceRun.objects.latest('pk').pk))");
  await page.getByText('0 of 3 checked').waitFor();
  const made = drafts(kind, 'i.subtotal');
  check(t('one draft for each ticked client'), made === 'Early 100.00;First 100.00;Plain 310.00', made);

  // ── Check them ──
  await page.click('a:has-text("Start checking")');
  await page.locator('h1', { hasText: 'Early' }).waitFor();
  await page.fill('input[name=end]', '2026-10-15');
  await page.click('button:has-text("Change dates")');
  await page.locator('[data-testid=draft-total]', { hasText: '£150.00' }).waitFor();
  await shot('check');
  await page.click('button:has-text("Checked, next")');
  await page.locator('h1', { hasText: 'First' }).waitFor();
  await page.locator('#main-content a:has-text("Skip")').click();
  await page.locator('h1', { hasText: 'Plain' }).waitFor();
  await page.click('button:has-text("Checked, next")');
  await page.locator('h1', { hasText: 'First' }).waitFor();
  check(t('after the last draft comes the one that was skipped'), /2 checked/.test(await page.innerText('[data-testid=checked-count]')));
  await page.click('a:has-text("All drafts")');
  await page.locator('button:has-text("Send 2 checked drafts")').waitFor();
  await shot('drafts');
  await page.click('button:has-text("Send 2 checked drafts")');
  const ask = page.locator('#confirm-panel');
  await ask.waitFor();
  check(t('Send asks first'), /Email 2 checked invoices/.test(await ask.innerText()), await ask.innerText());
  await ask.locator('button:has-text("Cancel")').click();
  check(t('no script error'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  await run('phone');
  await run('desktop');
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
