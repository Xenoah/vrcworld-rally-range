"""Second picture atlas: everything that belongs to the rally - banners, boards, pace-note pictures, car numbers."""
import json, math as m, numpy as np
from PIL import Image, ImageDraw
from common import CACHE
from signs import mincho, sans, NAVY, WHITE, ORG, BRASS, MINT
ITEMS = []; UV = {}; SIZE = 2048
YEL, RED, INK, SNOW = '#f2c230', '#d8342b', '#10181c', '#f4f6f5'
# body, stripe, accent, start number, crew
CARS = [('1f4fa8', 'f4f6f5', 'f2c230', 8849), ('e8e9e6', 'd8342b', '15191c', 24), ('d8342b', 'f4f6f5', '15191c', 7), ('17324a', 'EA622C', 'f4f6f5', 12), ('f2c230', '15191c', 'd8342b', 33), ('0e6b57', 'e4b15d', 'f4f6f5', 5), ('ef6f22', 'f4f6f5', '17324a', 9), ('22262b', '7fd6d0', 'f4f6f5', 40)]
def add(n, w, h, f): ITEMS.append((n, w, h, f))
def fit(d, t, w, h, face=sans, k=700): 
    n = int(h)
    while d.textlength(t, font=(face(n, k) if face is sans else face(n))) > w: n -= 2
    return face(n, k) if face is sans else face(n)
def banner(t, bg, fg, sub='', mark=None):
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=bg); x = W / 2
        if mark: d.polygon([(26, H - 24), (26 + H * .42, 26), (26 + H * .84, H - 24)], fill=fg); d.polygon([(26 + H * .42, 26), (26 + H * .30, H * .40), (26 + H * .42, H * .34), (26 + H * .54, H * .42)], fill=mark); x += H * .4
        ft = fit(d, t, W - (H * 1.4 if mark else 50), H * (.56 if sub else .66)); d.text((x, H * (.40 if sub else .48)), t, font=ft, fill=fg, anchor='mm')
        if sub: d.text((x, H * .83), sub, font=fit(d, sub, W * .7, H * .17), fill=fg, anchor='mm')
    return f
def chev(sg):
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=RED); d.rectangle([10, 10, W - 10, H - 10], fill=WHITE); c = W / 2
        for o in (-58, 34): q = [(c + sg * (o - 34), 22), (c + sg * (o + 26), H / 2), (c + sg * (o - 34), H - 22), (c + sg * (o - 82), H - 22), (c + sg * (o - 22), H / 2), (c + sg * (o - 82), 22)]; d.polygon([(min(W - 14, max(14, x)), y) for x, y in q], fill=RED)
    return f
def control(kind, bg):
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=INK); d.rectangle([6, 6, W - 6, H - 6], fill=bg); c = W / 2
        if kind == 'clock': d.ellipse([34, 30, W - 34, H - 38], outline=INK, width=11); d.line([c, 56, c, c - 4, c + 28, c + 12], fill=INK, width=10)
        elif kind == 'flag': d.rectangle([44, 28, 54, H - 26], fill=INK); d.polygon([(54, 30), (W - 32, 40), (W - 44, 66), (W - 32, 92), (54, 84)], fill=INK)
        elif kind == 'goal': n = 5; q = (W - 60) / n; [d.rectangle([30 + a * q, 38 + b * q, 30 + (a + 1) * q, 38 + (b + 1) * q], fill=INK if (a + b) % 2 == 0 else WHITE) for a in range(n) for b in range(4)]
        elif kind == 'stop': d.text((c, H / 2), 'STOP', font=sans(48, 900), fill=WHITE, anchor='mm')
    return f
NOTE = ['hair', '1', '2', '3', '4', '5', '6', 'sq']; COL = ['#e2352b', '#e2352b', '#ee7424', '#f0a22a', '#ecd23c', '#8fcf4b', '#46b97e', '#e2352b']
def note(k, sg):
    """arrow that bends as the road does; the number says how fast"""
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=INK); d.rectangle([5, 5, W - 5, H - 5], outline=COL[k], width=7); ang = [158, 112, 88, 68, 50, 36, 22, 90][k]; R = [22, 26, 34, 46, 64, 92, 150, 2][k]; pts = [(0., 0.), (0., 34.)]; x, y, a = 0., 34., 0.
        n = 24
        for q in range(n): a += m.radians(ang) / n; l = m.radians(ang) * max(R, 1) / n; x += l * m.sin(a); y += l * m.cos(a); pts.append((x, y))
        e = 34 if k else 40; pts.append((x + e * m.sin(a), y + e * m.cos(a))); P = np.array(pts); s = 78. / max(np.ptp(P[:, 0]) * .8, np.ptp(P[:, 1]), 60); P = (P - (P.min(0) + P.max(0)) / 2) * s; ox = W / 2 - (22 if 0 < k < 7 else 0) * sg; T = lambda p: (ox + sg * p[0], H * .5 - p[1]); d.line([T(p) for p in P], fill=WHITE, width=17); [d.ellipse([T(p)[0] - 8.5, T(p)[1] - 8.5, T(p)[0] + 8.5, T(p)[1] + 8.5], fill=WHITE) for p in P]
        g = np.array([m.sin(a), m.cos(a)]); r = np.array([g[1], -g[0]]); b = P[-1]; d.polygon([T(b + g * 24), T(b + r * 23 - g * 3), T(b - r * 23 - g * 3)], fill=WHITE); [d.ellipse([T(P[0])[0] - 8, T(P[0])[1] - 8, T(P[0])[0] + 8, T(P[0])[1] + 8], fill=WHITE)]
        if 0 < k < 7: d.text((W / 2 + sg * 44, H - 44), str(k), font=sans(58, 800), fill=COL[k], anchor='mm')
    return f
def other(k):
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=INK); d.rectangle([5, 5, W - 5, H - 5], outline=BRASS if k not in ('jump', 'care') else RED, width=7); c = W / 2
        if k in ('crest', 'jump'):
            d.arc([18, 74, W - 18, 190], 200, 340, fill=WHITE, width=14)
            if k == 'jump': d.polygon([(c - 32, 44), (c + 34, 30), (c + 26, 58), (c - 26, 66)], fill=RED)
        elif k == 'bridge': d.line([20, 100, W - 20, 100], fill=WHITE, width=13); d.arc([24, 34, W - 24, 160], 180, 360, fill=WHITE, width=9); [d.line([x, 100, x, 100 - q], fill=WHITE, width=6) for x, q in ((52, 46), (80, 58), (108, 46))]
        elif k == 'tunnel': d.pieslice([26, 34, W - 26, 158], 180, 360, fill=WHITE); d.rectangle([26, 95, W - 26, 122], fill=WHITE); d.pieslice([50, 60, W - 50, 146], 180, 360, fill=INK); d.rectangle([50, 101, W - 50, 122], fill=INK)
        elif k == 'finish': q = (W - 48) / 6; [d.rectangle([24 + a * q, 44 + b * q, 24 + (a + 1) * q, 44 + (b + 1) * q], fill=WHITE) for a in range(6) for b in range(4) if (a + b) % 2 == 0]
        elif k == 'care': d.text((c, H / 2 - 4), '!', font=sans(118, 900), fill=RED, anchor='mm')
    return f
def door(k):
    body, st, ac, n = CARS[k]
    def f(im, d, W, H): d.rectangle([0, 0, W, H], fill=SNOW); d.rectangle([0, 0, W, 34], fill=NAVY); d.text((W / 2, 16), '鏡岳ラリー', font=sans(24, 800), fill=WHITE, anchor='mm'); d.text((W / 2, 104), str(n), font=fit(d, str(n), W - 26, 116), fill=INK, anchor='mm')
    return f
def strip(k, t, face=sans):
    body, st, ac, n = CARS[k]
    def f(im, d, W, H): d.rectangle([0, 0, W, H], fill='#' + st); d.text((W / 2, H / 2 - 1), t, font=fit(d, t, W - 24, H * .74, face), fill='#' + (body if st != 'e4b15d' else '0b3d32'), anchor='mm')
    return f
def fill():
    for k, (t, bg, fg, s) in enumerate((('KAGAMI 8849', NAVY, WHITE, 'LAKE TO SUMMIT   24.0 km'), ('鏡岳ラリー', ORG, WHITE, 'ヒルクライム 標高差 6,400 m'), ('雷鳥無線', '#f4f6f5', NAVY, ''), ('鏡湖小屋', '#4a382b', WHITE, '湯と薪、あります'), ('MIRROR LINE', '#0b6a5e', WHITE, '光を、麓へ'), ('8849', '#d8342b', WHITE, ''))): add('ban%d' % k, 960, 150, banner(t, bg, fg, s, ORG if k == 0 else None))
    add('start', 1240, 190, banner('START', '#d8342b', WHITE)); add('finish', 1240, 190, banner('FINISH', INK, WHITE)); add('service', 1240, 170, banner('サービスパーク', NAVY, WHITE, 'KAGAMI 8849 HILL CLIMB', ORG))
    for k in range(4): add('ss%d' % (k + 1), 300, 190, banner('SS%d' % (k + 1), WHITE, INK))
    add('chev_r', 200, 200, chev(1)); add('chev_l', 200, 200, chev(-1))
    for n, k, c in (('tc', 'clock', YEL), ('tcr', 'clock', RED), ('flag', 'flag', RED), ('goal_y', 'goal', YEL), ('goal_r', 'goal', RED), ('stop', 'stop', RED)): add(n, 160, 160, control(k, c))
    for k, n in enumerate(NOTE): add('n_r' + n, 160, 160, note(k, 1)); add('n_l' + n, 160, 160, note(k, -1))
    for k in ('crest', 'jump', 'bridge', 'tunnel', 'finish', 'care'): add('n_' + k, 160, 160, other(k))
    for k in range(8): add('door%d' % k, 210, 170, door(k)); add('sun%d' % k, 430, 52, strip(k, 'KAGAMI 8849')); add('sp%d' % k, 300, 60, strip(k, ('雷鳥無線', '鏡湖小屋', 'MIRROR LINE', '雷鳥無線', '鏡湖小屋', 'MIRROR LINE', '雷鳥無線', '鏡湖小屋')[k]))
    add('white', 24, 24, lambda im, d, W, H: d.rectangle([0, 0, W, H], fill='#fff')); add('check', 128, 64, lambda im, d, W, H: [d.rectangle([a * 16, b * 16, a * 16 + 16, b * 16 + 16], fill=INK if (a + b) % 2 else WHITE) for a in range(8) for b in range(4)])
    names = [('reset', 'コースへ戻す', NAVY), ('exit', '降りる', RED), ('stage', 'SSを選ぶ', NAVY), ('go', 'スタートへ', ORG), ('voice', 'ペースノート', NAVY), ('bay', 'サービスへ', NAVY)]
    for n, t, c in names: add('b_' + n, 230, 70, (lambda t, c: lambda im, d, W, H: (d.rectangle([0, 0, W, H], fill=c), d.text((W / 2, H / 2 - 2), t, font=fit(d, t, W - 16, 40), fill=WHITE, anchor='mm')))(t, c))
def draw():
    fill(); im = Image.new('RGB', (SIZE, SIZE), INK); x = y = rh = 0
    for n, w, h, f in sorted(ITEMS, key=lambda a: (-a[2], -a[1])):
        if x + w + 8 > SIZE: x = 0; y += rh + 8; rh = 0
        assert y + h <= SIZE, (n, y); t = Image.new('RGB', (w, h)); f(t, ImageDraw.Draw(t), w, h); im.paste(t, (x, y)); UV[n] = ((x + 1) / SIZE, 1 - (y + h - 1) / SIZE, (x + w - 1) / SIZE, 1 - (y + 1) / SIZE, w / h); x += w + 8; rh = max(rh, h)
    im.save(CACHE / 'tex/rally.png'); json.dump(UV, open(CACHE / 'rally.json', 'w')); return y + rh
if __name__ == '__main__': print('atlas rows used', draw())
else:
    try: UV = json.load(open(CACHE / 'rally.json'))
    except FileNotFoundError: pass
