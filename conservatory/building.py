"""Enid A. Haupt Conservatory (Lord & Burnham, 1899-1902).

Plan: OpenStreetMap footprint, squared up.  Heights: published figures (dome 90 ft,
20-ft arcade; ranges cornice 12 / ridge 26 ft; corner houses 16 / 38 / 46 ft).
Dome tiers were scaled off photographs.  See README for what is measured and what is judged."""
import math, numpy as np
from .geom import Builder, bezier, unit, Z
pi = math.pi
BAY = 8 + 1/3            # rafter spacing, ft
LIGHT = 16/12            # 16-inch glass
PANE_V = 1.7             # visible height of one lapped pane, ft

def V3(p, z): return np.array([p[0], p[1], z], float)

# ---------------------------------------------------------------- roofs
def roof_edge(b, p0, p1, q0, q1, prof, rib_n, bars_per_bay, purlins=(.33,.66), rib=.34, bar=.09, hip=(True,True), seg=14, glass='roof_glass'):
    """One slope of a curvilinear roof. p0->p1 is the eave (counter-clockwise plan), q0->q1 the
    upper edge (may be a point).  prof(t) -> (inward fraction 0..1, z). Bars run square to the
    eave and are cut where they meet the hips or valleys, as real glazing bars are."""
    p0,p1,q0,q1 = (np.asarray(p[:2], float) for p in (p0,p1,q0,q1))
    L = np.linalg.norm(p1-p0); d = (p1-p0)/L; inn = np.array([-d[1], d[0]])
    if np.dot((q0+q1)/2-(p0+p1)/2, inn) < 0: inn = -inn
    D = np.dot(q0-p0, inn); PR = np.array([prof(t) for t in np.linspace(0,1,seg+1)]); f, z = PR[:,0], PR[:,1]
    s0, s1 = f*np.dot(q0-p0,d), L + f*np.dot(q1-p1,d)
    def P(s, k): w = p0 + d*s + inn*D*f[k]; return np.array([w[0], w[1], z[k]])
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(f)*D, np.diff(z)))])
    nr = np.gradient(np.stack([f*D, z], 1), axis=0); nr = unit(np.stack([nr[:,1], -nr[:,0]], 1))
    N = np.stack([-inn[0]*nr[:,0], -inn[1]*nr[:,0], -nr[:,1]], 1); N *= np.sign(N[:, 2:3].sum()) or 1
    nb = max(1, int(rib_n))*bars_per_bay; m = max(2, nb//2)
    S = np.array([[P(s0[k]+(s1[k]-s0[k])*i/m, k) for k in range(seg+1)] for i in range(m+1)])
    uv = np.array([[((s0[k]+(s1[k]-s0[k])*i/m)/L*nb, arc[k]/PANE_V) for k in range(seg+1)] for i in range(m+1)])
    uv += np.array([hash((round(p0[0]),round(p0[1]),round(p1[0]))) % 97, 0])
    b.grid(glass, S, uv)
    for i in range(nb+1):
        s = L*i/nb; ok = np.where((s >= s0-1e-3) & (s <= s1+1e-3))[0]
        if len(ok) < 2: continue
        r = i % bars_per_bay == 0
        if r and i in (0, nb) and hip[0 if i == 0 else 1]: continue
        pts = np.array([P(s,k) for k in ok])
        b.sweep('white', pts, N[ok], rib if r else bar, .42 if r else .16, -.30 if r else -.04)
    # curves of the hips themselves
    for on, sx in ((hip[0], s0), (hip[1], s1)):
        if on: b.sweep('white', np.array([P(sx[k],k) for k in range(seg+1)]), N, .42, .5, -.3)
    for t in purlins:
        k = int(round(t*seg)); b.beam('white', P(s0[k],k), P(s1[k],k), .16, .3, N[k], -.32)

def curve(z0, z1, bulge=(.22,.80), n=2):
    """Convex 'bowed rafter' section between the eave and the top."""
    (a, h) = bulge
    def f(t): return (2*t*(1-t)*a + t*t, z0 + (z1-z0)*(2*t*(1-t)*h + t*t))
    return f

def cornice(b, p0, p1, n, z, steps, mat='white', ext=0.):
    """Stack of projecting mouldings: steps = [(z_lo, z_hi, projection)...]"""
    d = unit(np.asarray(p1)-np.asarray(p0)); a = np.asarray(p0)-d*ext; c = np.asarray(p1)+d*ext
    for lo, hi, o in steps:
        A, B = V3(a, z+(lo+hi)/2), V3(c, z+(lo+hi)/2)
        off = np.array([n[0],n[1],0])*(o/2-.25)
        b.beam(mat, A+off, B+off, o+.5, hi-lo, Z)

class Wall:
    """Local frame on a straight wall: s along, o outward, z up."""
    def __init__(self, p0, p1, centre):
        self.p0, self.p1 = np.asarray(p0,float), np.asarray(p1,float); self.L = np.linalg.norm(self.p1-self.p0)
        self.d = (self.p1-self.p0)/self.L; n = np.array([self.d[1], -self.d[0]])
        self.n = n if np.dot((self.p0+self.p1)/2-np.asarray(centre), n) > 0 else -n
        self.n3 = np.array([*self.n, 0])
    def __call__(self, s, o, z): w = self.p0+self.d*s+self.n*o; return np.array([w[0],w[1],z])
    def vbar(self, b, s, o, z0, z1, w, dep, mat='white'): b.beam(mat, self(s,o,z0), self(s,o,z1), w, dep, self.n3)
    def hbar(self, b, s0, s1, o, z, h, dep, mat='white'): b.beam(mat, self(s0,o,z), self(s1,o,z), dep, h, Z)
    def pane(self, b, s0, s1, z0, z1, o=0., tilt=0., mat='clear_glass'):
        b.quads(mat, [self(s0,o+tilt,z0), self(s1,o+tilt,z0), self(s1,o,z1), self(s0,o,z1)], [(0,1,2,3)])

rng = np.random.default_rng(1902)

def range_wall(b, p0, p1, centre, eave=12., base=4., lights=4, transom=None, door=None):
    w = Wall(p0, p1, centre); n = max(1, round(w.L/BAY)); q = w.L/n
    top = eave-1.15
    for i in range(n):
        s0 = i*q
        if door is not None and i in door:
            w.pane(b, s0+.4, s0+q-.4, .6, top, -.1)
            for s in (.45, q/2-.12, q/2+.12, q-.45): w.vbar(b, s0+s, .05, .2, top, .32, .35)
            for z in (.5, 3.4, 8.4, top-.1): w.hbar(b, s0+.3, s0+q-.3, .05, z, .35, .3)
        else:
            w.hbar(b, s0-.02, s0+q+.02, -.15, base/2, base, 1.3, 'stone')
            w.hbar(b, s0-.02, s0+q+.02, .05, base+.12, .35, 1.9, 'stone_cap')
            zt = transom or top
            tilt = rng.uniform(.9, 1.7) if rng.random() < .45 else 0.
            for k in range(lights):
                a, c = s0+.25+(q-.5)*k/lights, s0+.25+(q-.5)*(k+1)/lights
                w.pane(b, a, c, base+.3, zt, .05, tilt)
                for s in (a+.05, c-.05): b.beam('white', w(s,.05+tilt,base+.3), w(s,.05,zt), .11, .16, w.n3)
            b.beam('white', w(s0+.25,.05+tilt,base+.4), w(s0+q-.25,.05+tilt,base+.4), .18, .2, Z)
            if transom:
                w.hbar(b, s0, s0+q, .1, transom+.2, .5, .5); w.pane(b, s0+.2, s0+q-.2, transom+.4, top, 0.)
                for k in range(1, lights): w.vbar(b, s0+q*k/lights, 0., transom+.4, top, .14, .2)
    for i in range(n+1): w.vbar(b, i*q, .1, .1, eave-.4, .55, .7)
    w.hbar(b, 0, w.L, 0., top+.18, .4, .6)
    cornice(b, p0, p1, w.n, eave, [(-1.0,-.55,.35),(-.55,-.2,.75),(-.2,.12,1.15)], ext=.3)
    return w

def ridge(b, a, c, z):
    """Ridge cap, vent sashes and the maintenance rail that reads as a dark line in photographs."""
    a, c = np.asarray(a,float), np.asarray(c,float); d = unit(c-a); L = np.linalg.norm(c-a); n = np.array([-d[1], d[0]])
    b.beam('white', V3(a,z+.1), V3(c,z+.1), 1.5, .5)
    for sgn in (-1,1):
        o = n*sgn*1.1; b.beam('iron', V3(a+o,z+1.0), V3(c+o,z+1.0), .1, .1)
        for s in np.arange(0, L+.1, BAY): b.beam('iron', V3(a+o+d*s,z-.3), V3(a+o+d*s,z+1.0), .09, .09, d.tolist()+[0])
    b.beam('iron', V3(a,z+.42), V3(c,z+.42), 1.0, .12)

def straight_house(b, a, c, hw, eave=12., rz=26., doors=((),()), end_apse=False, run=(0., 0.)):
    """Barrel range from a to c (plan points on the axis). run = feet the roof carries on past each
    end wall, so that it dies into the curved roof of the neighbouring house."""
    a, c = np.asarray(a,float), np.asarray(c,float); d = unit(c-a); n = np.array([-d[1], d[0]]); L = np.linalg.norm(c-a); mid = (a+c)/2
    ra, rc = a-d*run[0], c+d*run[1]; nb = round((L+sum(run))/BAY)
    for k, sg in enumerate((-1, 1)):
        p0, p1 = a+n*hw*sg, c+n*hw*sg
        range_wall(b, p0, p1, mid, eave, door=doors[k])
        roof_edge(b, ra+n*hw*sg, rc+n*hw*sg, ra, rc, curve(eave, rz), nb, 6, purlins=(.2,.42,.68), hip=(False,False))
    ridge(b, ra, rc, rz)
    if end_apse:
        k = 7; ang = math.atan2(-n[1], -n[0]); A = [c+hw*np.array([math.cos(ang+pi*i/k), math.sin(ang+pi*i/k)]) for i in range(k+1)]
        for i in range(k):
            range_wall(b, A[i], A[i+1], c-d*3, eave)
            roof_edge(b, A[i], A[i+1], c, c, curve(eave, rz), 1, 6, purlins=(.2,.42,.68), hip=(True, i==k-1))
        b.lathe('white', [(0,rz+2.2),(.25,rz+1.6),(.6,rz+1.1),(.3,rz+.7),(1.2,rz+.3),(1.2,rz-.3)], V3(c,0), 10)

# ------------------------------------------------------ corner (cruciform) houses 4 & 8
def cross(c, hw, hl):
    q = [(hw,hl),(-hw,hl),(-hw,hw),(-hl,hw),(-hl,-hw),(-hw,-hw),(-hw,-hl),(hw,-hl),(hw,-hw),(hl,-hw),(hl,hw),(hw,hw)]
    return [np.array(p, float)+np.asarray(c, float) for p in q]

def corner_house(b, c):
    c = np.asarray(c, float); hw, hl = 25., 42.; uw, ul = 11.5, 28.5
    O, I, U = cross(c,hw,hl), cross(c,uw,ul), cross(c,uw+.9,ul+.9)
    for i in range(12):
        p0, p1 = O[i], O[(i+1)%12]; e = unit(p1-p0); out = np.array([e[1], -e[0]])
        inside = (p0+p1)/2 - out*5
        n = round(np.linalg.norm(p1-p0)/BAY)
        range_wall(b, p0, p1, inside, 16., base=2.6, transom=11.3)
        roof_edge(b, p0, p1, I[i], I[(i+1)%12], curve(16.1, 31., (.2,.86)), n, 6, purlins=(.2,.45,.72))
        # clerestory
        w = Wall(I[i], I[(i+1)%12], (I[i]+I[(i+1)%12])/2-out*3); m = max(2, round(w.L/4.2))
        w.hbar(b, 0, w.L, .1, 31.3, .8, .9); w.pane(b, 0, w.L, 31.6, 37., 0., mat='frost_glass')
        for k in range(m+1): w.vbar(b, w.L*k/m, .1, 31.3, 37.2, .3, .35)
        for k in range(m*3): w.vbar(b, w.L*(k+.5)/(m*3), .05, 31.6, 37.0, .1, .15)
        w.hbar(b, 0, w.L, .1, 34.3, .15, .2)
        cornice(b, I[i], I[(i+1)%12], out, 38., [(-1.4,-.8,.4),(-.8,-.25,.9),(-.25,.15,1.5)], ext=.5)
    # upper roof: four hipped arms meeting over the crossing
    r = ul-uw
    for a in range(4):
        R = lambda x, y: c + np.array([(x,y),(-y,x),(-x,-y),(y,-x)][a], float)
        w2, l2 = uw+.9, ul+.9
        kw = dict(purlins=(.4,.75))
        cu = curve(38.2, 46., (.18,.85))
        roof_edge(b, R(w2,w2), R(w2,l2), R(0,0), R(0,r), cu, 2, 6, **kw)
        roof_edge(b, R(w2,l2), R(-w2,l2), R(0,r), R(0,r), cu, 3, 6, **kw)
        roof_edge(b, R(-w2,l2), R(-w2,w2), R(0,r), R(0,0), cu, 2, 6, **kw)
        b.beam('white', V3(R(0,0),46.15), V3(R(0,r),46.15), 1.1, .5)
        finial(b, R(0,r), 46.2, .7)

def finial(b, p, z, s=1.):
    b.lathe('white', [(0,5*s+z),(.12*s,4.2*s+z),(.22*s,3.4*s+z),(.6*s,2.9*s+z),(.6*s,2.5*s+z),(.2*s,2.0*s+z),(.3*s,1.2*s+z),(.8*s,.7*s+z),(1.0*s,.2*s+z),(1.0*s,-.2*s+z)], (p[0],p[1],0), 12)

# ------------------------------------------------------ end pavilions 2 & 10
def end_pavilion(b, c, sy):
    c = np.asarray(c, float); h, ch = 24.6, 7.2
    octo = lambda h, k: [c+np.array(p) for p in ((h,k),(k,h),(-k,h),(-h,k),(-h,-k),(-k,-h),(k,-h),(h,-k))]
    k = h-ch; O = octo(h, k); r = 10.; I = octo(r*math.cos(pi/8), r*math.sin(pi/8)); U = octo((r+1)*math.cos(pi/8), (r+1)*math.sin(pi/8))
    T = octo(.5, .2)
    for i in range(8):
        j = (i+1) % 8; e = unit(O[j]-O[i]); out = np.array([e[1],-e[0]]); out = out if np.dot(O[i]-c,out) > 0 else -out
        L = np.linalg.norm(O[j]-O[i]); n = max(1, round(L/BAY))
        range_wall(b, O[i], O[j], c, 14., base=2.8, transom=10.2)
        roof_edge(b, O[i], O[j], I[i], I[j], curve(14.1, 27., (.16,.72)), n, 6, purlins=(.22,.48,.74))
        w = Wall(I[i], I[j], c); m = 3
        w.hbar(b, 0, w.L, .1, 27.2, .7, .9); w.pane(b, 0, w.L, 27.5, 31.4, 0., mat='frost_glass')
        for q in range(m+1): w.vbar(b, w.L*q/m, .1, 27.2, 31.6, .28, .35)
        cornice(b, I[i], I[j], out, 32.4, [(-1.2,-.7,.4),(-.7,-.2,.9),(-.2,.15,1.5)], ext=.4)
        roof_edge(b, U[i], U[j], T[i], T[j], curve(32.5, 39., (.12,.78)), 1, 5, purlins=(.5,), seg=12)
    finial(b, c, 39.2, 1.0)

def vestibule(b, c, dirn, width, depth, h=11.):
    """Small glazed entrance porch: c = centre of the wall it stands against."""
    c = np.asarray(c,float); d = np.asarray(dirn,float); n = np.array([-d[1],d[0]]); hw = width/2
    A, B, C, D = c-n*hw, c-n*hw+d*depth, c+n*hw+d*depth, c+n*hw; mid = c+d*depth/2
    range_wall(b, A, B, mid, h, base=2.6); range_wall(b, C, D, mid, h, base=2.6)
    w = Wall(B, C, mid); m = 4
    for i in range(m+1): w.vbar(b, w.L*i/m, .1, .1, h-.4, .5, .6)
    w.pane(b, .3, w.L-.3, .5, h-1, 0.)
    for z in (.5, 3.2, 8., h-1): w.hbar(b, 0, w.L, .1, z, .35, .35)
    cornice(b, B, C, w.n, h, [(-1.0,-.5,.4),(-.5,.1,1.)], ext=.4)
    f = c+d*depth
    roof_edge(b, A, B, c, f, curve(h, h+5.), 1, 6, purlins=(.5,), hip=(False,True)); roof_edge(b, C, D, f, c, curve(h, h+5.), 1, 6, purlins=(.5,), hip=(True,False))
    pr = [curve(h, h+5.)(t) for t in np.linspace(0,1,9)]
    S = np.array([[V3(f+n*sg*hw*(1-u), h) if k == 0 else V3(f+n*sg*hw*(1-u), z) for k in (0,1)] for sg in (-1,1) for u, z in (pr if sg < 0 else pr[::-1])])
    b.grid('frost_glass', S)
    finial(b, f, h+5.1, .5)
    b.box('stone_cap', (min(B[0],C[0])-1.5, min(B[1],C[1])-1.5, -.05), (max(B[0],C[0])+1.5, max(B[1],C[1])+1.5, .35))

# ------------------------------------------------------ house 6: the Palm Dome
NB = 20; R = 48.0
Z_SPRING, Z_RING, Z_CLER, Z_UP, Z_CUP = 28., 54., 63.5, 64.4, 76.8
def dome_prof(n=28): return bezier((R+.6, Z_SPRING), (42.6, 45.2), (21.2, Z_RING), n)
def upper_prof(n=16): return bezier((20.8, Z_UP), (19.2, 73.6), (3.6, Z_CUP), n)

def dome_shell(b, prof, nbars, rib_every, rib_w, bar_w, purl, glass='dome_glass', pv=PANE_V):
    P = np.asarray(prof); m = len(P); T = unit(np.gradient(P, axis=0)); N = np.stack([T[:,1], -T[:,0]], 1)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    a = np.linspace(0, 2*pi, nbars+1); S = np.stack([np.cos(a)[:,None]*P[:,0], np.sin(a)[:,None]*P[:,0], np.tile(P[:,1],(nbars+1,1))], -1)
    uv = np.stack(np.broadcast_arrays(np.arange(nbars+1)[:,None], arc[None]/pv), -1).astype(float)
    b.grid(glass, S, uv)
    for i in range(nbars):
        r = i % rib_every == 0; n3 = np.stack([N[:,0]*math.cos(a[i]), N[:,0]*math.sin(a[i]), N[:,1]], 1)
        b.sweep('white', S[i], n3, rib_w if r else bar_w, .5 if r else .15, -.25 if r else -.03)
    for t in purl:
        k = int(round(t*(m-1))); c, h = P[k]; n = N[k]
        b.lathe('white', [(c-n[0]*.05-.12, h-n[1]*.05-.12), (c-.45*n[0]-.1, h-.45*n[1]-.1), (c-.45*n[0]+.1, h-.45*n[1]+.1), (c+.1, h+.0)], (0,0,0), 80)

def palm_dome(b, inn):
    ang = [pi/2 + 2*pi*i/NB for i in range(NB+1)]
    P = [np.array([math.cos(a), math.sin(a)])*R for a in ang]
    wing = {0, NB-1, NB//2-1, NB//2}                       # bays where the long ranges join
    for i in range(NB):
        p0, p1 = P[i], P[i+1]; w = Wall(p0, p1, (0,0)); L = w.L; q = i in wing
        a = ang[i]; cx, cy = p0+unit(p0)*.35
        # engaged column with a composite capital
        b.box('stone', (cx-1.15,cy-1.15,0), (cx+1.15,cy+1.15,3.05))
        b.lathe('white', [(.0,3.0),(.95,3.0),(.95,3.5),(.72,3.7),(.85,4.0),(.6,4.25),(.56,12.),(.5,20.2),(.62,20.35),(.52,20.5)], (cx,cy,0), 16)
        b.lathe('white', [(.5,20.4),(.62,20.9),(.86,21.25),(.72,21.35),(.95,21.9),(1.12,22.2),(.98,22.3),(1.1,22.35),(1.1,22.7),(0,22.7)], (cx,cy,0), 12)
        for k in range(8):                                   # acanthus leaves
            t = 2*pi*k/8; u = np.array([math.cos(t), math.sin(t), 0]); c0 = np.array([cx,cy,0])
            b.sweep('white', [c0+u*.55+Z*20.5, c0+u*.72+Z*21.2, c0+u*1.0+Z*21.6, c0+u*1.12+Z*21.45], u, .32, .07)
        w.vbar(b, 0, -.25, 0, 23, 1.7, .5)
        # entablature: architrave, garlanded frieze, dentils, cornice
        cornice(b, p0, p1, w.n, 0, [(22.7,23.3,.45),(23.3,23.7,.7)], ext=.1)
        w.hbar(b, 0, L, .0, 24.7, 2.1, .8)
        for k in range(18): s = L*(k+.5)/18; b.beam('white', w(s,.55,25.95), w(s,1.05,25.95), .42, .5, Z)
        cornice(b, p0, p1, w.n, 0, [(25.6,26.3,.6),(26.3,26.7,1.4),(26.7,27.3,2.0),(27.3,27.7,2.4)], ext=.3)
        b.quads('white', [w(-.1,2.1,27.7), w(L+.1,2.1,27.7), w(L,-.7,28.2), w(0,-.7,28.2)], [(0,1,2,3)])
        for k in range(3):                                   # swags
            s0, s1 = L*k/3+.35, L*(k+1)/3-.35; t = np.linspace(0,1,13)
            pts = np.array([w(s0+(s1-s0)*u, .52, 25.35-1.0*4*u*(1-u)) for u in t]); b.tube('white', pts, .10+.13*np.sin(pi*t), 6)
            for s in (s0-.05,): b.lathe('white', [(0,25.75),(.28,25.6),(.33,25.35),(.28,25.1),(0,24.95)], tuple(w(s,.45,0)), 8)
        # interior dado line and glazing
        if q: continue
        w.hbar(b, 0, L, -.1, 1.5, 3.0, 1.2, 'stone'); w.hbar(b, 0, L, .1, 3.1, .35, 1.9, 'stone_cap')
        mid = L/2; e = 1.0
        if i not in ENTR:
            for s0, s1 in ((e, mid-.25), (mid+.25, L-e)):
                w.pane(b, s0, s1, 3.3, 12.2, -.1); w.pane(b, s0, s1, 12.6, 14.0, -.1)
                for k in range(1,6): w.vbar(b, s0+(s1-s0)*k/6, 0, 12.6, 14.0, .1, .16)
                for z in (3.5, 12.1): w.hbar(b, s0, s1, 0, z, .35, .35)
                for s in (s0+.12, s1-.12): w.vbar(b, s, 0, 3.3, 12.2, .28, .35)
            w.vbar(b, mid, .1, 3.2, 14.3, .6, .6)
            w.hbar(b, .8, L-.8, .1, 12.4, .4, .5); w.hbar(b, .8, L-.8, .15, 14.35, .65, .65)
        for s in (.95, L-.95): w.vbar(b, s, .05, 3.2, 22.8, .45, .55)
        fanlight(b, w, mid, 14.9, 6.0)
        w.pane(b, .9, L-.9, 14.7, 22.6, -.25)
    # main dome, ring, clerestory, upper dome
    dome_shell(b, dome_prof(), 180, 9, .40, .085, (.0,.14,.28,.42,.56,.70,.85,.97))
    b.lathe('white', [(20.5,53.6),(21.9,53.6),(22.3,54.0),(22.3,54.5),(21.7,54.8),(21.5,55.3),(20.4,55.3)], (0,0,0), 80)
    for i in range(40):
        a0, a1 = 2*pi*i/40, 2*pi*(i+1)/40; w = Wall(np.array([math.cos(a0),math.sin(a0)])*20.9, np.array([math.cos(a1),math.sin(a1)])*20.9, (0,0))
        w.pane(b, 0, w.L, 55.2, 61.4, 0., mat='frost_glass'); w.vbar(b, 0, .15, 55, 61.8, .7 if i%2 == 0 else .3, .6 if i%2 == 0 else .35)
        w.hbar(b, 0, w.L, .1, 58.2, .16, .2); w.hbar(b, 0, w.L, .1, 55.6, .4, .4); w.vbar(b, w.L/2, .05, 55.4, 61.4, .13, .16)
    b.lathe('white', [(20.4,61.2),(21.5,61.2),(21.5,61.8),(22.3,62.2),(22.3,62.6),(23.4,63.0),(23.7,63.5),(23.7,63.8),(20.6,64.6)], (0,0,0), 80)
    for i in range(80): a = 2*pi*i/80; u = np.array([math.cos(a),math.sin(a),0]); b.beam('white', u*21.6+Z*62.35, u*22.9+Z*62.35, .5, .45, Z)
    for i in range(40):                                      # anthemion cresting on the rim
        a = 2*pi*i/40; u = np.array([math.cos(a),math.sin(a),0]); t = np.array([-u[1],u[0],0]); c = u*23.2
        b.sweep('white', [c+Z*63.7, c+Z*64.7], u, .16, .16)
        for sg in (-1,0,1): b.sweep('white', [c+Z*64.3, c+Z*64.9+t*.28*sg, c+Z*(65.6-.25*abs(sg))+t*.42*sg], u, .2, .1)
    dome_shell(b, upper_prof(), 80, 4, .30, .08, (.0,.3,.6,.96))
    # cupola: six-sided lantern with pilasters and arches, little dome, finial
    b.lathe('white', [(3.3,76.4),(4.4,76.4),(4.6,76.8),(4.2,77.3),(3.5,77.4),(3.4,77.9),(0,77.9)], (0,0,0), 24)
    for i in range(6):
        a0 = pi/6+pi/3*i; p = lambda a, r=2.75: np.array([math.cos(a), math.sin(a)])*r
        w = Wall(p(a0), p(a0+pi/3), (0,0)); L = w.L
        w.vbar(b, 0, .0, 77.8, 82.6, .75, .75); w.pane(b, .4, L-.4, 78, 82.3, -.1, mat='frost_glass')
        t = np.linspace(0, pi, 11); r = L/2-.45
        b.sweep('white', [w(L/2-r*math.cos(x), .05, 80.9+r*math.sin(x)) for x in t], w.n3, .25, .35, -.15)
        w.vbar(b, L/2, 0, 78, 82.2, .16, .2); w.hbar(b, .3, L-.3, 0, 80.9, .2, .25); w.hbar(b, 0, L, 0, 78.1, .5, .5)
        cornice(b, w.p0, w.p1, w.n, 83., [(-.8,-.3,.35),(-.3,.1,.8)], ext=.25)
    b.lathe('white', [tuple(x) for x in bezier((3.1,83.1),(3.0,86.0),(.55,86.5),10)]+[(.35,86.9),(.7,87.2),(.7,87.5),(.25,87.8),(.2,88.6),(.38,88.9),(.12,89.3),(0,90.)], (0,0,0), 24)
    entrance(b, 1); entrance(b, -1)
    # interior steelwork: 20 lattice trusses, 2 ft deep, and the compression ring
    D = dome_prof(28); T = unit(np.gradient(D, axis=0)); N = np.stack([T[:,1], -T[:,0]], 1); In = D - N*2.2; Ou = D - N*.35
    for a in ang[:-1]:
        c, s = math.cos(a), math.sin(a); f = lambda Q: np.stack([Q[:,0]*c, Q[:,0]*s, Q[:,1]], 1); n3 = np.stack([N[:,0]*c, N[:,0]*s, N[:,1]],1)
        A, B = f(Ou), f(In); inn.sweep('white', A, n3, .32, .12); inn.sweep('white', B, n3, .32, .12)
        t = np.array([-s, c, 0])
        for k in range(0, 27, 1): inn.beam('white', A[k] if k%2 else B[k], B[k+1] if k%2 else A[k+1], .07, .16, t)
        o, i2 = np.array([c,s,0])*46.6, np.array([c,s,0])*44.6
        for q in (o, i2): inn.beam('white', q, q+Z*28.6, .32, .14, np.array([c,s,0]))
        for k in range(14): z = 28.*k/14; inn.beam('white', (o if k%2 else i2)+Z*z, (i2 if k%2 else o)+Z*(z+2), .07, .16, t)
    inn.lathe('white', [(20.7,53.2),(18.8,53.2),(18.8,53.5),(19.6,53.5),(19.6,55.0),(18.8,55.0),(18.8,55.3),(20.7,55.3)], (0,0,0), 80)
    for i in range(20):
        a = 2*pi*i/20; u = np.array([math.cos(a),math.sin(a),0]); inn.beam('white', u*19.8+Z*55, u*19.8+Z*64.4, .3, .5, u)
    b.lathe('white', [(3.6,76.6),(3.0,76.6),(3.0,76.0),(3.9,76.0)], (0,0,0), 24)

ENTR = {4, 5, 14, 15}     # the pair of bays on the cross axis, west and east

def fanlight(b, w, sc, z0, r, spokes=11):
    """Semicircular transom with radiating muntins and a half-rosette."""
    arc = lambda q, n=20: [w(sc-q*math.cos(t), .0, z0+q*math.sin(t)) for t in np.linspace(0, pi, n+1)]
    b.sweep('white', arc(r+.25, 28), w.n3, .55, .7, -.3); b.sweep('white', arc(r*.93, 28), w.n3, .16, .4, -.2)
    b.sweep('white', arc(r*.30), w.n3, .22, .4, -.2); b.sweep('white', arc(r*.13), w.n3, .5, .45, -.2)
    for k in range(1, spokes+1):
        t = pi*k/(spokes+1); u = lambda q: w(sc-q*math.cos(t), 0, z0+q*math.sin(t)); b.beam('white', u(r*.14), u(r*.95), .13, .22, w.n3)
    for k in range(spokes+1):                               # scalloped heads between the spokes
        t0, t1 = pi*k/(spokes+1), pi*(k+1)/(spokes+1); tt = np.linspace(t0, t1, 7); q = r*(.76+.11*np.sin(np.linspace(0,pi,7)))
        b.sweep('white', [w(sc-a*math.cos(t), 0, z0+a*math.sin(t)) for a, t in zip(q, tt)], w.n3, .11, .2, -.1)
    w.hbar(b, sc-r-.4, sc+r+.4, 0, z0-.05, .4, .6)

def entrance(b, sx):
    """Projecting arched entrance on the cross axis (sx = +1 east lawn, -1 court)."""
    x0, x1 = 45.5, 54.; hw = 11.
    q = lambda x, y: np.array([sx*x, y], float)
    w = Wall(q(x1,-hw), q(x1,hw), (0,0)); L = w.L; c = L/2
    for side in (-1, 1):
        f = Wall(q(x0+1.5, side*hw), q(x1, side*hw), (sx*49, 0))
        f.hbar(b, 0, f.L, -.4, 1.5, 3., .9, 'stone'); f.pane(b, .4, f.L-.6, 3.2, 17.5, -.3)
        f.hbar(b, 0, f.L, -.3, 3.2, .4, .7); f.hbar(b, 0, f.L, -.3, 12.4, .4, .5); f.vbar(b, f.L/2, -.3, 3, 18, .35, .5); f.vbar(b, .3, -.3, 0, 18, .6, .8)
        cornice(b, f.p0, f.p1, f.n, 0, [(17.6,18.4,.4),(18.4,20.2,.25),(20.2,20.8,.9),(20.8,21.5,1.5)])
        s0 = 0 if side < 0 else L
        for s in ((1.0, 4.4) if side < 0 else (L-4.4, L-1.0)):  # coupled columns
            p = w(s, .3, 0); b.box('stone', (p[0]-.95,p[1]-.95,0), (p[0]+.95,p[1]+.95,2.6))
            b.lathe('white', [(0,2.6),(.85,2.6),(.85,3.0),(.62,3.3),(.7,3.55),(.52,3.8),(.45,15.6),(.55,15.75),(.46,15.9),(.6,16.4),(.85,16.9),(.7,17.0),(.95,17.4),(.95,17.7),(0,17.7)], (p[0],p[1],0), 16)
            for g in range(8):                                   # leaves on the porch capitals
                u = np.array([math.cos(pi*g/4), math.sin(pi*g/4), 0]); c0 = np.array([p[0],p[1],0]); b.sweep('white', [c0+u*.48+Z*15.9, c0+u*.64+Z*16.6, c0+u*.9+Z*17.0, c0+u*1.0+Z*16.85], u, .3, .07)
        a, d = (0, c-5.0) if side < 0 else (c+5.0, L)
        w.hbar(b, a, d, -.6, 9., 18., .5)                      # solid pier behind the columns
    r = 5.1
    w.pane(b, c-5.2, c+5.2, .6, 17.4, -.7)
    for s in (c-5.1, c-2.6, c, c+2.6, c+5.1): w.vbar(b, s, -.5, .3, 11.7, .42, .5)
    for z in (.5, 3.6, 8.6, 11.7): w.hbar(b, c-5.2, c+5.2, -.5, z, .42, .45)
    t = np.linspace(0, pi, 25); ar = [w(c-r*math.cos(x), -.35, 12.+r*math.sin(x)) for x in t]; b.sweep('white', ar, w.n3, .6, .9, -.4)
    for k in range(1, 8): x = pi*k/8; b.beam('white', w(c-1.2*math.cos(x),-.5,12.+1.2*math.sin(x)), w(c-r*math.cos(x),-.5,12.+r*math.sin(x)), .13, .25, w.n3)
    b.sweep('white', [w(c-1.3*math.cos(x), -.5, 12.+1.3*math.sin(x)) for x in t], w.n3, .2, .3, -.15)
    for i in range(24):                                      # spandrel infill above the arch
        s0, s1 = c-5.4+10.8*i/24, c-5.4+10.8*(i+1)/24; m = min(abs((s0+s1)/2-c), r); z = 12.+math.sqrt(max(r*r-m*m, 0))
        if z < 17.6: b.quads('white', [w(s0,-.30,z), w(s1,-.30,z), w(s1,-.30,17.7), w(s0,-.30,17.7)], [(0,1,2,3)])
    cornice(b, w.p0, w.p1, w.n, 0, [(17.6,18.4,.9),(18.4,20.2,.7),(20.2,20.8,1.4),(20.8,21.5,2.1)], ext=1.2)
    for k in range(26): s = L*(k+.5)/26; b.beam('white', w(s,.9,20.0), w(s,1.3,20.0), .4, .4, Z)
    # crest: scrolled pediment with a shell
    b.sweep('white', [w(c-7*math.cos(x), .3, 21.4+3.3*math.sin(x)) for x in t], w.n3, .6, .8, -.4)
    for k in range(1, 12): x = pi*k/12; b.beam('white', w(c-1.3*math.cos(x),.25+.012*(k%3),21.5+.9*math.sin(x)), w(c-6.8*math.cos(x),.25+.012*(k%3),21.4+3.1*math.sin(x)), .26, .3, w.n3)
    for k in range(24):                                      # solid tympanum behind the shell, and its boss
        x0, x1 = pi*k/24, pi*(k+1)/24; e = lambda x: w(c-6.9*math.cos(x), .12, 21.35+3.2*math.sin(x)); b.quads('white', [w(c-6.9*math.cos(x0),.12,21.2), w(c-6.9*math.cos(x1),.12,21.2), e(x1), e(x0)], [(0,1,2,3)])
    b.sweep('white', [w(c-1.0*math.cos(x), .55, 21.45+.8*math.sin(x)) for x in t], w.n3, .5, .5, -.25); b.quads('white', [w(c-1.0,.6,21.4), w(c+1.0,.6,21.4), w(c+.7,.6,22.05), w(c-.7,.6,22.05)], [(0,1,2,3)])
    for s in (c, 1., L-1.): finial(b, w(s, .2, 0), 24.4 if s == c else 21.5, .62)
    b.quads('white', [[*q(x0,-hw),21.4],[*q(x1,-hw),21.4],[*q(x1,hw),21.4],[*q(x0,hw),21.4]], [(0,1,2,3)])
    for k in range(3):                                       # steps
        e = 1.3*(3-k); X = sorted((sx*48., sx*(x1+1.2+e))); b.box('stone_cap', (X[0], -9-e, .0), (X[1], 9+e, .45*(k+1)*.75))

# ------------------------------------------------------ the whole range
HOUSES = {}
def build():
    out = []
    def H(n, title): b = Builder(f'House {n:02d} {title}'); out.append(b); return b
    d, inn = H(6, 'Palm Dome'), Builder('House 06 Palm Dome steelwork'); out.append(inn); palm_dome(d, inn)
    for sy, (a, l, c, e, w) in ((1, (5,4,3,2,1)), (-1, (7,8,9,10,11))):
        b = H(a, 'long range'); straight_house(b, (0,sy*45.5), (0,sy*167.5), 14.7, doors=((),()), run=(0, 8))
        b = H(l, 'corner house'); corner_house(b, (0, sy*209.3))
        vestibule(b, (0, sy*(209.3+42)), (0,sy), 16.6, 8.3); vestibule(b, (42, sy*209.3), (1,0), 16.6, 8.3)
        b = H(c, 'link range'); straight_house(b, (-42,sy*208.4), (-118.4,sy*208.4), 13.6, doors=((),(4,)) if sy > 0 else ((4,),()), run=(8, 14))
        b = H(e, 'end pavilion'); end_pavilion(b, (-143, sy*209.), sy)
        vestibule(b, (-143-24.6, sy*209), (-1,0), 8.4, 6.2, 10.); vestibule(b, (-143, sy*(209+24.6)), (0,sy), 8.4, 6.2, 10.)
        b = H(w, 'court range'); straight_house(b, (-143,sy*184.4), (-143,sy*100.4), 18.6, doors=((5,),()) if sy > 0 else ((),(5,)), end_apse=True, run=(14, 0))
    return out
