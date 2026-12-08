"""Mia-Bereich der Zentrale (seit 08.12.2026, Julius' Wunsch): zeigt auf einen Blick, ob die KI-VTuberin Mia läuft.

Mia läuft nicht hier, sondern auf Julius' eigenem Windows-PC (GTX 1050 Ti) mit der Mia-Show (vtuber-mia/mia_show.py).
Die Show meldet unter http://<server>:12400/status, ob Mia verbunden ist, ob das Gehirn (Ollama) antwortet,
welches Spiel läuft und die Bestenliste. Zuschauer, Follower und Live-Status kommen öffentlich von DecAPI
(decapi.me, kostenlos, ohne Schlüssel). Wir merken uns Sendezeit und Zuschauer pro Tag selbst (mia.json),
damit der Weg zu Twitch-Affiliate sichtbar ist (50 Follower, 8 Stunden an 7 Tagen, Ø 3 Zuschauer in 30 Tagen).

Abgefragt wird höchstens jede Minute im Hintergrund, damit die Zentrale nie auf den Mia-PC wartet.
Ist Mia während ihrer Sendezeit 10 Minuten nicht erreichbar, kommt eine Push-Meldung (push.alert).
"""
import datetime as dt
import json
import re
import threading
import time
import urllib.parse
import urllib.request

import store

FILE = "mia.json"
EVERY = 60
PORT = 12400
DECAPI = "https://decapi.me/twitch/"
AFFILIATE = {"follower": 50, "tage": 7, "stunden": 8, "zuschauer": 3}
_cache = {"at": 0, "busy": False, "data": None}
_lock = threading.Lock()


def settings(cfg=None):
    cfg = cfg or store.config()
    host = (cfg.get("mia_url") or "").strip()
    host = re.sub(r"^https?://", "", host).strip("/")
    if host and ":" not in host:
        host += f":{PORT}"
    ch = re.sub(r"^https?://(www\.)?twitch\.tv/", "", (cfg.get("mia_twitch") or "").strip()).strip("/@ ").lower()
    return {"host": host, "twitch": ch if re.fullmatch(r"\w{3,25}", ch or "") else ""}


def _get(url, timeout=4):
    req = urllib.request.Request(url, headers={"User-Agent": "Shorts-Zentrale"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(200000).decode("utf-8", "replace")


def fetch_show(host):
    """Status der Mia-Show oder None, wenn der Mia-PC nicht antwortet."""
    if not host:
        return None
    try:
        return json.loads(_get(f"http://{host}/status", 3))
    except Exception:
        return None


def _num(text):
    text = (text or "").strip().replace(".", "").replace(",", "")
    return int(text) if text.isdigit() else None


def fetch_twitch(ch):
    if not ch:
        return {}
    out = {}
    try:
        up = _get(DECAPI + "uptime/" + urllib.parse.quote(ch))
        out["live"] = "offline" not in up.lower() and "error" not in up.lower() and bool(up.strip())
        de = up.strip()[:40]
        for en, dt_ in (("days", "Tagen"), ("day", "Tag"), ("hours", "Std."), ("hour", "Std."), ("minutes", "Min."), ("minute", "Min."), ("seconds", "Sek."), ("second", "Sek.")):
            de = re.sub(r"\b" + en + r"\b", dt_, de)
        out["uptime"] = de if out["live"] else ""
    except Exception:
        return {"error": "Twitch-Daten gerade nicht lesbar"}
    try:
        out["zuschauer"] = _num(_get(DECAPI + "viewercount/" + urllib.parse.quote(ch))) if out["live"] else 0
    except Exception:
        out["zuschauer"] = None
    try:
        out["follower"] = _num(_get(DECAPI + "followcount/" + urllib.parse.quote(ch)))
    except Exception:
        out["follower"] = None
    return out


def in_sendezeit(show_or_saved, now=None):
    z = (show_or_saved or {}).get("sendezeit") or [16, 22]
    try:
        von, bis = int(z[0]), int(z[1])
    except (TypeError, ValueError, IndexError):
        von, bis = 16, 22
    h = (now or store.now()).hour
    if von == bis:
        return True
    return von <= h < bis if von < bis else (h >= von or h < bis)


def record(saved, tw, now, minutes=1):
    """Merkt Live-Minuten und Zuschauer pro Tag (für den Weg zu Affiliate), behält 35 Tage."""
    days = saved.setdefault("tage", {})
    if tw.get("live"):
        d = days.setdefault(now.date().isoformat(), {"min": 0, "zsum": 0, "n": 0})
        d["min"] = round(d["min"] + minutes, 2)
        if tw.get("zuschauer") is not None and minutes >= 0.5:
            d["zsum"] += tw["zuschauer"]
            d["n"] += 1
    cut = (now - dt.timedelta(days=35)).date().isoformat()
    for k in [k for k in days if k < cut]:
        del days[k]
    return saved


def affiliate(saved, follower, now):
    cut = (now - dt.timedelta(days=30)).date().isoformat()
    days = [v for k, v in (saved.get("tage") or {}).items() if k >= cut]
    tage = sum(1 for v in days if v.get("min", 0) > 0)
    stunden = round(sum(v.get("min", 0) for v in days) / 60, 1)
    n = sum(v.get("n", 0) for v in days)
    avg = round(sum(v.get("zsum", 0) for v in days) / n, 1) if n else 0
    ist = {"follower": follower or 0, "tage": tage, "stunden": stunden, "zuschauer": avg}
    return [{"key": k, "ist": ist[k], "ziel": z, "ok": ist[k] >= z} for k, z in AFFILIATE.items()]


def refresh(now=None):
    now = now or store.now()
    s = settings()
    show = fetch_show(s["host"])
    tw = fetch_twitch(s["twitch"])
    with store.LOCK:
        saved = store.read(FILE, {})
        if show:
            saved["zuletzt_ok"] = now.isoformat()
            saved["sendezeit"] = show.get("sendezeit") or saved.get("sendezeit")
        if tw.get("follower") is not None:
            saved["follower"] = tw["follower"]
        gap = (time.time() - saved.get("_t", time.time() - EVERY)) / 60  # Minuten seit der letzten Prüfung
        record(saved, tw, now, min(5.0, max(0.0, gap)))
        saved["_t"] = time.time()
        store.write(FILE, saved)
    if s["host"] and not show and in_sendezeit(saved, now):
        last = saved.get("zuletzt_ok")
        if not last or (now - dt.datetime.fromisoformat(last)).total_seconds() > 600:
            try:
                import push
                push.alert("mia:down:" + now.date().isoformat(), "Mia antwortet seit über 10 Minuten nicht, obwohl Sendezeit ist. Läuft der Mia-PC?")
            except Exception:
                pass
    data = build(s, show, tw, saved, now)
    _cache.update(at=time.time(), data=data)
    return data


def build(s, show, tw, saved, now):
    checks = []
    if s["host"]:
        checks.append({"name": "Mia-PC erreichbar", "ok": bool(show), "info": s["host"] if show else "keine Antwort"})
        if show:
            checks.append({"name": "Mia (Figur und Stimme)", "ok": bool(show.get("mia_verbunden")),
                           "info": "verbunden" if show.get("mia_verbunden") else "Mia-Server startet noch oder hängt"})
            checks.append({"name": "Gehirn (KI)", "ok": bool(show.get("gehirn")), "info": show.get("modell") or ""})
    if s["twitch"]:
        checks.append({"name": "Live auf Twitch", "ok": bool(tw.get("live")),
                       "info": ("seit " + tw["uptime"]) if tw.get("live") else (tw.get("error") or "gerade offline"), "soft": True})
    sende = in_sendezeit(show or saved, now)
    hard = [c for c in checks if not c.get("soft")]
    if not s["host"] and not s["twitch"]:
        ampel, satz = "off", "Noch nicht eingerichtet. Trag unten die Adresse vom Mia-PC und deinen Twitch-Namen ein."
    elif hard and not all(c["ok"] for c in hard):
        bad = next(c for c in hard if not c["ok"])
        ampel = "err" if sende else "off"
        satz = (bad["name"] + ": " + bad["info"] + ".") if sende else "Mia schläft gerade (außerhalb der Sendezeit)."
    elif s["twitch"] and sende and not tw.get("live") and not tw.get("error"):
        ampel, satz = "warn", "Mia läuft, aber der Stream ist nicht live. Ist OBS an?"
    else:
        ampel, satz = "ok", (f"Alles läuft, seit {tw['uptime']} live." if tw.get("live") and tw.get("uptime") else
                             "Alles läuft." if tw.get("live") else "Alles bereit. Mia geht zur Sendezeit von selbst live.")
    z = (show or saved or {}).get("sendezeit") or [16, 22]
    return {"configured": bool(s["host"] or s["twitch"]), "host": s["host"], "twitch": s["twitch"],
            "ampel": ampel, "satz": satz, "checks": checks, "sendezeit": z, "in_sendezeit": sende,
            "live": bool(tw.get("live")), "zuschauer": tw.get("zuschauer"), "follower": tw.get("follower", saved.get("follower")),
            "spiel": (show or {}).get("name") or "", "naechstes_in": (show or {}).get("naechstes_in"),
            "top": (show or {}).get("top") or [], "affiliate": affiliate(saved, tw.get("follower") or saved.get("follower"), now),
            "zuletzt_ok": saved.get("zuletzt_ok"), "geprueft": now.isoformat()}


def summary():
    """Für /api/dashboard: liefert sofort den letzten Stand und frischt höchstens jede Minute im Hintergrund auf."""
    s = settings()
    if not (s["host"] or s["twitch"]):
        return build(s, None, {}, store.read(FILE, {}), store.now())
    with _lock:
        stale = time.time() - _cache["at"] > 3 * EVERY and not _cache["busy"]  # sonst frischt mia_worker auf
        if stale:
            _cache["busy"] = True
    if stale:
        def run():
            try:
                refresh()
            except Exception as e:  # noqa: BLE001
                store.log("warn", f"Mia-Status: {e}")
            finally:
                _cache["busy"] = False
        if _cache["data"] is None:
            run()
        else:
            threading.Thread(target=run, daemon=True).start()
    return _cache["data"] or build(s, None, {}, store.read(FILE, {}), store.now())


def save(host=None, twitch=None):
    ch = {}
    if host is not None:
        host = str(host).strip()[:80]
        if host and not re.fullmatch(r"(https?://)?[\w.\-]+(:\d{2,5})?/?", host):
            raise ValueError("Adresse sieht nicht richtig aus, z. B. 192.168.178.50")
        ch["mia_url"] = host
    if twitch is not None:
        ch["mia_twitch"] = str(twitch).strip()[:60]
    store.save_config(**ch)
    _cache.update(at=0, data=None)
    return settings()
