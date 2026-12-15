"""Doku zum Einschlafen: das neue Format von Quiet Corner (seit 30.11.2026, Julius: „komplett umbauen“).

Warum: Auf Quiet Corner kam kaum etwas an. Die reinen Klang-Videos (Regen, Kamin …) treten gegen tausende fast gleiche
Kanäle an, und die englischen Einschlaf-Geschichten waren immer mindestens 1 Stunde lang. Solange der Kanal nicht per
Telefon bestätigt ist (youtube.com/verify), lehnt YouTube alles über 15 Minuten ab, also kam fast nichts durch.
Bei 60 Sekunden Wissen laufen Fragen zum eigenen Körper und Alltag und ruhig erzählte Geschichten am besten. Auf Deutsch
gibt es bei „Doku zum Einschlafen“ viel weniger Kanäle als auf Englisch, und lange Videos bringen Wiedergabezeit
(4.000 Stunden fürs Partnerprogramm) und das meiste Werbegeld.

Darum jetzt nur noch ein Format, auf Deutsch: eine ruhig erzählte Wissens-Doku mit Kapiteln (Geschichte, Körper, Natur,
Weltall), Titel als Frage („Wie überlebten Wikinger den Winter?“), darunter leise die Quiet-Corner-Szene, die nach dem
letzten Kapitel bis zur vollen Stunde weiterläuft. Stimme: Thorsten (Piper, CC0), etwas langsamer. Bild und Kapitel-Karten
kommen aus sleephistory.py (Kapitel beginnen auf vollen Minuten, nur 60 s Bild werden gerendert).

Skripte: `doku/NNNN-kurzer-name.json`, eins pro Tag von der täglichen Skript-Aufgabe (Felder siehe CLAUDE.md und validate).
"""
import glob
import linkfrei
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("DOKU_DIR", os.path.join(HERE, "doku"))
SUFFIX = "Doku zum Einschlafen"
CH_MIN, CH_MAX = 300, 900        # Wörter je Kapitel
TOTAL_MIN = 2500                 # Wörter insgesamt (ca. 25 Minuten Stimme), besser 4.000 bis 8.000
TEASER_MIN, TEASER_MAX = 8, 30   # Wörter im Teaser-Satz (Stimme im Short)
MAX_PENDING = 4                  # mehr ungesendete Skripte schreibt die tägliche Aufgabe nicht
GERMAN = (" und ", " der ", " die ", " das ", " nicht ", " ist ")
BANNED = re.compile(r"\b(blutig\w*|blutbad|gemetzel|enthaupt\w*|leiche|leichen|folter\w*|abgeschlachtet)\b")
DISCLOSURE = ("Gesprochen mit einer künstlichen Stimme. Bild und Klang hat Quiet Corner selbst gemacht. "
              "Die Fakten sind mit zwei Quellen geprüft, Sagen werden als Sagen erzählt.")
TAGS = ["doku zum einschlafen", "dokumentation zum einschlafen", "geschichte zum einschlafen", "wissen zum einschlafen",
        "einschlafen", "einschlafhilfe", "hörbuch zum einschlafen", "ruhige stimme", "schnell einschlafen",
        "doku deutsch", "einschlafen doku"]
CHANNEL_DESCRIPTION = (
    "Ruhig erzählte Dokus zum Einschlafen. Jeden Abend eine neue Frage aus Geschichte, Natur, Weltall und dem eigenen "
    "Körper, langsam erklärt, mit leisem Regen, Kaminfeuer oder Lagerfeuer im Hintergrund. Nach dem letzten Kapitel läuft "
    "der Klang einfach weiter.\n\nKeine lauten Stellen, keine Werbung in der Erzählung, keine Musik von anderen. "
    "Gesprochen mit einer künstlichen Stimme, Bild und Klang sind selbst gemacht, die Fakten mit zwei Quellen geprüft.")
CHANNEL_KEYWORDS = "doku zum einschlafen, geschichte zum einschlafen, einschlafen, einschlafhilfe, wissen, ruhige stimme"


def scripts():
    out = []
    for p in sorted(glob.glob(os.path.join(DIR, "*.json"))):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and d.get("id") and d.get("title") and d.get("chapters"):
            out.append(d)
    return out


def pick(used_ids):
    """Nächste Doku, die noch nie lief (None, wenn keine neue da ist). Nie dieselbe zweimal."""
    used = set(used_ids or [])
    return next((h for h in scripts() if h["id"] not in used), None)


def pending(used_ids):
    used = set(used_ids or [])
    return sum(1 for h in scripts() if h["id"] not in used)


def words(h):
    return sum(len(str(c.get("text", "")).split()) for c in h.get("chapters", []))


def validate(h, scenes=None):
    """Fehlerliste für ein Skript (leer = gut)."""
    errs = []
    title = str(h.get("title", ""))
    if not title or len(title) > 70:
        errs.append("title: 1 bis 70 Zeichen (die App hängt „| Doku zum Einschlafen“ an)")
    if SUFFIX.lower() in title.lower() or "einschlafen" in title.lower():
        errs.append("title ohne „zum Einschlafen“ (hängt die App an)")
    if "—" in title or " - " in title:
        errs.append("title ohne Gedankenstrich")
    if scenes is not None and h.get("scene") not in scenes:
        errs.append("scene unbekannt")
    if len(h.get("sources") or []) < 2:
        errs.append("mindestens zwei Quellen (sources)")
    if not h.get("thumb") or len(str(h["thumb"]).split()) > 3:
        errs.append("thumb: höchstens 3 Wörter")
    t = len(str(h.get("teaser", "")).split())
    if not TEASER_MIN <= t <= TEASER_MAX:
        errs.append(f"teaser: {t} Wörter ({TEASER_MIN} bis {TEASER_MAX})")
    chs = h.get("chapters") or []
    if len(chs) < 3:
        errs.append("mindestens 3 Kapitel (YouTube-Kapitel brauchen 3)")
    for i, c in enumerate(chs):
        n = len(str(c.get("text", "")).split())
        if not c.get("title") or not c.get("icon"):
            errs.append(f"Kapitel {i + 1}: title und icon fehlen")
        if not CH_MIN <= n <= CH_MAX:
            errs.append(f"Kapitel {i + 1}: {n} Wörter ({CH_MIN} bis {CH_MAX})")
    if chs and words(h) < TOTAL_MIN:
        errs.append(f"insgesamt {words(h)} Wörter (mindestens {TOTAL_MIN})")
    text = " " + " ".join(str(c.get("text", "")) for c in chs).lower() + " "
    if chs and sum(text.count(w) for w in GERMAN) < 20:
        errs.append("Text ist nicht deutsch")
    if BANNED.search(text):
        errs.append("zu brutal für ein Einschlaf-Video")
    if "—" in text or " – " in text:
        errs.append("keine Gedankenstriche im Text (die Stimme stolpert)")
    if chs and not str(chs[-1].get("text", "")).rstrip().endswith("Gute Nacht."):
        errs.append("letztes Kapitel endet mit „Gute Nacht.“")
    return errs


def stunden(minutes):
    h = minutes / 60
    return (f"{int(h)} Stunde{'n' if h != 1 else ''}") if h == int(h) else f"{minutes} Minuten"


def title(h):
    t = f"{h['title']} | {SUFFIX} 🌙"
    return t if len(t) <= 100 else f"{h['title']} | {SUFFIX}"[:100]


def meta(h, idea, minutes, chapters):
    """Titel, Beschreibung (mit Kapiteln ab 0:00 und Quellen) und Tags, Deutsch."""
    import entspannung
    import sleephistory
    i = entspannung.IDEA[idea]
    klang = entspannung.KLANG_DE.get(i["scene"], "leisen Klängen")
    end = sum(c[2] for c in chapters) * 60
    lines = [f"{h['title']} Eine ruhig erzählte Doku zum Einschlafen. {h.get('about', '')}".strip(), "",
             f"Im Hintergrund hörst du {klang}. Nach dem letzten Kapitel läuft der Klang weiter "
             f"({stunden(minutes)} insgesamt), damit dich nichts aufweckt.", "", "Kapitel:"]
    lines += [f"{sleephistory.stamp(start * 60)} {t}" for start, t, _ in chapters]
    lines += [f"{sleephistory.stamp(end)} Nur noch {klang}", ""]
    if h.get("sources"):
        lines += ["Quellen: " + "; ".join(linkfrei.quellen(h["sources"])), ""]
    lines += [DISCLOSURE, "", "Jeden Abend eine neue Doku. Abonnieren, wenn du morgen wieder einschlafen willst.", "",
              "#dokuzumeinschlafen #einschlafen #wissen"]
    tags, total = [], 0
    topic = str(h.get("topic") or h["title"]).lower()
    for t in [topic, f"{topic} doku"] + TAGS + [str(x).lower() for x in h.get("tags", [])]:
        if t and t not in tags and total + len(t) + 3 <= 480:
            tags.append(t)
            total += len(t) + 3
    return {"title": title(h), "description": "\n".join(lines), "tags": tags, "thumb_text": h.get("thumb"),
            "language": "de", "category": "27"}


def teaser_meta(h, minutes, video_id):
    """Titel und Beschreibung für den Teaser-Short, verweist auf die lange Doku."""
    t = h["title"] if len(h["title"]) <= 90 else h["title"][:90]
    return {"title": f"{t} 🌙",
            "description": f"{h.get('teaser', '')}\n\nDie ganze Doku zum Einschlafen ({stunden(minutes)}) "
                           f"findest du auf dem Kanal.\n\n{DISCLOSURE}",
            "tags": TAGS[:6], "language": "de", "category": "27"}
