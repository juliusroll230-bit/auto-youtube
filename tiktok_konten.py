"""Mehrere TikTok-Konten über Buffer (seit 22.12.2026, Julius: „2 oder 3 TikTok-Kanäle, viele Clips am Tag, auch die Kugel-Videos“).

Jedes TikTok-Konto, das Julius in Buffer verbindet, steht hier mit einer Quelle:
  shorts   die besten eigenen Shorts des Hauptkanals (macht weiter social.py, nur für das erste Konto)
  clips    Clips aus Julius' eigenen, auf den Server geladenen Videos (Clipi)
  kugeln / stadt / nische / durchblick   Videos vom PC (durchblick_inbox)

Regeln: Jeder Clip geht an genau ein Konto. Content-Rewards-Clips nie (die reicht Julius selbst ein).
TikTok nimmt über Buffer höchstens 15 Posts je Konto in 24 Stunden an, mehr plant die App nie.
Neue Konten starten langsam (ANLAUF), damit TikTok sie nicht für Spam hält. Die Stufen sind ein Erfahrungswert, keine TikTok-Regel.
"""
import datetime as dt
import os

import clips
import durchblick_inbox
import linkfrei
import social
import store

FILE = "tiktok_konten.json"
QUELLEN = {"shorts": "Beste Shorts", "clips": "Clips aus deinen Videos",
           **{k: v["name"] + " (vom PC)" for k, v in durchblick_inbox.KANAELE.items()}}
MAX_TAG = 15                          # Grenze von TikTok für Posts über Buffer, je Konto und 24 Stunden
ANLAUF = ((3, 5), (7, 10))            # die ersten 3 Tage höchstens 5, bis Tag 7 höchstens 10, danach frei
VON, BIS = 8, 23                      # Sendezeit (deutsche Zeit)
MAX_ALTER = dt.timedelta(days=14)     # ältere Clips nicht mehr nehmen
VERSUCHE = 2                          # so oft wird derselbe Clip probiert, dann kommt der nächste
PAUSE_FEHLER = dt.timedelta(hours=1)
PAUSE_GRENZE = dt.timedelta(hours=6)  # Buffer oder TikTok sagt „zu viele“


def load():
    d = store.read(FILE, {}) or {}
    return {"konten": dict(d.get("konten") or {}), "gesendet": dict(d.get("gesendet") or {}), "fehler": dict(d.get("fehler") or {})}


def _save(d):
    grenze = (store.now() - dt.timedelta(days=60)).isoformat()   # Merkliste klein halten, Clips sind nach 14 Tagen eh zu alt
    d["gesendet"] = {k: v for k, v in d["gesendet"].items() if v.get("at", "") > grenze}
    store.write(FILE, d)


def merken(kanaele, haupt):
    """Nach dem Verbinden mit Buffer: alle TikTok-Konten eintragen. Bestehende Einstellungen bleiben, neue Konten sind aus."""
    with store.LOCK:
        d = load()
        d["konten"] = {c["id"]: {"on": False, "quelle": "shorts" if c["id"] == haupt else "clips", "per_day": 5, "seit": None,
                                 **(d["konten"].get(c["id"]) or {}), "name": c.get("displayName") or c.get("name") or "TikTok"}
                       for c in kanaele}
        _save(d)
    return len(kanaele)


def set_konto(kid, on=None, quelle=None, per_day=None):
    with store.LOCK:
        d = load()
        k = d["konten"].get(kid)
        if not k:
            raise ValueError("Dieses TikTok-Konto gibt es hier nicht.")
        if quelle is not None:
            if quelle not in QUELLEN or (quelle == "shorts" and kid != haupt_id()):
                raise ValueError("Diese Quelle geht für dieses Konto nicht.")
            k["quelle"] = quelle
        if per_day is not None:
            if not 1 <= int(per_day) <= MAX_TAG:
                raise ValueError(f"Bitte 1 bis {MAX_TAG} am Tag. Mehr nimmt TikTok über Buffer nicht an.")
            k["per_day"] = int(per_day)
        if on is not None:
            k["on"] = bool(on)
            if k["on"] and not k.get("seit"):
                k["seit"] = store.now().isoformat(timespec="seconds")
        _save(d)
    return k


def haupt_id():
    return (social.buffer_load().get("channels") or {}).get("tiktok")


def uebernimmt(kid):
    """True: Dieses Konto bekommt hier seine Videos, social.py lässt es in Ruhe."""
    k = load()["konten"].get(kid or "")
    return bool(k and k["on"] and k["quelle"] != "shorts")


def heute_max(k, now):
    seit = social._parse(k.get("seit"))
    tage = (now - seit).days if seit else 0
    stufe = next((n for bis, n in ANLAUF if tage < bis), MAX_TAG)
    return min(int(k.get("per_day") or 1), stufe, MAX_TAG)


def _posts(d, kid):
    return sorted(t for t in (social._parse(v.get("at")) for v in d["gesendet"].values() if v.get("konto") == kid) if t)


def naechster(d, kid, now):
    """Wann das Konto wieder dran ist (gleichmäßig über den Tag, nie mehr als erlaubt in 24 Stunden)."""
    k = d["konten"][kid]
    n = heute_max(k, now)
    t = now
    posts = _posts(d, kid)
    letzte24 = [p for p in posts if now - p < dt.timedelta(hours=24)]
    if len(letzte24) >= n:
        t = max(t, letzte24[-n] + dt.timedelta(hours=24))
    if posts:
        t = max(t, posts[-1] + dt.timedelta(minutes=(BIS - VON) * 60 // n))
    pause = social._parse(k.get("pause"))
    if pause:
        t = max(t, pause)
    if t.hour < VON:
        t = t.replace(hour=VON, minute=0, second=0, microsecond=0)
    elif t.hour >= BIS:
        t = (t + dt.timedelta(days=1)).replace(hour=VON, minute=0, second=0, microsecond=0)
    return t


# --- Vorrat ------------------------------------------------------------------------------

def _clips(now):
    """Eigene Clips, reihum über die Quellvideos (nicht alle aus einem Video hintereinander)."""
    out = []
    for c in clips.all_campaigns():
        if not clips.auto_allowed(c) or not c.get("rights"):
            continue
        n = 0
        for x in c["clips"]:
            t = social._parse(x.get("posted_at") or c.get("finished_at") or c.get("created_at"))
            if x["status"] not in ("freigegeben", "gepostet") or (x.get("shared") or {}).get("tiktok") or (t and now - t > MAX_ALTER):
                continue
            pfad = clips.clip_path(c, x)
            if os.path.exists(pfad):
                out.append((n, c.get("created_at") or "", {"key": f"clip:{c['id']}:{x['n']}", "pfad": pfad, "titel": x.get("title") or c.get("name") or "",
                                                           "text": clips.caption(c, x), "clip": (c["id"], x["n"])}))
                n += 1
    return [v for *_, v in sorted(out, key=lambda x: x[:2])]


def _pc(kanal):
    """Videos vom PC, die Julius' Regeln schon hinter sich haben (geplant oder auf YouTube), älteste zuerst."""
    out = []
    for name, v in (store.read(durchblick_inbox.STATE_FILE, {}) or {}).items():
        if v.get("kanal", "durchblick") != kanal or v.get("status") not in ("geplant", "hochgeladen"):
            continue
        pfad = durchblick_inbox.video_path(name)
        if not os.path.exists(pfad):
            continue
        try:
            meta = durchblick_inbox.meta_of(name)
        except (OSError, ValueError):
            continue
        tags = " ".join("#" + "".join(z for z in str(t) if z.isalnum()) for t in (meta.get("tags") or [])[:5])
        out.append((v.get("freigegeben") or 0, {"key": "pc:" + name, "pfad": pfad, "titel": meta.get("titel", name),
                                                "text": (meta.get("titel", "") + "\n\n" + tags).strip()}))
    return [v for _, v in sorted(out, key=lambda x: x[0])]


def vorrat(d, quelle, now):
    """Was diese Quelle noch hat und kein Konto schon gesendet hat."""
    alle = _clips(now) if quelle == "clips" else _pc(quelle) if quelle in durchblick_inbox.KANAELE else []
    return [v for v in alle if v["key"] not in d["gesendet"] and d["fehler"].get(v["key"], 0) < VERSUCHE]


# --- Senden ------------------------------------------------------------------------------

def run_once(now=None, post=None):
    """Je Konto höchstens ein Video, wenn es dran ist. Läuft alle 5 Minuten (server.post_social). Gibt die Zahl der Posts zurück."""
    now = now or store.now()
    b = social.buffer_load()
    if not b.get("key"):
        return 0
    n = 0
    for kid in list(load()["konten"]):
        d = load()
        k = d["konten"].get(kid)
        if not k or not k["on"] or k["quelle"] == "shorts" or naechster(d, kid, now) > now:
            continue
        rest = vorrat(d, k["quelle"], now)
        if rest:
            n += _senden(kid, rest[0], {**b, "channels": {"tiktok": kid}}, now, post or social.buffer_post)
    return n


def _senden(kid, v, b, now, post):
    text, fehler, ref = linkfrei.clean(v["text"]), None, None
    try:
        ref = post("tiktok", v["pfad"], text, b, ai=False)
    except Exception as e:  # noqa: BLE001  ein Fehler hält die anderen Konten nicht auf
        fehler = str(e)[:200]
    with store.LOCK:
        d = load()
        k = d["konten"].get(kid) or {}
        if fehler:
            grenze = any(w in fehler.lower() for w in ("limit", "zu viele", "too many", "429"))
            k.update(error=fehler, pause=(now + (PAUSE_GRENZE if grenze else PAUSE_FEHLER)).isoformat(timespec="seconds"))
            if not grenze:   # die Grenze ist nicht die Schuld des Clips
                d["fehler"][v["key"]] = d["fehler"].get(v["key"], 0) + 1
        else:
            k.update(error=None, pause=None)
            d["gesendet"][v["key"]] = {"konto": kid, "at": now.isoformat(timespec="seconds"), "ref": ref, "titel": v["titel"][:90]}
            d["fehler"].pop(v["key"], None)
        _save(d)
    name = k.get("name") or "TikTok"
    if fehler:
        store.log("error", f"TikTok {name}: Senden fehlgeschlagen: {fehler}")
        return 0
    if v.get("clip"):
        clips.set_shared(*v["clip"], "tiktok", True)
    store.log("ok", f"TikTok {name}: „{v['titel']}“ über Buffer gepostet.")
    return 1


# --- Zentrale ------------------------------------------------------------------------------

def overview(now=None):
    now = now or store.now()
    d, haupt = load(), haupt_id()
    zahlen = (store.read(social.STATS_FILE, {}) or {}).get("konten") or {}
    rest = {q: len(vorrat(d, q, now)) for q in {k["quelle"] for k in d["konten"].values()} if q != "shorts"}
    out = []
    for kid, k in d["konten"].items():
        alt = k["quelle"] == "shorts"
        t = None if alt or not k["on"] or not rest.get(k["quelle"]) else naechster(d, kid, now)
        out.append({"id": kid, "name": k["name"], "quelle": k["quelle"], "on": k["on"], "per_day": k["per_day"], "haupt": kid == haupt,
                    "heute": sum(1 for p in _posts(d, kid) if p.date() == now.date()), "heute_max": heute_max(k, now),
                    "rest": None if alt else rest.get(k["quelle"], 0), "naechstes": t.isoformat(timespec="minutes") if t else None,
                    "error": k.get("error"), "zahlen": zahlen.get(kid) or {}})
    return {"konten": out, "quellen": QUELLEN, "max_tag": MAX_TAG, "verbunden": bool(social.buffer_load().get("key"))}
