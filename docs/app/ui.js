import { sun } from './sun.js';
import { VIEWS } from './views.js';
const $ = s => document.querySelector(s), T0 = 4.6, T1 = 21.8, NS = 'http://www.w3.org/2000/svg', el = (n, a, p) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); p?.append(e); return e; };
const clock = t => { const m = Math.round(t * 60), h = Math.floor(m / 60); return `${(h + 11) % 12 + 1}:${String(m % 60).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`; };
const X = t => 14 + (t - T0) / (T1 - T0) * 572, Y = e => 104 - e * 1.16;
export class UI {
  constructor(api) {
    this.a = api; const { S } = api, s = this.svg = $('#arc'), pts = [[], [], []]; let k = 0;
    for (let t = T0; t <= T1; t += .05) { const e = sun(t).el, seg = e < 0 ? (t < 12 ? 0 : 2) : 1; pts[seg].push(`${X(t).toFixed(1)},${Y(e).toFixed(1)}`); }
    el('line', { x1: 0, x2: 600, y1: 104, y2: 104, class: 'hz' }, s); pts.forEach((p, i) => el('polyline', { points: p.join(' '), class: i === 1 ? 'up' : 'dn' }, s));
    for (const [h, n] of [[9, '9 am'], [12, 'noon'], [15, '3 pm'], [18, '6 pm']]) { el('line', { x1: X(h), x2: X(h), y1: 104, y2: 108, class: 'hz' }, s); el('text', { x: X(h), y: 121, class: 'hr' }, s).textContent = n; }
    this.dots = VIEWS.map(v => { const e = sun(v.time).el, x = X(v.time), y = Y(e), g = el('g', { class: 'dot', role: 'button', tabindex: 0, 'aria-label': `View ${v.id}: ${v.title}, ${clock(v.time)}` }, s); el('circle', { cx: x, cy: y, r: 17, class: 'hit' }, g); el('circle', { cx: x, cy: y, r: 5, class: 'pt' }, g); const low = e < 0; el('text', { x: x + (v.id === 5 || low ? 0 : v.time < 12 ? -13 : 13), y: v.id === 5 ? y - 11 : low ? y + 19 : y - 3, class: 'no' }, g).textContent = v.id; g.addEventListener('click', () => this.pick(v.id)); g.addEventListener('keydown', e => { if (e.key === 'Enter') this.pick(v.id); }); return g; });
    this.sunDot = el('circle', { r: 9, class: 'sun' }, s);
    let drag = false; const at = e => { const r = s.getBoundingClientRect(); return T0 + ((e.clientX - r.left) / r.width * 600 - 14) / 572 * (T1 - T0); };
    s.addEventListener('pointerdown', e => { if (e.target.closest('.dot')) return; drag = true; s.setPointerCapture(e.pointerId); api.setTime(at(e)); S.view = null; S.playing = false; }); s.addEventListener('pointermove', e => drag && api.setTime(at(e))); for (const n of ['pointerup', 'pointercancel']) s.addEventListener(n, () => drag = false);
    $('#detail').addEventListener('input', e => { api.setDetail(e.target.value / 100); this.sync(); });
    const W = $('#wash'), wash = () => { const v = W.value / 100; api.setWash(v); $('#wv').textContent = v > .97 ? 'Summer white' : v < .03 ? 'Washed clear' : Math.round(v * 100) + '%'; }; W.addEventListener('input', wash); wash();
    $('#hold').addEventListener('change', e => { api.setHold(+e.target.value); this.sync(); });
    $('#play').addEventListener('click', () => { S.playing = !S.playing; S.tween = null; S.view = null; }); $('#walk').addEventListener('click', () => { S.view = null; S.tween = null; api.setWalk(!S.walk); });
    const f = $('#go'), stop = () => api.walkPush(0); f.addEventListener('pointerdown', e => { f.setPointerCapture(e.pointerId); api.walkPush(1); }); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) f.addEventListener(n, stop); f.addEventListener('contextmenu', e => e.preventDefault());
    $('#more').addEventListener('click', () => { const o = document.body.classList.toggle('open'); $('#more').setAttribute('aria-expanded', o); }); $('#hide').addEventListener('click', () => { const b = document.body.classList.toggle('bare'); $('#hide').textContent = b ? 'Show controls' : 'Hide'; });
    this.n = 0; this.sync();
  }
  pick(id) { this.a.goto(id); }
  sync() { const { S } = this.a; $('#detail').value = S.maxDetail * 100; $('#hold').value = S.hold; $('#dv').textContent = Math.round(S.maxDetail * 100) + '%'; }
  time(t, e) { const c = this.sunDot; c.setAttribute('cx', X(t)); c.setAttribute('cy', Y(sun(t).el)); c.classList.toggle('night', e < 0); $('#clock').textContent = clock(t); $('#elev').textContent = `sun ${Math.abs(e).toFixed(0)}° ${e < 0 ? 'below' : 'above'} the horizon`; this.svg.setAttribute('aria-label', `Time of day, ${clock(t)}`); }
  walk(on) { document.body.classList.toggle('walking', on); $('#walk').setAttribute('aria-pressed', on); $('#walk').textContent = on ? 'Stop walking' : 'Walk'; }
  stats(S) {
    if (this.n++ % 8) return; const v = S.view && VIEWS[S.view - 1]; if (this.v !== S.view) { this.v = S.view; $('#title').textContent = v ? v.title : 'Enid A. Haupt Conservatory'; $('#where').textContent = v ? v.where : 'New York Botanical Garden'; this.dots.forEach((d, i) => d.classList.toggle('on', i + 1 === S.view)); }
    $('#fps').textContent = S.fps ? Math.round(S.fps) : '–'; const m = S.tris / 1e6; $('#tris').textContent = m < 10 ? m.toFixed(1) : Math.round(m); $('#used').style.width = S.q * 100 + '%'; $('#play').setAttribute('aria-pressed', S.playing); $('#play').textContent = S.playing ? 'Pause' : 'Play the day';
    const T = Math.min(S.hold, S.hz); $('#note').textContent = S.hold > S.hz ? `This display and browser top out at ${S.hz} fps.` : !S.hold ? 'Fixed at the slider setting.' : S.q < S.maxDetail - .02 ? `Using ${Math.round(S.q * 100)}% to hold ${T} fps.` : `Holding ${T} fps or better at full setting.`;
  }
}
