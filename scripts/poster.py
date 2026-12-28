#!/usr/bin/env python3
"""Grade the nine renders and set the 40 x 30 in poster (PDF with live vector type, plus PNG).
python scripts/poster.py            -> views/*.jpg, poster/nybg_conservatory_poster.pdf / .png"""
import sys, os, json, math; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R)
import numpy as np, cv2, cairocffi as cairo
from conservatory import sun as solar
from conservatory.shots import SHOTS, DOY
W, H, M, GAP = 40., 30., 1.35, .42
PAPER, INK, SOFT, SUN = (.890,.918,.902), (.070,.135,.110), (.290,.375,.340), (.80,.36,.10)
SERIF, SANS = 'Cardo', 'Gillius ADF'

def grade(sh):
    """Gentle print grade in float from the 16-bit render, dithered on the way to 8 bits so skies do not band."""
    f = cv2.imread(f"{R}/renders/{sh['id']:02d}_{sh['key']}.png", cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32)/65535; el, _ = solar.sun(DOY, sh['time'])
    if el < 0:      # twilight: lamp bloom (quarter size), warm lamplight, calmer blue
        q = cv2.resize(f, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(np.clip(q-.45, 0, 1), (0,0), 14*f.shape[1]/1920); f = 1-(1-f)*(1-.42*cv2.resize(g, (f.shape[1], f.shape[0])))
        m = np.clip((f[...,2:3]-f[...,0:1]*.86-.05)/.25, 0, 1); f = f*(1-m*np.array([.26,.07,-.05], np.float32)); gain, con, sat = 1.10, .10, .96
    elif el < 10: gain, con, sat = 1.13, .16, 1.38
    else: gain, con, sat = 1.07, .20, 1.17; f = f*np.array([.985,1.,1.02], np.float32)
    f = np.clip(f*gain, 0, 1); f = f+con*(f-.5)*4*f*(1-f); y = (f@np.array([.114,.587,.299], np.float32))[..., None]; f = np.clip(y+(f-y)*sat, 0, 1)
    u = np.clip(f*255+np.random.default_rng(sh['id']).random(f.shape, np.float32), 0, 255).astype(np.uint8)
    os.makedirs(f'{R}/views', exist_ok=True); p = f"{R}/views/{sh['id']:02d}_{sh['key']}.jpg"; cv2.imwrite(p, u, [cv2.IMWRITE_JPEG_QUALITY, 95]); return p, u

def clock(t): m = round(t*60); h = m//60; return f"{(h-1)%12+1}:{m%60:02d} {'am' if h < 12 else 'pm'}"

def draw(c, imgs):
    c.set_source_rgb(*PAPER); c.paint()
    def text(x, y, s, size, face=SANS, col=INK, bold=False, it=False, align=0., track=0.):
        c.select_font_face(face, cairo.FONT_SLANT_ITALIC if it else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size); c.set_source_rgb(*col)
        w = sum(c.text_extents(ch)[4]+track for ch in s) if track else c.text_extents(s)[4]; x -= w*align
        if track:
            for ch in s: c.move_to(x, y); c.show_text(ch); x += c.text_extents(ch)[4]+track
        else: c.move_to(x, y); c.show_text(s)
        c.new_path(); return w
    cw = (W-2*M-2*GAP)/3; ch = cw*1116/1920; cap = .74; top = H-M-3*(ch+cap)+.28
    # --- the nine views
    for i, sh in enumerate(SHOTS):
        x, y = M+(i%3)*(cw+GAP), top+(i//3)*(ch+cap); s, w, h = imgs[i]
        c.save(); c.rectangle(x, y, cw, ch); c.clip(); c.translate(x, y); c.scale(cw/w, cw/w); c.set_source_surface(s, 0, 0); c.get_source().set_filter(cairo.FILTER_BEST); c.paint(); c.restore()
        el, _ = solar.sun(DOY, sh['time']); b = y+ch+.34
        a = text(x, b, str(sh['id']), .30, SERIF, SUN); a = x+.34; a += text(a, b, sh['title'], .30, SERIF)+.18; text(a, b, sh['where'], .215, SANS, SOFT)
        text(x+cw, b, f"{clock(sh['time'])}   sun {abs(el):.0f}° {'above' if el >= 0 else 'below'}", .215, SANS, SOFT, align=1.)
    # --- title
    text(M-.05, M+.86, 'One Day at the', 1.12, SERIF); text(M-.05, M+2.06, 'Conservatory', 1.42, SERIF)
    text(M, M+2.95, 'Enid A. Haupt Conservatory, The New York Botanical Garden, the Bronx', .262, SANS, INK); text(M, M+3.31, '15 July, from first light to nightfall. Modelled and lit in Blender.', .262, SANS, SOFT)
    # --- the sun's path that day
    x0, x1, yb, k = 14.1, 27.6, M+2.72, 2.28/72; X = lambda t: x0+(t-4.6)/(21.8-4.6)*(x1-x0); Y = lambda e: yb-e*k
    T = np.linspace(4.6, 21.8, 400); E = [solar.sun(DOY, t)[0] for t in T]
    c.set_line_width(.016); c.set_source_rgb(*SOFT); c.move_to(x0, yb); c.line_to(x1, yb); c.stroke()
    for up in (1, 0):
        c.set_line_width(.045 if up else .022); c.set_source_rgb(*(SUN if up else SOFT)); on = False
        for t, e in zip(T, E):
            if (e >= 0) == bool(up): (c.line_to if on else c.move_to)(X(t), Y(e)); on = True
            else: on = False
        c.stroke()
    for h in (9, 12, 15): c.set_source_rgb(*SOFT); c.set_line_width(.016); c.move_to(X(h), yb); c.line_to(X(h), yb+.09); c.stroke(); text(X(h), yb+.36, {9:'9 am',12:'noon',15:'3 pm'}[h], .20, SANS, SOFT, align=.5)
    for sh in SHOTS:
        e, _ = solar.sun(DOY, sh['time']); x, y = X(sh['time']), Y(e); c.set_source_rgb(*(SUN if e >= 0 else INK)); c.arc(x, y, .115, 0, 7); c.fill()
        side = 1 if sh['time'] > 13 else -1; dx, dy = (.0, -.24) if sh['id'] == 5 else ((.30*side, .02) if e > -3 else (0., .40)); text(x+dx, y+dy, str(sh['id']), .27, SERIF, INK, align=.5)
    pk = solar.sun(DOY, 12+58/60)[0]; text((x0+x1)/2, yb-.72, "The sun's height through the day", .235, SANS, INK, align=.5); text((x0+x1)/2, yb-.40, f'{pk:.0f}° at solar noon', .21, SANS, SOFT, align=.5)
    # --- plan with view points, north up the sheet's left
    P = json.load(open(f'{R}/data/osm_footprint.json'))['lonlat']; mx = 111320*math.cos(math.radians(solar.LAT))*1.0009; th = math.radians(solar.AZ_Y)
    F = []
    for lo, la in P: e, n = (lo+73.8819373)*mx/.3048, (la-40.8639345)*111045/.3048; F.append((e*math.cos(th)-n*math.sin(th), e*math.sin(th)+n*math.cos(th)))
    s = .0077; cx, cy = 34.9, M+1.86; U = lambda x, y: (cx-y*s, cy-(x+70)*s)          # turned so the court opens downward
    c.set_source_rgb(*INK)
    for i, p in enumerate(F): (c.move_to if i == 0 else c.line_to)(*U(*p))
    c.close_path(); c.fill(); c.set_source_rgb(.45,.60,.62)
    from conservatory.landscape import POOL
    from conservatory.landscape import NOTCH as n_
    for a, b, d, e in POOL:                                                    # each corner is notched
        for q in ((a+n_,b), (d-n_,b), (d-n_,b+n_), (d,b+n_), (d,e-n_), (d-n_,e-n_), (d-n_,e), (a+n_,e), (a+n_,e-n_), (a,e-n_), (a,b+n_), (a+n_,b+n_)): c.line_to(*U(*q))
        c.close_path(); c.fill()
    for sh in SHOTS:
        a, t = np.array(sh['cam'][:2], float), np.array(sh['tgt'][:2], float)
        if sh['id'] == 5: a = a*.50                                            # aerial: drawn at the edge of the plan
        d = (t-a)/np.hypot(*(t-a)); hf = math.atan(18/sh['lens']); p = U(*a); L = 58 if sh['id'] != 6 else 34
        c.move_to(*p)
        for g in np.linspace(-hf, hf, 9): c.line_to(*U(*(a+L*np.array([d[0]*math.cos(g)-d[1]*math.sin(g), d[0]*math.sin(g)+d[1]*math.cos(g)]))))
        c.close_path(); c.set_source_rgba(*SUN, .55); c.fill(); c.set_source_rgb(*SUN); c.arc(*p, .06, 0, 7); c.fill()
        o = U(*{4: (-90, 180), 6: (64, 0), 7: (-52, -53), 9: (-90, -180)}.get(sh['id'], tuple(a-d*27))); text(o[0], o[1]+.085, str(sh['id']), .25, SERIF, INK, align=.5)
    az = math.radians(-solar.AZ_Y); nx, ny = 31.2, M+3.1; v = U(math.sin(az), math.cos(az)); o = U(0, 0); v = np.array([v[0]-o[0], v[1]-o[1]]); v /= np.hypot(*v)
    c.set_source_rgb(*INK); c.set_line_width(.022); a, b = np.array([nx, ny])-v*.26, np.array([nx, ny])+v*.26; c.move_to(*a); c.line_to(*b); c.stroke(); w = np.array([-v[1], v[0]]); c.move_to(*(b+v*.1)); c.line_to(*(b-v*.08+w*.07)); c.line_to(*(b-v*.08-w*.07)); c.close_path(); c.fill(); n = b+v*.30; text(n[0], n[1]+.08, 'N', .22, SANS, INK, align=.5)
    text(W-M, H-M+.55, 'An independent interpretation from public sources. Footprint © OpenStreetMap contributors.  github.com/metaphorz/nybg', .17, SANS, SOFT, align=1.)

if __name__ == '__main__':
    os.makedirs(f'{R}/poster', exist_ok=True); G = [grade(s) for s in SHOTS]; out = f'{R}/poster/nybg_conservatory_poster'; imgs = []
    for p, u in G:
        h, w = u.shape[:2]; a = np.dstack([u, np.full((h, w), 255, np.uint8)]).copy(); s = cairo.ImageSurface.create_for_data(bytearray(a.tobytes()), cairo.FORMAT_RGB24, w, h); s.set_mime_data('image/jpeg', open(p, 'rb').read()); imgs.append((s, w, h))
    s = cairo.PDFSurface(out+'.pdf', W*72, H*72); c = cairo.Context(s); c.scale(72, 72); draw(c, imgs); s.finish()
    D = 160; s = cairo.ImageSurface(cairo.FORMAT_RGB24, int(W*D), int(H*D)); c = cairo.Context(s); c.scale(D, D); draw(c, imgs); s.write_to_png(out+'.png')
    a = cv2.imread(out+'.png'); cv2.imwrite(out+'_web.jpg', cv2.resize(a, (3200, 2400), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90]); print('poster written')
