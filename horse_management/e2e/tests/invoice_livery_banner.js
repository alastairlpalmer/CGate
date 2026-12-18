// The invoice list's Livery check warning loads after the list
// (invoicing.views.livery_check_banner): the list does not wait for the
// livery of each invoice to be worked out. It adds one owner, one horse,
// one invoice and a stay recorded after that invoice.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

function addLateStay() {
  db(`from datetime import date
from decimal import Decimal
from core.models import Horse, Location, Owner, Placement, RateType
from invoicing.services import InvoiceService
owner, made = Owner.objects.get_or_create(name='Banner Owner', defaults={'email': 'banner@example.com'})
if made:
    rate = RateType.objects.create(name='Banner grass', daily_rate=Decimal('10.00'))
    place = Location.objects.create(site='Banner site', name='Banner field')
    first = Horse.objects.create(name='Banner First')
    Placement.objects.create(horse=first, owner=owner, location=place, rate_type=rate, start_date=date(2026, 6, 1), end_date=date(2026, 6, 30))
    InvoiceService.create_invoice(owner, date(2026, 6, 1), date(2026, 6, 30))
    late = Horse.objects.create(name='Banner Late')
    Placement.objects.create(horse=late, owner=owner, location=place, rate_type=rate, start_date=date(2026, 6, 19), end_date=date(2026, 6, 30))
print('ok')`);
}

async function desktop() {
  const t = (name) => `[desktop] ${name}`;
  addLateStay();
  const { browser, page, errors } = await open('desktop');
  await page.goto(BASE + '/invoicing/');
  const banner = page.locator('.alert-warning', { hasText: 'invoice was made, so some livery is not billed' });
  await banner.waitFor({ timeout: 10000 }).catch(() => {});
  check(t('the Livery check warning shows after the list'), await banner.isVisible());
  const button = (await page.locator('a[href="/invoicing/livery-check/"].btn-secondary').innerText()).replace(/\s+/g, ' ').trim();
  check(t('the Livery check button shows the count'), /^Livery check \(\d+\)$/.test(button), button);
  check(t('the list of invoices shows'), (await page.locator('text=Banner Owner').count()) > 0);
  await page.screenshot({ path: `${OUT}/invoice-livery-banner.png` });
  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  try { await desktop(); } catch (e) { check('[desktop] the test ran to its end', false, e.message.split('\n')[0]); }
  process.exit(summary() ? 1 : 0);
})();
