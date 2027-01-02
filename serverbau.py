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
import elevenlabs
import gewinner
import kanal_lernen
import linkfrei
import nachschub
import stimmen
import store
from pc import anfang

ORDNER, LANG = "ps1/skripte", "ps1/lang"
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps1", "skripte")
DIR_LANG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps1", "lang")
STATE_FILE = "serverbau.json"     # {Skript: {versuche, fehler, zeit}}
TAGE = 2                          # so viele Tage Vorrat an fertigen Videos (mindestens eins: lange Videos kommen nur einmal pro Woche)
VERSUCHE, PAUSE = 2, 3 * 3600     # so oft wird ein Skript probiert, mit so viel Abstand


def kanaele():
    return [k for k, v in di.KANAELE.items() if v.get("server")]


def name(kanal):
    return di.KANAELE[kanal]["name"]


def skripte(kanal):
    """Alle lesbaren Skripte des Kanals, Nummer aufsteigend. Shorts-Reihe („zu“): die Shorts aller langen Geschichten, die schon online sind."""
    zu, out = di.KANAELE[kanal].get("zu"), []
    if zu:
        from ps1 import film
        online = {n for n, v in (store.read(di.STATE_FILE, {}) or {}).items() if v.get("status") == "hochgeladen"}
        for d in skripte(zu):
            if d["datei"] in online:
                try:
                    out += [k for k in film.kurz(d) if di.valid_name(k["datei"]) and k["datei"].startswith(kanal + "-")]
                except (IndexError, KeyError, TypeError, AttributeError):      # kaputte Liste: nur die Shorts fallen aus
                    continue
        return out
    for p in nachschub.dateien(*((LANG, DIR_LANG) if di.KANAELE[kanal].get("lang") else (ORDNER, DIR))):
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
    """offen(), Varianten der Gewinner zuerst (bester Gewinner vorn), dann nach dem, was bei Titel und Einstieg gut läuft (kanal_lernen.py)."""
    fam = [g["familie"] for g in gewinner.aktiv(gewinner.videos(kanal))]
    return sorted(kanal_lernen.sortieren(kanal, offen(kanal)), key=lambda s: fam.index(s["variante_von"]) if s.get("variante_von") in fam else len(fam))


def vorrat(kanal):
    """Fertige Videos, die noch nicht online sind (geplant oder warten auf Julius)."""
    states = store.read(di.STATE_FILE, {}) or {}
    return sum(1 for v in states.values() if v.get("status") == "geplant" and v.get("kanal") == kanal) + sum(1 for p in di.pending() if p["kanal"] == kanal)


def naechstes(now=None):
    """(Kanal, Skript) für das nächste Video oder None. Der Kanal mit dem kleinsten Vorrat (in Tagen) kommt zuerst."""
    now = now or time.time()
    dran, cfg, still = [], store.config(), stimmen.ausgefallen()
    for k in kanaele():
        if still and stimmen.nur_eleven(cfg, k):      # ElevenLabs geht gerade nicht: in einer Stunde wieder, (bei leerem Guthaben ist nur_eleven aus)
            continue
        e = di.einstellungen(k)
        v, am_tag = vorrat(k), di.am_tag(k)
        if e["pause"] or v >= max(1, TAGE * am_tag):
            continue
        gerade = store.read(STATE_FILE, {}) or {}
        for s in reihe(k):
            if now - (gerade.get(s["datei"]) or {}).get("zeit", 0) > PAUSE:
                dran.append((v / am_tag, k, s))
                break
    return min(dran, key=lambda x: x[0])[1:] if dran else None


def _zeit(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def katzenfrage(sk):
    """Eine Zeile zum Suchen der Katze (Markenzeichen), nur wenn sie wirklich im Video sitzt."""
    from ps1 import film
    if sk.get("fest") or not film.verstecke_katze(sk, [dict(s) for s in sk.get("szenen") or []]):
        return ""
    return "Did you spot the cat with the blue bucket?" if sk.get("sprache") == "en" else "Hast du die Katze mit dem blauen Eimer gefunden?"


def _zeiten(mp4):
    """{dauer, saetze} aus der Datei neben dem Video (ps1/film.py), leer, wenn sie fehlt."""
    try:
        with open(mp4[:-4] + ".json", encoding="utf-8") as f:
            d = json.load(f)
        return {k: d[k] for k in ("dauer", "saetze") if d.get(k)}
    except (OSError, ValueError):
        return {}


def beschreibung(sk, mp4):
    """Beschreibung eines langen Videos: Text, Kapitel (YouTube macht daraus Sprungmarken) und die Namen der Quellen, nie eine Adresse."""
    en = sk.get("sprache") == "en"
    try:
        with open(mp4[:-4] + ".json", encoding="utf-8") as f:
            kap = json.load(f)["kapitel"]
    except (OSError, ValueError, KeyError):
        kap = []
    teile = [sk.get("beschreibung", ""), katzenfrage(sk)]
    if kap:
        teile.append(("Chapters" if en else "Kapitel") + ":\n" + "\n".join(f"{_zeit(s)} {t}" for s, t in kap))
    if sk.get("quellen"):
        teile.append(("Sources" if en else "Quellen") + ":\n" + "\n".join("• " + q for q in linkfrei.quellen(sk["quellen"])))
    return "\n\n".join(t for t in teile if t)[:4900]


def baue(kanal, sk, tts, cfg):
    """Video bauen und in die Annahmestelle legen. Gibt {ok, status, …} oder {ok: False, fehler}."""
    from ps1 import film
    ordner = store.path("serverbau")
    shutil.rmtree(ordner, ignore_errors=True)
    sk = anfang.nehmen(sk, kanal_lernen.anfang(sk))
    wer = kanal_lernen.erzaehler(kanal) if stimmen.nur_eleven(cfg, kanal) else None      # testet der Kanal gerade zwei Stimmen?
    sk = {**sk, "erzaehler": wer} if wer else sk
    try:
        mp4 = film.baue(sk, ordner, tts=tts, cfg=cfg)
        if stimmen.nur_eleven(cfg, kanal):      # mit der Ersatz-Stimme gebaut heißt nicht, dass ElevenLabs wieder geht
            stimmen.ausfall("")
        meta = {k: sk[k] for k in ("datei", "titel", "titel_b", "beschreibung", "tags", "frage", "variante_von", "laenge", "ausschnitt", "anfang", "erzaehler") if sk.get(k)}
        meta.update(_zeiten(mp4))
        if sk.get("laenge") == "lang":
            meta["beschreibung"] = beschreibung(sk, mp4)
        else:
            ganz = ("The whole story is on the channel." if sk.get("sprache") == "en" else "Die ganze Geschichte gibt es auf dem Kanal.") if sk.get("ausschnitt") else ""
            meta["beschreibung"] = "\n".join(q for q in (sk.get("beschreibung"), ganz, katzenfrage(sk)) if q)
        return di.aufnehmen({**meta, "kanal": kanal, "sprache": sk.get("sprache", "de"), "kategorie": str(sk.get("kategorie") or ("27" if sk.get("laenge") == "lang" or sk.get("ausschnitt") else "24")), "fuer_kinder": False}, mp4)
    except elevenlabs.Wartet as e:      # am Skript liegt es nicht, der Versuch zählt nicht
        stimmen.ausfall(str(e))
        return {"ok": False, "wartet": True, "fehler": str(e)}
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
    return {name(k): (bool(di.zugang(k)) and not di.einstellungen(k)["pause"], len(offen(k)) + vorrat(k), di.am_tag(k)) for k in kanaele()
            if not di.KANAELE[k].get("zu")}
