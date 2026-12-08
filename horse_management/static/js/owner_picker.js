/* Owner picker: see core.forms.OwnerPickerWidget and templates/widgets/owner_picker.html. */
(function (root) {
    'use strict';
    var NEW = '__new__';
    var count = 0;

    function fold(text) {
        var s = String(text == null ? '' : text).toLowerCase();
        return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, ' ').trim();
    }

    function match(options, query, limit) {
        var q = fold(query), words = q.split(' '), found = [];
        if (!q) return options.slice(0, limit || 50);
        options.forEach(function (opt, i) {
            var label = fold(opt.label);
            if (words.some(function (w) { return label.indexOf(w) === -1; })) return;
            var rank = label.indexOf(q) === 0 ? 0 : (' ' + label).indexOf(' ' + words[0]) !== -1 ? 1 : 2;
            found.push({ opt: opt, rank: rank, i: i });
        });
        found.sort(function (a, b) { return a.rank - b.rank || a.i - b.i; });
        return found.slice(0, limit || 50).map(function (f) { return f.opt; });
    }

    function exact(options, query) {
        var q = fold(query);
        return (q && options.filter(function (o) { return fold(o.label) === q; })[0]) || null;
    }

    function isNewName(options, query) {
        return fold(query) !== '' && !exact(options, query);
    }

    var api = { fold: fold, match: match, exact: exact, isNewName: isNewName, NEW: NEW };
    if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
    if (typeof document === 'undefined') return;

    function component() {
        count += 1;
        return {
            ready: false, open: false, query: '', value: '', newName: '', active: 0,
            options: [], allowNew: false, listId: 'owner-picker-' + count,

            init: function () {
                var select = this.$refs.select, box = this.$refs.box;
                this.allowNew = select.getAttribute('data-allow-new') === 'true';
                this.options = Array.prototype.filter.call(select.options, function (o) {
                    return o.value && o.value !== NEW;
                }).map(function (o) { return { value: o.value, label: o.text.trim() }; });
                this.newName = this.$refs.newName ? this.$refs.newName.value : '';
                if (select.id) { box.id = select.id; select.id += '_select'; }
                select.setAttribute('tabindex', '-1');
                this.syncFromSelect();
                this.ready = true;
            },
            syncFromSelect: function () {
                this.value = this.$refs.select.value;
                this.query = this.chosenLabel();
            },
            chosenLabel: function () {
                var v = this.value;
                if (v === NEW) return this.newName;
                var opt = this.options.filter(function (o) { return o.value === v; })[0];
                return opt ? opt.label : '';
            },
            get matches() { return match(this.options, this.query === this.chosenLabel() ? '' : this.query); },
            offerNew: function () {
                return this.allowNew && this.query !== this.chosenLabel() && isNewName(this.options, this.query);
            },
            isNew: function () { return this.value === NEW && this.newName !== ''; },
            set: function (value) {
                var select = this.$refs.select;
                select.value = this.value = value;
                if (this.$refs.newName) this.$refs.newName.value = this.newName;
                select.dispatchEvent(new Event('change', { bubbles: true }));
            },
            show: function () { this.open = true; this.active = 0; },
            typed: function () {
                this.show();
                if (!fold(this.query) && this.value) { this.newName = ''; this.set(''); }
            },
            choose: function (opt) { this.newName = ''; this.query = opt.label; this.set(opt.value); this.open = false; },
            chooseNew: function () {
                this.query = this.newName = this.query.replace(/\s+/g, ' ').trim();
                this.set(NEW);
                this.open = false;
            },
            step: function (by) {
                var rows = this.matches.length + (this.offerNew() ? 1 : 0);
                if (!this.open) { this.open = true; return; }
                if (rows) this.active = (this.active + by + rows) % rows;
            },
            enter: function (event) {
                if (!this.open) return;
                event.preventDefault();
                if (this.active < this.matches.length) this.choose(this.matches[this.active]);
                else if (this.offerNew()) this.chooseNew();
            },
            escape: function (event) { if (this.open) event.stopPropagation(); this.open = false; },
            leave: function () {
                this.open = false;
                if (this.query === this.chosenLabel()) return;
                var opt = exact(this.options, this.query);
                if (opt) this.choose(opt);
                else if (!fold(this.query)) { this.newName = ''; this.set(''); }
                else if (this.allowNew) this.chooseNew();
                else this.query = this.chosenLabel();
            }
        };
    }

    document.addEventListener('alpine:init', function () { root.Alpine.data('ownerPicker', component); });
})(typeof window !== 'undefined' ? window : this);
