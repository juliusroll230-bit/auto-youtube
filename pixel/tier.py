"""Tier-Bühne für Pixelkörper / Pixel Body (Stufe A):
Ein Tier von außen (Sprite mit 2 bis 3 Posen), Nahaufnahme, Schnitt-Ausschnitt innen und Schluss.
Gleiche Ereignis-Logik wie haut.py (EREIGNISSE mit Vorbedingung `braucht`, `label`, `zc`, `sfx`).
"""
import math
import numpy as np
from PIL import Image, ImageDraw

from pixel import basis as B
from pixel.basis import (
    W, H, ease, text, text_c,
    boom, pop, gulp, grind, whoosh, splat, zip_, thud, buzz, zap, sizzle, chime,
)

# ---------------- Hilfen ----------------
def _bg_grad(top, bot):
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    a = np.array(top, dtype=np.float32) * (1.0 - yy) + np.array(bot, dtype=np.float32) * yy
    b = (B.bayer(H, W) - 0.5)[..., None] * 10.0
    arr = np.clip(np.broadcast_to(a, (H, W, 3)) + b, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def _brackets(d, cx, cy, s):
    r = 34 + int(3 * math.sin(s * 14))
    col = (255, 226, 90)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * r, cy + sy * r
            d.line([x, y, x - sx * 12, y], fill=col, width=3)
            d.line([x, y, x, y - sy * 12], fill=col, width=3)


def _pose(s, n=3, speed=2.0):
    return int(math.floor(s * speed)) % n


def _tissue_bg(col_top, col_mid, col_bot, seed=11):
    im = _bg_grad(col_top, col_bot)
    d = ImageDraw.Draw(im)
    # Schicht-Bänder wie im Querschnitt
    for y in range(110, 150, 8):
        d.line([0, y, W, y], fill=col_mid, width=2)
    rng = np.random.default_rng(seed)
    for _ in range(42):
        x = int(rng.integers(12, W - 12))
        y = int(rng.integers(140, H - 30))
        r = int(rng.integers(4, 10))
        d.ellipse([x - r, y - r, x + r, y + r], outline=col_mid, width=1)
    return im


def _arrow(d, x0, y0, x1, y1, col, w=4):
    d.line([x0, y0, x1, y1], fill=col, width=w)
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (2.5, -2.5):
        hx = x1 + math.cos(ang + da) * 12
        hy = y1 + math.sin(ang + da) * 12
        d.line([x1, y1, hx, hy], fill=col, width=w)


# ---------------- 6 Tier-Sprites (Außenansicht, 2 bis 3 Posen) ----------------
def _draw_chamaeleon(d, cx, cy, pose, tongue=0.0, col=(76, 178, 86)):
    dark = (max(0, col[0] - 34), max(0, col[1] - 42), max(0, col[2] - 26))
    hi = (min(255, col[0] + 45), min(255, col[1] + 40), min(255, col[2] + 25))
    # Schwanz-Spirale links
    for k in range(12):
        ang = k * 0.52 + pose * 0.12
        rad = 24 - k * 1.4
        tx = cx - 58 + math.cos(ang) * rad
        ty = cy + 16 + math.sin(ang) * rad
        d.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=col, outline=dark)
    # Körper (gebogener Rücken)
    bob = (-2, 0, 2)[pose]
    d.ellipse([cx - 56, cy - 30 + bob, cx + 44, cy + 28 + bob], fill=col, outline=dark, width=3)
    # Rückenkamm
    for i in range(-40, 34, 10):
        d.polygon([(cx + i, cy - 28 + bob), (cx + i + 5, cy - 38 + bob), (cx + i + 10, cy - 28 + bob)], fill=hi)
    # Streifen
    for i in (-28, -8, 12):
        d.rectangle([cx + i, cy - 18 + bob, cx + i + 8, cy + 14 + bob], fill=dark)
    # Beine greifen Ast
    step = (-3, 0, 3)[pose]
    d.line([cx - 26, cy + 20 + bob, cx - 28 + step, cy + 46], fill=dark, width=7)
    d.line([cx + 18, cy + 20 + bob, cx + 22 - step, cy + 46], fill=dark, width=7)
    # Kopf + Helm
    hx, hy = cx + 52, cy - 10 + bob
    d.polygon([(hx - 14, hy - 22), (hx + 22, hy - 34), (hx + 34, hy - 4), (hx + 26, hy + 18), (hx - 14, hy + 18)],
              fill=col, outline=dark)
    # Drehendes Auge
    ex, ey = hx + 12, hy - 4
    d.ellipse([ex - 10, ey - 10, ex + 10, ey + 10], fill=(242, 232, 120), outline=dark, width=2)
    px = ex + (-2, 2, 4)[pose]
    d.ellipse([px - 3, ey - 3, px + 3, ey + 3], fill=(18, 22, 26))
    # Zunge wenn aktiv
    if tongue > 0.01:
        lx = int(hx + 30 + tongue * 130)
        d.line([hx + 28, hy + 6, lx, hy + 4], fill=(238, 96, 126), width=8)
        d.ellipse([lx - 9, hy - 5, lx + 11, hy + 13], fill=(255, 130, 156), outline=(140, 36, 62), width=2)


def _draw_oktopus(d, cx, cy, pose, col=(198, 76, 92), bumps=0.0):
    dark = (max(0, col[0] - 50), max(0, col[1] - 35), max(0, col[2] - 35))
    hi = (min(255, col[0] + 45), min(255, col[1] + 45), min(255, col[2] + 45))
    bob = (-4, 0, 4)[pose]
    # 6 sichtbare Tentakel
    for i in range(6):
        ang_off = (i - 2.5) * 26
        wave = math.sin(pose * 1.6 + i * 0.9) * 14
        pts = [
            (cx + ang_off * 0.5, cy + 16 + bob),
            (cx + ang_off + wave * 0.6, cy + 54 + bob),
            (cx + ang_off * 1.3 - wave, cy + 92 + bob),
        ]
        d.line(pts, fill=col, width=11)
        d.line(pts, fill=dark, width=2)
        # Saugnäpfe
        for t in (0.4, 0.75):
            sx = pts[0][0] * (1 - t) + pts[2][0] * t
            sy = pts[0][1] * (1 - t) + pts[2][1] * t
            d.ellipse([sx - 3, sy - 3, sx + 3, sy + 3], fill=hi)
    # Mantel / Kopf
    d.ellipse([cx - 46, cy - 64 + bob, cx + 46, cy + 26 + bob], fill=col, outline=dark, width=3)
    # Papillen (Höcker bei Tarnung)
    if bumps > 0.1:
        for k in range(-32, 36, 16):
            bh = int(10 * bumps)
            d.polygon([(cx + k - 6, cy - 54 + bob), (cx + k, cy - 56 - bh + bob), (cx + k + 6, cy - 54 + bob)], fill=hi)
    # Augen
    for ex in (cx - 18, cx + 18):
        d.ellipse([ex - 11, cy - 12 + bob, ex + 11, cy + 8 + bob], fill=(248, 240, 195), outline=dark, width=2)
        d.rectangle([ex - 6, cy - 4 + bob, ex + 6, cy + bob], fill=(16, 18, 22))


def _draw_kolibri(d, cx, cy, pose):
    bob = (-3, 2, -1)[pose]
    # Flügel in 3 Posen (oben, vorn, hinten-unten)
    w_pts = [
        [(cx - 10, cy - 8 + bob), (cx - 72, cy - 64 + bob), (cx - 42, cy - 8 + bob)],
        [(cx - 8, cy - 6 + bob), (cx - 84, cy - 12 + bob), (cx - 38, cy + 16 + bob)],
        [(cx - 10, cy - 4 + bob), (cx - 56, cy + 48 + bob), (cx - 26, cy + 14 + bob)],
    ][pose]
    d.polygon(w_pts, fill=(90, 210, 190), outline=(28, 92, 86))
    # Schwanzfedern
    d.polygon([(cx - 38, cy + 16 + bob), (cx - 78, cy + 42 + bob), (cx - 64, cy + 52 + bob), (cx - 28, cy + 24 + bob)],
              fill=(32, 130, 118), outline=(18, 64, 58))
    # Körper (smaragdgrün + Kehlfleck)
    d.ellipse([cx - 36, cy - 18 + bob, cx + 26, cy + 28 + bob], fill=(46, 188, 132), outline=(18, 76, 56), width=3)
    d.ellipse([cx + 4, cy - 4 + bob, cx + 24, cy + 14 + bob], fill=(235, 68, 96))
    # Kopf + langer Schnabel
    d.ellipse([cx + 10, cy - 30 + bob, cx + 44, cy + 2 + bob], fill=(56, 206, 146), outline=(18, 76, 56), width=3)
    d.ellipse([cx + 26, cy - 20 + bob, cx + 34, cy - 12 + bob], fill=(14, 16, 20))
    d.polygon([(cx + 42, cy - 16 + bob), (cx + 96, cy - 12 + bob), (cx + 42, cy - 8 + bob)], fill=(38, 42, 48))


def _draw_igel(d, cx, cy, pose, curled=False):
    bob = (-2, 0, 2)[pose]
    if curled:
        # Zusammengerollt als Stachelkugel
        for k in range(18):
            ang = k * (2 * math.pi / 18) + pose * 0.04
            x0, y0 = cx + math.cos(ang) * 40, cy + math.sin(ang) * 36
            x1, y1 = cx + math.cos(ang) * 58, cy + math.sin(ang) * 52
            d.line([x0, y0, x1, y1], fill=(112, 82, 56), width=5)
        d.ellipse([cx - 44, cy - 40, cx + 44, cy + 40], fill=(138, 102, 72), outline=(64, 44, 30), width=3)
        d.ellipse([cx - 18, cy - 8, cx + 18, cy + 22], fill=(214, 184, 152))
        d.line([cx - 8, cy + 4, cx - 2, cy + 6], fill=(30, 24, 20), width=2)
        d.line([cx + 2, cy + 6, cx + 8, cy + 4], fill=(30, 24, 20), width=2)
        return
    # Stacheln am Rücken
    for k in range(11):
        ang = math.pi + k * (math.pi / 10)
        x0 = cx - 8 + math.cos(ang) * 46
        y0 = cy + bob + math.sin(ang) * 34
        x1 = cx - 8 + math.cos(ang) * 66
        y1 = cy + bob + math.sin(ang) * 48
        d.line([x0, y0, x1, y1], fill=(98, 70, 48), width=5)
    # Körper + Gesicht
    d.ellipse([cx - 56, cy - 30 + bob, cx + 38, cy + 32 + bob], fill=(136, 98, 68), outline=(64, 44, 30), width=3)
    d.polygon([(cx + 22, cy - 16 + bob), (cx + 66, cy + 8 + bob), (cx + 24, cy + 26 + bob)],
              fill=(218, 188, 156), outline=(92, 68, 48))
    d.ellipse([cx + 60, cy + 4 + bob, cx + 70, cy + 14 + bob], fill=(24, 20, 18))
    d.ellipse([cx + 36, cy - 4 + bob, cx + 44, cy + 4 + bob], fill=(20, 18, 18))
    # Pfoten
    step = (-4, 0, 4)[pose]
    d.rectangle([cx - 32 + step, cy + 28, cx - 18 + step, cy + 42], fill=(186, 150, 120))
    d.rectangle([cx + 6 - step, cy + 28, cx + 20 - step, cy + 42], fill=(186, 150, 120))


def _draw_katze(d, cx, cy, pose, purr=True):
    bob = (-2, 0, 2)[pose]
    # Schwanz
    tw = (-10, 0, 10)[pose]
    d.line([(cx - 48, cy + 18), (cx - 78, cy - 6 + tw), (cx - 64, cy - 34 + tw)], fill=(232, 156, 76), width=10)
    # Körper (eingerollt auf Kissen)
    d.ellipse([cx - 56, cy - 18 + bob, cx + 52, cy + 38], fill=(238, 166, 86), outline=(128, 76, 34), width=3)
    # Streifen
    for sx in (-28, -6, 16):
        d.line([cx + sx, cy - 14 + bob, cx + sx - 4, cy + 10 + bob], fill=(176, 102, 42), width=4)
    # Kopf + Ohren
    hx, hy = cx + 42, cy - 22 + bob
    d.polygon([(hx - 24, hy - 14), (hx - 28, hy - 44), (hx - 6, hy - 24)], fill=(238, 166, 86), outline=(128, 76, 34))
    d.polygon([(hx + 6, hy - 24), (hx + 28, hy - 44), (hx + 24, hy - 14)], fill=(238, 166, 86), outline=(128, 76, 34))
    d.ellipse([hx - 28, hy - 26, hx + 28, hy + 24], fill=(246, 178, 98), outline=(128, 76, 34), width=3)
    # Geschlossene zufriedene Augen
    d.arc([hx - 18, hy - 8, hx - 4, hy + 4], 180, 360, fill=(36, 26, 18), width=3)
    d.arc([hx + 4, hy - 8, hx + 18, hy + 4], 180, 360, fill=(36, 26, 18), width=3)
    # Nase
    d.polygon([(hx - 4, hy + 4), (hx + 4, hy + 4), (hx, hy + 10)], fill=(232, 118, 134))
    # Schallwellen beim Schnurren
    if purr:
        for k in range(3):
            r = 16 + ((pose * 7 + k * 14) % 40)
            d.arc([hx - 10 - r, hy + 10 - r // 2, hx - 10 + r, hy + 10 + r // 2], 120, 240, fill=(255, 226, 90), width=2)


def _draw_giraffe(d, cx, cy, pose, bend=0.0):
    # bend: 0 = aufrecht, 1 = Kopf unten am Wasser
    col = (238, 188, 74)
    spot = (146, 84, 34)
    dark = (98, 56, 22)
    step = (-3, 0, 3)[pose]
    # Beine
    for lx in (-28, -12, 18, 32):
        sp = int(bend * 22) * (-1 if lx < 0 else 1)
        d.line([cx + lx, cy + 16, cx + lx + sp + (step if lx > 0 else 0), cy + 116], fill=col, width=8)
        d.rectangle([cx + lx + sp - 4, cy + 112, cx + lx + sp + 5, cy + 120], fill=dark)
    # Rumpf
    d.ellipse([cx - 42, cy - 22, cx + 44, cy + 28], fill=col, outline=dark, width=3)
    for sx, sy in ((-22, -4), (0, 4), (20, -6), (-4, -14)):
        d.rectangle([cx + sx - 6, cy + sy - 5, cx + sx + 6, cy + sy + 5], fill=spot)
    # Langer Hals (schwenkt nach unten wenn bend > 0)
    ang = -1.25 + bend * 2.15
    nx0, ny0 = cx + 28, cy - 12
    nx1 = nx0 + math.cos(ang) * 148
    ny1 = ny0 + math.sin(ang) * 148
    d.line([nx0, ny0, nx1, ny1], fill=col, width=20)
    for f in (0.2, 0.45, 0.7):
        fx = nx0 + (nx1 - nx0) * f
        fy = ny0 + (ny1 - ny0) * f
        d.rectangle([fx - 5, fy - 5, fx + 5, fy + 5], fill=spot)
    # Kopf + Hörnchen
    d.ellipse([nx1 - 14, ny1 - 12, nx1 + 26, ny1 + 14], fill=col, outline=dark, width=3)
    d.line([nx1 - 4, ny1 - 10, nx1 - 8, ny1 - 24], fill=dark, width=3)
    d.line([nx1 + 4, ny1 - 10, nx1 + 2, ny1 - 24], fill=dark, width=3)
    d.ellipse([nx1 + 6, ny1 - 4, nx1 + 12, ny1 + 2], fill=(22, 18, 16))


# ---------------- SZENEN (Intro 0 .. 10.2) ----------------
def _szene_chamaeleon(s, lang):
    im = _bg_grad((38, 118, 86), (18, 52, 42))
    d = ImageDraw.Draw(im)
    # Blätter im Hintergrund (bewegen sich leicht im Wind)
    for i in range(6):
        lx = 40 + i * 58 + int(math.sin(s * 1.8 + i) * 5)
        ly = 130 + (i % 3) * 45
        d.ellipse([lx - 26, ly - 14, lx + 26, ly + 14], fill=(46, 146, 76), outline=(22, 74, 42))
    # Ast
    d.line([0, 412, W, 396], fill=(104, 68, 42), width=22)
    d.line([0, 404, W, 388], fill=(138, 94, 58), width=6)
    # Fliege rechts schwirrt
    fx = 286 + int(math.sin(s * 9) * 8)
    fy = 342 + int(math.cos(s * 11) * 10)
    wing = 6 if int(s * 14) % 2 == 0 else -4
    d.ellipse([fx - 8, fy - 5, fx + 8, fy + 5], fill=(32, 34, 40))
    d.ellipse([fx - 5, fy - 12 + wing // 2, fx + 5, fy - 2], fill=(220, 236, 248))
    # Chamäleon zielt, bei s >= 8 zuckt Zunge raus
    tongue = ease((s - 8.0) / 1.4) if s >= 8.0 else 0.0
    _draw_chamaeleon(d, 118, 360, _pose(s, 3, 2.2), tongue=tongue)
    return im


def _szene_oktopus(s, lang):
    im = _bg_grad((16, 78, 124), (10, 32, 64))
    d = ImageDraw.Draw(im)
    # Aufsteigende Blasen
    for i in range(10):
        bx = (38 + i * 34) % W
        by = int((H - ((s * 55 + i * 68) % H)))
        d.ellipse([bx - 4, by - 4, bx + 4, by + 4], outline=(170, 224, 248), width=2)
    # Felsen + Korallenboden
    d.polygon([(0, 450), (90, 418), (210, 442), (310, 410), (W, 448), (W, H), (0, H)], fill=(86, 82, 92))
    d.polygon([(190, 436), (255, 386), (320, 432)], fill=(116, 108, 118), outline=(62, 58, 68))
    # Farbe wechselt ab s = 7.5 von rot zu felsgrau
    k = ease((s - 7.5) / 2.2) if s >= 7.5 else 0.0
    col = (int(198 * (1 - k) + 114 * k), int(76 * (1 - k) + 108 * k), int(92 * (1 - k) + 118 * k))
    _draw_oktopus(d, 178 + int(math.sin(s * 1.4) * 10), 336 + int(math.cos(s * 1.8) * 6),
                  _pose(s, 3, 2.4), col=col, bumps=k)
    return im


def _szene_kolibri(s, lang):
    im = _bg_grad((104, 192, 238), (192, 234, 212))
    d = ImageDraw.Draw(im)
    # Wolken
    for i in range(3):
        cx = int((i * 150 + s * 16) % (W + 80)) - 40
        cy = 148 + i * 36
        d.ellipse([cx - 34, cy - 12, cx + 34, cy + 14], fill=(244, 250, 255))
    # Große rote Blüte rechts
    d.line([308, 396, 308, H], fill=(42, 138, 68), width=10)
    for dy in (-26, 0, 26):
        d.ellipse([268, 356 + dy - 16, 336, 356 + dy + 16], fill=(238, 76, 108), outline=(146, 32, 58), width=2)
    d.ellipse([258, 344, 290, 376], fill=(255, 224, 90))
    # Kolibri schwebt stabil vor der Blüte, Flügel wirbeln in 3 Posen
    _draw_kolibri(d, 152 + int(math.sin(s * 3.5) * 4), 358 + int(math.cos(s * 4.0) * 5), _pose(s, 3, 9.0))
    return im


def _szene_igel(s, lang):
    im = _bg_grad((28, 42, 74), (54, 78, 114))
    d = ImageDraw.Draw(im)
    # Boden + Laubnest
    d.rectangle([0, 446, W, H], fill=(214, 228, 242))
    d.ellipse([70, 412, 290, 478], fill=(154, 94, 46), outline=(88, 52, 24), width=3)
    # Schneeflocken fallen stetig
    for i in range(18):
        sx = (i * 29 + int(math.sin(s * 1.5 + i) * 14)) % W
        sy = int((s * 48 + i * 39) % 460)
        d.rectangle([sx, sy, sx + 3, sy + 3], fill=(240, 248, 255))
    # Igel rollt sich ab s = 7.5 ein
    _draw_igel(d, 180, 418, _pose(s, 3, 2.0), curled=(s >= 7.5))
    return im


def _szene_katze(s, lang):
    im = _bg_grad((52, 38, 68), (94, 66, 86))
    d = ImageDraw.Draw(im)
    # Warme Lampe oben links
    pulse = 6 + int(math.sin(s * 3.2) * 3)
    d.ellipse([36 - pulse, 136 - pulse, 108 + pulse, 208 + pulse], fill=(255, 226, 130))
    # Kissen
    d.rounded_rectangle([42, 410, 318, 496], radius=24, fill=(142, 74, 118), outline=(74, 34, 62), width=4)
    _draw_katze(d, 174, 396, _pose(s, 3, 2.2), purr=(s >= 4.0))
    return im


def _szene_giraffe(s, lang):
    im = _bg_grad((244, 168, 86), (252, 222, 146))
    d = ImageDraw.Draw(im)
    # Sonne + vorbeiziehende Wolken
    d.ellipse([268, 124, 332, 188], fill=(255, 244, 168))
    for i in range(3):
        cx = int((i * 145 + s * 18) % (W + 90)) - 45
        cy = 148 + i * 30
        d.ellipse([cx - 38, cy - 11, cx + 38, cy + 12], fill=(255, 236, 194))
    # Savannenboden + Wasserloch rechts
    d.rectangle([0, 466, W, H], fill=(186, 148, 72))
    d.ellipse([198, 486, 356, 546], fill=(64, 156, 208), outline=(42, 108, 148), width=3)
    # Wellen im Wasser
    wx = 248 + int(math.sin(s * 4) * 14)
    d.line([wx, 514, wx + 36, 514], fill=(184, 232, 252), width=3)
    # Giraffe schreitet leicht vor und senkt ab s = 6.5 den Kopf zum Trinken
    bend = ease((s - 6.5) / 2.8) if s >= 6.5 else 0.04 * math.sin(s * 2.4)
    _draw_giraffe(d, 114 + int(min(s, 6.5) * 4), 368, _pose(s, 3, 2.0), bend=max(0.0, bend))
    return im


# ---------------- NAH (Nahaufnahme 10.2 .. 16.0) ----------------
def _nah_chamaeleon(s, lang):
    im = _bg_grad((28, 96, 70), (14, 42, 34))
    d = ImageDraw.Draw(im)
    k = ease((s - 10.2) / 3.0)
    # Großer Chamäleon-Kopf links, Zunge schießt rechts zur Fliege
    d.polygon([(12, 250), (118, 220), (156, 290), (138, 360), (12, 356)], fill=(76, 178, 86), outline=(34, 96, 44))
    d.ellipse([88, 266, 126, 304], fill=(242, 232, 120), outline=(34, 96, 44), width=3)
    d.ellipse([104, 278, 118, 292], fill=(18, 22, 26))
    # Zunge schießt bei s >= 12
    tk = ease((s - 11.8) / 1.4) if s >= 11.8 else 0.05
    tx = int(152 + tk * 146)
    d.line([148, 322, tx, 318], fill=(238, 96, 126), width=18)
    d.ellipse([tx - 16, 302, tx + 20, 336], fill=(255, 134, 162), outline=(146, 36, 62), width=3)
    # Fliege
    fx = 304 + int(math.sin(s * 10) * 4)
    d.ellipse([fx - 14, 308, fx + 14, 328], fill=(28, 30, 38))
    if 14.5 <= s < 15.6:
        _brackets(d, 210, 320, s)
    return im, (210, 320)


def _nah_oktopus(s, lang):
    im = _bg_grad((16, 62, 102), (10, 28, 52))
    d = ImageDraw.Draw(im)
    k = ease((s - 10.2) / 4.0)
    # Oktopus-Haut im Großformat mit aufblühenden Pigmentpunkten
    d.ellipse([36, 210, 324, 470], fill=(158, 92, 104), outline=(72, 38, 48), width=4)
    for i in range(18):
        px = 86 + (i % 6) * 38
        py = 264 + (i // 6) * 48
        r = int(4 + 11 * ease(k * 1.4 - (i % 4) * 0.15))
        col = ((232, 188, 62), (196, 62, 54), (96, 64, 52))[i % 3]
        d.ellipse([px - r, py - r, px + r, py + r], fill=col)
    if 14.5 <= s < 15.6:
        _brackets(d, 180, 330, s)
    return im, (180, 330)


def _nah_kolibri(s, lang):
    im = _bg_grad((96, 184, 232), (176, 224, 206))
    d = ImageDraw.Draw(im)
    # Bewegte Luftwirbel im Hintergrund
    for i in range(7):
        ax = 48 + i * 44
        ay = int(520 - ((s * 85 + i * 62) % 340))
        d.line([ax, ay, ax, ay - 26], fill=(230, 250, 255), width=3)
    # Großer Kolibri-Torso mit Flügelschlag-Spur in Achterform
    ang = s * 7.5
    bob = int(math.sin(s * 5.0) * 6)
    wx = 180 + int(math.sin(ang) * 108)
    wy = 316 + bob + int(math.sin(ang * 2) * 48)
    # Spur der liegenden Acht
    for k in range(24):
        a = k * (2 * math.pi / 24)
        px = 180 + int(math.sin(a) * 108)
        py = 316 + bob + int(math.sin(a * 2) * 48)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 240, 140))
    d.ellipse([136, 276 + bob, 224, 386 + bob], fill=(46, 188, 132), outline=(18, 76, 56), width=4)
    d.polygon([(180, 316 + bob), (wx, wy), (wx - 24, wy + 34)], fill=(90, 218, 198), outline=(24, 96, 86))
    d.polygon([(180, 316 + bob), (360 - wx, wy), (360 - wx + 24, wy + 34)], fill=(70, 198, 178), outline=(24, 96, 86))
    if 14.5 <= s < 15.6:
        _brackets(d, 180, 326, s)
    return im, (180, 326)


def _nah_igel(s, lang):
    im = _bg_grad((26, 40, 70), (48, 68, 102))
    d = ImageDraw.Draw(im)
    # Eingerollter Igel groß mit Frost-Kristallen
    _draw_igel(d, 180, 336, _pose(s, 3, 1.5), curled=True)
    for i in range(12):
        fx = (24 + i * 31) % W
        fy = int((s * 40 + i * 51) % H)
        d.rectangle([fx, fy, fx + 4, fy + 4], fill=(196, 232, 255))
    if 14.5 <= s < 15.6:
        _brackets(d, 180, 336, s)
    return im, (180, 336)


def _nah_katze(s, lang):
    im = _bg_grad((56, 40, 72), (88, 62, 84))
    d = ImageDraw.Draw(im)
    # Katzenhals & Kopf groß, Brust atmet & Schnurrwellen breiten sich aus
    bob = int(math.sin(s * 4.5) * 6)
    d.ellipse([90, 180 + bob, 270, 350 + bob], fill=(246, 178, 98), outline=(128, 76, 34), width=4)
    d.rectangle([136, 330 + bob, 224, 490], fill=(238, 166, 86), outline=(128, 76, 34), width=4)
    for k in range(3):
        r = 18 + int(((s * 68 + k * 42) % 120))
        d.ellipse([180 - r, 386 - r, 180 + r, 386 + r], outline=(255, 226, 90), width=3)
    if 14.5 <= s < 15.6:
        _brackets(d, 180, 386, s)
    return im, (180, 386)


def _nah_giraffe(s, lang):
    im = _bg_grad((244, 174, 92), (248, 224, 156))
    d = ImageDraw.Draw(im)
    k = ease((s - 10.2) / 4.2)
    dy = int(k * 32)
    # Großer Giraffenhals schräg nach unten zum Wasser
    d.line([48, 168 + dy, 266, 434 + dy], fill=(238, 188, 74), width=68)
    for f in (0.25, 0.5, 0.75):
        px = 48 + 218 * f
        py = 168 + dy + 266 * f
        d.rectangle([px - 14, py - 12, px + 14, py + 12], fill=(146, 84, 34))
    # Wasser unten mit bewegten Wellen
    d.rectangle([0, 496, W, H], fill=(64, 156, 208))
    for i in range(5):
        wx = int((i * 80 + s * 42) % (W + 40)) - 20
        wy = 516 + (i % 3) * 26
        d.line([wx, wy, wx + 44, wy], fill=(184, 232, 252), width=3)
    if 14.5 <= s < 15.6:
        _brackets(d, 178, 336, s)
    return im, (178, 336)


# ---------------- HEIL (Schluss 0 .. 8.0) ----------------
def _heil_chamaeleon(o, lang):
    im = _bg_grad((42, 128, 92), (20, 58, 46))
    d = ImageDraw.Draw(im)
    d.line([0, 412, W, 396], fill=(104, 68, 42), width=22)
    # Zufriedenes Chamäleon, Zunge wieder eingezogen
    _draw_chamaeleon(d, 168, 360, _pose(o, 3, 2.0), tongue=max(0.0, 0.4 - o * 0.15))
    return im, (190, 350)


def _heil_oktopus(o, lang):
    im = _bg_grad((16, 78, 124), (10, 32, 64))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 450), (90, 418), (210, 442), (310, 410), (W, 448), (W, H), (0, H)], fill=(86, 82, 92))
    # Perfekt getarnt wie der Felsen
    _draw_oktopus(d, 180, 358, _pose(o, 3, 1.8), col=(110, 106, 116), bumps=1.0)
    return im, (180, 340)


def _heil_kolibri(o, lang):
    im = _bg_grad((104, 192, 238), (192, 234, 212))
    d = ImageDraw.Draw(im)
    d.line([308, 396, 308, H], fill=(42, 138, 68), width=10)
    for dy in (-26, 0, 26):
        d.ellipse([268, 356 + dy - 16, 336, 356 + dy + 16], fill=(238, 76, 108), outline=(146, 32, 58), width=2)
    d.ellipse([258, 344, 290, 376], fill=(255, 224, 90))
    _draw_kolibri(d, 168 + int(math.sin(o * 3.0) * 4), 356, _pose(o, 3, 9.0))
    return im, (190, 356)


def _heil_igel(o, lang):
    # Frühling: grüne Wiese, wacher Igel
    im = _bg_grad((110, 194, 238), (186, 232, 188))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 446, W, H], fill=(78, 168, 86))
    d.ellipse([274, 128, 326, 180], fill=(255, 234, 110))
    _draw_igel(d, 174 + int(o * 4), 416, _pose(o, 3, 2.5), curled=False)
    return im, (180, 410)


def _heil_katze(o, lang):
    im = _bg_grad((58, 42, 74), (104, 72, 92))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([42, 410, 318, 496], radius=24, fill=(142, 74, 118), outline=(74, 34, 62), width=4)
    _draw_katze(d, 176, 396, _pose(o, 3, 2.2), purr=True)
    return im, (190, 380)


def _heil_giraffe(o, lang):
    im = _bg_grad((244, 168, 86), (252, 222, 146))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 466, W, H], fill=(186, 148, 72))
    d.ellipse([198, 486, 356, 546], fill=(64, 156, 208), outline=(42, 108, 148), width=3)
    # Giraffe hebt Kopf wieder sicher hoch
    bend = max(0.0, 1.0 - ease(o / 4.0))
    _draw_giraffe(d, 124, 368, _pose(o, 3, 1.8), bend=bend)
    return im, (160, 320)


# ---------------- SCHNITT-AUSSCHNITT INNEN (section) ----------------
def _sec_chamaeleon(s, t, st):
    im = _tissue_bg((26, 46, 42), (48, 92, 76), (20, 32, 34), seed=41)
    d = ImageDraw.Draw(im)
    # Zungenbein (Knochenstab in der Mitte)
    d.rounded_rectangle([42, 314, 186, 346], radius=10, fill=(232, 224, 198), outline=(126, 116, 94), width=3)
    load = ease((s - st['zunge_laden']) / 3.0) if 'zunge_laden' in st and s >= st['zunge_laden'] else 0.0
    coil = ease((s - st['kollagen_feder']) / 2.5) if 'kollagen_feder' in st and s >= st['kollagen_feder'] else 0.0
    shot = ease((s - st['zunge_schuss']) / 2.2) if 'zunge_schuss' in st and s >= st['zunge_schuss'] else 0.0
    glue = ease((s - st['klebeschleim']) / 2.5) if 'klebeschleim' in st and s >= st['klebeschleim'] else 0.0
    back = ease((s - st['zunge_zurueck']) / 3.0) if 'zunge_zurueck' in st and s >= st['zunge_zurueck'] else 0.0
    # Elastische Kollagen-Spirale um das Zungenbein
    x_shift = int(shot * (1.0 - back * 0.72) * 124)
    col_c = (255, 226, 90) if coil > 0.2 else (196, 174, 128)
    for k in range(8):
        cx = 64 + k * (14 - int(load * 4)) + x_shift // 3
        cy = 330 + int(math.sin(t * 9 + k) * (3 + coil * 4))
        d.ellipse([cx - 6, cy - 28, cx + 6, cy + 28], outline=col_c, width=3)
    # Ringmuskel (Beschleuniger)
    mx0 = 58 + x_shift // 2
    d.rounded_rectangle([mx0, 276, mx0 + 116 - int(load * 16), 384], radius=18,
                        outline=(226, 92, 114), width=6)
    # Zungenspitze mit Mulde + Klebeschleim
    tip_x = 196 + x_shift
    d.line([164, 330, tip_x, 330], fill=(232, 92, 122), width=22)
    d.ellipse([tip_x - 16, 304, tip_x + 22, 356], fill=(248, 126, 152), outline=(146, 36, 62), width=3)
    if glue > 0.05:
        for g in range(7):
            gy = 308 + g * 7 + int(math.sin(t * 8 + g) * 2)
            d.ellipse([tip_x + 12, gy - 4, tip_x + 24 + int(glue * 8), gy + 4], fill=(168, 242, 210))
    # Beute (Fliege) rechts, klebt ab klebeschleim an der Spitze
    bx = (tip_x + 28) if glue > 0.3 else 318
    by = 330 + int(math.sin(t * 11) * (2 if glue > 0.3 else 8))
    d.ellipse([bx - 12, by - 9, bx + 12, by + 9], fill=(32, 34, 42), outline=(220, 232, 246), width=2)
    if shot > 0.1 and back < 0.2:
        _arrow(d, 112, 244, 268, 244, (255, 226, 90), w=5)
    return im


def _sec_oktopus(s, t, st):
    im = _tissue_bg((26, 34, 68), (54, 66, 118), (18, 22, 46), seed=51)
    d = ImageDraw.Draw(im)
    scan = ease((s - st['auge_scan']) / 2.5) if 'auge_scan' in st and s >= st['auge_scan'] else 0.0
    musc = ease((s - st['radialmuskel']) / 2.5) if 'radialmuskel' in st and s >= st['radialmuskel'] else 0.0
    chro = ease((s - st['chromatophoren']) / 3.0) if 'chromatophoren' in st and s >= st['chromatophoren'] else 0.0
    irid = ease((s - st['iridophoren']) / 2.5) if 'iridophoren' in st and s >= st['iridophoren'] else 0.0
    papi = ease((s - st['papillen']) / 2.8) if 'papillen' in st and s >= st['papillen'] else 0.0
    # Hautoberfläche oben (wölbt sich bei Papillen)
    pts = []
    for x in range(0, W + 12, 12):
        bump = math.sin(x * 0.08) ** 2 * 36 * papi
        pts.append((x, int(196 - bump + math.sin(t * 4 + x * 0.03) * 2)))
    d.polygon(pts + [(W, 470), (0, 470)], fill=(124, 86, 112))
    d.line(pts, fill=(224, 186, 212), width=4)
    # Iridophoren-Spiegelschicht unten
    for i in range(9):
        ix = 22 + i * 38
        glow = int(80 + 120 * irid * (0.6 + 0.4 * math.sin(t * 7 + i)))
        d.rectangle([ix, 412, ix + 28, 434], fill=(48, glow, min(255, glow + 40)), outline=(180, 240, 255))
    # 3 große Chromatophoren mit Radialmuskeln
    specs = [(92, 294, (238, 192, 58)), (180, 314, (214, 68, 62)), (268, 294, (118, 72, 56))]
    for idx, (cx, cy, col) in enumerate(specs):
        rad = int(12 + 30 * chro + math.sin(t * 6 + idx) * 2)
        # 12 Radialmuskeln ziehen nach außen
        for m in range(12):
            ang = m * (2 * math.pi / 12)
            x1 = cx + math.cos(ang) * (rad + 24)
            y1 = cy + math.sin(ang) * (rad + 24)
            mc = (255, 226, 90) if musc > 0.2 else (176, 124, 144)
            d.line([cx, cy, x1, y1], fill=mc, width=3)
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=col, outline=(42, 20, 28), width=3)
    # Nervenimpulse von unten links
    if scan > 0.05:
        for k in range(5):
            py = int(496 - ((t * 140 + k * 48) % 180))
            px = 92 + k * 44
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(120, 246, 255))
    return im


def _sec_kolibri(s, t, st):
    im = _tissue_bg((22, 54, 68), (40, 96, 108), (18, 34, 48), seed=61)
    d = ImageDraw.Draw(im)
    mus = ease((s - st['brustmuskel']) / 2.5) if 'brustmuskel' in st and s >= st['brustmuskel'] else 0.0
    ab = ease((s - st['abschlag']) / 2.5) if 'abschlag' in st and s >= st['abschlag'] else 0.0
    dr = ease((s - st['fluegel_dreh']) / 2.5) if 'fluegel_dreh' in st and s >= st['fluegel_dreh'] else 0.0
    auf = ease((s - st['aufschlag']) / 2.5) if 'aufschlag' in st and s >= st['aufschlag'] else 0.0
    schw = ease((s - st['schwebeflug']) / 2.5) if 'schwebeflug' in st and s >= st['schwebeflug'] else 0.0
    # Brustkorb + große Brustmuskeln im Querschnitt
    beat = math.sin(t * (14 if schw > 0.2 else 7))
    d.ellipse([108, 256, 252, 434], fill=(186, 62, 78), outline=(92, 24, 34), width=4)
    # Brustbein (Kiel) + Muskelfasern
    d.rectangle([174, 278, 186, 418], fill=(238, 230, 206))
    for side in (-1, 1):
        mw = int(48 + mus * 10 * beat)
        d.ellipse([180 + side * 6 - (mw if side < 0 else 0), 296,
                   180 + side * 6 + (mw if side > 0 else 0), 406],
                  fill=(224, 88, 102), outline=(128, 38, 48), width=2)
    # Flügel-Querschnitt oben in Achterbahn
    ang = t * (10.0 if schw > 0.2 else 5.0)
    wx = 180 + int(math.sin(ang) * 110)
    wy = 216 + int(math.sin(ang * 2) * 32)
    for k in range(28):
        a = k * (2 * math.pi / 28)
        px = 180 + int(math.sin(a) * 110)
        py = 216 + int(math.sin(a * 2) * 32)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 226, 90))
    # Flügel-Profil (dreht sich bei fluegel_dreh)
    tilt = 16 if (dr > 0.2 and math.cos(ang) < 0) else -16
    d.line([wx - 28, wy - tilt, wx + 28, wy + tilt], fill=(116, 242, 214), width=10)
    # Auftriebspfeile nach oben
    if ab > 0.1 or auf > 0.1:
        for ax in (94, 180, 266):
            ay = 524 - int(((t * 90 + ax) % 70))
            _arrow(d, ax, ay, ax, ay - 36, (130, 236, 255), w=4)
    return im


def _sec_igel(s, t, st):
    im = _tissue_bg((24, 34, 62), (46, 68, 108), (18, 24, 46), seed=71)
    d = ImageDraw.Draw(im)
    kalt = ease((s - st['kaelte_signal']) / 2.5) if 'kaelte_signal' in st and s >= st['kaelte_signal'] else 0.0
    temp = ease((s - st['temperatur_tief']) / 3.0) if 'temperatur_tief' in st and s >= st['temperatur_tief'] else 0.0
    herz = ease((s - st['herz_langsam']) / 2.5) if 'herz_langsam' in st and s >= st['herz_langsam'] else 0.0
    fett = ease((s - st['fett_reserve']) / 2.8) if 'fett_reserve' in st and s >= st['fett_reserve'] else 0.0
    wach = ease((s - st['aufwachen']) / 3.0) if 'aufwachen' in st and s >= st['aufwachen'] else 0.0
    # Körper-Querschnitt
    cold_k = max(0.0, temp - wach)
    body_c = (int(166 * (1 - cold_k) + 78 * cold_k),
              int(92 * (1 - cold_k) + 128 * cold_k),
              int(88 * (1 - cold_k) + 194 * cold_k))
    d.ellipse([48, 194, 312, 466], fill=body_c, outline=(218, 232, 248), width=4)
    # Fettschicht rundherum (braunes/gelbes Fett)
    if fett > 0.05 or wach > 0.05:
        fc = (255, 168, 62) if wach > 0.2 else (238, 206, 98)
        for k in range(14):
            ang = k * (2 * math.pi / 14)
            fx = 180 + math.cos(ang) * 102
            fy = 330 + math.sin(ang) * 102
            r = 12 + int(math.sin(t * 5 + k) * 2)
            d.ellipse([fx - r, fy - r, fx + r, fy + r], fill=fc, outline=(140, 96, 36), width=2)
    # Herz in der Mitte (schlägt schnell -> sehr langsam -> wieder schneller)
    rate = 10.0 - 7.5 * max(0.0, herz - wach)
    hb = 1.0 + 0.14 * max(0.0, math.sin(t * rate))
    hr = int(34 * hb)
    d.ellipse([180 - hr, 330 - hr, 180 + hr, 330 + hr], fill=(226, 56, 74), outline=(112, 18, 30), width=3)
    # Thermometer links (35 C -> 6 C -> 35 C)
    deg = int(35 - 29 * cold_k)
    d.rounded_rectangle([20, 224, 42, 412], radius=8, fill=(28, 34, 46), outline=(220, 230, 242), width=2)
    fill_h = int(20 + (deg / 35.0) * 150)
    tcol = (242, 82, 72) if deg > 20 else (94, 198, 248)
    d.rectangle([25, 404 - fill_h, 37, 404], fill=tcol)
    text(d, f'{deg}C', 14, 422, 1, tcol)
    # Kälte-Signal oben
    if kalt > 0.1 and wach < 0.3:
        for k in range(5):
            sx = 100 + k * 40
            sy = 162 + int(math.sin(t * 5 + k) * 6)
            d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(150, 226, 255))
    return im


def _sec_katze(s, t, st):
    im = _tissue_bg((46, 28, 56), (92, 54, 96), (28, 18, 38), seed=81)
    d = ImageDraw.Draw(im)
    luft = ease((s - st['luftstrom']) / 2.2) if 'luftstrom' in st and s >= st['luftstrom'] else 0.0
    stimm = ease((s - st['stimmlippen']) / 2.2) if 'stimmlippen' in st and s >= st['stimmlippen'] else 0.0
    polst = ease((s - st['gewebe_polster']) / 2.5) if 'gewebe_polster' in st and s >= st['gewebe_polster'] else 0.0
    schw = ease((s - st['schwingung']) / 2.5) if 'schwingung' in st and s >= st['schwingung'] else 0.0
    welle = ease((s - st['schnurr_welle']) / 2.5) if 'schnurr_welle' in st and s >= st['schnurr_welle'] else 0.0
    # Luftröhre senkrecht
    d.rectangle([108, 156, 252, 512], fill=(64, 34, 68), outline=(196, 134, 178), width=4)
    # Luftstrom-Teilchen (ein und aus!)
    direction = 1 if math.sin(t * 2.2) >= 0 else -1
    if luft > 0.05:
        for k in range(10):
            py = int(170 + ((t * 110 * direction + k * 34) % 320))
            px = 148 + (k % 3) * 32
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(148, 228, 255))
    # Stimmlippen links & rechts
    gap = int(34 - 22 * stimm + (math.sin(t * 36) * 8 * schw))
    d.polygon([(112, 290), (180 - gap, 326), (112, 362)], fill=(236, 118, 146), outline=(138, 46, 72))
    d.polygon([(248, 290), (180 + gap, 326), (248, 362)], fill=(236, 118, 146), outline=(138, 46, 72))
    # 4mm Bindegewebs-Polster in den Stimmlippen
    if polst > 0.05:
        pr = int(10 * polst)
        d.ellipse([180 - gap - pr - 6, 326 - pr, 180 - gap + pr - 6, 326 + pr], fill=(255, 226, 90), outline=(156, 108, 24), width=2)
        d.ellipse([180 + gap - pr + 6, 326 - pr, 180 + gap + pr + 6, 326 + pr], fill=(255, 226, 90), outline=(156, 108, 24), width=2)
    # Schnurr-Wellen (20-30 Hz) nach außen
    if welle > 0.05:
        for k in range(4):
            r = 46 + int(((t * 120 + k * 38) % 150))
            d.ellipse([180 - r, 326 - r, 180 + r, 326 + r], outline=(255, 226, 90), width=2)
    return im


def _sec_giraffe(s, t, st):
    im = _tissue_bg((48, 32, 24), (96, 62, 42), (30, 18, 16), seed=91)
    d = ImageDraw.Draw(im)
    herz = ease((s - st['starkes_herz']) / 2.2) if 'starkes_herz' in st and s >= st['starkes_herz'] else 0.0
    senk = ease((s - st['kopf_senken']) / 2.5) if 'kopf_senken' in st and s >= st['kopf_senken'] else 0.0
    vene = ease((s - st['venen_speicher']) / 2.8) if 'venen_speicher' in st and s >= st['venen_speicher'] else 0.0
    sink = ease((s - st['druck_sinkt']) / 2.5) if 'druck_sinkt' in st and s >= st['druck_sinkt'] else 0.0
    hirn = ease((s - st['hirn_schutz']) / 2.5) if 'hirn_schutz' in st and s >= st['hirn_schutz'] else 0.0
    # Links: rote Halsschlagader (Arterie), Rechts: blaue Halsvene (dehnt sich bei venenspeicher)
    d.rectangle([108, 176, 148, 496], fill=(168, 34, 48), outline=(236, 96, 108), width=3)
    vw = int(34 + 34 * vene)
    d.rectangle([226 - vw // 2, 176, 226 + vw // 2, 496], fill=(42, 86, 164), outline=(126, 184, 248), width=3)
    # Herz unten links (pumpt stark)
    hb = 1.0 + 0.12 * max(0.0, math.sin(t * 9.0))
    hr = int(34 * hb)
    d.ellipse([128 - hr, 496 - hr, 128 + hr, 496 + hr], fill=(224, 46, 66), outline=(112, 18, 28), width=4)
    # Gehirn oben (geschützte feine Arterien)
    d.ellipse([108, 124, 252, 198], fill=(228, 162, 176), outline=(138, 76, 92), width=3)
    if hirn > 0.1:
        for bx in (142, 180, 218):
            d.ellipse([bx - 10, 152, bx + 10, 172], outline=(255, 226, 90), width=3)
    # Blutkörperchen fließen in der Arterie hoch und sammeln sich in der Vene
    spd = 130 * (1.0 - 0.35 * sink)
    for k in range(9):
        ay = int(470 - ((t * spd + k * 34) % 280))
        d.ellipse([122, ay - 5, 134, ay + 5], fill=(255, 118, 128))
    for k in range(10 if vene > 0.2 else 5):
        vy = int(200 + ((t * (25 if vene > 0.2 else 90) + k * 28) % 270))
        vx = 226 + int(math.sin(k * 2.1 + t * 2) * (vw // 3))
        d.ellipse([vx - 5, vy - 5, vx + 5, vy + 5], fill=(138, 206, 255))
    # Druckanzeige am Herzen (200 -> 130 mmHg)
    mmhg = int(200 - 70 * sink) if herz > 0.1 else 200
    text(d, f'{mmhg}', 32, 480, 2, (255, 226, 90) if sink > 0.2 else (245, 245, 240))
    text(d, 'MMHG', 30, 498, 1, (220, 220, 220))
    if senk > 0.1:
        _arrow(d, 316, 210, 316, 330, (255, 226, 90), w=4)
    return im


def section(s, t, st, lang='de', art=None):
    fn = {
        'chamaeleon': _sec_chamaeleon,
        'oktopus': _sec_oktopus,
        'kolibri': _sec_kolibri,
        'igel': _sec_igel,
        'katze': _sec_katze,
        'giraffe': _sec_giraffe,
    }[art]
    return fn(s, t, st)


# ---------------- Klänge (SFX) ----------------
def _sfx_charge(s, T, a, n):
    for k in range(n):
        pop(s, T(a + k), 360 + k * 90, 0.14)


def _sfx_shoot(s, T, a, n):
    whoosh(s, T(a), 0.55, 0.2)
    boom(s, T(a + 0.5), 0.65)


def _sfx_stick(s, T, a, n):
    splat(s, T(a), 0.45)
    for k in range(1, n):
        gulp(s, T(a + k), 0.14)


def _sfx_zip(s, T, a, n):
    for k in range(n):
        zip_(s, T(a + k), 0.16)


def _sfx_spark(s, T, a, n):
    for k in range(n * 2):
        zap(s, T(a + k / 2), 0.14)


def _sfx_pop_fast(s, T, a, n):
    for k in range(n * 2):
        pop(s, T(a + k / 2), 520 + (k % 4) * 110, 0.13)


def _sfx_chime(s, T, a, n):
    for k in range(n):
        chime(s, T(a + k), 0.1, 74 + (k % 4) * 4)


def _sfx_wing(s, T, a, n):
    buzz(s, T(a), T(a + n) - T(a), 0.14, 165)
    for k in range(n):
        whoosh(s, T(a + k), 0.2, 0.14)


def _sfx_heart(s, T, a, n):
    for k in range(0, n, 2):
        thud(s, T(a + k), 0.34)
        thud(s, T(a + k + 0.4), 0.22)


def _sfx_purr(s, T, a, n):
    buzz(s, T(a), T(a + n) - T(a), 0.16, 95)


def _sfx_chill(s, T, a, n):
    sizzle(s, T(a), T(a + n) - T(a), 0.12)
    for k in range(n):
        chime(s, T(a + k), 0.08, 86 - (k % 3) * 4)


def intro_sfx(s, T, art):
    if art == 'chamaeleon':
        B.buzz(s, T(0), T(8) - T(0), 0.08, 280)
        B.whoosh(s, T(8), 0.5)
        B.boom(s, T(12), 0.8)
    elif art == 'oktopus':
        for k in range(0, 8, 2):
            B.gulp(s, T(k), 0.16)
        B.pop(s, T(8), 520, 0.28)
        B.boom(s, T(12), 0.65)
    elif art == 'kolibri':
        B.buzz(s, T(0), T(12) - T(0), 0.13, 180)
        B.boom(s, T(12), 0.6)
    elif art == 'igel':
        B.sizzle(s, T(0), T(12) - T(0), 0.09)
        B.thud(s, T(8), 0.3)
        B.boom(s, T(12), 0.6)
    elif art == 'katze':
        B.buzz(s, T(4), T(12) - T(4), 0.14, 95)
        B.boom(s, T(12), 0.55)
    else:  # giraffe
        for k in range(0, 8, 2):
            B.thud(s, T(k), 0.26)
        B.whoosh(s, T(8), 0.35)
        B.boom(s, T(12), 0.7)


# ---------------- Registry ----------------
SZENEN = {
    'chamaeleon': _szene_chamaeleon,
    'oktopus': _szene_oktopus,
    'kolibri': _szene_kolibri,
    'igel': _szene_igel,
    'katze': _szene_katze,
    'giraffe': _szene_giraffe,
}
NAH = {
    'chamaeleon': _nah_chamaeleon,
    'oktopus': _nah_oktopus,
    'kolibri': _nah_kolibri,
    'igel': _nah_igel,
    'katze': _nah_katze,
    'giraffe': _nah_giraffe,
}
HEIL = {
    'chamaeleon': _heil_chamaeleon,
    'oktopus': _heil_oktopus,
    'kolibri': _heil_kolibri,
    'igel': _heil_igel,
    'katze': _heil_katze,
    'giraffe': _heil_giraffe,
}

# Label: (Ziel x, Ziel y, Text x, Text y), gleiche Struktur wie haut.EREIGNISSE
EREIGNISSE = {
    # Chamäleon
    'zunge_laden': dict(tier='chamaeleon', label=(120, 310, 36, 120), zc=(160, 320), sfx=_sfx_charge, braucht=()),
    'kollagen_feder': dict(tier='chamaeleon', label=(140, 326, 46, 120), zc=(170, 326), sfx=_sfx_spark, braucht=('zunge_laden',)),
    'zunge_schuss': dict(tier='chamaeleon', label=(250, 326, 120, 120), zc=(220, 326), sfx=_sfx_shoot, braucht=('kollagen_feder',)),
    'klebeschleim': dict(tier='chamaeleon', label=(304, 328, 120, 120), zc=(250, 328), sfx=_sfx_stick, braucht=('zunge_schuss',)),
    'zunge_zurueck': dict(tier='chamaeleon', label=(210, 326, 60, 120), zc=(190, 326), sfx=_sfx_zip, braucht=('klebeschleim',)),
    # Oktopus
    'auge_scan': dict(tier='oktopus', label=(160, 440, 40, 120), zc=(180, 340), sfx=_sfx_spark, braucht=()),
    'radialmuskel': dict(tier='oktopus', label=(180, 314, 40, 120), zc=(180, 314), sfx=_sfx_charge, braucht=('auge_scan',)),
    'chromatophoren': dict(tier='oktopus', label=(180, 314, 40, 120), zc=(180, 314), sfx=_sfx_pop_fast, braucht=('radialmuskel',)),
    'iridophoren': dict(tier='oktopus', label=(180, 422, 60, 120), zc=(180, 380), sfx=_sfx_chime, braucht=('chromatophoren',)),
    'papillen': dict(tier='oktopus', label=(180, 184, 60, 120), zc=(180, 260), sfx=_sfx_pop_fast, braucht=('chromatophoren',)),
    # Kolibri
    'brustmuskel': dict(tier='kolibri', label=(180, 350, 40, 120), zc=(180, 340), sfx=_sfx_charge, braucht=()),
    'abschlag': dict(tier='kolibri', label=(180, 224, 50, 120), zc=(180, 260), sfx=_sfx_wing, braucht=('brustmuskel',)),
    'fluegel_dreh': dict(tier='kolibri', label=(180, 216, 40, 120), zc=(180, 240), sfx=_sfx_zip, braucht=('abschlag',)),
    'aufschlag': dict(tier='kolibri', label=(180, 224, 50, 120), zc=(180, 260), sfx=_sfx_wing, braucht=('fluegel_dreh',)),
    'schwebeflug': dict(tier='kolibri', label=(180, 290, 50, 120), zc=(180, 290), sfx=_sfx_chime, braucht=('aufschlag',)),
    # Igel
    'kaelte_signal': dict(tier='igel', label=(180, 172, 40, 110), zc=(180, 260), sfx=_sfx_chill, braucht=()),
    'temperatur_tief': dict(tier='igel', label=(34, 340, 70, 120), zc=(160, 330), sfx=_sfx_chill, braucht=('kaelte_signal',)),
    'herz_langsam': dict(tier='igel', label=(180, 330, 50, 120), zc=(180, 330), sfx=_sfx_heart, braucht=('temperatur_tief',)),
    'fett_reserve': dict(tier='igel', label=(270, 300, 60, 120), zc=(190, 330), sfx=_sfx_pop_fast, braucht=('herz_langsam',)),
    'aufwachen': dict(tier='igel', label=(180, 330, 60, 120), zc=(180, 330), sfx=_sfx_chime, braucht=('fett_reserve',)),
    # Katze
    'luftstrom': dict(tier='katze', label=(180, 240, 40, 120), zc=(180, 310), sfx=_sfx_wing, braucht=()),
    'stimmlippen': dict(tier='katze', label=(156, 326, 40, 120), zc=(180, 326), sfx=_sfx_charge, braucht=('luftstrom',)),
    'gewebe_polster': dict(tier='katze', label=(166, 326, 40, 120), zc=(180, 326), sfx=_sfx_pop_fast, braucht=('stimmlippen',)),
    'schwingung': dict(tier='katze', label=(180, 326, 40, 120), zc=(180, 326), sfx=_sfx_purr, braucht=('gewebe_polster',)),
    'schnurr_welle': dict(tier='katze', label=(240, 326, 40, 120), zc=(180, 326), sfx=_sfx_chime, braucht=('schwingung',)),
    # Giraffe
    'starkes_herz': dict(tier='giraffe', label=(128, 490, 40, 120), zc=(160, 420), sfx=_sfx_heart, braucht=()),
    'kopf_senken': dict(tier='giraffe', label=(300, 270, 60, 120), zc=(180, 310), sfx=_sfx_zip, braucht=('starkes_herz',)),
    'venen_speicher': dict(tier='giraffe', label=(226, 320, 60, 120), zc=(200, 330), sfx=_sfx_charge, braucht=('kopf_senken',)),
    'druck_sinkt': dict(tier='giraffe', label=(128, 460, 40, 120), zc=(160, 380), sfx=_sfx_heart, braucht=('venen_speicher',)),
    'hirn_schutz': dict(tier='giraffe', label=(180, 162, 50, 110), zc=(180, 220), sfx=_sfx_chime, braucht=('druck_sinkt',)),
}
