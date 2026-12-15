/**
 * Updates, owner first (templates/owner_updates/inbox.html and
 * workspace_page.html). Only these pages load it, through the
 * [data-page-script] loader in base.html: every other page does not carry
 * it (core/tests/test_phone_speed.py).
 *
 * - A photo is sent the moment it is picked: it shows at once, then goes
 *   on the horse's photos and is ticked on the update
 *   (owner_updates.views.update_photo). On a phone it is made smaller
 *   first (Yardway.shrinkPhoto, js/photo_quick_add.js).
 * - A click on a horse under an owner opens the owner and takes the pane
 *   to that horse.
 * - After an owner's email is sent, the pane goes on to the next owner.
 * - From `lg`, with no owner picked, the first one opens: the right-hand
 *   side is the place where the work is done, so it is not left empty.
 * - The list is read again after each change in the pane (#updates-refresh);
 *   the owner in the pane stays marked in it.
 *
 * The pure helpers are unit-tested in tests/owner_updates_page.test.js.
 */
(function (root) {
    'use strict';

    // ── Pure helpers ──

    /** The owner after `pk` in `pks`, else the one before, else null. */
    function nextAfter(pks, pk) {
        var i = pks.indexOf(String(pk));
        if (i < 0) { return pks.length ? pks[0] : null; }
        if (i + 1 < pks.length) { return pks[i + 1]; }
        return i > 0 ? pks[i - 1] : null;
    }

    /** How many more photos the update can take. */
    function roomFor(ticked, sending, max) {
        return Math.max(0, max - ticked - sending);
    }

    /** "Sending 1 photo…", "Sending 3 photos…". */
    function sendingLabel(n) {
        return 'Sending ' + n + ' photo' + (n === 1 ? '' : 's') + '…';
    }

    var api = { nextAfter: nextAfter, roomFor: roomFor, sendingLabel: sendingLabel };
    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
        return;
    }
    if (root.__ownerUpdatesPage) { return; }
    root.__ownerUpdatesPage = true;

    var doc = root.document;
    var DESKTOP = '(min-width: 1024px)';
    var ROW = '[data-split-row]';

    function list() { return doc.getElementById('updates-list'); }
    function paneContent() { return doc.getElementById('update-preview-content'); }
    function paneOwner() {
        var content = paneContent();
        var pane = doc.getElementById('update-preview');
        if (!content || (pane && pane.hidden)) { return null; }
        return content.getAttribute('data-preview-for');
    }
    function rowPks() {
        var box = list();
        if (!box) { return []; }
        return Array.prototype.map.call(box.querySelectorAll(ROW), function (row) {
            return row.getAttribute('data-split-pk');
        });
    }
    function openOwner(pk) {
        var box = list();
        var row = box && box.querySelector(ROW + '[data-split-pk="' + pk + '"]');
        var link = row && row.querySelector('[data-split-link]');
        // A click on the row's link is what js/split_view.js listens for.
        if (link) { link.click(); }
    }

    // ── The owner in the pane stays marked after the list is read again ──

    function markRows() {
        var pk = paneOwner();
        var box = list();
        if (!box) { return; }
        Array.prototype.forEach.call(box.querySelectorAll(ROW), function (row) {
            var on = pk !== null && row.getAttribute('data-split-pk') === pk;
            row.classList.toggle('is-selected', on);
            if (on) { row.setAttribute('aria-current', 'true'); } else { row.removeAttribute('aria-current'); }
        });
    }

    // ── A horse under an owner: open the owner at that horse ──

    var focusPart = null;   // {owner, part}

    function showPart() {
        if (!focusPart || paneOwner() !== focusPart.owner) { return; }
        var content = paneContent();
        var part = focusPart.part;
        focusPart = null;
        var target = part === 'note'
            ? content.querySelector('[data-testid="update-note"]')
            : content.querySelector('[data-horse-card="' + part.replace('horse-', '') + '"]');
        if (!target) { return; }
        target.scrollIntoView({ block: 'start', behavior: 'smooth' });
        target.classList.add('ring-2', 'ring-forest');
        root.setTimeout(function () { target.classList.remove('ring-2', 'ring-forest'); }, 1600);
    }

    doc.addEventListener('click', function (e) {
        var part = e.target.closest && e.target.closest('[data-focus-part]');
        var row = part && part.closest(ROW);
        if (!row) { return; }
        focusPart = { owner: row.getAttribute('data-split-pk'), part: part.getAttribute('data-focus-part') };
        // The owner may be in the pane already: then nothing loads.
        root.setTimeout(showPart, 50);
    }, true);

    // ── After a send: the next owner ──

    var advanceTo = null;

    doc.addEventListener('updates:sent', function (e) {
        var sent = e.detail && e.detail.owner;
        advanceTo = sent ? nextAfter(rowPks(), sent) : null;
    });

    // ── The first owner, from lg, when none is picked ──

    function openFirst() {
        if (!root.matchMedia(DESKTOP).matches || paneOwner() !== null) { return; }
        var pks = rowPks();
        if (pks.length) { openOwner(pks[0]); }
    }

    function soon(fn) {
        // After js/split_view.js has put back the owner it remembers.
        root.setTimeout(fn, 200);
    }

    doc.addEventListener('htmx:afterSwap', function (e) {
        var target = e.target;
        if (!target) { return; }
        if (target.id === 'updates-list') {
            markRows();
            if (advanceTo !== null) {
                var to = advanceTo;
                advanceTo = null;
                var pks = rowPks();
                if (pks.indexOf(String(to)) < 0) { to = pks[0]; }
                if (to && to !== paneOwner()) { openOwner(to); }
            }
        } else if (target.id === 'update-preview-body') {
            markRows();
            showPart();
        } else if (target.id === 'main-content') {
            soon(openFirst);
        }
        // A form opened in place: the cursor goes to the yard's word.
        var form = target.matches && target.matches('[data-horse-card], [data-testid="update-note"]')
            ? target.querySelector('form textarea') : null;
        if (form) { form.focus({ preventScroll: true }); }
    });

    // ── Photos, sent the moment they are picked ──

    function csrfToken(form) {
        var input = form && form.querySelector('input[name="csrfmiddlewaretoken"]');
        return input ? input.value : '';
    }

    function setBusy(picker, change) {
        var count = (parseInt(picker.getAttribute('data-sending') || '0', 10) || 0) + change;
        picker.setAttribute('data-sending', String(count));
        var form = picker.closest('form');
        if (form) {
            Array.prototype.forEach.call(form.querySelectorAll('button[type="submit"]'), function (button) {
                button.disabled = count > 0;
            });
        }
        var status = picker.querySelector('[data-photo-status]');
        if (status && count > 0) { status.textContent = sendingLabel(count); }
        return count;
    }

    function say(picker, text) {
        var status = picker.querySelector('[data-photo-status]');
        if (status) { status.textContent = text; }
    }

    function placeholder(file) {
        var tile = doc.createElement('div');
        tile.className = 'relative';
        tile.setAttribute('data-photo-sending', '');
        var img = doc.createElement('img');
        img.className = 'w-full aspect-square rounded-md object-cover opacity-60';
        img.alt = '';
        try { img.src = URL.createObjectURL(file); } catch (err) { /* no preview */ }
        var label = doc.createElement('span');
        label.className = 'absolute inset-x-1 bottom-1 rounded bg-white/90 px-1 text-[11px] text-charcoal';
        label.textContent = 'Sending…';
        tile.appendChild(img);
        tile.appendChild(label);
        return tile;
    }

    function failed(tile, text) {
        var label = tile.querySelector('span');
        if (label) {
            label.textContent = text;
            label.className = 'absolute inset-x-1 bottom-1 rounded bg-white/95 px-1 text-[11px] text-error-red';
        }
        var remove = doc.createElement('button');
        remove.type = 'button';
        remove.className = 'absolute -top-1.5 -right-1.5 w-7 h-7 rounded-full bg-charcoal/80 text-white text-sm';
        remove.setAttribute('aria-label', 'Remove');
        remove.textContent = '×';
        remove.addEventListener('click', function () { tile.remove(); });
        tile.appendChild(remove);
    }

    function send(picker, file) {
        var grid = picker.querySelector('[data-photo-grid]');
        var tile = placeholder(file);
        grid.appendChild(tile);
        var none = picker.querySelector('[data-photo-none]');
        if (none) { none.hidden = true; }
        var shrink = root.Yardway && root.Yardway.shrinkPhoto;
        return Promise.resolve(shrink ? shrink(file) : file).then(function (ready) {
            var data = new FormData();
            data.append('photo', ready, ready.name || 'photo.jpg');
            return fetch(picker.getAttribute('data-upload-url'), {
                method: 'POST',
                body: data,
                credentials: 'same-origin',
                headers: { 'X-CSRFToken': csrfToken(picker.closest('form')) }
            });
        }).then(function (response) {
            return response.text().then(function (text) {
                if (!response.ok) {
                    failed(tile, response.status === 400 && text.length < 200 ? text : 'Not sent. Try again.');
                    return false;
                }
                var holder = doc.createElement('div');
                holder.innerHTML = text.trim();
                var made = holder.querySelector('[data-photo-tile]');
                var old = tile.querySelector('img');
                if (old && old.src.indexOf('blob:') === 0) { URL.revokeObjectURL(old.src); }
                if (made) { tile.replaceWith(made); } else { tile.remove(); }
                return true;
            });
        }).catch(function () {
            failed(tile, 'Not sent. Check the signal, then try again.');
            return false;
        });
    }

    doc.addEventListener('change', function (e) {
        var input = e.target;
        if (!input.matches || !input.matches('[data-photo-input]')) { return; }
        var picker = input.closest('[data-photo-picker]');
        if (!picker || !input.files || !input.files.length) { return; }
        var files = Array.prototype.slice.call(input.files);
        // They are sent now, so Save must not send them again.
        input.value = '';
        var max = parseInt(picker.getAttribute('data-max') || '6', 10);
        var ticked = picker.querySelectorAll('input[name="photos"]:checked').length;
        var busy = parseInt(picker.getAttribute('data-sending') || '0', 10) || 0;
        var room = roomFor(ticked, busy, max);
        if (files.length > room) {
            say(picker, room
                ? 'Only ' + room + ' more: an update has ' + max + ' photos at most.'
                : 'An update has ' + max + ' photos at most. Untick one first.');
            files = files.slice(0, room);
        }
        // One at a time: a phone holds a full-size photo in memory while
        // it is made smaller.
        var good = 0;
        files.reduce(function (chain, file) {
            setBusy(picker, 1);
            return chain.then(function () { return send(picker, file); }).then(function (ok) {
                if (ok) { good += 1; }
                if (setBusy(picker, -1) === 0 && good) {
                    say(picker, good === 1 ? 'Photo added. It is ticked to send.' : good + ' photos added. They are ticked to send.');
                }
            });
        }, Promise.resolve());
    });

    // ── Start ──

    function start() {
        markRows();
        soon(openFirst);
    }
    if (doc.readyState === 'loading') { doc.addEventListener('DOMContentLoaded', start); } else { start(); }
})(typeof window !== 'undefined' ? window : globalThis);
