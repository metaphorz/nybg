// Every leaf of the Blender scene, instanced. Leaf cards are stored in random order, so drawing the first
// n of them gives an evenly thinned plant; the survivors are enlarged to keep its mass. That makes detail a dial.
import * as THREE from '../lib/three.min.js';
import { plant, plantDepth } from './materials.js';
const LEVELS = [1, .5, .25, .12, .055, .025, .010];
export class Plants {
  constructor(scene, shadowScene) { this.scene = scene; this.shadow = shadowScene; this.kinds = []; this.n = 0; }
  add(pack) {
    for (const p of pack.plants) {
      const I = pack.get(p.inst), E = pack.get(p.env), n = I.length / 5, rnd = Float32Array.from({ length: n }, (_, i) => (Math.sin(i * 91.7 + p.h * 13.1) * 43758.5453 % 1 + 1) % 1);
      const K = { name: p.name, h: p.h, r: p.r, I, E, n, rnd, slots: [], small: p.r < 1.8, tree: /tree|conifer/.test(p.name) };
      for (const s of p.slots) {
        const q = s.quads ? pack.get(s.quads) : new Int16Array(0), qt = s.qt ? pack.get(s.qt) : [], nq = q.length / 12, k0 = s.k0 ? pack.get(s.k0) : new Int16Array(0), ka = s.ka ? pack.get(s.ka) : [], kt = s.kt ? pack.get(s.kt) : [], nk = k0.length / 3, nv = (nq + nk) * 4;
        const S = s.box.slice(3), ks = s.ks || 1, P = new Int16Array(nv * 4), O = new Int16Array(nv * 4), N = new Int8Array(nv * 4), idx = nv < 65536 ? new Uint16Array((nq + nk) * 6) : new Uint32Array((nq + nk) * 6);
        const nrm = (a, b, v, t) => { let x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0]; const l = Math.hypot(x, y, z) || 1; for (let i = 0; i < 4; i++) { N[(v + i) * 4] = x / l * 127; N[(v + i) * 4 + 1] = y / l * 127; N[(v + i) * 4 + 2] = z / l * 127; N[(v + i) * 4 + 3] = Math.min(127, t[i] / 2); } };
        for (let i = 0; i < nq; i++) { const v = i * 4, g = j => [0, 1, 2].map(c => q[i * 12 + j * 3 + c] / 32767 * S[c]), a = g(0), b = g(1), c = g(2), d = g(3); nrm([0, 1, 2].map(k => c[k] - a[k]), [0, 1, 2].map(k => d[k] - b[k]), v, [0, 1, 2, 3].map(j => qt[v + j])); for (let j = 0; j < 4; j++) for (let c2 = 0; c2 < 3; c2++) P[(v + j) * 4 + c2] = q[i * 12 + j * 3 + c2]; }
        const cl = x => Math.max(-32767, Math.min(32767, x));
        for (let i = 0; i < nk; i++) { const v = (nq + i) * 4, A = [], W = []; for (let c = 0; c < 3; c++) { A[c] = ka[i * 6 + c] / 127 * ks; W[c] = ka[i * 6 + 3 + c] / 127 * ks; } nrm(A, W.map(x => -2 * x), v, Array(4).fill(kt[i]));
          for (let c = 0; c < 3; c++) { const o = [0, A[c] * .45 + W[c], A[c], A[c] * .45 - W[c]], m = A[c] * .475; for (let j = 0; j < 4; j++) { P[(v + j) * 4 + c] = cl(k0[i * 3 + c] + o[j] / S[c] * 32767); O[(v + j) * 4 + c] = cl((o[j] - m) / ks * 16383); } } }
        for (let i = 0; i < nq + nk; i++) idx.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6);
        const at = { position: new THREE.BufferAttribute(P, 4, true), off: new THREE.BufferAttribute(O, 4, true), nt: new THREE.BufferAttribute(N, 4, true) }, ix = new THREE.BufferAttribute(idx, 1);
        const u = { uC: { value: new THREE.Vector3(...s.box.slice(0, 3)) }, uS: { value: new THREE.Vector3(...S) }, uKs: { value: /petal|stamen/.test(s.mat) ? 0 : ks }, uSway: { value: /bark/.test(s.mat) ? .25 : /reed|lotus|petal|stamen/.test(s.mat) ? 1.2 : K.tree ? .35 : .6 } };
        K.slots.push({ at, ix, nq, nk, main: plant(s.mat, u), depth: plantDepth(u), petal: /petal|stamen/.test(s.mat) });
      }
      K.lv = LEVELS.map(f => this.level(K, f, this.scene, 'main')); K.sh = this.level(K, 1, this.shadow, 'depth'); this.kinds.push(K); this.n += n;
    }
  }
  level(K, f, scene, which) {
    const buf = { iP: new THREE.InstancedBufferAttribute(new Float32Array(K.n * 4), 4), iR: new THREE.InstancedBufferAttribute(new Float32Array(K.n * 4), 4), iE: new THREE.InstancedBufferAttribute(new Uint8Array(K.n * 4), 4, true) }; Object.values(buf).forEach(b => b.setUsage(THREE.DynamicDrawUsage));
    const meshes = K.slots.map(s => { const g = new THREE.InstancedBufferGeometry(); Object.entries(s.at).forEach(([k, a]) => g.setAttribute(k, a)); g.setIndex(s.ix); Object.entries(buf).forEach(([k, a]) => g.setAttribute(k, a)); g.instanceCount = 0; const m = new THREE.Mesh(g, s[which]); m.frustumCulled = false; m.matrixAutoUpdate = false; scene.add(m); return m; });
    const L = { f, buf, meshes, c: 0 }; this.range(K, L, f); return L;
  }
  range(K, L, f) { L.f = f; L.tris = 0; K.slots.forEach((s, i) => { const k = f >= 1 || (s.petal && f > .012) ? s.nk : Math.ceil(s.nk * f), q = s.nq + k; L.meshes[i].geometry.setDrawRange(0, q * 6); L.tris += q * 2; }); }
  push(K, L, i, k) {
    const c = L.c++, { iP, iR, iE } = L.buf, a = K.I, j = i * 5; iP.array.set([a[j], a[j + 1], a[j + 2], a[j + 4]], c * 4); iR.array.set([Math.cos(a[j + 3]), Math.sin(a[j + 3]), K.rnd[i], k], c * 4); iE.array.set(K.E.subarray(i * 4, i * 4 + 4), c * 4);
  }
  flush(L, vis = true) { for (const b of Object.values(L.buf)) { b.clearUpdateRanges(); b.addUpdateRange(0, L.c * 4); b.needsUpdate = L.c > 0; } for (const m of L.meshes) { m.geometry.instanceCount = L.c; m.visible = vis && L.c > 0; } }
  // C: detail constant. A plant of radius r at distance d keeps the fraction C (r/d)^1.6 of its leaves.
  update(eye, planes, planes2, C, minPx) {
    let tris = 0; const x = eye.x, y = eye.y, z = eye.z;
    for (const K of this.kinds) {
      for (const L of K.lv) L.c = 0;
      for (let i = 0; i < K.n; i++) {
        const j = i * 5, a = K.I, s = a[j + 4], cx = a[j], cy = a[j + 1], cz = a[j + 2] + K.h * s / 2, r = K.r * s * 1.05, d = Math.max(.5, Math.hypot(cx - x, cy - y, cz - z) - r * .8);
        const inside = P => { for (const p of P) if (p.normal.x * cx + p.normal.y * cy + p.normal.z * cz + p.constant < -r) return false; return true; };
        if (r / d < minPx || !(inside(planes) || (planes2 && inside(planes2)))) continue;
        const f = Math.min(1, Math.max(K.small ? .055 : 0, C * (r / d) ** 1.6)); let l = 0; while (l < LEVELS.length - 1 && LEVELS[l + 1] >= f) l++; this.push(K, K.lv[l], i, Math.min(4, LEVELS[l] ** -.5));
      }
      for (const L of K.lv) { this.flush(L); tris += L.c * L.tris; }
    }
    return tris;
  }
  shadows(f) { for (const K of this.kinds) { const g = Math.min(1, K.small ? f * .7 : f); this.range(K, K.sh, g); K.sh.c = 0; for (let i = 0; i < K.n; i++) this.push(K, K.sh, i, Math.min(4, g ** -.5)); this.flush(K.sh); } }
}
