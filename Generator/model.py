"""Builds Blender/Kagami-8849.blend from Park.bytes, the same file that Unity reads.
blender --background --factory-startup --python-exit-code 1 --python model.py"""
import json, struct, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
ROOT = Path(__file__).resolve().parent.parent; TEX = ROOT / 'Unity/Assets/Kagami/Textures'; OUT = ROOT / 'Blender/Kagami-8849.blend'
raw = (ROOT / 'Unity/Assets/Kagami/Editor/Park.bytes').read_bytes(); assert raw[:4] == b'KAG2'; n = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + n]); B = 8 + n
bpy.ops.wm.read_factory_settings(use_empty=True); D = bpy.data; scene = bpy.context.scene; scene.name = 'KAGAMI 8849'
scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1.
NAMES = ['01 Trail', '02 Ground', '03 Massif', '04 Water', '05 Stations', '06 Map overlay', '07 Bridges and places', '08 Planting', '09 Cameras and light', '90 Invisible guards']
COL = {}
for k in NAMES: COL[k[:2]] = c = D.collections.new(k); scene.collection.children.link(c)
OBJ = lambda v: (v[0], v[2], v[1])                                          # Unity (x, y, z) -> Blender (x, z, y)
SKIP = {'halo', 'snowfall', 'bird'}                                         # drawn by motion in the shader: nothing to see at rest

# ---- materials
pics = {}
def pic(name, data=False):
    if name not in pics: i = pics[name] = D.images.load(str(TEX / f'{name}.png')); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; i.filepath = '//../Unity/Assets/Kagami/Textures/' + name + '.png'
    return pics[name]
class Net:
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.t.nodes.clear(); s.x = 0
    def __call__(s, kind, _in=None, **kw):
        q = s.t.nodes.new(kind); s.x += 180; q.location = (s.x, -60 * (s.x // 180 % 5))
        for k, v in kw.items(): setattr(q, k, v)
        for k, v in (_in or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, q.inputs[k])
            else: q.inputs[k].default_value = v
        return q
    def mul(s, a, b): return s('ShaderNodeMix', {6: a, 7: b, 0: 1.}, data_type='RGBA', blend_type='MULTIPLY').outputs[2]
    def math(s, op, *a): return s('ShaderNodeMath', dict(enumerate(a)), operation=op).outputs[0]
    def tex(s, name, vec, data=False, **kw): q = s('ShaderNodeTexImage', {0: vec}, **kw); q.image = pic(name, data); return q
def lin(c): return tuple(((q + .055) / 1.055) ** 2.4 if q > .04045 else q / 12.92 for q in c) + (1.,)
def material(name):
    d = H['mats'][name]; m = D.materials.new('KAG ' + name); m.diffuse_color = (*lin(d['tint'])[:3], 1); N = Net(m); kind = d['kind']; out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled'); N.t.links.new(bs.outputs[0], out.inputs[0]); L = N.t.links.new
    col = N('ShaderNodeVertexColor', layer_name='Col'); uv = N('ShaderNodeUVMap', uv_map='UV').outputs[0]; base = col.outputs[0]; alpha = col.outputs[1]; m.use_backface_culling = not d['two']; bs.inputs['Roughness'].default_value = d['rough']; bs.inputs['Metallic'].default_value = d['metal']
    tint = N('ShaderNodeAttribute', attribute_name='tint', attribute_type='INSTANCER').outputs[2]; pos = N('ShaderNodeNewGeometry').outputs[0]
    scale = lambda k: N('ShaderNodeVectorMath', {0: uv, 1: (k, k, k)}, operation='MULTIPLY').outputs[0]; world = lambda k: N('ShaderNodeVectorMath', {0: pos, 1: (k, k, k)}, operation='MULTIPLY').outputs[0]
    def normal(name_, vec, k): L(N('ShaderNodeNormalMap', {0: k, 1: N.tex(name_, vec, True).outputs[0]}, uv_map='UV').outputs[0], bs.inputs['Normal'])
    def clear(a): m.surface_render_method = 'BLENDED'; (L(a, bs.inputs['Alpha']) if isinstance(a, bpy.types.NodeSocket) else setattr(bs.inputs['Alpha'], 'default_value', a))
    def shine(c, k): L(c, bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = k
    if kind in ('terrain', 'massif'):
        if kind == 'massif':
            u = N('ShaderNodeVectorMath', {0: pos, 1: (6000, 6800, 0)}, operation='ADD').outputs[0]; u = N('ShaderNodeVectorMath', {0: u, 1: (1 / 12000, 1 / 13800, 0)}, operation='MULTIPLY').outputs[0]; base = N.tex('macro', u, extension='EXTEND').outputs[0]; soft = .5
            g = N('ShaderNodeSeparateColor', {0: N.tex('macro_n', u, True, extension='EXTEND').outputs[0]}); a, b = (N.math('SUBTRACT', N.math('MULTIPLY', g.outputs[k], 2.), 1.) for k in (0, 1)); up = N.math('SQRT', N.math('MAXIMUM', N.math('SUBTRACT', 1., N.math('ADD', N.math('MULTIPLY', a, a), N.math('MULTIPLY', b, b))), .02)); L(N('ShaderNodeCombineXYZ', {0: a, 1: b, 2: up}).outputs[0], bs.inputs['Normal'])
        t = N('ShaderNodeSeparateColor', {0: N.tex('detail', world(.23 if kind == 'terrain' else .021), True, projection='BOX', projection_blend=.3).outputs[0]})
        if kind == 'terrain': rock = N.math('MAXIMUM', N.math('SUBTRACT', 1., N.math('MULTIPLY', alpha, 2.)), 0.); snow = N.math('MAXIMUM', N.math('SUBTRACT', N.math('MULTIPLY', alpha, 2.), 1.), 0.); soil = N.math('SUBTRACT', N.math('SUBTRACT', 1., rock), snow); v = N.math('ADD', N.math('ADD', N.math('MULTIPLY', t.outputs[0], rock), N.math('MULTIPLY', t.outputs[1], soil)), N.math('MULTIPLY', t.outputs[2], snow)); amount = N.math('SUBTRACT', 1.1, snow)
        else: v, amount = t.outputs[0], .5
        base = N('ShaderNodeVectorMath', {0: base, 3: N.math('ADD', 1., N.math('MULTIPLY', N.math('SUBTRACT', v, .5), amount))}, operation='SCALE').outputs[0]
        if kind == 'terrain': base = N('ShaderNodeVectorMath', {0: base, 3: N.math('ADD', tint, N.math('LESS_THAN', tint, .01))}, operation='SCALE').outputs[0]; L(N('ShaderNodeBump', {'Strength': .35, 'Distance': .1, 'Height': v}).outputs[0], bs.inputs['Normal'])
    elif kind == 'far': pass
    elif kind == 'leaf': t = N.tex(d['tex'], uv, extension='EXTEND'); base = N('ShaderNodeVectorMath', {0: N.mul(t.outputs[0], base), 3: tint}, operation='SCALE').outputs[0]; L(N.math('GREATER_THAN', t.outputs[1], d['cut']), bs.inputs['Alpha'])
    elif kind == 'sign':
        t = N.tex('signs', uv, extension='EXTEND').outputs[0]; base = N.mul(t, base); d['glow'] and shine(base, d['glow'] * .55); d['blend'] and clear(alpha)
    elif kind == 'glow': shine(base, d['glow'])
    elif kind in ('flame', 'star'): shine(base if kind == 'star' else N('ShaderNodeRGB').outputs[0], 6.); kind == 'flame' and setattr(N.t.nodes[-1].outputs[0], 'default_value', (1., .28, .03, 1)); clear(N('ShaderNodeSeparateColor', {0: N.tex('cloud', uv, True).outputs[0]}).outputs[0] if kind == 'flame' else 1.)
    elif kind in ('beam', 'band'): shine(base, .8); clear(N.math('MULTIPLY', alpha, .12 if kind == 'beam' else .5))
    elif kind == 'lake': base = N('ShaderNodeRGB').outputs[0]; N.t.nodes[-1].outputs[0].default_value = (.008, .07, .08, 1); L(N('ShaderNodeBump', {'Strength': .06, 'Distance': .3, 'Height': N.tex('water_n', world(.05), True, projection='BOX').outputs[0]}).outputs[0], bs.inputs['Normal']); clear(.93)
    elif kind in ('stream', 'fall'): base = N('ShaderNodeRGB').outputs[0]; N.t.nodes[-1].outputs[0].default_value = (.35, .55, .60, 1) if kind == 'stream' else (.86, .93, .96, 1); t = N('ShaderNodeSeparateColor', {0: N.tex(d['tex'], uv, True).outputs[0]}); clear(N.math('MULTIPLY', alpha, .75) if kind == 'stream' else N.math('MULTIPLY', alpha, N.math('ADD', t.outputs[0], .15)))
    elif kind in ('mist', 'cloud'): base = N('ShaderNodeRGB').outputs[0]; N.t.nodes[-1].outputs[0].default_value = (.9, .92, .95, 1); clear(N.math('MULTIPLY', alpha, .3 if kind == 'mist' else .9)); kind == 'cloud' and shine(base, .42)
    elif kind in ('ice', 'core'):
        u = scale(d['tile']); t = N.tex('ice', u, True).outputs[0]; g = N('ShaderNodeSeparateColor', {0: t}).outputs[0]; r = N('ShaderNodeValToRGB', {0: g}); r.color_ramp.elements[0].color = (.035, .16, .235, 1); r.color_ramp.elements[1].color = (.42, .66, .74, 1); base = N.mul(r.outputs[0], base); shine(base, .22); normal('ice_n', u, .5); kind == 'core' and clear(.45)
    elif kind == 'mirror': base = N('ShaderNodeRGB').outputs[0]; N.t.nodes[-1].outputs[0].default_value = (.93, .95, .96, 1)
    elif kind == 'glass': clear(.35)
    else:
        if d['tex']: base = N.mul(N.tex(d['tex'], scale(d['tile'])).outputs[0], base)
        base = N.mul(base, lin(d['tint'])); d['nrm'] and normal(d['nrm'], scale(d['tile']), d['bump'])
    L(base, bs.inputs['Base Color']); return m
mats = {}
def mat(k):
    if k not in mats: mats[k] = material(k)
    return mats[k]

# ---- meshes
def arr(t, o, c): return np.frombuffer(raw, t, c, B + o)
made = {}
def mesh(name, guards=False):
    key = name + ('|g' if guards else '')
    if key in made: return made[key]
    q = Q[name]; c = q['count']; v = (arr('<u2', q['pos'], c * 4).reshape(-1, 4)[:, :3] * np.array(q['sc']) + np.array(q['lo'])) if q['quant'] else arr('<f4', q['pos'], c * 3).reshape(-1, 3)
    subs = [s for s in q['sub'] if (s['mat'] == 'none') == guards and s['mat'] not in SKIP]
    if not subs: made[key] = None; return None
    t = [arr('<u4' if q['wide'] else '<u2', s['first'], s['count']).astype(np.int32).reshape(-1, 3) for s in subs]; mi = np.repeat(np.arange(len(subs)), [len(a) for a in t]); t = np.concatenate(t); used = np.unique(t); back = np.zeros(c, np.int32); back[used] = np.arange(len(used)); t = back[t]
    good = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); t, mi = t[good][:, [0, 2, 1]], mi[good]
    m = D.meshes.new(key); m.vertices.add(len(used)); m.vertices.foreach_set('co', v[used][:, [0, 2, 1]].astype('f').ravel()); m.loops.add(t.size); m.loops.foreach_set('vertex_index', t.ravel()); m.polygons.add(len(t)); m.polygons.foreach_set('loop_start', np.arange(len(t), dtype=np.int32) * 3); m.polygons.foreach_set('material_index', mi.astype(np.int32)); m.update(calc_edges=True)
    if not guards:
        [m.materials.append(mat(s['mat'])) for s in subs]; uv = m.uv_layers.new(name='UV'); u = arr('<f4', q['uv'], c * 2).reshape(-1, 2) if q['uv'] >= 0 else np.zeros((c, 2), 'f'); uv.data.foreach_set('uv', u[used][t].ravel())
        a = m.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); k = arr('u1', q['col'], c * 4).reshape(-1, 4) if q['col'] >= 0 else np.full((c, 4), 255, 'u1'); a.data.foreach_set('color_srgb', (k[used] / 255).astype('f').ravel())
        nn = arr('i1', q['nrm'], c * 4).reshape(-1, 4)[used][:, [0, 2, 1]] / 127.; nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-6)[:, None]; m.normals_split_custom_set_from_vertices(nn.astype('f'))
    assert not m.validate(verbose=False), name
    made[key] = m; return m
Q = {q['name']: q for q in H['meshes']}

# ---- objects
def place(o, x): o.location = OBJ(x['pos']); o.rotation_mode = 'QUATERNION'; r = x['rot']; o.rotation_quaternion = (r[3], -r[0], -r[2], -r[1]); o.scale = (x['scale'][0], x['scale'][2], x['scale'][1])
home = {'Trail': '01', 'Ground': '02', 'Massif': '03', 'Water': '04', 'Guards': '90', 'Melt': '04'}; objs, tops, places = [], [], []
for x in H['nodes']:
    p = x['parent']; top = tops[p] if p >= 0 else x['name']; tops.append(top); c = COL[home.get(top, '05' if top.startswith('CP') else '07')]; me = mesh(x['mesh']) if x['mesh'] else None; o = D.objects.new(x['name'] if p < 0 else f"{top} {x['name']}", me); c.objects.link(o); place(o, x); objs.append(o)
    if p >= 0: o.parent = objs[p]
    if me is None: o.empty_display_size = 3. if p < 0 and top.startswith('CP') else .15; o.empty_display_type = 'SINGLE_ARROW' if p < 0 else 'PLAIN_AXES'
    if me and any(q.name[4:] in ('cloudsea', 'mist', 'steam', 'beam', 'fall', 'lake', 'stream') for q in me.materials): o.visible_shadow = o.visible_diffuse = False      # thin sheets: the air stays lit below them
    if x['off']: o.hide_viewport = o.hide_render = True
    if x['mesh'] and (g := mesh(x['mesh'], True)): w = D.objects.new(o.name + ' guard', g); COL['90'].objects.link(w); w.parent = o; w.display_type = 'WIRE'; w.hide_render = True
names = [q for q in H.get('names', [])]
for k in range(33):
    if k < len(names): objs[[x['name'] for x in H['nodes']].index('CP%02d' % k)]['name_ja'] = str(names[k])

# ---- planting: points that carry one matrix each, instanced by geometry nodes
lib = D.collections.new('Plant library'); part = []
for k, p in enumerate(H['protos']): c = D.collections.new('%02d %s' % (k, p)); o = D.objects.new('lib ' + p, mesh('lib/' + p)); c.objects.link(o); lib.children.link(c); part.append(c)
def scatter(proto):
    g = D.node_groups.new('Plant ' + H['protos'][proto], 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); a = g.nodes.new('NodeGroupInput'); z = g.nodes.new('NodeGroupOutput'); i = g.nodes.new('GeometryNodeInstanceOnPoints'); c = g.nodes.new('GeometryNodeCollectionInfo'); c.inputs[0].default_value = part[proto]; f = g.nodes.new('GeometryNodeInputNamedAttribute'); f.data_type = 'FLOAT4X4'; f.inputs[0].default_value = 'xf'; s = g.nodes.new('GeometryNodeSetInstanceTransform')
    for q, (x, y) in zip((a, c, i, f, s, z), ((0, 0), (0, -200), (220, 0), (220, -260), (440, 0), (660, 0))): q.location = (x, y)
    L = g.links.new; L(a.outputs[0], i.inputs['Points']); L(c.outputs[0], i.inputs['Instance']); L(i.outputs[0], s.inputs[0]); L([q for q in f.outputs if q.enabled][0], s.inputs['Transform']); L(s.outputs[0], z.inputs[0]); return g
groups = {}; REC = np.dtype([('p', '<f4', 3), ('q', '<i2', 4), ('s', '<f4', 3), ('id', 'u1'), ('t', 'u1'), ('sh', '<i2')]); assert REC.itemsize == 36
for lot, tag in zip(H['inst'], ('near', 'far')):
    r = np.frombuffer(raw, REC, lot['count'], B + lot['at']); q = r['q'] / 32767.; q /= np.linalg.norm(q, axis=1)[:, None]; x, y, z, w = -q[:, 0], -q[:, 2], -q[:, 1], q[:, 3]; s = r['s'][:, [0, 2, 1]].astype(float); sh = r['sh'] / 8192.
    A = np.zeros((len(r), 4, 4)); A[:, 0, 0] = 1 - 2 * (y * y + z * z); A[:, 0, 1] = 2 * (x * y - z * w); A[:, 0, 2] = 2 * (x * z + y * w); A[:, 1, 0] = 2 * (x * y + z * w); A[:, 1, 1] = 1 - 2 * (x * x + z * z); A[:, 1, 2] = 2 * (y * z - x * w); A[:, 2, 0] = 2 * (x * z - y * w); A[:, 2, 1] = 2 * (y * z + x * w); A[:, 2, 2] = 1 - 2 * (x * x + y * y); A[:, :3, :3] *= s[:, None, :]
    A[:, 2, 1] += sh * s[:, 1]; A[:, :3, 3] = r['p'][:, [0, 2, 1]]; A[:, 3, 3] = 1
    for k in np.unique(r['id']):
        i = np.where(r['id'] == k)[0]; m = D.meshes.new(f"{tag} {H['protos'][k]}"); m.vertices.add(len(i)); m.vertices.foreach_set('co', A[i, :3, 3].astype('f').ravel()); a = m.attributes.new('xf', 'FLOAT4X4', 'POINT'); a.data.foreach_set('value', A[i].transpose(0, 2, 1).astype('f').ravel()); a = m.attributes.new('tint', 'FLOAT', 'POINT'); a.data.foreach_set('value', (r['t'][i] / 200).astype('f')); m.update()
        o = D.objects.new(f"{tag} {H['protos'][k]}", m); COL['08'].objects.link(o); groups[k] = groups.get(k) or scatter(k); o.modifiers.new('Plant', 'NODES').node_group = groups[k]

# ---- map overlay, light, cameras
P = np.array(H['route'], float).reshape(-1, 3); cu = D.curves.new('Route overlay', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 9.; sp = cu.splines.new('POLY'); sp.points.add(len(P) - 1); sp.points.foreach_set('co', np.column_stack((P[:, 0], P[:, 2], P[:, 1] + 14, np.ones(len(P)))).astype('f').ravel()); m = D.materials.new('KAG overlay'); m.diffuse_color = (1, .22, .03, 1); q = Net(m); e = q('ShaderNodeEmission', {0: (1, .22, .03, 1), 1: 2.}); q.t.links.new(e.outputs[0], q('ShaderNodeOutputMaterial').inputs[0]); cu.materials.append(m)
o = D.objects.new('Route overlay', cu); o.hide_render = True; o.show_in_front = True; COL['06'].objects.link(o); o.hide_viewport = True
sun = D.lights.new('Low sun', 'SUN'); sun.energy = 4.2; sun.angle = .009; sun.color = (1., .76, .52); o = D.objects.new('Low sun', sun); o.rotation_euler = Vector(OBJ(H['sun'])).to_track_quat('Z', 'Y').to_euler(); COL['09'].objects.link(o)
w = scene.world = D.worlds.new('High sky'); q = Net(w); g = q('ShaderNodeSeparateXYZ', {0: q('ShaderNodeTexCoord').outputs[0]}).outputs[2]; r = q('ShaderNodeValToRGB', {0: g}); r.color_ramp.elements[0].color = (.42, .55, .73, 1); r.color_ramp.elements[1].color = (.04, .11, .27, 1); r.color_ramp.elements[1].position = .7; q.t.links.new(q('ShaderNodeBackground', {0: r.outputs[0], 1: .85}).outputs[0], q('ShaderNodeOutputWorld').inputs[0])
R = np.loadtxt(ROOT / 'Data/Route.csv', delimiter=',', skiprows=1)
def camera(name, at, to, mm=24.): c = D.cameras.new(name); c.lens = mm; c.clip_start = .1; c.clip_end = 40000.; o = D.objects.new(name, c); at, to = Vector(OBJ(at)), Vector(OBJ(to)); o.location = at; o.rotation_euler = (to - at).to_track_quat('-Z', 'Y').to_euler(); COL['09'].objects.link(o); return o
def ahead(name, s, off=0., look=18., up=1.7, aim=1.2, mm=24.): a, b = R[int(s / 2.5)], R[min(9600, max(0, int((s + look) / 2.5)))]; side = np.array([a[6], 0, -a[5]]) * off; return camera(name, a[1:4] + side + [0, up, 0], b[1:4] + [0, aim, 0], mm)
first = camera('01 Camp to summit', (16, -3197.6, -5074), (0, -900, 0), 30.); ahead('02 Lamp bridge', 3030); ahead('03 Falls', 2952, 0, 30, 1.7, 3.); ahead('04 Wind deck', 5985); ahead('05 Above the clouds', 9850, 0, -60, 1.7, -4.); ahead('06 Ice library', 11990, 0, 30); ahead('07 Star dome', 14975, 0, 25, 1.7, 2.5); ahead('08 Sky bridge', 20350, 0, 30); camera('09 Summit to lake', (-25, 3201.8, 5070.6), (60, -3200, -4800), 30.); camera('10 Whole mountain', (6500, 1500, -9500), (0, -700, 0), 40.); scene.camera = first
scene.render.engine = 'BLENDER_EEVEE'; scene.render.resolution_x, scene.render.resolution_y = 1920, 1080; scene.view_settings.view_transform = 'AgX'; scene.view_settings.exposure = .2
for s in D.screens:
    for a in s.areas:
        for v in a.spaces:
            if v.type == 'VIEW_3D': v.clip_start, v.clip_end = .1, 60000.; v.shading.type = 'SOLID'; v.shading.color_type = 'MATERIAL'
for c in bpy.context.view_layer.layer_collection.children:
    if c.name.startswith('90'): c.exclude = True
OUT.parent.mkdir(exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
print('saved', OUT, round(OUT.stat().st_size / 1e6, 1), 'MB', len(D.objects), 'objects', len(D.meshes), 'meshes')
