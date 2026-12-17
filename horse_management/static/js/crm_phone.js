// Home, the app on a small phone under "A horse CRM for your whole yard"
// (templates/marketing/_crm_phone.html; your request of 17 December 2026).
// A finger opens Fern in the list of horses, then Record, then Request
// charge; a service from the price list fills the form, and it is sent to
// the Office. About 12 seconds, round and round. Each tap: the finger
// presses, a ripple grows from the part it presses, and the part goes darker
// for a moment. It plays only while it is in view and the tab shows; the
// button pauses and plays it (WCAG 2.2.2). With less motion asked for, the
// filled form shows, still (the classes in the markup).
(function () {
    'use strict';
    var box = document.querySelector('[data-cp]');
    if (!box || !window.requestAnimationFrame) { return; }
    var screen = box.querySelector('[data-cp-screen]');
    var finger = box.querySelector('[data-cp-finger]');
    var button = box.querySelector('[data-cp-toggle]');
    if (!screen || !finger) { return; }
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }
    var STATES = ['sheet', 'menu', 'form', 'filled', 'sent', 'is-touch'];
    var hot = null;

    function at(name) { return box.querySelector('[data-cp-at="' + name + '"]'); }
    function set(name, on) { box.classList.toggle(name, on !== false); }
    function offset(el) {
        var x = 0;
        var y = 0;
        while (el && el !== screen) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; }
        return { x: x, y: y };
    }
    // The finger moves to the middle of a part of the screen.
    function point(el) {
        if (!el) { return; }
        hot = el;
        var o = offset(el);
        set('is-touch');
        finger.style.setProperty('--x', (o.x + el.offsetWidth / 2) + 'px');
        finger.style.setProperty('--y', (o.y + el.offsetHeight / 2) + 'px');
    }
    // A tap: the finger presses, a ripple grows from it, the part goes darker.
    function press() {
        if (!hot) { return; }
        var el = hot;
        finger.classList.add('is-down');
        el.classList.add('is-press');
        var ripple = document.createElement('i');
        ripple.className = 'cp-ripple';
        el.appendChild(ripple);
        window.setTimeout(function () { finger.classList.remove('is-down'); el.classList.remove('is-press'); }, 220);
        window.setTimeout(function () { ripple.remove(); }, 650);
    }
    function reset() {
        STATES.forEach(function (name) { set(name, false); });
        hot = null;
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
        step(700, function () { point(at('row')); });
        step(750, press);
        step(220, function () { set('sheet'); });
        step(1000, function () { point(at('record')); });
        step(700, press);
        step(220, function () { set('menu'); });
        step(900, function () { point(at('charge')); });
        step(700, press);
        step(220, function () { set('menu', false); set('form'); });
        step(1000, function () { point(at('service')); });
        step(700, press);
        step(260, function () { set('filled'); });
        step(1000, function () { point(at('send')); });
        step(700, press);
        step(240, function () { set('form', false); set('sheet', false); set('sent'); set('is-touch', false); });
        step(2600, function () { set('sent', false); set('filled', false); });
        step(900, script);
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
        var text = button.querySelector('[data-cp-label]');
        if (text) { text.textContent = paused ? 'Play the phone demo' : 'Pause the phone demo'; }
        button.querySelector('[data-cp-icon="pause"]').toggleAttribute('hidden', paused);
        button.querySelector('[data-cp-icon="play"]').toggleAttribute('hidden', !paused);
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
