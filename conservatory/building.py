"""Enid A. Haupt Conservatory (Lord & Burnham, 1899-1902).

Plan: OpenStreetMap footprint, squared up.  Heights: published figures for the dome (90 ft) and the
corner-house cornice (16 ft); the rest were measured from a 2023 aerial photograph whose camera was
solved from the footprint (half a foot of error at the known points, a foot or two elsewhere).  See README."""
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
    def hbar(self, b, s0, s1, o, z, h, dep, mat='white'):
        o += .010*math.sin(z*37.7+h*91.3+s0*5.1)+.012            # never quite flush with an upright: shared faces render black
        b.beam(mat, self(s0,o,z), self(s1,o,z), dep, h, Z)
    def pane(self, b, s0, s1, z0, z1, o=0., tilt=0., mat='clear_glass'):
        b.quads(mat, [self(s0,o+tilt,z0), self(s1,o+tilt,z0), self(s1,o,z1), self(s0,o,z1)], [(0,1,2,3)])

rng = np.random.default_rng(1902)

def range_wall(b, p0, p1, centre, eave=10.8, base=4.4, lights=4, transom=8.3, door=None, plinth='limestone'):
    w = Wall(p0, p1, centre); n = max(1, round(w.L/BAY)); q = w.L/n
    top = eave-1.15; dt = min(8.4, top-1.2); D = sorted(door or ()); cuts = [-1, *D, n]
    for u, v in zip(cuts, cuts[1:]):
        if v-u < 2: continue
        s0, s1 = (u+1)*q-.02, v*q+.02; w.hbar(b, s0, s1, -.15, base/2, base, 1.3, plinth); w.hbar(b, s0, s1, .05, base+.12, .35, 1.9, 'white')
    for i in range(n):
        s0 = i*q
        if door is not None and i in door:
            w.pane(b, s0+.4, s0+q-.4, .6, top, -.1)
            for s in (.45, q/2-.12, q/2+.12, q-.45): w.vbar(b, s0+s, .05, .2, top, .32, .35)
            for z in (.5, 3.4, dt, top-.1): w.hbar(b, s0+.3, s0+q-.3, .05, z, .35, .3)
        else:
            zt = transom or top
            tilt = rng.uniform(.9, 1.7) if rng.random() < .45 else 0.
            for k in range(lights):
                a, c = s0+.25+(q-.5)*k/lights, s0+.25+(q-.5)*(k+1)/lights
                w.pane(b, a, c, base+.3, zt, .05, tilt)
                for s in (a+.05, c-.05): b.beam('white', w(s,.05+tilt,base+.3), w(s,.05,zt), .11, .16, w.n3)
            b.beam('white', w(s0+.25,.05+tilt,base+.4), w(s0+q-.25,.05+tilt,base+.4), .18, .2, Z)
            if transom:
                w.hbar(b, s0, s0+q, .1, transom+.2, .5, .5); w.pane(b, s0+.2, s0+q-.2, transom+.4, top, 0.)
                for k in range(1, lights): w.vbar(b, s0+q*k/lights, 0., transom+.4, top, .2, .2)
    for i in range(n+1): w.vbar(b, i*q, .1, .1 if (i in D or i-1 in D) else base+.2, eave-.4, .55, .7)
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

def straight_house(b, a, c, hw, eave=10.8, rz=23.8, doors=((),()), end_apse=False, run=(0., 0.)):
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
    c = np.asarray(c, float); hw, hl = 25., 42.; uw, ul = 8., 24.5
    O, I, U = cross(c,hw,hl), cross(c,uw,ul), cross(c,uw+.9,ul+.9)
    for i in range(12):
        p0, p1 = O[i], O[(i+1)%12]; e = unit(p1-p0); out = np.array([e[1], -e[0]])
        inside = (p0+p1)/2 - out*5
        n = round(np.linalg.norm(p1-p0)/BAY)
        range_wall(b, p0, p1, inside, 16., base=3.7, transom=12.1)
        roof_edge(b, p0, p1, I[i], I[(i+1)%12], curve(16.1, 30.4, (.2,.84)), n, 6, purlins=(.2,.45,.72))
        # clerestory
        w = Wall(I[i], I[(i+1)%12], (I[i]+I[(i+1)%12])/2-out*3); m = max(2, round(w.L/4.2))
        w.hbar(b, 0, w.L, .1, 30.8, .8, .9); w.pane(b, 0, w.L, 31.1, 34.6, 0., mat='frost_glass')
        for k in range(m+1): w.vbar(b, w.L*k/m, .1, 30.8, 34.8, .3, .35)
        for k in range(m*3): w.vbar(b, w.L*(k+.5)/(m*3), .05, 31.1, 34.7, .1, .15)
        w.hbar(b, 0, w.L, .1, 32.9, .15, .2)
        cornice(b, I[i], I[(i+1)%12], out, 35.6, [(-1.4,-.8,.4),(-.8,-.25,.9),(-.25,.15,1.5)], ext=.5)
    # upper roof: four hipped arms meeting over the crossing
    r = ul-uw
    for a in range(4):
        R = lambda x, y: c + np.array([(x,y),(-y,x),(-x,-y),(y,-x)][a], float)
        w2, l2 = uw+.9, ul+.9
        kw = dict(purlins=(.4,.75))
        cu = curve(35.8, 43.8, (.18,.82))
        roof_edge(b, R(w2,w2), R(w2,l2), R(0,0), R(0,r), cu, 2, 6, **kw)
        roof_edge(b, R(w2,l2), R(-w2,l2), R(0,r), R(0,r), cu, 3, 6, **kw)
        roof_edge(b, R(-w2,l2), R(-w2,w2), R(0,r), R(0,0), cu, 2, 6, **kw)
        b.beam('white', V3(R(0,0),43.9), V3(R(0,r),43.9), 1.1, .5)

def finial(b, p, z, s=1.):
    b.lathe('white', [(0,5*s+z),(.12*s,4.2*s+z),(.22*s,3.4*s+z),(.6*s,2.9*s+z),(.6*s,2.5*s+z),(.2*s,2.0*s+z),(.3*s,1.2*s+z),(.8*s,.7*s+z),(1.0*s,.2*s+z),(1.0*s,-.2*s+z)], (p[0],p[1],0), 12)

# ------------------------------------------------------ end pavilions 2 & 10
def end_pavilion(b, c, sy):
    c = np.asarray(c, float); h, ch = 24.6, 7.2
    octo = lambda h, k: [c+np.array(p) for p in ((h,k),(k,h),(-k,h),(-h,k),(-h,-k),(-k,-h),(k,-h),(h,-k))]
    k = h-ch; O = octo(h, k); I = octo(8.6, 6.2); U = octo(9.4, 6.8)
    T = octo(.5, .2)
    for i in range(8):
        j = (i+1) % 8; e = unit(O[j]-O[i]); out = np.array([e[1],-e[0]]); out = out if np.dot(O[i]-c,out) > 0 else -out
        L = np.linalg.norm(O[j]-O[i]); n = max(1, round(L/BAY))
        range_wall(b, O[i], O[j], c, 11., base=3., transom=8.7)
        roof_edge(b, O[i], O[j], I[i], I[j], curve(11.1, 24., (.17,.74)), n, 6, purlins=(.22,.48,.74))
        w = Wall(I[i], I[j], c); m = 3
        w.hbar(b, 0, w.L, .1, 24.2, .7, .9); w.pane(b, 0, w.L, 24.5, 27., 0., mat='frost_glass')
        for q in range(m+1): w.vbar(b, w.L*q/m, .1, 24.2, 27.2, .28, .35)
        cornice(b, I[i], I[j], out, 27.9, [(-1.2,-.7,.4),(-.7,-.2,.9),(-.2,.15,1.5)], ext=.4)
        roof_edge(b, U[i], U[j], T[i], T[j], curve(28., 33.2, (.14,.76)), 1, 5, purlins=(.5,), seg=12)
    finial(b, c, 33.3, .82)

def vestibule(b, c, dirn, width, depth, h=11.):
    """Small glazed entrance porch: c = centre of the wall it stands against."""
    c = np.asarray(c,float); d = np.asarray(dirn,float); n = np.array([-d[1],d[0]]); hw = width/2
    A, B, C, D = c-n*hw, c-n*hw+d*depth, c+n*hw+d*depth, c+n*hw; mid = c+d*depth/2
    range_wall(b, A, B, mid, h, base=2.8, transom=7.4); range_wall(b, C, D, mid, h, base=2.8, transom=7.4)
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
NB = 22; R = 48.0            # 22 bays of 16.4 degrees: columns measured at 25.5, 41.2, 58.7, 75.4 from the court axis
Z_SPRING, Z_RING, Z_CLER, Z_UP, Z_CUP = 23.4, 54., 63.5, 64.4, 76.8
def dome_prof(n=28): return bezier((R+.6, Z_SPRING), (42.6, 45.2), (21.2, Z_RING), n)
def upper_prof(n=16): return bezier((20.8, Z_UP), (19.2, 73.6), (3.6, Z_CUP), n)

def dome_shell(b, prof, nbars, rib_every, rib_w, bar_w, purl, glass='dome_glass', pv=PANE_V):
    P = np.asarray(prof); m = len(P); T = unit(np.gradient(P, axis=0)); N = np.stack([T[:,1], -T[:,0]], 1)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    a = np.linspace(0, 2*pi, nbars+1) + pi/NB; S = np.stack([np.cos(a)[:,None]*P[:,0], np.sin(a)[:,None]*P[:,0], np.tile(P[:,1],(nbars+1,1))], -1)
    uv = np.stack(np.broadcast_arrays(np.arange(nbars+1)[:,None], arc[None]/pv), -1).astype(float)
    b.grid(glass, S, uv)
    for i in range(nbars):
        r = i % rib_every == 0; n3 = np.stack([N[:,0]*math.cos(a[i]), N[:,0]*math.sin(a[i]), N[:,1]], 1)
        b.sweep('white', S[i], n3, rib_w if r else bar_w, .5 if r else .15, -.25 if r else -.03)
    for t in purl:
        k = int(round(t*(m-1))); c, h = P[k]; n = N[k]
        b.lathe('white', [(c-n[0]*.05-.12, h-n[1]*.05-.12), (c-.45*n[0]-.1, h-.45*n[1]-.1), (c-.45*n[0]+.1, h-.45*n[1]+.1), (c+.1, h+.0)], (0,0,0), 80)

def palm_dome(b, inn):
    ang = [pi/2 + 2*pi*i/NB for i in range(NB+1)]    # two bays open to each long range; bays 5 and 16 face the court and the lawn
    P = [np.array([math.cos(a), math.sin(a)])*R for a in ang]
    for i in range(NB):
        p0, p1 = P[i], P[i+1]; w = Wall(p0, p1, (0,0)); L = w.L; cx, cy = p0+unit(p0)*.35
        if i not in (0, 5, 6, 11, 16, 17):                          # engaged column with a composite capital
            b.box('stone', (cx-1.15,cy-1.15,0), (cx+1.15,cy+1.15,3.05))
            b.lathe('white', [(.0,3.0),(.95,3.0),(.95,3.5),(.72,3.7),(.85,4.0),(.6,4.25),(.56,12.),(.5,17.6),(.62,17.75),(.52,17.9)], (cx,cy,0), 16)
            b.lathe('white', [(.5,17.8),(.62,18.3),(.86,18.65),(.72,18.75),(.95,19.25),(1.12,19.55),(.98,19.65),(1.1,19.7),(1.1,20.0),(0,20.0)], (cx,cy,0), 12)
            for k in range(8):                               # acanthus leaves
                t = 2*pi*k/8; u = np.array([math.cos(t), math.sin(t), 0]); c0 = np.array([cx,cy,0])
                b.sweep('white', [c0+u*.55+Z*17.9, c0+u*.72+Z*18.6, c0+u*1.0+Z*19.0, c0+u*1.12+Z*18.85], u, .32, .07)
            w.vbar(b, 0, -.25, 0, 20.2, 1.7, .5)
        if i in ENTR: continue                               # the entrance pavilions replace these bays
        entablature(b, w, 0, L, ext=.1); swags(b, w, 0, L, 3)
        b.quads('white', [w(-.1,1.9,23.0), w(L+.1,1.9,23.0), w(L,-.7,23.5), w(0,-.7,23.5)], [(0,1,2,3)])
        fr = L/2-1.22; fanlight(b, w, L/2, 15.0, fr, sq=.84); arch_wall(b, w, .95, L-.95, L/2, 15.0, fr+.14, .86, 20.1, -.12); w.pane(b, .9, L-.9, 14.9, 19.8, -.25)
        if i in (0, NB-1, NB//2-1, NB//2): continue          # open to the long ranges below the arch
        w.hbar(b, 0, L, -.1, 1.5, 3.0, 1.2, 'stone'); w.hbar(b, 0, L, .1, 3.1, .35, 1.9, 'stone_cap')
        bay_glass(b, w, 1.0, L-1.0)
        for s in (.95, L-.95): w.vbar(b, s, .05, 3.2, 20.1, .45, .55)
    # main dome, ring, clerestory, upper dome
    dome_shell(b, dome_prof(), 8*NB, 8, .40, .085, (.0,.14,.28,.42,.56,.70,.85,.97))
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
    dome_shell(b, upper_prof(), 4*NB, 4, .30, .08, (.0,.3,.6,.96))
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
    # interior steelwork: 22 lattice trusses, 2 ft deep, and the compression ring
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
    for i in range(NB):
        a = pi/2+2*pi*i/NB; u = np.array([math.cos(a),math.sin(a),0]); inn.beam('white', u*19.8+Z*55, u*19.8+Z*64.4, .3, .5, u)
    b.lathe('white', [(3.6,76.6),(3.0,76.6),(3.0,76.0),(3.9,76.0)], (0,0,0), 24)

ENTR = {4, 5, 6, 15, 16, 17}     # three bays each side of the cross axis, west and east

def bay_glass(b, w, a, c, o=0., z0=3.3):
    """Two tall windows with a strip of small panes above, under each fanlight."""
    mid = (a+c)/2
    for s0, s1 in ((a, mid-.25), (mid+.25, c)):
        w.pane(b, s0, s1, z0, 12.2, o-.1); w.pane(b, s0, s1, 12.6, 14.1, o-.1); n = max(3, round((s1-s0)/1.15))
        for k in range(1, n): w.vbar(b, s0+(s1-s0)*k/n, o, 12.6, 14.1, .13, .18)
        for z in (z0+.2, 12.1): w.hbar(b, s0, s1, o, z, .35, .35)
        for s in (s0+.12, s1-.12): w.vbar(b, s, o, z0, 12.2, .28, .35)
    w.vbar(b, mid, o+.1, z0-.1, 14.4, .6, .6); w.hbar(b, a-.2, c+.2, o+.1, 12.4, .4, .5); w.hbar(b, a-.2, c+.2, o+.15, 14.55, .95, .65)

def entablature(b, w, s0, s1, ext=0., o=0., dent=1.7):
    """Architrave, frieze, dentils and cornice, common to the dome and its entrance pavilions (20 to 23 ft)."""
    p0, p1 = (w(s, o, 0)[:2] for s in (s0, s1)); cornice(b, p0, p1, w.n, 0, [(20.0,20.4,.35),(20.4,20.65,.55)], ext=ext)
    w.hbar(b, s0, s1, o, 21.2, 1.3, .8); n = max(2, round((s1-s0)*dent))
    for k in range(n): s = s0+(s1-s0)*(k+.5)/n; b.beam('white', w(s,o+.45,21.95), w(s,o+.85,21.95), .30, .34, Z)
    cornice(b, p0, p1, w.n, 0, [(21.7,22.13,.5),(22.13,22.32,1.05),(22.32,22.75,1.65),(22.75,23.0,2.0)], ext=max(ext,.3))

def swags(b, w, a, c, n, o=0.):
    for k in range(n):
        s0, s1 = a+(c-a)*k/n+.35, a+(c-a)*(k+1)/n-.35; t = np.linspace(0,1,13)
        b.tube('white', np.array([w(s0+(s1-s0)*u, o+.46, 21.55-.62*4*u*(1-u)) for u in t]), .07+.09*np.sin(pi*t), 6)
        b.lathe('white', [(0,21.8),(.18,21.7),(.22,21.52),(.18,21.35),(0,21.22)], tuple(w(s0-.05,o+.45,0)), 8)

def arch_wall(b, w, s0, s1, sc, zs, r, sq, zt, o, n=36):
    """Solid wall over an arch of half-span r and rise r*sq springing at zs."""
    X = np.unique(np.concatenate([np.linspace(s0, s1, 5), sc-r*np.cos(np.linspace(0, pi, n))])); X = X[(X >= s0-1e-6) & (X <= s1+1e-6)]; z = zs+sq*np.sqrt(np.maximum(r*r-(X-sc)**2, 0))
    b.grid('white', np.array([[w(x, o, min(zz, zt)), w(x, o, zt)] for x, zz in zip(X, z)]))

def fanlight(b, w, sc, z0, r, spokes=11, sq=1., o=0.):
    """Semicircular transom with radiating muntins and a half-rosette."""
    arc = lambda q, n=20: [w(sc-q*math.cos(t), o, z0+sq*q*math.sin(t)) for t in np.linspace(0, pi, n+1)]
    b.sweep('white', arc(r+.25, 28), w.n3, .55, .7, -.3); b.sweep('white', arc(r*.93, 28), w.n3, .16, .4, -.2)
    b.sweep('white', arc(r*.30), w.n3, .22, .4, -.2); b.sweep('white', arc(r*.13), w.n3, .5, .45, -.2)
    for k in range(1, spokes+1):
        t = pi*k/(spokes+1); u = lambda q: w(sc-q*math.cos(t), o, z0+sq*q*math.sin(t)); b.beam('white', u(r*.14), u(r*.95), .13, .22, w.n3)
    for k in range(spokes+1):                               # scalloped heads between the spokes
        t0, t1 = pi*k/(spokes+1), pi*(k+1)/(spokes+1); tt = np.linspace(t0, t1, 7); q = r*(.76+.11*np.sin(np.linspace(0,pi,7)))
        b.sweep('white', [w(sc-a*math.cos(t), o, z0+sq*a*math.sin(t)) for a, t in zip(q, tt)], w.n3, .11, .2, -.1)
    w.hbar(b, sc-r-.4, sc+r+.4, o, z0-.05, .4, .6)

def lettering(b, w, text, sc, z, size, o, flip, mat='iron', depth=.05):
    """Roman capitals set in Cardo, centred on sc with the baseline at z."""
    import bpy, os
    c = bpy.data.curves.new('t', 'FONT'); c.body = text; c.size = size; c.extrude = depth; c.align_x = 'CENTER'; c.resolution_u = 3; c.space_character = 1.06
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'fonts', 'Cardo-Bold.ttf')
    if os.path.exists(f): c.font = bpy.data.fonts.load(f, check_existing=True)
    ob = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update(); me = ob.to_mesh(); me.calc_loop_triangles()
    V = np.array([v.co for v in me.vertices]); T = np.array([t.vertices for t in me.loop_triangles]); ob.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(c)
    W = np.array([w(sc+flip*x, o+d, z+y) for x, y, d in V]); A, B, C = (W[T[:, k]] for k in range(3)); G = (A+B+C)/3; ab, bc, ca = (A+B)/2, (B+C)/2, (C+A)/2
    for q in ((A,ab,G,ca), (B,bc,G,ab), (C,ca,G,bc)): b.quads(mat, np.stack(q, 1), np.arange(len(T)*4))

def pilaster(b, w, s, o, wd=2.3):
    """Fluted pilaster on a sandstone plinth, with a composite capital (3 to 20 ft)."""
    w.hbar(b, s-wd/2-.45, s+wd/2+.45, o-.2, 1.5, 3.05, 1.7, 'stone')
    for z, h, e in ((3.35,.6,.32), (3.85,.4,.2), (4.2,.3,.08)): w.hbar(b, s-wd/2-e, s+wd/2+e, o-.25+e/2, z, h, 1.2+e)
    w.vbar(b, s, o-.3, 4.2, 17.2, wd, 1.0); n = 7
    for k in range(n+1): w.vbar(b, s-wd/2+.12+(wd-.24)*k/n, o+.22, 4.9, 16.8, .13, .16)
    for z, h, e in ((17.25,.22,.12), (19.85,.3,.5)): w.hbar(b, s-wd/2-e, s+wd/2+e, o-.2+e/2, z, h, 1.2+e)
    w.hbar(b, s-wd/2, s+wd/2, o-.25, 18.5, 2.5, 1.1)
    for row, z0, m, h in ((0,17.35,4,1.1), (1,18.15,3,1.1)):     # two rows of leaves
        for k in range(m):
            x = s-wd/2+wd*(k+.5)/m; f = lambda d, z: w(x, o+d, z); b.sweep('white', [f(.28,z0), f(.40,z0+h*.55), f(.66,z0+h*.95), f(.80,z0+h*.80)], w.n3, wd/m*.86, .2, -.1)
    for g in (-1, 1):                                        # volutes
        t = np.linspace(0, 1.75*2*pi, 26); q = .52*(1-t/(2.3*2*pi)); b.sweep('white', [w(s+g*(wd/2-.02+.10)-g*0+g*(-a*math.cos(x)), o+.52, 19.28+a*math.sin(x)) for x, a in zip(t, q)], w.n3, .15, .28, -.1)

def pedestal(b, w, s, o, z=23., wd=1.9, k=.74):
    """Parapet pier with its stepped cap and ball."""
    for z0, z1, e in ((0,.35,.2), (.35,2.75,0), (2.75,3.05,.18), (3.05,3.35,.32), (3.35,3.75,-.15), (3.75,4.1,-.45)): w.hbar(b, s-wd/2-e, s+wd/2+e, o, z+k*(z0+z1)/2, k*(z1-z0), wd+2*e)
    c = w(s, o, 0); b.lathe('white', [(.3,z+k*4.1),(.55,z+k*4.25),(.5,z+k*4.55),(.2,z+k*4.75),(.25,z+k*4.95),(0,z+k*5.15)], (c[0],c[1],0), 12)

def balustrade(b, w, s0, s1, o, z=23., n=11):
    w.hbar(b, s0, s1, o, z+.2, .4, 1.0); w.hbar(b, s0, s1, o, z+2.0, .3, 1.05)
    for k in range(n):
        c = w(s0+(s1-s0)*(k+.5)/n, o, 0); b.lathe('white', [(.2,z+.4),(.2,z+.5),(.11,z+.58),(.23,z+.88),(.2,z+1.05),(.09,z+1.5),(.09,z+1.62),(.18,z+1.7),(.18,z+1.86)], (c[0],c[1],0), 8)

def entrance(b, sx):
    """Entrance pavilion on the cross axis (sx = +1 lawn, -1 court), after photographs of 2016 and 2019: three
    bays between fluted pilasters, a deep arched porch in the middle, a balustrade with urns, and the name."""
    hw, X, Xc, cw = 18.3, 48.4, 51.6, 7.25                    # half width; front of the side bays; front of the centre; its half width
    q = lambda x, y: np.array([sx*x, y], float); w = Wall(q(X,-hw), q(X,hw), (0,0)); L = w.L; c = L/2; f = Xc-X
    # the two side bays
    for sg in (-1, 1):
        a, d = sorted((c+sg*7.95, c+sg*15.65)); m = (a+d)/2; e0, e1 = sorted((c+sg*cw, c+sg*hw))
        w.hbar(b, e0, e1, -.35, 1.5, 3.0, 1.0, 'stone'); w.hbar(b, a, d, -.1, 3.1, .3, 1.3)
        bay_glass(b, w, a+.2, d-.2, -.35); fanlight(b, w, m, 15.2, 3.55, 11, 1., -.35); w.pane(b, a, d, 15., 19., -.5)
        arch_wall(b, w, a, d, m, 15.2, 3.75, 1., 20.1, 0.)
        for s0, s1 in ((e0, a), (d, e1)): b.quads('white', [w(s0,0,3.0), w(s1,0,3.0), w(s1,0,20.1), w(s0,0,20.1)], [(0,1,2,3)])
        for s in (a, d): b.quads('white', [w(s,0,3.1), w(s,-.7,3.1), w(s,-.7,15.1), w(s,0,15.1)], [(0,1,2,3)])
        t = np.linspace(0, pi, 33)
        for r, wd, dp in ((3.95,.40,.30), (4.32,.24,.45)): b.sweep('white', [w(m-r*math.cos(x), .0, 15.2+r*math.sin(x)) for x in t], w.n3, wd, dp, -.1)
        for s in (a+.03, d-.03): w.hbar(b, s-.5, s+.5, .1, 14.85, .35, .6)
        pilaster(b, w, c+sg*17.0, .35); entablature(b, w, *((0, c-cw) if sg < 0 else (c+cw, L)), ext=0.); swags(b, w, *sorted((c+sg*(cw+1.4), c+sg*(hw-2.6))), 2)
        balustrade(b, w, *sorted((c+sg*(cw+1.1), c+sg*(hw-2.3))), .9); pedestal(b, w, c+sg*(hw-1.2), .9)
        # the return wall back to the dome, and the sliver of wall between it and the last column
        u = Wall(q(43.4, sg*20.4), q(44.5, sg*(hw-.15)), (0,0)); b.quads('white', [u(0,0,0), u(u.L,0,0), u(u.L,0,21.), u(0,0,21.)], [(0,1,2,3)]); u.hbar(b, 0, u.L, -.1, 1.5, 3.0, .9, 'stone'); entablature(b, u, 0, u.L, ext=.0)
        r = Wall(q(43.2, sg*hw), q(X, sg*hw), (sx*46, 0)); B = r.L
        b.quads('white', [r(0,0,3.0), r(B,0,3.0), r(B,0,20.1), r(0,0,20.1)], [(0,1,2,3)]); r.hbar(b, 0, B+.3, -.35, 1.5, 3.0, 1.0, 'stone')
        entablature(b, r, 0, B, ext=.31); balustrade(b, r, 0, B-1.0, .6, n=3)
    # the centre block and its porch
    zs, ra, back = 14.8, 4.15, f-3.3
    for sg in (-1, 1):
        s0, s1 = sorted((c+sg*ra, c+sg*cw)); b.quads('white', [w(s0,f,3.0), w(s1,f,3.0), w(s1,f,20.1), w(s0,f,20.1)], [(0,1,2,3)])
        b.quads('white', [w(c+sg*cw,0,3.0), w(c+sg*cw,f,3.0), w(c+sg*cw,f,20.1), w(c+sg*cw,0,20.1)], [(0,1,2,3)]); w.hbar(b, s0, s1, f/2-.1, 1.5, 3.0, f+.3, 'stone')
        b.quads('white', [w(c+sg*ra,f,0), w(c+sg*ra,back,0), w(c+sg*ra,back,zs), w(c+sg*ra,f,zs)], [(0,1,2,3)])
        for z0, z1 in ((.6,4.4), (5.0,9.0), (9.6,13.8)):           # sunk panels on the reveals
            for y0, y1, za, zb in ((.5,2.8,z0,z0), (.5,2.8,z1,z1), (.5,.5,z0,z1), (2.8,2.8,z0,z1)): b.beam('white', w(c+sg*ra,back+y0,za), w(c+sg*ra,back+y1,zb), .16, .16, w.d.tolist()+[0])
        w.hbar(b, *sorted((c+sg*(ra-.12), c+sg*(ra+1.0))), f+.05, zs-.1, .5, .55); w.hbar(b, *sorted((c+sg*(ra-.02), c+sg*(ra+.8))), f+.02, 3.3, .5, .4)
        pilaster(b, w, c+sg*5.95, f+.35, 2.2); pedestal(b, w, c+sg*(cw-.85), f+.5); balustrade(b, w, *sorted((c+sg*(cw-.2), c+sg*(cw+1.1))), .9, n=1)
    arch_wall(b, w, c-ra, c+ra, c, zs, ra, 1., 20.1, f)
    t = np.linspace(0, pi, 41); b.grid('white', np.array([[w(c-ra*math.cos(x), y, zs+ra*math.sin(x)) for y in np.linspace(back, f, 4)] for x in t]))
    for k in range(0, 13):                                    # coffers of the soffit
        x = pi*k/12; b.beam('white', w(c-ra*math.cos(x),back+.3,zs+ra*math.sin(x)), w(c-ra*math.cos(x),f-.25,zs+ra*math.sin(x)), .16, .2, [*(w.d*math.cos(x)), -math.sin(x)])
    for y in (.35, 1.65, 2.95): b.sweep('white', [w(c-(ra-.02)*math.cos(x), back+y, zs+(ra-.02)*math.sin(x)) for x in t], w.n3, .2, .16, -.08)
    for r, wd, dp in ((ra+.32,.55,.32), (ra+.75,.26,.5)): b.sweep('white', [w(c-r*math.cos(x), f, zs+r*math.sin(x)) for x in t], w.n3, wd, dp, -.1)
    b.beam('white', w(c,f+.35,zs+ra-.1), w(c,f+.62,20.1), .95, .9, w.n3)             # keystone
    for sg in (-1, 1):                                        # carved spandrels
        for k in range(5): x = .35+.22*k; a0 = w(c+sg*(ra+1.35)*math.cos(x+.12), f+.05, zs+(ra+1.35)*math.sin(x+.12)); b.lathe('white', [(0,.22),(.2,.12),(.26,0),(.2,-.12),(0,-.22)], tuple(a0), 8)
    # doors, transom and fanlight at the back of the porch
    fanlight(b, w, c, zs, ra-.1, 13, 1., back+.15); w.pane(b, c-ra, c+ra, 10.9, zs+ra-.05, back); w.hbar(b, c-ra, c+ra, back+.15, 14.4, .7, .6); w.hbar(b, c-ra, c+ra, back+.2, 10.8, .7, .6)
    for s in (c-ra+.15, c, c+ra-.15): w.vbar(b, s, back+.15, 0, 14.4, .42, .5)
    for k in range(4):
        s0 = c-ra+.35+(k*1.93)+(.0 if k < 2 else .08); s1 = s0+1.86; b.quads('white', [w(s,back+.12,z) for s, z in ((s0,.5),(s1,.5),(s1,4.0),(s0,4.0))], [(0,1,2,3)]); w.pane(b, s0, s1, 4.0, 10.1, back+.1)
        for s in (s0+.17, s1-.17): w.vbar(b, s, back+.2, 0.5, 10.45, .34, .2)
        for z, h in ((.75,.5), (4.0,.4), (10.25,.4)): w.hbar(b, s0, s1, back+.2, z, h, .2)
        w.hbar(b, s0+.4, s1-.4, back+.24, 2.3, 2.1, .12); s = s1-.12 if k % 2 == 0 else s0+.12; w.vbar(b, s, back+.42, 4.4, 5.9, .12, .12, 'iron')
    entablature(b, w, c-cw, c+cw, ext=.0, o=f)
    for sg in (-1, 1): r = Wall(q(X, sg*cw), q(Xc, sg*cw), (sx*46, 0)); entablature(b, r, 1.0, r.L, ext=.0)
    lettering(b, w, 'ENID A. HAUPT CONSERVATORY', c, 20.83, 1.06, f+.43, sx)
    # attic panel and its scrolled crest
    w.hbar(b, c-cw+1.7, c+cw-1.7, f+.4, 23.+1.0, 2.0, .9); w.hbar(b, c-cw+1.7, c+cw-1.7, f+.45, 25.12, .28, 1.3); lettering(b, w, 'MDCCCXCIX', c, 23.72, 1.2, f+.9, sx, 'limestone', .10)
    g = lambda u: 25.25+1.9*(1-abs(u))**1.5+.35*(abs(u) < .22)
    U = np.linspace(-1, 1, 41); b.grid('white', np.array([[w(c+4.0*u, f+.42, 25.2), w(c+4.0*u, f+.42, g(u))] for u in U])); b.grid('white', np.array([[w(c+4.0*u, f-.05, 25.2), w(c+4.0*u, f-.05, g(u))] for u in U]))
    b.sweep('white', [w(c+4.0*u, f+.2, g(u)) for u in U], Z, .75, .16, -.05)
    for sg in (-1, 1):
        for x0, rr in ((3.35,.42), (2.35,.5), (1.35,.62)): t2 = np.linspace(0, 3.4*pi, 24); b.sweep('white', [w(c+sg*(x0-rr*(1-u/(4.2*pi))*math.cos(u)), f+.5, 25.3+rr*.8+rr*(1-u/(4.2*pi))*math.sin(u)) for u in t2], w.n3, .13, .2, -.05)
    for k in range(7): x = pi*(k+.5)/7; b.sweep('white', [w(c, f+.5, 25.9), w(c-.5*math.cos(x), f+.66, 26.2+.65*math.sin(x)), w(c-.85*math.cos(x), f+.56, 26.1+1.6*math.sin(x))], w.n3, .24, .14)
    # flat roof behind the parapet, threshold and paving stone
    b.quads('white', [[*q(43.,-hw),22.9],[*q(X+1.,-hw),22.9],[*q(X+1.,hw),22.9],[*q(43.,hw),22.9]], [(0,1,2,3)]); b.quads('white', [[*q(X,-cw),22.92],[*q(Xc+1.,-cw),22.92],[*q(Xc+1.,cw),22.92],[*q(X,cw),22.92]], [(0,1,2,3)])
    b.quads('white', [[*q(43.,-hw),20.15],[*q(X,-hw),20.15],[*q(X,hw),20.15],[*q(43.,hw),20.15]], [(0,1,2,3)])
    x0, x1 = sorted((sx*47., sx*(Xc+1.2))); b.box('stone_cap', (x0,-ra-.1,-.05), (x1,ra+.1,.42))

def porch_house(b, c, dirn, width=16.6, depth=8.3):
    """Masonry porch of a corner house: corner piers with domed caps, paired windows, a glazed gable roof."""
    c = np.asarray(c,float); d = np.asarray(dirn,float); n = np.array([-d[1],d[0]]); hw = width/2; mid = c+d*depth/2
    A, B, C, D = c-n*hw, c-n*hw+d*depth, c+n*hw+d*depth, c+n*hw
    range_wall(b, A, B, mid, 14., base=3.4, transom=10.6); range_wall(b, C, D, mid, 14., base=3.4, transom=10.6)
    w = Wall(B, C, mid); L = w.L; w.hbar(b, 0, L, -.1, 1.7, 3.4, 1.4, 'limestone')
    for s0, s1 in ((0,2.4), (L/2-.9,L/2+.9), (L-2.4,L)): w.hbar(b, s0, s1, -.1, 7.6, 8.6, .8)
    for s0, s1 in ((2.4,L/2-.9), (L/2+.9,L-2.4)):
        m = (s0+s1)/2; w.pane(b, s0, s1, 3.6, 11.4, -.1)
        for s in (s0+.1, m, s1-.1): w.vbar(b, s, 0, 3.5, 11.6, .35, .4)
        for z in (3.6, 9.4, 11.4): w.hbar(b, s0, s1, 0, z, .35, .4)
    w.hbar(b, 0, L, .05, 12.5, 1.9, .9); cornice(b, B, C, w.n, 14., [(-1.0,-.5,.5),(-.5,-.1,1.0),(-.1,.25,1.5)], ext=.6)
    w.hbar(b, 0, L, -.4, 15.2, 2.0, .8); w.hbar(b, -.1, L+.1, -.4, 16.3, .3, 1.2)
    for s in (.9, L-.9):
        for z0, z1, e in ((14.2,16.8,1.05), (16.8,17.2,1.3)): w.hbar(b, s-e, s+e, -.7, (z0+z1)/2, z1-z0, 2*e)
        p = w(s, -.7, 0); b.lathe('white', [(1.1,17.2),(1.05,17.8),(.75,18.5),(.3,18.95),(.16,19.3),(0,19.4)], (p[0],p[1],0), 16)
    f = c+d*(depth-1.); cu = curve(14.1, 19.6, (.3,.7))
    roof_edge(b, A, A+d*(depth-1.), c, f, cu, 1, 6, purlins=(.5,), hip=(False,True)); roof_edge(b, C-d*1., D, f, c, cu, 1, 6, purlins=(.5,), hip=(True,False)); b.beam('white', V3(c,19.7), V3(f,19.7), .7, .35)
    pr = [cu(t) for t in np.linspace(0,1,9)]; b.grid('frost_glass', np.array([[V3(f+n*sg*hw*(1-u), 14.) if k == 0 else V3(f+n*sg*hw*(1-u), z) for k in (0,1)] for sg in (-1,1) for u, z in (pr if sg < 0 else pr[::-1])]))

# ------------------------------------------------------ the whole range
HOUSES = {}
def build():
    out = []
    def H(n, title): b = Builder(f'House {n:02d} {title}'); out.append(b); return b
    d, inn = H(6, 'Palm Dome'), Builder('House 06 Palm Dome steelwork'); out.append(inn); palm_dome(d, inn)
    for sy, (a, l, c, e, w) in ((1, (5,4,3,2,1)), (-1, (7,8,9,10,11))):
        b = H(a, 'long range'); straight_house(b, (0,sy*45.5), (0,sy*167.5), 14.7, doors=((),()), run=(0, 8))
        b = H(l, 'corner house'); corner_house(b, (0, sy*209.3))
        porch_house(b, (0, sy*(209.3+42)), (0,sy)); porch_house(b, (42, sy*209.3), (1,0))
        b = H(c, 'link range'); straight_house(b, (-42,sy*208.4), (-118.4,sy*208.4), 13.6, 10.6, 21.4, doors=((),(4,)) if sy > 0 else ((4,),()), run=(8, 14))
        b = H(e, 'end pavilion'); end_pavilion(b, (-143, sy*209.), sy)
        vestibule(b, (-143-24.6, sy*209), (-1,0), 8.4, 6.2, 9.2); vestibule(b, (-143, sy*(209+24.6)), (0,sy), 8.4, 6.2, 9.2)
        b = H(w, 'court range'); straight_house(b, (-143,sy*184.4), (-143,sy*100.4), 18.6, 10.8, 23., doors=((5,),()) if sy > 0 else ((),(5,)), end_apse=True, run=(14, 0))
    return out
