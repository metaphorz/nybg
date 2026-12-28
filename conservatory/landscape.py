"""Courtyard pools, paving, lawns, hedges, the tree belt and the planting under glass (plan in feet)."""
import numpy as np, math, bpy
from .geom import Builder, FT
from . import plants as P, building as B
POOL = [(-94., s0, -45.5, s1) for s0, s1 in ((67., 165.), (-165., -67.))]   # outside of the coping; each corner is notched
NOTCH, COPING = 5.5, 1.5
KNOTS = [(-74.2, 16.6), (-74.2, -16.6), (-131.6, 15.6), (-131.6, -15.6)]       # clipped parterres of the forecourt
HEDGE = (-143., -58., 31.5, 52.5)                                              # twin hedge walls: x0, x1, |y0|, |y1|
FENCE = -148.

class Scatter:
    def __init__(s, coll, mats): s.c, s.m, s.lib = coll, mats, {}; s.r = np.random.default_rng(7)
    def mesh(s, name, gen, mats): s.lib[name] = gen.write(name, [s.m[k] for k in mats])
    def put(s, name, x, y, z=0., rot=None, scale=1., sx=None, tilt=0.):
        o = bpy.data.objects.new(name, s.lib[name]); o.location = (x*FT, y*FT, z*FT); o.rotation_euler = (tilt, 0, s.r.uniform(0, 6.283) if rot is None else rot)
        o.scale = (scale if sx is None else sx, scale, scale); s.c.objects.link(o); return o

def ground_z(x, y): return -6.0*np.clip((x-96)/10., 0, 1)

def terrain(b):
    xs = np.unique(np.concatenate([np.linspace(-3000,-260,14), np.linspace(-240,96,29), np.linspace(96,108,7), np.linspace(120,360,16), np.linspace(420,3000,12)])); ys = np.unique(np.concatenate([np.linspace(-3000,-320,14), np.linspace(-300,300,41), np.linspace(320,3000,14)]))
    X, Y = np.meshgrid(xs, ys, indexing='ij'); d = np.hypot(X, Y); Zz = ground_z(X, Y) - .12 + 4*np.sin(X/210+1)*np.sin(Y/170)*np.clip((d-480)/500, 0, 1)
    b.grid('lawn', np.stack([X, Y, Zz], -1))

def ribbon(b, mat, pts, wd, z):
    """Path of constant width along a plan polyline."""
    P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.stack([-T[:,1], T[:,0]], 1)*wd/2; o = np.full((len(P),1), z)
    b.grid(mat, np.stack([np.hstack([P+n, o]), np.hstack([P-n, o])], 1))

def spline(P, n=12):
    P = np.asarray(P, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]
    return np.vstack([.5*(2*Q[i]+(Q[i+1]-Q[i-1])*t+(2*Q[i-1]-5*Q[i]+4*Q[i+1]-Q[i+2])*t**2+(3*Q[i]-Q[i-1]-3*Q[i+1]+Q[i+2])*t**3) for i in range(1, len(P))]+[P[-1:]])

def pool(b, r, ring):
    """Rectangular basin with a notch at every corner, as measured from the air."""
    x0, y0, x1, y1 = r; k, c = NOTCH, COPING; lo, hi = -.5, 1.15
    B = lambda a, d: b.box('granite', (a[0],a[1],lo), (d[0],d[1],hi))
    for yy, sg in ((y0,1), (y1,-1)):
        ya, yb = sorted((yy, yy+sg*c)); B((x0+k,ya), (x1-k,yb)); na, nb = sorted((yy+sg*c, yy+sg*(k+c)))
        ka, kb = sorted((yy+sg*k, yy+sg*(k+c)))
        B((x0+k,na), (x0+k+c,nb)); B((x1-k-c,na), (x1-k,nb)); B((x0,ka), (x0+k,kb)); B((x1-k,ka), (x1,kb))
    B((x0,y0+k+c), (x0+c,y1-k-c)); B((x1-c,y0+k+c), (x1,y1-k-c)); z = .72; e = .9
    for a in ((x0+e,y0+k+e,x1-e,y1-k-e), (x0+k+e,y0+e,x1-k-e,y0+k+e), (x0+k+e,y1-k-e,x1-k-e,y1-e)): b.quads('water', [(a[0],a[1],z),(a[2],a[1],z),(a[2],a[3],z),(a[0],a[3],z)], [(0,1,2,3)])
    if ring: t = np.linspace(0, 2*math.pi, 73); b.tube('iron', np.stack([ring[0]+ring[2]*np.cos(t), ring[1]+ring[2]*np.sin(t), np.full(73, .80)], 1), .14, 8)

def lamp_post(b, x, y, h=10.5):
    b.lathe('iron', [(0,0),(.62,0),(.62,.5),(.42,.8),(.42,1.7),(.26,2.0),(.17,2.4),(.14,h-1.9),(.24,h-1.75),(.14,h-1.6),(.42,h-1.35),(.42,h-1.25)], (x,y,0), 10)
    b.lathe('frost_glass', [(.36,h-1.25),(.56,h-.55),(.40,h-.05)], (x,y,0), 10); b.lathe('iron', [(.60,h-.08),(.45,h+.12),(.16,h+.42),(.08,h+.7),(0,h+.8)], (x,y,0), 10)

LAMPS = [(-88,16.8), (-88,-16.8), (-117,16.2), (-117,-16.2), (-170.6,25.), (-170.6,-25.)]

def bench(b, x, y, a):
    c, s = math.cos(a), math.sin(a); f = lambda u, v, z: (x+c*u-s*v, y+s*u+c*v, z); up = (-s, c, 0)
    for v, z in ((-.62,1.45), (-.25,1.42), (.12,1.42), (.49,1.45)): b.beam('iron', f(-3,v,z), f(3,v,z), .30, .10)
    for z in (1.95, 2.35, 2.75): b.beam('iron', f(-3,.72+.12*(z-1.9),z), f(3,.72+.12*(z-1.9),z), .10, .28)
    for u in (-2.8, 0, 2.8):
        for v in (-.6, .6): b.beam('iron', f(u,v,0), f(u,v,1.4), .16, .16, up)
        b.beam('iron', f(u,.62,1.4), f(u,.85,3.0), .16, .16, up)

def service(b):
    """The flat-roofed service block behind the north link range."""
    x0, y0, x1, y1, h = -113., 226., -50., 278., 11.5; b.box('limestone', (x0,y0,-.5), (x1,y1,h))
    for lo, hi in (((x0-.3,y0-.3),(x1+.3,y0+.9)), ((x0-.3,y1-.9),(x1+.3,y1+.3)), ((x0-.3,y0+.9),(x0+.9,y1-.9)), ((x1-.9,y0+.9),(x1+.3,y1-.9))): b.box('limestone', (*lo,h-.4), (*hi,h+.7))
    b.lathe('iron', [(1.7,h),(1.7,h+.5),(1.15,h+.7),(1.15,h+15.),(1.3,h+15.),(1.3,h+15.6),(1.0,h+15.6)], (-84,266,0), 18)
    b.box('white', (-98,240.5,h), (-66,247.5,h+1.0))                         # long rooflight
    for sg, y in ((-1,240.8), (1,247.2)): b.quads('frost_glass', [(-97.6,y,h+1.0),(-66.4,y,h+1.0),(-66.4,244,h+3.0),(-97.6,244,h+3.0)], [(0,1,2,3)])
    for k in range(9): x = -97.6+31.2*k/8; [b.beam('white', (x,y,h+1.05), (x,244,h+3.08), .18, .16) for y in (240.8, 247.2)]
    for x, y, u, v, z in ((-102,232,7,4,3.4), (-91,232.5,9,2.4,2.2), (-78,232,7,4.4,3.6), (-62,254,4,4,2.6), (-100,262,3,3,1.8)): b.box('granite', (x-u/2,y-v/2,h), (x+u/2,y+v/2,h+z))
    for x in (-104,-90,-72,-58): b.box('iron', (x-1.6,y1-.1,4.5), (x+1.6,y1+.12,8.4))
    for y in (236,262): b.box('iron', (x0-.12,y-1.7,0), (x0+.1,y+1.7,7.4))
    b.box('paving', (-126,226,-.5), (-113,290,.0)); b.box('paving', (-113,278,-.5), (-46,290,.0))

def hard(b):
    b.box('paving', (FENCE,-195,-.5), (-14,195,.0))                          # the court
    for s in (-1, 1):
        S2 = lambda y0, y1: sorted((s*y0, s*y1))
        lo, hi = S2(48, 167); b.box('gravel', (-30,lo,-.4), (-15,hi,.05)); b.box('granite', (-30.5,lo,-.4), (-30,hi,.08))      # pale strip along the long range
        lo, hi = S2(56, 82.5); b.box('lawn', (FENCE,lo,-.4), (-111.8,hi,.10)); lo, hi = S2(82.5, 111); b.box('lawn', (-126,lo,-.4), (-111.8,hi,.10)); lo, hi = S2(111.6, 183); b.box('gravel', (-126,lo,-.4), (-111.8,hi,.05))
        x0, x1, y0, y1 = HEDGE; lo, hi = S2(y0-.6, y1+.6); b.box('soil', (x0-.6,lo,-.4), (x1+.6,hi,.08))
        lo, hi = S2(52, 166); b.box('soil', (15.6,lo,-.3), (22,hi,.25))
        pts = spline([(-162.5,0), (-162.5,s*30), (-163,s*58), (-170,s*82), (-190,s*101), (-224,s*112), (-262,s*118)]); ribbon(b, 'paving', pts, 9.5, .02)
    b.box('paving', (-262,-8.5,-.5), (FENCE,8.5,.015)); b.lathe('paving', [(0,.01),(34,.01)], (-290,0,.0), 60)
    b.box('paving', (44,-10,-.5), (98,10,.02)); b.box('paving', (50,-31,-.5), (76,31,.012)); b.box('paving', (76,-250,-.5), (86,250,.015))          # east front and terrace walk
    for k in range(10): b.box('granite', (97+k*1.15,-9,-6.3), (98.15+k*1.15,9,-.6*k))   # steps to the lower lawn
    for s in (-1,1): b.box('granite', (96.5,s*10-1,-6.4), (109.5,s*10+1,.9))
    for r, ring in zip(POOL, (None, (-71.,-88.,13.5))): pool(b, r, ring)
    for r0, r1 in ((8.2,9.0), (4.6,5.2), (1.4,2.0)): b.lathe('limestone', [(r0,.016),(r1,.016)], (-102,0,0), 60)      # paved medallion
    for k in range(8): a = math.pi*k/4; u = np.array([math.cos(a), math.sin(a), 0]); b.beam('limestone', np.array([-102,0,.0])+u*2, np.array([-102,0,.0])+u*8.2, .5, .032)
    for x, y in KNOTS+[(64,20.), (64,-20.)]: b.box('soil', (x-8.7,y-9.,-.3), (x+8.7,y+9.,.10))
    for x, y in LAMPS: lamp_post(b, x, y)
    for x, s in ((-80,1), (-104,1), (-124,1), (-80,-1), (-104,-1), (-124,-1)): bench(b, x, s*29.4, 0 if s > 0 else math.pi)
    for s in (-1, 1):                                                        # iron fence with a gate on the axis
        lo, hi = sorted((s*7.5, s*81))
        for z in (.7, 6.6, 7.4): b.beam('iron', (FENCE,lo,z), (FENCE,hi,z), .16, .12)
        for y in np.arange(lo, hi+.01, 73.5/9): b.box('iron', (FENCE-.18,y-.18,-.2), (FENCE+.18,y+.18,8.3)); b.lathe('iron', [(.0,8.3),(.26,8.45),(.26,8.6),(0,8.85)], (FENCE,y,0), 8)
        for y in np.arange(lo+.5, hi, .5): b.beam('iron', (FENCE,y,.2), (FENCE,y,7.9), .075, .075, (1,0,0))
    b.lathe('soil', [(48.8,.3),(53.5,.3),(53.5,-.2)], (0,0,0), 14, .47, 1.14); b.lathe('soil', [(48.8,.3),(53.5,.3),(53.5,-.2)], (0,0,0), 14, -1.14, -.47)
    service(b)
    # floors under glass
    b.lathe('floor', [(0,.1),(48,.1)], (0,0,0), 60)
    for s in (-1,1):
        for (x0,y0,x1,y1) in ((-14.5,46,14.5,168),(-42,195,42,223),(-25,168,25,251),(-119,195,-42,222),(-167,185,-119,233),(-161,82,-125,185)):
            lo, hi = sorted((s*y0, s*y1)); b.box('floor', (x0,lo,-.4), (x1,hi,.08))
        for x in (-1, 1):                                                 # raised beds along the glass, as in the real ranges
            lo, hi = sorted((s*50, s*166)); xs = sorted((x*7.2, x*13.2)); b.box('stone', (xs[0],lo,0), (xs[1],hi,2.5)); b.box('soil', (xs[0]+.3,lo+.3,2.4), (xs[1]-.3,hi-.3,2.7))
            lo, hi = sorted((s*96, s*184)); xs = sorted((-143+x*10.8, -143+x*17.)); b.box('stone', (xs[0],lo,0), (xs[1],hi,2.5)); b.box('soil', (xs[0]+.3,lo+.3,2.4), (xs[1]-.3,hi-.3,2.7))
            ys = sorted((s*(208.4+x*6.6), s*(208.4+x*12.2))); b.box('stone', (-118,ys[0],0), (-43,ys[1],2.5)); b.box('soil', (-117.7,ys[0]+.3,2.4), (-43.3,ys[1]-.3,2.7))
    # palm house beds: a ring and four quadrants round a small pool
    b.lathe('granite', [(7.6,.1),(7.6,1.5),(9.,1.5),(9.,.1)], (0,0,0), 40); b.lathe('water', [(0,1.1),(7.6,1.1)], (0,0,0), 40)
    for q in range(4):
        a0, a1 = math.pi/2*q+.22, math.pi/2*(q+1)-.22
        b.lathe('soil', [(15,.9),(43.,.9)], (0,0,0), 14, a0, a1); b.lathe('granite', [(14.2,.1),(14.2,1.2),(15.2,1.2),(15.2,.1)], (0,0,0), 14, a0, a1)

def pot(b, x, y, s=1.): b.lathe('terracotta', [(0,.02),(.72*s,.02),(1.08*s,1.55*s),(1.22*s,1.55*s),(1.22*s,1.85*s),(1.05*s,1.85*s),(1.0*s,1.7*s),(0,1.7*s)], (x,y,0), 18)

def build(coll, mats):
    b = Builder('Garden'); terrain(b); hard(b); S = Scatter(coll, mats); r = S.r; L = S.mesh
    for i in range(3): L(f'tree{i}', P.broadleaf(10+i, 15+2.5*i, 6+.8*i), ['leaf' if i else 'leaf2','bark'])
    for i in range(3): L(f'conifer{i}', P.conifer(20+i, 17+3*i, 3.9+.4*i), ['needle','bark'])
    for i in range(2): L(f'weeping{i}', P.weeping(30+i), ['leaf2','bark'])
    for i in range(2): L(f'bush{i}', P.shrub(40+i, 1.7, 1.25, 5200, .13), ['leaf2','bark'])
    L('globe', P.shrub(45, 1.9, 1.35, 9000, .15), ['reed','bark']); L('box', P.shrub(46, 1.1, .85, 5200, .05), ['hedge','bark'])
    L('potpurple', P.shrub(47, .95, .75, 1500, .15), ['purple','bark']); L('potgold', P.shrub(48, .9, .6, 1500, .11, .28), ['leaf2','bark','petal_yellow']); L('potred', P.shrub(49, .95, .6, 1500, .11, .28), ['leaf2','bark','petal_red']); L('potpink', P.shrub(50, .95, .65, 1500, .11, .3), ['leaf2','bark','petal_pink']); L('potagave', P.grass_clump(51, .75, .22, 60, .055), ['agave'])
    L('hedge', P.hedge(52), ['hedge']); L('reed', P.grass_clump(53, 1.55, .75, 560, .018), ['reed']); L('reedtall', P.grass_clump(54, 2.2, .45, 420, .016), ['reed'])
    for i in range(3): L(f'lily{i}', P.lilies(60+i, 1.5+.2*i, 44, 3+i), ['pad','bark','petal_white' if i else 'petal_pink','stamen'])
    for i in range(2): L(f'lilyvic{i}', P.platters(64+i, 2.5, 6+i), ['pad','reed','petal_white' if i else 'petal_pink','stamen'])
    L('hedgewall', P.hedge_block(56, 85/6*.3048+.05, 9.4*.3048, 11.*.3048), ['hedge']); L('hedgegap', P.hedge_block(57, 85/6*.3048+.05, 2.6*.3048, 8.6*.3048, 300), ['hedge'])
    L('hedgeside', P.hedge_block(58, 4.4*.3048, 1.05*.3048, 1.6*.3048, 3400, .40), ['hedge']); L('hedgeknot', P.hedge_block(59, 4.4*.3048, .72*.3048, 1.15*.3048, 3800, .38), ['hedge'])
    L('potcone', P.cone(60), ['needle','bark']); L('bushbig', P.shrub(61, 4.6, 3.3, 15000, .16), ['leaf2','bark'])
    for i in range(3): L(f'lotus{i}', P.lotus(70+i), ['lotus','reed','petal_pink' if i != 1 else 'petal_white','stamen'])
    for i in range(3): L(f'palm{i}', P.palm(80+i, [11.2,8.2,5.4][i], [3.8,3.4,3.][i], 24), ['tropic','bark'])
    L('fanpalm', P.fanpalm(84, 6.), ['tropic','bark']); L('fanlow', P.fanpalm(85, 2.2, 22, 1.4), ['tropic','bark']); L('banana', P.banana(86), ['tropic','reed']); L('fern', P.treefern(87), ['tropic','bark']); L('under', P.shrub(88, 1.6, 1.1, 900, .30), ['tropic','bark']); L('cycad', P.palm(89, .5, 1.7, 26, .2), ['tropic','bark'])
    for i in range(2): L(f'turf{i}', P.turf(90+i), ['turf'])
    put = S.put
    # --- pools: more open water than planting
    for k, (x0,y0,x1,y1) in enumerate(POOL):
        g = np.random.default_rng(100+k); m = 1 if k == 0 else -1; near, far = (y0, y1) if k == 0 else (y1, y0); taken = []
        def spot(r, X=(x0+6,x1-6), Y=(y0+9,y1-9)):
            for _ in range(300):
                x, y = g.uniform(*X), g.uniform(*Y)
                if all(math.hypot(x-a, y-b) > r+q for a, b, q in taken): taken.append((x, y, r)); return x, y
            return None
        def at(name, x, y, z=.72, scale=1., r=5.): taken.append((x, y, r)); put(name, x, y, z, scale=scale)
        if k == 0:                                                         # hardy pool: lotus at the edges
            for x, y, n, c in ((x0+7,far-m*13,1,1.),(x0+17,far-m*7,0,1.05),(x1-7,near+m*15,2,1.),(x0+8,near+m*42,1,.95),(x1-7,far-m*30,0,1.),(x0+14,near+m*9,2,.9)): at(f'lotus{n}', x, y, scale=c)
            for x, y in ((x1-8,far-m*13),(x0+7,near+m*22)): at('globe', x, y, .8, .7, 4)
            for x, y in ((x1-16,far-m*7),(x0+6,near+m*62)): at('reed', x, y, .6, .95, 3)
            for i in range(2): q = spot(8); put(f'lilyvic{i}', *q, .74, scale=.8)
            for _ in range(15):
                q = spot(4.6); q and put(f'lily{g.integers(3)}', *q, .74, scale=g.uniform(.55,.85))
        else:                                                              # tropical pool: Victoria platters in the warm ring
            at('lilyvic0', -71, -88, .74, 1.0, 9); at('lilyvic1', -62, -109, .74, 1.0, 8.5); at('lilyvic0', -58, -131, .74, .95, 8.5); at('lilyvic1', -77, -121, .74, .85, 8)
            for x, y, n in ((x0+7,far-m*32,2),(x1-8,far-m*10,1),(x0+8,near+m*40,0)): at(f'lotus{n}', x, y, scale=.95)
            for x, y in ((x0+7,far-m*46),(x1-7,near+m*34)): at('reed', x, y, .6, .9, 3)
            for _ in range(13):
                q = spot(4.6); q and put(f'lily{g.integers(3)}', *q, .74, scale=g.uniform(.55,.85))
    # --- forecourt: twin hedge walls, knot parterres, clipped cones
    x0, x1, y0, y1 = HEDGE
    for s in (-1, 1):
        for i in range(6):
            x = x0+(x1-x0)*(i+.5)/6
            for y in (y0+4.7, y1-4.7): put('hedgewall', x, s*y, 0, rot=math.pi*g.integers(2))
            put('hedgegap', x, s*(y0+y1)/2, 0, rot=0)
        for x, y in ((-54.5,12.6), (-44.5,37.), (-29.5,47.5), (-64,180.5), (-98,180.5)): pot(b, x, s*y, 1.35); put('potcone', x, s*y, 2.35, scale=1.12)
        put('bushbig', -34.5, s*161, 0.)
    for x, y in KNOTS+[(64,20.), (64,-20.)]:
        w, h = 7.9, 8.2
        for sg in (-1, 1):
            for u in (-1.5, -.5, .5, 1.5): put('hedgeside', x+u*w/2, y+sg*h, .05, rot=0, sx=w/2/4.4+.03); put('hedgeside', x+sg*w, y+u*h/2, .05, rot=math.pi/2, sx=h/2/4.4+.03)
        d = [(w-.3,0), (0,h-.3), (-w+.3,0), (0,-h+.3)]; e = [(w*.44,h*.44), (-w*.44,h*.44), (-w*.44,-h*.44), (w*.44,-h*.44)]
        for Q, n in ((d, 3),):
            for (ax,ay), (bx,by) in zip(Q, Q[1:]+Q[:1]):
                q = math.hypot(bx-ax, by-ay); a = math.atan2(by-ay, bx-ax)
                for i in range(n): t = (i+.5)/n; put('hedgeknot', x+ax+(bx-ax)*t, y+ay+(by-ay)*t, .05, rot=a, sx=q/n/4.4+.03)
        for a in (0, math.pi/2): put('hedgeknot', x, y, .05, rot=a, sx=.85)
    # --- pots along the ranges
    kinds = ['potpurple','potgold','potred','potagave','potpink']; g = np.random.default_rng(5)
    for s in (-1,1):
        spots = [(-18.5, s*y, 1.05) for y in range(53, 156, 6)] + [(-121.5, s*y, 1.) for y in range(98, 184, 9)] + [(x, s*191, 1.) for x in range(-110, -48, 8)] + [(92, s*12.5, 1.5), (55, s*8.4, 1.3)]
        for x, y, c in spots: pot(b, x, y, c); put(kinds[g.integers(5)], x, y, 1.55*c, scale=.85*c)
        for y in range(54, 166, 5): put(['bush0','bush1','potpink','potgold'][g.integers(4)], 18.8, s*y, .1, scale=g.uniform(.6,.95))
        for a in np.linspace(.50, 1.11, 9): put(['bush1','potpink','box','potgold'][g.integers(4)], 51.3*math.cos(a), s*51.3*math.sin(a), .2, scale=g.uniform(.6,.85))
    # --- hedge along the terrace edge, weeping trees, specimen trees
    for s in (-1,1):
        for y in np.arange(17, 258, 9.6): put('hedge', 97.5, s*y, -.2, rot=math.pi/2)
        for x, y, c in ((74,72,1.0),(80,112,1.12),(68,-84,1.),(82,-122,1.1)): 
            if s > 0: put(f'weeping{int(c*100)%2}', x, y, -.1, scale=c)
        if s > 0: put('conifer1', 66, 262, -.1, scale=.8)
        for x, y, c in (((-62,302,.75),(-84,306,.9),(-108,303,.8),(-134,296,.9),(-205,250,1.)) if s > 0 else ((-78,-266,.8),(-98,-280,.9),(-205,-250,1.))): put(f'conifer{abs(x)%3}', x, y, -.1, scale=c)
        for y in np.arange(150, 250, 14): put('bush1', -176, s*y+g.uniform(-3,3), -.1, scale=1.2)
    from .shots import SHOTS
    n = 0; pts = []; cams = [(np.array(q['cam'][:2]), np.array(q['tgt'][:2])) for q in SHOTS if q['id'] not in (5, 6)]
    def blocks(x, y):                                                     # keep the sight lines open
        for c, t in cams:
            v = np.array([x, y])-c; L = np.hypot(*v); d = t-c; D = np.hypot(*d)
            if L < 34 or (L < D+40 and v@d/(L*D+1e-6) > .72): return True
        return False
    while n < 900:
        a, q = g.uniform(-math.pi, math.pi), 1+2.6*g.random()**1.35; ex, ey = 292, 352
        x, y = ex*q*math.cos(a), ey*q*math.sin(a); az = math.atan2(y, x)
        gap = abs(az) < .16 or abs(az-2.09) < .20                      # vistas toward the July sunrise and sunset
        if (gap and q < 2.5) or blocks(x, y): continue
        if any((x-u)**2+(y-v)**2 < 23**2 for u, v in pts): continue
        pts.append((x, y)); c = g.random() < .36
        put(f'conifer{g.integers(3)}' if c else f'tree{g.integers(3)}', x, y, float(ground_z(x,y))-.4, scale=g.uniform(1.0,1.55)*(1.0 if not gap else .6)); n += 1
    # --- under glass: palm house
    g = np.random.default_rng(12)
    for q in range(4):
        am = math.pi/2*q+math.pi/4
        for da, rr, name, c in ((0,20,'palm0',1.0),(-.3,29,'palm1',1.),(.33,30,'palm1',.92),(.05,36,'palm2',1.),(-.42,38,'fanpalm',.9),(.45,38,'palm2',.85),(-.2,22,'fanpalm',1.1)):
            put(name, rr*math.cos(am+da), rr*math.sin(am+da), .8, scale=c*g.uniform(.93,1.05))
        for _ in range(34):
            a, rr = am+g.uniform(-.52,.52), g.uniform(16.5,39); put(['under','banana','fern','cycad','fanlow','under'][g.integers(6)], rr*math.cos(a), rr*math.sin(a), .8, scale=g.uniform(.65,1.05))
    # --- under glass: the other houses
    mix = ['under','banana','under','potred','potgold','potpink','bush0']
    for s in (-1,1):
        tall = ['under','under','bush0','under','bush1','potpink','potgold']
        for y in np.arange(53, 165, 3.6):
            for x in (-10., 10.): put(tall[g.integers(7)], x+g.uniform(-.5,.5), s*y, 2.6, scale=g.uniform(1.0,1.45))
        for x in np.arange(-115, -45, 3.6):
            for y in (199., 217.8): put(tall[g.integers(7)], x, s*y, 2.6, scale=g.uniform(1.0,1.4))
        for y in np.arange(98, 183, 3.6):
            for x in (-156.5, -129.5): put(tall[g.integers(7)], x+g.uniform(-.5,.5), s*y, 2.6, scale=g.uniform(1.0,1.45))
        for y in np.arange(92, 184, 7.): put(mix[g.integers(7)], -143+g.uniform(-1,1), s*y, .2, scale=g.uniform(.6,.95))
        for x, y in [(0,232),(0,186),(24,209),(-24,209),(13,222),(-13,196),(13,196),(-13,222)]: put('palm2' if x*y == 0 else 'fanpalm', x, s*y, .1, scale=.95 if x*y == 0 else .8)
        for x in np.arange(-36, 37, 7.):
            for y in (201, 217): put(mix[g.integers(7)], x, s*y, .2, scale=.85)
        for y in np.arange(172, 250, 7.):
            for x in (-20, 20): put(mix[g.integers(7)], x, s*y, .2, scale=.85)
        for a in np.arange(0, 6.2, .5): put(mix[g.integers(7)], -143+19*math.cos(a), s*209+19*math.sin(a), .2, scale=.9)
        put('palm2', -143, s*209, .1, scale=.95)
    b.write(mats, coll); return S

WALK = spline([(-162.5,0), (-162.5,30), (-163,58), (-170,82), (-190,101), (-224,112), (-262,118)])

def turf_near(S, coll, cam, tgt, rad=105):
    """Real grass blades close to a camera (radius in metres); the shader carries the rest."""
    for o in [o for o in coll.objects if o.name.startswith('turf')]: bpy.data.objects.remove(o)
    if tgt is None: return 0
    cx, cy = cam[0]*FT, cam[1]*FT; d = np.array([tgt[0]-cam[0], tgt[1]-cam[1]]); d = d/np.linalg.norm(d); g = np.random.default_rng(3); n = 0
    for i in np.arange(-rad, rad, 1.85):
        for j in np.arange(-rad, rad, 1.85):
            x, y = cx+i, cy+j; v = np.array([i, j]); L = np.hypot(i, j); fx, fy = x/FT, y/FT
            if L > rad or (L > 3 and v@d/L < .6): continue
            ay = abs(fy)
            dy = abs(ay-209.3); g3 = 3.4                                # half a tile clear of every wall
            if (-151 < fx < -13 and ay < 196) or (ay < 14 and 42 < fx < 111) or (ay < 11.6 and fx < -145) or (47 < fx < 79 and ay < 34) or (74.5 < fx < 87.5 and ay < 253) or (94 < fx < 110 and ay < 14) or math.hypot(fx, fy) < 57: continue
            if (abs(fx) < 22+g3 and ay < 170) or (abs(fx) < 25+g3 and dy < 42+g3) or (abs(fx) < 42+g3 and dy < 25+g3) or (abs(fx) < 8.3+g3 and 0 < ay-209.3 < 50.3+g3) or (0 < fx < 50.3+g3 and dy < 8.3+g3): continue
            if (-118-g3 < fx < -42 and 195 < ay < 222+g3) or (abs(fx+143) < 24.6+g3 and dy < 24.6+g3) or (-174-g3 < fx < -143 and dy < 4.2+g3) or (abs(fx+143) < 4.2+g3 and 0 < ay-209 < 31+g3) or (-164 < fx < -122 and 80 < ay < 190) or (-130 < fx < -42 and 195 < fy < 293) or math.hypot(fx+290, fy) < 36: continue
            if any(math.hypot(fx-u, ay-v) < 8.2 for u, v in WALK): continue
            if 90 < fx < 113: continue
            o = S.put(f'turf{g.integers(2)}', fx, fy, float(ground_z(fx, fy))-.10, rot=1.5708*g.integers(4)); n += 1
    if cam[0] > 100:                                       # the bank below the hedge: patches tilted to the slope
        for q in np.arange(-0.2, 1.21, .28):
            for fy in np.concatenate([np.arange(14.6, 250, 6.45), -np.arange(14.6, 250, 6.45)]):
                o = S.put('turf0', 96+10*q, fy, -6*min(max(q,0),1)-.10, rot=0); o.rotation_euler = (0, .54 if 0 <= q <= 1 else 0, 0); n += 1
    for s in (-1, 1):
        for fx in np.arange(FENCE+3.1, -113, 6.0):
            for fy in np.arange(59.2, 80, 6.0): S.put(f'turf{g.integers(2)}', fx, s*fy, .09, rot=1.5708*g.integers(4)); n += 1
    return n
