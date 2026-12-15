// The marketing pages' only script (templates/marketing/base.html):
// the header goes solid on scroll, and the phone menu opens and closes.
(function () {
    'use strict';
    var header = document.querySelector('[data-site-header]');
    if (!header) { return; }
    var overHero = header.hasAttribute('data-over-hero');
    var solid = (header.getAttribute('data-solid-class') || '').split(' ').filter(Boolean);
    var clear = (header.getAttribute('data-clear-class') || '').split(' ').filter(Boolean);
    var button = header.querySelector('[data-menu-button]');
    var menu = document.getElementById('site-menu');
    var open = false;

    function paint() {
        var isSolid = !overHero || open || window.scrollY > 24;
        header.classList.remove.apply(header.classList, isSolid ? clear : solid);
        header.classList.add.apply(header.classList, isSolid ? solid : clear);
    }

    function setOpen(value) {
        open = value;
        if (menu) { menu.hidden = !open; }
        if (button) { button.setAttribute('aria-expanded', open ? 'true' : 'false'); }
        paint();
    }

    if (button) { button.addEventListener('click', function () { setOpen(!open); }); }
    document.addEventListener('keydown', function (e) {
        if (open && e.key === 'Escape') { setOpen(false); if (button) { button.focus(); } }
    });
    window.addEventListener('resize', function () { if (open && window.innerWidth >= 768) { setOpen(false); } });
    window.addEventListener('scroll', paint, { passive: true });
    paint();
})();

// The words that change in Home's headings: the kind of yard in the hero
// (content.HERO_YARDS), and the visit in the invoice section
// (content.INVOICE_VISITS). Each changes about every 2 seconds, round and
// round. The button beside it (in the same [data-rotate-box]) pauses and
// plays it (WCAG 2.2.2), and it also waits while the pointer is on its
// heading or the tab is hidden. With less motion asked for it does not
// move, and the button stays hidden.
document.querySelectorAll('[data-rotate]').forEach(function (word) {
    'use strict';
    var words = word.getAttribute('data-rotate').split('|');
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (still || words.length < 2) { return; }
    var heading = word.closest('h1, h2') || word;
    var box = word.closest('[data-rotate-box]');
    var toggle = box && box.querySelector('[data-rotate-toggle]');
    var hovered = false;
    var paused = false;
    var at = 0;
    heading.addEventListener('mouseenter', function () { hovered = true; });
    heading.addEventListener('mouseleave', function () { hovered = false; });
    if (toggle) {
        toggle.hidden = false;
        toggle.addEventListener('click', function () {
            paused = !paused;
            toggle.setAttribute('aria-pressed', paused ? 'true' : 'false');
            toggle.querySelector('[data-rotate-label]').textContent = paused ? 'Play the changing words' : 'Pause the changing words';
            // An <svg> has no "hidden" property: set the attribute.
            toggle.querySelector('[data-rotate-icon="pause"]').toggleAttribute('hidden', paused);
            toggle.querySelector('[data-rotate-icon="play"]').toggleAttribute('hidden', !paused);
        });
    }
    window.setInterval(function () {
        if (paused || hovered || document.hidden) { return; }
        at = (at + 1) % words.length;
        word.classList.add('is-out');
        window.setTimeout(function () {
            word.textContent = words[at];
            word.classList.remove('is-out');
        }, 250);
    }, 2000);
});

// The live numbers on the About page (marketing/stats.py): each counts up
// from 0 to its number, once, in under a second, when it first comes into
// view. The page holds the real number, so without the script, or with
// less motion asked for, the number just shows.
(function () {
    'use strict';
    var numbers = Array.prototype.slice.call(document.querySelectorAll('[data-count]'));
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!numbers.length || still || !('IntersectionObserver' in window) || !window.requestAnimationFrame) { return; }
    var format = window.Intl && window.Intl.NumberFormat ? new window.Intl.NumberFormat('en-GB') : null;
    function show(el, value) { el.textContent = format ? format.format(value) : String(value); }
    function run(el) {
        var to = parseInt(el.getAttribute('data-count'), 10) || 0;
        var start = null;
        function step(now) {
            if (start === null) { start = now; }
            var t = Math.min(1, (now - start) / 900);
            show(el, Math.round(to * (1 - Math.pow(1 - t, 3))));
            if (t < 1) { window.requestAnimationFrame(step); }
        }
        window.requestAnimationFrame(step);
    }
    var seen = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (!entry.isIntersecting) { return; }
            seen.unobserve(entry.target);
            run(entry.target);
        });
    }, { threshold: 0.6 });
    numbers.forEach(function (el) { seen.observe(el); });
})();

// Contact form (marketing/contact.html): after a send with errors, focus
// moves to the summary of them, so a screen reader reads it out and the
// keyboard starts there. A link in it puts focus in its field. Both scroll
// to the middle of the screen, where the fixed header cannot cover them.
(function () {
    'use strict';
    var summary = document.querySelector('[data-error-summary]');
    if (!summary) { return; }
    summary.focus({ preventScroll: true });
    summary.scrollIntoView({ block: 'center' });
    summary.addEventListener('click', function (e) {
        var link = e.target.closest('a[href^="#"]');
        var field = link && document.getElementById(link.getAttribute('href').slice(1));
        if (!field) { return; }
        e.preventDefault();
        field.focus({ preventScroll: true });
        field.scrollIntoView({ block: 'center' });
    });
})();

// On a phone a film's steps are folded under "Steps in this video"
// (templates/marketing/_film.html): the markup has them open, for a wide
// screen and without the script. On a wide screen they open again, as the
// button to open them shows only on a phone.
(function () {
    'use strict';
    var folds = document.querySelectorAll('[data-steps]');
    if (!folds.length || !window.matchMedia) { return; }
    var phone = window.matchMedia('(max-width: 639px)');
    function fit() {
        Array.prototype.forEach.call(folds, function (fold) { fold.open = !phone.matches; });
    }
    fit();
    if (phone.addEventListener) { phone.addEventListener('change', fit); }
})();

// Films on the feature pages (templates/marketing/feature.html). A film
// plays, without sound, while most of it is in view, and stops when it is
// not. When the visitor plays or stops a film, or picks a step, the film is
// theirs: it is not started or stopped for them again. A step button moves
// the film to that step, and the step on the screen is marked. With less
// motion asked for, a film plays only when the visitor starts it.
(function () {
    'use strict';
    var films = document.querySelectorAll('[data-film]');
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var watch = ('IntersectionObserver' in window) && !still ? new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            var film = entry.target.mkFilm;
            if (film) { film.inView(entry.isIntersecting); }
        });
    }, { threshold: 0.5 }) : null;

    Array.prototype.forEach.call(films, function (article) {
        var video = article.querySelector('video');
        if (!video) { return; }
        var buttons = article.querySelectorAll('[data-start]');
        var theirs = false;
        // play() and pause() send their events later: count the ones this
        // script asked for, so only the visitor's own make the film theirs.
        var asked = { play: 0, pause: 0 };
        video.muted = true;

        function run(action) {
            if (action === 'play' && video.paused) {
                asked.play += 1;
                var started = video.play();
                if (started && started.catch) { started.catch(function () { asked.play = 0; }); }
            } else if (action === 'pause' && !video.paused) {
                asked.pause += 1;
                video.pause();
            }
        }
        ['play', 'pause'].forEach(function (name) {
            video.addEventListener(name, function () {
                if (asked[name] > 0) { asked[name] -= 1; } else { theirs = true; }
            });
        });

        function mark() {
            var now = video.currentTime + 0.05;
            var current = -1;
            for (var i = 0; i < buttons.length; i++) {
                if (parseFloat(buttons[i].getAttribute('data-start')) <= now) { current = i; }
            }
            for (var j = 0; j < buttons.length; j++) {
                if (j === current) { buttons[j].setAttribute('aria-current', 'step'); } else { buttons[j].removeAttribute('aria-current'); }
            }
        }
        video.addEventListener('timeupdate', mark);
        Array.prototype.forEach.call(buttons, function (button) {
            button.addEventListener('click', function () {
                theirs = true;
                video.currentTime = parseFloat(button.getAttribute('data-start'));
                run('play');
                mark();
            });
        });

        if (watch) {
            article.mkFilm = { inView: function (seen) { if (!theirs) { run(seen ? 'play' : 'pause'); } } };
            watch.observe(article);
        }
    });
})();

// Feature tiles, on Home (templates/marketing/_tiles.html) and the Features page (features.html;
// your request of 15 December 2026): a row of tiles, each over the edge of the one before.
// The arrows move Home's row (the Features page has a grid, with no arrows).
// A tile's button opens its demo over the page:
// the full screen of the app (the demos of templates/marketing/see_it/,
// with their steps from content.SCROLL_DEMOS). It plays on its own; the
// scroll inside it speeds it up or takes it back. Esc or the close button
// closes it, and the focus goes back to the tile. With less motion asked
// for, the demo opens at its last step and plays only when asked.
(function () {
    'use strict';
    var box = document.querySelector('[data-tl]');
    if (!box) { return; }
    var row = box.querySelector('[data-tl-row]');
    var arrows = box.querySelector('[data-tl-arrows]');
    var over = box.querySelector('[data-tl-over]');
    var scroller = box.querySelector('[data-tl-scroll]');
    var stage = box.querySelector('[data-tl-stage]');
    var playBtn = box.querySelector('[data-tl-play]');
    var timeline = box.querySelector('[data-tl-time]');
    var nextName = box.querySelector('[data-tl-next-name]');
    var opens = Array.prototype.slice.call(box.querySelectorAll('[data-tl-open]'));
    var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var WIDE = 1280;
    var HIGH = 836;
    var demo = null;
    var openIndex = -1;
    var opener = null;
    // The buttons that open a demo show only with the script.
    box.classList.add('is-ready');

    // The demos' screens have their own styles (css/demos.css), so that Home's first load stays small. They load
    // when the page is quiet, or when the pointer comes to the tiles, and a demo opens only once they are in
    // (or after 3 seconds, with what there is).
    var cssUrl = box.getAttribute('data-tl-css');
    var cssReady = !cssUrl;
    var cssLink = null;
    var cssWaiting = [];
    function loadCss(then) {
        if (cssReady) { if (then) { then(); } return; }
        if (then) { cssWaiting.push(then); }
        if (cssLink) { return; }
        var done = function () {
            if (cssReady) { return; }
            cssReady = true;
            cssWaiting.splice(0).forEach(function (fn) { fn(); });
        };
        cssLink = document.createElement('link');
        cssLink.rel = 'stylesheet';
        cssLink.href = cssUrl;
        cssLink.addEventListener('load', done);
        cssLink.addEventListener('error', done);
        window.setTimeout(done, 3000);
        document.head.appendChild(cssLink);
    }
    function whenQuiet() {
        (window.requestIdleCallback || function (fn) { window.setTimeout(fn, 1500); })(function () { loadCss(); });
    }
    if (document.readyState === 'complete') { whenQuiet(); } else { window.addEventListener('load', whenQuiet); }
    box.addEventListener('pointerenter', function () { loadCss(); });

    // One demo: its screen, scaled to the window, and its steps.
    function makeDemo(panel) {
        var demo = panel.querySelector('[data-sd-demo]');
        var data = panel.querySelector('script[type="application/json"]');
        var win = panel.querySelector('[data-sd-window]');
        var screen = panel.querySelector('[data-sd-screen]');
        var pointer = panel.querySelector('[data-sd-pointer]');
        if (!demo || !data || !win || !screen) { return null; }
        var engine;
        try { engine = JSON.parse(data.textContent); } catch (e) { return null; }
        var steps = (engine.steps || []).slice().sort(function (a, b) { return a.at - b.at; });
        var parts = engine.parts || {};
        var names = {};
        steps.forEach(function (step) {
            (step.on || []).concat(step.off || []).forEach(function (name) { names[name] = true; });
        });
        var shown = { cam: undefined, move: undefined, click: -1 };
        var hot = null;
        var tip = null;
        var timer = 0;
        // The ring that shows a click, on the screen where the pointer is.
        var tap = document.createElement('span');
        tap.className = 'sd-tap';
        tap.setAttribute('aria-hidden', 'true');
        screen.appendChild(tap);
        demo.classList.add('has-screen');

        function offset(el) {
            var x = 0;
            var y = 0;
            while (el && el !== screen) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; }
            return { x: x, y: y };
        }
        function camera(name) {
            var w = win.clientWidth;
            var h = win.clientHeight;
            if (!w || !h) { return; }
            var r = w >= 600 || !parts[name] ? [0, 0, WIDE, HIGH] : parts[name];
            var z = Math.min(w / r[2], h / r[3]);
            var x = (w - r[2] * z) / 2 - r[0] * z;
            var y = (h - r[3] * z) / 2 - r[1] * z;
            // Never past the edge of the screen; in the middle if it is smaller than the window.
            x = WIDE * z <= w ? (w - WIDE * z) / 2 : Math.min(0, Math.max(w - WIDE * z, x));
            y = HIGH * z <= h ? (h - HIGH * z) / 2 : Math.min(0, Math.max(h - HIGH * z, y));
            demo.style.setProperty('--z', String(z));
            demo.style.setProperty('--x', x + 'px');
            demo.style.setProperty('--y', y + 'px');
        }
        function point(name) {
            if (hot) { hot.classList.remove('is-hot'); hot = null; }
            var el = name && demo.querySelector('[data-sd-at="' + name + '"]');
            if (!pointer) { return; }
            pointer.classList.toggle('is-off', !el);
            if (!el) { return; }
            var o = offset(el);
            tip = { x: o.x + el.offsetWidth / 2, y: o.y + el.offsetHeight / 2 };
            // The tip of the 48px arrow is 8px right of and 5px below its corner.
            pointer.style.setProperty('--px', (tip.x - 8) + 'px');
            pointer.style.setProperty('--py', (tip.y - 5) + 'px');
            el.classList.add('is-hot');
            hot = el;
        }
        // A click: the ring grows from the tip, the pointer presses and the part flashes.
        // It plays in full (about 0.8 s), however fast the visitor scrolls.
        function press() {
            if (!tip || still) { return; }
            tap.style.left = tip.x + 'px';
            tap.style.top = tip.y + 'px';
            demo.classList.remove('is-click');
            void demo.offsetWidth;
            demo.classList.add('is-click');
            var part = hot;
            if (part) {
                part.classList.remove('is-pressed');
                void part.offsetWidth;
                part.classList.add('is-pressed');
            }
            window.clearTimeout(timer);
            timer = window.setTimeout(function () {
                demo.classList.remove('is-click');
                if (part) { part.classList.remove('is-pressed'); }
            }, 850);
        }
        function render(q) {
            var on = {};
            var cam = engine.start || 'start';
            var move = null;
            var click = -1;
            steps.forEach(function (step) {
                if (step.at > q) { return; }
                (step.on || []).forEach(function (name) { on[name] = true; });
                (step.off || []).forEach(function (name) { on[name] = false; });
                if (step.cam) { cam = step.cam; }
                if ('move' in step) { move = step.move; }
                if (step.click) { click = step.at; }
            });
            Object.keys(names).forEach(function (name) { demo.classList.toggle(name, !!on[name]); });
            if (cam !== shown.cam) { shown.cam = cam; camera(cam); }
            var moved = move !== shown.move;
            if (moved) { shown.move = move; point(move); }
            // Only a click that the scroll goes past, down the page; none when it goes back up.
            if (click !== shown.click) {
                if (click > shown.click) {
                    // When the pointer has just moved, the click waits until it gets there.
                    if (moved && move) { window.setTimeout(press, 400); } else { press(); }
                }
                shown.click = click;
            }
        }
        // The times of its steps (0 to 1), once each, in order: for the time it takes and the timeline's keys.
        var marks = steps.map(function (step) { return step.at; }).filter(function (at, k, all) {
            return k === 0 || at !== all[k - 1];
        });
        return { render: render, resize: function () { camera(shown.cam); }, marks: marks };
    }

    // The arrows: one tile at a time.
    if (arrows && row) {
        arrows.hidden = false;
        var step = function (dir) {
            var tile = row.querySelector('[data-tl-tile]');
            row.scrollBy({ left: dir * (tile ? tile.offsetWidth - 16 : 280), behavior: still ? 'auto' : 'smooth' });
        };
        box.querySelector('[data-tl-prev]').addEventListener('click', function () { step(-1); });
        box.querySelector('[data-tl-next]').addEventListener('click', function () { step(1); });
    }
    // The open demo plays on its own (your request of 15 December 2026). The scroll is its time: playing moves
    // the scroll on a little at each frame, so the visitor's own scroll speeds it up or takes it back, and it
    // plays on from there. The timeline goes to any point; with the keyboard, ← and → go a step back or on.
    var playing = false;  // It moves on by itself.
    var held = false;     // The visitor paused it: it stays paused while they scroll.
    var ended = false;    // It came to the end of its last part.
    var played = false;   // It played this part (less motion asked for: it opens at the end, not played).
    var pos = 0;          // Where the script put the scroll, in pixels.
    var length = 16;      // The time the open part takes to play, in seconds.
    var marks = [];       // The times of its steps, 0 to 1.
    var waitUntil = 0;    // Playing waits until then: the visitor is scrolling or using the timeline.
    var frame = 0;
    var last = 0;
    var endTimer = 0;
    var ticking = false;

    function room() { return Math.max(0, scroller.scrollHeight - scroller.clientHeight); }
    function clock() { return window.performance.now(); }
    // The time a part takes: 1.2 s a step at least, and 0.75 s between the two closest steps, so the pointer
    // can move and click; 10 to 28 seconds.
    function lengthOf(times) {
        var gap = 1;
        for (var k = 1; k < times.length; k++) { gap = Math.min(gap, times[k] - times[k - 1]); }
        return Math.min(28, Math.max(10, times.length * 1.2, 0.75 / Math.max(gap, 0.01)));
    }
    function progress() {
        var r = room();
        var q = r > 0 ? Math.min(1, Math.max(0, scroller.scrollTop / r)) : 1;
        if (demo) { demo.render(q); }
        timeline.value = String(Math.round(q * 1000));
        timeline.style.setProperty('--fill', (q * 100).toFixed(2) + '%');
        var done = marks.filter(function (at) { return at <= q + 0.0005; }).length;
        timeline.setAttribute('aria-valuetext', marks.length ? 'Step ' + Math.max(1, done) + ' of ' + marks.length : '');
        return q;
    }
    function setPos(q) {
        pos = Math.min(1, Math.max(0, q)) * room();
        scroller.scrollTop = pos;
        progress();
    }
    function label() {
        playBtn.classList.toggle('is-playing', playing);
        playBtn.classList.toggle('is-ended', ended && played);
        playBtn.setAttribute('aria-label', playing ? 'Pause the demo'
            : (ended && played ? 'Play the demo again' : 'Play the demo'));
    }
    function stopLoop() {
        if (frame) { window.cancelAnimationFrame(frame); frame = 0; }
        window.clearTimeout(endTimer);
        endTimer = 0;
    }
    function play() {
        if (ended || pos >= room() - 1) { ended = false; setPos(0); }
        playing = true;
        played = true;
        held = false;
        label();
        last = clock();
        if (!frame) { frame = window.requestAnimationFrame(tick); }
    }
    function pause() {
        playing = false;
        held = true;
        window.clearTimeout(endTimer);
        endTimer = 0;
        label();
    }
    // The end of a part: the next part plays after a short wait; the end of the last part stops it.
    function atEnd() {
        if (endTimer) { return; }
        if (openPart + 1 < templates(openIndex).length) {
            endTimer = window.setTimeout(function () { endTimer = 0; show(openIndex, openPart + 1); }, 1400);
            return;
        }
        playing = false;
        ended = true;
        label();
    }
    function tick(time) {
        frame = 0;
        if (over.hidden || !demo || !playing) { return; }
        var dt = Math.min(0.1, Math.max(0, (time - last) / 1000));
        last = time;
        if (time >= waitUntil) {
            var r = room();
            pos = Math.min(r, pos + r * dt / length);
            if (Math.abs(scroller.scrollTop - pos) >= 0.5) { scroller.scrollTop = pos; }
            progress();
            if (pos >= r - 0.5) { atEnd(); }
        }
        if (playing) { frame = window.requestAnimationFrame(tick); }
    }
    // The visitor moved the demo (the scroll, the timeline or a key): playing waits, then goes on from there.
    function moved(wait) {
        waitUntil = clock() + wait;
        window.clearTimeout(endTimer);
        endTimer = 0;
        if (pos < room() - 1 && ended) {
            ended = false;
            if (!held) { play(); return; }
        }
        label();
    }
    playBtn.addEventListener('click', function () { if (playing) { pause(); } else { play(); } });
    timeline.addEventListener('input', function () {
        setPos(Number(timeline.value) / 1000);
        moved(700);
    });
    timeline.addEventListener('pointerdown', function () { waitUntil = Infinity; });
    timeline.addEventListener('pointerup', function () { moved(700); });
    // ← and →: the step before or after; Home and End: the start and the end; Page Up and Page Down: a tenth.
    timeline.addEventListener('keydown', function (e) {
        var q = Number(timeline.value) / 1000;
        var at = null;
        var here = marks.filter(function (m) { return m <= q + 0.0015; });
        var current = here.length ? here[here.length - 1] : 0;
        if (e.key === 'ArrowRight' || e.key === 'ArrowUp') {
            var after = marks.filter(function (m) { return m > q + 0.0015; });
            at = after.length ? after[0] + 0.001 : 1;
        } else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') {
            var before = marks.filter(function (m) { return m < current - 0.0005; });
            at = before.length ? before[before.length - 1] + 0.001 : 0;
        } else if (e.key === 'Home') { at = 0; }
        else if (e.key === 'End') { at = 1; }
        else if (e.key === 'PageUp') { at = q + 0.1; }
        else if (e.key === 'PageDown') { at = q - 0.1; }
        if (at === null) { return; }
        e.preventDefault();
        setPos(at);
        moved(1500);
    });

    // A tile's demo, part by part: each part is a template in the tile (data-part, its chip's name).
    var partsBox = box.querySelector('[data-tl-parts]');
    var filmLink = box.querySelector('[data-tl-film]');
    var openPart = 0;
    function templates(i) {
        return Array.prototype.slice.call(opens[i].closest('[data-tl-tile]').querySelectorAll('template[data-tl-demo]'));
    }
    function open(i, part) {
        loadCss(function () { show(i, part || 0); });
    }
    function show(i, part) {
        var button = opens[i];
        var parts = templates(i);
        var tpl = parts[part];
        stopLoop();
        stage.innerHTML = '';
        stage.appendChild(document.importNode(tpl.content, true));
        box.querySelector('[data-tl-title]').textContent = button.getAttribute('data-title');
        box.querySelector('[data-tl-line]').textContent = button.getAttribute('data-line');
        // A chip for each part, when there is more than one: the open part is pressed.
        partsBox.innerHTML = '';
        partsBox.hidden = parts.length < 2;
        if (parts.length > 1) {
            parts.forEach(function (each, p) {
                var chip = document.createElement('button');
                chip.type = 'button';
                chip.className = 'tl-chip';
                chip.textContent = each.getAttribute('data-part');
                chip.setAttribute('aria-pressed', p === part ? 'true' : 'false');
                chip.addEventListener('click', function () {
                    if (p === openPart) { return; }
                    show(i, p);
                    // The chips are made again for the new part: the focus goes to its chip.
                    partsBox.children[p].focus();
                });
                partsBox.appendChild(chip);
            });
        }
        // The full film this part is cut from, when it is on line.
        var film = tpl.getAttribute('data-film');
        filmLink.hidden = !film;
        if (film) { filmLink.href = film; }
        // Next: the next part of this tile, then the next tile.
        nextName.textContent = part + 1 < parts.length
            ? parts[part + 1].getAttribute('data-part')
            : opens[(i + 1) % opens.length].getAttribute('data-title');
        openIndex = i;
        openPart = part;
        over.hidden = false;
        document.documentElement.classList.add('tl-lock');
        demo = makeDemo(stage);
        marks = demo ? demo.marks : [];
        length = lengthOf(marks);
        if (demo) { demo.resize(); }
        ended = false;
        played = false;
        waitUntil = 0;
        // It plays from the start; with less motion asked for, it opens at its last step and waits for Play.
        if (still) {
            playing = false;
            held = true;
            setPos(1);
            ended = true;
            label();
        } else {
            setPos(0);
            play();
        }
        if (!over.contains(document.activeElement)) { box.querySelector('[data-tl-close]').focus(); }
    }
    function close() {
        stopLoop();
        playing = false;
        over.hidden = true;
        document.documentElement.classList.remove('tl-lock');
        stage.innerHTML = '';
        demo = null;
        if (opener) { opener.focus(); }
    }
    opens.forEach(function (button, i) {
        button.addEventListener('click', function () { opener = button; open(i, 0); });
    });
    box.querySelector('[data-tl-close]').addEventListener('click', close);
    box.querySelector('[data-tl-go-next]').addEventListener('click', function () {
        if (openPart + 1 < templates(openIndex).length) {
            show(openIndex, openPart + 1);
            return;
        }
        var next = (openIndex + 1) % opens.length;
        opener = opens[next];
        open(next, 0);
    });
    over.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') { close(); }
        // Keep the focus inside the open demo.
        if (e.key === 'Tab') {
            var parts = Array.prototype.filter.call(over.querySelectorAll('button, a[href], input'), function (el) {
                return el.offsetParent !== null;
            });
            var first = parts[0];
            var last = parts[parts.length - 1];
            if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
            else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
        }
    });
    scroller.addEventListener('scroll', function () {
        if (over.hidden) { return; }
        // A scroll that the script did not make is the visitor's: the demo goes to that point.
        if (Math.abs(scroller.scrollTop - pos) > 2) {
            pos = scroller.scrollTop;
            moved(700);
        }
        if (!ticking) { ticking = true; window.requestAnimationFrame(function () { ticking = false; progress(); }); }
    }, { passive: true });
    window.addEventListener('resize', function () {
        if (!demo) { return; }
        var q = Number(timeline.value) / 1000;
        demo.resize();
        setPos(q);
    });
})();

// "In the yard, on your phone" on Home (templates/marketing/_on_the_move.html):
// a finger opens Fern in the list of horses, then Record, then Request
// charge; a service from the price list fills the form, and it is sent to
// the Office. Then the Office card shows it approved. About 15 seconds,
// round and round. It plays only while it is in view and the tab shows;
// the button pauses and plays it (WCAG 2.2.2). With less motion asked for,
// the filled form shows, still (the classes in the markup).
(function () {
    'use strict';
    var box = document.querySelector('[data-mob]');
    if (!box || !window.requestAnimationFrame) { return; }
    var screen = box.querySelector('[data-mob-screen]');
    var finger = box.querySelector('[data-mob-finger]');
    var tap = box.querySelector('[data-mob-tap]');
    var button = box.querySelector('[data-mob-toggle]');
    if (!screen || !finger || !tap) { return; }
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }
    var STATES = ['sheet', 'menu', 'form', 'filled', 'sent', 'office', 'approved', 'is-touch'];
    var hot = null;

    function at(name) { return box.querySelector('[data-mob-at="' + name + '"]'); }
    function set(name, on) { box.classList.toggle(name, on !== false); }
    function offset(el) {
        var x = 0;
        var y = 0;
        while (el && el !== screen) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; }
        return { x: x, y: y };
    }
    // The finger goes to the middle of a part of the screen.
    function point(el) {
        if (!el) { return; }
        if (hot) { hot.classList.remove('is-hot'); }
        hot = el;
        var o = offset(el);
        var x = o.x + el.offsetWidth / 2;
        var y = o.y + el.offsetHeight / 2;
        set('is-touch');
        finger.style.setProperty('--fx', x + 'px');
        finger.style.setProperty('--fy', y + 'px');
        tap.style.setProperty('--fx', x + 'px');
        tap.style.setProperty('--fy', y + 'px');
    }
    // A tap: the ring grows, the finger presses, the part flashes.
    function press() {
        box.classList.remove('is-tap');
        void box.offsetWidth;
        box.classList.add('is-tap');
        if (hot) {
            hot.classList.remove('is-hot');
            void hot.offsetWidth;
            hot.classList.add('is-hot');
        }
    }
    function reset() {
        STATES.forEach(function (name) { set(name, false); });
        box.classList.remove('is-tap');
        if (hot) { hot.classList.remove('is-hot'); hot = null; }
    }

    box.classList.add('is-ready');
    reset();

    // A clock that stops when paused, out of view, or in a hidden tab.
    var queue = [];
    var played = 0;
    var last = 0;
    var playing = false;
    var paused = false;
    var inView = false;
    function script() {
        var t = 0;
        queue = [];
        played = 0;
        function step(ms, fn) { t += ms; queue.push({ t: t, fn: fn }); }
        step(0, reset);
        step(900, function () { point(at('row')); });
        step(800, press);
        step(250, function () { set('sheet'); });
        step(1300, function () { point(at('record')); });
        step(750, press);
        step(250, function () { set('menu'); });
        step(1100, function () { point(at('charge')); });
        step(750, press);
        step(250, function () { set('menu', false); set('sheet', false); set('form'); });
        step(1200, function () { point(at('service')); });
        step(750, press);
        step(300, function () { set('filled'); });
        step(1400, function () { point(at('send')); });
        step(750, press);
        step(250, function () { set('form', false); set('filled', false); set('sent'); set('is-touch', false); });
        step(1200, function () { set('office'); });
        step(1500, function () { set('approved'); });
        step(2600, function () { set('sent', false); });
        step(1100, script);
    }
    function tick(now) {
        if (!playing) { return; }
        played += now - last;
        last = now;
        while (queue.length && queue[0].t <= played) { queue.shift().fn(); }
        window.requestAnimationFrame(tick);
    }
    function run() {
        var go = inView && !paused && !document.hidden;
        if (go === playing) { return; }
        playing = go;
        if (go) {
            last = performance.now();
            window.requestAnimationFrame(tick);
        }
    }
    function label() {
        if (!button) { return; }
        button.setAttribute('aria-pressed', String(paused));
        var text = button.querySelector('[data-mob-label]');
        if (text) { text.textContent = paused ? 'Play the demo' : 'Pause the demo'; }
        button.querySelector('[data-mob-icon="pause"]').toggleAttribute('hidden', paused);
        button.querySelector('[data-mob-icon="play"]').toggleAttribute('hidden', !paused);
    }
    if (button) {
        button.hidden = false;
        button.addEventListener('click', function () { paused = !paused; label(); run(); });
        label();
    }
    script();
    document.addEventListener('visibilitychange', run);
    if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (entries) { inView = entries[0].isIntersecting; run(); }, { threshold: 0.3 }).observe(box);
    } else {
        inView = true;
        run();
    }
})();

// The pedigree on Home (templates/marketing/_pedigree_build.html): a camera
// on a small copy of the horse page. Close up on the tree, it builds as the
// page scrolls: the horse, then its sire and dam, then their sires and dams,
// each with its lines. Then the camera moves back with the scroll, and the
// horse's page shows round the tree. Scrolling back takes it back. The build
// uses most of the time the picture is in the window, so it is slow. With
// less motion asked for, the whole page shows at once. Without the script,
// only the tree shows (the markup as it is).
(function () {
    'use strict';
    var box = document.querySelector('[data-ped]');
    if (!box || !window.requestAnimationFrame) { return; }
    var cam = box.querySelector('[data-ped-cam]');
    var screen = box.querySelector('[data-ped-screen]');
    var focus = box.querySelector('[data-ped-focus]');
    if (!cam || !screen || !focus) { return; }
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var parts = Array.prototype.slice.call(box.querySelectorAll('[data-at]'));
    var WIDE = 860;
    var HIGH = 560;
    var near = null;
    var far = null;
    var stage = -1;
    var queued = false;

    // Where the tree is on the screen, in design pixels.
    function offset(el) {
        var x = 0;
        var y = 0;
        while (el && el !== screen) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; }
        return { x: x, y: y };
    }
    // The two camera places: close on the tree, and back on the whole page.
    function frame() {
        var w = cam.clientWidth;
        var h = cam.clientHeight;
        var at = offset(focus);
        var fw = focus.offsetWidth;
        var fh = focus.offsetHeight;
        var zn = Math.min(w / (fw + 24), h / (fh + 24));
        near = { z: zn, x: w / 2 - (at.x + fw / 2) * zn, y: h / 2 - (at.y + fh / 2) * zn };
        var zf = Math.min(w / WIDE, h / HIGH);
        far = { z: zf, x: (w - WIDE * zf) / 2, y: (h - HIGH * zf) / 2 };
    }
    function place(t) {
        var e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
        box.style.setProperty('--z', String(near.z + (far.z - near.z) * e));
        box.style.setProperty('--x', (near.x + (far.x - near.x) * e) + 'px');
        box.style.setProperty('--y', (near.y + (far.y - near.y) * e) + 'px');
        box.style.setProperty('--t', String(e));
    }
    function show(next) {
        if (next === stage) { return; }
        stage = next;
        parts.forEach(function (el) { el.classList.toggle('is-on', Number(el.getAttribute('data-at')) <= stage); });
    }
    // 0 while the top of the picture is below 95% of the window; the whole
    // page once it is up at 10%. The tree is built by 62%; then the camera
    // moves back.
    function measure() {
        queued = false;
        var high = window.innerHeight || document.documentElement.clientHeight;
        var done = (high * 0.95 - cam.getBoundingClientRect().top) / (high * 0.85);
        show(done < 0.03 ? 0 : done < 0.22 ? 1 : done < 0.42 ? 2 : 3);
        place(Math.min(1, Math.max(0, (done - 0.62) / 0.33)));
    }
    function later() {
        if (!queued) { queued = true; window.requestAnimationFrame(measure); }
    }

    box.classList.add('mk-ped-instant', 'is-ready');
    frame();
    if (still) {
        place(1);
    } else {
        box.classList.add('is-live');
        measure();
        window.addEventListener('scroll', later, { passive: true });
    }
    window.requestAnimationFrame(function () {
        window.requestAnimationFrame(function () { box.classList.remove('mk-ped-instant'); });
    });
    // Measure again when the size changes, and once the fonts are in.
    function again() {
        frame();
        if (still) { place(1); } else { later(); }
    }
    window.addEventListener('resize', again);
    window.addEventListener('load', again);
})();

// "Location to Horse View", the Home hero's demo
// (templates/marketing/_location_to_horse.html): a pointer goes from the map
// of the yard to a field, a horse's quick view, its page, and records a
// treatment; about 20 seconds, round and round. The screen is drawn at
// 1280 x 836 and scaled to fit; on a phone the camera moves to the part in
// use, so the words can be read. It plays only while it is in view and the
// tab shows; the button pauses and plays it (WCAG 2.2.2). With less motion
// asked for, the horse's page shows, still, with the treatment on it.
(function () {
    'use strict';
    var box = document.querySelector('[data-l2h]');
    if (!box) { return; }
    var win = box.querySelector('[data-l2h-window]');
    var screen = box.querySelector('[data-l2h-screen]');
    var pointer = box.querySelector('[data-l2h-pointer]');
    var button = box.querySelector('[data-l2h-toggle]');
    if (!win || !screen || !pointer || !window.requestAnimationFrame) { return; }
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var WIDE = 1280;
    var HIGH = 836;
    var STATES = ['at-field', 'at-quick', 'at-horse', 'at-treat', 'typed', 'timed', 'done', 'toast'];
    // On a phone, the part of the screen to show at each step: [x, y, width, height].
    var PARTS = {
        loc: [208, 44, 520, 650], quick: [822, 40, 460, 560], quickfoot: [822, 400, 460, 440],
        horse: [212, 44, 468, 585], record: [920, 340, 360, 470], treat: [822, 40, 460, 560],
        treatfoot: [822, 400, 460, 440], timeline: [208, 340, 520, 480]
    };
    var part = 'loc';
    var hot = null;

    function at(name) { return box.querySelector('[data-l2h-at="' + name + '"]'); }
    function offset(el) {
        var x = 0;
        var y = 0;
        while (el && el !== screen) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; }
        return { x: x, y: y };
    }
    function camera(name) {
        part = name;
        var w = win.clientWidth;
        var h = win.clientHeight;
        var r = w >= 600 ? [0, 0, WIDE, HIGH] : PARTS[name];
        var z = Math.min(w / r[2], h / r[3]);
        var x = (w - r[2] * z) / 2 - r[0] * z;
        var y = (h - r[3] * z) / 2 - r[1] * z;
        // Never show past the edge of the screen.
        x = Math.min(0, Math.max(w - WIDE * z, x));
        y = Math.min(0, Math.max(h - HIGH * z, y));
        box.style.setProperty('--z', String(z));
        box.style.setProperty('--x', x + 'px');
        box.style.setProperty('--y', y + 'px');
    }
    function set(name, on) { box.classList.toggle(name, on !== false); }
    function move(el) {
        if (!el) { return; }
        if (hot) { hot.classList.remove('is-hot'); }
        hot = el;
        var o = offset(el);
        // The tip of the 44px arrow is 7px right of and 5px below its corner.
        pointer.style.setProperty('--px', (o.x + el.offsetWidth / 2 - 7) + 'px');
        pointer.style.setProperty('--py', (o.y + el.offsetHeight / 2 - 5) + 'px');
        window.setTimeout(function () { if (hot === el) { el.classList.add('is-hot'); } }, 700);
    }
    function click() {
        pointer.classList.remove('is-click');
        void pointer.offsetWidth;
        pointer.classList.add('is-click');
    }
    function reset() {
        STATES.forEach(function (name) { set(name, false); });
        if (hot) { hot.classList.remove('is-hot'); hot = null; }
        pointer.style.setProperty('--px', '1040px');
        pointer.style.setProperty('--py', '560px');
        camera('loc');
    }

    box.classList.add('is-ready', 'is-instant');
    reset();
    window.requestAnimationFrame(function () {
        window.requestAnimationFrame(function () { box.classList.remove('is-instant'); });
    });
    window.addEventListener('resize', function () { camera(part); });
    if (still) {
        set('at-horse');
        set('done');
        pointer.hidden = true;
        camera('horse');
        return;
    }

    // A clock that stops when paused, out of view, or in a hidden tab.
    var queue = [];
    var played = 0;
    var last = 0;
    var playing = false;
    var paused = false;
    var inView = false;
    function script() {
        var t = 0;
        queue = [];
        played = 0;
        function step(ms, fn) { t += ms; queue.push({ t: t, fn: fn }); }
        step(0, reset);
        step(900, function () { move(at('field')); });
        step(1000, click);
        step(200, function () { set('at-field'); });
        step(1100, function () { move(at('horse')); });
        step(1000, click);
        step(200, function () { set('at-quick'); camera('quick'); });
        step(1600, function () { camera('quickfoot'); move(at('profile')); });
        step(1000, click);
        step(200, function () { set('at-quick', false); set('at-horse'); camera('horse'); });
        step(1800, function () { camera('record'); move(at('treatment')); });
        step(1100, click);
        step(200, function () { set('at-treat'); camera('treat'); });
        step(900, function () { move(at('chip')); });
        step(850, function () { click(); set('typed'); });
        step(500, function () { move(at('minutes')); });
        step(850, function () { click(); set('timed'); });
        step(500, function () { camera('treatfoot'); move(at('save')); });
        step(900, click);
        step(200, function () { set('at-treat', false); set('done'); set('toast'); camera('timeline'); });
        step(2600, function () { set('toast', false); });
        step(1600, script);
    }
    function tick(now) {
        if (!playing) { return; }
        played += now - last;
        last = now;
        while (queue.length && queue[0].t <= played) { queue.shift().fn(); }
        window.requestAnimationFrame(tick);
    }
    function run() {
        var go = inView && !paused && !document.hidden;
        if (go === playing) { return; }
        playing = go;
        if (go) {
            last = performance.now();
            window.requestAnimationFrame(tick);
        }
    }
    function label() {
        if (!button) { return; }
        button.setAttribute('aria-pressed', String(paused));
        var text = button.querySelector('[data-l2h-label]');
        if (text) { text.textContent = paused ? 'Play the demo' : 'Pause the demo'; }
        button.querySelector('[data-l2h-icon="pause"]').toggleAttribute('hidden', paused);
        button.querySelector('[data-l2h-icon="play"]').toggleAttribute('hidden', !paused);
    }
    if (button) {
        button.hidden = false;
        button.addEventListener('click', function () { paused = !paused; label(); run(); });
        label();
    }
    script();
    document.addEventListener('visibilitychange', run);
    if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (entries) { inView = entries[0].isIntersecting; run(); }, { threshold: 0.25 }).observe(win);
    } else {
        inView = true;
        run();
    }
})();

// The Home hero's demo (templates/marketing/_hero_flow.html): once the
// picture is in view, a pointer walks through the app, about 10 seconds,
// once: it opens Pip, adds the farrier visit as a charge, opens Invoices
// and makes them; then the invoice, the owner's email and Xero show. The
// button under it pauses, plays and plays it again (WCAG 2.2.2). It waits
// while the picture is out of view or the tab is hidden. With less motion
// asked for it does not start by itself. Without the script the picture is
// one still (the markup as it is).
(function () {
    'use strict';
    var box = document.querySelector('[data-hero-demo]');
    if (!box) { return; }
    var win = box.querySelector('[data-hd-window]');
    var pointer = box.querySelector('[data-hd-pointer]');
    var button = box.querySelector('[data-hd-toggle]');
    if (!win || !pointer || !button) { return; }
    var label = button.querySelector('[data-hd-label]');
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    function q(selector) { return box.querySelector(selector); }
    function all(selector) { return Array.prototype.slice.call(box.querySelectorAll(selector)); }
    function off(el, hidden) { if (el) { el.classList.toggle('is-off', hidden); } }
    var typed = all('[data-hd-type]').map(function (el) { return { el: el, text: el.textContent.trim() }; });

    // A clock that stops when the demo is paused: each step runs when the
    // time played reaches it.
    var queue = [];
    var played = 0;
    var last = 0;
    var timer = null;
    var playing = false;
    var started = false;
    var done = false;
    var inView = false;
    // SPEED: the times below are at 1; the demo runs at 0.75 of them.
    var SPEED = 0.75;
    function later(ms, fn) { queue.push({ t: played + ms * SPEED, fn: fn }); }
    function tick() {
        var now = Date.now();
        played += now - last;
        last = now;
        queue.sort(function (a, b) { return a.t - b.t; });
        while (queue.length && queue[0].t <= played) { queue.shift().fn(); }
        if (!queue.length) { finish(); }
    }
    function run() {
        if (timer || !playing || !inView || document.hidden) { return; }
        last = Date.now();
        timer = setInterval(tick, 40);
    }
    function halt() { if (timer) { clearInterval(timer); timer = null; } }

    // The app's parts.
    function pane(name) {
        all('[data-hd-pane]').forEach(function (el) { el.classList.toggle('is-current', el.getAttribute('data-hd-pane') === name); });
    }
    function nav(name) {
        all('[data-hd-nav]').forEach(function (el) { el.classList.toggle('is-active', el.getAttribute('data-hd-nav') === name); });
    }
    function target(name) {
        return name.indexOf('nav:') === 0 ? q('[data-hd-nav="' + name.slice(4) + '"]') : q('[data-hd-target="' + name + '"]');
    }
    function place(x, y) { pointer.style.transform = 'translate(' + (x - 3) + 'px,' + (y - 2.5) + 'px)'; }
    function moveTo(name) {
        var el = target(name);
        if (!el || !el.offsetWidth) { return; }  // The menu is not there on a phone.
        var w = win.getBoundingClientRect();
        var r = el.getBoundingClientRect();
        place(r.left - w.left + r.width * 0.55, r.top - w.top + r.height * 0.6);
    }
    function again(el, name) { el.classList.remove(name); void el.offsetWidth; el.classList.add(name); }
    function click(name) {
        var el = target(name);
        again(pointer, 'is-click');
        if (el && el.offsetWidth) { again(el, 'is-pressed'); }
    }
    function type(n, ms) {
        var field = typed[n];
        if (!field) { return; }
        var shown = 0;
        var step = Math.max(30, ms / field.text.length);
        field.el.classList.add('hd-caret');
        later(step, function next() {
            shown += 1;
            field.el.textContent = field.text.slice(0, shown);
            if (shown < field.text.length) { later(step, next); } else { field.el.classList.remove('hd-caret'); }
        });
    }
    function swap(el, key) { if (el) { el.textContent = el.getAttribute(key); } }
    function charged(yes) {
        swap(q('[data-hd-unbilled]'), yes ? 'data-after' : 'data-before');
        swap(q('[data-hd-total]'), yes ? 'data-after' : 'data-before');
        var line = q('[data-hd-new]');
        off(line, !yes);
        if (line && yes) { line.classList.add('is-fresh'); later(1200, function () { line.classList.remove('is-fresh'); }); }
    }

    function reset() {
        // At once, with no fade: the cards must not fade out where the eye sees them.
        box.classList.add('hd-instant');
        pane('dashboard');
        nav('dashboard');
        all('.hd-row').forEach(function (el) { off(el, true); });
        all('.hd-pick').forEach(function (el) { el.classList.remove('is-picked'); });
        charged(false);
        typed.forEach(function (field) { field.el.textContent = ''; field.el.classList.remove('hd-caret'); });
        off(q('[data-hd-sheet]'), true);
        off(q('[data-hd-toast]'), true);
        all('[data-hd-card]').forEach(function (el) { off(el, true); });
        var paid = q('[data-hd-paid]');
        off(paid, true);
        paid.classList.remove('is-pop');
        off(pointer, true);
        place(win.offsetWidth * 0.8, win.offsetHeight * 0.88);
        void box.offsetWidth;
        box.classList.remove('hd-instant');
    }
    function steps() {
        var sheet = q('[data-hd-sheet]');
        var toast = q('[data-hd-toast]');
        var paid = q('[data-hd-paid]');
        later(150, function () { all('.hd-row').forEach(function (el) { off(el, false); }); });
        later(1100, function () { off(pointer, false); moveTo('horse'); });
        later(1900, function () { click('horse'); target('horse').classList.add('is-picked'); });
        later(2300, function () { pane('horse'); nav('horses'); });
        later(3000, function () { moveTo('add'); });
        later(3800, function () { click('add'); off(sheet, false); });
        later(4300, function () { type(0, 700); });
        later(5150, function () { type(1, 400); });
        later(5700, function () { moveTo('save'); });
        later(6400, function () { click('save'); });
        later(6650, function () { off(sheet, true); charged(true); off(toast, false); });
        later(8100, function () { off(toast, true); moveTo('nav:invoices'); });
        later(8800, function () { click('nav:invoices'); nav('invoices'); pane('invoices'); });
        later(9500, function () { moveTo('make'); });
        later(10200, function () { click('make'); });
        later(10500, function () { off(q('[data-hd-card="invoice"]'), false); });
        later(11300, function () { off(q('[data-hd-card="email"]'), false); });
        later(11900, function () { off(q('[data-hd-card="xero"]'), false); });
        later(12500, function () { off(paid, false); paid.classList.add('is-pop'); off(pointer, true); });
        later(13000, function () {});
    }

    function show() {
        button.hidden = false;
        // An <svg> has no "hidden" property: set the attribute.
        button.querySelector('[data-hd-icon="pause"]').toggleAttribute('hidden', !playing);
        button.querySelector('[data-hd-icon="play"]').toggleAttribute('hidden', playing);
        label.textContent = playing ? 'Pause the demo' : (done ? 'Play the demo again' : 'Play the demo');
    }
    function start() {
        halt();
        queue = [];
        played = 0;
        started = true;
        done = false;
        playing = true;
        reset();
        steps();
        show();
        run();
    }
    function finish() { halt(); playing = false; done = true; show(); }

    button.addEventListener('click', function () {
        if (!started || done) { start(); return; }
        playing = !playing;
        if (playing) { run(); } else { halt(); }
        show();
    });
    document.addEventListener('visibilitychange', function () { if (document.hidden) { halt(); } else { run(); } });
    function seen(visible) {
        inView = visible;
        if (!inView) { halt(); return; }
        if (!started && !still) { start(); } else { run(); }
    }
    if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (entries) { seen(entries[0].isIntersecting); }, { threshold: 0.4 }).observe(box);
    } else {
        seen(true);
    }
    show();
})();

// Simple motion (marketing.input.css, "Simple, clean motion"). Each part
// marked data-reveal, or each child of a data-reveal-group, rises into
// place once, the first time it scrolls into view; a group's children
// follow one after another (data-reveal-step, in ms, default 80). Parts
// already on screen show at once. Nothing is hidden before this runs, nor
// for a visitor who asks for less motion.
(function () {
    'use strict';
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var parts = Array.prototype.slice.call(document.querySelectorAll('[data-reveal], [data-reveal-group]'));
    if (still || !parts.length || !('IntersectionObserver' in window)) { return; }
    parts.forEach(function (part) {
        if (!part.hasAttribute('data-reveal-group')) { return; }
        var step = Number(part.getAttribute('data-reveal-step')) || 80;
        Array.prototype.forEach.call(part.children, function (child, n) {
            child.style.setProperty('--d', Math.min(n, 14) * step + 'ms');
        });
    });
    var watch = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (!entry.isIntersecting) { return; }
            entry.target.classList.add('is-in');
            watch.unobserve(entry.target);
        });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    var fold = window.innerHeight * 0.92;
    parts.forEach(function (part) {
        if (part.getBoundingClientRect().top < fold) { part.classList.add('is-in'); } else { watch.observe(part); }
    });
    document.documentElement.classList.add('mk-reveal-on');
})();

// The Contact form: "Sending…" on its button while it goes, and a second
// press does not send it twice. Back from another page, the button is new.
(function () {
    'use strict';
    var form = document.querySelector('[data-contact-form]');
    if (!form) { return; }
    var button = form.querySelector('button[type="submit"]');
    var label = form.querySelector('[data-send-label]');
    if (!button || !label) { return; }
    var words = label.textContent;
    form.addEventListener('submit', function (e) {
        if (button.getAttribute('aria-busy') === 'true') { e.preventDefault(); return; }
        button.setAttribute('aria-busy', 'true');
        label.textContent = 'Sending\u2026';
    });
    window.addEventListener('pageshow', function () {
        button.removeAttribute('aria-busy');
        label.textContent = words;
    });
})();
