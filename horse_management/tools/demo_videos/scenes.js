// The steps of each demo video. SHOTS.md has the same lists in words, and
// says which recording each one comes from. record.js runs one scene:
//
//   s.label(text)          the words at the foot of the video from now on
//   s.zoom(target, scale)  the video zooms onto this part (null: zoom out)
//   s.click(target)        the pointer moves there and clicks
//   s.point(target)        the pointer moves there
//   s.type(target, text)   click, then type at a person's pace
//   s.choose(select, val)  pick from a <select>
//   s.scroll(dy)           scroll smoothly
//   s.settle(ms)           wait for the page, then a short pause
//
// A target is a CSS selector or a Playwright locator. Each scene starts
// signed in as Sam Carter, on the page named by `start`.

// A row of the Horses list, by the horse's name.
const horseRow = (s, name) => s.page.locator('tr[data-horse-row]', { hasText: name }).locator('a[data-horse-link]').first();
// A button or link in the main part of the page, by its exact words.
const button = (s, words) => s.page.locator('main a:visible, main button:visible', { hasText: new RegExp(`^\\s*${words}\\s*$`) }).first();
// A field or button in the pop-up form.
const popup = (s, selector) => s.page.locator(`#popup-body ${selector}`).first();
// Open a group of the side bar, then one of its pages.
async function sidebar(s, group, href) {
  const toggle = s.page.locator(`button[aria-controls="nav-group-${group}"]`);
  if ((await toggle.getAttribute('aria-expanded')) !== 'true') await s.click(toggle, { dx: 10 });
  await s.click(s.page.locator(`#nav-group-${group} a[href="${href}"]`));
  await s.settle();
}

// Any visible link or button, by its words (a pattern or the exact words).
const anyButton = (s, words, scope = 'body') => s.page.locator(`${scope} :is(a, button):visible`, {
  hasText: words instanceof RegExp ? words : new RegExp(`^\\s*${words}\\s*$`),
}).first();

module.exports = {
  // 1. From recording 1: the Horses list, a horse beside the list, the
  // full page, and two records from the Record tiles.
  horses: {
    title: 'Horses',
    start: '/',
    async run(s) {
      await s.label('Every horse in one list');
      await s.sleep(900);
      await sidebar(s, 'yard', '/horses/');
      await s.sleep(700);

      await s.label('Open a horse beside the list');
      await s.click(horseRow(s, 'Bramble'));
      await s.settle(1200);

      await s.label('Step from horse to horse');
      await s.click(horseRow(s, 'Duke'));
      await s.settle(1000);
      await s.click(horseRow(s, 'Pip'));
      await s.settle(1100);

      await s.label('The full horse page');
      await s.click('#horse-preview-open-full');
      await s.settle(1200);

      await s.label('Pedigree, stable or field, and moves');
      await s.point(s.page.locator('main').getByText('Pedigree', { exact: true }).first());
      await s.sleep(1100);
      await s.click(button(s, 'Move'));
      await s.settle(1400);
      await s.click('#popup button[aria-label="Close"], [role="dialog"] button[aria-label="Close"]');
      await s.sleep(500);

      await s.label('Record a vaccination in two taps');
      await s.click(button(s, 'Vaccination'));
      await s.settle(900);
      await s.zoom('#popup-body', 1.45);
      await s.choose(popup(s, '#id_vaccination_type'), 'Flu and tetanus');
      await s.sleep(400);
      await s.click(popup(s, 'button[type="submit"]:not([name])'));
      await s.settle(900);
      await s.zoom(null);

      await s.label('Weight and condition');
      await s.click(button(s, 'Weight'));
      await s.settle(900);
      await s.zoom('#popup-body', 1.45);
      await s.type(popup(s, '#id_weight_kg'), '520');
      await s.choose(popup(s, '#id_body_condition'), '3');
      await s.click(popup(s, 'button[type="submit"]:not([name])'));
      await s.settle(900);
      await s.zoom(null);

      await s.label('It\'s on the timeline straight away');
      const timeline = s.page.locator('main', { hasText: 'Timeline' }).locator('text=Timeline').first();
      await s.point(timeline);
      await s.sleep(1800);
    },
  },
  // 2. From recording 2: the site menu, the fields on the map, a field's
  // horses, and two jobs from a field: move a group, record feed.
  locations: {
    title: 'Locations',
    start: '/locations/?view=map&site=Brook%20Yard',
    async run(s) {
      await s.label('Every site and field');
      await s.sleep(800);
      await s.click('[data-testid="site-button"]');
      await s.sleep(900);
      await s.click('#loc-site-dd a[href*="site=Hill%20Farm"]');
      await s.settle(1300);

      await s.label('See each field on the map');
      for (const name of ['Top Field', 'Mare Paddock', 'Winter Field']) {
        await s.point(`a[data-map-badge][aria-label^="${name}"]`, { dy: 46 });
        await s.sleep(800);
      }

      await s.label('Who is in each field');
      await s.click('[data-loc-row][data-name="Long Meadow"]:visible');
      await s.settle(1600);

      await s.label('Move a group in one step');
      await s.click('[data-testid="loc-move-horses"]:visible');
      await s.settle(900);
      await s.zoom('#popup-body', 1.4);
      await s.click(anyButton(s, /Winter Field/, '#popup-body'));
      await s.sleep(700);
      await s.click('#popup-body [data-testid="move-submit"]');
      await s.settle(1400);
      await s.zoom(null);

      await s.label('Record feed by the field');
      await s.click('[data-loc-action="back"]');
      await s.settle(900);
      await s.click('[data-loc-row][data-name="Winter Field"]:visible');
      await s.settle(1200);
      await s.click(anyButton(s, 'Feed out', 'main'));
      await s.settle(900);
      await s.zoom('#popup-body', 1.4);
      await s.choose(popup(s, '#id_feed_type'), 'Hay');
      await s.type(popup(s, '#id_quantity_numeric'), '2');
      await s.choose(popup(s, '#id_unit'), 'Small Bales');
      await s.click(popup(s, 'button[type="submit"]'));
      await s.settle(1200);
      await s.zoom(null);
      await s.sleep(1200);
    },
  },

  // 3. From recording 3: a horse that left, found by search, and its
  // arrival logged again.
  arrival: {
    title: 'Arrival',
    start: '/',
    async run(s) {
      await s.label('A horse that has left');
      await s.click('#side-search-input');
      await s.page.keyboard.type('wren', { delay: 110 });
      await s.settle(900);
      await s.click(s.page.locator('a[hx-get$="/quick-view/"]:visible', { hasText: 'Wren' }).first());
      await s.settle(1600);

      await s.label('Its record stays');
      await s.click(anyButton(s, /Open full profile/, '#popup-body'));
      await s.settle(1300);
      await s.point(s.page.locator('main').getByText('Pedigree', { exact: true }).first());
      await s.sleep(1400);

      await s.label('Log the arrival');
      await s.click(anyButton(s, 'Log arrival', 'main'));
      await s.settle(900);
      await s.zoom('#popup-body', 1.4);
      await s.choose(popup(s, '#id_location'), 'Top Field');
      await s.choose(popup(s, '#id_owner'), 'Helen Marsh');
      await s.choose(popup(s, '#id_rate_type'), 'Grass livery');
      await s.click(popup(s, 'button[type="submit"]'));
      await s.settle(1400);
      await s.zoom(null);

      await s.label('Back on the yard and on the bill');
      await s.point(s.page.locator('main').getByText('Current placement').first());
      await s.sleep(2200);
    },
  },

  // 4. From recording 4: the Health pages.
  health: {
    title: 'Health',
    start: '/',
    async run(s) {
      // Health has its own group inside Yard: open both, then Farrier.
      const yard = s.page.locator('button[aria-controls="nav-group-yard"]');
      if ((await yard.getAttribute('aria-expanded')) !== 'true') await s.click(yard, { dx: 10 });
      const health = s.page.locator('button[aria-controls="nav-sub-health"]');
      if ((await health.getAttribute('aria-expanded')) !== 'true') await s.click(health, { dx: 10 });
      await s.click(s.page.locator('a[href="/health/farrier/"]:visible').first());
      await s.settle(1100);
      await s.label('What\'s due, and what\'s overdue');
      const due = s.page.locator('main a[href^="/health/farrier/add/?horse="]:visible');
      await s.zoom(due.first().locator('xpath=..'), 1.3);
      await s.point(due.first());
      await s.sleep(900);
      await s.point(due.nth(1));
      await s.sleep(900);
      await s.zoom(null);

      await s.label('Every visit and its cost');
      await s.scroll(380);
      await s.sleep(1200);

      await s.label('Vet visits, with the reason and the cost');
      await s.click(s.page.locator('a[href="/health/vet/"]:visible').first());
      await s.settle(1300);
      await s.point(s.page.locator('main tbody tr').first());
      await s.sleep(1400);

      await s.label('Injuries and conditions, followed up');
      await s.click(s.page.locator('a[href^="/health/conditions"]:visible').first());
      await s.settle(1300);
      await s.zoom(s.page.locator('main table').first(), 1.25);
      await s.point(s.page.locator('main tbody tr').first());
      await s.sleep(2000);
      await s.zoom(null);
    },
  },

  // 5. From recording 5: Training (lots, overview, plan, log), then
  // Breeding and a covering recorded.
  training: {
    title: 'Training and breeding',
    start: '/',
    async run(s) {
      await s.label('Horses in lots');
      await sidebar(s, 'manage', '/training/');
      await s.click(anyButton(s, 'Lots', 'main'));
      await s.settle(1300);

      await s.label('The day and the week at a glance');
      await s.click(anyButton(s, 'Overview', 'main'));
      await s.settle(1800);

      await s.label('Plan the week, log the work');
      await s.click(anyButton(s, 'Plan', 'main'));
      await s.settle(1600);
      await s.click(anyButton(s, 'Log', 'main'));
      await s.settle(1600);

      await s.label('Every mare and covering');
      await s.click(s.page.locator('#nav-group-manage a[href*="breeding"]').first());
      await s.settle(1600);

      await s.label('Record a covering');
      await s.click(anyButton(s, /Record Covering/i, 'main'));
      await s.settle(1000);
      await s.zoom('#popup-body', 1.35);
      await s.choose(popup(s, 'select[name="mare"]'), 'Maple');
      await s.type(popup(s, 'input[name="stallion_name"]'), 'Golden Ember');
      await s.click(anyButton(s, 'Today', '#popup-body'));
      await s.click(popup(s, 'button[type="submit"]:not([name])'));
      await s.settle(1300);
      await s.zoom(null);
      await s.sleep(1500);
    },
  },

  // 6. From recording 6: an owner, their invoice made and sent.
  office: {
    title: 'Office',
    start: '/',
    async run(s) {
      await s.label('Owners and what they owe');
      await sidebar(s, 'office', '/owners/');
      await s.click(s.page.locator('main a:visible', { hasText: 'Amy Cole' }).first());
      await s.settle(1300);
      await s.click(s.page.locator('main a:visible', { hasText: 'Raj Patel' }).first());
      await s.settle(1300);

      await s.label('Horses, charges and invoices');
      await s.click(anyButton(s, 'Open full page', 'main'));
      await s.settle(1500);

      await s.label('Made from the month\'s records');
      await s.click(anyButton(s, /Create Invoice/i, 'main'));
      await s.settle(1800);
      await s.scroll(240);
      await s.sleep(1200);

      await s.label('Send it');
      await s.click(s.page.locator('main button[type="submit"]:visible', { hasText: /Create Invoice/i }).first());
      await s.settle(1800);

      await s.label('Emailed to the owner');
      await s.click(anyButton(s, /Send Invoice/i, 'main'));
      await s.settle(900);
      // On the invoice's own page, Send sends at once and says to whom.
      await s.zoom(s.page.locator('main').getByText('Status', { exact: true }).first(), 1.35);
      await s.sleep(2600);
      await s.zoom(null);
    },
  },

  // 7. From recording 7: a charge added for one horse, then the rota.
  charges: {
    title: 'Charges and staff',
    start: '/',
    async run(s) {
      await s.label('Every extra, ready to bill');
      await sidebar(s, 'office', '/billing/charges/');
      await s.sleep(500);
      await s.scroll(300);
      await s.sleep(700);
      await s.scroll(-300);

      await s.label('Charge one horse or many');
      await s.click(anyButton(s, /Add Charge/i, 'main'));
      await s.settle(1200);
      await s.type(s.page.locator('main input[placeholder*="ilter" i]:visible').first(), 'otis');
      await s.click(s.page.locator('main label:visible', { hasText: 'Otis' }).first());
      await s.sleep(600);

      await s.label('It goes on the next invoice');
      await s.choose(s.page.locator('main select[name="charge_type"]').first(), 'other');
      await s.type(s.page.locator('main input[name="description"]').first(), 'Clipping');
      const amount = s.page.locator('main input[name="amount"]').first();
      await s.click(amount);
      await amount.fill('');
      await s.page.keyboard.type('35', { delay: 90 });
      await s.click(s.page.locator('main button[type="submit"]:visible', { hasText: /Add Charge/i }).first());
      await s.settle(1500);

      await s.label('Plan the week\'s rota');
      await sidebar(s, 'office', '/staff/');
      await s.click(anyButton(s, 'Rota', 'main'));
      await s.settle(1300);
      // The rota is as wide as the page: a small zoom keeps the names in view.
      await s.zoom(s.page.locator('main table').first(), 1.12);
      await s.choose(s.page.locator('main tr', { hasText: 'Sam Carter' }).locator('select').first(), 'All day, Hill Farm');
      await s.click(anyButton(s, /Save the rota/i, 'main'));
      await s.settle(1300);
      await s.zoom(null);
      await s.sleep(1200);
    },
  },
};
