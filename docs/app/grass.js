// Lawn blades in 2 m tiles laid round the camera. The mask baked from the model keeps them off paths and floors.
import * as THREE from '../lib/three.min.js';
import { grass } from './materials.js';
const CELL = 2, LV = [1, .5, .25, .12, .055, .025, .01], N = 9000;
export class Grass {
  constructor(scene, p) {
    const m = p.get(p.mask), n = p.n, ext = this.ext = p.ext, tex = new THREE.DataTexture(m, n, n, THREE.RGFormat, THREE.UnsignedByteType); tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.needsUpdate = true;
    this.g = Math.floor(ext * 2 / CELL); this.ok = new Uint8Array(this.g ** 2); const s = n / this.g; for (let y = 0; y < n; y += 2) for (let x = 0; x < n; x += 2) if (m[(y * n + x) * 2] > 127) this.ok[Math.floor(y / s) * this.g + Math.floor(x / s)] = 1;
    const P = new Float32Array(N * 9), B = new Float32Array(N * 12); let r = 7; const R = () => (r = r * 16807 % 2147483647) / 2147483647;
    for (let i = 0; i < N; i++) { const x = (R() - .5) * CELL, y = (R() - .5) * CELL, h = .055 * (.6 + .8 * R()), a = R() * 6.283, w = .0068, l = (R() - .5) * 2; [[-1, 0], [1, 0], [0, 1]].forEach(([s2, t], k) => { P.set([x, y, h], i * 9 + k * 3); B.set([Math.cos(a) * w * s2, Math.sin(a) * w * s2, t, l], i * 12 + k * 4); }); }
    const pos = new THREE.BufferAttribute(P, 3), bl = new THREE.BufferAttribute(B, 4), mat = grass({ uMask: { value: tex }, uExt: { value: ext } });
    this.lv = LV.map(f => { const g = new THREE.InstancedBufferGeometry(), b = new THREE.InstancedBufferAttribute(new Float32Array(this.g ** 2 * 4), 4); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', pos); g.setAttribute('bl', bl); g.setAttribute('iP', b); const c = Math.round(N * f); g.setDrawRange(0, c * 3); g.instanceCount = 0; const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; scene.add(mesh); return { f, b, g, mesh, tris: c }; });
  }
  update(eye, planes, C, rad) {
    const { g, ext, ok, lv } = this, c = lv.map(() => 0), gi = v => Math.min(g - 1, Math.max(0, Math.floor((v + ext) / CELL))), R2 = rad * rad;
    if (rad > 1) for (let j = gi(eye.y - rad); j <= gi(eye.y + rad); j++) for (let i = gi(eye.x - rad); i <= gi(eye.x + rad); i++) {
      if (!ok[j * g + i]) continue; const x = (i + .5) * CELL - ext, y = (j + .5) * CELL - ext, d2 = (x - eye.x) ** 2 + (y - eye.y) ** 2; if (d2 > R2) continue;
      let vis = true; for (const p of planes) if (p.normal.x * x + p.normal.y * y - p.normal.z * .4 + p.constant < -1.8) { vis = false; break; } if (!vis) continue;
      const d = Math.max(1.5, Math.sqrt(d2 + eye.z * eye.z)), f = Math.min(1, C * (3 / d) ** 1.35); let l = 0; while (l < LV.length - 1 && LV[l + 1] >= f) l++; if (LV[l] > f * 3 && l === LV.length - 1) continue;
      lv[l].b.array.set([x, y, (i * 7 + j * 13) % 4, Math.min(5, LV[l] ** -.55)], c[l]++ * 4);
    }
    let t = 0; lv.forEach((L, l) => { L.b.clearUpdateRanges(); L.b.addUpdateRange(0, c[l] * 4); L.b.needsUpdate = c[l] > 0; L.g.instanceCount = c[l]; L.mesh.visible = c[l] > 0; t += c[l] * L.tris; }); return t;
  }
}
