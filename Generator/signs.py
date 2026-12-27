"""Every written sign, drawn into one atlas. Fonts: Shippori Mincho and Noto Sans JP (SIL OFL 1.1)."""
import json, numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from common import CACHE, DATA
FD = os.environ.get('KAGAMI_FONTS', str(CACHE / 'fonts'))
NAVY, WHITE, ORG, BRASS, MINT, PAPER = '#12303b', '#f5f3ea', '#ea622c', '#e4b15d', '#a9d3cc', '#ece8da'
def mincho(n): return ImageFont.truetype(f'{FD}/ShipporiMincho-SemiBold.ttf', n)
def sans(n, w=500): f = ImageFont.truetype(f'{FD}/NotoSansJP.ttf', n); f.set_variation_by_axes([w]); return f
ST = np.loadtxt(DATA / 'Stations.csv', delimiter=',', skiprows=1)
NAMES = ['鏡湖ベースキャンプ', '木漏れ日の湖畔', '水音の森', '虹の木橋', '裏見の滝', '灌木の肩', '黒岩の門', '雲切れの稜', '風の草原', '振り返りの丘', '石積みの小径', '雲上の島', '白雲デッキ', '風除けの壁', '青い細流', '氷の門', '氷河の書庫', '洞口', '三脚の雪原', '暗室の小屋', '星見峠', 'アンテナを望む尾根', '無音の岩陰', '中継柱', '雷鳥無線局', '長い影の斜面', '湖の見える窓', '隠れの肩', '八千の鞍部', '二本の旗', '雪庇の脇道', '最後の岩陰', '鏡岳山頂']
HINT = ['山頂の光を探す', '木の間に、湖の反射が残る', '水音はもう聞こえる。滝はまだ見えない', '木橋から、虹の出る水煙を見上げる', '水門を開き、橋に灯りをともす', '背の低い灌木から、湖を見下ろす', '岩門の向こうだけ、草が動いている', '雲が切れ、風下へ鳥影が流れる', '風上を見つけて、旗をそろえる', '背後の草原を、一度だけ見る', '石積みの間で、霧が白くなる', '雲を抜け、尾根だけが島になる', '雲底の高さで、見える峰が変わる', '壁の内側で、風の音がこもる', '融け水の青い細流と出会う', '氷の門の中で、青い影を見る', '氷に光を当て、縞を追う', '洞口の明るさに、目を慣らす', '雪面に三脚の影が伸びる', '天窓付きの暗室に入る', '光を切り、暗い星を探す', '細いアンテナが遠くに見える', '岩陰で、試験音が途切れる', '尾根の反対側に中継柱が立つ', '中継に切り替え、二つの音を戻す', '斜面に細長い影が伸びる', '雲の切れ間に、湖の色が戻る', '肩を越えると、山頂が一度隠れる', '照準を重ね、最後の尾根を測る', '橙の旗が、二本先まで見通せる', '雪庇には近づかず、内側の道へ', '最後の岩陰で、風が弱まる', '振り返り、湖へ合図を送る']
BOARDS = {
 'mirror0': ('光通信', '山頂の印を、輪の中へ。', ['左右・上下の真鍮つまみで、照準を山頂に合わせる。', '合うと針が振れ、頂上までの距離が読める。', '手を上げにくいときは「合わせる」を押すだけでよい。'], '頂上から、ここに合図を送れます。'),
 'hydro': ('小水力発電', '水門を開けると、何灯つく？', ['P = ρ × g × Q × H × η', '落差 H = 5 m、効率 η = 0.60、1灯 = 25 W。', '水門を一段開くと流量が 1 L/s 増え、約 29.4 W になる。', '灯りを頼みすぎると、右の針が不足分を示す。'], '水の落ちる力が、向こう岸の灯りになる。'),
 'wind': ('風向と風速', '風が来る方角を当てる。', ['旗がなびく方と、風が来る方は逆。', '手元の矢印を、風が来る方へ回す。', '合うと、尾根の旗がいっせいにそろう。'], '風向は「吹いてくる方角」で呼ぶ。'),
 'cloud': ('雲の高さ', '見える峰は、いくつ？', ['つまみで雲底の高さを上下させる。', '雲より高い峰だけが、島のように残る。', '灯った数が、いま見える峰の数。'], '足元の雲海も、同じ高さの面でできている。'),
 'ice': ('氷の層序', '氷の時間を、透かして見る。', ['側面の灯りを横へすべらせる。', '斜めの光が気泡の帯を浮かび上がらせる。', '同じ縞が、洞の壁にも続いている。'], '帯の一つひとつが、降り積もった季節。'),
 'stars': ('天体観測', '光を切ると、星が増える。', ['遮光板を一段ずつ閉じる。', '周りが暗いほど、暗い星まで見えてくる。', '最後の一段で、鏡の形の星の並びを探す。'], '等級が 1 つ上がると、明るさは約 2.5 分の 1。'),
 'radio': ('中継通信', '途切れた音を、もう一度つなぐ。', ['直接波は山に遮られ、音が切れ切れになる。', '中継に切り替えると、高い音と低い音が両方戻る。', '針の振れでも受信の強さが分かる。'], '見通せる場所に一本立てる。それが中継局。'),
 'range': ('測量', '二つの像を、一つに重ねる。', ['離れた二つの窓から、同じ目標板を見る。', 'つまみで像を重ねると、角度の差から距離が決まる。', '重なったときだけ、距離が読める。'], '目標は、最後の岩陰の標板。'),
 'mirror8': ('信号鏡', '湖に合わせて、光を返す。', ['左右・上下のつまみで、照準を湖に合わせる。', '合ったら「送る」。尾根の灯りが順に麓へ下りる。', '麓から返事が届くと、青い針が一度振れる。'], '合図は 15 秒に一度。登頂の記録は返事を待たない。'),
}
LABEL = {'minus': '−', 'plus': '＋', 'left': '左へ', 'right': '右へ', 'up': '上へ', 'down': '下へ', 'assist': '合わせる', 'send': '送る', 'reply': '返事をする', 'gate_l': '閉じる', 'gate_r': '開く', 'lamps_l': '灯りを減らす', 'lamps_r': '灯りを増やす', 'cover': '裏蓋', 'cloud_l': '下げる', 'cloud_r': '上げる', 'light_l': '左へ', 'light_r': '右へ', 'shut_l': '開ける', 'shut_r': '閉じる', 'direct': '直接', 'relay': '中継', 'near': '近く', 'far': '遠く', 'kettle': '湯を沸かす', 'window': '受光窓', 'snow': '吹雪', 'ambience': '環境音', 'distance': '遠景', 'aligned': '照準よし', 'auto': '自動受信', 'human': '返信あり', 'test': '試験灯', 'signal': '山頂から信号', 'upwind': '風上はこちら', 'overlap': '重なった', 'low': 'なし', 'mid': '半分', 'high': 'すべて', 'far_low': '軽い', 'far_mid': '標準', 'far_high': '高い', 'on': '入', 'off': '切', 'gate': '水門', 'load': '灯りの数', 'permit': '発電許可', 'flow': '流量 L/s', 'power': '出力 W', 'short': '不足 W', 'recv': '受信', 'dist': '距離', 'comfort': '自分だけの設定'}
ITEMS = []; UV = {}
def add(name, w, h, fn, k=1.): ITEMS.append((name, w, h, fn, k))
def wrap(d, t, f, w):
    out = ['']
    for c in t:
        if d.textlength(out[-1] + c, font=f) > w and c not in '。、」）': out.append('')
        out[-1] += c
    return out
def station(i):
    def f(im, d, W, H):
        s, x, y, z, alt = ST[i, :5]; main = i % 4 == 0; d.rectangle([0, 0, W, H], fill=NAVY); d.rectangle([0, 0, 12, H], fill=ORG); d.text((38, 22), 'CP%02d' % i, font=sans(34, 700), fill=ORG if main else BRASS)
        d.text((W - 26, 26), f'{s / 1000:.2f} km', font=sans(28, 500), fill=MINT, anchor='ra'); n = NAMES[i]; fs = 60 if len(n) < 8 else 48; d.text((36, 74), n, font=mincho(fs), fill=WHITE); d.text((38, 172), f'{alt:,.0f} m', font=sans(50, 700), fill=WHITE)
        rest = 24 - s / 1000; d.text((W - 26, 192), f'山頂まで {rest:.2f} km' if i < 32 else '山頂', font=sans(24, 500), fill=MINT, anchor='ra'); d.line([38, 244, W - 26, 244], fill='#3d5b66', width=2)
        for k, l in enumerate(wrap(d, HINT[i], sans(24, 400), W - 66)[:2]): d.text((38, 256 + k * 32), l, font=sans(24, 400), fill='#d7dfdc')
    return f
def board(k):
    tag, title, body, foot = BOARDS[k]
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=PAPER); d.rectangle([0, 0, W, 84], fill=NAVY); d.text((44, 20), tag, font=sans(34, 700), fill=BRASS); d.text((44, 118), title, font=mincho(62), fill=NAVY); d.rectangle([44, 212, 130, 218], fill=ORG); y = 246
        for n, t in enumerate(body):
            for l in wrap(d, t, sans(33, 500), W - 100): d.text((44, y), l, font=sans(33, 700 if t.startswith('P =') else 500), fill='#1f3b45'); y += 47
            y += 9
        d.rectangle([0, H - 78, W, H], fill='#dfe5dc'); d.text((44, H - 62), foot, font=sans(30, 700), fill='#0b6a5e')
    return f
def label(t, bg=NAVY, fg=WHITE, size=38):
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=bg); n = size
        while d.textlength(t, font=sans(n, 700)) > W - 20: n -= 2
        d.text((W / 2, H / 2 - 2), t, font=sans(n, 700), fill=fg, anchor='mm')
    return f
def gauge(lo, hi, n, unit, red=None):
    import math
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill='#c79a4c'); c = W / 2; R = W * .47; d.ellipse([c - R, c - R, c + R, c + R], fill='#f3efe2'); P = lambda a, r: (c + r * math.sin(math.radians(a)), c - r * math.cos(math.radians(a)))
        if red: d.arc([c - R * .84] * 2 + [c + R * .84] * 2, -90 - 120 + 240 * red, -90 + 120, fill='#d6502a', width=12)
        for k in range(n * 5 + 1):
            a = -120 + 240 * k / (n * 5); big = k % 5 == 0; d.line([P(a, R * .9), P(a, R * (.74 if big else .82))], fill='#17323c', width=6 if big else 3)
            if big and lo is not None: v = lo + (hi - lo) * k / (n * 5); d.text(P(a, R * .58), f'{v:g}', font=sans(26, 700), fill='#17323c', anchor='mm')
        d.text((c, c + R * .52), unit, font=sans(28, 700), fill='#17323c', anchor='mm')
    return f
def rose(names):
    import math
    def f(im, d, W, H):
        c = W / 2; R = c - 4; d.rectangle([0, 0, W, H], fill='#c79a4c'); d.ellipse([c - R, c - R, c + R, c + R], fill='#efe9d8'); P = lambda a, r: (c + r * math.sin(math.radians(a)), c - r * math.cos(math.radians(a)))
        for k in range(72): d.line([P(k * 5, R * .97), P(k * 5, R * (.86 if k % 9 == 0 else .92))], fill='#17323c', width=5 if k % 9 == 0 else 2)
        for k in range(8):
            a = k * 45; r = R * (.6 if k % 2 == 0 else .4); q = [P(a, r), P(a + 22.5, R * .16), (c, c)]; d.polygon(q, fill='#17323c'); q = [P(a, r), P(a - 22.5, R * .16), (c, c)]; d.polygon(q, fill='#8a9a98'); d.text(P(a, R * .74), names[k], font=mincho(46 if k % 2 == 0 else 32), fill='#ea622c' if k == 0 else '#17323c', anchor='mm')
    return f
def panel():   # where things are, at the camp
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill=NAVY); d.text((50, 34), '鏡岳自然技術公園', font=mincho(70), fill=WHITE); d.text((52, 134), '片道 24.0 km　　標高差 6,400 m　　橙の旗をたどる', font=sans(32, 500), fill=MINT); X = lambda s: 60 + (W - 130) * s / 24000; Y = lambda a: H - 96 - (a - 2449) / 6400 * (H - 330)
        P = np.loadtxt(DATA / 'Route.csv', delimiter=',', skiprows=1)[::60]; pts = [(X(p[0]), Y(p[4])) for p in P]; d.polygon(pts + [(pts[-1][0], H - 96), (pts[0][0], H - 96)], fill='#22505a'); d.line(pts, fill=ORG, width=7, joint='curve')
        for i in range(0, 33, 4):
            x, y = X(ST[i, 0]), Y(ST[i, 4]); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=BRASS); d.text((x + (0 if i else 18), y - 20), NAMES[i].replace('ベースキャンプ', ''), font=sans(23, 700), fill=WHITE, anchor='rs' if i > 26 else 'ms' if i else 'ls'); d.text((x, H - 84), f'{i * .75:g}' + (' km' if i == 32 else ''), font=sans(22, 500), fill=MINT, anchor='ma')
    return f
def fill():
    for i in range(33): add('cp%02d' % i, 512, 330, station(i), .86)
    for k in BOARDS: add('board_' + k, 1000, 640, board(k))
    for k, t in LABEL.items():
        bg, fg = {'aligned': ('#2f8f6e', WHITE), 'human': ('#2f6fb5', WHITE), 'auto': ('#f1f1ea', NAVY), 'test': ('#f1f1ea', NAVY), 'signal': (ORG, WHITE), 'overlap': ('#2f8f6e', WHITE), 'send': (ORG, WHITE), 'assist': ('#2f7f73', WHITE), 'reply': ('#2f6fb5', WHITE)}.get(k, (NAVY, WHITE)); add(k, 256, 72, label(t, bg, fg, 40))
    add('g_flow', 256, 256, gauge(0, 4, 4, 'L/s')); add('g_power', 256, 256, gauge(0, 100, 4, 'W')); add('g_short', 256, 256, gauge(0, 80, 4, '不足 W', .02)); add('g_recv', 256, 256, gauge(0, 10, 5, '受信')); add('g_reply', 256, 256, gauge(None, None, 4, '返事')); add('g_aim', 256, 256, gauge(None, None, 4, '照準')); add('g_wind', 256, 256, gauge(0, 20, 4, 'm/s'))
    add('rose', 512, 512, rose('北 北東 東 南東 南 南西 西 北西'.split())); add('panel', 1200, 760, panel()); add('white', 32, 32, lambda im, d, W, H: d.rectangle([0, 0, W, H], fill='#ffffff'))
    add('summit', 220, 900, lambda im, d, W, H: (d.rectangle([0, 0, W, H], fill='#5b4636'), [d.text((W / 2, 90 + k * 132), c, font=mincho(120), fill=WHITE, anchor='mm') for k, c in enumerate('鏡岳山頂')], d.text((W / 2, 660), '8849', font=sans(80, 700), fill=ORG, anchor='mm'), d.text((W / 2, 740), 'm', font=sans(56, 700), fill=ORG, anchor='mm')))
    add('hut', 512, 128, label('鏡湖小屋', '#4a382b', WHITE, 74)); add('resume', 620, 150, label('続きから登る', NAVY, WHITE, 74)); add('start', 620, 150, label('橙の旗をたどって、はじめの一歩', NAVY, WHITE, 38)); add('v_12025', 300, 84, label('12,025 m', NAVY, WHITE, 58)); add('v_1279', 300, 84, label('1,279 m', NAVY, WHITE, 58)); add('trailhead', 620, 150, label('登山口　橙の旗をたどる', NAVY, WHITE, 50)); add('reticle', 256, 256, reticle(False)); add('mark_peak', 128, 128, mark('peak')); add('mark_lake', 128, 128, mark('lake')); add('target', 256, 256, target()); add('target_b', 256, 256, target('#e4622c'))
def reticle(_):
    def f(im, d, W, H): d.rectangle([0, 0, W, H], fill='#0f2a35'); c = W / 2; [d.ellipse([c - r, c - r, c + r, c + r], outline='#e4b15d', width=w) for r, w in ((110, 6), (40, 5))]; [d.line(q, fill='#e4b15d', width=3) for q in ((c, 10, c, 80), (c, 176, c, 246), (10, c, 80, c), (176, c, 246, c))]
    return f
def mark(k):
    def f(im, d, W, H):
        d.rectangle([0, 0, W, H], fill='#0f2a35')
        if k == 'peak': d.polygon([(8, 116), (64, 14), (120, 116)], fill='#f5f3ea'); d.polygon([(64, 14), (44, 52), (60, 46), (70, 58), (84, 50)], fill=ORG)
        else: d.ellipse([6, 38, 122, 92], fill='#7fd6d0'); d.ellipse([52, 54, 76, 74], fill='#fff3c8')
    return f
def target(c='#17323c'):
    def f(im, d, W, H): d.rectangle([0, 0, W, H], fill='#e8eef2'); d.polygon([(0, 200), (70, 130), (120, 170), (190, 90), (256, 180), (256, 256), (0, 256)], fill='#9fb2c0'); d.rectangle([100, 60, 156, 150], fill=c); d.rectangle([124, 150, 132, 230], fill=c); d.rectangle([116, 60, 140, 150], fill='#ffffff')
    return f
def draw(size=(4096, 4096)):
    fill(); W, H = size; im = Image.new('RGB', size, NAVY); d = ImageDraw.Draw(im); x = y = rowh = 0
    for name, w0, h0, fn, k in sorted(ITEMS, key=lambda a: (-a[2] * a[4], -a[1])):
        w, h = int(w0 * k), int(h0 * k)
        if x + w + 8 > W: x = 0; y += rowh + 8; rowh = 0
        assert y + h <= H, (name, y)
        t = Image.new('RGB', (w0, h0)); fn(t, ImageDraw.Draw(t), w0, h0); im.paste(t if k == 1 else t.resize((w, h), Image.LANCZOS), (x, y)); UV[name] = ((x + 1) / W, 1 - (y + h - 1) / H, (x + w - 1) / W, 1 - (y + 1) / H, w / h); x += w + 8; rowh = max(rowh, h)
    used = y + rowh; im.save(CACHE / 'tex/signs.png'); json.dump(UV, open(CACHE / 'signs.json', 'w')); return used
if __name__ == '__main__': print('atlas rows used', draw())
else:
    try: UV = json.load(open(CACHE / 'signs.json'))
    except FileNotFoundError: pass
