"""Everything built by hand: camp, nine exhibits, bridges, gates, shelters, summit.
Exhibit frame: the visitor stands at z < 0 and looks along +z; x runs to the visitor's right."""
import numpy as np, math as m, json
from kit import *
import terrain as T
from terrain import P, S, HW, lateral, fbm, height
from signs import UV
from flora import boulder
SC = Scene(); WIRE = {}; OR, NV, BR, WH = 'EA622C', '1a3946', 'E4B15D', 'f2f0e6'
def fr(s):
    i = min(int(round(s / 2.5)), len(P) - 1); r = P[i]; f = V(r[5], 0, r[6]); return r[1:4].copy(), look(f), (-1. if r[5] > 0 else 1.)
def frs(s):  # frame that also follows the grade
    i = min(max(int(round(s / 2.5)), 1), len(P) - 2); return P[i, 1:4].copy(), look(P[i + 1, 1:4] - P[i - 1, 1:4])
CP = []
for i in range(33): p, R, u = fr(i * 750); CP.append(SC.node('CP%02d' % i, -1, p, R, tag='cp'))
UP = [fr(i * 750)[2] for i in range(33)]
def anchor(i, name, side, dist, z=0.):
    """child of station i, `dist` m from the centre line on the uphill (+1) or downhill (-1) side, facing outwards"""
    x = side * UP[i]; return SC.node(name, CP[i], (x * dist, 0, z), look((x, 0, 0)))
def wall_anchor(i, name, x, z, yaw): return SC.node(name, CP[i], (x, 0, z), Ry(yaw))
def sign(M, key, c, w, R=None, two=False): u = UV[key]; M.quad('sign', c, w, w / u[4], R, u[:4], two=two); return w / u[4]
def finish(node, solid=None, detail=None, lod=0):
    if solid: SC.node('Solid', node, mesh=solid, col=1, lod=lod)
    if detail: SC.node('Detail', node, mesh=detail, lod=lod)

# ---- shared furniture
def board(M, key, x, y=1.62, w=1.5, z=.95, R=None, legs=True):
    o = M.at((x, 0, z), R); h = w / UV['board_' + key][4]; o.box('timber', (0, y, .035), (w + .12, h + .12, .05), col=(.75, .7, .66)); sign(o, 'board_' + key, (0, y, .005), w)
    if legs: [o.box('timber', (sx * w * .42, (y - h / 2) / 2 - .1, .06), (.08, y - h / 2 + .3, .07), col=(.7, .65, .6)) for sx in (-1, 1)]
def console(M, w, z=.32, h=.93):
    M.box('timber', (0, h, z), (w, .06, .5), Rx(-14), bev=.012); M.box('brass', (0, h - .055, z - .245), (w + .02, .035, .02), Rx(-14))
    for sx in (-1, 1): M.box('timber', (sx * (w / 2 - .12), h / 2 - .06, z + .05), (.09, h - .06, .36), col=(.75, .7, .66), bev=.01)
    M.box('timber', (0, .32, z + .1), (w - .3, .1, .05), col=(.7, .66, .62))
def on_top(x, d=0., z=.32, h=.93): R = Rx(-14); return V(0, h, z) + R @ V(x, .034, d), R
def button(node, name, x, d, lab, dial=None, delta=0, call=None, kind='knob', z=.32, h=.93, D=None):
    """brass = can be used. The label is part of the console's detail mesh."""
    p, R = on_top(x, d, z, h); M = Mesh(); c = {'send': OR, 'assist': '2f7f73', 'reply': '2f6fb5'}.get(kind)
    M.lathe('brass', [(.062, 0), (.062, .012), (.05, .016), (.046, .05), (.036, .064), (0, .068)], 20)
    if c: M.lathe('paint', [(.034, .066), (.03, .076), (0, .079)], 16, col=c)
    n = SC.node(name, node, p, R, M, box=((0, .05, 0), (.17, .17, .17)), tag='button'); BUTTONS.append(dict(node=SC.nodes[n]['path'], dial=dial, delta=delta, call=call, label=lab))
    if D is not None: sign(D, lab, p + R @ V(0, .004, -.115), .2, R @ Rx(90))
    return n
BUTTONS = []; DIALS = {}
def dial(id, node, lo, hi, start, wrap=False, local=False): DIALS[id] = dict(node=SC.nodes[node]['path'], lo=lo, hi=hi, start=start, wrap=wrap, local=local); return id
def gauge(node, D, name, key, c, r=.17, R=None):
    """round instrument; returns the needle path. Needle: -120..120 degrees, clockwise for the reader"""
    R = np.eye(3) if R is None else R; D.at(c, R).lathe('brass', [(r * 1.0, .06), (r * 1.14, .05), (r * 1.14, -.01), (r * 1.03, -.018), (r * 1.0, .0)], 28, R=Rx(90)); D.at(c, R).disc('brass', r * 1.1, 28, (0, 0, .05), col=(.6, .55, .5)); u = UV[key]; o = D.at(c, R)
    q = np.linspace(0, 2 * m.pi, 33); cu, cv = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2; ru, rv = (u[2] - u[0]) * .47, (u[3] - u[1]) * .47; v = [(0, 0, 0)] + [(r * m.sin(a), r * m.cos(a), 0) for a in q]; o.put('sign', v, [(0, 0, -1)] * 34, [(cu, cv)] + [(cu + ru * m.sin(a), cv + rv * m.cos(a)) for a in q], [[0, k, k + 1] for k in range(1, 33)])
    M = Mesh(); M.flat('paint', [(-.006 * r / .17, -.03, -.008), (0, r * .82, -.008), (.006 * r / .17, -.03, -.008)], [(0, 1, 2)], '2f6fb5' if key == 'g_reply' else 'c8412a'); M.lathe('brass', [(.016, 0), (.012, .012), (0, .013)], 12, (0, 0, -.004), Rx(-90)); n = SC.node(name, node, c, R @ Rz(120), M, tag='needle'); return SC.nodes[n]['path']
def lampbox(node, name, c, key, w=.34, R=None, D=None):
    """a sign that is only visible while its state holds"""
    M = Mesh(); u = UV[key]; M.quad('signlit', (0, 0, 0), w, w / u[4], None, u[:4]); n = SC.node(name, node, c, R, M, off=True); return SC.nodes[n]['path']
def lantern(M, L, c, arm=0., R=None):
    """caged brass lantern; L receives the flame that is switched"""
    o = M.at(c, R); 
    if arm: o.tube('steel', [(0, -2.6, 0), (0, .2, 0), (0, .42, arm * .3), (0, .46, arm * .7), (0, .33, arm)], .035, 7, '4a4f52'); o = o.at((0, 0, arm))
    o.lathe('brass', [(.0, .3), (.05, .27), (.17, .16), (.19, .13), (.1, .13)], 16); o.lathe('brass', [(.09, -.17), (.1, -.15), (.1, -.12), (.07, -.12)], 14)
    for a in range(6): q = a * m.pi / 3; o.pole('brass', (.092 * m.cos(q), -.13, .092 * m.sin(q)), (.092 * m.cos(q), .13, .092 * m.sin(q)), .007, n=4, cap=False)
    if L is not None: (L.at(c, R).at((0, 0, arm)) if arm else L.at(c, R)).lathe('glow', [(0, -.11), (.06, -.07), (.065, .05), (.03, .11), (0, .12)], 10, col=(1., .74, .36))
def mirror(node, D, summit):
    """tripod heliograph with separate azimuth and elevation pivots"""
    for k in range(3):
        a = m.radians(120 * k + 30); d = V(m.cos(a), 0, m.sin(a)); D.beam('steel', d * .5, d * .11 + V(0, 1.02, 0), .05, .035, '2d3338', bev=.006); D.beam('brass', d * .52 + V(0, .0, 0), d * .5 + V(0, .06, 0), .075); D.beam('steel', d * .3 + V(0, .5, 0), V(0, .52, 0), .025, .02, '2d3338')
    D.lathe('steel', [(.13, 1.0), (.15, 1.02), (.15, 1.07), (.05, 1.08), (.05, 1.1)], 24, col='2d3338'); D.pole('steel', (0, .45, 0), (0, 1.02, 0), .035, col='2d3338')
    Y = Mesh(); Y.lathe('brass', [(.12, 0), (.13, .015), (.13, .05), (.06, .07), (.045, .16)], 28); Y.torus('brass', .39, .026, 28, 8, (0, .56, 0), Rz(180), arc=180); [Y.lathe('brass', [(.0, .07), (.055, .06), (.06, .02), (.05, 0)], 14, (sx * .39, .56, 0), Rz(-90 * sx)) for sx in (-1, 1)]; Y.pole('brass', (0, .12, -.05), (0, .1, -.3), .016); Y.lathe('timber', [(0, .1), (.024, .09), (.026, 0), (0, -.01)], 10, (0, .1, -.3), Rx(-90))
    yaw = SC.node('Yoke', node, (0, 1.09, 0), None, Y); H = Mesh(); H.torus('brass', .33, .034, 40, 10); H.torus('brass', .335, .02, 40, 6, (0, 0, .03)); H.disc('brass', .33, 40, (0, 0, -.004), Ry(0), (.7, .62, .5)); H.disc('mirror', .312, 48, (0, 0, .008)); [H.pole('brass', (sx * .33, 0, 0), (sx * .4, 0, 0), .02) for sx in (-1, 1)]
    if summit: [H.ball('terrain', V(.35 * m.cos(a), .35 * m.sin(a), 0), .045, 6, (.9, .94, .97, 1)) for a in np.radians((60, 75, 92, 108, 125))]
    pit = SC.node('Mirror', yaw, (0, .56, 0), Rx(-8), H); return SC.nodes[yaw]['path'], SC.nodes[pit]['path']
def aim(node, id, D, target, solid):
    """sight panel, two axes, assist"""
    console(solid, 1.5); D2 = D; x0 = 0; p, R = V(0, 1.36, .5), Rx(-8); D.box('timber', (0, 1.36, .54), (.62, .62, .05), R, (.75, .7, .66)); D.quad('sign', p, .52, .52, R, UV['reticle'][:4]); mk = Mesh(); mk.quad('signlit', (0, 0, -.006), .085, .085, None, UV['mark_' + target][:4]); mark = SC.node('Mark', node, p, R, mk)
    n = SC.nodes[node]['path']; hx = dial(id + '.x', node, 0, 8, 1); vy = dial(id + '.y', SC.node('Vertical', node), 0, 8, 7)
    for k, (nm, x, lab, dl, de) in enumerate((('Left', -.6, 'left', hx, -1), ('Right', -.36, 'right', hx, 1), ('Up', -.1, 'up', vy, 1), ('Down', .14, 'down', vy, -1))): button(node, nm, x, .03, lab, dl, de, D=D)
    button(node, 'Assist', .42, .03, 'assist', None, 0, id + ':Assist', 'assist', D=D); ndl = gauge(node, D, 'AimNeedle', 'g_aim', (-.58, 1.36, .5), .15, R); ok = lampbox(node, 'Aligned', p + V(0, .37, 0), 'aligned', .36)
    return dict(x=hx, y=vy, mark=SC.nodes[mark]['path'], needle=ndl, ok=ok)

# ---- CP00 the camp. Plan of design book page 6, metres from the arrival point (right, forward)
def camp():
    c = CP[0]; so, de = Mesh(), Mesh(); G = {}
    # pier edge, piles, mooring posts and rope on the lake side
    for x in np.arange(-13.5, 14, 4.5):
        for z in (-7.4, 0, 7, 13): so.tube('timber', [(x, -5.5, z), (x, -.12, z)], .15, 8, (.62, .56, .5))
    for z in (-7.9, 14.1): de.box('timber', (0, -.2, z), (28.2, .26, .18), col=(.66, .6, .55))
    for x in (-14.05, 14.05): de.box('timber', (x, -.2, 3), (.18, .26, 22.2), col=(.66, .6, .55))
    def rope_line(pts):
        for a in pts: so.tube('timber', [(a[0], -.3, a[1]), (a[0], .98, a[1])], [.085, .07], 8); de.pole('rope', (a[0], .74, a[1]), (a[0], .84, a[1]), .098, n=8, cap=False)
        for a, b in zip(pts, pts[1:]): t = np.linspace(0, 1, 8); L = m.dist(a, b); [de.tube('rope', np.column_stack((a[0] + (b[0] - a[0]) * t, h - .05 * L * 4 * t * (1 - t) * .5, a[1] + (b[1] - a[1]) * t)), .02, 5, cap=False) for h in (.79, .44)]
    rope_line([(13.7, z) for z in np.arange(-7.6, 13.6, 2.6)]); rope_line([(-13.7, z) for z in (-7.6, -5, -2.4, .2, 2.4)]); rope_line([(x, -7.7) for x in (-13.7, -11, -8.3, -5.6)]); rope_line([(x, -7.7) for x in np.arange(5.6, 13.8, 2.7)])
    Ri = SC.nodes[c]['R'].T; O = SC.nodes[c]['pos']; edge = lambda s, sg: (Ri @ (lateral(s, sg * UP[0] * (np.interp(s, S, HW) - .3)) - O))[[0, 2]]
    for sg in (-1, 1): rope_line([edge(s, sg) for s in np.arange(13, 66, 4.2)])
    SC.node('Apron', c, (0, -.115, -4), mesh=Mesh().box('deck', (0, 0, 0), (28, .22, 8.02)), col=1)
    # hut, 7 x 6 m, door towards the pier
    hx, hz, w, d, H = -9.6, 6.6, 6.2, 6.6, 2.7; h = SC.node('Hut', c, (hx, 0, hz), Ry(-90)); a, b, L = Mesh(), Mesh(), Mesh()      # local: door faces -z... pier is on the visitor's side
    W2, D2 = d / 2, w / 2
    a.box('stone', (0, .18, 0), (d + .5, .5, w + .5), bev=.03); a.box('deck', (0, .44, 0), (d - .1, .03, w - .1)); a.box('stone', (0, .1, -D2 - .75), (1.9, .22, .9)); a.box('stone', (0, .2, -D2 - .5), (1.6, .3, .45))
    n = 11; lh = (H - .0) / n
    def logs(p0, p1, holes):   # stacked logs with openings (from, to, sill, head)
        p0, p1 = V(*p0), V(*p1); Ln = np.linalg.norm(p1 - p0); u = (p1 - p0) / Ln
        for k in range(n):
            y = .45 + lh * (k + .5); cuts = [(-.28, Ln + .28)]
            for f, t, s, e in holes:
                if s < y - .45 < e: cuts = [q for A, B in cuts for q in ((A, min(B, f)), (max(A, t), B)) if q[1] - q[0] > .02]
            for A, B in cuts: a.tube('timber', [p0 + u * A + V(0, y, 0), p0 + u * B + V(0, y, 0)], lh * .54, 8, (.86 + .1 * m.sin(k * 7.3),) * 3)
    logs((-W2, 0, -D2), (W2, 0, -D2), [(W2 - .62, W2 + .62, -1, 2.12), (.75, 1.75, .85, 1.95), (d - 1.75, d - .75, .85, 1.95)]); logs((-W2, 0, D2), (W2, 0, D2), [(1.2, 2.3, .8, 1.9)]); logs((-W2, 0, -D2), (-W2, 0, D2), [(1.8, 4.4, .7, 2.05)]); logs((W2, 0, -D2), (W2, 0, D2), [(2.2, 3.9, .8, 1.95)])
    def frame(c_, w_, h_, R):   # window
        o = b.at(c_, R); [o.box('timber', (sx * w_ / 2, 0, 0), (.09, h_ + .16, .24), col=(.6, .52, .46)) for sx in (-1, 0, 1)]; [o.box('timber', (0, sy * h_ / 2, 0), (w_ + .16, .09, .24), col=(.6, .52, .46)) for sy in (-1, 1)]; o.box('timber', (0, 0, 0), (w_, .05, .06), col=(.6, .52, .46)); o.quad('window', (0, 0, .02), w_, h_, two=True)
    frame((-W2 + 1.25, 1.85, -D2), 1, 1.1, None); frame((W2 - 1.25, 1.85, -D2), 1, 1.1, None); frame((-W2 + 1.75, 1.8, D2), 1.1, 1.1, Ry(180)); frame((W2, 1.83, -.05), 1.7, 1.15, Ry(-90))
    [b.box('timber', (sx * .68, 1.5, -D2), (.12, 2.2, .3), col=(.58, .5, .44)) for sx in (-1, 1)]; b.box('timber', (0, 2.63, -D2), (1.5, .13, .3), col=(.58, .5, .44)); b.box('timber', (-1.18, 1.5, -D2 - .48), (.06, 2.05, 1.06), Ry(12), (.7, .55, .42)); sign(b, 'hut', (0, 2.98, -D2 - .26), 1.35)
    # roof: slates, gables, eaves, chimney
    pitch = 34; ov = .75; rl = (D2 + ov) / m.cos(m.radians(pitch)); top = .45 + H + (D2) * m.tan(m.radians(pitch))
    for sg in (-1, 1):
        R = Rx(-pitch * sg) if sg < 0 else Rx(-pitch * sg); cz = sg * (D2 + ov) / 2; cy = top - abs(cz) * m.tan(m.radians(pitch)) + .06; a.box('shingle', (0, cy + .06, cz), (d + 1.5, .1, rl), Rx(sg * pitch)); b.box('timber', (0, cy - .02, cz), (d + 1.3, .06, rl - .1), Rx(sg * pitch), (.6, .54, .48))
        for x in np.linspace(-W2 - .6, W2 + .6, 9): b.beam('timber', (x, top - .1, 0), (x, top - .12 - (D2 + ov) * m.tan(m.radians(pitch)), sg * (D2 + ov - .05)), .09, .13, (.6, .53, .47))
    b.pole('shingle', (-W2 - .8, top + .1, 0), (W2 + .8, top + .1, 0), .11, n=6); b.pole('timber', (-W2 - .6, top - .22, 0), (W2 + .6, top - .22, 0), .12, col=(.62, .55, .5))
    for sx in (-1, 1):
        for k in range(9): y = .45 + H + lh * (k + .5); q = (top - y) / m.tan(m.radians(pitch)); (q > .15) and a.tube('timber', [(sx * W2, y, -q), (sx * W2, y, q)], lh * .54, 8, (.85, .82, .8))
    a.box('stone', (W2 - 1.0, 2.9, D2 - .75), (.8, 5.4, .7), bev=.03); a.box('stone', (W2 - 1.0, 5.65, D2 - .75), (.95, .16, .85)); b.box('steel', (W2 - 1.0, 5.95, D2 - .75), (.7, .05, .6), col='33383b')
    # inside: stove, kettle, benches, table, shelf, lamp
    a.box('stone', (W2 - 1.0, .62, D2 - 1.15), (1.3, .34, 1.4)); a.box('steel', (W2 - 1.0, 1.16, D2 - 1.0), (.72, .74, .6), col='2b2f32', bev=.03); b.box('glow', (W2 - 1.0, 1.1, D2 - 1.306), (.4, .28, .01), col=(1., .46, .14)); b.pole('steel', (W2 - 1.0, 1.5, D2 - .95), (W2 - 1.0, 2.9, D2 - .95), .07, col='2b2f32')
    b.lathe('brass', [(.02, .24), (.05, .2), (.13, .15), (.16, .05), (.14, 0), (0, 0)], 20, (W2 - 1.1, 1.53, D2 - 1.1)); b.tube('brass', [(W2 - 1.25, 1.6, D2 - 1.1), (W2 - 1.36, 1.68, D2 - 1.1), (W2 - 1.4, 1.74, D2 - 1.1)], .022, 6); b.torus('steel', .1, .01, 12, 5, (W2 - 1.1, 1.72, D2 - 1.1), arc=180, col='2b2f32')
    a.box('timber', (-W2 + .38, .9, .9), (.5, .06, 3.2), bev=.01); [a.box('timber', (-W2 + .38, .66, z), (.44, .44, .07), col=(.8, .75, .7)) for z in (-.5, 2.3)]; a.box('timber', (-.7, 1.2, 1.1), (1.3, .06, .8), bev=.01); [a.box('timber', (-.7 + sx * .55, .82, 1.1 + sz * .3), (.07, .74, .07)) for sx in (-1, 1) for sz in (-1, 1)]
    for k, (x, z) in enumerate(((-.95, 1.2), (-.5, .95), (-.3, 1.3))): b.lathe('paint', [(0, 0), (.035, 0), (.042, .09), (.036, .09), (.03, .01)], 12, (x, 1.23, z), col=(OR, '3e6e74', WH)[k])
    b.box('timber', (.8, 2.25, D2 - .28), (1.6, .04, .24)); [b.box('paint', (.25 + k * .12, 2.42, D2 - .28), (.07, .3 - .04 * (k % 3), .2), col=('4c6a70', '8a4b33', 'b99a5e', '3a4d42')[k % 4]) for k in range(8)]
    lantern(b, L, (0, 2.72, 0)); b.pole('steel', (0, 2.95, 0), (0, top - .3, 0), .008, col='2b2f32'); finish(h, a, b); SC.node('Light', h, mesh=L)
    D = Mesh(); st = Mesh(); hk = SC.node('Service', h, (1.25, .45, D2 - 1.75), Ry(0)); steam = Mesh(); [steam.quad('steam', (0, .2 + k * .17, 0), .2 + k * .09, .26, Ry(k * 60), col=(1, 1, 1, .5 - k * .08), two=True) for k in range(5)]; stm = SC.node('Steam', hk, (.95 - .0, 1.35, .63), None, steam, off=True)
    st.box('timber', (0, .44, .32), (.9, .88, .3), col=(.78, .73, .68)); console(st, 1.0); kd = dial('kettle', hk, 0, 1, 0); wd = dial('window', SC.node('WindowDial', hk), 0, 1, 0); button(hk, 'Kettle', -.22, 0, 'kettle', kd, 1, D=D); button(hk, 'Window', .22, 0, 'window', wd, 1, D=D); finish(hk, st, D)
    sh = SC.node('Shutter', h, (-W2 + .02, 2.52, -D2 + 3.1), Rz(0), Mesh().box('timber', (0, -.66, 0), (.07, 1.34, 2.62), col=(.82, .7, .58)).box('timber', (.0, -.66, .7), (.1, 1.2, .1), col=(.6, .5, .42)).box('timber', (.0, -.66, -.7), (.1, 1.2, .1), col=(.6, .5, .42)), tag='shutter')
    WIRE['hut'] = dict(kettle=kd, window=wd, steam=SC.nodes[stm]['path'], shutter=SC.nodes[sh]['path'])
    # personal settings on the hut's outside wall
    cs = SC.node('Settings', c, (hx + D2 + 1.12, 0, hz + 1.9), Ry(-90)); D, s2 = Mesh(), Mesh(); s2.box('timber', (0, .5, .33), (1.25, .95, .28), col=(.78, .73, .68)); console(s2, 1.35); sign(D, 'comfort', (0, 1.72, .5), .7); D.box('timber', (0, 1.5, .53), (1.35, .72, .04), col=(.75, .7, .66))
    st_ = {}
    for k, nm in enumerate(('snow', 'ambience', 'distance')):
        x = -.44 + .44 * k; id = 'set.' + nm; dial(id, SC.node('Dial_' + nm, cs), 0, 2, 2 if nm != 'snow' else 1, True, True); sign(D, nm, (x, 1.52, .505), .38); st_[nm] = [lampbox(cs, f'{nm}_{q}', (x, 1.37, .5), ('far_' if nm == 'distance' else '') + q, .3) for q in ('low', 'mid', 'high')]; button(cs, 'Btn_' + nm, x, .02, nm, id, 1, D=D)
    finish(cs, s2, D); WIRE['comfort'] = st_
    # tents
    for k, (x, z, y) in enumerate(((7.2, 9.0, 25), (10.7, 8.0, -12), (10.9, 3.6, -70))):
        t = SC.node('Tent%d' % k, c, (x, 0, z), Ry(y + 180)); M = Mesh(); n1, n2 = 15, 19; Pp = np.array([[(1.35 * m.sin(m.pi * v / (n2 - 1) * 1 - m.pi / 2) * (1 - (abs(u_) ** 3) * .62), 1.35 * m.cos(m.pi * v / (n2 - 1) - m.pi / 2) ** .85 * (1 - abs(u_) ** 2.6 * .8), u_ * 1.75) for v in range(n2)] for u_ in np.linspace(-1, 1, n1)])
        M.surf('canvas', Pp[2:], 'e8672a', two=True); 
        for u_ in (-.55, 0., .55): q = np.linspace(-m.pi / 2, m.pi / 2, 17); M.tube('steel', np.column_stack((1.37 * np.sin(q) * (1 - abs(u_) ** 3 * .62), 1.37 * np.cos(q) ** .85 * (1 - abs(u_) ** 2.6 * .8), 0 * q + u_ * 1.75)), .014, 5, '3a4248')
        e = Pp[2]; M.surf('canvas', np.stack((e[4:-4], e[4:-4] * V(1, .0, 1) + V(0, .02, 0)), 0)[:, ::1], 'b94a1c', two=True); M.box('canvas', (0, .05, .1), (2.3, .06, 2.7), col='394a50'); M.box('canvas', (-.45, .14, .3), (.6, .12, 1.8), col='3f7280', bev=.04); M.box('canvas', (.45, .14, .3), (.6, .12, 1.8), col='c79a3c', bev=.04)
        for sx in (-1, 1): [M.tube('rope', [(sx * 1.05, .75, z_), (sx * 1.9, .02, z_ * 1.25)], .006, 4, WH, False) for z_ in (-1.1, 1.1)]
        SC.node('Tent', t, mesh=M, lod=700); SC.node('Block', t, box=((0, .6, .2), (2.2, 1.2, 2.6)))
    # guide board, benches, fire bowl, compass set into the deck
    g = SC.node('Guide', c, (-3.9, 0, 3.0), Ry(-28)); M = Mesh(); h_ = 2.0 / UV['panel'][4]; M.box('timber', (0, 1.6, .05), (2.2, h_ + .2, .07), col=(.7, .64, .58)); sign(M, 'panel', (0, 1.6, .01), 2.0); [M.tube('timber', [(sx * 1.12, -.1, .05), (sx * 1.12, 2.45, .05)], .075, 8) for sx in (-1, 1)]; [M.box('shingle', (0, 2.5, .05 + sg * .19), (2.7, .05, .46), Rx(sg * 28)) for sg in (-1, 1)]; SC.node('Board', g, mesh=M, col=1)
    M = Mesh(); M.disc('sign', .9, 40, (0, .008, 0), Rx(-90)); u = UV['rose']; mm = M.g['sign'][0]; k = (mm[0][:, [0, 2]] / .9) * V(1, 1); M.g['sign'][0] = (mm[0], mm[1], np.column_stack(((u[0] + u[2]) / 2 + k[:, 0] * (u[2] - u[0]) * .495, (u[1] + u[3]) / 2 + k[:, 1] * (u[3] - u[1]) * .495)), mm[3], mm[4]); M.torus('brass', .92, .025, 48, 6, (0, .008, 0), Rx(90)); SC.node('Compass', c, (0, 0, 3.6), mesh=M)
    for x, z, y in ((3.5, -3.4, 0), (7, -3.4, 0), (7.4, .4, 90)):
        o = so.at((x, 0, z), Ry(y)); o.box('timber', (0, .45, 0), (1.9, .07, .42), bev=.015); [o.box('timber', (sx * .7, .21, 0), (.09, .42, .36), col=(.75, .7, .65)) for sx in (-1, 1)]
    fb = Mesh(); so.lathe('steel', [(0, .1), (.35, .14), (.52, .34), (.54, .36), (.48, .34), (.3, .19), (0, .17)], 22, (5.4, 0, -1.4), col='3a3533'); [so.beam('steel', (5.4 + .3 * m.cos(q), 0, -1.4 + .3 * m.sin(q)), (5.4 + .25 * m.cos(q), .2, -1.4 + .25 * m.sin(q)), .04, col='2b2f32') for q in (0, 2.1, 4.2)]; [de.beam('bark', (5.4 + .3 * m.cos(q), .24, -1.4 + .3 * m.sin(q)), (5.4 - .2 * m.cos(q), .4, -1.4 - .2 * m.sin(q)), .08, col=(.5, .45, .42)) for q in (.4, 1.5, 2.5)]
    fl = Mesh(); [fl.quad('flame', (0, .28, 0), .5, .62, Ry(k * 60), two=True) for k in range(3)]; SC.node('Fire', c, (5.4, .3, -1.4), mesh=fl, tag='fire'); de.box('paint', (12.6, .5, -5.8), (.5, .06, 1.1), col='8b5a3a')
    # resume terminal
    k = SC.node('Resume', c, (2.6, 0, 3.2), Ry(14)); M = Mesh(); M.box('stone', (0, .3, .1), (.62, .62, .42), bev=.03); M.box('steel', (0, 1.12, .12), (1.5, .98, .1), col=NV, bev=.015); sign(M, 'resume', (0, 1.42, .06), 1.3); M.lathe('brass', [(.09, 0), (.09, .02), (.07, .03), (.06, .07), (0, .08)], 24, (0, .8, .06), Rx(-90)); SC.node('Body', k, mesh=M, col=1); pl = [lampbox(k, 'Plate%02d' % i, (0, 1.09, .055), 'cp%02d' % i if i else 'start', .52 if i else 1.2) for i in range(33)]; lp = Mesh(); lp.torus('glow', .115, .012, 28, 6, (0, .8, .055), col=(1., .55, .2)); lm = SC.node('Ready', k, mesh=lp, off=True); tr = SC.node('Trigger', k, (0, 1.0, 0), box=((0, 0, 0), (1.5, 1.2, .3)), tag='resume')
    WIRE['resume'] = dict(plates=pl, lamp=SC.nodes[lm]['path'], trigger=SC.nodes[tr]['path'])
    # signal mirror, right hand
    n = SC.node('Signal', c, (3.4, 0, 9.6), Ry(12)); s1, D = Mesh(), Mesh(); mi = SC.node('Stand', n, (.0, 0, 1.35)); M2 = Mesh(); y_, p_ = mirror(mi, M2, False); finish(mi, None, M2); board(D, 'mirror0', 1.75, R=Ry(24)); A = aim(n, 'aim0', D, 'peak', s1); A.update(yoke=y_, mirror=p_, dist=12025); sign(D, 'dist', (.55, 1.52, .5), .24, Rx(-8)); A['text'] = lampbox(n, 'Distance', (.55, 1.40, .5), 'v_12025', .26, Rx(-8))
    WIRE['aim0'] = A; finish(n, s1, D)
    r = SC.node('Receiver', c, (6.9, 0, 12.6), Ry(24)); s1, D = Mesh(), Mesh(); console(s1, .95); D.box('timber', (0, 1.36, .54), (.95, .66, .05), Rx(-8), (.75, .7, .66)); nd = gauge(r, D, 'ReplyNeedle', 'g_reply', (-.24, 1.36, .5), .17, Rx(-8)); lts = {q: lampbox(r, q, (.24, y, .5), q, .34) for q, y in (('signal', 1.52), ('auto', 1.4), ('human', 1.4), ('test', 1.52))}; button(r, 'Reply', 0, .02, 'reply', None, 0, 'signal:Reply', 'reply', D=D)
    so.lathe('steel', [(.0, 2.1), (.02, 2.1), (.02, 0)], 6, (7.9, 0, 13.6), col='2d3338'); WIRE['receiver'] = dict(needle=nd, **lts); finish(r, s1, D)
    tg = SC.node('Trailhead', c, (-5.2, 0, 13.6), Ry(-24)); M = Mesh(); [M.tube('timber', [(sx * 1.5, -.2, 0), (sx * 1.5, 3.0, 0)], .11, 9) for sx in (-1, 1)]; M.tube('timber', [(-1.9, 2.9, 0), (1.9, 2.9, 0)], .09, 8); M.box('timber', (0, 2.45, .03), (2.3, .62, .06), col=(.7, .64, .58)); sign(M, 'trailhead', (0, 2.45, -.005), 2.1); SC.node('Gate', tg, mesh=M)
    finish(c, so, de)

# ---- bridges
def bridge(s0, s1, kind, name, lamps=False):
    i0, i1 = int(s0 / 2.5), int(s1 / 2.5); c0 = P[(i0 + i1) // 2, 1:4]; n = SC.node(name, -1, c0); so, de = Mesh(), Mesh(); Q = P[i0:i1 + 1]; L = s1 - s0; t = (Q[:, 0] - s0) / L
    r = np.column_stack((Q[:, 6], 0 * t, -Q[:, 5])); c = Q[:, 1:4] - c0; w = np.maximum(Q[:, 7], 2) + .12
    for sg in (-1, 1): e = c + r * (sg * w)[:, None]; [de.beam('timber' if kind != 'sky' else 'steel', e[k] - V(0, .16, 0), e[k + 1] - V(0, .16, 0), .16, .3, (.62, .56, .5) if kind != 'sky' else '5b6469') for k in range(len(e) - 1)]
    for k in range(0, len(c), 1): de.beam('timber' if kind != 'sky' else 'steel', c[k] - r[k] * w[k] - V(0, .2, 0), c[k] + r[k] * w[k] - V(0, .2, 0), .14, .18, (.58, .52, .46) if kind != 'sky' else '4d565b')
    if kind == 'trestle':
        g = height(Q[:, 1], Q[:, 3]) - c0[1]
        for k in range(2, len(c) - 1, 4):
            if c[k, 1] - g[k] < 2: continue
            for sg in (-1, 1): top = c[k] + r[k] * sg * (w[k] - .2) - V(0, .3, 0); bot = c[k] + r[k] * sg * (w[k] + 1.6); bot[1] = g[k] - 1.2; so.tube('timber', [bot, top], .16, 7, (.6, .54, .48))
            for y in np.arange(c[k, 1] - 3, g[k], -4.5): f = lambda sg, y: c[k] * V(1, 0, 1) + r[k] * sg * (w[k] - .2 + 1.8 * (c[k, 1] - y) / (c[k, 1] - g[k] + 1.2)) + V(0, y, 0); de.beam('timber', f(-1, y), f(1, y), .14, .2, (.58, .52, .46)); y - 4.5 > g[k] and de.beam('timber', f(-1, y), f(1, y - 4.5), .1, .14, (.58, .52, .46))
    else:
        H = 5.2 if kind == 'rope' else 9.; sag = H - 1.35
        for sg in (-1, 1):
            e = c + r * (sg * (w + .18))[:, None]; cab = e + V(0, 1, 0) * (H - 4 * sag * t * (1 - t))[:, None]; de.tube('steel', cab, .045 if kind == 'sky' else .035, 6, '42494d')
            for k in range(1, len(e) - 1): de.pole('steel', e[k] - V(0, .1, 0), cab[k], .011, n=4, col='6b7377', cap=False)
            for k, d in ((0, -1), (-1, 1)):
                q = e[k]; f = unit((c[1] - c[0]) if d < 0 else (c[-1] - c[-2])) * V(1, 0, 1); so.beam('timber' if kind == 'rope' else 'steel', q - V(0, 2.5, 0), q + V(0, H + .2, 0), .34 if kind == 'rope' else .3, .34 if kind == 'rope' else .3, (.66, .6, .54) if kind == 'rope' else 'b04a22'); de.tube('steel', [q + V(0, H, 0), q + f * d * H * 1.5 - V(0, .4, 0)], .035, 6, '42494d', False)
            for h_ in (1.0, .55): de.tube('rope' if kind == 'rope' else 'steel', e + V(0, h_, 0), .022, 5, (1, 1, 1) if kind == 'rope' else '8b959a')
        for k in (0, -1): q0 = c[k] - r[k] * (w[k] + .18); q1 = c[k] + r[k] * (w[k] + .18); so.beam('timber' if kind == 'rope' else 'steel', q0 + V(0, H - .2, 0), q1 + V(0, H - .2, 0), .26, .3, (.66, .6, .54) if kind == 'rope' else 'b04a22')
    lam = []
    if lamps:
        for q in range(3):
            k = int((q + .6) / 3 * len(c)); D, L_ = Mesh(), Mesh(); sg = -1; p = c[k] + r[k] * sg * (w[k] + .1); lantern(D, L_, p + V(0, 2.35, 0), .55, look(-r[k] * sg)); SC.node('LampPost%d' % q, n, mesh=D); glow = SC.node('Lamp%d' % q, n, mesh=L_, off=True); L_.halo(p + V(0, 2.35, 0) - r[k] * sg * .55, 1.3, (1, .66, .3), .25); SC.nodes[glow]['mesh'] = SC.mesh(SC.nodes[glow]['path'], L_); pt = SC.node('Point%d' % q, glow, p + V(0, 2.2, 0) - r[k] * sg * .55, tag='light'); lam.append(SC.nodes[glow]['path'])
    # collision: side rails
    cg = Mesh()
    for sg in (-1, 1): e = c + r * (sg * (w + .05))[:, None]; cg.surf('none', np.stack((e - V(0, .3, 0), e + V(0, 1.05, 0)), 1), two=True)
    SC.node('Guard', n, mesh=cg, col=2); finish(n, so, de, 1400 if kind == 'sky' else 900); return lam

# ---- CP04 behind the falls
def falls():
    lam = bridge(3030, 3092, 'rope', 'LampBridge', True); c = CP[4]; u = UP[4]; Rr = SC.nodes[c]['R']; O = SC.nodes[c]['pos']
    # overhang over the trail, s from 2952 to 3027; x: uphill positive before mirroring
    prof = [(11, -3), (10.2, 1.5), (9.8, 4.5), (8.6, 7.6), (5.6, 9.8), (1.5, 10.8), (-3, 11.2), (-7.4, 11.0), (-9.8, 10.4), (-10.8, 11.4), (-10.0, 13.4), (-7, 15.6), (-2, 18.5), (4, 22.5), (11, 28), (22, 37)]
    prof = np.array(prof, float); q = np.linspace(0, len(prof) - 1, 40); prof = np.column_stack([np.interp(q, range(len(prof)), prof[:, k]) for k in (0, 1)]); ss = np.linspace(2946, 3029, 34); W = []
    for s in ss:
        p, R, _ = fr(s); e = min(1, (s - 2946) / 16, (3029 - s) / 12); e = max(e, 0) ** .6; xx = np.where(prof[:, 0] < 9, 9.5 + (prof[:, 0] - 9.5) * e, prof[:, 0]); yy = np.where(prof[:, 1] > 7, prof[:, 1], prof[:, 1]); W.append(p + np.outer(xx * u, R[:, 0]) + np.outer(yy, (0, 1, 0)))
    W = np.array(W); nn = fbm(W[..., 0] * 1.0 + W[..., 1] * .8, W[..., 2] - W[..., 1] * .6, 7, 5, 77, .55, True) - .45; ctr = np.array([fr(s)[0] + V(0, 5, 0) for s in ss])[:, None]; dv = W - ctr; dv /= np.linalg.norm(dv, axis=2)[..., None]; n2 = fbm(W[..., 0] * .8 + W[..., 1], W[..., 2] - W[..., 1] * .5, 19, 4, 76, .55, True) - .45; edge = np.clip(np.linspace(0, 1, 40)[None] * 2.6 - 1.4, 0, 1); W2 = W + dv * (np.clip(nn * 3.4, -1.0, 2.4) + edge * n2 * 9)[..., None]
    f2 = fbm(W[..., 0], W[..., 2] + W[..., 1], 3, 4, 78); f3 = fbm(W[..., 0] + W[..., 1] * .5, W[..., 2], 11, 4, 79); top = np.linspace(0, 1, 40)[None] > .58
    dn, dk = np.gradient(W2, axis=0), np.gradient(W2, axis=1); no = np.cross(dn, dk); no /= np.linalg.norm(no, axis=2)[..., None]; lev = T.sstep(.62, .84, abs(no[..., 1]) + .25 * f3) * top; shade = np.where(top, 1, .5 + .5 * np.linspace(0, 1, 40)[None] / .58)
    col = (rgb('66645c') * (1 - lev[..., None]) + rgb('46523a') * lev[..., None]) * (1 + .45 * f2 + .5 * f3)[..., None] * shade[..., None]; al = .5 * lev
    M = Mesh(); M.surf('terrain', W2 - O, np.dstack((col, al)).reshape(-1, 4), flip=u > 0, two=True); g = SC.node('Falls', -1, O); SC.node('Overhang', g, mesh=M, col=1)
    # water: a wide veil from the lip, broken strands in front
    def sheet(a, b, x0, x1, n, seed, al):
        P_ = []; C = []; uv = []
        for k, s in enumerate(np.linspace(a, b, n)):
            p, R, _ = fr(s); e = m.sin(m.pi * k / (n - 1))
            for t in np.linspace(0, 1, 16): y = 10.6 - 46 * t ** 1.55; x = -(x0 + (x1 - x0) * t ** .6) - .5 * m.sin(k * 1.7 + seed); P_.append(p + R[:, 0] * x * u + V(0, y, 0)); C.append((1, 1, 1, al * e * (.75 + .25 * t) * min(1, t * 9 + .35))); uv.append((s * .16 + seed * .37, t ** .72 * 4.2))
        M.surf('fall', np.array(P_).reshape(n, 16, 3) - O, np.array(C), uv, two=False)
    M = Mesh(); sheet(2974, 3007, 9.9, 12.6, 18, 0, .92); sheet(2978, 3002, 10.4, 14.4, 12, 3, .6); SC.node('Water', g, mesh=M, shadow=False)
    M = Mesh(); r_ = np.random.default_rng(3)
    for k in range(16): s = r_.uniform(2968, 3012); p, R, _ = fr(s); y = r_.uniform(-32, -20); M.quad('mist', p + R[:, 0] * -u * r_.uniform(11, 19) + V(0, y, 0) - O, 17, 13, Ry(r_.uniform(0, 180)), col=(1, 1, 1, .34), two=True)
    SC.node('Mist', g, mesh=M, shadow=False)
    # exhibit on the water side
    n = anchor(4, 'Hydro', -1, 5.9, -1.5); so, de = Mesh(), Mesh(); console(so, 2.3); board(de, 'hydro', -2.35, R=Ry(-20)); gt = dial('hydro.gate', n, 0, 3, 0); ld = dial('hydro.load', SC.node('Load', n), 0, 3, 3); cv = dial('hydro.cover', SC.node('Cover', n), 0, 1, 0)
    button(n, 'GateLess', -.95, .02, 'gate_l', gt, -1, D=de); button(n, 'GateMore', -.67, .02, 'gate_r', gt, 1, D=de); button(n, 'LampLess', -.2, .02, 'lamps_l', ld, -1, D=de); button(n, 'LampMore', .08, .02, 'lamps_r', ld, 1, D=de); button(n, 'CoverBtn', .92, .02, 'cover', cv, 1, D=de)
    de.box('steel', (.0, 1.42, .55), (2.1, .56, .06), Rx(-6), NV, .01); ga = [gauge(n, de, k, 'g_' + k, (x, 1.43, .505), .19, Rx(-6)) for k, x in (('flow', -.76), ('power', -.26), ('short', .24))]
    # control box with a hinged back: rows of lamps
    bx = Mesh(); so.box('steel', (.78, 1.43, .62), (.5, .5, .16), Rx(-6), '3d4a50'); hg = SC.node('Lid', n, (.53, 1.68, .5), Rx(-6), Mesh().box('steel', (.25, -.25, 0), (.5, .5, .015), col='53636a').box('brass', (.44, -.25, -.012), (.03, .12, .02))); led = {}
    for r0, (nm, cnt) in enumerate((('gate', 3), ('permit', 1), ('load', 3))):
        fz = .505 - .1051 * (.15 - .135 * r0) - .006; sign(bx, nm, (.65, 1.57 - .135 * r0, fz), .2, Rx(-6))
        for q in range(cnt): L = Mesh(); L.ball('glow', V(0, 0, 0), .022, 8, ('5fd0ff', '7be08a', 'ffb648')[r0]); led.setdefault(nm, []).append(SC.nodes[SC.node(f'Led_{nm}{q}', n, (.82 + q * .075, 1.57 - .135 * r0, fz + .004), None, L, off=True)]['path']); bx.lathe('steel', [(.028, 0), (.028, .006), (0, .006)], 10, (.82 + q * .075, 1.57 - .135 * r0, fz + .012), Rx(-96), '22292d')
    SC.node('BoxFace', n, mesh=bx)
    # flume, sluice and overshot wheel outside the rail
    wz = 2.95; wx = 1.2; fl = Mesh(); fl.box('timber', (wx + 2.6, 3.35, wz), (4.6, .06, .8), Rz(2)); [fl.box('timber', (wx + 2.6, 3.52, wz + sz * .4), (4.6, .34, .06), Rz(2)) for sz in (-1, 1)]; [fl.beam('timber', (wx + x, -2.5, wz + sz * .5), (wx + x, 3.3, wz + sz * .4), .14, col=(.62, .56, .5)) for x in (1.9, 4.5) for sz in (-1, 1)]; [fl.beam('timber', (wx + sz * .0, -3, wz + sz * .72), (wx, 1.75, wz + sz * .72), .22, .24, (.62, .56, .5)) for sz in (-1, 1)]; fl.box('timber', (wx, 1.42, wz - .72), (.6, .18, .24)); fl.box('timber', (wx, 1.42, wz + .72), (.6, .18, .24))
    fl.beam('timber', (-1.2, -.5, .9), (4.6, -.5, .9), .3, .5, (.62, .56, .5)); fl.beam('timber', (0, -.7, .9), (0, -.7, 4.2), .22, .3, (.6, .54, .48)); fl.beam('timber', (2.6, -.7, .9), (2.6, -.7, 4.2), .22, .3, (.6, .54, .48))
    for x in np.arange(-2.4, 5.0, 1.45): fl.tube('timber', [(x, -.3, 1.45), (x, 1.02, 1.45)], .06, 7)
    for h_ in (.95, .5): fl.tube('steel', [(-2.4, h_, 1.45), (4.85, h_, 1.45)], .025, 6, '3d4448')
    SC.node('Flume', n, mesh=fl); gate = SC.node('Gate', n, (wx + .9, 3.4, wz), Rz(2), Mesh().box('brass', (0, .24, 0), (.05, .5, .74)).pole('brass', (0, .45, 0), (0, 1.0, 0), .02).torus('brass', .14, .016, 20, 6, (0, 1.0, 0), Rx(90)))
    Wm = Mesh(); R0 = 1.6
    for sz in (-1, 1):
        Wm.torus('brass', R0, .045, 40, 6, (0, 0, sz * .34)); Wm.torus('brass', R0 - .3, .03, 36, 5, (0, 0, sz * .34)); q = np.linspace(0, 2 * m.pi, 37); Wm.surf('timber', np.stack((np.column_stack((np.cos(q), np.sin(q), 0 * q)) * (R0 - .3) + V(0, 0, sz * .34), np.column_stack((np.cos(q), np.sin(q), 0 * q)) * R0 + V(0, 0, sz * .34)), 1), (.8, .72, .64), two=True)
        for k in range(8): a = k * m.pi / 4; Wm.beam('timber', (0, 0, sz * .34), (m.cos(a) * (R0 - .15), m.sin(a) * (R0 - .15), sz * .34), .09, .07, (.75, .66, .58))
    for k in range(20): a = k * m.pi / 10; d = V(m.cos(a), m.sin(a), 0); e = V(m.cos(a + .2), m.sin(a + .2), 0); Wm.box('timber', (d * (R0 - .3) + e * R0) / 2, (np.linalg.norm(e * R0 - d * (R0 - .3)), .035, .66), look((0, 0, 1), np.cross((0, 0, 1), unit(e * R0 - d * (R0 - .3)))), (.82, .74, .66))
    Wm.pole('steel', (0, 0, -.95), (0, 0, .95), .07, n=12, col='3b4145'); Wm.lathe('brass', [(.0, .1), (.17, .1), (.2, .06), (.2, -.06), (.17, -.1), (0, -.1)], 20, (0, 0, -.34), Rx(90)); wh = SC.node('Wheel', n, (wx, 1.62, wz), None, Wm, tag='spin')
    jets = []
    for lv in range(1, 4):
        J = Mesh(); w_ = .12 + .16 * lv; J.surf('stream', np.array([[(x, 3.4 + .03 * lv, wz + z) for z in (-w_ / 2 - .08, w_ / 2 + .08)] for x in np.linspace(wx + 4.8, wx + .55, 6)]), (1, 1, 1, .8), [(z, k * .9) for k in range(6) for z in (0, 1)]); t = np.linspace(0, 1, 9); J.surf('fall', np.array([[(wx + .55 - .75 * a - .1, 3.42 - .55 * a * a - .0 * a, wz + z) for z in (-w_ / 2, w_ / 2)] for a in t]), (1, 1, 1, .9), [(z * .15 * lv, a * .5) for a in t for z in (0, 1)], two=True); J.surf('fall', np.array([[(wx - 1.45 - .5 * a, .9 - 7 * a, wz + z) for z in (-.3, .3)] for a in t]), (1, 1, 1, .35 + .15 * lv), [(z * .15 * lv, a * 1.6) for a in t for z in (0, 1)], two=True); jets.append(SC.nodes[SC.node('Jet%d' % lv, n, mesh=J, off=True, shadow=False)]['path'])
    WIRE['hydro'] = dict(gate=gt, load=ld, cover=cv, wheel=SC.nodes[wh]['path'], sluice=SC.nodes[gate]['path'], lid=SC.nodes[hg]['path'], needles=ga, lamps=lam, jets=jets, leds=led); finish(n, so, de)
    # hut on the far bank
    p = lateral(3108, 7.4); _, R, up = fr(3108); h = SC.node('FarHut', -1, p, look(R[:, 0] * -up)); a, b, L = Mesh(), Mesh(), Mesh(); a.box('stone', (0, .05, 0), (4.6, .5, 4)); a.box('timber', (0, 1.5, 1.8), (4.2, 2.6, .16)); [a.box('timber', (sx * 2.05, 1.5, 0), (.16, 2.6, 3.7)) for sx in (-1, 1)]; [a.box('timber', (sx * 1.45, 1.5, -1.8), (1.3, 2.6, .16)) for sx in (-1, 1)]; a.box('timber', (0, 2.6, -1.8), (1.7, .5, .16)); [a.box('shingle', (0, 3.45, sg * 1.15), (5.2, .1, 2.75), Rx(sg * 30)) for sg in (-1, 1)]; [a.flat('timber', [(sx * 2.05, 2.8, -1.9), (sx * 2.05, 2.8, 1.9), (sx * 2.05, 4.0, 0)], [(0, 1, 2), (0, 2, 1)]) for sx in (-1, 1)]; a.box('timber', (0, .75, 1.35), (3.4, .07, .5)); lantern(b, L, (0, 2.6, -2.2)); finish(h, a, b); SC.node('Glow', h, mesh=L)

# ---- CP08 wind platform
def platform(i, name, side, w, d, dist, rail_=True, mat='grate'):
    n = anchor(i, name, side, dist, 0); a, b = Mesh(), Mesh(); a.box(mat, (0, -.06, d / 2), (w, .12, d)); [b.box('steel', (x, -.2, d / 2), (.12, .2, d), col='4a5358') for x in np.linspace(-w / 2 + .1, w / 2 - .1, 4)]; [b.beam('steel', (x, -.25, d * .92), (x, -d * .8, -.4), .12, col='4a5358') for x in (-w / 2 + .3, w / 2 - .3)]
    if rail_:
        def run(p, q):
            L = m.dist(p, q); k = max(1, round(L / 1.5)); [b.box('steel', (p[0] + (q[0] - p[0]) * t, .5, p[1] + (q[1] - p[1]) * t), (.05, 1.1, .05), col='5b6469') for t in np.linspace(0, 1, k + 1)]; [b.beam('steel', (p[0], h, p[1]), (q[0], h, q[1]), .05 if h > 1 else .022, col='7c868b') for h in (1.06, .75, .45, .15)]; c = Mesh(); a.at().surf('none', np.array([[(p[0], 0, p[1]), (p[0], 1.05, p[1])], [(q[0], 0, q[1]), (q[0], 1.05, q[1])]]), two=True)
        run((-w / 2, .7), (-w / 2, d)); run((-w / 2, d), (w / 2, d)); run((w / 2, d), (w / 2, .7))
    SC.node('Floor', n, mesh=a, col=1); SC.node('Frame', n, mesh=b); return n
def wind():
    n = platform(8, 'Wind', -1, 9, 6.2, 6.7); so, de = Mesh(), Mesh(); o = SC.node('Desk', n, (0, 0, 3.1)); console(so, 1.5); board(de, 'wind', -1.8, R=Ry(-20)); pt = dial('wind.arrow', o, 0, 15, 0, True); button(o, 'Left', -.55, .02, 'left', pt, -1, D=de); button(o, 'Right', .55, .02, 'right', pt, 1, D=de)
    p, R = on_top(0, .02); M = de.at(p, R); u = UV['rose']; k = 40; q = np.linspace(0, 2 * m.pi, k + 1); cu, cv, ru, rv = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2, (u[2] - u[0]) * .495, (u[3] - u[1]) * .495; n_world = SC.nodes[n]['R']; Rw = SC.nodes[CP[8]]['R'] @ n_world; nor = Rw.T @ V(0, 0, 1); ya = m.atan2(nor[0], nor[2])
    M.put('sign', [(0, .006, 0)] + [(.2 * m.sin(a), .006, .2 * m.cos(a)) for a in q], [(0, 1, 0)] * (k + 2), [(cu, cv)] + [(cu + ru * m.sin(a - ya), cv + rv * m.cos(a - ya)) for a in q], [[0, j, j + 1] for j in range(1, k + 1)]); M.torus('brass', .21, .014, 40, 6, R=Rx(90))
    ar = Mesh(); ar.flat('brass', [(-.012, .03, -.17), (-.012, .03, .1), (-.04, .03, .1), (0, .03, .19), (.04, .03, .1), (.012, .03, .1), (.012, .03, -.17)], [(0, 1, 2, 3, 4, 5, 6)], (1, .8, .6)); ar.lathe('brass', [(.025, .0), (.022, .045), (0, .05)], 14); arrow = SC.node('Arrow', o, p, R, ar); ok = lampbox(o, 'Upwind', (0, 1.36, .56), 'upwind', .6, Rx(-8)); de.box('timber', (0, 1.36, .59), (.7, .28, .04), Rx(-8), (.75, .7, .66)); gw = gauge(o, de, 'Speed', 'g_wind', (.62, 1.42, .52), .16, Rx(-8)); finish(o, so, de)
    ms = Mesh(); ms.tube('steel', [(0, -.1, 0), (0, 3.6, 0), (0, 6.6, 0)], [.075, .06, .045], 10, '9aa5ab'); [ms.tube('steel', [(0, 5.2, 0), (2.6 * m.cos(a), 0, 2.6 * m.sin(a))], .009, 4, '6b7377', False) for a in (.6, 2.6, 4.7)]; [ms.lathe('steel', [(.08, 0), (.08, .06), (.05, .08)], 12, (0, y, 0)) for y in (1.2, 4.7, 6.3)]; mast = SC.node('Mast', n, (2.9, 0, 4.4)); SC.node('Pole', mast, mesh=ms)
    vn = SC.node('Vane', mast, (0, 4.85, 0), None, None); S1 = Mesh(); S1.pole('steel', (0, 0, 0), (0, 0, .5), .02, col='6b7377'); N_ = 15
    for k in range(5): z0, z1 = .5 + k * .5, 1.0 + k * .5; q = np.linspace(0, 2 * m.pi, N_); rr = lambda z: .27 - .045 * (z - .5); S1.surf('flag', np.stack([np.column_stack((np.cos(q) * rr(z), np.sin(q) * rr(z), 0 * q + z)) for z in np.linspace(z0, z1, 3)]), np.array([(1, 1, 1, (z - .5) * .4) if k % 2 else (1, 1, 1, (z - .5) * .4) for z in np.linspace(z0, z1, 3) for _ in q]) * (np.array([*rgb('f3f0e8'), 1]) / rgb(OR).tolist().__add__([1]) if k % 2 else 1), two=True)
    S1.torus('steel', .27, .014, 20, 5, (0, 0, .5)); sock = SC.node('Sock', vn, mesh=S1); C = Mesh()
    for k in range(3): a = k * m.tau / 3; C.pole('steel', (0, 0, 0), (.62 * m.cos(a), 0, .62 * m.sin(a)), .014, col='6b7377'); d = V(m.cos(a), 0, m.sin(a)); t = V(-m.sin(a), 0, m.cos(a)); R_ = look((0, 1, 0), t); q = [(0.14 * m.sin(x), .14 * m.cos(x)) for x in np.linspace(0, m.pi / 2, 7)]; C.lathe('brass', q[::-1], 14, d * .7, np.column_stack((d, t, np.cross(d, t)))); C.lathe('brass', [(r_ * .96, y * .96) for r_, y in q], 14, d * .7, np.column_stack((d, t, np.cross(d, t))), (.6, .5, .4))
    C.lathe('brass', [(.06, -.05), (.06, .05), (0, .09)], 14); cups = SC.node('Cups', mast, (0, 6.65, 0), None, C, tag='spin'); fl = []
    for k in range(6): q = SC.node('Flag%d' % k, CP[8], (UP[8] * (6.2 if k % 2 else -6.2), 0, 10 + k * 5.5 if k < 3 else -10 - (k - 3) * 5.5)); D = Mesh(); D.tube('steel', [(0, -.6, 0), (0, 4.2, 0)], .035, 8, '9aa5ab'); D.ball('brass', V(0, 4.24, 0), .06, 8); SC.node('Pole', q, mesh=D); F = Mesh(); xs, ys = np.linspace(0, 1.5, 9), np.linspace(0, .7, 4); F.surf('flag', np.array([[(0, 4.05 - y * (1 - x * .3), .05 + x) for y in ys] for x in xs]), np.array([(1, 1, 1, x / 1.5) for x in xs for y in ys]), [(y, x / 1.5) for x in xs for y in ys], two=False); f_ = SC.node('Cloth', q, mesh=F); fl.append(SC.nodes[f_]['path'])
    WIRE['wind'] = dict(arrow=pt, needle=SC.nodes[arrow]['path'], vane=SC.nodes[vn]['path'], cups=SC.nodes[cups]['path'], flags=fl, ok=ok, speed=gw, yaw=round(m.degrees(ya), 3))

# ---- CP12 cloud table: a true 1:4200 model of this mountain
def cloud():
    n = platform(12, 'Cloud', -1, 10, 7.5, 6.7); o = SC.node('Desk', n, (0, 0, 2.6)); so, de = Mesh(), Mesh(); K = 41; R0 = .95; sc = R0 / 5600.
    g = np.linspace(-1, 1, K); X, Z = np.meshgrid(g * 5600, g * 5600); Y = T.natural(X, Z); rr = np.hypot(X, Z) / 5600; y = (Y + 3300) * sc * 1.35; Pm = np.stack((X * sc, y + .02, Z * sc), -1); alt = Y + 5649; c = np.where((alt > 5000)[..., None], rgb('e9eef2'), np.where((alt > 3700)[..., None], rgb('7a7a72'), rgb('4b6246'))) * (1 + .3 * fbm(X, Z, 900, 3, 7))[..., None]
    tb = SC.node('Model', o, (0, .98, 1.25)); M = Mesh(); M.surf('paint', Pm.transpose(0, 1, 2), np.dstack((c, np.ones_like(rr))).reshape(-1, 4)); ed = np.concatenate((Pm[0, :], Pm[1:, -1], Pm[-1, -2::-1], Pm[-2::-1, 0])); M.surf('timber', np.stack((ed * V(1, 0, 1) - V(0, .06, 0), ed), 1), (.7, .62, .55), two=True); SC.node('Relief', tb, mesh=M); so.box('timber', (0, .9, 1.25), (2.05, .1, 2.05), bev=.02); [so.box('timber', (sx * .85, .43, 1.25 + sz * .85), (.13, .86, .13), col=(.75, .7, .65)) for sx in (-1, 1) for sz in (-1, 1)]
    peaks = [(-10, 5090), (1750, 4650), (-2700, 3900), (3300, 3000), (-3900, 1700), (4100, 700), (-4300, -900)]; hh = []; pn = []
    for k, (a, b) in enumerate(peaks): zz = float(T.natural(a, b)); hh.append(zz); L = Mesh(); L.ball('glow', V(0, .03, 0), .016, 8, (1, .62, .25)); pn.append(SC.nodes[SC.node('Peak%d' % k, tb, (a * sc, (zz + 3300) * sc * 1.35 + .02, b * sc), None, L, off=True)]['path']); D = Mesh()
    C = Mesh(); g = np.linspace(-1, 1, 25); X, Z = np.meshgrid(g, g); w = fbm(X, Z, .45, 4, 5); rr = 1 + .10 * np.sin(np.arctan2(Z, X) * 5 + 1) + .06 * np.sin(np.arctan2(Z, X) * 9); mx = np.maximum(np.maximum(abs(X), abs(Z)), 1e-6); sc_ = mx / np.maximum(np.hypot(X, Z), 1e-6); sc_ = .55 * sc_ + .45; C.surf('cloudpaper', np.stack((X * sc_ * rr * R0 * 1.08, .035 * w * (1 - .4 * mx), Z * sc_ * rr * R0 * 1.08), -1), np.dstack((np.ones((25, 25, 3)) * .97, np.clip(.86 + w * .3, 0, .96))).reshape(-1, 4), two=True); cl = SC.node('CloudSheet', tb, (0, .4, 0), None, C, shadow=False); [de.pole('brass', (sx * 1.0, .95, 1.25 + sz * 1.0), (sx * 1.0, 2.55, 1.25 + sz * 1.0), .012, n=6) for sx in (-1, 1) for sz in (-1, 1)]
    # row of seven count lamps on the desk
    console(so, 1.6, .02); dl = dial('cloud.base', o, 0, 8, 3); button(o, 'Lower', -.6, .02, 'cloud_l', dl, -1, z=.02, D=de); button(o, 'Raise', .6, .02, 'cloud_r', dl, 1, z=.02, D=de); cnt = []
    for k in range(7): p, R = on_top(-.3 + k * .1, 0, .02); de.at(p, R).lathe('brass', [(.034, 0), (.034, .012), (.026, .012), (.024, .004)], 14); L = Mesh(); L.lathe('glow', [(.024, .006), (.018, .02), (0, .024)], 12, col=(1, .66, .28)); cnt.append(SC.nodes[SC.node('Count%d' % k, o, p, R, L, off=True)]['path'])
    board(de, 'cloud', -2.1, R=Ry(-20), z=1.3); WIRE['cloud'] = dict(base=dl, sheet=SC.nodes[cl]['path'], peaks=pn, count=cnt, heights=[round(v, 1) for v in hh], levels=[-3100, -2300, -1500, -700, 100, 900, 1700, 2500, 3300], scale=sc * 1.35); finish(o, so, de)

# ---- ice: gate, library, exit
def tunnel(name, s0, s1, rx, h, seed, skylight=0., thick=2.4, flare=1.6):
    ss = np.arange(s0, s1 + .1, 2.5); K = 30; c0 = fr((s0 + s1) / 2)[0]; n = SC.node(name, -1, c0); I, O_ = [], []; Ci = []
    for s in ss:
        p, R, up = fr(s); e = min((s - s0), (s1 - s)); w = np.interp(s, S, HW) + rx + flare * m.exp(-e / 5.); q = np.linspace(-.22, m.pi + .22, K); H = h * (1 + .25 * m.exp(-e / 5.)); a, b = [], []
        for t in q: cx, sy = m.cos(t), m.sin(t); x = w * np.sign(cx) * abs(cx) ** .8; y = H * np.sign(sy) * abs(sy) ** .75; d = unit(V(cx, sy * .9, 0)); v = p + R @ V(x, y, 0); k = fbm([v[0] + v[1] * .7], [v[2] - v[1] * .4], 9, 4, seed, .5, True)[0] - .45; k2 = m.sin(v[1] * 2.6 + 2 * k) * .12; a.append(v - R @ d * (-k * 2.0 + k2)); tt = thick * (1 + .5 * k) * min(1, .25 + e / 9.); b.append(a[-1] + R @ d * tt)
        I.append(a); O_.append(b)
    I, O_ = np.array(I) - c0, np.array(O_) - c0; M = Mesh(); dep = np.linspace(0, 1, K); mid = len(ss) // 2
    c = np.ones((len(ss), K, 4)); e = np.minimum(np.arange(len(ss)), np.arange(len(ss))[::-1]) / max(1, mid); c[..., 0] = np.interp(e, [0, 1], [1., .62])[:, None]; c[..., 1] = np.interp(e, [0, 1], [1., .84])[:, None]; c[..., 3] = 1
    cut = np.zeros((len(ss), K), bool)
    if skylight: cut = (abs(np.arange(len(ss)) - mid) < skylight / 2.5)[:, None] & (abs(np.arange(K) - (K - 1) / 2) < 2.6)[None]
    def sheet(mat, G, col, flip):
        a = np.arange(G.shape[0] * K).reshape(-1, K); ok = ~(cut[:-1, :-1] & cut[1:, 1:]); q = np.stack((a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]), -1)[ok]; t = np.vstack((q[:, :3], q[:, [0, 2, 3]])); v = G.reshape(-1, 3); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); N = np.zeros_like(v); [np.add.at(N, t[:, i], fn) for i in range(3)]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        uv = np.stack(np.meshgrid(np.arange(K) * .8, np.arange(G.shape[0]) * 2.5), -1).reshape(-1, 2); (t, N) = (t[:, ::-1], -N) if flip else (t, N); M.put(mat, v, N, uv, t, col.reshape(-1, 4))
    ctr = np.array([fr(s)[0] for s in ss]) - c0 + V(0, h * .4, 0); test = np.cross(I[1, 5] - I[0, 5], I[0, 6] - I[0, 5]) @ (ctr[0] - I[0, 5]) > 0
    sheet('icewall', I, c, not test); so = np.ones((len(ss), K, 4)) * V(.86, .91, .95, 1); sheet('terrain', O_, so, test)
    for k in (0, -1):
        L = np.stack((I[k], O_[k]), 1); t = np.cross(L[1, 0] - L[0, 0], L[0, 1] - L[0, 0]) @ ((ctr[0] - ctr[1]) if k == 0 else (ctr[1] - ctr[0])) > 0; M.surf('icewall', L, np.array([(.9, .97, 1, 1), (1, 1, 1, 0)] * len(L)), flip=not t)
    SC.node('Shell', n, mesh=M, col=1); return n, ctr, mid
def ice():
    tunnel('IceGate', 11240, 11262, 1.5, 6.4, 5, thick=3.4, flare=2.2); n, ctr, mid = tunnel('IceLibrary', 11925, 12085, 3.4, 9.5, 6, skylight=14, thick=3.0, flare=2.6); tunnel('IceExit', 12728, 12768, 1.7, 6.6, 7, thick=2.6, flare=2.4)
    M = Mesh(); p = SC.nodes[CP[16]]['pos'] - SC.nodes[n]['pos']; R = SC.nodes[CP[16]]['R']; r = np.random.default_rng(8)
    for k in range(5): M.at(p + V(0, 0, 0), R).surf('beam', np.array([[(-2 + k * .9 + a * .7, 13, -6 + k * 3), (-4.5 + k * .9 + a * 2.0, 0, -7.5 + k * 3)] for a in (0, 1)]), np.array([(.75, .93, 1, .5), (.75, .93, 1, .0)] * 2), [(0, 1), (0, 0), (1, 1), (1, 0)], two=True)
    SC.node('Shafts', n, mesh=M, shadow=False); M = Mesh()
    for k in range(60):   # columns and icicles
        z = r.uniform(-70, 70); s = 12000 + z; q, Rq, _ = fr(s); w = np.interp(s, S, HW); side = r.choice((-1, 1)); x = side * (w + r.uniform(.6, 1.9)); b = q + Rq @ V(x, 0, 0) - SC.nodes[n]['pos']; h = r.uniform(.6, 2.6); rad = r.uniform(.12, .4)
        if r.random() < .6: M.tube('ice', [b - V(0, .5, 0), b + V(0, h * .4, 0), b + V(r.normal(0, .1), h, r.normal(0, .1))], [rad, rad * .7, .02], 6, (.85, .97, 1, 1))
        else: t = b + V(-side * Rq[0, 0] * .8, r.uniform(6.5, 8.5), -side * Rq[2, 0] * .8); M.tube('ice', [t + V(0, 1.5, 0), t, t - V(0, h, 0)], [rad * .7, rad * .5, .01], 6, (.9, .98, 1, 1))
    SC.node('Icicles', n, mesh=M)
    a = anchor(16, 'Core', 1, 5.5, 1.5); so, de = Mesh(), Mesh(); console(so, 2.6, .15); board(de, 'ice', -2.5, R=Ry(-20), z=.8); ld = dial('ice.light', a, 0, 8, 0); button(a, 'Left', -1.05, .02, 'light_l', ld, -1, z=.15, D=de); button(a, 'Right', 1.05, .02, 'light_r', ld, 1, z=.15, D=de); L = 3.2; r0 = .24; y = 1.42; z = .95
    q = np.linspace(0, 2 * m.pi, 29); xs = np.linspace(-L / 2, L / 2, 25); C = Mesh(); C.surf('core', np.array([[(x, y + r0 * m.sin(t), z + r0 * m.cos(t)) for t in q] for x in xs]), (1, 1, 1, .5), [(x * 1.4, t / 6.28 * 1.1) for x in xs for t in q], two=False, flip=True); SC.node('Ice', a, mesh=C, shadow=False)
    for sx in (-1, 1): de.lathe('brass', [(r0 + .01, -.08), (r0 + .06, -.08), (r0 + .06, .08), (r0 + .01, .08)], 30, (sx * L / 2, y, z), Rz(90)); de.lathe('brass', [(0, .02), (r0 + .04, .02), (r0 + .04, -.01)], 30, (sx * (L / 2 + .07), y, z), Rz(-90 * sx)); de.lathe('brass', [(0, .0), (r0 + .04, .0)], 30, (sx * (L / 2 + .06), y, z), Rz(90 * sx), col=(.75, .7, .6), inner=True); so.box('timber', (sx * L / 2, .58, z), (.16, 1.16, .5), bev=.02); so.box('timber', (sx * L / 2, 1.18, z), (.2, .1, .62))
    de.pole('brass', (-L / 2, y - .42, z - .34), (L / 2, y - .42, z - .34), .018); de.pole('brass', (-L / 2, y - .42, z + .34), (L / 2, y - .42, z + .34), .018); bands = []; r = np.random.default_rng(12)
    for k in range(9):
        B = Mesh(); xc = -1.36 + k * .34
        for j in range(5): x = xc + r.uniform(-.13, .13); B.surf('band', np.array([[(x + .03 * m.sin(3 * t), y + r0 * .93 * m.sin(t), z + r0 * .93 * m.cos(t)) for t in q], [(x + r.uniform(.008, .03) + .03 * m.sin(3 * t), y + r0 * .93 * m.sin(t), z + r0 * .93 * m.cos(t)) for t in q]]), (1, 1, 1, .055), two=True)
        for j in range(26): B.ball('band', V(xc + r.uniform(-.16, .16), y + r.uniform(-.17, .17), z + r.uniform(-.15, .15)), r.uniform(.004, .011), 5, (.85, .97, 1, .35))
        bands.append(SC.nodes[SC.node('Band%d' % k, a, mesh=B, off=True, shadow=False)]['path'])
    LT = Mesh(); LT.box('brass', (0, -.42, 0), (.16, .07, .8)); LT.box('brass', (0, -.1, .38), (.1, .62, .05)); LT.box('glow', (0, .02, .35), (.07, .34, .01), col=(.85, .95, 1)); car = SC.node('Carriage', a, (-1.36, y, z), None, LT); SC.node('Lamp', car, (0, .0, .3), tag='light2'); wb = []; W = SC.nodes[a]; 
    for k in range(9):   # the same strata in the wall behind
        B = Mesh(); xc = (k - 4) * 1.15; tt, ww = np.linspace(-.85, .85, 13), np.linspace(-1, 1, 7)
        for lv in range(6):
            y0 = 1.5 + .62 * lv + .1 * m.sin(lv * 2.3); wd = (.05, .13, .07, .18, .06, .11)[lv]; X_ = xc + tt; cy = y0 + .16 * np.sin(X_ * .8 + lv * .7) + .05 * np.sin(X_ * 2.9 + lv); B.surf('band', np.array([[(x, c_ + w_ * wd, 4.05 - .05 * lv + .3 * m.sin(x * .7)) for w_ in ww] for x, c_ in zip(X_, cy)]), np.array([(1, 1, 1, .16 * (1 - (abs(t) / .85) ** 2) * (1 - w_ * w_)) for t in tt for w_ in ww]), [(x * .5, w_ * .1) for x in X_ for w_ in ww], two=True)
        wb.append(SC.nodes[SC.node('Wall%d' % k, a, mesh=B, off=True, shadow=False)]['path'])
    WIRE['ice'] = dict(light=ld, carriage=SC.nodes[car]['path'], bands=bands, walls=wb, x0=-1.36, step=.34); finish(a, so, de)

# ---- CP19 dark hut over the trail, CP20 dome
def passage(i, name, L, w, h, skylight=True):
    n = SC.node(name, CP[i]); a, b = Mesh(), Mesh(); L2 = L / 2
    for sx in (-1, 1): a.box('stone', (sx * (w / 2 + .25), h / 2 - .3, 0), (.5, h + .6, L), bev=.02)
    for sz in (-1, 1): a.box('stone', (sz * 0, h + .55, sz * (L2 - .25)), (w + 1, 1.1, .5)); [a.box('stone', (sx * (w / 2 - .55), h / 2 - .3, sz * (L2 - .25)), (1.1, h + .6, .5)) for sx in (-1, 1)]; b.box('timber', (0, h, sz * (L2 - .25)), (w - 1.9, .2, .58), col=(.55, .48, .42))
    if skylight: a.box('shingle', (0, h + 1.1, 0), (w + 1.6, .14, L + 1.2)) if False else [a.box('shingle', (sx * (w / 4 + .55), h + 1.12, 0), (w / 2 + .1, .14, L + 1.2)) for sx in (-1, 1)]; [a.box('shingle', (0, h + 1.12, sz * (L / 4 + .75)), (1.2, .14, L / 2 - .4)) for sz in (-1, 1)]; b.at((0, h + 1.1, 0)).put('beam', [(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5), (-1.1, -h - 1.1, -1.3), (.7, -h - 1.1, -1.3), (.7, -h - 1.1, .5), (-1.1, -h - 1.1, .5)], [(0, 1, 0)] * 8, [(0, 1)] * 4 + [(0, 0)] * 4, [[k, (k + 1) % 4, 4 + k] for k in range(4)] + [[(k + 1) % 4, 4 + (k + 1) % 4, 4 + k] for k in range(4)], np.array([(1, .9, .75, .5)] * 4 + [(1, .9, .75, 0)] * 4))
    [a.box('timber', (sx * (w / 2 - .3), .45, 0), (.4, .07, L - 3), bev=.01) for sx in (-1, 1)]; finish(n, a, b); return n
def stars():
    passage(19, 'DarkHut', 12, 10.4, 3.7); n = anchor(20, 'Dome', 1, 11.8, 0); a, b = Mesh(), Mesh(); R0 = 5.; q = np.linspace(0, 2 * m.pi, 49); arc = 34; H = 2.3
    a.lathe('stone', [(6.3, -1.6), (6.3, -.1), (0, -.1)], 40); a.lathe('deck', [(R0 - .1, 0), (0, 0)][::-1], 40) if False else a.disc('deck', R0 - .05, 40, (0, .0, 0), Rx(-90))
    st = m.radians(-90 + arc / 2); sw = 360 - arc
    for r1, r2, mat in ((R0 + .3, R0, 'stone'),): o = a.at((0, 0, 0), Ry(-(m.degrees(st)))); o.lathe('stone', [(r1, -.2), (r1, H)], 44, arc=sw); o.lathe('paint', [(r2 - .01, H + .16), (r2 - .01, -.1)], 44, arc=sw, col='2a3036', inner=True); o.lathe('stone', [(r1 + .12, H - .12), (r1 + .12, H + .1), (r2, H + .1)], 44, arc=360); o.lathe('stone', [(r2, H - .12), (r1 + .12, H - .12)], 44, arc=360)
    dome = [(R0 * m.cos(t), H + .1 + R0 * m.sin(t)) for t in np.linspace(0, m.pi / 2, 14)]; Dm = Mesh(); slot = 26
    Dm.at((0, 0, 0), Ry(-(90 + slot / 2) + 180)).lathe('steel', [(r_ * 1.03, H + .1 + (y_ - H - .1) * 1.03) for r_, y_ in dome[:-1]] + [(.02, H + .1 + R0 * 1.03)], 44, col='c9d3d8', arc=360 - slot); Dm.at((0, 0, 0), Ry(-(90 + slot / 2) + 180)).lathe('dome', dome[::-1], 44, arc=360 - slot, col='11161d', inner=True); cp = [(R0 * m.sin(t), H + .1 + R0 * m.cos(t)) for t in np.linspace(0, m.radians(19), 6)]; Dm.lathe('steel', [(r_ * 1.035, H + .1 + (y_ - H - .1) * 1.035) for r_, y_ in cp][::-1], 40, col='c9d3d8'); Dm.lathe('dome', [(r_ * .995, H + .1 + (y_ - H - .1) * .995) for r_, y_ in cp], 40, col='11161d', inner=True); dn = SC.node('Cupola', n, mesh=Dm)
    [a.box('timber', (sx * 1.62, 1.1, -R0 - .1), (.25, 2.5, .6), col=(.6, .52, .46)) for sx in (-1, 1)]; a.box('timber', (0, 2.36, -R0 - .1), (3.5, .22, .7), col=(.6, .52, .46)); shs = []
    for k in range(4):   # shutter leaves close from the top
        t0, t1 = m.pi / 2 - k * m.pi / 8, m.pi / 2 - (k + 1) * m.pi / 8; Q = np.array([[(R0 * 1.012 * m.cos(t) * m.sin(g), H + .1 + R0 * 1.012 * m.sin(t), R0 * 1.012 * m.cos(t) * m.cos(g)) for g in np.radians(np.linspace(-slot / 2 - 1, slot / 2 + 1, 6))] for t in np.linspace(t0, t1 - .01, 6)]); M = Mesh(); M.surf('steel', Q * V(-1, 1, -1), '6f7b82', two=True); (k == 3) and [M.surf('dome', np.array([[(sx * (.24 + 1.34 * t), y, -R0 + .16 + .07 * m.sin(t * 30)) for y in (-.0, 2.42)] for t in np.linspace(0, 1, 30)]), '20262e', two=True) for sx in (-1, 1)]; shs.append(SC.nodes[SC.node('Leaf%d' % k, n, mesh=M, off=True)]['path'])
    r = np.random.default_rng(20); gr = []
    for g, (cnt, rad) in enumerate(((26, .030), (60, .019), (130, .012), (0, .02))):
        M = Mesh(); pts = []
        if cnt: pts = [(r.uniform(12, 86), r.uniform(0, 360)) for _ in range(cnt)]
        else: pts = [(48 + 12 * m.sin(t), 180 + 0 + 17 * m.cos(t)) for t in np.linspace(0, 2 * m.pi, 13)[:-1]] + [(33, 180), (27, 180), (21, 176), (21, 184)]
        for el, az in pts: d = V(m.cos(m.radians(el)) * m.sin(m.radians(az)), m.sin(m.radians(el)), m.cos(m.radians(el)) * m.cos(m.radians(az))); M.quad('star', d * (R0 - .12) + V(0, H + .1 - .0, 0), rad * 5, rad * 5, look(d), col=(1, 1, 1, 1) if g < 3 else (1, .88, .6, 1))
        gr.append(SC.nodes[SC.node('Stars%d' % g, n, mesh=M, off=True, shadow=False)]['path'])
    o = SC.node('Desk', n, (1.7, 0, -.2), Ry(180 - 20)); so, de = Mesh(), Mesh(); console(so, 1.1); sd = dial('stars.shutter', o, 0, 4, 0); button(o, 'Open', -.3, .02, 'shut_l', sd, -1, D=de); button(o, 'Close', .3, .02, 'shut_r', sd, 1, D=de); finish(o, so, de); bd = SC.node('Note', n, (-2.7, 0, -4.05), Ry(180 + 32)); D = Mesh(); board(D, 'stars', 0, z=0); SC.node('Board', bd, mesh=D, col=1)
    tl = Mesh(); tl.lathe('steel', [(.28, 0), (.2, .1), (.12, .9), (.16, 1.1)], 20, (0, 0, .4), col='3a454b'); T_ = tl.at((0, 1.5, .4), Rx(-42)); T_.lathe('brass', [(.0, -.9), (.13, -.9), (.13, -.4), (.17, -.38), (.17, 1.3), (.19, 1.3), (.19, 1.42), (.16, 1.42)], 24, R=Rx(90)); T_.lathe('brass', [(.05, -1.12), (.05, -.9)], 14, R=Rx(90)); T_.disc('mirror', .16, 24, (0, 0, 1.36)); [a.box('timber', (3.6 * m.cos(t), .44, 3.6 * m.sin(t)), (1.5, .07, .42), Ry(90 - m.degrees(t)), bev=.01) for t in (.4, 1.2, 2.0, 2.8)]
    finish(n, a, tl); SC.node('Room', n, (0, 1.6, 0), tag='room'); WIRE['stars'] = dict(shutter=sd, leaves=shs, groups=gr, room=SC.nodes[n]['path'] + '/Room')

# ---- CP23 relay, CP24 radio hut
def mast(M, h, w=.5, col='c65a2a'):
    for k in range(int(h / 1.0)):
        c1 = col if (k // 2) % 2 == 0 else 'e9ecee'; f = lambda y: w * (1 - .5 * y / h) / 2
        for j in range(3): a, b = j * m.tau / 3, (j + 1) * m.tau / 3; p = lambda q, y: V(f(y) * 1.2 * m.cos(q), y, f(y) * 1.2 * m.sin(q)); M.pole('steel', p(a, k), p(a, k + 1), .022, n=5, col=c1, cap=False); M.pole('steel', p(a, k), p(b, k + 1), .01, n=4, col=c1, cap=False); M.pole('steel', p(a, k), p(b, k), .01, n=4, col=c1, cap=False)
def radio():
    p, R, up = fr(17262); n = SC.node('Relay', -1, p + R[:, 0] * up * -5.6 + V(0, -.2, 0)); M = Mesh(); M.box('stone', (0, .1, 0), (1.3, .7, 1.3), bev=.05); M.tube('steel', [(0, .4, 0), (0, 7, 0)], [.11, .07], 10, 'c65a2a'); [M.lathe('brass', [(.3, 0), (.34, .12), (.36, .12), (.32, 0), (0, -.06)][::-1], 20, (0, 6.2, 0), look(d) @ Rx(90)) for d in ((.6, .1, 1), (-.8, -.2, -1))]; M.box('steel', (0, 1.7, -.2), (.5, .8, .3), col=NV); [M.tube('steel', [(0, 5.5, 0), (3.2 * m.cos(a), -1.5, 3.2 * m.sin(a))], .008, 4, '8b959a', False) for a in (.5, 2.6, 4.7)]; SC.node('Pillar', n, mesh=M, col=1); L = Mesh(); L.ball('glow', V(0, 7.15, 0), .13, 10, (1, .5, .2)); L.halo((0, 7.15, 0), 1.8, (1, .45, .18), .6); rl = SC.node('Beacon', n, mesh=L, off=True)
    h = anchor(24, 'Radio', 1, 11.4, 0); a, b = Mesh(), Mesh(); a.box('stone', (0, -.55, 0), (9, 1.1, 8.6)); W, D_, H = 6.4, 5.2, 2.9; wd = (.66, .58, .52); a.box('timber', (0, H / 2, D_ / 2), (W, H, .2), col=wd); [a.box('timber', (sx * W / 2, H / 2, 0), (.2, H, D_), col=wd) for sx in (-1, 1)]; [a.box('timber', (sx * (W / 4 + .45), H / 2, -D_ / 2), (W / 2 - .9, H, .2), col=wd) for sx in (-1, 1)]; a.box('timber', (0, H - .3, -D_ / 2), (1.9, .6, .2), col=wd); [b.box('timber', (sx * W / 2, H / 2, sz * D_ / 2), (.32, H, .32), col=(.42, .36, .32)) for sx in (-1, 1) for sz in (-1, 1)]; [b.box('timber', (sx * .95, 1.15, -D_ / 2 - .02), (.14, 2.3, .28), col=(.42, .36, .32)) for sx in (-1, 1)]; b.box('timber', (0, 2.36, -D_ / 2 - .02), (2.04, .14, .28), col=(.42, .36, .32)); [b.box('timber', (x_, H / 2, -D_ / 2 - .115), (.05, H, .03), col=(.5, .43, .38)) for x_ in (-2.9, -2.4, -1.9, -1.4, 1.4, 1.9, 2.4, 2.9)]; [b.box('steel', (sx * W / 2 + sx * .02, 1.6 + dy, dz), (.26, .08 if dz == 0 else 1.1, 1.96 if dz == 0 else .08), col='2d3338') for sx in (-1, 1) for dy, dz in ((.52, 0), (-.52, 0), (0, .94), (0, -.94))]; [b.box('timber', (x_, H + .06, 0), (.14, .2, D_), Rx(4), (.5, .43, .38)) for x_ in (-2.2, -.8, .8, 2.2)]; a.box('shingle', (0, H + .25, 0), (W + 1.2, .2, D_ + 1.4), Rx(4)); a.box('stone', (0, .5, -D_ / 2 - .55), (.01, .01, .01)); [b.box('terrain', (0, H + .42, 0), (W + 1.0, .16, D_ + 1.2), Rx(4), (.9, .94, .97, 1)) for _ in (0,)]; [b.quad('window', (sx * W / 2 * 1.0 - sx * .11, 1.6, 0), 1.8, 1.0, Ry(90), two=True) for sx in (-1, 1)]
    ms = Mesh(); mast(ms, 16, .9); [ms.tube('steel', [(0, y, 0), (7 * m.cos(q), -2, 7 * m.sin(q))], .012, 4, '8b959a', False) for y in (8, 15) for q in (.3, 2.4, 4.5)]; [ms.lathe('brass', [(.5, 0), (.56, .2), (.6, .2), (.53, 0), (0, -.1)][::-1], 24, (0, y, 0), look(d) @ Rx(90)) for y, d in ((13, (1, -.1, .3)), (11.5, (-.8, 0, -.6)))]; mm = SC.node('Mast', h, (-3.4, -.1, 4.6), mesh=ms); SC.node('MastTop', mm, (0, 16.2, 0), mesh=Mesh().ball('glow', V(0, 0, 0), .12, 8, (1, .3, .2)))
    o = SC.node('Desk', h, (0, 0, .7)); so, de = Mesh(), Mesh(); console(so, 1.9); board(de, 'radio', -1.9, R=Ry(-28), z=.7); rd = dial('radio.relay', o, 0, 1, 0); button(o, 'Direct', -.35, .02, 'direct', rd, -1, D=de); button(o, 'RelayBtn', .35, .02, 'relay', rd, 1, D=de); so.box('steel', (0, 1.5, .62), (1.7, .8, .3), col='39474d', bev=.02); g1 = gauge(o, de, 'Low', 'g_recv', (-.45, 1.52, .45), .22); g2 = gauge(o, de, 'High', 'g_recv', (.15, 1.52, .45), .22); [de.box('steel', (.62, 1.34 + k * .07, .465), (.34, .02, .02), col='11181c') for k in range(6)]; li = [lampbox(o, 'Is' + k, (0, 2.02, .5), k.lower(), .4) for k in ('Direct', 'Relay')]; SC.node('Speaker', o, (.62, 1.5, .4), tag='speaker'); finish(o, so, de); finish(h, a, b)
    WIRE['radio'] = dict(relay=rd, needles=[g1, g2], labels=li, beacon=SC.nodes[rl]['path'], speaker=SC.nodes[o]['path'] + '/Speaker')

# ---- CP28 range finder
def range_():
    tp = lateral(23262, 6.6, 0, 0); n = SC.node('Target', -1, tp - V(0, .4, 0)); M = Mesh(); M.tube('steel', [(0, -1.5, 0), (0, 4.6, 0)], .09, 9, 'b9c3c8'); d = P[8400, 1:4] - tp; R = look(-d * V(1, 0, 1)); u = UV['white']; o = M.at((0, 5.6, 0), R); o.box('paint', (0, 0, .03), (2.6, 2.6, .05), col=WH); [o.box('paint', (sx * .87, 0, 0), (.86, 2.6, .03), col=OR) for sx in (-1, 1)]; SC.node('Plate', n, mesh=M)
    dist = float(np.linalg.norm(tp + V(0, 5.6, 0) - (P[8400, 1:4] + V(0, 1.5, 0)))); a = anchor(28, 'Range', 1, 5.6, -2); so, de = Mesh(), Mesh(); console(so, 1.5); board(de, 'range', -1.85, R=Ry(-20)); rd = dial('range.angle', a, 0, 12, 2); button(a, 'Near', -.5, .02, 'near', rd, -1, D=de); button(a, 'Far', .5, .02, 'far', rd, 1, D=de)
    de.box('timber', (0, 1.4, .56), (1.3, .72, .05), Rx(-6), (.75, .7, .66)); de.quad('sign', (-.25, 1.42, .515), .6, .6, Rx(-6), UV['target'][:4]); I = Mesh(); u = UV['target_b']; I.quad('ghost', (0, 0, -.006), .6, .6, None, u[:4], (1, 1, 1, .55)); im = SC.node('Image', a, (-.25, 1.42, .512), Rx(-6), I); ok = lampbox(a, 'Overlap', (.32, 1.6, .5), 'overlap', .4, Rx(-6)); sign(de, 'dist', (.32, 1.45, .51), .3, Rx(-6)); lampbox(a, 'Readout', (.32, 1.31, .5), 'v_1279', .36, Rx(-6))
    tr = SC.node('Finder', a, (0, 0, 1.5), look(SC.nodes[a]['R'].T @ SC.nodes[CP[28]]['R'].T @ (V(1, 0, 1) * (tp - P[8400, 1:4])))); f = Mesh(); [f.beam('steel', (.45 * m.cos(q), 0, .45 * m.sin(q)), (0, 1.2, 0), .045, col='2d3338') for q in (.5, 2.6, 4.7)]; f.pole('brass', (-1.1, 1.45, 0), (1.1, 1.45, 0), .085, n=18); [f.lathe('brass', [(.1, -.05), (.12, -.04), (.12, .12), (.09, .12)], 18, (sx * 1.02, 1.45, 0)) for sx in ()]; [f.pole('brass', (sx * 1.0, 1.45, 0), (sx * 1.0, 1.45, .17), .075, n=18) for sx in (-1, 1)]; [f.disc('mirror', .062, 18, (sx * 1.0, 1.45, .172)) for sx in (-1, 1)]; f.pole('brass', (0, 1.5, -.2), (0, 1.5, 0), .035, n=12); f.box('steel', (0, 1.3, 0), (.2, .22, .16), col='2d3338'); SC.node('Tube', tr, mesh=f)
    WIRE['range'] = dict(angle=rd, image=SC.nodes[im]['path'], ok=ok, text=SC.nodes[a]['path'] + '/Readout', solution=8, step=.028, metres=round(dist)); finish(a, so, de)

# ---- CP32 summit
def summit():
    c = CP[32]; so, de = Mesh(), Mesh(); so.box('stone', (0, -.115, 4), (28, .22, 8.02)); y0 = 0; SC.node('Apron', c, mesh=so, col=1); so = Mesh()
    pz = 5.2; so.box('stone', (0, .16, pz), (2.6, .5, 2.6), bev=.06); so.box('stone', (0, .5, pz), (1.7, .4, 1.7), bev=.05); so.box('timber', (0, 2.35, pz), (.42, 3.6, .42), Ry(180), (.7, .6, .52), .03); w = .4; h = w / UV['summit'][4]; [sign(de, 'summit', V(0, 2.75, pz) + Ry(k) @ V(0, 0, -.214), w, Ry(k)) for k in (0, 180)]; M = de.at((0, 4.3, pz)); M.lathe('brass', [(.02, 1.2), (.03, 0), (.12, -.05), (.12, -.15)], 12)
    L = Mesh(); L.ball('brass', V(0, 5.6, pz), .14, 10); L.ball('glow', V(0, 5.6, pz), .10, 8, (1, .72, .36)); SC.node('Crown', c, mesh=L); de.torus('brass', .9, .03, 40, 6, (0, .012, -1.2), Rx(90)); M = Mesh(); u = UV['rose']; q = np.linspace(0, m.tau, 41); cu, cv, ru, rv = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2, (u[2] - u[0]) * .495, (u[3] - u[1]) * .495; M.put('sign', [(0, .01, -1.2)] + [(.9 * m.sin(a), .01, -1.2 + .9 * m.cos(a)) for a in q], [(0, 1, 0)] * 42, [(cu, cv)] + [(cu + ru * m.sin(a), cv + rv * m.cos(a)) for a in q], [[0, k, k + 1] for k in range(1, 41)]); SC.node('Compass', c, mesh=M)
    for k in range(5): b_ = V(-9 + k * 4.6, 0, 7.6); so.tube('steel', [b_ - V(0, .3, 0), b_ + V(0, 1.05, 0)], .03, 7, 'aab4bb')
    [de.tube('rope', [(-13.8, h_, 7.8), (-4.5, h_ - .06, 7.8), (4.5, h_ - .06, 7.8), (13.8, h_, 7.8)], .016, 5, (1.2, .6, .3)) for h_ in (.95, .5)]; r = np.random.default_rng(4)
    for k in range(10): a = r.uniform(0, m.tau); x = r.uniform(-12.5, 12.5); z = r.choice((r.uniform(5, 7.5), r.uniform(-9, -4))); (abs(x) > 6) and None
    for x, z in ((8.6, 6.0), (9.6, 5.2), (-9.4, 6.4)): d = 1.0; [so.box('stone', (x + r.normal(0, .06), .12 + q * .2, z + r.normal(0, .06)), (.9 - q * .13, .2, .75 - q * .11), Ry(r.uniform(0, 90)), bev=.04) for q in range(6)]
    finish(c, so, de)
    # balcony on the west rim: the one place where the lake is in view
    e = V(*T.LOOKOUT); n = SC.node('Lookout', -1, e, Ry(180)); a, b = Mesh(), Mesh(); a.box('deck', (-.6, -.09, -.2), (6.4, .18, 6.4)); [b.box('steel', (x, -.3, -.2), (.14, .24, 6.4), col='4a5358') for x in (-3.4, -.6, 2.2)]
    for p0, p1 in (((2.55, -3.3), (2.55, 2.95)), ((2.55, 2.95), (-3.75, 2.95)), ((-1.3, -3.3), (2.55, -3.3))):
        L_ = m.dist(p0, p1); [b.box('steel', (p0[0] + (p1[0] - p0[0]) * t, .5, p0[1] + (p1[1] - p0[1]) * t), (.05, 1.1, .05), col='5b6469') for t in np.linspace(0, 1, round(L_ / 1.5) + 1)]; [b.beam('steel', (p0[0], y, p0[1]), (p1[0], y, p1[1]), .05 if y > 1 else .022, col='7c868b') for y in (1.02, .6, .25)]; a.surf('none', np.array([[(*p0[:1], 0, p0[1]), (*p0[:1], 1.05, p0[1])], [(*p1[:1], 0, p1[1]), (*p1[:1], 1.05, p1[1])]]), two=True)
    b.tube('steel', [(2.5, -.3, 2.9), (2.5, 3.75, 2.9)], .05, 8, '2d3338'); b.lathe('brass', [(.02, .3), (.14, .22), (.15, .16), (.1, .16), (.1, -.12), (.13, -.16), (0, -.18)], 16, (2.5, 3.95, 2.9)); b.ball('glow', V(2.5, 3.97, 2.9), .07, 8, (1, .72, .36)); SC.node('Floor', n, mesh=a, col=1); SC.node('Frame', n, mesh=b); o = SC.node('Signal', n, (-.4, 0, .2)); s1, D = Mesh(), Mesh(); st = SC.node('Stand', o, (1.75, 0, 1.6)); M2 = Mesh(); y_, p_ = mirror(st, M2, True); finish(st, None, M2); board(D, 'mirror8', -2.15, R=Ry(-24), z=1.0); A = aim(o, 'aim8', D, 'lake', s1); A.update(yoke=y_, mirror=p_, dist=12025)
    button(o, 'Send', .64, .03, 'send', None, 0, 'signal:Send', 'send', D=D); D.box('timber', (.58, 1.36, .54), (.42, .5, .05), Rx(-8), (.75, .7, .66)); nd = gauge(o, D, 'ReplyNeedle', 'g_reply', (.58, 1.36, .5), .16, Rx(-8)); lt = {k: lampbox(o, k, (.58, 1.68, .5), k, .36) for k in ('auto', 'human')}; WIRE['aim8'] = A; WIRE['summit'] = dict(needle=nd, **lt); finish(o, s1, D)

# ---- small places between the exhibits
def gates():
    r = np.random.default_rng(6)
    # 06 black rock gate, 22 radio shadow, 31 last lee: standing stones each side
    for i, col, snow, hh in ((6, '34383b', 0, 7.5), (22, '4a5058', .8, 6.), (31, '4d545c', 1., 6.5)):
        n = SC.node('Rocks', CP[i])
        for k, (x, z, s, y) in enumerate(((1, -6, 1, 0), (1, 0, 1.15, 0), (1, 6, .9, 0), (-1, -4, .8, 0), (-1, 4, .95, 0))):
            if i == 22 and k == 3: continue
            M = boulder(300 + i * 7 + k, (4.4 * s, hh * s, 5.2 * s), 12, .2, snow, .3 if i == 6 else 0, col, 3); SC.node('Rock%d' % k, n, (x * UP[i] * (7.2 + 1.2 * s), -.8, z), Ry(r.uniform(0, 360)), M, 1)
    # 10 dry stone lane, 13 wind wall
    def drywall(i, z0, z1, x, h, name, mat='stone', cap=(1, 1, 1)):
        n = SC.node(name, CP[i]); M = Mesh()
        for sx in x:
            for z in np.arange(z0, z1, 2.4): hh = h * r.uniform(.9, 1.08); M.box(mat, (sx, hh / 2 - .4, z + 1.2), (.75, hh + .8, 2.42), Ry(r.normal(0, 1.2)), cap, .05); M.box(mat, (sx, hh + .06, z + 1.2), (.95, .16, 2.3), Ry(r.normal(0, 2)), cap)
        SC.node('Wall', n, mesh=M, col=1)
    drywall(10, -13, 13, (-5.35, 5.35), 1.7, 'StoneLane'); drywall(13, -12, 12, (UP[13] * -5.5,), 2.6, 'WindWall'); drywall(13, -12, 0, (UP[13] * 5.5,), 2.2, 'WindWallB')
    n = SC.node('Lee', CP[13], (UP[13] * 4.8, 0, 6)); M = Mesh(); [M.box('timber', (0, .46, z), (.45, .08, 2), bev=.015) for z in (-1.2, 1.2)]; [M.box('timber', (0, .2, z), (.36, .42, .1)) for z in (-2, 0, 2)]; SC.node('Bench', n, mesh=M, col=1)
    # 14 melt water beside the trail
    r_ = np.random.default_rng(5); B_ = Mesh()
    for k in range(9): B_.put('bird', [(0, 0, 0)] * 6, [(0, 1, 0)] * 6, [(0, .5), (0, -.5), (-1, .02), (0, .5), (1, .02), (0, -.5)], [[0, 1, 2], [3, 4, 5]], (1, 1, 1, float(r_.random())))
    SC.node('Birds', -1, P[int(5450 / 2.5), 1:4] + V(-30, 9, -20), mesh=B_, shadow=False); F_ = Mesh()      # shadows of birds going down the wind near CP07
    for k in range(1500): q = r_.random(3) * 28; h_ = r_.uniform(.012, .028); F_.put('snowfall', [q] * 4, [(0, 1, 0)] * 4, [(-h_, -h_), (-h_, h_), (h_, h_), (h_, -h_)], [[0, 1, 2], [0, 2, 3]], (1, 1, 1, float(r_.random())))
    SC.node('Snowfall', -1, mesh=F_, shadow=False)
    n = SC.node('Melt', -1, P[4200, 1:4]); M = Mesh(); Q = []; C = []; uv = []; prev = 0
    for k, s in enumerate(np.arange(10380, 10620, 2.5)):
        up = 2.1 + np.interp(s, S, HW) + .5 * m.sin(s / 9) + .3 * m.sin(s / 3.7); a, b = lateral(s, up - .55), lateral(s, up + .55); y = max(float(height(*[np.array([v]) for v in (a[0], a[2])])[0]), float(height(*[np.array([v]) for v in (b[0], b[2])])[0])) * .5 + min(float(height(np.array([a[0]]), np.array([a[2]]))[0]), float(height(np.array([b[0]]), np.array([b[2]]))[0])) * .5 + .12; a[1] = b[1] = y; Q.append((a, b)); C += [(.55, .9, 1, .9)] * 2; uv += [(0, -s * .3), (1, -s * .3)]
    Q = np.array(Q) - P[4200, 1:4]; t = np.cross(Q[1, 0] - Q[0, 0], Q[0, 1] - Q[0, 0])[1] > 0; M.surf('stream', Q, np.array(C), uv, flip=not t); SC.node('Rill', n, mesh=M, shadow=False)
    # 18 survey tripod, 07 bird perch, 05 09 26 29 benches facing the view
    n = SC.node('Tripod', CP[18], (UP[18] * -5.0, 0, 1)); M = Mesh(); [M.beam('timber', (1.0 * m.cos(q), 0, 1.0 * m.sin(q)), (.08 * m.cos(q), 2.3, .08 * m.sin(q)), .07, .045) for q in (.5, 2.6, 4.7)]; M.lathe('brass', [(.12, 0), (.14, .05), (.06, .08), (.07, .25), (0, .27)], 18, (0, 2.28, 0)); SC.node('Legs', n, mesh=M, col=1)
    for i in (1, 2, 5, 7, 9, 11, 14, 17, 21, 25, 26, 27, 29, 30):
        n = SC.node('Rest', CP[i], (UP[i] * -4.75, 0, 5), look((UP[i] * -1, 0, 0))); M = Mesh(); mt = 'timber'; M.box(mt, (0, .45, 0), (2.0, .08, .42), bev=.015); [M.box('stone' if i > 8 else mt, (sx * .72, .2, 0), (.22, .42, .36), col=(.85, .85, .85), bev=.02) for sx in (-1, 1)]; SC.node('Bench', n, mesh=M, col=1)
    # 30 cornice on the outer side
    n = SC.node('Cornice', -1, P[9000, 1:4]); Q = []
    for s in np.arange(22420, 22590, 5.): e = m.sin(m.pi * (s - 22420) / 165) ** .5 if 22420 < s < 22585 else 0.; w = np.interp(s, S, HW); pr = [(w + .7, -.3), (w + 2.2, .5 * e), (w + 4.2, 1.1 * e), (w + 6.0, 1.0 * e), (w + 7.2, .3 * e - .2), (w + 6.4, -.7), (w + 4.6, -1.6), (w + 3.4, -4.)]; Q.append([lateral(s, -a, 0, b) for a, b in pr])
    Q = np.array(Q) - P[9000, 1:4]; M = Mesh(); M.surf('terrain', Q, (.93, .96, .985, 1), two=True); SC.node('Snow', n, mesh=M)
# relay masts: near each station, on a ridge that camp can see (found with the terrain's own line-of-sight test)
RIDGE = {4: (-82, -3808), 8: (-434, -2198), 12: (104, -1117), 16: (-23, 166), 20: (-219, 1468), 24: (477, 2575), 28: (495, 3771)}
def ridge(i, L, sign):
    x, z = RIDGE[i]; w = V(x, float(height(np.array([x]), np.array([z]))[0]), z); M = Mesh(); M.box('stone', (0, .1, 0), (1.7, 1.4, 1.7), bev=.08); mast(M, 9, .8); M.box('steel', (0, 9.25, 0), (.62, .1, .62), col='2d3338'); [M.tube('steel', [(0, 8, 0), (3.6 * m.cos(a), -1.5, 3.6 * m.sin(a))], .01, 4, '8b959a', False) for a in (.5, 2.6, 4.7)]; SC.node('Ridge%02d' % i, -1, w, mesh=M, lod=700)
    c = SC.nodes[sign['parent']]; q = sign['R'].T @ (c['R'].T @ (w + V(0, 9.65, 0) - c['pos']) - sign['pos']); L.ball('glow', q, .3, 8, (1, .6, .22)); L.halo(q, 2.2, (1, .47, .16), 1.)
def signs_():
    for i in range(33):
        sd = UP[i] if i not in (0, 32) else -1; x = {0: 6.0, 32: -5.5}.get(i, sd * (float(np.interp(i * 750 + (-7.5 if i % 4 == 0 else -4.5), S, HW)) + .68)); z = {0: 1.6, 32: -8}.get(i, -7.5 if i % 4 == 0 else -4.5); z = -12.0 if i == 16 else z; n = SC.node('Sign', CP[i], (x, 0, z), Ry(16 * np.sign(x) if i else 0)); M = Mesh(); w = 1.3; h = w / UV['cp00'][4]; [M.box('timber', (sx * .5, .4, .05), (.09, 2.8, .07), col=(.68, .62, .56)) for sx in (-1, 1)]; M.box('timber', (0, 1.52, .035), (w + .1, h + .1, .05), col=(.7, .64, .58)); sign(M, 'cp%02d' % i, (0, 1.52, .005), w)
        if i % 4 == 0: M.box('steel', (0, 2.12, .05), (.34, .08, .2), col='2d3338'); L = Mesh(); L.box('glow', (0, 2.3, .05), (.26, .26, .26), col=(1, .6, .22), bev=.04); L.halo((0, 2.3, .05), 1.6, (1, .47, .16), 1.); i == 32 and L.halo(Ry(16 * np.sign(x)).T @ (SC.nodes[CP[32]]['R'].T @ (T.LOOKOUT + V(-2.5, 3.95, -2.9) - SC.nodes[CP[32]]['pos']) - V(x, 0, z)), 2.2, (1, .47, .16), 1.); i in RIDGE and ridge(i, L, SC.nodes[n]); WIRE.setdefault('relay', {})[str(i // 4)] = SC.nodes[SC.node('Relay', n, mesh=L, off=True, shadow=False)]['path']
        SC.node('Plate', n, mesh=M, col=1)
def build():
    camp(); bridge(2188, 2242, 'trestle', 'TimberBridge'); [bridge(a, b, 'sky', 'SkyBridge%d' % k) for k, (a, b) in enumerate(T.SPANS[3:])]; falls(); wind(); cloud(); ice(); stars(); radio(); range_(); summit(); gates(); signs_()
    WIRE['relay'] = [WIRE['relay'][str(8 - k)] for k in range(9)]; return SC, dict(dials=DIALS, buttons=BUTTONS, **WIRE)
if __name__ == '__main__':
    import time; t = time.time(); s, w = build(); tr = sum(sum(len(q) for _, q in me[4]) for me in s.meshes.values()); print(len(s.nodes), 'nodes', len(s.meshes), 'meshes', tr, 'triangles', round(time.time() - t, 1), 's'); print(sorted({mt for me in s.meshes.values() for mt, _ in me[4]}))
