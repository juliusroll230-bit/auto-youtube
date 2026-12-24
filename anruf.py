"""Anruf aufs Handy (seit 24.12.2026, Julius: „wie ein Anruf, dass ich annehmen kann, dann wird mir kurz gesagt, was zu tun ist, und dann drücke ich auf dem Handy weiter“).

Kein Anruf mit Telefonnummer (der bräuchte ein Konto der Eltern und kostet pro Anruf), sondern dasselbe Gefühl über ntfy, gratis:
Das Handy klingelt (Nachricht mit höchster Stufe), „Annehmen“ öffnet die Anruf-Seite (docs/anruf.html), eine Stimme sagt in zwei, drei Sätzen, was los ist.

- Angerufen wird nur, wenn ohne Julius nichts weitergeht: ein Video wartet auf Freigabe, eine Verbindung zu YouTube ist abgelaufen, der PC war lange aus.
- Antworten geht überall. Zu jeder Frage kommt eine leise Nachricht mit den Knöpfen Ja und Nein. Die ntfy-App schickt die Antwort an ein zweites geheimes
  Thema (anruf_topic), das die Zentrale liest, solange eine Frage offen ist. Im WLAN zu Hause gehen auch die Knöpfe auf der Anruf-Seite, dort sieht man das Video.
- Jede Frage hat einen Einmal-Code. „Ja“ gibt genau die Videos frei, die in der Frage standen, auch wenn inzwischen neue da sind.
- Nie nachts und nicht in der Schulzeit (anruf_von, anruf_we, anruf_bis), höchstens TAG_HOECHSTENS mal am Tag. Keine Antwort heißt „später nochmal“.
Codes und Themen stehen nie im Protokoll, im Dashboard oder in der Kopie für den PC.
"""
import base64
import datetime as dt
import json
import os
import re
import secrets
import urllib.request

import push
import store

DATEI = "anruf.json"
PAUSE = (45 * 60, 4 * 3600, 20 * 3600, 24 * 3600)   # Wartezeit bis zum nächsten Klingeln, wenn niemand antwortet
MAX_KLINGELN = len(PAUSE) + 1                       # danach gibt die Zentrale bei dieser Frage auf (sie steht weiter in der Zentrale)
TAG_HOECHSTENS = 4                                  # so oft klingelt es höchstens am Tag, egal wie viel los ist
ABSTAND = 20 * 60                                   # zwischen zwei Anrufen
NOCHMAL = 24 * 3600                                 # „Mach ich“ gesagt, aber nach einem Tag immer noch kaputt: wieder fragen
PC_VERREIST = 4 * 24 * 3600                         # PC noch länger aus: dann ist das Absicht (Urlaub), kein Anruf mehr
FRISCH = 10 * 60                                    # so lange nach dem Klingeln alle 10 Sekunden nach der Antwort schauen
TEXT_MAX = 300                                      # die ganze Nachricht muss unter 4.000 Zeichen bleiben (Grenze der Handy-Dienste)
_holen_impl = None                                  # Tests ersetzen das Lesen aus dem Netz


def seite():
    """Die Anruf-Seite auf der Homepage (GitHub Pages, https). Sie geht auch unterwegs auf, was gefragt wird, steht nur hinter dem # im Link."""
    repo = os.environ.get("SCRIPTS_REPO", "").strip()
    return "https://{}.github.io/{}/anruf.html".format(*repo.split("/", 1)) if "/" in repo else ""


def _lesen():
    d = store.read(DATEI, {}) or {}
    return {"fragen": d.get("fragen") or [], "fertig": d.get("fertig") or {}, "klingelt": d.get("klingelt") or []}


def _schreiben(d):
    alt = [f for f in d["fragen"] if f["status"] != "offen"][-12:]      # für „Letzte Anrufe“ in der Zentrale
    d["fragen"] = alt + [f for f in d["fragen"] if f["status"] == "offen"]
    d["fertig"] = dict(sorted(d["fertig"].items(), key=lambda kv: kv[1])[-400:])
    d["klingelt"] = d["klingelt"][-40:]
    store.write(DATEI, d)


def antwort_thema():
    """Zweites geheimes ntfy-Thema nur für die Antworten. Entsteht beim ersten Anruf."""
    with store.LOCK:
        t = store.config().get("anruf_topic")
        if not t:
            t = "antwort-" + push.new_topic().split("-", 1)[1]
            store.save_config(anruf_topic=t)
    return t


# --- Wann darf es klingeln, und warum -------------------------------------------------------------

def zeiten(cfg):
    return {"von": int(cfg.get("anruf_von", 14)), "we": int(cfg.get("anruf_we", 10)), "bis": int(cfg.get("anruf_bis", 20))}


def im_fenster(cfg, now):
    z = zeiten(cfg)
    return (z["we"] if now.weekday() >= 5 else z["von"]) <= now.hour < z["bis"]


def sprechbar(text, n=80):
    """Titel zum Vorlesen: ohne Emojis und Sonderzeichen, die eine Stimme buchstabiert."""
    text = re.sub(r"[^\w\s.,:;!?%€$&'’„“\"()+\-/]", "", str(text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + " …"


def _und(namen):
    return namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " und " + namen[-1]


def _freigabe(neu):
    import durchblick_inbox as di
    warten = [v for v in di.pending() if neu("freigabe:" + v["name"]) and not (di.meta_of(v["name"]) or {}).get("fuer_kinder")]     # Videos für Kinder lädt nur Julius selbst hoch
    gut = [v for v in warten if not v.get("hinweis")]
    v = (gut or warten)[:1]
    if not v:
        return None
    if len(gut) <= 1:
        v = v[0]
        kanal = di.KANAELE[v["kanal"]]["name"]
        text = f"Für {sprechbar(kanal)} ist ein neues Video fertig. Es heißt: {sprechbar(v['titel'])}. "
        text += f"Die Prüfung meldet: {sprechbar(v['hinweis'])}. Soll ich es trotzdem hochladen?" if v.get("hinweis") else "Soll ich es hochladen?"
        return {"art": "freigabe", "kurz": "Ein neues Video wartet auf dich.", "text": text, "ja": "Ja, hochladen", "nein": "Nein", "stuecke": ["freigabe:" + v["name"]]}
    titel = [sprechbar(x["titel"], 60 if len(gut) == 2 else 45) for x in gut[:3]]
    rest = len(gut) - len(titel)
    text = f"Es sind {len(gut)} neue Videos fertig: {_und(titel)}" + (f", dazu {rest} weitere" if rest else "") + f". Soll ich {'beide' if len(gut) == 2 else 'alle'} hochladen?"
    return {"art": "freigabe", "kurz": f"{len(gut)} neue Videos warten auf dich.", "text": text, "ja": "Ja, beide" if len(gut) == 2 else "Ja, alle", "nein": "Nein",
            "stuecke": ["freigabe:" + x["name"] for x in gut]}


def getrennt(cfg):
    """Namen der Kanäle, deren Verbindung zu YouTube abgelaufen ist (nur, wer noch sendet)."""
    import durchblick_inbox as di
    out = [name for name, weg, da in (("60 Sekunden Wissen", "expired", "refresh_token"), ("Clipi", "clip_expired", "clip_token"), (cfg.get("en_name") or "Tiny Town Tales", "en_expired", "en_token"))
           if cfg.get(weg) and not cfg.get(da)]
    xk = cfg.get("xk") or {}
    for kid, k in di.KANAELE.items():
        x = xk.get(kid) or {}
        if x.get("expired") and not x.get("token") and not di.einstellungen(kid)["pause"]:
            out.append(k["name"])
    return out


def _verbindung(cfg, neu):
    weg = [n for n in getrennt(cfg) if neu("verbindung:" + n)]
    if not weg:
        return None
    return {"art": "verbindung", "kurz": "Eine Verbindung zu YouTube ist abgelaufen.",
            "text": f"Die Verbindung zu YouTube ist abgelaufen bei {_und([sprechbar(n) for n in weg[:4]])}. Solange lade ich dort nichts hoch. Bitte öffne die Zentrale und verbinde den Kanal neu.",
            "ja": "Mach ich", "nein": "", "stuecke": ["verbindung:" + n for n in weg]}


def _pc(neu, now):
    """Nur wenn der PC lange aus war und deshalb wirklich ein Kanal leer läuft."""
    import durchblick_inbox as di
    import pc_status
    p = pc_status.zeigen(now.timestamp())
    if not p.get("da") or not p.get("still") or now.timestamp() - p["gesehen"] > PC_VERREIST or not neu("pc"):
        return None
    leer = [k["name"] for k in di.stand().values() if k["verbunden"] and not k["pause"] and k["vorrat"] < max(1, k["pro_tag"])]
    if not leer:
        return None
    seit = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")[dt.datetime.fromtimestamp(p["gesehen"], now.tzinfo).weekday()]
    return {"art": "pc", "kurz": "Dein PC war lange aus.",
            "text": f"Dein PC war seit {seit} nicht mehr an. Bald gehen die Videos aus bei {_und([sprechbar(n) for n in leer[:3]])}. Schalte ihn bitte einmal an, den Rest macht er allein.",
            "ja": "Mach ich", "nein": "", "stuecke": ["pc"]}


def anlaesse(cfg, fertig, now):
    """Alles, was gerade einen Anruf wert ist, das Wichtigste zuerst: {Art: Frage}. None heißt: ließ sich gerade nicht prüfen, eine offene Frage bleibt dann offen."""
    t = now.timestamp()

    def neu(stueck):
        wann = fertig.get(stueck)
        return wann is None or (not stueck.startswith("freigabe:") and t - wann > NOCHMAL)
    out = {}
    for art, fn in (("verbindung", lambda: _verbindung(cfg, neu)), ("freigabe", lambda: _freigabe(neu)), ("pc", lambda: _pc(neu, now))):
        try:
            a = fn()
        except Exception as e:  # noqa: BLE001  (kaputte Datei: die anderen Anlässe gehen weiter)
            print("Anruf, Anlass", art, type(e).__name__, flush=True)
            out[art] = None
            continue
        if a:
            out[art] = {**a, "text": "Hallo, hier ist deine Zentrale. " + a["text"]}
    return out


# --- Klingeln --------------------------------------------------------------------------------------

def link(f, cfg):
    """Link auf die Anruf-Seite. Frage und Einmal-Code stehen hinter dem #, das schickt der Browser an niemanden."""
    base = push.settings(cfg)["base"]
    d = {"t": f["text"][:TEXT_MAX], "j": f["ja"], "n": f["nein"], "c": f["code"], "b": base}
    roh = base64.urlsafe_b64encode(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).decode().rstrip("=")
    ziel = seite() or (base + "/anruf" if base else "")
    return f"{ziel}#{roh}" if ziel else ""


def _leise(f, cfg):
    """Die Frage zum Nachlesen, ohne Ton, mit Ja und Nein. Diese Knöpfe drückt die ntfy-App, darum gehen sie auch unterwegs."""
    url = f"{push.SERVER}/{antwort_thema()}"
    knopf = lambda text, wort: {"action": "http", "label": text, "url": url, "method": "POST", "body": f"{wort} {f['code']}", "clear": True}
    text = f["text"].split("Zentrale. ", 1)[-1]
    return push.send(f["kurz"].rstrip("."), text, tags=["speech_balloon"], priority=2, cfg=cfg, force=f["art"] == "probe",
                     actions=[knopf(f["ja"], "ja")] + ([knopf(f["nein"], "nein")] if f["nein"] else []))


def _klingeln(f, cfg):
    """Erst die leise Nachricht mit den Knöpfen (nur einmal je Frage), dann das Klingeln."""
    if len(f["klingelt"]) == 1 and not _leise(f, cfg):
        return False
    ziel = link(f, cfg)
    iphone = cfg.get("anruf_handy") == "iphone"     # iPhone: Knöpfe sieht man erst nach langem Drücken, darum öffnet dort die ganze Nachricht den Anruf
    return push.send("Die Zentrale ruft an", f["kurz"] + (" Tippe auf Annehmen." if ziel and not iphone else ""), tags=["telephone_receiver"], priority=5, cfg=cfg,
                     force=f["art"] == "probe", click=ziel if iphone else "",
                     actions=[{"action": "view", "label": "Annehmen", "url": ziel, "clear": True}] if ziel else None)      # clear: sonst klingelt es unter der Stimme weiter


def _anrufen(waehlen, cfg, now):
    """Merkt sich die Frage und klingelt dann (Netz nie unter LOCK). waehlen(d) gibt die Frage aus d zurück oder None. Klappt es nicht, ist die Frage wieder weg."""
    t = now.timestamp()
    with store.LOCK:
        d = _lesen()
        vorher = json.dumps(d)
        f = waehlen(d)
        if f:
            f["klingelt"].append(t)
            d["klingelt"] += [t] if f["art"] != "probe" else []
        if json.dumps(d) != vorher:
            _schreiben(d)
    if not f:
        return False
    try:
        if _klingeln(f, cfg):
            return True
    except (OSError, ValueError) as e:
        print("Anruf, Klingeln:", type(e).__name__, flush=True)
    with store.LOCK:            # der nächste Versuch kommt nach ABSTAND, so gibt es auch bei Störungen keine Flut von Nachrichten
        d = _lesen()
        for x in d["fragen"]:
            if x["code"] == f["code"]:
                x["klingelt"] = x["klingelt"][:-1]
        d["fragen"] = [x for x in d["fragen"] if x["klingelt"]]
        _schreiben(d)
    return False


def _neue_frage(a):
    return {**a, "code": secrets.token_urlsafe(18), "status": "offen", "klingelt": []}


def _dran(d, cfg, now, an):
    """Die Frage, für die es jetzt klingeln soll, oder None. Räumt dabei auf: was sich erledigt hat, wird nicht mehr gefragt. Ausgeschaltet: alles schließen."""
    t = now.timestamp()
    grund = anlaesse(cfg, d["fertig"], now) if an else {}
    for f in d["fragen"]:
        if f["status"] == "offen" and f["art"] != "probe" and f["art"] not in grund:
            f["status"] = "erledigt" if an else "überholt"
        elif f["status"] == "offen" and len(f["klingelt"]) >= MAX_KLINGELN and t - f["klingelt"][-1] > PAUSE[-1]:
            f["status"] = "keine Antwort"
            d["fertig"].update({s: t for s in f["stuecke"]})
        elif f["status"] == "offen" and f["art"] == "probe" and t - f["klingelt"][-1] > 3600:
            f["status"] = "keine Antwort"
    if not grund or not im_fenster(cfg, now) or (d["klingelt"] and t - d["klingelt"][-1] < ABSTAND):
        return None
    if sum(1 for x in d["klingelt"] if dt.datetime.fromtimestamp(x, now.tzinfo).date() == now.date()) >= TAG_HOECHSTENS:
        return None
    for art, a in grund.items():
        f = next((x for x in d["fragen"] if x["status"] == "offen" and x["art"] == art), None)
        if not a or (f and (len(f["klingelt"]) >= MAX_KLINGELN or t - f["klingelt"][-1] < PAUSE[len(f["klingelt"]) - 1])):
            continue
        if f and f["stuecke"] == a["stuecke"]:
            return f
        if f:                                       # inzwischen wartet etwas anderes: neu fragen, der alte Code gilt nicht mehr
            f["status"] = "überholt"
        d["fragen"].append(_neue_frage(a))
        return d["fragen"][-1]
    return None


def probe(now=None):
    """Knopf „Probe-Anruf“: klingelt sofort, auch nachts, und prüft den ganzen Weg bis zur Antwort."""
    cfg, now = store.config(), now or store.now()
    f = _neue_frage({"art": "probe", "kurz": "Probe-Anruf.", "text": "Hallo, hier ist deine Zentrale. Das ist nur eine Probe. Hörst du mich gut? Dann tippe auf Ja.",
                     "ja": "Ja", "nein": "Nein", "stuecke": []})

    def waehlen(d):
        for x in d["fragen"]:
            if x["art"] == "probe" and x["status"] == "offen":
                x["status"] = "überholt"
        d["fragen"].append(f)
        return f
    return _anrufen(waehlen, cfg, now)


# --- Antworten -------------------------------------------------------------------------------------

def finden(code, d=None):
    """Offene Frage zum Einmal-Code oder None."""
    code = str(code or "").encode("utf-8")
    return next((f for f in (d or _lesen())["fragen"] if f["status"] == "offen" and secrets.compare_digest(f["code"].encode(), code)), None)


def _wann(t, now):
    a = dt.datetime.fromtimestamp(t, now.tzinfo)
    tage = (a.date() - now.date()).days
    tag = {0: "heute", 1: "morgen"}.get(tage) or "am " + ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")[a.weekday()]
    return f"{tag} um {a.hour} Uhr" + (f" {a.minute:02d}" if a.minute else "")


def _ausfuehren(f, ja, now):
    """Was ein Ja oder Nein bewirkt. Gibt den Satz zurück, den Julius danach liest."""
    if f["art"] == "probe":
        return "Klappt! So rufe ich dich an, wenn ich dich brauche." if ja else "Okay. Schreib Claude im Chat, was nicht gut war."
    if f["art"] != "freigabe":
        return "Gut, danke. Ist es morgen noch nicht erledigt, melde ich mich wieder."
    import durchblick_inbox as di
    warten = {v["name"] for v in di.pending()}
    namen = [n for n in (s.split(":", 1)[1] for s in f["stuecke"]) if n in warten]
    if not namen:
        return "Darum hast du dich schon gekümmert."
    if not ja:
        if len(namen) > 1:
            return "Okay, ich lade nichts davon hoch. In der Zentrale kannst du sie einzeln ansehen und freigeben."
        di.reject(namen[0])
        return "Okay, das Video wird nicht hochgeladen."
    plan = [r["zeit"] for r in (di.approve(n, now.timestamp()) for n in namen) if r.get("ok")]
    if not plan:
        return "Das ging gerade nicht. Bitte schau in die Zentrale."
    return f"Alles klar. Das Video geht {_wann(plan[0], now)} raus." if len(plan) == 1 else f"Alles klar, {len(plan)} Videos sind freigegeben. Das erste geht {_wann(min(plan), now)} raus."


def beantworten(code, antwort, now=None):
    """Ja oder Nein zu einer offenen Frage, von der Anruf-Seite oder aus der ntfy-Nachricht. None: Code unbekannt oder schon beantwortet."""
    now = now or store.now()
    with store.LOCK:
        d = _lesen()
        f = finden(code, d)
        if not f or antwort not in ("ja", "nein") or (antwort == "nein" and not f["nein"]):
            return None
        text = _ausfuehren(f, antwort == "ja", now)
        f.update(status=antwort, beantwortet=now.timestamp())
        d["fertig"].update({s: now.timestamp() for s in f["stuecke"]})
        _schreiben(d)
    store.log("ok", f"Anruf beantwortet mit {antwort.capitalize()}: {f['kurz']} {text}", agent="publisher")
    return text


def _holen(seit):
    req = urllib.request.Request(f"{push.SERVER}/{antwort_thema()}/json?poll=1&since={int(seit)}", headers={"User-Agent": "shorts-zentrale"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(65536).decode("utf-8", "replace")


def antworten_lesen(now=None):
    """Liest, was die Knöpfe der ntfy-App geschickt haben. Nur wenn eine Frage offen ist, sonst wird ntfy.sh nicht gefragt."""
    now = now or store.now()
    offen = [f for f in _lesen()["fragen"] if f["status"] == "offen"]
    if not offen:
        return 0
    n = 0
    for zeile in (_holen_impl or _holen)(min(f["klingelt"][0] for f in offen) - 30).splitlines():
        try:
            e = json.loads(zeile)
            m = re.fullmatch(r"(ja|nein) ([A-Za-z0-9_-]{16,64})", str(e.get("message") or "").strip()) if e.get("event") == "message" else None
        except (ValueError, AttributeError):
            continue
        text = beantworten(m.group(2), m.group(1), now) if m else None
        if text:
            n += 1
            push.send("Erledigt", text, tags=["white_check_mark"], force=True)
    return n


def video(code, nummer=0):
    """Datei des Videos, nach dem gerade gefragt wird (Vorschau auf der Anruf-Seite im WLAN zu Hause). Ohne gültigen Code nichts."""
    import durchblick_inbox as di
    f = finden(code)
    namen = [s.split(":", 1)[1] for s in f["stuecke"]] if f and f["art"] == "freigabe" else []
    if not 0 <= nummer < len(namen):
        return None
    pfad = di.video_path(namen[nummer])
    return pfad if os.path.exists(pfad) else None


def frage(code):
    """Für die Anruf-Seite in der Zentrale: Text und Knöpfe zu einem gültigen Code."""
    f = finden(code)
    return {"ok": True, "text": f["text"], "ja": f["ja"], "nein": f["nein"], "videos": len(f["stuecke"]) if f["art"] == "freigabe" else 0} if f else None


def tick(now=None):
    """Läuft im eigenen Faden (server.anruf_worker): Antworten lesen, dann höchstens einmal klingeln. Gibt zurück, nach wie vielen Sekunden es weitergeht."""
    now, cfg = now or store.now(), store.config()
    s = push.settings(cfg)
    if not s["topic"]:
        return 60
    try:
        antworten_lesen(now)
    except (OSError, ValueError) as e:              # Netz weg oder ntfy.sh gerade nicht da: beim nächsten Mal
        print("Anruf, Antworten:", type(e).__name__, flush=True)
    _anrufen(lambda d: _dran(d, cfg, now, s["on"] and cfg.get("anruf_on", True) is not False), cfg, now)
    return 10 if any(f["status"] == "offen" and now.timestamp() - f["klingelt"][-1] < FRISCH for f in _lesen()["fragen"]) else 60


def overview(cfg):
    """Für die Karte in der Zentrale. Ohne Code und ohne Themen."""
    d = _lesen()
    zeig = lambda f: {"art": f["art"], "kurz": f["kurz"], "status": f["status"], "zeit": f["klingelt"][-1], "mal": len(f["klingelt"])}
    return {"on": cfg.get("anruf_on", True) is not False, **zeiten(cfg), "handy": "iphone" if cfg.get("anruf_handy") == "iphone" else "android",
            "bereit": bool(push.settings(cfg)["topic"] and push.settings(cfg)["on"]), "offen": [zeig(f) for f in d["fragen"] if f["status"] == "offen"],
            "letzte": [zeig(f) for f in reversed(d["fragen"]) if f["status"] not in ("offen", "überholt")][:3],
            "probe": next((f["status"] for f in reversed(d["fragen"]) if f["art"] == "probe"), "")}
