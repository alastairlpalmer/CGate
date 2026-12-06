/**
 * The site dropdown on a wide screen (templates/locations/_site_menu.html),
 * on the Locations board's rail and on the Usage tab.
 *
 * Opens and closes the menu, and moves through it with the keyboard:
 * Enter, Space or the arrow keys on the name open it; the arrow keys,
 * Home and End move; Escape closes it and gives the focus back; Tab or a
 * click outside closes it. The sites are ordinary links, so choosing one
 * is a normal boosted navigation and works without this file.
 *
 * Delegated from the document, so it keeps working after an htmx swap
 * brings in a new menu.
 */
(function () {
    'use strict';

    function parts(dd) {
        return {
            button: dd.querySelector('[data-site-dd-button]'),
            menu: dd.querySelector('[data-site-dd-menu]'),
            chevron: dd.querySelector('[data-site-dd-chevron]')
        };
    }

    function items(menu) {
        return Array.prototype.slice.call(menu.querySelectorAll('[role="menuitem"]'));
    }

    function isOpen(dd) {
        var p = parts(dd);
        return !!p.menu && !p.menu.hidden;
    }

    function setOpen(dd, open, focusItem) {
        var p = parts(dd);
        if (!p.button || !p.menu) { return; }
        p.menu.hidden = !open;
        p.button.setAttribute('aria-expanded', open ? 'true' : 'false');
        if (p.chevron) { p.chevron.style.transform = open ? 'rotate(180deg)' : ''; }
        if (!open) { return; }
        var current = p.menu.querySelector('[aria-current="true"]') || items(p.menu)[0];
        if (current && current.scrollIntoView) { current.scrollIntoView({ block: 'nearest' }); }
        if (focusItem && current) { current.focus(); }
    }

    function closeAll(except) {
        document.querySelectorAll('[data-site-dd]').forEach(function (dd) {
            if (dd !== except && isOpen(dd)) { setOpen(dd, false); }
        });
    }

    document.addEventListener('click', function (e) {
        if (!e.target.closest) { return; }
        var button = e.target.closest('[data-site-dd-button]');
        if (button) {
            e.preventDefault();
            var dd = button.closest('[data-site-dd]');
            var open = !isOpen(dd);
            closeAll(dd);
            // A click from the keyboard (Enter or Space) has no detail:
            // the focus then goes into the menu, as the arrow keys do.
            setOpen(dd, open, open && e.detail === 0);
            return;
        }
        var inside = e.target.closest('[data-site-dd]');
        closeAll(inside);
        // A site was chosen, or "Add a location": the menu has done its job.
        if (inside && e.target.closest('[role="menuitem"]')) { setOpen(inside, false); }
    });

    // Capture, so Escape closes the menu before the board's own Escape
    // (which closes the open location) hears it.
    document.addEventListener('keydown', function (e) {
        var dd = e.target.closest ? e.target.closest('[data-site-dd]') : null;
        if (!dd) { return; }
        var p = parts(dd);
        var list = items(p.menu);
        if (!list.length) { return; }

        if (e.target === p.button && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
            e.preventDefault();
            setOpen(dd, true, true);
            if (e.key === 'ArrowUp') { list[list.length - 1].focus(); }
            return;
        }
        if (!isOpen(dd)) { return; }

        var i = list.indexOf(document.activeElement);
        if (e.key === 'Escape') {
            e.preventDefault();
            e.stopPropagation();
            setOpen(dd, false);
            p.button.focus();
        } else if (e.key === 'ArrowDown') {
            e.preventDefault();
            list[(i + 1) % list.length].focus();
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            list[(i - 1 + list.length) % list.length].focus();
        } else if (e.key === 'Home') {
            e.preventDefault();
            list[0].focus();
        } else if (e.key === 'End') {
            e.preventDefault();
            list[list.length - 1].focus();
        } else if (e.key === 'Tab') {
            setOpen(dd, false);
        }
    }, true);
})();
