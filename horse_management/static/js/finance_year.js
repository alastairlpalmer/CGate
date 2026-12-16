// Home, the bookkeeping and finances service (templates/marketing/_finance_year.html;
// your request of 16 December 2026). The marks of the year start empty; the
// first time the year is in view, a line crosses it once and each mark
// fills as the line reaches its month (home.input.css, "The finance year").
// With less motion asked for, or no IntersectionObserver, the marks stay
// filled and nothing moves.
(function () {
    'use strict';
    var year = document.querySelector('[data-fy]');
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!year || still || !('IntersectionObserver' in window)) { return; }
    year.classList.add('is-ready');
    var watch = new IntersectionObserver(function (entries) {
        if (!entries.some(function (entry) { return entry.isIntersecting; })) { return; }
        watch.disconnect();
        // A moment after it comes into view, so the eye is on it.
        window.setTimeout(function () { year.classList.add('is-play'); }, 400);
    }, { rootMargin: '0px 0px -25% 0px', threshold: 0.4 });
    watch.observe(year.querySelector('.fy-board'));
})();
