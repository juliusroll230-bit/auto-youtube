"""Wie viel Stimme ist noch da? (seit 24.12.2026)

Liest alle 6 Stunden das Guthaben bei ElevenLabs und rechnet aus, ob es bis zum nächsten Monat reicht. Ist es leer, spricht überall die
eingebaute Stimme (stimmen.leer), darum warnt die App vorher aufs Handy. Nur lesen, das kostet kein Guthaben.
Der Schlüssel braucht dafür bei „User“ das Recht „Read“. Er steht nie in guthaben.json, in Meldungen oder Logs.
"""
import datetime as dt
import json
import time
import urllib.error
import urllib.request

import push
import stimmen
import store

URL = "https://api.elevenlabs.io/v1/user/subscription"
DATEI = "guthaben.json"
ALLE = 6 * 3600   # so oft wird gelesen
TAGE = 7          # so weit zurück misst die App, wie schnell das Guthaben weggeht (ein langes Video am Samstag zählt mit)
SICHER = 3        # erst nach so vielen Tagen Messung warnt sie wegen des Tempos
PUFFER = 2        # Tage: erst so kurz vor dem neuen Guthaben leer, das lohnt keine Warnung
WENIG = 15        # Prozent: darunter warnt sie auf jeden Fall
RECHT = "Der Schlüssel darf das Guthaben nicht lesen. Bei elevenlabs.io unter API Keys den Schlüssel bearbeiten und bei „User“ auf „Read“ stellen."


def _fragen(key):
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"xi-api-key": key}), timeout=20) as r:
        return json.load(r)


def faellig(jetzt=None):
    return (jetzt or time.time()) - store.read(DATEI, {}).get("versucht", 0) > ALLE


_probe = 0


def netz_zurueck(key, jetzt=None):
    """War ElevenLabs „nicht erreichbar“ (Server ohne Internet), alle 5 Minuten kostenlos nachfragen und die Störung dann wegnehmen.
    Sonst bleibt die Zentrale bis zu einem Tag rot, obwohl das Netz längst wieder da ist."""
    global _probe
    jetzt = jetzt or time.time()
    if not key or jetzt - _probe < 300 or "nicht erreichbar" not in stimmen.ausgefallen(86400) or stimmen.ausgefallen(300):
        return False
    _probe = jetzt
    try:
        _fragen(key)
    except urllib.error.HTTPError as e:
        if e.code >= 500:          # der Dienst selbst ist gestört
            return False
    except (OSError, ValueError):
        return False
    stimmen.ausfall("")
    return True


def vergessen():
    """Neuer Schlüssel: alte Messwerte gehören vielleicht zu einem anderen Konto."""
    store.write(DATEI, {})


def holen(key, jetzt=None):
    """Den Stand lesen und merken. Klappt es gerade nicht, bleibt der letzte Stand stehen."""
    jetzt = int(jetzt or time.time())
    alt = store.read(DATEI, {})
    try:
        a = _fragen(key)
        weg, grenze, neu_am = int(a["character_count"]), int(a["character_limit"]), int(a.get("next_character_count_reset_unix") or 0)
    except urllib.error.HTTPError as e:
        text = e.read(2000).decode("utf-8", "replace") if e.fp else ""
        store.write(DATEI, {**alt, "versucht": jetzt, "fehler": RECHT if "missing_permissions" in text else alt.get("fehler", "")})
        return
    except (OSError, ValueError, KeyError, TypeError):
        store.write(DATEI, {**alt, "versucht": jetzt})
        return
    # Verbrauch zusammenzählen: nach dem Monatswechsel fängt ElevenLabs wieder bei 0 an, das Tempo soll trotzdem stimmen
    dazu = 0 if "weg" not in alt else weg - alt["weg"] if weg >= alt["weg"] else weg
    gesamt = alt.get("gesamt", 0) + dazu
    punkte = [p for p in alt.get("punkte", []) if jetzt - p[0] <= TAGE * 86400] + [[jetzt, gesamt]]
    store.write(DATEI, {"versucht": jetzt, "zeit": jetzt, "weg": weg, "grenze": grenze, "neu_am": neu_am, "gesamt": gesamt, "punkte": punkte})


def _tag(unix):
    d = dt.datetime.fromtimestamp(unix, store.TZ)
    return f"{d.day}.{d.month}."


def _zahl(n):
    return f"{n:,}".replace(",", ".")


def stand():
    """Für Zentrale und Baukasten: Rest, Prozent, Tempo am Tag, reicht es, dazu ein fertiger Satz. {} = noch nichts gelesen."""
    d = store.read(DATEI, {})
    if d.get("fehler"):
        return {"fehler": d["fehler"], "text": d["fehler"]}
    if not d.get("grenze"):
        return {}
    rest = max(0, d["grenze"] - d["weg"])
    aus = {"rest": rest, "grenze": d["grenze"], "prozent": round(100 * rest / d["grenze"]), "neu_am": d["neu_am"], "tage": 0}
    text = f"{_zahl(rest)} von {_zahl(d['grenze'])} Credits übrig."
    wann = f" Neues Guthaben kommt am {_tag(d['neu_am'])}" if d["neu_am"] else ""
    erster, letzter = d["punkte"][0], d["punkte"][-1]
    aus["tage"] = round((letzter[0] - erster[0]) / 86400, 1)
    if aus["tage"] < 1:
        return {**aus, "text": text + wann + " Nach einem Tag weiß die App, ob das reicht."}
    tempo = (letzter[1] - erster[1]) / aus["tage"]
    leer = d["zeit"] + rest / tempo * 86400 if tempo > 0 else None
    aus["je_tag"] = round(tempo)
    aus["reicht"] = not (leer and d["neu_am"] and leer < d["neu_am"] - PUFFER * 86400)
    if aus["reicht"]:
        return {**aus, "text": text + (wann + ", das reicht." if wann else "")}
    return {**aus, "leer_am": int(leer), "text": f"{text} Bei {_zahl(aus['je_tag'])} am Tag ist es am {_tag(leer)} leer.{wann}"}


def gefuehl_drin(jetzt=None):
    """Reicht das Guthaben auch für die teurere Stimme mit Gefühl? Nur wenn nach dem Tempo der letzten Tage bis zum neuen Guthaben
    noch ein Fünftel übrig bliebe. Ohne Messung: nein."""
    s = stand()
    if not s.get("je_tag") or not s.get("neu_am"):
        return False
    tage = max(0.0, (s["neu_am"] - (jetzt or time.time())) / 86400)
    return s["prozent"] >= WENIG and s["rest"] > 1.2 * s["je_tag"] * tage


def knapp(s):
    """Muss jemand etwas tun? Für die Farbe im Baukasten."""
    return s.get("reicht") is False or s.get("prozent", 100) < WENIG


def pruefen(jetzt=None):
    """Lesen und warnen, je Monat höchstens einmal wegen des Tempos und einmal, wenn es fast leer ist."""
    key = store.config().get("eleven_key")
    if not key:
        return
    holen(key, jetzt)
    s = stand()
    if "rest" not in s or s["neu_am"] - (jetzt or time.time()) < PUFFER * 86400:
        return
    art = "leer" if s["prozent"] < WENIG else "tempo" if s.get("reicht") is False and s["tage"] >= SICHER else ""
    if art:
        push.alert(f"guthaben:{art}:{s['neu_am']}", f"Stimmen-Guthaben: {s['text']} Ist es leer, spricht die eingebaute Stimme, bis das neue kommt.", tag="microphone")
