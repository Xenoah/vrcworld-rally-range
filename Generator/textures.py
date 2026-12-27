"""Tileable textures, drawn from noise. *_n files hold tangent normals in linear RG(BA)."""
import numpy as np, math
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from common import CACHE
OUT = CACHE / 'tex'; OUT.mkdir(exist_ok=True)
def spec(n, beta=2., seed=0, lo=1, hi=1e9, ax=1., ay=1.):
    r = np.random.default_rng(seed); f = np.fft.fft2(r.normal(size=(n, n))); k = np.fft.fftfreq(n) * n; q = np.hypot(k[None] * ax, k[:, None] * ay); q[0, 0] = 1
    f *= q ** (-beta / 2) * (q >= lo) * (q <= hi); f[0, 0] = 0; a = np.fft.ifft2(f).real; return a / a.std()
def n01(a, k=2.2): return np.clip(a / (2 * k) + .5, 0, 1)
def cells(n, k, seed, sx=1., sy=1.):
    r = np.random.default_rng(seed); p = r.random((k, 2)); y, x = np.mgrid[:n, :n] / n
    t = cKDTree(np.column_stack((p[:, 0] * sx, p[:, 1] * sy)), boxsize=(sx, sy)); d, i = t.query(np.column_stack((x.ravel() * sx, y.ravel() * sy)), k=3, workers=-1)
    return d.reshape(n, n, 3), i.reshape(n, n, 3)
def normal(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k   # +v is up in the image
    z = 1 / np.sqrt(1 + gx * gx + gy * gy); return np.dstack((-gx * z, -gy * z, z)) * .5 + .5
def save(name, a, fmt='png'):
    a = np.clip(a, 0, 1); a = a if a.ndim == 3 else np.dstack([a] * 3); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(OUT / f'{name}.{fmt}', **({'quality': 88} if fmt == 'jpg' else {}))
def mix(a, b, t): t = np.asarray(t)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t
def hexc(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def level(a, m=.5): return np.clip(a - a.mean() + m, 0, 1)

def ground():
    N = 1024
    # rock: fractured planes, strata, grit
    d, i = cells(N, 46, 3, 1, 2.2); r = np.random.default_rng(4); t = r.random((46, 3)); y, x = np.mgrid[:N, :N] / N
    pl = (t[i[..., 0], 0] * .9 + d[..., 0] * (t[i[..., 0], 1] - .3) * 3); cr = np.clip((d[..., 1] - d[..., 0]) * 26, 0, 1)
    h = pl * .55 + cr * .35 + n01(spec(N, 2.4, 5)) * .7 + n01(spec(N, 1.6, 6, 12, 1e9, 1, .25)) * .35 + n01(spec(N, .9, 7, 60)) * .12
    rock = level(gf(h, .6) * .52 + n01(spec(N, 1., 8, 30)) * .16 + cr * .12, .5); rn = normal(gf(h, .8), 5.5)
    g = n01(spec(N, 1.5, 11, 6)); d2, _ = cells(N, 5200, 12); peb = np.clip(1 - d2[..., 0] * 95, 0, 1) ** .6; soil = level(g * .55 + peb * .28 + n01(spec(N, .3, 13)) * .22, .5)
    s = n01(spec(N, 2.6, 21, 3, 90, .5, 1.7)) * .75 + n01(spec(N, .6, 22, 60)) * .1; snow = level(s * .22, .5) + (np.random.default_rng(5).random((N, N)) > .9985) * .3; sn = normal(gf(s, 1.5) + soil * .16, 2.6)
    save('detail', np.dstack((rock, soil, snow))); save('detail_n', np.dstack((rn[..., :2], sn[..., :2])))
    # path surfaces: gravel and trodden snow
    d3, i3 = cells(1024, 5200, 31); c = np.random.default_rng(32).random(5200)[i3[..., 0]]; big = np.clip((c - .62) * 5, 0, 1); st = np.clip((d3[..., 1] - d3[..., 0]) * 60, 0, 1); gh = np.sqrt(np.clip(1 - (d3[..., 0] * 88) ** 2, 0, 1)) * st * big; fine = n01(spec(1024, .5, 34, 40)); soft_ = n01(spec(1024, 1.9, 33, 2))
    save('gravel', mix(mix(hexc('6a5a47'), hexc('9c876a'), np.clip(.5 + soft_ * .55 + fine * .30, 0, 1)), mix(hexc('7a6f61'), hexc('c4b8a4'), c), np.clip(gh * 1.5, 0, 1) * .85)); save('gravel_n', normal(gf(gh * .8 + fine * .10 + soft_ * .25, .7), 2.2))
    # snow that cars have packed: long streaks, a herringbone of studs, blue ice where it is worn
    yy, xx = np.mgrid[:1024, :1024] / 1024; lon = n01(gf(np.random.default_rng(41).normal(size=(1024, 1024)), (60, 1.6), mode='wrap')); wear = n01(spec(1024, 2.2, 42, 2)); q = (np.abs((xx * 8) % 1 - .5) * 2.2 + yy * 48) % 1; tread = np.clip(np.minimum(q, 1 - q) * 6 - .9, 0, 1) * np.clip(np.sin(xx * 2 * np.pi * 4 + 1) * 3, 0, 1) * np.clip(.5 + n01(spec(1024, 2., 43, 2)) * 1.6, 0, 1)
    sh = lon * .32 + wear * .30 - tread * .30 + n01(spec(1024, .6, 44, 30)) * .10; save('snowpath', mix(hexc('a3bacd'), hexc('f6f9fb'), np.clip(.66 + sh * .62, 0, 1))); save('snowpath_n', normal(gf(sh, .9), 2.6))

def grain(n, seed, sx=.06, freq=26):
    a = spec(n, 2.1, seed, 1, 1e9, 1, 9) * .6; y, x = np.mgrid[:n, :n] / n; ring = np.sin((x * freq + a * .55) * 2 * np.pi) * .5 + .5
    return ring * .35 + n01(spec(n, 1.1, seed + 1, 6, 1e9, .7, 14)) * .65

def wood():
    N = 1024; r = np.random.default_rng(7)
    # boardwalk: one tile = 2 x 2 m, boards run across (u), 14 along v
    B = 14; g = grain(N, 50).T; y, x = np.mgrid[:N, :N] / N; b = np.floor(y * B).astype(int); fy = y * B - b; tone = r.random(B)[b]; sh = r.integers(0, N, B)
    gg = g[(np.mgrid[:N, :N][0] + 0), (np.mgrid[:N, :N][1] + sh[b]) % N]; edge = np.clip(np.minimum(fy, 1 - fy) * 13, 0, 1) ** .5
    col = mix(hexc('5f4a37'), hexc('b0906a'), np.clip(gg * .75 + tone * .4 - .1, 0, 1)); grey = mix(col, np.full(3, .47) * hexc('fff4e6'), np.full((N, N), .22) + tone * .15)
    nail = np.zeros((N, N))
    for k in range(B):
        for ux in (.12, .62):
            for o in (.28, .72): cx, cy = (ux + r.normal(0, .004)) * N, (k + o) / B * N; nail = np.maximum(nail, np.exp(-(((np.mgrid[:N, :N][1] - cx) ** 2 + (np.mgrid[:N, :N][0] - cy) ** 2) / 9.)))
    save('deck', grey * (edge * .82 + .18)[..., None] * (1 - nail * .7)[..., None]); save('deck_n', normal(gf(edge * 1.1 + gg * .16 - nail * .4 + tone * .05, .8), 3.4))
    g = grain(512, 60); save('timber', mix(hexc('493628'), hexc('96734f'), np.clip(g * 1.05, 0, 1))); save('timber_n', normal(gf(g, .7), 1.6))
    d, i = cells(512, 260, 71, 1, .28); cr = np.clip((d[..., 1] - d[..., 0]) * 34, 0, 1); h = cr * .8 + n01(spec(512, 1.6, 72)) * .4
    save('bark', mix(hexc('2c241e'), hexc('7d6a58'), np.clip(h * .8, 0, 1))); save('bark_n', normal(gf(h, .8), 3))
    # shingles, 2 m tile, courses along v
    C = 9; K = 11; y, x = np.mgrid[:512, :512] / 512; c = np.floor(y * C).astype(int); fy = y * C - c; ux = x * K + (c % 2) * .5 + r.random(C)[c] * .3; k = np.floor(ux).astype(int) % K; fx = ux - np.floor(ux)
    t = r.random((C, K))[c, k]; gapx = np.clip(np.minimum(fx, 1 - fx) * 14, 0, 1); h = fy * .8 * gapx + t * .15 + n01(spec(512, 1.3, 73, 1, 1e9, 1, 5)) * .22
    save('shingle', mix(hexc('2b3036'), hexc('77797b'), np.clip(t * .5 + fy * .35 * gapx + .1 + .2 * n01(spec(512, 1.4, 74)), 0, 1)) * (.35 + .65 * gapx * np.clip(fy * 9, 0, 1))[..., None]); save('shingle_n', normal(gf(h, .7), 4))

def built():
    d, i = cells(512, 60, 81, 1, 1.6); r = np.random.default_rng(82); t = r.random(60)[i[..., 0]]; e = np.clip((d[..., 1] - d[..., 0]) * 22, 0, 1); n = n01(spec(512, 1.8, 83)); h = np.sqrt(e) * .8 + n * .35
    save('stone', mix(mix(hexc('3e4144'), hexc('8b8a84'), np.clip(t * .7 + n * .5 - .1, 0, 1)), hexc('2a2a29'), 1 - e ** .7)); save('stone_n', normal(gf(h, .9), 4.5))
    n = n01(spec(512, 1.4, 91)); s = n01(spec(512, .8, 92, 20, 1e9, .06, 1)); save('metal', mix(hexc('b8b8b8'), hexc('ffffff'), np.clip(n * .5 + s * .5, 0, 1)) * (1 - .35 * np.clip(n01(spec(512, 2.6, 93)) - .62, 0, 1) * 2.6)[..., None])
    y, x = np.mgrid[:512, :512]; g = ((x % 32) < 5) | ((y % 128) < 9); h = gf(g.astype(float), 1.2); save('grate', mix(hexc('0c0f12'), hexc('8f979c'), np.clip(h * (.65 + .5 * n01(spec(512, 1.6, 94))), 0, 1))); save('grate_n', normal(h, 2.4))
    y, x = np.mgrid[:256, :256]; w = (np.sin(x * np.pi / 2) * np.where((x // 2 + y // 2) % 2, 1, -1)) * .06; save('canvas', np.clip(.86 + w + (n01(spec(256, 1.8, 95)) - .5) * .16, 0, 1))
    a = n01(spec(512, 2.8, 101, 1, 1e9, .35, 2.4)); b = n01(spec(512, 1.9, 102, 3, 1e9, .12, 2)); d, _ = cells(512, 900, 103); bub = np.clip(1 - d[..., 0] * 110, 0, 1); band = np.sin((np.mgrid[:512, :512][0] / 512 * 9 + spec(512, 3, 104, 1, 5) * .22) * 2 * np.pi) * .5 + .5
    save('ice', np.dstack((a * .55 + b * .45, band ** 3, bub))); save('ice_n', normal(gf(a * 1.2 + b * .5, 1), 3.2))
    w = spec(512, 3.2, 111, 3, 60) * .5 + spec(512, 2.4, 112, 14, 120) * .22; save('water_n', normal(w, 2.1))
    f = n01(spec(512, 1.7, 121, 2, 1e9, .09, 1)); f2 = n01(spec(512, 1.1, 122, 10, 1e9, .12, 1)); save('fall', np.dstack((np.clip(f * .8 + f2 * .45 - .12, 0, 1), f2, np.clip((f - .35) * 2, 0, 1))))
    c = n01(spec(512, 3.1, 131, 2)); c2 = n01(spec(512, 2.6, 132, 3)); save('cloud', np.dstack((c, c2, n01(spec(512, 2.2, 133, 8)))))

def leaves():
    """1024 atlas, 4 x 4 cells, straight alpha. Cells: see CELL in models.py"""
    N = 1024; C = 256; SS = 2; rgba = np.zeros((N, N, 4)); r = np.random.default_rng(9)
    from PIL import ImageDraw
    def cell(cx, cy, fn, bg):
        im = Image.new('RGBA', (C * SS, C * SS), (*[int(v * 255) for v in hexc(bg)], 0)); fn(ImageDraw.Draw(im), C * SS); a = np.asarray(im.resize((C, C), Image.LANCZOS), float) / 255
        rgbx = a[..., :3]; al = a[..., 3]; k = gf(al, 3)[..., None]; fill = np.dstack([gf(rgbx[..., j] * al, 3) for j in range(3)]) / (k + 1e-4); rgbx = np.where(al[..., None] > .6, rgbx, np.where(k > .01, fill, hexc(bg)))
        rgba[cy * C:(cy + 1) * C, cx * C:(cx + 1) * C] = np.dstack((rgbx, al))
    def shade(h, k): return tuple(int(np.clip(v * k, 0, 1) * 255) for v in hexc(h)) + (255,)
    def branch(base, L, dens, stem, droop=0.):     # tip at top of the cell
        def f(d, S):
            d.line([(S / 2, S), (S / 2, S * .04)], fill=shade(stem, 1), width=int(S * .018))
            for k in range(26):
                t = k / 25; y = S * (.98 - .92 * t); w = S * .46 * (1 - t) ** .75 * min(1, .3 + t * 4) + S * .02
                for sg in (-1, 1):
                    a = math.radians(38 + r.normal(0, 5)); ex, ey = S / 2 + sg * w * r.uniform(.8, 1), y - w * math.sin(a) * .55 + droop * w; d.line([(S / 2, y), (ex, ey)], fill=shade(stem, .9), width=int(S * .008) + 1)
                    m_ = int(dens * (w / S) * 60) + 3
                    for q in np.linspace(.05, 1, m_):
                        px, py = S / 2 + (ex - S / 2) * q, y + (ey - y) * q
                        for s2 in (-1, 1):
                            aa = math.atan2(ey - y, ex - S / 2) + s2 * r.uniform(.6, 1.15); l = L * S * r.uniform(.7, 1.1); d.line([(px, py), (px + l * math.cos(aa), py + l * math.sin(aa))], fill=shade(base, r.uniform(.65, 1.3)), width=max(2, int(S * .0085)))
        return f
    cell(0, 0, branch('33513f', .055, 1.3, '3d2f25'), '2b4335'); cell(1, 0, branch('3f6147', .05, 1.15, '46362a'), '35513c')
    cell(2, 0, branch('c98a2b', .042, .95, '5a412c'), 'b67d2a'); cell(3, 0, branch('4c6a3c', .07, 1.2, '4b3a2a'), '3f5833')
    def tuft(cols, n, H, seed_heads=None, fl=None):
        def f(d, S):
            for _ in range(n):
                x0 = S * (.5 + r.normal(0, .13)); lean = r.normal(0, .22); h = S * H * r.uniform(.45, 1); w = S * r.uniform(.008, .017); c = shade(cols[r.integers(len(cols))], r.uniform(.7, 1.2)); pts = [(x0 + lean * h * t * t, S - h * t) for t in np.linspace(0, 1, 7)]
                d.polygon([(x - w * (1 - i / 6), y) for i, (x, y) in enumerate(pts)] + [(x + w * (1 - i / 6), y) for i, (x, y) in list(enumerate(pts))[::-1]], fill=c)
                if seed_heads and r.random() < .3: x, y = pts[-1]; d.ellipse([x - w * 1.5, y - w * 5, x + w * 1.5, y + w * 3], fill=shade(seed_heads, r.uniform(.85, 1.15)))
            if fl:
                for _ in range(fl[1]):
                    x, h = S * r.uniform(.2, .8), S * r.uniform(.35, .85) * H; d.line([(S * .5 + (x - S * .5) * .4, S), (x, S - h)], fill=shade('4f6b3a', 1), width=int(S * .008)); R = S * fl[2]
                    for q in range(6): a = q * math.pi / 3 + .3; d.ellipse([x + R * math.cos(a) - R * .72, S - h + R * .7 * math.sin(a) - R * .6, x + R * math.cos(a) + R * .72, S - h + R * .7 * math.sin(a) + R * .6], fill=shade(fl[0], r.uniform(.85, 1.1)))
                    d.ellipse([x - R * .5, S - h - R * .45, x + R * .5, S - h + R * .45], fill=shade(fl[3], 1))
        return f
    cell(0, 1, tuft(['5f7d3e', '748b47', '4a6636'], 95, .82), '5b763c'); cell(1, 1, tuft(['b59a55', 'c8ad67', '8d8748'], 85, .95, 'd8bf82'), 'ab9453')
    cell(2, 1, tuft(['567541', '49653a'], 45, .5, None, ('f0ece2', 10, .026, 'e3b23c')), '55703f'); cell(3, 1, tuft(['4f6e3d', '627f45'], 45, .55, None, ('8a72c8', 12, .025, 'efe6a8')), '55703f')
    def bush(cols, k):
        def f(d, S):
            for _ in range(k):
                a, q = r.uniform(0, math.pi), abs(r.normal(0, .5)); q = min(q, 1); x, y = S * .5 + S * .44 * q * math.cos(a), S * .97 - S * .72 * q * math.sin(a) * r.uniform(.6, 1); l = S * r.uniform(.018, .034); aa = r.uniform(0, math.pi)
                d.ellipse([x - l * (1 + abs(math.cos(aa))), y - l * (.7 + abs(math.sin(aa))), x + l * (1 + abs(math.cos(aa))) * .4, y + l * .6], fill=shade(cols[r.integers(len(cols))], r.uniform(.6, 1.25)))
        return f
    cell(0, 2, bush(['4a6238', '5d7541', '3c5431'], 900), '445c35'); cell(1, 2, bush(['a4502c', 'c06a33', '7f5a34'], 850), '96502e')
    cell(2, 2, tuft(['8d9489', 'a9ad9f'], 60, .45), '8f958a'); cell(3, 2, tuft(['58743f', '6c8848'], 45, .5, None, ('e5c04a', 12, .024, 'b8862c')), '5b763c')
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8)).save(OUT / 'leaf.png')

if __name__ == '__main__':
    import sys, multiprocessing as mp
    ps = [mp.Process(target=f) for f in (ground, wood, built, leaves)]; [p.start() for p in ps]; [p.join() for p in ps]; assert all(p.exitcode == 0 for p in ps)
    fs = sorted(f for f in OUT.glob('*.png') if f.stem not in ('sheet', 'trees')); W = Image.new('RGB', (6 * 260, (len(fs) + 5) // 6 * 260), (90, 60, 90))
    for i, f in enumerate(fs): im = Image.open(f).convert('RGBA').resize((250, 250)); W.paste(im.convert('RGB') if not f.stem == 'leaf' else im, (i % 6 * 260, i // 6 * 260), im if f.stem == 'leaf' else None)
    W.save(CACHE / 'sheet.png'); print(len(fs), 'textures')
