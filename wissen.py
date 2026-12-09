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
import json
import os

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


def pick(used, verified=True):
    """Nächstes ungesendetes Skript. Ohne bestätigten Kanal werden zu lange Videos übersprungen."""
    used = set(used or [])
    for _, spec in scripts():
        if spec["slug"] in used:
            continue
        if cartoon.is_long(spec) and not verified and words(spec) > LONG_WORDS_UNVERIFIED:
            continue
        return spec
    return None


def pending(used):
    used = set(used or [])
    return [s for _, s in scripts() if s["slug"] not in used]


def meta(spec):
    """Titel, Beschreibung und Tags für den Upload."""
    src = spec.get("quellen") or []
    desc = str(spec.get("description") or "").rstrip()
    if src and "Quellen" not in desc:
        desc += "\n\nQuellen:\n" + "\n".join(f"• {q}" for q in src)
    desc += "\n\n" + DISCLOSURE
    return {"title": spec["title"], "description": desc, "tags": (spec.get("tags") or [])[:15],
            "language": "de", "category": "27", "footer": "", "laenge": "lang" if cartoon.is_long(spec) else None}
