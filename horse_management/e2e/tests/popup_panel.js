// The pop-up sheet: a panel at the right side on a computer, a bottom sheet
// on a phone. A page with a form opens in it (core.middleware
// .PopupPageMiddleware): Add provider, Create invoice, Add horse.
const { BASE, OUT, open, check, summary } = require('../lib.js');

async function openSheet(page, title) {
  // The button can be in a menu that is closed: ask htmx for its click.
  await page.evaluate((title) => {
    const links = [...document.querySelectorAll(`a[data-popup-title="${title}"]`)];
    htmx.trigger(links.find((a) => a.offsetParent !== null) || links[0], 'click');
  }, title);
  await page.waitForSelector('#popup-body form', { state: 'visible' });
  await page.waitForTimeout(400);
}

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  const name = `Panel Vets ${kind}`;
  const { browser, page, errors } = await open(kind);
  const list = `${BASE}/billing/providers/`;
  await page.goto(list);
  await page.waitForLoadState('networkidle');

  // 1. The place and the parts of the panel.
  await openSheet(page, 'Add provider');
  await page.screenshot({ path: `${OUT}/panel-${kind}-provider.png` });
  const box = await page.locator('#popup-panel').boundingBox();
  const view = page.viewportSize();
  if (kind === 'phone') {
    check(t('the sheet is at the bottom, as wide as the screen'), box.width >= view.width - 1 && Math.abs(box.y + box.height - view.height) <= 1, JSON.stringify(box));
  } else {
    check(t('the panel is at the right side'), view.width - (box.x + box.width) <= 16 && box.x > view.width / 2, JSON.stringify(box));
    check(t('the panel is as tall as the screen'), box.height >= view.height - 32, JSON.stringify(box));
    const close = await page.locator('#popup-panel .popup-close').boundingBox();
    const title = await page.locator('#popup-title').boundingBox();
    check(t('Close is at the top left, above the title'), close.x - box.x < 40 && close.y < title.y, JSON.stringify([close, title]));
    const href = await page.locator('[data-testid="popup-full-form"]').getAttribute('href');
    check(t('the icon at the top right goes to the full form'), href === '/billing/providers/add/', href);
  }
  check(t('the title of the sheet is the name of the form'), (await page.locator('#popup-title').textContent()).trim() === 'Add provider');
  check(t('the heading of the page does not show in the sheet'), await page.locator('#popup-body .page-title').isHidden());
  check(t('the link back to Settings does not show in the sheet'), (await page.locator('#popup-body .settings-back:visible').count()) === 0);
  const footer = await page.locator('#popup-body .form-footer').boundingBox();
  if (kind === 'desktop') check(t('the buttons of a short form are at the bottom of the panel'), box.y + box.height - (footer.y + footer.height) <= 2, JSON.stringify([footer, box]));
  check(t('the line above the buttons is as wide as the sheet'), Math.abs(footer.width - box.width) <= 6, JSON.stringify([footer.width, box.width]));
  check(t('the buttons of the form are in the sheet'), footer && footer.y + footer.height <= box.y + box.height + 1, JSON.stringify(footer));

  // 2. An error stays in the sheet.
  await page.locator('#popup-body input[name="name"]').evaluate((el) => el.removeAttribute('required'));
  await page.locator('#popup-body .form-footer button[type="submit"]').click();
  await page.waitForSelector('#popup-body .field-invalid, #popup-body [aria-invalid="true"], #popup-body .form-error', { timeout: 5000 }).catch(() => {});
  check(t('a form with an error stays in the sheet'), (await page.locator('#popup-body .popup-page').count()) === 1 && await page.locator('#popup-panel').isVisible());
  check(t('the page beneath did not change its address'), page.url() === list, page.url());

  // 3. A save closes the sheet and the page beneath shows the record.
  await page.fill('#popup-body input[name="name"]', name);
  await page.locator('#popup-body .form-footer button[type="submit"]').click();
  await page.waitForSelector('#popup-panel', { state: 'hidden' });
  check(t('a save closes the sheet'), true);
  // The sheet closes first, and then the page gets the list again
  // (static/js/popup.js, popup:saved). Wait for the list: on a slow
  // computer it comes after the sheet has closed.
  await page.locator('#main-content', { hasText: name }).waitFor({ timeout: 10000 }).catch(() => {});
  check(t('the list shows the new provider'), (await page.locator('#main-content', { hasText: name }).count()) === 1);
  check(t('the address is the list'), page.url() === list, page.url());

  // 4. Cancel closes the sheet.
  await openSheet(page, 'Add provider');
  await page.locator('#popup-body .form-footer a', { hasText: 'Cancel' }).click();
  await page.waitForSelector('#popup-panel', { state: 'hidden' });
  check(t('Cancel closes the sheet and stays on the page'), page.url() === list, page.url());

  // 5. Create invoice: the form, then the preview of the charges.
  await page.goto(`${BASE}/invoicing/`);
  await page.waitForLoadState('networkidle');
  await openSheet(page, 'Create invoice');
  check(t('Create invoice opens in the sheet'), await page.locator('#popup-body select[name="owner"]').isVisible());
  check(t('the preview is below the form'), await page.locator('#popup-body #preview-content').count() === 1);
  const owners = await page.locator('#popup-body select[name="owner"] option').evaluateAll((os) => os.map((o) => o.value).filter(Boolean));
  await page.locator('#popup-body select[name="owner"]').selectOption(owners[0]);
  await page.waitForTimeout(800);
  check(t('a period has no Yesterday, Today and Tomorrow buttons'), (await page.locator('#popup-body .date-quick-btn').count()) === 0);
  check(t('the sheet stays open when the owner changes'), await page.locator('#popup-body select[name="owner"]').isVisible());
  await page.screenshot({ path: `${OUT}/panel-${kind}-invoice.png` });
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  if (await page.locator('#confirm-panel').isVisible().catch(() => false)) {
    await page.locator('#confirm-panel button', { hasText: 'Discard' }).click();
  }
  await page.waitForSelector('#popup-panel', { state: 'hidden' });

  // 6. Add horse: the save opens the new horse.
  await openSheet(page, 'Add horse');
  await page.fill('#popup-body input[name="name"]', `Panelhorse ${kind}`);
  await Promise.all([page.waitForNavigation(), page.locator('#popup-body .form-footer button[type="submit"]').click()]);
  check(t('the save of a new horse opens that horse'), /\/horses\/\d+\/$/.test(page.url()), page.url());
  check(t('the sheet is closed on the new page'), await page.locator('#popup-panel').isHidden());

  check(t('no error of the page'), errors.length === 0, errors.join(' | '));
  await browser.close();
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  process.exit(summary() ? 1 : 0);
})();
