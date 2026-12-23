"""Videos, die der Server selbst baut (seit 23.12.2026, Julius: „das alles automatisiert durchlaufen kann“).

Kanäle mit „server“ in durchblick_inbox.KANAELE brauchen den PC nicht: aus dem nächsten Skript in ps1/skripte/ (Image, main oder der Zweig
claude/skripte) wird ein Video, es kommt in dieselbe Annahmestelle wie die Videos vom PC und geht zum nächsten Sendeplatz online.
Hat ein Video 10.000 Aufrufe (gewinner.py), kommen zuerst die Skripte dran, die eine Variante davon sind („variante_von“).
"""
import json
import os
import shutil
import time

import durchblick_inbox as di
import gewinner
import nachschub
import store

ORDNER = "ps1/skripte"
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps1", "skripte")
STATE_FILE = "serverbau.json"     # {Skript: {versuche, fehler, zeit}}
TAGE = 2                          # so viele Tage Vorrat an fertigen Videos
VERSUCHE, PAUSE = 2, 3 * 3600     # so oft wird ein Skript probiert, mit so viel Abstand


def kanaele():
    return [k for k, v in di.KANAELE.items() if v.get("server")]


def name(kanal):
    return di.KANAELE[kanal]["name"]


def skripte(kanal):
    """Alle lesbaren Skripte des Kanals, Nummer aufsteigend."""
    out = []
    for p in nachschub.dateien(ORDNER, DIR):
        n = os.path.basename(p)[:-5]
        if not n.startswith(kanal + "-") or not di.valid_name(n):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and d.get("titel") and (d.get("szenen") or d.get("fest")):
            out.append({**d, "datei": n})
    return out


def offen(kanal):
    """Skripte ohne Video, die noch versucht werden dürfen."""
    da = {f[:-5] for f in os.listdir(di.inbox_dir()) if f.endswith(".json")} | set(store.read(di.STATE_FILE, {}) or {})
    kaputt = store.read(STATE_FILE, {}) or {}
    return [s for s in skripte(kanal) if s["datei"] not in da and (kaputt.get(s["datei"]) or {}).get("versuche", 0) < VERSUCHE]


def reihe(kanal):
    """offen(), Varianten der Gewinner zuerst (bester Gewinner vorn)."""
    fam = [g["familie"] for g in gewinner.aktiv(gewinner.videos(kanal))]
    return sorted(offen(kanal), key=lambda s: fam.index(s["variante_von"]) if s.get("variante_von") in fam else len(fam))


def vorrat(kanal):
    """Fertige Videos, die noch nicht online sind (geplant oder warten auf Julius)."""
    states = store.read(di.STATE_FILE, {}) or {}
    return sum(1 for v in states.values() if v.get("status") == "geplant" and v.get("kanal") == kanal) + sum(1 for p in di.pending() if p["kanal"] == kanal)


def naechstes(now=None):
    """(Kanal, Skript) für das nächste Video oder None. Der Kanal mit dem kleinsten Vorrat (in Tagen) kommt zuerst."""
    now = now or time.time()
    dran = []
    for k in kanaele():
        e = di.einstellungen(k)
        v, am_tag = vorrat(k), max(1, len(e["slots"]))
        if e["pause"] or v >= TAGE * am_tag:
            continue
        gerade = store.read(STATE_FILE, {}) or {}
        for s in reihe(k):
            if now - (gerade.get(s["datei"]) or {}).get("zeit", 0) > PAUSE:
                dran.append((v / am_tag, k, s))
                break
    return min(dran, key=lambda x: x[0])[1:] if dran else None


def baue(kanal, sk, tts, cfg):
    """Video bauen und in die Annahmestelle legen. Gibt {ok, status, …} oder {ok: False, fehler}."""
    from ps1 import film
    ordner = store.path("serverbau")
    shutil.rmtree(ordner, ignore_errors=True)
    try:
        mp4 = film.baue(sk, ordner, tts=tts, cfg=cfg)
        meta = {k: sk[k] for k in ("datei", "titel", "beschreibung", "tags", "frage", "variante_von") if sk.get(k)}
        return di.aufnehmen({**meta, "kanal": kanal, "sprache": sk.get("sprache", "de"), "kategorie": str(sk.get("kategorie") or "24"), "fuer_kinder": False}, mp4)
    except Exception as e:  # noqa: BLE001
        text = str(e).replace((cfg or {}).get("eleven_key") or "\0", "…")[:300]
        with store.LOCK:
            data = store.read(STATE_FILE, {}) or {}
            alt = data.get(sk["datei"]) or {}
            data[sk["datei"]] = {"versuche": alt.get("versuche", 0) + 1, "fehler": text, "zeit": time.time()}
            store.write(STATE_FILE, data)
        return {"ok": False, "fehler": text}
    finally:
        shutil.rmtree(ordner, ignore_errors=True)


def stand():
    """Für den Skript-Wächter: {Name: (sendet gerade, Skripte ohne Video + fertige Videos, Videos am Tag)}."""
    return {name(k): (bool(di.zugang(k)) and not di.einstellungen(k)["pause"], len(offen(k)) + vorrat(k), len(di.einstellungen(k)["slots"])) for k in kanaele()}
