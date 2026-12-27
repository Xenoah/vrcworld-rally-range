"""Checks Park.bytes, the file that Unity reads, against the route table, and moves a car's outline along the road. Writes Data/Check.txt."""
import csv, json, struct, sys
from pathlib import Path
import numpy as np, numba as nb
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE))
raw = (ROOT / 'Unity/Assets/Kagami/Editor/Park.bytes').read_bytes(); assert raw[:4] == b'KAG2'; n = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + n]); B = 8 + n
R = np.loadtxt(ROOT / 'Data/Route.csv', delimiter=',', skiprows=1); ST = np.loadtxt(ROOT / 'Data/Stations.csv', delimiter=',', skiprows=1)
assert np.array_equal(R[::300], ST) and np.abs(R[:, 2] + 5649 - R[:, 4]).max() < 1e-5

M, tris = {}, 0
for q in H['meshes']:
    c = q['count']
    if q['quant']: v = np.frombuffer(raw, '<u2', c * 4, B + q['pos']).reshape(-1, 4)[:, :3] * np.array(q['sc']) + np.array(q['lo'])
    else: v = np.frombuffer(raw, '<f4', c * 3, B + q['pos']).reshape(-1, 3)
    t = np.concatenate([np.frombuffer(raw, '<u4' if q['wide'] else '<u2', s['count'], B + s['first']) for s in q['sub']]).astype(np.int64).reshape(-1, 3)
    assert np.isfinite(v).all() and t.min() >= 0 and t.max() < c, q['name']; M[q['name']] = (v, t); tris += len(t)

# the 32 pieces of road, 8 points across every 2.5 m
last, ang, dev, piece, joint, ROW, bumps = None, [], [], [], 0, [], []
for k in range(32):
    v, t = M['Deck_%02d' % k]; assert len(t) == 4200; v = v.astype(float); g = v.reshape(-1, 8, 3)
    if last is not None: assert np.array_equal(last, g[0]); joint += 1
    last = g[-1]; a, b, c = v[t].transpose(1, 0, 2); nn = np.cross(b - a, c - a); assert (nn[:, 1] > 0).all()
    ang.append(np.degrees(np.arctan2(np.hypot(nn[:, 0], nn[:, 2]), nn[:, 1])).max()); ends = (g[:, 0] + g[:, 7]) / 2; q = R[300 * k:300 * k + 301]; dev.append(np.abs(ends - q[:, 1:4]).max()); piece.append(np.linalg.norm(np.diff(q[:, 1:4], axis=0), axis=1).sum())
    u = ((g - q[:, None, 1:4]) * np.stack((q[:, 6], 0 * q[:, 6], -q[:, 5]), 1)[:, None]).sum(-1); assert (np.diff(u, axis=1) > 0).all(); ROW.append(np.stack((u, g[..., 1]), -1)[:-1 if k < 31 else None]); bumps.append(np.abs(np.diff(g[..., 1], 2, axis=0)).max())
ROW = np.concatenate(ROW)
assert joint == 31 and max(dev) < .02 and abs(sum(piece) - 24000) < 3 and max(ang) < 35 and all(abs(x - 750) < .15 for x in piece), (max(dev), max(ang), sum(piece), min(piece), max(piece))

# everything solid, in world space
def rot(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
W, path, solid, owner = [], [], [], []
CUBE = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]); FACE = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
for x in H['nodes']:
    A, p = rot(x['rot']) * np.array(x['scale']), np.array(x['pos'], float); up = x['parent']
    if up >= 0: A0, p0 = W[up]; p = A0 @ p + p0; A = A0 @ A
    W.append((A, p)); path.append((path[up] + '/' if up >= 0 else '') + x['name'])
    if x['col']: v, t = M[x['mesh']]; solid.append((v @ A.T + p)[t]); owner += [path[-1]] * len(t)
    if x['box']: c, s = np.array(x['box'][:3]), np.array(x['box'][3:6]); solid.append(((CUBE * s + c) @ A.T + p)[FACE]); owner += [path[-1]] * 12
solid = np.concatenate(solid).astype(float); real = np.linalg.norm(np.cross(solid[:, 1] - solid[:, 0], solid[:, 2] - solid[:, 0]), axis=1) > 1e-9; solid = solid[real]; owner = np.array(owner)[real]

@nb.njit(cache=False)
def close(p, a, b, c):          # distance from a point to a triangle
    ab, ac, ap = b - a, c - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0: return np.sqrt(ap @ ap)
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3: return np.sqrt(bp @ bp)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: q = ap - ab * (d1 / (d1 - d3)); return np.sqrt(q @ q)
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6: return np.sqrt(cp @ cp)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: q = ap - ac * (d2 / (d2 - d6)); return np.sqrt(q @ q)
    va = d3 * d6 - d5 * d4
    if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0: q = bp - (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6))); return np.sqrt(q @ q)
    m = np.cross(ab, ac); return abs(ap @ m) / np.sqrt(m @ m)
@nb.njit(cache=False)
def sweep(P, T, start, idx):    # least gap between the car's long axis (.95 to 1.35 m above the road) and anything solid
    g = np.full(len(P), 9.); w = np.full(len(P), -1)
    for i in range(len(P)):
        for k in range(start[i], start[i + 1]):
            j = idx[k]; t = T[j]
            for y in range(8):
                p = P[i].copy(); p[1] += .95 + y * .4 / 7; d = close(p, t[0], t[1], t[2])
                if d < g[i]: g[i] = d; w[i] = j
    return g, w
mid = solid.mean(1); rad = np.linalg.norm(solid - mid[:, None], axis=2).max(1); order = [np.where((rad > lo) & (rad <= hi))[0] for lo, hi in ((-1, 1), (1, 3), (3, 8), (8, 40))]; assert rad.max() <= 40
trees = [(cKDTree(mid[o]), o, r) for o, r in zip(order, (1, 3, 8, 40)) if len(o)]
s = np.arange(30, 23985, .5); i = np.minimum((s / 2.5).astype(int), 9599); f = (s / 2.5 - i)[:, None]; c = R[i, 1:4] * (1 - f) + R[i + 1, 1:4] * f; d = R[i, 5:7]; hw = np.interp(s, R[:, 0], R[:, 7]); lanes = []
road = np.char.startswith(owner, 'Trail/')
def floor(k, o): j = np.clip((ROW[k, :, 0] <= o[:, None]).sum(1) - 1, 0, 6); a = ROW[k, j]; b = ROW[k, j + 1]; e = np.arange(len(k)) * 0; w = (o - a[:, 0]) / (b[:, 0] - a[:, 0]); return a[:, 1] + (b[:, 1] - a[:, 1]) * w
for side in (-1, 0, 1):
    o = side * np.minimum(hw - 1.15, 2.2); P = c.copy(); P[:, 0] += d[:, 1] * o; P[:, 2] -= d[:, 0] * o; P[:, 1] = floor(i, o) * (1 - f[:, 0]) + floor(np.minimum(i + 1, 9600), o) * f[:, 0]; pt, tri = [], []
    for tr, idx, r in trees: h = tr.query_ball_point(P + [0, .9, 0], r + 1.6, workers=-1); pt.append(np.repeat(np.arange(len(P)), [len(q) for q in h])); tri.append(idx[np.concatenate([np.array(q, int) for q in h])])
    pt, tri = np.concatenate(pt), np.concatenate(tri); q = ~road[tri]; pt, tri = pt[q], tri[q]; lo, hi = solid[tri].min(1), solid[tri].max(1); q = ((lo < P[pt] + [1.5, 2.6, 1.5]) & (hi > P[pt] - [1.5, .4, 1.5])).all(1); pt, tri = pt[q], tri[q]; q = np.argsort(pt, kind='stable'); st = np.searchsorted(pt[q], np.arange(len(P) + 1)); g, w = sweep(P, solid, st, tri[q]); k = g.argmin(); lanes.append((side, g.min(), s[k], owner[w[k]])); assert g.min() > (.7 if side else .9), lanes

# relay lights that camp must see
import terrain as T, props
eye = np.array([16., -3198.4, -5074.]); seen = []
for k, (x, z) in props.RIDGE.items():
    y = float(T.height(np.array([x]), np.array([z]))[0]) + 9.65; t = np.linspace(.002, 1, 4000)[:-1]; X, Y, Z = (eye[:, None] + (np.array([x, y, z]) - eye)[:, None] * t); away = np.hypot(X - x, Z - z) > 5; seen.append((k, float((Y - T.height(X, Z))[away & (t * np.hypot(x - eye[0], z - eye[2]) > 5)].min())))
assert min(q for _, q in seen) > 0

out = ['KAGAMI 8849    |    geometry check', 'Park.bytes, as Unity reads it, compared with Route.csv and Stations.csv', '', f'Nodes / meshes / triangles   {len(H["nodes"])} / {len(M)} / {tris}', f'Planted copies near / far   {sum(c["count"] for c in H["inst"][0]["chunks"])} / {H["inst"][1]["count"]}', 'Trail meshes   32', 'Trail triangles   134400', f'Station anchors   {len(ST)}', f'Joint pairs (bit-identical ends)   {joint}/31', f'Length along the chords of 2.5 m   {sum(piece):.3f} m', f'Maximum triangle inclination   {max(ang):.5f} deg', f'Maximum centre deviation from CSV   {max(dev):.6f} m', '',
       f'A car, 1.74 m wide, moved along the middle and 2.2 m to each side of it (or as far as the road goes) in steps of 0.5 m against {len(solid)} solid triangles. Smallest gap from its long axis, 0.95 to 1.35 m above the road:'] + [f'  {dict([(-1, "left "), (0, "centre"), (1, "right")])[a]}   {b:.2f} m   at {c_:.0f} m   ({o})' for a, b, c_, o in lanes] + ['', 'Relay masts seen from camp, least height of the line of sight above the ground (trees not counted):', '  ' + '   '.join(f'CP{k:02d} {q:.1f} m' for k, q in seen), ''] + [f'CP{k:02d} - CP{k + 1:02d}    {x:.6f} m' for k, x in enumerate(piece)] + ['', 'Geometry only. No VRChat player physics, networking or frame rate claims.', '']
(ROOT / 'Data/Check.txt').write_text('\n'.join(out), encoding='utf8'); print('\n'.join(out[:20]))
