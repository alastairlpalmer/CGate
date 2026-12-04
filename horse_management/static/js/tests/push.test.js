// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { keyBytes, deviceState, unreadIn } = require('../push.js');

// A phone that can do everything, and has said nothing yet.
const ready = (changes) => Object.assign({
    worker: true, supported: true, platform: 'android', installed: true,
    permission: 'default', subscribed: false, known: false,
}, changes);

test('a device that can get notifications starts off', () => {
    assert.equal(deviceState(ready()), 'off');
});

test('on needs three things: the person said yes, the browser has an address, the server knows it', () => {
    assert.equal(deviceState(ready({ permission: 'granted', subscribed: true, known: true })), 'on');
    assert.equal(deviceState(ready({ permission: 'granted', subscribed: true, known: false })), 'off');
    assert.equal(deviceState(ready({ permission: 'granted', subscribed: false, known: false })), 'off');
    assert.equal(deviceState(ready({ permission: 'default', subscribed: true, known: true })), 'off');
});

test('after sign-out the server forgot the device: it is off, and can be turned on again', () => {
    assert.equal(deviceState(ready({ permission: 'granted', subscribed: true, known: false })), 'off');
});

test('a person who said no must use the settings of the device', () => {
    assert.equal(deviceState(ready({ permission: 'denied' })), 'blocked');
    assert.equal(deviceState(ready({ permission: 'denied', subscribed: true, known: true })), 'blocked');
});

test('an iPhone gives notifications to the installed app only', () => {
    assert.equal(deviceState(ready({ supported: false, platform: 'ios', installed: false })), 'install');
});

test('an installed app on an old iPhone needs a newer iOS', () => {
    assert.equal(deviceState(ready({ supported: false, platform: 'ios', installed: true })), 'update');
});

test('a browser with no push says so', () => {
    assert.equal(deviceState(ready({ supported: false, platform: 'other' })), 'unsupported');
    assert.equal(deviceState(ready({ supported: false, platform: 'android' })), 'unsupported');
});

test('with the service worker switched off nothing can come', () => {
    assert.equal(deviceState(ready({ worker: false })), 'unsupported');
    assert.equal(deviceState(ready({ worker: false, permission: 'granted', subscribed: true, known: true })), 'unsupported');
});

test('keyBytes: the public key as the 65 bytes the browser wants', () => {
    // An uncompressed point on P-256 is 65 bytes and starts with 4. The
    // text is made here, so this file holds no long random text. 251 and
    // 255 give the two letters that only the URL form of base64 has.
    const point = Buffer.from([4, 251, 255].concat(Array.from({ length: 62 }, (_, i) => (i * 37 + 11) % 256)));
    const text = point.toString('base64url');
    assert.match(text, /-/);
    assert.match(text, /_/);
    const bytes = keyBytes(text);
    assert.equal(bytes.length, 65);
    assert.equal(bytes[0], 4);
    assert.equal(Buffer.from(bytes).toString('base64url'), text);
});

test('keyBytes: text of each length, with - and _', () => {
    for (const text of ['-_-_', 'AAEC', 'AAECAw', 'AAECAwQ']) {
        assert.equal(Buffer.from(keyBytes(text)).toString('base64url'), text);
    }
});

test('unreadIn: the number in the badge', () => {
    const page = (elements) => ({ getElementById: (id) => elements[id] || null });
    assert.equal(unreadIn(page({ 'notif-count-side': { textContent: '7 unread' } })), 7);
    assert.equal(unreadIn(page({ 'notif-count-side': { textContent: '0 unread' } })), 0);
    assert.equal(unreadIn(page({ 'notif-count-phone': { textContent: '99+ unread' } })), 99);
    // Before the first answer the badge is empty.
    assert.equal(unreadIn(page({ 'notif-count-side': { textContent: '' } })), 0);
    // A page with no badge (the sign-in page): leave the icon as it is.
    assert.equal(unreadIn(page({})), null);
});
