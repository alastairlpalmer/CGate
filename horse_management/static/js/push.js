/* Notifications to this phone (docs/MOBILE_APP_PLAN.md, item D5).
 *
 * The server side is notifications/push.py and push_views.py. The service
 * worker shows a notification when one comes (static/js/app_worker.js).
 * This file is the profile's Notifications tab
 * (templates/account/_profile_body.html):
 *
 * 1. `pushDevice`: turn notifications on and off for the device in the
 *    person's hand, send a test, and list their devices. The browser asks
 *    the person one time; the answer is kept by the browser, not by us.
 *
 *    The states:
 *      checking     not known yet
 *      unsupported  this browser cannot get notifications
 *      install      an iPhone or iPad: the app must be on the Home Screen
 *      update       an installed app on an iPhone older than iOS 16.4
 *      blocked      the person said no; only the device's settings undo it
 *      off          can be turned on
 *      on           the browser has an address and the server knows it
 *
 * 2. `notifChoices`: the "all" boxes at the top of each column of the
 *    table of topics.
 *
 * 3. Sign-out: the server forgets this device.
 *
 * 4. The count on the app's icon: the number of unread notifications.
 */
(function (root) {
    'use strict';

    // The server's public key, as the browser wants it.
    function keyBytes(text) {
        var padded = (text + '===='.slice((text.length % 4) || 4)).replace(/-/g, '+').replace(/_/g, '/');
        var raw = (typeof atob === 'function' ? atob : root.atob)(padded);
        var bytes = new Uint8Array(raw.length);
        for (var i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
        return bytes;
    }

    // What the tab shows for this device.
    //   s.worker      the app's service worker is switched on
    //   s.supported   the browser has the three things push needs
    //   s.platform    'ios', 'android' or 'other'
    //   s.installed   the app is open from its icon
    //   s.permission  'default', 'granted' or 'denied'
    //   s.subscribed  the browser has an address for notifications
    //   s.known       the server has that address for this person
    function deviceState(s) {
        if (!s.worker) return 'unsupported';
        if (!s.supported) {
            // An iPhone gives push to an installed app only.
            if (s.platform === 'ios') return s.installed ? 'update' : 'install';
            return 'unsupported';
        }
        if (s.permission === 'denied') return 'blocked';
        if (s.permission === 'granted' && s.subscribed && s.known) return 'on';
        return 'off';
    }

    // The number in the notification badge, or null if the page has none.
    function unreadIn(doc) {
        var badge = doc.getElementById('notif-count-side') || doc.getElementById('notif-count-phone');
        if (!badge) return null;
        var count = parseInt(badge.textContent, 10);
        return isNaN(count) ? 0 : count;
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { keyBytes: keyBytes, deviceState: deviceState, unreadIn: unreadIn };
        return;
    }

    var doc = root.document;
    var READY_SECONDS = 8;

    // An error with words for the person. Any other error is the
    // browser's, in the browser's words, and is not shown.
    function plain(text) {
        var error = new Error(text);
        error.plain = true;
        return error;
    }

    function words(error, otherwise) {
        return error && error.plain ? error.message : otherwise;
    }

    function workerOn() {
        var meta = doc.querySelector('meta[name="app-worker"]');
        return !!(meta && meta.getAttribute('content'));
    }

    function supported() {
        return !!(root.navigator && 'serviceWorker' in root.navigator && 'PushManager' in root && 'Notification' in root);
    }

    function about() {
        var device = (root.Yardway && root.Yardway.device) || null;
        return {
            worker: workerOn(),
            supported: supported(),
            platform: device ? device.platform(root.navigator) : 'other',
            installed: device ? device.isInstalled(root) : false,
            permission: root.Notification ? root.Notification.permission : 'default',
            subscribed: false,
            known: false,
        };
    }

    // The app's service worker, when it is ready. It is registered when
    // the page has loaded (js/app_install.js); with no worker, `ready`
    // never answers, so this gives up.
    function registration() {
        return Promise.race([
            root.navigator.serviceWorker.ready,
            new Promise(function (resolve, reject) {
                root.setTimeout(function () {
                    reject(plain('The app is not ready. Close it, open it again, then try again.'));
                }, READY_SECONDS * 1000);
            }),
        ]);
    }

    function subscribe(reg, key) {
        var options = { userVisibleOnly: true, applicationServerKey: key };
        return reg.pushManager.subscribe(options).catch(function (err) {
            // An address made for an older key of the app stops a new one.
            return reg.pushManager.getSubscription().then(function (old) {
                if (!old) throw err;
                return old.unsubscribe().then(function () { return reg.pushManager.subscribe(options); });
            });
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
        root.Alpine.data('pushDevice', function () {
            return {
                state: 'checking',
                busy: false,
                message: '',
                error: '',
                devices: [],
                id: null,            // this device in `devices`
                subscription: null,  // the browser's PushSubscription

                init: function () {
                    var stored = this.$root.querySelector('script[type="application/json"]');
                    try { this.devices = stored ? JSON.parse(stored.textContent) : []; } catch (err) { this.devices = []; }
                    this.refresh();
                },

                urls: function () { return this.$root.dataset; },

                refresh: function () {
                    var self = this;
                    var what = about();
                    var first = deviceState(what);
                    if (first !== 'off') { self.state = first; return; }
                    registration().then(function (reg) {
                        return reg.pushManager.getSubscription();
                    }).then(function (subscription) {
                        self.subscription = subscription;
                        if (!subscription) { self.state = 'off'; return null; }
                        what.subscribed = true;
                        return post(self.urls().stateUrl, self.urls().csrf, { endpoint: subscription.endpoint }).then(function (answer) {
                            what.known = !!answer.known;
                            self.devices = answer.devices || [];
                            self.id = answer.id || null;
                            self.state = deviceState(what);
                        });
                    }).catch(function () { self.state = 'off'; });
                },

                say: function (message, error) {
                    this.message = message || '';
                    this.error = error || '';
                },

                turnOn: function () {
                    var self = this;
                    if (self.busy) return;
                    self.busy = true;
                    self.say();
                    // In the tap itself: a phone refuses a question that
                    // comes later than the tap.
                    var asked;
                    try { asked = root.Notification.requestPermission(); } catch (err) { asked = Promise.reject(err); }
                    Promise.resolve(asked).then(function (permission) {
                        permission = permission || root.Notification.permission;
                        if (permission === 'denied') { self.state = 'blocked'; throw plain(''); }
                        if (permission !== 'granted') { throw plain('You did not allow notifications. Select the button again and allow them.'); }
                        return registration();
                    }).then(function (reg) {
                        return subscribe(reg, keyBytes(self.urls().key));
                    }).then(function (subscription) {
                        self.subscription = subscription;
                        return post(self.urls().subscribeUrl, self.urls().csrf, subscription.toJSON());
                    }).then(function (answer) {
                        self.devices = answer.devices || [];
                        self.id = answer.id || null;
                        self.state = 'on';
                        self.say('Notifications are on for this device. Select Send a test to see one.');
                    }).catch(function (err) {
                        self.say('', words(err, 'Notifications did not turn on. Try again.'));
                    }).then(function () { self.busy = false; });
                },

                // The server forgot this device: the browser forgets too.
                _forgetHere: function () {
                    var subscription = this.subscription;
                    this.subscription = null;
                    this.id = null;
                    this.state = deviceState(about());
                    if (subscription) subscription.unsubscribe().catch(function () { /* the server no longer sends */ });
                },

                turnOff: function () {
                    var self = this;
                    if (self.busy) return;
                    self.busy = true;
                    self.say();
                    var endpoint = self.subscription ? self.subscription.endpoint : '';
                    post(self.urls().unsubscribeUrl, self.urls().csrf, { endpoint: endpoint }).then(function (answer) {
                        self.devices = answer.devices || [];
                        self._forgetHere();
                        self.say('Notifications are off for this device.');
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
                        if (id === self.id) self._forgetHere();
                    }).catch(function (err) {
                        self.say('', words(err, 'That did not work. Try again.'));
                    }).then(function () { self.busy = false; });
                },

                test: function () {
                    var self = this;
                    if (self.busy) return;
                    self.busy = true;
                    self.say();
                    var endpoint = self.subscription ? self.subscription.endpoint : '';
                    post(self.urls().testUrl, self.urls().csrf, { endpoint: endpoint }).then(function (answer) {
                        self.devices = answer.devices || self.devices;
                        if (answer.sent) {
                            self.say('Sent. It can take a few seconds to come.');
                        } else if (answer.gone) {
                            self._forgetHere();
                            self.say('', 'This device stopped taking notifications. Turn them on again.');
                        } else {
                            self.say('', 'The test did not go. Try again in a minute.');
                        }
                    }).catch(function (err) {
                        self.say('', words(err, 'That did not work. Try again.'));
                    }).then(function () { self.busy = false; });
                },
            };
        });

        // The table of topics. A box at the top of a column ticks or
        // clears every box below it; it shows a line when some are on.
        root.Alpine.data('notifChoices', function () {
            return {
                init: function () { this.sync(); },

                boxes: function (group, channel) {
                    return this.$root.querySelectorAll(
                        'input[name][data-group="' + group + '"][data-channel="' + channel + '"]');
                },

                setAll: function (group, channel, on) {
                    var boxes = this.boxes(group, channel);
                    for (var i = 0; i < boxes.length; i++) {
                        if (!boxes[i].disabled) boxes[i].checked = on;
                    }
                    this.sync();
                },

                sync: function () {
                    var tops = this.$root.querySelectorAll('input[data-all]');
                    for (var i = 0; i < tops.length; i++) {
                        var boxes = this.boxes(tops[i].getAttribute('data-group'), tops[i].getAttribute('data-channel'));
                        var on = 0;
                        for (var j = 0; j < boxes.length; j++) on += boxes[j].checked ? 1 : 0;
                        tops[i].checked = boxes.length > 0 && on === boxes.length;
                        tops[i].indeterminate = on > 0 && on < boxes.length;
                    }
                },
            };
        });
    });

    // ── Sign-out ──
    // Signing out stops the notifications to this device. The server
    // forgets the device that this sign-in turned on
    // (notifications/signals.py). It does not know a device that an
    // earlier sign-in turned on, so the browser says which device it is
    // before the form goes. With no answer in this time, the form goes.
    var SIGN_OUT_WAIT_MS = 1500;

    doc.addEventListener('submit', function (event) {
        var form = event.target;
        if (!form || !form.hasAttribute || !form.hasAttribute('data-sign-out')) return;
        var url = form.getAttribute('data-forget-url');
        if (!url || !workerOn() || !supported() || root.Notification.permission !== 'granted') return;
        event.preventDefault();
        var gone = false;
        // form.submit() does not come back through this listener.
        function go() { if (!gone) { gone = true; form.submit(); } }
        root.setTimeout(go, SIGN_OUT_WAIT_MS);
        var token = form.querySelector('input[name="csrfmiddlewaretoken"]');
        // With no worker, `ready` does not answer: the timer sends the form.
        root.navigator.serviceWorker.ready.then(function (reg) {
            return reg.pushManager.getSubscription();
        }).then(function (subscription) {
            if (!subscription) return null;
            return post(url, token ? token.value : '', { endpoint: subscription.endpoint });
        }).catch(function () { /* sign out all the same */ }).then(go);
    });

    // ── The count on the app's icon ──
    function showCount() {
        var nav = root.navigator;
        if (!nav || !nav.setAppBadge) return;
        var count = unreadIn(doc);
        if (count === null) return;
        var done = count ? nav.setAppBadge(count) : nav.clearAppBadge();
        if (done && done.catch) done.catch(function () { /* the device has no icon for it */ });
    }

    doc.addEventListener('DOMContentLoaded', showCount);
    // The badges are swapped in out of band (notifications/_badge.html).
    doc.addEventListener('htmx:oobAfterSwap', showCount);
})(typeof window !== 'undefined' ? window : this);
