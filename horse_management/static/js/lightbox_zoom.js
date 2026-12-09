/* The second part of the photo viewer (static/js/lightbox.js loads it when
 * the viewer first opens; templates/base.html gives the address).
 *
 * In the viewer the photo can be made larger: a click with a mouse, a
 * double tap, the mouse wheel, a pinch, or the + and - keys (0 puts it
 * back). A drag moves a photo that is larger than the stage. A swipe steps
 * through the gallery only while the photo is at its normal size. Tab stays
 * in the viewer.
 *
 * The photo is drawn at `scale`, moved by tx/ty pixels from the centre of
 * the stage. `zoomed` and `transform` are what the template reads.
 */
(function () {
    'use strict';

    var MAX_SCALE = 4;          // 4x is enough to read a wound or a marking
    var CLICK_SCALE = 2.5;      // what a click or a double tap zooms to
    var DRAG_MIN_PX = 5;        // less movement than this is a click
    var DOUBLE_TAP_MS = 320;
    var SWIPE_MIN_PX = 45;      // shorter drags are a tap or a stray finger
    var SWIPE_MAX_MS = 800;     // slower drags are a hold, not a swipe

    function clamp(n, lo, hi) { return Math.max(lo, Math.min(hi, n)); }

    var more = {
        tx: 0,
        ty: 0,
        maxScale: MAX_SCALE,
        pointers: {},   // pointers that are down on the photo area
        gesture: null,  // the drag or pinch in progress
        lastTap: 0,     // time of the last touch tap, for a double tap

        // What the template reads, after each change.
        draw: function () {
            this.zoomed = this.scale > 1.01;
            this.transform = 'transform: translate(' + this.tx + 'px, ' + this.ty + 'px) scale(' + this.scale + ')';
        },

        // ── Zoom ──────────────────────────────────────────────────
        resetZoom: function () {
            this.scale = 1; this.tx = 0; this.ty = 0;
            this.dragging = false; this.gesture = null; this.pointers = {};
            this.draw();
        },

        // The stage and the photo at its normal size, for the limits.
        box: function () {
            var pic = document.querySelector('#lightbox-panel [data-lightbox-pic]');
            var img = pic ? pic.querySelector('img.lb-img') : null;
            if (!pic || !img) { return null; }
            var r = pic.getBoundingClientRect();
            return { left: r.left, top: r.top, w: r.width, h: r.height,
                     iw: img.offsetWidth, ih: img.offsetHeight };
        },

        // The photo cannot be moved off the stage.
        limit: function () {
            var b = this.box();
            if (!b) { return; }
            var mx = Math.max(0, (b.iw * this.scale - b.w) / 2);
            var my = Math.max(0, (b.ih * this.scale - b.h) / 2);
            this.tx = clamp(this.tx, -mx, mx);
            this.ty = clamp(this.ty, -my, my);
            this.draw();
        },

        // Zoom to `scale`, keeping the point (clientX, clientY) still.
        // With no point, the centre of the stage stays still.
        zoomTo: function (scale, clientX, clientY) {
            var b = this.box();
            var next = clamp(scale, 1, MAX_SCALE);
            if (!b || this.loading || this.failed) { return; }
            var px = clientX === undefined ? 0 : clientX - (b.left + b.w / 2);
            var py = clientY === undefined ? 0 : clientY - (b.top + b.h / 2);
            var k = next / this.scale;
            this.tx = px - (px - this.tx) * k;
            this.ty = py - (py - this.ty) * k;
            this.scale = next;
            if (next <= 1.01) { this.scale = 1; this.tx = 0; this.ty = 0; }
            this.limit();
        },

        zoomBy: function (factor, clientX, clientY) {
            this.zoomTo(this.scale * factor, clientX, clientY);
        },

        // The + and - buttons and keys go through fixed sizes, so two
        // presses of - always give the normal size again.
        zoomStep: function (direction) {
            var levels = [1, 1.5, CLICK_SCALE, MAX_SCALE];
            var now = this.scale, next = now, i;
            if (direction > 0) {
                for (i = 0; i < levels.length; i += 1) { if (levels[i] > now + 0.01) { next = levels[i]; break; } }
            } else {
                for (i = levels.length - 1; i >= 0; i -= 1) { if (levels[i] < now - 0.01) { next = levels[i]; break; } }
            }
            this.zoomTo(next);
        },

        toggleZoom: function (clientX, clientY) {
            if (this.zoomed) { this.zoomTo(1); } else { this.zoomTo(CLICK_SCALE, clientX, clientY); }
        },

        wheel: function (e) {
            this.zoomBy(Math.exp(-e.deltaY * 0.0015), e.clientX, e.clientY);
        },

        // ── Pointer: drag, pinch, swipe, click ────────────────────
        pointerDown: function (e) {
            if (e.pointerType === 'mouse' && e.button !== 0) { return; }
            this.pointers[e.pointerId] = { x: e.clientX, y: e.clientY };
            var ids = Object.keys(this.pointers);
            if (e.currentTarget && e.currentTarget.setPointerCapture) {
                try { e.currentTarget.setPointerCapture(e.pointerId); } catch (err) { /* gone */ }
            }
            if (ids.length === 2) {
                var a = this.pointers[ids[0]], b = this.pointers[ids[1]];
                this.gesture = { kind: 'pinch', dist: Math.hypot(a.x - b.x, a.y - b.y) || 1,
                                 scale: this.scale };
            } else if (ids.length === 1) {
                this.gesture = { kind: 'drag', x: e.clientX, y: e.clientY, tx: this.tx, ty: this.ty,
                                 at: Date.now(), moved: false, onPhoto: !!(e.target && e.target.closest &&
                                 e.target.closest('img.lb-img')), type: e.pointerType };
            }
        },

        pointerMove: function (e) {
            var g = this.gesture;
            if (!g || !this.pointers[e.pointerId]) { return; }
            this.pointers[e.pointerId] = { x: e.clientX, y: e.clientY };
            if (g.kind === 'pinch') {
                var ids = Object.keys(this.pointers);
                if (ids.length < 2) { return; }
                var a = this.pointers[ids[0]], b = this.pointers[ids[1]];
                var dist = Math.hypot(a.x - b.x, a.y - b.y) || 1;
                this.zoomTo(g.scale * dist / g.dist, (a.x + b.x) / 2, (a.y + b.y) / 2);
                g.scale = this.scale; g.dist = dist;
                return;
            }
            var dx = e.clientX - g.x, dy = e.clientY - g.y;
            if (!g.moved && Math.hypot(dx, dy) < DRAG_MIN_PX) { return; }
            g.moved = true;
            if (this.zoomed) {
                this.dragging = true;
                this.tx = g.tx + dx; this.ty = g.ty + dy;
                this.limit();
            }
        },

        pointerUp: function (e) {
            var g = this.gesture;
            if (!this.pointers[e.pointerId]) { return; }
            delete this.pointers[e.pointerId];
            this.dragging = false;
            if (!g) { return; }
            if (g.kind === 'pinch') {
                // The finger that stays down must not start a swipe.
                if (!Object.keys(this.pointers).length) { this.gesture = null; }
                return;
            }
            this.gesture = null;
            var dx = e.clientX - g.x, dy = e.clientY - g.y;
            if (g.moved) {
                // A swipe is long, quick, and more sideways than up or
                // down. Only at the normal size: a drag on a zoomed photo
                // moves the photo.
                if (!this.zoomed && g.type !== 'mouse' &&
                    Math.abs(dx) >= SWIPE_MIN_PX && Math.abs(dx) >= Math.abs(dy) * 1.5 &&
                    Date.now() - g.at <= SWIPE_MAX_MS) {
                    this.step(dx < 0 ? 1 : -1);
                }
                return;
            }
            if (!g.onPhoto) { return; }
            if (g.type === 'mouse') { this.toggleZoom(e.clientX, e.clientY); return; }
            // Touch and pen: the second of two quick taps.
            if (Date.now() - this.lastTap < DOUBLE_TAP_MS) {
                this.lastTap = 0;
                this.toggleZoom(e.clientX, e.clientY);
            } else {
                this.lastTap = Date.now();
            }
        },

        pointerCancel: function (e) {
            delete this.pointers[e.pointerId];
            this.dragging = false;
            if (!Object.keys(this.pointers).length) { this.gesture = null; }
        },

        // Tab stays in the viewer while it is open.
        trapTab: function (e) {
            var panel = document.getElementById('lightbox-panel');
            if (!panel) { return; }
            var items = Array.prototype.slice.call(panel.querySelectorAll(
                'a[href], button:not([disabled])')).filter(function (el) {
                return el.getClientRects().length > 0;
            });
            if (!items.length) { e.preventDefault(); return; }
            var first = items[0], last = items[items.length - 1];
            var active = document.activeElement;
            if (e.shiftKey && (active === first || active === panel)) { e.preventDefault(); last.focus(); }
            else if (!e.shiftKey && active === last) { e.preventDefault(); first.focus(); }
        }
    };

    function install() {
        var store = window.Alpine ? Alpine.store('lightbox') : null;
        if (!store) { return false; }
        Object.keys(more).forEach(function (key) { store[key] = more[key]; });
        store.resetZoom();
        return true;
    }

    if (!install()) { document.addEventListener('alpine:init', function () { setTimeout(install, 0); }); }

    document.addEventListener('keydown', function (e) {
        var store = window.Alpine ? Alpine.store('lightbox') : null;
        if (!store || !store.open || e.metaKey || e.ctrlKey || e.altKey) { return; }
        if (e.key === '0') { store.zoomTo(1); }
        else if (e.key === '+' || e.key === '=') { store.zoomStep(1); }
        else if (e.key === '-') { store.zoomStep(-1); }
        else { return; }
        e.preventDefault();
    }, true);
})();
