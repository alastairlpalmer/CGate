// Keeps typed fields when the sign-in ends during a save, or when a save fails. See js/drafts_offer.js.
(function (root) {
    'use strict';

    var KEY = 'cgate-form-draft';
    var INTERRUPT_MS = 2 * 60 * 1000;
    var OFFER_MS = 2 * 60 * 60 * 1000;
    var SKIP_TYPES = { password: 1, file: 1, hidden: 1, submit: 1, button: 1, reset: 1, image: 1 };

    function pathOf(url, base) {
        try {
            var u = new URL(url, base);
            return u.pathname + u.search;
        } catch (err) { return ''; }
    }

    // Read the attribute: a box with the name "method" (Record payment) hides
    // the form's own property.
    function isPost(form) {
        return (form.getAttribute('method') || '').toLowerCase() === 'post';
    }

    function collect(elements) {
        var fields = [];
        for (var i = 0; i < elements.length; i++) {
            var el = elements[i];
            var type = (el.type || '').toLowerCase();
            if (!el.name || el.disabled || SKIP_TYPES[type]) { continue; }
            if (el.name === 'csrfmiddlewaretoken' || el.name === 'form_token') { continue; }
            if (type === 'checkbox' || type === 'radio') {
                fields.push([el.name, el.checked ? (el.value || 'on') : null]);
            } else if (el.tagName === 'SELECT' && el.multiple) {
                var chosen = [];
                for (var j = 0; j < el.options.length; j++) {
                    if (el.options[j].selected) { chosen.push(el.options[j].value); }
                }
                fields.push([el.name, chosen]);
            } else {
                fields.push([el.name, el.value]);
            }
        }
        return fields;
    }

    /** Did the person choose a file? A file cannot be kept. */
    function hasFiles(elements) {
        for (var i = 0; i < elements.length; i++) {
            if (elements[i].files && elements[i].files.length) { return true; }
        }
        return false;
    }

    function keepable(elements, action) {
        if (/\/accounts\/(login|logout|password|reset|two-step|confirm)/.test(action || '')) { return false; }
        for (var i = 0; i < elements.length; i++) {
            if ((elements[i].type || '').toLowerCase() === 'password') { return false; }
        }
        return true;
    }

    function decide(draft, now, onSignInPage) {
        if (!draft || !draft.time) { return 'drop'; }
        var age = now - draft.time;
        if (onSignInPage) { return age <= INTERRUPT_MS ? 'interrupt' : 'drop'; }
        if (draft.interrupted) { return age <= OFFER_MS ? 'offer' : 'drop'; }
        return 'drop';
    }

    var api = { collect: collect, keepable: keepable, decide: decide, pathOf: pathOf, isPost: isPost, hasFiles: hasFiles,
                INTERRUPT_MS: INTERRUPT_MS, OFFER_MS: OFFER_MS };
    if (typeof module !== 'undefined' && module.exports) { module.exports = api; }
    if (!root.document) { return; }

    var doc = root.document;

    function read() {
        try { return JSON.parse(root.sessionStorage.getItem(KEY) || 'null'); } catch (err) { return null; }
    }
    function write(draft) {
        try {
            if (draft) { root.sessionStorage.setItem(KEY, JSON.stringify(draft)); }
            else { root.sessionStorage.removeItem(KEY); }
        } catch (err) { /* private mode: nothing kept */ }
    }

    /** The copy of a form that posts, or null when it must not be kept. */
    function copyOf(form) {
        if (!form || !form.elements || !isPost(form)) { return null; }
        if (form.hasAttribute('data-no-draft')) { return null; }
        var action = pathOf(form.getAttribute('hx-post') || form.getAttribute('action') || root.location.href, root.location.href);
        if (!keepable(form.elements, action)) { return null; }
        var store = root.Alpine && root.Alpine.store && root.Alpine.store('popup');
        var inSheet = !!form.closest('#popup-body');
        return {
            page: root.location.pathname + root.location.search,
            action: action,
            title: inSheet && store ? store.title : '',
            fields: collect(form.elements),
            files: hasFiles(form.elements),
            time: Date.now(),
            interrupted: false
        };
    }

    doc.addEventListener('submit', function (e) {
        var draft = copyOf(e.target);
        if (draft) { write(draft); }
    }, true);

    // A save in the pop-up sheet failed, and the person closes the sheet
    // (js/popup.js). Keep the entries, and offer them on the page.
    // `notSent`: there was no signal, so the save did not arrive.
    var Yardway = root.Yardway = root.Yardway || {};
    Yardway.canKeepEntries = function (form) { return !!copyOf(form); };
    Yardway.keepEntries = function (form, notSent) {
        var draft = copyOf(form);
        if (!draft) { return false; }
        draft.interrupted = true;
        draft.failed = notSent ? 'not-sent' : 'unknown';
        write(draft);
        offer(draft);
        return true;
    };

    doc.addEventListener('htmx:afterRequest', function (e) {
        var d = e.detail || {};
        var verb = ((d.requestConfig && d.requestConfig.verb) || '').toLowerCase();
        if (!d.successful || verb !== 'post') { return; }
        var draft = read();
        if (draft && !draft.interrupted) { write(null); }
    });

    function offer(draft) {
        root.cgateDraft = { draft: draft, read: read, write: write, pathOf: pathOf, skip: SKIP_TYPES };
        var src = root.YARDWAY_DRAFTS_OFFER ||
            ((doc.querySelector('script[src*="js/drafts.js"]') || {}).src || '').replace('js/drafts.js', 'js/drafts_offer.js');
        if (!src) { return; }
        var tag = doc.createElement('script');
        tag.src = src;
        // No signal, and the phone has no copy of the script: say it, and
        // try again later.
        tag.onerror = function () {
            tag.remove();
            if (Yardway.notice) {
                Yardway.notice('warning', 'Your entries are kept on this device. You can restore them here when the signal is back.');
            }
            root.addEventListener('online', function () { offer(draft); }, { once: true });
        };
        doc.head.appendChild(tag);
    }

    function onLoad() {
        var draft = read();
        if (!draft) { return; }
        var onSignIn = /\/accounts\/login\/?$/.test(root.location.pathname);
        var what = decide(draft, Date.now(), onSignIn);
        if (what === 'interrupt') { draft.interrupted = true; write(draft); return; }
        if (what === 'offer') { offer(draft); return; }
        write(null);
    }
    if (doc.readyState === 'loading') { doc.addEventListener('DOMContentLoaded', onLoad); } else { onLoad(); }
})(typeof window !== 'undefined' ? window : globalThis);
