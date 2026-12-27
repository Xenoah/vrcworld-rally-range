"""The rally stage: 24,000 m from the lake (2,449 m) to the summit (8,849 m).
Writes Route.csv, Stations.csv and metrics.json into Data/. Every corner is a piece of curvature; the altitude
of the 33 time controls is fixed, and each leg between two hairpins keeps its climb towards the summit."""
import numpy as np, math as m, csv, json
from scipy.optimize import fsolve
from scipy.ndimage import gaussian_filter1d as gf1
from common import DATA
D = 2.5; N = 9600; F = 10; ds = D / F; L = 24000.
G = [480, 640, 780, 860, 920, 960, 940, 820]                       # climb of each 3 km
TURN = [0, 1160, 2500, 3390, 4700, 6135, 7070, 8080, 9165, 10180, 11440, 12380, 13830, 15165, 16240, 17170, 18300, 19720, 21150, 22140, 23070, 24000]
RAD = [44, 17, 15, 28, 20, 15, 52, 17, 24, 14, 34, 16, 21, 15, 27, 17, 40, 15, 19, 24]      # hairpins, metres
END = np.array([10.7, -5090.])                                      # the pier; the summit lies opposite
# no corner here: time controls, exhibits, bridges, tunnels, the start and the finish
CALM = [(0, 176), (2166, 2268), (2915, 3115), (5930, 6068), (8925, 9078), (11222, 11280), (11895, 12110), (12700, 12790), (14220, 14280), (14960, 15045), (17955, 18045), (20950, 21040), (22415, 22590), (23700, 24000)]
BRIDGE = [(20340, 20500), (21860, 21990)]                           # where the couloir is crossed; corrected by build()
def calm(): return sorted(CALM + BRIDGE + [(i * 750 - 28, i * 750 + 28) for i in range(1, 32)])
def old(s):                                                         # broad line of the mountain: which way each leg climbs
    t0 = [0, 1160, 2460, 3390, 4670, 6020, 7040, 8080, 9090, 10180, 11440, 12380, 13770, 15120, 16240, 17170, 18300, 19720, 21150, 22030, 23070, 24000]
    j = np.clip(np.searchsorted(t0, s, 'right') - 1, 0, 20); a = np.array(t0)[j]; b = np.array(t0)[j + 1]
    return np.radians((71 + 4 * np.sin(j * 1.3)) * (-1.) ** (j + 1) * np.tanh(3.55 * np.sin(np.pi * (s - a) / (b - a))) + 3.1 * np.sin(s / 119) + 1.7 * np.sin(s / 61))

# ---------------------------------------------------------------- corners
def leg_plan(j, rng, zones):
    """list of (centre, change of heading towards the outside in degrees, radius) between two hairpins; the sum is zero"""
    out = []; a, b = TURN[j], TURN[j + 1]; ra = RAD[j - 1] if j else 0; rb = RAD[j] if j < 20 else 0
    lo = a + (1.2 * ra + 34 if j else 0); hi = b - (1.2 * rb + 34 if j < 20 else 0); free = []; q = lo
    for c, d in zones:
        if d <= lo or c >= hi: continue
        if c - q > 60: free.append((q, c))
        q = max(q, d)
    if hi - q > 60: free.append((q, hi))
    for c, d in free:
        s = c + rng.uniform(2, 14); dev = 0.
        while True:
            room = d - s; kind = rng.choice(['fast', 'medium', 'tight', 'square'], p=[.34, .32, .22, .12])
            R = {'fast': rng.uniform(72, 130), 'medium': rng.uniform(38, 62), 'tight': rng.uniform(21, 32), 'square': rng.uniform(15, 20)}[kind]
            if dev > -8: new = {'fast': rng.uniform(-38, -20), 'medium': rng.uniform(-58, -34), 'tight': rng.uniform(-70, -46), 'square': rng.uniform(-78, -66)}[kind]
            else: new = {'fast': rng.uniform(0, 20), 'medium': rng.uniform(2, 26), 'tight': rng.uniform(4, 26), 'square': rng.uniform(4, 16)}[kind]
            if dev < -8 and rng.random() < .12: new = dev + rng.uniform(14, 26); R = rng.uniform(60, 110)      # a corner that opens
            arc = lambda x, r: abs(m.radians(x)) * r + CL(r)
            back = arc(new, 46) + 6                                  # what it takes to straighten again
            if arc(new - dev, R) + back + 8 > room:
                if abs(dev) > .1:
                    r = min(60., max(15., (room - 12 - 10) / max(abs(m.radians(dev)), .05) * .8)); w = arc(-dev, r); out.append((s + w / 2, -dev, r))
                break
            w = arc(new - dev, R); out.append((s + w / 2, new - dev, R)); dev = new; s += w + {'fast': rng.uniform(4, 46), 'medium': rng.uniform(4, 40), 'tight': rng.uniform(6, 34), 'square': rng.uniform(16, 44)}[kind]
    return out
def CL(r): return float(np.interp(r, [14, 30, 130], [7, 12, 26]))        # length of the spiral at each end
def bend(s, c, ang, R):
    """curvature of one corner: spiral, arc, spiral"""
    k = 1 / R; w = CL(R); half = m.radians(abs(ang)) * R / 2 - w / 2
    if half < 0: k *= max(0, 1 + 2 * half / w) or .1; half = 0
    q = np.clip((half + w - np.abs(s - c)) / w, 0, 1); q = q * q * (3 - 2 * q); return q * k * np.sign(ang)
t = (np.arange(N * F) + .5) * ds
def exact(k, ang): i = k.sum() * ds; return k * m.radians(ang) / i if abs(i) > 1e-9 else k
def make(seed):
    zones = calm(); dev = np.zeros(N * F); corners = []
    for j in range(21):
        sg = -1. if j % 2 == 0 else 1.                               # legs with even numbers go west
        for c, ang, R in leg_plan(j, np.random.default_rng((seed, j)), zones): dev += exact(bend(t, c, sg * ang, R), sg * ang); corners.append((c, sg * ang, R))
    dev = np.cumsum(dev) * ds - 0; wob = np.radians(1.2 * np.sin(t / 119) + .8 * np.sin(t / 61)) * np.interp(t, [150, 400, 23600, 23800], [0, 1, 1, 0])
    # legs: heading sg * a[j]; hairpins join them
    idx = np.clip(np.searchsorted(TURN, t, 'right') - 1, 0, 20); b0 = old(t); first = np.interp(t, [0, 150, 330], [1, 1, 0]); last = np.interp(t, [23620, 23780, 24000], [0, 1, 1]); u = lambda q: q * q * (3 - 2 * q); first, last = u(first), u(last)
    dl = np.zeros(N * F); o = old((np.arange(N * F + 1)) * ds)
    def head(a, eps=0.):
        h = np.zeros(N * F); sg = np.where(np.arange(21) % 2 == 0, -1., 1.); base = sg * np.asarray(a); h += base[0]
        for j in range(20): h += np.cumsum(exact(bend(t, TURN[j + 1], m.degrees(base[j + 1] - base[j]), RAD[j]), m.degrees(base[j + 1] - base[j]))) * ds
        h = h + dev + wob; h = h * (1 - first) + b0 * first; h = h * (1 - last) + b0 * last; return h + eps
    # height: flat at the controls, easier in the hairpins, with crests in between
    st = t % 750; st = np.minimum(st, 750 - st); w = u(np.clip((st - 21) / 44, 0, 1)); w *= np.interp(t, [0, 150, 215], [0, 0, 1])
    for c, R in zip(TURN[1:-1], RAD): w *= 1 - np.interp(R, [14, 30, 52], [.55, .42, .15]) * np.exp(-((t - c) / (1.35 * R + 9)) ** 4)
    k3 = (t // 3000).astype(int); w = w * (1 + np.array([.05, -.045, .02, -.025])[((t // 750).astype(int) + k3) % 4]); w = w * (1 + .13 * np.sin(t / 37. + 2 * np.sin(t / 211.)) * np.sin(t / 83.))
    av = np.array(G)[k3] / 3000.; crest = np.zeros(N * F)
    for c, h_, l in CREST: crest += h_ * (1.1 * np.exp(-((t - c + l) / l) ** 2) - 1.5 * np.exp(-((t - c - .35 * l) / (.8 * l)) ** 2) + .1 * np.exp(-((t - c - 2.2 * l) / l) ** 2))
    dy = np.zeros(N * F)
    for j in range(8):
        q = k3 == j; f = 1.
        for _ in range(60): r = w[q] * f + crest[q]; r = np.where(r > .37, .37 + .05 * np.tanh((r - .37) / .05), r); f *= 1 + (G[j] - r.sum() * ds) / (w[q] * f).sum() / ds
        dy[q] = r
    hz = np.sqrt(1 - dy ** 2)
    oz = np.concatenate(([0], np.cumsum(np.cos(b0) * hz) * ds)); ox = np.concatenate(([0], np.cumsum(np.sin(b0) * hz) * ds)); T_ = (np.array(TURN) / ds).astype(int); gz = np.diff(oz[T_]); a = np.radians(np.full(21, 66.))
    for j in range(21):                                              # cos(sg a + e) summed over the leg = its climb towards the summit
        q = slice(T_[j], T_[j + 1]); e = (dev + wob)[q]; C, S_ = (np.cos(e) * hz[q]).sum() * ds, (np.sin(e) * hz[q]).sum() * ds * (-1. if j % 2 == 0 else 1.); r = np.hypot(C, S_); a[j] = np.clip(np.arccos(np.clip(gz[j] / r, -1, 1)) - np.arctan2(S_, C), m.radians(40), m.radians(82))
    def g(v): h = head(a * (1 + v[1]), v[0]); return [(np.sin(h) * hz).sum() * ds + 2 * END[0], (np.cos(h) * hz).sum() * ds + 2 * END[1]]
    v = fsolve(g, [0, 0], xtol=1e-7); h = head(a * (1 + v[1]), v[0]); return h, dy, hz, corners, np.degrees(a), v
CREST = [(520, .15, 15), (1770, .17, 14), (3560, .15, 15), (4980, .2, 13), (7730, .2, 13), (8620, .17, 15), (10310, .19, 14), (11620, .15, 16), (13130, .2, 13), (15480, .19, 14), (16080, .16, 14), (17620, .2, 13), (19230, .19, 13), (22260, .16, 14), (23350, .18, 14)]

def build(seed=67, passes=4):
    global BRIDGE
    for _ in range(passes):
        h, dy, hz, corners, a, v = make(seed); x = np.concatenate(([0], np.cumsum(np.sin(h) * hz) * ds)); z = np.concatenate(([0], np.cumsum(np.cos(h) * hz) * ds)); y = -3200 + np.concatenate(([0], np.cumsum(dy) * ds)); x -= x[-1] / 2; z -= z[-1] / 2
        s = np.arange(N * F + 1) * ds; tt = (5090 - z) / (5090 + 4520.); off = x + 18 - 95 * tt; ray = 3201.6 - 6402.9 * tt - 9; cr = [k for k in np.where(np.sign(off[:-1]) != np.sign(off[1:]))[0] if z[k] > 2840 and s[k] < 23700]
        BRIDGE = [(s[k] - 40 - y[k] + ray[k], s[k] + 40 + y[k] - ray[k]) for k in cr if y[k] > ray[k] + 6]
    return h, x, y, z, corners, a, v, [(s[k], y[k] - ray[k]) for k in cr]

def main():
    h, x, y, z, corners, a, v, cr = build(); i = np.arange(N + 1) * F; s = np.arange(N + 1) * D; hh = np.concatenate((h[:1], (h[:-1] + h[1:]) / 2, h[-1:]))[i]; kap = np.concatenate(([0], np.diff(h) / ds, [0])); kap = gf1(kap, F * 1.2)[i]
    q = np.minimum(s % 750, 750 - s % 750); w = 3.35 + .22 * np.sin(s / 113) + .14 * np.cos(s / 46) + .95 * gf1(np.clip((np.abs(kap) - .012) / .04, 0, 1), 3)
    cap = np.where(np.minimum(s % 3000, 3000 - s % 3000) < 60, 7., 5.3); b = .5 * (1 + np.cos(np.pi * np.clip((q - 14) / 28, 0, 1))); w = w + (np.maximum(cap, w) - w) * b
    w = np.where(s < 330, np.interp(s, [0, 24, 52, 62, 74, 150, 184, 330], [14, 14, 11, 9, 11.5, 11.5, 4.6, 3.6]), w); w = np.where(s > 23900, np.interp(s, [23900, 23955, 24000], [3.5, 9, 14]), w); w[:4] = 14
    w = gf1(w, 1.2); flat = np.clip((q - 16) / 26, 0, 1); bank = np.sign(kap) * np.clip(np.abs(kap) * 2.6, 0, .085) * flat * np.interp(s, [0, 180, 260, 23600, 23800], [0, 0, 1, 1, 0]); bank = gf1(bank, 2.4)
    for lo, hi in BRIDGE + [(2180, 2250), (3022, 3100)]: bank *= 1 - np.interp(s, [lo - 25, lo, hi, hi + 25], [0, 1, 1, 0])
    data = np.column_stack((s, x[i], y[i], z[i], 5649 + y[i], np.sin(hh), np.cos(hh), w, bank, kap)); d3 = np.diff(data[:, 1:4], axis=0); plan = np.hypot(d3[:, 0], d3[:, 2]); grade = np.degrees(np.arctan2(d3[:, 1], plan))
    stats = dict(surface_m=float(np.linalg.norm(d3, axis=1).sum()), plan_m=float(plan.sum()), gain_m=float(np.clip(d3[:, 1], 0, None).sum()), lateral_m=[float(x.min()), float(x.max())], longitudinal_m=[float(z[0]), float(z[-1])], width_min_m=float(2 * w.min()), max_grade_deg=float(grade.max()), min_radius_m=float(1 / np.abs(kap).max()), corners=len(corners) + 20, hairpins=20, crests=len(CREST), bridges=[[round(float(p), 1) for p in q_] for q_ in BRIDGE])
    print(stats); print('legs', np.round(a, 1), 'end', v, 'crossings', [(round(float(p)), round(float(q_))) for p, q_ in cr])
    for fn, rows in (('Route', data), ('Stations', data[::300])):
        with open(DATA / f'{fn}.csv', 'w', newline='') as f: c = csv.writer(f); c.writerow(['distance_m', 'x', 'y', 'z', 'altitude_m', 'forward_x', 'forward_z', 'halfwidth_m', 'bank', 'curvature']); [c.writerow([round(float(e), 6) for e in r]) for r in rows]
    json.dump(stats, open(DATA / 'metrics.json', 'w'), indent=2)
if __name__ == '__main__': main()
