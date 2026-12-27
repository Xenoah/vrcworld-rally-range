"""The co-driver. Pace-note words spoken by Open JTalk with the HTS voice "Mei (Normal)" (Nagoya Institute of Technology, CC BY 3.0),
heard through the intercom. Needs `pip install pyopenjtalk`; the finished clips are in the repository, so this step is optional."""
import subprocess, sys, wave, numpy as np
from concurrent.futures import ThreadPoolExecutor
from common import *
N = dict(zip('123456', ('いち', 'に', 'さん', 'よん', 'ご', 'ろく')))
WORDS = {'n_rhair': '右ヘアピン', 'n_lhair': '左ヘアピン', 'n_rsq': '右、直角', 'n_lsq': '左、直角', **{'n_r' + k: 'みぎ、' + v for k, v in N.items()}, **{'n_l' + k: 'ひだり、' + v for k, v in N.items()},
    'n_crest': 'クレスト', 'n_jump': 'ジャンプ!', 'n_bridge': '橋', 'n_tunnel': 'トンネル', 'n_finish': 'フィニッシュ!', 'n_care': '注意!', 'm_long': 'ロング', 'm_tight': '奥きつい', 'm_open': '奥、開く',
    'd30': 'さんじゅう', 'd50': 'ごじゅう', 'd70': 'ななじゅう', 'd100': 'ひゃく', 'd150': 'ひゃくごじゅう', 'd200': 'にひゃく', 'd300': 'さんびゃく',
    'c5': 'ご', 'c4': 'よん', 'c3': 'さん', 'c2': 'に', 'c1': 'いち', 'c0': 'ゴー!', 'v_done': 'ゴール!いい走り!', 'v_best': '自己ベスト更新!', 'v_reset': 'コースに戻ります', 'v_false': 'フライング、ペナルティーです', 'v_ready': 'スタート位置、よし。準備して'}
def main():
    import pyopenjtalk; un, wb = UNITY / 'Audio', WEB / 'snd'
    def one(kv):
        k, t = kv; x, sr = pyopenjtalk.tts(t, speed=1.0 if k[0] == 'v' else 1.28, half_tone=1.0 if t.endswith('!') else 0.); f = np.fft.rfft(x); w = np.fft.rfftfreq(len(x), 1 / sr); f *= 1 / (1 + (330 / np.maximum(w, 1)) ** 4) / (1 + (w / 4200) ** 6) * (1 + 1.2 * np.exp(-((w - 2300) / 900) ** 2)); x = np.fft.irfft(f, len(x)); x = np.tanh(x / np.abs(x).max() * 2.6); a = np.where(np.abs(x) > .02)[0]; x = x[max(a[0] - 300, 0):a[-1] + 1200]; x += np.random.default_rng(1).normal(size=len(x)) * .006; n = 500; x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); x = x / np.abs(x).max() * .8; p = un / (k + '.wav')
        x = np.interp(np.arange(0, len(x), sr / 22050), np.arange(len(x)), x)
        with wave.open(str(p), 'wb') as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(22050); o.writeframes((x * 32767).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(p), '-c:a', 'libmp3lame', '-b:a', '56k', str(wb / (k + '.mp3'))], check=True); return len(x) / 22050
    d = [one(q) for q in WORDS.items()]; print(len(d), 'words', round(sum(d), 1), 's, longest', round(max(d), 2))
if __name__ == '__main__': main()
