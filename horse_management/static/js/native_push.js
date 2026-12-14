/* Notifications in the iPhone app, through Apple (docs/TESTFLIGHT_PLAN.md,
 * item N2).
 *
 * Only the iPhone app loads this file (templates/base.html, native_app).
 * In the app, web push does not work: its web view has no service worker.
 * The app's push plugin (@capacitor/push-notifications, ios-app/) gets a
 * token for the phone from Apple, and the server sends to that token
 * (notifications/apns.py).
 *
 * 1. `appPushDevice`: "Notifications on this device" in the profile's
 *    Notifications tab, in the app. The same states, words and buttons as
 *    `pushDevice` (static/js/push.js), with two of its states:
 *      checking    not known yet
 *      update-app  the app is older than this part: it has no push plugin
 *      blocked     the person said no; only the phone's Settings undo it
 *      off         can be turned on
 *      on          the phone has a token and the server knows it
 * 2. A tap on a notification opens its page. The plugin keeps a tap that
 *    came when the app was closed until a page asks for it.
 * 3. Sign-out: the server forgets this phone.
 */
(function (root) {
    'use strict';

    // The page to open for a tap: a path on this site, nothing else.
    function pageFor(action) {
        var notification = action && action.notification;
        var data = notification && notification.data;
        var url = data && typeof data.url === 'string' ? data.url : '';
        if (!/^\/(?![\/\\])/.test(url) || /[\s\\]/.test(url)) return '';
        return url;
    }

    // The state for the plugin's answer about permission ('prompt',
    // 'granted' or 'denied') and whether the server knows the token.
    function stateFor(receive, known) {
        if (receive === 'denied') return 'blocked';
        if (receive === 'granted' && known) return 'on';
        return 'off';
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { pageFor: pageFor, stateFor: stateFor };
        return;
    }

    var doc = root.document;
    // Apple gives the token in a second or two. With no answer in this
    // time, the person is told to try again.
    var TOKEN_SECONDS = 10;

    function plugin() {
        var cap = root.Capacitor;
        if (!cap || typeof cap.isPluginAvailable !== 'function' || !cap.isPluginAvailable('PushNotifications')) return null;
        return (cap.Plugins && cap.Plugins.PushNotifications) || null;
    }

    // An error with words for the person. Any other error is the phone's,
    // in the phone's words, and is not shown.
    function plain(text) {
        var error = new Error(text);
        error.plain = true;
        return error;
    }

    function words(error, otherwise) {
        return error && error.plain ? error.message : otherwise;
    }

    // Apple's token for this phone. register() answers at once; the token
    // comes after it, in an event. The listeners are added first.
    function token(push) {
        return new Promise(function (resolve, reject) {
            var handles = [];
            var done = false;
            function finish(next, value) {
                if (done) return;
                done = true;
                handles.forEach(function (handle) {
                    Promise.resolve(handle).then(function (h) { if (h && h.remove) h.remove(); }).catch(function () {});
                });
                next(value);
            }
            root.setTimeout(function () {
                finish(reject, plain('No answer from Apple. Check the signal, then try again.'));
            }, TOKEN_SECONDS * 1000);
            handles.push(push.addListener('registration', function (answer) {
                var value = String((answer && answer.value) || '');
                if (value) finish(resolve, value);
                else finish(reject, plain('Apple did not give this phone a code for notifications. Try again.'));
            }));
            handles.push(push.addListener('registrationError', function () {
                finish(reject, plain('Apple did not give this phone a code for notifications. Try again.'));
            }));
            Promise.all(handles).then(function () { return push.register(); }).catch(function (err) { finish(reject, err); });
        });
    }

    function post(url, csrf, data) {
        return root.fetch(url, {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
            body: JSON.stringify(data || {}),
        }).then(function (response) {
            return response.json().catch(function () { return {}; }).then(function (body) {
                // A sign-in page (the session ended) is not an answer.
                if (!response.ok || body.ok !== true) {
                    throw plain(body.error || 'The app did not answer. Load the page again, then try again.');
                }
                return body;
            });
        });
    }

    doc.addEventListener('alpine:init', function () {
        root.Alpine.data('appPushDevice', function () {
            return {
                state: 'checking',
                busy: false,
                message: '',
                error: '',
                devices: [],
                id: null,      // this phone in `devices`
                token: '',     // Apple's token for this phone

                init: function () {
                    var stored = this.$root.querySelector('script[type="application/json"]');
                    try { this.devices = stored ? JSON.parse(stored.textContent) : []; } catch (err) { this.devices = []; }
                    this.refresh();
                },

                urls: function () { return this.$root.dataset; },

                refresh: function () {
                    var self = this;
                    var push = plugin();
                    if (!push) { self.state = 'update-app'; return; }
                    Promise.resolve(push.checkPermissions()).then(function (answer) {
                        var receive = answer && answer.receive;
                        if (receive !== 'granted') { self.state = stateFor(receive, false); return null; }
                        return token(push).then(function (value) {
                            self.token = value;
                            return post(self.urls().stateUrl, self.urls().csrf, { token: value });
                        }).then(function (answer) {
                            self.devices = answer.devices || [];
                            self.id = answer.id || null;
                            self.state = stateFor('granted', !!answer.known);
                        });
                    }).catch(function () { self.state = 'off'; });
                },

                say: function (message, error) {
                    this.message = message || '';
                    this.error = error || '';
                },

                turnOn: function () {
                    var self = this;
                    var push = plugin();
                    if (self.busy || !push) return;
                    self.busy = true;
                    self.say();
                    // The phone asks the person one time. After a no, it
                    // answers 'denied' without asking.
                    Promise.resolve(push.requestPermissions()).then(function (answer) {
                        var receive = answer && answer.receive;
                        if (receive === 'denied') { self.state = 'blocked'; throw plain(''); }
                        if (receive !== 'granted') { throw plain('You did not allow notifications. Select the button again and allow them.'); }
                        return token(push);
                    }).then(function (value) {
                        self.token = value;
                        return post(self.urls().subscribeUrl, self.urls().csrf, { token: value });
                    }).then(function (answer) {
                        self.devices = answer.devices || [];
                        self.id = answer.id || null;
                        self.state = 'on';
                        self.say('Notifications are on for this phone. Select Send a test to see one.');
                    }).catch(function (err) {
                        self.say('', words(err, 'Notifications did not turn on. Try again.'));
                    }).then(function () { self.busy = false; });
                },

                turnOff: function () {
                    var self = this;
                    if (self.busy) return;
                    self.busy = true;
                    self.say();
                    post(self.urls().unsubscribeUrl, self.urls().csrf, { token: self.token }).then(function (answer) {
                        self.devices = answer.devices || [];
                        self.id = null;
                        self.state = 'off';
                        self.say('Notifications are off for this phone.');
                    }).catch(function (err) {
                        self.say('', words(err, 'That did not work. Try again.'));
                    }).then(function () { self.busy = false; });
                },

                remove: function (id) {
                    var self = this;
                    if (self.busy) return;
                    self.busy = true;
                    self.say();
                    post(self.urls().unsubscribeUrl, self.urls().csrf, { id: id }).then(function (answer) {
                        self.devices = answer.devices || [];
                        if (id === self.id) { self.id = null; self.state = 'off'; }
                    }).catch(function (err) {
                        self.say('', words(err, 'That did not work. Try again.'));
                    }).then(function () { self.busy = false; });
                },

                test: function () {
                    var self = this;
                    if (self.busy) return;
                    self.busy = true;
                    self.say();
                    post(self.urls().testUrl, self.urls().csrf, { token: self.token }).then(function (answer) {
                        self.devices = answer.devices || self.devices;
                        if (answer.sent) {
                            self.say('Sent. It can take a few seconds to come.');
                        } else if (answer.gone) {
                            self.id = null;
                            self.state = 'off';
                            self.say('', 'This phone stopped taking notifications. Turn them on again.');
                        } else {
                            self.say('', 'The test did not go. Try again in a minute.');
                        }
                    }).catch(function (err) {
                        self.say('', words(err, 'That did not work. Try again.'));
                    }).then(function () { self.busy = false; });
                },
            };
        });
    });

    // ── A tap on a notification ──
    // The plugin forgets the listeners at each page load, so each page
    // adds this one again.
    var push = plugin();
    if (push) {
        Promise.resolve(push.addListener('pushNotificationActionPerformed', function (action) {
            var page = pageFor(action);
            if (page) root.location.assign(page);
        })).catch(function () { /* an older app: a tap opens the app */ });
    }

    // ── Sign-out ──
    // The server forgets the phone that this sign-in turned on
    // (notifications/signals.py). It does not know a phone that an earlier
    // sign-in turned on, so the page says which phone it is before the
    // form goes. With no answer in this time, the form goes.
    var SIGN_OUT_WAIT_MS = 1500;

    doc.addEventListener('submit', function (event) {
        var form = event.target;
        if (!form || !form.hasAttribute || !form.hasAttribute('data-sign-out')) return;
        var url = form.getAttribute('data-forget-url');
        var push = plugin();
        if (!url || !push) return;
        event.preventDefault();
        var gone = false;
        // form.submit() does not come back through this listener.
        function go() { if (!gone) { gone = true; form.submit(); } }
        root.setTimeout(go, SIGN_OUT_WAIT_MS);
        var csrf = form.querySelector('input[name="csrfmiddlewaretoken"]');
        Promise.resolve(push.checkPermissions()).then(function (answer) {
            if (!answer || answer.receive !== 'granted') return null;
            return token(push).then(function (value) {
                return post(url, csrf ? csrf.value : '', { token: value });
            });
        }).catch(function () { /* sign out all the same */ }).then(go);
    });
})(typeof window !== 'undefined' ? window : this);
