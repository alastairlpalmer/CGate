// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
// The Fields | Barns | All filter of the Locations page
// (docs/LOCATIONS_FILTERS_PLAN.md 3): what the rail, the cards and the
// phone sheet share from static/js/locations_board.js.
const test = require('node:test');
const assert = require('node:assert/strict');
const { restoreKind, kindPasses, orderRows, sortFor, markKind } = require('../locations_board.js');

// ── restoreKind: the page starts on All, then on the last choice ──

test('restoreKind: nothing saved starts on All', () => {
    assert.equal(restoreKind(null), 'all');
    assert.equal(restoreKind(undefined), 'all');
    assert.equal(restoreKind(''), 'all');
});

test('restoreKind: a saved choice comes back', () => {
    assert.equal(restoreKind('field'), 'field');
    assert.equal(restoreKind('barn'), 'barn');
    assert.equal(restoreKind('all'), 'all');
});

test('restoreKind: a value that is not ours falls back to All', () => {
    assert.equal(restoreKind('fields'), 'all');
    assert.equal(restoreKind('Barn'), 'all');
    assert.equal(restoreKind('{"kind":"barn"}'), 'all');
});

// ── kindPasses: which rows show ──

test('kindPasses: All shows both kinds', () => {
    assert.ok(kindPasses('all', 'field'));
    assert.ok(kindPasses('all', 'barn'));
});

test('kindPasses: no filter at all (a site with no barn) shows everything', () => {
    assert.ok(kindPasses('', 'field'));
    assert.ok(kindPasses(null, 'barn'));
});

test('kindPasses: Fields shows fields only, Barns barns only', () => {
    assert.ok(kindPasses('field', 'field'));
    assert.ok(!kindPasses('field', 'barn'));
    assert.ok(kindPasses('barn', 'barn'));
    assert.ok(!kindPasses('barn', 'field'));
});

// ── orderRows: fields before barns, then the sort ──

const row = (name, kind, count, rest) => ({ name, kind, count, rest });

test('orderRows: fields come before barns whatever the sort', () => {
    const rows = [
        row('Main Barn', 'barn', 9, -1),
        row('Church Field', 'field', 0, -1),
        row('Long Meadow', 'field', 2, -1),
        row('Old Barn', 'barn', 1, -1),
    ];
    rows.sort((a, b) => orderRows('horses', a, b));
    assert.deepEqual(rows.map(r => r.name), ['Long Meadow', 'Church Field', 'Main Barn', 'Old Barn']);
});

test('orderRows: inside a kind, Longest rested puts the longest rest first', () => {
    const rows = [
        row('Mill Field', 'field', 0, 5),
        row('Main Barn', 'barn', 3, -1),
        row('River Ground', 'field', 0, 40),
        row('Long Meadow', 'field', 2, -1),
    ];
    rows.sort((a, b) => orderRows('rest', a, b));
    assert.deepEqual(rows.slice(0, 2).map(r => r.name), ['River Ground', 'Mill Field']);
    assert.equal(rows[rows.length - 1].name, 'Main Barn');
});

// ── sortFor: a barn does not rest ──

test('sortFor: Barns always sorts by horses', () => {
    assert.equal(sortFor('barn', 'rest'), 'horses');
    assert.equal(sortFor('barn', 'horses'), 'horses');
});

test('sortFor: Fields and All keep the sort that is on', () => {
    assert.equal(sortFor('field', 'rest'), 'rest');
    assert.equal(sortFor('all', 'rest'), 'rest');
    assert.equal(sortFor('all', 'horses'), 'horses');
});

// ── markKind: the chosen part is lit and pressed ──

test('markKind: lights the chosen part and says so to a screen reader', () => {
    const button = (kind) => {
        const attrs = { 'data-loc-kind': kind };
        const classes = new Set();
        return {
            getAttribute: (name) => attrs[name],
            setAttribute: (name, value) => { attrs[name] = value; },
            classList: { toggle: (name, on) => (on ? classes.add(name) : classes.delete(name)) },
            attrs,
            classes,
        };
    };
    const buttons = ['field', 'barn', 'all'].map(button);
    const filter = { querySelectorAll: () => buttons };
    markKind(filter, 'barn');
    assert.deepEqual(buttons.map(b => b.attrs['aria-pressed']), ['false', 'true', 'false']);
    assert.deepEqual(buttons.map(b => b.classes.has('is-active')), [false, true, false]);
    // No filter on the page (a site with no barn): nothing to do.
    assert.doesNotThrow(() => markKind(null, 'all'));
});
