// The invoices at the end of a month, on a phone and on a computer:
// the question before many emails, a payment that was a mistake, and the
// statement of an owner. It adds one owner with two sent invoices (no
// horse). Bulk invoices has its own test (bulk_invoices).
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

function addInvoices(kind) {
  return db(`from datetime import date
from decimal import Decimal
from core.models import Owner
from invoicing.models import Invoice, InvoiceLineItem
owner = Owner.objects.create(name='Month End ${kind}', email='month-end@example.com')
for number, month in enumerate((3, 4)):
    invoice = Invoice.objects.create(owner=owner, invoice_number=f'ME-${kind}-{number}', period_start=date(2026, month, 1), period_end=date(2026, month, 28), subtotal=Decimal('12345.60'), total=Decimal('12345.60'), status='sent')
print(owner.pk, invoice.pk)`).split(' ');
}

async function run(kind) {
  const t = (s) => `${kind}: ${s}`;
  const [owner, invoice] = addInvoices(kind);
  const { browser, page, errors } = await open(kind);
  const toast = page.locator('#toast-container');

  // ── Many invoices at a time: a question first ──
  await page.goto(`${BASE}/invoicing/?owner=${owner}`);
  const boxes = page.locator('input[data-invoice-cb]:visible');
  await boxes.nth(0).check();
  await boxes.nth(1).check();
  const ask = page.locator('#confirm-panel');
  for (const [button, words] of [['Send Selected', /Email 2 selected invoices/], ['Mark Selected Paid', /Mark 2 selected invoices as paid/]]) {
    await page.click(`button:has-text("${button}")`);
    await ask.waitFor();
    check(t(`${button} asks first`), words.test(await ask.innerText()), await ask.innerText());
    await ask.locator('button:has-text("Cancel")').click();
    await ask.waitFor({ state: 'hidden' });
  }
  check(t('Cancel changes no invoice'), db(`from invoicing.models import Invoice; print(Invoice.objects.filter(owner_id=${owner}, status='sent').count())`) === '2');
  await page.click('button:has-text("Mark Selected Paid")');
  await ask.locator('button:has-text("Mark as paid")').click();
  await toast.getByText('Marked 2 invoices as paid').waitFor();
  check(t('the answer Yes marks the two as paid'), db(`from invoicing.models import Invoice; print(Invoice.objects.filter(owner_id=${owner}, status='paid').count())`) === '2');

  // ── A payment that was a mistake ──
  await page.goto(`${BASE}/invoicing/${invoice}/`);
  await page.locator('summary[aria-label^="Void payment"]').click();
  const reason = page.locator('input[name=reason]');
  await reason.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/month_end_${kind}_void.png` });
  // Each part of the form is on the screen: nothing cuts it off or lies on it.
  const seen = await reason.evaluate((input) => [input, input.form.querySelector('button')].map((el) => {
    el.scrollIntoView({ block: 'center' });
    const box = el.getBoundingClientRect();
    return el.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2));
  }));
  check(t('Void: the reason and the button can be reached'), seen.every(Boolean), seen);
  await reason.fill('Entered twice');
  await page.locator('form[action*="/void/"] button[type=submit]').click();
  await toast.getByText('voided').waitFor();
  check(t('the payment is void and the money is owed again'), db(`from invoicing.models import Invoice; print(Invoice.objects.get(pk=${invoice}).balance_due)`) === '12345.60');

  // ── The statement ──
  await page.goto(`${BASE}/invoicing/statements/${owner}/`);
  await page.screenshot({ path: `${OUT}/month_end_${kind}_statement.png` });
  const cut = await page.evaluate(() => [...document.querySelectorAll('#main-content .card p.text-2xl')]
    .filter((el) => { const card = el.closest('.card').getBoundingClientRect(); const range = document.createRange(); range.selectNodeContents(el); return range.getBoundingClientRect().right > card.right; })
    .map((el) => el.textContent));
  check(t('the statement: each amount fits its card'), cut.length === 0, cut);

  check(t('no script error'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  await run('phone');
  await run('desktop');
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
