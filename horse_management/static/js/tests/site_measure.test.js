// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const m = require('../site_measure.js');

test('refused: only cgate_no_measure=1 is a refusal', () => {
    assert.equal(m.refused('cgate_no_measure=1'), true);
    assert.equal(m.refused('a=b; cgate_no_measure=1; c=d'), true);
    assert.equal(m.refused('cgate_no_measure=0'), false);
    assert.equal(m.refused('cgate_no_measure=10'), false);
    assert.equal(m.refused('xcgate_no_measure=1'), false);
    assert.equal(m.refused(''), false);
    assert.equal(m.refused(undefined), false);
});

test('gpc: only a true Global Privacy Control signal', () => {
    assert.equal(m.gpc({ globalPrivacyControl: true }), true);
    assert.equal(m.gpc({ globalPrivacyControl: false }), false);
    assert.equal(m.gpc({}), false);
    assert.equal(m.gpc(undefined), false);
});

test('refusalCookie: a year on this site, Lax, Secure on https', () => {
    assert.equal(m.refusalCookie(true, true), 'cgate_no_measure=1; Max-Age=31536000; Path=/; SameSite=Lax; Secure');
    assert.equal(m.refusalCookie(true, false), 'cgate_no_measure=1; Max-Age=31536000; Path=/; SameSite=Lax');
    // Turning measurement on again removes the cookie.
    assert.equal(m.refusalCookie(false, true), 'cgate_no_measure=; Max-Age=0; Path=/; SameSite=Lax; Secure');
});

test('buttonName: the main buttons by their words, and nothing else', () => {
    assert.equal(m.buttonName({ textContent: '\n   Get in touch  \n ' }), 'Get in touch');
    assert.equal(m.buttonName({ textContent: 'Start a free trial' }), 'Start a free trial');
    // The buttons that went on 9 December 2026 are not counted.
    assert.equal(m.buttonName({ textContent: 'Ask for a demo' }), null);
    assert.equal(m.buttonName({ textContent: 'Sign in' }), 'Sign in');
    assert.equal(m.buttonName({ textContent: 'See Bramble\'s record' }), null);
    assert.equal(m.buttonName({ textContent: 'Do not measure me' }), null);
    assert.equal(m.buttonName(null), null);
});

test('cleanUrl: the part after ? or # goes', () => {
    assert.equal(m.cleanUrl('https://c-gate.app/contact/?sent=1'), 'https://c-gate.app/contact/');
    assert.equal(m.cleanUrl('https://c-gate.app/#features'), 'https://c-gate.app/');
    assert.equal(m.cleanUrl('https://c-gate.app/pricing/'), 'https://c-gate.app/pricing/');
    assert.equal(m.cleanUrl(undefined), undefined);
});

test('clean: every address in an event is cleaned', () => {
    const event = { event: '$pageview', properties: {
        $current_url: 'https://c-gate.app/pricing/?horses=22', $referrer: 'https://example.com/a?q=name',
        $initial_referrer: '$direct', $pathname: '/pricing/',
    } };
    const out = m.clean(event);
    assert.equal(out.properties.$current_url, 'https://c-gate.app/pricing/');
    assert.equal(out.properties.$referrer, 'https://example.com/a');
    assert.equal(out.properties.$initial_referrer, '$direct');
    assert.equal(m.clean(null), null);
});

test('options: memory only, no recording, no autocapture, no remote settings', () => {
    const o = m.options({ api_host: '/ingest', debug: false }, () => true);
    assert.equal(o.api_host, '/ingest');
    assert.equal(o.persistence, 'memory');
    assert.equal(o.disable_session_recording, true);
    assert.equal(o.autocapture, false);
    assert.equal(o.capture_pageview, true);
    assert.equal(o.capture_pageleave, false);
    assert.equal(o.capture_heatmaps, false);
    assert.equal(o.person_profiles, 'never');
    assert.equal(o.advanced_disable_flags, true);
    assert.equal(o.disable_external_dependency_loading, true);
});

test('options: before_send drops every event once the visitor said no', () => {
    let on = true;
    const o = m.options({ api_host: '/ingest' }, () => on);
    const event = { event: 'button clicked', properties: { $current_url: 'https://c-gate.app/?a=1' } };
    assert.equal(o.before_send(event).properties.$current_url, 'https://c-gate.app/');
    on = false;
    assert.equal(o.before_send(event), null);
});
