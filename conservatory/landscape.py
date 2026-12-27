"""Courtyard pools, paving, lawns, hedges, the tree belt and the planting under glass (plan in feet)."""
import numpy as np, math, bpy
from .geom import Builder, FT
from . import plants as P, building as B
POOL = [(-84, 60, -50, 142), (-84, -142, -50, -60)]        # clear water 30 x 80 ft plus coping, one hardy, one tropical
RING = 1.6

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

def hard(b):
    b.box('paving', (-124.5,-195,-.5), (-14,195,.0))                         # the court
    b.box('paving', (-262,-11,-.5), (-124.5,11,.02)); b.box('paving', (44,-10,-.5), (98,10,.02))
    b.lathe('paving', [(0,.01),(34,.01)], (-290,0,.0), 60)
    b.box('paving', (76,-250,-.5), (86,250,.015))                          # terrace walk
    for k in range(10): b.box('granite', (97+k*1.15,-9,-6.3), (98.15+k*1.15,9,-.6*k))   # steps to the lower lawn
    for s in (-1,1): b.box('granite', (96.5,s*10-1,-6.4), (109.5,s*10+1,.9))
    for x0,y0,x1,y1 in POOL:
        c = 1.7
        for lo, hi in (((x0-c,y0-c),(x1+c,y0)), ((x0-c,y1),(x1+c,y1+c)), ((x0-c,y0),(x0,y1)), ((x1,y0),(x1+c,y1))): b.box('granite', (*lo,-.5), (*hi,1.35))
        b.quads('water', [(x0-.1,y0-.1,.72),(x1+.1,y0-.1,.72),(x1+.1,y1+.1,.72),(x0-.1,y1+.1,.72)], [(0,1,2,3)])
    for s in (-1,1):                                                      # lawn panels on the axis
        lo, hi = sorted((s*13, s*46)); b.box('lawn', (-120,lo,-.4), (-62,hi,.12)); b.box('granite', (-120.6,lo-.6,-.4), (-61.4,lo,.3)); b.box('granite', (-120.6,hi,-.4), (-61.4,hi+.6,.3))
        lo, hi = sorted((s*52, s*166)); b.box('soil', (-19.5,lo,-.3), (-15.6,hi,.35)); b.box('soil', (15.6,lo,-.3), (22,hi,.25))
    b.lathe('soil', [(48.6,.3),(53.5,.3),(53.5,-.2)], (0,0,0), 60)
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
    for i in range(3): L(f'lotus{i}', P.lotus(70+i), ['lotus','reed','petal_pink' if i != 1 else 'petal_white','stamen'])
    for i in range(3): L(f'palm{i}', P.palm(80+i, [11.2,8.2,5.4][i], [3.8,3.4,3.][i], 24), ['tropic','bark'])
    L('fanpalm', P.fanpalm(84, 6.), ['tropic','bark']); L('fanlow', P.fanpalm(85, 2.2, 22, 1.4), ['tropic','bark']); L('banana', P.banana(86), ['tropic','reed']); L('fern', P.treefern(87), ['tropic','bark']); L('under', P.shrub(88, 1.6, 1.1, 900, .30), ['tropic','bark']); L('cycad', P.palm(89, .5, 1.7, 26, .2), ['tropic','bark'])
    for i in range(2): L(f'turf{i}', P.turf(90+i), ['turf'])
    put = S.put
    # --- pools
    for k, (x0,y0,x1,y1) in enumerate(POOL):
        g = np.random.default_rng(100+k); m = 1 if k == 0 else -1
        far, near = (y1, y0) if k == 0 else (y0, y1)                       # near = end toward the axis
        for _ in range(19):
            x, y = g.uniform(x0+4.5,x1-4.5), g.uniform(y0+5,y1-5); put(f'lily{g.integers(3)}', x, y, .74, scale=g.uniform(.62,.95))
        for x, y, n in ((x0+4,near+m*5,0),(x1-4,near+m*9,2),(x0+4.5,far-m*20,1),(x1-4,far-m*9,0),(x0+4,near+m*36,1)): put(f'lotus{n}', x, y, .72, scale=g.uniform(.9,1.1))
        for x, y in ((x1-4,near+m*22),(x0+4,far-m*6))[:2 if k == 0 else 1]: put('globe', x, y, .8, scale=g.uniform(.9,1.05))
        for x, y in ((x1-4,near+m*30),(x0+5,near+m*50)): put('globe', x, y, .8, scale=.85)
        for x, y in ((x0+4,near+m*18),(x1-4,far-m*24),(x0+17,far-m*4))[:3 if k == 0 else 1]: put('reed', x, y, .6, scale=g.uniform(.95,1.2))
        if k == 0: put('reedtall', x0+16, far-m*9, .6)
    # --- pots
    kinds = ['potpurple','potgold','potred','potagave','potpink']; g = np.random.default_rng(5)
    for s in (-1,1):
        spots = [(-24.5, s*y, 1.15) for y in range(60, 165, 9)] + [(-120, s*y, 1.) for y in range(98, 184, 11)] + [(x, s*189, 1.) for x in range(-110, -48, 10)] + [(-88.5, s*57, 1.4), (-46, s*57, 1.4), (-60, s*17, 1.5), (-122, s*15, 1.5), (62, s*12.5, 1.6), (92, s*12.5, 1.5)]
        for x, y, c in spots: pot(b, x, y, c); put(kinds[g.integers(5)], x, y, 1.55*c, scale=.85*c)
        for x in (-114,-91,-68): put('box', x, s*18, .1, scale=1.1); put('box', x, s*41, .1, scale=1.1)
        put('bush0', -91, s*29.5, .1, scale=1.35)
        for y in range(54, 166, 5): put(['bush0','bush1','potpink','potgold'][g.integers(4)], 18.8, s*y, .1, scale=g.uniform(.6,.95)); put(['under','potpink','potpurple'][g.integers(3)], -17.5, s*y, .2, scale=g.uniform(.45,.7))
    for a in np.linspace(-math.pi, math.pi, 64):
        if abs(math.sin(a)) < .25 or abs(math.cos(a)) < .37: continue
        put(['bush1','potpink','box','potgold'][g.integers(4)], 51.3*math.cos(a), 51.3*math.sin(a), .2, scale=g.uniform(.6,.85))
    # --- hedge along the terrace edge, weeping trees, specimen trees
    for s in (-1,1):
        for y in np.arange(17, 258, 9.6): put('hedge', 97.5, s*y, -.2, rot=math.pi/2)
        for x, y, c in ((74,72,1.0),(80,112,1.12),(68,-84,1.),(82,-122,1.1)): 
            if s > 0: put(f'weeping{int(c*100)%2}', x, y, -.1, scale=c)
        if s > 0: put('conifer1', 66, 262, -.1, scale=.8)
        put('conifer1', -78, s*266, -.1, scale=.8); put('conifer2', -98, s*280, -.1, scale=.9); put('conifer0', -205, s*250, -.1, scale=1.)
        for i in range(3):                                            # flower beds along the west approach
            x0 = -250+i*26; lo, hi = sorted((s*15, s*23)); b.box('soil', (x0,lo,-.3), (x0+21,hi,.14))
            for _ in range(46): put(['potpink','potgold','potpurple','potred','box','bush1'][g.integers(6)], g.uniform(x0+1.5,x0+19.5), s*g.uniform(16.2,21.8), .1, scale=g.uniform(.45,.75))
        for y in np.arange(150, 250, 14): put('bush1', -176, s*y+g.uniform(-3,3), -.1, scale=1.2)
    from .shots import SHOTS
    n = 0; pts = []; cams = [(np.array(q['cam'][:2]), np.array(q['tgt'][:2])) for q in SHOTS if q['id'] not in (5, 6)]
    def blocks(x, y):                                                     # keep the sight lines open
        for c, t in cams:
            v = np.array([x, y])-c; L = np.hypot(*v); d = t-c; D = np.hypot(*d)
            if L < 34 or (L < D+40 and v@d/(L*D+1e-6) > .72): return True
        return False
    while n < 420:
        a, q = g.uniform(-math.pi, math.pi), 1+2.6*g.random()**1.6; ex, ey = 292, 352
        x, y = ex*q*math.cos(a), ey*q*math.sin(a); az = math.atan2(y, x)
        gap = abs(az) < .16 or abs(az-2.09) < .20                      # vistas toward the July sunrise and sunset
        if (gap and q < 2.5) or blocks(x, y): continue
        if any((x-u)**2+(y-v)**2 < 25**2 for u, v in pts): continue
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

def turf_near(S, coll, cam, tgt, rad=105):
    """Real grass blades close to a camera (radius in metres); the shader carries the rest."""
    for o in [o for o in coll.objects if o.name.startswith('turf')]: bpy.data.objects.remove(o)
    if tgt is None: return 0
    cx, cy = cam[0]*FT, cam[1]*FT; d = np.array([tgt[0]-cam[0], tgt[1]-cam[1]]); d = d/np.linalg.norm(d); g = np.random.default_rng(3); n = 0
    for i in np.arange(-rad, rad, 1.85):
        for j in np.arange(-rad, rad, 1.85):
            x, y = cx+i, cy+j; v = np.array([i, j]); L = np.hypot(i, j); fx, fy = x/FT, y/FT
            if L > rad or (L > 3 and v@d/L < .6): continue
            if (-126 < fx < -13 and abs(fy) < 196) or (abs(fy) < 14 and (fx < -120 or 42 < fx < 111)) or (73 < fx < 89 and abs(fy) < 253) or (94 < fx < 110 and abs(fy) < 14) or (-52 < fx < 52 and abs(fy) < 170) or (-168 < fx < 27 and 183 < abs(fy) < 236) or (-46 < fx < 46 and 164 < abs(fy) < 254) or (-164 < fx < -122 and 80 < abs(fy) < 190) or math.hypot(fx+290, fy) < 36: continue
            if 90 < fx < 113: continue
            o = S.put(f'turf{g.integers(2)}', fx, fy, float(ground_z(fx, fy))-.10, rot=1.5708*g.integers(4)); n += 1
    if cam[0] > 100:                                       # the bank below the hedge: patches tilted to the slope
        for q in np.arange(-0.2, 1.21, .28):
            for fy in np.concatenate([np.arange(14.6, 250, 6.45), -np.arange(14.6, 250, 6.45)]):
                o = S.put('turf0', 96+10*q, fy, -6*min(max(q,0),1)-.10, rot=0); o.rotation_euler = (0, .54 if 0 <= q <= 1 else 0, 0); n += 1
    for s in (-1, 1):
        for fx in np.arange(-116.8, -64, 5.9):
            for fy in np.arange(16.3, 45, 5.3): S.put(f'turf{g.integers(2)}', fx, s*fy, .11, rot=1.5708*g.integers(4)); n += 1
    return n
