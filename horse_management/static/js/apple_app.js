/* Sign in with Apple in the iPhone app (docs/APPLE_SIGN_IN.md).
 *
 * In a browser, an Apple form posts to the server, which sends the browser
 * to Apple's page. This script does nothing there.
 *
 * In the app, the form opens Apple's own sheet (Face ID) through the
 * app's CgateAuth plugin (ios-app/) in place of Apple's page:
 *
 * 1. Post the form to its data-app-start address with fetch(). The server
 *    keeps a new attempt in the session and answers { nonce }, or
 *    { redirect } when the attempt cannot start (that page says why).
 * 2. CgateAuth.appleSignIn({ nonce }) shows the sheet. It resolves with
 *    { code }, and rejects with the code 'cancelled' when the person
 *    closes the sheet.
 * 3. Post the code (or the error) to the form's data-app-finish address.
 *    The server signs the web view in, links the Apple ID, or shows the
 *    message.
 *
 * An Apple button in an app build that has no appleSignIn is hidden.
 */
(function (root) {
    'use strict';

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

    // The plugin with Apple's sheet, or null: a browser, or an older build.
    function applePlugin(win) {
        var bridge = nativeBridge(win);
        if (!bridge) return null;
        if (typeof bridge.isPluginAvailable === 'function' && !bridge.isPluginAvailable(PLUGIN)) return null;
        var plugin = bridge.Plugins && bridge.Plugins[PLUGIN];
        return plugin && typeof plugin.appleSignIn === 'function' ? plugin : null;
    }

    // The server's answer to step 1: { nonce }, { redirect } or { error }.
    function startAnswer(data) {
        if (data && typeof data.redirect === 'string' && data.redirect.charAt(0) === '/') {
            return { redirect: data.redirect };
        }
        if (data && typeof data.nonce === 'string' && data.nonce) return { nonce: data.nonce };
        return { error: 'failed' };
    }

    // The sheet's answer: { code } or { error }.
    function sheetAnswer(answer) {
        var code = answer && typeof answer.code === 'string' ? answer.code : '';
        return code ? { code: code } : { error: 'failed' };
    }

    // The person closed the sheet.
    function closedByPerson(error) {
        return !!error && error.code === 'cancelled';
    }

    // The "or" line under a group of sign-in buttons: hidden when every
    // button in the group is hidden.
    function tidyDividers(scope) {
        scope.querySelectorAll('[data-provider-divider]').forEach(function (line) {
            var group = line.previousElementSibling;
            if (!group || !group.hasAttribute('data-provider-buttons')) return;
            var shown = Array.prototype.some.call(group.children, function (el) { return !el.hidden; });
            line.hidden = !shown;
        });
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = {
            nativeBridge: nativeBridge, applePlugin: applePlugin, startAnswer: startAnswer,
            sheetAnswer: sheetAnswer, closedByPerson: closedByPerson, tidyDividers: tidyDividers,
        };
        return;
    }

    // Once a page: htmx can put this script in place again.
    if (root.cgateAppleApp) return;
    root.cgateAppleApp = true;

    var doc = root.document;

    function post(form, fields) {
        var out = doc.createElement('form');
        out.method = 'post';
        out.action = form.getAttribute('data-app-finish');
        out.hidden = true;
        var token = form.querySelector('input[name="csrfmiddlewaretoken"]');
        fields.csrfmiddlewaretoken = token ? token.value : '';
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
        return root.fetch(form.getAttribute('data-app-start'), {
            method: 'POST',
            body: new root.FormData(form),
            credentials: 'same-origin',
            headers: { 'Accept': 'application/json' },
        }).then(function (response) {
            return response.ok ? response.json() : null;
        }).then(startAnswer, function () {
            return { error: 'failed' };
        }).then(function (start) {
            if (start.redirect) {
                root.location.assign(start.redirect);
                return null;
            }
            if (start.error) {
                post(form, { error: start.error });
                return null;
            }
            return plugin.appleSignIn({ nonce: start.nonce }).then(function (answer) {
                var result = sheetAnswer(answer);
                post(form, { code: result.code, error: result.error });
            }, function (error) {
                // Cancelled: the server ends the attempt and says so.
                post(form, { error: closedByPerson(error) ? 'cancelled' : 'failed' });
            });
        });
    }

    // In the app: hide each Apple button that cannot work there.
    function prepare(scope) {
        if (!nativeBridge(root) || !scope || !scope.querySelectorAll) return;
        if (!applePlugin(root)) {
            scope.querySelectorAll('form[data-apple-start]').forEach(function (form) {
                var block = form.closest('[data-apple-sign-in]') || form;
                block.hidden = true;
            });
        }
        tidyDividers(doc);
    }

    doc.addEventListener('submit', function (event) {
        var form = event.target;
        if (!form || !form.matches || !form.matches('form[data-apple-start]')) return;
        if (!nativeBridge(root)) return;  // a browser: the form goes to Apple
        event.preventDefault();
        var plugin = applePlugin(root);
        if (!plugin) return;
        if (form.getAttribute('aria-busy') === 'true') return;  // a second tap while the sheet opens
        form.setAttribute('aria-busy', 'true');
        signIn(form, plugin).then(function () { form.removeAttribute('aria-busy'); }, function () {
            form.removeAttribute('aria-busy');
        });
    });

    if (doc.readyState === 'loading') {
        doc.addEventListener('DOMContentLoaded', function () { prepare(doc); });
    } else {
        prepare(doc);
    }
    // A page that htmx put in place.
    doc.addEventListener('htmx:load', function (event) { prepare(event.target); });
})(typeof window !== 'undefined' ? window : this);
