"""Alles, was auf dem Server gespeichert wird, liegt in DATA_DIR (im Container: /data).

  config.json    Zugang zu YouTube, Sendezeiten, Sichtbarkeit
  state.json     erledigte Sendeplätze, Uploads, Aktivitätsprotokoll
  stats.json     Aufrufe/Likes je Video
  channel.json   Name, Bild und Abonnenten des Kanals
  history.json   Verlauf von Aufrufen und Abonnenten (für das Diagramm auf der Website)
  analytics.json Zuschauerbindung je Video (wann Zuschauer abschalten), von YouTube Analytics
  inbox/         Eingangsordner: Videos hier ablegen, der Video-Clipper macht Clips daraus (clips.py)
  campaigns/     je Eingangsvideo eine Kampagne mit Original, Mitschrift und fertigen Clips
  queue/         Skripte, die noch gepostet werden
  posted/        Skripte, die schon online sind
  thumbs/        Vorschaubilder
"""
import copy
import datetime as dt
import glob
import json
import os
import sys
import re
import shutil
import threading
import time
from zoneinfo import ZoneInfo

import hookcheck
import learn

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_DIR", os.path.join(HERE, "data"))
SEED = os.path.join(HERE, "seed")
TZ = ZoneInfo(os.environ.get("TZ_NAME", "Europe/Berlin"))
if hasattr(time, "tzset"):     # Der Container kennt sonst nur Weltzeit: die Sendezeiten der PC-Kanäle lagen dadurch im Winter eine Stunde zu spät, im Sommer zwei
    os.environ["TZ"] = TZ.key
    time.tzset()
EARLY_MIN = 25   # so früh vor dem Sendeplatz wird schon gerendert und hochgeladen
LATE_MIN = 100   # bis so spät danach wird ein verpasster Platz nachgeholt

LOCK = threading.RLock()
DEFAULT_CONFIG = {"client_id": "", "client_secret": "", "refresh_token": "",
                  # Sendezeiten (volle Stunden, deutsche Zeit): Mo bis Fr und Sa/So getrennt.
                  # 15.11.: nach YouTube Studio "Wann deine Zuschauer auf YouTube sind" (28 Tage):
                  # werktags ab 15 Uhr viel los, Spitze 16 bis 21 Uhr; Sa/So schon ab ca. 10 Uhr stark.
                  # 16.11.: Julius will 15 Shorts am Tag (10 Strichmännchen, 5 Blockwelt): jede volle Stunde 8 bis 22 Uhr.
                  # 25.11.: Julius will wieder 15 Shorts am Tag (10 Strichmännchen, 5 Blockwelt), jede volle Stunde 8 bis 22 Uhr,
                  # dazu das lange Video. (Am 23.11. waren es wegen des Aufrufe-Einbruchs 7; die Zahlen vom 20. bis 22.11. zeigten,
                  # dass Uploads ab dem 11. am Tag kaum Aufrufe bekamen. Julius' Entscheidung gilt, die Zentrale zeigt es weiter an.)
                  # 28.11.: Julius stimmt 8 Shorts am Tag zu (5 Strichmännchen, 3 Blockwelt): die Shorts hängen bei ca. 3.000
                  # Aufrufen, späte Uploads des Tages bekommen kaum Testpublikum. Zeiten in der Hauptzeit der Zuschauer.
                  # 04.12.: Julius: „lieber posten wir nur 5 oder weniger Videos, aber sie sollen gut sein“. 5 Shorts am Tag
                  # (dazu das lange Video um 19 Uhr), Zeiten wie am 15.11. nach Zuschauer-Aktivität. Bis ca. 12.12. alle Blockwelt (Test nur 3D).
                  "post_hours": [12, 15, 16, 17, 18],
                  "post_hours_weekend": [11, 13, 15, 17, 18],
                  "max_shorts_day": 5,
                  # davon so viele Blockwelt (3D), der Rest Strichmännchen. 0 = Lernmodus wählt frei.
                  "block_per_day": 5,
                  "privacy": "public", "expired": False,
                  # zweiter Zugang nur für Zuschauer-Daten (siehe yt.py, Abschnitt YouTube Analytics)
                  "analytics_client_id": "", "analytics_client_secret": "", "analytics_token": "",
                  # welche Berechtigungen der zweite Zugang hat (mit youtube.force-ssl darf die App auf Kommentare antworten)
                  "analytics_scopes": "",
                  # Pixabay- oder Pexels-Schlüssel für echte Videoclips als Hintergrund (stock.py), leer = nur Animation
                  "stock_key": "",
                  # Fish Audio (fishtts.py): API-Schlüssel und Stimmen-IDs, leer = eingebaute Piper-Stimme
                  "fish_key": "", "fish_voice": "", "fish_voice_dark": "", "fish_voice_warm": "",
                  # ElevenLabs (elevenlabs.py, seit 08.12.2026): geht vor Fish Audio, leer = aus
                  "eleven_key": "", "eleven_voice": "", "eleven_voice_warm": "",
                  # Einstellungen der Agenten (agents.py) und Freigabe-Pflicht für neue Videos
                  "agents": {}, "approval": False,
                  # Schlüssel für den Video-Webhook (POST /webhook/video), wird beim ersten Start erzeugt
                  "webhook_token": "",
                  # zweiter YouTube-Kanal nur für Clips (leer = Clips laufen auf dem Hauptkanal mit)
                  "clip_token": "", "clip_expired": False,
                  # dritter YouTube-Kanal nur für lange Entspannungsvideos (entspannung.py): Länge in Minuten, ab dieser Uhrzeit täglich 1
                  "relax_token": "", "relax_expired": False, "relax_umgebaut": "", "relax_on": True, "relax_minutes": 120, "relax_hour": 17,
                  # Quiet Corner (21.11.): Länge "auto" (Lernmodus, 1 bis 3 Std.) oder Minuten, Teaser-Short an/aus, Banner-Variante A/B/C
                  "relax_length": "auto", "relax_shorts": True, "relax_banner": "A", "relax_name": "Pixelkörper", "relax_per_day": 2,
                  "relax_mode": "pixel", "relax_doku_hour": 18, "relax_wissen_hours": [13, 19],
                  # 14.12.: Pixelkörper (pixelkoerper.py), 3 Pixel-Videos am Tag, englische Fassung auf „Pixel Body“ (eigener Token)
                  "relax_pixel_hours": [12, 16, 19], "pxen_token": "", "pxen_expired": False, "pxen_umgebaut": "", "pxen_name": "Pixel Body",
                  # 19.12.2026: vier weitere Pixel-Kanäle (Natur und Technik, DE und EN), je id {token, expired}, siehe ablauf.PLAN_CHANNELS
                  "xk": {},
                  # 24.12.2026: Zuschauer-Zahlen je Kanal {Kanal: {token, id}}, nur lesen (dranbleiben.py)
                  "zahlen": {},
                  # Profile auf TikTok und Instagram (nur zum Verlinken, dort wird von Hand gepostet)
                  "socials": {"tiktok": "", "instagram": ""},
                  # Firmen-Spiel (firma.py): eine Folge pro Tag zusätzlich (vier Firmen reihum), ab dieser Uhrzeit, None = aus
                  "firma_hour": 20,
                  # 29.11.: Firmen-Spiel pausiert (Julius: Folgen bekamen 0 bis 8 Aufrufe). Schalter in Kanäle > Erweitert.
                  "firma_on": False,
                  # 24.12.: Mia (Twitch) vorerst aus der Zentrale raus (Julius: „das verschieben wir auf ein anderes Mal“). Nichts gelöscht,
                  # Schalter in Kanäle > Erweitert.
                  "mia_on": False,
                  # 03.12.: Horror pausiert (Julius: „bringt nichts, lieber Erklärvideos oder Fakten“). Skripte mit
                  # "niche": "Horror" bleiben in der Warteschlange liegen, auch schon gerenderte im Vorrat. Schalter in Kanäle > Erweitert.
                  "horror_on": False,
                  # 12.12.: alle Blockwelt-Videos im Rundkopf-Look (gemalte Welt, Schauspiel, Holzfiguren statt Sticker).
                  # Julius: „jedes unserer Videos, die wir posten, soll so aussehen“. Aus = alte Würfelköpfe. Kanäle > Erweitert.
                  "rundkopf_alle": True,
                  # 05.12.: lange Videos des Hauptkanals pausiert (Auswertung: lange Videos und Götter-Ausschnitte 1 bis 310 Aufrufe).
                  # Aus = kein langes Video um 19 Uhr, kein Sonntags-Zusammenschnitt, keine ganze Geschichte samt Ausschnitten.
                  # Quiet Corner und der englische Kanal laufen weiter. Schalter in Kanäle > Erweitert.
                  "lang_on": False,
                  # Push-Nachrichten über ntfy.sh (push.py): Thema entsteht beim ersten Start, Tagesbericht ab dieser Uhrzeit
                  "ntfy_topic": "", "ntfy_on": True, "ntfy_hour": 19,
                  "anruf_on": True, "anruf_topic": "", "anruf_von": 14, "anruf_we": 10, "anruf_bis": 20,   # Anruf aufs Handy (anruf.py)
                  # Englischer Kanal „EN“ (en.py): eigener Token, an/aus, Sendezeiten (Berlin) für US/UK-Abende
                  "en_token": "", "en_expired": False, "en_name": "Tiny Town Tales", "en_on": True, "en_hours": [21],
                  # Adresse der Zentrale für Links in Nachrichten (merkt sich der Server beim Öffnen der Website)
                  "base_url": ""}
FILE_RE = re.compile(r"\d{4}-[a-z0-9-]+\.json")
LISTENERS = []     # bekommen jedes neue Ereignis aus log() (server.py: Live-Animation in der Zentrale)
PAUSE_S = 0.18     # wie make_short.PAUSE; für geschätzte Satzanfänge älterer Videos
WORDS_PER_S = 2.8


def path(*parts):
    return os.path.join(DATA, *parts)


def read(name, default):
    try:
        with open(path(name), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


# Dateien mit Zugängen: nur die App darf sie lesen, auch nach jedem Speichern (vorher galt das nur bis zum ersten Speichern nach dem Start).
GEHEIM = frozenset({"config.json", "social.json", "buffer.json", "anruf.json", "kunden.json"})     # anruf.json: Einmal-Codes für Ja und Nein vom Handy


def write(name, data):
    tmp = path(name + ".tmp")
    if name in GEHEIM and os.path.exists(tmp):   # Rest von einem Absturz hätte noch die alten Rechte
        os.remove(tmp)
    with open(tmp, "w", encoding="utf-8", opener=lambda p, art: os.open(p, art, 0o600 if name in GEHEIM else 0o666)) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path(name))


def now():
    return dt.datetime.now(TZ)


def init():
    for d in ("queue", "posted", "thumbs", "out", "rejected", "inbox", "campaigns", "share", "ready"):
        os.makedirs(path(d), exist_ok=True)
    with LOCK:
        raw = read("config.json", {})
        cfg = {**DEFAULT_CONFIG, **raw}
        # Alte Standardzeiten (3 pro Tag) einmalig auf 6 pro Tag umstellen, eigene Zeiten bleiben
        if not cfg.get("hours_v2"):
            if cfg["post_hours"] == [12, 17, 20]:
                cfg["post_hours"] = DEFAULT_CONFIG["post_hours"]
            cfg["hours_v2"] = True
        # Alte Standardzeiten (6 oder 7 pro Tag) einmalig auf die neuen 10 Zeiten umstellen, eigene Zeiten bleiben
        if not cfg.get("hours_v4"):
            if cfg["post_hours"] in ([8, 11, 13, 16, 18, 20], [7, 11, 13, 15, 17, 19, 21]):
                cfg["post_hours"] = DEFAULT_CONFIG["post_hours"]
            cfg["hours_v4"] = True
        # 13.11.: weniger, dafür bessere Videos (5 statt 10 pro Tag), eigene Zeiten bleiben
        if not cfg.get("hours_v5"):
            if cfg["post_hours"] == [7, 9, 11, 13, 14, 15, 17, 18, 19, 21]:
                cfg["post_hours"] = DEFAULT_CONFIG["post_hours"]
            cfg["hours_v5"] = True
        # 15.11.: Zeiten nach Zuschauer-Aktivität, am Wochenende eigene Zeiten. Eigene Zeiten bleiben,
        # dann gelten sie auch am Wochenende (wie bisher).
        if not cfg.get("hours_v6"):
            if cfg["post_hours"] in ([8, 11, 13, 16, 18], DEFAULT_CONFIG["post_hours"]):
                cfg["post_hours"] = DEFAULT_CONFIG["post_hours"]
                cfg["post_hours_weekend"] = DEFAULT_CONFIG["post_hours_weekend"]
            elif "post_hours" in raw and "post_hours_weekend" not in raw:
                cfg["post_hours_weekend"] = list(cfg["post_hours"])
            cfg["hours_v6"] = True
        # 16.11.: 15 statt 5 Shorts am Tag. Alte Standardzeiten werden umgestellt, eigene Zeiten bleiben.
        if not cfg.get("hours_v7"):
            if cfg["post_hours"] == [12, 15, 16, 17, 18] and cfg.get("post_hours_weekend") in (None, [11, 13, 15, 17, 18]):
                cfg["post_hours"] = DEFAULT_CONFIG["post_hours"]
                cfg["post_hours_weekend"] = DEFAULT_CONFIG["post_hours_weekend"]
            cfg["hours_v7"] = True
        # 19.11.: Julius will sicher 15 Shorts am Tag (jede volle Stunde 8 bis 22 Uhr). Gespeicherte Zeiten mit
        # weniger Plätzen (z. B. 10) hätten den neuen Standard überdeckt, darum einmalig für alle Tage umstellen.
        if not cfg.get("hours_v8"):
            for key in ("post_hours", "post_hours_weekend"):
                if len(cfg.get(key) or []) < len(DEFAULT_CONFIG[key]):
                    cfg[key] = list(DEFAULT_CONFIG[key])
            cfg["hours_v8"] = True
        # 23.11.: höchstens ca. 9 Uploads am Tag (Shorts + Firma + lang), siehe DEFAULT_CONFIG. Einmalig für alle umstellen.
        if not cfg.get("hours_v9"):
            for key in ("post_hours", "post_hours_weekend"):
                cfg[key] = list(DEFAULT_CONFIG[key])
            if int(cfg.get("block_per_day") or 0) >= 5:
                cfg["block_per_day"] = DEFAULT_CONFIG["block_per_day"]
            cfg["hours_v9"] = True
        # 25.11.: zurück auf 15 Shorts am Tag (10 + 5 Blockwelt), einmalig für alle umstellen.
        if not cfg.get("hours_v10"):
            for key in ("post_hours", "post_hours_weekend", "max_shorts_day", "block_per_day"):
                cfg[key] = DEFAULT_CONFIG[key] if not isinstance(DEFAULT_CONFIG[key], list) else list(DEFAULT_CONFIG[key])
            cfg["hours_v10"] = True
        # 28.11.: 8 Shorts am Tag (5 + 3 Blockwelt), einmalig für alle umstellen. Danach bleiben eigene Werte stehen.
        if not cfg.get("hours_v11"):
            for key in ("post_hours", "post_hours_weekend", "max_shorts_day", "block_per_day"):
                cfg[key] = DEFAULT_CONFIG[key] if not isinstance(DEFAULT_CONFIG[key], list) else list(DEFAULT_CONFIG[key])
            cfg["hours_v11"] = True
        # 28.11. abends: Test „nur 3D“ (Julius): alle 8 Shorts am Tag in der Blockwelt, einmalig. Zurück: block_per_day auf 3 setzen.
        if not cfg.get("hours_v12"):
            cfg["block_per_day"] = DEFAULT_CONFIG["block_per_day"]
            cfg["hours_v12"] = True
        # 04.12.: 5 Shorts am Tag, alle Blockwelt (Julius: „lieber 5 oder weniger, aber gut“), einmalig für alle umstellen.
        if not cfg.get("hours_v13"):
            for key in ("post_hours", "post_hours_weekend", "max_shorts_day", "block_per_day"):
                cfg[key] = DEFAULT_CONFIG[key] if not isinstance(DEFAULT_CONFIG[key], list) else list(DEFAULT_CONFIG[key])
            cfg["hours_v13"] = True
        # 14.12.: „Bohne erklärt“ wird „Pixelkörper“ (Julius: nur Körper, Pixel-Look, 3 am Tag), einmalig umstellen.
        if not cfg.get("pixel_v1"):
            cfg["relax_mode"], cfg["relax_name"], cfg["pixel_v1"] = "pixel", "Pixelkörper", True
        # 24.12.: Durchblick bekommt seine Stimme jetzt über die Zentrale (vorher sprach eine Claude-Sitzung am PC). Ein alter Stand der grünen Stecker sagt
        # darüber nichts aus, darum einmal anstecken, sonst spräche dort die Ersatz-Stimme.
        if not cfg.get("durchblick_stecker"):
            if isinstance(cfg.get("stimmen_ziele"), list) and "durchblick" not in cfg["stimmen_ziele"]:
                cfg["stimmen_ziele"] = [*cfg["stimmen_ziele"], "durchblick"]
            cfg["durchblick_stecker"] = True
        # 24.12.: Tiny Town Tales nur noch 1 am Tag (Kanal-Plan vom 23.12.), einmalig umstellen; eigene Zeiten bleiben.
        if not cfg.get("en_v2"):
            if [int(h) for h in cfg.get("en_hours") or []] == [21, 1]:
                cfg["en_hours"] = list(DEFAULT_CONFIG["en_hours"])
            cfg["en_v2"] = True
        if not cfg.get("webhook_token"):
            import secrets
            cfg["webhook_token"] = secrets.token_urlsafe(18)
        if not cfg.get("ntfy_topic"):
            import push
            cfg["ntfy_topic"] = push.new_topic()
        write("config.json", cfg)
        try:
            os.chmod(path("config.json"), 0o600)
        except OSError:
            pass
        add_scripts({os.path.basename(f): open(f, encoding="utf-8").read()
                     for f in sorted(glob.glob(os.path.join(SEED, "*.json")))})


def config():
    return {**DEFAULT_CONFIG, **read("config.json", {})}


def save_config(**changes):
    with LOCK:
        cfg = config()
        cfg.update(changes)
        write("config.json", cfg)
        return cfg


def xk_state():
    """Verbindungsstand der vier weiteren Pixel-Kanäle (ohne Token): {id: {connected, expired, channel}}."""
    out = {}
    for xid, v in (config().get("xk") or {}).items():
        tok = bool((v or {}).get("token"))
        out[xid] = {"connected": tok, "expired": bool((v or {}).get("expired")) and not tok,
                    "channel": read(f"xkchannel_{xid}.json", None) if tok else None}
    return out


def xk_set(xid, **fields):
    with LOCK:
        cfg = config()
        xk = dict(cfg.get("xk") or {})
        xk[xid] = {**(xk.get(xid) or {}), **fields}
        cfg["xk"] = xk
        write("config.json", cfg)


def state():
    return {"done_slots": [], "uploads": [], "events": [], "known": [], "approved": [], "agent_runs": {},
            **read("state.json", {})}


def agent_done(agent, error=None):
    """Merkt sich, wann ein Agent zuletzt gearbeitet hat (und wie oft erfolgreich)."""
    with LOCK:
        st = state()
        run = st["agent_runs"].get(agent, {"count": 0})
        t = now()
        run.update(at=t.isoformat(timespec="seconds"), error=str(error)[:200] if error else None)
        if run.get("day") != t.date().isoformat():  # Zähler für „Was hat er heute geschafft?“
            run["day"], run["today"] = t.date().isoformat(), 0
        if not error:
            run["count"] = run.get("count", 0) + 1
            run["today"] = run.get("today", 0) + 1
        st["agent_runs"][agent] = run
        write("state.json", st)


# --- Freigaben ---------------------------------------------------------------

def _check_name(name):
    if not FILE_RE.fullmatch(name or ""):
        raise ValueError("Unbekanntes Skript.")


def approve(name):
    _check_name(name)
    with LOCK:
        if not os.path.exists(path("queue", name)):
            raise ValueError("Das Skript ist nicht mehr in der Warteschlange.")
        st = state()
        st["approved"] = sorted(set(st["approved"]) | {name})
        write("state.json", st)


def reject(name):
    """Nimmt ein Skript aus der Warteschlange (es landet in rejected/ und kann zurückgeholt werden)."""
    _check_name(name)
    with LOCK:
        if not os.path.exists(path("queue", name)):
            raise ValueError("Das Skript ist nicht mehr in der Warteschlange.")
        shutil.move(path("queue", name), path("rejected", name))
        st = state()
        st["approved"] = [a for a in st["approved"] if a != name]
        write("state.json", st)


def restore(name):
    _check_name(name)
    with LOCK:
        if not os.path.exists(path("rejected", name)):
            raise ValueError("Das Skript wurde nicht gefunden.")
        shutil.move(path("rejected", name), path("queue", name))


def log(level, text, agent=None, **extra):
    """Ereignis für Live-Feed und Aktivität. agent: welcher Agent es ausgelöst hat (für die Animation),
    extra: z. B. kind ("posted", "input", "clips" …) und source ("youtube", "ordner" …)."""
    entry = {"at": now().isoformat(timespec="seconds"), "level": level, "text": text}
    if agent:
        entry["agent"] = agent
    for key in ("kind", "source"):
        if extra.get(key):
            entry[key] = extra[key]
    with LOCK:
        st = state()
        st["events"] = (st["events"] + [entry])[-80:]
        write("state.json", st)
    print(f"[{level}] {text}", flush=True)
    for fn in LISTENERS:
        try:
            fn({**extra, **entry})
        except Exception as e:  # die Website darf das Protokoll nie aufhalten
            print(f"Live-Ereignis fehlgeschlagen: {e}", flush=True)


def add_scripts(files):
    """Legt neue Skripte in die Warteschlange. Schon bekannte Dateien werden übersprungen."""
    added = 0
    with LOCK:
        st = state()
        known = set(st["known"])
        for name, text in files.items():
            if name in known or not name.endswith(".json"):
                continue
            spec = json.loads(text)
            if not spec.get("segments"):
                continue
            spec, changed = hookcheck.clean(spec)  # Humanizer: Gedankenstriche und leere Floskeln raus
            if changed:
                text = json.dumps(spec, ensure_ascii=False, indent=2)
            with open(path("queue", name), "w", encoding="utf-8") as f:
                f.write(text)
            known.add(name)
            added += 1
        st["known"] = sorted(known)
        write("state.json", st)
    return added


def rundkopf_on(cfg):
    """True: Blockwelt-Videos bekommen Rundköpfe in der gemalten Welt (Standard seit 12.12.2026)."""
    return cfg.get("rundkopf_alle", True) is not False


def paused(spec, cfg=None):
    """True, wenn das Skript gerade nicht gesendet wird: Horror ist seit 03.12.2026 pausiert (Schalter horror_on)."""
    cfg = cfg if cfg is not None else config()
    if isinstance(spec, dict) and spec.get("format") == "wahr" and now().date() < learn.WAHR_START:
        return True   # „Wahre Geschichte“ startet erst nach der Stadt-Woche (Julius 08.12.2026)
    return isinstance(spec, dict) and str(spec.get("niche", "")).lower() == "horror" and not cfg.get("horror_on")


def queue_files():
    return sorted(glob.glob(path("queue", "*.json")))


def load_spec(file):
    with open(file, encoding="utf-8") as f:
        return json.load(f)


_SPEC_CACHE = {}   # Datei -> (Änderungszeit, Größe, Skript): jede Datei nur einmal lesen, solange sie sich nicht ändert
_SPEC_LOCK = threading.Lock()


def _cached_spec(file):
    """Skript aus dem Zwischenspeicher (als Kopie, damit niemand den Speicher verändert) oder None."""
    spec = _peek_spec(file)
    return copy.deepcopy(spec) if spec is not None else None


def _peek_spec(file):
    """Wie _cached_spec, aber ohne Kopie: nur zum Lesen."""
    try:
        st = os.stat(file)
    except OSError:
        return None
    key = (st.st_mtime_ns, st.st_size)
    with _SPEC_LOCK:
        hit = _SPEC_CACHE.get(file)
    if not hit or hit[0] != key:
        try:
            spec = load_spec(file)
        except (OSError, ValueError):
            return None
        with _SPEC_LOCK:
            if len(_SPEC_CACHE) > 5000:
                _SPEC_CACHE.clear()
            _SPEC_CACHE[file] = hit = (key, spec)
    return hit[1]


def spec_index():
    """slug -> Datei für alle Skripte in queue/ und posted/ (queue zuerst, wie find_spec).

    Seit 26.11.2026: Vorher las find_spec bei jedem Upload alle Skripte von vorn (bei ca. 1.000 Uploads
    hunderttausende Dateien pro Seitenaufruf), dadurch lud die Zentrale nicht mehr."""
    out = {}
    for f in queue_files() + sorted(glob.glob(path("posted", "*.json"))):
        name = os.path.basename(f)[5:-5]
        out.setdefault(name, f)
        spec = _peek_spec(f)
        if isinstance(spec, dict) and spec.get("slug"):
            out.setdefault(spec["slug"], f)
    return out


def find_spec(slug, index=None):
    f = (index if index is not None else spec_index()).get(slug)
    if not f:
        return None
    spec = _cached_spec(f)
    return spec if isinstance(spec, dict) else None


def shorts_today(at=None):
    """Wie viele Shorts des Hauptkanals heute schon hochgeladen wurden (ohne Firmen-Folge, lange Videos und Clips)."""
    at = at or now()
    day = at.strftime("%Y-%m-%d")
    firma = set(state().get("firma_slots", []))
    return sum(1 for u in state()["uploads"]
               if str(u.get("posted_at", ""))[:10] == day and u.get("kind") != "clip" and not u.get("lang")
               and u.get("slot") not in firma)


def is_weekend(day):
    return day.weekday() >= 5


def hours_for(cfg, day):
    """Sendezeiten (volle Stunden) für diesen Tag: Sa/So eigene Zeiten, sonst die normalen (seit 09.12. auch in der Stadt-Woche 5 am Tag)."""
    if learn.test_look(day.date() if hasattr(day, "date") else day):   # Test neuer Look 13. bis 16.12.: 10 am Tag
        return learn.TEST_LOOK_HOURS
    hours = cfg["post_hours_weekend"] if is_weekend(day) and cfg.get("post_hours_weekend") else cfg["post_hours"]
    return _ohne_neue(hours, day.date() if hasattr(day, "date") else day)


def _ohne_neue(hours, day):
    """Test Hauptkanal in 3D (Julius 26.12.2026): Für jedes neue Video vom PC, das an diesem Tag kommt, fällt das alte mit der nächsten Uhrzeit weg.
    Kommt keins (PC aus, nichts freigegeben), sendet der Kanal wie immer. Zwei alte bleiben zum Vergleich."""
    import durchblick_inbox
    out = list(hours)
    neu = [k for k, v in durchblick_inbox.KANAELE.items() if v.get("auf") == "haupt"]
    for h in sorted(h for k in neu for h in _safe(lambda k=k: durchblick_inbox.stunden_am(k, day), [])):
        if len(out) <= 2:
            break
        out.remove(min(out, key=lambda x: (abs(int(x) - h), int(x))))
    return out


def due_slot(at=None, done="done_slots"):
    """Der Sendeplatz, der gerade dran ist. done="clip_slots" für den eigenen Clip-Kanal."""
    at = at or now()
    st, hours = state(), hours_for(config(), at)
    for h in hours:
        slot = at.replace(hour=int(h), minute=0, second=0, microsecond=0)
        key = slot.strftime("%Y-%m-%d-%H")
        if key in st.get(done, []):
            continue
        if slot - dt.timedelta(minutes=EARLY_MIN) <= at <= slot + dt.timedelta(minutes=LATE_MIN):
            return key
    return None


CLIPI_WINDOW = (7 * 60, 23 * 60)  # Clipi postet zwischen 7 und 23 Uhr


def clipi_times(per_day):
    """Sendezeiten des Clip-Kanals (Minuten nach Mitternacht), gleichmäßig zwischen 7 und 23 Uhr, auf 5 Min gerundet."""
    per_day = max(1, int(per_day))
    a, b = CLIPI_WINDOW
    if per_day == 1:
        return [13 * 60]
    step = (b - a) / (per_day - 1)
    grid = 5 if step >= 10 else 1  # bei sehr vielen Posts pro Tag minutengenau, sonst fallen Zeiten zusammen
    return sorted({int(round((a + i * step) / grid) * grid) for i in range(per_day)})


CLIPI_GAP_MIN = 10   # mindestens so viele Minuten zwischen zwei Clipi-Posts, auch beim Nachholen


def clipi_gap(per_day):
    """Mindestabstand zwischen zwei Clipi-Posts: 10 Minuten, bei sehr vielen Posts pro Tag etwas weniger."""
    a, b = CLIPI_WINDOW
    return max(3, min(CLIPI_GAP_MIN, int((b - a) / max(1, per_day) * 0.8)))


def _clipi_open(per_day, at, st):
    """Heutige Clipi-Plätze (datetime, Schlüssel), die noch frei sind. Plätze vor dem Ende einer Pause zählen nicht."""
    pause = st.get("clipi_pause") or ""
    start = at.replace(hour=0, minute=0, second=0, microsecond=0)
    if pause and pause[:10] == at.date().isoformat():
        start = max(start, dt.datetime.fromisoformat(pause))
    done = set(st.get("clipi_slots", []))
    out = []
    for m in clipi_times(per_day):
        slot = at.replace(hour=m // 60, minute=m % 60, second=0, microsecond=0)
        key = slot.strftime("%Y-%m-%d-%H-%M")
        if slot >= start and key not in done:
            out.append((slot, key))
    return out


def due_clipi(per_day, at=None):
    """Der Clipi-Sendeplatz, der jetzt gepostet werden soll (Schlüssel JJJJ-MM-TT-HH-MM), sonst None.

    Verpasste Plätze von heute werden nachgeholt (z. B. wenn der Server gerade ein Video gebaut hat),
    aber höchstens einer alle CLIPI_GAP_MIN Minuten, damit nicht alles auf einmal hochgeht."""
    at = at or now()
    st = state()
    if (st.get("clipi_pause") or "") > at.isoformat(timespec="seconds"):
        return None
    last = st.get("clipi_last") or ""
    if last and dt.datetime.fromisoformat(last) > at - dt.timedelta(minutes=clipi_gap(per_day)):
        return None
    for slot, key in _clipi_open(per_day, at, st):
        if slot - dt.timedelta(minutes=5) <= at:
            return key
    return None


def clipi_posted(at=None):
    """Merkt sich die Zeit des letzten Clipi-Posts (für den Abstand beim Nachholen)."""
    with LOCK:
        st = state()
        st["clipi_last"] = (at or now()).isoformat(timespec="seconds")
        write("state.json", st)


def next_clipi(per_day, at=None):
    """Nächste Clipi-Sendezeit als ISO-Text (für die Anzeige)."""
    at = at or now()
    st = state()
    pause = st.get("clipi_pause") or ""
    if pause > at.isoformat(timespec="seconds"):
        at = dt.datetime.fromisoformat(pause)
    soon = at
    last = st.get("clipi_last") or ""
    if last:
        soon = max(soon, dt.datetime.fromisoformat(last) + dt.timedelta(minutes=clipi_gap(per_day)))
    open_today = _clipi_open(per_day, at, st)
    if open_today:
        return max(open_today[0][0], soon).replace(second=0, microsecond=0).isoformat(timespec="minutes")
    tomorrow = (at + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    m = clipi_times(per_day)[0]
    return tomorrow.replace(hour=m // 60, minute=m % 60).isoformat(timespec="minutes")


PROJECT_DAILY = 100   # YouTube-Upload-Topf pro Google-Projekt und Tag, alle Kanäle teilen ihn (kontingent.py zählt mit)


def clipi_room(cfg, st, at=None):
    """Wie viele Clipi-Uploads heute noch Platz haben, ohne den anderen Kanälen den Tagestopf wegzunehmen.

    Der Hauptkanal (KI-Shorts, langes Video, Firmen-Folge) und alle geplanten Videos der neuen Kanäle behalten ihre Plätze."""
    import kontingent
    at = at or now()
    today = at.date().isoformat()
    ups = [u for u in st.get("uploads", []) if (u.get("posted_at") or "")[:10] == today]
    clip_done = sum(1 for u in ups if u.get("channel") == "clips")
    main_done = len(ups) - clip_done
    main_total = len(hours_for(cfg, at) or []) + 1 + (firma_hour(cfg) is not None)  # + langes Video (+ Firmen-Folge)
    main_left = max(0, main_total - main_done)
    weg = max(main_done + clip_done, kontingent.heute(at.timestamp()))
    return 0 if kontingent.stand(at.timestamp())["voll"] else max(0, PROJECT_DAILY - weg - main_left - kontingent.reserviert(cfg, at.timestamp()))


def clipi_overview(cfg, st):
    """Clipi-Warteschlange für die Website: wartende Videos, Tageslimit, nächste Sendezeit, heute gepostet."""
    import agents
    import clips
    per = agents.settings(cfg)["publisher"]["clipi_per_day"]
    today = now().date().isoformat()
    info = clips.queue_info(per)
    done = sum(1 for u in st["uploads"] if u.get("channel") == "clips" and (u.get("posted_at") or "")[:10] == today)
    pause = st.get("clipi_pause") or ""
    why = None  # Warum gerade nichts gepostet wird (für die Website)
    if not cfg["clip_token"]:
        why = "Der Clip-Kanal ist nicht verbunden. Verbinde ihn im Reiter Kanäle."
    elif not agents.settings(cfg)["publisher"]["on"]:
        why = "Der Publisher ist ausgeschaltet. Schalte ihn bei den Agenten wieder ein."
    elif pause > now().isoformat(timespec="seconds"):
        why = "YouTube nimmt auf dem Clip-Kanal heute nichts mehr an (Tageslimit). Weiter am %s um %s Uhr." % (
            pause[8:10] + "." + pause[5:7] + ".", pause[11:16])
    elif clipi_room(cfg, st) <= 0:
        why = "Heute ist der YouTube-Tagestopf fast voll (100 Uploads für alle Kanäle zusammen). Der Rest ist für die anderen Kanäle reserviert. Morgen früh geht es weiter."
    elif done >= per:
        why = "Heute sind schon %d von %d Clips online. Morgen ab 7 Uhr geht es weiter." % (done, per)
    return {**info, "per_day": per, "why": why, "times": ["%02d:%02d" % (m // 60, m % 60) for m in clipi_times(per)],
            "next": next_clipi(per) if cfg["clip_token"] else None, "pause": st.get("clipi_pause"),
            "learn": clips.learn_summary(),
            "musik": _safe(lambda: __import__("musik").tracklist(), {}),
            "today": done}


def pause_clipi(until):
    with LOCK:
        st = state()
        st["clipi_pause"] = until.isoformat(timespec="seconds")
        write("state.json", st)


def sentence_marks(spec):
    """Geschätzte Satzanfänge als Anteil der Videolänge (0..1), wenn die echten Zeiten fehlen."""
    t, starts = 0.0, []
    for seg in spec.get("segments", []):
        starts.append(t)
        t += len(seg["text"].split()) / WORDS_PER_S + PAUSE_S
    return [round(x / t, 4) for x in starts] if t else []


def mark_posted(file, slot, spec, video_id, marks=None, duration=None, look=None, done="done_slots", thumb=None):
    with LOCK:
        shutil.move(file, path("posted", os.path.basename(file)))
        st = state()
        if slot:
            st[done] = (st.get(done, []) + [slot])[-90:]
        rec = {"slot": slot, "slug": spec["slug"], "video_id": video_id, "title": spec["title"],
               "posted_at": now().isoformat(timespec="seconds"),
               "marks": marks, "duration": duration, "look": look}
        if is_long(spec):
            rec["lang"] = True
        if thumb:
            rec["thumb"] = thumb   # eigenes Thumbnail: {"set": "A"/"B"/None, "error": ...}
        st["uploads"].append(rec)
        write("state.json", st)


SHARE_KEEP = 36  # so viele fertige Shorts bleiben zum Weiterposten auf TikTok und Instagram liegen (ca. 2,4 Tage bei 15 am Tag)


def share_path(video_id):
    return path("share", video_id + ".mp4")


def keep_for_share(video, video_id):
    """Legt eine Kopie des hochgeladenen Videos ab und räumt alte Kopien auf (Speicher sparen)."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id or ""):
        return
    shutil.copyfile(video, share_path(video_id))
    old = sorted(glob.glob(path("share", "*.mp4")), key=os.path.getmtime, reverse=True)[SHARE_KEEP:]
    for f in old:
        try:
            os.remove(f)
        except OSError:
            pass


def set_short_shared(video_id, platform, done):
    """Merkt sich, dass ein KI-Short von Hand auf TikTok oder Instagram gepostet wurde."""
    if platform not in ("tiktok", "instagram"):
        raise ValueError("Unbekannte Plattform.")
    with LOCK:
        st = state()
        u = next((x for x in st["uploads"] if x.get("video_id") == video_id), None)
        if not u:
            raise ValueError("Unbekanntes Video.")
        shared = dict(u.get("shared") or {})
        if done:
            shared[platform] = now().isoformat(timespec="seconds")
        else:
            shared.pop(platform, None)
        u["shared"] = shared
        write("state.json", st)


def share_caption(spec, u):
    """Text zum Einfügen bei TikTok und Instagram: Titel und die Hashtags des Videos."""
    tags = re.findall(r"#\w+", (spec or {}).get("description", ""))
    if not tags:
        tags = ["#" + re.sub(r"\W+", "", t) for t in (spec or {}).get("tags", [])[:4]]
    tags = list(dict.fromkeys(tags + ["#shorts", "#fyp"]))[:6]
    return (u.get("title", "") + "\n\n" + " ".join(tags)).strip()


def mark_slot(slot, done="done_slots"):
    with LOCK:
        st = state()
        st[done] = (st.get(done, []) + [slot])[-120:]
        write("state.json", st)


def mark_clip_posted(slot, record, done="done_slots"):
    """Ein Clip ist online: wie mark_posted, nur ohne Skriptdatei."""
    with LOCK:
        st = state()
        if slot:
            st[done] = (st.get(done, []) + [slot])[-120:]
        st["uploads"].append(record)
        write("state.json", st)


def learnable(posted):
    """Clips zählen nicht für den Lernmodus (sie haben kein Thema und keinen Look der KI-Shorts)."""
    return [p for p in posted if p.get("kind") != "clip" and not p.get("lang")]


def card(spec):
    words = sum(len(s["text"].split()) for s in spec["segments"])
    return {
        "slug": spec["slug"], "title": spec["title"], "niche": spec["niche"],
        "style": spec.get("style", "gradient"), "colors": spec.get("colors", []),
        "car_color": spec.get("car_color", ""), "accent": spec.get("accent", ""),
        "emoji": spec["segments"][0].get("emoji", ""), "hook": spec["segments"][0]["text"].replace("*", ""),
        "seconds": round(words / 2.5 + 0.3 * len(spec["segments"])),
        "hook_check": _safe(lambda: _hook_check(spec), None),
        "viral": _safe(lambda: _viral(spec), None),   # Viral-Note aus contentskills (seit 28.11.2026)
    }


_VIRAL_MEMO = {}


def _viral(spec):
    """viral.grade mit Merkzettel (wie _hook_check)."""
    import viral
    key = json.dumps(spec, sort_keys=True, ensure_ascii=False)
    if key not in _VIRAL_MEMO:
        if len(_VIRAL_MEMO) > 3000:
            _VIRAL_MEMO.clear()
        _VIRAL_MEMO[key] = viral.grade(spec)
    return copy.deepcopy(_VIRAL_MEMO[key])


_HOOK_MEMO = {}


def _hook_check(spec):
    """hookcheck.check mit Merkzettel: dasselbe Skript wird nicht bei jedem Seitenaufruf neu geprüft."""
    key = json.dumps(spec, sort_keys=True, ensure_ascii=False)
    hit = _HOOK_MEMO.get(key)
    if hit is None:
        if len(_HOOK_MEMO) > 3000:
            _HOOK_MEMO.clear()
        hit = _HOOK_MEMO[key] = hookcheck.check(spec)
    return copy.deepcopy(hit)


def posted_items():
    """Alle Uploads mit Thema und den letzten Zahlen von YouTube, älteste zuerst."""
    stats = read("stats.json", {"videos": {}, "updated_at": None})
    ana = read("analytics.json", {}).get("videos", {})
    posted, per_day = [], {}
    index = spec_index()
    for u in state()["uploads"]:
        spec = find_spec(u["slug"], index)
        day = str(u.get("posted_at") or "")[:10]
        if u.get("kind") != "clip" and day and not u.get("lang"):
            per_day[day] = per_day.get(day, 0) + 1
        base = card(spec) if spec else {"slug": u["slug"], "title": u["title"]}
        item = {**base, **u, **stats["videos"].get(u["video_id"], {}), **ana.get(u["video_id"], {})}
        if spec:  # Satztexte für die Abschalt-Kurve auf der Website
            item["sentences"] = [seg["text"].replace("*", "") for seg in spec.get("segments", [])]
        if spec:  # Merkmale für "Was am besten funktioniert"
            item["features"] = learn.features(spec, u.get("look") or learn.default_look(spec))
            if u.get("kind") != "clip" and not u.get("lang"):   # nur zum Ansehen: der wievielte Upload des Tages, Uhrzeit
                item["features"]["platz"] = learn.day_slot(per_day.get(day))
                item["features"]["uhrzeit"] = learn.hour_group(u.get("posted_at"))
        if u.get("lang"):   # lange Videos: Sonntags-Zusammenschnitt gegen eigene lange Videos (seit 26.11.2026)
            item.setdefault("features", {})["zusammenschnitt"] = (
                "Zusammenschnitt" if u.get("zusammenschnitt") else "eigenes langes Video")
            if not u.get("zusammenschnitt"):   # „Die ganze Geschichte“ (samstags) gegen normale lange Videos (seit 26.11.2026)
                item["features"]["ganze"] = "Ganze Geschichte" if u.get("ganze") else "normales langes Video"
        if not item.get("marks") and spec:
            item["marks"] = sentence_marks(spec)
            item["marks_estimated"] = True
        if u.get("kind") != "clip" and os.path.exists(share_path(u["video_id"])):
            item["share"] = share_caption(spec, u)  # Kopie liegt bereit: Download und Text für TikTok/Instagram
        if u.get("kind") == "clip" and u.get("campaign"):
            item["thumb"] = f"api/clip/{u['campaign']}/{u['n']}.jpg"
        posted.append(item)
    return posted


def record_history(views, subs, clip=None, chans=None):
    """Merkt sich Aufrufe und Abonnenten für das Verlaufs-Diagramm, höchstens ein Punkt pro Stunde.

    clip: Kanaldaten des Clip-Kanals (yt.channel), dann kommen clip_views/clip_subs dazu.
    chans: weitere Kanäle {id: Kanaldaten} (seit 17.12.2026, Summe aller Kanäle auf der Startseite), als ch {id: [Aufrufe, Abos]}.
    """
    with LOCK:
        hist = read("history.json", [])
        point = {"at": now().isoformat(timespec="minutes"), "views": views, "subs": subs}
        if clip:
            point.update(clip_views=clip.get("views", 0), clip_subs=clip.get("subscribers", 0))
        ch = {k: [int(v.get("views") or 0), int(v.get("subscribers") or 0)] for k, v in (chans or {}).items() if v}
        if ch:
            point["ch"] = ch
        if hist and hist[-1]["at"][:13] == point["at"][:13]:
            hist[-1] = point
        else:
            hist.append(point)
        write("history.json", hist[-24 * 180:])


def is_long(spec):
    return (spec or {}).get("laenge") == "lang"


def long_days(per_week):
    """Wochentage (0 = Montag) für lange Videos, gleichmäßig verteilt: 4 pro Woche = Mo, Mi, Fr, Sa."""
    per_week = max(0, min(7, int(per_week or 0)))
    return sorted({round(i * 7 / per_week) % 7 for i in range(per_week)}) if per_week else []


def due_long(per_week, hour=19, at=None):
    """Schlüssel des Tages, an dem ein langes Video dran ist (ab hour Uhr bis kurz vor Mitternacht), sonst None."""
    at = at or now()
    if at.weekday() not in long_days(per_week) or at.hour < hour:
        return None
    key = at.strftime("%Y-%m-%d")
    return None if key in state().get("long_slots", []) else key


def long_on(cfg=None):
    """Laufen lange Videos auf dem Hauptkanal? (Schalter lang_on, seit 05.12.2026 aus)"""
    return bool((cfg if cfg is not None else config()).get("lang_on"))


def long_per_week(cfg, publisher):
    """Lange Videos pro Woche laut Publisher, 0 wenn lange Videos pausiert sind."""
    return publisher.get("long_per_week", 0) if long_on(cfg) else 0


def firma_hour(cfg):
    """Sendezeit des Firmen-Spiels oder None, wenn es pausiert ist (Schalter firma_on, seit 29.11. aus)."""
    return cfg.get("firma_hour") if cfg.get("firma_on") else None


def due_firma(hour, at=None):
    """Schlüssel des Tages, wenn die Folge des Firmen-Spiels dran ist (ab hour Uhr bis Mitternacht), sonst None."""
    if hour is None:
        return None
    at = at or now()
    if at.hour < int(hour):
        return None
    key = at.strftime("%Y-%m-%d")
    return None if key in state().get("firma_slots", []) else key


# --- Vorrat: fertig gerenderte Shorts ----------------------------------------
# Ein Short braucht auf dem Server rund eine Stunde zum Rendern. Damit trotzdem jede Stunde einer kommt,
# rendert die App in freien Minuten (auch nachts) vor und lädt zum Sendeplatz nur noch hoch.

READY_MAX = 6  # so viele fertige Shorts liegen höchstens bereit


def _old_look(item):
    """Blockwelt-Short im Vorrat, der noch mit Würfelköpfen gerendert wurde, obwohl der Rundkopf-Look an ist."""
    spec = item.get("spec") or {}
    if spec.get("welt") != "block" or not rundkopf_on(config()):
        return False
    if (spec.get("figur") or {}).get("kopf") == "wuerfel":
        return False
    return (item.get("look") or {}).get("kopf") != "rund" and spec.get("format") != "wahr"


def ready_items():
    """Fertig gerenderte Shorts, älteste zuerst. Räumt Videos weg, deren Skript nicht mehr wartet
    (abgelehnt, gelöscht oder schon gepostet)."""
    items = []
    for meta in sorted(glob.glob(path("ready", "*.json"))):
        try:
            item = read_json(meta)
            ok = os.path.exists(item["video"]) and os.path.exists(path("queue", item["file"]))
        except (OSError, ValueError, KeyError, TypeError):
            item, ok = {}, False
        if not ok:
            for f in (meta, item.get("video")):
                try:
                    if f:
                        os.remove(f)
                except OSError:
                    pass
            continue
        if _old_look(item):
            drop_ready(item)   # vor dem Rundkopf-Look gerendert: wegwerfen, wird neu gerendert (13.12.2026)
            continue
        if paused(item.get("spec")):
            continue   # bleibt im Vorrat liegen, kommt zurück, wenn der Schalter wieder an ist
        items.append({**item, "meta": meta})
    if learn.stadt_woche(now().date()):   # Stadt-Woche: fertige "In dieser Stadt"-Shorts gehen zuerst raus
        items.sort(key=lambda i: not learn.is_stadt(i.get("spec")))
    return items


def ready_full():
    """Vorrat voll? In der Stadt-Woche zählen nur die "In dieser Stadt"-Shorts, damit sie sofort vorgerendert werden."""
    items = ready_items()
    if len(items) < READY_MAX:
        return False
    if not learn.stadt_woche(now().date()):
        return True
    done = {i["file"] for i in items}
    waiting = any(learn.is_stadt(load_spec(f)) for f in queue_files() if os.path.basename(f) not in done)
    return not waiting or sum(learn.is_stadt(i.get("spec")) for i in items) >= READY_MAX


def add_ready(file, rendered):
    """Legt einen fertig gerenderten Short in den Vorrat. file: Dateiname des Skripts in queue/."""
    stamp = now().strftime("%Y%m%d-%H%M%S-%f")
    meta = path("ready", f"{stamp}-{file}")
    tmp = meta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({**rendered, "file": file, "rendered_at": now().isoformat(timespec="seconds")}, f, ensure_ascii=False)
    os.replace(tmp, meta)


def drop_ready(item):
    for f in (item.get("meta"), item.get("video")):
        try:
            if f:
                os.remove(f)
        except OSError:
            pass


def ready_failed(item):
    """Upload aus dem Vorrat ist schiefgegangen: einmal noch versuchen, danach verwerfen (wird neu gerendert)."""
    tries = int(item.get("tries", 0)) + 1
    if tries >= 2:
        return drop_ready(item)
    data = {k: v for k, v in item.items() if k != "meta"}
    with open(item["meta"], "w", encoding="utf-8") as f:
        json.dump({**data, "tries": tries}, f, ensure_ascii=False)


def _binge_overview(cfg, st):
    """Geschichten-Playlist, Frage-Kommentare und die aktuellen Gewinner (binge.py)."""
    import binge
    views = {k: (v or {}).get("views", 0) for k, v in read("stats.json", {"videos": {}})["videos"].items()}
    return binge.overview(cfg, st["uploads"], binge.posted_specs(), views)


def read_json(file):
    with open(file, encoding="utf-8") as f:
        return json.load(f)


def _worlds(posted):
    """Look der bisherigen Shorts (True = Blockwelt), älteste zuerst. Firmen-Spiel und Clips zählen nicht."""
    firma = set(state().get("firma_slots", []))
    out = []
    for p in learnable(posted):
        w = (p.get("features") or {}).get("welt")
        if w and p.get("slot") not in firma:
            out.append(w == "Blockwelt 3D")
    return out


def shorts_cap(cfg, day=None):
    """Höchstens so viele Shorts am Tag (0 = keine Grenze). Seit 09.12. gilt die Config auch in der Stadt-Woche."""
    if learn.test_look((day.date() if hasattr(day, "date") else day) if day else now().date()):
        return len(learn.TEST_LOOK_HOURS)
    return int(cfg.get("max_shorts_day") or 0)


def block_share(cfg, at=None):
    n = int(cfg.get("block_per_day") or 0)
    if n > 0 and (learn.stadt_woche((at or now()).date()) or learn.test_look((at or now()).date())):
        return 1.0   # Stadt-Woche: alles Blockwelt
    slots = len(hours_for(cfg, at or now())) or 1
    return min(1.0, n / slots) if n > 0 else None


def planned_queue(posted=None, ready_only=False, long=False, with_ready=True):
    """Warteschlange als (datei, skript) in der Reihenfolge, die der Lernmodus vorgibt.

    ready_only: mit Freigabe-Pflicht nur freigegebene Skripte (für den Upload).
    with_ready: fertig gerenderte Shorts (Vorrat) vorne mit aufführen; False = nur, was noch gerendert werden muss.
    """
    import agents

    posted = posted if posted is not None else posted_items()
    cfg = config()
    queue = [(f, load_spec(f)) for f in queue_files()]
    queue = [q for q in queue if is_long(q[1]) == long and not paused(q[1], cfg)]  # lange Videos: eigene Warteschlange
    ready = [] if long else ready_items()
    ready_files = [r["file"] for r in ready]
    in_ready = [q for f in ready_files for q in queue if os.path.basename(q[0]) == f]
    head = in_ready if with_ready else []
    queue = [q for q in queue if os.path.basename(q[0]) not in ready_files]
    if ready_only and cfg["approval"]:
        ok = set(state()["approved"])
        queue = [q for q in queue if os.path.basename(q[0]) in ok]
    # Skripte mit "vorrang": true (z. B. "heute noch rausbringen") kommen vor allen anderen dran
    first = [q for q in queue if q[1].get("vorrang")]
    queue = [q for q in queue if not q[1].get("vorrang")]
    if not long and learn.stadt_woche(now().date()):   # Stadt-Woche 07.-13.12.2026: "In dieser Stadt"-Skripte zuerst
        head = [q for q in head if learn.is_stadt(q[1])] + [q for q in head if not learn.is_stadt(q[1])]
        first = first + [q for q in queue if learn.is_stadt(q[1])]
        queue = [q for q in queue if not learn.is_stadt(q[1])]
    planer = agents.settings(cfg)["planer"]
    share = None if long else block_share(cfg)
    if not planer["on"]:
        if share:  # auch ohne Lernmodus: Blockwelt-Anteil halten, sonst Dateireihenfolge
            return head + first + learn.plan(queue, [], None, worlds=_worlds(posted) + [
                learn.is_block(s) for _, s in in_ready + first], block_share=share)
        return head + first + queue  # Lernmodus aus: einfach in Dateireihenfolge
    worlds = _worlds(posted) + [learn.is_block(s) for _, s in in_ready + first]
    posted = learnable(posted)
    history = [p["niche"] for p in posted if p.get("niche")]
    return head + first + learn.plan(queue, history, learn.niche_scores(posted, now()), planer["explore_every"],
                                     worlds=worlds, block_share=share)


def next_look(posted=None):
    """Untertitel-Stil und Übergang für das nächste Video, nach dem was bisher am besten lief."""
    posted = learnable(posted if posted is not None else posted_items())
    return learn.choose_look(learn.feature_scores(posted, now()), len(posted))


def next_thumb(long, posted=None):
    """Thumbnail-Variante für das nächste Video. Lange Videos lernen getrennt von den Shorts."""
    posted = posted if posted is not None else posted_items()
    pool = [p for p in posted if p.get("lang")] if long else learnable(posted)
    return learn.choose_thumb(learn.feature_scores(pool, now()), len(pool))


def thumb_path(slug, variant):
    return path("thumbs", "custom", f"{slug}-{variant}.jpg")


def set_thumb_status(ok, reason="", detail=""):
    """Merkt sich, ob YouTube eigene Thumbnails annimmt (für den Hinweis in der Zentrale).

    detail: der genaue Fehlertext von YouTube, damit man in der Zentrale sieht, woran es liegt.
    """
    with LOCK:
        st = state()
        st["thumb_status"] = {"ok": bool(ok), "reason": reason, "detail": str(detail)[:400],
                              "at": now().isoformat(timespec="seconds")}
        write("state.json", st)


def set_upload_thumb(video_id, variant):
    """Nach einem Wechsel von Hand: Variante beim Upload eintragen (zählt dann fürs Lernen)."""
    import thumbnail
    with LOCK:
        st = state()
        for u in st["uploads"]:
            if u.get("video_id") == video_id:
                u["thumb"] = {"set": variant}
                u["look"] = {**(u.get("look") or {}), "thumbnail": thumbnail.VARIANTS["AB".index(variant)]}
        write("state.json", st)


THUMB_RETRY_MAX = 30   # so viele der letzten Uploads holt „Fehlende nachholen“ höchstens nach


def thumbs_overview(posted, long_queue):
    """Für die Karte „Thumbnails“: Status, nächstes langes Video und die letzten Uploads."""
    recent = [p for p in posted if p.get("kind") != "clip" and p.get("video_id")]
    longs = [p for p in recent if p.get("lang")][-6:]
    shorts = [p for p in recent if not p.get("lang")][-4:]
    pick = lambda p: {"slug": p["slug"], "title": p.get("title", ""), "video_id": p["video_id"],  # noqa: E731
                      "lang": bool(p.get("lang")), "set": (p.get("thumb") or {}).get("set"),
                      "posted_at": p.get("posted_at")}
    missing = sum(1 for p in recent[-THUMB_RETRY_MAX:] if not (p.get("thumb") or {}).get("set"))
    return {"status": state().get("thumb_status"), "missing": missing,
            "next_long": {"slug": long_queue[0]["slug"], "title": long_queue[0]["title"]} if long_queue and long_on() else None,
            "recent": [pick(p) for p in reversed(longs + shorts)]}


def relax_error_text(err):
    """Fehler vom Entspannungskanal in einfachem Deutsch."""
    if not err:
        return None
    e = str(err).lower()
    if "quota" in e or "uploadlimit" in e or "exceeded" in e:
        return "YouTube lässt heute keine weiteren Uploads zu. Morgen geht es automatisch weiter."
    if "invalid_grant" in e or "expired" in e or "revoked" in e:
        return "Die Verbindung zum Kanal ist abgelaufen. Bitte im Reiter Kanäle neu verbinden."
    if "length" in e or "too long" in e or "toolong" in e:
        return "YouTube hat ein Video wegen der Länge abgelehnt. Die Zentrale baut jetzt kürzere. Tipp: Kanal auf youtube.com/verify bestätigen."
    if "thumbnail" in e or "forbidden" in e:
        return "Das Vorschaubild durfte nicht gesetzt werden. Den Kanal einmal auf youtube.com/verify bestätigen."
    if "rendert" in e or "renderer" in e:
        return "Der Server war gerade mit einem anderen Video beschäftigt. In einer Stunde versucht er es noch einmal."
    if "space" in e or "speicher" in e:
        return "Auf dem Server ist zu wenig Speicherplatz frei."
    return "Etwas hat nicht geklappt, die Zentrale versucht es in einer Stunde noch einmal. (Technisch: " + str(err)[:140] + ")"


def _dt_days(k):
    import datetime
    return datetime.timedelta(days=k)


def relax_overview(cfg, st):
    """Für den Reiter Quiet Corner: Verbindung, Einstellungen, Uploads mit Aufrufen, Plan, Ideen, Lernstand."""
    import entspannung
    info = read("relax.json", {}) or {}
    ups = info.get("uploads") or []
    today = now().date()
    for u in ups:
        u["per_day"] = entspannung._per_day(u, today)
    learnt = entspannung.learn_rows(ups, today)
    used = {}
    for u in ups:
        if u.get("idea"):
            used[u["idea"]] = used.get(u["idea"], 0) + 1
    length = cfg.get("relax_length", "auto")
    mode = cfg.get("relax_mode", "pixel")
    plan = entspannung.plan(ups, length, today, int(st.get("relax_n", 0)), 7, entspannung.slots(cfg), st.get("relax_cap"))
    if mode == "doku":   # seit 30.11.2026: der Plan sind die nächsten ungesendeten Dokus zum Einschlafen
        import doku
        sent = {u.get("doku") for u in ups if u.get("doku")}
        hour = entspannung.slots(cfg)[0]
        nxt = [x for x in doku.scripts() if x["id"] not in sent][:7]
        plan = [{"title": doku.title(x), "scene": x.get("scene"), "scene_name": entspannung.SCENES.get(x.get("scene"), ""),
                 "minutes": 60, "day": (today + _dt_days(k)).isoformat(), "hour": hour} for k, x in enumerate(nxt)]
    if mode == "wissen":   # seit 09.12.2026: die nächsten ungesendeten Erklärvideos, reihum auf die Sendeplätze verteilt
        import wissen
        sent = {u.get("wissen") for u in ups if u.get("wissen")}
        hrs = entspannung.slots(cfg)
        nxt = wissen.pending(sent)[:8]
        plan = [{"title": x["title"], "scene": "wissen", "scene_name": "Langes Video" if x.get("laenge") == "lang" else "Short", "art": wissen.art(x),
                 "minutes": 0, "day": (today + _dt_days(k // len(hrs))).isoformat(), "hour": hrs[k % len(hrs)]} for k, x in enumerate(nxt)]
    umgebaut = cfg.get("relax_umgebaut") or ""      # neuer Name des alten Pixelkörper-Kanals (durchblick_inbox.umwandeln)
    if mode == "pixel":   # seit 14.12.2026: Pixelkörper, die nächsten ungesendeten Pixel-Videos (je Deutsch + Englisch)
        import pixelkoerper
        sent = {u.get("pixel") for u in ups if u.get("pixel")}
        hrs = entspannung.slots(cfg)
        # Sind beide Pixel-Kanäle umgebaut, wird nichts mehr geladen: das erste Mal kostete sonst über 10 Sekunden und die Zentrale blieb so lange leer
        offen = [] if umgebaut and cfg.get("pxen_umgebaut") else pixelkoerper.pending(sent)
        nxt = offen[:9]
        plan = [{"title": x["titel"]["de"], "scene": "pixel", "scene_name": "Pixel-Short", "art": x["intro"],
                 "minutes": 0, "day": (today + _dt_days(k // len(hrs))).isoformat(), "hour": hrs[k % len(hrs)]} for k, x in enumerate(nxt)]
    variants, prefix, extra = entspannung.BRAND_VARIANTS, "quiet-corner", {}
    if mode == "wissen":   # Lernsystem der Formate, Gewinner und neuer Auftritt (seit 09.12.2026)
        import wissen
        learnt = {**learnt, **wissen.learn_rows(ups, today)}
        variants, prefix = wissen.BRAND_VARIANTS, "wissen"
        extra = {"gewinner": wissen.gewinner(ups, today), "name": cfg.get("relax_name") or wissen.NAME, "names": wissen.NAMES,
                 "arten": wissen.ARTEN, "open_by_art": {a: sum(1 for x in wissen.pending(sent) if wissen.art(x) == a and x.get("laenge") != "lang")
                                                       for a in wissen.ARTEN}}
    if mode == "pixel":
        import pixelkoerper
        learnt = {**learnt, **pixelkoerper.learn_rows(ups, today)}
        variants, prefix = {"A": "Pixel-Look"}, "pixel-de"
        # Pixelkörper ist jetzt Kindheit ungekürzt: hier bleibt nur Pixel Body übrig
        extra = {"name": (cfg.get("pxen_name") or "Pixel Body") if umgebaut else cfg.get("relax_name") or "Pixelkörper", "names": ["Pixelkörper"],
                 "pxen": {"connected": bool(cfg.get("pxen_token")), "expired": bool(cfg.get("pxen_expired")) and not cfg.get("pxen_token"),
                          "name": cfg.get("pxen_name") or "Pixel Body", "channel": read("pxenchannel.json", None) if cfg.get("pxen_token") else None,
                          "umgebaut": cfg.get("pxen_umgebaut") or "", "uploads": sum(1 for u in ups if u.get("en_video_id"))}}
    return {**extra, "mode": mode, "mode_name": entspannung.MODES.get(mode, mode), "brand_prefix": prefix,
            "doku_open": len(offen) if mode == "pixel" else len(plan) if mode in ("doku", "wissen") else None, "umgebaut": umgebaut,
            "connected": bool(cfg.get("pxen_token") if umgebaut else cfg["relax_token"]), "expired": bool(cfg["relax_expired"]) and not cfg["relax_token"] and not umgebaut,
            "channel": read("pxenchannel.json", None) if umgebaut and cfg.get("pxen_token") else read("relaxchannel.json", None) if cfg["relax_token"] else None,
            "on": bool(cfg["relax_on"]), "minutes": cfg["relax_minutes"], "hour": entspannung.slots(cfg)[-1] if mode in ("doku", "wissen", "pixel") else cfg["relax_hour"],
            "length": length, "shorts": bool(cfg.get("relax_shorts", True)), "banner": cfg.get("relax_banner", "A"),
            "branded": info.get("branded"), "last": st.get("relax_last"), "error": info.get("error"),
            "error_text": relax_error_text(info.get("error")), "phase": st.get("relax_phase") or "", "cap": st.get("relax_cap"), "notice": info.get("notice") or "", "verify": bool(info.get("verify")), "stats_at": info.get("stats_at"),
            "uploads": ups[-60:][::-1], "learn": learnt,
            "plan": plan, "per_day": len(entspannung.slots(cfg)) if mode in ("doku", "wissen", "pixel") else int(cfg.get("relax_per_day", 2)), "slots": entspannung.slots(cfg),
            "ideas": [{"id": i["id"], "scene": entspannung.SCENES[i["scene"]], "title": i["title"], "thumb": i["thumb"],
                       "layers": i["layers"], "used": used.get(i["id"], 0)} for i in entspannung.IDEAS],
            "variants": variants}


def next_effects(posted=None):
    """Soundeffekte (dezent/stark) für den nächsten Cartoon-Short, nach dem was bisher besser lief."""
    posted = learnable(posted if posted is not None else posted_items())
    return learn.choose_effects(learn.feature_scores(posted, now()), len(posted) + 1)


def next_layout(posted=None):
    """"normal" oder "spannung" (Herzschlag + Countdown). Zählt jeden Cartoon-Short mit,
    auch die vorgerenderten, damit pro 15 Shorts genau der Test-Platz drankommt."""
    posted = learnable(posted if posted is not None else posted_items())
    fs = learn.feature_scores(posted, now())
    with LOCK:
        st = state()
        n = st.get("aufbau_n", 0)
        st["aufbau_n"] = n + 1
        write("state.json", st)
    return learn.choose_layout(n, fs)


def next_tempo(posted=None):
    """"normal" oder "schnell" (Schnitt alle ca. 1,3 s). Eigener Zähler, zählt jeden Cartoon-Short mit."""
    posted = learnable(posted if posted is not None else posted_items())
    fs = learn.feature_scores(posted, now())
    with LOCK:
        st = state()
        n = st.get("tempo_n", 0)
        st["tempo_n"] = n + 1
        write("state.json", st)
    return learn.choose_tempo(n, fs)


def next_abo(spec, posted=None):
    """Abo-Aufruf für den nächsten Cartoon-Short: (Variante, Satz). Eigene Zähler, zählt jeden Short mit (auch vorgerenderte),
    damit die Varianten reihum drankommen und der Satz nie zweimal hintereinander gleich ist."""
    posted = learnable(posted if posted is not None else posted_items())
    fs = learn.feature_scores(posted, now())
    loop = str(spec.get("ende", "")).lower() == "loop"
    with LOCK:
        st = state()
        n, k = st.get("abo_n", 0), st.get("abo_line_n", 0)
        mode = learn.choose_abo(n, fs, loop)
        st["abo_n"] = n + 1
        line = None
        if mode != "ohne":
            lines = learn.abo_lines(spec)
            line = lines[k % len(lines)]
            st["abo_line_n"] = k + 1
        write("state.json", st)
    return mode, line


def next_extras(spec, posted=None):
    """Vorbild-Taktiken für den nächsten Cartoon-Short (Test seit 25.11.2026): Musik-Stil, Übergang, Dranbleib-Element.
    Eigener Zähler, damit vorgerenderte Shorts nicht alle dasselbe bekommen."""
    posted = learnable(posted if posted is not None else posted_items())
    fs = learn.feature_scores(posted, now())
    with LOCK:
        st = state()
        n = st.get("extras_n", 0)
        st["extras_n"] = n + 1
        write("state.json", st)
    return {"musik": learn.choose_music(fs, n, spec), "uebergang": learn.choose_transition(fs, n),
            "halten": learn.choose_hold(fs, n), "rhythmus": learn.choose_rhythm(fs, n, now().date()),
            "kino": learn.choose_kino(fs, n, now().date()), "dopamin": learn.choose_dopamin(fs, n, now().date())}


def next_voice(spec, posted=None):
    """Stimme für ein Cartoon-Video, nach dem was bisher am besten lief."""
    posted = learnable(posted if posted is not None else posted_items())
    return learn.choose_voice(learn.feature_scores(posted, now()), len(posted), spec)


def next_slot(cfg, at=None):
    at = at or now()
    for day in range(2):
        d = at + dt.timedelta(days=day)
        for h in sorted(int(x) for x in hours_for(cfg, d)):
            slot = d.replace(hour=h, minute=0, second=0, microsecond=0)
            if slot > at:
                return slot
    return None


def _safe(fn, default):
    """Ein kaputter Zusatz-Teil soll nie die ganze Zentrale lahmlegen."""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        print("Dashboard-Teil fehlgeschlagen:", repr(e), flush=True)
        return default


def dashboard(extra=None, working=None, repo=True):
    """working: {agent: was er gerade tut} für alle Agenten, die gerade arbeiten."""
    import agents
    import clips
    import guthaben
    import stimmen

    working = dict(working or {})
    cfg = config()
    st = state()
    stats = read("stats.json", {"videos": {}, "updated_at": None})
    posted = posted_items()
    planned = planned_queue(posted)
    long_planned = planned_queue(posted, long=True)
    approved = set(st["approved"])
    scores = learn.niche_scores(learnable(posted), now())
    ag = agents.settings(cfg)
    ready = {r["file"] for r in ready_items()}
    queue = [{**card(spec), "file": os.path.basename(f), "approved": os.path.basename(f) in approved,
              "ready": os.path.basename(f) in ready, "block": learn.is_block(spec)}
             for f, spec in planned]
    rejected = []
    for f in sorted(glob.glob(path("rejected", "*.json"))):
        try:
            rejected.append({**card(load_spec(f)), "file": os.path.basename(f)})
        except (OSError, ValueError, KeyError):
            continue
    camp = clips.summary()
    return {
        "source": "server",
        "updated_at": now().isoformat(timespec="seconds"),
        "stats_updated_at": stats.get("updated_at"),
        "slots": hours_for(cfg, now()),  # heutige Zeiten
        "slots_weekday": cfg["post_hours"], "slots_weekend": cfg.get("post_hours_weekend") or cfg["post_hours"],
        "privacy": cfg["privacy"],
        "firma_on": bool(cfg.get("firma_on")),
        "mia_on": bool(cfg.get("mia_on")),
        "horror_on": bool(cfg.get("horror_on")),
        "rundkopf_alle": rundkopf_on(cfg),
        "lang_on": bool(cfg.get("lang_on")),
        "has_client": bool(cfg["client_id"] and cfg["client_secret"]),
        "has_stock": bool(cfg.get("stock_key")),
        "fish": {"has_key": bool(cfg.get("fish_key")), "voice": cfg.get("fish_voice", ""),
                 "voice_dark": cfg.get("fish_voice_dark", ""), "voice_warm": cfg.get("fish_voice_warm", "")},
        "eleven": {"has_key": bool(cfg.get("eleven_key")), "voice": cfg.get("eleven_voice", ""),
                   "voice_warm": cfg.get("eleven_voice_warm", ""), "fehler": stimmen.ausgefallen(86400),
                   "guthaben": guthaben.stand() if cfg.get("eleven_key") else {}},
        "uploads_tag": _safe(lambda: __import__("kontingent").stand(), {}),
        "connected": bool(cfg["refresh_token"]),
        "expired": bool(cfg["expired"]) and not cfg["refresh_token"],
        "channel": read("channel.json", None),
        "clip_channel": {"connected": bool(cfg["clip_token"]), "expired": bool(cfg["clip_expired"]) and not cfg["clip_token"],
                         "channel": read("clipchannel.json", None) if cfg["clip_token"] else None},
        "relax_channel": relax_overview(cfg, st),
        "socials": cfg["socials"],
        "queue": queue,
        "long_queue": [{**card(spec), "file": os.path.basename(f)} for f, spec in long_planned],
        "approval": bool(cfg["approval"]),
        "rejected": rejected,
        "agents": agents.overview(cfg, st["agent_runs"], {
            "connected": bool(cfg["refresh_token"]), "analytics": bool(cfg["analytics_token"]),
            "working": set(working), "tasks": working, "queue": len(queue), "posted": len(posted),
            "posted_today": sum(1 for u in st["uploads"] if str(u.get("posted_at") or u.get("slot") or "")[:10] == now().date().isoformat()),
            "favorite": learn.favorite(scores), "next_slot": next_slot(cfg), "now": now(), "repo": repo,
            "branding_at": st.get("branding_at"), "clips": camp["totals"]}),
        "campaigns": camp["campaigns"],
        "clipi": _safe(lambda: clipi_overview(cfg, st), {}),
        "abgabe": _safe(lambda: __import__("abgabe").overview(cfg, st), {}),
        "sicherung": _safe(lambda: __import__("sicherung").stand(), {}),
        "push": _safe(lambda: __import__("push").overview(cfg), {}),
        "anruf": _safe(lambda: __import__("anruf").overview(cfg), {}),
        "wochenschnitt": _safe(lambda: __import__("zusammenschnitt").overview(posted), {}),
        "ganze": _safe(lambda: __import__("ganze").overview(posted), {}),
        "en": _safe(lambda: __import__("en").overview(cfg, posted), {}),
        "comments": _safe(lambda: __import__("comments").overview(cfg), {}),
        "binge": _safe(lambda: _binge_overview(cfg, st), {}),
        "money": _safe(lambda: __import__("money").load(), {"payouts": []}),
        "community": _safe(lambda: __import__("community").overview(
            sys.modules[__name__], posted, [sp for _, sp in planned], read("channel.json", None) or {},
            cfg["post_hours"], firma=firma_hour(cfg) is not None), {"posts": []}),
        "watermark_at": st.get("watermark_at"),
        "clip_totals": camp["totals"],
        "clips_running": camp["running"],
        "webhook_token": cfg["webhook_token"],
        "posted": posted,
        "branding_at": st.get("branding_at"),
        "learning": learn.summary(scores, ag["planer"]["explore_every"]) if ag["planer"]["on"]
        else {**learn.summary(scores, ag["planer"]["explore_every"]), "favorite": None, "off": True},
        "looks": learn.feature_summary(learn.feature_scores(learnable(posted), now())) + [
            {**row, "key": "thumbnail_lang", "label": "Thumbnail (lange Videos)"} for row in learn.feature_summary(
                learn.feature_scores([p for p in posted if p.get("lang")], now())) if row["key"] == "thumbnail"],
        "thumbs": _safe(lambda: thumbs_overview(posted, [card(s) for _, s in long_planned]), {}),
        "kompass": _safe(lambda: __import__("nische").compass(
            learn.feature_summary(learn.feature_scores(learnable(posted), now()))), {"rows": [], "advice": []}),
        "history": read("history.json", []),
        "analytics": {
            "connected": bool(cfg["analytics_token"]),
            "has_client": bool(cfg["analytics_client_id"] and cfg["analytics_client_secret"]),
            "updated_at": read("analytics.json", {}).get("updated_at"),
            "error": read("analytics.json", {}).get("error"),
        },
        "events": list(reversed(st["events"][-30:])),
        **(extra or {}),
    }
