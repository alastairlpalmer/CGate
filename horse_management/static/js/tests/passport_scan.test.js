// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { plan, summary, same } = require('../passport_scan.js');

test('plan: an empty box gets the value from the passport', () => {
    assert.deepEqual(plan({ name: 'Copper Rose', sex: 'mare' }, { name: '', sex: '' }),
        { fill: { name: 'Copper Rose', sex: 'mare' }, differ: {} });
});

test('plan: a box that a person filled is not changed, only offered', () => {
    assert.deepEqual(plan({ name: 'Copper Rose', color: 'bay' }, { name: 'Rosie', color: '' }),
        { fill: { color: 'bay' }, differ: { name: 'Copper Rose' } });
});

test('plan: a box that is right already is left alone', () => {
    assert.deepEqual(plan({ name: 'Copper Rose' }, { name: ' copper  rose ' }), { fill: {}, differ: {} });
});

test('plan: a value with no box on the form is left out', () => {
    assert.deepEqual(plan({ shoe_size: '4' }, {}), { fill: {}, differ: {} });
});

test('same: small differences in case and spaces do not count', () => {
    assert.equal(same('BAY', 'bay'), true);
    assert.equal(same('985', '986'), false);
    assert.equal(same(null, ''), true);
});

test('summary: says how many boxes are filled and how many to check', () => {
    assert.equal(summary(14, 2), '14 boxes filled, 2 to check.');
    assert.equal(summary(1, 0), '1 box filled.');
    assert.equal(summary(0, 1), '0 boxes filled, 1 to check.');
    assert.equal(summary(0, 0), 'This page has nothing new for the form.');
});
