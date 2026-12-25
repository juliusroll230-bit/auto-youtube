"""Gewinner und Urteil je Kanal (seit 23.12.2026) für alle Kanäle aus durchblick_inbox.KANAELE.

Julius: „Wenn ein Video gepoppt hat, zum Beispiel 10.000 Aufrufe, dann mach nur noch solche Videos, in mehr Variationen.
In den ersten 20, 30 Videos sollte man sehen, ob die Nische funktioniert oder nicht.“

messen() holt alle 3 Stunden die Aufrufe. Videos gehören zu einer Familie: bei den Kugeln die Art der Mühle, bei Skripten das Video,
von dem sie eine Variante sind („variante_von“). Hat eine Familie ein Video mit AB Aufrufen, ist sie Gewinner: Server und PC bauen dann
nur noch davon (solange es Varianten gibt), bis die letzten acht deutlich schwächer laufen. Dann geht es normal weiter.
Es wird nichts von selbst abgeschaltet: das Urteil ist eine Meldung, entscheiden tut Julius.
"""
import re
import time

import store

AB = 10_000               # ab so vielen Aufrufen ist ein Video ein Gewinner
TIKTOK_AB = 20_000        # ab so vielen Aufrufen geht die Nische auf TikTok weiter, mit Fassungen über 1 Minute (Julius 24.12.2026)
REIF = 48 * 3600          # Aufrufe nach 2 Tagen zählen zum Vergleichen, vorher ist ein Video noch zu jung
FERTIG = 8                # so viele Varianten werden angesehen, bevor eine Familie als ausgelaufen gilt
MUEDE = 500               # laufen sie (Mitte) nicht besser als das und nicht besser als die anderen Videos, ist Schluss
HOECHSTENS = 3
AB_VIDEOS, BIS_VIDEOS = 20, 30          # Urteil: erste Antwort, letzte Antwort
LANG_AB, LANG_BIS = 8, 12               # lange Videos kommen nur einmal pro Woche, sonst gäbe es erst nach 5 Monaten eine Antwort
MUEHLEN = ("kranz", "sicheln", "duell", "zwei", "mahlwerk")     # wie pc/kugeln/simulation.PLAN
GEMELDET = "gewinner_gemeldet.json"
JE_KANAL = 100            # so viele neueste Videos werden gemessen


def mitte(x):
    x = sorted(x)
    n = len(x)
    return 0 if not n else x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2


def familie(name, meta):
    meta = meta or {}
    m = re.match(r"kugeln-(\d+)$", name)
    if m:                 # die ersten Kugel-Videos schickte der PC noch ohne „art“: die Reihenfolge ist fest
        return str(meta.get("art") or MUEHLEN[(int(m.group(1)) - 1) % len(MUEHLEN)])
    return str(meta.get("variante_von") or name)


def videos(kanal, states=None):
    """Hochgeladene Videos eines Kanals, älteste zuerst: name, titel, familie, zeit, aufrufe, reif (Aufrufe nach 2 Tagen oder None)."""
    import durchblick_inbox as di
    out = []
    for name, v in (states if states is not None else store.read(di.STATE_FILE, {}) or {}).items():
        if v.get("status") != "hochgeladen" or not v.get("video_id") or v.get("kanal", "durchblick") != kanal:
            continue
        try:
            meta = di.meta_of(name)
        except (OSError, ValueError):
            meta = {}
        out.append({"name": name, "titel": meta.get("titel", name), "familie": familie(name, meta), "id": v["video_id"],
                    "zeit": v.get("hochgeladen") or v.get("zeit") or 0, "aufrufe": int(v.get("aufrufe") or 0), "reif": v.get("reif"), "anfang": meta.get("anfang"), "erzaehler": meta.get("erzaehler")})
    return sorted(out, key=lambda x: x["zeit"])


def aktiv(vids):
    """Familien mit Gewinner, beste zuerst: [{familie, name, titel, aufrufe, varianten}]. Ausgelaufene fallen raus."""
    fam = {}
    for v in vids:
        fam.setdefault(v["familie"], []).append(v)
    out = []
    for f, vs in fam.items():
        best = max(vs, key=lambda v: v["aufrufe"])
        if best["aufrufe"] < AB:
            continue
        danach = [v["reif"] for v in vs if v["zeit"] > best["zeit"] and v["reif"] is not None]
        andere = [v["reif"] for v in vids if v["familie"] != f and v["reif"] is not None]
        if len(danach) >= FERTIG and mitte(danach[-FERTIG:]) < max(MUEDE, mitte(andere)):
            continue
        out.append({"familie": f, "name": best["name"], "titel": best["titel"], "aufrufe": best["aufrufe"], "varianten": len(vs) - 1})
    return sorted(out, key=lambda g: -g["aufrufe"])[:HOECHSTENS]


def grenzen(kanal):
    """Nach wie vielen Videos es ein Urteil gibt: (erste Antwort, letzte Antwort)."""
    import durchblick_inbox as di
    return (LANG_AB, LANG_BIS) if (di.KANAELE.get(kanal) or {}).get("lang") else (AB_VIDEOS, BIS_VIDEOS)


def urteil(vids, ab=AB_VIDEOS, bis=BIS_VIDEOS):
    """Läuft die Nische? {stand: sammelt|laeuft|mittel|laeuft_nicht, n, bis, text}. Gezählt werden nur Videos, die 2 Tage alt sind."""
    reif = [v for v in vids if v["reif"] is not None]
    n, best = len(reif), max((v["aufrufe"] for v in vids), default=0)
    m = mitte([v["reif"] for v in reif])
    zahlen = f"bestes Video {_zahl(best)} Aufrufe, die Mitte liegt bei {_zahl(m)}"
    if best >= AB or (n >= ab and m >= 1000):
        return {"stand": "laeuft", "n": n, "bis": ab, "text": f"Läuft: {zahlen}."}
    if n < ab:
        return {"stand": "sammelt", "n": n, "bis": ab, "text": f"{n} von {ab} Videos gezählt, danach gibt es ein Urteil."}
    if best < 2000 and m < 300:
        return {"stand": "laeuft_nicht", "n": n, "bis": ab, "text": f"Läuft nicht: {zahlen}."}
    if n < bis:
        return {"stand": "mittel", "n": n, "bis": bis, "text": f"Noch offen: {zahlen}. Letztes Urteil nach {bis} Videos."}
    return {"stand": "mittel", "n": n, "bis": bis, "text": f"Mittelmäßig: {zahlen}."}


def _zahl(x):
    return f"{int(x):,}".replace(",", ".")


def tiktok(kanal_name, vids):
    """Meldung ab TIKTOK_AB: vids mit id, titel, aufrufe. TikTok bezahlt nur eigene Videos über 1 Minute (ab 18 Jahren, 10.000 Follower)."""
    return [(f"tiktok:{v['id']}", f"{kanal_name}: „{v['titel']}“ hat {_zahl(v['aufrufe'])} Aufrufe. Zeit für TikTok: Claude macht daraus eine Fassung über 1 Minute.")
            for v in vids if v["aufrufe"] >= TIKTOK_AB]


def nur_neue(neu):
    """Jede Neuigkeit kommt nur einmal, auch nach einem Neustart."""
    with store.LOCK:
        schon = store.read(GEMELDET, []) or []
        neu = [x for x in neu if x[0] not in schon]
        if neu:
            store.write(GEMELDET, (schon + [k for k, _ in neu])[-500:])
    return neu


def messen(stats, now=None):
    """Aufrufe holen. stats(kanal, [video_id]) -> {video_id: Aufrufe}. Gibt Neuigkeiten zurück, jede nur einmal:
    [(Schlüssel, Text)] (neuer Gewinner, neues Urteil)."""
    import durchblick_inbox as di
    now, neu = now or time.time(), []
    for kanal, k in di.KANAELE.items():
        vids = videos(kanal)[-JE_KANAL:]
        if not vids:
            continue
        try:
            zahl = stats(kanal, [v["id"] for v in vids])
        except Exception as e:  # noqa: BLE001  ein Kanal ohne Zugang hält die anderen nicht auf
            print("Aufrufe holen", kanal, repr(e)[:200], flush=True)
            continue
        with store.LOCK:
            data = store.read(di.STATE_FILE, {}) or {}
            for v in vids:
                if v["id"] not in zahl or v["name"] not in data:
                    continue
                e = data[v["name"]]
                e["aufrufe"], e["gemessen"] = int(zahl[v["id"]]), now
                if e.get("reif") is None and now - v["zeit"] >= REIF:
                    e["reif"] = e["aufrufe"]
            store.write(di.STATE_FILE, data)
        vids = videos(kanal)
        for g in aktiv(vids):
            neu.append((f"gewinner:{kanal}:{g['familie']}", f"{k['name']}: „{g['titel']}“ hat {_zahl(g['aufrufe'])} Aufrufe. Ab jetzt kommen Varianten davon."))
        neu += tiktok(k["name"], vids)
        ab, bis = grenzen(kanal)
        u = urteil(vids, ab, bis)
        if u["stand"] != "sammelt" and not (u["stand"] == "laeuft" and u["n"] < ab):
            neu.append((f"urteil:{kanal}:{u['stand']}:{u['bis']}", f"{k['name']} nach {u['n']} Videos. {u['text']}"))
    return nur_neue(neu)
