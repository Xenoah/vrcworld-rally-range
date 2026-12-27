"""Everything that makes the mountain road a special stage: starts, finishes, service park, boards, barriers, cars."""
import numpy as np, math as m
from kit import *
import terrain as T, course, car
from terrain import S, HW, KAP, P, PX, PZ, FX, FZ, height, lateral
from decals import UV, CARS
from props import SC, fr, frs, UP, WIRE
OR, NV, WH, INK, RED = 'EA622C', '1a3946', 'f2f0e6', '15191c', 'c8281f'
hw = lambda s: float(np.interp(s, S, HW))
gy = lambda x, z: float(height(np.array([x]), np.array([z]))[0])
def pic(M, key, c, w, R=None, two=False, h=None): u = UV[key]; M.quad('rally', c, w, h or w / u[4], R, u[:4], two=two); return w / u[4]
def frame(s, off=0., yaw=0., up=0., level=True):
    """place beside the road: x to the right, z along the road; stands upright"""
    p = lateral(s, off, 0, up); return p, fr(s)[1] @ Ry(yaw)
def ground(s, off, dz=0.):
    p = lateral(s, off, dz); p[1] = gy(p[0], p[2]); return p
SOLID = []                                                           # extra boxes for the guards: centre, rotation, size
def solid(p, R, size, lift=0.): SOLID.append((np.asarray(p, float) + V(0, size[1] / 2 + lift, 0), R, size))

# ---- things placed many times
def library():
    L = {}; M = Mesh(); [M.tube('bark', [(0, y, -.12), (0, y, 5.12)], r, 7, (1.15, 1.05, .95)) for y, r in ((.62, .115), (.28, .10))]; M.tube('bark', [(-.17, -.9, 0), (-.17, .86, 0)], .11, 7, (.95, .9, .85)); L['bar_wood'] = M
    def beam(a, b, posts):
        M = Mesh(); prof = [(.0, .46), (-.045, .50), (-.045, .56), (.02, .61), (.02, .66), (-.045, .71), (-.045, .77), (.0, .81)]
        for k in range(2): z0, z1 = k * 2.5, (k + 1) * 2.5; M.surf('steel', np.array([[(x, y, z) for x, y in prof] for z in (z0, z1)]), a if k == 0 else b, two=True)
        M.box('steel', (-.10, .10, 0), (.10, 1.5, .06), col=posts); M.box('steel', (-.10, .10, 2.5), (.10, 1.5, .06), col=posts); return M
    L['bar_steel'] = beam('c4cacd', 'c4cacd', '8f979c'); L['bar_red'] = beam('c43a2a', 'e9ebea', '8f979c'); L['bar_snow'] = beam('e4702c', 'eceeed', '7f888e')
    for k in 'lr':
        M = Mesh(); M.box('steel', (0, .35, .03), (.05, 1.9, .05), col='9aa2a7'); M.box('paint', (0, 1.02, .02), (.66, .66, .02), col='d8d9d5'); pic(M, 'chev_' + k, (0, 1.02, .005), .62); L['arrow_' + k] = M
    M = Mesh(); M.box('canvas', (0, .23, 0), (.98, .46, .48), col='c9a552', bev=.05); [M.box('rope', (x, .23, 0), (.03, .475, .50), col='7a4a28') for x in (-.24, .24)]; L['bale'] = M
    M = Mesh(); [M.torus('paint', .22, .095, 14, 7, (0, .09 + k * .185, 0), Rx(90), 'c23428' if k % 2 else 'e8e8e4') for k in range(4)]; L['tyres'] = M
    M = Mesh(); M.lathe('paint', [(.17, .0), (.17, .03), (.12, .03)], 14, col='1a1c1e'); M.lathe('paint', [(.12, .03), (.09, .20)], 14, col='e4622b'); M.lathe('paint', [(.09, .20), (.065, .34)], 14, col='efeee8'); M.lathe('paint', [(.065, .34), (.03, .5), (0, .5)], 14, col='e4622b'); L['cone'] = M
    return L

# ---- one-off builds
def arch(s, key, name, height_=5.3, back=None):
    p, R = frame(s); w = hw(s) + 1.2; n = SC.node(name, -1, p, R); M = Mesh(); sl = -float(np.interp(s, S, T.BANK)); k = UV[key]
    for sg in (-1, 1):
        x = sg * w; b = gy(*(p + R @ V(x, 0, 0))[[0, 2]]) - p[1] - .3
        for a, c in ((-.2, -.2), (.2, -.2), (-.2, .2), (.2, .2)): M.tube('steel', [(x + a, b, c), (x + a, height_ + .5, c)], .032, 6, 'dfe3e4')
        for y in np.arange(b + .3, height_ + .3, .55): [M.pole('steel', (x + a, y, c), (x + a2, y + .5, c2), .012, n=4, col='c9cfd1', cap=False) for (a, c), (a2, c2) in (((-.2, -.2), (.2, -.2)), ((.2, -.2), (.2, .2)), ((.2, .2), (-.2, .2)), ((-.2, .2), (-.2, -.2)))]
        M.box('stone', (x, b + .2, 0), (.8, .7, .8), col=(.9, .9, .9), bev=.04); solid(p + R @ V(x, b + .3, 0), R, (.7, 2., .7))
    W2 = 2 * w + .4; h = min(1.5, W2 / k[4]); wd = h * k[4]; [M.tube('steel', [(-w - .2, y, z), (w + .2, y, z)], .032, 6, 'dfe3e4') for y in (height_ - .85, height_ + .85) for z in (-.2, .2)]; col = 'd8342b' if key == 'start' else NV if key == 'service' else INK; M.box('paint', (0, height_, 0), (W2, 1.62, .30), col=col); pic(M, key, (0, height_, -.155), wd); pic(M, back or key, (0, height_, .155), (h * UV[back or key][4]), Ry(180)); SC.node('Arch', n, mesh=M); return n, p, R, w
def line(n, s, key='white', width=.35):
    """painted across the road; follows bank and crown"""
    p0, R0 = SC.nodes[n]['pos'], SC.nodes[n]['R']; w = hw(s) - .1; M = Mesh(); u = UV[key]; xs = np.linspace(-w, w, 9); G = np.array([[R0.T @ (course.at(s + a, x, .045 * (1 - (x / w) ** 2) + .012) - p0) for x in xs] for a in (0, width)]); rep = 1 if key == 'white' else 1; uv = np.array([[(u[0] + (u[2] - u[0]) * j / 8, u[1] + (u[3] - u[1]) * i) for j in range(9)] for i in range(2)]); M.surf('rally', G, 'ffffff', uv, flip=False); SC.node('Line', n, mesh=M, shadow=False)
def post(M, key, x, z, y=1.35, size=.62, R=None): o = M.at((x, 0, z), R); o.box('steel', (0, y / 2 - .3, .035), (.05, y + .6, .05), col='9aa2a7'); o.box('paint', (0, y, .02), (size + .03, size / UV[key][4] + .03, .02), col='d0d2ce'); pic(o, key, (0, y, .005), size)
def boards(name, s, keys, off=1.15):
    """control boards on both sides of the road"""
    for sg in (-1, 1): p = ground(s, sg * (hw(s) + off)); n = SC.node('%s%s' % (name, 'LR'[sg > 0]), -1, p, fr(s)[1] @ Ry(-7 * sg)); M = Mesh(); [post(M, k, 0, 0, 1.55 - .68 * i) for i, k in enumerate(keys)]; SC.node('Board', n, mesh=M)
STAGES = []
def stages():
    for i, (a, b) in enumerate(course.STAGE):
        boards('Clock%d' % (i + 1), a - 24, ['tc']) if i else None; boards('Control%d' % (i + 1), a - 1.5, ['tcr', 'flag'], 2.1 if i else 1.4); n, p, R, w = arch(a + 5.5, 'start', 'Start%d' % (i + 1), back='ban0'); line(n, a)
        # countdown: five red lamps, one green, beside the line on the driver's side
        q = R.T @ (ground(a + 4.6, hw(a + 4.6) + .75) - p); L = SC.node('Lights', n, q, Ry(12)); M = Mesh(); M.box('steel', (0, .5, .10), (.10, 2.4, .08), col='70787d'); M.box('paint', (0, 1.75, .06), (.46, 1.62, .14), col='101214', bev=.02); M.box('paint', (0, .72, .05), (.62, .42, .03), col=WH); pic(M, 'ss%d' % (i + 1), (0, .72, .03), .56); lamps = []
        for k in range(5): M.disc('paint', .085, 18, (0, 2.36 - k * .235, -.012), Ry(180), '3a0d0b'); g = Mesh(); g.disc('glow', .082, 18, (0, 2.36 - k * .235, -.018), Ry(180), (1., .10, .06)); lamps.append(SC.nodes[SC.node('Red%d' % k, L, mesh=g, off=True, shadow=False)]['path'])
        M.disc('paint', .11, 18, (0, 1.12, -.012), Ry(180), '0c2c18'); g = Mesh(); g.disc('glow', .106, 18, (0, 1.12, -.018), Ry(180), (.12, 1., .42)); go = SC.nodes[SC.node('Go', L, mesh=g, off=True, shadow=False)]['path']; SC.node('Post', L, mesh=M)
        boards('Near%d' % (i + 1), b - 100, ['goal_y']); n, p, R, w = arch(b + 1.2, 'finish', 'Finish%d' % (i + 1), back='ban%d' % (1 if i < 3 else 5)); line(n, b, 'check', .8); boards('Flying%d' % (i + 1), b, ['goal_r'], 1.9); i < 3 and boards('Stop%d' % (i + 1), b + 88, ['stop'])
        STAGES.append(dict(start=a, finish=b, lamps=lamps, go=go))
def tent(n, w, d, col, stripe):
    """open shelter for one car; car drives in along +z"""
    M = Mesh(); H = 2.35
    for x in (-w / 2, w / 2):
        for z in (-d / 2, d / 2): M.pole('steel', (x, -.25, z), (x, H, z), .028, n=7, col='c5cbce'); M.box('stone', (x, .02, z), (.34, .14, .34), col=(.8, .8, .8))
    g = np.linspace(-1, 1, 7); R = np.array([[(w / 2 * 1.04 * a, H + .72 * (1 - max(abs(a), abs(b)) ** 1.25) - .02, d / 2 * 1.03 * b) for a in g] for b in g]); c = np.array([[rgb(col) if (j + 0) % 2 == 0 else rgb(stripe) for j in range(7)] for i in range(7)]).reshape(-1, 3); M.surf('canvas', R, c, two=True, flip=False)
    for a, b in ((0, -1), (0, 1), (-1, 0), (1, 0)): L = w if a == 0 else d; Q = np.array([[(a * w / 2 * 1.04 + (0 if a else q * L / 2 * 1.03), H - .02 - dy, b * d / 2 * 1.03 + (0 if b else q * L / 2 * 1.03)) for q in np.linspace(-1, 1, 5)] for dy in (0, .26)]); M.surf('canvas', Q, col, two=True)
    SC.node('Tent', n, mesh=M)
CARS_ = []
def service():
    n, p, R, w = arch(69, 'service', 'Service', 5.0, 'ban0'); r = np.random.default_rng(12)
    paint = SC.mesh('car/wheel', car.wheel()), SC.mesh('car/hand', car.hand()), SC.mesh('car/tail', car.tail_lamps())
    for k in range(8):
        s, off, yaw = course.bay(k); c = course.at(s, off, .045 * (1 - (off / hw(s)) ** 2)); R = fr(s)[1] @ Ry(yaw); c_, st, ac, num = CARS[k]; b = SC.node('Bay%d' % k, -1, c, R); tent(b, 4.4, 6.0, c_, 'f1f0ea'); sd = np.sign(off); M = Mesh(); X = 1.72 * sd
        M.box('paint', (X, .42, -1.9), (.52, .84, .46), col=RED if k % 2 else '2b4a7a', bev=.02); [M.box('steel', (X - sd * .265, .16 + q * .16, -1.9), (.008, .02, .36), col='c9ced0') for q in range(5)]; M.at((X, 0, -.7)).lathe('steel', [(.24, 0), (.27, .3), (.24, .58), (0, .58)], 14, col='4d6a86' if k % 3 else 'b8472c')
        for q in range(4): M.torus('paint', .235, .10, 18, 8, (X, .11 + q * .215, .9), Rx(90), '18191b')
        M.box('paint', (X, .10, 1.9), (.5, .2, .7), col='e0b13a', bev=.02); M.box('steel', (X, .28, 1.75), (.06, .2, .06), col='c9ced0'); M.box('paint', (0, 2.33, -3.12), (1.6, .34, .03), col=c_); SC.node('Kit', b, mesh=M); solid(c + R @ V(X, 0, 0), R, (.55, .9, 4.4)); M = Mesh(); pic(M, 'sp%d' % k, (0, 2.33, -3.14), 1.5); pic(M, 'sp%d' % k, (0, 2.33, 3.14), 1.5, Ry(180)); M.box('paint', (0, 2.33, 3.12), (1.6, .34, .03), col=c_); SC.node('Name', b, mesh=M); cars(k, c, R)
    for i, (s, off, yaw) in enumerate(((64.5, -8.6, 14), (150, 7.6, -14))):       # results
        p = ground(s, off); p[1] = max(p[1], lateral(s, off)[1] - .1); n = SC.node('Results%d' % i, -1, p, fr(s)[1] @ Ry(yaw)); results(n)
    p = ground(23972, -6.2); n = SC.node('Results2', -1, p, fr(23972)[1] @ Ry(-24)); results(n)
def results(n):
    M = Mesh(); [M.box('steel', (x, .9, .08), (.09, 3.2, .09), col='70787d') for x in (-1.75, 1.75)]; M.box('paint', (0, 1.75, .05), (3.9, 2.05, .08), col='0f1b22', bev=.02); M.box('paint', (0, 2.62, .005), (3.8, .26, .012), col=OR); SC.node('Board', n, mesh=M, col=1); SC.node('Face', n, (0, 1.62, 0), off=False)
BUT = [('reset', 'Recover'), ('exit', 'Leave'), ('stage', 'NextCourse'), ('go', 'ToStart'), ('voice', 'Voice'), ('bay', 'ToBay')]
def cars(k, p, R):
    n = SC.node('Car%d' % k, -1, p, R, tag='car'); b = SC.node('Body', n, mesh=car.body(k)); w = [SC.node('Wheel' + q, n, (x, car.RAD, z), None, 'car/wheel') if x > 0 else SC.node('Wheel' + q, n, (x, car.RAD, z), Ry(180), 'car/wheel') for q, x, z in (('FL', -car.TRACK, car.AXF), ('FR', car.TRACK, car.AXF), ('RL', -car.TRACK, car.AXR), ('RR', car.TRACK, car.AXR))]
    h = SC.node('Hand', b, (.365, .845, .365), Rx(-24), 'car/hand'); t = SC.node('Tail', b, mesh='car/tail', off=True, shadow=False); rs = []
    for i, (key, call) in enumerate(BUT):
        c = V(0, .845, .585) + Rx(14) @ V(-.1 + .2 * (i % 2), .058 - .058 * (i // 2), -.031); M = Mesh(); M.box('paint', (0, 0, .004), (.19, .046, .012), col='05070a', bev=.004); pic(M, 'b_' + key, (0, 0, -.004), .15, h=.042); q = SC.node('Key_' + call, b, c, Rx(14), M, box=((0, 0, 0), (.20, .05, .05)), tag='button', shadow=False); rs.append(SC.nodes[q]['path'])
    path = SC.nodes[n]['path']; CARS_.append(dict(node=path, body=SC.nodes[b]['path'], wheels=[SC.nodes[q]['path'] for q in w], hand=SC.nodes[h]['path'], tail=SC.nodes[t]['path'], buttons=[[q, c] for q, (_, c) in zip(rs, BUT)], number=CARS[k][3]))
ICONS = ['n_%s%s' % (d, k) for d in 'lr' for k in ('hair', '1', '2', '3', '4', '5', '6', 'sq')] + ['n_crest', 'n_jump', 'n_bridge', 'n_tunnel', 'n_finish', 'n_care']
def cockpit():
    """what the crew reads: hangs in the car that the visitor sits in"""
    n = SC.node('Cockpit', -1, (0, -3300, 0), off=True); o = {}
    for name, c, w in (('Now', (.0, 1.005, .70), .135), ('Next', (-.135, .985, .71), .085)):
        g = SC.node(name, n, c, Rx(12)); o[name.lower()] = []
        for k in ICONS: M = Mesh(); pic(M, k, (0, 0, 0), w); o[name.lower()].append(SC.nodes[SC.node(k, g, mesh=SC.mesh('icon/%s/%s' % (name, k), M), off=True, shadow=False)]['path'])
    o['screen'] = SC.nodes[SC.node('Screen', n, (.365, .985, .575), Rx(16))]['path']; o['far'] = SC.nodes[SC.node('Distance', n, (.125, .985, .70), Rx(12))]['path']; o['node'] = 'Cockpit'; return o
def puffs():
    M = Mesh(); r = np.random.default_rng(3)                          # one unit card for the dust, thrown up by a particle system
    M.quad('mist', (0, 0, 0), 1, 1); SC.node('Dust', -1, (0, -3300, 0), mesh=M, off=True, shadow=False)
def banners():
    """low cloth boards where the crowd would stand: straight ahead at the hairpins"""
    k = 0
    for a, b, d, g, f, _ in course.notes():
        if g != 0: continue
        i = int((a + b) / 2 / 2.5); s = S[i]; w = hw(s) + 2.6
        for q, ds in enumerate((-7.5, 7.5)):
            t = s + ds * 1.0; p = ground(t, -d * (hw(t) + 2.6)); rd = lateral(t, 0)[1]
            if abs(p[1] - rd) > 2.2 or T.span(t) > .02: continue
            f_ = (lateral(t, 0) - p) * V(1, 0, 1); R = look(-f_); n = SC.node('Banner%d%s' % (k, 'ab'[q]), -1, p, R, lod=500); M = Mesh(); M.box('paint', (0, .62, .03), (5.0, .80, .03), col='dfe1de'); pic(M, 'ban%d' % ((k + q * 2) % 6), (0, .62, .01), 4.9, h=.78); pic(M, 'ban%d' % ((k + q * 2 + 1) % 6), (0, .62, .05), 4.9, Ry(180), h=.78); [M.box('steel', (x, .2, .05), (.05, 1.7, .04), col='9aa2a7') for x in (-2.4, 0, 2.4)]; SC.node('Cloth', n, mesh=M, lod=500)
        k += 1
def build(): stages(); service(); w = cockpit(); puffs(); banners(); return w

# ---- instanced things and guards, called by build.py: add(name, position, rotation, scale)
def furnish(add, line_):
    n = dict(bar=0, arrow=0, bale=0, tyres=0); notes = [q for q in course.notes() if q[3] < 9 and q[3] < 7]; sharp = np.zeros(len(S)); inner = np.zeros(len(S))
    for a, b, d, g, f, _ in notes:
        k = (S > a - (14 if g < 5 else 6)) & (S < b + (18 if g < 5 else 8)); sharp[k] = np.where(np.abs(sharp[k]) > 0, sharp[k], -d * (7 - g))        # sign: side of the outside
        if g < 4:                                                       # arrows round the outside
            c = max(3, min(7, int((b - a) / 9) + 2))
            for t in np.linspace(a + .30 * (b - a), b + 3, c):
                if T.span(t) > .2 or 11915 < t < 12095: continue
                w = hw(t) + 1.35; p = ground(t, -d * w); e = course.at(max(t - 26, a - 22), 0) - p
                if abs(p[1] - lateral(t, 0)[1]) > 2.4: p[1] = lateral(t, 0)[1] - .5
                add('arrow_' + ('r' if d > 0 else 'l'), p, look(-e * V(1, 0, 1)), 1); n['arrow'] += 1
        if g < 2 and not any(abs(a - s % 750) < 0 for s in (0,)):      # straw on the inside
            t = (a + b) / 2
            for ds in (-3.4, 0, 3.4):
                q = t + ds; w = hw(q) + .55
                if T.span(q) > .2 or min(q % 750, 750 - q % 750) < 9: continue
                p = ground(q, d * w); R = fr(q)[1] @ Ry(90 + ds * 2); add('bale', p + V(0, -.04, 0), R, 1); solid(p - V(0, .3, 0), R, (.98, .9, .48)); n['bale'] += 1
    lake = T.lake_sdf(PX, PZ)
    for k in range(int(154 / 2.5), 9574, 2):
        s = S[k]
        if T.span(s) > .4 or 11915 < s < 12095 or 11235 < s < 11268 or 12720 < s < 12775 or 2948 < s < 3012 or abs(s - 14250) < 8: continue
        for sg in (-1, 1):
            a, b = P[k], P[k + 2]; e = lambda p, o: p[1:4] + V(p[6], -p[8], -p[5]) * sg * (p[7] + o); q = np.array([e(a, 3.6), e(b, 3.6), e(a, 6.5), e(b, 6.5)]); h = height(q[:, 0], q[:, 2]) - np.tile([a[2], b[2]], 2); out = sharp[k] * sg > 0 or sharp[min(k + 2, 9600)] * sg > 0; drop = h[:2].min() < -1.1; deep = h[2:].min() < -3.2; bridge = any(-26 < s - x < 26 for z in T.SPANS[1:] for x in z)
            if not (drop and (out or bridge) or deep and out or bridge and deep): continue
            if min(s % 750, 750 - s % 750) < 11 and int(round(s / 750)) not in (3, 5, 7, 9): pass
            p0, p1 = e(a, .55), e(b, .55); g0, g1 = height(np.array([p0[0], p1[0]]), np.array([p0[2], p1[2]])); p0[1] = max(g0, p0[1] - .35); p1[1] = max(g1, p1[1] - .35); red = abs(sharp[k]) > 3; line_('bar_' + ('wood' if s < 5400 and not red else 'red' if s < 11900 and red else 'steel' if s < 11900 else 'snow'), p0, p1, k, sg); n['bar'] += 1
    for s, w in [(11238, 4.2), (11923, 0), (12726, 4.2), (14243.5, 4.6)] + [(z[0] - 2.2, 0) for z in T.SPANS[1:]]:
        for sg in (-1, 1):
            for dz, dx in ((0, .5), (-.62, .55), (-.3, 1.05)): p = lateral(s + dz, sg * (max(hw(s), w and hw(s)) + dx)); g = gy(p[0], p[2]); p[1] = max(g, p[1] - .4) - .03; add('tyres', p, Ry(s * 7 + dz * 90), 1); n['tyres'] += 1
            p = lateral(s - .3, sg * (hw(s) + .75)); solid(p - V(0, .4, 0), fr(s)[1], (1.1, 1.2, 1.2))
    for k in range(8):                                                 # cones in front of the bays
        s, off, yaw = course.bay(k); sd = np.sign(off)
        for ds in (-8.5, 8.5): p = course.at(s + ds, sd * 4.4, .03); add('cone', p, np.eye(3), 1)
    return n
def head():
    r = np.arange(0, len(S), 2); q = lambda A, d=2: [round(float(v), d) for v in A]; v = course.speed()
    return dict(step=5, road=q(P[r, 1:4].ravel()), half=q(HW[r]), line=q(course.LINE[r]), pace=q(v[r], 1), notes=course.notes(), icons=ICONS, uv={k: [round(float(x), 5) for x in UV[k][:4]] for k in ICONS}, stages=STAGES, back=course.BACK, cars=CARS_, bays=[[round(float(x), 3) for x in SC.nodes[[i for i, n in enumerate(SC.nodes) if n['path'] == 'Car%d' % k][0]]['pos']] for k in range(8)], eye=[list(e) for e in car.EYE], dims=dict(front=car.AXF, rear=car.AXR, track=car.TRACK, radius=car.RAD), results=['Results%d/Face' % i for i in range(3)])
