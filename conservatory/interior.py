"""The planting under glass. What grows in each house, and how that is known, is read from
data/galleries.json; this module supplies the beds, pools and paths (plan in feet) and sets the plants out
in them. No floor plan of the interior has been published, so the outlines of beds and pools are invented
within the measured walls: the table says so feature by feature."""
import json, os, math, numpy as np
from . import plants as P, building as B
from .geom import FT
pi = math.pi
DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'galleries.json')))

# ---------------------------------------------------------------- plant forms: table name -> meshes
OLD = dict(palm_mid=['palm1', 'palm2'], palm_small=['palm2'], fan_low=['fanlow'], treefern=['fern'], banana=['banana'], under=['under'], cycad=['cycad'],
           lily=['lily0', 'lily1', 'lily2'], papyrus=['reedtall'], flowers=['potred', 'potgold', 'potpink', 'potpurple', 'potgold', 'potpink'])
def register(S):
    """Add the meshes this module needs to the scatter library; returns {form: [mesh names]}."""
    L = S.mesh; F = {k: list(v) for k, v in OLD.items()}
    def new(form, gen, mats, name=None): name = name or 'glass_'+form; L(name, gen, mats); F.setdefault(form, []).append(name)
    new('palm_royal', P.palm(101, 10.5, 3.6, 22, .24, shaft=1.5, swell=.3), ['tropic', 'trunk'])
    new('palm_sugar', P.palm(103, 7.2, 4.6, 16, .24, stiff=.9, width=.06), ['tropic', 'bark'])
    new('palm_date', P.palm(102, 6.2, 3.0, 40, .26, stiff=.8, width=.03), ['agave', 'bark'])
    new('palm_coconut', P.palm(104, 8.5, 3.6, 20, .15, lean=2.2), ['tropic', 'trunk'])
    new('fan_washingtonia', P.fanpalm(105, 9., 28, 1.5, .24, 2.6), ['tropic', 'bark'])
    new('fan_sabal', P.fanpalm(106, 5.5, 30, 1.6, .26), ['tropic', 'bark'])
    new('fan_silver', P.fanpalm(107, 4.2, 20, .85, .07), ['agave', 'trunk'])
    new('fan_bismarck', P.fanpalm(108, 4.4, 24, 1.9, .24), ['agave', 'bark'])
    new('bromeliad', P.bromeliad(109), ['tropic', 'bark', 'petal_red']); new('bromeliad', P.rosette(110, 22, .5, .09, .35, 0., 0., .3), ['tropic', 'bark'], 'glass_bromeliad2')
    new('cereus', P.columnar(111, 4., .16, 9, 3), ['cactus']); new('pilosocereus', P.columnar(112, 3.2, .11, 10, 0, 6), ['agave']); new('cleistocactus', P.columnar(113, 1.7, .045, 16, 0, 14, .08), ['agave'])
    new('barrel', P.barrel(114), ['cactus', 'bark', 'petal_yellow']); new('opuntia', P.opuntia(115, 80, .42), ['agave', 'bark', 'petal_yellow'])
    new('agave', P.rosette(116, 36, 1.0, .17, .5), ['agave']); new('agave_soft', P.rosette(117, 30, .7, .2, .75, .45, 0., .12), ['cactus', 'trunk']); new('yucca', P.rosette(118, 60, .7, .045, .2, 1.7, 0., .1, 2), ['agave', 'bark'])
    new('aloe', P.rosette(119, 30, .55, .085, -.15, 0., .9), ['cactus', 'bark', 'petal_red']); new('aloe_tree', P.rosette(120, 34, .7, .1, .5, 2.2, .8), ['agave', 'bark', 'petal_red'])
    new('euphorbia', P.euphorbia(121), ['cactus', 'bark']); new('pachypodium', P.rosette(122, 26, .42, .045, .7, 2.2, 0., .1), ['tropic', 'trunk']); new('jade', P.shrub(123, 1.0, .8, 1800, .07), ['cactus', 'bark'])
    new('kapok', P.kapok(124, 9.5, 3.4), ['tropic', 'trunk']); new('papaya', P.papaya(125), ['tropic', 'trunk']); new('smalltree', P.broadleaf(126, 4.6, 1.8, 5000, .2), ['tropic', 'bark'])
    new('aroid', P.aroid(127), ['tropic']); new('vine', P.vine(128), ['tropic', 'bark']); new('coffee', P.shrub(129, 1.4, 1.7, 2600, .14, .07), ['tropic', 'bark', 'petal_red'])
    new('bamboo', P.grass_clump(130, 4.6, .45, 260, .035), ['reed']); new('sedge', P.grass_clump(131, 1.3, .4, 220, .03), ['reed']); new('staghorn', P.rosette(132, 18, .75, .22, 1.5, 0., 0., .1), ['tropic'])
    new('citrus', P.shrub(133, 1.5, 1.7, 3200, .1, .05), ['leaf2', 'bark', 'petal_yellow']); new('gardenia', P.shrub(134, 1.1, .95, 2400, .09, .06), ['leaf2', 'bark', 'petal_white']); new('croton', P.shrub(135, .9, 1.0, 1500, .16, .4), ['tropic', 'bark', 'petal_yellow'])
    return F

# ---------------------------------------------------------------- headroom under each roof (ft)
def _bow(d, hw, z0, z1, a=.22, h=.80):
    """Height of a bowed-rafter roof at distance d in from its eave; hw is the eave-to-top run."""
    t = np.linspace(0, 1, 60); return float(np.interp(np.clip(d/hw, 0, 1), 2*t*(1-t)*a+t*t, z0+(z1-z0)*(2*t*(1-t)*h+t*t)))
_DOME = B.dome_prof()
def clear(n, x, y):
    if n == 6: r = math.hypot(x, y); return float(np.interp(r, _DOME[::-1, 0], _DOME[::-1, 1]))
    ay = abs(y)
    if n in (5, 7): return _bow(14.7-abs(x), 14.7, 10.8, 23.8)
    if n in (3, 9): return _bow(13.6-abs(ay-208.4), 13.6, 10.6, 21.4)
    if n in (1, 11): return _bow(18.6-(abs(x+143) if ay >= 82 else math.hypot(x+143, ay-82)), 18.6, 10.8, 23.)
    if n in (4, 8):
        a, b = sorted((abs(x), abs(ay-209.3)), reverse=True)
        return 36. if b < 8 and a < 24.5 else _bow(min((25-b)/17, (42-a)/17.5)*17, 17, 16.1, 30.4, .2, .84)
    dx, dy = abs(x+143), abs(ay-209); m = max(dx, dy, (dx+dy)/1.4142*24.6/29.7)
    return 28. if m < 8.6 else _bow(24.6-m, 16, 11.1, 24., .17, .74)

# ---------------------------------------------------------------- beds, pools and furniture
def bed(b, x0, y0, x1, y1, h, fill='soil', wall='stone'):
    """Raised bed; returns the region plants may stand in."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); b.box(wall, (x0, y0, 0), (x1, y1, h-.1)); b.box(fill, (x0+.35, y0+.35, h-.3), (x1-.35, y1-.35, h+.08))
    return ('rect', x0+.9, y0+.9, x1-.9, y1-.9, h+.08)
def sector(b, c, r0, r1, a0, a1, h, fill='soil', wall='stone', n=14):
    """Raised bed between two radii; r0 = 0 makes a round island."""
    c = (c[0], c[1], 0); b.lathe(fill, [(max(r0, 0)+.3, h+.08), (r1-.3, h+.08)], c, n, a0, a1); b.lathe(wall, [(r1, 0), (r1, h), (r1-.7, h), (r1-.7, 0)], c, n, a0, a1)
    if r0 > 0: b.lathe(wall, [(r0, 0), (r0, h), (r0+.7, h), (r0+.7, 0)], c, n, a0, a1)
    if a1-a0 < 6.2:
        for a in (a0, a1): u = np.array([math.cos(a), math.sin(a), 0]); o = np.array(c, float); b.quads(wall, [o+u*r0, o+u*r1, o+u*r1+[0, 0, h], o+u*r0+[0, 0, h]], [(0, 1, 2, 3)])
    return ('sector', c[0], c[1], r0+1.0, r1-1.0, a0+.9/r1, a1-.9/r1, h+.08)
def rocks(b, g, region, n, size=(1., 2.6)):
    for _ in range(n):
        x, y, z = sample(region, g); r = g.uniform(*size); h = r*g.uniform(.6, 1.1)
        a0 = g.uniform(0, 1); b.lathe('stone', [(0, z+h), (r*g.uniform(.3, .55), z+h*g.uniform(.85, .97)), (r*g.uniform(.75, 1.), z+h*g.uniform(.4, .6)), (r*g.uniform(.9, 1.1), z-.2)], (x, y, 0), int(g.integers(5, 8)), a0, a0+2*pi)
def case(b, x0, y0, x1, y1, base=2.6, top=6.4):
    """Glass display case on a stone plinth."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); b.box('stone', (x0, y0, 0), (x1, y1, base)); b.box('soil', (x0+.2, y0+.2, base), (x1-.2, y1-.2, base+.15)); b.box('clear_glass', (x0+.1, y0+.1, base), (x1-.1, y1-.1, top)); b.box('iron', (x0, y0, top), (x1, y1, top+.2))
    for x in (x0+.1, x1-.1):
        for y in (y0+.1, y1-.1): b.beam('iron', (x, y, base), (x, y, top), .16, .16, (1, 0, 0))
def sample(region, g):
    if region[0] == 'rect': _, x0, y0, x1, y1, z = region; return g.uniform(x0, x1), g.uniform(y0, y1), z
    _, cx, cy, r0, r1, a0, a1, z = region; r = math.sqrt(g.uniform(r0*r0, r1*r1)); a = g.uniform(a0, a1); return cx+r*math.cos(a), cy+r*math.sin(a), z
def area(region):
    if region[0] == 'rect': return abs((region[3]-region[1])*(region[4]-region[2]))
    return (region[4]**2-region[3]**2)*(region[6]-region[5])/2

# ---------------------------------------------------------------- the eleven houses
def long_range(b, n, s, g):                                           # houses 5 and 7
    return dict(beds=[bed(b, x*7.2, s*50, x*13.2, s*166, 2.6) for x in (-1, 1)]), {}, []

def link_range(b, n, s, g):                                           # houses 3 and 9; u runs west from the corner house
    Y = lambda v: s*(208.4+v)
    if n == 9:                                                        # raised pool with notched corners, iron fountain, vine arches (photograph of 2011)
        x0, x1, w, e, k = -106., -55., 5.2, 1.2, 2.2; zc = 2.5; ya, yb = sorted((Y(-w), Y(w)))
        b.box('stone', (x0-e, ya-e+k, 0), (x1+e, yb+e-k, zc-.25)); b.box('stone', (x0-e+k, ya-e, 0), (x1+e-k, yb+e, zc-.25))            # coursed wall, corners notched
        for lo, hi in (((x0-e-.15, ya-e-.15+k), (x1+e+.15, yb+e+.15-k)), ((x0-e-.15+k, ya-e-.15), (x1+e+.15-k, yb+e+.15))): b.box('stone_cap', (*lo, zc-.25), (*hi, zc))
        b.box('water', (x0, ya+k, zc-.1), (x1, yb-k, zc+.06)); b.box('water', (x0+k, ya, zc-.1), (x1-k, yb, zc+.06))
        c = (-80.5, Y(0), 0); b.lathe('iron', [(0, zc), (1.3, zc), (1.0, zc+.9), (.4, zc+1.3), (.45, zc+3.4), (2.6, zc+3.9), (2.7, zc+4.2), (.5, zc+4.1), (.3, zc+6.0), (1.5, zc+6.4), (1.55, zc+6.6), (.3, zc+6.6), (.2, zc+7.8), (.5, zc+8.1), (0, zc+8.9)], c, 20)
        arch = []
        for x in (-99., -80.5, -62.):
            t = np.linspace(0, pi, 25)
            for d in (-.9, .9): b.tube('iron', np.stack([np.full(25, x+d), Y(0)+9.6*np.cos(t), 14.2*np.sin(t)], 1), .09, 6)
            for q in range(1, 24, 2): b.tube('iron', [(x-.9, Y(0)+9.6*math.cos(t[q]), 14.2*math.sin(t[q])), (x+.9, Y(0)+9.6*math.cos(t[q]), 14.2*math.sin(t[q]))], .05, 4)
            arch += [(x, Y(0), 14.1, pi/2), (x, Y(7.6), 8.9, 0.), (x, Y(-7.6), 8.9, 0.), (x, Y(9.5), 3.6, 0.), (x, Y(-9.5), 3.6, 0.)]
        from .landscape import bench, pot
        pots = []
        for sg in (-1, 1):
            for i, x in enumerate(np.arange(-113, -47, 5.5)):
                if i % 4 == 2: bench(b, x, Y(sg*11.3), 0 if sg*s > 0 else pi)
                elif all(abs(x-a) > 2.5 for a in (-99., -80.5, -62.)): b.lathe('limestone', [(0, .02), (.75, .02), (1.1, 1.7), (1.25, 1.7), (1.25, 1.95), (1.05, 1.95), (1.0, 1.8), (0, 1.8)], (x, Y(sg*11.4), 0), 16); pots.append((x, Y(sg*11.4), 1.8, None))
        return dict(pots=pots, pool=[('rect', x0+2.5, ya+1.6, x1-2.5, yb-1.6, zc+.06)], arch=arch), dict(pool=[(c[0], c[1], 5.)]), []
    beds = [bed(b, -118, Y(sg*6.6), -43, Y(sg*12.2), 2.6) for sg in (-1, 1)]; hang = []
    for i, x in enumerate(np.arange(-112, -47, 6.5)):                # baskets down the middle of the roof
        v = 2.6*(-1)**i; z = 12.4; b.tube('iron', [(x, Y(v), z+.4), (x, Y(v), clear(n, x, Y(v))-.6)], .035, 4); b.lathe('soil', [(0, z-.9), (.7, z-.7), (1.0, z-.1), (.9, z), (0, z)], (x, Y(v), 0), 10); hang.append((x, Y(v), z, None))
    case(b, -83.5, Y(-1.5), -77.5, Y(1.5))
    return dict(beds=beds, hang=hang), {}, []

def court_range(b, n, s, g):                                          # houses 1 and 11; the apse closes the end toward the court axis
    desert = n == 1; h, fill, v0 = (1.5, 'gravel', 6.5) if desert else (2.6, 'soil', 10.8); a0 = pi if s > 0 else 0
    b.lathe('floor', [(0, .13), (18.4, .13)], (-143, s*82, 0), 20, a0, a0+pi)   # the court's lawn runs under the apse
    if desert:                                                        # a winding path between rock-edged gravel beds (photographs of 2011 and 2014)
        beds = []; step = 1.5
        for y in np.arange(84., 181., step):
            c = 3.4*math.sin((y-84)/97*2*pi*1.5)
            for x0, x1 in ((-17.4, c-4.6), (c+4.6, 17.4)):
                ya, yb = sorted((s*y, s*(y+step))); b.box(fill, (-143+x0, ya, 0), (-143+x1, yb, h)); beds.append(('rect', -143+x0+.8, ya, -143+x1-.8, yb, h))
                xe = -143+(x1 if x0 < 0 else x0)
                rocks(b, g, ("rect", xe-.3, ya, xe+.3, yb, 0.), 1, (.7, 1.25))
        beds.append(sector(b, (-143, s*82), 9., 17.2, a0+.12, a0+pi-.12, h, fill))
        for r in beds[::10]: rocks(b, g, r, 1, (.9, 2.2))
    else:
        beds = [bed(b, -143+x*v0, s*96, -143+x*17.2, s*181, h, fill) for x in (-1, 1)]; beds.append(sector(b, (-143, s*82), 9., 17.2, a0+.12, a0+pi-.12, h, fill))
    return dict(beds=beds), {}, []

def pavilion(b, n, s, g):                                             # houses 2 and 10
    c = (-143., s*209.); desert = n == 2; h, fill = (1.5, 'gravel') if desert else (2.0, 'lawn')
    beds = [sector(b, c, 13.5, 23.2, q*pi/2+.30, (q+1)*pi/2-.30, h, fill) for q in range(4)]; isl = sector(b, c, 0, 6.8, 0, 2*pi, h, fill, n=24)
    if desert:
        for r in beds: rocks(b, g, r, 5)
        rocks(b, g, isl, 3, (.8, 1.6))
    else: case(b, c[0]+9.2, c[1]-2.6, c[0]+11.6, c[1]+2.6)          # the encased orchids, at the door from the aquatic house
    return dict(beds=beds, island=[isl]), {}, []

def corner_house(b, n, s, g):                                         # houses 4 and 8
    c = np.array([0., s*209.3]); forest = n == 8; h = 1.2 if forest else 2.0
    beds = [sector(b, c, 15., 24., q*pi/2+.30, (q+1)*pi/2-.30, h) for q in range(4)]; isl = sector(b, c, 0, 8.5, 0, 2*pi, h, n=24); keep = []
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):                      # strips down both sides of each arm
        for sg in (-1, 1):
            p = lambda al, pe: (c[0]+d[0]*al-d[1]*pe*sg, c[1]+d[1]*al+d[0]*pe*sg); (x0, y0), (x1, y1) = p(26.5, 17.5), p(40.5, 24.2); beds.append(bed(b, x0, y0, x1, y1, h))
    if forest:
        # skywalk: a stair up from the west arm to a deck through the canopy (course invented)
        z, y = 10., c[1]+12.*s; xa, xb, xs = -10., 34., -26.
        b.box('floor', (xa, y-2, z-.35), (xb, y+2, z))
        for x in np.arange(xa, xb+.1, 8.8): b.box('iron', (x-.2, y-2, 0), (x+.2, y-1.6, z+3.4)); b.box('iron', (x-.2, y+1.6, 0), (x+.2, y+2, z+3.4))
        for zz in (z+1.7, z+3.4):
            for yy in (y-1.8, y+1.8): b.beam('iron', (xa, yy, zz), (xb, yy, zz), .12, .12); b.beam('iron', (xs, yy, zz-z), (xa, yy, zz), .12, .12)
        b.beam('iron', (xb, y-1.8, z+3.4), (xb, y+1.8, z+3.4), .12, .12); m = 15
        for k in range(m): x = xs+(xa-xs)*k/m; b.box('floor', (x, y-2, z*(k+1)/m-.25), (x+(xa-xs)/m+.2, y+2, z*(k+1)/m))
        for yy in (y-1.9, y+1.9): b.beam('iron', (xs, yy, .1), (xa, yy, z-.2), .12, .7)
        b.lathe('iron', [(0, z+11.6), (5.2, z+9.4), (5.2, z+9.2), (0, z+11.2)], (xb-3, y, 0), 6)                         # canopy over the platform at the end of the deck
        for a in np.arange(6)*pi/3: b.beam('iron', (xb-3+2.6*math.cos(a), y+2.6*math.sin(a)*.7, z+3.4), (xb-3+4.6*math.cos(a), y+2.6*math.sin(a)*.7, z+9.4), .12, .12, (0, 1, 0))
        px, py = c[0]+12.5, c[1]-13.*s; b.lathe('water', [(0, h+.12), (5., h+.12)], (px, py, 0), 16); keep.append((px, py, 5.6))
        for a in np.arange(0, 2*pi, .5): rocks(b, g, ('rect', px+5.2*math.cos(a)-.2, py+5.2*math.sin(a)-.2, px+5.2*math.cos(a)+.2, py+5.2*math.sin(a)+.2, h), 1, (.8, 1.5))
        # Healer's House: an open thatched shelter (form invented)
        hx, hy = c[0]-13.8, c[1]-13.8*s; b.box('stone', (hx-4.5, hy-4.5, 0), (hx+4.5, hy+4.5, h+.2))
        for dx in (-3.6, 3.6):
            for dy in (-3.6, 3.6): b.beam('soil', (hx+dx, hy+dy, h), (hx+dx, hy+dy, h+7.2), .4, .4, (1, 0, 0))
        b.lathe('gravel', [(0, h+12.4), (2.2, h+10.2), (6.4, h+6.6), (6.2, h+6.5), (0, h+9.6)], (hx, hy, 0), 4, pi/4, pi/4+2*pi); keep.append((hx, hy, 7.5))
    return dict(beds=beds, island=[isl]), {}, keep

def palm_dome(b, n, s, g):                                            # house 6
    b.lathe('stone', [(13., .1), (13., 1.9), (14.3, 1.9), (14.3, .1)], (0, 0, 0), 48); b.lathe('stone_cap', [(12.9, 1.9), (12.9, 2.1), (14.45, 2.1), (14.45, 1.9)], (0, 0, 0), 48); b.lathe('water', [(0, 1.6), (13., 1.6)], (0, 0, 0), 48)
    for a in (.9, 2.6, 4.4): rocks(b, g, ('sector', 0., 0., 10.6, 12.2, a, a+.5, 1.3), 3, (1.1, 2.2))                # lava-rock outcrops
    Q = [(pi/2*q+.22, pi/2*(q+1)-.22) for q in range(4)]
    for a0, a1 in Q: b.lathe('soil', [(20.3, .9), (43., .9)], (0, 0, 0), 14, a0, a1); b.lathe('granite', [(19.6, .1), (19.6, 1.2), (20.6, 1.2), (20.6, .1)], (0, 0, 0), 14, a0, a1)
    Z = lambda r0, r1: [('sector', 0., 0., r0, r1, a0+.05, a1-.05, .9) for a0, a1 in Q]
    return dict(beds=Z(21.6, 42.4), inner=Z(22.5, 30.), outer=Z(35.5, 42.4)), {}, []

LAYOUT = {1: court_range, 11: court_range, 2: pavilion, 10: pavilion, 3: link_range, 9: link_range, 4: corner_house, 8: corner_house, 5: long_range, 7: long_range, 6: palm_dome}

def build(b, S):
    """Lay out every house and plant it from the table. Returns {house: number of plants}."""
    F = register(S); H = {}; count = {}
    def height(name):
        if name not in H: v = np.empty(len(S.lib[name].vertices)*3, np.float32); S.lib[name].vertices.foreach_get('co', v); v = v.reshape(-1, 3); H[name] = (float(v[:, 2].max())/FT, float(np.abs(v[:, :2]).max())/FT)
        return H[name]
    for n in range(1, 12):
        g = np.random.default_rng(600+n); zones, extra, keep = LAYOUT[n](b, n, 1 if n <= 5 else -1, g); taken = {}; k = 0
        for z in zones: taken[z] = list(extra.get(z, []))
        for e in sorted(DATA['houses'][str(n)]['plants'], key=lambda e: -e.get('gap', 0)):
            Z = zones.get(e['zone'])
            if Z is None: raise KeyError(f"house {n}: no zone '{e['zone']}' for {e['name']}")
            names = F[e['form']]; lo, hi = e['scale']
            if e['zone'] in ('hang', 'arch', 'pots'):                  # one at every fixing; pots are shared out in turn
                if e['zone'] == 'pots': m = e['n']; Z, zones['pots'] = Z[:m], Z[m:]
                for x, y, z, rot in Z: S.put(names[g.integers(len(names))], x, y, z, rot=rot, scale=g.uniform(lo, hi)); k += 1
                e['placed'] = len(Z)
                continue
            w = np.array([area(r) for r in Z]); w /= w.sum(); T = taken['beds' if e['zone'] in ('inner', 'outer') else e['zone']]; gap = e['gap']; done = 0
            for _ in range(e['n']*60):
                if done >= e['n']: break
                x, y, z = sample(Z[g.choice(len(Z), p=w)], g); name = names[g.integers(len(names))]; sc = g.uniform(lo, hi)
                if any(math.hypot(x-a, y-c) < min(gap, q) for a, c, q in T) or any(math.hypot(x-a, y-c) < q for a, c, q in keep): continue
                ht, rad = height(name); rr = min(rad*sc, 9.)*.6; room = min(clear(n, x+dx, y+dy) for dx, dy in ((0, 0), (rr, 0), (-rr, 0), (0, rr), (0, -rr)))-z-1.2
                if ht*sc > room: sc = room/ht
                if sc < lo*.5: continue                                 # would have to be shrunk too far to fit under the glass here
                T.append((x, y, gap)); S.put(name, x, y, z-.1, scale=sc); done += 1
            k += done; e['placed'] = done
            if done < e['n']: print(f"  house {n}: placed {done} of {e['n']} {e['name']}")
        count[n] = k
    return count
