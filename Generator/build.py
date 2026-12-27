"""Assembles terrain, planting and props into Park.bytes (read by Unity, Blender and the browser)."""
import numpy as np, json, struct, sys, time
from numba import njit, prange
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image
import terrain as T, props, flora, materials, sound, signs, unity
from terrain import P, S, HW, PX, PY, PZ, FX, FZ, fbm, sstep, height, natural, nearest, LAKE_Y
from kit import *
from common import *
t0 = time.time(); lap = lambda m: '--macro-part' not in sys.argv and print(f'{time.time() - t0:6.1f}s', m, flush=True)
SUN = unit((.72, .335, -.62)); SC, WIRE = props.build(); lap('props'); '--macro-part' not in sys.argv and print(materials.write_lights(SC, P, SUN, LAKE_Y), 'rooms, lamps'); F = T.FIELD.astype(float)

@njit(parallel=True, cache=True)
def sunlight(F, dx, dy, dz, g):
    H, W = F.shape; out = np.ones((H, W))
    for j in prange(H):
        for i in range(W):
            x, y, h = float(i), float(j), F[j, i] + 1.5; w = 1.
            for k in range(1, 900):
                s = .6 + k * .9 * (1 + k * .002); a = x + dx * s; b = y + dz * s; q = h + dy * s * g
                if a < 0 or b < 0 or a >= W - 1 or b >= H - 1 or q > 3250: break
                ia, ib = int(a), int(b); u, v = a - ia, b - ib; t = F[ib, ia] * (1 - u) * (1 - v) + F[ib, ia + 1] * u * (1 - v) + F[ib + 1, ia] * (1 - u) * v + F[ib + 1, ia + 1] * u * v; c = (q - t) / (s * g * .012 + 1.2)
                if c < w: w = c
                if w < 0: w = 0.; break
            out[j, i] = w
    return out
SUNMAP = gf(sunlight(F, *(SUN[[0, 1, 2]]), T.G), .7); AO = np.clip(1 - np.clip(gf(F, 5) - F, 0, None) / 60 - np.clip(gf(F, 18) - F, 0, None) / 420, .45, 1); lap('sun')
def samp(A, x, z): return map_coordinates(A, np.array([(np.ravel(z) - T.Z0) / T.G, (np.ravel(x) - T.X0) / T.G]), order=1, mode='nearest').reshape(np.shape(x))
def normals(x, z, e, fn=height): a = fn(x + e, z) - fn(x - e, z); b = fn(x, z + e) - fn(x, z - e); n = np.stack((-a, 2 * e * np.ones_like(a), -b), -1); return n / np.linalg.norm(n, axis=-1)[..., None]
C_ = {k: rgb(v) for k, v in dict(moss='3b4833', needle='55482f', meadow='54613d', gold='83754e', heath='7a5a3a', scree='77706a', rockl='6d6a62', rockh='646d77', dark='3f4448', snow='dbe3ea', ice='a9cfdf', sand='8d8468').items()}
def mixc(a, b, k): return a * (1 - k[..., None]) + b * k[..., None]
def ground_colour(x, z, y, n, d=None):
    """albedo and softness (0 rock, .5 soil, 1 snow)"""
    q1, q2, q3 = fbm(x, z, 640, 4, 401), fbm(x, z, 90, 4, 402), fbm(x, z, 14, 3, 403); alt = y + 5649; ny = n[..., 1]; v = q1 * .5 + q2 * .7 + q3 * .35; a = alt + v * 330
    c = np.zeros(x.shape + (3,)) + C_['moss']; c = mixc(c, C_['needle'], sstep(-.1, .5, q2 + q3 * .4)); c = mixc(c, C_['meadow'], sstep(2650, 3050, a)); c = mixc(c, C_['gold'], sstep(3150, 3650, a)); c = mixc(c, C_['heath'], sstep(.1, .6, q2 - .1 * q3) * sstep(3150, 3600, a) * .7); c = mixc(c, C_['scree'], sstep(4000, 4550, a)); c = c * (1 + .28 * q3 + .16 * q2)[..., None]
    rock = 1 - sstep(.60, .76, ny + .09 * q2 + .08 * q3); rock = np.maximum(rock, sstep(4250, 4800, a) * (1 - sstep(.80, .93, ny + .1 * q3)) * .75); rc = mixc(C_['rockl'] + 0 * c, C_['rockh'], sstep(3700, 5200, a)); strata = .5 + .5 * np.sin((y + 26 * q1 + 9 * q2) * .115); rc = mixc(rc, C_['dark'], np.clip(.22 + .35 * strata + .5 * q2, 0, .85)); c = mixc(c, rc, rock)
    sn = sstep(4450, 5550, alt + v * 520 + (ny - .78) * 1700); sn = sn * sstep(.56, .74, ny + .20 * q3 + .13 * q2 + sstep(5600, 7600, alt) * .05); c = mixc(c, C_['snow'] * (1 - .05 * strata * (1 - ny))[..., None], sn)
    if d is not None: ic = sstep(.86, .95, ny) * sstep(3900, 4500, alt) * sstep(700, 1300, d) * (.35 + .5 * sstep(0, .5, q2)); c = mixc(c, C_['ice'], ic * .55); sn = np.maximum(sn, ic)
    shore = (1 - sstep(.4, 3.2, y - LAKE_Y)) * (z < -4300); c = mixc(c, C_['sand'] * .8, shore * .8); return np.clip(c, 0, 1), np.clip((1 - rock) * .5 * (1 - sn) + sn, 0, 1)

def canopy(x, z, alt, ny):   # share of ground covered by trees, 0..1
    return np.interp(alt, [2449, 2950, 3300, 3560], [1, .9, .3, 0]) * sstep(-.38, .12, fbm(x, z, 210, 4, 802) + .16) * sstep(.52, .66, ny) * sstep(6, 22, T.lake_sdf(x, z))
def macro_rows(a, N=3072, k_=256):
    xs = T.X0 + (np.arange(N) + .5) / N * (T.X1 - T.X0); zs = T.Z0 + (np.arange(N) + .5) / N * (T.Z1 - T.Z0); x, z = np.meshgrid(xs, zs[a:a + k_]); d, i = nearest(x, z); y = height(x, z)
    n = normals(x, z, 4., lambda a, b: natural(a, b) + fbm(a, b, 46, 4, 211, .5, True) * 5.5); c, s = ground_colour(x, z, y, n, d); c = c * samp(AO, x, z)[..., None]; k = canopy(x, z, y + 5649, n[..., 1]) * sstep(12, 60, d - HW[i]); c = mixc(c, V(.115, .155, .105) * (1 + .5 * fbm(x, z, 13, 3, 811))[..., None], k * .8)
    path = 1 - sstep(HW[i] - .3, HW[i] + 2.2, d); pc = np.where((PY[i] > 300)[..., None], C_['snow'] * .9, C_['sand']); c = mixc(c, pc, path * .6); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    return u8(c), u8(np.dstack((n[..., 0] * .5 + .5, n[..., 2] * .5 + .5, samp(SUNMAP, x, z))))
def macro(N=3072):
    """ground colour and normals seen from afar; four processes, one quarter each"""
    import subprocess, os; e = dict(os.environ, NUMBA_NUM_THREADS='1'); ps = [subprocess.Popen([sys.executable, __file__, '--macro-part', str(k)], env=e) for k in range(4)]
    assert not any([p.wait() for p in ps]); r = [np.load(CACHE / f'macro{k}.npy') for k in range(4)]; a = np.concatenate(r)[::-1]
    for k, f in enumerate(('macro', 'macro_n')): Image.fromarray(np.ascontiguousarray(a[..., k * 3:k * 3 + 3])).save(CACHE / f'tex/{f}.png', compress_level=3)
    lap('macro')

MESH = []; blob = bytearray(); NODES = []; INST = []
def put(a): 
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(a.tobytes()); return o
def store(name, v, n, uv, c, subs, quant=False):
    v = np.asarray(v, float); m_ = dict(name=name, count=len(v), quant=quant, uv=-1, col=-1)
    if quant: lo = v.min(0); sc = np.maximum(v.max(0) - lo, 1e-3) / 65535; m_['lo'] = [float(q) for q in lo]; m_['sc'] = [float(q) for q in sc]; m_['pos'] = put(np.column_stack((np.round((v - lo) / sc), np.zeros(len(v)))).astype('<u2'))
    else: m_['pos'] = put(v.astype('<f4'))
    n = np.asarray(n); m_['nrm'] = put(np.column_stack((np.round(n * 127), np.zeros(len(n)))).astype('i1'))
    if uv is not None: m_['uv'] = put(np.asarray(uv).astype('<f4'))
    if c is not None: m_['col'] = put(np.round(np.clip(c, 0, 1) * 255).astype('u1'))
    wide = len(v) > 65535; m_['wide'] = wide; m_['sub'] = [dict(mat=mt, first=put(np.asarray(t).astype('<u4' if wide else '<u2')), count=int(np.asarray(t).size)) for mt, t in subs]; MESH.append(m_); return name
def node(name, parent=-1, pos=(0, 0, 0), q=(0, 0, 0, 1), scale=(1, 1, 1), mesh='', col=0, tag='', off=False, lod=0, box=None, shadow=True, loc=False):
    loc = bool(loc or name in materials.LOCAL or parent >= 0 and NODES[parent]['local'])
    NODES.append(dict(name=name, parent=parent, pos=[round(float(v), 5) for v in pos], rot=[round(float(v), 6) for v in q], scale=[float(v) for v in scale], mesh=mesh or '', local=loc, col=col, tag=tag, off=bool(off), lod=lod, box=[round(float(v), 4) for b in box for v in b] if box else [], shadow=bool(shadow))); return len(NODES) - 1
def quads(n, k, a0=0): a = np.arange(n * k).reshape(n, k) + a0; a, b, c, d = a[:-1, :-1].ravel(), a[1:, :-1].ravel(), a[1:, 1:].ravel(), a[:-1, 1:].ravel(); return np.vstack((np.column_stack((a, b, c)), np.column_stack((a, c, d))))

def deck_mat(s):
    if s < 420 or 2180 <= s < 2250 or 2900 <= s < 3140 or s >= 23985 or 8940 <= s < 9060 or 5950 <= s < 6050: return 'deck'
    if any(a <= s < b for a, b in T.SPANS[3:]): return 'grate'
    return 'gravel' if s < 11950 else 'snowpath'
def surfaces():
    o = []
    for s in range(0, 24000, 10):
        k = deck_mat(s)
        if not o or o[-1][1] != k: o.append((s, k))
    return o
DARK = (0, 3, 4, 14, 15, 16, 17, 18, 19, 20, 23, 24)   # trail pieces that pass through rooms or lamp light
def trail():
    g = node('Trail'); tris = quads(301, 2)
    for i in range(32):
        p = P[i * 300:i * 300 + 301]; w = p[:, 7]; e = lambda d: p[:, 1:4] + np.column_stack((d * p[:, 6], 0 * d, -d * p[:, 5])); v = np.stack((e(-w), e(w)), 1).reshape(-1, 3); uv = np.stack((np.stack((-w, p[:, 0]), -1), np.stack((w, p[:, 0]), -1)), 1).reshape(-1, 2)
        n = np.repeat(np.array([unit(np.cross(p[min(k + 1, 300), 1:4] - p[max(k - 1, 0), 1:4], V(p[k, 6], 0, -p[k, 5]))) for k in range(301)]), 2, 0); n = n * np.sign(n[:, 1:2]); mats = [deck_mat((i * 300 + k) * 2.5) for k in range(300)]; col = np.clip(.86 + .16 * fbm(v[:, 0], v[:, 2], 9, 3, 500), 0, 1)[:, None] * np.ones((1, 4)); col[:, 3] = 1; subs = []
        for m_ in dict.fromkeys(mats): k = np.array([a for a in range(300) if mats[a] == m_]); subs.append((m_, np.vstack((tris[k], tris[k + 300]))))
        node('Deck_%02d' % i, g, mesh=store('Deck_%02d' % i, v, n, uv, col, subs), col=1, loc=i in DARK)
        E = Mesh(); run = [k for k in range(300) if mats[k] in ('deck', 'grate') and (i * 300 + k) * 2.5 > 24 and not any(a <= (i * 300 + k) * 2.5 < b for a, b in T.SPANS[1:])]
        for sg in (-1, 1):
            q = e(sg * w); qo = e(sg * (w + .06))
            for k in run: E.surf('timber' if mats[k] == 'deck' else 'steel', np.array([[q[k] + V(0, .035, 0), qo[k] + V(0, .035, 0), qo[k] - V(0, .34, 0)], [q[k + 1] + V(0, .035, 0), qo[k + 1] + V(0, .035, 0), qo[k + 1] - V(0, .34, 0)]]), (.7, .64, .58), two=True)
        if E: b = E.bake(); o = b[0].mean(0); node('Edge_%02d' % i, g, pos=o, mesh=store('Edge_%02d' % i, b[0] - o, *b[1:]), lod=400)
OFF = np.array([0, .35, .9, 1.8, 3.2, 5.5, 9, 14.5, 23, 36.])
def corridor():
    g = node('Ground'); tot = 0
    for i in range(32):
        k = np.arange(i * 300, i * 300 + 301, 2); p = P[k]; j = np.arange(len(k)); rnd = fbm(p[:, 0:1] * .9 + OFF[None] * 7, OFF[None] * 11 + 0 * p[:, 0:1], 5, 2, 77) * np.minimum(OFF * .22, 2.2)[None]; L = -(p[:, 7:8] + OFF[None] + rnd)[:, ::-1]; Rr = p[:, 7:8] + OFF[None] - rnd; d = np.concatenate((L, p[:, 7:8] * np.array([[-.5, 0, .5]]), Rr), 1); x = p[:, 1:2] + d * p[:, 6:7]; z = p[:, 3:4] - d * p[:, 5:6]; y = height(x, z); wet = np.zeros_like(y); y[:, [0, -1]] -= 9
        n = normals(x, z, .8); nb = normals(x, z, 5.); n = n * .6 + nb * .4; n /= np.linalg.norm(n, axis=-1)[..., None]; c, s = ground_colour(x, z, y, nb * .6 + n * .4); c = c * samp(AO, x, z)[..., None] ** .7; u = np.abs(d) - p[:, 7:8]; ed = np.exp(-(np.clip(u, 0, None) / 1.3) ** 2) * (s < .75); c = mixc(c, C_['sand'] * .72, ed * .55); s = s * (1 - .3 * ed)
        v = np.stack((x, y, z), -1).reshape(-1, 3); o = p[75, 1:4]; name = 'Ground_%02d' % i; store(name, v - o, n.reshape(-1, 3), None, np.dstack((c, s)).reshape(-1, 4), [('terrain', quads(*x.shape))], True); node(name, g, pos=o, mesh=name, col=1, loc=i in DARK); tot += x.size * 2
    lap(f'corridor {tot} tris')
def tiles():
    g = node('Massif'); tot = 0; sz = 400; big = {}
    for a in np.arange(T.X0, T.X1, sz):
        for b in np.arange(T.Z0, T.Z1, sz):
            b1 = min(b + sz, T.Z1); gx, gz = np.meshgrid(np.linspace(a, a + sz, 9), np.linspace(b, b1, 9)); d = nearest(gx, gz)[0].min(); st = 10 if d < 130 else 20 if d < 1300 else 40 if d < 3000 else 80; x, z = np.meshgrid(np.arange(a, a + sz + 1, st), np.arange(b, b1 + 1, st)); dd, i = nearest(x, z); y = height(x, z, st == 10) if st == 10 else natural(x, z); y = y - 13 * (1 - sstep(21, 34, dd - HW[i])); n = normals(x, z, 10., natural); k = x.shape
            V_ = np.stack((x, y, z), -1); vs = [V_.reshape(-1, 3)]; ns = [n.reshape(-1, 3)]; ts = [quads(*k)]; base = k[0] * k[1]; dn = V(0, -st * 1.1 - 6, 0)
            for e, ne, fl in ((V_[0], n[0], 0), (V_[-1], n[-1], 1), (V_[:, 0], n[:, 0], 1), (V_[:, -1], n[:, -1], 0)):   # skirts
                m_ = len(e); vs += [e, e + dn]; ns += [ne, ne]; q = np.arange(m_ - 1) + base; t = np.vstack((np.column_stack((q, q + m_, q + 1)), np.column_stack((q + 1, q + m_, q + m_ + 1)))); ts.append(t if not fl else t[:, ::-1]); base += 2 * m_
            t = np.vstack(ts); big.setdefault((int((a - T.X0) // 1200), int((b - T.Z0) // 1200)), []).append((np.vstack(vs), np.vstack(ns), t)); tot += len(t)
    for (i, j), L in big.items():      # drawn in pieces of 1.2 km
        v = np.vstack([q[0] for q in L]); n = np.vstack([q[1] for q in L]); at = np.cumsum([0] + [len(q[0]) for q in L]); t = np.vstack([q[2] + a_ for q, a_ in zip(L, at)]); o = V(*np.round((v.min(0) + v.max(0)) / 2)); name = f'Massif_{i:02d}_{j:02d}'; store(name, v - o, n, None, None, [('massif', t)], True); node(name, g, pos=o, mesh=name)
    lap(f'massif {tot} tris')
def water_sky():
    g = node('Water'); x, z = np.meshgrid(np.arange(-560, 961, 20.), np.arange(-5220, -4439, 20.)); dep = LAKE_Y - height(x, z); keep = dep > -4; t = quads(*x.shape); ok = keep.ravel()[t].any(1); v = np.stack((x, 0 * x, z), -1).reshape(-1, 3); a = np.clip(dep / 7, 0, 1).ravel(); used, t = np.unique(t[ok], return_inverse=True); t = t.reshape(-1, 3); c = np.column_stack((a, np.clip(dep.ravel(), 0, 1), a * 0 + 1, np.ones_like(a)))[used]
    node('Lake', g, pos=(0, LAKE_Y, 0), mesh=store('Lake', v[used], np.tile((0, 1., 0), (len(used), 1)), None, c, [('lake', t)]), shadow=False)
    st = np.array(T.STREAM, float); L = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(st[:, :2], axis=0).T)))); q = np.arange(0, L[-1] + 1, 4.); cx, cz = gf(np.interp(q, L, st[:, 0]), 2.2, mode='nearest'), gf(np.interp(q, L, st[:, 1]), 2.2, mode='nearest'); tx, tz = np.gradient(cx), np.gradient(cz); l = np.hypot(tx, tz); sx, sz = tz / l, -tx / l; Q = []; C = []; uv = []
    for k in range(len(q)):
        w = 2.6 + .8 * m.sin(k * .7); off = np.array([-1, -.4, .4, 1]) * w; x, z = cx[k] + sx[k] * off, cz[k] + sz[k] * off; y = height(x, z); y = np.maximum(y, y.min()) * .25 + y.min() * .75 + .38 + .1 * m.sin(k * 2.1); Q.append(np.column_stack((x, y, z))); C += [(.85, .96, 1, f) for f in (.15, .85, .85, .15)]; uv += [(o * .22, q[k] * .13) for o in off]
    Q = np.array(Q); o = Q[len(Q) // 2, 1].copy(); M = Mesh(); M.surf('stream', Q - o, np.array(C), uv, flip=np.cross(Q[1, 0] - Q[0, 0], Q[0, 3] - Q[0, 0])[1] < 0); node('Stream', g, pos=o, mesh=store('Stream', *M.bake()), shadow=False)
    # mountains beyond the park
    ax = np.concatenate((np.linspace(-46000, -9000, 34), np.linspace(-7800, 7800, 27), np.linspace(9000, 46000, 34))); x, z = np.meshgrid(ax, ax); ox = np.clip(np.abs(x) - 5990, 0, None); oz = np.clip(np.maximum(z - 6990, -6790 - z), 0, None); out = np.hypot(ox, oz); ed = natural(np.clip(x, T.X0, T.X1), np.clip(z, T.Z0, T.Z1)); r = np.hypot(x, z)
    fh = -3500 + (fbm(x, z, 9500, 6, 601, .52, True) - .30) * 7600 * np.interp(r, [7000, 14000, 30000, 46000], [.55, .85, .8, .5]) * np.where(z < -5000, np.interp(np.abs(x), [2500, 9000], [.3, 1]), 1); fh = np.where(fh > 300, 300 + (fh - 300) * .42, fh); y = ed * (1 - sstep(0, 2600, out)) + fh * sstep(0, 2600, out) - np.where(out <= 0, 420, 0) - np.where(out < 900, 60, 0)
    gy, gx = np.gradient(y, ax, ax); n = np.stack((-gx, np.ones_like(y), -gy), -1); n /= np.linalg.norm(n, axis=-1)[..., None]; c, s = ground_colour(x, z, y, n * V(.8, 1.15, .8)); node('Backdrop', g, mesh=store('Backdrop', np.stack((x, y, z), -1).reshape(-1, 3), n.reshape(-1, 3), None, np.dstack((c, s)).reshape(-1, 4), [('far', quads(*x.shape))]), shadow=False)
    # sea of clouds, 4,060 m: the trail breaks through it between CP10 and CP11
    CY = -1590.; ax = np.concatenate((np.linspace(-42000, -9000, 24), np.linspace(-8000, 8000, 101), np.linspace(9000, 42000, 24))); x, z = np.meshgrid(ax, ax); y = 105 * fbm(x, z, 1700, 4, 701, .5) + 40 * (fbm(x, z, 520, 3, 702, .5, True) - .5); inn = (np.abs(x) < 6000) & (z > -6800) & (z < 7000); gr = np.where(inn, natural(x, z), np.where(np.hypot(x, z) < 9500, -2200, -2600)); a = sstep(20, 210, CY + y - gr); a = np.where(inn, a, np.clip(1.02 + .7 * fbm(x, z, 5200, 3, 704), 0, 1)); L_ = np.hypot((x - 60) / 1100, (z + 3300) / 1900); a = a * sstep(.62, .98, L_ + .3 * fbm(x, z, 1100, 3, 703)); a = a * (1 - sstep(30000, 41000, np.hypot(x, z)))
    t = quads(*x.shape); ok = (a.ravel()[t] > .01).any(1); used, t = np.unique(t[ok], return_inverse=True); t = t.reshape(-1, 3); v = np.stack((x, y, z), -1).reshape(-1, 3)[used]; gy, gx = np.gradient(y, ax, ax); n = np.stack((-gx, np.ones_like(y), -gy), -1); n /= np.linalg.norm(n, axis=-1)[..., None]; node('CloudSea', g, pos=(0, CY, 0), mesh=store('CloudSea', v, n.reshape(-1, 3)[used], None, np.column_stack((np.ones((len(used), 3)), a.ravel()[used])), [('cloudsea', t)]), shadow=False); lap('water, backdrop, clouds')

NEAR = []; FAR = []; LIB = flora.boards(flora.library()); PROTO = list(LIB)
def add(L, k, pos, R, sc, tint=1.): L.append((PROTO.index(k), *pos, *quat(R), *(np.ones(3) * sc), tint))
def planting():
    r = np.random.default_rng(88); g = []
    def ring(n, s0, s1, lo, hi, pw=1.4):   # points beside the trail
        s = r.uniform(s0, s1, n); i = np.minimum((s / 2.5).astype(int), 9599); u = lo + (hi - lo) * r.random(n) ** pw; sd = r.choice((-1, 1), n); d = (HW[i] + u) * sd; x = PX[i] + d * FZ[i]; z = PZ[i] - d * FX[i]; dd, j = nearest(x, z); ok = dd - HW[j] > lo * .9; return x[ok], z[ok], S[j][ok], (dd - HW[j])[ok]
    def masts(x, z):   # no tree in front of a relay mast, seen from camp
        ok = np.ones(len(x), bool)
        for px, pz in props.RIDGE.values(): f = np.array([16. - px, -5074. - pz]); f /= np.hypot(*f); a = (x - px) * f[0] + (z - pz) * f[1]; b = np.abs((x - px) * f[1] - (z - pz) * f[0]); ok &= ~((a > -7) & (a < 90) & (b < 7))
        return ok
    def clear(x, z, s, u, big=False):
        ok = T.span(s) < .3; sd = T.lake_sdf(x, z); ok &= sd > 3
        for px, py, pz, pr in T.PADS: ok &= np.hypot(x - px, z - pz) > pr + 2.5
        ok &= ~((s > 2935) & (s < 3035) & (u < 45)); ok &= T.polyline(x, z, T.STREAM)[0] > (7 if big else 4); ok &= ~((s > 11235) & (s < 11268) & (u < 9)) & ~((s > 11915) & (s < 12095) & (u < 13)) & ~((s > 12720) & (s < 12775) & (u < 9)) & ~((s > 14240) & (s < 14260) & (u < 5)) & ~((abs(s - 17262) < 6) & (u < 5)) & ~((abs(s - 23262) < 5) & (u < 6)); ok &= ~((s > 22410) & (s < 22600) & (u < 8))
        if big: ok &= masts(x, z); t = (z + 5095) / 10180.; ok &= ~((np.abs(x - 10 + 21 * t) < 5 + 60 * t) & (z < -4000)); ok &= ~((z < -5040) & (np.abs(x - 11) < 21)); near = (s % 750 > 742) | (s % 750 < 8); ok &= ~(near & (u < 3.5))
        return ok
    # trees by the trail
    x, z, s, u = ring(9000, 30, 5400, 1.9, 46, .9); y = height(x, z); n = normals(x, z, 3.); alt = y + 5649; den = np.interp(alt, [2449, 2800, 2990, 3300, 3500], [1, .95, .5, .16, 0]) * sstep(-.45, .1, fbm(x, z, 60, 3, 801) + .28); ok = clear(x, z, s, u, True) & (r.random(len(x)) < den) & (n[:, 1] > .52) & (y > LAKE_Y + .8); pts = np.column_stack((x, z)); order = np.where(ok)[0]; taken = []; from scipy.spatial import cKDTree
    tr = cKDTree(pts[order]); drop = set(); [drop.add(max(a, b)) for a, b in tr.query_pairs(2.3)]; order = [o for k, o in enumerate(order) if k not in drop]
    for o in order: q = r.random(); hi = alt[o] > 3050; k = ('larch_d' if q < .34 else 'spruce_b' if q < .62 else 'dwarf_e' if q < .9 else 'spruce_a') if hi else ('spruce_a' if q < .36 else 'spruce_b' if q < .56 else 'fir_c' if q < .73 else 'larch_d'); sc = r.uniform(.72, 1.2) * (.68 if hi and k != 'dwarf_e' else 1); add(NEAR, k, (x[o], y[o] - .15, z[o]), Ry(r.uniform(0, 360)) @ Rx(r.normal(0, 1.6)), sc, r.uniform(.8, 1.1))
    nt = len(order)
    # forest that is only seen from afar
    m_ = 420000; x = r.uniform(-4200, 4200, m_); z = r.uniform(-6780, -2000, m_); d, i = nearest(x, z); y = natural(x, z); n = normals(x, z, 10., natural); alt = y + 5649; den = .55 * canopy(x, z, alt, n[:, 1]) * np.interp(np.hypot(x - 100, (z + 4600) * 1.0), [0, 1400, 2600, 4600], [1, .72, .3, .12]); ok = (d - HW[i] > 47) & (r.random(m_) < den) & (T.lake_sdf(x, z) > 9) & (T.polyline(x, z, T.STREAM)[0] > 8) & masts(x, z); t = (z + 5095) / 10180.; ok &= ~((np.abs(x - 10 + 21 * t) < 8 + 60 * t) & (z < -4000) & (z > -5095))
    for o in np.where(ok)[0]: q = r.random(); k = 'spruce_a' if q < .4 else 'fir_c' if q < .65 else 'larch_d' if q < .65 + np.interp(alt[o], [2500, 3300], [.16, .3]) else 'spruce_b'; add(FAR, 'card_' + k, (x[o], y[o] - .4, z[o]), Ry(r.uniform(0, 360)), r.uniform(.75, 1.25), r.uniform(.72, 1.05))
    nf = len(FAR)
    # rocks
    x, z, s, u = ring(15000, 70, 23950, .55, 30, 1.7); y = height(x, z); n = normals(x, z, 1.5); alt = y + 5649; den = np.interp(alt, [2449, 3000, 3600, 4200, 4900, 5600, 8800], [.35, .4, .35, .8, .9, .5, .45]); ok = clear(x, z, s, u) & (r.random(len(x)) < den); k_ = 0
    for o in np.where(ok)[0]:
        q = r.random(); t = 2 if q < .42 else 0 if q < .68 else 4 if q < .8 else 1 if q < .92 else 3 if q < .985 else 5
        if (t in (1, 3, 5) and u[o] < (2.0, 3.6, 6)[(t - 1) // 2]) or (t in (0, 4) and u[o] < 1.0): t = 2
        snow = alt[o] + r.normal(0, 260) > 4950; nn = n[o]; ax = np.cross((0, 1, 0), nn); R = look(unit(np.cross(V(1, 0, 0), unit(nn * .7 + V(0, .3, 0)))), unit(nn * .7 + V(0, .3, 0))) @ Ry(r.uniform(0, 360)); add(NEAR, 'rock_%d' % (t + 6 * snow), (x[o], y[o] - .12, z[o]), R, r.uniform(.6, 1.35) * np.array([1, r.uniform(.75, 1.2), 1]), r.uniform(.8, 1.05)); k_ += 1
    # grass, flowers, low shrubs
    x, z, s, u = ring(62000, 26, 9800, .12, 13, 1.7); y = height(x, z); n = normals(x, z, 1.2); alt = y + 5649; den = np.interp(alt, [2449, 2700, 2950, 3300, 3900, 4250, 4500], [.62, .5, .7, 1, 1, .5, 0]) * sstep(-.5, .15, fbm(x, z, 11, 3, 803) + .1); ok = clear(x, z, s, u) & (r.random(len(x)) < den) & (n[:, 1] > .58) & (y > LAKE_Y + .3); ng = 0
    for o in np.where(ok)[0]:
        q = r.random(); a = alt[o]; gold = np.interp(a, [2700, 3300, 3700], [.08, .45, .85]); f = fbm([x[o]], [z[o]], 16, 2, 805)[0]
        if q < np.interp(a, [2449, 2600, 2900, 3300, 3700, 4000], [.05, .07, .16, .17, .05, .02]) and u[o] > 1.2: k, sc = 'bush_%d' % (r.random() < np.interp(a, [2600, 3300], [.12, .6])), r.uniform(.6, 1.15)
        elif f > .18 and q < .5 and a < 3700: k, sc = 'grass_%d' % (3 + (1 if f > .34 else 0) + (1 if q < .12 else 0)), r.uniform(.7, 1.1)
        else: k, sc = 'grass_%d' % (2 if a > 4000 and q < .7 else 1 if r.random() < gold else 0), r.uniform(.65, 1.25)
        add(NEAR, k, (x[o], y[o] - .03, z[o]), look(unit(np.cross(V(1, 0, 0), n[o] * .5 + V(0, .5, 0))), n[o] * .5 + V(0, .5, 0)) @ Ry(r.uniform(0, 360)), sc, r.uniform(.75, 1.1)); ng += 1
    lap(f'trees {nt} / far {nf} / rocks {k_} / plants {ng}')
def rails():
    gd = {}; n = 0; skip = [(2958, 3030), (5985, 6015), (8984, 9016), (11238, 11264), (11920, 12090), (12726, 12770), (14243, 14257), (7486, 7514), (9736, 9764), (4488, 4512), (16488, 16512), (23238, 23262), (22415, 22590)]
    look_ = []
    def piece(p0, p1, kd, k):       # shear, not tilt, so posts stay upright: three columns of an affine matrix
        v = p1 - p0; hl = np.hypot(v[0], v[2]); NEAR.append((PROTO.index('rail_' + kd), *p0, *quat(look(v * V(1, 0, 1))), 1, 1, hl / 5., .95 + .1 * m.sin(k), v[1] / hl)); gd.setdefault(int(S[k] // 750), []).append((p0, p1))
    for k in range(8, 9594, 2):
        s = S[k]
        if T.span(s) > .4 or any(a - 4 < s < b - 1 for a, b in skip): continue
        for sg in (-1, 1):
            a, b = P[k], P[k + 2]; e = lambda p: p[1:4] + V(p[6], 0, -p[5]) * sg * (p[7] + .14); q = lambda p, o: (p[1] + p[6] * sg * (p[7] + o), p[3] - p[5] * sg * (p[7] + o)); h = height(np.array([q(a, 3.2)[0], q(b, 3.2)[0]]), np.array([q(a, 3.2)[1], q(b, 3.2)[1]]))
            if h.min() > min(a[2], b[2]) - 1.15: continue
            p0, p1 = e(a), e(b)
            if min(np.hypot(q_[0] - T.LOOKOUT[0] - .4, q_[2] - T.LOOKOUT[2]) for q_ in (p0, p1)) < 6.4: look_.append((p0, p1)); continue
            piece(p0, p1, 'wood' if s < 6000 else 'steel' if s < 11900 else 'rope', k); n += 1
    # round the summit: from the lookout's own railing along the platform, and back to the trail on the other side
    def line(*pts, seen=True):
        for a, b in zip(pts, pts[1:]):
            c = max(1, int(np.ceil(np.hypot(*(b - a)[[0, 2]]) / 5.2)))
            for t in range(c): p0, p1 = a + (b - a) * t / c, a + (b - a) * (t + 1) / c; piece(p0, p1, 'rope', 9590) if seen else gd.setdefault(31, []).append((p0, p1))
    e = T.LOOKOUT; rim = lambda k, sg, f=0.: P[k][1:4] + V(P[k][6], 0, -P[k][5]) * sg * (P[k][7] + .06) + V(P[k][5], 0, P[k][6]) * f
    line(look_[0][0], e + V(3.75, -.05, -2.95)); line(e + V(1.3, -.05, 3.3), rim(9594, -1), rim(9597, -1), rim(9600, -1), rim(9600, -1, 7.8)); line(rim(9600, -1, 7.8), rim(9600, 1, 7.8), seen=False); line(rim(9600, 1, 7.8), rim(9600, 1), rim(9597, 1), rim(9594, 1))
    g = node('Guards')
    for i, segs in gd.items():
        M = Mesh(); [M.surf('none', np.array([[a - V(0, .4, 0), a + V(0, .95, 0)], [b - V(0, .4, 0), b + V(0, .95, 0)]]), two=True) for a, b in segs]; b = M.bake(); node('Guard_%02d' % i, g, mesh=store('Guard_%02d' % i, *b), col=2)
    f = 0
    for k in range(20, 9600, 20):
        s = S[k]; st = s % 750
        if T.span(s) > .2 or min(st, 750 - st) < 12 or (11915 < s < 12095) or (11235 < s < 11268) or (12720 < s < 12775) or (2945 < s < 3032): continue
        sg = 1 if (k // 20) % 2 else -1; p = P[k]; o = p[1:4] + V(p[6], 0, -p[5]) * sg * (p[7] + .42); R = look(V(p[5], 0, p[6])) @ (np.eye(3) if sg > 0 else Ry(180)); y = max(float(height(o[[0]], o[[2]])[0]), p[2] - .6); o[1] = y; kd = 'post_wood' if s < 6000 else 'post_steel'; add(NEAR, kd, o, R, 1); add(NEAR, 'pennant', o, R, 1); f += 1
    lap(f'rail pieces {n}, trail flags {f}')
def pack(name, L, layer):
    a = [tuple(r) + (0.,) * (13 - len(r)) for r in L]; a = np.array(a, float); s = nearest(a[:, 1], a[:, 3]); ch = (S[s[1]] / 50).astype(int) if layer == 0 else ((a[:, 1] + 6000) // 600 + 20 * ((a[:, 3] + 6800) // 600)).astype(int); o = np.lexsort((a[:, 0], ch)); a = a[o]; ch = ch[o]; rows = []
    d = np.zeros(len(a), dtype=[('p', '<f4', 3), ('q', '<i2', 4), ('s', '<f4', 3), ('k', '<u1'), ('t', '<u1'), ('sh', '<i2')]); d['p'] = a[:, 1:4]; d['q'] = np.round(a[:, 4:8] * 32767); d['s'] = a[:, 8:11]; d['k'] = a[:, 0]; d['t'] = np.round(np.clip(a[:, 11], 0, 1.25) * 200); d['sh'] = np.round(a[:, 12] * 8192); assert d.dtype.itemsize == 36
    u, f = np.unique(ch, return_index=True); f = list(f) + [len(a)]; INST.append(dict(name=name, at=put(d), count=len(a), chunks=[dict(id=int(c), first=int(f[k]), count=int(f[k + 1] - f[k])) for k, c in enumerate(u)]))
def main():
    if '--no-macro' not in sys.argv: macro()
    trail(); corridor(); tiles(); water_sky(); planting(); rails()
    for k, M in LIB.items(): store('lib/' + k, *M.bake())
    base = len(NODES); used = {}
    for n in SC.nodes:
        me = n['mesh']
        if me and me not in used: store(me, *SC.meshes[me]); used[me] = 1
        node(n['name'], n['parent'] + base if n['parent'] >= 0 else -1, n['pos'], quat(n['R']), n['scale'], me or '', n['col'], n['tag'], n['off'], n['lod'], n['box'], n['shadow'])
    pack('near', NEAR, 0); pack('far', FAR, 1); head = dict(mats={k: dict(d, shader='Kagami/' + unity.group(k)[0], queue=(3000 + unity.QUEUE.get(k, 0) if d['blend'] else 1000 if d['kind'] == 'sky' else 2450 if d['cut'] else 2000), cast=not d['blend'] and d['kind'] not in unity.NOCAST) for k, d in materials.MATS.items()}, labels=signs.LABEL, meshes=MESH, nodes=NODES, protos=PROTO, inst=INST, wire=WIRE, sun=[round(float(v), 5) for v in SUN], lake=LAKE_Y, sound=dict(beds=sound.BEDS, rest=sound.REST, spots=sound.spots(P, SC.nodes)), route=[round(float(v), 2) for v in P[::4, 1:4].ravel()], names=signs.NAMES, surface=[[int(s), m_] for s, m_ in surfaces()]); js = json.dumps(head, ensure_ascii=False, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); data = b'KAG2' + struct.pack('<I', len(js)) + js + bytes(blob)
    (CACHE / 'Park.bytes').write_bytes(data); lap(f'Park.bytes {len(data) / 1e6:.1f} MB, header {len(js) / 1e6:.2f} MB, {len(NODES)} nodes, {len(MESH)} meshes, {sum(s["count"] for m_ in MESH for s in m_["sub"]) // 3} triangles')
if __name__ == '__main__':
    if '--macro-part' in sys.argv: k = int(sys.argv[-1]); np.save(CACHE / f'macro{k}.npy', np.concatenate([np.dstack(macro_rows(a)) for a in range(k * 768, k * 768 + 768, 256)]))
    else: main()
