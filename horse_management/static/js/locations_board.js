/**
 * The site board on a wide screen — the rail beside the map.
 *
 * Drives templates/locations/_site_board.html:
 *   - filtering and sorting the rail, in the browser
 *   - hovering a row lights its shape on the map, and pointing at a shape
 *     lights its row and scrolls the rail to it
 *   - picking a location, from a row, a badge or the shape, and loading
 *     its detail into the rail over htmx
 *   - remembering, per site and for this browser tab, the open location,
 *     the sort and the filter, so leaving the page and coming back finds
 *     it as it was (docs/LOCATIONS_PAGE_UI_PLAN.md 2.4)
 *   - the Fields | Barns | All filter, in the rail and in the cards, with
 *     the last choice kept in this browser for every site and view
 *     (docs/LOCATIONS_FILTERS_PLAN.md 3)
 *
 * The site dropdown is static/js/site_menu.js.
 *
 * The phone has its own file (locations_mobile.js) because the shapes of
 * the two pages differ; what they share is the payload, the detail
 * partial and the map component, which is where the duplication would
 * actually have cost something.
 */
(function (root) {
    'use strict';

    // ── Pure helpers, unit-tested in tests/locations_board.test.js ──

    /** Does a row survive the text filter? Both sides are already cased. */
    function matchesQuery(name, query) {
        if (!query) { return true; }
        return name.indexOf(query) !== -1;
    }

    /** Sort comparator: most horses, or longest rested, then by name. */
    function compareRows(mode, a, b) {
        if (mode === 'rest') {
            if (b.rest !== a.rest) { return b.rest - a.rest; }
        } else if (b.count !== a.count) {
            return b.count - a.count;
        }
        return a.name.localeCompare(b.name);
    }

    /** Where this tab keeps a site's board: one key per site. */
    function storageKey(site) {
        return 'yardway.locBoard.' + (site || '');
    }

    /** What to put back on arrival. A location named in the URL
     *  (?open=, from the Usage tab) wins over the one left open; a saved
     *  sort that is not one of ours falls back to the default. */
    function restoreState(saved, openPk) {
        saved = saved || {};
        var sort = saved.sort === 'rest' ? 'rest' : 'horses';
        var query = typeof saved.query === 'string' ? saved.query : '';
        var pk = openPk ? String(openPk) : (saved.pk ? String(saved.pk) : null);
        return { pk: pk, sort: sort, query: query };
    }

    // ── The Fields | Barns | All filter (docs/LOCATIONS_FILTERS_PLAN.md 3) ──

    var KINDS = ['field', 'barn', 'all'];
    // One choice for the rail, the cards and the phone sheet, kept in
    // this browser: the page starts on All, then on the last choice.
    var KIND_KEY = 'yardway.locKind';

    /** A saved kind, or All when there is none or it is not one of ours. */
    function restoreKind(saved) {
        return KINDS.indexOf(saved) !== -1 ? saved : 'all';
    }

    /** Does a row of this kind show under the filter? */
    function kindPasses(kind, rowKind) {
        return !kind || kind === 'all' || rowKind === kind;
    }

    /** The list order: fields before barns, then the sort. */
    function orderRows(mode, a, b) {
        var ka = a.kind === 'barn' ? 1 : 0;
        var kb = b.kind === 'barn' ? 1 : 0;
        if (ka !== kb) { return ka - kb; }
        return compareRows(mode, a, b);
    }

    /** A barn does not rest: "Longest rested" means nothing for Barns. */
    function sortFor(kind, sort) {
        return kind === 'barn' ? 'horses' : sort;
    }

    function readKind() {
        try { return restoreKind(localStorage.getItem(KIND_KEY)); } catch (err) { return 'all'; }
    }

    function saveKind(kind) {
        try { localStorage.setItem(KIND_KEY, kind); } catch (err) { /* private mode: the page still works */ }
    }

    /** Light the part of a filter that is chosen. */
    function markKind(filter, kind) {
        if (!filter) { return; }
        filter.querySelectorAll('[data-loc-kind]').forEach(function (btn) {
            var on = btn.getAttribute('data-loc-kind') === kind;
            btn.classList.toggle('is-active', on);
            btn.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
    }

    var api = {
        matchesQuery: matchesQuery,
        compareRows: compareRows,
        storageKey: storageKey,
        restoreState: restoreState,
        restoreKind: restoreKind,
        kindPasses: kindPasses,
        orderRows: orderRows,
        sortFor: sortFor,
        readKind: readKind,
        saveKind: saveKind,
        markKind: markKind
    };
    root.YardwayLocationsBoard = api;
    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
        return;
    }

    // ── DOM wiring ──

    function board() { return document.querySelector('[data-site-board]'); }

    var state = { pk: null, query: '', sort: 'horses', kind: 'all' };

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

    /** The kind the rail shows: the choice, where the rail has the
     *  filter. A site with no barn has no filter, and shows all. */
    function kindNow(b) {
        return b && b.querySelector('[data-kind-filter]') ? state.kind : 'all';
    }

    function rowsIn(box) {
        return Array.prototype.slice.call(box.querySelectorAll('[data-loc-row]')).map(readRow);
    }

    // ── The rail's list ──

    /** Filter and sort the rows of one box, keeping fields before barns,
     *  each under its heading where the box has them. The rows come after
     *  anything else in the box (the "Not on the map" line), so an append
     *  in order sorts them. Returns how many rows show. */
    function fillBox(box, kind, sort) {
        var rows = rowsIn(box);
        var seen = 0;
        var byKind = {};
        rows.forEach(function (r) {
            var on = kindPasses(kind, r.kind) && matchesQuery(r.name.toLowerCase(), state.query);
            r.el.hidden = !on;
            if (on) {
                seen++;
                byKind[r.kind] = (byKind[r.kind] || 0) + 1;
            }
        });
        rows.sort(function (a, b2) { return orderRows(sort, a, b2); });
        var heads = {};
        box.querySelectorAll('[data-kind-heading]').forEach(function (h) {
            heads[h.getAttribute('data-kind-heading')] = h;
        });
        var last = null;
        rows.forEach(function (r) {
            if (r.kind !== last && heads[r.kind]) { box.appendChild(heads[r.kind]); }
            last = r.kind;
            box.appendChild(r.el);
        });
        Object.keys(heads).forEach(function (k) {
            heads[k].hidden = kind !== 'all' || !byKind[k];
        });
        return seen;
    }

    function applyList() {
        var b = board();
        if (!b) { return; }
        var kind = kindNow(b);
        var sort = sortFor(kind, state.sort);
        var shown = 0;

        // One part for each site (All sites), or one part.
        var parts = b.querySelectorAll('[data-site-part]');
        (parts.length ? Array.prototype.slice.call(parts) : [b]).forEach(function (part) {
            var inPart = 0;
            part.querySelectorAll('[data-loc-mapped]').forEach(function (box) {
                inPart += fillBox(box, kind, sort);
            });
            // The block with no boundary stays at the end of its part,
            // and the sort applies inside it: on a site with no map it is
            // the whole list.
            part.querySelectorAll('[data-loc-unmapped]').forEach(function (box) {
                var seen = fillBox(box, kind, sort);
                box.hidden = seen === 0;
                var count = box.querySelector('[data-loc-unmapped-count]');
                if (count) { count.textContent = String(seen); }
                inPart += seen;
            });
            if (part !== b) { part.hidden = inPart === 0; }
            shown += inPart;
        });

        var empty = b.querySelector('[data-loc-empty]');
        if (empty) { empty.hidden = shown > 0; }
        applyHead(b, kind, sort);
        markRows();
    }

    /** The head and the tools follow the kind: the filter, the line
     *  under it, the horses, the words in the search box, the sort
     *  buttons (docs/LOCATIONS_FILTERS_PLAN.md 3.2) and the map's key
     *  (docs/LOCATIONS_COMPACT_PLAN.md 3). */
    function applyHead(b, kind, sort) {
        var filter = b.querySelector('[data-kind-filter]');
        if (filter) {
            markKind(filter, kind);
            b.querySelectorAll('[data-kind-meta]').forEach(function (m) {
                m.hidden = m.getAttribute('data-kind-meta') !== kind;
            });
            var input = b.querySelector('[data-rail-filter]');
            var words = input && input.getAttribute('data-placeholder-' + kind);
            if (words) { input.placeholder = words; }
            // The key names the colours of grass. Barns show none of them.
            var key = b.querySelector('[data-map-key]');
            if (key) { key.hidden = kind === 'barn'; }
            // Barns, and no barn is on the map: say so where the key was.
            var none = b.querySelector('[data-map-none]');
            if (none) { none.hidden = none.getAttribute('data-map-none') !== kind; }
        }
        var horses = 0;
        rowsIn(b).forEach(function (r) { if (kindPasses(kind, r.kind)) { horses += r.count; } });
        var count = b.querySelector('[data-loc-horses]');
        if (count) { count.textContent = String(horses); }
        var plural = b.querySelector('[data-loc-horses-s]');
        if (plural) { plural.textContent = horses === 1 ? '' : 's'; }
        b.querySelectorAll('[data-loc-sort]').forEach(function (x) {
            var mode = x.getAttribute('data-loc-sort');
            x.classList.toggle('is-active', mode === sort);
            if (mode === 'rest') { x.hidden = kind === 'barn'; }
        });
    }

    // The map dims the other kind and hides its names.
    function sendKind() {
        var b = board();
        if (!b) { return; }
        window.dispatchEvent(new CustomEvent('yardway:map-kind', {
            detail: { site: b.getAttribute('data-site'), kind: kindNow(b) }
        }));
    }

    // ── The cards' filter ──
    // The cards are drawn by the server, fields before barns; the filter
    // only hides. A site with nothing left to show folds away entirely.

    function applyCards() {
        var tools = document.querySelector('[data-cards-kind]');
        var list = document.getElementById('list-results');
        if (!tools || !list) { return; }
        var filter = tools.querySelector('[data-kind-filter]');
        var kind = filter ? state.kind : 'all';
        markKind(filter, kind);
        list.querySelectorAll('[data-kind]').forEach(function (el) {
            el.hidden = !kindPasses(kind, el.getAttribute('data-kind'));
        });
        list.querySelectorAll('[data-kind-heading]').forEach(function (h) {
            h.hidden = kind !== 'all';
        });
        list.querySelectorAll('[data-card-site]').forEach(function (site) {
            var any = !!site.querySelector('[data-kind]:not([hidden])');
            site.hidden = !any;
            // Fields or Barns is a question: show the answer, not a closed
            // fold. On All, a fold the filter opened closes again.
            if (any && kind !== 'all' && !site.open) {
                site.open = true;
                site.setAttribute('data-kind-opened', '');
            } else if (kind === 'all' && site.hasAttribute('data-kind-opened')) {
                site.open = false;
                site.removeAttribute('data-kind-opened');
            }
        });
    }

    // ── Remembering ──

    function save() {
        var b = board();
        if (!b) { return; }
        try {
            sessionStorage.setItem(storageKey(b.getAttribute('data-site')), JSON.stringify({
                pk: state.pk, sort: state.sort, query: state.query
            }));
        } catch (err) { /* private mode or full: the page still works */ }
    }

    function saved(site) {
        try {
            return JSON.parse(sessionStorage.getItem(storageKey(site)) || 'null');
        } catch (err) {
            return null;
        }
    }

    function markRows() {
        var b = board();
        if (!b) { return; }
        b.querySelectorAll('[data-loc-row]').forEach(function (el) {
            el.classList.toggle(
                'is-selected',
                state.pk !== null && el.getAttribute('data-pk') === state.pk
            );
        });
        b.querySelectorAll('[data-map-badge]').forEach(function (el) {
            el.classList.toggle('is-highlight', state.pk !== null && el.dataset.mapBadge === state.pk);
        });
    }

    // ── Hover, both ways ──
    // The rail and the map are two views of one thing, so pointing at a
    // location in either has to answer in the other.

    function lightRow(pk, on) {
        var b = board();
        if (!b || !pk) { return null; }
        var row = null;
        b.querySelectorAll('[data-loc-row][data-pk="' + pk + '"]').forEach(function (el) {
            el.classList.toggle('is-hover', on);
            row = el;
        });
        return row;
    }

    function hover(pk, on) {
        var b = board();
        if (!b) { return; }
        lightRow(pk, on);
        window.dispatchEvent(new CustomEvent('yardway:map-hover', {
            detail: { site: b.getAttribute('data-site'), pk: on ? pk : null }
        }));
    }

    // The other way: the pointer is on a shape on the map
    // (static/js/location_map.js lights the shape itself). The row lights
    // up, and the rail scrolls to it if it is out of sight — "nearest"
    // does not move a row that already shows.
    window.addEventListener('yardway:map-point', function (e) {
        var b = board();
        if (!b || !e.detail || e.detail.site !== b.getAttribute('data-site')) { return; }
        b.querySelectorAll('[data-loc-row].is-hover').forEach(function (el) {
            el.classList.remove('is-hover');
        });
        if (!e.detail.pk) { return; }
        var row = lightRow(String(e.detail.pk), true);
        var list = b.querySelector('[data-rail-list]');
        if (row && !row.hidden && list && !list.hidden && row.scrollIntoView) {
            row.scrollIntoView({ block: 'nearest' });
        }
    });

    // ── Picking a location ──

    function previewUrl(pk) {
        var b = board();
        var template = b ? b.getAttribute('data-preview-url') : '';
        return template ? template.replace('/0/', '/' + pk + '/') : '';
    }

    function select(pk) {
        var b = board();
        var detail = document.getElementById('loc-rail-detail');
        var list = b && b.querySelector('[data-rail-list]');
        if (!b || !detail || !pk) { return; }
        var changed = state.pk !== String(pk);
        state.pk = String(pk);
        detail.hidden = false;
        if (list) { list.hidden = true; }
        if (changed && window.htmx) {
            // `select` is named because htmx.ajax with no source element
            // falls back to <body>, whose hx-select is #main-content for
            // the boosted navigation — a partial holds none, and the rail
            // would come back empty.
            htmx.ajax('GET', previewUrl(state.pk), {
                // The leaf that carries hx-push-url="false"; naming the
                // shell instead would hand that override to every link
                // inside it.
                source: b.querySelector('[data-preview-source]') || b,
                target: '#loc-rail-detail',
                select: '#loc-sheet-content',
                swap: 'innerHTML'
            }).catch(function () { /* said by js/connection.js */ });
        }
        markRows();
        save();
        focusMap();
    }

    // The map lights the open location, keeping the person's zoom.
    function focusMap() {
        var b = board();
        if (!b) { return; }
        window.dispatchEvent(new CustomEvent('yardway:map-select', {
            detail: { site: b.getAttribute('data-site'), pk: state.pk ? parseInt(state.pk, 10) : null }
        }));
    }

    function clearSelection() {
        var b = board();
        var detail = document.getElementById('loc-rail-detail');
        var list = b && b.querySelector('[data-rail-list]');
        var had = state.pk !== null;
        state.pk = null;
        if (detail) { detail.hidden = true; }
        if (list) { list.hidden = false; }
        markRows();
        save();
        if (had) { focusMap(); }
    }

    // ── Events ──

    // The cards' filter. The cards are a view of their own, with no board.
    document.addEventListener('click', function (e) {
        if (!e.target.closest) { return; }
        var kind = e.target.closest('[data-cards-kind] [data-loc-kind]');
        if (!kind) { return; }
        e.preventDefault();
        state.kind = restoreKind(kind.getAttribute('data-loc-kind'));
        saveKind(state.kind);
        applyCards();
    });

    // Capture, not bubble: hx-boost listens on <body>, so a row that is
    // also a link would start navigating before a bubbling handler ran.
    document.addEventListener('click', function (e) {
        var b = board();
        if (!b || !e.target.closest) { return; }
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) { return; }

        var back = e.target.closest('[data-loc-action="back"]');
        if (back && b.contains(back)) {
            e.preventDefault();
            e.stopPropagation();
            clearSelection();
            return;
        }

        var sort = e.target.closest('[data-loc-sort]');
        if (sort && b.contains(sort)) {
            e.preventDefault();
            state.sort = sort.getAttribute('data-loc-sort');
            applyList();
            save();
            return;
        }

        var kind = e.target.closest('[data-loc-kind]');
        if (kind && b.contains(kind)) {
            e.preventDefault();
            state.kind = restoreKind(kind.getAttribute('data-loc-kind'));
            saveKind(state.kind);
            applyList();
            sendKind();
            return;
        }

        var target = e.target.closest('[data-loc-row], [data-loc-jump], [data-map-badge]');
        if (target && b.contains(target)) {
            e.preventDefault();
            e.stopPropagation();
            select(target.getAttribute('data-pk') || target.dataset.mapBadge);
        }
    }, true);

    document.addEventListener('input', function (e) {
        var b = board();
        if (!b || !e.target.matches || !e.target.matches('[data-rail-filter]')) { return; }
        state.query = e.target.value.trim().toLowerCase();
        applyList();
        save();
    });

    ['mouseenter', 'mouseleave'].forEach(function (kind) {
        document.addEventListener(kind, function (e) {
            var b = board();
            if (!b || !e.target.closest) { return; }
            var el = e.target.closest('[data-loc-row], [data-map-badge]');
            if (!el || !b.contains(el)) { return; }
            hover(el.getAttribute('data-pk') || el.dataset.mapBadge, kind === 'mouseenter');
        }, true);
    });

    // A tap on the map's own shapes, relayed by static/js/location_map.js.
    window.addEventListener('yardway:map-pick', function (e) {
        if (!board() || !e.detail) { return; }
        if (e.detail.pk) { select(String(e.detail.pk)); }
        else if (state.pk) { clearSelection(); }
    });

    // The map mounts when Leaflet has loaded, which can be after the
    // board put a remembered location back: tell it again.
    window.addEventListener('yardway:map-ready', function (e) {
        var b = board();
        if (!b || !e.detail || e.detail.site !== b.getAttribute('data-site')) { return; }
        sendKind();
        if (state.pk) { focusMap(); }
    });

    document.addEventListener('keydown', function (e) {
        if (e.key !== 'Escape' || !board()) { return; }
        if (state.pk) { clearSelection(); }
    });

    // ── Setting up, and doing it again after a swap ──

    function setUp() {
        state.kind = readKind();
        applyCards();
        var b = board();
        if (!b) { return; }
        var site = b.getAttribute('data-site');
        var back = restoreState(saved(site), b.getAttribute('data-open'));
        // A location named in the address shows, whatever the filter
        // was: the filter is All for this visit, and the choice is kept.
        var named = b.hasAttribute('data-open') && b.querySelector('[data-loc-row][data-pk="' + back.pk + '"]');
        if (named && !kindPasses(state.kind, named.getAttribute('data-kind'))) { state.kind = 'all'; }
        state.pk = null;
        state.query = back.query;
        state.sort = back.sort;
        var filter = b.querySelector('[data-rail-filter]');
        if (filter) { filter.value = state.query; }
        applyList();
        sendKind();
        if (b.hasAttribute('data-open')) {
            // Opened once. A reload, or Back to this page, then finds the
            // location the person left open, not the one the link named.
            b.removeAttribute('data-open');
            dropOpenFromAddress();
        }
        // Both shapes of the page come in one response. On a phone this
        // rail is display:none: it loads nothing and keeps what is saved.
        if (b.offsetParent === null) { return; }
        if (back.pk && b.querySelector('[data-loc-row][data-pk="' + back.pk + '"]')) {
            select(back.pk);
        } else {
            save();
        }
    }

    function dropOpenFromAddress() {
        if (!window.history || !history.replaceState || !window.URL) { return; }
        try {
            var url = new URL(window.location.href);
            if (!url.searchParams.has('open')) { return; }
            url.searchParams.delete('open');
            history.replaceState(history.state, '', url.pathname + url.search + url.hash);
        } catch (err) { /* an old browser keeps the address as it is */ }
    }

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
