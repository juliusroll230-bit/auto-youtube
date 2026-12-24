"""Der Selbst-Verbesserer (24.12.2026, Julius: „welches große Projekt können wir jetzt angreifen“): Wo schalten die Leute ab?

YouTube gibt die Kurve nur mit einem eigenen Zugang je Kanal heraus („Freigeben“ auf der Seite „Was läuft“, einmal je Kanal).
- holen(): alle 3 Stunden je Kanal: Ø angesehen, „schauen weiter“ und die Abschalt-Kurve der Videos, die mindestens einen Tag online sind.
- stelle(): macht aus der Kurve eine Antwort: Wie viele sind nach 3 Sekunden noch da, und bei welchem Satz gehen danach die meisten?
- lernen(): vergleicht über alle Kanäle, welche Art Satz Zuschauer kostet (lang, Zahl, Frage, Wendung). Erst ab MIN_VIDEOS, vorher schweigt es.
Die Regeln schieben Skripte nach vorn oder hinten (kanal_lernen._punkte), der Halt nach 3 Sekunden zählt beim Wählen des Anfangs mit
(kanal_lernen.rechnen). Es wird nur gelesen und gerechnet, nie etwas hochgeladen oder geändert.
Die Zahlen des Hauptkanals holt weiter server.refresh_analytics (analytics.json), hier werden sie nur mitbenutzt.
"""
import math
import re
import time

import durchblick_inbox as di
import store
from pc import anfang

DATEI = "dranbleiben.json"
START, SCHLUSS = 3.0, 0.8   # „der Anfang“ sind die ersten 3 Sekunden, ab 80 % ist Schluss: da gehen immer viele, das sagt nichts
AB = 86400                  # so alt muss ein Video sein, vorher hat YouTube keine Kurve
ALLE = 12 * 3600            # Kurve je Video höchstens so oft holen
JE_LAUF, JE_KANAL = 12, 60  # Kurven je Kanal und Lauf, Videos je Kanal, die aufgehoben werden
MIN_VIDEOS = 10             # so viele Videos braucht eine Regel …
KLAR, SICHER = 1.25, 3.0    # … einen Unterschied von mindestens 25 % und das 3-fache der Streuung (Probe mit Zufallsdaten: ca. 5 von 100 Mal eine falsche Regel)
MIN_KURVE = 10              # weniger Messpunkte sagen nichts
SCHWACH, SCHWACH_AB = 1.6, 0.04      # eine Stelle ist schwach: 1,6-mal so viel Verlust je Sekunde wie im Rest und mindestens 4 %
ZAHL = re.compile(r"\d|\b(two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|fifty|hundred|thousand|million|billion|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|zwanzig|hundert|tausend|millionen?|milliarden?)", re.I)
WENDE = re.compile(r"^(aber|doch|bis|plötzlich|dann|but|until|then|suddenly|except)\b", re.I)
MERKMALE = {"lang": ("Sätze mit mehr als 14 Wörtern", lambda s: len(s.split()) > 14), "zahl": ("Sätze mit einer Zahl", lambda s: bool(ZAHL.search(s))),
            "frage": ("Fragen mitten im Video", lambda s: s.endswith("?")), "wende": ("Sätze mit einer Wendung („Aber …“)", lambda s: bool(WENDE.search(s)))}


def laden():
    return {"kanaele": {}, "regeln": [], **(store.read(DATEI, {}) or {})}


# --- Zugang -------------------------------------------------------------------
def youtube_id(kanal):
    """Welcher YouTube-Kanal es sein muss (damit niemand aus Versehen den falschen freigibt)."""
    datei = {"haupt": "channel.json", "en": "enchannel.json", "clipi": "clipchannel.json"}.get(kanal, f"xkchannel_{kanal}.json")
    return (store.read(datei, None) or {}).get("id")


def zugang(kanal, cfg=None):
    """Konfiguration mit dem Analytics-Zugang dieses Kanals oder None (nie freigegeben oder seitdem ein anderer YouTube-Kanal verbunden)."""
    cfg = cfg or store.config()
    z = (cfg.get("zahlen") or {}).get(kanal) or {}
    return {**cfg, "analytics_token": z["token"]} if z.get("token") and z.get("id") == youtube_id(kanal) else None


def merken(kanal, token, kanal_id):
    with store.LOCK:
        alle = dict(store.config().get("zahlen") or {})
        if token:
            alle[kanal] = {"token": token, "id": kanal_id}
        else:
            alle.pop(kanal, None)
        store.save_config(zahlen=alle)


# --- Rechnen --------------------------------------------------------------------
def _bei(kurve, x):
    """Zuschauer-Anteil an der Stelle x (0 bis 1), zwischen den Messpunkten gerade verbunden."""
    if x <= kurve[0][0]:
        return kurve[0][1]
    for (a, va), (b, vb) in zip(kurve, kurve[1:]):
        if x <= b:
            return va + (vb - va) * (x - a) / ((b - a) or 1)
    return kurve[-1][1]


def abschnitte(kurve, dauer, saetze):
    """[(von s, bis s, Satz, Verlust 0..1)] zwischen Anfang und Schluss. saetze: [(Anteil 0..1, Text)], ohne Stimme (Kugeln) alle 2 Sekunden einer.
    Verlust: so viele von denen, die am Anfang des Satzes noch da waren, sind an seinem Ende weg."""
    if not saetze:
        n = max(1, round(dauer / 2))
        saetze = [(i / n, "") for i in range(n)]
    out = []
    for (a, text), b in zip(saetze, [x for x, _ in saetze[1:]] + [1.0]):
        b = min(b, SCHLUSS)
        if a * dauer < START - 0.5 or (b - a) * dauer < 0.6:
            continue
        va, vb = _bei(kurve, a), _bei(kurve, b)
        out.append((a * dauer, b * dauer, text, max(0.0, (va - vb) / va) if va > 0 else 0.0))
    return out


def stelle(kurve, dauer, saetze):
    """{anfang: % nach 3 s, sek, bis, satz, verlust: %} oder None ohne brauchbare Kurve. Ohne auffällige Stelle fehlen sek bis verlust."""
    if len(kurve or []) < MIN_KURVE or not dauer or dauer < 5:
        return None
    vorn = max(v for _, v in kurve[:2])
    if vorn <= 0:
        return None
    out, teile = {"anfang": round(min(100.0, 100 * _bei(kurve, START / dauer) / vorn))}, abschnitte(kurve, dauer, saetze)
    if len(teile) >= 3:
        je_s = [v / (b - a) for a, b, _, v in teile]
        auf = [x for x, r in zip(teile, je_s) if x[3] >= SCHWACH_AB and r >= SCHWACH * (sum(je_s) - r) / (len(je_s) - 1)]
        if auf:
            a, b, text, v = max(auf, key=lambda x: x[3])
            out.update(sek=round(a), bis=round(b), satz=text, verlust=round(100 * v))
    return out


def _bild(kurve, punkte=30):
    """Die Kurve klein fürs Bild auf der Seite: 30 Werte in % vom Anfang."""
    vorn = max(v for _, v in kurve[:2])
    return [round(max(0.0, min(100.0, 100 * _bei(kurve, i / (punkte - 1)) / vorn))) for i in range(punkte)]


def lernen(videos):
    """Welche Art Satz kostet Zuschauer? videos: [(kurve, dauer, saetze)]. Verglichen wird immer nur innerhalb eines Videos.
    Die deutlichste Art zuerst. Ihre Sätze zählen danach nicht mehr mit, sonst sehen alle anderen nur neben ihr gut aus."""
    rest = [[(t, v / (b - a)) for a, b, t, v in abschnitte(kurve, dauer, saetze)] for kurve, dauer, saetze in videos
            if len(kurve or []) >= MIN_KURVE and dauer and len(saetze or []) >= 5]
    offen, out = list(MERKMALE), []
    while True:
        beste = max((r for r in (_vergleich(k, rest) for k in offen) if r), key=lambda r: abs(math.log(r["faktor"])), default=None)
        if not beste:
            return out
        out.append(beste)
        offen.remove(beste["key"])
        rest = [[x for x in teile if not MERKMALE[beste["key"]][1](x[0])] for teile in rest]


def _vergleich(key, videos):
    """Verlust je Sekunde bei Sätzen mit diesem Merkmal gegen die anderen Sätze desselben Videos. None, solange es Zufall sein kann."""
    name, hat = MERKMALE[key]
    f = []
    for teile in videos:
        schnitt = sum(r for _, r in teile) / len(teile) if teile else 0
        mit, ohne = [r for t, r in teile if hat(t)], [r for t, r in teile if not hat(t)]
        if schnitt > 0 and mit and ohne:
            f.append(math.log((sum(mit) / len(mit) / schnitt + 0.2) / (sum(ohne) / len(ohne) / schnitt + 0.2)))      # +0.2: ein Satz ganz ohne Verlust macht sonst alles unendlich
    if len(f) < MIN_VIDEOS:
        return None
    m = sum(f) / len(f)
    streuung = math.sqrt(sum((x - m) ** 2 for x in f) / (len(f) - 1) / len(f))
    if abs(m) < math.log(KLAR) or abs(m) < SICHER * streuung:
        return None
    return {"key": key, "faktor": round(math.exp(m), 2), "videos": len(f), "text": _regel(name, math.exp(m))}


def _regel(name, f):
    if f > 1:
        return f"{name} kosten {f:.1f}-mal so viele Zuschauer. Seltener nehmen.".replace(".", ",", 1)
    return f"{name} halten die Leute besser als andere. Öfter nehmen."


def punkte(saetze, regeln):
    """Wie gut ein Skript zu den Regeln passt: 0 = neutral, über 0 besser. Für die Reihenfolge der Skripte."""
    s = [x for x in saetze[1:-1] if x]
    return -sum(sum(1 for x in s if MERKMALE[r["key"]][1](x)) / len(s) * math.log(r["faktor"]) for r in regeln if r.get("key") in MERKMALE) if s else 0.0


# --- Videos und ihre Sätze ------------------------------------------------------
def schaetzen(texte):
    """Satzanfänge als Anteil der Länge, wenn die echten Zeiten fehlen (Videos von vor dem 24.12.): nach Wörtern, dazu eine kleine Pause."""
    t, start = 0.0, []
    for s in texte:
        start.append(t)
        t += len(s.split()) + 0.6
    return [(a / t, s) for a, s in zip(start, texte)] if t else []


def plan(v, cache):
    """(Länge s oder None, [(Anteil, Satz)]) eines Videos aus laeuft.sammeln."""
    if v.get("marks"):
        return v.get("dauer"), list(zip(v["marks"], v.get("saetze") or [""] * len(v["marks"])))
    name = v.get("name")
    try:
        meta = di.meta_of(name) if name else {}
    except (OSError, ValueError):
        meta = {}
    zeiten, dauer = meta.get("saetze") or [], meta.get("dauer") or (meta["laenge"] if isinstance(meta.get("laenge"), (int, float)) else None)
    if zeiten and dauer:
        return dauer, [(t / dauer, s) for t, s in zeiten]
    kanal = meta.get("kanal")
    if kanal in di.KANAELE:
        import kanal_lernen
        if kanal not in cache:
            cache[kanal] = kanal_lernen.skripte(kanal)
        sk = cache[kanal].get(name)
        if sk:
            return dauer, schaetzen(anfang.saetze(anfang.nehmen(sk, meta.get("anfang"))))
    return dauer, []


def laenge(dauer, zahlen):
    """Ohne gespeicherte Länge: YouTube nennt Sekunden und Prozent, daraus folgt sie."""
    return dauer or (round(100 * zahlen["avg_dur"] / zahlen["avg_pct"], 1) if zahlen.get("avg_dur") and zahlen.get("avg_pct") else None)


# --- Holen ------------------------------------------------------------------------
def holen(videos, yt, heute, now=None):
    """videos: {Kanal: Videos} aus laeuft.sammeln. yt: das Modul (im Test eine Attrappe). Ein Kanal mit Fehler hält die anderen nicht auf.
    Gibt neue Regeln zurück [(Schlüssel, Text)], jede nur einmal."""
    now, cfg, d, neu = now or time.time(), store.config(), laden(), []
    for kanal in list(cfg.get("zahlen") or {}):
        z = zugang(kanal, cfg)
        vids = sorted((v for v in videos.get(kanal) or [] if now - v["zeit"] >= AB), key=lambda v: -v["zeit"])[:JE_KANAL]
        if not z or not vids:
            continue
        alt = (d["kanaele"].get(kanal) or {}).get("videos") or {}
        tag = lambda t: time.strftime("%Y-%m-%d", time.localtime(t))  # noqa: E731
        try:
            zahlen, geholt, je = yt.analytics_summary(z, tag(vids[-1]["zeit"]), heute), 0, {}
            for v in vids:
                e = {**alt.get(v["id"], {}), **zahlen.get(v["id"], {})}
                if now - e.get("curve_ts", 0) > ALLE and geholt < JE_LAUF:
                    k = yt.retention_curve(z, v["id"], tag(v["zeit"]), heute)
                    geholt += 1
                    e.update(curve_ts=now, **({"curve": [list(p) for i, p in enumerate(k) if i % 2 == 1 or len(k) <= 50]} if k else {}))
                if e:
                    je[v["id"]] = e
            d["kanaele"][kanal] = {"um": now, "fehler": None, "videos": je}
        except Exception as e:  # noqa: BLE001
            if yt.is_expired(e):
                merken(kanal, "", None)
                text = "abgelaufen"
            else:
                text = "API aus" if re.search(r"accessNotConfigured|has not been used|is disabled", str(e)) else "Fehler"
            d["kanaele"][kanal] = {"um": now, "fehler": text, "videos": alt}
            print("Dranbleiben", kanal, repr(e)[:200], flush=True)
    d["regeln"] = lernen(_fuers_lernen(videos, d))
    alle = d.setdefault("gemeldet", [])
    for r in d["regeln"]:
        key = f"regel:{r['key']}:{'mehr' if r['faktor'] < 1 else 'weniger'}"
        if key not in alle:
            alle.append(key)
            neu.append((key, "Gelernt aus " + str(r["videos"]) + " Videos: " + r["text"]))
    store.write(DATEI, d)
    return neu


def zahlen(d=None):
    """{video_id: Zahlen} über alle Kanäle, der Hauptkanal kommt aus analytics.json."""
    d = d or laden()
    out = dict((store.read("analytics.json", {}) or {}).get("videos") or {})
    for k in d["kanaele"].values():
        out.update(k.get("videos") or {})
    return out


def _fuers_lernen(videos, d):
    z, cache, out = zahlen(d), {}, []
    for vids in videos.values():
        for v in vids:
            e = z.get(v["id"]) or {}
            if e.get("curve") and not v.get("lang"):
                dauer, s = plan(v, cache)
                out.append((e["curve"], laenge(dauer, e), s))
    return out


def halten(d=None):
    """{video_id: % noch da nach 3 Sekunden} für kanal_lernen."""
    out = {}
    for i, e in zahlen(d).items():
        s = stelle(e.get("curve"), laenge(None, e), []) if e.get("curve") else None
        if s:
            out[i] = s["anfang"]
    return out


def zeigen(videos, kanaele, d=None):
    """Für die Seite „Was läuft“: {stellen: die 6 neuesten Videos mit Kurve, regeln, videos, zugang: [{id, da, fehler}]}."""
    d, cfg, cache, stellen = d or laden(), store.config(), {}, []
    z = zahlen(d)
    alle = sorted(((v, k) for k, vs in videos.items() if k in kanaele for v in vs if not v.get("lang") and (z.get(v["id"]) or {}).get("curve")), key=lambda x: -x[0]["zeit"])
    for v, k in alle:
        e = z[v["id"]]
        dauer, s = plan(v, cache)
        x = stelle(e["curve"], laenge(dauer, e), s)
        if x:
            stellen.append({"kanal": k, "id": v["id"], "titel": v["titel"], "zeit": v["zeit"], "dauer": round(laenge(dauer, e)), "kurve": _bild(e["curve"]), **x})
        if len(stellen) >= 6:
            break
    return {"stellen": stellen, "regeln": d["regeln"], "videos": len(alle), "ab": MIN_VIDEOS,
            "zugang": [{"id": k, "da": bool(cfg.get("analytics_token")) if k == "haupt" else bool(zugang(k, cfg)), "fehler": (d["kanaele"].get(k) or {}).get("fehler")} for k in kanaele],
            "bereit": bool(cfg.get("analytics_client_id") and cfg.get("analytics_client_secret"))}
