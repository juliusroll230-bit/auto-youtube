"""Anruf aufs Handy (seit 24.12.2026, Julius: „wie beim Anrufen, dass du annehmen kannst und dann halt gespielt wird, also nicht gesagt wird, was los ist“).

Kein Anruf mit Telefonnummer (der bräuchte ein Konto der Eltern und kostet pro Anruf), sondern dasselbe Gefühl über ntfy, gratis:
1. Das Handy klingelt. In der Nachricht steht nur, wer anruft, ein Tipp darauf öffnet den Anruf mit „Annehmen“ und „Ablehnen“ (dieselben Knöpfe hat auch die Nachricht, wenn Android sie zeigt).
2. „Annehmen“ öffnet die Anruf-Seite (docs/anruf.html). Dort spricht eine echte Stimme (docs/anruf/*.mp3) und die Titel stehen auf dem Bildschirm.
3. NACHREICHEN Sekunden nach dem Klingeln wird aus der Nachricht eine leise: worum es geht, mit Ja und Nein. Diese Knöpfe drückt die ntfy-App, darum gehen sie auch unterwegs.

- Ist das Handy stumm, bleibt es still (Julius 25.12.: „Wenn es stumm ist, dann soll es nicht sein“). Darum Stufe 4 und nie Stufe 5: die klingelt trotzdem.
  Welcher Klingelton kommt, stellt Julius einmal in der ntfy-App ein (docs/klingelton.html). Damit er nur bei Anrufen kommt, bekommt nichts anderes Stufe 4.
- Angerufen wird nur, wenn ohne Julius nichts weitergeht: ein Video wartet auf Freigabe, eine Verbindung zu YouTube ist abgelaufen, der PC war lange aus.
- Nie nachts und nicht in der Schulzeit (anruf_von, anruf_we, anruf_bis), höchstens TAG_HOECHSTENS mal am Tag. Nach „Ablehnen“ klingelt es RUHE lang gar nicht,
  worum es ging, steht sofort in der leisen Nachricht (wie ein verpasster Anruf).
- Die Antworten schickt die ntfy-App an ein zweites geheimes Thema (anruf_topic), das die Zentrale mithört, solange jemand antworten kann (zuhoeren).
  Im WLAN zu Hause gehen auch die Knöpfe auf der Anruf-Seite, dort sieht man das Video.
- Jede Frage hat einen Einmal-Code. „Ja“ gibt genau die Videos frei, die in der Frage standen, auch wenn inzwischen neue da sind.
Codes und Themen stehen nie im Protokoll, im Dashboard oder in der Kopie für den PC.
"""
import base64
import datetime as dt
import json
import os
import re
import secrets
import threading
import time
import traceback
import urllib.request

import push
import store

DATEI = "anruf.json"
PAUSE = (2 * 3600, 5 * 3600, 20 * 3600, 24 * 3600)  # Wartezeit bis zum nächsten Klingeln, wenn niemand antwortet
MAX_KLINGELN = len(PAUSE) + 1                       # danach gibt die Zentrale bei dieser Frage auf (sie steht weiter in der Zentrale)
TAG_HOECHSTENS = 4                                  # so oft klingelt es höchstens am Tag, egal wie viel los ist
ABSTAND = 20 * 60                                   # zwischen zwei Anrufen
RUHE = 4 * 3600                                     # „Ablehnen“ gedrückt: so lange klingelt gar nichts
NACHREICHEN = 25                                    # Sekunden nach dem Klingeln, dann steht in der Nachricht, worum es geht
PROBE_NACHREICHEN = 45                              # beim Probe-Anruf etwas später: solange kann Julius die Nachricht gedrückt halten und den Klingelton einstellen
NOCHMAL = 24 * 3600                                 # „Mach ich“ gesagt, aber nach einem Tag immer noch kaputt: wieder fragen
PC_VERREIST = 4 * 24 * 3600                         # PC noch länger aus: dann ist das Absicht (Urlaub), kein Anruf mehr
STILLE = 75                                         # ntfy.sh meldet sich alle 45 Sekunden; kommt so lange nichts, ist die Leitung tot
TAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
WECKER = threading.Event()                          # beendet die Pause bis zum nächsten tick (Probe-Anruf, Antwort)
NEU = threading.Event()                             # es hat geklingelt: ab jetzt zuhören


def seite():
    """Die Anruf-Seite auf der Homepage (GitHub Pages, https). Sie geht auch unterwegs auf, was gefragt wird, steht nur hinter dem # im Link."""
    repo = os.environ.get("SCRIPTS_REPO", "").strip()
    return "https://{}.github.io/{}/anruf.html".format(*repo.split("/", 1)) if "/" in repo else ""


def _lesen():
    d = store.read(DATEI, {}) or {}
    return {"fragen": d.get("fragen") or [], "fertig": d.get("fertig") or {}, "klingelt": d.get("klingelt") or [], "ruhe": d.get("ruhe") or 0}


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


def _kurz(text, n=80):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + " …"


def _und(namen):
    return namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " und " + namen[-1]


# Eine Frage: wer (ruft an), bild (docs/anruf/<bild>.jpg), spruch (docs/anruf/<spruch>.mp3, Text dazu in docs/anruf.html), kurz und text (stille Nachricht),
# karte und zeilen (steht während des Anrufs auf dem Bildschirm), ja und nein (Knöpfe), stuecke (worum es genau geht).

def _freigabe(neu):
    import durchblick_inbox as di
    warten = [v for v in di.pending() if neu("freigabe:" + v["name"]) and not (di.meta_of(v["name"]) or {}).get("fuer_kinder")]     # Videos für Kinder lädt nur Julius selbst hoch
    gut = [v for v in warten if not v.get("hinweis")]
    was = gut if len(gut) > 1 else (gut or warten)[:1]                 # ein Video mit Warnung wird immer einzeln gefragt
    if not was:
        return None
    kanal = lambda v: di.KANAELE[v["kanal"]].get("zu") or v["kanal"]        # Shorts aus langen Geschichten laufen auf dem großen Kanal
    kanaele = list(dict.fromkeys(map(kanal, was)))
    wer = di.KANAELE[kanaele[0]]["name"] if len(kanaele) == 1 else "Zentrale"
    a = {"art": "freigabe", "wer": wer, "bild": kanaele[0] if len(kanaele) == 1 else "",
         "karte": "Neues Video" if len(was) == 1 else "Neue Videos", "nein": "Nein", "stuecke": ["freigabe:" + v["name"] for v in was]}
    if len(was) == 1:
        v, hinweis = was[0], _kurz(was[0].get("hinweis"), 100).rstrip(".")
        return {**a, "spruch": "hinweis" if hinweis else "video", "kurz": "Ein neues Video ist fertig", "zeilen": [_kurz(v["titel"])], "hinweis": hinweis, "ja": "Ja, hochladen",
                "text": f"{wer}: „{_kurz(v['titel'])}“. " + (f"Die Prüfung meldet: {hinweis}. Soll ich es trotzdem hochladen?" if hinweis else "Soll ich es hochladen?")}
    zeilen = [_kurz(v["titel"], 60) + ("" if len(kanaele) == 1 else f" ({di.KANAELE[kanal(v)]['name']})") for v in was[:4]] + ([f"und {len(was) - 4} mehr"] if len(was) > 4 else [])
    beide = len(was) == 2
    return {**a, "spruch": "zwei" if beide else "mehrere", "kurz": f"{'Zwei' if beide else len(was)} neue Videos sind fertig", "zeilen": zeilen, "ja": "Ja, beide" if beide else "Ja, alle",
            "text": ("" if wer == "Zentrale" else wer + "\n") + "\n".join("• " + z for z in zeilen) + f"\nSoll ich {'beide' if beide else 'alle'} hochladen?"}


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
    namen = [_kurz(n, 40) for n in weg[:4]]
    return {"art": "verbindung", "wer": "Zentrale", "bild": "", "spruch": "verbindung", "karte": "Bitte neu verbinden", "zeilen": namen, "kurz": "Eine Verbindung zu YouTube ist abgelaufen",
            "text": f"{_und(namen)}: Solange lade ich dort nichts hoch. Bitte in der Zentrale neu verbinden.", "ja": "Mach ich", "nein": "", "stuecke": ["verbindung:" + n for n in weg]}


def _pc(neu, now):
    """Nur wenn der PC lange aus war und deshalb wirklich ein Kanal leer läuft."""
    import durchblick_inbox as di
    import pc_status
    p = pc_status.zeigen(now.timestamp())
    if not p.get("da") or not p.get("still") or now.timestamp() - p["gesehen"] > PC_VERREIST or not neu("pc"):
        return None
    leer = [k["name"] for k in di.stand().values() if k["verbunden"] and not k["pause"] and k["vorrat"] < max(1, k["pro_tag"])][:3]
    if not leer:
        return None
    seit = TAGE[dt.datetime.fromtimestamp(p["gesehen"], now.tzinfo).weekday()]
    return {"art": "pc", "wer": "Zentrale", "bild": "", "spruch": "pc", "karte": "Bald ohne Videos", "zeilen": leer, "kurz": "Dein PC war lange aus",
            "text": f"Seit {seit} war er nicht mehr an. Bald gehen die Videos aus bei {_und(leer)}. Schalte ihn bitte einmal an, den Rest macht er allein.",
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
            out[art] = a
    return out


# --- Klingeln --------------------------------------------------------------------------------------

def link(f, cfg, angenommen=False):
    """Link auf die Anruf-Seite. Alles steht hinter dem #, das schickt der Browser an niemanden. angenommen: Die Stimme spricht gleich los."""
    base = push.settings(cfg)["base"]
    d = {"c": f["code"], "w": f["wer"], "p": f["bild"], "s": f["spruch"], "k": f["karte"], "z": f["zeilen"], "h": f.get("hinweis") or "", "j": f["ja"], "n": f["nein"], "b": base, "a": int(angenommen)}
    roh = base64.urlsafe_b64encode(json.dumps({k: v for k, v in d.items() if v}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).decode().rstrip("=")
    ziel = seite() or (base + "/anruf" if base else "")
    return f"{ziel}#{roh}" if ziel else ""


def _knopf(text, wort):
    return {"action": "http", "label": text, "url": f"{push.SERVER}/{antwort_thema()}", "method": "POST", "body": wort, "clear": True}


def _klingeln(f, cfg):
    """Nur wer anruft, sonst nichts. Android klappt die Knöpfe oft ein (Julius 25.12.: „Ich sehe die Knöpfe nicht“), darum reicht ein Tipp auf die Nachricht:
    Dann öffnet sich der Anruf mit „Annehmen“ und „Ablehnen“ in groß, und nach „Annehmen“ spricht die Stimme sofort. Die eigene Kennung (seq) je Klingeln braucht es, damit daraus später die leise Nachricht werden kann."""
    if not link(f, cfg):                            # ohne Adresse gibt es nichts anzunehmen: dann gleich sagen, worum es geht
        return _nachricht(f, cfg, 4)
    return push.send(f"{f['wer']} ruft an", "Hier tippen und rangehen", tags=["telephone_receiver"], priority=4, cfg=cfg, force=f["art"] == "probe", seq=f["seq"], click=link(f, cfg),
                     actions=[{"action": "view", "label": "Annehmen", "url": link(f, cfg, True), "clear": True}, _knopf("Ablehnen", f"ablehnen {f['code']} {len(f['klingelt'])}")])


def _nachricht(f, cfg, stufe=2):
    """Worum es geht, ohne Ton, mit Ja und Nein. Ersetzt das Klingeln (gleiche Kennung).
    Ein Tipp auf die Nachricht öffnet die ntfy-App (kein click): Dort sind die Knöpfe immer zu sehen, in der Leiste klappt Android sie oft ein.
    „Anhören“ steht vorn, wo eben noch „Annehmen“ war: Wer genau beim Wechsel tippt, lädt so nichts aus Versehen hoch."""
    ziel, base = link(f, cfg, True), push.settings(cfg)["base"]
    knoepfe = [{"action": "view", "label": "Anhören", "url": ziel}] if ziel else []
    if f["nein"]:
        knoepfe.append(_knopf(f["nein"], "nein " + f["code"]))
    elif f["art"] == "verbindung" and base:
        knoepfe.append({"action": "view", "label": "Zentrale öffnen", "url": push.link(base, WEITER["verbindung"][1][1:])})
    knoepfe.append(_knopf(f["ja"], "ja " + f["code"]))
    return push.send(f["kurz"], f["text"], tags=["speech_balloon"], priority=stufe, cfg=cfg, force=f["art"] == "probe", seq=f["seq"], actions=knoepfe)


def _anrufen(waehlen, cfg, now):
    """Merkt sich die Frage und klingelt dann (Netz nie unter LOCK). waehlen(d) gibt die Frage aus d zurück oder None. Klappt es nicht, ist die Frage wieder weg."""
    t = now.timestamp()
    with store.LOCK:
        d = _lesen()
        vorher = json.dumps(d)
        f = waehlen(d)
        if f:
            alt = f.get("seq", "")
            f["klingelt"].append(t)
            f.update(seq=secrets.token_hex(8), nachricht=t + (PROBE_NACHREICHEN if f["art"] == "probe" else NACHREICHEN))
            d["klingelt"] += [t] if f["art"] != "probe" else []
        if json.dumps(d) != vorher:
            _schreiben(d)
    if not f:
        return False
    try:
        if _klingeln(f, cfg):
            NEU.set(), WECKER.set()
            _weg([alt], cfg)                        # die leise Nachricht vom letzten Mal
            return True
    except (OSError, ValueError) as e:
        print("Anruf, Klingeln:", type(e).__name__, flush=True)
    with store.LOCK:            # der nächste Versuch kommt nach ABSTAND, so gibt es auch bei Störungen keine Flut von Nachrichten
        d = _lesen()
        for x in d["fragen"]:
            if x["code"] == f["code"]:
                x.update(klingelt=x["klingelt"][:-1], seq=alt, nachricht=0)
        d["fragen"] = [x for x in d["fragen"] if x["klingelt"]]
        _schreiben(d)
    return False


def _weg(kennungen, cfg):
    for seq in filter(None, kennungen):
        try:
            push.loeschen(seq, cfg)
        except OSError as e:                        # Netz weg: die alte Nachricht bleibt liegen, ihre Knöpfe richten nichts Falsches an
            print("Anruf, Aufräumen:", type(e).__name__, flush=True)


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
            grund.pop(f["art"])                     # sonst klingelt es im selben Moment noch einmal, als neue Frage
        elif f["status"] == "offen" and f["art"] == "probe" and t - f["klingelt"][-1] > 3600:
            f["status"] = "keine Antwort"
    if not grund or t < d["ruhe"] or not im_fenster(cfg, now) or (d["klingelt"] and t - d["klingelt"][-1] < ABSTAND):
        return None
    if sum(1 for x in d["klingelt"] if dt.datetime.fromtimestamp(x, now.tzinfo).date() == now.date()) >= TAG_HOECHSTENS:
        return None
    for art, a in grund.items():
        f = next((x for x in d["fragen"] if x["status"] == "offen" and x["art"] == art), None)
        if not a or (f and (len(f["klingelt"]) >= MAX_KLINGELN or t - f["klingelt"][-1] < PAUSE[len(f["klingelt"]) - 1])):
            continue
        if f and f["stuecke"] == a["stuecke"]:
            return f
        if f:                                       # inzwischen wartet etwas anderes: neu fragen
            f["status"] = "überholt"
        d["fragen"].append(_neue_frage(a))
        return d["fragen"][-1]
    return None


def probe(now=None):
    """Knopf „Probe-Anruf“: klingelt sofort, auch nachts, und prüft den ganzen Weg bis zur Antwort."""
    cfg, now = store.config(), now or store.now()
    f = _neue_frage({"art": "probe", "wer": "Zentrale", "bild": "", "spruch": "probe", "karte": "", "zeilen": [], "kurz": "Probe-Anruf",
                     "text": "Das ist nur eine Probe. Hat alles geklappt? Dann tippe auf Ja.", "ja": "Ja", "nein": "Nein", "stuecke": []})

    def waehlen(d):
        for x in d["fragen"]:
            if x["art"] == "probe" and x["status"] == "offen":
                x["status"] = "überholt"
        d["fragen"].append(f)
        return f
    return _anrufen(waehlen, cfg, now)


# --- Antworten -------------------------------------------------------------------------------------

WEITER = {"verbindung": ("Zentrale öffnen", "/#kanal/kanaele"), "freigabe": ("Zentrale öffnen", "/#durchblick")}    # Knopf nach der Antwort auf der Anruf-Seite


def finden(code, d=None):
    """Frage zum Einmal-Code oder None, wenn sie schon beantwortet ist. Auch eine überholte Frage gilt noch: Wer dort Ja drückt, meint genau die Videos von damals."""
    code = str(code or "").encode("utf-8")
    return next((f for f in (d or _lesen())["fragen"] if f["status"] not in ("ja", "nein") and secrets.compare_digest(f["code"].encode(), code)), None)


def _wann(t, now):
    a = dt.datetime.fromtimestamp(t, now.tzinfo)
    tag = {0: "heute", 1: "morgen"}.get((a.date() - now.date()).days) or "am " + TAGE[a.weekday()]
    return f"{tag} um {a.hour} Uhr" + (f" {a.minute:02d}" if a.minute else "")


def _ausfuehren(f, ja, now):
    """Was ein Ja oder Nein bewirkt. Gibt den Satz zurück, den Julius danach liest, und den Spruch, den er dazu hört (docs/anruf/*.mp3)."""
    if f["art"] == "probe":
        return ("Klappt! So rufe ich dich an, wenn ich dich brauche.", "danke") if ja else ("Okay. Schreib Claude im Chat, was nicht gut war.", "")
    if f["art"] != "freigabe":
        return "Gut, danke. Ist es morgen noch nicht erledigt, melde ich mich wieder.", "danke"
    import durchblick_inbox as di
    warten = {v["name"] for v in di.pending()}
    namen = [n for n in (s.split(":", 1)[1] for s in f["stuecke"]) if n in warten]
    if not namen:
        return "Darum hast du dich schon gekümmert.", ""
    if not ja:
        if len(namen) > 1:
            return "Okay, ich lade nichts davon hoch. In der Zentrale kannst du sie einzeln ansehen und freigeben.", "nein"
        di.reject(namen[0])
        return "Okay, das Video wird nicht hochgeladen.", "nein"
    plan = [r["zeit"] for r in (di.approve(n, now.timestamp()) for n in namen) if r.get("ok")]
    if not plan:
        return "Das ging gerade nicht. Bitte schau in die Zentrale.", ""
    return (f"Alles klar. Das Video geht {_wann(plan[0], now)} raus." if len(plan) == 1 else f"Alles klar, {len(plan)} Videos sind freigegeben. Das erste geht {_wann(min(plan), now)} raus."), "ja"


def beantworten(code, antwort, now=None, ersetzen=False):
    """Ja oder Nein zu einer Frage: {art, text, spruch, seq}. None: Code unbekannt oder schon beantwortet.
    Kam die Antwort von der Anruf-Seite, nimmt _nachreichen die Nachricht danach vom Handy. ersetzen: Sie kam aus der Nachricht, die bleibt für das „Erledigt“ stehen."""
    now = now or store.now()
    with store.LOCK:
        d = _lesen()
        f = finden(code, d)
        if not f or antwort not in ("ja", "nein") or (antwort == "nein" and not f["nein"]):
            return None
        text, spruch = _ausfuehren(f, antwort == "ja", now)
        seq = f.get("seq", "")
        f.update(status=antwort, beantwortet=now.timestamp(), seq="" if ersetzen else seq)
        d["fertig"].update({s: now.timestamp() for s in f["stuecke"]})
        _schreiben(d)
    store.log("ok", f"Anruf beantwortet mit {antwort.capitalize()}: {f['kurz']}. {text}", agent="publisher")
    WECKER.set()
    return {"art": f["art"], "text": text, "spruch": spruch, "seq": seq}


def ablehnen(code, nr=None, now=None):
    """Roter Knopf: RUHE lang klingelt gar nichts, dafür kommt sofort die leise Nachricht. nr sagt, zu welchem Klingeln der Knopf gehört: ein alter Druck gilt nicht noch einmal."""
    now = now or store.now()
    with store.LOCK:
        d = _lesen()
        f = finden(code, d)
        mal = len(f["klingelt"]) if f else 0
        if not f or f["status"] != "offen" or f.get("abgelehnt") == mal or nr not in (None, mal):
            return False
        f.update(abgelehnt=mal, nachricht=now.timestamp())
        d["ruhe"] = d["ruhe"] if f["art"] == "probe" else now.timestamp() + RUHE
        _schreiben(d)
    store.log("ok", "Anruf abgelehnt." + ("" if f["art"] == "probe" else f" Die Zentrale klingelt frühestens {_wann(d['ruhe'], now)} wieder."), agent="publisher")
    WECKER.set()
    return True


def _zeile(zeile, now=None):
    """Eine Zeile aus dem Antwort-Thema. Alles, was nicht genau passt, zählt nicht."""
    try:
        e = json.loads(zeile)
        m = re.fullmatch(r"(?:(ja|nein)|ablehnen) ([A-Za-z0-9_-]{16,64})(?: (\d{1,2}))?", str(e.get("message") or "").strip()) if e.get("event") == "message" else None
    except (ValueError, AttributeError):
        return
    if m and not m.group(1):
        ablehnen(m.group(2), int(m.group(3) or 0), now)
    elif m:
        a = beantworten(m.group(2), m.group(1), now, ersetzen=True)
        if a:
            push.send("Erledigt", a["text"], tags=["white_check_mark"], priority=2, force=True, seq=a["seq"])       # an die Stelle der Nachricht, die er gerade angetippt hat


def _merke(code, **neu):
    with store.LOCK:
        d = _lesen()
        for f in d["fragen"]:
            if f["code"] == code:
                f.update(neu)
        _schreiben(d)


def _seit():
    """Ab wann Antworten zählen: seit dem ersten Klingeln der ältesten Frage, deren Knöpfe noch auf dem Handy liegen können. None: niemand kann antworten."""
    t = store.now().timestamp()
    return min((f["klingelt"][0] for f in _lesen()["fragen"] if f["klingelt"] and f["status"] not in ("ja", "nein") and t - f["klingelt"][-1] < 7 * 86400), default=None)


def _strom(seit, dauer=1800):
    """Liest erst die gespeicherten Antworten, dann jede neue in dem Moment, in dem sie kommt."""
    ende = time.monotonic() + dauer
    req = urllib.request.Request(f"{push.SERVER}/{antwort_thema()}/json?since={int(seit) - 900}", headers={"User-Agent": "shorts-zentrale"})     # 15 Minuten früher: die Uhren gehen nie ganz gleich
    with urllib.request.urlopen(req, timeout=STILLE) as r:
        while time.monotonic() < ende and _seit():
            zeile = r.readline(65536)
            if not zeile:
                return
            try:
                _zeile(zeile)
            except Exception:  # noqa: BLE001  (eine kaputte Antwort hält die nächsten nicht auf)
                traceback.print_exc()


def zuhoeren():
    """Eigener Faden: hört das Antwort-Thema mit, solange jemand antworten kann. Ein Knopf auf dem Handy wirkt so sofort. ntfy.sh nicht da: immer seltener versuchen."""
    pause = 5
    while True:
        try:
            seit = _seit()
            if not seit:
                NEU.wait(600)
                NEU.clear()
                continue
            _strom(seit)
            pause = 5
        except Exception as e:  # noqa: BLE001
            print("Anruf, Antworten:", type(e).__name__, flush=True)
            pause = min(300, pause * 2)
        time.sleep(pause)


def video(code, nummer=0):
    """Datei des Videos, nach dem gefragt wird (Vorschau auf der Anruf-Seite im WLAN zu Hause). Ohne gültigen Code nichts."""
    import durchblick_inbox as di
    f = finden(code)
    namen = [s.split(":", 1)[1] for s in f["stuecke"]] if f and f["art"] == "freigabe" else []
    if not 0 <= nummer < len(namen):
        return None
    pfad = di.video_path(namen[nummer])
    return pfad if os.path.exists(pfad) else None


def frage(code):
    """Für die Anruf-Seite in der Zentrale: was zu einem gültigen Code auf dem Bildschirm steht."""
    f = finden(code)
    return {"ok": True, "w": f["wer"], "p": f["bild"], "s": f["spruch"], "k": f["karte"], "z": f["zeilen"], "h": f.get("hinweis") or "", "j": f["ja"], "n": f["nein"],
            "videos": len(f["stuecke"]) if f["art"] == "freigabe" else 0} if f else None


def antwort_seite(code, wort):
    """Was die Anruf-Seite nach einem Druck zeigt, oder None."""
    if wort == "ablehnen":
        return {"ok": True, "text": "", "ruhe": _lesen()["ruhe"] > store.now().timestamp()} if ablehnen(code) else None
    a = beantworten(code, wort)
    if not a:
        return None
    klang = seite().replace("anruf.html", "klingelton.html")
    text, url = ("Klingelton aussuchen", klang) if a["art"] == "probe" else WEITER.get(a["art"], ("", ""))
    return {"ok": True, "text": a["text"], "spruch": a["spruch"], **({"weiter": text, "url": url} if url else {})}


def _nachreichen(cfg, now):
    """Aus dem Klingeln wird die leise Nachricht. Gibt zurück, in wie vielen Sekunden die nächste dran ist."""
    t = now.timestamp()
    with store.LOCK:
        d = _lesen()
        offen = [f for f in d["fragen"] if f["status"] == "offen" and f.get("nachricht")]
        dran = [f for f in offen if f["nachricht"] <= t]
        for f in dran:
            f["nachricht"] = t + 60                 # falls das Netz gerade weg ist: gleich noch einmal
        weg = [f["seq"] for f in d["fragen"] if f.get("seq") and f["status"] not in ("offen", "keine Antwort")]     # anders erledigt: die Nachricht verschwindet vom Handy
        for f in d["fragen"]:
            f["seq"] = "" if f.get("seq") in weg else f.get("seq", "")
        if dran or weg:
            _schreiben(d)
    for f in dran:
        try:
            if _nachricht(f, cfg):
                _merke(f["code"], nachricht=0)
                f["nachricht"] = 0
        except (OSError, ValueError) as e:
            print("Anruf, Nachricht:", type(e).__name__, flush=True)
    _weg(weg, cfg)
    return min([f["nachricht"] - t for f in offen if f["nachricht"]], default=60)


def tick(now=None):
    """Läuft im eigenen Faden (server.anruf_worker): höchstens einmal klingeln, dann nachreichen, worum es geht. Gibt zurück, nach wie vielen Sekunden es weitergeht."""
    now, cfg = now or store.now(), store.config()
    s = push.settings(cfg)
    if not s["topic"]:
        return 60
    _anrufen(lambda d: _dran(d, cfg, now, s["on"] and cfg.get("anruf_on", True) is not False), cfg, now)
    return max(1, min(60, _nachreichen(cfg, now)))


def warten(sekunden):
    WECKER.wait(sekunden)
    WECKER.clear()


def overview(cfg):
    """Für die Karte in der Zentrale. Ohne Code und ohne Themen."""
    d, t = _lesen(), store.now().timestamp()
    status = lambda f: "abgelehnt" if f["status"] == "offen" and f.get("abgelehnt") == len(f["klingelt"]) else f["status"]
    zeig = lambda f: {"art": f["art"], "kurz": f["kurz"], "status": status(f), "zeit": f["klingelt"][-1], "mal": len(f["klingelt"])}
    return {"on": cfg.get("anruf_on", True) is not False, **zeiten(cfg), "ruhe": d["ruhe"] if d["ruhe"] > t else 0, "klang": seite().replace("anruf.html", "klingelton.html"),
            "bereit": bool(push.settings(cfg)["topic"] and push.settings(cfg)["on"]), "offen": [zeig(f) for f in d["fragen"] if f["status"] == "offen"],
            "letzte": [zeig(f) for f in reversed(d["fragen"]) if f["status"] not in ("offen", "überholt")][:3],
            "probe": next((status(f) for f in reversed(d["fragen"]) if f["art"] == "probe"), "")}
