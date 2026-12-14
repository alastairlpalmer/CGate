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

    function refresh(root) {
        // Read the board again: the counts, the leads tags, the tray. The
        // source is the planner (hx-push-url="false"), not <body>: a move
        // adds no entry to the browser history. A failed read resolves;
        // the caller sees that the old root is still on the page.
        var url = window.location.pathname + window.location.search;
        if (window.htmx) {
            return Promise.resolve(window.htmx.ajax('GET', url, {
                source: root, target: '#main-content', select: '#main-content', swap: 'outerHTML'
            })).catch(function () { /* the old board stays */ });
        }
        window.location.reload();
        return Promise.resolve();
    }

    // After a move the board is new: put the focus back on the moved horse
    // (its grip), else on the page, so a keyboard user does not start again
    // from the top.
    function focusAfter(rowId) {
        var grip = rowId ? document.querySelector('[data-planner] [data-item][data-row="' + rowId + '"] [data-grip]') : null;
        var main = document.getElementById('main-content');
        if (grip && grip.offsetParent !== null) { grip.focus(); return; }
        if (main) {
            if (!main.hasAttribute('tabindex')) { main.setAttribute('tabindex', '-1'); }
            main.focus();
        }
    }

    // Save, read the board again, then say what changed. The board is never
    // left dimmed: the old root clears "saving" when the read did not
    // replace it, and the message says the save and the read apart.
    function settle(root, answer) {
        var stale = root.isConnected;
        root.classList.remove('is-saving');
        if (!answer) {
            notice('error', 'The move was not saved: no answer from the server.');
            return;
        }
        if (!answer.ok) {
            notice('error', answer.message);
            return;
        }
        var text = answer.message + (stale ? ' The board did not refresh: reload the page.' : '');
        notice('info', text, answer.undo ? {
            label: 'Undo',
            run: function () {
                var fresh = document.querySelector('[data-planner]');
                if (!fresh) { return; }
                fresh.classList.add('is-saving');
                post(fresh, undoData(answer.undo)).then(function (back) {
                    return refresh(fresh).then(function () {
                        fresh.classList.remove('is-saving');
                        notice(back.ok ? 'info' : 'error', back.ok ? 'Undone.' : back.message);
                        focusAfter(back.ok ? answer.undo.row : null);
                    });
                }, function () {
                    fresh.classList.remove('is-saving');
                    notice('error', 'Undo did not work: no answer from the server.');
                });
            }
        } : null);
        focusAfter(answer.undo && answer.undo.row);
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
            return refresh(root).then(function () { settle(root, answer); });
        }, function () {
            return refresh(root).then(function () { settle(root, null); });
        });
    }

    // ── Tap, then tap ──────────────────────────────────────────────────
    // The chosen horse is kept here, not read back from a class: Sortable
    // has its own class (is-drag-chosen) and takes it off on mouseup, before
    // the click that must cancel the choice.
    var chosenItem = null;

    function cancelChoice(root) {
        var chosen = chosenItem && root.contains(chosenItem) ? chosenItem : null;
        chosenItem = null;
        Array.prototype.forEach.call(root.querySelectorAll('[data-item].is-chosen'), function (el) {
            el.classList.remove('is-chosen');
        });
        root.classList.remove('is-choosing');
        Array.prototype.forEach.call(root.querySelectorAll('[data-put], [data-choose-hint]'), function (b) { b.remove(); });
        return chosen;
    }

    function choose(root, item) {
        var name = item.dataset.name || 'the horse';
        root.classList.add('is-choosing');
        item.classList.add('is-chosen');
        chosenItem = item;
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
        // Said in the planner, not as a message: a message would take the
        // place of the last move's Undo, and it would outlive the choice.
        var hint = document.createElement('p');
        hint.className = 'planner-hint';
        hint.setAttribute('data-choose-hint', '');
        hint.setAttribute('role', 'status');
        hint.textContent = 'Choose where ' + name + ' goes. Tap the grip again or press Escape to stop.';
        root.insertAdjacentElement('afterbegin', hint);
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
        // PL4: tap, then tap on a phone. The width can change (a turned
        // tablet, a narrower window): drag goes off and on with it.
        var wide = window.matchMedia('(min-width: ' + PHONE + 'px)');
        var sortables = [];
        Array.prototype.forEach.call(root.querySelectorAll('[data-drop]'), function (list) {
            sortables.push(Sortable.create(list, {
                disabled: !wide.matches,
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
                chosenClass: 'is-drag-chosen',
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
            }));
        });
        function follow() {
            if (!root.isConnected) { stopFollowing(); return; }
            sortables.forEach(function (sortable) { sortable.option('disabled', !wide.matches); });
        }
        function stopFollowing() {
            if (wide.removeEventListener) { wide.removeEventListener('change', follow); } else { wide.removeListener(follow); }
        }
        if (wide.addEventListener) { wide.addEventListener('change', follow); } else { wide.addListener(follow); }
    }

    function init() {
        var root = document.querySelector('[data-planner]');
        if (!root || root.dataset.plannerReady) { return; }
        root.dataset.plannerReady = '1';      // CSS: the grips show from now (no JS, no grips)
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
    // afterSwap, before the new board is painted: its grips do not blink.
    document.addEventListener('htmx:afterSwap', init);
    document.addEventListener('htmx:afterSettle', init);
    if (document.readyState !== 'loading') { init(); }
}());
