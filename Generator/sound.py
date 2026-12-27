"""All sounds are synthesised here: seamless loops (built in the frequency domain, so they are periodic) and one-shots.
`BEDS` = loudness of each ambience at the 33 stations; `SPOTS` = sources with a place."""
import numpy as np, math as m, subprocess, sys, wave
from concurrent.futures import ThreadPoolExecutor
from common import *
SR = 44100
def rng(k): return np.random.default_rng(8849 + k)
def noise(sec, shape, k):
    n = int(sec * SR); f = np.fft.rfftfreq(n, 1 / SR); g = rng(k); s = (g.normal(size=len(f)) + 1j * g.normal(size=len(f))) * shape(np.maximum(f, 1e-3)); s[0] = 0; x = np.fft.irfft(s, n); return x / x.std()
def slow(sec, hz, k, lo=0., hi=1.):   # periodic random envelope
    x = noise(sec, lambda f: (f < hz) * 1., k); x = (x - x.min()) / (x.max() - x.min()); return lo + (hi - lo) * x
def band(c, w): return lambda f: np.exp(-(np.log2(f / c) / w) ** 2)
def norm(x, p=.8): return x / np.abs(x).max() * p
def t_(sec): return np.arange(int(sec * SR)) / SR
def drops(sec, n, k, f0, f1, dec, wrap=True):
    N = int(sec * SR); o = np.zeros(N); g = rng(k)
    for _ in range(n):
        f = m.exp(g.uniform(m.log(f0), m.log(f1))); L = int(min(dec * 6, .8) * SR); t = np.arange(L) / SR; q = np.sin(2 * m.pi * (f * t + f * .35 * dec * (1 - np.exp(-t / dec)))) * np.exp(-t / dec) * g.uniform(.2, 1) ** 2; i = np.arange(L) + int(g.integers(N)); np.add.at(o, i % N, q)
    return o
def echo(x, taps, wrap=True):
    y = x.copy()
    for d, a in taps: y += a * np.roll(x, int(d * SR)) if wrap else a * np.concatenate((np.zeros(int(d * SR)), x))[:len(x)]
    return y
def bird(L, f, syl, k):
    o = np.zeros(int(L * SR)); g = rng(k); t0 = 0.
    for s in range(syl):
        d = g.uniform(.05, .13); t = t_(d); a = f * g.uniform(.86, 1.16); q = np.sin(2 * m.pi * (a * t + g.uniform(-900, 1400) * t * t + 24 * np.sin(2 * m.pi * g.uniform(18, 34) * t) / 30)) * np.sin(m.pi * t / d) ** 1.5; i = int(t0 * SR); e = min(i + len(q), len(o))
        if i >= len(o): break
        o[i:e] += q[:e - i]; t0 += d + g.uniform(.02, .09)
    return o
def make():
    S = {}
    S['wind_soft'] = noise(14, band(330, 1.5), 1) * slow(14, .32, 2, .35, 1) + .35 * noise(14, band(900, 1.), 3) * slow(14, .5, 4, .1, 1) ** 2
    S['wind_high'] = noise(16, band(240, 1.), 5) * slow(16, .3, 6, .3, 1) + .8 * noise(16, band(620, .28), 7) * slow(16, .45, 8, 0, 1) ** 2 + .25 * noise(16, band(1500, .5), 9) * slow(16, .6, 10, 0, 1) ** 3
    S['grass'] = noise(12, band(3800, 1.1), 11) * slow(12, .7, 12, .08, 1) ** 1.8
    b = np.zeros(20 * SR); g = rng(13)
    for k in range(17): q = bird(g.uniform(.5, 1.3), g.choice((2600, 3300, 4100, 5200)), int(g.integers(3, 11)), 100 + k) * g.uniform(.12, 1) ** 1.3; i = int(g.integers(len(b))); np.add.at(b, (np.arange(len(q)) + i) % len(b), q)
    S['birds'] = echo(b, [(.043, .22), (.11, .16), (.23, .09)]) + .012 * noise(20, band(2500, 1.5), 14)
    S['stream'] = .5 * noise(12, band(1500, 1.2), 15) * slow(12, 3, 16, .6, 1) + 1.1 * drops(12, 2600, 17, 380, 1900, .02) + .3 * noise(12, band(420, .8), 18)
    S['waterfall'] = noise(12, lambda f: 1 / (1 + (f / 700) ** 1.1) * (f > 45), 19) * slow(12, 2, 20, .86, 1)
    S['lake'] = noise(16, band(620, 1.2), 21) * slow(16, .55, 22, 0, 1) ** 3 + .5 * drops(16, 90, 23, 260, 700, .05) * slow(16, .55, 22, 0, 1)
    c = np.zeros(12 * SR); g = rng(24)
    for _ in range(330): i = int(g.integers(len(c))); L = int(g.uniform(.002, .02) * SR); np.add.at(c, (np.arange(L) + i) % len(c), g.normal(size=L) * np.exp(-np.arange(L) / (L * .22)) * g.uniform(.05, 1) ** 3 * 5)
    S['fire'] = c + .32 * noise(12, band(160, 1.2), 25) * slow(12, 5, 26, .5, 1)
    d = drops(18, 26, 27, 700, 2300, .05); S['cave'] = echo(d, [(.09, .5), (.17, .42), (.29, .33), (.43, .25), (.61, .18), (.85, .12), (1.2, .07)]) + .05 * noise(18, band(130, .6), 28) * slow(18, .3, 29, .5, 1)
    S['wires'] = sum(noise(12, lambda f, c=c_: np.exp(-((f - c) / (c * .008)) ** 2), 30 + k) * slow(12, .4, 34 + k, 0, 1) ** 2 for k, c_ in enumerate((148, 222, 297, 446)))
    t = t_(4); w = np.zeros_like(t); g = rng(40)
    for k in range(16): L = int(.09 * SR); q = np.sin(2 * m.pi * g.uniform(150, 210) * t[:L]) * np.exp(-t[:L] / .02) + .5 * g.normal(size=L) * np.exp(-t[:L] / .006); i = int(k * .25 * SR); np.add.at(w, (np.arange(L) + i) % len(w), q * g.uniform(.6, 1))
    S['wheel'] = w + .2 * noise(4, band(300, 1.4), 41) + .16 * np.sin(2 * m.pi * 47.5 * t)
    S['static'] = noise(6, band(2100, 1.2), 42) * (.25 + .75 * (slow(6, 9, 43) > .42)); t = t_(2); S['tone_low'] = np.sin(2 * m.pi * 440 * t) + .12 * np.sin(2 * m.pi * 880 * t); S['tone_high'] = np.sin(2 * m.pi * 660 * t) + .12 * np.sin(2 * m.pi * 1320 * t)     # gated by the radio script
    S['steam'] = noise(6, band(5200, .9), 44) * slow(6, 3, 45, .6, 1)
    # the car: two engine recordings that the script speeds up and slows down, stones under the floor, tyres that slide
    def engine(rpm, n, bright, k):
        cyc = rpm / 120.; T = n / cyc; t = np.arange(int(round(T * SR))) / SR; ph = 2 * m.pi * cyc * t; g = rng(k); x = np.zeros(len(t))
        for h in range(1, 60): a = (1. if h % 4 == 0 else .42 if h % 2 == 0 else .22 * g.uniform(.4, 1)) * h ** -.62 * np.exp(-(h * cyc / bright) ** 1.5); x += a * np.sin(h * ph + g.uniform(0, 6.28) * (h % 4 > 0) + .10 * np.sin(ph + h))
        x = np.tanh(x * .9) + .22 * noise(len(t) / SR + 1e-9, band(bright * 1.2, 1.1), k + 1)[:len(t)] * (.35 + .65 * np.clip(np.sin(4 * ph), 0, 1) ** 2); return x
    S['engine_lo'] = engine(2600, 64, 900, 110); S['engine_hi'] = engine(5400, 128, 2100, 113)
    c = np.zeros(6 * SR); g = rng(120)
    for _ in range(900): i = int(g.integers(len(c))); L = int(g.uniform(.002, .012) * SR); np.add.at(c, (np.arange(L) + i) % len(c), g.normal(size=L) * np.exp(-np.arange(L) / (L * .25)) * g.uniform(.05, 1) ** 3 * 5)
    S['roll'] = noise(6, band(420, 1.5), 121) * slow(6, 7, 122, .7, 1) + .5 * c + .30 * noise(6, band(2600, 1.0), 123); S['slide'] = noise(5, band(1500, 1.1), 124) * slow(5, 14, 125, .45, 1) + .6 * noise(5, band(600, .5), 126) * slow(5, 9, 127, .2, 1)
    S['turbo'] = noise(4, band(5200, .10), 128) * .8 + noise(4, band(3600, .5), 129) * .4
    loops = set(S)
    t = t_(.5); S['pop'] = noise(.5, band(500, 1.4), 130) * np.exp(-t / .035) * np.minimum(1, t / .001) + .7 * np.sin(2 * m.pi * 70 * t) * np.exp(-t / .06); t = t_(.8); S['crash'] = noise(.8, band(900, 1.6), 131) * np.exp(-t / .07) + 1.2 * np.sin(2 * m.pi * (88 * t - 30 * t * t)) * np.exp(-t / .11) + .5 * noise(.8, band(3800, .7), 132) * np.exp(-t / .2)
    t = t_(.22); S['beep'] = np.sin(2 * m.pi * 880 * t) * np.minimum(1, t / .004) * np.minimum(1, (.22 - t) / .03); t = t_(.8); S['beep_go'] = (np.sin(2 * m.pi * 1318.5 * t) + .3 * np.sin(2 * m.pi * 2637 * t)) * np.minimum(1, t / .004) * np.minimum(1, (.8 - t) / .25)
    # one-shots
    t = t_(.12); S['click'] = (np.sin(2 * m.pi * 1750 * t) * np.exp(-t / .006) + .8 * np.sin(2 * m.pi * 520 * t) * np.exp(-t / .014) + .5 * rng(50).normal(size=len(t)) * np.exp(-t / .002)); t = t_(1.6)
    S['chime'] = sum(a * np.sin(2 * m.pi * f * t) * np.exp(-t / d) for f, a, d in ((1174.7, 1, .5), (2349, .35, .25), (3530, .14, .12), (1762, .5, .4))) * np.minimum(1, t / .003); t = t_(5.5)
    S['brass'] = sum(a * np.sin(2 * m.pi * 293.7 * r * t + .3 * np.sin(2 * m.pi * 4.6 * t)) * np.exp(-t / d) for r, a, d in ((1, 1, 2.1), (2.003, .55, 1.4), (2.76, .3, .8), (5.4, .14, .35), (8.9, .05, .16))) * np.minimum(1, t / .006); t = t_(2.4)
    S['bell'] = sum(a * np.sin(2 * m.pi * 784 * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, .9), (2.01, .3, .5), (2.99, .12, .2))) * np.minimum(1, t / .004); t = t_(.7)
    S['clunk'] = np.sin(2 * m.pi * (95 * t - 40 * t * t)) * np.exp(-t / .09) + .6 * noise(.7, band(700, .9), 51) * np.exp(-t / .035) + .4 * np.sin(2 * m.pi * 410 * t) * np.exp(-t / .05); t = t_(.9)
    S['shutter'] = noise(.9, band(420, .8), 52) * np.minimum(1, t / .05) * np.exp(-((t - .35) / .28) ** 2) + 1.3 * np.sin(2 * m.pi * 120 * t) * np.exp(-np.maximum(t - .72, 0) / .04) * (t > .72)
    for nm, c_, w_, d_, body, hz in (('wood', 480, .9, .035, 1., 170), ('gravel', 2600, 1.1, .055, .1, 110), ('snow', 1500, .8, .085, .12, 90), ('metal', 1500, .9, .03, .6, 330), ('stone', 1300, 1., .022, .35, 130)):
        for v in range(3):
            t = t_(.28); g = rng(60 + v); q = noise(.28, band(c_ * (.9 + .1 * v), w_), 70 + v + len(nm) * 7) * np.exp(-t / d_) * np.minimum(1, t / (.012 if nm == 'snow' else .002)); q += body * np.sin(2 * m.pi * hz * (1 + .06 * v) * t) * np.exp(-t / .03) * 1.6
            if nm in ('gravel', 'snow'): q = q * (.4 + .6 * slow(.28, 90, 90 + v)) + .55 * np.roll(q, int(.07 * SR)) * (t > .07)
            if nm == 'metal': q += .5 * np.sin(2 * m.pi * 1210 * (1 + .03 * v) * t) * np.exp(-t / .05)
            S[f'step_{nm}{v}'] = q
    for k in S:
        if k not in loops: n = min(400, len(S[k])); S[k][-n:] *= np.linspace(1, 0, n)
    return S, loops
def zones(**k): return {a: [round(float(np.interp(i, list(b), list(b.values()))), 3) for i in range(33)] for a, b in k.items()}
BEDS = zones(birds={0: .8, 1: 1, 2: .85, 3: .45, 4: .2, 5: .55, 6: .22, 7: .15, 8: .08, 9: 0}, grass={4: 0, 5: .25, 6: .5, 7: .9, 8: 1, 9: .7, 10: .12, 11: .1, 12: 0},
    wind_soft={0: .16, 1: .12, 2: .2, 3: .2, 4: .1, 5: .3, 6: .55, 7: .7, 8: .8, 9: .6, 10: .22, 11: .65, 12: .6, 13: .3, 14: .35, 15: .2, 15.6: .04, 16.6: .04, 17: .35, 18: .45, 19: .15, 20: .2, 21: .5, 22: .18, 23: .5, 24: .3, 25: .5, 28: .4, 30: .4, 31: .12, 32: .2},
    wind_high={10: 0, 11: .15, 12: .3, 13: .15, 14: .3, 15: .15, 15.6: .02, 16.6: .02, 17: .4, 18: .4, 19: .1, 20: .22, 21: .5, 22: .1, 23: .6, 24: .35, 25: .6, 26: .5, 27: .75, 28: .5, 29: .75, 30: .6, 31: .08, 32: .1}, cave={14.8: 0, 15.6: .6, 16: 1, 16.6: .8, 17: 0})
REST = [0, 2, 4, 8, 12, 13, 16, 19, 20, 22, 24, 28, 31, 32]          # places to talk: ambience -6 dB within 16 m
def spots(P, nodes):
    """clip, position, near, far (m), volume"""
    from terrain import STREAM
    o = []; add = lambda c, p, a, b, v: o.append(dict(clip=c, at=[round(float(q), 2) for q in p], near=a, far=b, vol=v))
    c = P[0, 1:4]; at = lambda n: next(np.array(x['pos']) for x in nodes if x['path'] == n)
    add('lake', c + (0, -.8, -8), 8, 60, .6); add('lake', c + (14, -.8, 2), 6, 50, .5); add('fire', c + (5.4, .3, -1.4), 1.5, 14, .6); add('fire', c + (-9.6, 1.4, 6.6), 1, 7, .3)
    for q in STREAM[1:]: add('stream', (q[0], q[2] + .5, q[1]), 5, 75, .7)
    add('waterfall', at('Falls'), 14, 260, 1.); add('wires', P[2400, 1:4] + (0, 5, 0), 6, 45, .35); add('stream', at('Melt'), 4, 40, .45); return o
def main():
    out = CACHE / 'audio'; out.mkdir(exist_ok=True, parents=True); un = UNITY / 'Audio'; un.mkdir(exist_ok=True, parents=True); wb = WEB / 'snd'; wb.mkdir(exist_ok=True); S, loops = make()
    def one(k):
        x = np.asarray(S[k]); x = x - x.mean(); x = np.tanh(x / np.abs(x).max() * 1.0 if k not in loops else x / (np.percentile(np.abs(x), 99.7) * 1.15)); x = norm(x, .82); f = out / (k + '.wav')
        with wave.open(str(f), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
        run = lambda *a: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(f), *a], check=True)
        if k in loops: run('-c:a', 'libvorbis', '-q:a', '4', str(un / (k + '.ogg'))); run('-c:a', 'libmp3lame', '-b:a', '80k', str(wb / (k + '.mp3')))
        else: (un / (k + '.wav')).write_bytes(f.read_bytes()); run('-c:a', 'libmp3lame', '-b:a', '80k', str(wb / (k + '.mp3')))
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, S))
    sz = lambda p: round(sum(f.stat().st_size for f in p.iterdir()) / 1e6, 2); print(len(S), 'sounds', len(loops), 'loops; Unity', sz(un), 'MB, web', sz(wb), 'MB')
if __name__ == '__main__': main()
