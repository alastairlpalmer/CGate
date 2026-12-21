// Entry: finds <canvas data-yard> on the page and starts the scene in it.
// Works when the canvas is added later (polls) and restarts if the canvas is replaced.
import * as THREE from 'three';
import { createYard, VIEWS } from './scene.js';
import { brandReady } from './brand.js';
if (new URLSearchParams(location.search).get('debug') === '1') window.THREE = THREE;

function readOpts(c) {
  // data-query="0": a public page; options come only from the canvas, not from the address
  const q = new URLSearchParams(c.dataset.query === '0' ? '' : location.search);
  const d = c.dataset;
  const get = (k) => q.get(k) ?? d[k];
  const o = {};
  if (get('view')) o.view = get('view');
  if (get('t') !== undefined && get('t') !== null) o.time = parseFloat(get('t'));
  if (get('static') === '1') o.static = true;
  if (get('labels') === '0') o.labels = false;
  if (get('ao') === '0') o.ao = false;
  if (get('tilt') === '0') o.tilt = false;
  if (get('bloom') === '0') o.bloom = false;
  if (get('bloom') === '1') o.bloom = true;
  if (get('pr')) o.maxPixelRatio = parseFloat(get('pr'));
  if (get('bake') === '0') o.bake = false;
  if (get('preserve') === '1') o.preserve = true;
  if (get('cam')) o.cam = get('cam').split(',').map(Number);
  if (get('theme')) o.theme = get('theme');
  if (get('style')) o.style = get('style'); // 'detail': the old textured look (style.js)
  if (get('zoom') === '0') o.zoom = false;
  if (get('pan') === '0') o.pan = false;
  if (get('spin') === '1') o.spin = true;
  if (get('orbit') === '1') o.orbit = true;
  if (get('play') === '0') o.play = false;
  if (get('play') === '1') o.play = true;
  if (get('speed')) o.speed = parseFloat(get('speed'));
  // band=1: a short, wide canvas (under a headline): the islands fill its height, the cards keep their size
  if (get('band') === '1') o.band = true;
  if (get('cardScale')) o.cardScale = parseFloat(get('cardScale'));
  if (get('hotspots') === '0') o.hotspots = false; // the section tags are not buttons
  return o;
}

let app = null, canvasEl = null;

// buttons in the page markup: <button data-yard-labels>, <button data-yard-play>, <button data-yard-theme="white|teal">,
// <button data-yard-speed="1.25"> (story speed: 1 = one loop in 32 s),
// and <button data-yard-view="hero"> (only useful with data-orbit="1")
// (event delegation, so buttons that the page re-renders keep working)
function syncButtons() {
  if (!app) return;
  document.querySelectorAll('[data-yard-view]').forEach((b) => b.setAttribute('aria-pressed', String(b.getAttribute('data-yard-view') === app.view)));
  document.querySelectorAll('[data-yard-labels]').forEach((b) => b.setAttribute('aria-pressed', String(app.labels.visible)));
  // a button with data-label-pause / data-label-play changes its words and keeps no pressed state
  // (a toggle button must not change its name); data-playing lets the page swap the icon
  document.querySelectorAll('[data-yard-play]').forEach((b) => {
    const lab = b.querySelector('[data-label]') ?? b;
    if (b.dataset.labelPause) lab.textContent = app.playing ? b.dataset.labelPause : (b.dataset.labelPlay ?? 'Play');
    else { b.setAttribute('aria-pressed', String(!app.playing)); lab.textContent = app.playing ? 'Pause' : 'Play'; }
    b.dataset.playing = String(app.playing);
  });
  document.querySelectorAll('[data-yard-speed]').forEach((b) => b.setAttribute('aria-pressed', String(Math.abs(parseFloat(b.getAttribute('data-yard-speed')) - app.speed) < 0.01)));
  document.querySelectorAll('[data-yard-theme]').forEach((b) => { const t = b.getAttribute('data-yard-theme'); b.setAttribute('aria-pressed', String((t === 'light' ? 'white' : t) === app.theme)); });
}
// a click on a label in the scene moves the camera: keep the view buttons in step
document.addEventListener('yard:hotspot', () => syncButtons());
// a slow computer: the scene stopped itself (scene.js adapt); show the play button
document.addEventListener('yard:slow', () => syncButtons());
document.addEventListener('click', (e) => {
  if (!app || !e.target.closest) return;
  const v = e.target.closest('[data-yard-view]');
  if (v) { app.setView(v.getAttribute('data-yard-view')); syncButtons(); return; }
  const l = e.target.closest('[data-yard-labels]');
  if (l) { app.setLabels(!app.labels.visible); syncButtons(); return; }
  const pl = e.target.closest('[data-yard-play]');
  if (pl) { app.setPlaying(!app.playing); syncButtons(); return; }
  const sp = e.target.closest('[data-yard-speed]');
  if (sp) { app.setSpeed(parseFloat(sp.getAttribute('data-yard-speed'))); syncButtons(); return; }
  const th = e.target.closest('[data-yard-theme]');
  if (th) { app.setTheme(th.getAttribute('data-yard-theme')); syncButtons(); }
});
// labels and screens in the scene are drawn with the page's web fonts (Inter and Montserrat):
// ask the browser to load them, and wait at most 2.5 s
let fontsOk = !document.fonts;
if (document.fonts) {
  const faces = ['400 20px Inter', '500 20px Inter', '600 20px Inter', '700 20px Inter', '500 20px Montserrat', '600 20px Montserrat', '700 20px Montserrat'];
  Promise.race([Promise.all(faces.map((f) => document.fonts.load(f).catch(() => null))), new Promise((r) => setTimeout(r, 2500))]).then(() => { fontsOk = true; });
}
// the EquiTab mark on some cards is a picture: wait until it is decoded (a few ms; it is in this file)
let brandOk = false;
brandReady.then(() => { brandOk = true; });
function boot() {
  const c = document.querySelector('canvas[data-yard]');
  if (c && !app && !(fontsOk && brandOk)) { setTimeout(boot, 25); return; }
  if (c && c !== canvasEl && c.isConnected && c.clientWidth > 0) {
    if (app) { try { app.dispose(); } catch (e) { /* ignore */ } }
    canvasEl = c;
    try {
      try { performance.mark('yard:boot'); } catch (e) { /* old browser */ }
      app = createYard(c, readOpts(c));
      window.__yard = app;
      syncButtons();
      // the page can swap its still picture for the scene now (yard:ready), or keep it (yard:error)
      // after its first frame (yard:ready): it then fades in over the still picture and plays from the start
      app.firstFrame.then(() => requestAnimationFrame(() => { window.__ready = true; c.dispatchEvent(new CustomEvent('yard:ready', { bubbles: true })); }));
    } catch (e) {
      console.error('yard failed to start', e);
      window.__ready = true;
      c.dispatchEvent(new CustomEvent('yard:error', { bubbles: true }));
    }
  }
  if (app) syncButtons();
  setTimeout(boot, canvasEl && canvasEl.isConnected ? 1000 : 150);
}
window.__yardViews = Object.keys(VIEWS);
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
