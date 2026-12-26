const test = require('node:test');
const assert = require('node:assert');
const { frameBox, moveFrame } = require('../photo_frame.js');

test('the start is the largest square in the middle', () => {
    assert.deepStrictEqual(frameBox(1200, 900, 50, 50, 100), { left: 150, top: 0, side: 900 });
});

test('the square stays inside the photo', () => {
    assert.deepStrictEqual(frameBox(1200, 900, 100, 0, 200), { left: 750, top: 0, side: 450 });
});

test('a drag to the left shows more of the right side', () => {
    const next = moveFrame(1200, 900, { x: 50, y: 50, zoom: 100 }, -60, 0);
    assert.deepStrictEqual(next, { x: 55, y: 50, zoom: 100 });
});

test('a long drag stops at the edge, and the way back starts there', () => {
    const edge = moveFrame(1200, 900, { x: 50, y: 50, zoom: 100 }, -5000, 0);
    assert.strictEqual(frameBox(1200, 900, edge.x, edge.y, 100).left, 300);
    const back = moveFrame(1200, 900, edge, 12, 0);
    assert.strictEqual(Math.round(frameBox(1200, 900, back.x, back.y, 100).left), 288);
});
