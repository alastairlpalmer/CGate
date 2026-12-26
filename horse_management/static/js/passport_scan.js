/* The passport scan on Add horse (templates/horses/partials/_passport_scan.html,
 * core/passport_scan.py, docs/PASSPORT_SCAN.md).
 *
 * Takes a photo of the passport, sends it to be read, and fills the form
 * around it. A box that a person has filled is never changed: a different
 * value from the passport shows below it with a "Use it" button. Nothing is
 * saved until the person saves the form. The photos go with the form, in the
 * `passport_pages` input, and are kept in the new horse's documents.
 *
 * Only Add horse loads this file (data-page-script, templates/base.html), so
 * it can arrive after Alpine has started: the part waits for the
 * `passport-scan:ready` event. Uses shrinkPhoto of photo_quick_add.js.
 */
(function (root) {
    'use strict';

    // ── Pure helpers, unit-tested in tests/passport_scan.test.js ──

    function same(a, b) {
        var tidy = function (text) { return String(text || '').replace(/\s+/g, ' ').trim().toLowerCase(); };
        return tidy(a) === tidy(b);
    }

    /**
     * What to do with each value that was read.
     * current: {field: what the box holds now}
     * Returns {fill: {field: value}, differ: {field: value}}.
     */
    function plan(values, current) {
        var fill = {}, differ = {};
        Object.keys(values).forEach(function (field) {
            if (!(field in current)) { return; }
            var now = current[field];
            if (same(now, values[field])) { return; }
            if (!String(now || '').trim()) {
                fill[field] = values[field];
            } else {
                differ[field] = values[field];
            }
        });
        return { fill: fill, differ: differ };
    }

    function summary(filled, checks) {
        if (!filled && !checks) { return 'This page has nothing new for the form.'; }
        var text = filled === 1 ? '1 box filled' : filled + ' boxes filled';
        if (checks) { text += ', ' + checks + ' to check'; }
        return text + '.';
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { plan: plan, summary: summary, same: same };
    }
    if (!root.document) { return; }

    var doc = root.document;
    // The server cannot send a photo back in a form that has an error, so
    // the photos wait here and go in again when the form returns.
    var kept = [];

    function register() {
        root.Alpine.data('passportScan', function (url, returned) {
            return {
                pages: [],       // {key, file, src}
                nextKey: 0,
                state: 'idle',   // idle, reading, done
                message: '',
                error: '',
                large: false,
                request: null,

                init: function () {
                    this.form = this.$root.closest('form');
                    if (returned) {
                        var self = this;
                        kept.forEach(function (file) { self.hold(file); });
                        if (this.pages.length) {
                            this.state = 'done';
                            this.message = 'The passport picture is still here.';
                        }
                    }
                    kept = this.pages.map(function (page) { return page.file; });
                },

                destroy: function () {
                    if (this.request) { this.request.abort(); }
                    this.pages.forEach(function (page) { URL.revokeObjectURL(page.src); });
                },

                hold: function (file) {
                    var page = { key: this.nextKey++, file: file, src: URL.createObjectURL(file) };
                    this.pages.push(page);
                    this.sync();
                    return page;
                },

                // The files that go with the form.
                sync: function () {
                    kept = this.pages.map(function (page) { return page.file; });
                    var transfer = new DataTransfer();
                    kept.forEach(function (file) { transfer.items.add(file); });
                    this.$refs.pages.files = transfer.files;
                },

                remove: function (key) {
                    this.pages = this.pages.filter(function (page) {
                        if (page.key === key) { URL.revokeObjectURL(page.src); }
                        return page.key !== key;
                    });
                    this.sync();
                    if (!this.pages.length) { this.state = 'idle'; this.message = ''; this.large = false; }
                },

                pick: function (input) {
                    var file = input.files[0];
                    input.value = '';
                    if (file && this.state !== 'reading') { this.scan(file); }
                },

                scan: function (file) {
                    var self = this;
                    var shrink = root.Yardway && root.Yardway.shrinkPhoto;
                    var before = this.state;
                    var page = null;
                    this.error = '';
                    this.state = 'reading';
                    this.request = new AbortController();
                    var limit = setTimeout(function () { self.request.abort(); }, 100000);
                    Promise.resolve(shrink ? shrink(file) : file).then(function (ready) {
                        page = self.hold(ready);
                        var data = new FormData();
                        data.append('passport_pages', ready, ready.name || 'passport.jpg');
                        return fetch(url, {
                            method: 'POST', body: data, credentials: 'same-origin',
                            signal: self.request.signal,
                            headers: {
                                'X-CSRFToken': self.form.querySelector('[name=csrfmiddlewaretoken]').value,
                                'Accept': 'application/json'
                            }
                        });
                    }).then(function (response) {
                        var type = response.headers.get('Content-Type') || '';
                        if (type.indexOf('application/json') !== 0) {
                            // A sign-in page, or an error page of the server.
                            throw new Error(response.redirected
                                ? 'Your sign-in ended. Sign in again, then scan the passport.'
                                : 'The passport could not be read. Try again, or type the details.');
                        }
                        return response.json();
                    }).then(function (answer) {
                        if (answer.error) { throw new Error(answer.error); }
                        self.apply(answer);
                        self.state = 'done';
                    }).catch(function (problem) {
                        if (page) { self.remove(page.key); }
                        self.state = self.pages.length ? 'done' : (before === 'done' ? 'idle' : before);
                        // fetch() gives a TypeError with no signal, and an
                        // AbortError after the time limit.
                        self.error = problem.name === 'Error' ? problem.message
                            : 'No answer. Check the signal, then try again.';
                    }).then(function () { clearTimeout(limit); });
                },

                box: function (field) {
                    return this.form.elements.namedItem(field);
                },

                apply: function (answer) {
                    var self = this;
                    var current = {};
                    Object.keys(answer.values).forEach(function (field) {
                        var box = self.box(field);
                        if (box) { current[field] = box.value; }
                    });
                    var todo = plan(answer.values, current);
                    var checks = 0;
                    Object.keys(todo.fill).forEach(function (field) { self.put(field, todo.fill[field]); });
                    Object.keys(todo.differ).forEach(function (field) {
                        self.offer(field, todo.differ[field]);
                        checks += 1;
                    });
                    Object.keys(answer.checks).forEach(function (field) {
                        // A box that kept what a person typed has its own line.
                        if (field in todo.differ || !self.box(field)) { return; }
                        self.note(field, answer.checks[field]);
                        checks += 1;
                    });
                    this.message = summary(Object.keys(todo.fill).length, checks);
                },

                put: function (field, value) {
                    var self = this;
                    var box = this.box(field);
                    this.clear(field);
                    box.value = value;
                    if (box.tagName === 'TEXTAREA') {
                        box.rows = Math.max(box.rows, Math.min(8, value.split('\n').length));
                    }
                    // htmx checks the microchip and the UELN on "input". This
                    // also ends the listener of an earlier page, so the mark
                    // comes after it.
                    var type = box.tagName === 'SELECT' ? 'change' : 'input';
                    box.dispatchEvent(new Event(type, { bubbles: true }));
                    box.classList.add('from-passport');
                    // A change by a person: the mark no longer tells the truth.
                    box.addEventListener(type, function () {
                        box.classList.remove('from-passport');
                        self.clear(field);
                    }, { once: true });
                },

                clear: function (field) {
                    var box = this.box(field);
                    var line = this.form.querySelector('[data-passport-note="' + field + '"]');
                    if (line) { line.remove(); }
                    box.classList.remove('needs-check');
                    var ids = (box.getAttribute('aria-describedby') || '').split(' ')
                        .filter(function (id) { return id && id !== 'passport-note-' + field; });
                    if (ids.length) { box.setAttribute('aria-describedby', ids.join(' ')); }
                    else { box.removeAttribute('aria-describedby'); }
                },

                // One line under a box. textContent only: the words come from a photo.
                note: function (field, text) {
                    var box = this.box(field);
                    this.clear(field);
                    var line = doc.createElement('p');
                    line.id = 'passport-note-' + field;
                    line.className = 'mt-1 text-xs text-saddle';
                    line.setAttribute('data-passport-note', field);
                    line.textContent = 'Check: ' + text;
                    box.insertAdjacentElement('afterend', line);
                    box.classList.add('needs-check');
                    box.setAttribute('aria-describedby',
                        ((box.getAttribute('aria-describedby') || '') + ' ' + line.id).trim());
                    return line;
                },

                offer: function (field, value) {
                    var self = this;
                    var box = this.box(field);
                    var shown = value;
                    if (box.tagName === 'SELECT') {
                        Array.prototype.forEach.call(box.options, function (option) {
                            if (option.value === value) { shown = option.textContent; }
                        });
                    }
                    var line = this.note(field, 'the passport says ' + shown + '. ');
                    var use = doc.createElement('button');
                    use.type = 'button';
                    use.className = 'link font-semibold';
                    use.textContent = 'Use it';
                    use.addEventListener('click', function () { self.put(field, value); box.focus(); });
                    line.appendChild(use);
                },

                // To the first box to check.
                next: function () {
                    var line = this.form.querySelector('[data-passport-note]');
                    if (!line) { return; }
                    var box = this.box(line.getAttribute('data-passport-note'));
                    box.scrollIntoView({ block: 'center' });
                    box.focus({ preventScroll: true });
                },

                get hasChecks() { return / to check/.test(this.message); }
            };
        });
        root.passportScanReady = true;
        root.dispatchEvent(new Event('passport-scan:ready'));
    }
    if (root.Alpine) { register(); } else { doc.addEventListener('alpine:init', register); }
})(typeof window !== 'undefined' ? window : globalThis);
