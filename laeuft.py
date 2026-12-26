"""„Was läuft“ (Zentrale > Was läuft, 24.12.2026, Julius' Wunsch): alle Kanäle nebeneinander, die besten Videos, Treffer, ein klares Urteil.

Rechnet nur mit Zahlen, die schon da sind (kein Netz). Die Kanäle vom PC und Schiefstadt kommen aus gewinner.py, Hauptkanal, Clipi und
Englisch aus den Uploads der App. Bei diesen drei zählen nur die letzten 30 Tage, sonst entscheiden alte Videos über den Kanal von heute.
Es wird nichts abgeschaltet: das Urteil ist ein Rat, entscheiden tut Julius.
„Hier schalten die Leute ab“ kommt aus dranbleiben.py (nur Kanäle, die Julius einmal bei Google freigegeben hat).
"""
import datetime
import time

import dranbleiben
import durchblick_inbox as di
import gewinner
import kanal_lernen
import store

FENSTER = 30 * 86400        # Hauptkanal, Clipi, Englisch: so weit zurück zählen Videos fürs Urteil
FRISCH = 14 * 86400         # „Die besten Videos“
TOP = 5
HALTEN = 120                # Sekunden: die Zentrale fragt oft, gerechnet wird nur alle 2 Minuten
TEXT = {"weiter": "Läuft gut. Mehr von derselben Sorte.", "offen": "Weder gut noch schlecht. Letztes Urteil nach {bis} Videos, jetzt {n}.",
        "aendern": "Mittelmäßig. Anderes Thema oder anderen Einstieg testen.", "sammelt": "{n} von {bis} Videos gezählt.",
        "stopp": "Läuft nicht. Besser eine andere Nische auf diesem Kanal."}
RANG = {"weiter": 0, "offen": 1, "aendern": 2, "sammelt": 3, "stopp": 4}
_letzte = {}


def _zeit(x):
    try:
        d = datetime.datetime.fromisoformat(str(x).replace("Z", "+00:00"))
        return (d if d.tzinfo else d.astimezone()).timestamp()
    except ValueError:
        return 0.0


def _alt(u, now):
    """Upload aus state.json oder en.json in derselben Form wie gewinner.videos."""
    zeit, n = _zeit(u.get("posted_at")), int(u.get("views") or 0)
    return {"id": u.get("video_id"), "titel": u.get("title") or "", "zeit": zeit, "aufrufe": n, "reif": n if zeit and now - zeit >= gewinner.REIF else None,
            "weiter": u.get("weiter_pct"), "lang": bool(u.get("lang")), "marks": u.get("marks") or [], "saetze": u.get("sentences") or [], "dauer": u.get("duration")}


def _englisch():
    """en.json kennt nur Titel und Länge. Die Sätze stehen im Skript, wann sie kommen, wird geschätzt."""
    import en
    skripte = {s["slug"]: s for _, s in en.scripts()}
    mit = lambda u, s: {**u, "marks": store.sentence_marks(s), "sentences": [x["text"].replace("*", "") for x in s["segments"]]}  # noqa: E731
    return [mit(u, skripte[u["slug"]]) if u.get("slug") in skripte else u for u in en.load()["uploads"]]


def videos(ersatz=(), now=None):
    """sammeln() mit allem, was die App gespeichert hat."""
    return sammeln(store.posted_items(), _englisch(), now or time.time(), ersatz)


def sammeln(posted, en_uploads, now, ersatz=()):
    """{Kanal: Videos, älteste zuerst}. ersatz: PC-Kanäle ohne eigenen Kanal, die gerade auf Englisch mitlaufen."""
    frisch = lambda vs: [v for v in vs if now - v["zeit"] <= FENSTER]  # noqa: E731
    clip = lambda u: u.get("kind") == "clip" or u.get("channel") == "clips"  # noqa: E731
    je = {"haupt": frisch(_alt(u, now) for u in posted if not clip(u)), "clipi": frisch(_alt(u, now) for u in posted if clip(u)),
          "en": frisch(_alt(u, now) for u in en_uploads)}
    states = store.read(di.STATE_FILE, {}) or {}
    for k, d in di.KANAELE.items():        # Shorts aus langen Geschichten („zu“) laufen auf demselben YouTube-Kanal
        ziel = d.get("auf") or ("en" if k in ersatz else d.get("zu", k))
        je.setdefault(ziel, []).extend({**v, "weiter": None, "lang": bool(d.get("lang"))} for v in gewinner.videos(k, states))
    zahlen = dranbleiben.zahlen()
    for v in (v for vs in je.values() for v in vs if v["weiter"] is None):
        v["weiter"] = (zahlen.get(v["id"]) or {}).get("weiter_pct")
    return {k: sorted((v for v in vs if v["id"] and v["zeit"]), key=lambda v: v["zeit"]) for k, vs in je.items()}


def rat(u):
    """Aus dem Urteil von gewinner.urteil: weiter | offen | aendern | sammelt | stopp."""
    if u["stand"] == "mittel":
        return "offen" if u["n"] < u["bis"] else "aendern"
    return {"laeuft": "weiter", "laeuft_nicht": "stopp"}.get(u["stand"], "sammelt")


def _trend(reif):
    """Die letzten 10 Videos gegen die 10 davor (Mitte), 1.0 = gleich. None, solange es zu wenige sind."""
    davor = gewinner.mitte(reif[-20:-10]) if len(reif) >= 15 else 0
    return round(gewinner.mitte(reif[-10:]) / davor, 2) if davor else None


def kanal(kid, vids):
    """Eine Zeile. Beurteilt wird, wofür der Kanal da ist: lange Kanäle nach den langen Videos, alle anderen nach den Shorts."""
    zaehlt = [v for v in vids if v["lang"] == bool((di.KANAELE.get(kid) or {}).get("lang"))]
    u, reif = gewinner.urteil(zaehlt, *gewinner.grenzen(kid)), [v["reif"] for v in zaehlt if v["reif"] is not None]
    weiter = [v["weiter"] for v in zaehlt if v["weiter"]]
    best = max(vids, key=lambda v: v["aufrufe"], default=None)
    return {"id": kid, "videos": len(vids), "n": u["n"], "bis": u["bis"], "rat": rat(u), "text": TEXT[rat(u)].format(**u),
            "mitte": round(gewinner.mitte(reif)) if reif else None, "trend": _trend(reif), "weiter": round(gewinner.mitte(weiter)) if len(weiter) >= 3 else None,
            "best": {k: best[k] for k in ("id", "titel", "aufrufe")} if best and best["aufrufe"] else None}


def bauen(je, da, now):
    """je: {Kanal: Videos} aus sammeln, da: ids der verbundenen Kanäle. {ziel, treffer, naechstes, top, dran, kanaele} für die Zentrale."""
    je = {k: vs for k, vs in je.items() if k in da}
    alle = sorted(({"kanal": k, **{f: v[f] for f in ("id", "titel", "zeit", "aufrufe")}} for k, vs in je.items() for v in vs
                   if v["aufrufe"] and now - v["zeit"] <= FENSTER), key=lambda v: -v["aufrufe"])
    return {"ziel": gewinner.TIKTOK_AB, "treffer": [v for v in alle if v["aufrufe"] >= gewinner.TIKTOK_AB][:3], "naechstes": alle[0] if alle else None,
            "top": [v for v in alle if now - v["zeit"] <= FRISCH][:TOP], "dran": dranbleiben.zeigen(je, sorted(je, key=lambda k: -len(je[k]))),
            "lernen": kanal_lernen.tabelle(),
            "kanaele": sorted((kanal(k, vs) for k, vs in je.items()), key=lambda k: (RANG[k["rat"]], -(k["mitte"] or 0), -k["n"]))}


def zeigen(kanaele, now=None):
    """Für das Dashboard. kanaele: ablauf.channels (sagt, was verbunden ist und welcher Kanal gerade woanders mitläuft)."""
    now = now or time.time()
    da = tuple(k["id"] for k in kanaele if k.get("youtube") and k.get("connected") and not k.get("ueber"))
    ersatz = tuple(k["id"] for k in kanaele if k.get("ueber"))
    if _letzte.get("fuer") != (da, ersatz) or not 0 <= now - _letzte.get("um", 0) < HALTEN:
        _letzte.update(fuer=(da, ersatz), um=now, daten=bauen(videos(ersatz, now), da, now))
    return _letzte["daten"]


def frisch():
    """Neue Zuschauer-Zahlen sind da: beim nächsten Mal sofort neu rechnen."""
    _letzte.clear()
