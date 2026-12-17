// The racing yard in 3D, in Home's hero (templates/marketing/home.html; your
// request of 16 December 2026): the yard, the office and the billing desk on
// floating islands, with cards in the colours of the Features tiles.
// The small script in the page's head decides first (wants3d, the same test):
// on a screen at least 1024 x 600 px with WebGL, and with no request to save
// data, it puts "yard-3d" on <html>. The hero then shows the still picture of
// the yard in place of "Location to Horse View" (home.input.css), so nothing
// moves when the scene comes. This file loads the scene
// (static/marketing/yard/yard.js, about 230 KB compressed) as soon as the page
// is parsed; the page head preloads it on a big screen, so it starts at once. When the scene is ready it
// fades in over the picture and its pause button shows (WCAG 2.2.2). If WebGL
// fails, the picture stays. The scene's source: tools/yard_hero.
(function (root, factory) {
    var api = factory();
    if (typeof module === 'object' && module.exports) { module.exports = api; }
    else { api.start(root.document, root); }
}(typeof self !== 'undefined' ? self : this, function () {
    'use strict';

    var MEDIA = '(min-width: 1024px) and (min-height: 600px)';

    // Show the 3D yard? win: the window (matchMedia, WebGL2RenderingContext, navigator).
    function wants3d(win) {
        var connection = win.navigator && win.navigator.connection;
        return !!(win.matchMedia && win.matchMedia(MEDIA).matches && win.WebGL2RenderingContext &&
            !(connection && connection.saveData));
    }

    function start(doc, win) {
        var stage = doc.querySelector('[data-yard-stage]');
        if (!stage || !doc.documentElement.classList.contains('yard-3d')) { return; }
        var canvas = stage.querySelector('canvas[data-yard]');
        var still = function () { stage.classList.add('is-still'); };
        canvas.addEventListener('yard:ready', function () { stage.classList.add('is-live'); });
        canvas.addEventListener('yard:error', still);
        var load = function () {
            var script = doc.createElement('script');
            script.src = stage.getAttribute('data-yard-src');
            script.async = true;
            script.onerror = still;
            doc.head.appendChild(script);
        };
        // at once (this file is deferred, so the page is parsed): the page head already asked for
        // yard.js (a preload), so the scene starts as soon as it is ready, not after every image
        load();
    }

    return { MEDIA: MEDIA, wants3d: wants3d, start: start };
}));
