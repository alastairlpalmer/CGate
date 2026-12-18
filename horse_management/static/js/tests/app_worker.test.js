// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { plan, cacheName, PREFIX, notice, windowFor } = require('../app_worker.js');

const ORIGIN = 'https://yard.example';
const CONFIG = {
    version: 'abc12345',
    offline: '/offline/',
    needed: ['/offline/', '/static/css/styles.css?v=abc12345', '/static/fonts/DMSans-Variable.woff2', '/static/icons/icon-192.png'],
    wanted: ['/static/js/htmx.min.js?v=abc12345'],
    staticPrefix: '/static/',
    skip: ['/c-vet/'],
    icon: '/static/icons/icon-192.png',
};
const get = (path, mode) => ({ method: 'GET', url: ORIGIN + path, mode: mode || 'navigate' });

test('a page load goes to the network, with the "No signal" page behind it', () => {
    assert.equal(plan(get('/'), CONFIG, ORIGIN), 'page');
    assert.equal(plan(get('/horses/54/'), CONFIG, ORIGIN), 'page');
    assert.equal(plan(get('/owners/?q=smith'), CONFIG, ORIGIN), 'page');
    assert.equal(plan(get('/accounts/login/'), CONFIG, ORIGIN), 'page');
});

test('a tap inside the app is left to the browser: htmx asks, and the page says "No signal"', () => {
    assert.equal(plan(get('/horses/', 'cors'), CONFIG, ORIGIN), 'network');
    assert.equal(plan(get('/notifications/badge/', 'same-origin'), CONFIG, ORIGIN), 'network');
});

test('a save is never touched', () => {
    for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) {
        assert.equal(plan({ method, url: ORIGIN + '/horses/54/move/', mode: 'navigate' }, CONFIG, ORIGIN), 'network');
        assert.equal(plan({ method, url: ORIGIN + '/horses/54/move/', mode: 'cors' }, CONFIG, ORIGIN), 'network');
    }
});

test('a file of this version is kept on the phone', () => {
    assert.equal(plan(get('/static/js/connection.js?v=abc12345', 'no-cors'), CONFIG, ORIGIN), 'kept');
    assert.equal(plan(get('/static/css/styles.css?v=abc12345', 'no-cors'), CONFIG, ORIGIN), 'kept');
});

test('a font or an icon the "No signal" page needs is kept, with no version in its address', () => {
    assert.equal(plan(get('/static/fonts/DMSans-Variable.woff2', 'cors'), CONFIG, ORIGIN), 'kept');
    assert.equal(plan(get('/static/icons/icon-192.png', 'no-cors'), CONFIG, ORIGIN), 'kept');
});

test('a file of another version, or of none, is not kept', () => {
    // A page that stayed open across a deploy still asks for the old files.
    assert.equal(plan(get('/static/js/connection.js?v=old00000', 'no-cors'), CONFIG, ORIGIN), 'network');
    assert.equal(plan(get('/static/leaflet/images/marker-icon.png', 'no-cors'), CONFIG, ORIGIN), 'network');
});

test('an uploaded photo or document is never kept', () => {
    assert.equal(plan(get('/media/horses/ace.jpg', 'no-cors'), CONFIG, ORIGIN), 'network');
    assert.equal(plan(get('/media/documents/passport.pdf', 'navigate'), CONFIG, ORIGIN), 'page');
});

test('C-vet is left to its own worker', () => {
    assert.equal(plan(get('/c-vet/'), CONFIG, ORIGIN), 'network');
    assert.equal(plan(get('/c-vet/api/yard/', 'cors'), CONFIG, ORIGIN), 'network');
});

test('another site is left alone', () => {
    assert.equal(plan({ method: 'GET', url: 'https://tile.openstreetmap.org/1/1/1.png', mode: 'no-cors' }, CONFIG, ORIGIN), 'network');
    assert.equal(plan({ method: 'GET', url: 'https://accounts.google.com/o/oauth2/auth', mode: 'navigate' }, CONFIG, ORIGIN), 'network');
});

test('the store is named for the version, so a deploy makes a new one', () => {
    assert.equal(cacheName(CONFIG), 'app-shell-abc12345');
    assert.equal(cacheName({ version: 'new' }), PREFIX + 'new');
});

// ── Notifications (notifications/push.py sends them) ──

test('a notification shows its title, its text and the app icon, and keeps its link', () => {
    const what = notice({ title: 'Ida arrived', body: 'At Top Paddock', url: '/notifications/12/open/', tag: 'a1', badge: 3 }, CONFIG);
    assert.equal(what.title, 'Ida arrived');
    assert.deepEqual(what.options, {
        body: 'At Top Paddock', icon: '/static/icons/icon-192.png', data: { url: '/notifications/12/open/' }, tag: 'a1',
    });
    assert.equal(what.count, 3);
});

test('a message that cannot be read still shows a notification', () => {
    // A phone stops the messages of an app that shows nothing for one.
    for (const data of [null, undefined, 'text', 7]) {
        const what = notice(data, CONFIG);
        assert.equal(what.title, 'EquiTab');
        assert.deepEqual(what.options, { body: '', icon: '/static/icons/icon-192.png', data: { url: '/' } });
        assert.equal(what.count, null);
    }
});

test('the link of a notification is a page of this app and nothing else', () => {
    const url = (value) => notice({ title: 'x', url: value }, CONFIG).options.data.url;
    assert.equal(url('/horses/54/'), '/horses/54/');
    assert.equal(url('/?notifications=action'), '/?notifications=action');
    assert.equal(url('https://example.com/'), '/');
    assert.equal(url('//example.com/'), '/');
    assert.equal(url('javascript:alert(1)'), '/');
    assert.equal(url(12), '/');
    assert.equal(url(''), '/');
});

test('the count for the icon: a number sets it, 0 clears it, none leaves it', () => {
    assert.equal(notice({ title: 'x', badge: 0 }, CONFIG).count, 0);
    assert.equal(notice({ title: 'x', badge: 12 }, CONFIG).count, 12);
    assert.equal(notice({ title: 'x' }, CONFIG).count, null);
    assert.equal(notice({ title: 'x', badge: '4' }, CONFIG).count, null);
    assert.equal(notice({ title: 'x', badge: -1 }, CONFIG).count, null);
});

test('a tap uses a window of the app that is open, and not the vet\'s app', () => {
    const at = (...paths) => windowFor(paths.map((path) => ({ url: path.indexOf('http') === 0 ? path : ORIGIN + path })), CONFIG, ORIGIN);
    assert.equal(at('/horses/'), 0);
    assert.equal(at('/c-vet/today/', '/horses/'), 1);
    assert.equal(at('/c-vet/today/'), -1);
    assert.equal(at('https://other.example/horses/'), -1);
    assert.equal(at(), -1);
});
