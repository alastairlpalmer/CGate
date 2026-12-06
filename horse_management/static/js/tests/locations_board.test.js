// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { matchesQuery, compareRows, storageKey, restoreState } = require('../locations_board.js');

// ── matchesQuery: the rail's filter box ──

test('matchesQuery: an empty box keeps everything', () => {
    assert.ok(matchesQuery('hawkhill', ''));
    assert.ok(matchesQuery('', ''));
});

test('matchesQuery: matches anywhere in the name, not just the start', () => {
    // "Jones's mid west" should be findable by typing "west".
    assert.ok(matchesQuery("jones's mid west", 'west'));
    assert.ok(matchesQuery('hill-whitakers', 'whit'));
});

test('matchesQuery: a name that does not contain the text is dropped', () => {
    assert.ok(!matchesQuery('hawkhill', 'barn'));
});

// ── compareRows: the two sorts ──

const row = (name, count, rest) => ({ name, count, rest });

test('compareRows: most horses first', () => {
    const rows = [row('Beech', 2, -1), row('Ash', 9, -1), row('Cedar', 5, -1)];
    rows.sort((a, b) => compareRows('horses', a, b));
    assert.deepEqual(rows.map(r => r.name), ['Ash', 'Cedar', 'Beech']);
});

test('compareRows: longest rested first', () => {
    const rows = [row('Beech', 0, 4), row('Ash', 0, 41), row('Cedar', 0, 12)];
    rows.sort((a, b) => compareRows('rest', a, b));
    assert.deepEqual(rows.map(r => r.name), ['Ash', 'Cedar', 'Beech']);
});

test('compareRows: a tie falls back to the name, so the order is stable', () => {
    const rows = [row('Willow', 3, -1), row('Ash', 3, -1), row('Maple', 3, -1)];
    rows.sort((a, b) => compareRows('horses', a, b));
    assert.deepEqual(rows.map(r => r.name), ['Ash', 'Maple', 'Willow']);
});

test('compareRows: no rest record sorts below one that has rested nought days', () => {
    const rows = [row('Ash', 0, -1), row('Beech', 0, 0)];
    rows.sort((a, b) => compareRows('rest', a, b));
    assert.deepEqual(rows.map(r => r.name), ['Beech', 'Ash']);
});

// ── storageKey / restoreState: the board as it was left ──
// The rest strip's summary moved to the Usage tab and is made on the
// server now (core/views/_usage_board.py, tested in Python).

test('storageKey: one key per site', () => {
    assert.equal(storageKey('Somerford'), 'yardway.locBoard.Somerford');
    assert.notEqual(storageKey('Somerford'), storageKey('Colgate'));
});

test('restoreState: nothing saved opens the board as it comes', () => {
    assert.deepEqual(restoreState(null, null), { pk: null, sort: 'horses', query: '' });
});

test('restoreState: puts back the open location, the sort and the filter', () => {
    const back = restoreState({ pk: '8', sort: 'rest', query: 'mead' }, null);
    assert.deepEqual(back, { pk: '8', sort: 'rest', query: 'mead' });
});

test('restoreState: a location named in the address wins over the saved one', () => {
    // ?open= comes from a bar on the Usage tab: that click says which.
    assert.equal(restoreState({ pk: '8' }, '12').pk, '12');
});

test('restoreState: a sort that is not ours falls back to most horses', () => {
    assert.equal(restoreState({ sort: 'nonsense' }, null).sort, 'horses');
});

test('restoreState: a filter that is not text is dropped', () => {
    assert.equal(restoreState({ query: 42 }, null).query, '');
});
