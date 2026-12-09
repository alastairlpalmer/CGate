/* Photo lightbox (templates/includes/_photo_lightbox.html).
 *
 * Any element with `data-lightbox-src` opens the full-screen viewer:
 *
 *   data-lightbox-src      full-resolution image URL (required)
 *   data-lightbox-title    heading, e.g. the horse name
 *   data-lightbox-caption  small line under the photo, e.g. age / colour / sex
 *   data-lightbox-href     optional link out of the viewer, e.g. the horse page
 *   data-lightbox-group    name of the set to step through (swipe, arrow keys,
 *                          arrow buttons). Triggers with the same name, in
 *                          page order, make one gallery; a trigger with no
 *                          group stands alone.
 *   data-lightbox-thumb    small image for the strip in the viewer. Without
 *                          it, the trigger's own <img> is used, then the
 *                          photo itself.
 *   data-lightbox-details  JSON list of {label, value, href} rows for the
 *                          details panel (href optional, same site only).
 *                          Without it, the panel shows the caption.
 *   data-lightbox-actions  JSON object {delete, profile, next}: the
 *                          addresses the buttons in the panel post to, and
 *                          the page to show after (same site only).
 *                          Without it, the panel has no such buttons.
 *
 * Zoom, drag, pinch and swipe are in static/js/lightbox_zoom.js.
 *
 * The listeners run in the capture phase and stop the event, so a trigger
 * inside a boosted <a> (a horse-list row) shows the photo instead of
 * navigating. Without Alpine the event is left alone and the link works as
 * before, so the viewer is an enhancement and never a dead end.
 */
(function () {
    'use strict';

    // Rows for the details panel. Text only: the template shows each value
    // with x-text. A link must stay on this site.
    function detailsFrom(raw) {
        var rows;
        if (!raw) { return []; }
        try { rows = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch (e) { return []; }
        if (!Array.isArray(rows)) { return []; }
        return rows.filter(function (row) {
            return row && row.label && row.value !== undefined && row.value !== null && row.value !== '';
        }).map(function (row) {
            return { label: String(row.label), value: String(row.value), href: local(row.href) };
        });
    }

    // A link or a form address must stay on this site: one "/" at the start.
    function local(url) {
        return typeof url === 'string' && url.charAt(0) === '/' && url.charAt(1) !== '/' ? url : '';
    }

    // The addresses that "Delete" and "Use as profile picture" post to.
    function actionsFrom(raw) {
        var set = null;
        if (raw) {
            try { set = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch (e) { set = null; }
        }
        set = set && typeof set === 'object' ? set : {};
        return { 'delete': local(set['delete']), profile: local(set.profile), next: local(set.next) };
    }

    // The second part of the viewer, once.
    var moreAsked = false;
    function loadMore() {
        var src = window.YARDWAY_LIGHTBOX_ZOOM;
        if (moreAsked || !src) { return; }
        moreAsked = true;
        var tag = document.createElement('script');
        tag.src = src;
        document.head.appendChild(tag);
    }

    function photoFrom(el) {
        var img = el.querySelector ? el.querySelector('img') : null;
        return {
            src: el.getAttribute('data-lightbox-src'),
            thumb: el.getAttribute('data-lightbox-thumb') ||
                   (img ? (img.currentSrc || img.getAttribute('src')) : '') || '',
            title: el.getAttribute('data-lightbox-title') || '',
            caption: el.getAttribute('data-lightbox-caption') || '',
            href: el.getAttribute('data-lightbox-href') || '',
            details: detailsFrom(el.getAttribute('data-lightbox-details')),
            actions: actionsFrom(el.getAttribute('data-lightbox-actions'))
        };
    }

    // The photos to step through: the trigger's group, in page order. A
    // trigger with no group (or the only one in its group) shows on its own.
    // Hidden triggers are dropped — the horse list holds every horse twice,
    // once in the phone cards and once in the desktop table, and only the
    // set on screen should be stepped through.
    function galleryFor(el) {
        var group = el.getAttribute('data-lightbox-group');
        var alone = { photos: [photoFrom(el)], index: 0 };
        if (!group) { return alone; }
        var sel = '[data-lightbox-src][data-lightbox-group="' +
                  group.replace(/"/g, '\\"') + '"]';
        var els = Array.prototype.slice.call(document.querySelectorAll(sel))
            .filter(function (node) { return node.getClientRects().length > 0; });
        var index = els.indexOf(el);
        if (index < 0) { return alone; }
        return { photos: els.map(photoFrom), index: index };
    }

    document.addEventListener('alpine:init', function () {
        Alpine.store('lightbox', {
            open: false,
            photos: [],
            index: 0,
            src: '',
            title: '',
            caption: '',
            href: '',
            loading: true,
            failed: false,
            shownSrc: '',   // the photo the <img> has now
            details: [],
            actions: actionsFrom(null),
            opener: null,   // the trigger element, for focus return
            // Zoom, drag, pinch, swipe and the Tab trap are in
            // static/js/lightbox_zoom.js, which loads when the viewer first
            // opens (so each page does not pay for it). Until then these do
            // nothing, and the photo is at its normal size.
            scale: 1,
            maxScale: 4,
            zoomed: false,
            dragging: false,
            transform: '',
            resetZoom: function () {},
            zoomTo: function () {},
            zoomStep: function () {},
            wheel: function () {},
            pointerDown: function () {},
            pointerMove: function () {},
            pointerUp: function () {},
            pointerCancel: function () {},
            trapTab: function () {},

            show: function (gallery, opener) {
                var self = this;
                this.photos = gallery.photos;
                this.opener = opener || null;
                this.open = true;
                loadMore();
                // The phone's Back button closes the viewer (overlay_back.js).
                if (window.Yardway && Yardway.overlay) {
                    Yardway.overlay.opened('lightbox', function () { self.close(); }, function () { return self.open; });
                }
                this.at(gallery.index);
                document.documentElement.classList.add('overflow-hidden');
                // The panel is display:none until Alpine applies x-show
                Alpine.nextTick(function () {
                    var panel = document.getElementById('lightbox-panel');
                    if (panel) { panel.focus({ preventScroll: true }); }
                });
            },

            at: function (i) {
                var photo = this.photos[i];
                if (!photo) { return; }
                this.index = i;
                this.src = photo.src;
                this.title = photo.title;
                this.caption = photo.caption;
                this.href = photo.href;
                this.details = detailsFrom(photo.details);
                this.actions = actionsFrom(photo.actions);
                // The same photo again (a click on the lit small photo) is
                // already loaded: no load event will come.
                this.loading = photo.src !== this.shownSrc;
                this.shownSrc = photo.src;
                this.failed = false;
                this.resetZoom();
                this.preload();
                this.showThumb();
            },

            // Keeps the lit small photo in view in a long strip.
            showThumb: function () {
                if (!window.Alpine) { return; }
                Alpine.nextTick(function () {
                    var lit = document.querySelector('#lightbox-panel .lb-thumb.is-active');
                    if (lit && lit.scrollIntoView) { lit.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
                });
            },

            // The photo either side is fetched now, so a swipe shows it at once.
            preload: function () {
                var self = this;
                [this.index - 1, this.index + 1].forEach(function (i) {
                    var photo = self.photos[self.wrap(i)];
                    if (photo) { (new Image()).src = photo.src; }
                });
            },

            wrap: function (i) {
                var n = this.photos.length;
                return n ? ((i % n) + n) % n : 0;
            },

            step: function (by) {
                if (this.photos.length < 2) { return; }
                this.at(this.wrap(this.index + by));
            },

            next: function () { this.step(1); },
            prev: function () { this.step(-1); },

            close: function () {
                if (!this.open) { return; }
                this.open = false;
                if (window.Yardway && Yardway.overlay) { Yardway.overlay.closed('lightbox'); }
                var opener = this.opener;
                this.opener = null;
                this.shownSrc = '';
                this.resetZoom();
                // The pop-up sheet locks scrolling too — leave its lock alone.
                var popup = window.Alpine ? Alpine.store('popup') : null;
                if (!popup || !popup.open) {
                    document.documentElement.classList.remove('overflow-hidden');
                }
                if (opener && document.body.contains(opener)) {
                    opener.focus({ preventScroll: true });
                }
            }
        });
    });

    function triggerFor(node) {
        return node && node.closest ? node.closest('[data-lightbox-src]') : null;
    }

    // Returns false when the viewer cannot open (Alpine not started yet), so
    // the caller leaves the event alone and the underlying link still works.
    function openViewer(el) {
        if (!window.Alpine || !Alpine.store('lightbox')) { return false; }
        Alpine.store('lightbox').show(galleryFor(el), el);
        return true;
    }

    document.addEventListener('click', function (e) {
        // Let people open the photo in a new tab or window as usual.
        if (e.button > 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) { return; }
        var el = triggerFor(e.target);
        if (!el || !openViewer(el)) { return; }
        e.preventDefault();
        e.stopPropagation();
    }, true);

    document.addEventListener('keydown', function (e) {
        var store = window.Alpine ? Alpine.store('lightbox') : null;
        if (store && store.open &&
            (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
            store.step(e.key === 'ArrowRight' ? 1 : -1);
            e.preventDefault();
            return;
        }
        if (e.key !== 'Enter' && e.key !== ' ' && e.key !== 'Spacebar') { return; }
        var el = triggerFor(e.target);
        if (!el || el !== e.target || !openViewer(el)) { return; }
        e.preventDefault();
        e.stopPropagation();
    }, true);
})();
