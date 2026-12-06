/**
 * Locations on a phone — the map page and its three-height sheet.
 *
 * Drives templates/locations/_phone_map.html:
 *   - the sheet's peek / half / full snap heights, by tap or by drag
 *   - the site selector
 *   - filtering and sorting the list, in the browser
 *   - picking a location, from a row, a map badge or the shape itself, and
 *     loading its detail into the sheet over htmx
 *
 * Rows, badges and site items all stay ordinary links or buttons that
 * work without any of this; what is here only saves the page load.
 */
(function (root) {
    'use strict';

    // ── Pure helpers, unit-tested in tests/locations_mobile.test.js ──

    var SNAPS = ['peek', 'half', 'full'];

    /** The next height a tap on the handle asks for. */
    function nextSnap(current) {
        var i = SNAPS.indexOf(current);
        return SNAPS[(i + 1) % SNAPS.length];
    }

    /**
     * Which height a drag landed on.
     *
     * `visible` is the sheet's height in pixels when the finger lifts, and
     * `heights` the pixel height of each snap. The nearest one wins —
     * there is no "put it away" here, because the list is the page's
     * second half and a phone in a gateway should never lose it.
     */
    function snapFromHeight(visible, heights) {
        var best = SNAPS[0];
        var gap = Infinity;
        SNAPS.forEach(function (key) {
            var d = Math.abs(visible - heights[key]);
            if (d < gap) { gap = d; best = key; }
        });
        return best;
    }

    /** Does a row survive the filter? `state` is the location's rest state. */
    function rowPasses(filter, state, count) {
        if (filter === 'occupied') { return count > 0; }
        if (filter === 'rested') { return state === 'rested'; }
        return true;
    }

    /** Sort comparator for two rows, most-horses or longest-rested first. */
    function compareRows(mode, a, b) {
        if (mode === 'rest') {
            if (b.rest !== a.rest) { return b.rest - a.rest; }
        } else if (b.count !== a.count) {
            return b.count - a.count;
        }
        return a.name.localeCompare(b.name);
    }

    var api = {
        SNAPS: SNAPS,
        nextSnap: nextSnap,
        snapFromHeight: snapFromHeight,
        rowPasses: rowPasses,
        compareRows: compareRows
    };
    root.YardwayLocationsMobile = api;
    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
        return;
    }

    // ── DOM wiring ──

    function page() { return document.querySelector('[data-phone-map]'); }
    function sheet() { return document.querySelector('[data-loc-sheet]'); }

    var state = { snap: 'peek', pk: null, filter: 'all', sort: 'horses', kind: 'all' };

    // The Fields | Barns | All filter is shared with the rail and the
    // cards (static/js/locations_board.js, docs/LOCATIONS_FILTERS_PLAN.md 3).
    function kinds() { return window.YardwayLocationsBoard; }

    /** The kind the sheet shows: the choice, where the sheet has the
     *  filter. A site with no barn has no filter, and shows all. */
    function kindNow() {
        var p = page();
        return p && p.querySelector('[data-kind-filter]') ? state.kind : 'all';
    }

    function passes(r) {
        var K = kinds();
        return rowPasses(state.filter, r.state, r.count) && (!K || K.kindPasses(kindNow(), r.kind));
    }

    function order(a, b) {
        var K = kinds();
        var sort = K ? K.sortFor(kindNow(), state.sort) : state.sort;
        return K ? K.orderRows(sort, a, b) : compareRows(sort, a, b);
    }

    // The map dims the other kind and hides its names.
    function sendKind() {
        var p = page();
        if (!p) { return; }
        window.dispatchEvent(new CustomEvent('yardway:map-kind', {
            detail: { site: p.getAttribute('data-site'), kind: kindNow() }
        }));
    }

    /** The filter, and the sort buttons: no "Longest rested" for Barns. */
    function applyKindTools() {
        var p = page();
        var K = kinds();
        if (!p || !K) { return; }
        var kind = kindNow();
        K.markKind(p.querySelector('[data-kind-filter]'), kind);
        var sort = K.sortFor(kind, state.sort);
        p.querySelectorAll('[data-loc-sort]').forEach(function (b) {
            var mode = b.getAttribute('data-loc-sort');
            b.classList.toggle('is-active', mode === sort);
            if (mode === 'rest') { b.hidden = kind === 'barn'; }
        });
    }

    function mappedBox() { return document.querySelector('[data-loc-mapped]'); }

    function rowsIn(container) {
        return Array.prototype.slice.call(container.querySelectorAll('[data-loc-row]'));
    }

    function readRow(el) {
        return {
            el: el,
            pk: el.getAttribute('data-pk'),
            count: parseInt(el.getAttribute('data-count'), 10) || 0,
            rest: parseInt(el.getAttribute('data-rest'), 10),
            state: el.getAttribute('data-state') || '',
            name: el.getAttribute('data-name') || '',
            kind: el.getAttribute('data-kind') || 'field'
        };
    }

    function setSnap(key) {
        var panel = sheet();
        if (!panel) { return; }
        state.snap = key;
        panel.classList.remove('is-peek', 'is-half', 'is-full');
        panel.classList.add('is-' + key);
        var hint = document.querySelector('[data-loc-hint]');
        if (hint) { hint.textContent = key === 'full' ? 'Show map' : 'Full list'; }
    }

    // How far the sheet is pushed down right now. offsetTop is where
    // layout put it and the client rect is where the transform left it,
    // so the gap between the two is the translate — whichever snap, or a
    // half-finished animation, set it.
    function pushedDown(panel) {
        var parent = panel.offsetParent;
        if (!parent) { return 0; }
        return panel.getBoundingClientRect().top
            - (parent.getBoundingClientRect().top + panel.offsetTop);
    }

    /** How much of the sheet is showing, in pixels. */
    function showing(panel) {
        return panel.offsetHeight - pushedDown(panel);
    }

    // The three resting heights, read from the stylesheet rather than
    // repeated here where they would drift from it. Measured once: this
    // swaps the class three times, and doing that at the start of every
    // drag made the first frame the most expensive one.
    var snapPx = null;

    function snapHeights() {
        var panel = sheet();
        if (!panel) { return null; }
        if (snapPx) { return snapPx; }
        var was = panel.className;
        var out = {};
        // The snap classes carry a transition, so the sheet's position
        // right after a class swap is still the old one — measured with
        // the transition on, all three snaps come back as wherever the
        // sheet happens to be sitting, and every drag then lands back
        // where it started. Measure with it off.
        panel.style.transition = 'none';
        SNAPS.forEach(function (key) {
            panel.className = was.replace(/is-(peek|half|full)/, 'is-' + key);
            out[key] = showing(panel);
        });
        panel.className = was;
        void panel.offsetHeight;        // settle back before animating again
        panel.style.transition = '';
        snapPx = out;
        return out;
    }

    // The snaps are percentages, so they move with the window.
    window.addEventListener('resize', function () { snapPx = null; });
    window.addEventListener('orientationchange', function () { snapPx = null; });

    // ── Filtering and sorting, in the browser ──

    function applyList() {
        var box = mappedBox();
        if (!box) { return; }
        var rows = rowsIn(box).map(readRow);
        var shown = 0;
        rows.forEach(function (r) {
            var on = passes(r);
            r.el.hidden = !on;
            if (on) { shown++; }
        });
        // Appending in order re-sorts in place; hidden rows come along, so
        // clearing a filter never reshuffles what is already on screen.
        // Fields come before barns.
        rows.sort(order);
        rows.forEach(function (r) { box.appendChild(r.el); });
        // Only a filter that hid everything earns the note. A site with
        // no boundaries at all has none of these rows to begin with, and
        // the block below it says so far better.
        var loose = applyUnmapped();
        // Only a filter that hid everything earns the note. A site with
        // no boundaries at all has none of these rows to begin with, and
        // the block below it says so far better.
        var empty = document.querySelector('[data-loc-empty]');
        if (empty) { empty.hidden = shown > 0 || loose > 0 || rows.length === 0; }
        applyKindTools();
        markRows();
    }

    // The block of locations with no boundary. It keeps its place at the
    // end of the list — sorting it beside the mapped ones would suggest a
    // position it does not have — but the filter and the sort still apply
    // inside it. On a site with no map this block is the whole list, and
    // until November 2026 the two sort buttons did nothing there.
    function applyUnmapped() {
        var box = document.querySelector('[data-loc-unmapped]');
        if (!box) { return 0; }
        var rows = rowsIn(box).map(readRow);
        var shown = 0;
        rows.forEach(function (r) {
            var on = passes(r);
            r.el.hidden = !on;
            if (on) { shown++; }
        });
        // The rows come after the block's heading, so an append in order
        // sorts them and leaves the heading first.
        rows.sort(order);
        rows.forEach(function (r) { box.appendChild(r.el); });
        box.hidden = shown === 0;
        var count = box.querySelector('[data-loc-unmapped-count]');
        if (count) { count.textContent = String(shown); }
        return shown;
    }

    function markRows() {
        var p = page();
        if (!p) { return; }
        p.querySelectorAll('[data-loc-row]').forEach(function (el) {
            el.classList.toggle('is-selected', state.pk !== null && el.getAttribute('data-pk') === state.pk);
        });
        p.querySelectorAll('[data-map-badge]').forEach(function (el) {
            el.classList.toggle('is-highlight', state.pk !== null && el.dataset.mapBadge === state.pk);
        });
    }

    // ── Picking a field ──

    function previewUrl(pk) {
        var p = page();
        var template = p ? p.getAttribute('data-preview-url') : '';
        return template ? template.replace('/0/', '/' + pk + '/') : '';
    }

    function select(pk) {
        var p = page();
        var detail = document.getElementById('loc-sheet-detail');
        var list = document.querySelector('[data-loc-list]');
        if (!p || !detail || !pk) { return; }
        var changed = state.pk !== String(pk);
        state.pk = String(pk);
        detail.hidden = false;
        if (list) { list.hidden = true; }
        // The phone's Back button goes back to the list (overlay_back.js).
        if (window.Yardway && Yardway.overlay) {
            Yardway.overlay.opened('location', clearSelection, function () { return state.pk !== null && !!page(); });
        }
        if (changed && window.htmx) {
            // `select` is named because htmx.ajax with no source element
            // falls back to <body>, whose hx-select is #main-content for
            // the boosted navigation — a partial holds none, and the
            // sheet would come back empty.
            htmx.ajax('GET', previewUrl(state.pk), {
                // The leaf that carries hx-push-url="false"; naming the
                // shell instead would hand that override to every link
                // inside it.
                source: p.querySelector('[data-preview-source]') || p,
                target: '#loc-sheet-detail',
                select: '#loc-sheet-content',
                swap: 'innerHTML'
            }).catch(function () { /* said by js/connection.js */ });
        }
        var rising = state.snap === 'peek';
        if (rising) { setSnap('half'); }
        markRows();
        // Aim the map at what was picked, so the sheet and the map agree.
        // The map keeps its fit clear of the sheet, so it must measure the
        // sheet where it stops, not on its way up.
        var site = p.getAttribute('data-site');
        var pk = parseInt(state.pk, 10);
        var aim = function () {
            window.dispatchEvent(new CustomEvent('yardway:map-focus', {
                detail: { site: site, highlight: pk }
            }));
        };
        if (rising) { whenSheetStops(aim); } else { aim(); }
    }

    /** Run `then` once the sheet has finished its move to a snap. */
    function whenSheetStops(then) {
        var panel = sheet();
        var done = false;
        function go() {
            if (done) { return; }
            done = true;
            if (panel) { panel.removeEventListener('transitionend', onEnd); }
            then();
        }
        function onEnd(e) {
            if (e.target === panel && e.propertyName === 'transform') { go(); }
        }
        // No move to wait for: reduced motion turns the transition off.
        if (!panel || parseFloat(getComputedStyle(panel).transitionDuration) === 0) { go(); return; }
        panel.addEventListener('transitionend', onEnd);
        // A move that is cut short sends no transitionend.
        setTimeout(go, 400);
    }

    function clearSelection() {
        var detail = document.getElementById('loc-sheet-detail');
        var list = document.querySelector('[data-loc-list]');
        state.pk = null;
        if (window.Yardway && Yardway.overlay) { Yardway.overlay.closed('location'); }
        if (detail) { detail.hidden = true; }
        if (list) { list.hidden = false; }
        markRows();
    }

    // ── Site selector ──

    function toggleSites(force) {
        var menu = document.getElementById('loc-site-menu');
        var pill = document.querySelector('[data-loc-action="sites"]');
        if (!menu || !pill) { return; }
        var open = force === undefined ? menu.hidden : force;
        menu.hidden = !open;
        pill.setAttribute('aria-expanded', open ? 'true' : 'false');
        var chevron = pill.querySelector('[data-loc-chevron]');
        if (chevron) { chevron.style.transform = open ? 'rotate(180deg)' : ''; }
    }

    // ── Events ──

    // Capture, not bubble: hx-boost listens on <body>, so a row that is
    // also a link would start navigating before a bubbling handler ran.
    document.addEventListener('click', function (e) {
        var p = page();
        if (!p || !e.target.closest) { return; }
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) { return; }

        // The site selector is teleported into the app bar, so it sits
        // outside the page element: match on the hooks, not on ancestry.
        var action = e.target.closest('[data-loc-action]');
        if (action) {
            var what = action.getAttribute('data-loc-action');
            if (what === 'cycle') { e.preventDefault(); e.stopPropagation(); setSnap(nextSnap(state.snap)); return; }
            if (what === 'sites') { e.preventDefault(); e.stopPropagation(); toggleSites(); return; }
            if (what === 'back') { e.preventDefault(); e.stopPropagation(); clearSelection(); return; }
        }

        var filter = e.target.closest('[data-loc-filter]');
        if (filter && p.contains(filter)) {
            e.preventDefault();
            state.filter = filter.getAttribute('data-loc-filter');
            p.querySelectorAll('[data-loc-filter]').forEach(function (b) {
                b.classList.toggle('is-active', b === filter);
            });
            applyList();
            return;
        }

        var sort = e.target.closest('[data-loc-sort]');
        if (sort && p.contains(sort)) {
            e.preventDefault();
            state.sort = sort.getAttribute('data-loc-sort');
            applyList();
            return;
        }

        var kind = e.target.closest('[data-loc-kind]');
        if (kind && p.contains(kind) && kinds()) {
            e.preventDefault();
            state.kind = kinds().restoreKind(kind.getAttribute('data-loc-kind'));
            kinds().saveKind(state.kind);
            applyList();
            sendKind();
            return;
        }

        var badge = e.target.closest('[data-map-badge]');
        if (badge && p.contains(badge)) {
            e.preventDefault();
            e.stopPropagation();
            select(badge.dataset.mapBadge);
            return;
        }

        var row = e.target.closest('[data-loc-row]');
        if (row && p.contains(row)) {
            e.preventDefault();
            e.stopPropagation();
            select(row.getAttribute('data-pk'));
        }
    }, true);

    // A tap on the map's own shapes, relayed by static/js/location_map.js
    // because Leaflet layers are not in the DOM to delegate from.
    window.addEventListener('yardway:map-pick', function (e) {
        if (!page() || !e.detail) { return; }
        if (e.detail.pk) { select(String(e.detail.pk)); }
        else if (state.pk) { clearSelection(); }
    });

    document.addEventListener('click', function (e) {
        var menu = document.getElementById('loc-site-menu');
        if (!menu || menu.hidden) { return; }
        if (e.target.closest && e.target.closest('.loc-site-slot')) { return; }
        toggleSites(false);
    });

    document.addEventListener('keydown', function (e) {
        if (e.key !== 'Escape' || !page()) { return; }
        var menu = document.getElementById('loc-site-menu');
        if (menu && !menu.hidden) { toggleSites(false); return; }
        if (state.pk) { clearSelection(); }
    });

    // ── Dragging the sheet ──

    var drag = null;

    function scrollBox() { return document.querySelector('.loc-sheet-scroll'); }

    function dragStart(e) {
        var panel = sheet();
        if (!panel) { return; }
        var box = scrollBox();
        var inList = box && box.contains(e.target);
        // The list scrolls; only a pull from the very top of it is a drag.
        if (inList && box.scrollTop > 0) { return; }
        drag = {
            y: e.touches[0].clientY,
            // Where the sheet is, not where its class says it should be:
            // a finger landing mid-animation picks it up where it looks.
            from: showing(panel),
            height: panel.offsetHeight,
            heights: snapHeights(),
            inList: inList,
            moved: false,
            frame: 0
        };
        panel.classList.add('is-dragging');
    }

    function dragMove(e) {
        var panel = sheet();
        if (!drag || !panel) { return; }
        var delta = drag.y - e.touches[0].clientY;   // up is positive
        // Pulling up inside the list with the sheet already full is the
        // list being read, not the sheet being moved.
        if (drag.inList && state.snap === 'full' && delta > 0) { return; }
        drag.moved = drag.moved || Math.abs(delta) > 4;
        if (!drag.moved) { return; }
        if (e.cancelable) { e.preventDefault(); }
        drag.visible = Math.max(0, drag.from + delta);
        paint(panel);
    }

    // One write per frame: touchmove reports faster than the screen
    // redraws, and a second write in the same frame is work nobody sees.
    function paint(panel) {
        if (!drag || drag.frame) { return; }
        if (!window.requestAnimationFrame) { place(panel); return; }
        drag.frame = requestAnimationFrame(function () {
            if (!drag) { return; }
            drag.frame = 0;
            place(panel);
        });
    }

    function place(panel) {
        panel.style.transform =
            'translateY(' + Math.max(0, drag.height - drag.visible) + 'px)';
    }

    function dragEnd() {
        var panel = sheet();
        if (!drag || !panel) { return; }
        if (drag.frame && window.cancelAnimationFrame) { cancelAnimationFrame(drag.frame); }
        panel.classList.remove('is-dragging');
        panel.style.transform = '';
        var moved = drag.moved;
        var visible = drag.visible;
        var heights = drag.heights;
        drag = null;
        if (!moved || visible === undefined || !heights) { return; }
        setSnap(snapFromHeight(visible, heights));
    }

    // The whole sheet is the handle. A 22 px strip was the only way to
    // move it, which is a hard target for a thumb in a gateway.
    function bindDrag() {
        var panel = sheet();
        if (!panel || panel.dataset.dragBound) { return; }
        panel.dataset.dragBound = '1';
        panel.addEventListener('touchstart', dragStart, { passive: true });
        panel.addEventListener('touchmove', dragMove, { passive: false });
        panel.addEventListener('touchend', dragEnd);
        panel.addEventListener('touchcancel', dragEnd);
    }

    // ── Setting up, and doing it again after a swap ──

    function setUp() {
        if (!page()) { return; }
        // Peek leaves the screen to the map. A site with no boundaries
        // has no map to leave it to, so its list opens at half height
        // instead of under an empty screen.
        var start = page().querySelector('.loc-phone-nomap') ? 'half' : 'peek';
        state.snap = start;
        state.pk = null;
        state.filter = 'all';
        state.sort = 'horses';
        state.kind = kinds() ? kinds().readKind() : 'all';
        // A location named in the address shows, whatever the filter was.
        var open = page().getAttribute('data-open');
        var named = open && page().querySelector('[data-loc-row][data-pk="' + open + '"]');
        if (named && kinds() && !kinds().kindPasses(state.kind, named.getAttribute('data-kind'))) { state.kind = 'all'; }
        bindDrag();
        setSnap(start);
        applyList();
        sendKind();
        // A location named in the address (?open=, from the Usage tab's
        // rest strip) opens once, as a tap on its row would.
        if (open) {
            page().removeAttribute('data-open');
            // Only when the phone shape has the screen: on a computer
            // this page is display:none and the rail opens it instead.
            if (page().offsetParent !== null && page().querySelector('[data-loc-row][data-pk="' + open + '"]')) {
                select(open);
            }
        }
    }

    // The map mounts when Leaflet has loaded, which can be after the
    // sheet set the filter: tell it again.
    window.addEventListener('yardway:map-ready', function (e) {
        var p = page();
        if (!p || !e.detail || e.detail.site !== p.getAttribute('data-site')) { return; }
        sendKind();
    });

    document.addEventListener('DOMContentLoaded', setUp);
    document.addEventListener('htmx:afterSwap', function (e) {
        if (e.target && e.target.id === 'main-content') { setUp(); }
    });
    window.Yardway = window.Yardway || {};
    var previousHook = window.Yardway.afterMainSwap;
    window.Yardway.afterMainSwap = function (main, responseText) {
        if (previousHook) { previousHook(main, responseText); }
        setUp();
    };
})(typeof window !== 'undefined' ? window : globalThis);
