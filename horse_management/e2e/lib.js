// The shared parts of the browser tests. The runner (run.py) gives the
// settings in the environment: see README.md.
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium, devices } = require('playwright');

const need = (name) => {
  if (!process.env[name]) {
    console.error(`${name} is not set. Start the tests with: python e2e/run.py`);
    process.exit(2);
  }
  return process.env[name];
};

// The address of the app that run.py started.
const BASE = need('E2E_BASE');
// The folder for the screenshots.
const OUT = need('E2E_OUT');
// The folder with the files to upload (make_assets.py).
const A = need('E2E_ASSETS');
// The Python that runs manage.py, and the folder of manage.py.
const PYTHON = need('E2E_PYTHON');
const APP = path.resolve(__dirname, '..');

// Ask the database a question, or change it, with a line of Python.
// Returns the last line that the code printed. It uses the same database
// as the app: run.py sets DATABASE_URL for the two of them.
function db(code) {
  const out = execFileSync(PYTHON, ['manage.py', 'shell', '-c', code], { cwd: APP, stdio: ['ignore', 'pipe', 'ignore'] });
  return out.toString().trim().split('\n').pop().trim();
}

// A map tile of one clear pixel.
const PIXEL = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');

// A browser that is signed in. `kind` is 'phone' (iPhone 13) or 'desktop'
// (1440 x 900). `errors` collects each script error, each error line in
// the console and each answer of 500 or more.
async function open(kind, user = 'admin', password = 'AdminPass123!') {
  const browser = await chromium.launch();
  const context = kind === 'phone'
    ? await browser.newContext({ ...devices['iPhone 13'] })
    : await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  // No test needs the internet: each map tile is one clear pixel. The
  // dashboard after sign-in can show a map, so this comes before it.
  await context.route('**/tile.openstreetmap.org/**', (route) => route.fulfill({ status: 200, contentType: 'image/png', body: PIXEL }));
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  page.on('response', (r) => { if (r.status() >= 500) errors.push('HTTP ' + r.status() + ' ' + r.url()); });
  await page.goto(BASE + '/accounts/login/');
  await page.fill('input[name="username"]', user);
  await page.fill('input[name="password"]', password);
  await Promise.all([page.waitForNavigation(), page.click('button[type="submit"]')]);
  return { browser, context, page, errors };
}

// One check. It prints PASS or FAIL and the name; run.py counts the lines.
const results = [];
function check(name, ok, detail) {
  results.push({ name, ok: !!ok, detail });
  console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail !== undefined && !ok ? '  -> ' + String(detail).slice(0, 300) : ''));
}

// The last line of a test. Returns the number of checks that failed.
function summary() {
  const failed = results.filter((r) => !r.ok);
  console.log(`\n${results.length - failed.length} of ${results.length} checks passed.`);
  return failed.length;
}

module.exports = { A, BASE, OUT, db, open, check, summary, results };
