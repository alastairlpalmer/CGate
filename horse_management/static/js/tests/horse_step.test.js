// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { stepFor } = require('../horse_step.js');

function key(k, extra) {
    return Object.assign({ key: k, target: { closest: () => null } }, extra || {});
}

test('stepFor: left is previous and right is next', () => {
    assert.equal(stepFor(key('ArrowLeft')), 'prev');
    assert.equal(stepFor(key('ArrowRight')), 'next');
});

test('stepFor: other keys do nothing', () => {
    assert.equal(stepFor(key('ArrowDown')), null);
    assert.equal(stepFor(key('j')), null);
});

test('stepFor: a modifier keeps the browser shortcut (Alt + left is Back)', () => {
    assert.equal(stepFor(key('ArrowLeft', { altKey: true })), null);
    assert.equal(stepFor(key('ArrowRight', { metaKey: true })), null);
    assert.equal(stepFor(key('ArrowRight', { shiftKey: true })), null);
});

test('stepFor: not while typing, in a menu or in the pedigree diagram', () => {
    const inside = { closest: () => ({}) };
    assert.equal(stepFor(key('ArrowLeft', { target: inside })), null);
});

test('stepFor: a key another handler took is left alone', () => {
    assert.equal(stepFor(key('ArrowLeft', { defaultPrevented: true })), null);
});

// A target that is inside the pop-up sheet ([role="dialog"]) and nothing else.
const inDialog = { closest: (sel) => (sel.includes('[role="dialog"]') ? {} : null) };

test('stepFor: in the pop-up sheet the keys step its arrows', () => {
    assert.equal(stepFor(key('ArrowRight', { target: inDialog }), true), 'next');
    assert.equal(stepFor(key('ArrowLeft', { target: inDialog }), true), 'prev');
});

test('stepFor: on the page, a key inside a dialog does not step the page', () => {
    assert.equal(stepFor(key('ArrowRight', { target: inDialog })), null);
});

test('stepFor: in the pop-up sheet, not while typing', () => {
    const field = { closest: (sel) => (sel.includes('input') ? {} : null) };
    assert.equal(stepFor(key('ArrowLeft', { target: field }), true), null);
});
