"""Pixelkörper: Menschen, Orte und Nahaufnahmen (Vorspann und Schluss).

Zeit in Geschichts-Schritten (Achtelnoten). Vorspann: s 0 bis 10.2 ganze Person (Ereignis bei s 8),
10.2 bis 16 Nahaufnahme (Kontakt bei s 12, ab 15.6 Fahrt in die Haut). Schluss: o 0 bis 8.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw

from .basis import (W, H, SKIN, PAL, FXX, FYY, bayer, C, text, draw_group, star, ease)

GROUND = 590
WORDS = {
    'STEIN': {'de': 'STEIN', 'en': 'STONE'},
    'MUECKE': {'de': 'MÜCKE', 'en': 'MOSQUITO'},
    'SONNE': {'de': 'UV-STRAHLEN', 'en': 'UV RAYS'},
}


def lerp(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def pal_mix(p1, p2, k):
    return [lerp(p1[i], p2[i], k) for i in range(len(p1))]


# ---------------- Orte ----------------
def _bushes(d, y0, cols):
    for k in range(10):
        x, y = k * 44 - 10 + (k % 2) * 12, y0 + (k % 3) * 8
        for dx, dy, r in ((0, 18, 30), (24, 6, 26), (46, 20, 28)):
            d.ellipse([x + dx - r, y + dy - r, x + dx + r, y + dy + r], fill=cols[0], outline=cols[3])
            d.ellipse([x + dx - r * 0.7, y + dy - r * 0.8, x + dx + r * 0.4, y + dy], fill=cols[1])
            d.ellipse([x + dx - r * 0.5, y + dy - r * 0.7, x + dx, y + dy - r * 0.3], fill=cols[2])


def build_strasse():
    img = np.zeros((H, W, 3), np.uint8)
    g = np.linspace(0, 1, 260)[:, None].repeat(W, 1)
    img[:260] = np.where((g > bayer(260, W))[..., None], C(166, 218, 206), C(120, 196, 196))
    img[300:] = (58, 58, 64)
    rng = np.random.default_rng(1)
    sp = rng.random((H - 300, W))
    a = img[300:]
    a[sp > 0.82] = (84, 84, 92)
    a[sp > 0.93] = (116, 114, 120)
    a[sp < 0.08] = (38, 38, 44)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    _bushes(d, 190, ((46, 112, 58), (82, 150, 72), (130, 190, 96), (26, 70, 40)))
    d.rectangle([0, 232, W, 300], fill=(70, 130, 70))
    d.rectangle([0, 262, W, 268], fill=(214, 220, 214))
    for x in range(10, W, 46):
        d.rectangle([x, 262, x + 4, 290], fill=(176, 184, 178))
    d.rectangle([0, 288, W, 300], fill=(196, 196, 200))
    for x in range(0, W, 24):
        d.line([x, 288, x + 10, 300], fill=(150, 150, 158))
    return im


def build_park():
    """Park am Abend: oranger Himmel, Bäume, Wiese."""
    img = np.zeros((H, W, 3), np.uint8)
    g = np.linspace(0, 1, 300)[:, None].repeat(W, 1)
    bb = bayer(300, W)
    img[:300] = np.where((g * 1.2 > bb)[..., None], C(250, 176, 120), C(120, 104, 170))
    img[:120] = np.where((g[:120] * 3 > bb[:120])[..., None], C(120, 104, 170), C(70, 64, 130))
    rng = np.random.default_rng(2)
    gr = rng.random((H - 300, W))
    img[300:] = (64, 132, 64)
    a = img[300:]
    a[gr > 0.85] = (86, 156, 78)
    a[gr < 0.1] = (44, 100, 50)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.ellipse([230, 150, 300, 220], fill=(255, 214, 140), outline=(250, 190, 120))
    for x in (-20, 90, 200, 310):   # Bäume
        d.rectangle([x + 26, 200, x + 40, 300], fill=(90, 58, 40), outline=(50, 30, 22))
    _bushes(d, 170, ((38, 92, 60), (60, 124, 70), (96, 160, 84), (22, 56, 40)))
    d.rectangle([0, 296, W, 304], fill=(52, 112, 56))
    for i in range(40):   # Grashalme
        x = (i * 37) % W
        y = 320 + (i * 53) % 300
        d.line([x, y, x + 2, y - 6], fill=(100, 170, 90))
    return im


def build_strand():
    """Strand mittags: blauer Himmel, Meer, Sand, Handtuch."""
    img = np.zeros((H, W, 3), np.uint8)
    g = np.linspace(0, 1, 250)[:, None].repeat(W, 1)
    img[:250] = np.where((g > bayer(250, W))[..., None], C(150, 214, 246), C(96, 176, 236))
    img[250:330] = (40, 150, 200)
    rng = np.random.default_rng(3)
    wv = rng.random((80, W))
    img[250:330][wv > 0.88] = (120, 206, 236)
    img[330:] = (240, 212, 150)
    sd = rng.random((H - 330, W))
    a = img[330:]
    a[sd > 0.86] = (250, 228, 176)
    a[sd < 0.1] = (214, 184, 120)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.line([0, 330, W, 330], fill=(250, 250, 240), width=3)
    d.rectangle([20, 520, 340, 612], fill=(230, 80, 80), outline=(140, 40, 50))   # Handtuch
    for x in range(40, 340, 36):
        d.rectangle([x, 520, x + 16, 612], fill=(250, 240, 230))
    return im


ORTE = {'strasse': build_strasse(), 'park': build_park(), 'strand': build_strand()}


# ---------------- Person aus Kapseln ----------------
L_TH, L_SH, L_TO, L_UA, L_FA = 78, 76, 96, 54, 50


def _P(o, ang, l):   # Winkel in Grad: 0 = nach unten, + = nach vorn (rechts)
    a = math.radians(ang)
    return (o[0] + math.sin(a) * l, o[1] + math.cos(a) * l)


def joints(hip, torso, th, sh, ua, fa, rot=0.0, head_off=0.0):
    sho = _P(hip, 180 - torso, L_TO)
    neck = _P(sho, 180 - torso, 12)
    head = _P(neck, 180 - torso * 0.7 - head_off, 24)
    legs, arms = [], []
    for i in range(2):
        hp = (hip[0] + (-4 if i == 0 else 4), hip[1])
        kn = _P(hp, th[i], L_TH)
        an = _P(kn, sh[i], L_SH)
        toe = _P(an, sh[i] + 90, 22)
        legs.append((hp, kn, an, toe))
        el = _P(sho, ua[i], L_UA)
        hand = _P(el, ua[i] + fa[i], L_FA)
        arms.append((sho, el, hand))
    q = dict(hip=hip, sho=sho, neck=neck, head=head, legs=legs, arms=arms, tilt=torso * 0.7 + head_off)
    if rot:
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        cx, cy = hip

        def R(p):
            dx, dy = p[0] - cx, p[1] - cy
            return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
        for k in ('sho', 'neck', 'head'):
            q[k] = R(q[k])
        q['legs'] = [tuple(R(p) for p in lg) for lg in q['legs']]
        q['arms'] = [tuple(R(p) for p in ar) for ar in q['arms']]
        q['tilt'] += rot
    return q


def draw_person(im, q, eye='normal', burn=0.0):
    """burn 0..1: Haut wird sonnenrot."""
    skin = pal_mix(PAL['skin'], PAL['sunskin'], burn)
    skin_far = pal_mix(PAL['skin_far'], PAL['sunskin'], burn * 0.8)
    img = np.array(im)
    far, near = 1, 0
    (sho, el, hand) = q['arms'][far]
    draw_group(img, [(sho, el, 11, PAL['shirt_far']), (el, hand, 8, skin_far), (hand, hand, 9, skin_far)])
    hp, kn, an, toe = q['legs'][far]
    mid = ((hp[0] + kn[0]) / 2, (hp[1] + kn[1]) / 2)
    draw_group(img, [(hp, mid, 19, PAL['shorts']), (mid, kn, 14, skin_far), (kn, an, 12, skin_far), (an, toe, 10, PAL['shoe'])])
    hip, s2 = q['hip'], q['sho']
    belt = (hip[0] + (s2[0] - hip[0]) * 0.2, hip[1] + (s2[1] - hip[1]) * 0.2)
    draw_group(img, [(hip, belt, 27, PAL['shorts']), (belt, s2, 29, PAL['shirt']), (s2, q['neck'], 10, skin)])
    draw_group(img, [(q['head'], q['head'], 27, skin)])
    hx2, hy2 = q['head']
    tilt = math.radians(q['tilt'])
    rx, ry = FXX - hx2, FYY - hy2
    fx, fy = rx * math.cos(tilt) + ry * math.sin(tilt), -rx * math.sin(tilt) + ry * math.cos(tilt)
    inh = np.hypot(rx, ry) < 25
    hair = inh & ((fy < -9 + fx * 0.15) | (fx < -13))
    img[hair] = PAL['hair'][1]
    img[hair & (fy < -18)] = PAL['hair'][2]
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    ex = hx2 + math.cos(tilt) * 12 + math.sin(tilt) * 2
    ey = hy2 + math.sin(tilt) * 12 - math.cos(tilt) * 2
    if eye == 'shock':
        d.ellipse([ex - 4, ey - 5, ex + 4, ey + 5], fill=(250, 250, 250), outline=(40, 22, 26))
        d.rectangle([ex, ey - 2, ex + 2, ey + 2], fill=(30, 20, 20))
        mx, my = ex + 2 * math.cos(tilt) - 9 * math.sin(tilt), ey + 2 * math.sin(tilt) + 9 * math.cos(tilt)
        d.ellipse([mx - 3, my - 3, mx + 3, my + 4], fill=(90, 30, 36))
    elif eye == 'closed':
        d.line([ex - 3, ey, ex + 3, ey], fill=(30, 20, 20), width=2)
        mx, my = ex + 2 * math.cos(tilt) - 9 * math.sin(tilt), ey + 2 * math.sin(tilt) + 9 * math.cos(tilt)
        d.arc([mx - 4, my - 4, mx + 4, my + 2], 20, 160, fill=(90, 30, 36), width=2)
    else:
        d.rectangle([ex - 1, ey - 3, ex + 2, ey + 2], fill=(30, 20, 20))
    img = np.array(im)
    hp, kn, an, toe = q['legs'][near]
    mid = ((hp[0] + kn[0]) / 2, (hp[1] + kn[1]) / 2)
    draw_group(img, [(hp, mid, 20, PAL['shorts']), (mid, kn, 15, skin), (kn, an, 13, skin), (an, toe, 10, PAL['shoe'])])
    (sho, el, hand) = q['arms'][near]
    draw_group(img, [(sho, el, 12, PAL['shirt']), (el, hand, 8, skin), (hand, hand, 9, skin)])
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.line([hip[0] - 20, hip[1] - 4, hip[0] + 20, hip[1] - 4], fill=(236, 200, 70), width=3) if abs(q['tilt']) < 60 else None
    return im


# ---------------- Mücke ----------------
def draw_muecke(d, x, y, sc, t, blood=0.0, sting=0.0, flying=True):
    """Pixel-Mücke, schaut nach links. sting 0..1: Rüssel in der Haut, blood 0..1: Bauch voll Blut."""
    body = lerp((70, 62, 64), (190, 30, 46), blood)
    dark = (30, 26, 30)
    ab = 1 + 0.5 * blood
    # Beine
    for i, (dx, ln) in enumerate(((-6, 1.0), (0, 1.1), (6, 1.2))):
        bx, by = x + dx * sc, y + 3 * sc
        kx, ky = bx + (-8 + i * 6) * sc, by + 6 * sc
        fy = ky + 8 * sc * ln
        d.line([bx, by, kx, ky], fill=dark, width=max(1, int(sc)))
        d.line([kx, ky, kx + (-3 + i * 3) * sc, fy], fill=dark, width=max(1, int(sc)))
    # Hinterleib (nach hinten/rechts)
    d.ellipse([x + 4 * sc, y - 4 * sc * ab, x + (22 + 4 * blood) * sc, y + 4 * sc * ab], fill=body, outline=dark)
    for k in range(3):
        sx = x + (9 + k * 5) * sc
        d.line([sx, y - 3 * sc * ab, sx, y + 3 * sc * ab], fill=lerp(dark, body, 0.4))
    if blood > 0.1:
        d.ellipse([x + 8 * sc, y - 2 * sc * ab, x + 12 * sc, y], fill=(255, 120, 130))
    # Brust und Kopf
    d.ellipse([x - 5 * sc, y - 5 * sc, x + 6 * sc, y + 4 * sc], fill=(90, 80, 82), outline=dark)
    d.ellipse([x - 10 * sc, y - 3 * sc, x - 4 * sc, y + 3 * sc], fill=(60, 54, 58), outline=dark)
    d.point([x - 8 * sc, y - 1 * sc], fill=(250, 250, 250))
    # Rüssel
    ln = (10 + 10 * sting) * sc
    d.line([x - 10 * sc, y + 1 * sc, x - 10 * sc - ln * 0.35, y + 1 * sc + ln * 0.94], fill=dark, width=max(1, int(sc * 0.8)))
    # Flügel (flattern)
    fl = (math.sin(t * 60) * 0.5 + 0.5) if flying else 0.15
    for k, off in ((0, -1), (1, 1)):
        wy = y - (6 + 10 * fl) * sc
        d.ellipse([x - 2 * sc + off * 2, wy - 4 * sc, x + 16 * sc + off * 2, wy + 3 * sc], outline=(200, 220, 240), fill=None)
        d.line([x, y - 4 * sc, x + 8 * sc, wy], fill=(200, 220, 240))


# ---------------- Vorspann-Szenen (s 0 bis 10.2) ----------------
def sturz_pose(b):
    """b: -8 Rennen ... 0 Stolpern ... 2.2 auf den Knien."""
    run = min(b, 0)
    ph = (run + 8) / 2 * 2 * math.pi
    hip_x = 40 + (run + 8) * 13
    bob = abs(math.sin(ph)) * 7
    th = [32 * math.sin(ph), -32 * math.sin(ph)]
    sh = [th[0] - 25 - 55 * max(0, math.sin(ph - 1.2)), th[1] - 25 - 55 * max(0, -math.sin(ph - 1.2))]
    torso, ua = 14, [-38 * math.sin(ph), 38 * math.sin(ph)]
    fa = [40, 40]
    hip_y = GROUND - L_TH - L_SH - 6 - bob
    if b > 0:
        f = min(1, b / 2.2)
        e = f * f * (3 - 2 * f)
        hip_x += 18 * min(b, 2.2) * (1 - 0.5 * f)
        end_th, end_sh = [24, 14], [-96, -98]
        th = [th[i] + (end_th[i] - th[i]) * e for i in range(2)]
        sh = [sh[i] + (end_sh[i] - sh[i]) * e for i in range(2)]
        torso = 14 + 40 * e
        ua = [ua[i] + (62 - ua[i] + i * 16) * e for i in range(2)]
        fa = [15, 15]
        end_hip = GROUND - 12 - L_TH * math.cos(math.radians(20))
        hip_y = hip_y + (end_hip - hip_y) * e ** 1.4
    return joints((hip_x, hip_y), torso, th, sh, ua, fa)


def szene_sturz(s, lang):
    b = s - 8
    im = ORTE['strasse'].copy()
    d = ImageDraw.Draw(im)
    q = sturz_pose(b)
    hx = q['hip'][0]
    d.ellipse([hx - 70, GROUND - 6, hx + 90, GROUND + 10], fill=(40, 40, 46))
    sx = sturz_pose(0)['legs'][0][3][0] + 6
    d.polygon([(sx - 14, GROUND + 2), (sx - 10, GROUND - 12), (sx + 2, GROUND - 17), (sx + 13, GROUND - 9), (sx + 15, GROUND + 2)],
              fill=(122, 118, 126), outline=(40, 38, 46))
    d.polygon([(sx - 8, GROUND - 10), (sx + 1, GROUND - 14), (sx + 6, GROUND - 9)], fill=(170, 166, 172))
    im = draw_person(im, q, 'shock' if b > 0 else 'normal')
    d = ImageDraw.Draw(im)
    if b < 0:
        for i in range(4):
            y = q['hip'][1] - 60 + i * 34
            x = hx - 60 - (i % 2) * 14
            d.line([x - 40 + ((b * 8) % 1) * 10, y, x, y], fill=(250, 250, 250), width=2)
    if 0 <= b < 0.9:
        k = b / 0.9
        r = 10 + 18 * k
        for i in range(8):
            ang = i / 8 * 2 * math.pi
            d.line([sx + math.cos(ang) * r * 0.4, GROUND - 14 + math.sin(ang) * r * 0.4,
                    sx + math.cos(ang) * r, GROUND - 14 + math.sin(ang) * r], fill=(255, 236, 120), width=2)
    if -2 <= b < 0.6:
        text(d, WORDS['STEIN'][lang], int(sx) - 60, GROUND - 70, 1)
        d.line([sx - 36, GROUND - 60, sx - 6, GROUND - 18], fill=(245, 245, 240))
    if b >= 0.8:
        for i in range(5):
            x = q['sho'][0] - 40 + i * 22
            d.line([x - 26, q['sho'][1] - 70 - i * 6, x - 6, q['sho'][1] - 40 - i * 6], fill=(250, 250, 250), width=2)
    return im


def stand_pose(s, look_down=0.0):
    br = math.sin(s * math.pi / 2) * 2
    hip = (150, GROUND - L_TH - L_SH - 6 + br * 0.5)
    # vorderer Arm angewinkelt nach vorn (Unterarm waagrecht), hinterer hängt
    return joints(hip, 4, [4, -4], [2, -2], [28, -8], [62 - 10 * look_down, 12], head_off=-18 * look_down)


def mosquito_path(s):
    """Mücke fliegt im Zickzack von links oben zum vorderen Unterarm, landet bei s 8."""
    q = stand_pose(8)
    el, hand = q['arms'][0][1], q['arms'][0][2]
    tx, ty = el[0] + (hand[0] - el[0]) * 0.55, el[1] + (hand[1] - el[1]) * 0.55 - 14
    if s >= 8:
        return tx, ty, False
    k = s / 8
    x = -30 + (tx + 30) * k + math.sin(s * 2.6) * 40 * (1 - k)
    y = 120 + (ty - 120) * k + math.cos(s * 3.4) * 50 * (1 - k)
    return x, y, True


def szene_muecke(s, lang):
    im = ORTE['park'].copy()
    d = ImageDraw.Draw(im)
    look = ease(min(1, max(0, (s - 8.3) / 0.8)))
    q = stand_pose(s, look)
    d.ellipse([q['hip'][0] - 60, GROUND - 6, q['hip'][0] + 70, GROUND + 10], fill=(40, 84, 44))
    im = draw_person(im, q, 'shock' if s >= 8.3 else 'normal')
    d = ImageDraw.Draw(im)
    x, y, fly = mosquito_path(s)
    draw_muecke(d, x, y, 1.6, s, 0, 0.6 if s >= 8.5 else 0, fly)
    if fly:   # Summ-Linien
        for i in range(3):
            d.arc([x + 14 + i * 6, y - 10 - i * 4, x + 26 + i * 6, y + 10 + i * 4], 300, 60, fill=(250, 250, 250))
    if 5 <= s < 9.5:
        text(d, WORDS['MUECKE'][lang], int(x) - 30, int(y) - 46, 1)
        d.line([x - 6, y - 36, x - 2, y - 12], fill=(245, 245, 240))
    if 8 <= s < 8.9:
        r = 8 + 20 * (s - 8)
        for i in range(8):
            ang = i / 8 * 2 * math.pi
            d.line([x + math.cos(ang) * r * 0.4, y + math.sin(ang) * r * 0.4,
                    x + math.cos(ang) * r, y + math.sin(ang) * r], fill=(255, 236, 120), width=2)
    return im


def draw_sonne(d, cx, cy, r, s, strong=False):
    for i in range(12):
        a = i / 12 * 2 * math.pi + s * 0.2
        l1, l2 = r + 8, r + 26 + (10 if strong else 0) + 6 * math.sin(s * math.pi)
        d.line([cx + math.cos(a) * l1, cy + math.sin(a) * l1, cx + math.cos(a) * l2, cy + math.sin(a) * l2],
               fill=(255, 220, 90), width=4)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 226, 96), outline=(250, 170, 60), width=3)
    d.ellipse([cx - r * 0.6, cy - r * 0.6, cx - r * 0.1, cy - r * 0.2], fill=(255, 246, 180))


def lie_pose(s):
    br = math.sin(s * math.pi / 2) * 1.5
    return joints((196, 548), 0, [0, 6], [0, 0], [6 + br, 168], [0, 20], rot=-90)


def szene_sonne(s, lang):
    im = ORTE['strand'].copy()
    d = ImageDraw.Draw(im)
    strong = s >= 8
    draw_sonne(d, 296, 158, 36 + (4 if (s % 1) < 0.15 else 0), s, strong)
    q = lie_pose(s)
    burn = min(1, max(0, (s - 2) / 8)) * 0.8
    im = draw_person(im, q, 'closed', burn)
    d = ImageDraw.Draw(im)
    if s >= 3:   # Strahlen fallen auf die Haut
        for i in range(5):
            k = ((s * 0.8 + i * 0.2) % 1)
            x0, y0 = 270 - i * 40, 200
            x1, y1 = x0 - 90 * k, y0 + 300 * k
            d.line([x1, y1, x1 - 14, y1 + 50], fill=(255, 236, 120) if strong else (255, 246, 190), width=2)
    for i in range(4):  # Hitzeflimmern
        y = 470 - i * 12
        pts = [(x, y + math.sin(x / 9 + s * 4 + i) * 3) for x in range(60, 330, 6)]
        d.line(pts, fill=(250, 226, 170))
    if 4 <= s < 9.5:
        text(d, WORDS['SONNE'][lang], 110, 250, 1)
        d.line([140, 260, 170, 330], fill=(245, 245, 240))
    return im


SZENEN = {'sturz': szene_sturz, 'muecke': szene_muecke, 'sonne': szene_sonne}
ORT_VON = {'sturz': 'strasse', 'muecke': 'park', 'sonne': 'strand'}


# ---------------- Nahaufnahme Knie ----------------
def build_knee(scrape=0.0, healed=False):
    w, h = 440, 820
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    caps = [((130, -90), (250, 440), 86), ((250, 440), (266, 456), 84), ((262, 470), (-140, 566), 64)]
    sds, us = [], []
    for (ax, ay), (bx, by), r in caps:
        vx, vy = bx - ax, by - ay
        hh = np.clip(((xx - ax) * vx + (yy - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        ux, uy = (xx - ax - vx * hh) / r, (yy - ay - vy * hh) / r
        sds.append(np.hypot(ux, uy) * r - r)
        us.append((ux, uy))
    sds = np.array(sds)
    k = np.argmin(sds, 0)
    sd = sds.min(0)
    ux = np.choose(k, [u[0] for u in us])
    uy = np.choose(k, [u[1] for u in us])
    nz = np.sqrt(np.clip(1 - ux * ux - uy * uy, 0, 1))
    light = ux * -0.5 + uy * -0.45 + nz * 0.74
    inside = sd < 0
    kc = np.hypot((xx - 286) / 50, (yy - 420) / 58)
    light = light + np.clip(1 - kc, 0, 1) * 0.3
    v = np.clip((light + 0.25) / 1.2, 0, 0.999)
    v = v + (bayer(h, w) - 0.5) * 0.12
    tone = np.clip((v * 5).astype(int) + 1, 1, 5)
    img = np.zeros((h, w, 4), np.uint8)
    img[..., :3] = np.array(SKIN, np.uint8)[tone]
    spec = (np.hypot((xx - 296) / 14, (yy - 398) / 20) < 1)
    img[spec & inside, :3] = SKIN[5]
    img[(sd > -3) & inside, :3] = SKIN[0]
    img[..., 3] = inside * 255
    shorts = inside & (yy < 60 + (xx - 60) * 0.3)
    st = np.clip((v * 3).astype(int), 0, 2)
    scols = np.array([(18, 54, 46), (28, 84, 66), (46, 118, 92)], np.uint8)
    img[shorts, :3] = scols[st][shorts]
    band = inside & (np.abs(yy - (60 + (xx - 60) * 0.3)) < 3)
    img[band, :3] = (236, 200, 70)
    im = Image.fromarray(img, 'RGBA')
    d = ImageDraw.Draw(im)
    for k in range(3):
        d.arc([150 + k * 8, 452 + k * 7, 220 + k * 8, 492 + k * 7], 260, 340, fill=SKIN[1], width=2)
    if scrape > 0 and not healed:
        rr = random.Random(5)
        for i in range(int(160 * scrape)):
            x = 300 + rr.uniform(-40, 40) * math.sqrt(scrape)
            y = 520 + rr.uniform(-14, 10) - (x - 300) * 0.45
            if sd[int(min(h - 1, max(0, y))), int(min(w - 1, max(0, x)))] > -1:
                continue
            col = [(236, 120, 116), (206, 64, 74), (150, 26, 44), (250, 170, 160)][i % 4]
            d.line([x, y, x + rr.uniform(4, 12), y + rr.uniform(-1, 1)], fill=col, width=1 + (i % 3 == 0))
    if healed:
        d.ellipse([284, 506, 318, 530], fill=(248, 184, 162))
        d.ellipse([290, 510, 312, 526], fill=SKIN[4])
    return im


KNEE = build_knee()
KNEE_HEALED = build_knee(healed=True)
KNEE_SCRAPE = [build_knee(scrape=s) for s in (0.25, 0.5, 0.75, 1.0)]


def _brackets(d, cx, cy, b):
    s = 34 - 6 * ((b * 2) % 1)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x, y = cx + sx * s, cy + sy * s * 0.6
        d.line([x, y, x - sx * 8, y], fill=(250, 250, 250), width=2)
        d.line([x, y, x, y - sy * 8], fill=(250, 250, 250), width=2)


def nah_knie(s, lang):
    """s 10.2 bis 16: Knie fällt, Aufprall bei 12, schleift bis 15.4. Liefert (Bild, Mitte der Wunde)."""
    b = s - 8
    im = ORTE['strasse'].copy()
    d = ImageDraw.Draw(im)
    if b < 4:
        k = min(1, max(0, (b - 2.2) / 1.8)) ** 1.8
        ox, oy = -230 + 100 * k, -170 + 170 * k
        spr = KNEE
    else:
        k = min(1, (b - 4) / 3.4)
        k = 1 - (1 - k) ** 1.6
        ox, oy = -130 + 130 * k, math.sin(min(1, (b - 4) / 0.5) * math.pi) * -6
        spr = KNEE_SCRAPE[min(3, int((b - 4) * 1.4))]
    px, py = int(-40 + ox), int(oy)
    if oy > -200:
        d.ellipse([20 + ox, 528, 330 + ox, 562], fill=(40, 40, 46))
    im.paste(spr, (px, py), spr)
    d = ImageDraw.Draw(im)
    if b < 4:
        for i in range(6):
            x, y = 240 + px - i * 18, 430 + py - i * 22
            d.line([x, y, x - 46, y - 40], fill=(250, 250, 250))
    if 4 <= b < 8:
        rr = random.Random(int(b * 4))
        x0 = 260 + ox
        for i in range(int(min(1, (b - 4) / 3.4) * 130)):
            x = 130 + i + rr.uniform(-1, 1)
            if x > x0 - 14:
                break
            for row in range(3):
                y = 540 + row * 4 + rr.uniform(-3, 3)
                col = [(170, 70, 76), (120, 50, 56), (214, 120, 112), (90, 88, 96)][(i + row) % 4]
                d.line([x, y, x + 4, y], fill=col, width=2)
        for i in range(14):
            a = rr.uniform(0.1, 1.2)
            r2 = rr.uniform(8, 50)
            d.rectangle([x0 - 30 - math.cos(a) * r2, 538 - math.sin(a) * r2, x0 - 28 - math.cos(a) * r2, 540 - math.sin(a) * r2],
                        fill=(250, 236, 170) if i % 3 == 0 else (120, 118, 126))
    if 4 <= b < 6.5:
        k = (b - 4) / 2.5
        for i in range(9):
            cx = 200 + ox - i * 9
            cy = 545 - (i % 3) * 9 - k * 20
            r = 10 + (i % 4) * 3 + k * 8
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(232, 226, 214), outline=(176, 170, 160))
            d.ellipse([cx - r * 0.6, cy - r * 0.7, cx, cy - r * 0.1], fill=(250, 248, 240))
    if 6.5 <= b < 7.6:
        _brackets(d, 260 + ox, 522, b)
    return im, (260, 522)


def heil_knie(o, lang):
    """o 0 bis 8: geheiltes Knie, hebt zum Schluss ab (Loop)."""
    im = ORTE['strasse'].copy()
    d = ImageDraw.Draw(im)
    if o < 4:
        ox, oy = -40, 0
    else:
        k = ((o - 4) / 4) ** 2.2
        ox, oy = -40 + 240 * k, -520 * k
    if oy > -200:
        d.ellipse([20 + ox, 528, 330 + ox, 562], fill=(40, 40, 46))
    im.paste(KNEE_HEALED, (int(-40 + ox), int(oy)), KNEE_HEALED)
    return im, (262 + ox - 40, 516 + oy)


# ---------------- Nahaufnahme Unterarm ----------------
ARM_CAPS = [((-80, 330), (250, 392), 96), ((250, 392), (330, 404), 80), ((330, 404), (430, 412), 74)]
BITE = (176, 284)          # Stichstelle oben auf dem Arm


def arm_top(x):
    (ax, ay), (bx, by), r = ARM_CAPS[0]
    k = (x - ax) / (bx - ax)
    return ay + (by - ay) * k - r


def build_arm(bg, burn=0.0, bump=0.0, tan=0.0):
    img = np.array(bg)
    skin = pal_mix([SKIN[1], SKIN[2], SKIN[3], SKIN[4]], PAL['sunskin'], burn)
    if tan:
        skin = pal_mix(skin, [(140, 76, 54), (190, 112, 80), (214, 140, 104), (232, 170, 132)], tan)
    # Schatten unter dem Arm
    sh = (np.hypot((FXX - 180) / 230, (FYY - 530) / 40) < 1)
    img[sh] = (img[sh] * 0.6).astype(np.uint8)
    caps = [(a, b, r, skin) for a, b, r in ARM_CAPS]
    if bump:
        caps.append(((BITE[0] - 10, BITE[1] + 22), (BITE[0] + 10, BITE[1] + 22), 18 + 10 * bump, skin))
    draw_group(img, caps, outline=(96, 40, 40))
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for k in range(5):   # feine Härchen
        x = 40 + k * 52
        y = arm_top(x)
        d.line([x, y + 2, x + 6, y - 6], fill=(150, 96, 70))
    if bump:
        d.ellipse([BITE[0] - 16, BITE[1] - 4 - 6 * bump, BITE[0] + 16, BITE[1] + 10], fill=lerp(skin[3], (250, 120, 120), 0.5))
        d.ellipse([BITE[0] - 2, BITE[1] - 2 - 6 * bump, BITE[0] + 2, BITE[1] + 2], fill=(180, 40, 50))
    return im


def _close_bg(ort):
    """Hintergrund der Nahaufnahme: grobe Pixel vom Ort, etwas dunkler."""
    small = ORTE[ort].resize((W // 10, H // 10), Image.BILINEAR).resize((W, H), Image.NEAREST)
    return Image.fromarray((np.array(small) * 0.8).astype(np.uint8))


CLOSE_BG = {o: _close_bg(o) for o in ORTE}
_ARMS = {}


def arm_img(ort, burn=0.0, bump=0.0, tan=0.0):
    key = (ort, round(burn, 1), round(bump, 1), round(tan, 1))
    if key not in _ARMS:
        _ARMS[key] = build_arm(CLOSE_BG[ort], *key[1:])
    return _ARMS[key].copy()


def nah_muecke(s, lang):
    im = arm_img('park')
    d = ImageDraw.Draw(im)
    bx, by = BITE
    if s < 12:   # Mücke fliegt heran
        k = ease(max(0, (s - 10.2) / 1.8))
        x, y = 40 + (bx + 40 - 40) * k, 60 + (by - 58 - 60) * k
        draw_muecke(d, x, y, 5, s, 0, 0, True)
    else:
        sting = ease(min(1, (s - 12.4) / 0.6)) if s >= 12.4 else 0
        blood = min(1, max(0, (s - 13) / 2.4))
        draw_muecke(d, bx + 40, by - 58, 5, s, blood, sting * 0.5, False)
    if 12 <= s < 12.6:
        r = 10 + 40 * (s - 12)
        for i in range(8):
            ang = i / 8 * 2 * math.pi
            d.line([bx + math.cos(ang) * r * 0.5, by + math.sin(ang) * r * 0.5,
                    bx + math.cos(ang) * r, by + math.sin(ang) * r], fill=(255, 236, 120), width=3)
    if 14.5 <= s < 15.6:
        _brackets(d, bx, by + 4, s)
    return im, (bx, by + 6)


def heil_muecke(o, lang):
    bump = max(0, 1 - o / 6)
    im = arm_img('park', bump=bump)
    return im, (BITE[0], BITE[1])


def nah_sonne(s, lang):
    burn = min(1, max(0, (s - 10.2) / 5.4))
    burn = round(burn * 5) / 5
    im = arm_img('strand', burn=burn)
    d = ImageDraw.Draw(im)
    draw_sonne(d, 30, 30, 70, s, True)
    for i in range(7):   # Strahlen
        k = ((s * 1.2 + i * 0.15) % 1)
        x0, y0 = 60 + i * 46, 60
        x1, y1 = x0 + 40 * k, y0 + 220 * k
        d.line([x1, y1, x1 + 10, y1 + 40], fill=(255, 236, 120), width=3)
    if 14.5 <= s < 15.6:
        _brackets(d, BITE[0], BITE[1] + 4, s)
    return im, (BITE[0], BITE[1] + 6)


def heil_sonne(o, lang):
    tan = min(1, o / 4) * 0.5
    im = arm_img('strand', burn=0.3 * max(0, 1 - o / 4), tan=round(tan, 1))
    return im, (BITE[0], BITE[1])


NAH = {'sturz': nah_knie, 'muecke': nah_muecke, 'sonne': nah_sonne}
HEIL = {'sturz': heil_knie, 'muecke': heil_muecke, 'sonne': heil_sonne}
