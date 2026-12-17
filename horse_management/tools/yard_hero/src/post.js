import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';

// Tilt-shift blur: sharp band in the middle of the frame, blur grows above and below.
const TiltShift = {
  uniforms: {
    tDiffuse: { value: null },
    dir: { value: new THREE.Vector2(1, 0) },
    res: { value: new THREE.Vector2(1, 1) },
    focus: { value: 0.5 },
    band: { value: 0.16 },
    falloff: { value: 0.35 },
    amount: { value: 6.0 },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform vec2 dir; uniform vec2 res; uniform float focus, band, falloff, amount;
    varying vec2 vUv;
    void main(){
      float d = abs(vUv.y - focus);
      float k = smoothstep(band, band + falloff, d);
      vec2 step = dir / res * amount * k;
      vec4 acc = texture2D(tDiffuse, vUv) * 0.2270270270;
      acc += texture2D(tDiffuse, vUv + step * 1.3846153846) * 0.3162162162;
      acc += texture2D(tDiffuse, vUv - step * 1.3846153846) * 0.3162162162;
      acc += texture2D(tDiffuse, vUv + step * 3.2307692308) * 0.0702702703;
      acc += texture2D(tDiffuse, vUv - step * 3.2307692308) * 0.0702702703;
      gl_FragColor = acc;
    }`,
};

// Last pass: film grain on the scene, then the page background drawn behind it.
// The scene is rendered with a clear (transparent) background, so alpha tells scene from background.
// The background is drawn here, after tone mapping, so its colours are exact (white stays #ffffff).
const Grain = {
  uniforms: {
    tDiffuse: { value: null }, time: { value: 0 }, amount: { value: 0.035 }, vig: { value: 0.0 }, res: { value: new THREE.Vector2(1, 1) },
    bg0: { value: new THREE.Vector3(1, 1, 1) }, bg1: { value: new THREE.Vector3(1, 1, 1) }, bg2: { value: new THREE.Vector3(1, 1, 1) },
    dotCol: { value: new THREE.Vector4(0, 0, 0, 0) }, dotStep: { value: 28 }, center: { value: new THREE.Vector2(0.5, 0.52) },
    edgeFade: { value: 0 }, // 1: the dots fade out at the canvas edges (a canvas on a white page has no edge)
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float time, amount, vig, dotStep, edgeFade; uniform vec2 res, center;
    uniform vec3 bg0, bg1, bg2; uniform vec4 dotCol; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      float a = clamp(c.a, 0.0, 1.0);
      vec2 q = (vUv - center) * vec2(res.x / res.y, 1.0);
      float r = length(q) / 1.1;
      vec3 bg = r < 0.5 ? mix(bg0, bg1, r / 0.5) : mix(bg1, bg2, clamp((r - 0.5) / 0.5, 0.0, 1.0));
      vec2 g = mod(gl_FragCoord.xy, dotStep) - dotStep * 0.5;
      float dd = 1.0 - smoothstep(dotStep * 0.05, dotStep * 0.05 + 1.0, length(g));
      float ef = smoothstep(0.0, 0.12, vUv.x) * smoothstep(0.0, 0.12, 1.0 - vUv.x) * smoothstep(0.0, 0.25, vUv.y) * smoothstep(0.0, 0.25, 1.0 - vUv.y);
      bg = mix(bg, dotCol.rgb, dotCol.a * dd * mix(1.0, ef, edgeFade));
      vec2 px = floor(vUv * res);
      float n = h(px + fract(time) * 91.7) - 0.5;
      vec3 col = c.rgb + n * amount * a + bg * (1.0 - a);
      vec2 v = vUv - 0.5;
      col *= 1.0 - vig * dot(v, v) * 1.6;
      gl_FragColor = vec4(col, 1.0);
    }`,
};

export function makeComposer(renderer, scene, camera, w, h, opts = {}) {
  const rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: opts.samples ?? 4 });
  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(renderer.getPixelRatio());
  composer.setSize(w, h);
  composer.addPass(new RenderPass(scene, camera));

  let gtao = null;
  if (opts.ao !== false) {
    gtao = new GTAOPass(scene, camera, w, h);
    // keep transparent / tech decoration out of the AO buffer
    // (the scene background quad is also drawn with the override material, so remove it for this pass)
    gtao.overrideVisibility = function () {
      const cache = this._visibilityCache;
      this._bg = this.scene.background; this.scene.background = null;
      this.scene.traverse((o) => { cache.set(o, o.visible); if (o.isPoints || o.isLine || o.isSprite || o.userData.noAO) o.visible = false; });
    };
    const restore = gtao.restoreVisibility.bind(gtao);
    gtao.restoreVisibility = function () { restore(); if (this._bg !== undefined) { this.scene.background = this._bg; this._bg = undefined; } };
    gtao.updateGtaoMaterial({ radius: 0.6, distanceExponent: 1.4, thickness: 1.2, scale: 1.0, samples: 16 });
    gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 16 });
    gtao.blendIntensity = opts.aoIntensity ?? 0.9;
    composer.addPass(gtao);
  }

  let bloom = null;
  if (opts.bloom !== false) {
    bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 0.35, 0.4, 1.4); // only very bright (HDR) parts glow
    // add the glow to the colour only: keep the alpha (it marks scene vs background)
    Object.assign(bloom.blendMaterial, { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor, blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    composer.addPass(bloom);
  }

  const tsH = new ShaderPass(TiltShift); tsH.uniforms.dir.value.set(1, 0);
  const tsV = new ShaderPass(TiltShift); tsV.uniforms.dir.value.set(0, 1);
  const ts2H = new ShaderPass(TiltShift); ts2H.uniforms.dir.value.set(1, 0);
  const ts2V = new ShaderPass(TiltShift); ts2V.uniforms.dir.value.set(0, 1);
  const tilt = [tsH, tsV, ts2H, ts2V];
  if (opts.tilt !== false) tilt.forEach((p) => composer.addPass(p));

  composer.addPass(new OutputPass());
  // labels and other HUD-like items: drawn sharp, after blur and tone mapping
  if (opts.overlay) {
    const ov = new RenderPass(opts.overlay, camera);
    ov.clear = false; ov.clearDepth = true;
    composer.addPass(ov);
  }
  // flat story cards (own orthographic camera)
  if (opts.ui) {
    const ui = new RenderPass(opts.ui.scene, opts.ui.camera);
    ui.clear = false; ui.clearDepth = true;
    composer.addPass(ui);
  }
  const grain = new ShaderPass(Grain);
  composer.addPass(grain);

  const api = {
    composer, gtao, bloom, tilt, grain,
    setTilt({ focus = 0.5, band = 0.16, falloff = 0.35, amount = 5 } = {}) {
      tilt.forEach((p, i) => {
        p.uniforms.focus.value = focus; p.uniforms.band.value = band; p.uniforms.falloff.value = falloff;
        p.uniforms.amount.value = i < 2 ? amount : amount * 0.5;
      });
    },
    setSize(w2, h2) {
      composer.setSize(w2, h2);
      const pr = renderer.getPixelRatio();
      tilt.forEach((p) => p.uniforms.res.value.set(w2 * pr, h2 * pr));
      grain.uniforms.res.value.set(w2 * pr, h2 * pr);
    },
    render(t) { grain.uniforms.time.value = t; composer.render(); },
    // Send the scene's and the cards' shaders to the GPU before the first frame, in parallel where the
    // browser can (KHR_parallel_shader_compile). They must be made for the composer's render target
    // (linear colour, no tone mapping): made for the screen, they are other programs, and the first
    // frame then makes them again, one after the other, and stops the page.
    warm() {
      if (!renderer.compileAsync) return Promise.resolve();
      const prev = renderer.getRenderTarget();
      renderer.setRenderTarget(composer.readBuffer);
      const jobs = [renderer.compileAsync(scene, camera)];
      if (opts.overlay) jobs.push(renderer.compileAsync(opts.overlay, camera));
      if (opts.ui) jobs.push(renderer.compileAsync(opts.ui.scene, opts.ui.camera));
      renderer.setRenderTarget(prev);
      return Promise.all(jobs);
    },
    // page background: three sRGB colours (centre, middle, edge), dot colour [r,g,b,a] 0..1, vignette
    setBackground({ bg, dot, vig = 0, edgeFade = 0 }) {
      grain.uniforms.edgeFade.value = edgeFade;
      const toV = (hex) => { const n = parseInt(hex.slice(1), 16); return new THREE.Vector3(((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255); };
      grain.uniforms.bg0.value.copy(toV(bg[0])); grain.uniforms.bg1.value.copy(toV(bg[1])); grain.uniforms.bg2.value.copy(toV(bg[2]));
      grain.uniforms.dotCol.value.set(...dot); grain.uniforms.vig.value = vig;
      grain.uniforms.dotStep.value = 28 * renderer.getPixelRatio();
    },
  };
  api.setSize(w, h);
  api.setTilt();
  return api;
}
