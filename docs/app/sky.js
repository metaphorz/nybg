// Sky radiance from tables baked with Blender's multiple-scattering sky, interpolated by solar elevation
import * as THREE from '../lib/three.min.js';
import { U } from './materials.js';
import { sun, localDir, beam, look } from './sun.js';
const half = h => { const s = h >> 15 ? -1 : 1, e = h >> 10 & 31, f = h & 1023; return s * (e ? 2 ** (e - 15) * (1 + f / 1024) : 2 ** -14 * f / 1024); };
export class Sky {
  constructor(p) {
    const raw = p.get(p.rgb); this.T = Float32Array.from(raw, half); this.el = p.el; this.w = p.w; this.h = p.h;
    this.data = new Float32Array(p.w * p.h * 4).fill(1); this.tex = new THREE.DataTexture(this.data, p.w, p.h, THREE.RGBAFormat, THREE.HalfFloatType);
    this.half = new Uint16Array(p.w * p.h * 4); this.tex.image.data = this.half; this.tex.minFilter = this.tex.magFilter = THREE.LinearFilter; U.uSkyTex.value = this.tex;
  }
  set(time, weather = .5) {
    const { el, az } = sun(time), d = localDir(el, az), L = look(el), { w, h, data } = this, E = this.el; this.L = L; this.elev = el;
    let i = 0; while (i < E.length - 2 && el > E[i + 1]) i++;
    const f = Math.min(1, Math.max(0, (el - E[i]) / (E[i + 1] - E[i]))), n = w * h * 3, a = i * n, b = a + n;
    for (let k = 0, j = 0; k < w * h; k++, j += 4) for (let c = 0; c < 3; c++) { const v = (this.T[a + k * 3 + c] * (1 - f) + this.T[b + k * 3 + c] * f) * L.sky; data[j + c] = v; this.half[j + c] = THREE.DataUtils.toHalfFloat(Math.min(v, 6e4)); this.half[j + 3] = 15360; }
    this.tex.needsUpdate = true;
    const up = Math.min(1, Math.max(0, (el + .6) / 1.6)), B = beam(el).map(v => v * 4.6 * L.sunGain * up);
    U.uSunDir.value.set(...d); U.uSunE.value.set(...B); U.uSkyAz.value = Math.atan2(d[0], d[1]); U.uCloud.value.set(...L.cloud); U.uHaze.value.set(...L.haze); U.uHazeLen.value = L.hazeLen;
    const hi = Math.min(1, Math.max(0, (el - 8) / 17)); U.uSkyDeep.value.set(1 - .52 * hi, 1 - .42 * hi, 1 - .26 * hi); // the darker blue of a clear midday, as photographs show it
    U.uLampE.value.set(1, .56, .23).multiplyScalar(.27 * L.lamps); U.uStars.value = Math.min(1, Math.max(0, (-el - 4) / 4));
    // ambient light: project sky, thin cloud and lawn bounce onto spherical harmonics
    const S = Array.from({ length: 9 }, () => [0, 0, 0]), Up = [0, 0, 0], K = [.282095 ** 2 * Math.PI, ...Array(3).fill(.488603 ** 2 * 2.0944), 1.092548 ** 2 * .785398, 1.092548 ** 2 * .785398, .315392 ** 2 * .785398, 1.092548 ** 2 * .785398, .546274 ** 2 * .785398];
    const add = (x, y, z, c, dw) => { const Y = [1, y, z, x, x * y, y * z, 3 * z * z - 1, x * z, x * x - y * y]; for (let m = 0; m < 9; m++) for (let q = 0; q < 3; q++) S[m][q] += c[q] * Y[m] * dw; };
    const a0 = Math.atan2(d[0], d[1]);
    for (let r = 0; r < h; r += 2) { const e = (r + 1) / h * Math.PI / 2, dw = Math.cos(e) * (2 * Math.PI / 2 / h) * (4 * Math.PI / w);
      for (let q = 0; q < w; q += 4) for (const s of [-1, 1]) { const A = a0 + s * (q + 2) / w * Math.PI, x = Math.sin(A) * Math.cos(e), y = Math.cos(A) * Math.cos(e), z = Math.sin(e), j = ((r + 1) * w + q + 2) * 4, cl = .30 * Math.min(1, z / .2 + .15), c = [0, 1, 2].map(k => data[j + k] * (1 - cl) + L.cloud[k] * .75 * cl); add(x, y, z, c, dw); for (let k = 0; k < 3; k++) Up[k] += c[k] * z * dw; } }
    const g = [.08, .10, .055].map((k, q) => k * (Up[q] + B[q] * Math.max(d[2], 0)) / Math.PI);
    for (let r = 0; r < 8; r++) for (let q = 0; q < 12; q++) { const e = -(r + .5) / 8 * Math.PI / 2, A = q / 12 * 2 * Math.PI; add(Math.sin(A) * Math.cos(e), Math.cos(A) * Math.cos(e), Math.sin(e), g, Math.cos(e) * (Math.PI / 16) * (Math.PI / 6)); }
    S.forEach((v, m) => U.uSH.value[m].set(...v.map(x => x * K[m])));
  }
}
