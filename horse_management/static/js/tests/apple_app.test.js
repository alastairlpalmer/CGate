// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const {
    nativeBridge, applePlugin, startAnswer, sheetAnswer, closedByPerson, tidyDividers,
} = require('../apple_app.js');

const appleSignIn = () => Promise.resolve({ code: 'c' });
const app = (plugins, available = true) => ({
    Capacitor: {
        isNativePlatform: () => true,
        isPluginAvailable: () => available,
        Plugins: plugins,
    },
});

test('nativeBridge: a browser has none', () => {
    assert.equal(nativeBridge({}), null);
    assert.equal(nativeBridge(undefined), null);
    assert.equal(nativeBridge({ Capacitor: { isNativePlatform: () => false } }), null);
    assert.equal(nativeBridge({ Capacitor: { isNativePlatform: () => { throw new Error('x'); } } }), null);
});

test('applePlugin: only an app build with appleSignIn', () => {
    assert.equal(applePlugin({}), null);
    assert.equal(applePlugin(app({})), null);
    // An older build: CgateAuth has the Google sheet only.
    assert.equal(applePlugin(app({ CgateAuth: { signIn: () => null } })), null);
    assert.equal(applePlugin(app({ CgateAuth: { appleSignIn } }, false)), null);
    const plugin = { appleSignIn };
    assert.equal(applePlugin(app({ CgateAuth: plugin })), plugin);
});

test('startAnswer: the nonce, a page on this site, or a failure', () => {
    assert.deepEqual(startAnswer({ nonce: 'n-1' }), { nonce: 'n-1' });
    assert.deepEqual(startAnswer({ redirect: '/accounts/login/' }), { redirect: '/accounts/login/' });
    // Not another site.
    assert.deepEqual(startAnswer({ redirect: 'https://evil.test/' }), { error: 'failed' });
    assert.deepEqual(startAnswer({ nonce: '' }), { error: 'failed' });
    assert.deepEqual(startAnswer(null), { error: 'failed' });
    assert.deepEqual(startAnswer({ nonce: 7 }), { error: 'failed' });
});

test('sheetAnswer: the code, or a failure', () => {
    assert.deepEqual(sheetAnswer({ code: 'c-1' }), { code: 'c-1' });
    assert.deepEqual(sheetAnswer({ code: '' }), { error: 'failed' });
    assert.deepEqual(sheetAnswer(undefined), { error: 'failed' });
    assert.deepEqual(sheetAnswer({ code: 5 }), { error: 'failed' });
});

test('closedByPerson: only the cancelled code', () => {
    assert.equal(closedByPerson({ code: 'cancelled' }), true);
    assert.equal(closedByPerson({ code: 'failed' }), false);
    assert.equal(closedByPerson(null), false);
});

test('tidyDividers: the "or" line goes when every button above it is hidden', () => {
    const group = (...hidden) => ({
        hasAttribute: (name) => name === 'data-provider-buttons',
        children: hidden.map((h) => ({ hidden: h })),
    });
    const line = (above) => ({ previousElementSibling: above, hidden: false });
    const lines = [line(group(true, false)), line(group(true, true)), line(null)];
    tidyDividers({ querySelectorAll: () => lines });
    assert.deepEqual(lines.map((l) => l.hidden), [false, true, false]);
});
