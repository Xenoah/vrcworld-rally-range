"""Material table and the static light set, shared by Unity, the browser and Blender."""
import numpy as np, math as m
from common import UNITY
from kit import *
KINDS = 'std terrain massif far leaf sign glow halo flame star beam lake stream fall mist cloud ice core band mirror glass sky snow bird dust'.split()
def M(kind, tex='', nrm='', tile=1., rough=.8, metal=0., bump=1., tint='ffffff', two=0, cut=0., blend='', wind=0, glow=0.):
    return dict(kind=kind, tex=tex, nrm=nrm, tile=tile, rough=rough, metal=metal, bump=bump, tint=[round(float(v), 4) for v in (rgb(tint) if isinstance(tint, str) else tint)], two=two, cut=cut, blend=blend, wind=wind, glow=glow)
MATS = dict(
    deck=M('std', 'deck', 'deck_n', .5, .72, 0, .9), gravel=M('std', 'gravel', 'gravel_n', .5, .95, 0, 1.), snowpath=M('std', 'snowpath', 'snowpath_n', .5, .58, 0, .8), grate=M('std', 'grate', 'grate_n', 1.6, .5, .3, .8, (1.5, 1.6, 1.7)),
    timber=M('std', 'timber', 'timber_n', .8, .78, 0, .9), bark=M('std', 'bark', 'bark_n', .9, .95), shingle=M('std', 'shingle', 'shingle_n', .6, .7), stone=M('std', 'stone', 'stone_n', .55, .9), steel=M('std', 'metal', '', 1.3, .42, .35), brass=M('std', 'metal', '', 1.7, .27, 1., 1., 'd9a24a'),
    paint=M('std', '', '', 1, .55), paper=M('std', '', '', 1, .95), cloudpaper=M('std', '', '', 1, .95, tint='f6f8fb', glow=.85), rope=M('std', 'canvas', '', 9, .95), canvas=M('std', 'canvas', '', 1.6, .85, wind=0, glow=.45), flag=M('std', 'canvas', '', 1.6, .85, tint='EA622C', two=1, wind=2, glow=.6),
    terrain=M('terrain', 'detail', 'detail_n'), massif=M('massif', 'detail', 'detail_n'), far=M('far', 'detail', ''),
    leaf=M('leaf', 'leaf', '', 1, .8, two=1, cut=.42, wind=1), treecard=M('leaf', 'trees', '', 1, .8, two=1, cut=.38, wind=0),
    sign=M('sign', 'signs', '', 1, .62), signlit=M('sign', 'signs', '', 1, .6, glow=1.5, blend='alpha'), ghost=M('sign', 'signs', '', 1, .6, glow=1., blend='alpha'),
    rally=M('sign', 'rally', '', 1, .5), rallylit=M('sign', 'rally', '', 1, .5, glow=1.3, blend='alpha'),
    glow=M('glow', glow=5.), halo=M('halo', blend='alpha', two=1), flame=M('flame', 'cloud', blend='add', two=1), star=M('star', blend='add', two=1), beam=M('beam', 'cloud', blend='add', two=1),
    lake=M('lake', 'water_n', blend='alpha', rough=.05), stream=M('stream', 'water_n', blend='alpha', rough=.08), fall=M('fall', 'fall', blend='alpha', two=1), mist=M('mist', 'cloud', blend='alpha', two=1), steam=M('mist', 'cloud', blend='alpha', two=1), cloudsea=M('cloud', 'cloud', blend='alpha', two=1),
    ice=M('ice', 'ice', 'ice_n', .35, .12), icewall=M('ice', 'ice', 'ice_n', .16, .16), core=M('core', 'ice', 'ice_n', 1, .06, blend='alpha'), band=M('band', 'ice', blend='add', two=1),
    mirror=M('mirror', rough=.02, metal=1.), window=M('glass', rough=.03, blend='alpha'), dome=M('std', '', '', 1, .9, tint='202a35'), sky=M('sky', 'cloud'), snowfall=M('snow', blend='alpha', two=1), bird=M('bird', two=1), dust=M('dust', 'cloud', blend='alpha', two=1))

def lights(SC, P):
    """rooms: places the sky cannot reach. lamps: small lights with a state channel."""
    idx = {n['path']: i for i, n in enumerate(SC.nodes)}
    def world(path):
        i = idx[path]; R = np.eye(3); q = i
        while q >= 0: R = SC.nodes[q]['R'] @ R; q = SC.nodes[q]['parent']
        return SC.world(i), R
    rooms = []; lamps = []
    def room(path, c, h, amb, soft): o, R = world(path); rooms.append((o + R @ V(*c), m.atan2(R[0, 2], R[2, 2]), h, amb, soft))
    def lamp(path, c, col, rad, ch=0): o, R = world(path); lamps.append((o + R @ V(*c), col, rad, ch))
    room('CP00/Hut', (0, 2.0, 0), (3.25, 2.3, 3.05), '(float3(.20,.17,.14))', .5); room('CP19/DarkHut', (0, 1.8, 0), (5.3, 2.4, 6.4), '(float3(.13,.12,.12))', 1.6); room('CP24/Radio', (0, 1.4, 0), (3.2, 1.7, 2.6), '(float3(.34,.33,.32))', .7)
    room('CP20/Dome', (0, 2.4, 0), (4.9, 3.2, 4.9), '(lerp(float3(.42,.40,.38),float3(.030,.036,.052),KSTATE.y))', .5); room('Falls', (0, 3, 0), (40, 9, 7.6), '(float3(.62,.66,.66))', 5.)
    for a, b, s in ((11240, 11262, .5), (11925, 11965, .4), (11965, 12005, .55), (12005, 12045, .55), (12045, 12085, .4), (12728, 12768, .5)):
        p, q = P[int(a / 2.5), 1:4], P[int(b / 2.5), 1:4]; c = (p + q) / 2; d = q - p; rooms.append((c + V(0, 3.4, 0), m.atan2(d[0], d[2]), (7.4, 6.2, (b - a) / 2 + .0), f'(float3({s * .74:.3f},{s * 1.14:.3f},{s * 1.3:.3f}))', 3.))
    lamp('CP00/Hut', (0, 2.6, 0), (2.4, 1.35, .6), 5.); lamp('CP00/Hut', (2.3, 1.1, 1.6), (2.0, .8, .25), 3.); lamp('FarHut', (0, 2.5, -2.2), (1.8, 1., .45), 6.); lamp('CP00/Fire', (0, .5, 0), (1.7, .72, .22), 4., 9)
    for k in range(3): lamp(f'LampBridge/Lamp{k}/Point{k}', (0, 0, 0), (3.0, 1.75, .85), 9., k + 1)
    lamp('CP16/Core/Carriage', (0, .1, .1), (1.7, 2.1, 2.3), 3.2, 4); lamp('CP20/Dome', (0, .5, -4.0), (.30, .05, .03), 5.); lamp('CP24/Radio', (0, 2.5, .3), (1.3, .8, .42), 5.); lamp('CP19/DarkHut', (0, 3.2, 0), (.9, .5, .24), 8.)
    return rooms, lamps
def write_lights(SC, P, sun, lake):
    r, l = lights(SC, P); f = lambda v: 'float3(' + ','.join(f'{float(q):.3f}' for q in v) + ')'; o = ['// generated by Generator/materials.py', f'#define K_SUN {f([round(float(v), 5) for v in sun])}', f'#define K_LAKE ({lake:.2f})', '#define K_CLOUDY (-1590.)', 'float4 KRooms(float3 p) {', '    float3 a = float3(1., 1., 1.); float s = 1.;']
    for c, yaw, h, amb, soft in r:
        hr = m.hypot(h[0], h[2]) + 1; o.append(f'    if (abs(p.x - ({c[0]:.2f})) < {hr:.1f} && abs(p.z - ({c[2]:.2f})) < {hr:.1f} && abs(p.y - ({c[1]:.2f})) < {h[1] + soft:.2f}) {{ float w = KBox(p - {f(c)}, {m.cos(yaw):.5f}, {m.sin(yaw):.5f}, {f(h)}, {soft:.2f}); a = lerp(a, a * {amb}, w); s = min(s, 1. - w * {0. if soft < 2 else .55 if soft > 4 else .9:.2f}); }}')
    o += ['    return float4(a, s);', '}', 'float3 KLamps(float3 p, float3 n) {', '    float3 c = float3(0., 0., 0.);']
    for c, col, rad, ch in l:
        g = '1.' if ch == 0 else f'KSTATE.x - {ch - 1:.1f}' if ch <= 3 else None; pos = f(c); mul = '1.'
        if ch == 9: mul = '(.82 + .18 * sin(KTIME * 9.) * sin(KTIME * 5.3))'
        elif ch == 4: pass
        elif ch: mul = f'saturate({g})'
        if ch == 4: _, R = None, None; o.append(f'    c += KLamp(p, n, {pos} + K_CORE_AX * (KSTATE.z * .34), {f(col)}, {rad:.2f});')
        else: o.append(f'    c += KLamp(p, n, {pos}, {f(col)} * {mul}, {rad:.2f});')
    i = [k for k, n in enumerate(SC.nodes) if n['path'] == 'CP16/Core'][0]; R = SC.nodes[SC.nodes[i]['parent']]['R'] @ SC.nodes[i]['R']; o.insert(3, f'#define K_CORE_AX {f(R[:, 0])}'); o += ['    return c;', '}', '']
    (UNITY / 'Shaders').mkdir(parents=True, exist_ok=True); (UNITY / 'Shaders/KagamiPlaces.cginc').write_text('\n'.join(o)); return len(r), len(l)
LOCAL = ('CP00', 'CP04', 'CP16', 'CP19', 'CP20', 'CP24', 'LampBridge', 'FarHut', 'IceGate', 'IceLibrary', 'IceExit', 'Falls')   # nodes that need the room and lamp test
