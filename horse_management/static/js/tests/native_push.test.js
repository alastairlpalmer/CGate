// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { pageFor, stateFor } = require('../native_push.js');

// What the push plugin gives for a tap (@capacitor/push-notifications).
const tap = (url) => ({ actionId: 'tap', notification: { data: { aps: {}, url } } });

test('a tap opens the page of the notification', () => {
    assert.equal(pageFor(tap('/notifications/open/12/')), '/notifications/open/12/');
    assert.equal(pageFor(tap('/horses/3/?tab=health#top')), '/horses/3/?tab=health#top');
});

test('a tap opens a page of this site only', () => {
    for (const url of [
        'https://example.com/', '//example.com/', '/\\example.com/', 'javascript:alert(1)',
        'notifications/open/12/', '/a b', '', 12, null,
    ]) {
        assert.equal(pageFor(tap(url)), '', String(url));
    }
});

test('a tap with no data opens nothing', () => {
    assert.equal(pageFor(null), '');
    assert.equal(pageFor({ actionId: 'tap' }), '');
    assert.equal(pageFor({ notification: {} }), '');
});

test('on needs two things: the person said yes, and the server knows the phone', () => {
    assert.equal(stateFor('granted', true), 'on');
    assert.equal(stateFor('granted', false), 'off');
    assert.equal(stateFor('prompt', false), 'off');
    assert.equal(stateFor(undefined, false), 'off');
});

test('a person who said no must use the Settings of the phone', () => {
    assert.equal(stateFor('denied', false), 'blocked');
    assert.equal(stateFor('denied', true), 'blocked');
});
