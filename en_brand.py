"""Auftritt des englischen Kanals „Tiny Town Tales“ (seit 13.12.2026): Banner, Profilbild, Wasserzeichen, Beschreibung.

Alles selbst gezeichnet (Pillow), im Stil der „In this town“-Videos: bunte kleine Stadt, Figur mit weißem Rundkopf und blauer Jacke.
Banner 2560x1440 (Text im sicheren Bereich 1546x423 in der Mitte), Profilbild 800x800, Wasserzeichen 300x300 (durchsichtig).
"""
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "Tiny Town Tales"
NAMES = ["Tiny Town Tales", "Town Rules", "Odd Little Town"]
SLOGAN = "Strange rules. Small town stories."

KEYWORDS = '"in this town" "tiny town tales" animated stories funny rules shorts comic "short stories"'

DESCRIPTION = (
    "Welcome to {name}!\n\n"
    "In this town, the rules are strange and the people take them very seriously. "
    "Every day we post a new animated short about a tiny town, its odd rules, and the one person who takes them a little too far.\n\n"
    "Short, funny and a bit surprising. All stories are made up. Characters and scenes are drawn by us.\n\n"
    "New Shorts every day. Subscribe so you never miss a rule."
)

SKY = ((120, 190, 255), (215, 238, 255))
HOUSE_COLORS = [(255, 120, 100), (255, 200, 80), (110, 200, 140), (120, 160, 255), (230, 140, 220), (255, 160, 70)]


def description(name=None):
    return DESCRIPTION.format(name=name or NAME)


def _font(px):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(HERE, "cartoon", "web", "fonts", "Poppins-Bold.ttf"), px)


def _sky(w, h):
    from PIL import Image
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(SKY[0][i] + (SKY[1][i] - SKY[0][i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def _cloud(d, x, y, s):
    for dx, dy, r in ((0, 0, 50), (55, -18, 62), (120, 0, 48), (60, 14, 50)):
        d.ellipse([x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s], fill=(255, 255, 255))


def _house(d, x, ground, w, h, color, rnd):
    ink = (30, 30, 40)
    d.rectangle([x, ground - h, x + w, ground], fill=color, outline=ink, width=8)
    roof = tuple(max(0, c - 70) for c in color)
    d.polygon([(x - 18, ground - h), (x + w / 2, ground - h - w * .45), (x + w + 18, ground - h)], fill=roof, outline=ink)
    d.rectangle([x + w * .4, ground - h * .45, x + w * .62, ground], fill=(110, 70, 50), outline=ink, width=6)
    for fx in (.12, .7):
        d.rectangle([x + w * fx, ground - h * .8, x + w * (fx + .18), ground - h * .55], fill=(255, 240, 170), outline=ink, width=5)


def _tree(d, x, ground, s):
    ink = (30, 30, 40)
    d.rectangle([x - 12 * s, ground - 90 * s, x + 12 * s, ground], fill=(130, 90, 60), outline=ink, width=5)
    d.ellipse([x - 70 * s, ground - 220 * s, x + 70 * s, ground - 70 * s], fill=(80, 180, 100), outline=ink, width=6)


def _figure(d, cx, ground, s, jacket=(60, 110, 230)):
    """Figur mit weißem Rundkopf, dünnen Armen und Beinen, blauer Jacke (wie in den Videos)."""
    ink = (30, 30, 40)
    lw = max(4, int(7 * s))
    for dx in (-22, 22):   # Beine
        d.line([cx + dx * s, ground - 150 * s, cx + dx * 1.2 * s, ground - 8 * s], fill=ink, width=int(12 * s))
        d.ellipse([cx + dx * 1.2 * s - 22 * s, ground - 24 * s, cx + dx * 1.2 * s + 22 * s, ground], fill=(60, 50, 50))
    d.rounded_rectangle([cx - 55 * s, ground - 330 * s, cx + 55 * s, ground - 130 * s], radius=int(30 * s), fill=jacket, outline=ink, width=lw)
    d.line([cx, ground - 330 * s, cx, ground - 140 * s], fill=(255, 255, 255), width=max(2, int(5 * s)))
    for dy in (260, 215, 170):
        d.ellipse([cx - 6 * s + 18 * s, ground - dy * s - 6 * s, cx + 6 * s + 18 * s, ground - dy * s + 6 * s], fill=(255, 220, 80))
    d.line([cx - 55 * s, ground - 300 * s, cx - 120 * s, ground - 220 * s], fill=ink, width=int(11 * s))   # Arme
    d.line([cx + 55 * s, ground - 300 * s, cx + 125 * s, ground - 390 * s], fill=ink, width=int(11 * s))
    for hx, hy in ((cx - 120 * s, ground - 220 * s), (cx + 125 * s, ground - 390 * s)):
        d.ellipse([hx - 18 * s, hy - 18 * s, hx + 18 * s, hy + 18 * s], fill=(255, 255, 255), outline=ink, width=lw)
    d.ellipse([cx - 85 * s, ground - 490 * s, cx + 85 * s, ground - 320 * s], fill=(255, 255, 255), outline=ink, width=lw)
    for ex in (-30, 30):   # Augen
        d.ellipse([cx + ex * s - 12 * s, ground - 425 * s, cx + ex * s + 12 * s, ground - 395 * s], fill=ink)
    d.arc([cx - 30 * s, ground - 400 * s, cx + 30 * s, ground - 355 * s], 20, 160, fill=ink, width=lw)


def _town(w, h, seed, figure_x=None):
    """Bunte kleine Stadt: Himmel, Wolken, Hügel, Häuser, Bäume, Weg und die Figur."""
    from PIL import ImageDraw
    rnd = random.Random(seed)
    img = _sky(w, h)
    d = ImageDraw.Draw(img)
    ground = int(h * .82)
    for _ in range(max(3, w // 500)):
        _cloud(d, rnd.randint(0, w), rnd.randint(int(h * .05), int(h * .3)), rnd.uniform(.9, 1.5) * h / 1440)
    d.ellipse([-w * .2, ground - h * .28, w * .55, ground + h * .5], fill=(120, 200, 120), outline=(30, 30, 40), width=8)
    d.ellipse([w * .4, ground - h * .22, w * 1.2, ground + h * .5], fill=(100, 185, 110), outline=(30, 30, 40), width=8)
    d.rectangle([0, ground, w, h], fill=(140, 215, 130))
    d.rectangle([0, ground + h * .04, w, ground + h * .12], fill=(235, 225, 200))
    x = -int(w * .02)
    i = 0
    while x < w:
        hw = int(rnd.uniform(.09, .13) * w * (1440 / h) * .6 * h / 1440 * 2.2)
        hh = int(rnd.uniform(.16, .27) * h)
        _house(d, x, ground, hw, hh, HOUSE_COLORS[i % len(HOUSE_COLORS)], rnd)
        x += hw + int(rnd.uniform(.02, .05) * w)
        if rnd.random() < .5 and x < w:
            _tree(d, x, ground, h / 1440 * 1.3)
            x += int(h * .12)
        i += 1
    if figure_x is not None:
        _figure(d, int(figure_x), int(h * .97), h / 1440 * 1.05)
    return img


def _center_text(d, cx, y, text, font, fill, shadow=(30, 30, 40)):
    tw = d.textlength(text, font=font)
    for ox, oy in ((-5, 0), (5, 0), (0, 5), (0, -5), (5, 5), (-5, 5)):
        d.text((cx - tw / 2 + ox, y + oy), text, font=font, fill=shadow)
    d.text((cx - tw / 2, y), text, font=font, fill=fill)


def banner(name):
    from PIL import ImageDraw
    W, H = 2560, 1440
    img = _town(W, H, 7, figure_x=W * .84)
    d = ImageDraw.Draw(img)
    # Platte unter dem Text, damit er auf jedem Bildschirm lesbar bleibt (sicherer Bereich 1546x423 in der Mitte)
    d.rounded_rectangle([W / 2 - 780, 520, W / 2 + 780, 900], radius=50, fill=(255, 255, 255), outline=(30, 30, 40), width=10)
    size = 150 if len(name) <= 16 else 120
    d.text((W / 2 - d.textlength(name, font=_font(size)) / 2, 545), name, font=_font(size), fill=(40, 90, 210))
    d.text((W / 2 - d.textlength(SLOGAN, font=_font(56)) / 2, 745), SLOGAN, font=_font(56), fill=(60, 60, 80))
    d.text((W / 2 - d.textlength("New short every day", font=_font(40)) / 2, 830), "New short every day", font=_font(40), fill=(230, 110, 80))
    return img


def profile(size=800):
    from PIL import Image, ImageDraw
    img = _town(900, 900, 11).resize((size, size))
    d = ImageDraw.Draw(img)
    _figure(d, size / 2, size * 1.02, size / 1440 * 1.7)
    return img


def watermark(size=300):
    """Weißer Ring mit Rundkopf-Gesicht (wirkt auf hellen und dunklen Bildern)."""
    from PIL import Image, ImageDraw
    S = 1200
    wm = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(wm)
    d.ellipse([90, 90, S - 90, S - 90], fill=(255, 255, 255, 255))
    ink = (30, 30, 40, 255)
    for ex in (-190, 190):
        d.ellipse([S / 2 + ex - 70, S / 2 - 150, S / 2 + ex + 70, S / 2 + 10], fill=ink)
    d.arc([S / 2 - 260, S / 2 - 110, S / 2 + 260, S / 2 + 330], 20, 160, fill=ink, width=60)
    d.ellipse([60, 60, S - 60, S - 60], outline=(60, 110, 230, 255), width=70)
    return wm.resize((size, size), Image.LANCZOS)


def branding(out_dir, name=None):
    """Baut Banner, Profilbild, Wasserzeichen und Kanaltext. Gibt {dateiname: pfad} zurück."""
    name = name or NAME
    os.makedirs(out_dir, exist_ok=True)
    out = {}
    banner(name).save(os.path.join(out_dir, "en-banner.jpg"), quality=92)
    profile().save(os.path.join(out_dir, "en-profil.png"))
    watermark().save(os.path.join(out_dir, "en-wasserzeichen.png"))
    with open(os.path.join(out_dir, "en-kanaltext.txt"), "w", encoding="utf-8") as f:
        f.write(f"Name: {name}\n\n{description(name)}\n\nKeywords: {KEYWORDS}\n")
    with open(os.path.join(out_dir, "en-name.txt"), "w", encoding="utf-8") as f:
        f.write(name)
    for f in ("en-banner.jpg", "en-profil.png", "en-wasserzeichen.png", "en-kanaltext.txt"):
        out[f] = os.path.join(out_dir, f)
    return out
