"""Pixelkörper: Grundbausteine (Schrift, Raster, Kapsel-Licht, Chiptune-Klänge).

Stil nach Julius' Vorbild-Videos (nur angesehen, nichts übernommen). Ideen aus Repos (nur Beschreibungen, eigener Code):
Licht aus der Silhouette (pixel-art-normal-map-lab), Farbstufen + Kontur (three-webgpu-pixel-shader, PixelRefiner,
Image-to-Pixel), Voronoi-Zellen (procedural-tileable-shaders), NES-Stimmen (blip8), Bewegung folgt der Musik (beatframe).
"""
import math, random, wave
import numpy as np
from PIL import Image, ImageDraw

W, H, S = 360, 640, 3
FPS = 30
BPM = 143.0
BEAT = 60.0 / BPM
U = BEAT / 2        # ein Geschichts-Schritt = eine Achtelnote
SR = 44100
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def bayer(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def ease(k):
    k = min(1.0, max(0.0, k))
    return 1 - (1 - k) ** 3


def C(*c):
    return np.array(c, np.uint8)


# ---------------- Pixel-Schrift 5x7 ----------------
G = {
 'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"], 'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
 'C': [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."], 'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
 'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"], 'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
 'G': [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."], 'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
 'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"], 'J': ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
 'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"], 'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
 'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"], 'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
 'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."], 'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
 'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"], 'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
 'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."], 'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
 'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."], 'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
 'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"], 'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
 'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."], 'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
 'Ä': [".#.#.", ".....", ".###.", "#...#", "#####", "#...#", "#...#"], 'Ö': [".#.#.", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
 'Ü': [".#.#.", ".....", "#...#", "#...#", "#...#", "#...#", ".###."],
 '0': [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."], '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
 '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"], '3': ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
 '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."], '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
 '6': [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."], '7': ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
 '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."], '9': [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
 '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."], '?': [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
 '-': [".....", ".....", ".....", "#####", ".....", ".....", "....."], '.': [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
 ',': [".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."], ' ': ["....."] * 7,
}


G.update({
 "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."], ':': [".....", "..#..", ".....", ".....", ".....", "..#..", "....."],
 '%': ["##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"], '/': ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
 '+': [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."], '(': ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
 ')': [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
})
FONT_OK = set(G) | set("abcdefghijklmnopqrstuvwxyzäöü")


def text_w(s, sc):
    return len(s) * 6 * sc - sc


def text(d, s, x, y, sc=1, col=(245, 245, 240), sh=(10, 14, 18)):
    s = s.upper()
    for pas in (0, 1):
        for i, ch in enumerate(s):
            for r, row in enumerate(G.get(ch, G[' '])):
                for c, v in enumerate(row):
                    if v != '#':
                        continue
                    px, py = x + i * 6 * sc + c * sc, y + r * sc
                    if pas == 0:
                        d.rectangle([px - 1, py - 1, px + sc, py + sc], fill=sh)
                    else:
                        d.rectangle([px, py, px + sc - 1, py + sc - 1], fill=col)


def text_c(d, s, y, sc=2, col=(245, 245, 240)):
    text(d, s, (W - text_w(s, sc)) // 2, y, sc, col)

# ---------------- Voronoi-Kacheln (Fett, Asphalt) ----------------
def voronoi(w, h, cell, seed):
    rng = np.random.default_rng(seed)
    pts = []
    for gy in range(-1, h // cell + 2):
        for gx in range(-1, w // cell + 2):
            pts.append(((gx + rng.uniform(0.15, 0.85)) * cell, (gy + rng.uniform(0.15, 0.85)) * cell))
    pts = np.array(pts)
    yy, xx = np.mgrid[0:h, 0:w]
    d = (xx[..., None] - pts[:, 0]) ** 2 + (yy[..., None] - pts[:, 1]) ** 2
    idx = np.argsort(d, axis=2)[..., :2]
    d1 = np.sqrt(np.take_along_axis(d, idx[..., :1], 2)[..., 0])
    d2 = np.sqrt(np.take_along_axis(d, idx[..., 1:2], 2)[..., 0])
    lab = idx[..., 0]
    dx = xx - pts[lab, 0]
    dy = yy - pts[lab, 1]
    return lab, d2 - d1, dx, dy


def tiles(w, h, cell, seed, cols, outline, gap=2.2):
    """Kacheln mit Kante, Licht oben links, Schatten unten rechts (Farben: dunkel, mittel, hell)."""
    lab, edge, dx, dy = voronoi(w, h, cell, seed)
    rng = np.random.default_rng(seed + 1)
    var = rng.integers(0, len(cols[1]), lab.max() + 1)[lab]
    out = np.zeros((h, w, 3), np.uint8)
    mids = np.array(cols[1])[var]
    out[:] = mids
    light = (-dx - dy) / (cell * 0.7)
    out[(edge < 6) & (light > 0.25)] = cols[2]
    out[(edge < 5) & (light < -0.25)] = cols[0]
    hl = (edge > 5) & (light > 0.45) & (np.hypot(dx, dy) < cell * 0.35)
    out[hl] = cols[2]
    out[edge < gap] = outline
    return out


def star(d, x, y, r, fill, out):
    pts = []
    for k in range(10):
        a = k / 10 * 2 * math.pi
        rr = r if k % 2 == 0 else r * 0.55
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(pts, fill=fill, outline=out)


def blob(d, x, y, r, t, fill, out, light, nuc):
    pts = []
    for k in range(14):
        a = k / 14 * 2 * math.pi
        rr = r * (1 + 0.22 * math.sin(a * 3 + t * 5) + 0.12 * math.sin(a * 5 - t * 3))
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(pts, fill=fill, outline=out)
    d.ellipse([x - r * 0.6, y - r * 0.6, x - r * 0.1, y - r * 0.2], fill=light)
    d.ellipse([x - 2, y - 1, x + 3, y + 3], fill=nuc)


SKIN = [(112, 50, 44), (172, 92, 76), (212, 128, 104), (236, 162, 132), (250, 194, 164), (255, 230, 212)]
PAL = dict(
    skin=SKIN[1:5], skin_far=[(96, 44, 40), (150, 80, 66), (190, 112, 92), (214, 140, 116)],
    shirt=[(20, 44, 96), (34, 74, 150), (58, 114, 204), (108, 164, 238)],
    shirt_far=[(16, 34, 76), (26, 58, 120), (44, 90, 168), (80, 130, 200)],
    shorts=[(14, 44, 38), (24, 74, 60), (40, 106, 84), (60, 134, 106)],
    shoe=[(140, 146, 162), (196, 200, 212), (236, 238, 244), (252, 252, 254)],
    hair=[(52, 30, 20), (84, 52, 32), (118, 78, 46), (150, 104, 64)],
    red=[(120, 30, 40), (180, 50, 58), (222, 84, 84), (250, 130, 120)],
    sunskin=[(150, 54, 50), (206, 86, 76), (236, 116, 100), (250, 150, 128)],
)
FYY, FXX = np.mgrid[0:H, 0:W].astype(float)
FB = bayer(H, W)


def draw_group(img, caps, outline=(40, 22, 26)):
    """caps: Liste (a, b, r, palette). Vereinigte Kapseln, Licht aus der Form, 4 Farbstufen + Raster, Kontur."""
    hh_, ww_ = img.shape[:2]
    yy, xx = (FYY, FXX) if (hh_, ww_) == (H, W) else np.mgrid[0:hh_, 0:ww_].astype(float)
    bb = FB if (hh_, ww_) == (H, W) else bayer(hh_, ww_)
    sds, us, pals = [], [], []
    for (ax, ay), (bx, by), r, pal in caps:
        vx, vy = bx - ax, by - ay
        hh = np.clip(((xx - ax) * vx + (yy - ay) * vy) / max(1e-6, vx * vx + vy * vy), 0, 1)
        ux, uy = (xx - ax - vx * hh) / r, (yy - ay - vy * hh) / r
        sds.append(np.hypot(ux, uy) * r - r)
        us.append((ux, uy))
        pals.append(np.array(pal, np.uint8))
    sds = np.array(sds)
    k = np.argmin(sds, 0)
    sd = sds.min(0)
    inside = sd < 0
    if not inside.any():
        return inside
    ux = np.choose(k, [u[0] for u in us])
    uy = np.choose(k, [u[1] for u in us])
    nz = np.sqrt(np.clip(1 - ux * ux - uy * uy, 0, 1))
    light = ux * -0.5 + uy * -0.45 + nz * 0.74
    v = np.clip((light + 0.25) / 1.2, 0, 0.999) + (bb - 0.5) * 0.14
    tone = np.clip((v * 4).astype(int), 0, 3)
    for i, pal in enumerate(pals):
        m = inside & (k == i)
        img[m] = pal[tone[m]]
    img[inside & (sd > -2.2)] = outline
    return inside


def tri(d, x, y, col):
    d.polygon([(x, y), (x, y + 6), (x + 5, y + 3)], fill=col)


# ---------------- Klänge ----------------
def env(n, a=0.002, r=0.1):
    tt = np.arange(n) / SR
    return np.minimum(1, tt / a) * np.exp(-tt / r)


def pulse(f, n, duty=0.5):
    tt = np.arange(n) / SR
    return np.where((tt * f) % 1 < duty, 1.0, -1.0)


def trin(f, n):
    tt = np.arange(n) / SR
    return 2 * np.abs(2 * ((tt * f) % 1) - 1) - 1


def kick(n=int(0.25 * SR)):
    tt = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(48 + 120 * np.exp(-tt * 32)) / SR) * np.exp(-tt * 9)


def noise(n, decay, seed=0):
    return np.random.default_rng(seed + n).uniform(-1, 1, n) * np.exp(-np.arange(n) / SR * decay)


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


def add(buf, at, sig, vol):
    i = int(at * SR)
    if i < 0:
        sig, i = sig[-i:], 0
    j = min(len(buf), i + len(sig))
    if i < len(buf):
        buf[i:j] += sig[:j - i] * vol


CH = {'Am': [57, 60, 64], 'F': [53, 57, 60], 'C': [48, 52, 55], 'G': [55, 59, 62], 'Dm': [50, 53, 57], 'E': [52, 56, 59],
      'Em': [52, 55, 59]}
PROG = ['Am', 'F', 'C', 'G', 'Am', 'F', 'Dm', 'E', 'Am', 'F', 'C', 'G', 'F', 'G', 'Am', 'E']
MEL = [12, 15, 19, 17, 15, 12, 10, 12]  # kleine Melodie über dem Grundton (Halbtöne)

def write_wav(path, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())




# ---------------- Geräusche (alle selbst erzeugt) ----------------
def _rng(at, k):
    return np.random.default_rng(abs(int(at * k)) + 1)


def boom(s, at, v):
    add(s, at, kick(int(0.5 * SR)) * 1.2, v)
    add(s, at, noise(int(0.35 * SR), 12), v * 0.5)


def pop(s, at, f0, v):
    nn = int(0.07 * SR)
    tt = np.arange(nn) / SR
    add(s, at, np.sin(2 * np.pi * np.cumsum(f0 + 2600 * tt / 0.07) / SR) * np.exp(-tt * 40), v)


def gulp(s, at, v):
    nn = int(0.16 * SR)
    tt = np.arange(nn) / SR
    add(s, at, np.sin(2 * np.pi * np.cumsum(420 - 1900 * tt) / SR) * np.exp(-tt * 16), v)


def grind(s, at, v):
    nn = int(0.3 * SR)
    x = _rng(at, 1000).uniform(-1, 1, nn)
    x = np.convolve(x, np.ones(3) / 3, 'same') * np.exp(-np.arange(nn) / SR * 9)
    add(s, at, x, v)


def whoosh(s, at, v, dur=0.24):
    nn = int(dur * SR)
    x = _rng(at, 100).uniform(-1, 1, nn)
    x = np.convolve(x, np.ones(9) / 9, 'same') * np.sin(np.linspace(0, np.pi, nn))
    add(s, at - dur / 2, x, v)


def splat(s, at, v):
    nn = int(0.12 * SR)
    tt = np.arange(nn) / SR
    add(s, at, (np.sin(2 * np.pi * np.cumsum(260 - 900 * tt) / SR) + _rng(at, 77).uniform(-0.6, 0.6, nn)) * np.exp(-tt * 22), v)


def zip_(s, at, v):
    nn = int(0.09 * SR)
    tt = np.arange(nn) / SR
    add(s, at, np.sin(2 * np.pi * np.cumsum(500 + 5000 * tt) / SR) * np.exp(-tt * 25), v)


def thud(s, at, v):
    add(s, at, kick(int(0.12 * SR)) * 0.8 + _rng(at, 99).uniform(-1, 1, int(0.12 * SR)) * 0.3 * np.exp(-np.arange(int(0.12 * SR)) / SR * 40), v)


def buzz(s, at, dur, v, f=220):
    """Mückensummen: leicht schwankender Sägezahn."""
    nn = int(dur * SR)
    tt = np.arange(nn) / SR
    ff = f + 18 * np.sin(2 * np.pi * 7 * tt) + 30 * np.sin(2 * np.pi * 1.3 * tt)
    ph = np.cumsum(ff) / SR
    x = 2 * (ph % 1) - 1
    add(s, at, x * np.minimum(1, tt / 0.05) * np.minimum(1, (dur - tt) / 0.05), v)


def zap(s, at, v):
    """Nerv feuert: kurzer elektrischer Knister-Ton."""
    nn = int(0.12 * SR)
    tt = np.arange(nn) / SR
    sq = np.sign(np.sin(2 * np.pi * np.cumsum(1800 - 9000 * tt) / SR))
    add(s, at, sq * (_rng(at, 31).uniform(0.4, 1, nn)) * np.exp(-tt * 30), v)


def sizzle(s, at, dur, v):
    """Hitze / Sonne: helles Rauschen, schwillt an."""
    nn = int(dur * SR)
    x = _rng(at, 13).uniform(-1, 1, nn)
    x = x - np.convolve(x, np.ones(5) / 5, 'same')
    add(s, at, x * np.sin(np.linspace(0, np.pi, nn)) ** 2, v)


def chime(s, at, v, m=84):
    nn = int(0.3 * SR)
    tt = np.arange(nn) / SR
    add(s, at, (np.sin(2 * np.pi * note(m) * tt) + 0.5 * np.sin(2 * np.pi * note(m + 7) * tt)) * np.exp(-tt * 10), v)
