"""Titel und Einstiege der neuen Kanäle (seit 24.12.2026, Julius: „haben wir diese Ideen schon alle eingebaut, mit einem richtigen Lernsystem“).

Der Hauptkanal lernt schon lange (learn.py), die Kanäle aus durchblick_inbox.KANAELE kannten nur „Gewinner ab 10.000“ (gewinner.py).
Hier zählt jedes Video: Welche Art Titel und welche Art erster Satz bringt mehr Aufrufe als die anderen Videos desselben Kanals aus denselben Tagen?
Alle Kurzvideo-Kanäle lernen zusammen, sonst dauert es mit 1 bis 5 Videos am Tag Wochen.

- Zwei Titel je Skript („titel“ und „titel_b“, verschiedene Art): Beim Hochladen nimmt die App einen davon (titel()), erst jede Art zweimal, dann meist die bessere.
- Zwei Anfänge je Skript („anfang_b“, pc/anfang.py): genauso, nur schon vor dem Bauen (anfang()). Hier zählt neben den Aufrufen auch, wie viele nach
  3 Sekunden noch da sind (dranbleiben.halten), sobald der Kanal seine Zuschauer-Zahlen freigegeben hat.
- Reihenfolge der Skripte: was gerade gut läuft, wird zuerst gebaut (sortieren()), jedes vierte Mal das älteste, damit weiter getestet wird.
- rechnen() läuft nach jedem Aufrufe-Holen und schreibt kanal_lernen.json, alle anderen lesen nur.
"""
import datetime as dt
import json
import math
import os
import re
import time

import learn
import store
from pc import anfang as zwei

DATEI = "kanal_lernen.json"
AB = 4                    # so viele Videos braucht eine Art, bevor sie die Reihenfolge der Skripte ändert
HALT = 4.0                # wie stark der Halt nach 3 Sekunden beim ersten Satz zählt (er schwankt viel weniger als die Aufrufe)
NAMEN = {"titel": "Titel", "einstieg": "Erster Satz"}
TITEL = [("Was passiert, wenn …", r"^(was passiert|was wäre|what (really |actually )?happens|what if)\b"),
         ("Warum …", r"^(warum|wieso|weshalb|why)\b"),
         ("Wie …", r"^(wie|how)\b"),
         ("In dieser Stadt …", r"^in (dieser stadt|this town)\b"),
         ("Wahl", r"\b(oder|or|vs|gegen)\b.*[?:]|^(welche[rsn]?|which)\b"),
         ("Frage", r"\?$"),
         ("Zahl", r"\d")]
ZAHLWORT = r"\b(two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|fifty|hundred|thousand|million|billion|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|zwanzig|hundert|tausend|millionen?|milliarden?)"
EINSTIEG = [("Regel der Stadt", r"^in (dieser stadt|this town)\b"),
            ("Frage", r"\?$"),
            ("Zahl", r"\d|" + ZAHLWORT),
            ("Spricht dich an", r"\b(du|dich|dir|dein\w*|you|your)\b")]


def _art(text, muster):
    t = re.sub(r"[^\w\s?!.,:;'’%-]", "", str(text or "").replace("*", "")).strip()
    return next((n for n, rx in muster if re.search(rx, t, re.I)), "Aussage") if t else None


def titel_art(titel):
    return _art(re.sub(r"#\w+", "", str(titel or "")), TITEL)


def erster_satz(sk):
    szenen = sk.get("szenen") or sk.get("dinge") or []
    t = sk.get("haken_satz") or (szenen[0].get("text") or szenen[0].get("satz") if szenen and isinstance(szenen[0], dict) else "") or ""
    return re.split(r"(?<=[.!?])\s", str(t).strip())[0]


def einstieg_art(sk):
    return _art(erster_satz(sk), EINSTIEG)


def _kurz(kanal):
    import durchblick_inbox as di
    return not di.KANAELE[kanal].get("lang")


def skripte(kanal):
    """{Name: Skript} eines Kanals, egal ob der PC oder der Server ihn baut."""
    import durchblick_inbox as di
    import nachschub
    if di.KANAELE[kanal].get("server"):
        import serverbau
        return {s["datei"]: s for s in serverbau.skripte(kanal)}
    ordner, out = di.KANAELE[kanal].get("skripte"), {}
    for p in nachschub.dateien(ordner, os.path.join(nachschub.HIER, *ordner.split("/"))) if ordner else ():
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict):
            out[os.path.basename(p)[:-5]] = d
    return out


def auswerten(je_kanal, now=None):
    """je_kanal: {Kanal: [{titel, einstieg, aufrufe, zeit}]}. Gibt {titel: {Art: Werte}, einstieg: {…}} zurück, Werte wie learn._finish.
    Verglichen wird immer nur innerhalb eines Kanals, gesammelt über alle."""
    now, acc = dt.datetime.fromtimestamp(now or time.time()), {k: {} for k in NAMEN}
    for vids in je_kanal.values():
        rows = [{"views": v["aufrufe"], "posted_at": dt.datetime.fromtimestamp(v["zeit"]).isoformat(), "titel": titel_art(v.get("titel")), "einstieg": v.get("einstieg"),
                 "halt": v.get("halt")} for v in vids]
        if len(rows) < 2:             # ein Video allein hat nichts zum Vergleichen
            continue
        halt = sorted(v["halt"] for v in vids if v.get("halt"))
        for v, score, lr, w in learn.relative(rows, now):
            for m in NAMEN:
                if v[m]:
                    x = lr
                    if m == "einstieg" and v["halt"] and len(halt) >= 3:      # halb Aufrufe, halb „wie viele bleiben nach dem ersten Satz“
                        x = lr / 2 + max(-1.0, min(1.0, HALT * math.log(v["halt"] / halt[len(halt) // 2]))) / 2
                    learn._add_video(acc[m].setdefault(v[m], learn._acc()), v, score, x, w)
    return {m: {a: learn._finish(e) for a, e in arten.items()} for m, arten in acc.items()}


def rechnen(now=None):
    """Nach dem Holen der Aufrufe (server.durchblick_worker)."""
    import dranbleiben
    import durchblick_inbox as di
    import gewinner
    states, je, halt = store.read(di.STATE_FILE, {}) or {}, {}, dranbleiben.halten()
    for kanal in di.KANAELE:
        vids = gewinner.videos(kanal, states) if _kurz(kanal) else []
        if vids:
            sk = skripte(kanal)
            je[kanal] = [{**v, "einstieg": einstieg_art(zwei.nehmen(sk[v["name"]], v.get("anfang"))) if v["name"] in sk else None, "halt": halt.get(v["id"])}
                         for v in vids if v.get("aufrufe")]
    w = auswerten(je, now)
    store.write(DATEI, w)
    return w


def werte():
    return store.read(DATEI, {}) or {}


def tabelle(w=None):
    """Für die Zentrale und docs/pc.json: [{label, values: [{value, rel, videos, chance}]}], beste Art zuerst."""
    w, out = werte() if w is None else w, []
    for m, label in NAMEN.items():
        arten = w.get(m) or {}
        sicher = learn.chances(arten, seed=len(m))
        out.append({"key": m, "label": label, "values": [
            {"value": a, "rel": round(s["rel"], 2), "videos": s["videos"], "chance": round(100 * sicher[a]) if a in sicher and len(sicher) > 1 else None}
            for a, s in sorted(arten.items(), key=lambda x: -x[1]["mu"])]})
    return out


def _online(kanal=None):
    import durchblick_inbox as di
    return sum(1 for v in (store.read(di.STATE_FILE, {}) or {}).values() if v.get("status") == "hochgeladen" and kanal in (None, v.get("kanal", "durchblick")))


def titel(kanal, name, meta):
    """Welcher der beiden Titel beim Hochladen genommen wird. Ohne zweiten Titel bleibt alles, wie es ist."""
    a = meta.get("titel", "")
    try:
        b = str(meta.get("titel_b") or (skripte(kanal).get(name) or {}).get("titel_b") or "").strip() if _kurz(kanal) else ""
        ka, kb = titel_art(a), titel_art(b)
        if not 8 <= len(b) <= 100 or ka == kb:
            return a
        return a if learn.choose((ka, kb), werte().get("titel") or {}, _online()) == ka else b
    except Exception as e:  # noqa: BLE001  das Lernen darf nie einen Upload aufhalten
        print("Titel wählen:", repr(e)[:200], flush=True)
        return a


def anfang(sk, n=None, w=None):
    """"a" oder "b": mit welchem Anfang das Skript gebaut wird. Ohne zweiten Anfang (oder wenn beide dieselbe Art sind) immer "a".
    n: wie viele Videos schon online sind, bestimmt mit, wann wieder getestet wird."""
    try:
        b = zwei.nehmen(sk, "b")
        ka, kb = einstieg_art(sk), einstieg_art(b)
        if b is sk or not ka or not kb or ka == kb:
            return "a"
        return "a" if learn.choose((ka, kb), (werte() if w is None else w).get("einstieg") or {}, _online() if n is None else n) == ka else "b"
    except Exception as e:  # noqa: BLE001  das Lernen darf nie ein Video aufhalten
        print("Anfang wählen:", repr(e)[:200], flush=True)
        return "a"


def _punkte(sk, w, regeln=()):
    """Wie gut Titel und erster Satz dieser Art bisher liefen (0 = wie der Schnitt). Zu wenig Videos zählen nicht.
    Dazu, was dranbleiben.lernen über die Sätze weiß (lange Sätze, Zahlen, Fragen, Wendungen)."""
    import dranbleiben

    def p(m, art):
        s = (w.get(m) or {}).get(art) or {}
        return s["mu"] if s.get("videos", 0) >= AB else 0.0
    return round(max(p("titel", titel_art(sk.get("titel"))), p("titel", titel_art(sk.get("titel_b")))) + max(p("einstieg", einstieg_art(sk)), p("einstieg", einstieg_art(zwei.nehmen(sk, "b"))))
                 + (dranbleiben.punkte(zwei.saetze(sk), regeln) if regeln else 0), 1)


def sortieren(kanal, liste):
    """Skripte (Dicts) in der Reihenfolge, in der sie gebaut werden sollen. Jedes vierte Video testet: dann kommt das älteste zuerst."""
    import dranbleiben
    w, regeln = werte(), dranbleiben.laden()["regeln"]
    if not (w or regeln) or not _kurz(kanal) or _online(kanal) % 4 == 3:
        return list(liste)
    return sorted(liste, key=lambda s: -_punkte(s, w, regeln))


def zweite_anfaenge(kanal, namen):
    """Von diesen ungebauten Skripten die, die mit ihrem zweiten Anfang gebaut werden sollen (für bauen.py am PC)."""
    sk, n, w = skripte(kanal), _online(), werte()
    return [x for i, x in enumerate(namen) if x in sk and anfang(sk[x], n + i, w) == "b"]


def reihe(kanal, da):
    """Namen der ungebauten Skripte eines PC-Kanals, beste Art zuerst (für bauen.py am PC)."""
    return [s["datei"] for s in sortieren(kanal, [{**s, "datei": n} for n, s in sorted(skripte(kanal).items()) if n not in da])]
