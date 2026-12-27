"""Mountain height field. One function, height(x, z), is the ground truth for terrain,
shoulders, planting and props. Unity metres: altitude = y + 5649."""
import numpy as np, math, json
from numba import njit, prange
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from common import DATA, CACHE

P = np.loadtxt(DATA / 'Route.csv', delimiter=',', skiprows=1)   # s x y z alt fx fz hw bank curvature
S, PX, PY, PZ, FX, FZ, HW, BANK, KAP = P[:, 0], P[:, 1], P[:, 2], P[:, 3], P[:, 5], P[:, 6], P[:, 7], P[:, 8], P[:, 9]
MET = json.load(open(DATA / 'metrics.json'))
TREE = cKDTree(np.column_stack((PX, PZ)))
X0, X1, Z0, Z1, G = -6000., 6000., -6800., 7000., 10.
LAKE_Y = -3201.35

# the deck is a bridge here: ground is not pulled up to it
SPANS = [(0, 62), (2188, 2242), (3030, 3092)] + [tuple(round(q / 2.5) * 2.5 for q in b) for b in MET['bridges']]   # pier, timber bridge, lamp bridge, sky bridges

def sstep(a, b, t):
    t = np.clip((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

@njit(cache=True)
def _h(i, j, seed):
    h = (i * 374761393 + j * 668265263 + seed * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return (h ^ (h >> 16)) & 0xffffffff

@njit(cache=True, parallel=True)
def noise(x, z, seed):
    out = np.empty(x.size)
    for n in prange(x.size):
        fx = math.floor(x[n]); fz = math.floor(z[n]); i = int(fx); j = int(fz)
        u = x[n] - fx; v = z[n] - fz
        a = u * u * u * (u * (u * 6 - 15) + 10); b = v * v * v * (v * (v * 6 - 15) + 10)
        r = 0.
        for di in range(2):
            for dj in range(2):
                t = _h(i + di, j + dj, seed) * 1.4629180792671596e-09
                w = (a if di else 1 - a) * (b if dj else 1 - b)
                r += w * (math.cos(t) * (u - di) + math.sin(t) * (v - dj))
        out[n] = r * 1.5
    return out

CELL = 40.
def _cells():
    ix = np.floor((PX - X0) / CELL).astype(np.int64); iz = np.floor((PZ - Z0) / CELL).astype(np.int64); nx, nz = int((X1 - X0) / CELL) + 2, int((Z1 - Z0) / CELL) + 2; k = iz * nx + ix; o = np.argsort(k, kind='stable'); st = np.searchsorted(k[o], np.arange(nx * nz + 1)); return o, st, nx, nz
_O, _ST, _NX, _NZ = _cells()
@njit(cache=True, parallel=True)
def _road(x, z, o, st, nx, nz, S, PX, PY, PZ, HW, BANK):
    """for each point: distance to the centre line, metres along it, signed offset (right +), half width, height and bank there, and a level that joins the legs of a hairpin"""
    out = np.empty((x.size, 7))
    for n in prange(x.size):
        a, b = x[n], z[n]; i = int((a - X0) // CELL); j = int((b - Z0) // CELL); best = 1e18; bk = -1; bt = 0.; sw = 0.; sy = 0.
        for jj in range(max(j - 1, 0), min(j + 2, nz)):
            for ii in range(max(i - 1, 0), min(i + 2, nx)):
                c = jj * nx + ii
                for q in range(st[c], st[c + 1]):
                    k = o[q]; dx = a - PX[k]; dz = b - PZ[k]; r2 = dx * dx + dz * dz
                    if r2 < 1600.: w = (1 - math.sqrt(r2) / 40.) ** 2 / (r2 + 1.) ** 2; sw += w; sy += w * PY[k]
                    for e in (k - 1, k):
                        if e < 0 or e > PX.size - 2: continue
                        ux = PX[e + 1] - PX[e]; uz = PZ[e + 1] - PZ[e]; t = ((a - PX[e]) * ux + (b - PZ[e]) * uz) / (ux * ux + uz * uz); t = min(1., max(0., t)); px = a - PX[e] - ux * t; pz = b - PZ[e] - uz * t; d2 = px * px + pz * pz
                        if d2 < best: best = d2; bk = e; bt = t
        if bk < 0 or best > 1600.: out[n, 0] = -1.; continue
        e = bk; t = bt; ux = PX[e + 1] - PX[e]; uz = PZ[e + 1] - PZ[e]; l = math.sqrt(ux * ux + uz * uz); f = lambda A: A[e] * (1 - t) + A[e + 1] * t
        out[n, 0] = math.sqrt(best); out[n, 1] = f(S); out[n, 2] = ((a - PX[e]) * uz - (b - PZ[e]) * ux) / l; out[n, 3] = f(HW); out[n, 4] = f(PY); out[n, 5] = f(BANK); out[n, 6] = sy / sw if sw > 0 else out[n, 4]
    return out
def road(x, z):
    x = np.asarray(x, float); z = np.asarray(z, float); r = _road(x.ravel(), z.ravel(), _O, _ST, _NX, _NZ, S, PX, PY, PZ, HW, BANK); m = r[:, 0] < 0
    if m.any(): d, i = TREE.query(np.column_stack((x.ravel()[m], z.ravel()[m]))); r[m] = np.column_stack((d, S[i], (x.ravel()[m] - PX[i]) * FZ[i] - (z.ravel()[m] - PZ[i]) * FX[i], HW[i], PY[i], BANK[i], PY[i]))
    return [r[:, k].reshape(x.shape) for k in range(7)]

def fbm(x, z, wl, oct=5, seed=1, gain=.5, ridged=False):
    x = np.asarray(x, float); z = np.asarray(z, float); sh = x.shape
    x = x.ravel(); z = z.ravel()
    t = np.zeros(x.size); a = 1.; f = 1. / wl; tot = 0.; w = np.ones(x.size)
    for k in range(oct):
        c, s = math.cos(k * .73), math.sin(k * .73)
        n = noise((x * c - z * s) * f + k * 17.3, (x * s + z * c) * f - k * 9.1, seed + k)
        if ridged:
            n = (1 - np.abs(n)) ** 2; t += a * n * w; w = np.clip(n * 1.6, 0, 1)
        else:
            t += a * n
        tot += a; a *= gain; f *= 2.03
    return (t / tot).reshape(sh)

@njit(cache=True)
def erode(h, mask, n, seed):
    """droplet erosion; removes and drops material only where mask > 0"""
    np.random.seed(seed); H, W = h.shape
    for _ in range(n):
        x = np.random.random() * (W - 3) + 1; y = np.random.random() * (H - 3) + 1
        dx = 0.; dy = 0.; sp = 1.; wat = 1.; sed = 0.
        for step in range(60):
            i = int(x); j = int(y); u = x - i; v = y - j
            a = h[j, i]; b = h[j, i + 1]; c = h[j + 1, i]; d = h[j + 1, i + 1]
            gx = (b - a) * (1 - v) + (d - c) * v; gy = (c - a) * (1 - u) + (d - b) * u
            h0 = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v
            dx = dx * .35 - gx * .65; dy = dy * .35 - gy * .65
            l = math.sqrt(dx * dx + dy * dy)
            if l < 1e-6: break
            dx /= l; dy /= l; x += dx; y += dy
            if x < 1 or y < 1 or x > W - 3 or y > H - 3: break
            i2 = int(x); j2 = int(y); u2 = x - i2; v2 = y - j2
            h1 = h[j2, i2] * (1 - u2) * (1 - v2) + h[j2, i2 + 1] * u2 * (1 - v2) + h[j2 + 1, i2] * (1 - u2) * v2 + h[j2 + 1, i2 + 1] * u2 * v2
            dh = h1 - h0; cap = max(-dh, .05) * sp * wat * .9
            if sed > cap or dh > 0:
                q = min(dh, sed) if dh > 0 else (sed - cap) * .3
                sed -= q
            else:
                q = -min((cap - sed) * .3, -dh * .8); sed -= q
            m = mask[j, i]
            h[j, i] += q * (1 - u) * (1 - v) * m; h[j, i + 1] += q * u * (1 - v) * m
            h[j + 1, i] += q * (1 - u) * v * m; h[j + 1, i + 1] += q * u * v * m
            sp = min(math.sqrt(max(sp * sp - dh * .12, 0.01)), 6.); wat *= .975

def smax(a, b, k):
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b * (1 - h) + a * h + k * h * (1 - h)

def polyline(x, z, pts):
    """distance to a polyline and the interpolated third column"""
    best = np.full(x.shape, 1e9); val = np.zeros(x.shape)
    for (ax, az, ah), (bx, bz, bh) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az; t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        d = np.hypot(x - ax - t * dx, z - az - t * dz); m = d < best
        best = np.where(m, d, best); val = np.where(m, ah + (bh - ah) * t, val)
    return best, val

# crests (x, z, altitude in Unity Y). They share the summit and close a cirque on each side.
CRESTS = [
    ([(-10, 5090, 3185), (900, 4900, 2560), (1750, 4650, 2700), (2700, 3900, 1950), (3300, 3000, 1650), (3500, 1900, 820), (4100, 700, 900), (4000, -700, -350), (4600, -2100, -420), (4300, -3500, -1500), (3300, -4700, -2150), (2900, -5700, -2750)], .92),
    ([(-10, 5090, 3185), (-1000, 5200, 2650), (-2000, 4800, 2350), (-2700, 3900, 2480), (-3100, 2700, 1250), (-3900, 1700, 1180), (-3700, 300, 150), (-4300, -900, 120), (-3900, -2300, -1150), (-3300, -3400, -1300), (-3000, -4500, -2250), (-3500, -5900, -2500)], .95),
    ([(-10, 5090, 3185), (250, 5800, 2050), (-300, 6900, 700)], 1.0),
    ([(3300, 3000, 1650), (5200, 3400, 800), (6000, 4200, 200)], .85),
    ([(-3900, 1700, 1180), (-5300, 2300, 500), (-6000, 2000, 100)], .85),
    ([(4600, -2100, -420), (6000, -2600, -1000)], .8), ([(-4300, -900, 120), (-6000, -1300, -700)], .8),
]
_ST0 = [(-306, -3892, -2752), (-250, -3960, -2795), (-170, -4035, -2850), (-90, -4120, -2895), (-30, -4205, -2858), (-45, -4290, -2945), (-95, -4390, -3022), (-90, -4480, -3096), (-60, -4560, -3158), (-40, -4652, -3203)]
def _stream():   # from the pool of the falls, under the timber bridge, to the lake
    at = lambda s: np.array([np.interp(s, S, PX), np.interp(s, S, PZ)]); a, b = np.array(_ST0[0][:2]), np.array(_ST0[4][:2]); A, B = at(2990) + (-15, -26), at(2215) + (-13, -3); c = complex(*(B - A)) / complex(*(b - a)); o = []
    for k, (x, z, y) in enumerate(_ST0):
        q = complex(*A) + c * complex(x - a[0], z - a[1]) if k < 5 else complex(x, z) + complex(*(B - b)) * (1 - (k - 4) / 5) ** 1.5; o.append((q.real, q.imag, y))
    return o
STREAM = _stream()
LAKE = np.array([(-22, -5068), (-92, -4994), (-215, -4900), (-318, -4818), (-330, -4752), (-250, -4696), (-120, -4652), (60, -4625), (330, -4610), (600, -4650), (790, -4740), (860, -4850), (760, -4985), (560, -5085), (340, -5135), (120, -5128), (45, -5116), (-10, -5104), (-34, -5090)], float)

def lake_sdf(x, z):
    a = LAKE; b = np.roll(LAKE, -1, 0); x = np.asarray(x, float); z = np.asarray(z, float)
    d = np.full(x.shape, 1e9); ins = np.zeros(x.shape, bool)
    for (ax, az), (bx, bz) in zip(a, b):
        dx, dz = bx - ax, bz - az; t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * dx, z - az - t * dz))
        ins ^= ((az > z) != (bz > z)) & (x < dx * (z - az) / (dz if dz else 1e-9) + ax)
    return np.where(ins, -d, d)

def build():
    xs = np.arange(X0, X1 + 1, G); zs = np.arange(Z0, Z1 + 1, G); x, z = np.meshgrid(xs, zs)
    d, _ = TREE.query(np.column_stack((x.ravel(), z.ravel())), workers=-1); d = d.reshape(x.shape); _ = _.reshape(x.shape)
    mz = np.maximum.accumulate(PZ) + np.arange(len(PZ)) * 1e-7; ty = np.interp(zs, mz, PY); ty = np.where(zs > PZ[-1], PY[-1] - .75 * (zs - PZ[-1]), ty)
    ty = np.where(zs < PZ[0], PY[0] - .055 * (PZ[0] - zs), ty)
    cx = gaussian_filter1d(np.interp(zs, mz, PX), 45)
    w1 = fbm(x, z, 1500, 3, 11) * 420; w2 = fbm(x, z, 1500, 3, 23) * 420
    far = sstep(150, 900, d)
    wx, wz = x + w1 * far, z + w2 * far
    u = np.abs(wx - cx[:, None]); T = ty[:, None]
    f = np.where(u < 650, 0, .55 * (u - 650) ** 1.0) + .35 * np.clip(u - 1250, 0, None)
    h = T - f * sstep(500, 900, u)
    # flat-ish ice in the two side valleys
    lift = np.interp(z, [-6800, -4800, -2000, 2500, 5000, 7000], [-3330, -3150, -2150, -250, 900, 200])
    h = smax(h, lift + 60 * fbm(x, z, 700, 3, 5), 260)
    for pts, sl in CRESTS:
        dd, c = polyline(wx, wz, pts); c = c + 210 * fbm(x, z, 900, 3, 41) - 40
        h = smax(h, c - sl * dd * (1 - .22 * sstep(300, 1800, dd)), 140)
    nearT = sstep(18, 240, d) * (.22 + .78 * sstep(260, 1050, d))
    rid = fbm(wx, wz, 1300, 6, 71, .52, True) - .42; bump = fbm(x, z, 420, 5, 91)
    highness = np.interp(h, [-3300, -2600, -1000, 3000], [.18, .45, 1, 1.05])
    h = h + (rid * 560 + bump * 120) * nearT * highness
    # legs of the trail: ribs and gullies between the bends
    h += (fbm(x, z, 260, 5, 131, .55, True) - .45) * 95 * sstep(14, 120, d) * (1 - far * .5) * np.interp(h, [-3200, -2500, 0], [.25, .6, 1])
    h0 = h.copy()
    erode(h, (sstep(20, 200, d) * .9 + .0).astype(float), 900000, 5)
    h = h0 + np.clip(h - h0, -170, 90)
    # nothing above the summit
    r = np.hypot(x + 10, z - 5090); h = np.minimum(h, 3197 - (.42 + .3 * fbm(x, z, 420, 5, 301, .55, True)) * np.clip(r - 14, 0, 900) - .05 * np.clip(r - 900, 0, 4000))
    # slopes beside the trail stay slopes
    q = np.clip(d - HW[_], 0, None); h = np.clip(h, PY[_] - 7 - .78 * q, PY[_] + 9 + 1.0 * q); h = np.minimum(h, 3196.)
    # one long couloir keeps summit and lake in sight of each other; the trail crosses it on two bridges
    t = (5090 - z) / (5090 + 4520.); ray = 3201.6 - 6402.9 * t - 9; ax = np.abs(x + 18 - 95 * t) + (fbm(x, z, 110, 4, 311, .5, True) - .5) * 46
    cut = ray + np.clip(ax - (16 + 330 * t), 0, None) * .95; k = sstep(2840, 3060, z) * (1 - sstep(4960, 5070, z))
    h = np.where(k > 0, np.minimum(h, cut + (1 - k) * 260), h)
    t = (z + 5090) / 10180.; ray = -3198.4 + 6398 * t - 5; ax = np.abs(x + 21 * t - 10)     # and camp -> summit elsewhere
    h = np.where((z > -4950) & (z < 5030), np.minimum(h, ray + np.clip(ax - 26, 0, None) * .8), h)
    # base valley, lake
    sd = lake_sdf(x, z); sdn = sd + fbm(x, z, 90, 4, 321) * 14 * sstep(6, 50, np.abs(sd)); bowl = LAKE_Y + np.where(sd < 0, np.clip(sd * .28, -26, 0) - .9, 0) + np.clip(sdn, 0, None) * .2 + np.clip(sdn - 24, 0, None) * .64
    bowl = np.where(z > -4700, bowl, bowl + np.clip(sd - 200, 0, None) * .6); h = -smax(-h, -bowl, 24); shore = LAKE_Y + .5 + np.clip(sd - 2, 0, 20) * .05
    h = np.where((sd > 0) & (sd < 300), np.maximum(h, shore), h)
    h = h + (sd > 0) * sstep(8, 420, sd) * sstep(420, 900, x) * (1 - sstep(1500, 2100, x)) * 110 * (z < -4300)
    # stream gully
    gd, gy = polyline(x, z, STREAM); ins = gy - 3.0 + np.clip(gd - 4.5, 0, None) * .95
    h = np.where(gd < 60, np.minimum(h, np.maximum(ins, gy - 3)), h)
    h = gaussian_filter(h, .55)
    np.save(CACHE / 'field.npy', h.astype(np.float32)); return h

try: FIELD = np.load(CACHE / 'field.npy')
except FileNotFoundError: FIELD = None

def natural(x, z):
    global FIELD
    if FIELD is None: FIELD = build()
    c = np.array([(np.ravel(z) - Z0) / G, (np.ravel(x) - X0) / G])
    return map_coordinates(FIELD, c, order=1, mode='nearest').reshape(np.shape(x)).astype(float)

def nearest(x, z):
    r = road(x, z); return r[0], np.clip(np.round(r[1] / 2.5).astype(int), 0, len(S) - 1)

def span(s):
    w = np.zeros(np.shape(s))
    for a, b in SPANS:
        lo = np.ones(np.shape(s)) if a == 0 else sstep(a - 7, a + 1, s); w = np.maximum(w, lo * (1 - sstep(b - 1, b + 7, s)))
    return w

def lateral(s, up, fwd=0., y=0.):
    """world point beside the trail: up > 0 is the uphill side"""
    i = int(round(s / 2.5)); r = np.array([FZ[i], 0, -FX[i]]); f = np.array([FX[i], 0, FZ[i]]); sg = -1. if FX[i] > 0 else 1.
    return np.array([PX[i], PY[i] + y, PZ[i]]) + r * sg * up + f * fwd
LOOKOUT = np.array([-25., 3200.05, 5073.])          # the deck at the summit from which the lake is seen
PADS = [(*lateral(15000, 11.8), 6.6), (*lateral(18000, 11.4), 6.2), (*lateral(3108, 7.4), 3.9), (*lateral(6000, -9.8), 5.6), (*lateral(9000, -10.5), 6.2)]   # dome, radio hut, bridge hut

def height(x, z, rough=True):
    x = np.asarray(x, float); z = np.asarray(z, float); d, s, side, w, py, bank, lev = road(x, z)
    h = natural(x, z)
    if rough:
        a = np.interp(py, [-3200, -2700, -1500, 500, 1500], [.35, .6, 1.2, 1.4, .5])
        h = h + (fbm(x, z, 17, 4, 201, .55) * 2.1 + (fbm(x, z, 46, 3, 211, .5, True) - .5) * 3.4) * a * sstep(1.2, 11, d - w)
    # overhanging cliff at the falls (uphill = right of the trail, heading west)
    m = np.exp(-((s - 2990) / 34.) ** 4) * (side > 0); cliff = py + 1 + 34 * sstep(.8, 5.5, d - w); h = np.where(m > .02, h * (1 - m) + np.maximum(h, cliff) * m, h)
    m = np.exp(-((s - 2992) / 40.) ** 4) * (side < 0) * sstep(1.2, 7, d - w); h = h - 26 * m * (1 - sstep(30, 60, d))
    rv = np.exp(-((s - 3061) / 25.) ** 4) * (d < 150) * (1 - sstep(60, 150, d)); h = h * (1 - rv) + np.minimum(h, py - 19 + np.abs(s - 3061) * .28 - .28 * side * -1) * rv
    b = (1 - span(s)) * (1 - sstep(.7, 15, d - w))
    u = d - w; g = py - bank * np.clip(side, -w - 1.5, w + 1.5) - .10 - .22 * sstep(0, 1.2, u); k = sstep(1.5, 7, u); g = g * (1 - k) + (lev - .32) * k
    g = g + (.34 * np.exp(-((u - 1.5) / .55) ** 2) * sstep(-.1, .25, fbm(x, z, 13, 2, 231)) - .20 * np.exp(-((u - .75) / .35) ** 2)) * (rough is True)      # bank and ditch
    out = h * (1 - b) + g * b
    for px, pyy, pz, pr in PADS:
        q = np.hypot(x - px, z - pz); k = (1 - sstep(pr, pr + 9, q)) * (d - w > .05); out = out * (1 - k) + (pyy - .12) * k
    # the snow shoulder in front of the summit lookout stays below the line from the eye to the lake
    t = LOOKOUT[2] - 1.6 - z; k = sstep(.8, 4, d - w) * (t > .5) * (t < 260); out = np.where(k > 0, out * (1 - k) + np.minimum(out, 3200.6 - .668 * t + np.clip(np.abs(x - LOOKOUT[0] - .012 * t) - 6 - .12 * t, 0, None) * .9) * k, out)
    # keep ground below bridge decks
    sp = span(s); sp = sp * (1 - sstep(4, 12, d - w)); return np.where(sp > .02, np.minimum(out, py - 1.6 * sp - .05), out)

if __name__ == '__main__':
    import time; t = time.time(); FIELD = build(); print('field', FIELD.shape, round(time.time() - t, 1), 's')
    def sight(a, b, n=1500):
        t = np.append(np.linspace(.0002, .01, 400), np.linspace(.01, .996, n)); x = a[0] + (b[0] - a[0]) * t; z = a[2] + (b[2] - a[2]) * t; y = a[1] + (b[1] - a[1]) * t
        g = height(x, z) - y; return g.max(), t[g.argmax()]
    bc = (10.7, -3198.4, -5090); top = (-10.7, 3201.6, 5090)
    print('camp -> summit clearance', sight((10.7, -3198.4, -5074), (-10.7, 3201.6, 5080))); print('summit -> lake', *[sight((-25, 3201.6, 5071), (a, LAKE_Y, b)) for a, b in ((200, -4800), (0, -4950), (-200, -4650), (500, -4700))])
    import PIL.Image as I
    h = FIELD; gy, gx = np.gradient(h, G); n = np.dstack((-gx, np.ones_like(h), -gy)); n /= np.linalg.norm(n, axis=2)[..., None]
    sh = np.clip(n @ np.array([.72, .3, -.62]), 0, 1); im = (40 + 200 * sh) ; I.fromarray(im[::-1].astype(np.uint8)).save(CACHE / 'relief.png')
