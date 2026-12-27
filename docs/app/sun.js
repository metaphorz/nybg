// Solar position, same algorithm as conservatory/sun.py. Clock is Eastern Daylight Time.
export const LAT = 40.8639, LON = -73.8819, AZ_Y = -32.33, DOY = 196;
const { PI, sin, cos, tan, asin, atan2 } = Math, rad = PI / 180;
export function sun(t, doy = DOY) {
  const g = 2 * PI / 365 * (doy - 1 + (t - 12) / 24);
  const eq = 229.18 * (.000075 + .001868 * cos(g) - .032077 * sin(g) - .014615 * cos(2 * g) - .040849 * sin(2 * g));
  const de = .006918 - .399912 * cos(g) + .070257 * sin(g) - .006758 * cos(2 * g) + .000907 * sin(2 * g) - .002697 * cos(3 * g) + .00148 * sin(3 * g);
  const ha = ((t * 60 + eq + 4 * LON + 240) / 4 - 180) * rad, la = LAT * rad;
  let e = asin(sin(la) * sin(de) + cos(la) * cos(de) * cos(ha)) / rad;
  const az = atan2(-sin(ha) * cos(de), sin(de) * cos(la) - cos(de) * sin(la) * cos(ha)) / rad;
  if (e > -1 && e <= 20) e += 1.02 / tan((e + 10.3 / (e + 5.11)) * rad) / 60;
  return { el: e, az: (az + 360) % 360 };
}
export function localDir(el, az) { const a = (az - AZ_Y) * rad, e = el * rad; return [sin(a) * cos(e), cos(a) * cos(e), sin(e)]; }
export function beam(el) { // clear-sky extinction with air mass, normalised to a white noon
  const e = Math.max(el, .1), am = 1 / (sin(e * rad) + .15 * (e + 3.885) ** -1.253);
  return [.072, .135, .285].map(k => Math.exp(-k * am) / Math.exp(-k * 1.05));
}
// Look table keyed by solar elevation: the settings used for the nine renders, interpolated
const LOOK = [ // el, sky, cloud rgb, cloud radiance, EV, haze rgb, haze length m, sun gain, lamps, contrast, saturation, gain
  [-12, 1.6, .30, .34, .62, .006, 4.1, .003, .006, .020, 600, 0, 1, .10, .98, 1.1],
  [-6.8, 1.4, .34, .36, .62, .010, 3.5, .004, .009, .026, 600, 0, 1, .10, 1.0, 1.1],
  [-4.9, 1.0, .80, .36, .34, .10, 3.35, .014, .024, .050, 620, 0, 1, .10, 1.0, 1.1],
  [-2, .60, .95, .42, .34, .24, 2.4, .06, .05, .07, 620, 0, .7, .12, 1.15, 1.1],
  [0, .32, 1, .46, .34, .50, 1.6, .13, .10, .10, 620, 2.1, .45, .15, 1.3, 1.12],
  [3, .20, 1, .50, .36, .70, 1.08, .19, .14, .13, 660, 2.3, .32, .16, 1.36, 1.13],
  [8, .19, 1, .66, .48, .95, .90, .30, .25, .22, 900, 2.0, .12, .17, 1.3, 1.1],
  [14, .175, 1, .85, .70, 1.4, .75, .38, .37, .33, 1300, 1.6, 0, .19, 1.2, 1.07],
  [25, .17, 1, .94, .84, 1.75, .55, .40, .43, .44, 1500, 1.45, 0, .20, 1.17, 1.07],
  [51, .17, 1, .99, .97, 1.6, .40, .36, .45, .56, 1700, 1.4, 0, .20, 1.17, 1.07],
  [72, .17, 1, 1, 1, 1.9, .22, .36, .46, .60, 2400, 1.4, 0, .20, 1.17, 1.07]];
export function look(el) {
  let i = 0; while (i < LOOK.length - 2 && el > LOOK[i + 1][0]) i++;
  const a = LOOK[i], b = LOOK[i + 1], f = Math.min(1, Math.max(0, (el - a[0]) / (b[0] - a[0]))), v = a.map((x, k) => x + (b[k] - x) * f);
  return { sky: v[1], cloud: [v[2], v[3], v[4]].map(c => c * v[5]), ev: v[6], haze: [v[7], v[8], v[9]], hazeLen: v[10], sunGain: v[11], lamps: v[12], con: v[13], sat: v[14], gain: v[15] };
}
