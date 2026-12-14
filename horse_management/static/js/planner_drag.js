/**
 * Training planner, phase 2 (docs/TRAINING_PLANNER_PLAN.md, 4.4).
 *
 * One way to move a horse, three ways to ask for it:
 *   - drag the grip (a computer or a tablet; not under 640 px, PL4)
 *   - tap the grip, then tap "Put here" on the lot, rider or cell
 *   - the keyboard: Tab to the grip, Enter, Tab to "Put here", Enter
 * Each move posts to the place endpoint (training/views.board_place) and
 * the board is read again. A message says what changed, with Undo.
 *
 * Markup (templates/training/board.html and partials/planner_*.html):
 *   [data-planner]  data-place-url, data-csrf, data-sortable-src
 *   [data-drop]     a list: data-lot-day and/or data-who (absent = keep),
 *                   data-ordered (a lot: the position counts),
 *                   data-tray (only a source), data-closed (takes nothing)
 *   [data-item]     a horse: data-row (a board row) or data-horse (tray)
 *   [data-grip]     the handle inside an item
 * This file and SortableJS load only on the board page.
 */
(function () {
    'use strict';
    // The board page loads this file (not the shared bundle, which has a
    // size limit). htmx runs it again after each visit to the board: the
    // second run only starts the planner on the new page.
    if (window.TrainingPlanner) { window.TrainingPlanner.init(); return; }

    var PHONE = 640;
    var sortableLoading = null;

    function loadSortable(src) {
        if (window.Sortable) { return Promise.resolve(window.Sortable); }
        if (!sortableLoading) {
            sortableLoading = new Promise(function (resolve, reject) {
                var s = document.createElement('script');
                s.src = src;
                s.onload = function () { resolve(window.Sortable); };
                s.onerror = reject;
                document.head.appendChild(s);
            });
        }
        return sortableLoading;
    }

    function notice(kind, text, action) {
        if (window.Yardway && window.Yardway.notice) {
            var el = window.Yardway.notice(kind, text, action);
            if (el && kind === 'info') {
                // Undo stays for 10 seconds (plan 4.4).
                setTimeout(function () { if (el.isConnected) { el.remove(); } }, 10000);
            }
        }
    }

    function payloadFor(item, list, index) {
        var data = new URLSearchParams();
        if (item.dataset.row) { data.set('row', item.dataset.row); }
        if (item.dataset.horse) { data.set('horse', item.dataset.horse); }
        if (list.dataset.lotDay !== undefined) { data.set('lot_day', list.dataset.lotDay); }
        if (list.dataset.who !== undefined) { data.set('who', list.dataset.who); }
        if (list.hasAttribute('data-ordered') && index !== null && index !== undefined) {
            data.set('position', String(index));
        }
        return data;
    }

    function post(root, data) {
        return fetch(root.dataset.placeUrl, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Accept': 'application/json',
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': root.dataset.csrf,
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: data.toString()
        }).then(function (response) {
            return response.json().catch(function () {
                return { ok: false, message: 'The move was not saved. Try again.' };
            });
        });
    }

    function refresh() {
        // Read the board again: the counts, the leads tags, the tray.
        var url = window.location.pathname + window.location.search;
        if (window.htmx) {
            return window.htmx.ajax('GET', url, {
                target: '#main-content', select: '#main-content', swap: 'outerHTML'
            });
        }
        window.location.reload();
        return Promise.resolve();
    }

    function undoData(undo) {
        var data = new URLSearchParams();
        Object.keys(undo).forEach(function (key) {
            if (undo[key] !== null && undo[key] !== undefined) { data.set(key, String(undo[key])); }
        });
        return data;
    }

    function send(root, item, list, index) {
        root.classList.add('is-saving');
        return post(root, payloadFor(item, list, index)).then(function (answer) {
            return refresh().then(function () {
                if (!answer.ok) {
                    notice('error', answer.message);
                    return;
                }
                notice('info', answer.message, answer.undo ? {
                    label: 'Undo',
                    run: function () {
                        var fresh = document.querySelector('[data-planner]');
                        if (!fresh) { return; }
                        post(fresh, undoData(answer.undo)).then(function (back) {
                            refresh().then(function () {
                                notice(back.ok ? 'info' : 'error', back.ok ? 'Undone.' : back.message);
                            });
                        });
                    }
                } : null);
            });
        }).catch(function () {
            refresh();
            notice('error', 'The move was not saved: no answer from the server.');
        });
    }

    // ── Tap, then tap ──────────────────────────────────────────────────
    function cancelChoice(root) {
        var chosen = root.querySelector('[data-item].is-chosen');
        if (chosen) { chosen.classList.remove('is-chosen'); }
        root.classList.remove('is-choosing');
        Array.prototype.forEach.call(root.querySelectorAll('[data-put]'), function (b) { b.remove(); });
        return chosen;
    }

    function choose(root, item) {
        var name = item.dataset.name || 'the horse';
        root.classList.add('is-choosing');
        item.classList.add('is-chosen');
        var first = null;
        Array.prototype.forEach.call(root.querySelectorAll('[data-drop]'), function (list) {
            if (list.hasAttribute('data-tray') || list.hasAttribute('data-closed')) { return; }
            if (list === item.parentElement && !list.hasAttribute('data-ordered')) { return; }
            var button = document.createElement('button');
            button.type = 'button';
            button.className = 'planner-put';
            button.setAttribute('data-put', '');
            button.textContent = 'Put here';
            button.setAttribute('aria-label', 'Put ' + name + ' in ' + (list.dataset.label || 'this place'));
            button.addEventListener('click', function () {
                cancelChoice(root);
                var index = list.hasAttribute('data-ordered') ? list.querySelectorAll('[data-item]').length : null;
                send(root, item, list, index);
            });
            list.insertAdjacentElement('afterend', button);
            if (!first) { first = button; }
        });
        if (first) { first.focus(); }
        notice('info', 'Choose where ' + name + ' goes. Escape to stop.');
    }

    function bindTaps(root) {
        root.addEventListener('click', function (event) {
            var grip = event.target.closest('[data-grip]');
            if (!grip || !root.contains(grip)) { return; }
            event.preventDefault();
            var item = grip.closest('[data-item]');
            var before = cancelChoice(root);
            if (before !== item) { choose(root, item); }
        });
        root.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && root.classList.contains('is-choosing')) {
                var item = cancelChoice(root);
                if (item) { var grip = item.querySelector('[data-grip]'); if (grip) { grip.focus(); } }
            }
        });
    }

    // ── Drag ───────────────────────────────────────────────────────────
    function bindDrag(root, Sortable) {
        if (window.innerWidth < PHONE) { return; }      // PL4: tap, then tap on a phone
        Array.prototype.forEach.call(root.querySelectorAll('[data-drop]'), function (list) {
            Sortable.create(list, {
                group: { name: 'planner', pull: true, put: !list.hasAttribute('data-tray') && !list.hasAttribute('data-closed') },
                draggable: '[data-item]',
                handle: '[data-grip]',
                sort: list.hasAttribute('data-ordered'),
                forceFallback: true,            // one way for mouse and touch
                fallbackOnBody: true,
                delayOnTouchOnly: true,
                delay: 150,
                animation: 120,
                emptyInsertThreshold: 24,   // an empty lot, rider or cell takes a drop near it
                ghostClass: 'is-ghost',
                chosenClass: 'is-chosen',
                onStart: function () { cancelChoice(root); root.classList.add('is-dragging'); },
                // In a rider column or a grid cell the order does not count, and
                // the horse's preview stays hidden (CSS): it does not push the
                // rows about. The list under the pointer is outlined instead.
                onMove: function (event) {
                    var old = root.querySelector('[data-drop].is-over');
                    if (old && old !== event.to) { old.classList.remove('is-over'); }
                    event.to.classList.add('is-over');
                    return true;
                },
                onEnd: function (event) {
                    root.classList.remove('is-dragging');
                    var over = root.querySelector('[data-drop].is-over');
                    if (over) { over.classList.remove('is-over'); }
                    if (event.to === event.from && event.oldIndex === event.newIndex) { return; }
                    send(root, event.item, event.to, event.newIndex);
                }
            });
        });
    }

    function init() {
        var root = document.querySelector('[data-planner]');
        if (!root || root.dataset.plannerReady) { return; }
        root.dataset.plannerReady = '1';
        bindTaps(root);
        loadSortable(root.dataset.sortableSrc).then(function (Sortable) {
            if (Sortable && document.body.contains(root)) { bindDrag(root, Sortable); }
        }).catch(function () { /* tap, then tap still works */ });
    }

    window.TrainingPlanner = { init: init };
    // A pop-up that saves swaps #main-content by hand (popup.js refreshMain):
    // no script runs and htmx sends no event. Start the new board's planner
    // from the shared hook, as the other pages' scripts do.
    window.Yardway = window.Yardway || {};
    var previousHook = window.Yardway.afterMainSwap;
    window.Yardway.afterMainSwap = function (main, responseText) {
        if (previousHook) { previousHook(main, responseText); }
        init();
    };
    document.addEventListener('DOMContentLoaded', init);
    document.addEventListener('htmx:afterSettle', init);
    if (document.readyState !== 'loading') { init(); }
}());
