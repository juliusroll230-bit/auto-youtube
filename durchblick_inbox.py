"""Annahmestelle für Videos vom PC (Blender), mehrere Kanäle.

20.12.2026 Durchblick (Julius: „Freigabe in der Zentrale, dann automatisch hochladen“).
22.12.2026 dazu Kugeln, In this town und der Nischen-Kanal (Julius: „nur auf meinem PC gerendert … auch automatisch hochgeladen“).
23.12.2026 dazu Schiefstadt: diese Videos baut der Server selbst (serverbau.py) und legt sie mit aufnehmen() hier ab. Ab da läuft alles gleich.

Der PC schickt fertige Videos: POST /api/pc/inbox (alter Weg: /api/durchblick/inbox), multipart mit „daten“ (JSON) und „video“ (mp4),
Schlüssel als „Authorization: Bearer …“. Feld „kanal“ in den Daten sagt, wohin das Video gehört (KANAELE).
Kanal mit Freigabe: wartet auf Julius. Kanal ohne Freigabe: kurze Prüfung (videocheck), dann nächster freier Sendeplatz.
Fällt die Prüfung durch, wartet das Video auf Julius, statt kaputt online zu gehen.
Schlüssel nur in der Konfiguration (durchblick_key), nie im Chat, Log oder Repo.
"""
import datetime
import hmac
import json
import os
import re
import shutil
import time

import kanal_lernen
import kontingent
import store
import yt

MAX_BYTES = 100 * 1024 * 1024
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
SLOTS_KEY = "durchblick_slots"          # Sendezeiten von Durchblick, Standard 10 und 16 Uhr
DEFAULT_SLOTS = (10, 16)
STATE_FILE = "durchblick_freigaben.json"
FEHLT_FILE = "fehlt.json"            # {Video: Kanal}: der PC soll es noch einmal schicken (verlorene)
VERSUCHE = 3                            # so oft wird ein Upload probiert, danach „fehler“
ZU_SPAET = 3 * 3600                     # Platz länger verpasst (Server aus): neuer Platz statt alles auf einmal
AUFHEBEN = 14 * 86400                   # Videodateien nach dem Upload so lange behalten (TikTok nimmt sie von hier)

# Kanäle, für die der PC baut. „freigabe“: erst Julius fragen. „ersatz“: Kanal, der genommen wird, solange kein eigener verbunden ist.
# „umbau“: alter Kanal, der zu diesem wird (Julius 22.12.: „How Is It Built wandeln wir um“), siehe umwandeln().
# „auftritt“: Name auf YouTube, Banner, Kanaltext und Wasserzeichen dazu liegen in assets/pc-kanaele/<kanal>/ (server.pc_auftritt).
# „server“: das Video baut der Server selbst (serverbau.py), der PC wird dafür nicht gebraucht. „sprache“: Standard Englisch.
# „lang“: lange Videos im Querformat (Skripte in ps1/lang/). „tage“: nur an diesen Wochentagen senden (0 = Montag), ohne Angabe jeden Tag.
# „woche“: nur jede zweite Woche (0 oder 1, siehe woche()), so wechseln sich zwei Kanäle ab.
# „auf“: läuft auf einem Kanal, den die Zentrale schon anders kennt (haupt); „ersatz“ nennt dann dessen Zugang. Kein eigener Auftritt, Banner und Name bleiben.
# „skripte“: Ordner mit den Skripten, die der PC baut. Der Server zählt sie nur (skripte_offen), damit die Zentrale zeigt, wie viele bereitliegen.
# „alt_privat“: YouTube-Kanal-ID, deren alte Videos einmal auf privat gehen (Julius 23.12.: „Ja, auf privat stellen“), siehe server.alte_videos_privat().
KANAELE = {
    "durchblick": {"name": "Durchblick", "freigabe": True, "slots": DEFAULT_SLOTS, "auftritt": "Durchblick", "sprache": "de", "skripte": "pc/durchblick/skripte"},
    # 26.12.2026 Julius: Hauptkanal umbauen, drei Formate testen (Größenvergleiche, Technik, Erdkunde). Jedes neue ersetzt am selben Tag ein altes (store.hours_for).
    "hauptkanal": {"name": "60 Sekunden Wissen in 3D", "freigabe": True, "slots": (12,), "ersatz": "refresh_token", "auf": "haupt", "sprache": "de", "skripte": "pc/hauptkanal/skripte"},
    # 28.12.2026 Julius: „können wir davon 2 Videos am Tag auf dem Hauptkanal posten“ (Held mit Superkraft im Kino-Look). Dafür ein Größenvergleich am Tag statt drei.
    # Ohne Freigabe, sie gehen von selbst raus (Julius 28.12.: „das heute schon das erste hochgeladen wird und das das dann jeden tag funktioniert“).
    "aura": {"name": "Held mit Superkraft", "freigabe": False, "slots": (16, 19), "ersatz": "refresh_token", "auf": "haupt", "sprache": "de", "skripte": "pc/aura/skripte"},
    "kugeln": {"name": "Kugel-Mühle", "freigabe": False, "slots": (10, 13, 16, 19, 21), "umbau": "built", "auftritt": "Marble Mill"},
    "stadt": {"name": "In this town", "freigabe": False, "slots": (18,), "ersatz": "en_token", "auftritt": "One Rule Town", "skripte": "pc/stadt/skripte"},
    "nische": {"name": "3D-Vergleiche", "freigabe": False, "slots": (14, 19), "umbau": "pxen", "auftritt": "Size Ladder", "skripte": "pc/vergleich/skripte"},
    "technik": {"name": "Maschinen von innen", "freigabe": False, "slots": (21,), "tage": (0, 2, 4, 6), "auftritt": "Machine Marrow", "skripte": "pc/technik/skripte"},
    "schief": {"name": "Schiefstadt", "freigabe": False, "slots": (15, 20), "umbau": "gebaut", "auftritt": "Schiefstadt", "sprache": "de", "server": "ps1"},
    "reich": {"name": "Klotz und Kohle", "freigabe": False, "slots": (17,), "tage": (5,), "umbau": "natur", "auftritt": "Klotz und Kohle", "sprache": "de", "server": "ps1", "lang": True},
    "rich": {"name": "Blocky Billions", "freigabe": False, "slots": (20,), "tage": (6,), "woche": 0, "umbau": "nature", "auftritt": "Blocky Billions", "sprache": "en", "server": "ps1", "lang": True},
    "kindheit": {"name": "Kindheit ungekürzt", "freigabe": False, "slots": (17,), "tage": (6,), "woche": 1, "umbau": "relax", "auftritt": "Kindheit ungekürzt", "sprache": "de", "server": "ps1", "lang": True,
                 "alt_privat": "UC5alA3gCs-uH1kEZAzSzGqQ"},
    # Shorts aus den langen Geschichten (Julius 23.12.2026: „das dann noch praktisch als Shorts“): derselbe YouTube-Kanal („zu“), eigene Sendezeiten.
    # Sechs je Geschichte, und erst, wenn das lange Video online ist. „reich“ hat jede Woche eine Geschichte (täglich ein Short), die anderen jede zweite.
    "reichkurz": {"name": "Klotz und Kohle, Shorts", "freigabe": False, "slots": (17,), "tage": (0, 1, 2, 3, 4, 6), "sprache": "de", "server": "ps1", "zu": "reich"},
    "richkurz": {"name": "Blocky Billions, Shorts", "freigabe": False, "slots": (20,), "tage": (0, 2, 4), "sprache": "en", "server": "ps1", "zu": "rich"},
    "kindheitkurz": {"name": "Kindheit ungekürzt, Shorts", "freigabe": False, "slots": (17,), "tage": (0, 2, 4), "sprache": "de", "server": "ps1", "zu": "kindheit"},
}


def woche(t):
    """Gerade oder ungerade Woche (0 oder 1), Montag bis Sonntag. Nicht die Kalenderwoche: 2026 hat 53 davon, da käme zweimal dieselbe Seite."""
    lt = time.localtime(t)
    return (datetime.date(lt.tm_year, lt.tm_mon, lt.tm_mday).toordinal() - 1) // 7 % 2


def einstellungen(kanal):
    """Freigabe, Pause und Sendezeiten eines Kanals (Standard aus KANAELE, von Julius änderbar unter pc_kanaele)."""
    std = KANAELE[kanal]
    cfg = store.config()
    own = (cfg.get("pc_kanaele") or {}).get(kanal) or {}
    slots = (cfg.get(SLOTS_KEY) if kanal == "durchblick" else None) or own.get("slots") or std["slots"]
    return {"name": std["name"], "freigabe": bool(own.get("freigabe", std["freigabe"])), "pause": bool(own.get("pause", False)) or bool(std.get("zu") and einstellungen(std["zu"])["pause"]),
            "slots": [int(h) for h in slots], "tage": list(std.get("tage") or ()), "woche": std.get("woche"), "lang": bool(std.get("lang"))}


def am_tag(kanal):
    """Videos am Tag, bei Kanälen mit festen Wochentagen ein Bruchteil (1 pro Woche = 1/7)."""
    e = einstellungen(kanal)
    return len(e["slots"]) * (len(e["tage"]) or 7) / 7 / (1 if e["woche"] is None else 2)


def set_einstellungen(kanal, freigabe=None, pause=None):
    if kanal not in KANAELE:
        raise ValueError("Unbekannter Kanal.")
    with store.LOCK:
        alle = dict(store.config().get("pc_kanaele") or {})
        own = dict(alle.get(kanal) or {})
        if freigabe is not None:
            own["freigabe"] = bool(freigabe)
        if pause is not None:
            own["pause"] = bool(pause)
        alle[kanal] = own
        store.save_config(pc_kanaele=alle)
    return einstellungen(kanal)


# Alte Kanäle mit eigenem Platz in der Konfiguration (<id>_token, <id>_expired, <id>_umgebaut) statt in „xk“: Datei mit den Kanaldaten
EIGENER_PLATZ = {"relax": "relaxchannel.json", "pxen": "pxenchannel.json"}


def umwandeln():
    """Einmal beim Start: Ist der alte Kanal („umbau“) noch verbunden und der neue nicht, gehört die Verbindung ab jetzt dem neuen. Gibt die Namen zurück."""
    fertig = []
    with store.LOCK:
        cfg = store.config()
        xk, felder = dict(cfg.get("xk") or {}), {}
        for kanal, k in KANAELE.items():
            alt_id = k.get("umbau")
            platz = EIGENER_PLATZ.get(alt_id)
            alt = {"token": cfg.get(alt_id + "_token"), "expired": cfg.get(alt_id + "_expired")} if platz else xk.get(alt_id) or {}
            # Pixel Body (Julius 24.12.2026: „Ja, jetzt umbauen“) endet auch, wenn seine Verbindung gerade abgelaufen ist
            abgelaufen = alt_id == "pxen" and not alt.get("token") and bool(alt.get("expired"))
            if not (alt.get("token") or abgelaufen) or (xk.get(kanal) or {}).get("token"):
                continue
            info = store.read(platz or f"xkchannel_{alt_id}.json", None)
            if info:
                store.write(f"xkchannel_{kanal}.json", info)
            xk[kanal] = {**(xk.get(kanal) or {}), "token": alt.get("token") or None, "expired": abgelaufen}
            if alt_id == "pxen" and (info or {}).get("id"):
                xk[kanal]["alt_privat"] = info["id"]      # die alten Pixel-Videos dieses Kanals gehen auf privat, siehe server.alte_videos_privat()
            if platz:
                felder.update({alt_id + "_token": "", alt_id + "_expired": False, alt_id + "_umgebaut": k["name"]})
            else:
                xk.pop(alt_id)
            fertig.append((k["name"], (info or {}).get("title") or alt_id))
        if fertig:
            store.save_config(xk=xk, **felder)
    return fertig


def zugang(kanal, cfg=None):
    """YouTube-Zugang für den Kanal oder None. Fehlt der eigene, gilt „ersatz“ (In this town: Tiny Town Tales)."""
    cfg = cfg or store.config()
    x = (cfg.get("xk") or {}).get(KANAELE[kanal].get("zu") or kanal) or {}
    tok = "" if x.get("expired") else x.get("token")
    ersatz = KANAELE[kanal].get("ersatz")
    if not tok and not x.get("expired") and ersatz:
        tok = cfg.get(ersatz)
    return {**cfg, "refresh_token": tok, "privacy": "public"} if tok else None


def pruefen(path, lang=False):
    """Kurze Prüfung vor dem automatischen Upload. Gibt einen Fehlertext oder ""."""
    import videocheck
    res = videocheck.check(path, short=not lang)
    if res.get("status") != "fehler":
        return ""
    return "; ".join(i["msg"] for i in res.get("issues", []) if i.get("level") == "fehler")[:200] or "Prüfung nicht bestanden"


def inbox_dir():
    path = os.path.join(store.DATA, "durchblick", "inbox")
    os.makedirs(path, exist_ok=True)
    return path


def key_ok(sent):
    expected = (store.config().get("durchblick_key") or "").encode()
    if not expected or not sent:
        return False
    return hmac.compare_digest(sent.encode(), expected)


def bearer(header):
    """'Authorization: Bearer <Schlüssel>' -> Schlüssel, sonst leer."""
    if not header or not header.startswith("Bearer "):
        return ""
    return header[len("Bearer "):].strip()


def parse_multipart(content_type, body):
    """Teile 'daten' (JSON) und 'video' (mp4) aus einem multipart/form-data-Körper lesen."""
    from email.parser import BytesParser
    from email.policy import default
    raw = b"Content-Type: " + content_type.encode() + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
    msg = BytesParser(policy=default).parsebytes(raw)
    parts = {}
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        parts[name] = part.get_payload(decode=True) or b""
    return parts


def receive(auth_header, content_type, body):
    """Annahme vom PC. Gibt (HTTP-Code, Antwort) zurück: 201 neu, 409 schon da, 401 Schlüssel falsch, 400 Fehler."""
    if not key_ok(bearer(auth_header)):
        return 401, {"ok": False, "fehler": "Schlüssel falsch"}
    if len(body) > MAX_BYTES:
        return 400, {"ok": False, "fehler": "Datei zu groß"}
    try:
        parts = parse_multipart(content_type or "", body)
        meta = json.loads(parts["daten"].decode("utf-8"))
        video = parts["video"]
    except (KeyError, ValueError):
        return 400, {"ok": False, "fehler": "daten oder video fehlt"}
    name = meta.get("datei", "")
    if not valid_name(name):
        return 400, {"ok": False, "fehler": "Dateiname ungültig"}
    kanal = meta.get("kanal") or "durchblick"
    if kanal not in KANAELE:
        return 400, {"ok": False, "fehler": "Kanal unbekannt, erlaubt: " + ", ".join(KANAELE)}
    meta["kanal"] = kanal
    if KANAELE[kanal].get("server"):
        return 400, {"ok": False, "fehler": "Diesen Kanal baut die Zentrale selbst"}
    if os.path.exists(os.path.join(inbox_dir(), name + ".json")):
        return 409, {"ok": False, "fehler": "schon vorhanden", "datei": name}
    store_file(name, "mp4", video)
    return 201, _einordnen(name, meta)


def aufnehmen(meta, path):
    """Ein Video, das der Server selbst gebaut hat (serverbau.py): Datei und Vorschaubild übernehmen, danach derselbe Weg wie vom PC."""
    name = meta["datei"]
    if not valid_name(name) or meta.get("kanal") not in KANAELE:
        raise ValueError("Name oder Kanal ungültig")
    if os.path.exists(os.path.join(inbox_dir(), name + ".json")):
        raise ValueError("schon vorhanden")
    shutil.move(path, video_path(name) + ".part")
    os.replace(video_path(name) + ".part", video_path(name))
    if os.path.exists(path[:-4] + ".jpg"):
        shutil.move(path[:-4] + ".jpg", thumb_path(name))
    return _einordnen(name, meta)


def _einordnen(name, meta):
    """Neues Video: wartet auf Julius (Kanal mit Freigabe, Prüfung nicht bestanden, für Kinder) oder bekommt den nächsten freien Sendeplatz."""
    kanal = meta["kanal"]
    meta["status"] = "wartet auf Freigabe"
    start = store._safe(lambda: _start(name, meta), None)      # die ersten 3 Sekunden: nur ein Hinweis, hält nie ein Video auf
    if start:
        meta["start"] = start
    if einstellungen(kanal)["freigabe"]:
        store_file(name, "json", json.dumps(meta, ensure_ascii=False).encode("utf-8"))
        return {"ok": True, "datei": name, "status": "wartet auf Freigabe"}
    fehler = pruefen(video_path(name), **({"lang": True} if meta.get("laenge") == "lang" else {}))
    if fehler or meta.get("fuer_kinder"):
        meta["hinweis"] = fehler or "Für Kinder: bitte von Hand hochladen"
        store_file(name, "json", json.dumps(meta, ensure_ascii=False).encode("utf-8"))
        return {"ok": True, "datei": name, "status": "wartet auf Freigabe", "hinweis": meta["hinweis"]}
    meta["status"] = "geplant"
    store_file(name, "json", json.dumps(meta, ensure_ascii=False).encode("utf-8"))
    return {"ok": True, "datei": name, "status": "geplant", "zeit": approve(name)["zeit"]}


def _start(name, meta):
    import videocheck
    return videocheck.anfang(video_path(name), meta.get("saetze"))


def valid_name(name):
    return bool(NAME_RE.match(name or ""))


def store_file(name, kind, data):
    """Speichert mp4 oder json. Ein Video gilt erst als angekommen, wenn beide Dateien da sind."""
    if kind not in ("mp4", "json") or len(data) > MAX_BYTES:
        return {"ok": False, "fehler": "Art oder Größe falsch"}
    target = os.path.join(inbox_dir(), f"{name}.{kind}")
    tmp = target + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, target)
    return {"ok": True, "name": name, "datei": kind}


def ready(name):
    base = os.path.join(inbox_dir(), name)
    return os.path.exists(base + ".mp4") and os.path.exists(base + ".json")


def pending():
    """Angekommene Videos, die noch auf Freigabe warten (Vorschau in der Zentrale)."""
    out = []
    for fn in sorted(os.listdir(inbox_dir())):
        if fn.endswith(".json"):
            name = fn[:-5]
            if ready(name) and not state_of(name):
                with open(os.path.join(inbox_dir(), fn), encoding="utf-8") as f:
                    meta = json.load(f)
                out.append({"name": name, "titel": meta.get("titel", name), "beschreibung": meta.get("beschreibung", ""),
                            "kanal": kanal_von(meta), **{k: meta[k] for k in ("hinweis", "start") if meta.get(k)}})
    return out


def state_of(name):
    return (store.read(STATE_FILE, {}) or {}).get(name)


def kanal_von(meta):
    k = (meta or {}).get("kanal")
    return k if k in KANAELE else "durchblick"


def approve(name, now=None):
    """Freigabe: setzt den nächsten freien Sendeplatz des Kanals. Den Upload macht upload_due() später."""
    if not ready(name):
        return {"ok": False, "fehler": "Video nicht vollständig"}
    now = now or time.time()
    kanal = kanal_von(meta_of(name))
    with store.LOCK:
        data = store.read(STATE_FILE, {}) or {}
        zeit = freier_platz(kanal, now, data, ohne=name)
        data[name] = {"status": "geplant", "zeit": zeit, "freigegeben": now, "kanal": kanal}
        store.write(STATE_FILE, data)
    return {"ok": True, "zeit": zeit}


def reject(name):
    mark(name, "abgelehnt", zeit=None)
    return {"ok": True}


def freier_platz(kanal, now, data, ohne=""):
    """Nächster Sendeplatz, den noch kein geplantes Video desselben Kanals hat."""
    belegt = {v.get("zeit") for n, v in data.items()
              if n != ohne and v.get("status") == "geplant" and v.get("kanal", "durchblick") == kanal}
    e = einstellungen(kanal)
    t = next_slot(now, e["slots"], e["tage"], e["woche"])
    while t in belegt:
        t = next_slot(t, e["slots"], e["tage"], e["woche"])
    return t


def superkraft_einplanen(now=None):
    """Bei jedem Start (28.12.2026): Die ersten Superkraft-Folgen kamen als „hauptkanal“ an, bevor es den Platz „aura“ gab. Sie ziehen um.
    Alles, was dort noch auf eine Freigabe wartet und die Prüfung besteht, bekommt den nächsten freien Platz. Abgelehntes und Gepostetes bleibt, wie es ist."""
    neu = []
    for name in sorted(f[:-5] for f in os.listdir(inbox_dir()) if re.match(r"aura-\d+.*\.json$", f)):
        v, meta = state_of(name), meta_of(name)
        umzug = meta.get("kanal") == "hauptkanal"
        if not ready(name) or v and not (umzug and v.get("status") == "geplant"):
            continue
        if umzug:
            meta["kanal"] = "aura"
            store_file(name, "json", json.dumps(meta, ensure_ascii=False).encode("utf-8"))
        if v or not (einstellungen("aura")["freigabe"] or meta.get("hinweis") or meta.get("fuer_kinder") or pruefen(video_path(name))):
            approve(name, now)
            neu.append(name)
    return neu


def uhr_richten():
    """Einmal beim Start: Bis 24.12.2026 rechnete der Server in Weltzeit. Schon geplante Videos auf die richtige Stunde ziehen, sonst kämen
    die neuen auf die freien Plätze davor und es ginge zwei Tage lang doppelt so viel raus. Danach findet es nichts mehr."""
    n = 0
    with store.LOCK:
        data = store.read(STATE_FILE, {}) or {}
        for v in data.values():
            if v.get("status") != "geplant" or not v.get("zeit") or v.get("kanal", "durchblick") not in KANAELE:
                continue
            slots, neu = einstellungen(v.get("kanal", "durchblick"))["slots"], v["zeit"] - time.localtime(v["zeit"]).tm_gmtoff
            if time.localtime(v["zeit"]).tm_hour not in slots and time.localtime(neu).tm_hour in slots:
                v["zeit"], n = neu, n + 1
        if n:
            store.write(STATE_FILE, data)
    return n


def verlorene(now=None):
    """Einmal beim Start: Videos, die noch raus sollten, deren Datei aber weg ist (nach dem Zurückspielen einer Sicherung, Videos stehen da nicht drin).
    Lag ihre Sendezeit noch vor uns, vergisst die App sie: Der Server baut sie neu, der PC schickt sie noch einmal (stand, „fehlt“).
    War die Zeit schon vorbei, sind sie sehr wahrscheinlich online: Die kommen nie ein zweites Mal. Gibt (neu, wohl_online)."""
    now, neu, online = now or time.time(), {}, []
    with store.LOCK:
        data = store.read(STATE_FILE, {}) or {}
        for n in [n for n, v in data.items() if v.get("status") == "geplant" and valid_name(n) and not os.path.exists(video_path(n))]:
            if (data[n].get("zeit") or 0) > now:
                neu[n] = data.pop(n).get("kanal", "durchblick")
            else:
                data[n].update(status="abgelehnt", fehler="Die Datei fehlt nach dem Zurückspielen der Sicherung. Das Video ist wahrscheinlich schon online.")
                online.append(n)
        for n in [f[:-5] for f in os.listdir(inbox_dir()) if f.endswith(".json")]:      # wartete noch auf deine Freigabe
            if valid_name(n) and n not in data and n not in neu and not os.path.exists(video_path(n)):
                neu[n] = kanal_von(store._safe(lambda n=n: meta_of(n), {}))
        if neu or online:
            store.write(STATE_FILE, data)
            store.write(FEHLT_FILE, {**(store.read(FEHLT_FILE, {}) or {}), **{n: k for n, k in neu.items() if not KANAELE.get(k, {}).get("server")}})
            for n in neu:
                for e in (".json", ".jpg"):
                    if os.path.exists(os.path.join(inbox_dir(), n + e)):
                        os.remove(os.path.join(inbox_dir(), n + e))
    return sorted(neu), sorted(online)


def next_slot(now, slots, tage=(), jede=None):
    """Nächste Sendezeit nach now. tage = erlaubte Wochentage (0 = Montag), leer = jeder Tag. jede = 0 oder 1: nur jede zweite Woche."""
    lt = time.localtime(now)
    for i in range(16):
        for h in sorted(slots):
            t = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + i, h, 0, 0, 0, 0, -1))
            if t > now and (not tage or time.localtime(t).tm_wday in tage) and (jede is None or woche(t) == jede):
                return t
    raise ValueError("Kein Sendeplatz")


def due(now=None):
    """Videos, deren Sendezeit erreicht ist und die freigegeben sind, älteste zuerst."""
    now = now or time.time()
    data = store.read(STATE_FILE, {}) or {}
    return sorted((n for n, v in data.items() if v.get("status") == "geplant" and (v.get("zeit") or 0) <= now),
                  key=lambda n: data[n].get("zeit") or 0)


def mark(name, status, **extra):
    with store.LOCK:
        data = store.read(STATE_FILE, {}) or {}
        data[name] = {**(data.get(name) or {}), "status": status, **extra}
        store.write(STATE_FILE, data)


def ensure_key():
    """Schlüssel für den PC: einmal erzeugen, in der Konfiguration speichern, nur für angemeldete Zentrale-Nutzer sichtbar."""
    import secrets
    cfg = store.config()
    key = cfg.get("durchblick_key")
    if not key:
        key = secrets.token_urlsafe(32)
        store.save_config(durchblick_key=key)
    return key


def video_path(name):
    return os.path.join(inbox_dir(), name + ".mp4")


def thumb_path(name):
    return os.path.join(inbox_dir(), name + ".jpg")


def meta_of(name):
    with open(os.path.join(inbox_dir(), name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def spec_from_meta(meta):
    """YouTube-Angaben aus der JSON vom PC. Kein Abspann, das macht die Beschreibung selbst."""
    return {"title": meta.get("titel", ""), "description": meta.get("beschreibung", ""),
            "tags": meta.get("tags") or [], "category": str(meta.get("kategorie") or "27"),
            "language": meta.get("sprache") or "de", "footer": "", **({"laenge": "lang"} if meta.get("laenge") == "lang" else {})}


def upload_due(upload_fn, now=None, zugang_da=None):
    """Lädt Videos hoch, deren Sendezeit da ist, höchstens eins je Kanal und Durchgang.
    upload_fn(kanal, spec, mp4_pfad) -> video_id. Kanal pausiert oder nicht verbunden: das Video bleibt geplant.
    Videos 'für Kinder' lädt die App nie selbst hoch (YouTube-Regeln, braucht dich)."""
    now = now or time.time()
    zugang_da = zugang_da or (lambda kanal: bool(zugang(kanal)))
    done, dran = [], set()
    for name in due(now):
        v = state_of(name) or {}
        kanal = v.get("kanal", "durchblick")
        if kanal in dran or kanal not in KANAELE or einstellungen(kanal)["pause"] or not zugang_da(kanal):
            continue
        if now - (v.get("zeit") or now) > ZU_SPAET:
            mark(name, "geplant", zeit=freier_platz(kanal, now, store.read(STATE_FILE, {}) or {}, ohne=name))
            continue
        dran.add(kanal)
        try:
            meta = meta_of(name)
            if meta.get("fuer_kinder"):
                mark(name, "fehler", fehler="Für Kinder: bitte von Hand hochladen")
                continue
            titel = kanal_lernen.titel(kanal, name, meta)
            if titel != meta.get("titel"):      # ab hier heißt das Video so, auch in der Zentrale und beim Auswerten
                meta = {**meta, "titel": titel, "titel_b": meta.get("titel")}
                store_file(name, "json", json.dumps(meta, ensure_ascii=False).encode())
            video_id = upload_fn(kanal, spec_from_meta(meta), video_path(name))
            mark(name, "hochgeladen", video_id=video_id, hochgeladen=now, fehler=None)
            done.append(name)
        except Exception as e:  # noqa: BLE001  ein Fehler stoppt nicht die anderen Videos
            if yt.is_limit(e):      # für heute ist Schluss, das Video kann nichts dafür: morgen, ohne einen Versuch zu verbrauchen
                mark(name, "geplant", fehler="YouTube nimmt heute nichts mehr an",
                     zeit=freier_platz(kanal, kontingent.neu_um(now), store.read(STATE_FILE, {}) or {}, ohne=name))
                continue
            n = int(v.get("versuche") or 0) + 1
            if n >= VERSUCHE:
                mark(name, "fehler", fehler=str(e)[:200], versuche=n)
            else:
                mark(name, "geplant", fehler=str(e)[:200], versuche=n,
                     zeit=freier_platz(kanal, now, store.read(STATE_FILE, {}) or {}, ohne=name))
    return done


def ersatz_heute(kanal, now=None):
    """Geht heute schon ein PC-Video auf den Ersatz-Kanal (In this town auf Tiny Town Tales)? Dann lässt der Ersatz-Kanal sein eigenes aus, 1 am Tag."""
    now = now or time.time()
    if not zugang(kanal) or ((store.config().get("xk") or {}).get(kanal) or {}).get("token") or einstellungen(kanal)["pause"]:
        return False
    tag = lambda t: datetime.date.fromtimestamp(float(t)) if t else None
    return any(v.get("kanal") == kanal and tag({"geplant": v.get("zeit"), "hochgeladen": v.get("hochgeladen")}.get(v.get("status"))) == tag(now)
               for v in (store.read(STATE_FILE, {}) or {}).values())


def stunden_am(kanal, tag):
    """Sendestunden, die ein Kanal an diesem Tag (date) schon belegt: geplant oder schon hochgeladen."""
    out = []
    for v in (store.read(STATE_FILE, {}) or {}).values():
        t = {"geplant": v.get("zeit"), "hochgeladen": v.get("hochgeladen")}.get(v.get("status"))
        if t and v.get("kanal") == kanal and datetime.date.fromtimestamp(t) == tag:
            out.append(time.localtime(t).tm_hour)
    return sorted(out)


def aufraeumen(now=None):
    """Alte Videodateien löschen (hochgeladen oder abgelehnt, älter als 14 Tage). Die JSON bleibt, damit nichts doppelt kommt."""
    now = now or time.time()
    weg = 0
    for name, v in (store.read(STATE_FILE, {}) or {}).items():
        if v.get("status") not in ("hochgeladen", "abgelehnt") or not valid_name(name):
            continue
        p = video_path(name)
        if os.path.exists(p) and now - os.path.getmtime(p) > AUFHEBEN:
            os.remove(p)
            weg += 1
            for bild in (thumb_path(name), thumb_path(name + ".klein"), thumb_path(name + ".bogen")):
                if os.path.exists(bild):
                    os.remove(bild)
    return weg


def skripte_offen(kanal, namen):
    """Wie viele Skripte eines PC-Kanals noch kein Video haben. None, wenn der Kanal keine Skripte aus dem Repo nutzt."""
    ordner = KANAELE[kanal].get("skripte")
    if not ordner:
        return None
    import nachschub
    hier = os.path.join(os.path.dirname(os.path.abspath(__file__)), *ordner.split("/"))
    return sum(1 for p in nachschub.dateien(ordner, hier) if os.path.basename(p)[:-5] not in namen)


def skript_stand():
    """Für die Warnung „Skripte gehen aus“ (nachschub.knapp): {Name: (sendet, ungebaute Skripte und fertige Videos, Videos am Tag)}."""
    return {k["name"]: (k["verbunden"] and not k["pause"], k["skripte"] + k["wartet"] + k["geplant"], am_tag(k["id"]))
            for k in overview()["kanaele"] if k.get("skripte") is not None}


def stand():
    """Für den PC (bauen.py): wie viele Videos je Kanal schon da sind, höchste Nummer, die letzten Titel (damit nichts doppelt kommt)
    und die Gewinner (gewinner.py: davon macht der PC Varianten). Kanäle, die der Server baut, gehen den PC nichts an."""
    o = overview()
    alle = [fn[:-5] for fn in os.listdir(inbox_dir()) if fn.endswith(".json")] + list(store.read(STATE_FILE, {}) or {})
    out, fehlt = {}, store.read(FEHLT_FILE, {}) or {}
    for k in o["kanaele"]:
        if k["server"]:
            continue
        gleich = [x for x in KANAELE if x == k["id"] or KANAELE[x].get("auf") and KANAELE[x].get("auf") == KANAELE[k["id"]].get("auf")]      # Plätze auf demselben YouTube-Kanal: kein Video doppelt
        nummern = [int(m.group(1)) for m in (re.match(rf"{k['id']}-(\d+)", n) for n in alle) if m]
        reihe = kanal_lernen.reihe(k["id"], set(alle)) if KANAELE[k["id"]].get("skripte") else []
        out[k["id"]] = {"name": k["name"], "fehlt": sorted(n for n, kanal in fehlt.items() if kanal == k["id"] and n not in alle), "vorrat": k["wartet"] + k["geplant"], "pro_tag": len(k["slots"]), "pause": k["pause"],
                        "verbunden": k["verbunden"], "nummer": max(nummern, default=0), "gewinner": k["gewinner"], "reihe": reihe, "anfang_b": kanal_lernen.zweite_anfaenge(k["id"], reihe) if reihe else [],
                        "titel": [v["titel"] for v in o["wartet"] + o["verlauf"] if v.get("kanal") in gleich][:30]}
    return out


def verlinken(states):
    """Shorts, denen in YouTube Studio noch das Feld „Ähnliches Video“ fehlt (geht nicht per API). Nur Kanäle, deren langes Video online ist."""
    out = []
    for name, v in states.items():
        if v.get("status") != "hochgeladen" or v.get("verlinkt") or not v.get("video_id") or not (KANAELE.get(v.get("kanal")) or {}).get("zu"):
            continue
        try:
            m = meta_of(name)
            lang = meta_of(m["ausschnitt"])
        except (OSError, ValueError, KeyError):
            continue
        out.append({"name": name, "titel": m.get("titel", name), "lang": lang.get("titel", ""), "zeit": v.get("hochgeladen") or 0,
                    "url": f"https://studio.youtube.com/video/{v['video_id']}/edit"})
    return sorted(out, key=lambda x: -x["zeit"])[:8]


def verlinkt(name):
    """Julius hat das lange Video beim Short eingetragen: aus der Liste nehmen."""
    v = (store.read(STATE_FILE, {}) or {}).get(name)
    if not v or v.get("status") != "hochgeladen":
        return {"ok": False, "error": "Dieses Video ist nicht hochgeladen."}
    mark(name, "hochgeladen", verlinkt=True)
    return {"ok": True}


def overview():
    """Für die Zentrale: Kanäle, wartet auf Freigabe, geplant, hochgeladen, abgelehnt, Fehler, Gewinner und Urteil je Kanal."""
    import gewinner
    states = store.read(STATE_FILE, {}) or {}
    waiting = pending()
    rest = []
    for name, v in sorted(states.items(), key=lambda kv: -(kv[1].get("zeit") or 0)):
        try:
            meta = meta_of(name)
        except (OSError, ValueError):
            meta = {}
        rest.append({"name": name, "titel": meta.get("titel", name), "start": meta.get("start"), "da": os.path.exists(video_path(name)), **v, "kanal": v.get("kanal", "durchblick")})
    kanaele, namen = [], {w["name"] for w in waiting} | set(states)
    for k in KANAELE:
        mine = [v for v in rest if v["kanal"] == k]
        oben = gewinner.videos(k, states)
        geplant = sorted(v["zeit"] for v in mine if v["status"] == "geplant" and v.get("zeit"))
        eigener = bool(((store.config().get("xk") or {}).get(k) or {}).get("token"))
        kanaele.append({"id": k, **einstellungen(k), "verbunden": bool(zugang(k)), "ersatz": bool(zugang(k)) and not eigener and not KANAELE[k].get("zu") and not KANAELE[k].get("auf"),
                        "wartet": sum(1 for w in waiting if w["kanal"] == k), "geplant": len(geplant),
                        "naechstes": geplant[0] if geplant else None,
                        "hochgeladen": sum(1 for v in mine if v["status"] == "hochgeladen"),
                        "fehler": sum(1 for v in mine if v["status"] == "fehler"), "server": bool(KANAELE[k].get("server")), "skripte": skripte_offen(k, namen), "zu": KANAELE[k].get("zu"), "auf": KANAELE[k].get("auf"),
                        "gewinner": gewinner.aktiv(oben), "urteil": gewinner.urteil(oben, *gewinner.grenzen(k))})
    return {"wartet": waiting, "verlauf": rest[:30], "kanaele": kanaele, "verlinken": verlinken(states), "lernen": kanal_lernen.tabelle(),
            "slots": store.config().get(SLOTS_KEY) or list(DEFAULT_SLOTS),
            "key_da": bool(store.config().get("durchblick_key"))}
