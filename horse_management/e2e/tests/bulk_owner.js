// A yard manager gives the horses of one owner to another with the tick
// boxes and the bar, at phone size and at computer size. The test makes its
// own owners and horses.
//   python e2e/run.py bulk_owner
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const tag = kind === 'phone' ? 'East' : 'West';
  const [from, to] = db(`
from datetime import timedelta
from django.utils import timezone
from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
a, b, c = [Owner.objects.create(name=n + ' ${tag}') for n in ('Oakfield Partnership', 'Hilltop Partnership', 'Mary Lane')]
for name, shares in (('Harbour Light', [(a, 100)]), ('Quiet Storm', [(a, 100)]), ('Silver Birch', [(a, 60), (c, 40)])):
    h = Horse.objects.create(name=name + ' ${tag}')
    for o, p in shares:
        s = OwnershipShare(horse=h, owner=o, share_percentage=p, is_primary_contact=o == a); s.save()
    Placement.objects.create(horse=h, owner=a, location=Location.objects.first(), rate_type=RateType.objects.first(), start_date=timezone.localdate() - timedelta(days=30))
print(a.pk, b.pk)`).split(' ');
  const { browser, page, errors } = await open(kind);
  await page.goto(`${BASE}/horses/?owner=${from}`);
  await page.waitForLoadState('networkidle');
  await page.getByRole('button', { name: 'Select', exact: true }).click();
  for (const box of await page.locator('input[data-horse-checkbox]').all()) await box.check();
  await page.selectOption('#bulk-action-type', 'owner');
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${OUT}/bulk-owner-${kind}-1-ticked.png` });
  await page.getByRole('button', { name: 'Apply to Selected' }).click();
  const form = page.locator('[data-testid="bulk-owner-form"]');
  await form.waitFor();
  await page.waitForTimeout(500);
  const button = page.locator('[data-testid="bulk-owner-submit"]');
  check(t('the horse with two owners is not ticked'), (await button.innerText()).trim() === 'Change owner of 2 horses', await button.innerText());
  check(t('the sheet is not too wide'), await page.evaluate(() => { const b = document.querySelector('#popup-body'); return b.scrollWidth <= b.clientWidth + 1; }));

  // The owner box finds an owner by part of the name.
  await form.locator('[data-owner-picker] input[type="text"]').first().fill('Hilltop');
  await page.locator('[role="option"]', { hasText: `Hilltop Partnership ${tag}` }).click();
  await page.waitForTimeout(200);
  await page.screenshot({ path: `${OUT}/bulk-owner-${kind}-2-form.png` });

  const day = form.locator('input[name="from_date"]');
  const today = await day.inputValue();
  await form.evaluate((f) => { f.noValidate = true; });
  await day.fill('2999-01-01');
  await button.click();
  await page.getByText("can't change from a date in the future").waitFor();
  check(t('after a refusal the ticks and the new owner are kept'),
    (await button.innerText()).trim() === 'Change owner of 2 horses' && await form.locator('select[name="new_owner"]').inputValue() === to);

  await day.fill(today);
  await button.click();
  await page.getByText(`now belong to Hilltop Partnership ${tag}`).first().waitFor();
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${OUT}/bulk-owner-${kind}-3-saved.png` });
  const owners = db(`from core.models import OwnershipShare as S; print(sorted(S.objects.filter(horse__name__endswith='${tag}', owner_id=${to}).values_list('horse__name', flat=True)))`);
  check(t('the two ticked horses have the new owner'), owners === `['Harbour Light ${tag}', 'Quiet Storm ${tag}']`, owners);
  // The refusal is an ordinary answer, so nothing may be in the console.
  check(t('no errors'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  await run('phone');
  await run('desktop');
  process.exit(summary() ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
