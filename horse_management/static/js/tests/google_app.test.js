// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { webcrypto } = require('node:crypto');
const {
    nativeBridge, authPlugin, newVerifier, challengeOf, resultOf, closedByPerson, SCHEME,
} = require('../google_app.js');

const signIn = () => Promise.resolve({ url: '' });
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
    // Capacitor's script on the web, not in the app.
    assert.equal(nativeBridge({ Capacitor: { isNativePlatform: () => false } }), null);
    assert.equal(nativeBridge({ Capacitor: { isNativePlatform: () => { throw new Error('x'); } } }), null);
});

test('nativeBridge: the app has one', () => {
    assert.ok(nativeBridge(app({})));
});

test('authPlugin: only an app build with CgateAuth', () => {
    assert.equal(authPlugin({}), null);
    assert.equal(authPlugin(app({})), null);                                    // an older build
    assert.equal(authPlugin(app({ CgateAuth: { signIn } }, false)), null);      // not available
    assert.equal(authPlugin(app({ CgateAuth: {} })), null);                     // no signIn
    assert.equal(typeof authPlugin(app({ CgateAuth: { signIn } })).signIn, 'function');
});

test('newVerifier: 43 characters for RFC 7636, a new one each time', () => {
    const one = newVerifier(webcrypto);
    assert.match(one, /^[A-Za-z0-9_-]{43}$/);
    assert.notEqual(newVerifier(webcrypto), one);
});

test('challengeOf: the S256 example of RFC 7636', async () => {
    assert.equal(
        await challengeOf('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk', webcrypto),
        'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM',
    );
});

test('resultOf: the code or the error from the app address', () => {
    assert.equal(SCHEME, 'app.cgate.yard');
    assert.deepEqual(resultOf('app.cgate.yard://google-sign-in?code=abc%3Adef'), { code: 'abc:def' });
    assert.deepEqual(resultOf('app.cgate.yard://google-sign-in?error=refused'), { error: 'refused' });
    assert.deepEqual(resultOf('app.cgate.yard://google-sign-in'), { error: 'failed' });
});

test('resultOf: any other address fails', () => {
    for (const address of [
        undefined, '', 'not a url', 'https://evil.example/google-sign-in?code=x',
        'app.cgate.yard://elsewhere?code=x', 'other.app://google-sign-in?code=x',
    ]) {
        assert.deepEqual(resultOf(address), { error: 'failed' }, String(address));
    }
});

test('closedByPerson: only the plugin\'s cancelled code', () => {
    assert.equal(closedByPerson({ code: 'cancelled' }), true);
    assert.equal(closedByPerson({ code: 'failed' }), false);
    assert.equal(closedByPerson(new Error('boom')), false);
    assert.equal(closedByPerson(undefined), false);
});
