"""The rally car: a four-wheel-drive hatchback, right-hand drive. Origin on the ground between the axles; x right, y up, z ahead."""
import numpy as np, math as m
from kit import *
from decals import UV, CARS
AXF, AXR, TRACK, RAD, WID = 1.30, -1.26, .775, .330, .215
EYE = [(.365, 1.10, -.20), (-.365, 1.08, -.24)]                       # driver, co-driver
DARK, SEAT, TRIM = '15181b', '20252a', '2b3136'
lerp = lambda x, a, b: np.interp(x, a, b)
PLAN = ([-2.02, -1.8, -1.26, -.6, 0, .6, 1.3, 1.8, 2.05], [.70, .795, .835, .82, .82, .82, .835, .785, .66])
BELT = ([-2.05, -1.80, -1.26, -.6, 0, .60, .95, 1.3, 1.7, 1.9, 2.1], [.90, .955, .965, .95, .935, .915, .895, .845, .775, .735, .69])
def belt(z): return lerp(z, *BELT)
def half(z, y):
    """half width of the body at length z and height y"""
    fl = sum(.058 * np.exp(-((z - a) / .43) ** 6) * np.exp(-((np.asarray(y) - .60) / .30) ** 4) for a in (AXF, AXR)); return (lerp(z, *PLAN) + fl) * lerp(y, [.20, .30, .45, .62, .80, .96, 1.0], [.925, .965, .985, 1, .985, .94, .925])
def low(z):
    """lower edge of the skin: the sill, or the wheel arch"""
    b = np.full_like(np.asarray(z, float), .235)
    for a in (AXF, AXR): d = np.clip(.405 ** 2 - (z - a) ** 2, 0, None); b = np.maximum(b, np.where(d > 0, RAD + np.sqrt(d) * .98 + .01, b))
    return b
ZF, ZR = 1.80, -1.80
nose = lambda t, y: ZF + (.285 - .16 * ((np.asarray(y) - .50) / .34) ** 2) * (1 - np.abs(t) ** 2.4)
tail = lambda t, y: ZR - (.215 - .10 * ((np.asarray(y) - .58) / .40) ** 2) * (1 - np.abs(t) ** 2.8)
# cabin: roof edge and glass
RW = .615; RF, RB = V(0, 1.352, .26), V(0, 1.335, -1.28)              # roof: front and back edge
COWL, SCUT = 1.00, -1.66                                             # glass meets the body
def body(livery):
    M = Mesh(); c, st, ac, num = CARS[livery]; B, K, A = rgb(c), rgb(st), rgb(ac); two = dict(two=False)
    zs = np.unique(np.concatenate((np.linspace(ZR, ZF, 40), [a + d for a in (AXF, AXR) for d in .405 * np.sin(np.radians(np.linspace(-90, 90, 19)))]))); n = 9
    for sg in (-1, 1):
        lo = low(zs); hi = belt(zs); f = np.linspace(0, 1, n) ** .9; Y = lo[:, None] + (hi - lo)[:, None] * f[None]; Z = np.repeat(zs[:, None], n, 1); X = sg * half(Z, Y); G = np.stack((X, Y, Z), -1); y0 = Y; col = np.where((y0 < .315)[..., None], rgb(DARK), B)
        M.surf('paint', G, col.reshape(-1, 3), flip=sg > 0); inn = G.copy(); inn[..., 0] -= sg * .045; k = (zs > -1.72) & (zs < 1.02); M.surf('paint', inn[k], rgb(TRIM) * .9, flip=sg < 0)
        for a in (AXF, AXR):                                          # rolled arch lip and the dark well behind it
            q = np.radians(np.linspace(-8, 188, 17)); e = np.column_stack((0 * q, RAD + .405 * np.sin(q) * .98 + .01, a + .405 * np.cos(q))); e[:, 1] = np.maximum(e[:, 1], .235); e[:, 0] = half(e[:, 2], e[:, 1]) * sg; w = e.copy(); w[:, 0] = sg * .50; M.surf('paint', np.stack((e + V(sg * .012, 0, 0), e * V(1, 1, 1) - V(sg * .03, 0, 0), w), 1), DARK, two=True); M.disc('paint', .42, 20, (sg * .50, RAD, a), Ry(90 * sg), DARK)
        M.surf('paint', np.array([[(sg * half(z, .235), .235, z), (sg * .50, .20, z)] for z in np.linspace(-.85, .89, 6)]), DARK, flip=sg < 0)   # under the sill
        fz = AXF - .43; fr_ = AXR - .43
        for z, h in ((fz, .30), (fr_, .30)): M.box('paint', (sg * .80, .27, z), (.19, h, .012), col=ac if ac != 'f4f6f5' else DARK)          # mud flaps
    t = np.linspace(-1, 1, 25); y = np.linspace(.21, 1, 10)
    def face(fn, zz, sgn, paint):
        Y = .215 + (belt(zz + 0 * t)[None] - .215) * np.linspace(0, 1, 12)[:, None]; T_ = np.repeat(t[None], 12, 0); X = T_ * half(zz, Y); Z = fn(T_, Y); Y = Y - (.0) ; return np.stack((X, Y, Z), -1), T_
    G, T_ = face(nose, ZF, 1, 0); yb = G[..., 1]; grill = (yb > .27) & (yb < .47) & (np.abs(T_) < .62); M.surf('paint', G, np.where((grill | (yb < .25))[..., None], rgb(DARK), B).reshape(-1, 3), flip=True)
    G, T_ = face(tail, ZR, -1, 0); yb = G[..., 1]; M.surf('paint', G, np.where((yb < .36)[..., None], rgb(DARK), B).reshape(-1, 3), flip=False)
    # bonnet, with a bulge, vents and two stripes
    s = np.linspace(0, 1, 12); ZN = COWL - .10 + s[:, None] * (nose(t, .72)[None] - COWL + .10); Tt = np.repeat(t[None], 12, 0); X = Tt * half(ZN * (np.abs(Tt) < 2), belt(ZN)); X = X * lerp(s, [0, .8, 1], [1, 1, .985])[:, None]; Yh = belt(np.minimum(ZN, ZF + .1)) + .045 * (1 - Tt ** 2) * lerp(s, [0, .75, 1], [1, .9, .15])[:, None] + .035 * np.exp(-(Tt / .42) ** 6) * lerp(s, [0, .1, .6, .95], [.4, 1, .8, 0])[:, None]; stripe = (np.abs(np.abs(Tt) - .17) < .09); M.surf('paint', np.stack((X, Yh, ZN), -1), B, flip=False)
    for sg in (-1, 1):                                              # stripes lie on the paint, so their edges stay sharp
        for t0, t1 in ((.085, .235),):
            Q = np.array([[(sg * tt * float(half(z, belt(z))), belt(min(z, ZF + .1)) + .045 * (1 - tt ** 2) * lerp(f, [0, .75, 1], [1, .9, .15]) + .035 * m.exp(-(tt / .42) ** 6) * lerp(f, [0, .1, .6, .95], [.4, 1, .8, 0]) + .0035, z) for tt in np.linspace(t0, t1, 3)] for f in np.linspace(.0, .985, 14) for z in [COWL - .10 + f * (float(nose(0, .72)) - COWL + .10)]]); M.surf('paint', Q, K, flip=sg < 0)
            Q = np.array([[(sg * RW * a, RF[1] + (RB[1] - RF[1]) * f + .038 * (1 - a ** 2) + .022 * m.sin(m.pi * f) + .003, RF[2] + (RB[2] - RF[2]) * f) for a in np.linspace(t0 * 1.3, t1 * 1.3, 3)] for f in np.linspace(.01, .99, 9)]); M.surf('paint', Q, K, flip=sg > 0)
        for y_, h_, col_, z0, z1 in ((.455, .115, K, -.83, .84), (.585, .022, A, -.83, .84)):
            Q = np.array([[(sg * (float(half(z, y)) + .003), y, z) for y in np.linspace(y_ + (z + .83) * .035, y_ + h_ + (z + .83) * .035, 3)] for z in np.linspace(z0, z1, 12)]); M.surf('paint', Q, col_, flip=sg > 0)
    bon = lambda x, z: belt(z) + .045 * (1 - (x / .8) ** 2) + .035 * m.exp(-(x / .8 / .42) ** 6)
    M.box('paint', (0, bon(0, 1.32) + .035, 1.26), (.44, .07, .36), Rx(7), B * .96, bev=.02); M.box('paint', (0, bon(0, 1.44) + .04, 1.445), (.38, .042, .02), Rx(7), DARK)
    for sg in (-1, 1): M.box('paint', (sg * .47, bon(.47, 1.25) + .006, 1.25), (.17, .012, .22), Rx(8), DARK)
    # tail deck between the glass and the hatch
    s = np.linspace(0, 1, 4); Zt = SCUT + s[:, None] * (tail(t, .95)[None] - SCUT); Tt = np.repeat(t[None], 4, 0); M.surf('paint', np.stack((Tt * half(-1.8, .95), belt(-1.8) + .02 * (1 - Tt ** 2) * (1 - s[:, None]) + 0 * Tt, Zt), -1), B, flip=True)
    # roof
    u = np.linspace(-1, 1, 13); g = np.linspace(0, 1, 9); R = np.array([[(RW * a, RF[1] + (RB[1] - RF[1]) * q + .038 * (1 - a ** 2) + .022 * m.sin(m.pi * q), RF[2] + (RB[2] - RF[2]) * q) for a in u] for q in g]); str_ = np.abs(np.abs(R[..., 0]) - .115) < .062; M.surf('paint', R, B, flip=False if R[1, 0, 2] > R[0, 0, 2] else True); M.surf('paint', R - V(0, .03, 0), TRIM, flip=False); roof = lambda x, z: RF[1] + (RB[1] - RF[1]) * (z - RF[2]) / (RB[2] - RF[2]) + .038 * (1 - (x / RW) ** 2) + .022 * m.sin(m.pi * np.clip((z - RF[2]) / (RB[2] - RF[2]), 0, 1))
    M.box('paint', (0, roof(0, .02) + .045, -.02), (.34, .09, .42), Rx(-3), B * .97, bev=.03); M.box('paint', (0, roof(0, .2) + .045, .195), (.28, .055, .012), None, DARK)
    # pillars and glass
    top = lambda z, sg: V(sg * RW, roof(RW, z), z); bot = lambda z, sg: V(sg * half(z, belt(z)) * .985, belt(z), z)
    def pillar(sg, a0, a1, b0, b1, col=None):                         # strip between two lines from belt to roof
        P = np.array([[bot(a0, sg), bot(a1, sg)], [(bot(a0, sg) + top(b0, sg)) / 2 + V(sg * .012, 0, 0), (bot(a1, sg) + top(b1, sg)) / 2 + V(sg * .012, 0, 0)], [top(b0, sg), top(b1, sg)]]); M.surf('paint', P, B if col is None else col, two=False, flip=sg > 0); M.surf('paint', P - V(sg * .035, 0, 0), TRIM, flip=sg < 0)
    for sg in (-1, 1):
        pillar(sg, COWL, COWL - .11, RF[2], RF[2] - .06); pillar(sg, -.22, -.33, -.26, -.36, rgb(DARK)); pillar(sg, -1.08, SCUT, -1.02, RB[2])
        for a0, a1, b0, b1 in ((COWL - .11, -.22, RF[2] - .06, -.26), (-.33, -1.08, -.36, -1.02)):
            P = np.array([[bot(a0, sg), bot((a0 + a1) / 2, sg), bot(a1, sg)], [top(b0, sg), top((b0 + b1) / 2, sg), top(b1, sg)]]) - V(sg * .012, 0, 0); M.surf('window', P, (.5, .62, .66), flip=sg > 0)
        M.tube('paint', [bot(COWL, sg), (bot(COWL, sg) + top(RF[2], sg)) / 2 + V(sg * .012, .006, .01), top(RF[2], sg), top(-.4, sg) + V(0, .004, 0), top(RB[2], sg), bot(SCUT, sg)], .024, 8, B)
    def pane(z0, z1, y0, y1, w0, w1, bulge, sgn):
        a = np.linspace(-1, 1, 9); b = np.linspace(0, 1, 5); P = np.array([[(q * (w0 + (w1 - w0) * f) * .97, y0 + (y1 - y0) * f + .02 * m.sin(m.pi * f) + .038 * f * (1 - q * q), z0 + (z1 - z0) * f + bulge * (1 - q * q)) for q in a] for f in b]); return P
    Wd = pane(COWL + .02, RF[2] + .01, belt(COWL) + .02, RF[1] - .004, half(COWL, .9), RW, .07, 1); M.surf('window', Wd, (.46, .60, .66), flip=False); Rg = pane(SCUT - .01, RB[2] - .01, belt(SCUT) + .015, RB[1] - .004, half(SCUT, .95), RW, -.04, -1); M.surf('window', Rg, (.40, .5, .55), flip=True)
    M.surf('paint', np.stack((np.stack((np.linspace(-1, 1, 9) * half(COWL, .9), belt(COWL) + .02 + 0 * np.linspace(0, 1, 9), COWL + .02 + .07 * (1 - np.linspace(-1, 1, 9) ** 2)), -1), np.stack((np.linspace(-1, 1, 9) * half(COWL, .9), belt(COWL) + .008 + .05 * (1 - np.linspace(-1, 1, 9) ** 2), COWL + .16 + .07 * (1 - np.linspace(-1, 1, 9) ** 2)), -1)), 0), DARK, two=True)
    for x in (-.32, .30): M.beam('paint', (x, belt(COWL) + .062, COWL + .09), (x + .30, belt(COWL) + .20, COWL - .155 + .07), .014, .014, DARK)
    # lamps, bumper lips, tow hooks, mirrors, wing, pipe
    nz = lambda x, y: float(nose(x / half(ZF, y), y)); tz = lambda x, y: float(tail(x / half(ZR, y), y))
    for sg in (-1, 1):
        P = np.array([[(sg * x, y, nz(x, y) + .008) for x in (.40, .50, .60, .70, .755)] for y in (.575, .625, .675)]); P[0, 0, 1] += .02; M.surf('paint', (P - P.mean((0, 1))) * V(1.06, 1.16, 1) + P.mean((0, 1)), '1b1f22', flip=sg > 0); M.surf('paint', P + V(0, 0, .006), 'e8f0f2', flip=sg > 0); P = np.array([[(sg * x, y, tz(x, y) - .010) for x in (.46, .56, .66, .745)] for y in (.70, .77, .84)]); M.surf('paint', P, '8c1414', flip=sg < 0)
        M.torus('paint', .035, .010, 14, 6, (sg * .42, .30, nz(.42, .3) + .01), Ry(90), RED_); M.box('paint', (sg * .945, belt(.66) + .075, .66), (.17, .12, .10), Ry(-8 * sg), B, bev=.03); M.box('mirror', (sg * .945, belt(.66) + .075, .606), (.145, .095, .006), Ry(-8 * sg)); M.beam('paint', (sg * .80, belt(.68), .68), (sg * .89, belt(.66) + .05, .66), .03, .05, DARK)
        M.box('paint', (sg * .66, 1.30, -1.70), (.02, .30, .46), None, K, bev=.004); M.beam('paint', (sg * .30, 1.24, -1.42), (sg * .30, 1.40, -1.66), .03, .10, B)
    M.surf('paint', np.array([[(x, 1.415 + dy, -1.52 - zz) for x in np.linspace(-.655, .655, 5)] for zz, dy in ((0, 0), (.06, .022), (.2, .018), (.35, .046), (.36, .038), (.2, .006), (.06, .002), (0, 0))]), K, two=True); M.surf('paint', np.array([[(x, 1.275 + dy, -1.56 - zz) for x in np.linspace(-.655, .655, 5)] for zz, dy in ((0, 0), (.1, .016), (.25, .032), (.26, .024), (.1, .002), (0, 0))]), B, two=True)
    M.surf('paint', np.array([[(x, .215 - dy, nz(x * .98, .22) + zz) for x in np.linspace(-.72, .72, 13)] for zz, dy in ((-.02, 0), (.055, .012), (.055, .03), (-.15, .03))]), DARK, two=True); M.pole('steel', (.44, .27, -1.80), (.44, .265, -2.06), .042, n=12, col='8d9296'); M.disc('paint', .036, 12, (.44, .265, -2.062), Ry(180), '050505')
    M.box('paint', (0, .19, 0), (1.10, .03, 3.4), None, DARK); M.box('paint', (0, .235, 1.45), (1.2, .05, .7), Rx(6), '5a5f63')
    # rally lamps on the bonnet
    M.tube('paint', [(-.44, .84, 1.76), (.44, .84, 1.76)], .016, 6, DARK)
    for x in (-.36, -.12, .12, .36): o = M.at((x, .875, 1.80), Rx(4)); o.lathe('paint', [(0, -.075), (.06, -.07), (.098, -.02), (.102, .02), (.092, .024)], 18, R=Rx(90), col=DARK); o.disc('glow', .088, 18, (0, 0, .016), None, (.62, .60, .52)); o.torus('steel', .091, .008, 18, 5, (0, 0, .022), None, 'c9cfd2')
    # interior
    M.box('paint', (0, .245, -.35), (1.42, .03, 2.5), None, '23282c'); M.box('paint', (0, .62, 1.02), (1.40, .76, .03), None, TRIM); M.box('paint', (0, .42, .30), (.22, .28, 1.25), None, TRIM, bev=.03)
    D = np.array([[(x, y, z) for x in np.linspace(-.72, .72, 9)] for y, z in ((.62, .66), (.80, .60), (.885, .66), (.915, .78), (.915, 1.02))]); M.surf('paint', D, '1b1f22', flip=True); M.box('paint', (.365, .925, .66), (.40, .07, .20), Rx(-6), '14171a', bev=.02); M.box('paint', (0, .845, .585), (.42, .20, .05), Rx(14), '101214', bev=.012); M.box('paint', (-.365, .74, .60), (.42, .12, .03), Rx(-8), '3b4349')
    for sx in (-1, 1):                                              # seats
        o = M.at((sx * .365, .27, -.42)); sh = '1d2226'; o.box('canvas', (0, .12, .06), (.42, .10, .46), Rx(-9), sh, bev=.03); o.box('canvas', (0, .46, -.27), (.42, .66, .09), Rx(-14), sh, bev=.035); o.box('canvas', (0, .82, -.355), (.26, .20, .08), Rx(-12), sh, bev=.03)
        for q in (-1, 1): o.box('canvas', (q * .225, .19, .05), (.05, .16, .42), Rx(-9), sh, bev=.02); o.box('canvas', (q * .225, .50, -.215), (.05, .46, .15), Rx(-14), sh, bev=.02); o.box('canvas', (q * .17, .80, -.29), (.05, .19, .17), Rx(-12) @ Ry(-12 * q), sh, bev=.02); o.beam('canvas', (q * .09, .66, -.262), (q * .075, .22, -.10), .05, .008, RED_)
        o.box('steel', (0, .02, -.02), (.40, .03, .5), None, '4a4f53')
        for q in (-1, 1): M.surf('paint', np.array([[(sx * (half(z, y) - .075), y, z) for z in np.linspace(-.25, .85, 6)] for y in (.34, .60, .84)]), '272d31', flip=(sx > 0) != (q > 0)) if q > 0 else None
        M.beam('steel', (sx * .70, .72, .10), (sx * .70, .70, .42), .02, .05, 'b8bec2')
    for sg in (-1, 1): M.box('paint', (sg * .672, .46, .92), (.03, .46, .30), None, TRIM)
    for x in (.29, .365, .44): M.box('steel', (x, .33, .86), (.055, .09, .015), Rx(35), '9aa1a5')
    M.pole('steel', (.10, .45, .36), (.13, .80, .30), .012, n=8, col='b8bec2'); M.ball('paint', V(.13, .81, .30), .026, 10, RED_); M.pole('steel', (.06, .50, .12), (.05, .82, .26), .014, n=8, col='b8bec2')
    cg = 'c9ced1'                                                   # cage
    for sg in (-1, 1): M.tube('paint', [(sg * .64, .28, .90), (sg * .65, .88, .86), (sg * .555, 1.275, .24), (sg * .555, 1.285, -.34), (sg * .555, 1.26, -.44)], .019, 7, cg); M.tube('paint', [(sg * .64, .28, -.62), (sg * .665, .86, -.60), (sg * .555, 1.285, -.42)], .019, 7, cg); M.tube('paint', [(sg * .54, 1.25, -.46), (sg * .56, .90, -1.18), (sg * .56, .62, -1.42)], .019, 7, cg); M.tube('paint', [(sg * .66, .40, .78), (sg * .67, .60, -.58)], .019, 7, cg); M.tube('paint', [(sg * .66, .62, .82), (sg * .67, .36, -.58)], .019, 7, cg)
    M.tube('paint', [(-.555, 1.275, .24), (.555, 1.275, .24)], .017, 6, cg); M.tube('paint', [(-.555, 1.285, -.42), (.555, 1.285, -.42)], .019, 7, cg); M.tube('paint', [(-.665, .84, -.60), (.555, 1.27, -.44)], .017, 6, cg); M.tube('paint', [(.665, .84, -.60), (-.555, 1.27, -.44)], .017, 6, cg); M.box('paint', (0, .56, -1.40), (1.2, .06, .5), None, TRIM)
    for a, c_ in ((.0, RED_), (.18, 'd9dde0')): M.pole('paint', (-.30 + a * 3.2, .44, -.98), (-.30 + a * 3.2, .44, -.62), .055, n=12, col=c_)
    # pictures
    def on(key, pts, flip, mat='rally'): u0, v0, u1, v1, _ = UV[key]; n_, k = pts.shape[:2]; M.surf(mat, pts, (1, 1, 1), np.array([[(u0 + (u1 - u0) * j / (k - 1), v0 + (v1 - v0) * i / (n_ - 1)) for j in range(k)] for i in range(n_)]), flip=flip)
    for sg in (-1, 1):
        L = lambda z0, z1, y0, y1: np.array([[(sg * (half(z, y) + .008), y, z) for z in np.linspace(z0, z1, 6)] for y in np.linspace(y0, y1, 4)])
        a, b = (-.06, .50) if sg > 0 else (.50, -.06); on('door%d' % livery, L(a, b, .42, .85), False); a, b = (-1.12, -.36) if sg > 0 else (-.36, -1.12); on('sp%d' % livery, L(a, b, .745, .885), False)
    r = lambda x0, x1, z0, z1, k=5: np.array([[(x, roof(x, z) + .004, z) for x in np.linspace(x0, x1, k)] for z in np.linspace(z0, z1, k)]); on('door%d' % livery, r(-.24, .24, -.92, -.50), False)
    f0, f1 = .80, 1.0; a = np.linspace(-1, 1, 9); W_ = np.array([[Wd[3 + 0, i] * (1 - f) + Wd[4, i] * f + V(0, .003, .006) for i in range(9)] for f in (.25, .97)]); on('sun%d' % livery, W_[:, ::-1], False); M.surf('paint', W_ - V(0, 0, .010), DARK, flip=False)
    x = np.linspace(.42, -.42, 5); on('sun%d' % livery, np.array([[(q, y, tz(q, y) - .006) for q in x[::-1]] for y in (.47, .58)]), False); on('sp%d' % livery, np.array([[(q, y, nz(q, y) + .006) for q in np.linspace(.27, -.27, 5)] for y in (.50, .575)]), False)
    return M
RED_ = 'c8281f'
def wheel(rim='e9ebec'):
    """turns about x; the outside faces +x"""
    M = Mesh(); R = RAD; w = WID / 2; o = M.at((0, 0, 0), Rz(-90)); o.lathe('paint', [(R * .66, -w), (R * .93, -w), (R * .99, -w * .82), (R, -w * .5), (R, w * .5), (R * .99, w * .82), (R * .93, w), (R * .66, w)], 28, col='1a1b1c')
    for k in range(28):                                             # tread blocks
        a = 2 * m.pi * k / 28
        for q in (-1, 0, 1): M.box('paint', (q * w * .62, R * 1.004 * m.cos(a + q * .11), R * 1.004 * m.sin(a + q * .11)), (w * .50, .018, .036), Rx(m.degrees(-a - q * .11)).T @ np.eye(3) if False else np.column_stack((V(1, 0, 0), V(0, m.cos(a + q * .11), m.sin(a + q * .11)), V(0, -m.sin(a + q * .11), m.cos(a + q * .11)))), '141516')
    o.lathe('paint', [(R * .66, w * .96), (R * .70, w * .98), (R * .70, w * .78), (R * .60, w * .2), (R * .58, -w * .9), (R * .66, -w * .96)], 28, col=rim, inner=False)
    for k in range(5):
        a = 2 * m.pi * k / 5; d = V(0, m.cos(a), m.sin(a)); s = V(0, -m.sin(a), m.cos(a))
        for q in (-1, 1): M.flat('paint', [d * .045 + s * q * .012 + V(w * .62, 0, 0), d * R * .67 + s * q * .055 + V(w * .80, 0, 0), d * R * .67 + s * q * .018 + V(w * .80, 0, 0), d * .045 + V(w * .62, 0, 0) - s * q * .008], [(0, 1, 2, 3)], rim); M.flat('paint', [d * .045 + s * q * .012 + V(w * .62, 0, 0), d * R * .67 + s * q * .055 + V(w * .80, 0, 0), d * R * .67 + s * q * .018 + V(w * .80, 0, 0), d * .045 + V(w * .62, 0, 0) - s * q * .008], [(3, 2, 1, 0)], rim)
    o.lathe('paint', [(.075, w * .3), (.075, w * .66), (.045, w * .74), (0, w * .76)], 14, col='7f868b'); o.lathe('steel', [(R * .52, w * .1), (R * .52, w * .16), (R * .2, w * .16)], 24, col='8a8f92'); M.box('paint', (w * .1, R * .36, R * .28), (.05, .10, .12), Rx(-38), RED_); return M
def hand():
    """steering wheel; turns about z, the driver looks along +z"""
    M = Mesh(); M.torus('canvas', .165, .016, 32, 9, col='17191b'); M.box('paint', (0, .165, 0), (.03, .036, .036), None, 'f2c230')
    for a in (0, 180, 262, 278): d = Rz(a) @ V(1, 0, 0); M.beam('steel', d * .03, d * .155, .022, .006, '2a2e31')
    M.lathe('paint', [(.05, -.012), (.05, .012), (.03, .02), (0, .02)], 18, R=Rx(-90), col='22272b'); M.pole('paint', (0, 0, .02), (0, 0, .24), .02, n=8, col='1b1e20'); return M
def tail_lamps():
    M = Mesh()
    for sg in (-1, 1): M.surf('glow', np.array([[(sg * x, y, float(tail(x / half(ZR, y), y)) - .014) for x in (.48, .56, .66, .73)] for y in (.715, .77, .825)]), (1., .10, .06), flip=sg < 0)
    M.box('glow', (0, 1.30, -1.345), (.26, .018, .01), None, (1., .1, .06)); return M
if __name__ == '__main__':
    for n, x in (('body', body(0)), ('wheel', wheel()), ('hand', hand()), ('tail', tail_lamps())): b = x.bake(); print(n, len(b[0]), 'vertices', sum(len(t) for _, t in b[4]), 'triangles', [k for k, _ in b[4]])
