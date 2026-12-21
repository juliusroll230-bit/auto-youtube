"""Annahmestelle für Durchblick (20.12.2026, Julius: „Freigabe in der Zentrale, dann automatisch hochladen“).

Der PC legt fertige Videos ab: POST /api/durchblick/inbox?name=<name>&datei=<mp4|json>
mit dem Schlüssel im Kopf X-Schluessel. Ohne Freigabe in der Zentrale wird nichts hochgeladen.
Schlüssel nur in der Konfiguration (durchblick_key), nie im Chat, Log oder Repo.
"""
import hmac
import json
import os
import re
import time

import store

MAX_BYTES = 100 * 1024 * 1024
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
SLOTS_KEY = "durchblick_slots"          # Sendezeiten, Standard 10 und 16 Uhr
DEFAULT_SLOTS = (10, 16)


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
    if os.path.exists(os.path.join(inbox_dir(), name + ".json")):
        return 409, {"ok": False, "fehler": "schon vorhanden", "datei": name}
    store_file(name, "mp4", video)
    meta["status"] = "wartet auf Freigabe"
    store_file(name, "json", json.dumps(meta, ensure_ascii=False).encode("utf-8"))
    return 201, {"ok": True, "datei": name, "status": "wartet auf Freigabe"}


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
                out.append({"name": name, "titel": meta.get("titel", name), "beschreibung": meta.get("beschreibung", "")})
    return out


def state_of(name):
    return (store.read("durchblick_freigaben.json", {}) or {}).get(name)


def approve(name, now=None):
    """Freigabe: setzt die nächste Sendezeit. Der Upload macht due() später."""
    if not ready(name):
        return {"ok": False, "fehler": "Video nicht vollständig"}
    now = now or time.time()
    slots = store.config().get(SLOTS_KEY) or DEFAULT_SLOTS
    due = next_slot(now, slots)
    data = store.read("durchblick_freigaben.json", {}) or {}
    data[name] = {"status": "geplant", "zeit": due, "freigegeben": now}
    store.write("durchblick_freigaben.json", data)
    return {"ok": True, "zeit": due}


def reject(name):
    data = store.read("durchblick_freigaben.json", {}) or {}
    data[name] = {"status": "abgelehnt", "zeit": None}
    store.write("durchblick_freigaben.json", data)
    return {"ok": True}


def next_slot(now, slots):
    lt = time.localtime(now)
    for h in sorted(slots):
        t = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, h, 0, 0, 0, 0, -1))
        if t > now:
            return t
    lt2 = time.localtime(now + 86400)
    return time.mktime((lt2.tm_year, lt2.tm_mon, lt2.tm_mday, sorted(slots)[0], 0, 0, 0, 0, -1))


def due(now=None):
    """Videos, deren Sendezeit erreicht ist und die freigegeben sind."""
    now = now or time.time()
    data = store.read("durchblick_freigaben.json", {}) or {}
    return [n for n, v in data.items() if v.get("status") == "geplant" and (v.get("zeit") or 0) <= now]


def mark(name, status, **extra):
    data = store.read("durchblick_freigaben.json", {}) or {}
    data[name] = {**(data.get(name) or {}), "status": status, **extra}
    store.write("durchblick_freigaben.json", data)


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


def meta_of(name):
    with open(os.path.join(inbox_dir(), name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def spec_from_meta(meta):
    """YouTube-Angaben aus der JSON vom PC. Kein Abspann, das macht die Beschreibung selbst."""
    return {"title": meta.get("titel", ""), "description": meta.get("beschreibung", ""),
            "tags": meta.get("tags") or [], "category": str(meta.get("kategorie") or "27"),
            "language": meta.get("sprache") or "de", "footer": ""}


def upload_due(upload_fn, now=None):
    """Lädt freigegebene Videos hoch, deren Sendezeit da ist. upload_fn(spec, mp4_pfad) -> video_id.
    Videos 'für Kinder' lädt die App nie selbst hoch (YouTube-Regeln, braucht dich)."""
    done = []
    for name in due(now):
        try:
            meta = meta_of(name)
            if meta.get("fuer_kinder"):
                mark(name, "fehler", fehler="Für Kinder: bitte von Hand hochladen")
                continue
            video_id = upload_fn(spec_from_meta(meta), video_path(name))
            mark(name, "hochgeladen", video_id=video_id, hochgeladen=now or time.time())
            done.append(name)
        except Exception as e:  # noqa: BLE001  ein Fehler stoppt nicht die anderen Videos
            mark(name, "fehler", fehler=str(e)[:200])
    return done


def overview():
    """Für die Zentrale: wartet auf Freigabe, geplant, hochgeladen, abgelehnt, Fehler."""
    states = store.read("durchblick_freigaben.json", {}) or {}
    waiting = pending()
    rest = []
    for name, v in sorted(states.items(), key=lambda kv: -(kv[1].get("zeit") or 0)):
        try:
            title = meta_of(name).get("titel", name)
        except (OSError, ValueError):
            title = name
        rest.append({"name": name, "titel": title, **v})
    return {"wartet": waiting, "verlauf": rest[:20],
            "slots": store.config().get(SLOTS_KEY) or list(DEFAULT_SLOTS),
            "key_da": bool(store.config().get("durchblick_key"))}
