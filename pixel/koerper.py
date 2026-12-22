"""Körper-Baukasten (Stufe C): ein neues Körper-Thema braucht nur noch ein Skript, keinen neuen Code.

Bis 22.12.2026 hatte jedes Thema eigene Ereignisse in haut.py oder tier.py. Darum gab es nur neun Skripte, bei drei Videos
am Tag war Pixelkörper nach drei Tagen leer. Jetzt sagt das Skript `"bühne": "koerper"` und wählt aus:

  intro   die Lage draußen (LAGEN): laufen, winter, essen, schlafen, schreck, pollen, musik, bad, muede, hitze, lesen, krank
  innen   das Körperteil im Querschnitt (INNEN): kopf, rumpf, haut, muskel, auge, ohr, ader, synapse
  ding    was die Person in der Hand hat oder was kommt (DINGE), optional
  wo      Stelle der Nahaufnahme (kopf, stirn, mund, nase, auge, ohr, brust, bauch, arm, bein), sonst passend zu innen
  effekt  was in der Nahaufnahme und an der Person passiert (EFFEKTE), sonst passend zur Lage

Das Innenleben (Teile, Teilchen, Leitungen, die fünf Ereignisse zeigen/fluss/bewegen/wandeln/zuenden) ist dasselbe wie im
Schnitt-Baukasten (schnitt.py). Vorlage-Teile je Körperteil stehen unten in INNEN, das Skript kann sie ändern und ergänzen.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from pixel import basis as B
from pixel import haut, leute, schnitt
from pixel.basis import W, H, PAL, SKIN, FXX, FYY, draw_group, ease, tiles, text
from pixel.leute import GROUND, L_SH, L_TH, joints, draw_person, lerp

EREIGNISSE = schnitt.EREIGNISSE
section, teile_von, ereignis_info = schnitt.section, schnitt.teile_von, schnitt.ereignis_info
DUNKEL = (40, 22, 26)
HELL = (255, 236, 120)


# ---------------- zusätzliche Formen für das Innenleben ----------------
def _gehirn(d, t, x, y, w, h, col, rand, hell, s):
    d.ellipse([x - w * 0.42, y + h * 0.1, x - w * 0.08, y + h * 0.56], fill=rand)                  # Kleinhirn
    d.ellipse([x - w * 0.40, y + h * 0.13, x - w * 0.10, y + h * 0.52], fill=lerp(col, rand, 0.35))
    for k in range(4):
        yy = y + h * (0.2 + k * 0.08)
        d.line([x - w * 0.37, yy, x - w * 0.13, yy + 3], fill=rand, width=1)
    kugeln = ((-0.28, -0.02, 0.24), (-0.14, -0.2, 0.26), (0.08, -0.24, 0.27), (0.27, -0.1, 0.24), (0.3, 0.1, 0.19), (0.05, 0.08, 0.28), (-0.2, 0.08, 0.2))
    for g in (3, 0):
        for kx, ky, r in kugeln:
            rx, ry = r * w * 0.92 + g, r * h * 1.12 + g
            d.ellipse([x + kx * w - rx, y + ky * h - ry, x + kx * w + rx, y + ky * h + ry], fill=rand if g else col)
    for kx, ky, r in kugeln:                                                                      # Windungen
        rx, ry = r * w * 0.62, r * h * 0.72
        cx, cy = x + kx * w, y + ky * h
        d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 200, 20, fill=rand, width=2)
        d.arc([cx - rx * 0.9, cy - ry * 0.8 + 3, cx + rx * 0.9, cy + ry + 3], 205, 330, fill=hell, width=1)


def _herz(d, t, x, y, w, h, col, rand, hell, s):
    for dx, f, l in ((-0.14, (214, 64, 58), 0.5), (0.06, (78, 120, 214), 0.42), (0.2, (214, 64, 58), 0.34)):   # Gefäße
        d.rounded_rectangle([x + dx * w - w * 0.09, y - h * (0.32 + l * 0.6), x + dx * w + w * 0.09, y - h * 0.1], radius=4, fill=f, outline=rand, width=2)
    for g in (3, 0):
        f = rand if g else col
        d.ellipse([x - w * 0.5 - g, y - h * 0.38 - g, x + w * 0.08 + g, y + h * 0.18 + g], fill=f)
        d.ellipse([x - w * 0.08 - g, y - h * 0.38 - g, x + w * 0.5 + g, y + h * 0.18 + g], fill=f)
        d.polygon([(x - w * 0.47 - g, y), (x + w * 0.47 + g, y), (x + w * 0.05, y + h * 0.5 + g * 1.5)], fill=f)
    d.ellipse([x - w * 0.36, y - h * 0.26, x - w * 0.14, y - h * 0.08], fill=hell)
    d.line([x + w * 0.02, y - h * 0.2, x + w * 0.1, y + h * 0.1, x - w * 0.02, y + h * 0.3], fill=rand, width=2)


def _lunge(d, t, x, y, w, h, col, rand, hell, s):
    m = -1 if t.get('spiegel') else 1
    pts = [(0.28, -0.5), (0.05, -0.46), (-0.28, -0.2), (-0.46, 0.18), (-0.5, 0.48), (-0.1, 0.42), (0.3, 0.5), (0.42, 0.2), (0.44, -0.2)]
    pts = _glatt([(x + m * a * w, y + b * h) for a, b in pts], 2)
    d.polygon(pts, fill=col, outline=rand)
    d.line(pts + [pts[0]], fill=rand, width=3)
    for b0, b1 in ((-0.24, -0.06), (-0.04, 0.16), (0.14, 0.34)):                                  # Bronchien
        d.line([x + m * 0.36 * w, y - 0.18 * h, x + m * 0.16 * w, y + b0 * h, x - m * 0.22 * w, y + b1 * h], fill=hell, width=3)
        d.ellipse([x - m * 0.22 * w - 4, y + b1 * h - 4, x - m * 0.22 * w + 4, y + b1 * h + 4], fill=hell)


def _magen(d, t, x, y, w, h, col, rand, hell, s):
    pts = _glatt([(x + a * w, y + b * h) for a, b in ((-0.1, -0.5), (0.06, -0.48), (0.12, -0.3), (0.36, -0.42), (0.5, -0.12), (0.44, 0.24),
                                                      (0.14, 0.46), (-0.2, 0.42), (-0.5, 0.3), (-0.46, 0.14), (-0.2, 0.14), (-0.06, -0.06))], 2)
    d.polygon(pts, fill=col)
    d.line(pts + [pts[0]], fill=rand, width=3)
    d.line([x + w * 0.18, y - h * 0.16, x + w * 0.3, y + h * 0.04, x + w * 0.12, y + h * 0.28], fill=rand, width=2)
    d.line([x + w * 0.3, y - h * 0.28, x + w * 0.4, y - h * 0.1], fill=hell, width=3)


def _darm(d, t, x, y, w, h, col, rand, hell, s):
    n = max(3, int(h / 26))
    st = h / n
    pts = []
    for k in range(n):
        yy = y - h / 2 + st * (k + 0.5)
        a, b = x - w / 2 + st / 2, x + w / 2 - st / 2
        pts += [(a, yy), (b, yy)] if k % 2 == 0 else [(b, yy), (a, yy)]
    wob = [(px + math.sin(s * 2 + i) * 1.5, py) for i, (px, py) in enumerate(pts)]
    for wdt, c in ((int(st * 0.95), rand), (int(st * 0.95) - 5, col)):
        d.line(wob, fill=c, width=max(3, wdt), joint='curve')
        r = max(1.5, wdt / 2)
        for px, py in wob:
            d.ellipse([px - r, py - r, px + r, py + r], fill=c)
    for i in range(0, len(wob) - 1, 2):
        (ax, ay), (bx, by) = wob[i], wob[i + 1]
        lo, hi = min(ax, bx), max(ax, bx)
        d.line([lo + 4, ay - st * 0.22, hi - 4, by - st * 0.22], fill=hell, width=2)
        for q in range(int(lo) + 14, int(hi), 18):
            d.line([q, ay - st * 0.3, q + 2, ay + st * 0.3], fill=rand, width=1)


def _leber(d, t, x, y, w, h, col, rand, hell, s):
    pts = _glatt([(x + a * w, y + b * h) for a, b in ((-0.5, -0.1), (-0.36, -0.44), (0.1, -0.46), (0.5, -0.3), (0.44, -0.08), (0.06, 0.12), (-0.24, 0.48), (-0.46, 0.4))], 2)
    d.polygon(pts, fill=col)
    d.line(pts + [pts[0]], fill=rand, width=3)
    d.line([x + w * 0.02, y - h * 0.42, x - w * 0.06, y + h * 0.18], fill=rand, width=2)
    d.line([x - w * 0.34, y - h * 0.28, x - w * 0.12, y - h * 0.32], fill=hell, width=3)


def _augapfel(d, t, x, y, w, h, col, rand, hell, s):
    d.ellipse([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=(246, 246, 240), outline=rand, width=3)
    d.ellipse([x + w * 0.12, y - h * 0.3, x + w * 0.5, y + h * 0.3], fill=col, outline=rand, width=2)
    d.ellipse([x + w * 0.28, y - h * 0.14, x + w * 0.48, y + h * 0.14], fill=(20, 18, 24))
    d.line([x - w * 0.36, y + 2, x - w * 0.1, y - 3], fill=(230, 120, 120), width=1)


def _muskel(d, t, x, y, w, h, col, rand, hell, s):
    quer = w >= h
    pts = []
    for k in range(13):
        a = k / 12
        b = 0.18 + 0.82 * math.sin(math.pi * a) ** 0.7
        pts.append((a - 0.5, -b / 2))
    pts += [(a, -b) for a, b in reversed(pts)]
    P = [(x + a * w, y + b * h) if quer else (x + b * w, y + a * h) for a, b in pts]
    d.polygon(P, fill=col)
    for k in range(1, 6):                                                                        # Fasern
        f = k / 6 - 0.5
        lin = []
        for q in range(9):
            a = q / 8
            b = (0.18 + 0.82 * math.sin(math.pi * a) ** 0.7) * f
            lin.append((x + (a - 0.5) * w, y + b * h) if quer else (x + b * w, y + (a - 0.5) * h))
        d.line(lin, fill=hell if k % 2 else rand, width=2)
    d.line(P + [P[0]], fill=rand, width=3)


def _nerv(d, t, x, y, w, h, col, rand, hell, s):
    quer = w >= h
    L, r = (w, h * 0.32) if quer else (h, w * 0.32)

    def P(a, b):
        return (x + a, y + b) if quer else (x + b, y + a)
    kopf = -L / 2 + r * 1.3
    for wdt, c in ((9, rand), (5, col)):
        d.line([P(kopf, 0), P(L / 2 - 10, 0)], fill=c, width=wdt)
        for k in range(7):
            a = math.pi * (0.35 + k * 0.215)
            d.line([P(kopf, 0), P(kopf + math.cos(a) * r * 1.9, math.sin(a) * r * 1.9)], fill=c, width=max(2, wdt - 3))
        for b in (-0.5, 0, 0.5):
            d.line([P(L / 2 - 16, 0), P(L / 2, b * r * 2.4)], fill=c, width=max(2, wdt - 3))
    for k in range(int((L - r * 3) // 26)):                                                       # Hülle um die Faser
        a = kopf + r * 1.4 + k * 26
        (ax, ay), (bx, by) = P(a, -6), P(a + 18, 6)
        d.rounded_rectangle([min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)], radius=4, fill=hell, outline=rand, width=1)
    cx, cy = P(kopf, 0)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=rand, width=3)
    d.ellipse([cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35], fill=rand)


def _knochen(d, t, x, y, w, h, col, rand, hell, s):
    quer = w >= h
    L, r = (w, h) if quer else (h, w)
    for g in (3, 0):
        c = rand if g else col
        a, b = L / 2 - r * 0.34, r * 0.24
        if quer:
            d.rectangle([x - a, y - b - g, x + a, y + b + g], fill=c)
        else:
            d.rectangle([x - b - g, y - a, x + b + g, y + a], fill=c)
        for sa in (-1, 1):
            for sb in (-1, 1):
                q = r * 0.3 + g
                cx, cy = (x + sa * a, y + sb * r * 0.24) if quer else (x + sb * r * 0.24, y + sa * a)
                d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=c)
    d.line([x - L * 0.3, y - r * 0.1, x + L * 0.3, y - r * 0.1] if quer else [x - r * 0.1, y - L * 0.3, x - r * 0.1, y + L * 0.3], fill=hell, width=3)


def _haar(d, t, x, y, w, h, col, rand, hell, s):
    k = float(t.get('neigung', 0.5))
    pts = [(x - w * k * (1 - (1 - q / 8) ** 2) + math.sin(s * 2 + q / 3) * 0.6 * q, y + h / 2 - h * q / 8) for q in range(9)]
    d.ellipse([x - 9, y + h / 2 - 12, x + 9, y + h / 2 + 8], fill=lerp(col, (240, 180, 150), 0.5), outline=rand, width=2)
    d.line(pts, fill=rand, width=9, joint='curve')
    d.line(pts, fill=col, width=5, joint='curve')
    d.line([(px - 1, py) for px, py in pts], fill=hell, width=1)


def _tropfen(d, t, x, y, w, h, col, rand, hell, s):
    for g in (3, 0):
        c = rand if g else col
        d.polygon([(x, y - h / 2 - g * 1.6), (x + w * 0.42 + g, y + h * 0.1), (x - w * 0.42 - g, y + h * 0.1)], fill=c)
        d.ellipse([x - w / 2 - g, y - h * 0.2 - g, x + w / 2 + g, y + h / 2 + g], fill=c)
    d.ellipse([x - w * 0.28, y + h * 0.02, x - w * 0.08, y + h * 0.22], fill=hell)


def _schnecke(d, t, x, y, w, h, col, rand, hell, s):
    pts = []
    for k in range(60):
        a = k / 59 * 2 * math.pi * 2.6 + math.pi
        r = 0.5 * (1 - k / 66)
        pts.append((x + math.cos(a) * r * w * 0.84, y + math.sin(a) * r * h * 0.84))
    dick = max(8, int(min(w, h) * 0.19))
    d.line(pts, fill=rand, width=dick + 4, joint='curve')
    d.line(pts, fill=col, width=dick, joint='curve')
    d.line(pts, fill=hell, width=2, joint='curve')


def _zahn(d, t, x, y, w, h, col, rand, hell, s):
    pts = _glatt([(x + a * w, y + b * h) for a, b in ((-0.5, -0.4), (-0.2, -0.5), (0, -0.4), (0.2, -0.5), (0.5, -0.4), (0.46, 0), (0.3, 0.5), (0.12, 0.46), (0, 0.1), (-0.12, 0.46), (-0.3, 0.5), (-0.46, 0))], 2)
    d.polygon(pts, fill=col)
    d.line(pts + [pts[0]], fill=rand, width=3)
    d.line([x - w * 0.34, y - h * 0.28, x - w * 0.3, y], fill=(255, 255, 255), width=4)


def _virus(d, t, x, y, w, h, col, rand, hell, s):
    r = min(w, h) * 0.34
    for k in range(10):
        a = k * math.pi / 5 + s * 0.7
        ex, ey = x + math.cos(a) * r * 1.42, y + math.sin(a) * r * 1.42
        d.line([x, y, ex, ey], fill=rand, width=3)
        d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=hell, outline=rand)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=rand, width=3)
    d.ellipse([x - r * 0.5, y - r * 0.5, x - r * 0.05, y - r * 0.1], fill=hell)
    d.ellipse([x + r * 0.1, y + r * 0.1, x + r * 0.5, y + r * 0.45], fill=rand)


def _band(d, t, x, y, w, h, col, rand, hell, s):
    """Schicht oder Wand quer durchs Bild, leicht wellig."""
    x0, x1 = x - w / 2, x + w / 2
    oben = [(q, y - h / 2 + math.sin(q / 23 + s * 1.2) * 2) for q in np.linspace(x0, x1, 24)]
    unten = [(q, y + h / 2 + math.sin(q / 27 - s) * 2) for q in np.linspace(x1, x0, 24)]
    d.polygon(oben + unten, fill=col)
    for q in range(int(x0) + 6, int(x1) - 4, 24):
        d.ellipse([q, y - h * 0.24, q + 14, y + h * 0.24], outline=rand, width=1)
        d.rectangle([q + 5, y - 2, q + 8, y + 1], fill=rand)
    d.line(oben, fill=hell, width=2)
    d.line(unten, fill=rand, width=3)


def _bogen(d, t, x, y, w, h, col, rand, hell, s):
    """Gewölbter Bogen (Zwerchfell, Augenlid): offen nach unten, mit "spiegel" nach oben."""
    m = -1 if t.get('spiegel') else 1
    pts = [(x - w / 2 + w * k / 16, y + m * h * (0.5 - math.sin(math.pi * k / 16))) for k in range(17)]
    d.line(pts, fill=rand, width=15, joint='curve')
    d.line(pts, fill=col, width=10, joint='curve')
    d.line([(a, b - 2) for a, b in pts], fill=hell, width=2, joint='curve')


def _blutzelle(d, t, x, y, w, h, col, rand, hell, s):
    d.ellipse([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=col, outline=rand, width=3)
    d.ellipse([x - w * 0.24, y - h * 0.2, x + w * 0.24, y + h * 0.2], fill=lerp(col, rand, 0.45))
    d.arc([x - w * 0.38, y - h * 0.38, x + w * 0.38, y + h * 0.38], 190, 270, fill=hell, width=3)


def _fresszelle(d, t, x, y, w, h, col, rand, hell, s):
    B.blob(d, x, y, min(w, h) / 2, s * 0.6, col, rand, hell, rand)


FORMEN = {'gehirn': _gehirn, 'herz': _herz, 'lunge': _lunge, 'magen': _magen, 'darm': _darm, 'leber': _leber, 'auge': _augapfel,
          'muskel': _muskel, 'nerv': _nerv, 'knochen': _knochen, 'haar': _haar, 'tropfen': _tropfen, 'schnecke': _schnecke,
          'zahn': _zahn, 'virus': _virus, 'band': _band, 'bogen': _bogen, 'blutzelle': _blutzelle, 'fresszelle': _fresszelle}
TEILCHEN = {
    'blut': ((222, 56, 60), (250, 130, 120), 'punkt'),
    'hormon': ((250, 120, 210), (255, 200, 240), 'punkt'),
    'botenstoff': ((120, 240, 170), (220, 255, 230), 'punkt'),
    'schall': ((150, 220, 255), (240, 250, 255), 'welle'),
    'duft': ((150, 226, 120), (220, 250, 190), 'welle'),
    'saeure': ((190, 230, 60), (236, 255, 150), 'tropfen'),
    'schleim': ((170, 214, 130), (220, 240, 190), 'tropfen'),
    'traene': ((130, 200, 250), (220, 240, 255), 'tropfen'),
    'schweiss': ((120, 200, 250), (210, 240, 255), 'tropfen'),
    'virus': ((120, 210, 90), (200, 250, 160), 'stern'),
    'staub': ((250, 220, 110), (255, 244, 190), 'stern'),
    'salz': ((236, 240, 246), (255, 255, 255), 'kiste'),
    'koffein': ((190, 130, 80), (236, 190, 140), 'kiste'),
    'essen': ((236, 170, 80), (250, 216, 150), 'kiste'),
    'abwehr': ((236, 240, 255), (190, 206, 240), 'punkt'),
    'eisen': ((180, 190, 206), (230, 236, 246), 'kiste'),
    'schaerfe': ((250, 90, 50), (255, 190, 90), 'blitz'),
    'milch': ((244, 246, 250), (255, 255, 255), 'tropfen'),
    'speichel': ((180, 226, 250), (240, 250, 255), 'tropfen'),
    'bakterien': ((120, 200, 110), (200, 240, 180), 'punkt'),
    'gasblase': ((206, 226, 170), (240, 250, 220), 'ring'),
}


# ---------------- Hilfen ----------------
def _glatt(pts, n=2):
    """Ecken abrunden (Chaikin), geschlossene Form."""
    for _ in range(n):
        out = []
        for i, (ax, ay) in enumerate(pts):
            bx, by = pts[(i + 1) % len(pts)]
            out += [(ax * 0.75 + bx * 0.25, ay * 0.75 + by * 0.25), (ax * 0.25 + bx * 0.75, ay * 0.25 + by * 0.75)]
        pts = out
    return pts


def _maske(pts):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.asarray(m) > 0


def _nacht_grund():
    """Hintergrund hinter dem Körper: dunkles Blau mit feinem Punktraster."""
    im = schnitt._grad((30, 40, 78), (14, 18, 40), 0, H)
    d = ImageDraw.Draw(im)
    for y in range(12, H, 24):
        for x in range(12 + (y // 24 % 2) * 12, W, 24):
            d.point([x, y], fill=(62, 80, 134))
    return im


def _koerper_bild(kontur, dicke=9, fleisch=((112, 34, 44), [(146, 48, 56), (134, 42, 52), (156, 56, 62)], (178, 74, 78)), rand=(84, 24, 36)):
    """Silhouette mit Hautrand, innen Gewebe in Kacheln (Licht oben links)."""
    im = _nacht_grund()
    aussen = _maske(kontur)
    cx = sum(p[0] for p in kontur) / len(kontur)
    cy = sum(p[1] for p in kontur) / len(kontur)
    ks = []
    for x, y in kontur:
        dx, dy = cx - x, cy - y
        n = math.hypot(dx, dy) or 1
        ks.append((x + dx / n * dicke, y + dy / n * dicke))
    innen = _maske(ks)
    a = np.array(im)
    hell = (FXX * -0.4 + FYY * -0.25 + 210) / 420 + (B.FB - 0.5) * 0.2
    haut_ = np.where((hell > 0.12)[..., None], np.array(SKIN[4]), np.array(SKIN[2]))
    a[aussen] = haut_[aussen]
    kacheln = tiles(W, H, 26, 11, fleisch, rand)
    a[innen] = kacheln[innen]
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.line(kontur + [kontur[0]], fill=DUNKEL, width=3)
    d.line(ks + [ks[0]], fill=(96, 30, 40), width=2)
    return im


# ---------------- Körperteile im Querschnitt (Hintergrund + Vorlage-Teile) ----------------
KOPF = _glatt([(84, 660), (96, 560), (78, 470), (46, 400), (32, 310), (44, 214), (86, 144), (156, 106), (232, 110), (290, 146), (312, 204),
               (310, 262), (304, 282), (322, 330), (346, 372), (326, 388), (314, 396), (326, 416), (316, 428), (324, 446), (310, 462),
               (312, 496), (284, 520), (240, 526), (226, 570), (232, 660)], 2)
RUMPF = _glatt([(146, 60), (214, 60), (216, 104), (258, 126), (320, 142), (346, 190), (352, 300), (322, 300), (304, 250), (298, 340), (286, 430), (306, 520),
                (316, 660), (44, 660), (54, 520), (74, 430), (62, 340), (56, 250), (38, 300), (8, 300), (14, 190), (40, 142), (102, 126), (144, 104)], 2)


def _bild_kopf():
    im = _koerper_bild(KOPF, 10)
    d = ImageDraw.Draw(im)
    d.ellipse([56, 122, 292, 332], fill=(226, 214, 190), outline=(140, 120, 96), width=3)      # Schädel, innen Platz fürs Gehirn
    d.ellipse([68, 134, 280, 320], fill=(70, 40, 66))
    return im


def _bild_rumpf():
    im = _koerper_bild(RUMPF, 10)
    d = ImageDraw.Draw(im)
    for y in range(120, 560, 20):                                                                # Wirbelsäule
        d.rounded_rectangle([170, y, 190, y + 14], radius=4, fill=(206, 190, 164), outline=(120, 90, 80))
    for k in range(6):                                                                           # Rippen
        y = 160 + k * 26
        for m in (-1, 1):
            d.arc([180 - 104, y - 10, 180 + 104, y + 56], 180 if m < 0 else 270, 270 if m < 0 else 360, fill=(196, 160, 146), width=4)
    return im


def _bild_muskel():
    a = np.zeros((H, W, 3), np.uint8)
    a[:] = np.array(_nacht_grund())
    a[86:112] = np.where((B.bayer(26, W) > 0.4)[..., None], np.array(SKIN[4]), np.array(SKIN[3]))
    a[112:150] = tiles(W, 38, 20, 3, ((196, 150, 60), [(236, 194, 92), (228, 184, 84)], (252, 224, 140)), (150, 104, 46))
    y = np.arange(150, H)[:, None]
    x = np.arange(W)[None, :]
    st = (y + np.sin(x / 40) * 6) % 14
    f = np.where((st < 2)[..., None], np.array((92, 24, 34)), np.where((st < 5)[..., None], np.array((146, 46, 52)), np.array((120, 34, 44))))
    a[150:] = f
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    d.line([0, 86, W, 86], fill=DUNKEL, width=3)
    d.line([0, 150, W, 150], fill=(150, 104, 46), width=3)
    return im


def _bild_auge():
    im = Image.fromarray(tiles(W, H, 28, 5, ((112, 34, 44), [(146, 48, 56), (136, 42, 52)], (178, 74, 78)), (84, 24, 36)))
    a = np.array(im)
    a[:, 312:] = np.array(_nacht_grund())[:, 312:]                                                # rechts ist draußen
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    d.rectangle([304, 0, 314, 220], fill=SKIN[4], outline=DUNKEL)
    d.rectangle([304, 460, 314, H], fill=SKIN[4], outline=DUNKEL)
    d.ellipse([44, 200, 316, 472], fill=(240, 238, 230), outline=(120, 90, 96), width=4)
    d.ellipse([60, 216, 300, 456], fill=(206, 226, 240), outline=(200, 120, 90), width=5)
    return im


def _bild_ohr():
    im = Image.fromarray(tiles(W, H, 26, 8, ((150, 84, 78), [(190, 116, 104), (180, 106, 96)], (216, 146, 130)), (110, 56, 56)))
    a = np.array(im)
    a[:, 330:] = np.array(_nacht_grund())[:, 330:]
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    d.line([330, 0, 330, H], fill=DUNKEL, width=3)
    d.polygon([(332, 288), (196, 306), (196, 362), (332, 380)], fill=(58, 26, 34), outline=(110, 56, 56))   # Gehörgang
    d.ellipse([98, 276, 200, 392], fill=(74, 34, 42), outline=(110, 56, 56), width=3)                      # Mittelohr
    return im


def _bild_ader():
    im = Image.fromarray(tiles(W, H, 24, 6, ((150, 74, 78), [(196, 110, 106), (186, 100, 98)], (222, 142, 132)), (112, 50, 56)))
    a = np.array(im)
    g = np.linspace(0, 1, 300)[:, None].repeat(W, 1)
    a[190:490] = np.where((np.abs(g - 0.5) * 2.2 > B.bayer(300, W))[..., None], np.array((120, 20, 36)), np.array((168, 34, 48)))
    return Image.fromarray(a)


def _bild_synapse():
    im = _nacht_grund()
    a = np.array(im)
    m = np.hypot((FXX - 180) / 200, (FYY - 330) / 90) + (B.FB - 0.5) * 0.3 < 1
    a[m] = (46, 62, 118)
    return Image.fromarray(a)


def _mit_leben(bild, was):
    """Ein stehendes Bild plus ein paar kleine Dinge, die immer treiben (nichts steht still)."""
    def bg(t):
        im = bild.copy()
        d = ImageDraw.Draw(im)
        for k in range(14):
            if was == 'ader':
                x = (t * (60 + k * 7) + k * 71) % (W + 60) - 30
                y = 222 + (k * 53) % 236 + math.sin(t * 2 + k) * 5
                d.ellipse([x - 13, y - 9, x + 13, y + 9], fill=(196, 44, 52), outline=(110, 16, 30))
                d.ellipse([x - 5, y - 3, x + 5, y + 3], fill=(150, 26, 40))
            else:
                x = (k * 97 + math.sin(t * 0.7 + k) * 14) % W
                y = (k * 61 - t * (10 + k % 4 * 4)) % H
                d.rectangle([x, y, x + 2, y + 2], fill=(236, 120, 116) if was == 'gewebe' else (120, 150, 230))
        return im
    return bg


def T(form, x, y, w, h, f, **k):
    return dict(form=form, pos=[x, y], groesse=[w, h], farbe=f, **k)


INNEN = {
    'kopf': dict(wo='kopf', bg=_mit_leben(_bild_kopf(), 'gewebe'), teile={
        'gehirn': T('gehirn', 176, 218, 196, 146, '#f0a0a8'), 'auge': T('auge', 282, 302, 42, 38, 'blau'),
        'nase': T('rohr', 300, 356, 62, 22, '#7a2c3c'), 'mund': T('rohr', 280, 424, 66, 16, '#5a1c2a'),
        'zunge': T('rund', 262, 440, 78, 26, '#ee7c88'), 'rachen': T('rohr', 210, 520, 26, 190, '#7a2c3c'),
        'ohr': T('schnecke', 118, 344, 44, 44, '#f4c49c'), 'nerv': T('rohr', 142, 470, 20, 300, '#f2d98a')}),
    'rumpf': dict(wo='bauch', bg=_mit_leben(_bild_rumpf(), 'gewebe'), teile={
        'luftroehre': T('rohr', 180, 146, 18, 96, '#e8d0c0'), 'speiseroehre': T('rohr', 204, 250, 12, 200, '#d88878'),
        'lunge': T('lunge', 114, 240, 92, 150, '#f0a4ae'), 'lunge_links': T('lunge', 250, 240, 88, 150, '#f0a4ae', spiegel=True),
        'herz': T('herz', 196, 268, 70, 78, '#d83c46'), 'zwerchfell': T('bogen', 180, 346, 216, 34, '#c8604e'),
        'darm': T('darm', 180, 516, 186, 130, '#eeaa90'), 'leber': T('leber', 132, 386, 128, 66, '#9c4038'),
        'magen': T('magen', 230, 404, 92, 92, '#ec94a0'), 'blase': T('rund', 180, 606, 48, 38, '#f2d070')}),
    'haut': dict(wo='arm', bg=lambda t: haut.SECTION.copy(), teile={
        'haar': T('haar', 200, 230, 60, 250, '#6a4630', neigung=0.8), 'haarmuskel': T('muskel', 254, 330, 96, 24, '#d05050'),
        'ader': T('rohr', 180, 418, 330, 24, '#d8404a'), 'nerv': T('nerv', 92, 330, 40, 150, '#f2d98a'),
        'schweissdruese': T('darm', 300, 392, 60, 54, '#8cc8f0'), 'schweisskanal': T('rohr', 300, 270, 10, 190, '#8cc8f0'),
        'fett': T('rund', 90, 540, 90, 60, '#f6d47c')}),
    'muskel': dict(wo='bein', bg=_mit_leben(_bild_muskel(), 'gewebe'), teile={
        'knochen': T('knochen', 180, 576, 340, 62, '#eee2c8'), 'ader': T('rohr', 180, 496, 350, 22, '#d8404a'),
        'muskel': T('muskel', 180, 350, 300, 110, '#d84c50'), 'faser': T('muskel', 180, 242, 280, 46, '#e06a64'),
        'nerv': T('nerv', 180, 186, 300, 44, '#f2d98a')}),
    'auge': dict(wo='auge', bg=_mit_leben(_bild_auge(), 'gewebe'), teile={
        'gehirn': T('gehirn', 78, 130, 116, 84, '#f0a0a8'), 'sehnerv': T('rohr', 26, 356, 60, 26, '#f2d98a'),
        'netzhaut': T('rohr', 62, 336, 18, 176, '#f09a50'), 'linse': T('rund', 250, 336, 34, 92, '#a8dcf6'),
        'iris': T('rohr', 280, 274, 12, 58, '#4a86d8'), 'iris_unten': T('rohr', 280, 398, 12, 58, '#4a86d8'),
        'hornhaut': T('rohr', 306, 336, 14, 104, '#d6f2fc'), 'traenendruese': T('rund', 262, 172, 66, 36, '#f0b0a0')}),
    'ohr': dict(wo='ohr', bg=_mit_leben(_bild_ohr(), 'gewebe'), teile={
        'aussen': T('rund', 346, 334, 24, 150, SKIN[4]), 'trommelfell': T('rohr', 198, 334, 12, 82, '#f6d0b8'),
        'hammer': T('knochen', 166, 318, 52, 20, '#eee2c8'), 'schnecke': T('schnecke', 82, 366, 104, 104, '#f0b070'),
        'bogengang': T('schnecke', 88, 262, 70, 70, '#a8c8f0'), 'hoernerv': T('rohr', 50, 214, 22, 120, '#f2d98a'),
        'gehirn': T('gehirn', 92, 130, 136, 96, '#f0a0a8')}),
    'ader': dict(wo='arm', bg=_mit_leben(_bild_ader(), 'ader'), teile={
        'wand': T('band', 180, 186, 372, 44, '#e88a80'), 'wand_unten': T('band', 180, 494, 372, 44, '#e88a80'),
        'rote_zelle': T('blutzelle', 104, 330, 76, 60, '#dc3c46'), 'weisse_zelle': T('fresszelle', 262, 350, 76, 76, '#eef0fc')}),
    'synapse': dict(wo='stirn', bg=_mit_leben(_bild_synapse(), 'funken'), teile={
        'sender': T('nerv', 180, 196, 150, 210, '#7aa8f0', dreh=1), 'empfaenger': T('nerv', 180, 516, 170, 190, '#c08cf0'),
        'andockstelle': T('kiste', 146, 402, 34, 22, '#f0d060'), 'andockstelle_2': T('kiste', 216, 402, 34, 22, '#f0d060')}),
}


# ---------------- Orte ----------------
def _wand(o, u, boden, y=470, muster=None):
    im = schnitt._grad(o, u, 0, y)
    d = ImageDraw.Draw(im)
    if muster:
        for yy in range(16, y, 40):
            for xx in range(10 + (yy // 40 % 2) * 20, W, 40):
                d.rectangle([xx, yy, xx + 4, yy + 4], fill=muster)
    d.rectangle([0, y, W, H], fill=boden)
    d.rectangle([0, y - 10, W, y], fill=lerp(u, (0, 0, 0), 0.25))
    for xx in range(-60, W + 60, 52):
        d.line([xx, H, xx + 40, y], fill=lerp(boden, (0, 0, 0), 0.22), width=2)
    return im


def _fenster(d, x, y, w, h, himmel, mond=False):
    d.rectangle([x, y, x + w, y + h], fill=himmel, outline=(236, 232, 220), width=5)
    if mond:
        d.ellipse([x + w * 0.5, y + 14, x + w * 0.5 + 30, y + 44], fill=(250, 240, 190))
        d.ellipse([x + w * 0.5 - 9, y + 10, x + w * 0.5 + 21, y + 40], fill=himmel)
        for k in range(7):
            d.point([x + 14 + (k * 23) % (w - 24), y + 14 + (k * 31) % (h - 24)], fill=(255, 255, 255))
    d.line([x + w / 2, y, x + w / 2, y + h], fill=(236, 232, 220), width=4)
    d.line([x, y + h / 2, x + w, y + h / 2], fill=(236, 232, 220), width=4)


def _ort_zimmer():
    im = _wand((240, 206, 150), (226, 180, 124), (150, 98, 66), 500, (250, 224, 176))
    d = ImageDraw.Draw(im)
    _fenster(d, 226, 176, 104, 120, (150, 208, 244))
    d.rectangle([14, 330, 60, 500], fill=(134, 84, 54), outline=(80, 48, 32), width=3)            # Regal mit Büchern
    for k in range(3):
        d.line([14, 380 + k * 44, 60, 380 + k * 44], fill=(80, 48, 32), width=3)
        for q in range(4):
            d.rectangle([19 + q * 9, 350 + k * 44, 26 + q * 9, 378 + k * 44], fill=((214, 64, 58), (64, 128, 222), (72, 172, 84), (250, 214, 72))[(q + k) % 4])
    d.ellipse([60, 566, 320, 626], fill=(196, 74, 84), outline=(140, 44, 60), width=3)
    return im


def _ort_nacht():
    im = _wand((44, 50, 104), (34, 38, 84), (58, 46, 74), 500, (60, 68, 128))
    d = ImageDraw.Draw(im)
    _fenster(d, 214, 170, 116, 130, (18, 24, 66), mond=True)
    d.rectangle([20, 552, 340, 596], fill=(110, 74, 56), outline=(60, 38, 34), width=3)           # Bett
    d.rectangle([20, 446, 40, 610], fill=(130, 88, 64), outline=(60, 38, 34), width=3)
    d.rectangle([326, 510, 342, 610], fill=(130, 88, 64), outline=(60, 38, 34), width=3)
    d.rounded_rectangle([38, 526, 330, 562], radius=8, fill=(226, 230, 244), outline=(130, 136, 170), width=2)
    d.rounded_rectangle([44, 498, 128, 540], radius=14, fill=(250, 250, 255), outline=(150, 156, 190), width=2)
    return im


def _ort_kueche():
    im = _wand((206, 232, 226), (180, 214, 208), (196, 164, 126), 500)
    d = ImageDraw.Draw(im)
    for y in range(120, 480, 30):
        d.line([0, y, W, y], fill=(166, 200, 196))
    for x in range(0, W, 30):
        d.line([x, 120, x, 480], fill=(166, 200, 196))
    d.rectangle([0, 126, 120, 210], fill=(240, 176, 92), outline=(150, 98, 46), width=3)           # Schränke
    d.line([60, 126, 60, 210], fill=(150, 98, 46), width=3)
    _fenster(d, 226, 150, 108, 110, (156, 212, 246))
    d.rectangle([232, 400, W, 500], fill=(240, 176, 92), outline=(150, 98, 46), width=3)
    d.rectangle([224, 386, W, 402], fill=(236, 236, 230), outline=(140, 140, 140), width=2)
    d.rectangle([300, 352, 336, 386], fill=(200, 60, 60), outline=(110, 26, 32), width=2)
    return im


def _ort_schnee():
    im = schnitt._grad((150, 186, 224), (222, 234, 246), 0, 420)
    d = ImageDraw.Draw(im)
    d.polygon([(0, 420), (70, 260), (130, 350), (210, 230), (300, 370), (360, 310), (360, 440), (0, 440)], fill=(176, 200, 226))
    for a, b in ((70, 260), (210, 230)):
        d.polygon([(a, b), (a - 22, b + 48), (a, b + 36), (a + 24, b + 50)], fill=(246, 250, 255))
    for x, h_ in ((22, 170), (300, 200), (338, 150)):
        for k in range(4):
            y = 470 - h_ + k * h_ / 5
            d.polygon([(x, y), (x - 16 - k * 9, y + h_ / 3.4), (x + 16 + k * 9, y + h_ / 3.4)], fill=(46, 104, 88), outline=(24, 62, 58))
            d.line([x - 8 - k * 5, y + h_ / 6, x + 2, y + 4], fill=(240, 246, 252), width=4)
    d.rectangle([0, 456, W, H], fill=(236, 242, 250))
    for k in range(30):
        x, y = (k * 67) % W, 470 + (k * 41) % 160
        d.line([x, y, x + 14, y], fill=(200, 214, 234), width=2)
    return im


def _ort_bad():
    im = _wand((160, 214, 232), (134, 194, 218), (222, 226, 232), 500)
    d = ImageDraw.Draw(im)
    for y in range(110, 490, 28):
        for x in range((y // 28 % 2) * 14 - 14, W, 28):
            d.rectangle([x, y, x + 26, y + 26], outline=(116, 176, 202))
    d.rounded_rectangle([210, 160, 320, 290], radius=10, fill=(214, 238, 246), outline=(240, 240, 236), width=6)
    d.line([226, 190, 260, 170], fill=(255, 255, 255), width=4)
    return im


def _ort_schule():
    im = _wand((236, 228, 200), (222, 208, 172), (176, 128, 86), 500)
    d = ImageDraw.Draw(im)
    d.rectangle([70, 130, 340, 300], fill=(42, 92, 72), outline=(150, 100, 60), width=7)
    for k in range(4):
        d.line([92, 164 + k * 28, 180 + (k * 47) % 120, 164 + k * 28], fill=(214, 232, 220), width=3)
    d.arc([252, 220, 314, 282], 0, 300, fill=(250, 226, 130), width=3)
    d.ellipse([14, 150, 54, 190], fill=(250, 250, 246), outline=(60, 60, 66), width=3)
    d.line([34, 170, 34, 156], fill=(40, 40, 46), width=3)
    d.line([34, 170, 44, 174], fill=(40, 40, 46), width=3)
    return im


ORTE = {'strasse': leute.ORTE['strasse'], 'park': leute.ORTE['park'], 'strand': leute.ORTE['strand'], 'zimmer': _ort_zimmer(),
        'nacht': _ort_nacht(), 'kueche': _ort_kueche(), 'schnee': _ort_schnee(), 'bad': _ort_bad(), 'schule': _ort_schule()}


def _unscharf(im):
    klein = im.resize((W // 10, H // 10), Image.BILINEAR).resize((W, H), Image.NEAREST)
    return Image.fromarray((np.array(klein) * 0.72).astype(np.uint8))


NAH_BG = {k: _unscharf(v) for k, v in ORTE.items()}


# ---------------- Dinge (in der Hand, kommen angeflogen) ----------------
def ding(d, art, x, y, g, s):
    """Kleiner Gegenstand um (x, y), g = Größe (1 in der Hand, 3 in der Nahaufnahme)."""
    def E(a, b, c, e, f, o=DUNKEL):
        d.ellipse([x + a * g, y + b * g, x + c * g, y + e * g], fill=f, outline=o, width=max(1, int(g)))

    def R(a, b, c, e, f, o=DUNKEL):
        d.rectangle([x + a * g, y + b * g, x + c * g, y + e * g], fill=f, outline=o, width=max(1, int(g)))

    def Pg(p, f, o=DUNKEL):
        p = [(x + a * g, y + b * g) for a, b in p]
        d.polygon(p, fill=f)
        d.line(p + [p[0]], fill=o, width=max(1, int(g)))

    def Ln(p, f, w=1.0):
        d.line([(x + a * g, y + b * g) for a, b in p], fill=f, width=max(1, int(w * g)))
    if art in ('kaffee', 'tee', 'milch', 'wasser'):
        f = {'kaffee': (110, 64, 36), 'tee': (206, 120, 50), 'milch': (250, 250, 246), 'wasser': (130, 200, 250)}[art]
        glas = art in ('milch', 'wasser')
        R(-9, -8, 9, 12, (214, 234, 244) if glas else (240, 240, 236))
        R(-7, -5 if glas else -7, 7, 10 if glas else -3, f, None)
        if not glas:
            d.arc([x + 6 * g, y - 5 * g, x + 17 * g, y + 8 * g], -90, 90, fill=DUNKEL, width=max(2, int(2 * g)))
            for k in (-4, 3):
                Ln([(k + math.sin(s * 4 + q + k) * 2, -11 - q * 4) for q in range(4)], (240, 244, 250), 1.2)
    elif art == 'cola':
        R(-8, -12, 8, 14, (206, 40, 48))
        Ln([(-7, 2), (7, -3)], (250, 250, 250), 3)
        R(-7, -14, 7, -11, (206, 212, 220))
        for k in range(4):
            a = (s * 1.4 + k * 0.27) % 1
            E(-6 + k * 4 - 1.5, -17 - a * 14, -6 + k * 4 + 1.5, -14 - a * 14, (236, 246, 252), None)
    elif art == 'eis':
        Pg([(-9, 0), (9, 0), (0, 24)], (230, 170, 96))
        Ln([(-5, 3), (3, 15)], (170, 110, 56))
        Ln([(5, 3), (-3, 15)], (170, 110, 56))
        E(-12, -20, 12, 4, (250, 170, 190))
        E(-7, -16, -1, -10, (255, 226, 234), None)
    elif art == 'chili':
        Pg([(-12, -6), (-4, -9), (6, -4), (13, 6), (16, 15), (6, 10), (-4, 4), (-12, 0)], (220, 40, 40))
        Ln([(-13, -3), (-19, -9)], (70, 150, 70), 3)
        Ln([(-6, -5), (4, 0)], (255, 150, 140))
    elif art == 'zitrone':
        E(-15, -10, 15, 10, (252, 222, 70))
        E(-11, -7, 11, 7, (255, 246, 170), None)
        for k in range(6):
            a = k * math.pi / 3
            Ln([(0, 0), (math.cos(a) * 10, math.sin(a) * 6)], (240, 200, 60))
    elif art == 'zwiebel':
        E(-13, -11, 13, 13, (206, 130, 80))
        Pg([(-4, -10), (4, -10), (1, -20)], (180, 110, 66))
        for k in (-6, 0, 6):
            Ln([(k * 0.4, -10), (k, 2), (k * 0.4, 12)], (240, 190, 140))
    elif art == 'brot':
        E(-15, -12, 15, 6, (206, 140, 74))
        R(-12, -4, 12, 11, (244, 206, 146))
        E(-5, -2, 0, 3, (226, 176, 112), None)
        E(3, 3, 7, 7, (226, 176, 112), None)
    elif art == 'bohnen':
        E(-15, -2, 15, 13, (90, 130, 200))
        for k in range(6):
            E(-13 + k * 4.4, -7 + (k % 2) * 3, -6 + k * 4.4, -1 + (k % 2) * 3, (150, 66, 50))
    elif art == 'schokolade':
        R(-12, -14, 12, 14, (110, 60, 38))
        for k in (-4, 4):
            Ln([(k, -13), (k, 13)], (76, 40, 28))
        for k in (-6, 3):
            Ln([(-11, k), (11, k)], (76, 40, 28))
    elif art == 'handy':
        R(-8, -14, 8, 14, (30, 34, 44))
        R(-6, -11, 6, 10, (150, 220, 255), None)
        for k in range(3):
            Ln([(-4, -7 + k * 5), (3, -7 + k * 5)], (60, 110, 190), 1.4)
    elif art == 'buch':
        Pg([(-16, -9), (0, -5), (16, -9), (16, 8), (0, 12), (-16, 8)], (246, 240, 224))
        Ln([(0, -5), (0, 12)], DUNKEL, 1.4)
        for k in range(3):
            Ln([(-13, -4 + k * 4), (-3, -1 + k * 4)], (150, 140, 130))
            Ln([(3, -1 + k * 4), (13, -4 + k * 4)], (150, 140, 130))
    elif art == 'blume':
        Ln([(0, 0), (0, 24)], (60, 140, 70), 2.4)
        for k in range(7):
            a = k * 2 * math.pi / 7 + s * 0.2
            E(math.cos(a) * 9 - 5, math.sin(a) * 9 - 5, math.cos(a) * 9 + 5, math.sin(a) * 9 + 5, (250, 250, 250))
        E(-6, -6, 6, 6, (250, 206, 70))
    elif art == 'spinne':
        Ln([(0, -60), (0, -8)], (236, 236, 236), 0.8)
        for m in (-1, 1):
            for k in range(4):
                z = math.sin(s * 6 + k) * 2
                Ln([(0, -2 + k * 2), (m * (10 + k), -8 + k * 5 + z), (m * (15 + k), 2 + k * 5 + z)], (30, 26, 34), 1.6)
        E(-9, -8, 9, 10, (54, 44, 60))
        E(-6, 5, 6, 15, (70, 58, 78))
        for m in (-1, 1):
            E(m * 3 - 2, 8, m * 3 + 2, 12, (255, 80, 80), None)
    elif art == 'pfeffer':
        R(-7, -4, 7, 14, (70, 60, 60))
        R(-7, -11, 7, -4, (206, 212, 220))
        for k in range(6):
            a = (s * 1.3 + k * 0.17) % 1
            E(-8 + k * 3 - 1, -12 - a * 18, -8 + k * 3 + 1, -10 - a * 18, (40, 34, 34), None)
    elif art == 'ball':
        E(-13, -13, 13, 13, (250, 250, 246))
        Pg([(0, -5), (5, -1), (3, 5), (-3, 5), (-5, -1)], (34, 34, 42))
    elif art == 'lampe':
        E(-11, -14, 11, 8, (255, 240, 150))
        R(-5, 8, 5, 15, (160, 166, 176))
        for k in range(8):
            a = k * math.pi / 4 + s * 0.4
            Ln([(math.cos(a) * 16, -3 + math.sin(a) * 16), (math.cos(a) * 22, -3 + math.sin(a) * 22)], HELL, 1.6)
    elif art == 'lautsprecher':
        R(-12, -18, 12, 18, (54, 50, 62))
        E(-5, -14, 5, -4, (120, 116, 134))
        b = 1.5 * abs(math.sin(s * math.pi))
        E(-9 - b, -1 - b, 9 + b, 15 + b, (150, 146, 166))
        E(-3, 4, 3, 10, (40, 36, 46))
    elif art == 'zucker':
        R(-11, -9, 9, 9, (250, 250, 250))
        Pg([(-11, -9), (-6, -14), (14, -14), (9, -9)], (255, 255, 255))
        Pg([(9, -9), (14, -14), (14, 4), (9, 9)], (214, 220, 232))


DINGE = ('kaffee', 'tee', 'milch', 'wasser', 'cola', 'eis', 'chili', 'zitrone', 'zwiebel', 'brot', 'bohnen', 'schokolade', 'handy', 'buch',
         'blume', 'spinne', 'pfeffer', 'ball', 'lampe', 'lautsprecher', 'zucker')
EFFEKTE = ('schweiss', 'kaelte', 'zzz', 'schreck', 'staub', 'noten', 'dampf', 'traenen', 'hitze', 'klopfen', 'grummeln', 'licht', 'schwindel', 'schmerz')
WO = ('kopf', 'stirn', 'mund', 'nase', 'auge', 'ohr', 'brust', 'bauch', 'arm', 'bein')

# Lage draußen: Ort, Haltung, übliches Ding, Effekt
LAGEN = {
    'laufen': dict(ort='strasse', pose='laeuft', effekt='schweiss'),
    'winter': dict(ort='schnee', pose='zittert', effekt='kaelte'),
    'essen': dict(ort='kueche', pose='isst', ding='brot', effekt='grummeln'),
    'schlafen': dict(ort='nacht', pose='liegt', effekt='zzz'),
    'schreck': dict(ort='zimmer', pose='steht', ding='spinne', effekt='schreck'),
    'pollen': dict(ort='park', pose='steht', ding='blume', effekt='staub'),
    'musik': dict(ort='zimmer', pose='steht', ding='lautsprecher', effekt='noten'),
    'bad': dict(ort='bad', pose='badet', effekt='dampf'),
    'muede': dict(ort='schule', pose='steht', effekt='zzz'),
    'hitze': dict(ort='strand', pose='steht', effekt='hitze'),
    'lesen': dict(ort='zimmer', pose='haelt', ding='handy', effekt='licht'),
    'krank': dict(ort='zimmer', pose='steht', effekt='schmerz'),
}


def lage(sk):
    """Lage aus LAGEN, mit den Wünschen des Skripts (ort, ding, effekt, wo)."""
    la = dict(LAGEN[sk['intro']])
    for k in ('ort', 'ding', 'effekt'):
        if sk.get(k):
            la[k] = sk[k]
    la['wo'] = sk.get('wo') or INNEN[sk['innen']]['wo']
    return la


# ---------------- Person ----------------
def _mix(a, b, k):
    return a + (b - a) * k


def _pose(art, s):
    """(Gelenke, Auge) der Person zur Zeit s. Ab s = 8 passiert etwas."""
    nach = ease((s - 8) / 1.2)
    atem = math.sin(s * math.pi / 2) * 2
    hip = (150, GROUND - L_TH - L_SH - 6 + atem * 0.5)
    if art == 'laeuft':
        ph = s / 2 * 2 * math.pi
        a = 1 - nach
        x = 46 + min(s, 8) * 11 + nach * 8
        th = [32 * math.sin(ph) * a + 18 * nach, -32 * math.sin(ph) * a - 6 * nach]
        sh = [(th[0] - 25 - 55 * max(0, math.sin(ph - 1.2))) * a - 14 * nach, (th[1] - 25 - 55 * max(0, -math.sin(ph - 1.2))) * a - 12 * nach]
        tief = 14 * nach + abs(math.sin(ph)) * 7 * a - math.sin(s * 5) * 2.5 * nach
        q = joints((x, GROUND - L_TH - L_SH - 6 + (tief if nach > 0 else -tief)), 12 + 30 * nach, th, sh,
                   [-38 * math.sin(ph) * a + 40 * nach, 38 * math.sin(ph) * a + 32 * nach], [40 - 20 * nach, 40 - 20 * nach])
        return q, 'shock' if s >= 8 else 'normal'
    if art == 'zittert':
        z = math.sin(s * 22) * (1.5 + 2.5 * nach)
        q = joints((hip[0] + z, hip[1]), 8 + 6 * nach, [5, -4], [1, -2], [22 + z, 14 - z], [96 + z, 104], head_off=-8)
        return q, 'shock' if s >= 8 else 'normal'
    if art == 'isst':
        k = ease((s - 4.5) / 3.5) if s < 9 else 1 - 0.45 * ease((s - 9) / 1.2)
        q = joints(hip, 4, [4, -4], [2, -2], [_mix(24, 80, k), -8], [_mix(58, 138, k), 12], head_off=-4 * k)
        return q, 'normal' if s < 8.4 else ('closed' if s < 9 else 'shock')
    if art == 'liegt':
        q = joints((194, 508), 0, [0, 4], [0, 0], [8 + atem, 12], [0, 6], rot=-90)
        return q, 'shock' if s >= 8 else 'closed'
    if art == 'badet':
        q = joints((150, 520 + atem * 0.5), -10, [86, 82], [84, 80], [50 + 26 * nach, 30], [30 + 64 * nach, 40], head_off=-6)
        return q, 'shock' if s >= 8 else 'closed'
    if art == 'haelt':
        q = joints(hip, 6, [4, -4], [2, -2], [38, 30], [72, 74], head_off=-14)
        return q, 'shock' if s >= 8 else 'normal'
    if art == 'winkt':
        w = math.sin(s * 5) * 16
        q = joints(hip, 0, [5, -5], [1, -2], [148 + w * 0.4, -10], [22 + w, 14])
        return q, 'normal'
    q = joints(hip, 4 - 10 * nach, [4 + 6 * nach, -4], [2, -2], [28 + 60 * nach, -8 - 40 * nach], [40 + 40 * nach, 12 + 20 * nach], head_off=4 * nach)
    return q, 'shock' if s >= 8 else 'normal'


def _schneefall(d, s, n=46):
    for k in range(n):
        x = (k * 47 + math.sin(s * 0.8 + k) * 12) % W
        y = (k * 83 + s * (26 + k % 5 * 7)) % H
        r = 1 + k % 3
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))


def _effekt_person(d, art, q, s):
    """Zeichen rund um die Person: sie bewegen sich immer und werden ab s = 8 stärker."""
    kx, ky = q['head']
    laut = 1 if s >= 8 else 0.45
    if art == 'schweiss' or art == 'hitze':
        for k in range(5):
            a = (s * 0.9 + k * 0.2) % 1
            if k / 5 < laut:
                x, y = kx - 30 + k * 15, ky - 16 + a * 70
                d.polygon([(x, y - 6), (x + 3, y + 1), (x - 3, y + 1)], fill=(120, 200, 250))
                d.ellipse([x - 3, y - 2, x + 3, y + 4], fill=(120, 200, 250))
    if art == 'hitze':
        leute.draw_sonne(d, 296, 150, 34, s, s >= 8)
    elif art == 'kaelte':
        for k in range(3):
            a = (s * 0.5 + k * 0.33) % 1
            r = 4 + a * 12
            d.ellipse([kx + 26 + a * 44 - r, ky + 6 - a * 16 - r * 0.7, kx + 26 + a * 44 + r, ky + 6 - a * 16 + r * 0.7], fill=(236, 244, 252))
        _schneefall(d, s)
    elif art == 'zzz':
        for k in range(3):
            a = (s * 0.3 + k * 0.33) % 1
            text(d, 'Z', int(kx + 6 + a * 40 + math.sin(s + k * 2) * 6), int(ky - 40 - a * 80), 1 + int(a * 3), (190, 210, 255))
    elif art == 'staub':
        for k in range(26):
            a = (s * 0.12 + k * 0.137) % 1
            x, y = W - a * (W - kx + 10), ky + 20 + math.sin(s * 1.4 + k * 1.7) * (70 - 50 * a) + (k % 5) * 8 - 20
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 226, 90), outline=(200, 150, 40))
    elif art == 'noten':
        for k in range(5):
            a = (s * 0.25 + k * 0.2) % 1
            x, y = 300 - a * (270 - kx), 420 - a * (420 - ky) + math.sin(s * 3 + k * 2) * 12
            d.ellipse([x - 6, y - 4, x + 4, y + 4], fill=(250, 226, 90), outline=DUNKEL)
            d.line([x + 3, y, x + 3, y - 20, x + 11, y - 16], fill=(250, 226, 90), width=3)
    elif art == 'dampf':
        for k in range(6):
            a = (s * 0.22 + k * 0.17) % 1
            r = 8 + a * 16
            x, y = 90 + k * 40 + math.sin(s + k) * 8, 470 - a * 190
            d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(226, 242, 248))
    elif art == 'traenen' and s >= 8:
        for k in range(4):
            a = (s * 1.1 + k * 0.25) % 1
            d.ellipse([kx + 12 + a * 6 - 3, ky + 4 + a * 60 - 4, kx + 12 + a * 6 + 3, ky + 4 + a * 60 + 4], fill=(120, 200, 250))
    elif art == 'klopfen':
        x, y = q['sho'][0] + 4, q['sho'][1] + 34
        r = 9 + 5 * abs(math.sin(s * math.pi)) * (1.6 if s >= 8 else 1)
        _herz(d, {}, x, y, r * 2.2, r * 2.3, (230, 50, 60), (110, 16, 30), (255, 170, 170), s)
        for k in range(2):
            a = (s + k * 0.5) % 1
            d.arc([x - 20 - a * 26, y - 20 - a * 26, x + 20 + a * 26, y + 20 + a * 26], -50, 50, fill=(255, 140, 140), width=3)
    elif art == 'grummeln':
        x, y = q['hip'][0] + 6, q['hip'][1] - 34
        for k in range(3 if s >= 8 else 1):
            pts = [(x + 26 + k * 12 + math.sin(s * 9 + j) * 3, y - 14 + j * 7) for j in range(5)]
            d.line(pts, fill=HELL, width=3)
    elif art == 'schwindel':
        for k in range(5):
            a = s * 1.6 + k * 2 * math.pi / 5
            B.star(d, kx + math.cos(a) * 44, ky - 34 + math.sin(a) * 12, 8, (255, 226, 90), (150, 100, 30))
    elif art == 'schmerz' and s >= 6:
        for k in range(6):
            a = -math.pi * (0.15 + k * 0.14)
            r = 38 + 6 * math.sin(s * 8 + k)
            d.line([kx + math.cos(a) * r, ky + math.sin(a) * r, kx + math.cos(a) * (r + 16), ky + math.sin(a) * (r + 16)], fill=(255, 90, 80), width=4)
    if s >= 8 and s < 9.2 and art != 'zzz':                                                       # Schreck-Striche beim Ereignis
        r = 40 + 30 * (s - 8)
        for k in range(9):
            a = math.pi + k * math.pi / 8
            d.line([kx + math.cos(a) * r, ky + math.sin(a) * r, kx + math.cos(a) * (r + 16), ky + math.sin(a) * (r + 16)], fill=HELL, width=3)


def _wanne(d, s):
    d.rounded_rectangle([40, 500, 330, 616], radius=30, fill=(250, 250, 252), outline=(130, 150, 170), width=4)
    d.rectangle([30, 494, 340, 508], fill=(236, 240, 246), outline=(130, 150, 170), width=3)
    for k in range(11):
        r = 13 + k % 3 * 4
        x = 58 + k * 25
        y = 492 + math.sin(s * 1.5 + k) * 3
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=(190, 214, 232))


def szene(sk, s, lang):
    """Außen-Szene (s 0 bis 10.2)."""
    la = lage(sk)
    im = ORTE[la['ort']].copy()
    d = ImageDraw.Draw(im)
    pose, was = la['pose'], la.get('ding')
    q, auge = _pose(pose, s)
    hx = q['hip'][0]
    if pose not in ('liegt', 'badet'):
        d.ellipse([hx - 66, GROUND - 6, hx + 76, GROUND + 10], fill=lerp(im.getpixel((8, GROUND)), (0, 0, 0), 0.4))
    rot = min(0.7, max(0, s / 12)) if la['effekt'] == 'hitze' or was == 'chili' and s > 8 else 0.0
    im = draw_person(im, q, auge, rot)
    d = ImageDraw.Draw(im)
    if pose == 'badet':
        _wanne(d, s)
    if pose == 'liegt':                                                                          # Decke
        d.rounded_rectangle([148, 474 + math.sin(s * math.pi / 2) * 2, 326, 562], radius=16, fill=(86, 112, 206), outline=(40, 56, 130), width=3)
        for k in range(4):
            d.ellipse([172 + k * 38, 500 + (k % 2) * 22, 184 + k * 38, 512 + (k % 2) * 22], fill=(250, 226, 130))
    hand = q['arms'][0][2]
    if was:
        if pose in ('isst', 'haelt', 'laeuft', 'zittert', 'badet') or was in ('buch', 'handy', 'kaffee', 'cola') and pose == 'steht':
            ding(d, was, hand[0] + 5, hand[1] - 4, 1.0, s)
        elif was == 'spinne':
            ding(d, was, 262, 90 + ease((s - 5) / 3) * 170, 1.4, s)
        elif was == 'blume':
            ding(d, was, 262, 520 + math.sin(s) * 3, 1.7, s)
            ding(d, was, 308, 546 + math.sin(s + 1) * 3, 1.4, s)
        elif was in ('lautsprecher', 'lampe'):
            ding(d, was, 300, 448, 2.0, s)
        elif pose == 'liegt':
            ding(d, was, 300, 420, 1.4, s)
        else:                                                                                     # kommt angeflogen
            k = ease((s - 5) / 3)
            ding(d, was, _mix(W + 30, q['head'][0] + 40, k), _mix(180, q['head'][1] + 4, k), 1.3, s)
    _effekt_person(d, la['effekt'], q, s)
    return im


# ---------------- Nahaufnahmen ----------------
def _kopf_gross(im, cx, cy, s, auge='normal', mund=0.0, rot=0.0):
    """Großer Kopf im Profil (schaut nach rechts). Gibt das Bild zurück."""
    haut_ = leute.pal_mix(PAL['skin'], PAL['sunskin'], rot)
    a = np.array(im)
    draw_group(a, [((cx - 40, cy + 90), (cx - 60, cy + 330), 64, haut_), ((cx - 150, cy + 330), (cx + 60, cy + 330), 90, PAL['shirt'])], outline=DUNKEL)
    drin = draw_group(a, [((cx - 26, cy - 10), (cx - 6, cy - 6), 122, haut_), ((cx + 26, cy + 60), (cx + 44, cy + 74), 62, haut_),
                          ((cx + 96, cy + 6), (cx + 116, cy + 32), 17, haut_)], outline=DUNKEL)
    rx, ry = FXX - cx, FYY - cy
    haar = drin & ((ry < -54 + rx * 0.10) | (rx < -78 + np.sin(ry / 9) * 5)) & (ry < 70)
    a[haar] = PAL['hair'][1]
    a[haar & (((rx + ry * 0.6) % 26) < 7)] = PAL['hair'][2]
    a[haar & (ry < -108)] = PAL['hair'][2]
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    ex, ey = cx + 62, cy - 14
    if auge == 'zu':
        d.arc([ex - 20, ey - 14, ex + 20, ey + 12], 20, 160, fill=DUNKEL, width=5)
    else:
        r = 23 if auge == 'schock' else 18
        d.ellipse([ex - r * 0.8, ey - r, ex + r * 0.9, ey + r], fill=(252, 252, 250), outline=DUNKEL, width=3)
        d.ellipse([ex - 1, ey - r * 0.5, ex + r * 0.8, ey + r * 0.5], fill=(70, 110, 190))
        p = 4 if auge == 'schock' else 6
        d.ellipse([ex + 7 - p, ey - p, ex + 7 + p, ey + p], fill=(16, 14, 20))
        d.rectangle([ex + 2, ey - 6, ex + 5, ey - 3], fill=(255, 255, 255))
    d.line([ex - 18, ey - 34, ex + 20, ey - 38 if auge == 'schock' else ey - 31], fill=PAL['hair'][0], width=7)
    d.ellipse([cx - 52, cy - 8, cx - 14, cy + 46], fill=haut_[2], outline=DUNKEL, width=3)       # Ohr
    d.arc([cx - 43, cy + 2, cx - 22, cy + 36], 90, 330, fill=haut_[0], width=4)
    mx, my = cx + 84, cy + 74
    if mund > 0.05:
        o = 4 + 20 * mund
        d.ellipse([mx - 24, my - o, mx + 14, my + o], fill=(92, 22, 34), outline=DUNKEL, width=3)
        d.ellipse([mx - 14, my + o * 0.2, mx + 6, my + o * 0.9], fill=(230, 110, 120))
    else:
        d.arc([mx - 30, my - 14, mx + 12, my + 10], 20, 130, fill=(130, 44, 50), width=5)
    return im


KOPF_PUNKT = {'kopf': (150, 300), 'stirn': (186, 262), 'mund': (244, 404), 'nase': (278, 356), 'auge': (226, 316), 'ohr': (128, 350)}


def _rumpf_gross(im, s, wo):
    a = np.array(im)
    at = math.sin(s * math.pi / 2) * 3
    draw_group(a, [((180, 60), (180, 150), 48, PAL['skin'])], outline=DUNKEL)
    draw_group(a, [((92, 206), (268, 206), 62, PAL['shirt']), ((180, 262), (180, 520), 118 + at, PAL['shirt'])], outline=DUNKEL)
    draw_group(a, [((180, 640), (180, 760), 126, PAL['shorts'])], outline=DUNKEL)
    draw_group(a, [((36, 210), (24, 390), 36, PAL['shirt']), ((24, 390), (100, 470 if wo == 'bauch' else 360), 25, PAL['skin'])], outline=DUNKEL)
    im = Image.fromarray(a)
    ImageDraw.Draw(im).line([116, 150, 180, 196, 244, 150], fill=PAL['shirt'][0], width=6)
    return im


def _bein_gross(im, s, k):
    a = np.array(im)
    dick = 10 * k * abs(math.sin(s * math.pi))
    draw_group(a, [((-60, 250), (190, 300), 92, PAL['skin']), ((190, 300), (214, 312), 78, PAL['skin']), ((214, 330), (170, 700), 62, PAL['skin']),
                   ((180, 440), (172, 480), 66 + dick, PAL['skin'])], outline=DUNKEL)
    draw_group(a, [((-80, 236), (60, 262), 104, PAL['shorts'])], outline=DUNKEL)
    return Image.fromarray(a)


def _ringe(d, x, y, s, col=HELL):
    """Treffer bei s = 12: Ringe laufen nach außen."""
    for k in range(3):
        a = ((s - 12) * 0.7 + k * 0.33) % 1
        r = 14 + a * 74
        d.ellipse([x - r, y - r, x + r, y + r], outline=lerp(col, (120, 90, 90), a), width=3)


def _effekt_nah(d, art, x, y, s):
    """Effekt an der Stelle der Nahaufnahme: läuft auf sie zu (vor 12) und wirkt danach."""
    k = min(1.0, max(0.0, (s - 10.2) / 1.8))
    if art in ('noten', 'licht', 'staub', 'kaelte', 'hitze'):
        for q in range(9):
            a = (s * 0.55 + q * 0.111) % 1
            sx, sy = W + 20, y - 90 + q * 24
            px, py = _mix(sx, x + 10, a), _mix(sy, y, a)
            if art == 'noten':
                r = 10 + q * 3
                d.arc([px - r, py - r, px + r, py + r], 120, 240, fill=(150, 220, 255), width=4)
            elif art == 'licht':
                d.line([px, py, px + 26, py + (sy - y) * 0.16], fill=HELL, width=4)
            elif art == 'staub':
                d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(255, 226, 90), outline=(180, 130, 30), width=2)
            elif art == 'kaelte':
                for j in range(3):
                    c, e = math.cos(j * math.pi / 3) * 8, math.sin(j * math.pi / 3) * 8
                    d.line([px - c, py - e, px + c, py + e], fill=(236, 248, 255), width=3)
            else:
                d.line([(px + j * 6, py + math.sin(j + s * 6) * 5) for j in range(6)], fill=(255, 170, 70), width=4)
    if art in ('schweiss', 'hitze', 'traenen', 'dampf') and s >= 11:
        for q in range(7):
            a = (s * 0.5 + q * 0.143) % 1
            px, py = x - 60 + q * 20, y - 20 + a * 150
            r = 5 + q % 3
            f = (130, 206, 252)
            d.polygon([(px, py - r * 2), (px + r, py), (px - r, py)], fill=f)
            d.ellipse([px - r, py - r * 0.8, px + r, py + r], fill=f, outline=(50, 110, 180))
    if art == 'klopfen':
        r = 30 + 12 * abs(math.sin(s * math.pi)) * (1 + k)
        _herz(d, {}, x, y, r * 2.1, r * 2.2, (230, 50, 60), (110, 16, 30), (255, 170, 170), s)
    if art == 'grummeln' or art == 'schwindel':
        for q in range(4):
            r = 26 + q * 18 + math.sin(s * 6 + q) * 4
            d.arc([x - r, y - r * 0.7, x + r, y + r * 0.7], s * 70 + q * 90, s * 70 + q * 90 + 110, fill=HELL if art == 'grummeln' else (200, 190, 255), width=5)
    if art == 'zzz':
        for q in range(4):
            a = (s * 0.3 + q * 0.25) % 1
            text(d, 'Z', int(x + 40 + a * 90), int(y - 40 - a * 170), 2 + int(a * 4), (200, 216, 255))
    if art in ('schreck', 'schmerz') and s >= 11.4:
        for q in range(10):
            a = q * math.pi / 5
            r = 46 + 8 * math.sin(s * 9 + q * 2)
            d.line([x + math.cos(a) * r, y + math.sin(a) * r, x + math.cos(a) * (r + 26), y + math.sin(a) * (r + 26)],
                   fill=(255, 90, 80) if art == 'schmerz' else HELL, width=5)


def nah(sk, s, lang):
    """Nahaufnahme (s 10.2 bis 16), Kontakt bei 12, ab 15.6 Fahrt in den Körper. Gibt (Bild, Mitte) zurück."""
    la = lage(sk)
    wo, art, was = la['wo'], la['effekt'], la.get('ding')
    bg = NAH_BG[la['ort']].copy()
    bei = s >= 12
    if wo in KOPF_PUNKT:
        x, y = KOPF_PUNKT[wo]
        z = math.sin(s * 40) * (3 if art in ('kaelte', 'schreck') else 0)
        isst = wo == 'mund' or was and la['pose'] == 'isst'
        mund = (ease((s - 10.4) / 1.2) if s < 12 else abs(math.sin((s - 12) * math.pi)) * 0.6) if isst else (0.5 if bei and art in ('schreck', 'schmerz') else 0)
        auge = 'zu' if art == 'zzz' and s < 14 else ('schock' if bei else 'normal')
        rot = min(0.7, (s - 10.2) / 6) if art == 'hitze' or was == 'chili' else 0
        im = _kopf_gross(bg, 160 + z, 330, s, auge, mund, rot)
        d = ImageDraw.Draw(im)
        if was and isst:
            if not bei:
                k = ease((s - 10.2) / 1.8)
                ding(d, was, _mix(W + 40, 286, k), _mix(520, 402, k), 3.0, s)
        elif was and wo in ('auge', 'nase') and was not in ('lautsprecher',):
            ding(d, was, _mix(W + 60, 318, ease((s - 10.2) / 1.8)), y + 70 + math.sin(s * 2) * 4, 2.6, s)
    elif wo in ('brust', 'bauch'):
        im = _rumpf_gross(bg, s, wo)
        d = ImageDraw.Draw(im)
        x, y = (200, 262) if wo == 'brust' else (184, 410)
    elif wo == 'bein':
        im = _bein_gross(bg, s, 1.0 if bei else 0.3)
        d = ImageDraw.Draw(im)
        x, y = 176, 460
    else:                                                                                         # Unterarm
        im = leute.build_arm(bg)
        d = ImageDraw.Draw(im)
        x, y = leute.BITE[0], leute.BITE[1] + 10
        if art in ('kaelte', 'schreck', 'noten'):                                                 # Härchen stellen sich auf
            k = ease((s - 12) / 1.5)
            for q in range(16):
                hx = 20 + q * 19
                hy = leute.arm_top(hx) if hx < 250 else leute.arm_top(250) + (hx - 250) * 0.3
                d.ellipse([hx - 4, hy - 3 * k, hx + 4, hy + 5], fill=SKIN[4])
                d.line([hx, hy + 2, hx + 16 * (1 - k), hy - 12 - 14 * k], fill=(120, 74, 50), width=2)
        elif was and not bei:
            ding(d, was, x + 10, _mix(90, y - 40, ease((s - 10.2) / 1.8)), 2.6, s)
    _effekt_nah(d, art, x, y, s)
    if bei and s < 14.4:
        _ringe(d, x, y, s)
    if 14.5 <= s < 15.6:
        schnitt._klammern(d, x, y, 36, s)
    return im, (x, y)


def heil(sk, o, lang):
    """Schluss (o 0 bis 8): dieselbe Person am selben Ort, alles gut, winkt."""
    la = lage(sk)
    ort = 'zimmer' if la['ort'] == 'nacht' and la['pose'] == 'liegt' else la['ort']
    im = ORTE[ort].copy()
    d = ImageDraw.Draw(im)
    q, _ = _pose('winkt', o)
    d.ellipse([q['hip'][0] - 66, GROUND - 6, q['hip'][0] + 76, GROUND + 10], fill=lerp(im.getpixel((8, GROUND)), (0, 0, 0), 0.4))
    im = draw_person(im, q, 'normal')
    d = ImageDraw.Draw(im)
    kx, ky = q['head']
    d.arc([kx + 4, ky + 2, kx + 20, ky + 14], 10, 150, fill=(110, 34, 40), width=3)                 # Lächeln
    if la.get('ding') and la['ding'] not in ('spinne', 'lautsprecher'):
        h2 = min((a[2] for a in q['arms']), key=lambda p: p[1])        # oben in der winkenden Hand, nicht vor dem Bauch
        ding(d, la['ding'], h2[0] + 2, h2[1] - 12, 1.0, o)
    if ort == 'schnee':
        _schneefall(d, o)
    for k in range(6):                                                                           # Glitzer
        a = o * 0.8 + k * 1.05
        x, y = kx + math.cos(a) * 62, ky + 10 + math.sin(a) * 48
        r = 3 + 2 * math.sin(o * 3 + k)
        d.line([x - r, y, x + r, y], fill=(255, 246, 170), width=2)
        d.line([x, y - r, x, y + r], fill=(255, 246, 170), width=2)
    return im, (kx, ky + 60)


SZENEN = {k: szene for k in LAGEN}      # für die Prüfung in film.py: welche Lagen es gibt


# ---------------- Prüfung und Ton ----------------
def pruefen_extra(sk):
    f = []
    if sk.get('innen') not in INNEN:
        return [f'innen muss eins von {tuple(INNEN)} sein']
    for k, erlaubt in (('ding', DINGE), ('effekt', EFFEKTE), ('wo', WO), ('ort', tuple(ORTE))):
        if sk.get(k) and sk[k] not in erlaubt:
            f.append(f'{k} muss eins von {erlaubt} sein')
    return f + schnitt.pruefen_extra(sk)


def intro_sfx(s, T, art):
    """Geräusche im Vorspann, je Lage etwas anders, Kontakt immer bei Schritt 12."""
    pose = LAGEN[art]['pose']
    if pose == 'laeuft':
        for k in range(8):
            B.thud(s, T(k), 0.3)
        B.whoosh(s, T(8.3), 0.4)
    elif pose == 'zittert':
        B.sizzle(s, T(0), T(10) - T(0), 0.09)
        for k in range(20):
            B.pop(s, T(6 + k / 4), 900, 0.05)
    elif pose == 'isst':
        B.whoosh(s, T(5), 0.3)
        B.grind(s, T(8), 0.3)
        B.gulp(s, T(9.4), 0.3)
    elif pose == 'liegt':
        for k in (0, 3, 6):
            B.sizzle(s, T(k), T(2) - T(0), 0.07)
        B.chime(s, T(8), 0.12, 76)
    elif pose == 'badet':
        for k in range(8):
            B.gulp(s, T(k * 1.1), 0.1)
    elif art == 'musik':
        for k in range(8):
            B.thud(s, T(k), 0.22)
            B.chime(s, T(k + 0.5), 0.06, 76 + (k % 4) * 4)
    else:
        for k in range(4):
            B.pop(s, T(k * 2), 700 + k * 80, 0.12)
    B.zap(s, T(8), 0.2)
    B.pop(s, T(8), 520, 0.3)
    B.whoosh(s, T(11.6), 0.35)
    B.boom(s, T(12), 0.8)
    for k in range(4):
        B.pop(s, T(12.6 + k * 0.5), 900 + k * 120, 0.09)


# Den Schnitt-Baukasten erweitern: gleiche Ereignisse, mehr Formen, Teilchen und Querschnitte
schnitt.FORMEN_MEHR.update(FORMEN)
schnitt.FORMEN += tuple(FORMEN)
schnitt.TEILCHEN.update(TEILCHEN)
schnitt.INNEN.update(INNEN)
