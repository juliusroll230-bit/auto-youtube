"""KI-Team: mehrere API-Schlüssel, dahinter ein Team aus Agenten (seit 17.12.2026, Julius' Wunsch).

Julius trägt in der Zentrale (Zentrale > KI-Team) Schlüssel von KI-Anbietern ein (Anthropic, OpenAI, Google Gemini oder
ein OpenAI-kompatibler Dienst). Jeder Schlüssel hat einen Test-Knopf. Mit mindestens einem funktionierenden Schlüssel
arbeitet jeden Tag (und auf Knopfdruck) ein kleines Team: Zahlen-Analyst, Titel-Coach, Themen-Scout (liest auch die
Vorbild-Kanäle und den Trend-Radar) und Qualitäts-Wächter, am Ende fasst der Chef die 3 wichtigsten Schritte zusammen.

Sicherheit: Die Agenten SCHREIBEN NUR BERICHTE und Vorschläge (ki.json). Sie laden nichts hoch, ändern keine Einstellungen,
posten nichts. Die Schlüssel stehen nur in der Config auf dem Server, nie im Repo, nie in Logs, nie in Antworten
(die Oberfläche bekommt nur die letzten 4 Zeichen). Fehlertexte werden vor dem Speichern von Schlüsseln befreit.
"""
import datetime as dt
import json
import re
import threading
import uuid
import urllib.error
import urllib.request

PROVIDERS = {
    "anthropic": {"name": "Anthropic (Claude)", "model": "claude-haiku-5-5", "url": "https://api.anthropic.com/v1/messages"},
    "openai": {"name": "OpenAI (ChatGPT)", "model": "gpt-4o-mini", "url": "https://api.openai.com/v1/chat/completions"},
    "google": {"name": "Google Gemini", "model": "gemini-2.0-flash",
               "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"},
    "kompatibel": {"name": "OpenAI-kompatibel (eigene Adresse)", "model": "", "url": ""},
}
MAX_KEYS = 8
KEEP_RUNS = 14
LOCK = threading.Lock()
RUNNING = {"on": False, "step": ""}

SYSTEM = ("Du bist Teil des KI-Teams einer YouTube-Zentrale für deutsche Shorts (Erklärvideos, Fakten, Geschichten, Stadt-Witze, "
          "Pixel-Körper-Videos). Antworte auf Deutsch in einfachen, kurzen Sätzen, höchstens 8 Zeilen, mit Aufzählungsstrichen. "
          "Erfinde keine Zahlen, nutze nur die gelieferten Daten. Keine Links, keine E-Mails, keine @-Namen, kein Horror. "
          "Du machst nur Vorschläge, nichts wird automatisch geändert.")

TEAM = [
    {"id": "analyst", "name": "Zahlen-Analyst", "icon": "📊",
     "task": "Sieh dir die Videos an. Was lief in den letzten 7 Tagen am besten und am schlechtesten, und was haben die Gewinner gemeinsam "
             "(Thema, Titel, Länge, Uhrzeit, Look)? Nenne 3 klare Erkenntnisse."},
    {"id": "titel", "name": "Titel- und Hook-Coach", "icon": "✍️",
     "task": "Nimm die 3 schwächsten Videos mit den meisten Aufrufen-Chancen und schreibe für jedes 2 bessere Titel (höchstens 60 Zeichen, "
             "1 Emoji am Ende, kein Gedankenstrich) und einen stärkeren ersten Satz."},
    {"id": "scout", "name": "Themen-Scout", "icon": "🔭",
     "task": "Lies die Daten zu den Vorbild-Kanälen und Trends. Schlage 5 neue, eigene Themen vor (nie 1:1 kopieren, kein Horror), "
             "jedes mit Titel und einem Satz, warum es passen könnte."},
    {"id": "waechter", "name": "Qualitäts-Wächter", "icon": "🛡️",
     "task": "Suche Probleme: Tage ohne Upload, fallende Aufrufe, zu viele gleiche Themen oder Titel, schwache Zeiten. "
             "Nenne bis zu 4 Probleme, jedes mit einem sicheren Schritt."},
]
BOSS = {"id": "chef", "name": "Chef", "icon": "🧭",
        "task": "Du bist der Chef. Lies die Berichte des Teams und nenne die 3 wichtigsten Schritte für heute, nach Wirkung sortiert. "
                "Sag zu jedem Schritt, wer von Julius oder Claude ihn tun sollte."}


def _http(req, timeout):
    """Eigene Funktion, damit Tests ohne Netz laufen."""
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def guess_provider(key):
    key = (key or "").strip()
    if key.startswith("sk-ant-"):
        return "anthropic"
    if key.startswith("AIza"):
        return "google"
    if key.startswith("sk-"):
        return "openai"
    return ""


def _clean(text, keys=()):
    """Schlüssel aus Texten entfernen, bevor etwas gespeichert oder gezeigt wird."""
    text = str(text or "")
    for k in keys:
        if k and len(k) > 6:
            text = text.replace(k, "…")
    text = re.sub(r"(sk-[A-Za-z0-9_\-]{8,}|AIza[0-9A-Za-z_\-]{10,}|Bearer\s+\S+)", "…", text)
    return text


def _cfg_keys(cfg):
    return [k for k in (cfg.get("ki_keys") or []) if isinstance(k, dict) and k.get("key")]


def public(k):
    """Ansicht für die Oberfläche: nie der Schlüssel selbst."""
    p = PROVIDERS.get(k.get("provider"), {})
    return {"id": k["id"], "provider": k.get("provider"), "provider_name": p.get("name", k.get("provider")),
            "label": k.get("label") or p.get("name", ""), "model": k.get("model") or p.get("model", ""),
            "base_url": k.get("base_url", ""), "tail": k["key"][-4:], "on": k.get("on", True), "test": k.get("test")}


def add(store, provider, key, label="", model="", base_url=""):
    key = (key or "").strip()
    provider = provider or guess_provider(key)
    if provider not in PROVIDERS:
        raise ValueError("Bitte den Anbieter wählen.")
    if len(key) < 20 or re.search(r"\s", key):
        raise ValueError("Das sieht nicht wie ein API-Schlüssel aus (zu kurz oder mit Leerzeichen).")
    base_url = (base_url or "").strip().rstrip("/")
    if provider == "kompatibel":
        if not base_url.startswith("https://") or len(base_url) < 12:
            raise ValueError("Für einen eigenen Dienst bitte die Adresse mit https:// angeben (zum Beispiel https://api.dienst.de/v1).")
        if not (model or "").strip():
            raise ValueError("Für einen eigenen Dienst bitte den Modellnamen angeben.")
    with LOCK:
        cfg = store.config()
        keys = list(cfg.get("ki_keys") or [])
        if len(keys) >= MAX_KEYS:
            raise ValueError(f"Mehr als {MAX_KEYS} Schlüssel sind nicht möglich. Bitte erst einen entfernen.")
        if any(k.get("key") == key for k in keys):
            raise ValueError("Diesen Schlüssel gibt es schon.")
        nid = "k" + uuid.uuid4().hex[:10]
        keys.append({"id": nid, "provider": provider, "key": key, "label": (label or "").strip()[:40],
                     "model": (model or "").strip()[:80], "base_url": base_url, "on": True, "test": None})
        store.save_config(ki_keys=keys)
    return nid


def _update(store, kid, fn):
    with LOCK:
        keys = list(store.config().get("ki_keys") or [])
        hit = False
        for k in keys:
            if k.get("id") == kid:
                fn(k)
                hit = True
        if hit:
            store.save_config(ki_keys=keys)
        return hit


def remove(store, kid):
    with LOCK:
        keys = [k for k in (store.config().get("ki_keys") or []) if k.get("id") != kid]
        store.save_config(ki_keys=keys)


def set_on(store, kid, on):
    return _update(store, kid, lambda k: k.update(on=bool(on)))


# ---- Aufruf je Anbieter ------------------------------------------------------------------------------------------

def complete(k, prompt, system=SYSTEM, max_tokens=700, timeout=60):
    """Eine Anfrage an die KI hinter dem Schlüssel k, gibt den Text zurück. Fehler als RuntimeError ohne Schlüssel im Text."""
    prov = k.get("provider")
    p = PROVIDERS.get(prov)
    if not p:
        raise RuntimeError("Unbekannter Anbieter.")
    model = k.get("model") or p["model"]
    key = k["key"]
    try:
        if prov == "anthropic":
            body = {"model": model, "max_tokens": max_tokens, "system": system, "messages": [{"role": "user", "content": prompt}]}
            req = urllib.request.Request(p["url"], data=json.dumps(body).encode(), method="POST", headers={
                "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            out = _http(req, timeout)
            return "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text").strip()
        if prov in ("openai", "kompatibel"):
            url = (k.get("base_url") + "/chat/completions") if prov == "kompatibel" else p["url"]
            body = {"model": model, "max_tokens": max_tokens,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
            req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={
                "Authorization": "Bearer " + key, "content-type": "application/json"})
            out = _http(req, timeout)
            return (out["choices"][0]["message"].get("content") or "").strip()
        if prov == "google":
            body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {"maxOutputTokens": max_tokens}}
            req = urllib.request.Request(p["url"].format(model=model), data=json.dumps(body).encode(), method="POST", headers={
                "x-goog-api-key": key, "content-type": "application/json"})
            out = _http(req, timeout)
            return "".join(x.get("text", "") for x in out["candidates"][0]["content"]["parts"]).strip()
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode("utf-8", "replace")[:200]
        except Exception:  # noqa: BLE001
            detail = ""
        hint = {401: "Schlüssel wird nicht angenommen.", 403: "Schlüssel hat keine Rechte.", 404: "Modell nicht gefunden.",
                429: "Zu viele Anfragen oder Guthaben leer."}.get(e.code, "")
        raise RuntimeError(_clean(f"Fehler {e.code}. {hint} {detail}", [key])) from None
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(_clean(f"{type(e).__name__}: {e}", [key])[:200]) from None
    raise RuntimeError("Unbekannter Anbieter.")


def test(store, kid):
    """Kleiner Probeaufruf. Speichert das Ergebnis am Schlüssel und gibt es zurück."""
    k = next((x for x in _cfg_keys(store.config()) if x["id"] == kid), None)
    if not k:
        raise ValueError("Schlüssel nicht gefunden.")
    try:
        text = complete(k, "Antworte nur mit dem Wort: bereit", max_tokens=20, timeout=30)
        res = {"ok": bool(text), "msg": "Funktioniert." if text else "Keine Antwort.", "at": store.now().isoformat(timespec="seconds")}
    except RuntimeError as e:
        res = {"ok": False, "msg": str(e), "at": store.now().isoformat(timespec="seconds")}
    _update(store, kid, lambda x: x.update(test=res))
    return res


# ---- Daten für das Team ------------------------------------------------------------------------------------------

def digest(store, items=None, vorbilder=None, trends=None):
    """Kurze Zusammenfassung der Zahlen als Text. items = store.posted_items() (für Tests ersetzbar)."""
    items = store._safe(store.posted_items, []) if items is None else items
    now = store.now()
    rows = []
    for it in items:
        at = it.get("posted_at")
        try:
            age = (now - dt.datetime.fromisoformat(str(at))).total_seconds() / 86400
        except (TypeError, ValueError):
            continue
        if age > 21 or it.get("kind") == "clip":
            continue
        f = it.get("features") or {}
        rows.append((age, it.get("title", "")[:70], it.get("views"), it.get("avg_pct"), f.get("uhrzeit", ""), f.get("video_typ") or it.get("niche", ""),
                     "lang" if it.get("lang") else "Short"))
    rows.sort(key=lambda r: r[0])
    lines = [f"Videos der letzten 21 Tage (neueste zuerst): {len(rows)}"]
    for age, title, views, avg, hour, typ, kind in rows[:45]:
        lines.append(f"- vor {age:.1f} T | {kind} | {typ} | {hour} | Aufrufe {views if views is not None else '?'} | Ø angesehen "
                     f"{avg if avg is not None else '?'} % | {title}")
    seen = {(r[0] // 1) for r in rows}
    gaps = sum(1 for d in range(0, 7) if d not in seen)
    lines.append(f"Tage in den letzten 7 ohne Upload: {gaps}")
    if vorbilder:
        lines.append("Vorbild-Kanäle (Trend): " + json.dumps(vorbilder, ensure_ascii=False)[:1500])
    if trends:
        lines.append("Trend-Radar: " + json.dumps(trends, ensure_ascii=False)[:1500])
    return "\n".join(lines)


def _docs(name):
    import os
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _small(d, keys):
    if not isinstance(d, dict):
        return None
    return {k: d[k] for k in keys if k in d}


# ---- Team laufen lassen ------------------------------------------------------------------------------------------

CHANNELS_SOURCE = lambda: []   # vom Server gesetzt: Liste der Kanäle aus der Ablauf-Übersicht (ablauf.kanaele)
PLUGGABLE = ("haupt", "clipi", "wissen", "pxen", "en")


def settings(cfg):
    return {"on": bool(cfg.get("ki_on", True)), "hour": int(cfg.get("ki_hour", 7))}


def targets(cfg):
    """Kanäle, an die das Team „angesteckt“ ist. Standard: alle YouTube-Kanäle."""
    t = cfg.get("ki_ziele")
    return list(PLUGGABLE) if t is None else [x for x in t if x in PLUGGABLE]


def channel_text(cfg):
    out = []
    for c in CHANNELS_SOURCE() or []:
        if c.get("id") in targets(cfg):
            out.append(f"- {c.get('short') or c.get('name')}: {c.get('subs')} Abos, {c.get('views')} Aufrufe gesamt, Ampel {c.get('status')}"
                       + (f", Problem: {c['info']}" if c.get("info") else ""))
    return "Angesteckte Kanäle:\n" + "\n".join(out) if out else ""


def active_keys(cfg):
    return [k for k in _cfg_keys(cfg) if k.get("on", True) and (k.get("test") or {}).get("ok", True)]


def run(store, digest_text=None, only=None):
    """Lässt das Team einmal arbeiten. Jeder Agent bekommt reihum einen funktionierenden Schlüssel. Nur Berichte, keine Änderungen."""
    if RUNNING["on"]:
        return {"ok": False, "error": "Das Team arbeitet gerade."}
    cfg = store.config()
    keys = active_keys(cfg)
    if not keys:
        return {"ok": False, "error": "Kein funktionierender Schlüssel. Bitte erst einen eintragen und testen."}
    RUNNING.update(on=True, step="Zahlen lesen")
    all_keys = [k["key"] for k in _cfg_keys(cfg)]
    try:
        text = digest_text or channel_text(cfg) + "\n" + digest(store, vorbilder=_small(_docs("vorbilder.json"), ["trend", "muster", "tips"]),
                                     trends=_small(_docs("trends.json"), ["hinweise", "muster", "steigend", "titelbau"]))
        results = []
        for i, role in enumerate(TEAM + [BOSS]):
            if only and role["id"] not in only and role["id"] != "chef":
                continue
            k = keys[i % len(keys)]
            RUNNING["step"] = role["name"]
            prompt = f"{role['task']}\n\nDaten:\n{text}"
            if role is BOSS:
                prompt += "\n\nBerichte des Teams:\n" + "\n\n".join(f"{r['name']}:\n{r['text']}" for r in results if r["ok"])
            try:
                out = _clean(complete(k, prompt), all_keys)
                results.append({"agent": role["id"], "name": role["name"], "icon": role["icon"], "ok": bool(out), "text": out,
                                "key": k.get("label") or PROVIDERS[k["provider"]]["name"]})
            except RuntimeError as e:
                results.append({"agent": role["id"], "name": role["name"], "icon": role["icon"], "ok": False, "text": str(e),
                                "key": k.get("label") or PROVIDERS[k["provider"]]["name"]})
                _update(store, k["id"], lambda x, m=str(e): x.update(test={"ok": False, "msg": m, "at": store.now().isoformat(timespec="seconds")}))
        data = store.read("ki.json", {"runs": []})
        now = store.now()
        data["runs"] = ([{"at": now.isoformat(timespec="seconds"), "day": now.date().isoformat(), "results": results}] + data.get("runs", []))[:KEEP_RUNS]
        data["last_day"] = now.date().isoformat()
        store.write("ki.json", data)
        store.log("info", f"KI-Team hat gearbeitet ({sum(1 for r in results if r['ok'])} von {len(results)} Berichten).")
        return {"ok": True, "results": results}
    finally:
        RUNNING.update(on=False, step="")


def tick(store):
    """Alle paar Minuten aufgerufen: einmal am Tag ab der eingestellten Stunde laufen lassen."""
    cfg = store.config()
    s = settings(cfg)
    if not s["on"] or not active_keys(cfg):
        return False
    now = store.now()
    if now.hour < s["hour"] or store.read("ki.json", {}).get("last_day") == now.date().isoformat():
        return False
    run(store)
    return True


def summary(store):
    cfg = store.config()
    data = store.read("ki.json", {"runs": []})
    keys = [public(k) for k in _cfg_keys(cfg)]
    last = (data.get("runs") or [None])[0]
    return {"keys": keys, "providers": [{"id": i, "name": p["name"], "model": p["model"]} for i, p in PROVIDERS.items()],
            "settings": settings(cfg), "targets": targets(cfg), "running": dict(RUNNING), "last": last, "runs": [{"at": r["at"], "ok": sum(1 for x in r["results"] if x["ok"]),
                                                                                            "total": len(r["results"])} for r in data.get("runs", [])],
            "team": [{"id": r["id"], "name": r["name"], "icon": r["icon"]} for r in TEAM + [BOSS]],
            "active": len(active_keys(cfg))}
