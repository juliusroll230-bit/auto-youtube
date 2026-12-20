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

MAX_BYTES = 60 * 1024 * 1024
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
