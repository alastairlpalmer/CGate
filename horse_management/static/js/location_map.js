/* The location map (templates/partials/location_map.html) and the Near
 * you dashboard card (templates/partials/dashboard/near_you.html).
 *
 * `locationMap` draws one site: a Leaflet map with no tile layer (one flat
 * surface tone — plan 2.3), a FeatureGroup of shapes, and the server-
 * rendered badges positioned above it at their server-computed anchors.
 * The rendering rule is written once, in draw():
 *     if boundary → polygon; else if point → circle sized by capacity.
 * Colour comes from the payload (capacity state) — the shapes never
 * choose their own.
 *
 * `nearYouCard` decides which site the card shows and which location it
 * lights up, from two independent ladders (plan 6.7), and tells the map.
 *
 * Both are safe to run twice and re-initialise after an hx-boost swap:
 * Alpine creates them for the swapped-in markup and destroys the old ones.
 */
(function () {
    'use strict';

    var BADGE_PX = 44;
    var BADGE_GAP = 4;             // clear space kept between two badges
    var LEADER_MIN_PX = 6;         // a badge pushed further than this off its anchor gets a leader line
    var LABEL_H = 20;              // a name label's height (text-xs, leading-4, py-0.5)
    var COMPACT_LOCATIONS = 4;       // the compact crop around a highlight, on a phone
    var COMPACT_LOCATIONS_WIDE = 8;  // ... and on a map at least COMPACT_WIDE_PX wide
    var COMPACT_WIDE_PX = 480;
    // How much fits depends on the map's size. One badge per BADGE_CELL
    // square keeps counts readable; one name per LABEL_CELL_W × LABEL_CELL_H
    // keeps names apart. The compact card is a glance at where the horses
    // are: past its room (never fewer than COMPACT_BADGE_MIN) it drops the
    // rings of empty locations, their shapes staying drawn.
    var BADGE_CELL = 110;
    var LABEL_CELL_W = 170, LABEL_CELL_H = 90;
    var COMPACT_BADGE_MIN = 6;
    var FIT_PADDING = [36, 36];
    // The least height of map above the phone's sheet worth fitting to.
    var FIT_BAND_MIN = 80;
    // The space between the kind filter on the map and the top of a fit.
    var FIT_CHIP_GAP = 8;
    // All sites (docs/LOCATIONS_FILTERS_PLAN.md 4.1): the pointer stays on
    // a row this long before the map moves to a site out of view, so a
    // quick run down the list does not swing the map; then the move.
    var HOVER_FLY_MS = 400;
    var FLY_SECONDS = 0.6;
    var LABEL_HIDE_BELOW = 1.25;   // zoom levels under the fit zoom at which names hide
    // A dense site (more badges than this) shows names only once zoomed in
    // a level, and until then only the badges of locations that hold
    // horses: at the fit zoom ponds, woods and rested fields would bury
    // the capacity rings, which are what the map is for. Their shapes stay
    // drawn and tappable.
    var LABEL_DENSE_COUNT = 12;
    var STROKE_WEIGHT = 2.5;
    // The base map behind the shapes: OpenStreetMap, muted by CSS so the
    // river, woods, tracks and buildings read as context under the parcels
    // (the same tiles the coordinate picker uses). Off by default on the
    // dashboard card, on by default on the Map tab; the last choice on each
    // is remembered on this device.
    var TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
    var TILE_ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
    var TILE_KEY = 'yardway.mapTiles.';
    var FILL_PLAIN = 0.2;
    var FILL_OVER_TILES = 0.12;
    // The location being pointed at, or the open one, on a picking map
    // (docs/LOCATIONS_PAGE_UI_PLAN.md 2.3). Fields share their edges, so a
    // slightly heavier line was lost against the neighbour's: the shape
    // comes to the front with a dark line on a white edge and a fuller
    // wash, and while the pointer is on one, the rest fade.
    var HILITE_INK = '#2C2C2C';
    var HILITE_WEIGHT = 4.5;
    var HILITE_HALO = 4;           // the white edge, each side of the dark line
    var HILITE_FILL_LIFT = 0.24;
    var FADE_OPACITY = 0.45;
    var FADE_FILL = 0.4;           // share of the plain fill a faded shape keeps
    // Fields or Barns frames that kind only (docs/LOCATIONS_COMPACT_PLAN.md
    // 3). One small barn would fill the map at the tiles' last zoom: stop
    // where the yard round it still shows.
    var KIND_FIT_MAX_ZOOM = 18;

    function haversine(a, b) {
        return window.YardwayGeo ? YardwayGeo.haversineMetres(a[0], a[1], b[0], b[1]) : Infinity;
    }

    // Each drawn path of a layer: a boundary is a group of polygons, a
    // point is one circle or square. A path not on the map yet has none.
    function eachPath(layer, fn) {
        if (!layer) return;
        if (layer.eachLayer) { layer.eachLayer(function (part) { eachPath(part, fn); }); return; }
        var el = layer.getElement && layer.getElement();
        if (el) fn(el);
    }

    document.addEventListener('alpine:init', function () {
        Alpine.data('locationMap', function (opts) {
            opts = opts || {};
            return {
                variant: opts.variant || 'full',
                // Whether a tap opens the location's page or hands it to
                // the board beside the map. The phone always picks; the
                // desktop board asks for it, and the standalone map does
                // not, so its badges stay ordinary links.
                picks: opts.picks !== undefined ? !!opts.picks : opts.variant === 'phone',
                highlight: opts.highlight || null,
                tiles: false,     // the base map is showing
                payload: null,
                map: null,
                group: null,
                layers: {},       // pk → Leaflet layer
                locs: {},         // pk → the payload row it was drawn from
                hoverPk: null,    // the location the pointer is on, as a string
                // The board's Fields | Barns | All filter: the other kind
                // dims and its names hide (docs/LOCATIONS_FILTERS_PLAN.md 3.2).
                kind: 'all',
                // All sites: the site in view, the wait before a move, and
                // a move under way.
                viewSite: null,
                _flyTimer: null,
                _flying: false,
                // The white edge under the lit shape. Declared here, not
                // just set later: Alpine writes a property no scope has
                // onto the outermost scope, which both maps of the page
                // share, and the old edge was then never taken away.
                _halo: null,
                bounds: {},       // pk → LatLngBounds (known without a map view)
                badges: {},       // pk → <a>
                labels: {},       // pk → <span>
                leaders: {},      // pk → <g> (line + dot back to the anchor)
                visible: null,    // set of pks shown (compact crop) or null for all
                fitZoom: null,

                init: function () {
                    var self = this;
                    if (window.Yardway && Yardway.volatile) { Yardway.volatile(this.$el); }
                    var node = this.$el.querySelector('script[type="application/json"]');
                    if (!node) return;
                    try { this.payload = JSON.parse(node.textContent); } catch (err) { return; }
                    this.$el.querySelectorAll('[data-map-badge]').forEach(function (a) { self.badges[a.dataset.mapBadge] = a; });
                    this.$el.querySelectorAll('[data-map-label]').forEach(function (s) { self.labels[s.dataset.mapLabel] = s; });
                    if (window.Yardway && Yardway.ensureLeaflet) { Yardway.ensureLeaflet(); }
                    if (window.L) {
                        this.$nextTick(function () { self.mount(); });
                    } else {
                        window.addEventListener('leaflet:ready', function () { self.mount(); }, { once: true });
                    }
                    // The Near you card re-aims the map once it knows where you are.
                    this._onFocus = function (e) {
                        if (!e.detail || e.detail.site !== self.$el.dataset.site) return;
                        var pk = e.detail.highlight;
                        var loc = pk && self.locs[pk];
                        if (self.isAllSites() && loc) {
                            // All sites: what was picked wins over the site
                            // in view. On another site the map flies there.
                            if (loc.site !== self.viewSite && self.map && self.fitZoom != null) {
                                self.markOpen(pk);
                                self._decided = null;
                                self.visible = null;
                                self.paintShapes();
                                if (self.flyToSite(loc.site)) return;
                            }
                            self.viewSite = loc.site;
                        }
                        self.focus(pk);
                    };
                    window.addEventListener('yardway:map-focus', this._onFocus);
                    // The board beside the map points at a location by
                    // hovering its row; the shape has to answer, or the
                    // two lists read as unrelated.
                    this._onHover = function (e) {
                        if (!e.detail || e.detail.site !== self.$el.dataset.site) return;
                        self.hoverFromBoard(e.detail.pk);
                    };
                    window.addEventListener('yardway:map-hover', this._onHover);
                    // The board opened or closed a location. Unlike a
                    // focus, this keeps the person's zoom: it only lights
                    // the location, and pans to it when it is out of view.
                    this._onSelect = function (e) {
                        if (!e.detail || e.detail.site !== self.$el.dataset.site) return;
                        self.openLocation(e.detail.pk);
                    };
                    window.addEventListener('yardway:map-select', this._onSelect);
                    this._onKind = function (e) {
                        if (!e.detail || e.detail.site !== self.$el.dataset.site) return;
                        var kind = e.detail.kind || 'all';
                        var changed = kind !== self.kind;
                        self.kind = kind;
                        self.paintShapes();
                        self.paintKind();
                        // The other kind's badges leave the layout, so
                        // the badges that stay have more room.
                        self._decided = null;
                        self.place();
                        if (changed) self.frameKind();
                    };
                    window.addEventListener('yardway:map-kind', this._onKind);
                    this._onResize = function () { self.sizeChanged(); };
                    window.addEventListener('resize', this._onResize);
                },

                destroy: function () {
                    if (this._sizeWatch) { this._sizeWatch.disconnect(); this._sizeWatch = null; }
                    window.removeEventListener('yardway:map-focus', this._onFocus);
                    window.removeEventListener('yardway:map-hover', this._onHover);
                    window.removeEventListener('yardway:map-select', this._onSelect);
                    window.removeEventListener('yardway:map-kind', this._onKind);
                    clearTimeout(this._flyTimer);
                    window.removeEventListener('resize', this._onResize);
                    this.unmount();
                },

                // ── The base map ──
                // On unless this person switched it off: the shapes read
                // better with the ground under them, on the dashboard card
                // and the phone map as much as on the full map.
                tilesWanted: function () {
                    var fallback = true;
                    try {
                        var saved = localStorage.getItem(TILE_KEY + this.variant);
                        if (saved === '1') return true;
                        if (saved === '0') return false;
                    } catch (err) { /* private mode */ }
                    return fallback;
                },

                toggleTiles: function () {
                    this.setTiles(!this.tiles);
                    try { localStorage.setItem(TILE_KEY + this.variant, this.tiles ? '1' : '0'); } catch (err) { /* ignore */ }
                },

                setTiles: function (on) {
                    var self = this;
                    this.tiles = !!on;
                    if (!this.map) return;
                    if (this.tiles) {
                        if (!this._tileLayer) {
                            this._tileLayer = L.tileLayer(TILE_URL, { maxNativeZoom: 19, maxZoom: 21, attribution: TILE_ATTRIBUTION });
                        }
                        this._tileLayer.addTo(this.map);
                        if (!this._attribution) this._attribution = L.control.attribution({ prefix: false });
                        this._attribution.addTo(this.map);
                    } else {
                        if (this._tileLayer) this.map.removeLayer(this._tileLayer);
                        if (this._attribution) this._attribution.remove();
                    }
                    // Lighter fills over the map so what is under a parcel shows.
                    if (this.picks) {
                        this.paintShapes();
                        return;
                    }
                    var fill = this.tiles ? FILL_OVER_TILES : FILL_PLAIN;
                    Object.keys(this.layers).forEach(function (pk) {
                        var layer = self.layers[pk];
                        if (layer && layer.setStyle) layer.setStyle({ fillOpacity: fill });
                    });
                },

                mount: function () {
                    var self = this;
                    var el = this.$refs.map;
                    if (this.map || !el || !window.L || !document.body.contains(el)) return;
                    // The Locations page carries both shapes of itself, and
                    // one of them is always display:none. Mounting the hidden
                    // one would build a second Leaflet map and, on the phone,
                    // fetch a screen of tiles nobody can see — so wait until
                    // the container has a size, and let the observer below
                    // mount it if the window ever changes its mind.
                    this.watchForSize(el);
                    if (!el.clientWidth || !el.clientHeight) { return; }
                    var full = this.variant === 'full';
                    // Two ways in. With a mouse or trackpad (a fine pointer)
                    // both maps are for looking: drag to move, +/- and a double
                    // click to zoom, the wheel to zoom — on the Map tab as it
                    // comes, on the dashboard card with Ctrl (⌘) held, so a
                    // scroll down the dashboard never sticks on the map (a
                    // trackpad pinch arrives as a Ctrl wheel, so it just
                    // works). On a touch screen one finger scrolls the page;
                    // on the Map tab two fingers move and zoom the map, and
                    // the dashboard card opens the Map tab on a tap.
                    // The phone map is different: it is the whole page, with
                    // no page under it to scroll, so one finger moves it and
                    // a pinch zooms it, as in any maps app.
                    var coarse = !!(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
                    var fine = !coarse;
                    var phone = this.variant === 'phone';
                    this.map = L.map(el, {
                        attributionControl: false,
                        zoomControl: full || fine,
                        dragging: fine || phone,
                        scrollWheelZoom: fine,
                        touchZoom: full || phone,
                        doubleClickZoom: full || fine || phone,
                        boxZoom: false,
                        keyboard: full,
                        tap: false,
                        zoomSnap: 0.25,
                        maxZoom: 21,
                        minZoom: 3
                    });
                    this.setTiles(this.tilesWanted());
                    if (fine && !full) {
                        // Plain wheel: the page scrolls and a hint says how to
                        // zoom. Leaflet's own wheel listener sits on this element
                        // in the bubble phase; stopping the event here, in the
                        // capture phase, keeps it from zooming.
                        var mod = /Mac|iPhone|iPad/.test(navigator.platform) ? '\u2318' : 'Ctrl';
                        el.addEventListener('wheel', function (e) {
                            if (e.ctrlKey || e.metaKey) return;
                            e.stopImmediatePropagation();
                            self.hint('Hold ' + mod + ' and scroll to zoom the map');
                        }, { capture: true, passive: true });
                    }
                    if (full && coarse) {
                        el.addEventListener('touchstart', function (e) {
                            if (e.touches.length === 1) self.hint('Use two fingers to move the map');
                        }, { passive: true });
                    }
                    if (full && !this.picks) {
                        // A tap outside every shape opens the Locations list. It
                        // waits a beat so a double click still zooms instead;
                        // shape and badge taps never reach here (stopped below,
                        // and badges sit outside Leaflet's container).
                        this.map.on('click', function () {
                            clearTimeout(self._bgTimer);
                            self._bgTimer = setTimeout(function () {
                                if (self.payload.urls && self.payload.urls.list) window.location.assign(self.payload.urls.list);
                            }, 300);
                        });
                        this.map.on('dblclick', function () { clearTimeout(self._bgTimer); });
                    }
                    if (this.picks) {
                        // Tapping bare ground puts the field detail away,
                        // rather than leaving the page as the full map does.
                        this.map.on('click', function () {
                            window.dispatchEvent(new CustomEvent('yardway:map-pick', {
                                detail: { site: self.$el.dataset.site, pk: null }
                            }));
                        });
                    }
                    this.group = L.featureGroup().addTo(this.map);
                    this.draw();
                    // Badges are DOM outside Leaflet's panes, so they must be
                    // moved by hand. During a drag every frame is a light pass
                    // (same badges and names, new positions). An animated zoom
                    // fires zoomanim once, with where it will end: the badges
                    // are sent there at once and CSS carries them along Leaflet's
                    // own curve, so they arrive with the shapes instead of
                    // jumping after them. zoomend and moveend decide afresh what
                    // fits; a resize does too.
                    this.map.on('zoomanim', function (e) {
                        self._anim = e;
                        self.$el.classList.add('is-zooming');
                        self.place(true);
                    });
                    this.map.on('zoomend moveend', function () {
                        self._anim = null;
                        self.$el.classList.remove('is-zooming');
                        self.place();
                    });
                    if (this.isAllSites()) {
                        // The person can drag to another site too: the
                        // label and Fit follow what is in view.
                        this.map.on('moveend', function () { self.siteInView(); });
                    }
                    this.map.on('move zoom viewreset', function () { if (!self._anim) self.place(true); });
                    this.map.on('resize', function () { self.place(); });
                    if (window.ResizeObserver) {
                        // A compact map inside a hidden card (the Near you card shows
                        // one site at a time) has no size to fit to; fit once it appears.
                        this._ro = new ResizeObserver(function () {
                            if (!self.map) return;
                            self.map.invalidateSize();
                            if (self._needsFit && el.clientWidth > 0) { self.focus(self.highlight); }
                        });
                        this._ro.observe(el);
                    }
                    this.focus(this.highlight);
                    // The board may have put a remembered location back
                    // before Leaflet had loaded; it answers this by saying
                    // which one again.
                    window.dispatchEvent(new CustomEvent('yardway:map-ready', {
                        detail: { site: this.$el.dataset.site }
                    }));
                },

                // Follow the container's size for the life of the component:
                // build the map when CSS gives the container a size, take it
                // down when CSS takes the size away again. The second half
                // matters because both shapes of the Locations page ship in
                // one response — a window dragged across the breakpoint hands
                // the map from one shell to the other, and without a teardown
                // the shell that lost it kept a live Leaflet map at 0x0 for
                // the rest of the session.
                watchForSize: function (el) {
                    if (this._sizeWatch || !window.ResizeObserver) return;
                    var self = this;
                    this._sizeWatch = new ResizeObserver(function () {
                        var sized = !!(el.clientWidth && el.clientHeight);
                        if (sized && !self.map) { self.mount(); }
                        else if (!sized && self.map) { self.unmount(); }
                    });
                    this._sizeWatch.observe(el);
                },

                // Which shell has the screen is a question of window width,
                // and an element CSS has just set to display:none has no box
                // to report a change from — so the window is asked directly.
                // This is what hands the map over when a window is dragged
                // across the breakpoint, in both directions.
                sizeChanged: function () {
                    var el = this.$refs.map;
                    if (!el || !window.L) return;
                    var sized = !!(el.clientWidth && el.clientHeight);
                    if (sized && !this.map) { this.mount(); }
                    else if (!sized && this.map) { this.unmount(); }
                },

                // Take the Leaflet map down but keep the component. Every
                // field mount() sets is cleared, so the next mount() starts
                // from the same place a first one does; the badges are DOM of
                // our own and stay where they are, hidden with the shell,
                // until the next focus() puts them back.
                unmount: function () {
                    clearTimeout(this._bgTimer);
                    if (this._ro) { this._ro.disconnect(); this._ro = null; }
                    if (this.map) { this.map.remove(); this.map = null; }
                    this.group = null;
                    this._tileLayer = null;
                    this._attribution = null;
                    this._anim = null;
                    this._halo = null;
                    this.fitZoom = null;
                },

                // A short notice over the map (how to move it on a phone).
                hint: function (text) {
                    var self = this;
                    var node = this.$refs.hint;
                    if (!node) return;
                    node.textContent = text;
                    node.hidden = false;
                    clearTimeout(this._hintTimer);
                    this._hintTimer = setTimeout(function () { node.hidden = true; }, 1600);
                },

                // The rendering rule, once.
                draw: function () {
                    var self = this;
                    var full = this.variant === 'full';
                    // The phone map picks rather than navigates: its tap
                    // opens the field in the sheet beside it, and the
                    // sheet is what static/js/locations_mobile.js drives.
                    var picks = this.picks;
                    var interactive = full || picks;
                    this.payload.locations.forEach(function (loc) {
                        // On the phone the colour answers the rotation —
                        // grazing, over, rested, recovering — not capacity
                        // alone, so the map and the list say the same thing.
                        var colour = (picks && loc.rest_colour) ? loc.rest_colour : loc.colour;
                        var style = { color: colour, weight: STROKE_WEIGHT, fillColor: colour, fillOpacity: self.tiles ? FILL_OVER_TILES : FILL_PLAIN, opacity: 1 };
                        var layer = null;
                        if (loc.boundary) {
                            layer = L.geoJSON(loc.boundary, { style: style, interactive: interactive });
                        } else if (loc.lat != null && loc.lng != null && loc.is_barn) {
                            // A barn is a building: a square, so the eye
                            // tells it from ground at a glance. Same point,
                            // same size as the circle it would have been.
                            layer = L.rectangle(
                                L.latLng(loc.lat, loc.lng).toBounds((loc.radius_m || 15) * 2),
                                Object.assign({ interactive: interactive }, style)
                            );
                        } else if (loc.lat != null && loc.lng != null) {
                            layer = L.circle([loc.lat, loc.lng], Object.assign({ radius: loc.radius_m || 25, interactive: interactive }, style));
                        }
                        if (!layer) return;   // no point: draw nothing, not even a placeholder
                        if (picks) {
                            // Pointing at a shape lights it, and tells the
                            // board beside the map, which lights the row
                            // and scrolls the rail to it. A touch screen
                            // sends no hover, and needs none.
                            layer.on('mouseover', function () {
                                if (self.hoverPk === String(loc.pk)) return;
                                self.highlightShape(loc.pk);
                                window.dispatchEvent(new CustomEvent('yardway:map-point', {
                                    detail: { site: self.$el.dataset.site, pk: loc.pk }
                                }));
                            });
                            layer.on('mouseout', function () {
                                if (self.hoverPk !== String(loc.pk)) return;
                                self.highlightShape(null);
                                window.dispatchEvent(new CustomEvent('yardway:map-point', {
                                    detail: { site: self.$el.dataset.site, pk: null }
                                }));
                            });
                        }
                        if (interactive) {
                            layer.on('click', function (e) {
                                L.DomEvent.stopPropagation(e);   // not a background tap
                                if (picks) {
                                    // Leaflet layers are not in the page's
                                    // DOM, so there is nothing to delegate
                                    // from: the sheet is told by event.
                                    window.dispatchEvent(new CustomEvent('yardway:map-pick', {
                                        detail: { site: self.$el.dataset.site, pk: loc.pk }
                                    }));
                                    return;
                                }
                                window.location.assign(loc.urls.detail);
                            });
                        }
                        // Leaflet only attaches layers once the map has a view, and a
                        // circle's getBounds() needs the map, so keep bounds of our own.
                        self.bounds[loc.pk] = loc.boundary
                            ? layer.getBounds()
                            : L.latLng(loc.lat, loc.lng).toBounds((loc.radius_m || 25) * 2);
                        layer.addTo(self.group);
                        self.layers[loc.pk] = layer;
                        self.locs[loc.pk] = Object.assign({ drawn: colour }, loc);
                    });
                },

                // Which locations to show, and where to look.
                focus: function (highlight) {
                    // Kept before the map exists, so mount() fits to it.
                    this.highlight = highlight || null;
                    if (!this.map) return;
                    this._decided = null;
                    var self = this;
                    Object.keys(this.badges).forEach(function (pk) {
                        self.badges[pk].classList.toggle('is-highlight', String(pk) === String(self.highlight));
                    });
                    this.visible = null;
                    var el = this.$refs.map;
                    if (this.variant === 'compact' && this.highlight) {
                        var target = this.payload.locations.filter(function (l) { return l.pk === self.highlight && l.anchor; })[0];
                        if (target) {
                            var crop = el && el.clientWidth >= COMPACT_WIDE_PX ? COMPACT_LOCATIONS_WIDE : COMPACT_LOCATIONS;
                            var nearest = this.payload.locations.filter(function (l) { return l.anchor; })
                                .sort(function (a, b) { return haversine(target.anchor, a.anchor) - haversine(target.anchor, b.anchor); })
                                .slice(0, crop);
                            this.visible = {};
                            nearest.forEach(function (l) { self.visible[l.pk] = true; });
                        }
                    }
                    var bounds = L.latLngBounds([]);
                    var every = L.latLngBounds([]);
                    Object.keys(this.layers).forEach(function (pk) {
                        var show = !self.visible || self.visible[pk];
                        var layer = self.layers[pk];
                        if (show) {
                            if (!self.group.hasLayer(layer)) self.group.addLayer(layer);
                            every.extend(self.bounds[pk]);
                            if (self.inFrame(pk)) bounds.extend(self.bounds[pk]);
                        } else if (self.group.hasLayer(layer)) {
                            self.group.removeLayer(layer);
                        }
                    });
                    // Barns, and no barn is on the map: the whole site.
                    if (!bounds.isValid()) bounds = every;
                    // All sites: a close view of one site, never all of them
                    // (sites can be miles apart). The site in view, else the
                    // open location's, else the one the server chose.
                    if (this.isAllSites()) {
                        var open = this.highlight && this.locs[this.highlight];
                        var site = this.viewSite != null ? this.viewSite
                            : (open ? open.site : this.payload.start_site);
                        var only = this.siteBounds(site);
                        if (only.isValid()) {
                            bounds = only;
                            this.viewSite = site;
                        }
                        this.showSite();
                    }
                    // fitBounds on a 0×0 container (display:none) computes a nonsense
                    // zoom; remember to fit when the ResizeObserver sees a size.
                    this._needsFit = !el || el.clientWidth === 0 || el.clientHeight === 0;
                    if (bounds.isValid() && !this._needsFit) {
                        this.map.invalidateSize();
                        this.map.fitBounds(bounds, Object.assign(
                            { animate: false }, this.fitPadding(el), this.kindZoom()
                        ));
                        this.fitZoom = this.map.getZoom();
                    }
                    if (this.picks) { this.paintShapes(); this.paintKind(); }
                    this.place();
                },

                // Light the open location (pk), or none (null), without
                // fitting the map again.
                // The badge of the open location (pk), or of none (null).
                markOpen: function (pk) {
                    var self = this;
                    this.highlight = pk || null;
                    Object.keys(this.badges).forEach(function (key) {
                        self.badges[key].classList.toggle('is-highlight', String(key) === String(self.highlight));
                    });
                },

                openLocation: function (pk) {
                    this.markOpen(pk);
                    // Not mounted yet: mount() fits to the highlight.
                    if (!this.map || this.fitZoom == null) return;
                    var bounds = this.highlight ? this.bounds[this.highlight] : null;
                    if (bounds && !this.map.getBounds().contains(bounds)) {
                        // All sites: the open location may be on another
                        // site, so the map moves to a close view of it.
                        var loc = this.locs[this.highlight];
                        if (!(this.isAllSites() && loc && this.flyToSite(loc.site))) {
                            this.map.panTo(bounds.getCenter());
                        }
                    }
                    // The open location's name always shows: decide again.
                    this._decided = null;
                    this.paintShapes();
                    this.place();
                },

                // ── All sites (docs/LOCATIONS_FILTERS_PLAN.md 4) ──

                isAllSites: function () {
                    return !!(this.payload && this.payload.sites);
                },

                // The bounds of one site's shapes of the kind shown, or of
                // every shape of the site when it has none of that kind.
                siteBounds: function (site) {
                    var self = this;
                    var bounds = L.latLngBounds([]);
                    var every = L.latLngBounds([]);
                    Object.keys(this.locs).forEach(function (pk) {
                        if (self.locs[pk].site !== site || !self.bounds[pk]) return;
                        every.extend(self.bounds[pk]);
                        if (self.inFrame(pk)) bounds.extend(self.bounds[pk]);
                    });
                    return bounds.isValid() ? bounds : every;
                },

                // A shape the frame of the map holds: one of the kind shown,
                // or the open location.
                inFrame: function (pk) {
                    return this.kindShows(pk) || String(pk) === String(this.highlight);
                },

                // A frame of one kind stops short of the last zoom.
                kindZoom: function () {
                    return this.kind === 'all' ? {} : { maxZoom: KIND_FIT_MAX_ZOOM };
                },

                // Move to a close view of a site: smoothly, or at once where
                // the device asks for less motion. False when the site has
                // no shape to move to.
                flyToSite: function (site) {
                    var bounds = this.siteBounds(site);
                    if (!this.map || !bounds.isValid()) return false;
                    this.viewSite = site;
                    this.showSite();
                    this.flyTo(bounds);
                    return true;
                },

                // Move to bounds: smoothly, or at once where the device asks
                // for less motion. The names show by how far in the view is
                // from a fit, so the new view is the fit after it.
                flyTo: function (bounds) {
                    var self = this;
                    var options = Object.assign(this.fitPadding(this.$refs.map), this.kindZoom());
                    var still = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
                    this._flying = true;
                    this.place(true);
                    this.map.once('moveend', function () {
                        // The names show by how far in the view is from a
                        // fit, so the fit is the new site's now.
                        self._flying = false;
                        self.fitZoom = self.map.getZoom();
                        self._decided = null;
                        self.place();
                    });
                    if (still) {
                        this.map.fitBounds(bounds, Object.assign({ animate: false }, options));
                    } else {
                        this.map.flyToBounds(bounds, Object.assign({ duration: FLY_SECONDS }, options));
                    }
                },

                // A row of the board is pointed at (pk), or no row is
                // (null). The shape lights up. If it is out of view, the map
                // moves to its site after a short wait; it does not move
                // back when the pointer leaves the list.
                hoverFromBoard: function (pk) {
                    var self = this;
                    clearTimeout(this._flyTimer);
                    this.highlightShape(pk);
                    if (!pk || !this.map || !this.isAllSites()) return;
                    var loc = this.locs[pk];
                    var bounds = this.bounds[pk];
                    if (!loc || !bounds || this.map.getBounds().contains(bounds.getCenter())) return;
                    this._flyTimer = setTimeout(function () {
                        if (self.hoverPk === String(pk)) self.flyToSite(loc.site);
                    }, HOVER_FLY_MS);
                },

                // Which site is in view: the one whose shapes hold the
                // middle of the map, else the nearest.
                siteInView: function () {
                    if (!this.map || !this.isAllSites()) return;
                    var centre = this.map.getCenter();
                    var self = this;
                    var best = null;
                    var gap = Infinity;
                    this.payload.sites.forEach(function (site) {
                        var bounds = self.siteBounds(site.name);
                        if (!bounds.isValid()) return;
                        var d = bounds.contains(centre) ? -1 : centre.distanceTo(bounds.getCenter());
                        if (d < gap) { gap = d; best = site.name; }
                    });
                    if (best !== null && best !== this.viewSite) {
                        this.viewSite = best;
                        this.showSite();
                    }
                },

                // The small label that names the site in view.
                showSite: function () {
                    var node = this.$refs.site;
                    if (!node || this.viewSite == null) return;
                    node.textContent = this.viewSite || 'No site';
                    node.hidden = false;
                },

                // The pointer is on a location (pk), or has left it (null):
                // from a row or a badge of the board, by event, or from the
                // shape itself. The open location stays lit after.
                highlightShape: function (pk) {
                    this.hoverPk = pk != null ? String(pk) : null;
                    this.paintShapes();
                    // A light pass puts back what the last full pass
                    // decided about badges and names, then paintHover()
                    // adds the one being pointed at.
                    if (this.map && this.fitZoom != null) { this.place(true); }
                    else { this.paintHover(); }
                },

                // The shapes' styles, from who is pointed at and who is open.
                // The colour never changes meaning: only the line and the
                // wash do, so "grazing" still reads as grazing.
                paintShapes: function () {
                    var self = this;
                    var open = this.highlight != null ? String(this.highlight) : null;
                    var active = this.hoverPk || open;
                    var pointing = !!this.hoverPk;
                    var fill = this.tiles ? FILL_OVER_TILES : FILL_PLAIN;
                    Object.keys(this.layers).forEach(function (key) {
                        var layer = self.layers[key];
                        if (!layer.setStyle) return;
                        var colour = self.locs[key] ? self.locs[key].drawn : undefined;
                        if (key === active) {
                            layer.setStyle({ color: HILITE_INK, weight: HILITE_WEIGHT, opacity: 1, fillOpacity: fill + HILITE_FILL_LIFT });
                        } else if (!self.kindShows(key)) {
                            // The other kind is not on the map (paintKind).
                            layer.setStyle({ color: colour, weight: STROKE_WEIGHT, opacity: 0, fillOpacity: 0 });
                        } else if (pointing) {
                            layer.setStyle({ color: colour, weight: STROKE_WEIGHT, opacity: FADE_OPACITY, fillOpacity: fill * FADE_FILL });
                        } else {
                            layer.setStyle({ color: colour, weight: STROKE_WEIGHT, opacity: 1, fillOpacity: fill });
                        }
                    });
                    this.paintHalo(active);
                },

                // Is this location of the kind the board shows?
                kindShows: function (pk) {
                    var loc = this.locs[pk];
                    if (this.kind === 'all' || !loc) return true;
                    return (loc.is_barn ? 'barn' : 'field') === this.kind;
                },

                // The other kind (docs/LOCATIONS_COMPACT_PLAN.md 3) is not
                // on the map: Fields shows the fields only, Barns the barns
                // only. Its shapes are clear (paintShapes), its badges and
                // names are not placed (place), and a pointer goes through
                // its shapes to the map. The shapes stay in the group, so
                // Fit still frames the whole site and the open location
                // still shows.
                paintKind: function () {
                    var self = this;
                    Object.keys(this.layers).forEach(function (pk) {
                        var through = self.kindShows(pk) ? '' : 'none';
                        eachPath(self.layers[pk], function (el) { el.style.pointerEvents = through; });
                    });
                },

                // A kind was chosen: the map frames it (Fields the fields,
                // Barns the barns, All the whole site). On All sites it
                // stays on the site in view when that site has some of the
                // kind, else it goes to the first site that has.
                frameKind: function () {
                    if (!this.map || this.fitZoom == null) return;
                    var self = this;
                    if (this.isAllSites()) {
                        var sites = [];
                        Object.keys(this.locs).forEach(function (pk) {
                            var site = self.locs[pk].site;
                            if (self.bounds[pk] && self.kindShows(pk) && sites.indexOf(site) < 0) sites.push(site);
                        });
                        var site = !sites.length || sites.indexOf(this.viewSite) >= 0 ? this.viewSite : sites[0];
                        if (site != null) this.flyToSite(site);
                        return;
                    }
                    var bounds = L.latLngBounds([]);
                    var every = L.latLngBounds([]);
                    Object.keys(this.layers).forEach(function (pk) {
                        if (!self.group.hasLayer(self.layers[pk])) return;
                        every.extend(self.bounds[pk]);
                        if (self.inFrame(pk)) bounds.extend(self.bounds[pk]);
                    });
                    if (!bounds.isValid()) bounds = every;
                    if (bounds.isValid()) this.flyTo(bounds);
                },

                // A white line under the active shape's dark one, so it
                // stands clear of a neighbour's edge in every colour.
                paintHalo: function (pk) {
                    if (this._halo && this.group) { this.group.removeLayer(this._halo); }
                    this._halo = null;
                    var loc = pk ? this.locs[pk] : null;
                    var layer = pk ? this.layers[pk] : null;
                    if (!loc || !layer || !this.map || !this.group || !this.group.hasLayer(layer)) return;
                    var style = { color: '#fff', weight: HILITE_WEIGHT + HILITE_HALO * 2, opacity: 0.95, fill: false, interactive: false };
                    var halo;
                    if (loc.boundary) {
                        halo = L.geoJSON(loc.boundary, { style: style, interactive: false });
                    } else if (loc.is_barn) {
                        halo = L.rectangle(L.latLng(loc.lat, loc.lng).toBounds((loc.radius_m || 15) * 2), style);
                    } else {
                        halo = L.circle([loc.lat, loc.lng], Object.assign({ radius: loc.radius_m || 25 }, style));
                    }
                    halo.addTo(this.group);
                    this._halo = halo;
                    layer.bringToFront();
                },

                // The badge and the name of the location being pointed at.
                // A dense map hides some badges and many names; this one
                // shows either way, at its anchor.
                paintHover: function () {
                    var self = this;
                    var pk = this.hoverPk;
                    Object.keys(this.badges).forEach(function (key) {
                        var on = String(key) === pk;
                        self.badges[key].classList.toggle('is-hover', on);
                        if (self.labels[key]) self.labels[key].classList.toggle('is-hover', on);
                    });
                    if (!pk || !this.map || this.fitZoom == null) return;
                    var badge = this.badges[pk];
                    var label = this.labels[pk];
                    if (!badge) return;
                    if (badge.hidden) {
                        var parts = badge.dataset.anchor.split(',');
                        var p = this.projector()([Number(parts[0]), Number(parts[1])]);
                        badge.style.transform = 'translate(' + p.x + 'px,' + p.y + 'px) translate(-50%,-50%)';
                        badge.hidden = false;
                        if (label) {
                            label.style.transform = 'translate(' + p.x + 'px,' + (p.y + BADGE_PX / 2 + 2) + 'px) translateX(-50%)';
                        }
                    }
                    if (label) label.hidden = false;
                },

                // How much of the container the shapes must keep clear.
                // On the phone the sheet lies over the bottom of the map,
                // so a plain inset would fit the yard into ground nobody
                // can see. The sheet's real edge is measured rather than
                // repeated as a number here.
                fitPadding: function (el) {
                    if (!el) { return { padding: FIT_PADDING }; }
                    var box = el.getBoundingClientRect();
                    var top = FIT_PADDING[1];
                    // The kind filter in the corner of the map: fit under it,
                    // so no shape starts behind it.
                    var host = this.$el.parentElement;
                    var chip = host && host.querySelector('.loc-map-kind');
                    if (chip && chip.offsetParent !== null) {
                        top = Math.max(top, chip.getBoundingClientRect().bottom - box.top + FIT_CHIP_GAP);
                    }
                    if (this.variant !== 'phone') {
                        if (top === FIT_PADDING[1]) { return { padding: FIT_PADDING }; }
                        return {
                            paddingTopLeft: [FIT_PADDING[0], Math.round(top)],
                            paddingBottomRight: [FIT_PADDING[0], FIT_PADDING[1]]
                        };
                    }
                    var sheet = document.querySelector('[data-loc-sheet]');
                    var bottom = sheet ? box.bottom - sheet.getBoundingClientRect().top : 0;
                    bottom = Math.max(FIT_PADDING[1], bottom + 12);
                    // A sheet pulled up to full leaves too thin a band to
                    // fit to. Half leaves enough, even on a small phone.
                    if (box.height - top - bottom < FIT_BAND_MIN) { return { padding: FIT_PADDING }; }
                    return {
                        paddingTopLeft: [FIT_PADDING[0], Math.round(top)],
                        paddingBottomRight: [FIT_PADDING[0], Math.round(bottom)]
                    };
                },

                // Where a lat/lng lands in the container: now, or — during an
                // animated zoom — where it will land when the zoom ends.
                projector: function () {
                    var map = this.map, a = this._anim;
                    if (!a) return function (ll) { return map.latLngToContainerPoint(ll); };
                    var half = map.getSize().divideBy(2);
                    var centre = map.project(a.center, a.zoom);
                    return function (ll) { return map.project(ll, a.zoom).subtract(centre).add(half); };
                },

                // Badges follow their anchors. Overlapping badges are pushed
                // apart (static/js/map_layout.js) and a moved badge keeps a
                // leader line back to its anchor. Names sit under the badges.
                // A light pass (mid-drag, mid-zoom) keeps the last decision on
                // which badges and names show and only moves them; a full pass
                // decides afresh for the size and zoom the map has now.
                place: function (light) {
                    // Nothing to place until the first fit gave the map a view
                    // (a hidden compact map has none; Leaflet throws otherwise).
                    if (!this.map || this.fitZoom == null) return;
                    var self = this;
                    if (this._flying) {
                        // On the way to another site: no badge or name,
                        // or they would ride the edge of the map. They come
                        // back where the move ends.
                        Object.keys(this.badges).forEach(function (pk) {
                            self.badges[pk].hidden = true;
                            if (self.labels[pk]) self.labels[pk].hidden = true;
                        });
                        Object.keys(this.leaders).forEach(function (pk) { self.leaders[pk].style.display = 'none'; });
                        return;
                    }
                    var compact = this.variant === 'compact';
                    var isHighlight = function (pk) { return String(pk) === String(self.highlight); };
                    var size = this.map.getSize();
                    var project = this.projector();
                    // All sites: only the badges of what is in view. Another
                    // site's would be pushed to the edge of the map.
                    var near = this.isAllSites() ? this.map.getBounds().pad(0.25) : null;
                    if (!light || !this._decided) {
                        var inView = Object.keys(this.badges).filter(function (pk) {
                            if (self.visible && !self.visible[pk]) return false;
                            // The other kind has no badge; the open one keeps its own.
                            if (!self.kindShows(pk) && !isHighlight(pk)) return false;
                            if (!near) return true;
                            var parts = self.badges[pk].dataset.anchor.split(',');
                            return near.contains([Number(parts[0]), Number(parts[1])]);
                        });
                        var zoom = this._anim ? this._anim.zoom : this.map.getZoom();
                        var zoomedOut = zoom < this.fitZoom + 1;
                        // Room at this size: how many badges, and how many names,
                        // can sit on the map without burying each other.
                        var badgeRoom = Math.floor(size.x / BADGE_CELL) * Math.floor(size.y / BADGE_CELL);
                        var labelRoom = Math.floor(size.x / LABEL_CELL_W) * Math.floor(size.y / LABEL_CELL_H);
                        // Dense: drop the badges of locations that hold no horses.
                        var dense = inView.length > LABEL_DENSE_COUNT && zoomedOut;
                        // Crowded (compact only): drop the rings of empty locations too.
                        var crowded = compact && inView.length > Math.max(COMPACT_BADGE_MIN, badgeRoom);
                        var shown = inView.filter(function (pk) {
                            if (isHighlight(pk)) return true;
                            var a = self.badges[pk];
                            if (dense && a.dataset.holds === '0') return false;
                            if (crowded && !(Number(a.dataset.count) > 0)) return false;
                            return true;
                        });
                        // Names: when they have room at this size; on the full map
                        // also whenever what is left is few, or once zoomed in a
                        // level. Never far below the fit zoom. The highlighted
                        // location is always named.
                        var showLabels = zoom >= this.fitZoom - LABEL_HIDE_BELOW
                            && (labelRoom >= shown.length || (!compact && (shown.length <= LABEL_DENSE_COUNT || !zoomedOut)));
                        this._decided = { shown: shown, showLabels: showLabels, named: null };
                    }
                    var decided = this._decided;

                    var items = decided.shown.map(function (pk) {
                        var a = self.badges[pk];
                        var parts = a.dataset.anchor.split(',');
                        var pt = project([Number(parts[0]), Number(parts[1])]);
                        return { pk: pk, x: pt.x, y: pt.y, count: Number(a.dataset.count) || 0, fixed: isHighlight(pk) };
                    });
                    // The highlighted location's name always shows, so its
                    // neighbours must keep clear of it: a row of small fixed
                    // obstacles stands in for the label under the badge.
                    var obstacles = [];
                    var hi = items.filter(function (it) { return it.fixed; })[0];
                    var hiLabel = hi && this.labels[hi.pk];
                    if (hiLabel) {
                        var w = this.labelWidth(hiLabel);
                        var cy = hi.y + BADGE_PX / 2 + 2 + LABEL_H / 2;
                        for (var lx = hi.x - w / 2 + LABEL_H / 2; lx <= hi.x + w / 2 - LABEL_H / 2 + 0.01; lx += LABEL_H) {
                            obstacles.push({ x: lx, y: cy, count: 0, fixed: true, r: LABEL_H / 2 + 2 });
                        }
                    }
                    var spread = window.YardwayMapLayout
                        ? YardwayMapLayout.spreadBadges(items.concat(obstacles), { size: BADGE_PX, gap: BADGE_GAP, width: size.x, height: size.y })
                        : items;
                    var placed = {};
                    var layout = window.YardwayMapLayout;
                    var nameBoxes = [];   // names already placed; a name another badge or name would cover stays hidden
                    var named = light && decided.named ? decided.named : null;   // a light pass keeps the last name decisions
                    var newNamed = {};
                    // The highlighted badge first, so its name is never the one that gives way.
                    var order = items.map(function (it, i) { return i; })
                        .sort(function (a, b) { return (items[b].fixed ? 1 : 0) - (items[a].fixed ? 1 : 0); });
                    order.forEach(function (i) {
                        var it = items[i];
                        var a = self.badges[it.pk];
                        var p = spread[i];
                        placed[it.pk] = true;
                        a.hidden = false;
                        // transform, not left/top: a zoom animates this for
                        // every badge and name at once, and left/top relayout
                        // the map on each of those frames. A translate runs
                        // on the compositor. The -50%/-50% that used to sit
                        // in the stylesheet comes along here, because an
                        // element has only one transform.
                        a.style.transform =
                            'translate(' + p.x + 'px,' + p.y + 'px) translate(-50%,-50%)';
                        var dx = p.x - it.x, dy = p.y - it.y;
                        self.leader(it.pk, Math.sqrt(dx * dx + dy * dy) > LEADER_MIN_PX ? { x1: it.x, y1: it.y, x2: p.x, y2: p.y, colour: a.dataset.colour } : null);
                        var label = self.labels[it.pk];
                        if (!label) return;
                        var show;
                        if (named) {
                            show = !!named[it.pk];
                        } else {
                            show = decided.showLabels || it.fixed;
                            if (show) {
                                var box = { x: p.x - self.labelWidth(label) / 2, y: p.y + BADGE_PX / 2 + 2, w: self.labelWidth(label), h: LABEL_H };
                                if (!it.fixed && layout) {
                                    show = !items.some(function (other, j) { return j !== i && layout.circleHitsBox(spread[j].x, spread[j].y, BADGE_PX / 2, box); })
                                        && !nameBoxes.some(function (b) { return layout.boxesOverlap(b, box); });
                                }
                                if (show) nameBoxes.push(box);
                            }
                        }
                        if (show) newNamed[it.pk] = true;
                        label.hidden = !show;
                        label.style.transform =
                            'translate(' + p.x + 'px,' + (p.y + BADGE_PX / 2 + 2) + 'px)'
                            + ' translateX(-50%)';
                    });
                    if (!named) decided.named = newNamed;
                    Object.keys(this.badges).forEach(function (pk) {
                        if (placed[pk]) return;
                        self.badges[pk].hidden = true;
                        if (self.labels[pk]) self.labels[pk].hidden = true;
                        self.leader(pk, null);
                    });
                    this.paintHover();
                },

                // A label's rendered width, measured once it can be (a hidden
                // element, or one inside a hidden card, measures 0: try again later).
                labelWidth: function (label) {
                    if (label._w == null) {
                        var wasHidden = label.hidden;
                        label.hidden = false;
                        var w = label.offsetWidth || 0;
                        label.hidden = wasHidden;
                        if (w > 0) label._w = w;
                        return w;
                    }
                    return label._w;
                },

                // The thin line (and dot on the anchor) that ties a moved
                // badge to the spot it stands for; null hides it.
                leader: function (pk, seg) {
                    var svg = this.$refs.leaders;
                    if (!svg) return;
                    var g = this.leaders[pk];
                    if (!seg) {
                        if (g) g.style.display = 'none';
                        return;
                    }
                    var NS = 'http://www.w3.org/2000/svg';
                    if (!g) {
                        g = document.createElementNS(NS, 'g');
                        g.setAttribute('class', 'location-map-leader');
                        g.appendChild(document.createElementNS(NS, 'line'));
                        g.appendChild(document.createElementNS(NS, 'circle'));
                        svg.appendChild(g);
                        this.leaders[pk] = g;
                    }
                    var line = g.firstChild, dot = g.lastChild;
                    line.setAttribute('x1', seg.x1); line.setAttribute('y1', seg.y1);
                    line.setAttribute('x2', seg.x2); line.setAttribute('y2', seg.y2);
                    dot.setAttribute('cx', seg.x1); dot.setAttribute('cy', seg.y1); dot.setAttribute('r', 3);
                    if (seg.colour) { line.style.stroke = seg.colour; dot.style.fill = seg.colour; }
                    g.style.display = '';
                }
            };
        });

        Alpine.data('nearYouCard', function () {
            return {
                data: null,
                site: '',
                highlight: null,
                label: '',
                kind: '',      // 'gps' | 'pinned' | 'last' | ''
                ready: false,

                init: function () {
                    var self = this;
                    if (window.Yardway && Yardway.volatile) { Yardway.volatile(this.$el); }
                    var node = document.getElementById('near-you-card-data');
                    if (!node) return;
                    try { this.data = JSON.parse(node.textContent); } catch (err) { return; }
                    this.decide(window.Yardway && Yardway.position);
                    this._onPosition = function (e) { self.decide(e.detail); };
                    window.addEventListener('yardway:position', this._onPosition);
                },

                destroy: function () {
                    window.removeEventListener('yardway:position', this._onPosition);
                },

                // Two independent questions (plan 6.7): which site, and which
                // location inside it. Each is a first-match ladder.
                decide: function (position) {
                    var d = this.data;
                    var gps = null;
                    if (position && window.YardwayGeo) {
                        gps = YardwayGeo.resolveLadder(position, d.locations, d.sites, { nearRadiusM: d.near_radius_m });
                    }
                    var site = '';
                    if (gps && gps.step === 3) site = gps.site.name;
                    else if (gps && gps.location) site = gps.location.site;
                    else if (d.default_site) site = d.default_site;
                    else if (d.site_names.length === 1) site = d.site_names[0];
                    if (!site || d.site_names.indexOf(site) === -1) {
                        this.ready = false;
                        this.site = '';
                        this.$dispatch('near-you:visible', false);
                        return;
                    }

                    var highlight = null, label = '', kind = '';
                    var onSite = function (pk) {
                        return d.locations.concat(d.unlocated).some(function (l) { return l.pk === pk && l.site === site; });
                    };
                    // Only a GPS match may look like one: the other two say why
                    // they are lit, so a field you opened this morning is not
                    // mistaken for the field you are standing in.
                    if (gps && gps.location && gps.location.site === site) {
                        highlight = gps.location.pk;
                        label = gps.location.name + ' · ' + YardwayGeo.formatDistance(gps.distance);
                        kind = 'gps';
                    } else if (d.pinned && onSite(d.pinned.pk)) {
                        highlight = d.pinned.pk;
                        label = 'Pinned · ' + d.pinned.name;
                        kind = 'pinned';
                    } else {
                        var last = window.Yardway && Yardway.lastLocation && Yardway.lastLocation();
                        if (last && onSite(last.pk)) { highlight = last.pk; label = 'Last opened · ' + last.name; kind = 'last'; }
                    }
                    this.site = site;
                    this.highlight = highlight;
                    this.label = label || site;
                    this.kind = kind;
                    this.ready = true;
                    // The dashboard grid keeps a column for the card only while it shows.
                    this.$dispatch('near-you:visible', true);
                    // After Alpine has shown the chosen site's map, so it has a size to fit.
                    Alpine.nextTick(function () {
                        window.dispatchEvent(new CustomEvent('yardway:map-focus', { detail: { site: site, highlight: highlight } }));
                    });
                },

                mapTabUrl: function () {
                    return this.data.urls.map + '?view=map&site=' + encodeURIComponent(this.site);
                },

                count: function () {
                    var s = this.site;
                    return (this.data.site_counts && this.data.site_counts[s]) || 0;
                },

                // On a touch screen the whole card opens the Map tab. With a
                // fine pointer the map itself is for looking (drag, Ctrl+scroll,
                // +/-), so only the rest of the card — and the Full map button
                // over the map — open it.
                open: function (e) {
                    var fine = !!(window.matchMedia && window.matchMedia('(pointer: fine)').matches);
                    if (fine && e && e.target && e.target.closest && e.target.closest('.location-map')) return;
                    window.location.assign(this.mapTabUrl());
                }
            };
        });
    });
})();
