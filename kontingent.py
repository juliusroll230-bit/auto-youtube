"""Wie viele Videos heute noch hochgehen können (25.12.2026).

YouTube lässt alle Kanäle der Zentrale zusammen 100 Videos am Tag hochladen, ein Topf für die ganze App. Der Tag beginnt bei YouTube um
Mitternacht in Kalifornien, bei uns meistens um 9 Uhr. Früher kannte die App nur den Hauptkanal und Clipi. Inzwischen laden über zehn Kanäle hoch,
darum zählt yt.upload jeden Versuch hier mit, und Clipi lässt allen anderen ihre Plätze frei (store.clipi_room).
Ist der Topf leer, bleiben Videos geplant und gehen nach 9 Uhr raus (durchblick_inbox.upload_due). Das ist dann kein Fehler am Video.
"""
import datetime as dt
import time
from zoneinfo import ZoneInfo

import store

DATEI = "kontingent.json"
KALIFORNIEN = ZoneInfo("America/Los_Angeles")


def _dort(jetzt=None):
    return dt.datetime.fromtimestamp(jetzt or time.time(), KALIFORNIEN)


def neu_um(jetzt=None):
    """Der Zeitpunkt, ab dem YouTube wieder Videos annimmt."""
    return dt.datetime.combine(_dort(jetzt).date() + dt.timedelta(days=1), dt.time(), KALIFORNIEN).timestamp()


def _lesen(jetzt=None):
    d, tag = store.read(DATEI, {}) or {}, _dort(jetzt).date().isoformat()
    return d if d.get("tag") == tag else {"tag": tag, "n": 0}


def zaehlen(jetzt=None, voll=False):
    """Ein Versuch mehr. voll=True: YouTube hat gerade gesagt, dass für heute Schluss ist."""
    with store.LOCK:
        d = _lesen(jetzt)
        store.write(DATEI, {**d, "voll": True} if voll else {**d, "n": d["n"] + 1})


def heute(jetzt=None):
    return _lesen(jetzt)["n"]


def reserviert(cfg, jetzt=None):
    """Plätze, die bis zum neuen Topf noch andere Kanäle brauchen: geplante Videos vom PC und Server und der englische Kanal."""
    import durchblick_inbox as di
    jetzt, ende = jetzt or time.time(), neu_um(jetzt)
    n = sum(1 for v in (store.read(di.STATE_FILE, {}) or {}).values() if v.get("status") == "geplant" and v.get("zeit") and v["zeit"] < ende)
    if cfg.get("en_token") and cfg.get("en_on", True):
        da = dt.datetime.fromtimestamp(jetzt, store.TZ)
        n += sum(1 for h in cfg.get("en_hours") or [] if jetzt < da.replace(hour=int(h), minute=0, second=0, microsecond=0).timestamp() < ende)
    return n


def stand(jetzt=None):
    """Für die Zentrale."""
    d = _lesen(jetzt)
    return {"heute": d["n"], "von": store.PROJECT_DAILY, "voll": bool(d.get("voll")) or d["n"] >= store.PROJECT_DAILY,
            "neu": dt.datetime.fromtimestamp(neu_um(jetzt), store.TZ).strftime("%H:%M")}
