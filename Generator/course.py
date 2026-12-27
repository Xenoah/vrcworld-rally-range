"""What the drivers need to know about the road: racing line, pace notes, stages, bays of the service park."""
import numpy as np, math as m
from scipy.ndimage import gaussian_filter1d as gf1
import terrain as T
from terrain import P, S, HW, KAP, PX, PY, PZ, FX, FZ
from route import CREST
D = 2.5
# where the wheels run: out, in, out. Metres to the right of the centre line
LINE = np.clip(118 * gf1(KAP, 4.5) - 52 * gf1(KAP, 20), -1.55, 1.55) * np.interp(S, [150, 220, 23880, 23950], [0, 1, 1, 0])
LINE = gf1(np.clip(LINE, -(HW - 1.75), HW - 1.75), 2)
# stages: start line, flying finish. The full climb runs from the first start to the last finish
STAGE = [(160., 5895.), (6032., 11880.), (12132., 17900.), (18052., 23925.)]
BACK = 2.6                                                          # the car stands this far behind the line (its middle)
BAYS = [(s, sd) for s in (76, 95, 114, 133) for sd in (-1, 1)]
def bay(k): s, sd = BAYS[k]; return s, sd * 7.3, -sd * 38.          # metres along, offset, turned towards the exit
def at(s, off=0., up=0.):
    f = lambda A: float(np.interp(s, S, A)); r = np.array([f(FZ), 0, -f(FX)]); l = np.linalg.norm(r); return np.array([f(PX), f(PY) - f(T.BANK) * off + up, f(PZ)]) + r / l * off
# pace notes. kind: 0 hairpin, 1 tight .. 6 fast, 7 crest, 8 jump, 9 bridge, 10 tunnel, 11 finish; dir: -1 left, 1 right
LONG, TIGHTENS, OPENS, SQUARE = 1, 2, 4, 8
def notes():
    k = gf1(KAP, 1.0); on = np.abs(k) > 1 / 210.; out = []; i = 0; runs = []
    while i < len(k):
        if not on[i]: i += 1; continue
        j = i; sg = np.sign(k[i])
        while j + 1 < len(k) and on[j + 1] and np.sign(k[j + 1]) == sg: j += 1
        runs.append([i, j, sg]); i = j + 1
    q = []
    for r in runs:
        if q and q[-1][2] == r[2] and (r[0] - q[-1][1]) * D < 9: q[-1][1] = r[1]
        else: q.append(r)
    for a, b, sg in q:
        ang = abs(m.degrees(k[a:b + 1].sum() * D)); R = 1 / np.abs(k[a:b + 1]).max(); L = (b - a) * D
        if ang < 11 or S[b] < 175 or S[a] > 23900: continue
        g = 0 if ang > 112 and R < 58 else 1 if R < 18.5 else 2 if R < 27 else 3 if R < 40 else 4 if R < 62 else 5 if R < 95 else 6
        if g > 2 and ang < 24: g = min(6, g + 1)
        fl = 0; pk = np.argmax(np.abs(k[a:b + 1])) / max(b - a, 1); half = np.abs(k[a:b + 1]).max() * .55; n3 = max(1, (b - a) // 3)
        if L > 78 and g: fl |= LONG
        if L > 40 and g and np.abs(k[a:a + n3 + 1]).max() < half: fl |= TIGHTENS
        elif L > 40 and g and np.abs(k[b - n3:b + 1]).max() < half: fl |= OPENS
        if 66 < ang <= 112 and R < 21: fl |= SQUARE
        out.append([S[a], S[b], int(sg), g, fl])
    for c, h, l in CREST: out.append([c - 14., c + 10., 0, 8 if h >= .19 else 7, 0])
    for a, b in T.SPANS[1:]: out.append([a, b, 0, 9, 0])
    for a, b in ((11240, 11262), (11925, 12085), (12728, 12768)): out.append([a, b, 0, 10, 0])
    for a, b in STAGE: out.append([b, b, 0, 11, 0])
    out.sort(key=lambda r: r[0]); far = [round(max(0., n[0] - r[1])) for r, n in zip(out, out[1:])] + [0]
    return [[round(float(r[0]), 1), round(float(r[1]), 1), r[2], r[3], r[4], d] for r, d in zip(out, far)]
def speed(mu=None):
    """what a good driver could do: metres per second along the line, for the clock and for the car that drives itself"""
    k = np.abs(gf1(KAP, 2.2)); g = 9.81; mu = np.where(S < 11950, .74, .60) if mu is None else mu; slope = np.gradient(PY, D); v = np.minimum(np.sqrt(.86 * mu * g / np.maximum(k, 1e-4)), 52.)
    for c, h, l in CREST: v = np.where(np.abs(S - c) < 16, np.minimum(v, 27.), v)
    for i in range(len(v) - 2, -1, -1): v[i] = min(v[i], m.sqrt(v[i + 1] ** 2 + 2 * D * (.62 * mu[i] * g + g * slope[i])))
    for i in range(1, len(v)): v[i] = min(v[i], m.sqrt(v[i - 1] ** 2 + 2 * D * max(.3, min(.80 * mu[i] * g - g * slope[i], 150. / max(v[i - 1], 6) - g * slope[i] - .0004 * v[i - 1] ** 2))))
    return v
if __name__ == '__main__':
    n = notes(); print(len(n), 'notes', np.bincount([r[3] for r in n])); v = speed(); print([round(float((D / np.maximum(v[int(a / D):int(b / D)], 2)).sum()), 1) for a, b in STAGE], 'mean', round(float(24000 / (D / np.maximum(v, 2)).sum() * 3.6)), 'km/h', 'max', v.max() * 3.6); print(n[:14])
