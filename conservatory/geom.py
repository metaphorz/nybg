"""Small numpy mesh toolkit. All modelling is done in FEET in the building's local
frame (+x = toward the east lawn, +y = along the range, dome centre at the origin)
and converted to metres when the Blender mesh is written."""
import numpy as np, math
FT = 0.3048
Z = np.array([0., 0., 1.])

def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-9, 1, n)

def bezier(p0, p1, p2, n):
    t = np.linspace(0, 1, n + 1)[:, None]
    p0, p1, p2 = map(lambda p: np.asarray(p, float), (p0, p1, p2))
    return (1-t)**2*p0 + 2*t*(1-t)*p1 + t*t*p2

class Builder:
    """Collects quads per material, then writes one Blender object per material."""
    def __init__(self, name): self.name, self.parts = name, {}
    def quads(self, mat, V, F, uv=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, int).reshape(-1, 4)
        uv = np.zeros((len(F), 4, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 4, 2)
        self.parts.setdefault(mat, []).append((V, F, uv))
    # --- primitives -------------------------------------------------------
    def sweep(self, mat, pts, normals, w, h, off=0.0):
        """Rectangular section (w across, h along the normal) swept along a polyline."""
        P = np.asarray(pts, float); N = unit(np.broadcast_to(np.asarray(normals, float), P.shape))
        T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, N)); N = unit(np.cross(S, T))
        c = [P + N*off - S*w/2, P + N*off + S*w/2, P + N*(off+h) + S*w/2, P + N*(off+h) - S*w/2]
        V = np.stack(c, 1).reshape(-1, 3); n = len(P); i = np.arange(n-1)[:, None]*4
        F = np.concatenate([np.hstack([i+a, i+b, i+4+b, i+4+a]) for a, b in ((0,1),(1,2),(2,3),(3,0))])
        e = (n-1)*4; F = np.vstack([F, [[3,2,1,0]], [[e, e+1, e+2, e+3]]])
        self.quads(mat, V, F)
    def beam(self, mat, a, b, w, h, up=Z, off=None):
        self.sweep(mat, [a, b], up, w, h, -h/2 if off is None else off)
    def box(self, mat, lo, hi):
        x0,y0,z0 = lo; x1,y1,z1 = hi
        V = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        self.quads(mat, V, [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def lathe(self, mat, prof, c=(0,0,0), n=16, a0=0., a1=2*math.pi, uv=None):
        """prof = [(r, z)...] revolved about the vertical axis through c."""
        R = np.asarray(prof, float); a = np.linspace(a0, a1, n+1)
        V = np.stack([np.outer(np.cos(a), R[:,0])+c[0], np.outer(np.sin(a), R[:,0])+c[1],
                      np.tile(R[:,1]+c[2], (n+1,1))], -1).reshape(-1,3)
        m = len(R); i, j = np.meshgrid(np.arange(n), np.arange(m-1), indexing='ij'); k = (i*m+j).ravel()
        F = np.stack([k, k+m, k+m+1, k+1], 1)
        self.quads(mat, V, F)
    def tube(self, mat, pts, r, n=6):
        P = np.asarray(pts, float); T = unit(np.gradient(P, axis=0))
        ref = np.where(np.abs(T[:, 2:3]) > .9, [[1., 0, 0]], [[0, 0, 1.]])
        A = unit(np.cross(T, ref)); B = np.cross(T, A); a = np.linspace(0, 2*math.pi, n, endpoint=False)
        r = np.broadcast_to(np.asarray(r, float), (len(P),))[:, None, None]
        V = (P[:,None] + r*(np.cos(a)[None,:,None]*A[:,None] + np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3)
        i, j = np.meshgrid(np.arange(len(P)-1), np.arange(n), indexing='ij'); j2 = (j+1) % n
        self.quads(mat, V, np.stack([i*n+j, i*n+j2, (i+1)*n+j2, (i+1)*n+j], -1).reshape(-1,4))
    def grid(self, mat, S, uv=None):
        """Surface from an (m, n, 3) array of points."""
        m, n = S.shape[:2]; i, j = np.meshgrid(np.arange(m-1), np.arange(n-1), indexing='ij'); k = (i*n+j).ravel()
        F = np.stack([k, k+n, k+n+1, k+1], 1)
        self.quads(mat, S.reshape(-1,3), F, None if uv is None else uv.reshape(-1,2)[F])
    # --- output -----------------------------------------------------------
    def write(self, mats, coll, smooth=()):
        import bpy; out = []
        for mat, parts in self.parts.items():
            V, F, U, o = [], [], [], 0
            for v, f, u in parts: V.append(v); F.append(f+o); U.append(u); o += len(v)
            V = np.vstack(V)*FT; F = np.vstack(F); U = np.vstack(U).reshape(-1,2)
            me = make_mesh(f'{self.name} · {mat}', V, F, U)
            me.materials.append(mats[mat])
            if mat in ('white','granite','terracotta','stone_cap','iron'): me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(32))
            ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob); out.append(ob)
        return out

def make_mesh(name, V, F, U=None, col=None):
    """Fast mesh creation; V in metres."""
    import bpy
    me = bpy.data.meshes.new(name); n = len(F)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
    me.loops.add(n*4); me.loops.foreach_set('vertex_index', np.asarray(F, np.int32).ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n*4, 4, dtype=np.int32))
    if U is not None:
        me.uv_layers.new(name='UVMap'); me.uv_layers[0].data.foreach_set('uv', np.asarray(U, np.float32).ravel())
    if col is not None:
        a = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.asarray(col, np.float32).ravel())
    me.update(calc_edges=True); me.validate()
    return me
