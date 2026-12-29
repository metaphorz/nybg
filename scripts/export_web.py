#!/usr/bin/env python3
"""Export the Blender scene for the three.js viewer in docs/.   python scripts/export_web.py [building,plants,sky]

Same generators as the renders, nothing re-modelled.  Per vertex we also bake two things a browser cannot
afford live, with Embree ray casts: sky visibility (ambient light) and the irradiance of the lamps under glass.
Files are gzipped blobs: uint32 header length, JSON header, then aligned typed arrays."""
import sys, os, json, gzip, math, time; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R)
import numpy as np, bpy
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from embreex.mesh_construction import TriangleMesh
from embreex import rtcore_scene as rtcs
from conservatory import scene, landscape, plants
from conservatory.geom import FT, unit
OUT = f'{R}/docs/data'; os.makedirs(OUT, exist_ok=True); pi = math.pi
want = (sys.argv[1] if len(sys.argv) > 1 else 'building,plants,sky').split(',')

class Pack:
    def __init__(s): s.h, s.b, s.o = {}, [], 0
    def put(s, a):
        a = np.ascontiguousarray(a); pad = (-s.o) % 4; s.b.append(b'\0'*pad); s.o += pad; r = [str(a.dtype), s.o, a.size]; s.b.append(a.tobytes()); s.o += a.nbytes; return r
    def save(s, name):
        h = json.dumps(s.h, separators=(',', ':')).encode(); h += b' '*((-len(h)) % 4); raw = np.uint32(len(h)).tobytes()+h+b''.join(s.b); z = gzip.compress(raw, 9)
        open(f'{OUT}/{name}.bin', 'wb').write(z); print(f'{name}: {len(raw)/1e6:.1f} MB raw, {len(z)/1e6:.1f} MB packed', flush=True)

def quant(P): lo, hi = P.min(0), P.max(0); sc = np.maximum(hi-lo, 1e-6)/2; c = (hi+lo)/2; return np.round((P-c)/sc*32767).astype(np.int16), [*c.round(5).tolist(), *sc.round(6).tolist()]
def octn(N):
    N = N/np.maximum(np.abs(N).sum(1, keepdims=True), 1e-9); xy = N[:, :2].copy(); m = N[:, 2] < 0; w = (1-np.abs(N[:, 1::-1]))*np.where(N[:, :2] >= 0, 1, -1); xy[m] = w[m]; return np.round(xy*127).astype(np.int8)

# keep each plant generator so leaf cards can be written as compact kites
GEN = {}; _m = landscape.Scatter.mesh
def _mesh(s, name, gen, mats): GEN[name] = (gen, mats); _m(s, name, gen, mats)
landscape.Scatter.mesh = _mesh
_c = plants.Plant.cards
def _cards(s, *a, **k): n = len(s.p); _c(s, *a, **k); s.__dict__.setdefault('kites', set()).update(range(n, len(s.p)))
plants.Plant.cards = _cards
S = scene.create()

# ---------------------------------------------------------------- gather meshes, tessellating the broad flat ones
TESS = {'paving': 1.5, 'granite': 1.5, 'soil': 1.5, 'floor': 1.5, 'lawn': 6., 'stone': 1.2, 'stone_cap': 1.5, 'limestone': 1.5, 'gravel': 1.5}
def arrays(me):
    nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons); V = np.empty(nv*3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float)
    L = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', L); T = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', T); assert (T == 4).all(); N = np.empty(nl*3, np.float32); me.corner_normals.foreach_get('vector', N)
    U = np.empty(nl*2, np.float32); me.uv_layers[0].data.foreach_get('uv', U); q = L.reshape(-1, 4); r = np.arange(nf); _, isl = connected_components(coo_matrix((np.ones(nf*4), (np.repeat(r, 4), q.ravel()+nf)), shape=(nf+nv, nf+nv)), directed=False)
    return V[L].reshape(-1, 4, 3), N.reshape(-1, 4, 3).astype(float), U.reshape(-1, 4, 2), isl[:nf]
def tess(Q, N, U, I, h):
    e = [np.linalg.norm(Q[:, a]-Q[:, b], axis=1) for a, b in ((0,1),(3,2),(0,3),(1,2))]; far = np.linalg.norm(Q.mean(1)[:, :2], axis=1) > 160; h = np.where(far, 1e9, h)
    a = np.clip(np.ceil(np.maximum(e[0], e[1])/h), 1, 160).astype(int); b = np.clip(np.ceil(np.maximum(e[2], e[3])/h), 1, 160).astype(int); oq, on, oi = [], [], []
    for q, n, i, j, w in zip(Q, N, a, b, I):
        oi.append(np.full(i*j, w))
        if i*j == 1: oq.append(q[None]); on.append(n[None]); continue
        s, t = np.meshgrid(np.linspace(0,1,i+1), np.linspace(0,1,j+1), indexing='ij'); W = np.stack([(1-s)*(1-t), s*(1-t), s*t, (1-s)*t], -1); G = W@q; H = W@n
        f = lambda X: np.stack([X[:-1,:-1], X[1:,:-1], X[1:,1:], X[:-1,1:]], 2).reshape(-1,4,3); oq.append(f(G)); on.append(f(H))
    Q = np.concatenate(oq); return Q, np.concatenate(on), np.zeros((len(Q), 4, 2)), np.concatenate(oi)
M = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or ' · ' not in o.name: continue
    house, mat = o.name.split(' · '); q = arrays(o.data); M[(house, mat)] = tess(*q, TESS[mat]) if mat in TESS else q
def tri(keys): Q = np.concatenate([M[k][0] for k in keys]).astype(np.float32); return Q[:, [0,1,2,0,2,3]].reshape(-1, 3, 3)
GL = {'roof_glass','dome_glass','frost_glass'}
def world(f): s = rtcs.EmbreeScene(); TriangleMesh(s, tri([k for k in M if f(k[1])])); return s
OPQ, GLS, WALL = world(lambda m: m not in GL | {'clear_glass'}), world(lambda m: m in GL), world(lambda m: m in GL | {'stone','granite','limestone'})
def hit(s, o, d, far=400.): return s.run(o.astype(np.float32), d.astype(np.float32), query='OCCLUDED', dists=np.full(len(o), far, np.float32)) != -1
LAMPS = np.array([[*o.location, o.data['base']] for o in bpy.data.objects if o.type == 'LIGHT' and 'base' in o.data])
rng = np.random.default_rng(1)
def sky_vis(P, N, n=28, sphere=False):
    """(ambient visibility with glass at half strength, share of the open sky seen through glass)"""
    A, G, C = np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P))
    for i in range(n):
        u1, u2 = (i+rng.random(len(P)))/n, rng.random(len(P)); r, ph = np.sqrt(u1), 2*pi*u2; ref = np.where(np.abs(N[:, 2:3]) > .9, [[1.,0,0]], [[0,0,1.]]); T = unit(np.cross(ref, N)); B = np.cross(N, T)
        D = T*(r*np.cos(ph))[:,None]+B*(r*np.sin(ph))[:,None]+N*np.sqrt(1-u1)[:,None]; h = hit(OPQ, P, D); g = hit(GLS, P, D); A += ~h*np.where(g, .5, 1.); G += ~h & g; C += ~h
    return A/n, G/np.maximum(C, 1)
def lamps(P, N, two=False, scalar=False):
    E = np.zeros(len(P))
    for x, y, z, w in LAMPS:
        D = np.array([x,y,z])-P; r = np.linalg.norm(D, axis=1); i = np.where(r < 45)[0]; d = D[i]/r[i,None]; c = (d*N[i]).sum(1) if not scalar else np.full(len(i), .5); c = np.abs(c) if two else np.maximum(c, 0); e = w/(4*pi*np.maximum(r[i], .8)**2)*c
        k = np.where(e > .004)[0]; b = hit(WALL, P[i[k]]+d[k]*.12, d[k], 1.)*0; f = WALL.run((P[i[k]]+d[k]*.15).astype(np.float32), d[k].astype(np.float32), query='OCCLUDED', dists=np.maximum(r[i[k]]-.3, .01).astype(np.float32)) != -1; np.add.at(E, i[k], e[k]*np.where(f, .30, 1.))
    return E
LMAX = 40.; enc = lambda E: np.round(np.sqrt(np.clip(E/LMAX, 0, 1))*255).astype(np.uint8)

if 'building' in want:
    p = Pack(); p.h['parts'] = []; p.h['lampMax'] = LMAX; t0 = time.time(); nt = 0
    for (house, mat), (Q, N, U, I_) in sorted(M.items()):
        two = mat in GL or mat == 'clear_glass'; c = Q.mean(1, keepdims=True); I = Q+(c-Q)*.28; Pp = I.reshape(-1,3); Nn = unit(N.reshape(-1,3)); Nn = np.where((Nn[:,2:3] < -.3) & (mat in ('paving','lawn','soil','floor','water','gravel')), -Nn, Nn); far = np.linalg.norm(Pp[:, :2], axis=1) > 200
        if mat == 'water': a, g = np.ones(len(Pp)), np.zeros(len(Pp))
        elif two: a, g = np.ones(len(Pp)), np.zeros(len(Pp))
        else:
            # some generated surfaces are wound inside out: each connected surface votes for the side that sees more
            k = ~far; a, g = np.ones(len(Pp)), np.zeros(len(Pp)); a[k], g[k] = sky_vis(Pp[k]+Nn[k]*.03, Nn[k]); a2, g2 = a.copy(), g.copy(); a2[k], g2[k] = sky_vis(Pp[k]-Nn[k]*.03, -Nn[k])
            fl = (mat in ('white','stone','stone_cap','limestone','terracotta','iron')) & np.repeat((np.bincount(I_, (a2-a).reshape(-1,4).mean(1)*(np.linalg.norm(np.cross(Q[:,2]-Q[:,0], Q[:,3]-Q[:,1]), axis=1)+1e-9)) > 0)[I_], 4); a, g = np.where(fl, a2, a), np.where(fl, g2, g); Nn = np.where(fl[:,None], -Nn, Nn)
        E = np.zeros(len(Pp)) if mat in ('clear_glass','water') else lamps(Pp+Nn*(0 if two else .03), Nn, two)
        qp, bb = quant(Q.reshape(-1,3)); on = octn(Nn); uv = np.round(U.reshape(-1,2)*64) if two and mat != 'clear_glass' else np.zeros((len(Pp),2))
        key = np.concatenate([qp.astype(np.int32), on.astype(np.int32), uv.astype(np.int32)], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); inv = rank[inv]; first = first[order]
        n = np.bincount(inv); av = lambda x: np.bincount(inv, x)/n; col = np.stack([np.round(av(a)*255), np.round(av(g)*255), enc(av(E))], 1).astype(np.uint8)
        idx = inv.reshape(-1,4)[:, [0,1,2,0,2,3]].ravel(); idx = idx.astype(np.uint16 if len(first) < 65536 else np.uint32); nt += len(idx)//3
        d = dict(house=house, mat=mat, box=bb, pos=p.put(np.concatenate([qp[first], np.zeros((len(first),1), np.int16)], 1)), nor=p.put(np.concatenate([on[first], np.zeros((len(first),2), np.int8)], 1)), col=p.put(np.concatenate([col, np.zeros((len(first),1), np.uint8)], 1)), idx=p.put(idx))
        if uv.any(): d['uv'] = p.put(uv[first].astype(np.uint16))
        p.h['parts'].append(d)
    print('building triangles', nt, 'baked in %.0fs' % (time.time()-t0)); p.h['tris'] = nt; p.save('building')
    # lawn mask: R 255 where grass grows, G its height
    n = 1024; ext = 170.; g = (np.arange(n)+.5)/n*2*ext-ext; X, Y = np.meshgrid(g, g); O = np.stack([X.ravel(), Y.ravel(), np.full(n*n, 60.)], 1); D = np.tile([0,0,-1.], (n*n,1))
    lawn, rest = world(lambda m: m == 'lawn'), world(lambda m: m != 'lawn'); f = lambda s: s.run(O.astype(np.float32), D.astype(np.float32), query='DISTANCE'); a, b = f(lawn), f(rest); z = 60-a; m = (a < b-.004)
    Z = np.clip((z+2.4)/3.2, 0, 1); q = Pack(); q.h = dict(n=n, ext=ext, mask=q.put(np.stack([m*255, np.round(Z*255)], 1).astype(np.uint8))); q.save('lawn')

if 'plants' in want:
    groups = dict(court=['lily','lotus','reed','globe','box','pot','bush','hedge'], glass=['palm','fan','banana','fern','under','cycad','glass_'], trees=['weeping','conifer','tree'])
    inst = {}
    for o in S.c.objects:
        if o.type == 'MESH' and o.data.name in GEN and not o.data.name.startswith('turf'): inst.setdefault(o.data.name, []).append([*o.location, o.rotation_euler.z, o.scale.y])
    tot = 0
    for gname, pre in groups.items():
        p = Pack(); p.h['plants'] = []
        for name, L in inst.items():
            if next(g for g, q in groups.items() if any(name.startswith(x) for x in q)) != gname: continue
            gen, mats = GEN[name]; K, F = {}, {}
            for i, (V, fc, slot, t) in enumerate(gen.p):
                if i in getattr(gen, 'kites', ()): K.setdefault(slot, []).append((V.reshape(-1,4,3), t.reshape(-1,4)[:,0]))
                else: F.setdefault(slot, []).append((V[fc], t[fc]))
            allv = np.vstack([g[0] for g in gen.p]); h = float(allv[:,2].max()); rad = float(np.linalg.norm(allv-[0,0,h/2], axis=1).max()); I = np.array(L); C = I[:, :3]+np.array([0,0,1.])*(h*.6*I[:, 4])[:,None]
            up = np.tile([0,0,1.], (len(I),1)); a, g = sky_vis(C, up, 48); E = lamps(C, up, scalar=True); d = dict(name=name, h=h, r=rad, slots=[], inst=p.put(np.round(I, 4).astype(np.float32)), env=p.put(np.stack([np.round(a*255), np.round(g*255), enc(E), a*0], 1).astype(np.uint8))); n = 0
            for slot in sorted(set(K) | set(F)):
                s = dict(mat=mats[slot]); lo, hi = allv.min(0), allv.max(0); c, sc = (lo+hi)/2, np.maximum(hi-lo, 1e-6)/2; s['box'] = [*c.tolist(), *sc.tolist()]; qz = lambda P: np.round((P-c)/sc*32767).astype(np.int16)
                if slot in F: V = np.concatenate([x[0] for x in F[slot]]); T = np.concatenate([x[1] for x in F[slot]]); s['quads'] = p.put(np.clip(qz(V), -32767, 32767)); s['qt'] = p.put(np.clip(np.round(T*127), 0, 255).astype(np.uint8)); n += len(V)
                if slot in K:
                    V = np.concatenate([x[0] for x in K[slot]]); T = np.concatenate([x[1] for x in K[slot]]); o = np.random.default_rng(5).permutation(len(V)); V, T = V[o], T[o]; A = V[:,2]-V[:,0]; W = (V[:,1]-V[:,3])/2; ms = float(max(np.abs(A).max(), np.abs(W).max()))
                    s['ks'] = ms; s['k0'] = p.put(qz(V[:,0])); s['ka'] = p.put(np.round(np.concatenate([A, W], 1)/ms*127).astype(np.int8)); s['kt'] = p.put(np.clip(np.round(T*127), 0, 255).astype(np.uint8)); n += len(V)
                d['slots'].append(s)
            p.h['plants'].append(d); tot += n*2*len(I); print(f'  {name:10s} {n:6d} quads x {len(I)}')
        p.save('plants_'+gname)
    print('plant triangles in the full scene', tot)

if 'sky' in want:
    s = bpy.context.scene
    for o in list(s.objects): bpy.data.objects.remove(o)
    EL = [-12,-10,-8,-7,-6,-5,-4,-3,-2,-1,0,1,2,3,5,7,10,14,20,28,38,50,62,72]; w = bpy.data.worlds.new('lut'); s.world = w
    if not w.node_tree: w.use_nodes = True
    w.node_tree.nodes.clear(); n = scene.N(w.node_tree); sky = n('TexSky', sky_type='MULTIPLE_SCATTERING', sun_disc=False, sun_rotation=0.); n.t.links.new(n('Background', {'Color': sky.outputs[0]}).outputs[0], n('OutputWorld').inputs['Surface'])
    c = bpy.data.cameras.new('e'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; o = bpy.data.objects.new('e', c); o.rotation_euler = (pi/2, 0, 0); s.collection.objects.link(o); s.camera = o; scene.settings(128, 64, 4); s.cycles.use_denoising = False; s.render.image_settings.file_format = 'OPEN_EXR'; T = []
    for e in EL:
        sky.sun_elevation = math.radians(e); sky.aerosol_density = 1.1 if e > 10 else 1.6; sky.ozone_density = 1.4 if e < 0 else 1.; s.render.filepath = '/tmp/lut.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load('/tmp/lut.exr', check_existing=False); a = np.array(im.pixels[:]).reshape(64,128,4)[32:, :, :3]; T.append((a[:, 64:]+a[:, 63::-1])/2)
    p = Pack(); p.h = dict(el=EL, w=64, h=32, rgb=p.put(np.array(T).astype(np.float16))); p.save('sky')
