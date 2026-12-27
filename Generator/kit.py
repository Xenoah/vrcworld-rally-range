"""Mesh and scene helpers. Coordinates are Unity's (x right, y up, z forward);
a triangle faces the side where cross(b-a, c-a) points."""
import numpy as np, math
m = math
def V(*a): return np.array(a, float)
def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)
def Ry(d): a = m.radians(d); c, s = m.cos(a), m.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rx(d): a = m.radians(d); c, s = m.cos(a), m.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Rz(d): a = m.radians(d); c, s = m.cos(a), m.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def look(f, up=(0, 1, 0)):
    f = unit(f); r = np.cross(up, f)
    r = unit(r) if np.linalg.norm(r) > 1e-6 else V(1, 0, 0)
    return np.column_stack((r, np.cross(f, r), f))
def quat(R):
    t = np.trace(R)
    if t > 0: s = m.sqrt(t + 1) * 2; q = [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3
        s = m.sqrt(1 + R[i, i] - R[j, j] - R[k, k]) * 2; q = [0] * 4
        q[i] = s / 4; q[j] = (R[j, i] + R[i, j]) / s; q[k] = (R[k, i] + R[i, k]) / s; q[3] = (R[k, j] - R[j, k]) / s
    return np.array(q)

class Mesh:
    """triangle soup grouped by material; positions, normals, uv (metres), colour rgba 0..1"""
    def __init__(s): s.g = {}; s.R = np.eye(3); s.t = np.zeros(3); s.col = np.ones(4)
    def at(s, t=(0, 0, 0), R=None, col=None):
        """a view that places what it adds"""
        o = Mesh.__new__(Mesh); o.g = s.g; R = np.eye(3) if R is None else R
        o.R = s.R @ R; o.t = s.R @ np.asarray(t, float) + s.t; o.col = s.col if col is None else tint(col); return o
    def put(s, mat, v, n, uv, t, col=None):
        v = np.asarray(v, float) @ s.R.T + s.t; n = np.asarray(n, float) @ s.R.T; c = s.col if col is None else tint(col)
        c = np.broadcast_to(c, (len(v), 4)); s.g.setdefault(mat, []).append((v, n, np.asarray(uv, float), c, np.asarray(t, int).reshape(-1, 3)))
        return s
    def flat(s, mat, v, faces, col=None, uvs=None):
        """polygons with their own corners and face normals; uv by dominant axis when not given"""
        v = np.asarray(v, float); P = []; N = []; U = []; T = []
        for k, f in enumerate(faces):
            p = v[list(f)]; n = np.zeros(3)
            for i in range(1, len(p) - 1): n += np.cross(p[i] - p[0], p[i + 1] - p[0])
            n = unit(n); b = len(P)
            if uvs is not None: U.extend(uvs[k])
            else:
                a = int(np.argmax(abs(n))); U.extend(p[:, [2, 1]] if a == 0 else p[:, [0, 2]] if a == 1 else p[:, [0, 1]])
            P.extend(p); N.extend([n] * len(p)); T.extend([[b, b + i, b + i + 1] for i in range(1, len(p) - 1)])
        return s.put(mat, P, N, U, T, col)
    def box(s, mat, c, size, R=None, col=None, bev=0.):
        x, y, z = np.asarray(size, float) / 2; o = s.at(c, R)
        if bev <= 0:
            v = [(a * x, b * y, d * z) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
            F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        else:
            q = [x, y, z]; v = []; idx = {}
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        for a in range(3):
                            p = [sx * (x - bev), sy * (y - bev), sz * (z - bev)]; p[a] = [sx, sy, sz][a] * q[a]
                            idx[sx, sy, sz, a] = len(v); v.append(p)
            I = lambda k, a: idx[(*k, a)]; F = []
            for a in range(3):
                b, d = (a + 1) % 3, (a + 2) % 3
                for sg in (-1, 1):
                    ks = []
                    for sb, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0] * 3; k[a] = sg; k[b] = sb; k[d] = sd; ks.append(I(k, a))
                    F.append(tuple(ks if sg > 0 else ks[::-1]))
                for sb in (-1, 1):
                    for sd in (-1, 1):
                        k0 = [0] * 3; k0[b] = sb; k0[d] = sd; k0[a] = -1; k1 = list(k0); k1[a] = 1
                        f = [I(k0, b), I(k1, b), I(k1, d), I(k0, d)]; F.append(tuple(f if sb * sd < 0 else f[::-1]))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1): f = [I((sx, sy, sz), a) for a in range(3)]; F.append(tuple(f if sx * sy * sz > 0 else f[::-1]))
        return o.flat(mat, v, F, col)
    def beam(s, mat, a, b, w, h=None, col=None, up=(0, 1, 0), bev=0.):
        a = np.asarray(a, float); b = np.asarray(b, float); L = np.linalg.norm(b - a)
        return s.box(mat, (a + b) / 2, (w, h or w, L), look(b - a, up if abs(unit(b - a)[1]) < .99 else (0, 0, 1)), col, bev)
    def tube(s, mat, pts, r, n=8, col=None, cap=True, uvs=1.):
        """round section swept along points; r may vary"""
        p = np.asarray(pts, float); k = len(p); r = np.broadcast_to(r, (k,)); t = np.gradient(p, axis=0) if k > 2 else np.repeat((p[1:] - p[:1]), 2, 0)
        t = t / (np.linalg.norm(t, axis=1)[:, None] + 1e-12); a = unit(np.cross(t[0], (0, 1, 0) if abs(t[0][1]) < .9 else (1, 0, 0)))
        Vv = []; N = []; U = []; T = []; L = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
        for i in range(k):
            a = unit(a - t[i] * np.dot(a, t[i])); b = np.cross(t[i], a)
            for j in range(n + 1): q = 2 * m.pi * j / n; d = a * m.cos(q) + b * m.sin(q); Vv.append(p[i] + d * r[i]); N.append(d); U.append((j / n * 2 * m.pi * max(r[0], r[-1], .02) * uvs, L[i] * uvs))
        for i in range(k - 1):
            for j in range(n): A = i * (n + 1) + j; T += [[A, A + 1, A + n + 1], [A + 1, A + n + 2, A + n + 1]]
        s.put(mat, Vv, N, U, T, col)
        if cap:
            for i, sg in ((0, -1), (k - 1, 1)):
                if r[i] > 1e-4:
                    ring = [Vv[i * (n + 1) + j] for j in range(n)]; s.flat(mat, ring if sg > 0 else ring[::-1], [tuple(range(n))], col)
        return s
    def pole(s, mat, a, b, r, r2=None, n=8, col=None, cap=True): return s.tube(mat, [a, b], [r, r if r2 is None else r2], n, col, cap)
    def lathe(s, mat, prof, n=24, c=(0, 0, 0), R=None, col=None, arc=360, inner=False):
        """profile of (radius, height) around y, outside to the right when going up"""
        o = s.at(c, R); prof = np.asarray(prof, float)
        if (sum((p[0] + q[0]) * (q[1] - p[1]) for p, q in zip(prof, prof[1:])) < 0) != inner: prof = prof[::-1]      # solids face outwards, rooms inwards
        for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
            nn = unit((y1 - y0, r0 - r1)); Vv = []; N = []; U = []; T = []
            for j in range(n + 1):
                q = m.radians(arc) * j / n; c_, s_ = m.cos(q), m.sin(q)
                for r, y in ((r0, y0), (r1, y1)): Vv.append((r * c_, y, r * s_)); N.append((nn[0] * c_, nn[1], nn[0] * s_)); U.append((q * max(r0, r1), y + r * .5))
            for j in range(n): A = 2 * j; T += [[A, A + 1, A + 2], [A + 1, A + 3, A + 2]]
            o.put(mat, Vv, N, U, T, col)
        return s
    def torus(s, mat, R0, r, n=32, k=8, c=(0, 0, 0), R=None, col=None, arc=360):
        """ring in the xy plane"""
        o = s.at(c, R); q = np.radians(np.linspace(0, arc, n + 1)); o.tube(mat, np.column_stack((R0 * np.cos(q), R0 * np.sin(q), 0 * q)), r, k, col, arc < 360); return s
    def ball(s, mat, c, r, n=12, col=None, squash=(1, 1, 1)):
        k = n // 2; Vv = []; N = []; U = []; T = []
        for i in range(k + 1):
            for j in range(n + 1): a = m.pi * i / k; b = 2 * m.pi * j / n; d = V(m.sin(a) * m.cos(b), m.cos(a), m.sin(a) * m.sin(b)); Vv.append(d * r * np.array(squash) + c); N.append(unit(d / np.array(squash))); U.append((b * r, a * r))
        for i in range(k):
            for j in range(n): A = i * (n + 1) + j; T += [[A, A + 1, A + n + 1], [A + 1, A + n + 2, A + n + 1]]
        return s.put(mat, Vv, N, U, T, col)
    def disc(s, mat, r, n=32, c=(0, 0, 0), R=None, col=None, inner=0., uvr=False):
        """faces +z"""
        o = s.at(c, R); q = np.linspace(0, 2 * m.pi, n + 1); a = np.column_stack((np.cos(q), np.sin(q), 0 * q)); Vv = np.vstack((a * inner, a * r)); k = n + 1
        U = Vv[:, :2] / (2 * r) + .5 if uvr else Vv[:, :2]; T = [t for j in range(n) for t in ([j, k + j, k + j + 1], [j, k + j + 1, j + 1])]
        return_ = o.put(mat, Vv, np.tile((0, 0, 1.), (2 * k, 1)), U, T, col); return s
    def quad(s, mat, c, w, h, R=None, uv=(0, 0, 1, 1), col=None, two=False):
        """reads correctly for a viewer who looks along +z of R; the face points to -z"""
        o = s.at(c, R); x, y = w / 2, h / 2; u0, v0, u1, v1 = uv
        o.put(mat, [(-x, -y, 0), (-x, y, 0), (x, y, 0), (x, -y, 0)], [(0, 0, -1)] * 4, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], [[0, 1, 2], [0, 2, 3]], col)
        if two: o.put(mat, [(-x, -y, 0), (-x, y, 0), (x, y, 0), (x, -y, 0)], [(0, 0, 1)] * 4, [(u1, v0), (u1, v1), (u0, v1), (u0, v0)], [[0, 2, 1], [0, 3, 2]], col)
        return s
    def halo(s, c, r, col, far=0.):
        """soft light that always faces the viewer; `far` keeps it visible from kilometres away"""
        col = tint(col).copy(); col[3] = far; q = [(-r, -r), (-r, r), (r, r), (r, -r)]
        return s.put('halo', [c] * 4, [(0, 1, 0)] * 4, q, [[0, 1, 2], [0, 2, 3]], col)
    def surf(s, mat, P, col=None, uv=None, flip=False, two=False, close=False):
        """smooth sheet over an (n, k, 3) array of points; faces cross(dn, dk)"""
        P = np.asarray(P, float); n, k = P.shape[:2]; a = np.arange(n * k).reshape(n, k); q = np.stack((a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]), -1).reshape(-1, 4)
        t = np.vstack((q[:, [0, 1, 2]], q[:, [0, 2, 3]])); v = P.reshape(-1, 3); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); N = np.zeros_like(v)
        for i in range(3): np.add.at(N, t[:, i], fn)
        if close: M = N.reshape(n, k, 3); e = M[:, 0] + M[:, -1]; M[:, 0] = e; M[:, -1] = e
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        if uv is None:
            du = np.concatenate((np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)), 1); dv = np.concatenate((np.zeros((1, k)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)), 0); uv = np.stack((du, dv), -1)
        uv = np.asarray(uv, float).reshape(-1, 2)
        if not flip or two: s.put(mat, v, N, uv, t, col)
        if flip or two: s.put(mat, v, -N, uv, t[:, ::-1], col)
        return s
    def bake(s):
        """-> (vertices, normals, uv, colour, [(material, triangles)])"""
        P = []; N = []; U = []; C = []; subs = []; b = 0
        for mat, parts in s.g.items():
            T = []
            for v, n, u, c, t in parts: P.append(v); N.append(n); U.append(u); C.append(c); T.append(t + b); b += len(v)
            subs.append((mat, np.vstack(T)))
        return np.vstack(P), np.vstack(N), np.vstack(U), np.vstack(C), subs
    def __bool__(s): return bool(s.g)

def tint(c):
    if isinstance(c, str): c = rgb(c)
    c = np.asarray(c, float)
    if c.ndim == 1: return np.append(c, 1.) if len(c) == 3 else c
    return np.column_stack((c, np.ones(len(c)))) if c.shape[1] == 3 else c

class Scene:
    def __init__(s): s.nodes = []; s.meshes = {}
    def mesh(s, name, me):
        if isinstance(me, Mesh): s.meshes[name] = me.bake()
        else: s.meshes[name] = me
        return name
    def node(s, name, parent=-1, pos=(0, 0, 0), R=None, mesh=None, col=0, tag='', scale=(1, 1, 1), box=None, off=False, lod=0, shadow=True):
        """mesh: Mesh to store under the node's path, or the name of a stored one. col: 1 = mesh collider.
        box: (centre, size) collider. lod: metres after which the node may vanish (0 = never)."""
        path = (s.nodes[parent]['path'] + '/' if parent >= 0 else '') + name
        if isinstance(mesh, Mesh): mesh = s.mesh(path, mesh) if mesh else None
        s.nodes.append(dict(path=path, name=name, parent=parent, pos=np.asarray(pos, float), R=np.eye(3) if R is None else R, scale=scale, mesh=mesh, col=col, tag=tag, box=box, off=off, lod=lod, shadow=shadow))
        return len(s.nodes) - 1
    def world(s, i, p=(0, 0, 0)):
        p = np.asarray(p, float)
        while i >= 0: n = s.nodes[i]; p = n['R'] @ (p * np.array(n['scale'])) + n['pos']; i = n['parent']
        return p
