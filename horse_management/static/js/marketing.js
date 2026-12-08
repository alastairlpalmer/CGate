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

// The Home heading: the kind of yard changes about every 2 seconds, round
// and round (content.HERO_YARDS). The button beside it pauses and plays it
// (WCAG 2.2.2), and it also waits while the pointer is on the heading or
// the tab is hidden. With less motion asked for it does not move, and the
// button stays hidden.
(function () {
    'use strict';
    var word = document.querySelector('[data-rotate]');
    if (!word) { return; }
    var words = word.getAttribute('data-rotate').split('|');
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (still || words.length < 2) { return; }
    var heading = word.closest('h1') || word;
    var toggle = document.querySelector('[data-rotate-toggle]');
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
            toggle.querySelector('[data-rotate-icon="pause"]').hidden = paused;
            toggle.querySelector('[data-rotate-icon="play"]').hidden = !paused;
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
})();

// Pricing calculator (templates/marketing/pricing.html). The same sum as
// marketing.content.quote(): (plan price + ticked add-ons) per horse,
// times the horses. The offer is off the plan only: an add-on that is not
// out yet costs nothing during it, so an add-on never lowers the bill.
(function () {
    'use strict';
    var form = document.querySelector('[data-calculator]');
    if (!form) { return; }
    var number = form.querySelector('[data-horses]');
    var slider = form.querySelector('[data-horse-slider]');
    var plans = form.querySelectorAll('[data-plan]');
    var addons = form.querySelectorAll('[data-addon]');
    var months = Number(form.getAttribute('data-months'));
    var standard = Number(form.getAttribute('data-offer'));
    var large = Number(slider.max);
    var most = Number(number.max) || 100000;

    function money(value) {
        var pence = Math.round(value * 100);
        var whole = pence % 100 === 0;
        return '£' + (pence / 100).toLocaleString('en-GB', { minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: 2 });
    }
    function put(name, text) {
        var els = document.querySelectorAll('[data-out="' + name + '"]');
        for (var i = 0; i < els.length; i++) { els[i].textContent = text; }
    }
    function horses() {
        var value = Math.round(Number(number.value));
        if (!isFinite(value) || value < 1) { value = 1; }
        return Math.min(value, most);
    }
    function update(from) {
        var count = horses();
        if (from !== 'number') { number.value = count; }
        if (from !== 'slider') { slider.value = Math.min(count, large); }
        var pence = 0;
        var planPence = 0;
        var planName = '';
        var building = [];
        var i;
        for (i = 0; i < plans.length; i++) {
            if (plans[i].checked) { planPence = Math.round(Number(plans[i].getAttribute('data-price')) * 100); pence += planPence; planName = plans[i].getAttribute('data-name'); }
        }
        for (i = 0; i < addons.length; i++) {
            if (!addons[i].checked) { continue; }
            pence += Math.round(Number(addons[i].getAttribute('data-price')) * 100);
            building.push(addons[i].getAttribute('data-name'));
        }
        var monthly = pence * count / 100;
        var percent = standard;
        var offer = Math.round(planPence * count * (100 - percent) / 100) / 100;
        put('plan', planName);
        put('monthly', money(monthly));
        put('per-horse', money(pence / 100));
        put('horses', count);
        put('offer-monthly', money(offer));
        put('saving', money((monthly - offer) * months));
        put('soon', building.join(' and '));
        put('percent', percent);
        form.querySelector('[data-offer="standard"]').hidden = building.length > 0;
        form.querySelector('[data-offer="partner"]').hidden = building.length === 0;
        // How much of the track is filled (marketing.input.css, .mk-range).
        slider.style.setProperty('--fill', ((Math.min(count, large) - 1) / (large - 1) * 100) + '%');
        slider.setAttribute('aria-valuetext', count + ' horses');
    }
    number.addEventListener('input', function () { update('number'); });
    number.addEventListener('change', function () { update(); });
    slider.addEventListener('input', function () { number.value = slider.value; update('slider'); });
    var steps = form.querySelectorAll('[data-step]');
    for (var s = 0; s < steps.length; s++) {
        steps[s].addEventListener('click', function () { number.value = horses() + Number(this.getAttribute('data-step')); update(); });
    }
    var inputs = form.querySelectorAll('[data-plan], [data-addon]');
    for (var m = 0; m < inputs.length; m++) { inputs[m].addEventListener('change', function () { update(); }); }

    // "Work out my price" on a plan card: pick that plan and go to the calculator, without a reload.
    var choose = document.querySelectorAll('[data-choose-plan]');
    for (var c = 0; c < choose.length; c++) {
        choose[c].addEventListener('click', function (e) {
            var key = this.getAttribute('data-choose-plan');
            for (var p = 0; p < plans.length; p++) { plans[p].checked = plans[p].value === key; }
            update();
            e.preventDefault();
            var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            document.getElementById('calculator').scrollIntoView({ behavior: still ? 'auto' : 'smooth' });
        });
    }
    update();

    // Phones: a bar with the price while the inputs are on screen and the result is not.
    var bar = form.querySelector('[data-calc-bar]');
    var fields = form.querySelector('[data-calc-inputs]');
    var result = document.getElementById('calc-result');
    if (bar && fields && result && 'IntersectionObserver' in window) {
        var fieldsShown = false;
        var resultShown = false;
        var watch = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.target === fields) { fieldsShown = entry.isIntersecting; } else { resultShown = entry.isIntersecting; }
            });
            bar.hidden = !(fieldsShown && !resultShown);
        });
        watch.observe(fields);
        watch.observe(result);
    }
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

// "See it working" on Home (templates/marketing/_quick_demo.html): a tab
// for each part of the app, each with a short video. The open tab's video
// plays, without sound, while the section is in view; when it ends, the
// next tab opens. A visitor who picks a tab keeps it: its video plays on a
// loop. Arrow keys, Home and End move between the tabs. With less motion
// asked for, a video plays only when the visitor starts it (its controls
// show then). Without the script every part shows, one under the other.
(function () {
    'use strict';
    var box = document.querySelector('[data-quick]');
    if (!box) { return; }
    var tablist = box.querySelector('[data-quick-tabs]');
    var tabs = Array.prototype.slice.call(box.querySelectorAll('[role="tab"]'));
    var panels = Array.prototype.slice.call(box.querySelectorAll('[data-quick-panel]'));
    if (!tablist || !tabs.length || tabs.length !== panels.length) { return; }
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var current = 0;
    var chosen = false;
    var inView = false;

    function videoAt(i) { return panels[i].querySelector('video'); }
    function play(video) {
        if (!video || still || !inView) { return; }
        var started = video.play();
        // A phone can refuse to start a video by itself (Low Power Mode,
        // data saver). Then show the controls, so the visitor can start it.
        if (started && started.catch) { started.catch(function () { video.controls = true; }); }
    }
    function select(i, focus) {
        current = i;
        tabs.forEach(function (tab, n) {
            tab.setAttribute('aria-selected', n === i ? 'true' : 'false');
            if (n === i) { tab.removeAttribute('tabindex'); } else { tab.setAttribute('tabindex', '-1'); }
            panels[n].hidden = n !== i;
            var video = videoAt(n);
            if (video && n !== i) { video.pause(); }
        });
        var video = videoAt(i);
        if (video) { video.loop = chosen; video.currentTime = 0; play(video); }
        if (focus) { tabs[i].focus(); }
    }

    panels.forEach(function (panel) {
        var video = panel.querySelector('video');
        if (!video) { return; }
        video.muted = true;
        if (still) { video.controls = true; }
        video.addEventListener('ended', function () { if (!chosen) { select((current + 1) % tabs.length); } });
    });
    tabs.forEach(function (tab, n) {
        tab.addEventListener('click', function () { chosen = true; select(n); });
    });
    tablist.addEventListener('keydown', function (e) {
        var next = { ArrowRight: current + 1, ArrowLeft: current - 1, Home: 0, End: tabs.length - 1 }[e.key];
        if (next === undefined) { return; }
        e.preventDefault();
        chosen = true;
        select((next + tabs.length) % tabs.length, true);
    });
    if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (entries) {
            inView = entries[0].isIntersecting;
            var video = videoAt(current);
            if (!video) { return; }
            if (inView) { play(video); } else { video.pause(); }
        }, { threshold: 0.35 }).observe(box);
    }
    tablist.hidden = false;
    select(0);
})();
