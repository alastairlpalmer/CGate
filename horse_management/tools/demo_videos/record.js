// Record one demo video: a real browser does the steps of one scene in the
// demo yard, and ffmpeg records the screen. make.py runs it; see README.md.
//
//   node record.js <scene> <base url> <folder> [--dry]
//
// The browser runs with a window on a virtual screen (Xvfb, DISPLAY), at
// 1152 x 720 CSS pixels drawn at 2x, so the finished video stays sharp when
// it zooms in. --dry runs without a screen and takes a picture at each
// label instead: a quick way to check a scene.
//
// It writes, in <folder>:
//   raw.mkv   the screen, 2880 x 1800, 30 frames a second, no loss
//   log.json  the labels and zoom areas, with their times from the start
//   steps/    with --dry, one picture for each label
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const scenes = require('./scenes.js');

const [, , SCENE, BASE, FOLDER, ...flags] = process.argv;
const DRY = flags.includes('--dry');
const W = 1152;
const H = 720;
const SCALE = 2;
const USER = 'sam';
const PASSWORD = 'DemoYard123!';
// A plain map tile in place of the real map: no real place shows.
const TILE = fs.readFileSync(path.join(__dirname, 'tile.png'));

if (!scenes[SCENE] || !BASE || !FOLDER) {
  console.error(`Usage: node record.js <${Object.keys(scenes).join('|')}> <base url> <folder> [--dry]`);
  process.exit(2);
}
fs.mkdirSync(FOLDER, { recursive: true });

// The pointer that the viewer sees. The real one is not on the screen
// recording, so the page draws its own: an arrow that follows the mouse
// events, and a ring at each press. Its place is kept over page loads.
const POINTER = `(() => {
  if (window.__demoPointer) return;
  window.__demoPointer = true;
  const start = () => {
    const css = document.createElement('style');
    css.textContent = \`
      #demo-pointer { position: fixed; left: 0; top: 0; z-index: 2147483647; pointer-events: none;
        width: 26px; height: 26px; will-change: transform; }
      #demo-pointer svg { width: 26px; height: 26px; overflow: visible;
        filter: drop-shadow(0 2px 3px rgba(0, 0, 0, .35)); }
      #demo-ring { position: fixed; left: 0; top: 0; z-index: 2147483646; pointer-events: none;
        width: 46px; height: 46px; border-radius: 50%; border: 3px solid #A0522D;
        background: rgba(160, 82, 45, .16); opacity: 0; }
      #demo-ring.on { animation: demo-ring .55s ease-out; }
      @keyframes demo-ring { 0% { opacity: .95; scale: .35; } 100% { opacity: 0; scale: 1.45; } }\`;
    document.head.appendChild(css);
    const ring = document.createElement('div');
    ring.id = 'demo-ring';
    const arrow = document.createElement('div');
    arrow.id = 'demo-pointer';
    arrow.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 2.5 20 12l-7 1.6L9.5 21z" fill="#2D2D2D" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.body.append(ring, arrow);
    // A blank page has no sessionStorage: start in the middle there.
    const store = (() => { try { return window.sessionStorage; } catch (e) { return null; } })();
    const at = JSON.parse((store && store.getItem('demo-pointer')) || '{"x": 576, "y": 360}');
    const place = (x, y) => {
      arrow.style.transform = 'translate(' + (x - 4) + 'px,' + (y - 2) + 'px)';
      ring.style.transform = 'translate(' + (x - 23) + 'px,' + (y - 23) + 'px)';
      if (store) store.setItem('demo-pointer', JSON.stringify({ x, y }));
    };
    place(at.x, at.y);
    addEventListener('mousemove', (e) => place(e.clientX, e.clientY), true);
    addEventListener('mousedown', () => { ring.classList.remove('on'); void ring.offsetWidth; ring.classList.add('on'); }, true);
  };
  if (document.body) start(); else addEventListener('DOMContentLoaded', start);
})();`;

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

(async () => {
  // British English: a date box shows 07/12/2026 and dd/mm/yyyy, not the
  // American order. The browser takes this from --lang and LANG.
  const british = { args: ['--lang=en-GB'], env: { ...process.env, LANG: 'en_GB.UTF-8', LANGUAGE: 'en_GB' } };
  const browser = await chromium.launch(DRY ? british : {
    ...british,
    headless: false,
    args: [...british.args, `--force-device-scale-factor=${SCALE}`, '--window-position=0,0', `--window-size=${W},${H + 100}`,
      '--hide-scrollbars', '--disable-features=Translate,DownloadBubble'],
  });
  const where = { locale: 'en-GB', timezoneId: 'Europe/London' };
  const context = await browser.newContext(DRY ? { ...where, viewport: { width: W, height: H }, deviceScaleFactor: 1 } : { ...where, viewport: null });
  await context.route('**/tile.openstreetmap.org/**', (route) => route.fulfill({ status: 200, contentType: 'image/png', body: TILE }));
  await context.addInitScript(POINTER);
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  page.on('response', (r) => { if (r.status() >= 500) errors.push('HTTP ' + r.status() + ' ' + r.url()); });

  // The page must be exactly W x H (1152 x 720). The browser's own bar is above the
  // page, and only the part below it is recorded. The window is 60 pixels
  // taller than the page: the bubble that shows a link's address when the
  // pointer is on it draws there, below the part that is recorded.
  let bar = 0;
  if (!DRY) {
    await page.goto('about:blank');
    const inner = await page.evaluate(() => window.innerHeight);
    bar = H + 100 - inner;
    const cdp = await context.newCDPSession(page);
    const { windowId } = await cdp.send('Browser.getWindowForTarget');
    await cdp.send('Browser.setWindowBounds', { windowId, bounds: { left: 0, top: 0, width: W, height: H + bar + 60 } });
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: SCALE, mobile: false });
    await sleep(300);
    const size = await page.evaluate(() => [window.innerWidth, window.innerHeight, window.devicePixelRatio]);
    if (size[0] !== W || size[1] !== H || size[2] !== SCALE) throw new Error('The page is ' + size.join(' x ') + ', not ' + W + ' x ' + H + ' at 2x.');
  }

  await page.goto(BASE + '/accounts/login/');
  await page.fill('input[name="username"]', USER);
  await page.fill('input[name="password"]', PASSWORD);
  await Promise.all([page.waitForNavigation(), page.click('button[type="submit"]')]);

  // ── What a scene can do ──
  const log = [];
  let t0 = Date.now();
  let at = { x: 576, y: 360 };
  let stepNumber = 0;
  const mark = (entry) => log.push({ t: Date.now() - t0, ...entry });

  // A CSS selector means the first match that a person can see: some pages
  // keep a hidden copy of a part for the phone layout.
  const visible = (target) => (typeof target === 'string' ? page.locator(target).filter({ visible: true }).first() : target);
  // A page can put in a new copy of a part (htmx) while the pointer goes
  // to it: then look for it again, for up to 10 seconds.
  const box = async (target) => {
    const loc = visible(target);
    for (let tries = 0; tries < 20; tries++) {
      await loc.waitFor({ state: 'visible', timeout: 10000 });
      await reveal(loc);
      const b = await loc.boundingBox();
      if (b) return b;
      await sleep(500);
    }
    throw new Error(`No box for ${target}`);
  };
  // Scroll smoothly until the target is on the screen.
  // It scrolls the part of the page that holds the target, not the part
  // under the pointer: a wheel turn over a map zooms the map instead.
  const reveal = async (loc) => {
    for (let i = 0; i < 40; i++) {
      const b = await loc.boundingBox();
      if (!b) return;
      if (b.y >= 80 && b.y + Math.min(b.height, 300) <= H - 40) return;
      const dy = b.y < 80 ? Math.max(-160, b.y - 120) : Math.min(160, b.y + Math.min(b.height, 300) - H + 80);
      const moved = await loc.evaluate((el, by) => {
        for (let node = el.parentElement; node && node !== document.body; node = node.parentElement) {
          const style = getComputedStyle(node);
          if (/(auto|scroll)/.test(style.overflowY) && node.scrollHeight > node.clientHeight) {
            const before = node.scrollTop;
            node.scrollBy(0, by);
            if (node.scrollTop !== before) return true;
          }
        }
        const before = window.scrollY;
        window.scrollBy(0, by);
        return window.scrollY !== before;
      }, dy);
      if (!moved) return;  // At the top or the foot already: nothing more to show.
      await sleep(30);
    }
  };
  const api = {
    page,
    BASE,
    sleep,
    // A label shows at the foot of the video from now until the next one.
    label: async (text) => {
      mark({ type: 'label', text });
      stepNumber += 1;
      if (DRY) await page.screenshot({ path: path.join(FOLDER, 'steps', `${String(stepNumber).padStart(2, '0')}.png`) });
    },
    // Zoom the finished video onto this part of the screen (null: zoom out).
    zoom: async (target, scale = 1.5) => {
      if (!target) { mark({ type: 'zoom', box: null }); return; }
      const b = typeof target === 'object' && 'width' in target ? target : await box(target);
      mark({ type: 'zoom', box: b, scale });
    },
    // Move the pointer to a point, smoothly, in about `ms`.
    moveTo: async (x, y, ms) => {
      const distance = Math.hypot(x - at.x, y - at.y);
      const time = ms || Math.min(900, 260 + distance * 0.7);
      const steps = Math.max(8, Math.round(time / 16));
      const from = { ...at };
      for (let i = 1; i <= steps; i++) {
        const k = ease(i / steps);
        await page.mouse.move(from.x + (x - from.x) * k, from.y + (y - from.y) * k);
        await sleep(12);
      }
      at = { x, y };
    },
    // Point at an element: near the start of its text when it is wide.
    point: async (target, { dx, dy, ms } = {}) => {
      const b = await box(target);
      const x = b.x + (dx !== undefined ? dx : Math.min(b.width / 2, 48));
      const y = b.y + (dy !== undefined ? dy : b.height / 2);
      await api.moveTo(x, y, ms);
      return b;
    },
    click: async (target, options = {}) => {
      await api.point(target, options);
      await sleep(options.before ?? 180);
      await page.mouse.down();
      await sleep(70);
      await page.mouse.up();
      await sleep(options.after ?? 650);
    },
    // Type at a person's pace into a field (it is clicked first).
    type: async (target, text, options = {}) => {
      await api.click(target, { after: 250, ...options });
      await page.keyboard.type(text, { delay: options.delay ?? 75 });
      await sleep(350);
    },
    // A <select>: the pointer goes to it and shows a click, and the choice
    // is made without a real press. A real press opens the browser's own
    // list, which the screen recording shows as an empty grey box.
    choose: async (target, value) => {
      await api.point(target);
      await sleep(180);
      await page.evaluate(() => document.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })));
      const loc = visible(target);
      await loc.focus();
      // By its value, or by the start of its words: "Flu and tetanus" picks
      // "Flu and tetanus (every 12 months)".
      const pick = await loc.evaluate((el, wanted) => {
        const w = String(wanted).toLowerCase();
        const o = [...el.options].find((x) => x.value === wanted) || [...el.options].find((x) => x.text.trim().toLowerCase().startsWith(w));
        return o ? o.value : null;
      }, value);
      if (pick === null) throw new Error(`No option "${value}" in ${await loc.evaluate((el) => el.name)}`);
      await loc.selectOption(pick);
      await sleep(500);
    },
    // Scroll the page smoothly by dy CSS pixels.
    scroll: async (dy, ms = 700) => {
      const steps = Math.max(6, Math.round(ms / 30));
      let done = 0;
      for (let i = 1; i <= steps; i++) {
        const to = Math.round(dy * ease(i / steps));
        await page.mouse.wheel(0, to - done);
        done = to;
        await sleep(25);
      }
      await sleep(200);
    },
    settle: async (ms = 400) => {
      await page.waitForLoadState('networkidle').catch(() => {});
      await sleep(ms);
    },
  };

  const scene = scenes[SCENE];
  await page.goto(BASE + scene.start, { waitUntil: 'networkidle' });
  // A card that offers to install the app is for a browser, not for a demo.
  await page.addStyleTag({ content: '[data-install-card]{display:none!important}' });
  await page.mouse.move(at.x, at.y);
  await sleep(600);

  if (DRY) {
    fs.mkdirSync(path.join(FOLDER, 'steps'), { recursive: true });
    t0 = Date.now();
    await scene.run(api);
  } else {
    const capture = spawn('ffmpeg', [
      '-v', 'error', '-y', '-f', 'x11grab', '-draw_mouse', '0', '-framerate', '30',
      '-video_size', `${W * SCALE}x${H * SCALE}`, '-i', `${process.env.DISPLAY}+0,${bar * SCALE}`,
      '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', '-progress', 'pipe:1', '-stats_period', '0.1',
      path.join(FOLDER, 'raw.mkv'),
    ], { stdio: ['pipe', 'pipe', 'inherit'] });
    // The video starts when ffmpeg takes its first frame: count from there.
    await new Promise((started) => {
      capture.stdout.on('data', (chunk) => {
        const m = /out_time_us=(\d+)/.exec(chunk.toString());
        if (m && started) { t0 = Date.now() - Number(m[1]) / 1000; started(); started = null; }
      });
    });
    await sleep(700);
    await scene.run(api);
    await sleep(1400);
    capture.stdin.write('q');
    await new Promise((done) => capture.on('close', done));
  }
  mark({ type: 'end' });
  fs.writeFileSync(path.join(FOLDER, 'log.json'), JSON.stringify({ scene: SCENE, title: scene.title, log, errors }, null, 2));
  await browser.close();
  if (errors.length) {
    console.error('The app gave errors:\n' + errors.join('\n'));
    process.exit(1);
  }
  console.log(`${SCENE}: ${log.length} marks, ${(log[log.length - 1].t / 1000).toFixed(1)} s`);
})().catch((error) => { console.error(error); process.exit(1); });
