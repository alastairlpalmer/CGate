// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const { shuffle, nextStop, firstStop } = require('../crm_reels.js');

// A seeded random, so a failure can be run again.
function seeded(seed) {
    let s = seed;
    return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
}

const ROLES = ['owner', 'manager', 'groom', 'vet', 'farrier'];
const TASKS = ['owner', 'owner', 'manager', 'manager', 'manager', 'groom', 'groom', 'vet', 'vet', 'farrier', 'farrier'];

test('firstStop: the first role beside one of its own tasks', () => {
    const tasks = shuffle(TASKS, seeded(3));
    const at = firstStop(ROLES, tasks);
    assert.equal(at.role, 0);
    assert.equal(tasks[at.task], ROLES[0]);
});

test('nextStop: every stop is a role beside one of its own tasks, never the same role twice', () => {
    const rand = seeded(42);
    const tasks = shuffle(TASKS, rand);
    const n = ROLES.length;
    const m = tasks.length;
    let at = firstStop(ROLES, tasks);
    const seen = new Set();
    for (let i = 0; i < 2000; i += 1) {
        const stop = nextStop(ROLES, tasks, at, rand);
        assert.equal(tasks[stop.task], ROLES[stop.role], 'the pair in the band belongs together');
        assert.notEqual(stop.role, at.role);
        // The rows each reel moves bring the right row into the band: roles up, tasks down.
        assert.equal((at.role + stop.roleRows) % n, stop.role);
        assert.equal(((at.task - stop.taskRows) % m + m) % m, stop.task);
        // Always a real spin, and never more than the copies of each list can show.
        assert.ok(stop.roleRows >= 3 && stop.roleRows < 2 * n, `role rows ${stop.roleRows}`);
        assert.ok(stop.taskRows >= 3 && stop.taskRows < m + 3, `task rows ${stop.taskRows}`);
        seen.add(`${stop.role}:${stop.task}`);
        at = { role: stop.role, task: stop.task };
    }
    assert.equal(seen.size, TASKS.length, 'every task is shown in time');
});

test('shuffle: the same items, in a new order', () => {
    const out = shuffle(TASKS, seeded(7));
    assert.deepEqual(out.slice().sort(), TASKS.slice().sort());
    assert.notDeepEqual(out, TASKS);
});
