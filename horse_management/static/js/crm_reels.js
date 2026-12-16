// Home, "A horse CRM for your whole yard" (templates/marketing/_crm_reels.html;
// your request of 16 December 2026): two columns that turn like reels.
// Roles move up, tasks move down. Each column moves a random number of
// rows, then both stop, and the band shows a role beside one of its own
// tasks. They stay there for a moment, then turn again.
// The button pauses them (WCAG 2.2.2). They also wait while the section is
// off the screen or the tab is hidden. With less motion asked for, the rows
// change in place, with no movement.
// The choice of the next stop is plain code (nextStop), so
// static/js/tests/crm_reels.test.js can check that every stop is a pair.
(function (root, factory) {
    var api = factory();
    if (typeof module === 'object' && module.exports) { module.exports = api; }
    else { root.crmReels = api; api.start(root.document); }
}(typeof self !== 'undefined' ? self : this, function () {
    'use strict';

    var ROLE_COPIES = 6;   // the roles list, 6 times: a spin can pass the whole list
    var TASK_COPIES = 4;
    var HOLD = 2600;       // ms that a pair stays in the band
    var STILL_HOLD = 3600; // the same, with less motion asked for

    // The list in a random order (Fisher-Yates). rand() gives 0 <= x < 1.
    function shuffle(list, rand) {
        var out = list.slice();
        for (var i = out.length - 1; i > 0; i -= 1) {
            var j = Math.floor(rand() * (i + 1));
            var keep = out[i]; out[i] = out[j]; out[j] = keep;
        }
        return out;
    }

    // The next stop. roles: the role keys, in reel order. tasks: the role key
    // of each task, in reel order. at: {role, task}, the indexes in the band
    // now. The answer: the new indexes, a task of the new role, and how many
    // rows each reel moves (roles up, tasks down), always more than 2.
    function nextStop(roles, tasks, at, rand) {
        var n = roles.length;
        var m = tasks.length;
        var role = Math.floor(rand() * (n - 1));
        if (role >= at.role) { role += 1; }             // never the same role twice
        var own = [];
        tasks.forEach(function (key, i) { if (key === roles[role]) { own.push(i); } });
        var task = own[Math.floor(rand() * own.length)];
        var roleRows = (role - at.role + n) % n;
        if (roleRows < 3 || rand() < 0.4) { roleRows += n; }
        var taskRows = (at.task - task + m) % m;
        if (taskRows < 3) { taskRows += m; }
        return { role: role, task: task, roleRows: roleRows, taskRows: taskRows };
    }

    // The task's index in the reel order, for the first stop: the first task of the first role.
    function firstStop(roles, tasks) {
        return { role: 0, task: tasks.indexOf(roles[0]) };
    }

    function start(doc) {
        if (!doc) { return; }
        var box = doc.querySelector('[data-crm]');
        if (!box) { return; }
        var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        var roleReel = box.querySelector('[data-crm-reel="roles"]');
        var taskReel = box.querySelector('[data-crm-reel="tasks"]');
        var toggle = box.querySelector('[data-crm-toggle]');

        // The tasks in a random order, so a column mixes the roles.
        var rand = Math.random;
        var taskRows = shuffle(Array.prototype.slice.call(taskReel.children), rand);
        taskRows.forEach(function (row) { taskReel.appendChild(row); });
        var roleRows = Array.prototype.slice.call(roleReel.children);
        var roles = roleRows.map(function (row) { return row.getAttribute('data-role'); });
        var tasks = taskRows.map(function (row) { return row.getAttribute('data-role'); });
        var n = roles.length;
        var m = tasks.length;

        function copy(reel, rows, times) {
            for (var c = 1; c < times; c += 1) {
                rows.forEach(function (row) { reel.appendChild(row.cloneNode(true)); });
            }
        }
        copy(roleReel, roleRows, ROLE_COPIES);
        copy(taskReel, taskRows, TASK_COPIES);

        // Each reel's place: the row (in all its copies) that is in the band.
        // The band is the 3rd row of the window (CSS --crm-row).
        var at = firstStop(roles, tasks);
        var place = { role: 2 * n + at.role, task: 2 * m + at.task };

        function set(reel, row, ms) {
            reel.style.transitionDuration = ms + 'ms';
            reel.style.transform = 'translateY(calc(var(--crm-row) * ' + (2 - row) + '))';
        }
        // The pair lights up as it lands, and goes dark at once when the reels move off:
        // a lit chip outside the band would look like a pair that does not match.
        function mark(on) {
            box.classList.toggle('is-moving', !on);
            box.querySelectorAll('.crm-row.is-on').forEach(function (row) { row.classList.remove('is-on'); });
            if (on) {
                roleReel.children[place.role].classList.add('is-on');
                taskReel.children[place.task].classList.add('is-on');
            }
        }
        set(roleReel, place.role, 0);
        set(taskReel, place.task, 0);
        mark(true);
        box.classList.add('is-ready');

        var paused = false;
        var seen = true;
        var timer = null;

        function spinTime(rows) { return Math.round(900 + Math.min(rows, 40) * 22); }

        function spin() {
            timer = null;
            if (paused || !seen || doc.hidden) { return; }
            var stop = nextStop(roles, tasks, at, rand);
            var roleMs = still ? 0 : spinTime(stop.roleRows);
            var taskMs = still ? 0 : spinTime(stop.taskRows) + 250;   // the task stops a beat after the role
            mark(false);
            place.role += stop.roleRows;
            place.task -= stop.taskRows;
            set(roleReel, place.role, roleMs);
            set(taskReel, place.task, taskMs);
            at = { role: stop.role, task: stop.task };
            timer = window.setTimeout(function () {
                // Back to the middle copy, with no movement: the same rows show.
                place = { role: 2 * n + at.role, task: 2 * m + at.task };
                set(roleReel, place.role, 0);
                set(taskReel, place.task, 0);
                mark(true);
                timer = window.setTimeout(spin, still ? STILL_HOLD : HOLD);
            }, Math.max(roleMs, taskMs) + 30);
        }
        function wake() {
            if (!timer && !paused && seen && !doc.hidden) { timer = window.setTimeout(spin, 900); }
        }

        if (toggle) {
            toggle.hidden = false;
            toggle.addEventListener('click', function () {
                paused = !paused;
                toggle.setAttribute('aria-pressed', paused ? 'true' : 'false');
                toggle.querySelector('[data-crm-label]').textContent = paused ? 'Play the moving list' : 'Pause the moving list';
                toggle.querySelector('[data-crm-icon="pause"]').toggleAttribute('hidden', paused);
                toggle.querySelector('[data-crm-icon="play"]').toggleAttribute('hidden', !paused);
                wake();
            });
        }
        if ('IntersectionObserver' in window) {
            new IntersectionObserver(function (entries) {
                seen = entries[entries.length - 1].isIntersecting;
                wake();
            }).observe(box);
        }
        doc.addEventListener('visibilitychange', wake);
        wake();
    }

    return { shuffle: shuffle, nextStop: nextStop, firstStop: firstStop, start: start };
}));
