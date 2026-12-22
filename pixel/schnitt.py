"""Schnitt-Baukasten (Stufe B): eine Bühne, deren Innenleben ganz aus den Skript-Daten kommt.

Das Skript sagt `"bühne": "schnitt"`, `"intro"` wählt die Kulisse (Außen-Szene, Nahaufnahme, Schluss, Hintergrund
im Querschnitt) und bringt Vorlage-Teile mit. `"teile"` ändert oder ergänzt sie, `"teile_aus"` blendet Vorlage-Teile aus.
Jede Phase nimmt eins von fünf allgemeinen Ereignissen:

  zeigen   {"teil"}                      Teil leuchtet auf, gelbe Klammern
  fluss    {"von", "nach", "teilchen"}   Teilchen fließen von einem Teil zum anderen (laufen danach leiser weiter)
  bewegen  {"teil", "bewegung"}          dreht, hoch_runter, pulsiert, waechst, schrumpft, zittert (bleibt danach in Bewegung)
  wandeln  {"teil", "farbe"}             Teil wechselt langsam die Farbe (bleibt so)
  zuenden  {"teil"}                      Blitz und Glut im Teil (Zündung, Funke, Stromstoß)

`"leitungen": [["von", "nach"], ...]` zeichnet Rohre oder Adern zwischen Teilen (für Kreisläufe), erst waagrecht,
mit drittem Wert "erst_hoch" erst senkrecht.

So braucht ein neues Thema (Pflanze, Motor, Gerät) keinen neuen Code, nur ein Skript. Gleiche Schnittstelle wie
haut.py/tier.py für den Film-Motor (SZENEN, NAH, HEIL, EREIGNISSE), dazu `ereignis_info`, `teile_von`, `pruefen_extra`.
"""
import math
import numpy as np
from PIL import Image, ImageDraw

from pixel import basis as B
from pixel.basis import W, H, ease

# ---------------- Wortschatz ----------------
FARBEN = {
    'rot': (214, 64, 58), 'orange': (240, 140, 48), 'gelb': (250, 214, 72), 'gruen': (72, 172, 84),
    'dunkelgruen': (38, 112, 58), 'blau': (64, 128, 222), 'hellblau': (130, 196, 246), 'cyan': (96, 222, 230),
    'lila': (150, 92, 206), 'rosa': (240, 140, 180), 'braun': (132, 86, 52), 'grau': (130, 136, 146),
    'hellgrau': (196, 200, 206), 'silber': (210, 216, 224), 'dunkel': (46, 50, 60), 'weiss': (240, 240, 236),
    'schwarz': (24, 26, 30),
}
FORMEN_MEHR = {}      # weitere Formen aus koerper.py: Name -> Zeichenfunktion
INNEN = {}            # Körperteile aus koerper.py: Name -> dict(bg, teile, wo)
FORMEN = ('kiste', 'kammer', 'rund', 'rohr', 'blatt', 'zahnrad', 'kolben', 'wurzel', 'zelle', 'sonne', 'flamme')
TEILCHEN = {
    # Farbe 1, Farbe 2, Form
    'wasser': ((90, 160, 246), (190, 226, 255), 'tropfen'),
    'zucker': ((250, 236, 170), (255, 255, 236), 'kiste'),
    'luft': ((200, 214, 226), (240, 246, 250), 'ring'),
    'sauerstoff': ((120, 210, 255), (220, 246, 255), 'ring'),
    'co2': ((150, 150, 160), (200, 200, 206), 'ring'),
    'licht': ((255, 232, 110), (255, 252, 210), 'strahl'),
    'strom': ((255, 236, 80), (255, 255, 220), 'blitz'),
    'waerme': ((246, 110, 50), (255, 190, 90), 'welle'),
    'kaelte': ((130, 226, 255), (236, 252, 255), 'stern'),
    'benzin': ((232, 168, 52), (255, 220, 120), 'tropfen'),
    'abgas': ((96, 98, 106), (150, 152, 160), 'ring'),
    'naehrstoff': ((180, 120, 220), (230, 200, 255), 'kiste'),
    'signal': ((255, 120, 200), (255, 210, 240), 'blitz'),
    'gas': ((190, 160, 240), (230, 214, 255), 'ring'),
}
BEWEGUNGEN = ('dreht', 'hoch_runter', 'pulsiert', 'waechst', 'schrumpft', 'zittert')
FELDER = {
    'zeigen': ('teil',),
    'fluss': ('von', 'nach', 'teilchen'),
    'bewegen': ('teil', 'bewegung'),
    'wandeln': ('teil', 'farbe'),
    'zuenden': ('teil',),
}


def farbe(f, fallback=(200, 200, 200)):
    if isinstance(f, (list, tuple)) and len(f) == 3:
        return tuple(int(c) for c in f)
    if isinstance(f, str):
        if f in FARBEN:
            return FARBEN[f]
        if f.startswith('#') and len(f) == 7:
            try:
                return tuple(int(f[i:i + 2], 16) for i in (1, 3, 5))
            except ValueError:
                pass
    return fallback


def _farbe_ok(f):
    return farbe(f, None) is not None


def _mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _dunkler(c, k=0.55):
    return tuple(int(x * k) for x in c)


def _heller(c, k=0.35):
    return tuple(int(x + (255 - x) * k) for x in c)


# ---------------- Hintergrund-Hilfen ----------------
def _grad(top, bot, y0=0, y1=H):
    yy = np.clip((np.arange(H, dtype=np.float32) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    a = np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy
    b = (B.bayer(H, W) - 0.5)[..., None] * 10.0
    return Image.fromarray(np.clip(np.broadcast_to(a, (H, W, 3)) + b, 0, 255).astype(np.uint8))


def _klammern(d, cx, cy, r, s, col=(255, 226, 90)):
    r = int(r + 3 * math.sin(s * 14))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * r, cy + sy * r
            d.line([x, y, x - sx * 12, y], fill=col, width=3)
            d.line([x, y, x, y - sy * 12], fill=col, width=3)


def _pfeil(d, x0, y0, x1, y1, col, w=4):
    d.line([x0, y0, x1, y1], fill=col, width=w)
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (2.5, -2.5):
        d.line([x1, y1, x1 + math.cos(ang + da) * 12, y1 + math.sin(ang + da) * 12], fill=col, width=w)


def _steine(d, y0, y1, seed, cols):
    rng = np.random.default_rng(seed)
    for _ in range(46):
        x = int(rng.integers(6, W - 6))
        y = int(rng.integers(y0, y1))
        r = int(rng.integers(2, 6))
        d.ellipse([x - r, y - r // 2 - 1, x + r, y + r // 2 + 1], fill=cols[int(rng.integers(0, len(cols)))])


def _rad(d, cx, cy, r, ang, col=(30, 32, 38)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], fill=(170, 176, 186))
    for k in range(4):
        a = ang + k * math.pi / 2
        d.line([cx, cy, cx + math.cos(a) * (r - 7), cy + math.sin(a) * (r - 7)], fill=(90, 94, 104), width=3)


def _auto(d, cx, cy, s, rot=(210, 60, 56)):
    bob = int(round(math.sin(s * 9) * 1.5))
    y = cy + bob
    d.rounded_rectangle([cx - 86, y - 34, cx + 86, y + 10], radius=12, fill=rot, outline=_dunkler(rot), width=3)
    d.polygon([(cx - 44, y - 34), (cx - 24, y - 66), (cx + 34, y - 66), (cx + 56, y - 34)], fill=rot, outline=_dunkler(rot))
    d.polygon([(cx - 36, y - 36), (cx - 20, y - 60), (cx + 4, y - 60), (cx + 4, y - 36)], fill=(170, 220, 246))
    d.polygon([(cx + 10, y - 36), (cx + 10, y - 60), (cx + 30, y - 60), (cx + 46, y - 36)], fill=(170, 220, 246))
    d.rectangle([cx + 78, y - 26, cx + 86, y - 16], fill=(255, 236, 140))
    ang = -s * 6
    _rad(d, cx - 52, cy + 12, 20, ang)
    _rad(d, cx + 52, cy + 12, 20, ang)


def _pflanze(d, cx, by, s, groesse=1.0, bluete=False):
    sway = math.sin(s * 2.1) * 5 * groesse
    top = by - int(150 * groesse)
    d.line([cx, by, cx + sway, top], fill=(52, 130, 62), width=max(4, int(8 * groesse)))
    for k, side in ((0.35, -1), (0.55, 1), (0.75, -1)):
        x = cx + sway * k
        y = by - int(150 * groesse * k)
        lx = x + side * 34 * groesse
        d.ellipse([min(x, lx) - 4, y - 12 * groesse, max(x, lx) + 4, y + 10 * groesse], fill=(78, 176, 82), outline=(34, 96, 44))
        d.line([x, y, lx, y - 2], fill=(34, 96, 44))
    if bluete:
        r = int(20 * groesse)
        for k in range(8):
            a = k * math.pi / 4 + s * 0.6
            px, py = cx + sway + math.cos(a) * r, top + math.sin(a) * r
            d.ellipse([px - 10, py - 10, px + 10, py + 10], fill=(250, 214, 72), outline=(190, 140, 30))
        d.ellipse([cx + sway - 11, top - 11, cx + sway + 11, top + 11], fill=(132, 86, 52))
    else:
        d.ellipse([cx + sway - 8, top - 8, cx + sway + 8, top + 8], fill=(108, 190, 92), outline=(34, 96, 44))


def _topf(d, cx, by):
    d.polygon([(cx - 46, by), (cx + 46, by), (cx + 36, by + 70), (cx - 36, by + 70)], fill=(196, 104, 64), outline=(120, 58, 34))
    d.rectangle([cx - 52, by - 8, cx + 52, by + 6], fill=(214, 120, 76), outline=(120, 58, 34))
    d.rectangle([cx - 44, by - 6, cx + 44, by], fill=(92, 60, 38))


def _kuehlschrank(d, cx, cy, tuer=0.0, s=0.0):
    x0, y0, x1, y1 = cx - 78, cy - 170, cx + 78, cy + 170
    d.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(226, 232, 238), outline=(120, 130, 142), width=3)
    if tuer > 0.02:
        # offene Tür: innen hell, kalter Nebel
        d.rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], fill=(214, 240, 252))
        for k in range(3):
            d.line([x0 + 14, y0 + 90 + k * 80, x1 - 14, y0 + 90 + k * 80], fill=(170, 196, 214), width=3)
        d.ellipse([x0 + 30, y0 + 50, x0 + 70, y0 + 86], fill=(240, 140, 48))
        d.rectangle([x0 + 90, y0 + 130, x0 + 130, y0 + 168], fill=(214, 64, 58))
        w = int(tuer * 130)
        d.polygon([(x1, y0), (x1 + w, y0 + 18), (x1 + w, y1 - 18), (x1, y1)], fill=(206, 214, 222), outline=(120, 130, 142))
        for k in range(6):
            px = x1 - 10 + int((s * 30 + k * 23) % 90) - 20
            py = y1 - 60 - k * 40 + int(math.sin(s * 3 + k) * 6)
            d.ellipse([px - 14, py - 6, px + 14, py + 6], fill=(236, 248, 255))
    else:
        d.line([x0, cy - 60, x1, cy - 60], fill=(120, 130, 142), width=3)
        d.rectangle([x1 - 20, y0 + 30, x1 - 12, y0 + 90], fill=(150, 160, 172))
        d.rectangle([x1 - 20, cy - 40, x1 - 12, cy + 40], fill=(150, 160, 172))


# ---------------- Kulissen ----------------
def _szene_pflanze(s, lang):
    im = _grad((126, 198, 244), (196, 232, 250), 0, 460)
    d = ImageDraw.Draw(im)
    # Sonne mit drehenden Strahlen
    for k in range(10):
        a = k * math.pi / 5 + s * 0.4
        d.line([64 + math.cos(a) * 34, 96 + math.sin(a) * 34, 64 + math.cos(a) * 52, 96 + math.sin(a) * 52], fill=(255, 220, 90), width=4)
    d.ellipse([36, 68, 92, 124], fill=(255, 226, 96), outline=(236, 170, 40), width=3)
    d.rectangle([0, 470, W, H], fill=(104, 168, 70))
    d.rectangle([0, 470, W, 476], fill=(80, 140, 54))
    _topf(d, 180, 440)
    _pflanze(d, 180, 436, s, 1.0 + 0.08 * ease((s - 8) / 4))
    # Gießkanne kommt von rechts und gießt ab Schritt 8
    k = ease((s - 4) / 3.5)
    gx = int(W + 80 - k * 120)
    d.polygon([(gx - 40, 330), (gx + 30, 330), (gx + 24, 390), (gx - 34, 390)], fill=(96, 150, 210), outline=(46, 80, 130))
    d.line([gx - 38, 344, gx - 76, 312], fill=(96, 150, 210), width=8)
    d.arc([gx + 8, 318, gx + 50, 366], -90, 90, fill=(46, 80, 130), width=5)
    if s >= 8:
        for i in range(8):
            py = 318 + int(((s - 8) * 60 + i * 17) % 110)
            px = gx - 80 - i % 3 * 6
            d.ellipse([px - 3, py - 4, px + 3, py + 4], fill=(110, 176, 250))
    return im


def _nah_pflanze(s, lang):
    im = _grad((110, 186, 236), (40, 110, 62), 0, H)
    d = ImageDraw.Draw(im)
    sway = int(math.sin(s * 1.9) * 4)
    # großes Blatt
    d.ellipse([30 + sway, 230, 330 + sway, 420], fill=(78, 176, 82), outline=(34, 96, 44), width=4)
    d.line([40 + sway, 325, 320 + sway, 322], fill=(40, 116, 52), width=4)
    for k in range(5):
        x = 80 + k * 50 + sway
        d.line([x, 323, x + 30, 270], fill=(52, 138, 62), width=2)
        d.line([x, 323, x + 30, 376], fill=(52, 138, 62), width=2)
    # Tropfen fällt und trifft bei Schritt 12
    if s < 12:
        ty = int(120 + ease((s - 10.2) / 1.8) * 180)
        d.ellipse([172, ty - 12, 188, ty + 8], fill=(120, 186, 252), outline=(40, 90, 160), width=2)
    else:
        k = min(1.0, (s - 12) / 1.5)
        for a in range(8):
            ang = a * math.pi / 4
            r = 10 + k * 34
            d.ellipse([180 + math.cos(ang) * r - 4, 318 + math.sin(ang) * r * 0.6 - 4,
                       180 + math.cos(ang) * r + 4, 318 + math.sin(ang) * r * 0.6 + 4], fill=(150, 206, 255))
        d.ellipse([168, 312, 192, 326], fill=(120, 186, 252))
    if 14.5 <= s < 15.6:
        _klammern(d, 180, 320, 34, s)
    return im, (180, 320)


def _heil_pflanze(o, lang):
    im = _grad((126, 198, 244), (210, 238, 252), 0, 460)
    d = ImageDraw.Draw(im)
    d.ellipse([36, 68, 92, 124], fill=(255, 226, 96), outline=(236, 170, 40), width=3)
    d.rectangle([0, 470, W, H], fill=(104, 168, 70))
    _topf(d, 180, 440)
    _pflanze(d, 180, 436, 4 + o, 1.25, bluete=True)
    return im, (180, 300)


def _bg_pflanze(t):
    im = _grad((150, 210, 246), (220, 240, 250), 0, 470)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 470, W, H], fill=(120, 80, 50))
    d.rectangle([0, 466, W, 474], fill=(80, 140, 54))
    _steine(d, 486, H - 8, 7, [(96, 62, 38), (150, 104, 66), (84, 54, 34)])
    return im


def _szene_motor(s, lang):
    im = _grad((120, 180, 236), (236, 210, 170), 0, 420)
    d = ImageDraw.Draw(im)
    for k in range(3):   # Hügel ziehen langsam vorbei
        hx = int((k * 160 - s * 8) % (W + 160)) - 80
        d.ellipse([hx - 120, 360, hx + 120, 480], fill=(120, 170, 96))
    d.rectangle([0, 420, W, H], fill=(70, 74, 82))
    off = int(s * 40) % 60
    for x in range(-60, W + 60, 60):
        d.rectangle([x - off, 476, x - off + 30, 482], fill=(240, 236, 200))
    _auto(d, 170, 432, s)
    if s >= 8:   # Gas geben: Abgaswolke und Tempostriche
        k = min(1.0, (s - 8) / 2)
        for i in range(4):
            r = 8 + i * 6 + k * 10
            px = 170 - 96 - i * 18 - k * 20
            d.ellipse([px - r, 420 - r * 0.6, px + r, 420 + r * 0.6], fill=(176, 178, 186))
        for i in range(4):
            y = 384 + i * 14
            d.line([20, y, 60 + i * 6, y], fill=(255, 255, 255), width=2)
    return im


def _nah_motor(s, lang):
    im = _grad((52, 56, 66), (24, 26, 32), 0, H)
    d = ImageDraw.Draw(im)
    vib = int(math.sin(s * 40) * 2)
    d.rounded_rectangle([60 + vib, 200, 300 + vib, 470], radius=14, fill=(140, 146, 156), outline=(70, 74, 82), width=4)
    for k in range(4):
        x = 90 + k * 54 + vib
        d.rounded_rectangle([x, 160, x + 34, 206], radius=6, fill=(110, 116, 126), outline=(60, 64, 72), width=3)
        d.rectangle([x + 13, 140, x + 21, 162], fill=(220, 220, 210))
    d.rectangle([60 + vib, 300, 300 + vib, 312], fill=(100, 106, 116))
    # Riemen mit zwei drehenden Rädern vorn und aufsteigende Hitze
    for rx, ry, r in ((110, 540, 34), (250, 520, 24)):
        d.ellipse([rx - r, ry - r, rx + r, ry + r], fill=(60, 64, 72), outline=(150, 156, 166), width=3)
        for k in range(3):
            a = s * 5 * (34 / r) + k * 2 * math.pi / 3
            d.line([rx, ry, rx + math.cos(a) * (r - 4), ry + math.sin(a) * (r - 4)], fill=(190, 196, 206), width=3)
    d.line([110, 506, 250, 496], fill=(28, 30, 34), width=4)
    d.line([110, 574, 250, 544], fill=(28, 30, 34), width=4)
    for k in range(4):
        hy = 120 - ((s * 40 + k * 30) % 110)
        d.line([(100 + k * 50 + math.sin(s * 6 + k) * 4, hy + 20), (100 + k * 50, hy)], fill=(246, 150, 80), width=2)
    if s >= 12:   # Zündfunke
        k = (s - 12) % 1.0
        if k < 0.5:
            for a in range(8):
                ang = a * math.pi / 4
                d.line([180, 140, 180 + math.cos(ang) * (14 + k * 30), 140 + math.sin(ang) * (14 + k * 30)], fill=(255, 236, 120), width=3)
    if 14.5 <= s < 15.6:
        _klammern(d, 180, 300, 38, s)
    return im, (180, 300)


def _heil_motor(o, lang):
    im = _szene_motor(12 + o * 1.5, lang)
    return im, (170, 400)


def _bg_motor(t):
    im = _grad((40, 44, 54), (18, 20, 26), 0, H)
    d = ImageDraw.Draw(im)
    for y in range(120, H, 40):
        d.line([0, y, W, y], fill=(48, 52, 62))
    return im


def _szene_kuehlschrank(s, lang):
    im = _grad((236, 222, 196), (206, 186, 156), 0, 470)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 470, W, H], fill=(170, 130, 96))
    for x in range(0, W, 40):
        d.line([x, 470, x - 30, H], fill=(150, 112, 80))
    tuer = ease((s - 8) / 1.5) if s >= 8 else 0.0
    # Wanduhr: Zeiger läuft (Bild steht nie still)
    d.ellipse([256, 96, 320, 160], fill=(250, 246, 236), outline=(120, 96, 70), width=4)
    ang = s * 1.2 - math.pi / 2
    d.line([288, 128, 288 + math.cos(ang) * 24, 128 + math.sin(ang) * 24], fill=(40, 40, 46), width=3)
    d.line([288, 128, 288 + math.cos(ang / 12) * 14, 128 + math.sin(ang / 12) * 14], fill=(40, 40, 46), width=4)
    _kuehlschrank(d, 150 + int(round(math.sin(s * 23))), 300, tuer, s)
    # Kater schleicht heran und wartet vor der Tür
    kx = int(W + 40 - ease(s / 8) * 120)
    tail = int(math.sin(s * 5) * 8)
    d.ellipse([kx - 26, 444, kx + 26, 470], fill=(70, 70, 80))
    d.ellipse([kx - 40, 430, kx - 14, 454], fill=(70, 70, 80))
    d.polygon([(kx - 38, 434), (kx - 34, 420), (kx - 28, 432)], fill=(70, 70, 80))
    d.polygon([(kx - 24, 432), (kx - 18, 420), (kx - 16, 434)], fill=(70, 70, 80))
    d.line([kx + 24, 456, kx + 40, 440 + tail], fill=(70, 70, 80), width=5)
    d.rectangle([kx - 32, 438, kx - 30, 440], fill=(250, 214, 72))
    for leg in (-18, -4, 10, 22):
        lift = 3 if (int(s * 6) + leg) % 2 and s < 8 else 0
        d.rectangle([kx + leg - 2, 466 - lift, kx + leg + 2, 474 - lift], fill=(70, 70, 80))
    # Brummen: kleine Linien neben dem Schrank
    for k in range(3):
        a = (s * 3 + k * 0.33) % 1
        d.arc([222 + int(a * 20) + 30 * k, 440 - 20, 252 + int(a * 20) + 30 * k, 470], -60, 60, fill=(150, 140, 120), width=2)
    return im


def _nah_kuehlschrank(s, lang):
    im = _grad((90, 84, 80), (40, 36, 34), 0, H)
    d = ImageDraw.Draw(im)
    # Rückseite: schwarzes Gitter mit warmen Wellen
    for k in range(9):
        y = 150 + k * 34
        d.line([70, y, 290, y], fill=(30, 32, 36), width=6)
    for x in (70, 290):
        d.line([x, 150, x, 422], fill=(30, 32, 36), width=6)
    for k in range(5):
        wx = 90 + k * 46
        ph = s * 4 + k
        pts = [(wx + math.sin(ph + j * 0.8) * 6, 140 - j * 12) for j in range(7)]
        d.line(pts, fill=(246, 130, 70), width=2)
    d.ellipse([150, 450, 210, 500], fill=(40, 42, 48), outline=(90, 94, 104), width=3)
    if s >= 12 and (s - 12) % 1 < 0.4:
        d.ellipse([162, 462, 198, 488], fill=(255, 200, 120))
    if 14.5 <= s < 15.6:
        _klammern(d, 180, 300, 38, s)
    return im, (180, 300)


def _heil_kuehlschrank(o, lang):
    im = _grad((236, 222, 196), (206, 186, 156), 0, 470)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 470, W, H], fill=(170, 130, 96))
    _kuehlschrank(d, 150, 300)
    for k in range(5):   # Frost-Glitzer
        a = o * 2 + k * 1.3
        x, y = 100 + k * 28, 170 + int(math.sin(a) * 10)
        r = 3 + int(2 * (1 + math.sin(a * 3)))
        d.line([x - r, y, x + r, y], fill=(130, 226, 255), width=2)
        d.line([x, y - r, x, y + r], fill=(130, 226, 255), width=2)
    return im, (150, 300)


def _bg_kuehlschrank(t):
    im = _grad((228, 216, 196), (196, 178, 152), 0, H)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 586, W, H], fill=(170, 130, 96))
    return im


# Vorlage-Teile je Kulisse: id -> dict(form, pos, groesse, farbe)
KULISSEN = {
    'pflanze': dict(
        szene=_szene_pflanze, nah=_nah_pflanze, heil=_heil_pflanze, bg=_bg_pflanze,
        teile={
            'sonne': dict(form='sonne', pos=[58, 150], groesse=[56, 56], farbe='gelb'),
            'luft': dict(form='rund', pos=[56, 290], groesse=[60, 40], farbe='hellblau'),
            'bluete': dict(form='zelle', pos=[180, 214], groesse=[62, 62], farbe='gelb'),
            'stengel': dict(form='rohr', pos=[180, 362], groesse=[20, 230], farbe='gruen'),
            'blatt': dict(form='blatt', pos=[262, 300], groesse=[124, 54], farbe='gruen'),
            'blatt_links': dict(form='blatt', pos=[104, 370], groesse=[104, 44], farbe='gruen'),
            'wurzel': dict(form='wurzel', pos=[180, 540], groesse=[160, 120], farbe='hellgrau'),
            'erde': dict(form='kiste', pos=[300, 560], groesse=[70, 40], farbe='braun'),
        }),
    'motor': dict(
        szene=_szene_motor, nah=_nah_motor, heil=_heil_motor, bg=_bg_motor,
        teile={
            'zylinder': dict(form='kammer', pos=[180, 300], groesse=[150, 230], farbe='hellgrau'),
            'kolben': dict(form='kolben', pos=[180, 360], groesse=[124, 56], farbe='silber'),
            'zuendkerze': dict(form='kiste', pos=[180, 168], groesse=[22, 44], farbe='weiss'),
            'ventil_ein': dict(form='kiste', pos=[132, 196], groesse=[18, 38], farbe='blau'),
            'ventil_aus': dict(form='kiste', pos=[228, 196], groesse=[18, 38], farbe='rot'),
            'kurbelwelle': dict(form='zahnrad', pos=[180, 520], groesse=[96, 96], farbe='grau'),
            'tank': dict(form='kiste', pos=[54, 300], groesse=[64, 110], farbe='orange'),
            'auspuff': dict(form='rohr', pos=[316, 200], groesse=[70, 18], farbe='dunkel'),
        }),
    'kuehlschrank': dict(
        szene=_szene_kuehlschrank, nah=_nah_kuehlschrank, heil=_heil_kuehlschrank, bg=_bg_kuehlschrank,
        teile={
            'innenraum': dict(form='kammer', pos=[160, 320], groesse=[220, 400], farbe='hellblau'),
            'essen': dict(form='kiste', pos=[150, 400], groesse=[70, 46], farbe='orange'),
            'verdampfer': dict(form='rohr', pos=[160, 166], groesse=[180, 18], farbe='cyan'),
            'kompressor': dict(form='rund', pos=[300, 562], groesse=[70, 46], farbe='dunkel'),
            'verfluessiger': dict(form='rohr', pos=[336, 330], groesse=[18, 300], farbe='grau'),
            'drossel': dict(form='rohr', pos=[232, 96], groesse=[46, 12], farbe='silber'),
            'kueche': dict(form='rund', pos=[320, 92], groesse=[52, 36], farbe='orange'),
        }),
}

SZENEN = {k: v['szene'] for k, v in KULISSEN.items()}
NAH = {k: v['nah'] for k, v in KULISSEN.items()}
HEIL = {k: v['heil'] for k, v in KULISSEN.items()}


# ---------------- Teile aus dem Skript ----------------
def kulisse(sk):
    """Querschnitt des Skripts: Körperteil (`innen`, koerper.py) oder die Kulisse selbst (`intro`)."""
    return INNEN.get(sk.get('innen')) or KULISSEN.get(sk.get('intro'))


def teile_von(sk):
    """Vorlage der Kulisse + Teile aus dem Skript (gleiche id ändert, neue id ergänzt), ohne `teile_aus`."""
    kul = kulisse(sk) or {'teile': {}}
    out = {k: dict(v, id=k) for k, v in kul['teile'].items()}
    for t in sk.get('teile', []) or []:
        if isinstance(t, dict) and t.get('id'):
            out[t['id']] = dict(out.get(t['id'], {}), **t)
    for k in sk.get('teile_aus', []) or []:
        out.pop(k, None)
    return out


def _mitte(teil):
    return float(teil['pos'][0]), float(teil['pos'][1])


def _ziel(p, teile):
    """Wohin Zoom und Hinweis-Linie zeigen."""
    tid = p.get('nach') if p.get('ereignis') == 'fluss' else p.get('teil')
    if tid in teile:
        return _mitte(teile[tid])
    return W / 2, H / 2


def ereignis_info(p, teile):
    x, y = _ziel(p, teile)
    x, y = int(x), int(y)
    lx = 24 if x > W / 2 else 214
    ly = 120 if y > 200 else 250
    return dict(EREIGNISSE.get(p.get('ereignis'), EREIGNISSE['zeigen']), zc=(x, y), label=(x, y, lx, ly))


def pruefen_extra(sk):
    f = []
    if not kulisse(sk):
        return f
    for i, t in enumerate(sk.get('teile', []) or []):
        wo = f'teile[{i}]'
        if not isinstance(t, dict) or not t.get('id'):
            f.append(f'{wo}: id fehlt')
            continue
        neu = t['id'] not in kulisse(sk)['teile']
        if neu:
            for k in ('form', 'pos', 'groesse', 'farbe'):
                if k not in t:
                    f.append(f'{wo} ({t["id"]}): neues Teil braucht "{k}"')
        if 'form' in t and t['form'] not in FORMEN:
            f.append(f'{wo}: form eins von {", ".join(FORMEN)}')
        for k, lo, hi in (('pos', (0, 0), (W, H)), ('groesse', (6, 6), (W, H))):
            v = t.get(k)
            if v is None:
                continue
            if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)):
                f.append(f'{wo}: {k} = [x, y]')
            elif not (lo[0] <= v[0] <= hi[0] and lo[1] <= v[1] <= hi[1]):
                f.append(f'{wo}: {k} außerhalb des Bildes ({W}x{H})')
        if 'farbe' in t and not _farbe_ok(t['farbe']):
            f.append(f'{wo}: farbe unbekannt ({", ".join(FARBEN)} oder #rrggbb)')
    teile = teile_von(sk)
    for i, pa in enumerate(sk.get('leitungen', []) or []):
        if not (isinstance(pa, list) and len(pa) in (2, 3)) or (len(pa) == 3 and pa[2] != 'erst_hoch'):
            f.append(f'leitungen[{i}]: [von, nach] oder [von, nach, "erst_hoch"]')
        else:
            for k in pa[:2]:
                if k not in teile:
                    f.append(f'leitungen[{i}]: Teil "{k}" gibt es nicht')
    for i, p in enumerate(sk.get('phasen', [])):
        e = p.get('ereignis')
        if e not in FELDER:
            continue
        wo = f'Phase {i + 1} ({e})'
        for k in FELDER[e]:
            if not p.get(k):
                f.append(f'{wo}: "{k}" fehlt')
        for k in ('teil', 'von', 'nach'):
            if k in FELDER[e] and p.get(k) and p[k] not in teile:
                f.append(f'{wo}: Teil "{p[k]}" gibt es nicht ({", ".join(teile)})')
        if e == 'fluss' and p.get('teilchen') and p['teilchen'] not in TEILCHEN:
            f.append(f'{wo}: teilchen eins von {", ".join(TEILCHEN)}')
        if e == 'fluss' and p.get('von') and p.get('von') == p.get('nach'):
            f.append(f'{wo}: von und nach müssen verschieden sein')
        if e == 'bewegen' and p.get('bewegung') and p['bewegung'] not in BEWEGUNGEN:
            f.append(f'{wo}: bewegung eins von {", ".join(BEWEGUNGEN)}')
        if e == 'wandeln' and p.get('farbe') and not _farbe_ok(p['farbe']):
            f.append(f'{wo}: farbe unbekannt')
    return f


# ---------------- Teile zeichnen ----------------
def _teil(d, t, x, y, w, h, col, s, glow=0.0, drehung=0.0):
    form = t.get('form', 'kiste')
    rand = _dunkler(col)
    hell = _heller(col)
    x0, y0, x1, y1 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
    if glow > 0.02:
        g = int(8 + 8 * glow)
        d.rounded_rectangle([x0 - g, y0 - g, x1 + g, y1 + g], radius=g + 6, outline=(255, 226, 90), width=max(2, int(4 * glow)))
    if form in FORMEN_MEHR:
        FORMEN_MEHR[form](d, t, x, y, w, h, col, rand, hell, s)
    elif form == 'kiste':
        d.rounded_rectangle([x0, y0, x1, y1], radius=min(8, w / 3, h / 3), fill=col, outline=rand, width=3)
        d.line([x0 + 4, y0 + 4, x1 - 6, y0 + 4], fill=hell, width=2)
    elif form == 'kammer':
        d.rounded_rectangle([x0, y0, x1, y1], radius=10, outline=col, width=8)
        d.rounded_rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], radius=6, outline=rand, width=2)
    elif form == 'rund':
        d.ellipse([x0, y0, x1, y1], fill=col, outline=rand, width=3)
        d.ellipse([x0 + w * 0.2, y0 + h * 0.15, x0 + w * 0.45, y0 + h * 0.35], fill=hell)
    elif form == 'rohr':
        d.rounded_rectangle([x0, y0, x1, y1], radius=min(w, h) / 2, fill=col, outline=rand, width=3)
        if w >= h:
            d.line([x0 + 6, y - h / 4, x1 - 6, y - h / 4], fill=hell, width=2)
        else:
            d.line([x - w / 4, y0 + 6, x - w / 4, y1 - 6], fill=hell, width=2)
    elif form == 'blatt':
        d.ellipse([x0, y0, x1, y1], fill=col, outline=rand, width=3)
        d.line([x0 + 4, y, x1 - 4, y], fill=rand, width=2)
        for k in range(1, 4):
            ax = x0 + w * k / 4
            d.line([ax, y, ax + w / 8, y0 + 6], fill=rand, width=1)
            d.line([ax, y, ax + w / 8, y1 - 6], fill=rand, width=1)
    elif form == 'zahnrad':
        r = min(w, h) / 2
        for k in range(10):
            a = drehung + k * math.pi / 5
            cx, cy = x + math.cos(a) * r * 0.92, y + math.sin(a) * r * 0.92
            d.rectangle([cx - 6, cy - 6, cx + 6, cy + 6], fill=col, outline=rand)
        d.ellipse([x - r * 0.82, y - r * 0.82, x + r * 0.82, y + r * 0.82], fill=col, outline=rand, width=3)
        d.ellipse([x - r * 0.25, y - r * 0.25, x + r * 0.25, y + r * 0.25], fill=rand)
        d.line([x, y, x + math.cos(drehung) * r * 0.7, y + math.sin(drehung) * r * 0.7], fill=hell, width=4)
    elif form == 'kolben':
        d.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=col, outline=rand, width=3)
        for k in (0.25, 0.45):
            d.line([x0 + 4, y0 + h * k, x1 - 4, y0 + h * k], fill=rand, width=2)
        d.rectangle([x - 8, y1, x + 8, y1 + 70], fill=_dunkler(col, 0.75), outline=rand)
    elif form == 'wurzel':
        top = y0
        for k in range(5):
            ex = x0 + w * k / 4
            mx = (x + ex) / 2 + math.sin(s * 1.5 + k) * 3
            d.line([x, top, mx, y, ex, y1], fill=col, width=4)
            d.line([mx, y, mx + (ex - x) * 0.2, y + h * 0.3], fill=col, width=2)
    elif form == 'zelle':
        d.ellipse([x0, y0, x1, y1], fill=col, outline=rand, width=3)
        d.ellipse([x - w * 0.15, y - h * 0.15, x + w * 0.15, y + h * 0.15], fill=rand)
    elif form == 'sonne':
        r = min(w, h) / 2
        for k in range(10):
            a = k * math.pi / 5 + s * 0.5
            d.line([x + math.cos(a) * (r + 4), y + math.sin(a) * (r + 4), x + math.cos(a) * (r + 16), y + math.sin(a) * (r + 16)], fill=col, width=4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=rand, width=3)
    elif form == 'flamme':
        f = 1 + 0.12 * math.sin(s * 20)
        d.polygon([(x0, y1), (x, y0 - h * (f - 1)), (x1, y1)], fill=col, outline=rand)
        d.polygon([(x - w * 0.25, y1), (x, y0 + h * 0.35), (x + w * 0.25, y1)], fill=hell)


def _teilchen(d, art, x, y, k, i):
    c1, c2, form = TEILCHEN[art]
    col = c1 if i % 2 == 0 else c2
    x, y = int(round(x / 2) * 2), int(round(y / 2) * 2)
    if form == 'tropfen':
        d.polygon([(x, y - 6), (x + 4, y + 1), (x - 4, y + 1)], fill=col)
        d.ellipse([x - 4, y - 2, x + 4, y + 5], fill=col)
    elif form == 'ring':
        d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=col, width=2)
    elif form == 'strahl':
        d.line([x - 6, y - 6, x + 6, y + 6], fill=col, width=3)
    elif form == 'blitz':
        d.line([(x - 4, y - 6), (x + 2, y - 1), (x - 2, y + 1), (x + 4, y + 6)], fill=col, width=2)
    elif form == 'punkt':
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col, outline=_dunkler(c1))
    elif form == 'welle':
        d.line([(x - 6, y), (x - 3, y - 3), (x, y), (x + 3, y + 3), (x + 6, y)], fill=col, width=2)
    elif form == 'stern':
        d.line([x - 5, y, x + 5, y], fill=col, width=2)
        d.line([x, y - 5, x, y + 5], fill=col, width=2)
    else:
        d.rectangle([x - 3, y - 3, x + 3, y + 3], fill=col)


def _bahn(a, b, i):
    """Leicht gebogene Bahn von a nach b (Kontrollpunkt seitlich versetzt)."""
    (ax, ay), (bx, by) = a, b
    mx, my = (ax + bx) / 2, (ay + by) / 2
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy) or 1
    off = 36 * (1 if i % 2 == 0 else -1)
    return ax, ay, mx - dy / n * off, my + dx / n * off, bx, by


def _auf_bahn(bahn, u):
    ax, ay, cx, cy, bx, by = bahn
    return ((1 - u) ** 2 * ax + 2 * (1 - u) * u * cx + u * u * bx,
            (1 - u) ** 2 * ay + 2 * (1 - u) * u * cy + u * u * by)


def _da(tl, tid, s, phasen):
    """0 bis 1: wie groß ein Teil schon da ist. Mit "spaeter": true wächst es erst mit der ersten Phase ins Bild, die es nennt."""
    if not tl.get('spaeter'):
        return 1.0
    s0 = next((p['s0'] for p in phasen if tid in (p.get('teil'), p.get('von'), p.get('nach'))), 0.0)
    return min(1.0, max(0.0, (s - s0) / 0.8 + 0.2)) if s >= s0 else 0.0


def section(s, t, fm, lang='de'):
    """Querschnitt aus den Skript-Daten: Hintergrund der Kulisse, Teile, Teilchen, Pfeile, Klammern."""
    sk = fm.sk
    teile = fm.teile
    im = kulisse(sk)['bg'](t)
    d = ImageDraw.Draw(im)
    jetzt = fm.phase_at(s)
    # Zustand je Teil aus allen Phasen, die schon begonnen haben
    zust = {k: dict(dx=0.0, dy=0.0, sc=1.0, col=farbe(v.get('farbe')), glow=0.0, rot=0.0, glut=0.0) for k, v in teile.items()}
    floesse = []
    for i, p in enumerate(fm.phasen):
        if s < p['s0']:
            continue
        e = p['ereignis']
        k = ease((s - p['s0']) / 1.5)
        aktiv = p is jetzt
        if e == 'fluss':
            floesse.append((i, p, aktiv, k))
            if aktiv and p['nach'] in zust:
                zust[p['nach']]['glow'] = max(zust[p['nach']]['glow'], 0.4)
            continue
        tid = p.get('teil')
        if tid not in zust:
            continue
        z = zust[tid]
        if e == 'zeigen' and aktiv:
            z['glow'] = 1.0
        elif e == 'bewegen':
            b = p['bewegung']
            if b == 'dreht':
                z['rot'] += (s - p['s0']) * 1.4 * k
            elif b == 'hoch_runter':
                z['dy'] += math.sin((s - p['s0']) * math.pi) * teile[tid]['groesse'][1] * 0.9 * k
            elif b == 'pulsiert':
                z['sc'] *= 1 + 0.12 * math.sin((s - p['s0']) * math.pi * 2) * k
            elif b == 'waechst':
                z['sc'] *= 1 + 0.35 * k
            elif b == 'schrumpft':
                z['sc'] *= 1 - 0.35 * k
            elif b == 'zittert':
                z['dx'] += math.sin(t * 60) * 3 * k
            if aktiv:
                z['glow'] = max(z['glow'], 0.5)
        elif e == 'wandeln':
            z['col'] = _mix(z['col'], farbe(p['farbe']), ease((s - p['s0']) / 2.0))
            if aktiv:
                z['glow'] = max(z['glow'], 0.5)
        elif e == 'zuenden':
            ph = (s - p['s0']) % 2.0
            z['glut'] = max(z['glut'], (1 - ph / 2.0) if aktiv else 0.25 + 0.15 * math.sin(t * 6))
    # Leitungen zwischen Teilen (Rohre, Adern, Kabel): liegen unter den Teilen
    for pa in sk.get('leitungen', []) or []:
        if len(pa) in (2, 3) and pa[0] in teile and pa[1] in teile:
            (ax, ay), (bx, by) = _mitte(teile[pa[0]]), _mitte(teile[pa[1]])
            ecke = (ax, by) if len(pa) == 3 else (bx, ay)     # Standard erst quer, mit "erst_hoch" erst senkrecht
            pts = [(ax, ay), ecke, (bx, by)] if abs(ax - bx) > 4 and abs(ay - by) > 4 else [(ax, ay), (bx, by)]
            d.line(pts, fill=(70, 74, 86), width=9, joint='curve')
            d.line(pts, fill=(160, 166, 180), width=3, joint='curve')
    # Teile (in Reihenfolge der Vorlage, neue danach), leichtes Atmen: nie ganz still
    for j, (tid, tl) in enumerate(teile.items()):
        z = zust[tid]
        da = _da(tl, tid, s, fm.phasen)
        if da <= 0:
            continue
        x, y = _mitte(tl)
        x += z['dx'] + math.sin(t * 2.3 + j) * 1.0
        y += z['dy'] + math.cos(t * 1.9 + j) * 1.0
        w, h = tl['groesse'][0] * z['sc'] * da, tl['groesse'][1] * z['sc'] * da
        col = z['col']
        if z['glut'] > 0.02:
            col = _mix(col, (255, 170, 60), min(1.0, z['glut']))
        _teil(d, tl, x, y, w, h, col, t, glow=z['glow'] * (0.75 + 0.25 * math.sin(t * 10)), drehung=z['rot'])
        if z['glut'] > 0.3:
            for a in range(8):
                ang = a * math.pi / 4 + t * 3
                r = 10 + z['glut'] * min(w, h) * 0.5
                d.line([x, y, x + math.cos(ang) * r, y + math.sin(ang) * r], fill=(255, 236, 120), width=2)
    # Teilchen und Pfeile
    for i, p, aktiv, k in floesse:
        a, b = teile.get(p['von']), teile.get(p['nach'])
        if not a or not b:
            continue
        bahn = _bahn(_mitte(a), _mitte(b), i)
        n = 12 if aktiv else 6
        tempo = 0.55 if aktiv else 0.3
        for q in range(n):
            u = (t * tempo + q / n) % 1.0
            if not aktiv or u <= k + 0.05:
                px, py = _auf_bahn(bahn, u)
                _teilchen(d, p['teilchen'], px, py, u, q)
        if aktiv:
            x0, y0 = _auf_bahn(bahn, 0.2)
            x1, y1 = _auf_bahn(bahn, 0.8)
            _pfeil(d, x0, y0 - 18, x1, y1 - 18, (255, 226, 90), w=3)
    if jetzt and jetzt['ereignis'] == 'zeigen' and jetzt.get('teil') in teile:
        tl = teile[jetzt['teil']]
        x, y = _mitte(tl)
        _klammern(d, int(x), int(y), max(tl['groesse']) / 2 + 10, s)
    return im


# ---------------- Klänge ----------------
def _sfx_zeigen(s, T, a, n):
    for k in range(n):
        B.chime(s, T(a + k), 0.09, 76 + (k % 4) * 3)


def _sfx_fluss(s, T, a, n):
    for k in range(n * 2):
        B.pop(s, T(a + k / 2), 420 + (k % 5) * 90, 0.11)


def _sfx_bewegen(s, T, a, n):
    for k in range(n):
        B.thud(s, T(a + k), 0.24)
        if k % 2:
            B.grind(s, T(a + k), 0.12)


def _sfx_wandeln(s, T, a, n):
    for k in range(n):
        B.chime(s, T(a + k), 0.08, 86 - (k % 4) * 3)


def _sfx_zuenden(s, T, a, n):
    for k in range(0, n, 2):
        B.zap(s, T(a + k), 0.2)
        B.boom(s, T(a + k + 0.25), 0.45)


EREIGNISSE = {
    'zeigen': dict(sfx=_sfx_zeigen, braucht=(), label=(180, 320, 24, 120), zc=(180, 320)),
    'fluss': dict(sfx=_sfx_fluss, braucht=(), label=(180, 320, 24, 120), zc=(180, 320)),
    'bewegen': dict(sfx=_sfx_bewegen, braucht=(), label=(180, 320, 24, 120), zc=(180, 320)),
    'wandeln': dict(sfx=_sfx_wandeln, braucht=(), label=(180, 320, 24, 120), zc=(180, 320)),
    'zuenden': dict(sfx=_sfx_zuenden, braucht=(), label=(180, 320, 24, 120), zc=(180, 320)),
}


def intro_sfx(s, T, art):
    if art == 'pflanze':
        B.chime(s, T(0), 0.08, 79)
        B.chime(s, T(4), 0.08, 83)
        for k in range(8, 12):
            B.gulp(s, T(k), 0.12)
        B.splat(s, T(12), 0.5)
    elif art == 'motor':
        B.buzz(s, T(0), T(8) - T(0), 0.07, 70)
        B.whoosh(s, T(8), 0.5)
        B.buzz(s, T(8), T(12) - T(8), 0.12, 110)
        B.zap(s, T(12), 0.35)
        B.boom(s, T(12.2), 0.8)
    else:   # kuehlschrank
        B.buzz(s, T(0), T(8) - T(0), 0.06, 60)
        B.whoosh(s, T(8), 0.45)
        B.sizzle(s, T(8), T(10.2) - T(8), 0.08)
        B.thud(s, T(12), 0.5)
        B.buzz(s, T(12), T(15.6) - T(12), 0.1, 90)
