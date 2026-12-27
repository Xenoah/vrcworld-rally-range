"""Trees, shrubs, grass, rocks and railing pieces: things placed many times."""
import numpy as np, math as m
from kit import *
from terrain import fbm
CELL = dict(spruce=(0, 0), fir=(1, 0), larch=(2, 0), pine=(3, 0), grass=(0, 1), gold=(1, 1), white=(2, 1), violet=(3, 1), bush=(0, 2), rust=(1, 2), sedge=(2, 2), yellow=(3, 2))
def uvc(c): x, y = CELL[c]; return x / 4 + .004, 1 - (y + 1) / 4 + .004, (x + 1) / 4 - .004, 1 - y / 4 - .004

def tree(kind, H, seed, layers, spread, droop, dens, bare=.12, tilt=0.):
    r = np.random.default_rng(seed); M = Mesh(); u0, v0, u1, v1 = uvc(kind); k = 5; ty = np.linspace(-.6, H * .97, k); bend = [(tilt * (max(y, 0) / H) ** 2 * H, y, 0) for y in ty]
    M.tube('bark', bend, np.interp(ty, [-.6, .4, H], [H * .024, H * .017, .015]), 6, (.8, .75, .7), False)
    P, N, U, C, T = [], [], [], [], []
    for i in range(layers):
        t = (i + r.uniform(-.2, .2)) / layers; y = H * (bare + (1 - bare) * t); L = spread * H * ((1 - t) ** .85 * .93 + .07) * r.uniform(.88, 1.1); n = max(4, int(dens * (1 - .45 * t))); a0 = r.uniform(0, 7); x0 = tilt * (y / H) ** 2 * H
        for j in range(n):
            a = a0 + 2 * m.pi * j / n + r.normal(0, .14); l = L * r.uniform(.8, 1.12); d = V(m.cos(a), 0, m.sin(a)); s = V(-m.sin(a), 0, m.cos(a)); w = l * .47; dy = droop * (1 - .75 * t); b = len(P)
            for q, (f, dr) in enumerate(((0, .06 * l), (.55, -dy * l * .3), (1, -dy * l * .75))):
                for sg in (-1, 1):
                    P.append(V(x0, y, 0) + d * l * f + V(0, dr - abs(sg) * w * .16 * (f + .4), 0) + s * sg * w * (.85 if f == 1 else 1)); nn = unit(d * (.55 + .4 * f) + V(0, .75, 0) + s * sg * .3); N.append(nn); U.append((u0 if sg < 0 else u1, v0 + (v1 - v0) * f))
                    g = (.52 + .48 * f) * (.72 + .28 * t) * r.uniform(.93, 1.07); C.append((g, g, g * .97, f))
            T += [[b, b + 2, b + 1], [b + 1, b + 2, b + 3], [b + 2, b + 4, b + 3], [b + 3, b + 4, b + 5]]
    for q in range(3):   # leader
        a = q * 2.1; b = len(P); w = spread * H * .16; h0, h1 = H * .86, H * 1.015; s = V(m.cos(a), 0, m.sin(a)) * w; x0 = tilt * .9 * H
        for y, f in ((h0, 0), (h1, 1)):
            for sg in (-1, 1): P.append(V(x0, y, 0) + s * sg); N.append(unit(s * sg + V(0, w, 0))); U.append((u0 if sg < 0 else u1, v0 + (v1 - v0) * f)); C.append((.95, .95, .92, f))
        T += [[b, b + 2, b + 1], [b + 1, b + 2, b + 3]]
    M.put('leaf', P, N, U, T, np.array(C)); return M

def shrub(kind, W, H, n, seed, up=.6):
    r = np.random.default_rng(seed); M = Mesh(); uv = uvc(kind)
    for j in range(n):
        a = m.pi * j / n + r.normal(0, .15); R = Ry(m.degrees(a)) @ Rx(r.uniform(-9, 9)); w, h = W * r.uniform(.85, 1.1), H * r.uniform(.85, 1.1); c = R @ V(0, h / 2 - .04, r.uniform(-.1, .1) * W); x, y = w / 2, h / 2
        v = [c + R @ V(*p) for p in ((-x, -y, 0), (-x, y, 0), (x, y, 0), (x, -y, 0))]; nn = [unit(V(0, up, 0) + (p - V(0, h * .1, 0)) * .7 / W) for p in v]
        M.put('leaf', v, nn, [(uv[0], uv[1]), (uv[0], uv[3]), (uv[2], uv[3]), (uv[2], uv[1])], [[0, 1, 2], [0, 2, 3]], np.array([(.55, .55, .55, 0), (1, 1, 1, 1), (1, 1, 1, 1), (.55, .55, .55, 0)]))
    return M

def ico(n):
    p = (1 + 5 ** .5) / 2; v = [unit(a) for a in [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(n):
        c = {}; g = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in c: c[k] = len(v); v.append(unit(v[a] + v[b]))
            return c[k]
        for a, b, d in f: x, y, z = mid(a, b), mid(b, d), mid(d, a); g += [(a, x, z), (b, y, x), (d, z, y), (x, y, z)]
        f = g
    v = np.array(v); t = np.array(f); n_ = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); bad = (n_ * v[t[:, 0]]).sum(1) < 0; t[bad] = t[bad][:, ::-1]; return v, t
ICO = {k: ico(k) for k in (1, 2, 3)}

def boulder(seed, dims, cuts=9, rough=.16, snow=0., moss=0., base='6b6e70', sub=2):
    """facetted rock in the terrain material (colour alpha: 0 rock, 1 soft ground)"""
    r = np.random.default_rng(seed); v, t = ICO[sub]; v = v.copy(); s = fbm(v[:, 0] * 2 + seed * 7 + v[:, 1], v[:, 2] * 2 - v[:, 1] * 1.4, 1.3, 4, seed) * rough * 2; v *= (1 + s)[:, None]
    for _ in range(cuts): d = unit(r.normal(size=3) * (1, .8, 1)); k = r.uniform(.55, .82); q = v @ d; v -= np.where(q > k, (q - k) * .92, 0)[:, None] * d
    v *= np.array(dims) / 2; v[:, 1] += dims[1] * .24; fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); N = np.zeros_like(v)
    for i in range(3): np.add.at(N, t[:, i], fn)
    N /= np.linalg.norm(N, axis=1)[:, None]; fbu = fbm(v[:, 0] * 1.7 + seed, v[:, 2] * 1.7, 1, 3, 9); c = rgb(base) * (1 + .35 * fbu + .16 * r.normal())[:, None] * np.clip(.62 + .5 * (v[:, 1] - v[:, 1].min()) / dims[1], 0, 1.05)[:, None]; al = np.zeros(len(v))
    if moss: k = np.clip((N[:, 1] - .45) * 3 + fbu, 0, 1) * moss; c = c * (1 - k[:, None]) + rgb('56663a') * k[:, None]; al = k * .5
    if snow: k = np.clip((N[:, 1] - .5 + fbu * .35) * 4, 0, 1) * snow; c = c * (1 - k[:, None]) + rgb('e6edf3') * k[:, None]; al = np.maximum(al, k)
    M = Mesh(); M.put('terrain', v, N, v[:, [0, 2]], t, np.column_stack((c, al))); return M

def rail(kind, L=5.):
    """one post and the line to the next one, L metres ahead along +z"""
    M = Mesh(); o = 'EA622C'
    if kind == 'wood':
        M.tube('timber', [(0, -.7, 0), (0, .95, 0)], [.075, .065], 7); M.pole('timber', (0, .95, 0), (0, 1.0, 0), .066, .03, 7, (.8, .75, .7)); M.pole('rope', (0, .74, 0), (0, .84, 0), .088, n=7, cap=False)
        for h, sag in ((.79, .15), (.42, .13)): t = np.linspace(0, 1, 6); M.tube('rope', np.column_stack((0 * t, h - sag * 4 * t * (1 - t), t * L)), .017, 4, cap=False)
    elif kind == 'steel':
        M.box('steel', (0, .3, 0), (.06, 1.5, .06)); M.box('steel', (0, -.02, 0), (.16, .03, .16))
        M.box('steel', (0, 1.06, L / 2), (.055, .045, L)); [M.box('steel', (0, h, L / 2), (.022, .022, L)) for h in (.78, .5, .22)]
    else:
        M.tube('steel', [(0, -.6, 0), (0, 1.12, 0)], .021, 6, 'b9c6cf'); M.tube('paint', [(0, .98, 0), (0, 1.12, 0)], .027, 6, o)
        t = np.linspace(0, 1, 5); M.tube('rope', np.column_stack((0 * t, .93 - .3 * t * (1 - t), t * L)), .012, 4, (1.25, .62, .3), cap=False)
    return M

def flagpost(kind='wood'):
    """the trail mark: same silhouette from lake to summit"""
    M = Mesh()
    if kind == 'wood': M.tube('timber', [(0, -.8, 0), (0, 2.7, 0)], [.085, .06], 7)
    else: M.tube('steel', [(0, -.8, 0), (0, 2.75, 0)], .035, 7, 'aab4bb'); [M.tube('paint', [(0, y, 0), (0, y + .16, 0)], .04, 7, 'EA622C') for y in (.7, 1.3)]
    M.tube('steel', [(-.03, 2.5, 0), (.62, 2.5, 0)], .014, 5, '3a4248'); M.ball('steel', V(.64, 2.5, 0), .028, 6, '3a4248'); return M
def pennant():
    """swallow-tailed cloth; colour alpha = how freely it moves"""
    M = Mesh(); w, h = .42, .98; n = 7; P = np.array([[(x * w, -t * h + (.17 * h * abs(x - .5) * -2 + .17 * h if t == 1 else 0) * (1), 0) for x in (0, .5, 1)] for t in np.linspace(0, 1, n)]); C = np.array([(1, 1, 1, t) for t in np.linspace(0, 1, n) for _ in range(3)]); uv = [(x, t) for t in np.linspace(0, 1, n) for x in (0, .5, 1)]
    M.surf('flag', P + V(.09, 2.485, 0), C, uv); return M

def impostor(M, size=(256, 512), W=None, H=None):
    """orthographic colour + alpha of a mesh seen along +z; for distant trees"""
    from numba import njit
    from PIL import Image
    from common import CACHE
    atlas = {k: np.asarray(Image.open(CACHE / f'tex/{k}.png').convert('RGBA'), float) / 255 for k in ('leaf', 'bark')}; v, n, uv, c, subs = M.bake()
    w, h = size; out = np.zeros((h, w, 4)); zb = np.full((h, w), 1e9); s = np.column_stack(((v[:, 0] / W + .5) * w, (1 - v[:, 1] / H) * h, v[:, 2]))
    @njit
    def draw(s, uv, c, n, t, tex, out, zb, cut):
        th, tw = tex.shape[:2]
        for k in range(len(t)):
            a, b, d = t[k]; x0, y0, x1, y1, x2, y2 = s[a, 0], s[a, 1], s[b, 0], s[b, 1], s[d, 0], s[d, 1]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(ar) < 1e-6: continue
            for y in range(max(0, int(min(y0, y1, y2))), min(out.shape[0], int(max(y0, y1, y2)) + 2)):
                for x in range(max(0, int(min(x0, x1, x2))), min(out.shape[1], int(max(x0, x1, x2)) + 2)):
                    px, py = x + .5, y + .5; B = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; C = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; A = 1 - B - C
                    if A < 0 or B < 0 or C < 0: continue
                    z = A * s[a, 2] + B * s[b, 2] + C * s[d, 2]
                    if z >= zb[y, x]: continue
                    q = tex[int((1 - (A * uv[a, 1] + B * uv[b, 1] + C * uv[d, 1])) * th) % th, int((A * uv[a, 0] + B * uv[b, 0] + C * uv[d, 0]) * tw) % tw]
                    if q[3] < cut: continue
                    zb[y, x] = z; l = .62 + .38 * (A * n[a, 1] + B * n[b, 1] + C * n[d, 1])
                    for i in range(3): out[y, x, i] = q[i] * (A * c[a, i] + B * c[b, i] + C * c[d, i]) * l
                    out[y, x, 3] = 1
    for mat, t in subs: draw(s, uv, c, n, t, atlas[mat], out, zb, .4)
    return out

def library():
    """name -> (LOD0 mesh, group). Group decides chunk layer."""
    L = {}
    L['spruce_a'] = tree('spruce', 14, 1, 15, .23, .55, 8); L['spruce_b'] = tree('spruce', 10, 2, 12, .27, .5, 8, .08); L['fir_c'] = tree('fir', 18, 3, 17, .19, .7, 8, .16); L['larch_d'] = tree('larch', 12, 4, 12, .25, .25, 7, .2)
    L['dwarf_e'] = tree('pine', 2.6, 5, 6, .62, .1, 8, .04, .18)
    for i, (k, w, h, n) in enumerate([('grass', .95, .62, 3), ('gold', 1., .85, 3), ('sedge', .8, .42, 3), ('white', .75, .5, 2), ('violet', .75, .52, 2), ('yellow', .75, .5, 2)]): L['grass_%d' % i] = shrub(k, w, h, n, 20 + i)
    L['bush_0'] = shrub('bush', 1.5, 1.05, 4, 31); L['bush_1'] = shrub('rust', 1.3, .8, 4, 32)
    dims = [(1.2, .8, 1), (2.2, 1.3, 1.7), (.7, .4, .6), (3.4, 2.2, 2.6), (1.6, 1.9, 1.3), (5., 3.4, 4.2)]
    for i, d in enumerate(dims): L['rock_%d' % i] = boulder(40 + i, d, moss=.8, sub=1 if i == 2 else 2)
    for i, d in enumerate(dims): L['rock_%d' % (i + 6)] = boulder(60 + i, d, snow=1., base='5d656d', sub=1 if i == 2 else 2)
    for k in ('wood', 'steel', 'rope'): L['rail_' + k] = rail(k)
    L['post_wood'] = flagpost('wood'); L['post_steel'] = flagpost('steel'); L['pennant'] = pennant(); return L
TREES = ['spruce_a', 'spruce_b', 'fir_c', 'larch_d', 'dwarf_e']
BOARD = {}   # impostor card sizes
def boards(L):
    from PIL import Image
    from common import CACHE
    at = np.zeros((512, 1280, 4))
    for i, k in enumerate(TREES):
        v = L[k].bake()[0]; H = v[:, 1].max() * 1.02; W = 2 * abs(v[:, [0, 2]]).max() * 1.02; BOARD[k] = (W, H); im = impostor(L[k], W=W, H=H); a = im[..., 3:]
        from scipy.ndimage import gaussian_filter as gf
        k_ = gf(im[..., 3], 5)[..., None]; fill = np.dstack([gf(im[..., j] * im[..., 3], 5) for j in range(3)]) / (k_ + 1e-3); at[:, i * 256:(i + 1) * 256] = np.dstack((np.where(a > 0, im[..., :3], fill), im[..., 3]))
        M = Mesh(); u0, u1 = i / 5 + .001, (i + 1) / 5 - .001
        for q in range(2):
            R = Ry(90 * q); x = W / 2; vv = np.array([R @ V(*p) for p in ((-x, 0, 0), (-x, H, 0), (x, H, 0), (x, 0, 0))]); nn = [unit(V(0, .8, 0) + unit(p * (1, 0, 1)) * .6) for p in vv]
            M.put('treecard', vv, nn, [(u0, 0), (u0, 1), (u1, 1), (u1, 0)], [[0, 1, 2], [0, 2, 3]], np.array([(1, 1, 1, 0), (1, 1, 1, 1), (1, 1, 1, 1), (1, 1, 1, 0)]))
        L['card_' + k] = M
    Image.fromarray((np.clip(at, 0, 1) * 255).astype(np.uint8)).save(CACHE / 'tex/trees.png'); return L
if __name__ == '__main__':
    L = boards(library())
    for k, M in L.items(): b = M.bake(); print(k, len(b[0]), sum(len(t) for _, t in b[4]))
