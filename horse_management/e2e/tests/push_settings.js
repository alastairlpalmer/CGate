// The profile's Notifications tab: turn notifications on for this phone,
// choose what comes to it, and when (docs/MOBILE_APP_PLAN.md, item D5).
//
// The browser of a test has no push service. PUSH_STUB stands in for it:
// it answers the permission question, and gives an address at a push host
// with two real keys (made by the browser's own Web Crypto). The app's own
// script and the server do the rest for real. The server makes, encrypts
// and signs each message, and does not send it: run.py sets
// WEB_PUSH_DRY_RUN. So this test reaches no push service.
const { BASE, OUT, db, open, check, summary } = require('../lib.js');

// `answer`: what the person says to "allow notifications?".
// `has`: false takes PushManager away, as on an iPhone in Safari.
const PUSH_STUB = ({ answer, has }) => {
  if (!has) { delete window.PushManager; return; }
  const KEY = 'e2e:push-subscription';
  const b64 = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const wrap = (json) => json && ({
    endpoint: json.endpoint,
    toJSON: () => json,
    unsubscribe: async () => { localStorage.removeItem(KEY); return true; },
  });
  const stored = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch (e) { return null; } };
  const manager = {
    getSubscription: async () => wrap(stored()),
    subscribe: async (options) => {
      window.__subscribeOptions = { userVisibleOnly: options.userVisibleOnly, keyBytes: options.applicationServerKey.length, first: options.applicationServerKey[0] };
      if (!stored()) {
        const pair = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
        const point = new Uint8Array(await crypto.subtle.exportKey('raw', pair.publicKey));
        localStorage.setItem(KEY, JSON.stringify({
          endpoint: 'https://fcm.googleapis.com/fcm/send/e2e-' + b64(crypto.getRandomValues(new Uint8Array(12))),
          expirationTime: null,
          keys: { p256dh: b64(point), auth: b64(crypto.getRandomValues(new Uint8Array(16))) },
        }));
      }
      return wrap(stored());
    },
  };
  const said = () => localStorage.getItem('e2e:push-permission') || 'default';
  const Notification = function Notification() {};
  Object.defineProperty(Notification, 'permission', { get: said });
  Notification.requestPermission = async () => { localStorage.setItem('e2e:push-permission', answer); return answer; };
  Object.defineProperty(window, 'Notification', { value: Notification, configurable: true });
  Object.defineProperty(navigator.serviceWorker, 'ready', { get: () => Promise.resolve({ pushManager: manager }) });
};

const CLEAN = "from notifications.models import NotificationTopicPreference as T, PushSettings as S, PushSubscription as D; "
  + "from django.contrib.auth import get_user_model; u = get_user_model().objects.get(username='admin'); "
  + "[m.objects.filter(user=u).delete() for m in (T, S, D)]; print('ok')";
const ADMIN = "from django.contrib.auth import get_user_model; u = get_user_model().objects.get(username='admin'); ";

const state = (page, root = '') => page.getAttribute(`${root}[data-push-state]`, 'data-push-state');

// Wait until the device part shows one state. The page sets the state
// first and shows the words and buttons of that state a moment later, so
// a check that reads the part must wait for them.
const PART = {
  off: '[data-testid="push-turn-on"]',
  on: '[data-testid="push-test"]',
  blocked: 'p:has-text("blocked")',
  install: 'p:has-text("Add to Home Screen")',
  unsupported: 'p:has-text("cannot get notifications")',
};
async function shows(page, name, root = '') {
  await page.waitForSelector(`${root}[data-push-state="${name}"]`);
  await page.locator(`${root}[data-push-device] ${PART[name]}`).waitFor({ state: 'visible' });
  if (name !== 'off') await page.locator(`${root}[data-push-device] [data-testid="push-turn-on"]`).waitFor({ state: 'hidden' });
}
const boxes = (page, group, channel) => page.locator(`input[name][data-group="${group}"][data-channel="${channel}"]`);

async function run(kind) {
  const t = (name) => `[${kind}] ${name}`;
  db(CLEAN);
  const { browser, context, page, errors } = await open(kind);
  await context.addInitScript(PUSH_STUB, { answer: 'granted', has: true });
  const width = page.viewportSize().width;

  // 1. The tab as a page. Nothing is on for this device yet.
  await page.goto(`${BASE}/accounts/profile/?tab=notifications`);
  await shows(page, 'off');
  check(t('the device part says that notifications are off, with one button'), (await page.locator('[data-testid="push-turn-on"]').isVisible()) && (await page.locator('[data-testid="push-test"]').isHidden()));
  const jobs = page.locator('[data-testid="notif-choices-jobs"]');
  const events = page.locator('[data-testid="notif-choices-events"]');
  // 15 with racing on (Door tags), as it is by default.
  check(t('the table of work has 15 topics and the table of events has 6'), (await jobs.locator('tbody tr').count()) === 15 && (await events.locator('tbody tr').count()) === 6, `${await jobs.locator('tbody tr').count()} ${await events.locator('tbody tr').count()}`);
  // The first heading also has "Topic" for a screen reader.
  const heads = (await jobs.locator('thead th').allInnerTexts()).map((x) => x.trim().split('\n').pop().trim());
  check(t('each table has the columns App, Email, Phone'), heads.join(',') === 'All,App,Email,Phone', heads.join(','));
  check(t('at the start: all in the app, none by email'), (await boxes(page, 'jobs', 'in_app').evaluateAll((els) => els.every((el) => el.checked))) && (await boxes(page, 'events', 'in_app').evaluateAll((els) => els.every((el) => el.checked))) && (await page.locator('input[name][data-channel="email"]:checked').count()) === 0);
  check(t('at the start: work goes to the phone, events do not'), (await boxes(page, 'jobs', 'push').evaluateAll((els) => els.every((el) => el.checked))) && (await boxes(page, 'events', 'push').evaluateAll((els) => els.every((el) => !el.checked))));
  check(t('the page is not wider than the screen'), await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  const cells = await jobs.locator('tbody tr').first().locator('td label').evaluateAll((els) => els.map((el) => { const r = el.getBoundingClientRect(); return { left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), height: Math.round(r.height) }; }));
  check(t('the three boxes of a topic are on the screen, side by side'), cells.length === 3 && cells.every((c) => c.left >= 0 && c.right <= width) && cells[0].right <= cells[1].left + 1 && cells[1].right <= cells[2].left + 1, JSON.stringify(cells));
  check(t('each box has a place to tap of 44 px or more'), cells.every((c) => c.width >= 44 && c.height >= 44), JSON.stringify(cells));
  const label = await jobs.locator('tbody tr').first().locator('th').evaluate((el) => Math.round(el.getBoundingClientRect().width));
  check(t('the name of the topic has room'), label >= 150, label);
  await page.screenshot({ path: `${OUT}/push-${kind}-off.png`, fullPage: true });

  // 2. Turn on. The person says yes one time.
  await page.click('[data-testid="push-turn-on"]');
  await shows(page, 'on');
  const asked = await page.evaluate(() => window.__subscribeOptions);
  check(t('the browser is asked with the public key of the yard'), asked && asked.userVisibleOnly === true && asked.keyBytes === 65 && asked.first === 4, JSON.stringify(asked));
  check(t('now there are Send a test and Turn off'), (await page.locator('[data-testid="push-test"]').isVisible()) && (await page.locator('[data-testid="push-turn-off"]').isVisible()) && (await page.locator('[data-testid="push-turn-on"]').isHidden()));
  const rows = await page.locator('[data-testid="push-device-row"]').allInnerTexts();
  const wanted = kind === 'phone' ? 'iPhone' : 'Computer';
  check(t('the list has this device, by name'), rows.length === 1 && rows[0].includes(wanted) && rows[0].includes('This device'), rows.join(' | '));
  const saved = db(ADMIN + "from notifications.models import PushSubscription as D; d = D.objects.get(user=u); print(f'{d.label}|{d.endpoint[:39]}|{len(d.p256dh)}|{len(d.auth)}')");
  check(t('the server has the device, with its address and its two keys'), saved === `${wanted}|https://fcm.googleapis.com/fcm/send/e2e|87|22`, saved);
  await page.screenshot({ path: `${OUT}/push-${kind}-on.png` });

  // 3. A test notification. The server encrypts it with the keys that the
  //    browser made, and signs it (and does not send it: WEB_PUSH_DRY_RUN).
  await page.click('[data-testid="push-test"]');
  await page.waitForFunction(() => /Sent/.test(document.querySelector('[data-testid="push-message"]').textContent));
  check(t('Send a test says that it is sent'), (await page.locator('[data-testid="push-message"]').innerText()).startsWith('Sent.'));
  check(t('the server made the message for this device'), db(ADMIN + "from notifications.models import PushSubscription as D; print(D.objects.get(user=u).last_ok_at is not None)") === 'True');

  // 4. The box at the top of a column.
  const all = page.locator('input[data-all][data-group="events"][data-channel="push"]');
  check(t('the "all" box of a column with none on is empty'), !(await all.isChecked()) && !(await all.evaluate((el) => el.indeterminate)));
  await all.check();
  check(t('the "all" box turns on each topic of its column'), (await boxes(page, 'events', 'push').evaluateAll((els) => els.every((el) => el.checked))) && (await boxes(page, 'events', 'email').evaluateAll((els) => els.every((el) => !el.checked))));
  await page.locator('input[name="moves_push"]').uncheck();
  check(t('with one topic off, the "all" box shows a line'), !(await all.isChecked()) && (await all.evaluate((el) => el.indeterminate)));
  // A tap on the cell, not on the box.
  const cell = page.locator('input[name="feed_push"]').locator('xpath=..');
  const box = await cell.boundingBox();
  await cell.click({ position: { x: 4, y: box.height - 4 } });
  check(t('a tap in the cell of a box changes the box'), !(await page.locator('input[name="feed_push"]').isChecked()));

  // 5. When the phone gets them. Save, load again.
  await page.selectOption('select[name="summary_hour"]', '6');
  await page.check('input[name="only_overdue"]');
  await page.selectOption('select[name="quiet_from"]', '21');
  await page.selectOption('select[name="quiet_to"]', '7');
  await page.locator('select[name="quiet_to"]').scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/push-${kind}-when.png` });
  await Promise.all([page.waitForNavigation(), page.locator('button[type="submit"]', { hasText: 'Save choices' }).click()]);
  await page.goto(`${BASE}/accounts/profile/?tab=notifications`);
  await shows(page, 'on');
  const shown = [
    await page.locator('input[name="arrivals_push"]').isChecked(), await page.locator('input[name="moves_push"]').isChecked(),
    await page.locator('input[name="feed_push"]').isChecked(), await page.locator('input[name="farrier_push"]').isChecked(),
    await page.inputValue('select[name="summary_hour"]'), await page.locator('input[name="only_overdue"]').isChecked(),
    await page.inputValue('select[name="quiet_from"]'), await page.inputValue('select[name="quiet_to"]'),
  ].join(',');
  check(t('after a save and a new load, the choices and the times are as saved'), shown === 'true,false,false,true,6,true,21,7', shown);
  const stored = db(ADMIN + "from notifications import centre; p = centre.preferences(u); s = centre.push_settings(u); print(p['arrivals']['push'], p['moves']['push'], p['feed']['push'], p['feed']['in_app'], s.summary_hour, s.only_overdue, s.quiet_from, s.quiet_to)");
  check(t('the server has the same'), stored === 'True False False True 6 True 21 7', stored);
  check(t('the device is still on after the new load'), (await state(page)) === 'on' && (await page.locator('[data-testid="push-device-row"]').count()) === 1);

  // 6. The same tab in the pop-up sheet, from the notification panel. A
  //    link from a phone notification opens the panel on Needs action.
  await page.goto(`${BASE}/?notifications=action`);
  await page.waitForFunction(() => window.Alpine && window.Alpine.store('notif') && window.Alpine.store('notif').open);
  check(t('a link with ?notifications=action opens the panel, and the address is clean again'), !page.url().includes('notifications='), page.url());
  await page.waitForSelector('#notif-panel [role="tab"][aria-selected="true"]');
  const tabName = (await page.locator('#notif-panel [role="tab"][aria-selected="true"]').innerText()).trim();
  check(t('the panel opens on Needs action'), tabName.startsWith('Needs action'), tabName);
  await page.locator('#notif-drawer [aria-label="Choose your notifications"]').click();
  await shows(page, 'on', '#popup-body ');
  check(t('the sheet shows the device as on, with the saved choices'), (await page.locator('#popup-body input[name="arrivals_push"]').isChecked()) && !(await page.locator('#popup-body input[name="moves_push"]').isChecked()));
  check(t('the sheet is not wider than the screen'), await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  await page.screenshot({ path: `${OUT}/push-${kind}-sheet.png` });

  // 7. Turn off, in the sheet.
  await page.click('#popup-body [data-testid="push-turn-off"]');
  await shows(page, 'off', '#popup-body ');
  check(t('Turn off takes the device out of the list'), (await page.locator('#popup-body [data-testid="push-device-row"]').count()) === 0);
  check(t('the server forgot the device'), db(ADMIN + "from notifications.models import PushSubscription as D; print(D.objects.filter(user=u).count())") === '0');
  check(t('the browser forgot its address'), (await page.evaluate(() => localStorage.getItem('e2e:push-subscription'))) === null);

  // 8. Sign out forgets the device of this session.
  await page.click('#popup-body [data-testid="push-turn-on"]');
  await shows(page, 'on', '#popup-body ');
  check(t('on again: the server has one device'), db(ADMIN + "from notifications.models import PushSubscription as D; print(D.objects.filter(user=u).count())") === '1');
  const token = await page.evaluate(() => JSON.parse(document.body.getAttribute('hx-headers'))['X-CSRFToken']);
  await page.request.post(`${BASE}/accounts/logout/`, { form: { csrfmiddlewaretoken: token }, headers: { 'X-CSRFToken': token } });
  check(t('after sign-out the server has no device for this person'), db(ADMIN + "from notifications.models import PushSubscription as D; print(D.objects.filter(user=u).count())") === '0');

  // 8b. A device that an earlier sign-in turned on. The new sign-in does
  // not know it, so the page says which device it is when the person
  // signs out with the button.
  const mine = await page.evaluate(() => JSON.parse(localStorage.getItem('e2e:push-subscription')));
  db(ADMIN + `from notifications.models import PushSubscription as D; D.objects.create(user=u, endpoint='${mine.endpoint}', p256dh='${mine.keys.p256dh}', auth='${mine.keys.auth}', label='Earlier'); print('ok')`);
  await page.goto(BASE + '/accounts/login/');
  await page.fill('input[name="username"]', 'admin');
  await page.fill('input[name="password"]', 'AdminPass123!');
  await Promise.all([page.waitForNavigation(), page.click('button[type="submit"]')]);
  check(t('signed in again: the device of the earlier sign-in is there'), db(ADMIN + "from notifications.models import PushSubscription as D; print(D.objects.filter(user=u).count())") === '1');
  await Promise.all([
    page.waitForURL(/\/accounts\/login\//, { timeout: 15000 }).catch(() => null),
    page.evaluate(() => document.querySelector('form[data-sign-out]').requestSubmit()),
  ]);
  check(t('the Sign out button signs the person out'), page.url().includes('/accounts/login/'), page.url());
  check(t('the Sign out button stops the notifications to a device of an earlier sign-in'), db(ADMIN + "from notifications.models import PushSubscription as D; print(D.objects.filter(user=u).count())") === '0');
  check(t('no error in the browser or from the server'), errors.length === 0, errors.join(' | '));
  await browser.close();

  // 9. The person says no. Only the settings of the device undo that.
  const no = await open(kind);
  await no.context.addInitScript(PUSH_STUB, { answer: 'denied', has: true });
  await no.page.goto(`${BASE}/accounts/profile/?tab=notifications`);
  await shows(no.page, 'off');
  await no.page.click('[data-testid="push-turn-on"]');
  await shows(no.page, 'blocked');
  check(t('a person who says no sees how to allow them, and no button'), (await no.page.locator('[data-push-device]').innerText()).includes('blocked') && (await no.page.locator('[data-testid="push-turn-on"]').isHidden()));
  check(t('nothing is saved for a person who says no'), db(ADMIN + "from notifications.models import PushSubscription as D; print(D.objects.filter(user=u).count())") === '0');
  check(t('the topics can still be chosen'), (await no.page.locator('input[name="farrier_push"]').isEnabled()) && (await no.page.locator('button[type="submit"]', { hasText: 'Save choices' }).isVisible()));
  check(t('no error in the browser or from the server (the person says no)'), no.errors.length === 0, no.errors.join(' | '));
  await no.browser.close();

  // 10. A browser with no push. An iPhone in Safari is told to install.
  const none = await open(kind);
  await none.context.addInitScript(PUSH_STUB, { answer: 'granted', has: false });
  await none.page.goto(`${BASE}/accounts/profile/?tab=notifications`);
  const expected = kind === 'phone' ? 'install' : 'unsupported';
  await shows(none.page, expected);
  const text = await none.page.locator('[data-push-device]').innerText();
  check(t(kind === 'phone' ? 'an iPhone in the browser is told to add the app to the Home Screen' : 'a browser with no push says so'), kind === 'phone' ? text.includes('Add to Home Screen') : text.includes('cannot get notifications'), text.slice(0, 200));
  check(t('no error in the browser or from the server (no push)'), none.errors.length === 0, none.errors.join(' | '));
  await none.browser.close();
  db(CLEAN);
}

(async () => {
  for (const kind of (process.argv[2] ? [process.argv[2]] : ['phone', 'desktop'])) {
    try { await run(kind); } catch (e) { check(`[${kind}] the test ran to its end`, false, e.message.split('\n')[0]); }
  }
  db(CLEAN);
  process.exit(summary() ? 1 : 0);
})();
