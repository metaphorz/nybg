import * as THREE from '../lib/three.min.js';
import { load } from './load.js';
import { U, hard, glassRoof, glassClear, water, hardDepth, skyMat } from './materials.js';
import { Sky } from './sky.js';
import { Plants } from './plants.js';
import { Grass } from './grass.js';
import { Post } from './post.js';
import { VIEWS, FT, inside, groundZ } from './views.js';
import { UI } from './ui.js';
const V3 = THREE.Vector3, M4 = THREE.Matrix4, { PI, sin, cos, tan, atan, atan2, hypot, min, max, abs, exp, log } = Math, qs = new URLSearchParams(location.search), clamp = (x, a, b) => min(b, max(a, x)), lerp = (a, b, t) => a + (b - a) * t, sst = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const phone = matchMedia('(pointer: coarse)').matches, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

const canvas = document.querySelector('canvas');
let renderer; try { renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', depth: false, stencil: false }); } catch (e) { document.body.classList.add('nogl'); throw e; }
renderer.autoClear = false; renderer.info.autoReset = false; renderer.shadowMap.enabled = false; renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.sortObjects = true;
const scene = new THREE.Scene(), shadowScene = new THREE.Scene(), skyScene = new THREE.Scene(); for (const s of [scene, shadowScene, skyScene]) s.matrixWorldAutoUpdate = false;
const cam = new THREE.PerspectiveCamera(50, 1, .15, 1600); cam.up.set(0, 0, 1);
const mirror = new THREE.PerspectiveCamera(); mirror.matrixAutoUpdate = mirror.matrixWorldAutoUpdate = false;
const S = { time: VIEWS[1].time, maxDetail: phone ? .5 : 1, hold: phone ? 30 : 30, q: phone ? .22 : .35, walk: false, eye: new V3(), yaw: 0, pitch: 0, dist: 60, lens: 30, tween: null, ev: 0, dirty: true, view: null, fps: 0, tris: 0, playing: false, pan: 0, snap: true, hz: 60 };
const post = new Post(renderer), water_ = { uRefl: { value: null }, uReflM: { value: new M4() }, uReflOn: { value: 0 } };
const rtR = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 2 }); water_.uRefl.value = rtR.texture; const WZ = .72 * FT;
let sky, plants, grass, steel = [], pools = [], clear = [], parts = { tris: 0 };

// ------------------------------------------------------------------ shadows: one sharp map over the building, one wide map over the trees
const depthRT = n => { const t = new THREE.WebGLRenderTarget(n, n, { depthTexture: new THREE.DepthTexture(n, n, THREE.UnsignedIntType) }); t.depthTexture.compareFunction = THREE.LessEqualCompare; t.depthTexture.minFilter = t.depthTexture.magFilter = THREE.LinearFilter; return t; };
let sh0, sh1, shN = 0; const shCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 2), BIAS = new M4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
function shadows() {
  const n = S.q > .8 && renderer.capabilities.maxTextureSize >= 8192 && !phone ? 8192 : S.q > .3 ? 4096 : 2048;
  if (n !== shN) { sh0?.dispose(); sh1?.dispose(); sh0?.depthTexture.dispose(); sh1?.depthTexture.dispose(); sh0 = depthRT(n); sh1 = depthRT(max(2048, n / 2)); shN = n; U.uSh0.value = sh0.depthTexture; U.uSh1.value = sh1.depthTexture; U.uShTexel0.value = 1 / n; }
  if (U.uSunE.value.x <= 0) { for (const t of [sh0, sh1]) { renderer.setRenderTarget(t); renderer.clear(); } return; } plants?.shadows(clamp(S.q * 1.3, .12, 1));
  for (const [rt, m, r, c] of [[sh0, U.uShM0, 104, [-22, 0, 6]], [sh1, U.uShM1, 330, [0, 0, 0]]]) {
    Object.assign(shCam, { left: -r, right: r, top: r, bottom: -r, near: 1, far: 1400 }); shCam.up.set(0, 0, 1); shCam.position.set(...c).addScaledVector(U.uSunDir.value, 700); shCam.lookAt(...c); shCam.updateProjectionMatrix(); shCam.updateMatrixWorld();
    renderer.setRenderTarget(rt); renderer.clear(); renderer.render(shadowScene, shCam); m.value.multiplyMatrices(BIAS, shCam.projectionMatrix).multiply(shCam.matrixWorldInverse);
  }
}

// ------------------------------------------------------------------ camera: verticals stay vertical, as with a view camera, until you look well up or down
const dirOf = (yaw, p) => new V3(cos(yaw) * cos(p), sin(yaw) * cos(p), sin(p));
function setCam(w, h) {
  const free = document.body.classList.contains('bare') ? 0 : (parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--ph')) || 0) + 12; S.pan += (free - S.pan) * (S.snap ? 1 : .12); const p = min(.6, S.pan / h), asp = w / (h * (1 - p)), tH = 18 / S.lens, tV = min(max(tH / asp, tH * .581), S.lens < 18 ? 1.15 : asp < 1 ? .74 : .80), a = S.pitch, m = tan(clamp(a, -1.4, 1.4)), s = 1 - sst(.42, .72, abs(a)), shift = s * m, tilt = atan(m) - atan(shift);
  const tF = tV / (1 - p); cam.fov = 2 * atan(tF) * 180 / PI; cam.aspect = w / h; cam.near = inside(S.eye.x, S.eye.y, S.eye.z) ? .08 : .2; cam.updateProjectionMatrix(); cam.projectionMatrix.elements[9] = shift / tF - p; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  cam.position.copy(S.eye); cam.lookAt(S.eye.clone().add(dirOf(S.yaw, tilt))); cam.updateMatrixWorld();
}
const target = () => S.eye.clone().addScaledVector(dirOf(S.yaw, S.pitch), S.dist);
function pose(v) { const e = new V3(...v.cam).multiplyScalar(FT), t = new V3(...v.tgt).multiplyScalar(FT), d = t.clone().sub(e); return { eye: e, yaw: atan2(d.y, d.x), pitch: atan(d.z / hypot(d.x, d.y)), dist: d.length(), lens: v.lens, time: v.time }; }
export function goto(id, jump) {
  const v = VIEWS[id - 1], b = pose(v); S.view = id; S.playing = false; setWalk(false);
  if (jump || calm) { S.eye.copy(b.eye); Object.assign(S, { yaw: b.yaw, pitch: b.pitch, dist: b.dist, lens: b.lens }); setTime(b.time); S.tween = null; return; }
  let dy = (b.yaw - S.yaw) % (2 * PI); if (dy > PI) dy -= 2 * PI; if (dy < -PI) dy += 2 * PI;
  S.tween = { t: 0, a: { eye: S.eye.clone(), yaw: S.yaw, pitch: S.pitch, dist: S.dist, lens: S.lens, time: S.time }, b: { ...b, yaw: S.yaw + dy } };
}
export const setTime = t => { S.time = clamp(t, 4.6, 21.8); S.dirty = true; };
export const setDetail = v => { S.maxDetail = v; S.q = S.hold ? min(S.q, v) : v; S.dirtySh = true; ceiling = 1; };
export const setWash = v => { U.uWash.value = v; };
export const setHold = f => { S.hold = f; if (!f) S.q = S.maxDetail; ceiling = 1; };
export function setWalk(on) { if (S.walk === on) return; S.walk = on; if (on) { S.eye.z = groundZ(S.eye.x) + 1.65; S.pitch = clamp(S.pitch, -.35, .35); S.lens = 22; } ui?.walk(on); }

// ------------------------------------------------------------------ input
const ptr = new Map(), keys = new Set(); let push = 0, pinch = 0; const touched = () => { S.tween = null; S.view = null; };
canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); pinch = 0; });
canvas.addEventListener('pointermove', e => {
  const p = ptr.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; ptr.set(e.pointerId, [e.clientX, e.clientY]); touched(); const k = 2.6 / innerHeight;
  if (ptr.size === 1 && !(e.buttons & 2) && !e.shiftKey) { if (S.walk) { S.yaw += dx * k * .7; S.pitch = clamp(S.pitch + dy * k * .7, -1.2, 1.35); } else { const t = target(); S.yaw -= dx * k; S.pitch = clamp(S.pitch - dy * k, -1.45, 1.35); S.eye.copy(t).addScaledVector(dirOf(S.yaw, S.pitch), -S.dist); floor(); } }
  else { const f = S.dist / innerHeight * (ptr.size > 1 ? .6 : 1.2), r = new V3(sin(S.yaw), -cos(S.yaw), 0); S.eye.addScaledVector(r, -dx * f); S.eye.z += dy * f; floor(); if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = hypot(a[0] - b[0], a[1] - b[1]); if (pinch) dolly(pinch / d); pinch = d; } }
});
for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, e => { ptr.delete(e.pointerId); pinch = 0; });
canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('wheel', e => { e.preventDefault(); touched(); dolly(exp(clamp(e.deltaY, -120, 120) * .0012)); }, { passive: false });
function dolly(f) { if (S.walk) { step(new V3(cos(S.yaw), sin(S.yaw), 0), (1 - f) * 8); return; } const d = clamp(S.dist * f, 1.5, 420), D = dirOf(S.yaw, S.pitch); S.eye.addScaledVector(D, S.dist - d); if (d < 2 && f < 1) { S.dist = 8; } else S.dist = d; floor(); }
function floor() { S.eye.z = max(S.eye.z, groundZ(S.eye.x) + .5); S.eye.x = clamp(S.eye.x, -260, 260); S.eye.y = clamp(S.eye.y, -260, 260); S.eye.z = min(S.eye.z, 260); }
function step(d, m) { S.eye.addScaledVector(d, m); floor(); if (S.walk) S.eye.z = groundZ(S.eye.x) + 1.65; }
addEventListener('keydown', e => { if (e.target.matches?.('input,select') && !/^[1-9]$/.test(e.key)) return; if (/^[1-9]$/.test(e.key)) return ui.pick(+e.key); keys.add(e.code); if (/Arrow|Space/.test(e.code)) e.preventDefault(); }); addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
export const walkPush = v => { push = v; if (v) touched(); };
function move(dt) {
  let f = push, r = 0, u = 0; const K = (...c) => c.some(k => keys.has(k)); if (K('KeyW', 'ArrowUp')) f++; if (K('KeyS', 'ArrowDown')) f--; if (K('KeyD', 'ArrowRight')) r++; if (K('KeyA', 'ArrowLeft')) r--; if (K('KeyE')) u++; if (K('KeyQ')) u--; if (!f && !r && !u) return;
  touched(); const v = (S.walk ? 2.6 : clamp(S.dist * .5, 3, 30)) * (K('ShiftLeft', 'ShiftRight') ? 3 : 1) * dt; step(new V3(cos(S.yaw), sin(S.yaw), 0), f * v); step(new V3(sin(S.yaw), -cos(S.yaw), 0), r * v); if (u && !S.walk) { S.eye.z += u * v; floor(); }
}

// ------------------------------------------------------------------ the frame
const fr = new THREE.Frustum(), pm = new M4(), R4 = new M4().set(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, 2 * WZ, 0, 0, 0, 1), skyM = skyMat(), planesOf = (P, W) => { pm.multiplyMatrices(P, W); fr.setFromProjectionMatrix(pm); return fr.planes.map(p => p.clone()); };
const sq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), skyM); sq.frustumCulled = false; skyScene.add(sq);
function drawSky(P, W) { skyM.uniforms.uInv.value.multiplyMatrices(P, W).invert(); renderer.render(skyScene, cam); }
let lastSun = -99, lastQ = -1;
function frame(w, h) {
  const q = S.q, inn = inside(S.eye.x, S.eye.y, S.eye.z);
  if (S.dirty) { sky.set(S.time); S.dirty = false; if (abs(sky.elev - lastSun) > .02) { lastSun = sky.elev; S.dirtySh = true; } ui?.time(S.time, sky.elev); }
  if (S.dirtySh || abs(q - lastQ) > .12) { S.dirtySh = false; lastQ = q; shadows(); }
  const pr = (phone ? 1 : lerp(1, 1.3, sst(.88, 1, q))) * Math.round(20 * lerp(.7, 1, sst(0, .28, q)) * lerp(1, min(devicePixelRatio, 2), sst(.22, .75, q))) / 20, W = max(2, w * pr | 0), H = max(2, h * pr | 0); post.size(W, H);
  setCam(w, h); U.uEye.value.copy(S.eye); U.uShTaps.value = q > .92 ? 24 : q > .7 ? 12 : q > .15 ? 6 : 1; U.uShSoft.value = lerp(6, .9, sst(2, 14, sky.elev)); renderer.info.reset();
  const C = .6 * exp(7.8 * q ** 1.1), planes = planesOf(cam.projectionMatrix, cam.matrixWorldInverse); let planes2 = null;
  const refl = q > .12 && S.eye.z > WZ && S.eye.z < 90 && sst(150, 100, hypot(S.eye.x + 20, S.eye.y)) > 0 && pools.some(p => fr.intersectsBox(p.bb)); water_.uReflOn.value = refl ? 1 : 0;
  if (refl) { mirror.matrixWorldInverse.multiplyMatrices(cam.matrixWorldInverse, R4); mirror.matrixWorld.copy(mirror.matrixWorldInverse).invert(); planes2 = planesOf(cam.projectionMatrix, mirror.matrixWorldInverse); }
  let tp = plants.update(S.eye, planes, planes2, C, lerp(.012, .0005, sst(0, .7, q))); const tg = grass.update(S.eye, planes, .05 * exp(log(2500) * q), q < .06 ? 0 : S.eye.z > 40 ? (q > .85 ? 165 : 0) : lerp(10, 165, q ** 1.6));
  steel.forEach(m => m.visible = q > .3 || inn);
  if (refl) {
    const k = lerp(.35, 1, q); rtR.setSize(W * k | 0, H * k | 0); mirror.projectionMatrix.copy(cam.projectionMatrix); // oblique near plane at the water
    const P = mirror.projectionMatrix.elements, cp = new THREE.Vector4(0, 0, 1, -WZ + .004).applyMatrix4(mirror.matrixWorld.clone().transpose()); const qx = (Math.sign(cp.x) + P[8]) / P[0], qy = (Math.sign(cp.y) + P[9]) / P[5], qw = (1 + P[10]) / P[14]; cp.multiplyScalar(2 / (cp.x * qx + cp.y * qy - cp.z + cp.w * qw)); P[2] = cp.x; P[6] = cp.y; P[10] = cp.z + 1; P[14] = cp.w; mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert();
    pools.forEach(p => p.visible = false); grass.lv.forEach(L => { L.v = L.mesh.visible; L.mesh.visible = false; }); U.uEye.value.z = 2 * WZ - S.eye.z; renderer.setRenderTarget(rtR); renderer.clear(); drawSky(cam.projectionMatrix, mirror.matrixWorldInverse); renderer.render(scene, mirror); U.uEye.value.copy(S.eye); pools.forEach(p => p.visible = true); grass.lv.forEach(L => L.mesh.visible = L.v);
    water_.uReflM.value.multiplyMatrices(BIAS, cam.projectionMatrix).multiply(cam.matrixWorldInverse);
  }
  renderer.setRenderTarget(post.main); renderer.clear(); drawSky(cam.projectionMatrix, cam.matrixWorldInverse); renderer.render(scene, cam);
  S.ev += ((inn && sky.elev > -2 ? lerp(1.5, 1.75, U.uWash.value) : 0) - S.ev) * (S.snap ? 1 : .06); S.snap = false; renderer.setPixelRatio(1); renderer.setSize(W, H, false); post.print(sky.L, S.ev - lerp(.40, .62, sst(8, 30, sky.elev)), q > .1 ? sky.L.lamps * .42 : 0); S.tris = renderer.info.render.triangles;
}

// ------------------------------------------------------------------ hold a frame rate by moving detail under the ceiling the slider sets
let ceiling = 1, tq = 0; const times = [];
function govern(dt, now) {
  times.push(dt); if (times.length > 24) times.shift(); const s = [...times].sort((a, b) => a - b); S.fps = 1 / s[s.length >> 1]; if (now < tq || times.length < 8) return; tq = now + .28;
  if (!S.hold) { S.q = S.maxDetail; return; } const r = S.fps / min(S.hold, S.hz);
  if (r < .9) { S.q = max(0, S.q - clamp((1 - r) * .16, .012, .1)); ceiling = S.q + .02; times.length = 0; } else if (r > .965 && S.q < S.maxDetail) { ceiling = min(1, ceiling + .0015); const n = min(S.maxDetail, ceiling, S.q + (r > 1.35 ? .035 : .008)); if (n > S.q + .001) { S.q = n; times.length = 0; } } if (S.q > S.maxDetail) S.q = S.maxDetail;
}
let last = 0;
function tick(ms) {
  requestAnimationFrame(tick); const now = ms / 1000, dt = min(3, now - last); last = now; if (!dt) return; U.uTime.value = calm ? 0 : now % 3600; move(min(dt, .1));
  if (S.playing) { S.time += dt * .55; if (S.time > 21.8) S.time = 4.6; S.dirty = true; }
  if (S.tween) { const T = S.tween; T.t = min(1, T.t + min(dt, .06) / 2.2); const e = T.t < .5 ? 4 * T.t ** 3 : 1 - (2 - 2 * T.t) ** 3 / 2, { a, b } = T, mid = sin(PI * e) * min(26, a.eye.distanceTo(b.eye) * .16); S.eye.lerpVectors(a.eye, b.eye, e); S.eye.z += mid; for (const k of ['yaw', 'pitch', 'dist', 'lens']) S[k] = lerp(a[k], b[k], e); setTime(lerp(a.time, b.time, e)); if (T.t >= 1) S.tween = null; }
  frame(innerWidth, innerHeight); govern(dt, now); ui.stats(S);
}

// ------------------------------------------------------------------ start
{ // measure the display's refresh rate while the page is still idle
  const d = []; let p = 0; const f = t => { if (p) d.push(t - p); p = t; if (d.length < 40) requestAnimationFrame(f); else { const m = d.sort((a, b) => a - b)[14]; S.hz = [60, 75, 90, 120, 144, 165, 240].reduce((a, b) => abs(1000 / b - m) < abs(1000 / a - m) ? b : a); } }; requestAnimationFrame(f);
}
let ui; const total = 8.1e6; let got = 0; const prog = n => { got += n; document.querySelector('#bar i').style.width = min(100, got / total * 100) + '%'; };
function build(p) {
  for (const d of p.parts) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p.get(d.pos), 4, true)); g.setAttribute('normal', new THREE.BufferAttribute(p.get(d.nor), 4, true)); g.setAttribute('col', new THREE.BufferAttribute(p.get(d.col), 4, true)); g.setAttribute('uv', d.uv ? new THREE.BufferAttribute(p.get(d.uv), 2, true) : new THREE.BufferAttribute(new Uint16Array(d.pos[2] / 2), 2, true)); g.setIndex(new THREE.BufferAttribute(p.get(d.idx), 1));
    const [x, y, z, a, b, c] = d.box, bb = new THREE.Box3(new V3(x - a, y - b, z - c), new V3(x + a, y + b, z + c)); g.boundingBox = bb; g.boundingSphere = bb.getBoundingSphere(new THREE.Sphere());
    const roof = /roof_glass|dome_glass|frost_glass/.test(d.mat), m = roof ? glassRoof(d.mat, d.box) : d.mat === 'clear_glass' ? glassClear(d.box) : d.mat === 'water' ? water(d.box, water_) : hard(d.mat, d.box), mesh = new THREE.Mesh(g, m); mesh.matrixAutoUpdate = false; mesh.renderOrder = roof ? 2 : d.mat === 'clear_glass' ? 1 : 0; scene.add(mesh);
    if (d.mat === 'water') { mesh.bb = bb; pools.push(mesh); } if (/steelwork/.test(d.house)) steel.push(mesh); if (/white|stone|terracotta/.test(d.mat)) { const s = new THREE.Mesh(g, hardDepth(d.box)); s.frustumCulled = false; shadowScene.add(s); }
  }
}
(async () => {
  const [b, s, l] = await Promise.all(['building', 'sky', 'lawn'].map(n => load(n, prog))); sky = new Sky(s); build(b); plants = new Plants(scene, shadowScene); grass = new Grass(scene, l);
  ui = new UI({ S, goto, setTime, setDetail, setHold, setWash, setWalk, walkPush });
  if (qs.get('ui') === '0') document.body.classList.add('bare', 'noui'); if (qs.has('wash')) { setWash(+qs.get('wash')); const w = document.querySelector('#wash'); w.value = qs.get('wash') * 100; w.dispatchEvent(new Event('input')); } if (qs.has('q')) { S.hold = 0; S.maxDetail = S.q = +qs.get('q'); ui.sync(); } goto(+(qs.get('view') || 2), true); if (qs.has('cam')) { const p = pose({ cam: qs.get('cam').split(',').map(Number), tgt: (qs.get('tgt') || '0,0,30').split(',').map(Number), lens: 30, time: 12 }); S.eye.copy(p.eye); Object.assign(S, { yaw: p.yaw, pitch: p.pitch, dist: p.dist, view: null }); } if (qs.has('lens')) S.lens = +qs.get('lens'); if (qs.has('pitch')) S.pitch = +qs.get('pitch'); if (qs.has('t')) setTime(+qs.get('t')); S.snap = true;
  const rest = (async () => { for (const n of ['plants_court', 'plants_glass', 'plants_trees']) { plants.add(await load(n, prog)); S.dirtySh = true; } })();
  if (qs.has('still')) { await rest; const n = +(qs.get('still') || 1); U.uTime.value = 3; for (let i = 0; i < n; i++) { S.snap = true; frame(innerWidth, innerHeight); } renderer.getContext().finish(); ui.stats({ ...S, fps: 0 }); document.body.classList.add('ready'); window.DONE = { tris: S.tris, q: S.q }; return; }
  requestAnimationFrame(t => { last = t / 1000; document.body.classList.add('ready'); requestAnimationFrame(tick); }); await rest; document.body.classList.add('full');
})().catch(e => { console.error(e); document.body.classList.add('failed'); });
window.GARDEN = { S, U, frame, goto, setTime };
