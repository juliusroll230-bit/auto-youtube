"""Quiet Corner neu (seit 09.12.2026): „Wissen“, animierte Erklärvideos im Flat-Look auf Deutsch.

Julius 09.12.2026: „Quiet Corner umbauen zu einem Zack-D-Films- oder Kurzgesagt-Kanal“. Gebaut ist ein eigener Look im
Genre der Wissens-Animationen (cartoon/web/flach.js, "welt": "flach"), keine Figuren, Bilder oder Namen dieser Kanäle.
Skripte liegen in wissen/NNNN-kurzer-name.json und sind normale Cartoon-Skripte (cartoon.py baut sie):

- Shorts: "format": "wissen", 70 bis 160 Wörter (ca. 30 bis 60 s), 6 bis 16 Segmente.
- Lange Videos: "laenge": "lang" (Querformat), 1200 bis 2200 Wörter (ca. 7 bis 13 Minuten). Unter 15 Minuten, darum
  geht das auch ohne Telefon-Bestätigung des Kanals.

Der Aufbau folgt dem bewährten Erklär-Muster: Frage als Haken, verbreiteter Irrtum, „Aber …“-Wendung, Beispiele, die sich
steigern, der Mechanismus mit echter Zahl, die Auflösung. Fakten mit zwei Quellen (Feld "quellen").
"""
import datetime as _dt
import linkfrei
import json
import os
import random

import cartoon

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "wissen")
HOURS = [13, 19]                 # zwei Sendeplätze am Tag (relax_wissen_hours)
LONG_WORDS_UNVERIFIED = 2200     # ohne bestätigten Kanal: sicher unter 15 Minuten

CHANNEL_DESCRIPTION = (
    "Wissen, das man sehen kann.\n\n"
    "Kurze animierte Erklärvideos über das Weltall, deinen Körper, die Erde und die Fragen, die man sich nachts stellt: "
    "Was passiert, wenn die Erde aufhört, sich zu drehen? Wie viele Zellen baut dein Körper pro Sekunde?\n\n"
    "Jede Zahl ist mit Quellen geprüft, die Quellen stehen in der Beschreibung. Bilder und Animationen sind selbst gezeichnet, "
    "die Stimme ist synthetisch.\n\nNeue Videos jeden Tag.")
CHANNEL_KEYWORDS = "wissen erklärt animation weltall körper physik biologie was wäre wenn wissenschaft"
DISCLOSURE = "Animation selbst gezeichnet, Stimme synthetisch. Zahlen mit Quellen geprüft (siehe oben)."

# ---------- Formate, Lernsystem und Gewinner-Nachbau (seit 09.12.2026, Julius: „lern system daraus, probiere what if oder
# geschichte oder erklärung, und wenn eins richtig gut performt, bau es nach und verbessere es mit neuem Thema“) ----------
ARTEN = {"erklaerung": "Erklärung („Wie viele …?“, „Warum …?“)",
         "whatif": "Was wäre, wenn …?",
         "geschichte": "Geschichte (wahre Geschichte erklärt)",
         "serie": "Wissenschaft hinter Filmen und Serien"}
GEWINNER_FAKTOR = 1.5      # ein Video gilt als Gewinner ab 1,5× dem Median der Aufrufe pro Tag
GEWINNER_MIN = 4           # erst ab so vielen bewerteten Shorts gibt es Gewinner
GEWINNER_SOFORT = 10000    # ab so vielen Aufrufen ist ein Video immer Gewinner

NAME = "Bohne erklärt"     # Vorschlag für den neuen Kanalnamen (Config relax_name, ändern geht nur in YouTube Studio)
NAMES = ["Bohne erklärt", "Frag die Bohne", "Bohnen-Wissen"]
BRAND_VARIANTS = {"A": "Weltall (lila, Planeten)", "B": "Körper (pink, Zellen)", "C": "Meer und Erde (blau)"}


def art(spec):
    """Format eines Wissen-Skripts: Feld "art", sonst aus dem Titel geraten (ältere Skripte)."""
    a = str(spec.get("art") or "").lower()
    if a in ARTEN:
        return a
    t = str(spec.get("title") or "").lower()
    if t.startswith(("was wäre", "was, wenn", "was passiert, wenn", "was passiert wenn", "was würde")):
        return "whatif"
    return "erklaerung"


def _rated(uploads, today):
    import entspannung
    by_slug = {s["slug"]: {**s, "_file": name} for name, s in scripts()}
    out = []
    for u in uploads or []:
        if not u.get("wissen") or u.get("short") is False:
            continue
        spec = by_slug.get(u["wissen"], {})
        out.append({**u, "art": u.get("art") or (art(spec) if spec else "erklaerung"),
                    "nachbau_ja": "ja" if (u.get("nachbau") or spec.get("nachbau")) else "nein",
                    "per_day": entspannung._per_day(u, today), "_file": spec.get("_file")})
    return out


def gewinner(uploads, today=None):
    """Die Shorts, die klar besser laufen als der Rest (ab 1,5× Median der Aufrufe pro Tag oder ab 10.000 Aufrufen).
    Vorlage für den Nachbau: gleicher Aufbau, besser gemacht, neues Thema (Regeln in CLAUDE.md)."""
    today = today or _dt.date.today()
    rated = [u for u in _rated(uploads, today) if u["per_day"] is not None]
    if not rated:
        return []
    days = sorted(u["per_day"] for u in rated)
    med = days[len(days) // 2] if len(days) % 2 else (days[len(days) // 2 - 1] + days[len(days) // 2]) / 2
    out = []
    for u in rated:
        f = u["per_day"] / med if med > 0 else 0
        if (len(rated) >= GEWINNER_MIN and f >= GEWINNER_FAKTOR) or (u.get("views") or 0) >= GEWINNER_SOFORT:
            out.append({"slug": u["wissen"], "title": u.get("title"), "art": u["art"], "views": u.get("views") or 0,
                        "per_day": round(u["per_day"], 1), "faktor": round(f, 1), "skript": f"wissen/{u['_file']}" if u.get("_file") else None})
    return sorted(out, key=lambda r: -r["per_day"])[:3]


def choose_art(uploads, options, today=None, n=0):
    """Welches Format kommt als Nächstes? Erst jedes einmal, dann Thompson-Verfahren nach Aufrufen pro Tag
    (wie Szene und Länge bei Quiet Corner): sichere Gewinner fast immer, knappe Rennen weiter testen."""
    import entspannung
    today = today or _dt.date.today()
    options = [o for o in (options if isinstance(options, list) else ARTEN) if o in ARTEN and o in options]
    if len(options) <= 1:
        return options[0] if options else None
    return entspannung._pick(options, _rated(uploads, today), "art", today, random.Random(500 + n))


def learn_rows(uploads, today=None):
    """Für den Reiter Quiet Corner: Format und Gewinner-Nachbau mit Aufrufen pro Tag und „x % sicher“."""
    import entspannung
    today = today or _dt.date.today()
    ups = _rated(uploads, today)
    out = {}
    for key, names in (("art", ARTEN), ("nachbau_ja", {"ja": "Gewinner nachgebaut", "nein": "Eigene Idee"})):
        ch = entspannung.chances(list(names), ups, key, today)
        rows = []
        for k, name in names.items():
            cnt, per_day, _, _ = entspannung.belief(ups, key, k, today)
            rows.append({"key": k, "name": name, "n": cnt, "per_day": round(per_day, 1) if per_day is not None else None,
                         "chance": round(100 * ch[k]) if k in ch and len(ch) > 1 else None})
        out[key] = rows
    return out


def words(spec):
    return sum(len(str(s.get("text", "")).split()) for s in spec.get("segments") or [])


def validate(spec):
    """Fehlerliste eines Wissen-Skripts (leer = in Ordnung)."""
    errs = list(cartoon.validate(spec))
    if spec.get("welt") != "flach":
        errs.append('Wissen-Skripte brauchen "welt": "flach"')
    if not cartoon.is_long(spec) and spec.get("format") != "wissen":
        errs.append('Shorts brauchen "format": "wissen", lange Videos "laenge": "lang"')
    if cartoon.is_long(spec) and words(spec) > 2600:
        errs.append("Langes Wissen-Video: höchstens 2600 Wörter (unter 15 Minuten)")
    if len(spec.get("quellen") or []) < 2:
        errs.append("mindestens 2 Quellen in quellen")
    if not spec.get("frage"):
        errs.append("Feld frage fehlt")
    t = str(spec.get("title") or "")
    if not t or len(t) > 70:
        errs.append("Titel fehlt oder ist länger als 70 Zeichen")
    if "–" in t or "—" in t:
        errs.append("kein Gedankenstrich im Titel")
    if spec.get("art") is not None and spec.get("art") not in ARTEN:
        errs.append("art muss eins sein von: " + ", ".join(ARTEN))
    return errs


def scripts():
    """Alle gültigen Skripte in wissen/, nach Dateiname sortiert: [(dateiname, spec)]."""
    out = []
    if not os.path.isdir(DIR):
        return out
    for name in sorted(os.listdir(DIR)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(DIR, name), encoding="utf-8") as f:
                spec = json.load(f)
        except (OSError, ValueError):
            continue
        spec.setdefault("slug", name[:-5])
        if not validate(spec):
            out.append((name, spec))
    return out


def pick(used, verified=True, uploads=None, today=None, n=0):
    """Nächstes ungesendetes Skript. Ohne bestätigten Kanal werden zu lange Videos übersprungen.
    Reihenfolge: 1. Nachbau eines aktuellen Gewinners, 2. ein langes Video, wenn das letzte über 6 Tage her ist,
    3. das Format, das der Lernmodus wählt (choose_art), daraus das älteste Skript."""
    used = set(used or [])
    today = today or _dt.date.today()
    cands = [s for _, s in scripts() if s["slug"] not in used
             and not (cartoon.is_long(s) and not verified and words(s) > LONG_WORDS_UNVERIFIED)]
    if not cands:
        return None
    if uploads is None:
        return cands[0]
    wins = {g["slug"] for g in gewinner(uploads, today)}
    for s in cands:
        if s.get("nachbau") in wins:
            return s
    longs = [s for s in cands if cartoon.is_long(s)]
    last_long = max((u.get("at") or "" for u in uploads if u.get("wissen") and u.get("short") is False), default="")
    if longs and (not last_long or (today - _dt.date.fromisoformat(last_long)).days > 6):
        return longs[0]
    shorts = [s for s in cands if not cartoon.is_long(s)] or cands
    a = choose_art(uploads, list(dict.fromkeys(art(s) for s in shorts)), today, n)   # Reihenfolge: ältestes Skript zuerst
    return next((s for s in shorts if art(s) == a), shorts[0])


def pending(used):
    used = set(used or [])
    return [s for _, s in scripts() if s["slug"] not in used]


def meta(spec):
    """Titel, Beschreibung und Tags für den Upload."""
    src = spec.get("quellen") or []
    desc = str(spec.get("description") or "").rstrip()
    if src and "Quellen" not in desc:
        desc += "\n\nQuellen:\n" + "\n".join(f"• {q}" for q in linkfrei.quellen(src))
    desc += "\n\n" + DISCLOSURE
    return {"title": spec["title"], "description": desc, "tags": (spec.get("tags") or [])[:15],
            "language": "de", "category": "27", "footer": "", "laenge": "lang" if cartoon.is_long(spec) else None}


def channel_description(name=None):
    name = name or NAME
    return CHANNEL_DESCRIPTION.replace("Wissen, das man sehen kann.", f"{name}: Wissen, das man sehen kann.", 1) + (
        "\n\nHier gibt es vier Arten von Videos: Erklärungen, „Was wäre, wenn …?“, wahre Geschichten und die Wissenschaft "
        "hinter Filmen und Serien (ohne Ausschnitte, alles selbst gezeichnet).")


# ---------- Neuer Auftritt: Banner, Profilbild, Wasserzeichen im eigenen Flat-Look (seit 09.12.2026) ----------
BRAND_THEMES = {"A": ("weltall", "saturn", "#1c1252", "#0a0726", "#6b4cff", "#ffcf3f"),
                "B": ("koerper", "zelle", "#3d0f45", "#150520", "#ff4f8b", "#ffcf3f"),
                "C": ("meer", "erde", "#0b3c70", "#04122c", "#2fd2ff", "#ffcf3f")}
SLOGAN = "Wissen, das man sehen kann"


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _still(scene, folder):
    """Ein Standbild (1920x1080) einer Szene der flachen Welt, ohne Untertitel."""
    spec = {"slug": "brand", "stil": "cartoon", "welt": "flach", "laenge": "lang", "title": "x", "stimmung": "neugierig", "niche": "Wissen",
            "segments": [{"text": ".", "szene": scene}, {"text": ".", "szene": scene}]}
    from PIL import Image
    return Image.open(cartoon.stills(spec, [2.5], folder)[0]).convert("RGB")


def _backdrop(w, h, top, bottom, glow, seed=3, glow_at=(0.5, 0.45)):
    from PIL import Image, ImageDraw, ImageFilter
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    t, b = _rgb(top), _rgb(bottom)
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(round(t[i] + (b[i] - t[i]) * k) for i in range(3)))
    halo = Image.new("L", (w, h), 0)
    r = int(min(w, h) * 0.55)
    ImageDraw.Draw(halo).ellipse([w * glow_at[0] - r, h * glow_at[1] - r, w * glow_at[0] + r, h * glow_at[1] + r], fill=70)
    img = Image.composite(Image.new("RGB", (w, h), _rgb(glow)), img, halo.filter(ImageFilter.GaussianBlur(r / 2.2)))
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(int(w * h / 9000)):
        x, y, s = rnd.random() * w, rnd.random() * h, rnd.choice((1, 1, 2, 2, 3))
        a = rnd.randint(110, 230)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(a, a, min(255, a + 20)))
    return img


def _feather(img, box, size, soft=0.18):
    """Ausschnitt mit weichem runden Rand (verschmilzt mit dem Hintergrund)."""
    from PIL import Image, ImageDraw, ImageFilter
    crop = img.crop(box).resize(size)
    m = Image.new("L", size, 0)
    pad = int(min(size) * soft)
    ImageDraw.Draw(m).ellipse([pad, pad, size[0] - pad, size[1] - pad], fill=255)
    return crop, m.filter(ImageFilter.GaussianBlur(pad * 0.8))


def _font(px):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(HERE, "cartoon", "web", "fonts", "Poppins-Bold.ttf"), px)


def _center_text(d, cx, y, text, font, fill, shadow=(0, 0, 0)):
    w = d.textlength(text, font=font)
    d.text((cx - w / 2 + 4, y + 6), text, font=font, fill=shadow)
    d.text((cx - w / 2, y), text, font=font, fill=fill)


def branding(out_dir, name=None):
    """Banner (2560x1440, Text im sicheren Bereich 1546x423 in der Mitte), Profilbild (800x800) je Variante A/B/C
    und ein Wasserzeichen (300x300, durchsichtig) für die langen Videos. Gibt {datei: pfad} zurück."""
    import tempfile
    from PIL import Image, ImageDraw
    name = name or NAME
    os.makedirs(out_dir, exist_ok=True)
    out = {}
    with tempfile.TemporaryDirectory(prefix="wissen-brand-") as tmp:
        heads = {}
        for v, (ort, body, top, bottom, glow, gold) in BRAND_THEMES.items():
            planet = _still({"typ": "planet", "ort": ort, "koerper": [{"name": body}]}, os.path.join(tmp, v + "p"))
            fig = _still({"typ": "figur", "ort": ort, "aktion": "zeigt", "gefuehl": "staunen", "figur": {"farbe": "blau"}},
                         os.path.join(tmp, v + "f"))
            # Banner
            W, H = 2560, 1440
            ban = _backdrop(W, H, top, bottom, glow, seed=ord(v))
            crop, m = _feather(planet, (560, 140, 1360, 940), (620, 620))
            ban.paste(crop, (200, 410), m)
            crop, m = _feather(fig, (700, 230, 1220, 750), (560, 560), soft=.1)
            ban.paste(crop, (1720, 430), m)
            d = ImageDraw.Draw(ban)
            f1 = _font(128 if len(name) <= 14 else 104)
            _center_text(d, W / 2, 548, name, f1, (255, 255, 255))
            _center_text(d, W / 2, 712, SLOGAN, _font(52), _rgb(gold))
            _center_text(d, W / 2, 792, "Neue Videos jeden Tag", _font(36), (210, 210, 235))
            p = os.path.join(out_dir, f"wissen-banner-{v}.jpg")
            ban.save(p, quality=92)
            out[os.path.basename(p)] = p
            # Profilbild: die Bohnen-Figur groß, staunend
            prof = _backdrop(800, 800, top, bottom, glow, seed=ord(v) + 9, glow_at=(.5, .42))
            crop, m = _feather(fig, (700, 200, 1220, 720), (720, 720), soft=.06)
            prof.paste(crop, (40, 70), m)
            p = os.path.join(out_dir, f"wissen-profil-{v}.png")
            prof.save(p)
            out[os.path.basename(p)] = p
            heads[v] = fig.crop((862, 280, 1062, 480))
        # Wasserzeichen: Bohnen-Kopf in weißem Ring (wirkt auf hellen und dunklen Bildern)
        S = 1200
        wm = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).ellipse([90, 90, S - 90, S - 90], fill=255)
        wm.paste(heads["A"].resize((S, S)).convert("RGBA"), (0, 0), mask)
        ImageDraw.Draw(wm).ellipse([60, 60, S - 60, S - 60], outline=(255, 255, 255, 255), width=60)
        p = os.path.join(out_dir, "wissen-wasserzeichen.png")
        wm.resize((300, 300), Image.LANCZOS).save(p)
        out[os.path.basename(p)] = p
    p = os.path.join(out_dir, "wissen-kanaltext.txt")
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"Name: {name}\n\n{channel_description(name)}\n\nStichwörter: {CHANNEL_KEYWORDS}\n")
    out[os.path.basename(p)] = p
    with open(os.path.join(out_dir, "wissen-name.txt"), "w", encoding="utf-8") as f:
        f.write(name)
    return out
