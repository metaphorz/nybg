"""Shaders. Roof glass is modelled as what it is in summer: thin glass under shading compound,
i.e. mostly diffuse/translucent with a clear fraction and a specular skin, varied pane by pane."""
import bpy
class N:
    def __init__(s, tree): s.t = tree
    def __call__(s, typ, _in=None, **kw):
        n = s.t.nodes.new('ShaderNode'+typ)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            k = n.inputs[k]
            if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, k)
            else: k.default_value = v
        return n
def new(name):
    m = bpy.data.materials.new(name); 
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); return m, N(m.node_tree)
def out(n, sh): n.t.links.new(sh, n('OutputMaterial').inputs['Surface'])
def ramp(n, fac, stops):
    r = n('ValToRGB', {'Fac': fac}); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1)
    return r.outputs[0]
def math_(n, op, a, b=0.): return n('Math', {0: a, 1: b}, operation=op).outputs[0]
def mixs(n, f, a, b): return n('MixShader', {0: f, 1: a, 2: b}).outputs[0]

def principled(name, col, rough=.5, noise=None, bump=0., **extra):
    m, n = new(name); c = (*col, 1); geo = n('NewGeometry').outputs['Position']; inp = {'Base Color': c, 'Roughness': rough, **extra}
    if noise:
        sc, dark = noise; t = n('TexNoise', {'Vector': geo, 'Scale': sc, 'Detail': 5.}).outputs[0]; inp['Base Color'] = ramp(n, t, [(.3, tuple(x*dark for x in col)), (.7, col)])
        if bump: inp['Normal'] = n('Bump', {'Height': t, 'Strength': bump, 'Distance': .02}).outputs[0]
    out(n, n('BsdfPrincipled', inp).outputs[0]); return m

def haze(n, sh):
    """Aerial perspective for the tree belt; strength and colour are set per shot through scene properties."""
    a = n('Attribute', attribute_type='VIEW_LAYER', attribute_name='haze_col'); d = n('Attribute', attribute_type='VIEW_LAYER', attribute_name='haze_len')
    f = math_(n, 'SUBTRACT', 1., math_(n, 'EXPONENT', math_(n, 'DIVIDE', math_(n, 'MULTIPLY', n('CameraData').outputs['View Distance'], -1.), math_(n, 'MAXIMUM', d.outputs['Fac'], 1.))))
    f = math_(n, 'MULTIPLY', f, n('LightPath').outputs['Is Camera Ray']); return mixs(n, f, sh, n('Emission', {'Color': a.outputs['Color'], 'Strength': 1.}).outputs[0])

def leaf(name, dark, light, trans=.35, rough=.45, hz=False, vary=.25):
    m, n = new(name); t = n('Attribute', attribute_name='tint').outputs['Fac']; o = n('ObjectInfo').outputs['Random']
    c = ramp(n, math_(n, 'MULTIPLY', t, math_(n, 'ADD', math_(n, 'MULTIPLY', o, vary), .845-vary/2)), [(.25, dark), (1., light)])
    d = n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .35}).outputs[0]
    tr = n('BsdfTranslucent', {'Color': n('Mix', {'Factor': .5, 'A': c, 'B': (light[0]*1.6, light[1]*1.7, light[2]*.8, 1)}, data_type='RGBA').outputs[2]}).outputs[0]
    s = mixs(n, trans, d, tr); out(n, haze(n, s) if hz else s); return m

def glass_roof(name, clear=.20, body=(.80,.90,.90)):
    m, n = new(name); uv = n('UVMap').outputs[0]; sep = n('SeparateXYZ', {0: uv}); u, v = sep.outputs[0], sep.outputs[1]
    cell = n('CombineXYZ', {0: math_(n, 'FLOOR', u), 1: math_(n, 'FLOOR', v)}).outputs[0]; wn = n('TexWhiteNoise', {'Vector': cell}, noise_dimensions='2D')
    r = wn.outputs['Value']; streak = n('TexNoise', {'Vector': n('Mapping', {'Vector': uv, 'Scale': (1.3, .12, 1)}).outputs[0], 'Scale': 2.2, 'Detail': 4.}).outputs[0]
    lap = math_(n, 'LESS_THAN', math_(n, 'FRACT', v), .07)       # the lapped edge of each pane
    k = math_(n, 'ADD', math_(n, 'MULTIPLY', r, .20), math_(n, 'MULTIPLY', streak, .70)); k = math_(n, 'ADD', k, .56)
    k = math_(n, 'SUBTRACT', k, math_(n, 'MULTIPLY', lap, .22)); col = n('Mix', {'Factor': wn.outputs['Color'], 'A': (*body, 1), 'B': (.88, .93, .94, 1)}, data_type='RGBA', factor_mode='UNIFORM').outputs[2]
    colv = n('VectorMath', {0: col, 1: k}, operation='MULTIPLY'); n.t.links.new(k, colv.inputs[1]); c = colv.outputs[0]
    bump = n('Bump', {'Height': n('TexNoise', {'Vector': cell, 'Scale': 3.1}).outputs[0], 'Strength': .04}).outputs[0]
    body_s = mixs(n, .34, n('BsdfDiffuse', {'Color': c}).outputs[0], n('BsdfTranslucent', {'Color': c}).outputs[0])
    s = mixs(n, math_(n, 'MULTIPLY', clear, math_(n, 'ADD', .4, math_(n, 'MULTIPLY', r, 1.2))), body_s, n('BsdfTransparent', {'Color': (.9, .97, .95, 1)}).outputs[0])
    fr = n('Fresnel', {'IOR': 1.5}).outputs[0]; s = mixs(n, math_(n, 'MINIMUM', fr, .75), s, n('BsdfGlossy', {'Roughness': .10, 'Normal': bump}).outputs[0]); out(n, s); return m

def glass_clear(name):
    m, n = new(name); fr = n('Fresnel', {'IOR': 1.65}).outputs[0]
    f = math_(n, 'MULTIPLY', fr, math_(n, 'SUBTRACT', 1., n('LightPath').outputs['Is Shadow Ray']))
    out(n, mixs(n, f, n('BsdfTransparent', {'Color': (.74, .81, .79, 1)}).outputs[0], n('BsdfGlossy', {'Roughness': .02}).outputs[0])); return m

def water():
    m, n = new('water'); p = n('NewGeometry').outputs['Position']; h = n('TexNoise', {'Vector': p, 'Scale': 1.4, 'Detail': 3.}).outputs[0]
    b = n('Bump', {'Height': h, 'Strength': .05, 'Distance': .12}).outputs[0]; d = n('BsdfDiffuse', {'Color': (.006, .012, .012, 1)}).outputs[0]
    fr = n('Fresnel', {'IOR': 1.4, 'Normal': b}).outputs[0]; out(n, mixs(n, fr, d, n('BsdfGlossy', {'Roughness': .015, 'Normal': b}).outputs[0])); return m

def paving():
    m, n = new('paving'); p = n('Mapping', {'Vector': n('NewGeometry').outputs['Position'], 'Rotation': (0, 0, .785)}).outputs[0]
    b = n('TexBrick', {'Vector': p, 'Color1': (.27, .255, .25, 1), 'Color2': (.20, .195, .20, 1), 'Mortar': (.09, .088, .085, 1), 'Scale': 1., 'Mortar Size': .006, 'Brick Width': .4, 'Row Height': .2})
    t = n('TexNoise', {'Vector': p, 'Scale': 9., 'Detail': 6.}).outputs[0]; c = n('Mix', {'Factor': .35, 'A': b.outputs[0], 'B': ramp(n, t, [(.3, (.12,.12,.12)), (.7, (.42,.40,.38))])}, data_type='RGBA').outputs[2]
    out(n, n('BsdfPrincipled', {'Base Color': c, 'Roughness': .8, 'Normal': n('Bump', {'Height': b.outputs['Fac'], 'Strength': .3, 'Distance': -.008}).outputs[0]}).outputs[0]); return m

def lawn():
    m, n = new('lawn'); p = n('NewGeometry').outputs['Position']; a = n('TexNoise', {'Vector': p, 'Scale': .16, 'Detail': 4.}).outputs[0]; b = n('TexNoise', {'Vector': p, 'Scale': 14., 'Detail': 6.}).outputs[0]
    f = math_(n, 'ADD', math_(n, 'MULTIPLY', a, .5), math_(n, 'MULTIPLY', b, .5)); c = ramp(n, f, [(.30, (.062, .122, .018)), (.52, (.088, .166, .025)), (.72, (.122, .208, .037))])
    out(n, haze(n, n('BsdfPrincipled', {'Base Color': c, 'Roughness': .8, 'Specular IOR Level': .2, 'Normal': n('Bump', {'Height': b, 'Strength': .7, 'Distance': .05}).outputs[0]}).outputs[0])); return m

def petal(name, base, tip, trans=.4):
    m, n = new(name); c = ramp(n, n('Attribute', attribute_name='tint').outputs['Fac'], [(.25, base), (.95, tip)])
    out(n, mixs(n, trans, n('BsdfPrincipled', {'Base Color': c, 'Roughness': .5}).outputs[0], n('BsdfTranslucent', {'Color': c}).outputs[0])); return m

def make_all():
    M = dict(white=principled('white', (.80,.82,.81), .42, (1.2,.93)), stone=principled('stone', (.50,.44,.37), .85, (3.,.72), .4), limestone=principled('limestone', (.66,.62,.56), .85, (3.,.80), .3), gravel=principled('gravel', (.47,.41,.34), .95, (7.,.80), .4), stone_cap=principled('stone_cap', (.62,.57,.51), .7, (6.,.86), .2),
        iron=principled('iron', (.13,.14,.14), .5), terracotta=principled('terracotta', (.45,.17,.085), .75, (4.,.75)), soil=principled('soil', (.045,.032,.024), .95, (5.,.6), .6),
        granite=principled('granite', (.56,.47,.41), .6, (22.,.78), .1), floor=principled('floor', (.33,.30,.27), .8, (3.,.8)),
        roof_glass=glass_roof('roof_glass', .035), dome_glass=glass_roof('dome_glass', .03, (.86,.92,.92)), frost_glass=glass_roof('frost_glass', .07, (.80,.92,.88)), clear_glass=glass_clear('clear_glass'), water=water(), paving=paving(), lawn=lawn(),
        bark=principled('bark', (.10,.075,.055), .9, (6.,.5), .5), leaf=leaf('leaf', (.016,.045,.008), (.115,.225,.034), hz=True), leaf2=leaf('leaf2', (.024,.062,.010), (.165,.275,.042), hz=True), needle=leaf('needle', (.010,.028,.015), (.055,.115,.050), .15, hz=True),
        hedge=leaf('hedge', (.018,.050,.008), (.115,.235,.028), vary=.03), tropic=leaf('tropic', (.022,.075,.012), (.145,.33,.050), .4, .3), pad=leaf('pad', (.055,.135,.022), (.23,.40,.060), .25, .3), lotus=leaf('lotus', (.045,.125,.035), (.18,.36,.090), .35, .4), reed=leaf('reed', (.030,.085,.013), (.17,.32,.045), .35), turf=leaf('turf', (.064,.135,.020), (.165,.285,.044), .35, .6),
        purple=leaf('purple', (.035,.008,.025), (.16,.035,.10), .3), agave=leaf('agave', (.05,.09,.06), (.25,.36,.24), .15),
        cactus=leaf('cactus', (.030,.075,.030), (.21,.36,.15), .04, .55, vary=.12), trunk=leaf('trunk', (.10,.095,.085), (.30,.285,.26), 0., .8, vary=.08),
        petal_white=petal('petal_white', (.85,.83,.60), (.92,.92,.88)), petal_pink=petal('petal_pink', (.90,.74,.70), (.80,.17,.34)), petal_yellow=petal('petal_yellow', (.85,.55,.05), (.95,.75,.12)), petal_red=petal('petal_red', (.6,.05,.08), (.8,.1,.14)), stamen=principled('stamen', (.85,.55,.05), .6))
    return M
