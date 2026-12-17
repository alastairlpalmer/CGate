/* Measurement of the public pages, and the "Do not measure me" control
 * in the footer (docs/MARKETING_SITE_PLAN.md, C1; marketing/measurement.py).
 *
 * Statistics only: one page view for each page, clicks on the main
 * buttons, and a sent Contact form. PostHog keeps its data in the page's
 * memory, so nothing stays in the browser: no cookie, no local storage.
 * No session recording, no autocapture, no text from the page and no
 * part of an address after "?" or "#".
 *
 * Nothing loads when the server left out the settings
 * (#site-measure-config), when the browser sends Global Privacy Control,
 * or after "Do not measure me". That choice is the one cookie here,
 * cgate_no_measure: the site must keep a refusal to honour it.
 */
(function (root) {
    'use strict';

    var COOKIE = 'cgate_no_measure';
    var YEAR = 365 * 24 * 60 * 60;
    // The buttons that are counted, by their words. Only these names
    // leave the browser, never other text from the page.
    var BUTTONS = ['Get in touch', 'Start a free trial', 'Sign in'];
    // PostHog properties that hold an address.
    var URL_KEYS = ['$current_url', '$referrer', '$initial_current_url', '$initial_referrer', '$session_entry_url'];

    /** True when the cookie string holds "Do not measure me". */
    function refused(cookie) {
        return /(?:^|;\s*)cgate_no_measure=1(?:;|$)/.test(cookie || '');
    }

    /** True when the browser sends Global Privacy Control. */
    function gpc(nav) {
        return !!nav && nav.globalPrivacyControl === true;
    }

    /** The cookie that keeps the choice: set for a year, or removed. */
    function refusalCookie(stop, secure) {
        return COOKIE + '=' + (stop ? '1' : '') + '; Max-Age=' + (stop ? YEAR : 0) +
            '; Path=/; SameSite=Lax' + (secure ? '; Secure' : '');
    }

    /** The name of a counted button, from its words, or null. */
    function buttonName(el) {
        if (!el) { return null; }
        var text = String(el.textContent || '').replace(/\s+/g, ' ').trim();
        return BUTTONS.indexOf(text) === -1 ? null : text;
    }

    /** An address without the part after "?" or "#". */
    function cleanUrl(value) {
        if (typeof value !== 'string') { return value; }
        var cut = value.search(/[?#]/);
        return cut === -1 ? value : value.slice(0, cut);
    }

    /** An event with its addresses cleaned (PostHog's before_send). */
    function clean(event) {
        if (!event || !event.properties) { return event; }
        URL_KEYS.forEach(function (key) {
            if (event.properties[key]) { event.properties[key] = cleanUrl(event.properties[key]); }
        });
        return event;
    }

    /** posthog.init options. Everything that is not a count is off.
     *  ``isOn`` is asked before each event: false drops it. */
    function options(cfg, isOn) {
        return {
            api_host: cfg.api_host,
            debug: !!cfg.debug,
            // Memory only: a new random id on each page, kept nowhere.
            persistence: 'memory',
            person_profiles: 'never',
            capture_pageview: true,
            capture_pageleave: false,
            autocapture: false,
            rageclick: false,
            capture_dead_clicks: false,
            capture_heatmaps: false,
            disable_session_recording: true,
            capture_performance: false,
            capture_exceptions: false,
            disable_scroll_properties: true,
            disable_surveys: true,
            disable_product_tours: true,
            disable_conversations: true,
            disable_web_experiments: true,
            // No settings from PostHog's servers, so the project settings
            // cannot turn on recording or heatmaps here, and no more scripts.
            advanced_disable_flags: true,
            disable_external_dependency_loading: true,
            advanced_disable_toolbar_metrics: true,
            // Advertising click ids (gclid, fbclid and others) are masked.
            mask_personal_data_properties: true,
            before_send: function (event) { return isOn() ? clean(event) : null; }
        };
    }

    var api = {
        BUTTONS: BUTTONS, refused: refused, gpc: gpc, refusalCookie: refusalCookie,
        buttonName: buttonName, cleanUrl: cleanUrl, clean: clean, options: options
    };
    if (typeof module !== 'undefined' && module.exports) { module.exports = api; }
    if (!root.document) { return; }

    var doc = root.document;
    var cfg = null;
    var cfgEl = doc.getElementById('site-measure-config');
    try { cfg = cfgEl ? JSON.parse(cfgEl.textContent) : null; } catch (err) { cfg = null; }
    var byBrowser = gpc(root.navigator);
    var stopped = refused(doc.cookie);
    var started = false;

    // Read the cookie each time, so a choice made in another tab counts too.
    function isOn() { return !byBrowser && !stopped && !refused(doc.cookie); }

    function start() {
        if (!cfg || started || !isOn()) { return; }
        started = true;
        var script = doc.createElement('script');
        script.src = cfg.asset_host + '/static/array.js';
        script.async = true;
        script.onload = function () {
            if (!root.posthog || typeof root.posthog.init !== 'function') { return; }
            var settings = options(cfg, isOn);
            settings.loaded = function (ph) {
                if (cfg.form_sent && isOn()) { ph.capture('contact form sent'); }
            };
            root.posthog.init(cfg.api_key, settings);
        };
        // A blocked or missing script: the page works the same.
        script.onerror = function () { if (cfg.debug && root.console) { root.console.warn('PostHog did not load.'); } };
        doc.head.appendChild(script);
    }

    // The main buttons. Capture phase, so a script on the button that stops
    // the click cannot hide it. A click often opens another page at once,
    // so the count goes with sendBeacon.
    doc.addEventListener('click', function (e) {
        if (!isOn() || !root.posthog || !root.posthog.__loaded) { return; }
        var el = e.target && e.target.closest ? e.target.closest('a, button') : null;
        var name = buttonName(el);
        if (!name) { return; }
        var area = el.closest('header') ? 'header' : (el.closest('footer') ? 'footer' : 'page');
        root.posthog.capture('button clicked', { button: name, area: area },
            { send_instantly: true, transport: 'sendBeacon' });
    }, true);

    // The footer control (templates/marketing/_footer.html). It shows the
    // line that is true for this browser; without this script it stays hidden.
    var control = doc.querySelector('[data-measure-control]');
    function show() {
        var state = byBrowser ? 'gpc' : (isOn() ? 'on' : 'off');
        var lines = control.querySelectorAll('[data-measure-state]');
        for (var i = 0; i < lines.length; i++) {
            lines[i].hidden = lines[i].getAttribute('data-measure-state') !== state;
        }
        control.hidden = false;
    }
    function choose(stop) {
        stopped = stop;
        doc.cookie = refusalCookie(stop, root.location.protocol === 'https:');
        show();
        // The button that was selected is now hidden: keep the keyboard on the control.
        var next = control.querySelector(stop ? '[data-measure-on]' : '[data-measure-off]');
        if (next) { next.focus(); }
        if (!stop) { start(); }
    }
    if (control) {
        control.addEventListener('click', function (e) {
            if (e.target.closest('[data-measure-off]')) { choose(true); }
            else if (e.target.closest('[data-measure-on]')) { choose(false); }
        });
        show();
    }

    // PostHog (about 120 KB) loads once the page has loaded and the browser
    // is quiet, so it does not hold up the page's own pictures and scripts.
    // The page view is still counted then: it waits at most 2 seconds more.
    function whenQuiet(fn) {
        function go() {
            if (root.requestIdleCallback) { root.requestIdleCallback(fn, { timeout: 2000 }); }
            else { root.setTimeout(fn, 1); }
        }
        if (doc.readyState === 'complete') { go(); }
        else { root.addEventListener('load', go, { once: true }); }
    }

    whenQuiet(start);
})(typeof window !== 'undefined' ? window : this);
