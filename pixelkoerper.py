"""Pixelkörper / Pixel Body (seit 14.12.2026, Julius' Wunsch).

Julius 14.12.: „Bohne erklärt“ nur noch Nische Körper im Pixel-Look, keine Stimme, Musik im Takt, 3 Videos am Tag mit
verschiedenen Themen, neuer Name (gewählt: „Pixelkörper“), dazu ein englischer Kanal („Pixel Body“).
Ohne Stimme ist die englische Fassung dasselbe Video mit englischen Texten (beide aus einem Skript, pixel/film.py).

Skripte: pixelkoerper/NNNN-name.json (Felder und Prüfung in pixel/film.py, `python -m pixel.film check …`).
Der deutsche Kanal ist der bisherige dritte Kanal (relax_token, relax_mode „pixel“), der englische hat einen eigenen
Token (pxen_token, Kanäle > Pixel Body). Uploads stehen in relax.json (Feld "pixel", dazu "en_video_id").
"""
import json
import linkfrei
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "pixelkoerper")
HOURS = [12, 16, 19]          # 3 am Tag (Config relax_pixel_hours)
NAME = "Pixelkörper"
NAME_EN = "Pixel Body"
SLOGAN = {"de": "WAS IN DEINEM KÖRPER PASSIERT", "en": "WHAT HAPPENS INSIDE YOUR BODY"}

CHANNEL_DESCRIPTION = {
    "de": ("{name}: was in deinem Körper passiert, in kurzen Pixel-Animationen.\n\n"
           "Du schürfst dir das Knie auf, eine Mücke sticht, die Sonne brennt: Wir fliegen in deine Haut und zeigen Schritt für Schritt, "
           "was dort passiert. Blutplättchen, Fresszellen, Histamin und neue Haut, alles im Takt der Musik.\n\n"
           "Keine Stimme, nur Bild, Text und Musik. Jedes Video ist vereinfacht dargestellt, die Fakten sind mit Quellen geprüft "
           "(stehen in der Beschreibung). Kein Ersatz für ärztlichen Rat.\n\nNeue Videos jeden Tag."),
    "en": ("{name}: what happens inside your body, in short pixel animations.\n\n"
           "You scrape your knee, a mosquito bites, the sun burns: we dive into your skin and show step by step what happens in there. "
           "Platelets, cleanup cells, histamine and new skin, all on the beat.\n\n"
           "No voice, just pictures, text and music. Every video is simplified, the facts are checked with sources "
           "(listed in the description). Not medical advice.\n\nNew videos every day."),
}
KEYWORDS = {"de": "körper haut pixel art animation wissen biologie wundheilung erklärt",
            "en": "body skin pixel art animation science biology wound healing explained"}
DISCLOSURE = {"de": "Pixel-Animation selbst gezeichnet, Musik selbst erzeugt, vereinfacht dargestellt. Kein ärztlicher Rat.",
              "en": "Pixel animation drawn by us, music made by us, simplified. Not medical advice."}


def channel_description(lang="de", name=None):
    return CHANNEL_DESCRIPTION[lang].format(name=name or (NAME if lang == "de" else NAME_EN))


def scripts():
    """Alle gültigen Skripte, sortiert nach Dateiname."""
    from pixel import film
    out = []
    if not os.path.isdir(DIR):
        return out
    for f in sorted(os.listdir(DIR)):
        if not f.endswith(".json"):
            continue
        try:
            sk = film.laden(os.path.join(DIR, f))
        except (OSError, ValueError):
            continue
        if not film.pruefen(sk):
            out.append(sk)
    return out


def pending(sent):
    sent = set(sent or ())
    return [sk for sk in scripts() if sk["id"] not in sent]


def pick(uploads):
    """Nächstes ungesendetes Skript, mit anderem Thema (Intro) als das letzte, wenn möglich."""
    ups = [u for u in uploads or [] if u.get("pixel")]
    rest = pending(u["pixel"] for u in ups)
    if not rest:
        return None
    last = ups[-1].get("intro") if ups else None
    for sk in rest:
        if sk["intro"] != last:
            return sk
    return rest[0]


# ---------------- Bild-Stil lernen (Julius 18.12.2026: „mehrere Stile ausprobieren, als Lern-Ding“) ----------------
STIL_NAMEN = {"klassisch": "Klassisch (wie bisher)", "klar": "Klar (Kontur, große Beschriftung)",
              "hell": "Hell (weiche Farben)", "neon": "Neon (leuchtende Linien)"}


def _rated(uploads, today):
    import entspannung
    return [{**u, "stil": u.get("stil") or "klassisch", "per_day": entspannung._per_day(u, today)}
            for u in uploads or [] if u.get("pixel")]


def choose_stil(uploads, today=None, n=0):
    """Welcher Bild-Stil kommt als Nächstes? Erst jeder einmal, dann Thompson-Verfahren nach Aufrufen pro Tag
    (wie Format bei Wissen): sichere Gewinner fast immer, knappe Rennen werden weiter getestet."""
    import datetime
    import random
    import entspannung
    today = today or datetime.date.today()
    return entspannung._pick(list(STIL_NAMEN), _rated(uploads, today), "stil", today, random.Random(900 + n))


def learn_rows(uploads, today=None):
    """Für den Reiter Pixelkörper: Bild-Stil mit Aufrufen pro Tag und „x % sicher“."""
    import datetime
    import entspannung
    today = today or datetime.date.today()
    ups = _rated(uploads, today)
    ch = entspannung.chances(list(STIL_NAMEN), ups, "stil", today)
    rows = []
    for k, name in STIL_NAMEN.items():
        cnt, per_day, _, _ = entspannung.belief(ups, "stil", k, today)
        rows.append({"key": k, "name": name, "n": cnt, "per_day": round(per_day, 1) if per_day is not None else None,
                     "chance": round(100 * ch[k]) if k in ch and len(ch) > 1 else None})
    return {"stil": rows}


def meta(sk, lang):
    """Titel, Beschreibung und Tags für den Upload (Deutsch oder Englisch)."""
    desc = sk["beschreibung"][lang].rstrip()
    head = "Quellen" if lang == "de" else "Sources"
    desc += f"\n\n{head}:\n" + "\n".join(f"• {q}" for q in linkfrei.quellen(sk["quellen"]))
    desc += "\n\n" + DISCLOSURE[lang]
    return {"title": sk["titel"][lang], "description": desc, "tags": list(sk["tags"][lang])[:15],
            "language": lang, "category": "27", "footer": ""}


def frage(sk, lang):
    return sk["frage"][lang]


def render(sk, folder):
    """Rendert beide Sprachen. Gibt {'de': pfad, 'en': pfad} zurück."""
    from pixel import film
    os.makedirs(folder, exist_ok=True)
    outs = {l: os.path.join(folder, f"{sk['id']}-{l}.mp4") for l in ("de", "en")}
    if not film.Film(sk).render(outs):
        raise RuntimeError("ffmpeg konnte das Pixel-Video nicht bauen")
    return outs


# ---------------- Auftritt: Banner, Profilbild, Wasserzeichen im Pixel-Look ----------------
KEY = (255, 0, 255)


def _person(scale=1):
    """Stehende Pixel-Figur freigestellt (RGBA)."""
    from PIL import Image
    from pixel import leute
    from pixel.basis import W, H
    im = Image.new("RGB", (W, H), KEY)
    q = leute.stand_pose(0.6)
    im = leute.draw_person(im, q, "normal")
    a = (__import__("numpy").array(im) != KEY).any(axis=2)
    rgba = im.convert("RGBA")
    rgba.putalpha(Image.fromarray((a * 255).astype("uint8")))
    box = rgba.getbbox()
    _person.head = (q["head"][0] - box[0], q["head"][1] - box[1])
    p = rgba.crop(box)
    return p.resize((p.width * scale, p.height * scale), Image.NEAREST) if scale != 1 else p


def _haut_band(w, h, y0=120):
    """Haut-Querschnitt als Band (nebeneinander gekachelt)."""
    from PIL import Image
    from pixel import haut
    src = haut.SECTION.crop((0, y0, haut.SECTION.width, y0 + h))
    out = Image.new("RGB", (w, h))
    for x in range(0, w, src.width):
        out.paste(src, (x, 0))
    return out


def _cells(d, w, h, seed):
    """Schwebende Blutzellen und Blutplättchen als Deko."""
    import random
    from pixel import basis as B
    r = random.Random(seed)
    for _ in range(14):
        x, y = r.uniform(0, w), r.uniform(0, h * 0.45)
        rr = r.choice((5, 6, 7))
        d.ellipse([x - rr, y - rr * 0.7, x + rr, y + rr * 0.7], fill=(200, 40, 56), outline=(110, 20, 30))
        d.ellipse([x - rr * 0.4, y - rr * 0.25, x + rr * 0.4, y + rr * 0.25], fill=(150, 28, 40))
    for _ in range(10):
        x, y = r.uniform(0, w), r.uniform(0, h * 0.45)
        B.star(d, x, y, 3, (255, 226, 90), (120, 80, 20))


def branding(out_dir, lang="de", name=None):
    """Banner (2560x1440, Schrift im sicheren Bereich), Profilbild (800x800), Wasserzeichen (150x150) und Kanaltext.
    Gibt {datei: pfad} zurück. Dateinamen beginnen mit pixel-de- bzw. pixel-en-."""
    from PIL import Image, ImageDraw
    from pixel import basis as B
    name = name or (NAME if lang == "de" else NAME_EN)
    os.makedirs(out_dir, exist_ok=True)
    pre = f"pixel-{lang}-"
    out = {}
    fig = _person()
    # Banner: 640x360 Pixel, 4fach vergrößert (sicherer Bereich 386x106 in der Mitte)
    bw, bh = 640, 360
    ban = Image.new("RGB", (bw, bh), (14, 18, 26))
    band = _haut_band(bw, 250, 110)
    ban.paste(band, (0, bh - 250))
    d = ImageDraw.Draw(ban)
    _cells(d, bw, bh, 7)
    d.rectangle([110, 118, 530, 242], fill=(14, 18, 26))
    d.rectangle([110, 118, 530, 242], outline=(255, 226, 90), width=2)
    sc = 5 if B.text_w(name.upper(), 5) <= 400 else 4
    B.text(d, name, (bw - B.text_w(name.upper(), sc)) // 2, 136, sc, (245, 245, 240))
    sl = SLOGAN[lang]
    B.text(d, sl, (bw - B.text_w(sl, 2)) // 2, 186, 2, (255, 226, 90))
    nt = "NEUE VIDEOS JEDEN TAG" if lang == "de" else "NEW VIDEOS EVERY DAY"
    B.text(d, nt, (bw - B.text_w(nt, 1)) // 2, 216, 1, (200, 210, 225))
    small = fig.resize((fig.width * 3 // 4, fig.height * 3 // 4), Image.NEAREST)
    ban.paste(small, (40, bh - small.height - 20), small)
    ban.paste(small.transpose(Image.FLIP_LEFT_RIGHT), (bw - small.width - 40, bh - small.height - 20),
              small.transpose(Image.FLIP_LEFT_RIGHT))
    p = os.path.join(out_dir, pre + "banner.jpg")
    ban.resize((2560, 1440), Image.NEAREST).save(p, quality=94)
    out[os.path.basename(p)] = p
    # Profilbild: 200x200 Pixel, Figur bis zur Hüfte groß vor der Haut
    pw = 200
    prof = Image.new("RGB", (pw, pw), (14, 18, 26))
    prof.paste(_haut_band(pw, 110, 150), (0, pw - 110))
    _cells(ImageDraw.Draw(prof), pw, pw, 3)
    hx, hy = _person.head
    upper = fig.crop((int(hx) - 45, 0, int(hx) + 45, int(hy) + 60))
    upper = upper.resize((upper.width * 2, upper.height * 2), Image.NEAREST)
    prof.paste(upper, ((pw - upper.width) // 2, pw - upper.height), upper)
    p = os.path.join(out_dir, pre + "profil.png")
    prof.resize((800, 800), Image.NEAREST).save(p)
    out[os.path.basename(p)] = p
    # Wasserzeichen: Kopf im weißen Ring
    hx, hy = _person.head
    hh = fig.crop((int(hx) - 34, int(hy) - 30, int(hx) + 34, int(hy) + 45))
    wm = Image.new("RGBA", (75, 75), (0, 0, 0, 0))
    mask = Image.new("L", (75, 75), 0)
    ImageDraw.Draw(mask).ellipse([2, 2, 72, 72], fill=255)
    inner = Image.new("RGBA", (75, 75), (14, 18, 26, 255))
    inner.paste(hh, (4, 8), hh)
    wm.paste(inner, (0, 0), mask)
    ImageDraw.Draw(wm).ellipse([1, 1, 73, 73], outline=(255, 255, 255, 255), width=3)
    p = os.path.join(out_dir, pre + "wasserzeichen.png")
    wm.resize((150, 150), Image.NEAREST).save(p)
    out[os.path.basename(p)] = p
    p = os.path.join(out_dir, pre + "kanaltext.txt")
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"Name: {name}\n\n{channel_description(lang, name)}\n\n"
                f"{'Stichwörter' if lang == 'de' else 'Keywords'}: {KEYWORDS[lang]}\n")
    out[os.path.basename(p)] = p
    return out


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "pixel-brand"
    for lg in ("de", "en"):
        print(json.dumps(branding(target, lg), indent=1))
