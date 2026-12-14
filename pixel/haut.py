"""Pixelkörper: Haut-Querschnitt und Ereignis-Bibliothek.

Jedes Ereignis hat einen Start (Geschichts-Schritt s, vom Film gesetzt). Die Zeichen-Funktion `section` kennt alle Starts
und zeichnet den Zustand zum Zeitpunkt s. Neue Ereignisse: in EREIGNISSE eintragen (Label-Ort, Zoom-Mitte, Geräusch).
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw

from .basis import (W, H, U, bayer, ease, C, tiles, star, blob, text, boom, pop, gulp, grind, whoosh, splat, zip_, zap,
                    sizzle, chime, buzz, thud)

SURF = 186          # Hautoberfläche im Querschnitt
WX0, WX1 = 92, 268  # Wunde (Abschürfung) von links bis rechts
BIG = 1e9
SK = dict(
    bg=(12, 20, 24), bg2=(18, 28, 33), horn=(222, 168, 132), horn2=(186, 124, 98),
    cell=(232, 132, 168), cell2=(168, 60, 104), cell3=(252, 196, 214), cellN=(250, 168, 196),
    derm=(196, 102, 124), derm2=(212, 128, 148), derm3=(176, 84, 108), dermL=(210, 120, 140),
    cap=(104, 14, 34), cap2=(168, 34, 58), nerve=(222, 166, 112), nerve2=(168, 108, 74),
    ves=(86, 8, 28), ves2=(146, 22, 44), ves3=(196, 54, 74), raw=(150, 36, 58), raw2=(120, 24, 46),
    rbc=(198, 28, 50), rbc2=(110, 8, 28), rbc3=(255, 120, 132), plt=(252, 192, 64), plt2=(168, 98, 22),
    fib=(242, 218, 166), fib2=(160, 120, 84), scab=(122, 58, 34), scab2=(70, 30, 20), scab3=(168, 92, 52),
    neu=(244, 240, 244), neu2=(140, 128, 156), neu3=(160, 96, 190), mac=(238, 160, 58), mac2=(140, 70, 18),
    mac3=(255, 212, 112), macN=(110, 48, 22), bac=(128, 214, 74), bac2=(40, 100, 30), white=(245, 245, 240),
    fatD=(150, 96, 28), fatM=[(214, 162, 52), (222, 174, 64), (206, 152, 46)], fatL=(246, 206, 96), fatO=(104, 58, 24),
)


def build_section():
    img = np.zeros((H, W, 3), np.uint8)
    g = np.linspace(0, 1, SURF)[:, None].repeat(W, 1)
    img[:SURF] = np.where((g * 0.6 > bayer(SURF, W))[..., None], C(*SK['bg2']), C(*SK['bg']))
    # Lederhaut mit weichen Wirbeln (zwei Farben, Raster)
    yy, xx = np.mgrid[0:H, 0:W]
    sw = 0.5 + 0.5 * np.sin(xx / 13 + np.sin(yy / 17) * 2.2) * np.cos(yy / 11 - xx / 29)
    derm = np.where((sw * 0.55 > bayer(H, W))[..., None], C(*SK['derm2']), C(*SK['derm']))
    img[SURF:470] = derm[SURF:470]
    img[430:470] = np.where((sw[430:470] * 0.5 > bayer(40, W))[..., None], C(*SK['dermL']), C(*SK['derm']))
    img[470:] = tiles(W, H - 470, 30, 4, (SK['fatD'], SK['fatM'], SK['fatL']), SK['fatO'])
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.line([0, 470, W, 470], fill=SK['fatO'], width=2)
    # Äderchen-Schleifen (wie U-Bögen unter der Oberhaut)
    for x in range(8, W, 30):
        top = 252 + (x * 7) % 9
        for wdt, col in ((6, SK['cap']), (2, SK['cap2'])):
            d.line([x, 360, x, top + 6], fill=col, width=wdt)
            d.line([x + 14, 360, x + 14, top + 6], fill=col, width=wdt)
            d.arc([x, top, x + 14, top + 14], 180, 360, fill=col, width=wdt)
        d.line([x, 360, x + 14, 360], fill=SK['cap'], width=3)
    # Nervenstränge / Haarwurzeln (gestreift)
    for x in (70, 158, 250, 318):
        d.rectangle([x - 5, 250, x + 5, 400], fill=SK['nerve'], outline=SK['nerve2'])
        for y in range(252, 400, 5):
            d.line([x - 4, y, x + 4, y + 2], fill=SK['nerve2'])
    # Drüsen
    for x in (118, 214, 296):
        d.ellipse([x - 9, 372, x + 9, 388], fill=(236, 196, 160), outline=(150, 90, 70))
        d.ellipse([x - 3, 377, x + 3, 383], fill=(200, 60, 70))
    # große Ader (Wellenband)
    for x in range(W):
        yc = 410 + math.sin(x / 40) * 4
        d.line([x, yc - 14, x, yc + 14], fill=SK['ves'])
        d.line([x, yc - 11, x, yc + 11], fill=SK['ves2'])
        d.point([x, yc - 9], fill=SK['ves3'])
    # Oberhaut: Reihen runder Zellen, darüber Hornschicht
    cells_img = draw_epi_cells(d, range(0, W + 12))
    return im


def epi_cell(d, x, y, r=5, new=False):
    d.ellipse([x - r, y - r, x + r, y + r], fill=SK['cellN'] if new else SK['cell'], outline=SK['cell2'])
    d.ellipse([x - 2, y - 2, x + 1, y + 1], fill=SK['cell3'])
    d.point([x - 1, y - 1], fill=SK['cell2'])


EPI_ROWS = [(SURF + 8 + k * 9, (k % 2) * 5) for k in range(6)]


def draw_epi_cells(d, xs, new=False):
    d.rectangle([min(xs), SURF, max(xs), SURF + 6], fill=SK['horn'])
    for x in range(min(xs) - min(xs) % 10, max(xs), 10):
        d.line([x, SURF, x + 7, SURF + 3], fill=SK['horn2'])
    for y, off in EPI_ROWS:
        for x in range(off, W + 10, 10):
            if min(xs) - 5 <= x <= max(xs) + 5:
                epi_cell(d, x, y, 5, new)
    d.line([min(xs), SURF + 61, max(xs), SURF + 61], fill=SK['cell2'])


SECTION = build_section()

# Wunde: wie tief je Spalte (Oberhaut weg, Lederhaut angerissen)
WDEPTH = {}
for x in range(WX0, WX1 + 1):
    k = (x - WX0) / (WX1 - WX0)
    edge = min(1, min(k, 1 - k) * 6)
    WDEPTH[x] = int(SURF + edge * (62 + 10 * math.sin(x / 9) + 5 * math.sin(x / 3.3)))

# Asphalt-Brocken (Sprite)
_ast = tiles(220, 230, 22, 9, ((60, 60, 66), [(104, 104, 112), (92, 92, 100), (120, 118, 124), (168, 140, 104)], (150, 150, 158)), (36, 36, 42))
_mask = np.zeros((230, 220), bool)
for x in range(220):
    bot = 200 + int(14 * math.sin(x / 7) + 9 * math.sin(x / 2.3))
    _mask[:bot, x] = True
ASPHALT = Image.fromarray(np.dstack([_ast, (_mask * 255).astype(np.uint8)]), 'RGBA')


# ---------------- Wunde: Teilchen mit Zeiten relativ zum jeweiligen Ereignis ----------------
R = random.Random(11)


def heap_top(x):
    if x < WX0 or x > WX1:
        return SURF
    return SURF - 16 * math.sin(math.pi * (x - WX0) / (WX1 - WX0))


RBC = []
_targets = []
for y in range(SURF + 66, int(SURF - 18), -5):
    for x in range(WX0 + 3, WX1 - 2, 6):
        xx = x + (3 if (y // 5) % 2 else 0) + R.uniform(-1, 1)
        if heap_top(xx) + 2 <= y <= WDEPTH.get(int(xx), SURF) - 2:
            _targets.append((xx, y + R.uniform(-1, 1)))
for i, (tx, ty) in enumerate(_targets):
    sx = min(WX1 - 8, max(WX0 + 8, tx + R.uniform(-30, 30)))
    RBC.append(dict(t=(i * 8) // len(_targets) + R.uniform(0, 0.25), sx=sx, sy=WDEPTH[int(sx)] + 2, tx=tx, ty=ty, gone=None))
_below = sorted([r for r in RBC if r['ty'] > SURF + 4], key=lambda r: -r['ty'])
for i, r in enumerate(_below):
    r['gone'] = 2 + 14 * i / len(_below)        # relativ zu den Fresszellen
PLT = [dict(t=i / 12, x=R.uniform(WX0 + 15, WX1 - 15), y=R.uniform(SURF - 8, SURF + 40)) for i in range(48)]
for p in PLT:
    p['y'] = max(p['y'], heap_top(p['x']) + 3)
FIB = []
for i in range(24):
    pts = [(R.uniform(WX0, WX0 + 50), R.uniform(SURF - 12, SURF + 40))]
    for k in range(3):
        pts.append((pts[-1][0] + R.uniform(30, 55), R.uniform(SURF - 12, SURF + 45)))
    FIB.append(dict(t=i / 6, pts=[(x, max(y, heap_top(x) + 1)) for x, y in pts]))
BAC = [dict(x=R.uniform(WX0 + 20, WX1 - 20), y=R.uniform(SURF + 6, SURF + 50), i=i) for i in range(16)]
NEU_SX = [R.uniform(40, 320) for _ in range(8)]
MAC = [dict(t=i * 0.5, sx=60 + i * 45, sy=410, tx=WX0 + 18 + i * 26, ty=SURF + 30 + (i % 2) * 14) for i in range(6)]
SCAB_FLAKES = [dict(x=R.uniform(WX0, WX1), y=R.uniform(SURF - 18, SURF), vx=R.uniform(-60, 60), vy=R.uniform(-260, -120),
                    r=R.randint(3, 7)) for _ in range(60)]
RIP = [dict(t=k + R.uniform(0, 0.2), x=R.uniform(WX1 - 60 * (k + 1), WX1 - 60 * k + 10), y=R.uniform(SURF, SURF + 30),
            vx=R.uniform(-160, -40), vy=R.uniform(-200, -60)) for k in range(4) for _ in range(22)]

# ---------------- Mückenstich ----------------
TIP = (190, 296)               # Rüsselspitze im Äderchen
MAST = [(150, 300), (236, 290), (176, 336), (214, 330), (130, 336), (256, 330)]
SPIT = [dict(a=R.uniform(0, 2 * math.pi), r=R.uniform(14, 70), t=R.uniform(0, 1.6)) for _ in range(40)]
HIST = [dict(m=i % len(MAST), a=R.uniform(0, 2 * math.pi), r=R.uniform(10, 60), t=R.uniform(0, 0.4)) for i in range(72)]
PLASMA = [dict(x=R.uniform(110, 270), y=R.uniform(SURF + 70, 360), t=R.uniform(0, 3)) for _ in range(46)]
NERVES = (70, 158, 250, 318)

# ---------------- Sonnenbrand ----------------
DNA_CELLS = [(x, y) for (y, off) in [(SURF + 8 + k * 9, (k % 2) * 5) for k in range(1, 6)] for x in range(off + 25, W - 10, 60)]
R.shuffle(DNA_CELLS)
DNA_CELLS = DNA_CELLS[:14]
MELANO = [(x, SURF + 58) for x in range(30, W, 60)]
MEL_DOTS = [dict(m=i % len(MELANO), dx=R.uniform(-24, 24), dy=R.uniform(-54, -8), t=R.uniform(0, 3)) for i in range(90)]
PEEL = [dict(x=R.uniform(0, W), w=R.uniform(16, 34), vx=R.uniform(-30, 30), vy=R.uniform(-160, -80), rot=R.uniform(-1, 1),
             t=R.uniform(0, 2.5)) for _ in range(26)]


def wound_left(s, a):
    if a is None or s < a:
        return None
    b = s - a
    if b >= 4:
        return WX0
    return int(WX1 - (WX1 - WX0) * min(1, (int(b) + ease(b % 1 / 0.6)) / 4))


def bolt(d, x, y0, y1, seed, col):
    rr = random.Random(seed)
    pts, y = [], y0
    while y > y1:
        pts.append((x + rr.uniform(-7, 7), y))
        y -= rr.uniform(10, 18)
    pts.append((x, y1))
    d.line(pts, fill=(255, 255, 255), width=3)
    d.line(pts, fill=col, width=1)


def swell_warp(img, amount, cx=190, sigma=72, bottom=470):
    """Haut wölbt sich nach oben (Quaddel): jede Spalte rückt um h(x) nach oben."""
    if amount <= 0.01:
        return img
    a = np.array(img)
    out = a.copy()
    ys = np.arange(bottom)
    for x in range(W):
        h = int(amount * math.exp(-((x - cx) / sigma) ** 2))
        if h:
            src = np.minimum(ys + h, bottom - 1)
            out[:bottom, x] = a[src, x]
    return Image.fromarray(out)


def tint(img, y0, y1, col, k):
    if k <= 0:
        return img
    a = np.array(img).astype(np.float32)
    a[y0:y1] = a[y0:y1] * (1 - k) + np.array(col, np.float32) * k
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def section(s, t, st, lang='de'):
    """Querschnitt zum Geschichts-Schritt s. st: Ereignis -> Start (s)."""
    g = lambda k, d=None: st.get(k, d)
    im = SECTION.copy()
    d = ImageDraw.Draw(im)
    a_rip = g('abschuerfen')
    a_blut, a_plt, a_fib, a_krs = g('blut', BIG), g('plaettchen', BIG), g('fibrin', BIG), g('kruste', BIG)
    a_neu, a_mac, a_new, a_off = g('abwehr', BIG), g('fresszellen', BIG), g('neue_haut', BIG), g('kruste_ab', BIG)
    left = wound_left(s, a_rip)
    heal = ease((s - a_mac - 4) / 12) if a_mac < BIG else 0
    regrow = (s - a_new) / 10 if a_new < BIG else -1
    if left is not None and s < a_off + 4:
        for x in range(max(left, WX0), WX1 + 1):
            dep = WDEPTH[x]
            dep = int(dep - (dep - SURF - 4) * heal) if dep > SURF + 4 else dep
            if dep <= SURF:
                continue
            d.line([x, SURF - 1, x, dep], fill=SK['bg'])
            if s >= a_blut:
                d.line([x, max(SURF + 2, int(heap_top(x)) + 2), x, dep], fill=SK['raw2'])
            d.line([x, dep - 3, x, dep + 2], fill=SK['raw'])
            d.point([x, dep + 3], fill=SK['raw2'])
    # Röte: Äderchen werden weit (Sonnenbrand, Mückenstich, Entzündung)
    red = 0.0
    if 'roetung' in st and s >= st['roetung']:
        red = min(1, (s - st['roetung']) / 4) * (1 - min(1, max(0, (s - g('schaelen', BIG) - 2) / 6)))
    if 'mastzellen' in st and s >= st['mastzellen']:
        red = max(red, min(1, (s - st['mastzellen']) / 3) * 0.8 * (1 - min(1, max(0, (s - g('abklingen', BIG)) / 5))))
    if red > 0:
        im = tint(im, SURF + 62, 400, (236, 70, 90), 0.25 * red)
        d = ImageDraw.Draw(im)
        for x in range(8, W, 30):
            top = 252 + (x * 7) % 9
            wd = 2 + int(4 * red) + (1 if (s % 1) < 0.15 else 0)
            col = (220, 40, 60)
            d.line([x, 360, x, top + 6], fill=col, width=wd)
            d.line([x + 14, 360, x + 14, top + 6], fill=col, width=wd)
            d.arc([x - wd // 2, top - wd // 2, x + 14 + wd // 2, top + 14], 180, 360, fill=(255, 90, 100), width=wd)
    # Blut in der Ader fließt
    for k in range(26):
        x = (k * 14 + s * 22) % (W + 10) - 5
        y = 410 + math.sin(x / 40) * 4 + ((k * 5) % 11 - 5)
        if k % 7 == 0:
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=SK['neu'], outline=SK['neu2'])
        else:
            d.ellipse([x - 3, y - 2, x + 3, y + 2], fill=SK['rbc'], outline=SK['rbc2'])
    # neue Oberhaut wächst vom Rand
    if regrow > 0 and s < a_off + 4:
        reach = (WX1 - WX0) / 2 * min(1, regrow)
        for y, off in EPI_ROWS:
            for x in range(off, W + 10, 10):
                if WX0 <= x <= WX1 and min(x - WX0, WX1 - x) <= reach:
                    epi_cell(d, x, y, 5, True)
    scab_k = min(4, max(0, int(s - a_krs) + 1)) / 4 if s >= a_krs else 0
    flying = s >= a_off
    for r in RBC:
        if s < a_blut + r['t']:
            continue
        if r['gone'] is not None and s >= a_mac + r['gone']:
            continue
        if flying and r['ty'] <= SURF + 4:
            continue
        k = ease((s - a_blut - r['t']) / 0.45)
        x = r['sx'] + (r['tx'] - r['sx']) * k
        y = r['sy'] + (r['ty'] - r['sy']) * k - math.sin(k * math.pi) * 26
        col, out = SK['rbc'], SK['rbc2']
        if scab_k and r['ty'] < SURF + 4 + 6 * scab_k:
            col, out = SK['scab3'], SK['scab2']
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col, outline=out)
        d.point([x - 1, y - 1], fill=SK['rbc3'] if col == SK['rbc'] else SK['scab3'])
    for p in PLT:
        if s < a_plt + p['t'] or (flying and p['y'] < SURF + 4) or s > a_new + 4:
            continue
        k = ease((s - a_plt - p['t']) / 0.4)
        star(d, p['x'], 430 + (p['y'] - 430) * k, 4, SK['plt'], SK['plt2'])
    for f in FIB:
        if s < a_fib + f['t'] or flying or s > a_new + 8:
            continue
        k = ease((s - a_fib - f['t']) / 0.35)
        pts = f['pts']
        n = 1 + k * (len(pts) - 1)
        seg = [pts[0]]
        for i in range(1, len(pts)):
            if i <= n:
                seg.append(pts[i])
            else:
                aa = n - (i - 1)
                if aa > 0:
                    p0 = pts[i - 1]
                    seg.append((p0[0] + (pts[i][0] - p0[0]) * aa, p0[1] + (pts[i][1] - p0[1]) * aa))
                break
        d.line([(x, y + 1) for x, y in seg], fill=SK['fib2'])
        d.line(seg, fill=SK['fib'])
    if scab_k and not flying:
        th = 7 * scab_k
        top = [(x, heap_top(x) - 3 - (x * 13 % 4)) for x in range(WX0 - 4, WX1 + 6, 4)]
        bot = [(x, heap_top(x) + th) for x in range(WX1 + 4, WX0 - 6, -4)]
        d.polygon(top + bot, fill=SK['scab'], outline=SK['scab2'])
        for i, (x, y) in enumerate(top[1:-1]):
            if i % 2 == 0:
                d.point([x, y + 3], fill=SK['scab3'])
    if flying and s < a_off + 4:
        tt = (s - a_off) * U
        for f in SCAB_FLAKES:
            x, y = f['x'] + f['vx'] * tt, f['y'] + f['vy'] * tt + 90 * tt * tt
            if y < -20 or y > SURF + 4:
                continue
            d.polygon([(x - f['r'], y), (x, y - f['r'] * 0.6), (x + f['r'], y + 1), (x + 1, y + f['r'] * 0.7)],
                      fill=SK['scab'], outline=SK['scab2'])
    # Keime, weiße Blutzellen, Fresszellen
    def eat_time(bc):
        return a_neu + bc['i'] * 0.5 if bc['i'] < 8 else a_mac + 0.5 + (bc['i'] - 8)
    if a_rip is not None:
        for bc in BAC:
            if s < a_blut or s >= eat_time(bc):
                continue
            x = bc['x'] + math.sin(t * 7 + bc['y']) * 1.5
            y = bc['y'] + math.cos(t * 5 + bc['x']) * 1.0
            d.rounded_rectangle([x - 4, y - 2, x + 4, y + 2], 2, fill=SK['bac'], outline=SK['bac2'])
    if a_neu < BIG:
        for i, bc in enumerate(BAC[:8]):
            n_t, eat = a_neu + i * 0.5 - 1.0, a_neu + i * 0.5
            if s < n_t or s > a_new + 2:
                continue
            k = ease((s - n_t) / 1.0)
            x = NEU_SX[i] + (bc['x'] - NEU_SX[i]) * k + (math.sin(t * 3 + NEU_SX[i]) * 6 if s > eat else 0)
            y = 410 + (bc['y'] - 410) * k
            rr = 7 if 0 <= s - eat < 0.12 else 6
            star(d, x, y, rr, SK['neu'], SK['neu2'])
            d.point([x, y], fill=SK['neu3'])
            d.point([x + 2, y + 1], fill=SK['neu3'])
    if a_mac < BIG:
        for m in MAC:
            if s < a_mac + m['t'] or s > a_off + 2:
                continue
            k = ease((s - a_mac - m['t']) / 1.2)
            x = m['sx'] + (m['tx'] - m['sx']) * k + math.sin(t * 2 + m['sx']) * 4 * k
            y = m['sy'] + (m['ty'] - m['sy']) * k
            if s > a_off - 2:
                y += (s - a_off + 2) * 30
            pulse = 1.15 if (s % 1) < 0.12 and s >= a_mac + 1 else 1
            blob(d, x, y, 9 * pulse, t + m['sx'], SK['mac'], SK['mac2'], SK['mac3'], SK['macN'])
    if a_rip is not None and a_rip - 0.5 <= s < a_rip + 4.6:
        b = s - a_rip
        k = (int(b) + ease((b % 1) / 0.35)) / 4 if b >= 0 else (b + 0.5) * 0.1
        ax = int(WX1 + 30 - k * (WX1 - WX0 + 260))
        im.paste(ASPHALT, (ax, SURF - 196 + int(math.sin(b * math.pi * 2) * 2)), ASPHALT)
        d = ImageDraw.Draw(im)
        for r in RIP:
            if b < r['t']:
                continue
            tt = (b - r['t']) * U
            epi_cell(d, r['x'] + r['vx'] * tt, r['y'] + r['vy'] * tt + 300 * tt * tt, 4)

    # ---------- Mückenstich ----------
    a_st, a_sp, a_ma = g('stich'), g('speichel', BIG), g('mastzellen', BIG)
    a_sw, a_ju, a_kr, a_ab = g('schwellung', BIG), g('jucken', BIG), g('kratzen', BIG), g('abklingen', BIG)
    fade = 1 - min(1, max(0, (s - a_ab) / 5))
    if a_st is not None and s >= a_st:
        if s >= a_sp:   # Speichel breitet sich aus
            for p in SPIT:
                k = ease(min(1, (s - a_sp - p['t'] * 0.5) / 1.2))
                if k <= 0 or fade <= 0.05:
                    continue
                x, y = TIP[0] + math.cos(p['a']) * p['r'] * k, TIP[1] + math.sin(p['a']) * p['r'] * k * 0.7
                r = 3 + (1 if (s % 1) < 0.12 else 0)
                if fade > 0.4 or (int(x + y) % 2):
                    d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 220, 90), outline=(60, 120, 40))
        if s >= a_sp - 1:   # Mastzellen liegen schon da, platzen ab a_ma
            for i, (mx, my) in enumerate(MAST):
                burst = s >= a_ma + i * 0.5
                if not burst:
                    blob(d, mx, my, 8, t + i, (170, 100, 200), (90, 40, 120), (220, 170, 240), (70, 20, 90))
                    for k2 in range(5):
                        aa = k2 * 1.3 + i
                        d.point([mx + math.cos(aa) * 4, my + math.sin(aa) * 4], fill=(255, 220, 80))
                else:
                    d.ellipse([mx - 6, my - 6, mx + 6, my + 6], outline=(150, 90, 180))
        if s >= a_ma and fade > 0.05:   # Histamin wandert zu Äderchen und Nerven
            for h in HIST:
                t0 = a_ma + h['m'] * 0.5 + h['t']
                if s < t0:
                    continue
                k = ease(min(1, (s - t0) / 1.5))
                mx, my = MAST[h['m']]
                x, y = mx + math.cos(h['a']) * h['r'] * k, my + math.sin(h['a']) * h['r'] * k
                if fade > 0.5 or (int(x * 3 + y) % 3 == 0):
                    d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=(255, 220, 70))
        if s >= a_sw and fade > 0.05:   # Plasma tritt aus den Äderchen
            for p in PLASMA:
                if s < a_sw + p['t']:
                    continue
                k = min(1, (s - a_sw - p['t']) / 1.0)
                y = p['y'] - 20 * k
                d.ellipse([p['x'] - 2, y - 2, p['x'] + 2, y + 2], fill=(250, 236, 170))
        if s >= a_ju and s < a_ab + 2:   # Nerven feuern auf jedem Schlag
            if (s % 1) < 0.45:
                for i, nx in enumerate(NERVES[1:3]):
                    bolt(d, nx, 400, SURF + 2, int(s * 2) * 7 + i, (255, 236, 80))
            if (s % 1) < 0.3:
                for i, nx in enumerate(NERVES[1:3]):
                    text(d, "!", nx - 3, SURF - 34 - i * 6, 3, (255, 236, 80))
        if s >= a_kr and s < a_kr + 6:   # Fingernagel kratzt hin und her
            ph = (s - a_kr) % 1
            x = 70 + 220 * (ph if int(s - a_kr) % 2 == 0 else 1 - ph)
            d.rounded_rectangle([x - 40, SURF - 70, x + 40, SURF - 6], 18, fill=(250, 200, 176), outline=(120, 60, 50), width=2)
            d.rounded_rectangle([x - 34, SURF - 30, x + 34, SURF - 4], 10, fill=(255, 232, 222), outline=(170, 110, 100), width=2)
            for k2 in range(6):
                fx = x + (k2 - 3) * 12
                fy = SURF - 10 - (ph * 40 + k2 * 7) % 40
                d.rectangle([fx, fy, fx + 3, fy + 2], fill=SK['horn'])
        # Mücke steht auf der Haut, Rüssel im Äderchen, fliegt beim Platzen der Mastzellen weg
        leave = a_ma if a_ma < BIG else a_st + 8
        if s < leave + 1.5:
            from .leute import draw_muecke
            sting = ease(min(1, (s - a_st) / 1.0))
            blood = min(1, max(0, (s - a_st - 1) / 3))
            mx, my = TIP[0] + 60, SURF - 40
            if s >= leave:
                k = (s - leave) / 1.5
                mx, my, sting = mx + 120 * k * k, my - 260 * k, 0
            else:   # Rüssel bis ins Äderchen
                ln = sting
                x0, y0 = TIP[0] + 4, SURF - 26
                d.line([x0, y0, x0 + (TIP[0] - x0) * ln, y0 + (TIP[1] - y0) * ln], fill=(30, 26, 30), width=3)
                if blood > 0:
                    for k2 in range(4):   # Blut wandert den Rüssel hoch
                        f = ((s * 2 + k2 * 0.25) % 1)
                        d.ellipse([TIP[0] + 2 - 2, TIP[1] - (TIP[1] - y0) * f - 2, TIP[0] + 2 + 2, TIP[1] - (TIP[1] - y0) * f + 2],
                                  fill=SK['rbc'])
            draw_muecke(d, mx, my, 3, s, blood, 0, s >= leave)
    swell = 0.0
    if a_st is not None and s >= a_sw:
        swell = 26 * min(1, (s - a_sw) / 3) * (1 + 0.25 * min(1, max(0, (s - a_kr) / 3))) * fade
    # ---------- Sonnenbrand ----------
    a_uv, a_dna, a_mel, a_pe = g('uv'), g('dna', BIG), g('melanin', BIG), g('schaelen', BIG)
    if a_uv is not None and s >= a_uv and s < g('roetung', a_uv + 8) + 2:
        for i in range(9):
            k = ((s * 0.9 + i * 0.37) % 1)
            x0 = 20 + i * 42
            deep = SURF + 50 if i % 2 else SURF + 140
            y = -20 + (deep + 20) * k
            col = (180, 120, 255) if i % 2 else (255, 150, 220)
            d.line([x0 + y * 0.25, y, x0 + (y + 24) * 0.25, y + 24], fill=col, width=3)
            if k > 0.9:
                star(d, x0 + deep * 0.25, deep, 5, (255, 255, 255), col)
    if a_dna < BIG and s >= a_dna:
        for i, (x, y) in enumerate(DNA_CELLS):
            t0 = a_dna + i * 0.25
            if s < t0 or s > a_pe + 2:
                continue
            hit = (s - t0) < 0.5 or ((s % 1) < 0.12)
            col = (255, 80, 90) if hit else (230, 60, 80)
            d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=col, width=2)
            if s < a_dna + 6:   # kleine kaputte Doppelhelix über der Zelle
                for k2 in range(6):
                    yy = y - 16 + k2 * 2
                    w = 4 * math.sin(k2 + s * 3)
                    if k2 != 3:
                        d.point([x - w, yy], fill=(255, 255, 255))
                        d.point([x + w, yy], fill=(255, 220, 90))
    if a_mel < BIG and s >= a_mel:
        brown = min(1, (s - a_mel) / 6)
        im = tint(im, SURF, SURF + 60, (150, 90, 50), 0.35 * brown)
        d = ImageDraw.Draw(im)
        for (mx, my) in MELANO:
            d.ellipse([mx - 7, my - 5, mx + 7, my + 5], fill=(90, 50, 30), outline=(50, 26, 16))
            for k2 in range(4):
                aa = -math.pi / 2 + (k2 - 1.5) * 0.5
                d.line([mx, my, mx + math.cos(aa) * 16, my + math.sin(aa) * 16], fill=(90, 50, 30), width=2)
        for p in MEL_DOTS:
            t0 = a_mel + p['t']
            if s < t0:
                continue
            k = ease(min(1, (s - t0) / 1.0))
            mx, my = MELANO[p['m']]
            d.rectangle([mx + p['dx'] * k - 1, my + p['dy'] * k - 1, mx + p['dx'] * k + 1, my + p['dy'] * k + 1], fill=(70, 40, 20))
    if a_pe < BIG and s >= a_pe:
        # oben frische Zellen, alte Schicht fliegt in Fetzen weg
        draw_epi_cells(d, range(0, W + 12), new=True) if s >= a_pe + 2 else None
        for p in PEEL:
            t0 = a_pe + p['t']
            if s < t0:
                d.rectangle([p['x'], SURF - 2, p['x'] + p['w'], SURF + 4], fill=SK['horn'], outline=SK['horn2'])
                continue
            tt = (s - t0) * U
            x, y = p['x'] + p['vx'] * tt, SURF - 2 + p['vy'] * tt + 60 * tt * tt
            if y < -30:
                continue
            curl = p['rot'] * tt * 4
            d.polygon([(x, y), (x + p['w'] * math.cos(curl), y + p['w'] * math.sin(curl)),
                       (x + p['w'] * math.cos(curl), y + p['w'] * math.sin(curl) + 5), (x, y + 5)],
                      fill=SK['horn'], outline=SK['horn2'])
    if swell:
        im = swell_warp(im, swell)
    return im


# ---------------- Bibliothek: was es gibt, wo das Label zeigt, wie es klingt ----------------
def _sfx_abschuerfen(s, T, a, n):
    for k in range(4):
        grind(s, T(a + k), 0.6)
        boom(s, T(a + k), 0.25)


def _sfx_blut(s, T, a, n):
    for k in range(n):
        splat(s, T(a + k), 0.45)


def _sfx_plaettchen(s, T, a, n):
    for k in range(0, 48, 4):
        pop(s, T(a + k / 12), 900, 0.14)


def _sfx_fibrin(s, T, a, n):
    for k in range(0, 24, 2):
        zip_(s, T(a + k / 6), 0.12)


def _sfx_kruste(s, T, a, n):
    for k in range(n):
        grind(s, T(a + k), 0.18)
        pop(s, T(a + k), 220, 0.2)


def _sfx_abwehr(s, T, a, n):
    for k in range(8):
        pop(s, T(a + k * 0.5), 650, 0.3)


def _sfx_fresszellen(s, T, a, n):
    for k in range(1, min(n, 9)):
        gulp(s, T(a + k), 0.32)


def _sfx_neue_haut(s, T, a, n):
    for k in range(n):
        pop(s, T(a + k), 700 + k * 120, 0.16)


def _sfx_kruste_ab(s, T, a, n):
    boom(s, T(a), 0.8)
    for k in range(10):
        grind(s, T(a) + k * 0.04, 0.2)


def _sfx_stich(s, T, a, n):
    buzz(s, T(a) - 0.4, 0.4, 0.12, 300)
    pop(s, T(a), 300, 0.4)
    for k in range(1, n):
        gulp(s, T(a + k), 0.2)


def _sfx_speichel(s, T, a, n):
    for k in range(n * 2):
        pop(s, T(a + k / 2), 1200 - k * 60, 0.12)


def _sfx_mastzellen(s, T, a, n):
    for i in range(6):
        pop(s, T(a + i * 0.5), 500, 0.3)
        splat(s, T(a + i * 0.5), 0.15)


def _sfx_schwellung(s, T, a, n):
    for k in range(n):
        pop(s, T(a + k), 200 + k * 40, 0.25)


def _sfx_jucken(s, T, a, n):
    for k in range(n):
        zap(s, T(a + k), 0.3)


def _sfx_kratzen(s, T, a, n):
    for k in range(n * 2):
        grind(s, T(a + k / 2), 0.3)


def _sfx_abklingen(s, T, a, n):
    for k in range(n):
        chime(s, T(a + k), 0.06, 76 + (k % 4) * 3)


def _sfx_uv(s, T, a, n):
    sizzle(s, T(a), T(a + n) - T(a), 0.25)
    for k in range(n):
        zip_(s, T(a + k), 0.1)


def _sfx_dna(s, T, a, n):
    for k in range(n * 2):
        zap(s, T(a + k / 2), 0.16)


def _sfx_roetung(s, T, a, n):
    for k in range(n):
        thud(s, T(a + k), 0.25)


def _sfx_melanin(s, T, a, n):
    for k in range(n * 2):
        pop(s, T(a + k / 2), 400 + (k % 4) * 80, 0.12)


def _sfx_schaelen(s, T, a, n):
    for k in range(n):
        whoosh(s, T(a + k), 0.2, 0.18)
        grind(s, T(a + k), 0.1)


# Label: (Ziel x, Ziel y, Text x, Text y)
EREIGNISSE = {
    'abschuerfen': dict(label=(230, 120, 186, 86), zc=(180, 230), sfx=_sfx_abschuerfen, braucht=()),
    'blut': dict(label=(190, 175, 120, 120), zc=(180, 230), sfx=_sfx_blut, braucht=('abschuerfen',)),
    'plaettchen': dict(label=(160, 190, 60, 130), zc=(180, 230), sfx=_sfx_plaettchen, braucht=('blut',)),
    'fibrin': dict(label=(200, 182, 190, 120), zc=(180, 230), sfx=_sfx_fibrin, braucht=('plaettchen',)),
    'kruste': dict(label=(150, 172, 70, 120), zc=(180, 230), sfx=_sfx_kruste, braucht=('fibrin',)),
    'abwehr': dict(label=(170, 214, 50, 130), zc=(180, 230), sfx=_sfx_abwehr, braucht=('blut',)),
    'fresszellen': dict(label=(150, 222, 40, 130), zc=(180, 230), sfx=_sfx_fresszellen, braucht=('blut',)),
    'neue_haut': dict(label=(120, 210, 40, 130), zc=(180, 230), sfx=_sfx_neue_haut, braucht=('abschuerfen',)),
    'kruste_ab': dict(label=(180, 150, 90, 100), zc=(180, 230), sfx=_sfx_kruste_ab, braucht=('kruste',)),
    'stich': dict(label=(194, 250, 40, 110), zc=(190, 250), sfx=_sfx_stich, braucht=()),
    'speichel': dict(label=(230, 300, 250, 110), zc=(190, 270), sfx=_sfx_speichel, braucht=('stich',)),
    'mastzellen': dict(label=(150, 300, 40, 120), zc=(190, 290), sfx=_sfx_mastzellen, braucht=('stich',)),
    'schwellung': dict(label=(190, 168, 40, 100), zc=(190, 240), sfx=_sfx_schwellung, braucht=('stich',)),
    'jucken': dict(label=(158, 320, 40, 110), zc=(200, 260), sfx=_sfx_jucken, braucht=('stich',)),
    'kratzen': dict(label=(180, 160, 40, 90), zc=(180, 220), sfx=_sfx_kratzen, braucht=('stich',)),
    'abklingen': dict(label=(190, 200, 40, 110), zc=(190, 250), sfx=_sfx_abklingen, braucht=('stich',)),
    'uv': dict(label=(120, 220, 30, 90), zc=(180, 220), sfx=_sfx_uv, braucht=()),
    'dna': dict(label=(DNA_CELLS[0][0], DNA_CELLS[0][1], 40, 110), zc=(180, 230), sfx=_sfx_dna, braucht=('uv',)),
    'roetung': dict(label=(188, 260, 220, 110), zc=(180, 280), sfx=_sfx_roetung, braucht=()),
    'melanin': dict(label=(MELANO[3][0], MELANO[3][1], 40, 110), zc=(180, 240), sfx=_sfx_melanin, braucht=()),
    'schaelen': dict(label=(150, 182, 40, 100), zc=(180, 210), sfx=_sfx_schaelen, braucht=()),
}
