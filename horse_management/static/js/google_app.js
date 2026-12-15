/* Sign in with Google in the iPhone app (docs/TESTFLIGHT_PLAN.md, N1).
 *
 * Google refuses its sign-in page inside an app's web view. So in the app,
 * "Sign in with Google" opens the system sign-in sheet through the app's
 * CgateAuth plugin (ios-app/), and the web view is signed in with the
 * one-time code that comes back (core/views/google.py, "The iPhone app"):
 *
 * 1. Make a secret (the verifier) and its SHA-256 hash (the challenge).
 * 2. CgateAuth.signIn({ url, callbackScheme }) opens the sheet at the
 *    form's data-app-start address with the challenge. It resolves with
 *    { url } when the sheet goes to app.cgate.yard://google-sign-in?...,
 *    and rejects with the code 'cancelled' when the person closes it.
 * 3. Post the code (or the error) and the verifier to the form's
 *    data-app-finish address. The server signs the web view in, or shows
 *    the message.
 *
 * A Google button that cannot work in the app is hidden there: the invite
 * and connect buttons, and every button in a build with no CgateAuth.
 * "Sign in with Apple" is in js/apple_app.js.
 * In a browser this script does nothing.
 */
(function (root) {
    'use strict';

    var SCHEME = 'app.cgate.yard';
    var CALLBACK_HOST = 'google-sign-in';
    var PLUGIN = 'CgateAuth';

    // The app's bridge, or null in a browser.
    function nativeBridge(win) {
        var bridge = win && win.Capacitor;
        if (!bridge || typeof bridge.isNativePlatform !== 'function') return null;
        try {
            return bridge.isNativePlatform() ? bridge : null;
        } catch (err) {
            return null;
        }
    }

    // The sign-in sheet plugin, or null: a browser, or a build without it.
    function authPlugin(win) {
        var bridge = nativeBridge(win);
        if (!bridge) return null;
        if (typeof bridge.isPluginAvailable === 'function' && !bridge.isPluginAvailable(PLUGIN)) return null;
        var plugin = bridge.Plugins && bridge.Plugins[PLUGIN];
        return plugin && typeof plugin.signIn === 'function' ? plugin : null;
    }

    function base64url(bytes) {
        var text = '';
        for (var i = 0; i < bytes.length; i++) text += String.fromCharCode(bytes[i]);
        return btoa(text).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    }

    // 32 random bytes: 43 characters, as RFC 7636 asks.
    function newVerifier(cryptoApi) {
        var bytes = new Uint8Array(32);
        cryptoApi.getRandomValues(bytes);
        return base64url(bytes);
    }

    function challengeOf(verifier, cryptoApi) {
        return cryptoApi.subtle.digest('SHA-256', new TextEncoder().encode(verifier))
            .then(function (hash) { return base64url(new Uint8Array(hash)); });
    }

    // The code or the error in the address that closed the sheet.
    function resultOf(address) {
        var url;
        try {
            url = new URL(address);
        } catch (err) {
            return { error: 'failed' };
        }
        if (url.protocol !== SCHEME + ':' || url.hostname !== CALLBACK_HOST) return { error: 'failed' };
        var code = url.searchParams.get('code') || '';
        var error = url.searchParams.get('error') || '';
        if (code) return { code: code };
        return { error: error || 'failed' };
    }

    // The person closed the sheet: stay on the page, with no message.
    function closedByPerson(error) {
        return !!error && error.code === 'cancelled';
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = {
            nativeBridge: nativeBridge, authPlugin: authPlugin, newVerifier: newVerifier,
            challengeOf: challengeOf, resultOf: resultOf, closedByPerson: closedByPerson,
            SCHEME: SCHEME,
        };
        return;
    }

    // Once a page: htmx can put this script in place again.
    if (root.cgateGoogleApp) return;
    root.cgateGoogleApp = true;

    var doc = root.document;

    function post(form, fields) {
        var out = doc.createElement('form');
        out.method = 'post';
        out.action = form.getAttribute('data-app-finish');
        out.hidden = true;
        var token = form.querySelector('input[name="csrfmiddlewaretoken"]');
        var next = form.querySelector('input[name="next"]');
        fields.csrfmiddlewaretoken = token ? token.value : '';
        fields.next = next ? next.value : '';
        Object.keys(fields).forEach(function (name) {
            var input = doc.createElement('input');
            input.type = 'hidden';
            input.name = name;
            input.value = fields[name] || '';
            out.appendChild(input);
        });
        doc.body.appendChild(out);
        out.submit();
    }

    function signIn(form, plugin) {
        var cryptoApi = root.crypto;
        var verifier = newVerifier(cryptoApi);
        return challengeOf(verifier, cryptoApi).then(function (challenge) {
            var start = new URL(form.getAttribute('data-app-start'), root.location.href);
            start.searchParams.set('challenge', challenge);
            return plugin.signIn({ url: start.href, callbackScheme: SCHEME });
        }).then(function (answer) {
            var result = resultOf(answer && answer.url);
            post(form, { code: result.code, error: result.error, verifier: verifier });
        }, function (error) {
            if (closedByPerson(error)) return;
            post(form, { error: 'failed' });
        });
    }

    // In the app: hide each Google button that cannot work there.
    function prepare(scope) {
        if (!nativeBridge(root) || !scope || !scope.querySelectorAll) return;
        var plugin = authPlugin(root);
        scope.querySelectorAll('form[data-google-start]').forEach(function (form) {
            var mode = form.querySelector('input[name="mode"]');
            var works = plugin && mode && mode.value === 'login' && form.hasAttribute('data-app-start');
            if (works) return;
            var block = form.closest('[data-google-sign-in]') || form;
            block.hidden = true;
        });
        // The "or" line under the buttons: hidden when every button in its
        // group is hidden (the same in js/apple_app.js).
        doc.querySelectorAll('[data-provider-divider]').forEach(function (line) {
            var group = line.previousElementSibling;
            if (!group || !group.hasAttribute('data-provider-buttons')) return;
            var shown = Array.prototype.some.call(group.children, function (el) { return !el.hidden; });
            line.hidden = !shown;
        });
    }

    doc.addEventListener('submit', function (event) {
        var form = event.target;
        if (!form || !form.matches || !form.matches('form[data-google-start][data-app-start]')) return;
        var plugin = authPlugin(root);
        if (!plugin) return;
        event.preventDefault();
        if (form.getAttribute('aria-busy') === 'true') return;  // a second tap while the sheet opens
        form.setAttribute('aria-busy', 'true');
        signIn(form, plugin).then(function () { form.removeAttribute('aria-busy'); });
    });

    if (doc.readyState === 'loading') {
        doc.addEventListener('DOMContentLoaded', function () { prepare(doc); });
    } else {
        prepare(doc);
    }
    // A page that htmx put in place.
    doc.addEventListener('htmx:load', function (event) { prepare(event.target); });
})(typeof window !== 'undefined' ? window : this);
