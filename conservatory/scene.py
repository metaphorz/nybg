import bpy, math, numpy as np
from mathutils import Vector
from . import building, landscape, materials, sun as solar
from .geom import FT
from .materials import N, math_, ramp

def create():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = 'METRIC'
    M = materials.make_all(); c = bpy.data.collections.new('Conservatory'); g = bpy.data.collections.new('Garden'); l = bpy.data.collections.new('Lamps under glass')
    for k in (c, g, l): s.collection.children.link(k)
    for b in building.build():
        k = bpy.data.collections.new(b.name); c.children.link(k); b.write(M, k)
    S = landscape.build(g, M)
    def lamp(x, y, z, w, r=.5):
        d = bpy.data.lights.new('lamp', 'POINT'); d.energy = w; d['base'] = w; d.shadow_soft_size = r; d.color = (1., .56, .23); o = bpy.data.objects.new('lamp', d); o.location = (x*FT, y*FT, z*FT); o.visible_glossy = False; o.visible_camera = False; l.objects.link(o)
    for a in range(8): lamp(27*math.cos(a*math.pi/4+.39), 27*math.sin(a*math.pi/4+.39), 13, 900)
    lamp(0, 0, 36, 3000, .8); lamp(0, 0, 59, 1100); lamp(0, 0, 80, 60, .2)
    for sy in (-1, 1):
        for y in (62, 90, 118, 146): lamp(0, sy*y, 14, 620)
        for x in (-104, -80, -56): lamp(x, sy*208, 14, 560)
        for x, y in ((0,209),(26,209),(-26,209),(0,235),(0,183)): lamp(x, sy*y, 20 if x or y != 209 else 33, 900)
        for y in (104, 130, 156): lamp(-143, sy*y, 14, 720)
        lamp(-143, sy*209, 15, 1500); lamp(-143, sy*209, 26, 150)
    for x, y in landscape.LAMPS: lamp(x, y, 9.6, 42, .12)
    lamp(-82, 244, 12.2, 160)                                 # service block rooflight
    return S

def sun_colour(el):
    """Direct beam: rough clear-sky extinction with air mass, normalised to a white noon."""
    am = 1/(math.sin(math.radians(max(el,.1)))+.15*(max(el,.1)+3.885)**-1.253); t = np.exp(-np.array([.072,.135,.285])*am); return t/np.exp(-np.array([.072,.135,.285])*1.05)

LOOK = {  # sky gain (balances the sky texture against the 4.6 W/m2 sun), clouds: cover, colour, radiance; exposure (EV); haze colour and length (m); sun gain
 1: dict(sky=1.0, cov=.52, cl=(.80,.36,.34), cs=.10, ev=3.35, hz=(.014,.024,.050), hl=620, sg=0),
 2: dict(sky=.20, cov=.50, cl=(1.,.50,.38), cs=.75, ev=1.05, hz=(.17,.13,.11), hl=620, sg=2.1),
 3: dict(sky=.17, cov=.47, cl=(1.,.97,.92), cs=1.9, ev=.30, hz=(.36,.42,.48), hl=1500, sg=1.45),
 4: dict(sky=.17, cov=.47, cl=(1.,.99,.97), cs=1.6, ev=.50, hz=(.36,.45,.56), hl=1700, sg=1.45),
 5: dict(sky=.17, cov=.45, cl=(1.,1.,1.), cs=2., ev=.20, hz=(.36,.46,.60), hl=2600, sg=1.45),
 6: dict(sky=.20, cov=.45, cl=(1.,1.,1.), cs=2., ev=1.6, hz=(.6,.7,.8), hl=9e9, sg=1.1),
 7: dict(sky=.17, cov=.50, cl=(1.,.93,.80), cs=1.7, ev=.60, hz=(.42,.42,.38), hl=1500, sg=1.45),
 8: dict(sky=.20, cov=.56, cl=(1.,.52,.34), cs=.62, ev=1.1, hz=(.21,.15,.14), hl=700, sg=2.7),
 9: dict(sky=1.4, cov=.48, cl=(.34,.36,.62), cs=.010, ev=3.5, hz=(.004,.009,.026), hl=600, sg=0)}

def light(shot, doy):
    s = bpy.context.scene; el, az = solar.sun(doy, shot['time']); d = Vector(solar.local_dir(el, az)); k = LOOK[shot['id']]
    for o in list(s.objects):
        if o.name.startswith(('Sun','Camera')): bpy.data.objects.remove(o)
    if el > -.3 and k['sg']:
        L = bpy.data.lights.new('Sun', 'SUN'); c = sun_colour(el)*k['sg']; m = max(c); L.color = tuple(c/m); L.energy = 4.6*m; L.angle = math.radians(.6 if el > 8 else 1.2)
        o = bpy.data.objects.new('Sun', L); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o)
    for o in s.objects:
        if o.type == 'LIGHT' and 'base' in o.data: o.data.energy = o.data['base']*shot['glow']*.36; o.hide_render = shot['glow'] == 0
    w = bpy.data.worlds.new('Sky'); s.world = w
    if not w.node_tree: w.use_nodes = True
    w.node_tree.nodes.clear(); n = N(w.node_tree)
    sky = n('TexSky', sky_type='MULTIPLE_SCATTERING', sun_disc=False, sun_elevation=math.radians(el), sun_rotation=math.atan2(d.x, d.y), aerosol_density=1.1 if el > 10 else 1.6, ozone_density=1.4 if el < 0 else 1.)
    v = n('NewGeometry').outputs['Incoming']; v = n('VectorMath', {0: v}, operation='SCALE'); v.inputs['Scale'].default_value = -1; v = v.outputs[0]
    z = n('SeparateXYZ', {0: v}).outputs[2]; h = math_(n, 'ADD', math_(n, 'MAXIMUM', z, 0.), .10); pl = n('VectorMath', {0: v}, operation='SCALE'); n.t.links.new(math_(n, 'DIVIDE', 1., h), pl.inputs['Scale'])
    p = n('Mapping', {'Vector': pl.outputs[0], 'Rotation': (0,0,.6), 'Scale': (.55,1.35,0.), 'Location': (shot['id']*3.7, 1.3, 0)}).outputs[0]
    t1 = n('TexNoise', {'Vector': p, 'Scale': .62, 'Detail': 9., 'Roughness': .58, 'Distortion': .55}).outputs[0]
    cov = k['cov']; f = ramp(n, t1, [(1-cov-.02, (0,0,0)), (min(.99, 1-cov+.17), (1,1,1))]); f = math_(n, 'MULTIPLY', f, n('MapRange', {0: z, 1: .0, 2: .16, 3: .15, 4: .88}).outputs[0])
    # clouds pick up the beam colour toward the sun
    dot = n('VectorMath', {0: v, 1: tuple(d)}, operation='DOT_PRODUCT').outputs['Value']; tw = math_(n, 'POWER', math_(n, 'MAXIMUM', dot, 0.), 3.)
    cs = math_(n, 'MULTIPLY', math_(n, 'ADD', math_(n, 'MULTIPLY', tw, .9), .55), k['cs']); skyb = n('Background', {'Color': sky.outputs[0], 'Strength': k['sky']}).outputs[0]; clb = n('Background', {'Color': (*k['cl'], 1), 'Strength': cs}).outputs[0]
    sh = n('MixShader', {0: f, 1: skyb, 2: clb}).outputs[0]
    if el < -5:                                                     # first stars
        st = n('TexVoronoi', {'Vector': v, 'Scale': 95.}).outputs['Distance']; st = math_(n, 'MULTIPLY', math_(n, 'LESS_THAN', st, .032), n('LightPath').outputs['Is Camera Ray']); st = math_(n, 'MULTIPLY', st, math_(n, 'MULTIPLY', math_(n, 'SUBTRACT', 1., f), .16)); sh = n('AddShader', {0: sh, 1: n('Emission' if False else 'Background', {'Color': (.8,.88,1,1), 'Strength': st}).outputs[0]}).outputs[0]
    n.t.links.new(sh, n('OutputWorld').inputs['Surface'])
    vl = s.view_layers[0]; vl['haze_col'] = list(k['hz']); vl['haze_len'] = float(k['hl'])
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Punchy'; s.view_settings.exposure = k['ev']
    return el, az

def camera(shot):
    s = bpy.context.scene; c = bpy.data.cameras.new('Camera'); c.lens = shot['lens']; c.clip_end = 4000; c.clip_start = .05
    o = bpy.data.objects.new('Camera', c); a, t = Vector(shot['cam'])*FT, Vector(shot['tgt'])*FT; o.location = a
    e = t-a
    if shot['id'] in (5, 6): o.rotation_euler = e.to_track_quat('-Z', 'Y').to_euler()
    else:                                                          # keep verticals vertical: level camera with lens shift
        dist = math.hypot(e.x, e.y); lv = Vector((e.x, e.y, 0)); o.rotation_euler = lv.to_track_quat('-Z', 'Y').to_euler(); c.shift_y = (e.z/dist)*c.lens/c.sensor_width
    s.collection.objects.link(o); s.camera = o; return o

def device(want='auto'):
    """Pick the fastest renderer present: OptiX or CUDA (NVIDIA, Colab), Metal (Mac), HIP, oneAPI, else the CPU. Returns its name."""
    s = bpy.context.scene; s.cycles.device = 'CPU'
    if want == 'cpu': return 'CPU'
    p = bpy.context.preferences.addons['cycles'].preferences; kinds = [k[0] for k in p.get_device_types(bpy.context)]
    for k in ('OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI'):
        if k not in kinds: continue
        try: p.compute_device_type = k; p.refresh_devices()
        except Exception: continue
        d = [x for x in p.devices if x.type == k]
        if not d: continue
        for x in p.devices: x.use = x.type == k
        s.cycles.device = 'GPU'; s.cycles.denoising_use_gpu = True; return f'{k}: '+', '.join(x.name for x in d)
    if want == 'gpu': raise SystemExit('No graphics card that Blender can use was found.')
    return 'CPU'

def settings(w, h, spp, thr=.03):
    s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
    c.max_bounces = 10; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4.; c.use_light_tree = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; r.use_persistent_data = True; r.film_transparent = False
