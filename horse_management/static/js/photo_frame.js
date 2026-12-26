/* The small round picture of a horse: move and zoom the photo in it
 * (templates/horses/partials/photo_frame_form.html).
 *
 * The person drags the photo behind a round window. The form sends the
 * centre of the window as a percentage of the photo, and the zoom. The
 * server cuts the same square (core/images.py, frame_box).
 *
 * Only this form loads the file (data-page-script, templates/base.html),
 * so the form waits for photo-frame:ready.
 */
(function (root) {
    'use strict';

    // ── Pure helpers, unit-tested in tests/photo_frame.test.js ──

    var MIN_ZOOM = 100;
    var MAX_ZOOM = 400;

    function clamp(value, low, high) { return Math.min(Math.max(value, low), high); }

    /** The square to show, in pixels of the photo. The same sum as frame_box. */
    function frameBox(width, height, x, y, zoom) {
        var side = Math.min(width, height) * 100 / clamp(zoom, MIN_ZOOM, MAX_ZOOM);
        return {
            left: clamp(width * x / 100 - side / 2, 0, width - side),
            top: clamp(height * y / 100 - side / 2, 0, height - side),
            side: side
        };
    }

    /** The centre of the square after a move of dx, dy pixels of the photo. */
    function moveFrame(width, height, frame, dx, dy) {
        var box = frameBox(width, height, frame.x, frame.y, frame.zoom);
        var left = clamp(box.left - dx, 0, width - box.side);
        var top = clamp(box.top - dy, 0, height - box.side);
        return {
            x: (left + box.side / 2) * 100 / width,
            y: (top + box.side / 2) * 100 / height,
            zoom: frame.zoom
        };
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { frameBox: frameBox, moveFrame: moveFrame };
    }
    if (!root.document) { return; }

    function register() {
        root.Alpine.data('photoFrame', function (x, y, zoom) {
            return {
                x: x, y: y, zoom: zoom,
                width: 0, height: 0,   // of the photo; 0 until it has loaded
                pointers: {},

                init: function () {
                    // A photo from the browser's cache can load before this runs.
                    if (this.$refs.photo.complete) { this.loaded(); }
                },

                loaded: function () {
                    this.width = this.$refs.photo.naturalWidth;
                    this.height = this.$refs.photo.naturalHeight;
                },

                get photoStyle() {
                    if (!this.width) { return 'opacity: 0'; }
                    var box = frameBox(this.width, this.height, this.x, this.y, +this.zoom);
                    // Percentages of the window, so its size on the screen does not matter.
                    return 'width: ' + (this.width / box.side * 100) + '%;'
                        + 'height: ' + (this.height / box.side * 100) + '%;'
                        + 'left: ' + (-box.left / box.side * 100) + '%;'
                        + 'top: ' + (-box.top / box.side * 100) + '%;';
                },

                /** Move the photo by dx, dy pixels of the screen. */
                move: function (dx, dy) {
                    if (!this.width) { return; }
                    var side = frameBox(this.width, this.height, this.x, this.y, +this.zoom).side;
                    var scale = side / this.$refs.stage.clientWidth;
                    var next = moveFrame(this.width, this.height,
                        { x: this.x, y: this.y, zoom: +this.zoom }, dx * scale, dy * scale);
                    this.x = next.x;
                    this.y = next.y;
                },

                zoomTo: function (value) { this.zoom = Math.round(clamp(value, MIN_ZOOM, MAX_ZOOM)); },

                spread: function () {
                    var p = Object.values(this.pointers);
                    return p.length === 2 ? Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) : 0;
                },

                down: function (event) {
                    this.$refs.stage.setPointerCapture(event.pointerId);
                    this.pointers[event.pointerId] = { x: event.clientX, y: event.clientY };
                },

                drag: function (event) {
                    var last = this.pointers[event.pointerId];
                    if (!last) { return; }
                    var before = this.spread();
                    var count = Object.keys(this.pointers).length;
                    this.pointers[event.pointerId] = { x: event.clientX, y: event.clientY };
                    // Two fingers: each moves the photo by its half, and the
                    // distance between them is the zoom.
                    this.move((event.clientX - last.x) / count, (event.clientY - last.y) / count);
                    if (before) { this.zoomTo(this.zoom * this.spread() / before); }
                },

                up: function (event) { delete this.pointers[event.pointerId]; },

                key: function (event) {
                    var step = { ArrowLeft: [10, 0], ArrowRight: [-10, 0], ArrowUp: [0, 10], ArrowDown: [0, -10] }[event.key];
                    if (!step) { return; }
                    event.preventDefault();
                    this.move(step[0], step[1]);
                },

                reset: function () { this.x = 50; this.y = 50; this.zoom = 100; }
            };
        });
        root.photoFrameReady = true;
        root.dispatchEvent(new Event('photo-frame:ready'));
    }
    if (root.Alpine) { register(); } else { root.document.addEventListener('alpine:init', register); }
})(typeof window !== 'undefined' ? window : globalThis);
