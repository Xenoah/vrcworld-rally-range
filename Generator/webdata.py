"""Copies the data, textures and shader source next to the browser preview."""
import gzip, json, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from common import *
def shader():
    s = (UNITY / 'Shaders/KagamiCore.cginc').read_text().replace('#include "KagamiPlaces.cginc"', (UNITY / 'Shaders/KagamiPlaces.cginc').read_text()); assert '`' not in s and '${' not in s
    (WEB / 'shader.js').write_text('// generated from Unity/Assets/Kagami/Shaders by Generator/webdata.py\nexport default `' + s.replace('\\', '\\\\') + '`;\n')
def main():
    shader()
    if 'shader' in sys.argv: return
    (WEB / 'data').mkdir(exist_ok=True); (WEB / 'tex').mkdir(exist_ok=True); (WEB / 'data/park.bin').write_bytes(gzip.compress((CACHE / 'Park.bytes').read_bytes(), 6, mtime=0)); used = {'macro', 'macro_n'}
    import materials; [used.update(filter(None, (d['tex'], d['nrm']))) for d in materials.MATS.values()]
    def one(n):
        i = Image.open(CACHE / f'tex/{n}.png'); q = 80 if n == 'macro' else 86 if n == 'macro_n' else 90 if n in ('signs', 'rally', 'trees', 'leaf') else 84
        if n in ('detail_n',): i.save(WEB / f'tex/{n}.webp', quality=88, method=4, exact=True)
        else: i.save(WEB / f'tex/{n}.webp', quality=q, method=4, exact=True)
    used = {n for n in used if not (WEB / f'tex/{n}.webp').exists() or (WEB / f'tex/{n}.webp').stat().st_mtime < (CACHE / f'tex/{n}.png').stat().st_mtime} | set() if (names := sorted(used)) else used
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, sorted(used)))
    (WEB / 'data/tex.json').write_text(json.dumps({n: n + '.webp' for n in names})); print(round(sum(f.stat().st_size for f in WEB.rglob('*') if f.is_file()) / 1e6, 1), 'MB in Web')
main()
