// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { nextAfter, roomFor, sendingLabel } = require('../owner_updates_page.js');

// ── nextAfter: the owner the pane goes on to after a send ──

test('nextAfter: the owner below the one just sent', () => {
    assert.equal(nextAfter(['4', '7', '9'], 7), '9');
});

test('nextAfter: after the last owner, the one above', () => {
    assert.equal(nextAfter(['4', '7', '9'], '9'), '7');
});

test('nextAfter: the only owner has no next one', () => {
    assert.equal(nextAfter(['4'], 4), null);
});

test('nextAfter: an owner no longer in the list goes to the first', () => {
    assert.equal(nextAfter(['4', '7'], 12), '4');
    assert.equal(nextAfter([], 12), null);
});

// ── roomFor: how many more photos an update takes ──

test('roomFor: six at most, counting the ticked ones and the ones on their way', () => {
    assert.equal(roomFor(2, 1, 6), 3);
    assert.equal(roomFor(6, 0, 6), 0);
    assert.equal(roomFor(5, 3, 6), 0);
});

test('sendingLabel: one photo, or more', () => {
    assert.equal(sendingLabel(1), 'Sending 1 photo…');
    assert.equal(sendingLabel(3), 'Sending 3 photos…');
});
