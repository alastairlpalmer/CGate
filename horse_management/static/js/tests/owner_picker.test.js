// Run with: node --test static/js/tests   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const picker = require('../owner_picker.js');

const owners = [
    { value: '1', label: 'Anna Brown' },
    { value: '2', label: 'Ben Smith' },
    { value: '3', label: 'Brownlow Racing' },
    { value: '4', label: 'Émile Zola' },
    { value: '5', label: 'Sarah Brown-Smith' },
];

const labels = (list) => list.map((o) => o.label);

test('fold: lower case, no accents, one space', () => {
    assert.equal(picker.fold('  Émile   ZOLA '), 'emile zola');
    assert.equal(picker.fold(null), '');
});

test('match: no text lists everyone, up to the limit', () => {
    assert.equal(picker.match(owners, '').length, 5);
    assert.equal(picker.match(owners, '  ', 2).length, 2);
});

test('match: part of a name finds it, any case', () => {
    assert.deepEqual(labels(picker.match(owners, 'smi')), ['Ben Smith', 'Sarah Brown-Smith']);
});

test('match: a name that starts with the text comes first', () => {
    assert.deepEqual(labels(picker.match(owners, 'brown')),
        ['Brownlow Racing', 'Anna Brown', 'Sarah Brown-Smith']);
});

test('match: every typed word must be in the name', () => {
    assert.deepEqual(labels(picker.match(owners, 'brown anna')), ['Anna Brown']);
    assert.deepEqual(picker.match(owners, 'brown zola'), []);
});

test('match: accents do not matter', () => {
    assert.deepEqual(labels(picker.match(owners, 'emile')), ['Émile Zola']);
});

test('exact and isNewName: a listed name is not new', () => {
    assert.equal(picker.exact(owners, 'ben smith').value, '2');
    assert.equal(picker.isNewName(owners, 'Ben  Smith'), false);
    assert.equal(picker.isNewName(owners, 'Ben Smyth'), true);
    assert.equal(picker.isNewName(owners, '   '), false);
});
