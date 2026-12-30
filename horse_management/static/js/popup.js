/* Shared pop-up sheet (templates/includes/_popup_sheet.html).
 *
 * A trigger is any element with `data-popup-title` that issues an htmx
 * request into #popup-body. This script:
 *   - opens the sheet (with a skeleton) when such a request starts,
 *   - moves focus in on load and back to the trigger on close,
 *   - asks before discarding unsaved edits,
 *   - closes and refreshes #main-content in place when a form answers
 *     204 + `HX-Trigger: popup:saved`, so the page shows the saved data
 *     and the Django message toast without a navigation,
 *   - refreshes #main-content and stays open when an answer has
 *     `HX-Trigger: popup:changed` (a save whose answer is the next view),
 *   - pushes one history entry while open so the phone's Back button
 *     closes the sheet instead of leaving the page,
 *   - owns the `confirm` store (includes/_confirm_sheet.html): a styled
 *     Yes/No dialog used for every hx-confirm in the app and for the
 *     sheet's own "discard changes?" question.
 */
(function () {
    'use strict';

    // ── Confirm dialog ──
    // ask() resolves true/false. The action button's label is taken from
    // opts.label, else from the question's leading verb ("Delete …?" →
    // "Delete"); destructive verbs turn it red.
    var DANGER_VERBS = /^(delete|remove|archive|deactivate|disconnect|discard)\b/i;
    var VERBS = /^(delete|remove|archive|restore|deactivate|disconnect|discard|email|send|confirm|cancel|move|depart)\b/i;

    document.addEventListener('alpine:init', function () {
        Alpine.store('confirm', {
            open: false,
            text: '',
            label: 'Confirm',
            danger: false,
            _resolve: null,
            _returnTo: null,

            ask: function (opts) {
                var self = this;
                var text = (opts && opts.text) || 'Are you sure?';
                var verb = text.match(VERBS);
                this.text = text;
                this.label = (opts && opts.label) || (verb ? verb[0].charAt(0).toUpperCase() + verb[0].slice(1) : 'Confirm');
                this.danger = (opts && opts.danger !== undefined) ? !!opts.danger : DANGER_VERBS.test(text);
                this._returnTo = document.activeElement;
                this.open = true;
                Alpine.nextTick(function () {
                    var panel = document.getElementById('confirm-panel');
                    var cancel = panel && panel.querySelector('button');
                    (cancel || panel) && (cancel || panel).focus({ preventScroll: true });
                });
                return new Promise(function (resolve) { self._resolve = resolve; });
            },

            decide: function (ok) {
                if (!this.open) { return; }
                this.open = false;
                var resolve = this._resolve;
                var back = this._returnTo;
                this._resolve = null;
                this._returnTo = null;
                if (back && document.body.contains(back)) { back.focus({ preventScroll: true }); }
                if (resolve) { resolve(!!ok); }
            }
        });

        Alpine.store('popup', {
            open: false,
            title: '',
            dirty: false,
            accent: false,  // outlined panel (trigger has data-popup-accent)
            opener: null,   // the trigger element, for focus return + abort
            href: '',       // full-page fallback URL, shown if the load fails
            flashId: '',    // id of the row the trigger sat in, flashed after a save
            stepAt: 0, stepCount: 0, prevName: '', nextName: '',

            // The arrows (setSteps): -1 before, 1 after.
            step: function (d) {
                var row = steps[this.stepAt - 1 + d];
                if (!row || stepping || !document.body.contains(row)) { return; }
                var go = function () { stepping = row; stepFocus = document.activeElement; row.click(); };
                if (!this.dirty) { return go(); }
                Alpine.store('confirm').ask({ text: 'Discard your changes?', label: 'Discard', danger: true })
                    .then(function (ok) { if (ok) { go(); } });
            },

            show: function (title, opener) {
                this.title = title || '';
                this.opener = opener || null;
                this.href = (opener && opener.getAttribute('href')) || '';
                this.accent = !!(opener && opener.dataset && opener.dataset.popupAccent !== undefined);
                // Remember which row the sheet was opened from, so the page
                // can point at what changed once it refreshes (UI audit 3.10).
                var anchor = opener && opener.closest ? opener.closest('[id]') : null;
                this.flashId = (anchor && anchor.id !== 'main-content' && anchor.id !== 'popup-body') ? anchor.id : '';
                this.dirty = false;
                setSteps(this, opener);
                this.open = true;
                document.documentElement.classList.add('overflow-hidden');
                // One history entry so the phone's Back button closes the
                // sheet (see the popstate handler below) instead of leaving.
                try { history.pushState({ yardwayPopup: true }, '', location.href); } catch (err) { /* ignore */ }
                // The panel is display:none until Alpine applies x-show
                Alpine.nextTick(function () {
                    var panel = document.getElementById('popup-panel');
                    if (panel) { panel.focus({ preventScroll: true }); }
                });
            },

            // force=true skips the unsaved-changes check (used after a save).
            // fromHistory=true means Back already popped our entry.
            close: function (force, fromHistory) {
                if (!this.open) { return; }
                var self = this;
                // A save failed: js/drafts.js keeps the entries and offers
                // them on the page, so there is nothing to discard.
                var failed = popupBody() && popupBody().querySelector('[data-save-error="kept"]');
                var kept = !force && failed && window.Yardway.keepEntries &&
                    window.Yardway.keepEntries(popupBody().querySelector('form'), failed.hasAttribute('data-not-sent'));
                if (this.dirty && !force && !kept) {
                    Alpine.store('confirm').ask({ text: 'Discard your changes?', label: 'Discard', danger: true })
                        .then(function (ok) {
                            if (ok) {
                                self.close(true, fromHistory);
                            } else if (fromHistory) {
                                // Back was pressed and refused: restore our entry
                                try { history.pushState({ yardwayPopup: true }, '', location.href); } catch (err) { /* ignore */ }
                            }
                        });
                    return;
                }
                var opener = this.opener;
                if (opener && window.htmx) { htmx.trigger(opener, 'htmx:abort'); }
                this.open = false;
                this.dirty = false;
                this.accent = false;
                this.opener = null;
                setSteps(this, null);
                document.documentElement.classList.remove('overflow-hidden');
                var body = document.getElementById('popup-body');
                if (body) { body.innerHTML = ''; }
                if (opener && document.body.contains(opener)) {
                    opener.focus({ preventScroll: true });
                }
                if (!fromHistory && history.state && history.state.yardwayPopup) {
                    popping = true;
                    history.back();
                }
                // Did the save arrive? Show the page as it is now.
                if (kept) {
                    var look = function () { refreshMain('', { quiet: true }); };
                    if (navigator.onLine === false) { window.addEventListener('online', look, { once: true }); }
                    else { look(); }
                }
            }
        });
    });

    // ── Back button ──
    // Capture-phase so this runs before htmx's own popstate handler, which
    // would otherwise restore the previous page from its history cache.
    var popping = false;
    window.addEventListener('popstate', function (e) {
        var s = store();
        var onPopupEntry = e.state && e.state.yardwayPopup;
        if (popping) {
            // Our own history.back() after an X/backdrop close
            popping = false;
            e.stopImmediatePropagation();
            return;
        }
        if (s && s.open && !onPopupEntry) {
            // Back pressed while the sheet is open: close it, stay on the page
            e.stopImmediatePropagation();
            s.close(false, true);
            return;
        }
        if (onPopupEntry && !(s && s.open)) {
            // Landed on a stale sheet entry (e.g. Back after a boosted
            // navigation left the sheet behind): skip over it
            e.stopImmediatePropagation();
            history.back();
        }
    }, true);

    // ── Styled confirm for every hx-confirm ──
    document.body.addEventListener('htmx:confirm', function (e) {
        if (!e.detail.question) { return; }
        var elt = e.detail.elt || e.target;
        var data = (elt && elt.dataset) || {};
        e.preventDefault();
        Alpine.store('confirm').ask({
            text: e.detail.question,
            label: data.confirmLabel,
            danger: data.confirmDanger !== undefined ? data.confirmDanger !== 'false' : undefined
        }).then(function (ok) {
            if (!ok) { return; }
            // Now the request really goes: spin the button that asked
            var btn = elt && (elt.matches('button') ? elt : elt.querySelector('button[type="submit"]'));
            if (btn) { btn.classList.add('btn-loading'); btn.disabled = true; }
            e.detail.issueRequest(true);
        });
    });

    function store() { return window.Alpine ? Alpine.store('popup') : null; }

    // Previous and next (docs/HORSE_POPUP_PLAN.md 5): the links of the
    // trigger's list, in page order.
    var steps = [], stepping = null, stepFocus = null;
    function setSteps(s, opener) {
        var list = opener && opener.closest && opener.closest('[data-popup-steps]');
        steps = list ? Array.prototype.filter.call(list.querySelectorAll('[data-popup-step]'),
            function (el) { return el.offsetParent || el === opener; }) : [];
        var at = steps.indexOf(opener);
        s.stepCount = at < 0 || steps.length < 2 ? 0 : steps.length;
        s.stepAt = at + 1;
        s.prevName = (steps[at - 1] || { dataset: {} }).dataset.popupTitle || '';
        s.nextName = (steps[at + 1] || { dataset: {} }).dataset.popupTitle || '';
    }
    function popupBody() { return document.getElementById('popup-body'); }

    function isPopupTarget(target) {
        return target && target.id === 'popup-body';
    }

    function showSkeleton() {
        var body = popupBody();
        var tpl = document.getElementById('popup-skeleton');
        if (!body) { return; }
        body.innerHTML = '';
        if (tpl) { body.appendChild(tpl.content.cloneNode(true)); }
    }

    function showLoadError(detail) {
        var body = popupBody();
        var s = store();
        if (!body) { return; }
        body.classList.remove('popup-busy');
        var link = s && s.href
            ? ' <a href="' + s.href + '" class="link">Open the full page instead.</a>'
            : '';
        body.innerHTML =
            '<div class="px-4 py-3 text-sm text-charcoal-light" role="alert">' +
            'That didn’t load. Check your signal and try again.' + link + '</div>';
        // Ask for the same view again, in this sheet.
        var config = detail.requestConfig;
        if (!config || config.verb !== 'get' || !window.htmx) { return; }
        var button = document.createElement('button');
        button.type = 'button';
        button.className = 'btn-secondary mt-3 block';
        button.textContent = 'Try again';
        button.setAttribute('hx-get', detail.pathInfo ? detail.pathInfo.finalRequestPath : config.path);
        button.setAttribute('hx-target', '#popup-body');
        button.setAttribute('hx-select', 'unset');
        button.setAttribute('hx-swap', 'innerHTML');
        button.setAttribute('hx-push-url', 'false');
        button.setAttribute('data-popup-title', s ? s.title : '');
        body.firstChild.appendChild(button);
        window.htmx.process(button);
    }

    // A save that failed. The form stays, with what the person typed, and
    // the reason goes above it. Before, the form was replaced by "That
    // didn't load", and a record typed in a field with no signal was lost
    // (docs/MOBILE_APP_PLAN.md, item A3). Save stays active: base.html
    // frees the button when the request ends.
    function showSaveError(kind, status, notSent) {
        var body = popupBody();
        if (!body) { return; }
        body.classList.remove('popup-busy');
        var old = body.querySelector('[data-save-error]');
        if (old) { old.remove(); }
        var text;
        var form = body.querySelector('form');
        var kept = false;
        if (notSent) {
            kept = true;
            text = 'Not saved. There is no signal. Your entries are still here. Save again when the signal is back.';
        } else if (kind === 'htmx:sendError' || kind === 'htmx:timeout') {
            // The save can have arrived: a second one can make the record
            // two times. js/drafts.js keeps the entries when this closes.
            kept = !!(window.Yardway.canKeepEntries && window.Yardway.canKeepEntries(form));
            text = (kind === 'htmx:timeout' ? 'No answer from the server. ' : 'The signal stopped. ') +
                'We do not know if this is saved. ' + (kept
                    ? 'Close this form and look at the page. We keep your entries, so you can open the form again.'
                    : 'Your entries are still here. Check before you save it again.');
        } else if (status === 403) {
            text = 'Not saved. Your role does not have access to do this.';
        } else if (status === 413) {
            text = 'Not saved. The file is too large.';
        } else {
            text = 'Not saved. The fault is on our side. Your entries are still here. Try again.';
        }
        var box = document.createElement('div');
        box.className = 'alert-error popup-save-error';
        box.setAttribute('role', 'alert');
        box.setAttribute('data-save-error', kept ? 'kept' : '');
        if (notSent) { box.setAttribute('data-not-sent', ''); }
        box.setAttribute('tabindex', '-1');
        box.textContent = text;
        body.insertBefore(box, body.firstChild);
        // The sheet may be scrolled to its foot, where Save is.
        if (box.scrollIntoView) { box.scrollIntoView({ block: 'nearest' }); }
        box.focus({ preventScroll: true });
    }

    // A boosted navigation (e.g. the "full edit page" link inside a form)
    // has left the page: close the sheet once the new page has landed.
    // (Closing on request start would remove the link mid-request.)
    document.body.addEventListener('htmx:afterSwap', function (e) {
        if (!e.detail.boosted) { return; }
        // A form of a page in the sheet (.popup-page) is sent by hx-boost
        // and answers in the sheet: that is not a new page.
        if (isPopupTarget(e.detail.target)) { return; }
        var s = store();
        if (s && s.open) { s.close(true); }
    });

    // Open on request start.
    document.body.addEventListener('htmx:beforeRequest', function (e) {
        var elt = e.detail.elt;
        if (!elt || !elt.dataset || elt.dataset.popupTitle === undefined) { return; }
        if (!isPopupTarget(e.detail.target)) { return; }
        var s = store();
        if (!s) { return; }
        if (s.open && (elt.closest('#popup-body') || elt === stepping)) {
            // A trigger inside the sheet (a quick-view action) loads the
            // next step into the same sheet. Keep the original opener and
            // history entry — focus still returns to where the user
            // started — and leave the current content up (dimmed) until
            // the swap lands, so the element issuing the request stays in
            // the DOM for the whole round trip.
            s.title = elt.dataset.popupTitle;
            s.dirty = false;
            // A step: close returns focus to its row. An action: no arrows.
            if (elt === stepping) { s.opener = elt; s.href = elt.getAttribute('href') || ''; }
            setSteps(s, elt === stepping ? elt : null);
            var body = popupBody();
            if (body) { body.classList.add('popup-busy'); }
            return;
        }
        showSkeleton();
        s.show(elt.dataset.popupTitle, elt);
    });

    // A form landed in the sheet. A fresh form (GET) starts clean; a form
    // re-rendered with errors after a POST still holds the user's edits,
    // so it stays dirty and closing it still asks first. Focus moves to
    // the first field on wide screens (on phones a text field would pop
    // the keyboard over the sheet, so the panel keeps focus).
    document.body.addEventListener('htmx:afterSwap', function (e) {
        if (!isPopupTarget(e.detail.target)) { return; }
        e.detail.target.classList.remove('popup-busy');
        var s = store();
        var verb = e.detail.requestConfig && e.detail.requestConfig.verb;
        var fresh = !!e.detail.target.querySelector('[data-popup-fresh]');
        if (s) { s.dirty = !!verb && verb !== 'get' && !fresh; }
        // A new view starts at its top. A trigger inside the sheet (the
        // stable panel's "Bring a horse from another location") swaps the
        // next view into the same body, and the body kept the scroll of
        // the view before it: on a phone the new form opened half way down.
        if (!verb || verb === 'get' || fresh) { e.detail.target.scrollTop = 0; }
        // After a step, focus stays on the arrow.
        if (stepping) {
            var f = stepFocus;
            stepping = stepFocus = null;
            (f && !f.disabled && document.body.contains(f) ? f : document.getElementById('popup-panel')).focus({ preventScroll: true });
            return;
        }
        // A form back with errors: put the user on the first field in
        // error, at every width, so they hear and see what to fix (on
        // phones focus used to drop to the page body).
        var invalid = e.detail.target.querySelector('[aria-invalid="true"]');
        if (invalid) {
            // To the middle of the sheet: focus() alone stops as soon as the
            // edge of the box shows, and on a phone the box and its message
            // stayed below the foot of the sheet.
            invalid.focus({ preventScroll: true });
            invalid.scrollIntoView({ block: 'center' });
            return;
        }
        if (!window.matchMedia('(min-width: 640px)').matches) {
            var panel = document.getElementById('popup-panel');
            if (panel) { panel.focus({ preventScroll: true }); }
            return;
        }
        var first = e.detail.target.querySelector(
            'input:not([type="hidden"]):not([disabled]), select:not([disabled]), textarea:not([disabled])'
        );
        if (first) { first.focus({ preventScroll: true }); }
    });

    // A page with a form in the sheet (.popup-page, core.middleware
    // .PopupPageMiddleware). Cancel in its footer closes the sheet. Any
    // other plain link opens its page in the browser: left to hx-boost,
    // it would load that page into the sheet.
    document.addEventListener('click', function (e) {
        var link = e.target.closest ? e.target.closest('a[href]') : null;
        if (!link || !link.closest('.popup-page')) { return; }
        if (link.hasAttribute('hx-get') || link.hasAttribute('hx-post')) { return; }
        if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) { return; }
        e.stopPropagation();
        var s = store();
        if (link.closest('.form-footer') && /^(cancel|back|close)$/i.test((link.textContent || '').trim())) {
            e.preventDefault();
            if (s) { s.close(); }
            return;
        }
        var href = link.getAttribute('href') || '';
        if (href.charAt(0) === '#' || link.target === '_blank' || link.hasAttribute('download')) { return; }
        if (s && s.dirty) {
            e.preventDefault();
            Alpine.store('confirm').ask({ text: 'Discard your changes?', label: 'Discard', danger: true })
                .then(function (ok) { if (ok) { window.location.assign(link.href); } });
        }
    }, true);

    // Keep Tab inside the open sheet (it is aria-modal): from the last
    // control Tab went on to the sidebar and page behind the scrim.
    // The confirm dialog ("Discard your changes?") opens over the sheet:
    // then Tab stays in the dialog. It went back into the sheet, so the
    // dialog's buttons could not be reached with the keyboard.
    document.addEventListener('keydown', function (e) {
        if (e.key !== 'Tab') { return; }
        var s = store();
        var confirmOpen = window.Alpine && Alpine.store('confirm') && Alpine.store('confirm').open;
        var panel = document.getElementById(confirmOpen ? 'confirm-panel' : 'popup-panel');
        if (!panel || (!confirmOpen && (!s || !s.open))) { return; }
        var focusable = Array.prototype.filter.call(
            panel.querySelectorAll(
                'a[href], button:not([disabled]), input:not([type="hidden"]):not([disabled]), ' +
                'select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
            ),
            function (el) { return el.offsetParent !== null || el === document.activeElement; }
        );
        if (!focusable.length) { e.preventDefault(); panel.focus(); return; }
        var first = focusable[0];
        var last = focusable[focusable.length - 1];
        var inside = panel.contains(document.activeElement);
        if (e.shiftKey && (document.activeElement === first || !inside)) {
            e.preventDefault(); last.focus();
        } else if (!e.shiftKey && (document.activeElement === last || !inside)) {
            e.preventDefault(); first.focus();
        }
    });

    ['htmx:responseError', 'htmx:sendError', 'htmx:timeout'].forEach(function (name) {
        document.body.addEventListener(name, function (e) {
            if (!isPopupTarget(e.detail.target)) { return; }
            stepping = null;
            var verb = e.detail.requestConfig && e.detail.requestConfig.verb;
            var body = popupBody();
            if (verb && verb !== 'get' && body && body.querySelector('form')) {
                showSaveError(name, e.detail.xhr ? e.detail.xhr.status : 0,
                    name === 'htmx:sendError' && !!(e.detail.xhr && e.detail.xhr.noSignal));
                return;
            }
            showLoadError(e.detail);
        });
    });
    // The next try starts: the old reason goes.
    document.body.addEventListener('htmx:beforeRequest', function (e) {
        if (!isPopupTarget(e.detail.target)) { return; }
        var old = popupBody() && popupBody().querySelector('[data-save-error]');
        if (old) { old.remove(); }
    });

    // Any edit inside the sheet marks it dirty.
    ['input', 'change'].forEach(function (name) {
        document.body.addEventListener(name, function (e) {
            var s = store();
            if (s && s.open && e.target.closest && e.target.closest('#popup-body')) {
                s.dirty = true;
            }
        });
    });

    // After a refresh, point at the row the sheet was opened from: a short
    // cream-to-transparent flash answers "did that save?" without a toast.
    function flashRow(id) {
        if (!id) { return; }
        var el = document.getElementById(id);
        if (!el) { return; }
        el.classList.remove('flash');
        void el.offsetWidth;  // restart the animation if it was mid-run
        el.classList.add('flash');
        el.addEventListener('animationend', function () { el.classList.remove('flash'); }, { once: true });
    }

    // Re-fetch the current page and swap #main-content in place. Scroll,
    // filters and the URL all stay put; toasts and Alpine state come back
    // through the same chrome hook boosted navigations use (base.html).
    //
    // opts.quiet is for a refresh nobody asked for (the app came back to
    // the front, static/js/connection.js): a failure then changes nothing.
    // After a save, a failure says so. It does not reload: with no signal,
    // a reload puts the browser's error page in place of the app.
    function refreshMain(flashId, opts) {
        var quiet = !!(opts && opts.quiet);
        var redirected = false;
        var ok = false;
        return fetch(window.location.href, {
            credentials: 'same-origin',
            // Only the title, the messages and #main-content come back
            // (core.middleware.MainOnlyMiddleware), not the whole page.
            headers: { 'Accept': 'text/html', 'X-Main-Only': '1' }
        }).then(function (resp) {
            redirected = resp.redirected;
            ok = resp.ok;
            return resp.text();
        }).then(function (html) {
            var doc = new DOMParser().parseFromString(html, 'text/html');
            var fresh = doc.getElementById('main-content');
            var live = document.getElementById('main-content');
            if (!fresh || !live || !ok) {
                // A sign-in that ended sends us to the sign-in page: go there.
                if (redirected || !quiet) { window.location.reload(); }
                return;
            }
            live.replaceWith(fresh);
            if (window.htmx) { htmx.process(fresh); }
            if (window.Yardway && Yardway.afterMainSwap) {
                Yardway.afterMainSwap(fresh, html);
            }
            flashRow(flashId);
        }).catch(function () {
            if (quiet) { return; }
            if (window.Yardway && Yardway.notice) {
                Yardway.notice('warning', 'Saved. The page is not up to date: no signal.', {
                    label: 'Refresh',
                    run: function () { refreshMain(flashId); }
                });
            }
        });
    }
    window.Yardway = window.Yardway || {};
    window.Yardway.refreshMain = refreshMain;

    // Where focus goes back after a save. The refresh replaces
    // #main-content, opener included, so focus fell to the top of the page
    // (pre-launch review). Note the opener's place now, and find the same
    // control in the new content.
    function openerKey(opener) {
        if (!opener || !opener.getAttribute) { return null; }
        return {
            id: opener.id || '',
            href: opener.getAttribute('hx-get') || opener.getAttribute('href') || '',
            text: (opener.textContent || '').trim()
        };
    }
    function refocus(key, flashId) {
        var main = document.getElementById('main-content');
        if (!main || (document.activeElement && document.activeElement !== document.body &&
                      document.body.contains(document.activeElement))) { return; }
        var target = null;
        if (key && key.id) { target = document.getElementById(key.id); }
        if (!target && key && key.href) {
            var same = Array.prototype.filter.call(
                main.querySelectorAll('a[href], button, [hx-get]'),
                function (el) {
                    return (el.getAttribute('hx-get') || el.getAttribute('href') || '') === key.href &&
                        (el.textContent || '').trim() === key.text;
                }
            );
            if (same.length === 1) { target = same[0]; }
        }
        if (!target && flashId) {
            var row = document.getElementById(flashId);
            target = row && row.querySelector('a[href], button');
        }
        if (target) {
            target.focus({ preventScroll: true });
        } else {
            if (!main.hasAttribute('tabindex')) { main.setAttribute('tabindex', '-1'); }
            main.focus({ preventScroll: true });
        }
    }

    document.body.addEventListener('popup:saved', function () {
        var s = store();
        var flashId = s ? s.flashId : '';
        var key = openerKey(s && s.opener);
        if (s) { s.close(true); }
        var done = refreshMain(flashId);
        if (done && done.then) { done.then(function () { refocus(key, flashId); }); }
    });

    // A save that keeps the sheet open: the answer is the next view for
    // the sheet, with `HX-Trigger: popup:changed` (the injury pop-out after
    // "Add photos"). The page beneath reads its data again, so it is up to
    // date when the sheet closes. Quiet: the sheet shows that the save
    // worked, and a failure here changes nothing.
    document.body.addEventListener('popup:changed', function () {
        refreshMain('', { quiet: true });
    });
})();
