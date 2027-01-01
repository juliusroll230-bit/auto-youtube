"""Shorts-Zentrale: Website, Zeitplan und Uploads in einem Prozess.

  python3 server.py        startet auf Port 8080 (änderbar mit PORT)

Umgebungsvariablen:
  DATA_DIR       Speicherort (Standard ./data, im Container /data)
  PASSWORD       optional: schützt die Website mit Benutzer "admin" und diesem Passwort
  SCRIPTS_REPO   optional: GitHub-Repo, aus dem neue Skripte geholt werden (z. B. name/auto-youtube)
  GITHUB_TOKEN   optional: nur nötig, wenn dieses Repo privat ist
  OAUTH_PAGE     optional: Weiterleitungsseite für die Zuschauer-Daten
                 (Standard: https://<besitzer>.github.io/<repo>/oauth.html aus SCRIPTS_REPO)

Video-Webhook (für Kampagnen): POST /webhook/video mit dem Schlüssel aus dem Bereich Kampagnen
  (Header X-Webhook-Token oder ?token=...). Entweder die Videodatei als Body (…?name=Titel&rights=1)
  oder JSON {"url": "http://…/video.mp4", "name": "…", "credit": "@kanal", "rights": true}
  bzw. {"file": "datei.mp4"} für ein Video, das schon im Eingangsordner liegt.
"""
import base64
import datetime as dt
import functools
import glob
import http.client
import io
import ipaddress
import json
import os
import random
import re
import secrets
import threading
import time
import traceback
import types
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import abgabe
import agents
import ablauf
import hilfe
import dranbleiben
import laeuft
import ki
import elevenlabs
import guthaben
import stimmen
import mia
import nachschub
import anruf
import push
import sicherung
import videocheck
import vorschlaege
import binge
import briefkasten
import clips
import comments
import kunden
import learn
import money
import social
import tiktok_konten
import vorbilder
import store
import whop
import en
import zusammenschnitt
import ganze
import einreichen
import yt

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
PAGE_HEAD = ('<!doctype html><html lang="de"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
             '<link rel="icon" href="icon.png"><link rel="apple-touch-icon" href="icon.png">'
             '<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);'
             'padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font:14px system-ui}'
             'img{max-width:100%}[hidden]{display:none!important}</style></head><body>')
PORT = int(os.environ.get("PORT", "8080"))
PASSWORD = os.environ.get("PASSWORD", "")
SCRIPTS_REPO = os.environ.get("SCRIPTS_REPO", "").strip()
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
OAUTH_PAGE = os.environ.get("OAUTH_PAGE", "").strip() or (
    "https://{}.github.io/{}/oauth.html".format(*SCRIPTS_REPO.split("/", 1)) if "/" in SCRIPTS_REPO else "")
briefkasten.SEITE = OAUTH_PAGE.rsplit("/", 1)[0] + "/hochladen.html" if OAUTH_PAGE else ""   # Upload-Seite für Kunden, gleiche öffentliche Adresse
VERSION = {"sha": os.environ.get("APP_VERSION", "dev")[:7], "built": os.environ.get("APP_BUILT", "")}

work_lock = threading.Lock()   # es läuft immer nur ein Upload gleichzeitig
thumb_lock = threading.Lock()  # Thumbnails nacheinander bauen (Chromium)


def _pixel_token(cfg):
    """Zugang für die Pixel-Videos: Pixelkörper, oder seit dem Umbau (23.12.2026) nur noch Pixel Body."""
    return cfg.get("relax_token") or (cfg.get("pxen_token") if cfg.get("pxen_on", True) and (cfg.get("relax_mode") or "pixel") == "pixel" else "") or ""


def _qn(cfg):
    """Name des dritten Kanals für Meldungen (seit 14.12.2026 Pixelkörper, vorher Wissen-Kanal „Bohne erklärt“)."""
    if (cfg.get("relax_mode") or "pixel") == "pixel":
        if not cfg.get("relax_token") and _pixel_token(cfg):
            return "Pixel Body"
        return cfg.get("relax_name") or "Pixelkörper"
    if cfg.get("relax_mode") != "wissen":
        return "Quiet Corner"
    import wissen
    return cfg.get("relax_name") or wissen.NAME


relax_waiting = threading.Event()  # Quiet Corner wartet auf den Renderer: andere Aufgaben lassen ihn frei
relax_lock = threading.Lock()  # Entspannungskanal: baut und lädt ein langes Video, unabhängig vom Hauptkanal
clipi_lock = threading.Lock()  # Clipi lädt auf den eigenen Clip-Kanal hoch, unabhängig vom Hauptkanal
status = {"busy": "", "connect": {"status": "idle"}, "connect_clip": {"status": "idle"}, "connect_relax": {"status": "idle"}, "connect_en": {"status": "idle"}, "connect_pxen": {"status": "idle"}, "connect_xk": {}, "oauth_states": {}}
_tts = None
_tts_lock = threading.Lock()

# Live-Ansicht der Zentrale: wer gerade arbeitet (mit Aufgabe für die Sprechblase) und die letzten Ereignisse.
# Die Website fragt alle paar Sekunden /api/live?since=<seq> und animiert, was neu ist.
_live = {"seq": 0, "events": [], "working": {}}   # working: agent -> (wie oft gerade, Aufgabe)
_live_lock = threading.RLock()


class working:
    """Markiert Agenten als „arbeitet gerade“, solange der Block läuft (für die Website).
    task: kurzer Text für die Sprechblase über dem Agenten, z. B. „Rendert Video #12“."""

    def __init__(self, *ids, task=None):
        self.ids, self.task = ids, task

    def __enter__(self):
        start_work(*self.ids, task=self.task)
        return self

    def __exit__(self, *exc):
        stop_work(*self.ids)


def start_work(*ids, task=None):
    with _live_lock:
        for a in ids:
            n, old = _live["working"].get(a, (0, None))
            _live["working"][a] = (n + 1, task or old)


def stop_work(*ids):
    with _live_lock:
        for a in ids:
            n, task = _live["working"].get(a, (1, None))
            if n <= 1:
                _live["working"].pop(a, None)
            else:
                _live["working"][a] = (n - 1, task)


def set_task(agent, task):
    """Neuer Text für die Sprechblase eines Agenten, der schon arbeitet (z. B. Fortschritt)."""
    with _live_lock:
        if agent in _live["working"]:
            _live["working"][agent] = (_live["working"][agent][0], task)


def tasks_now():
    """{agent: Aufgabe} aller Agenten, die gerade arbeiten."""
    with _live_lock:
        return {a: task or "" for a, (n, task) in _live["working"].items()}


def live_push(entry):
    """Wird für jedes neue Ereignis aus store.log aufgerufen."""
    with _live_lock:
        _live["seq"] += 1
        _live["events"] = (_live["events"] + [{**entry, "seq": _live["seq"]}])[-60:]


def live_since(seq):
    with _live_lock:
        return {"seq": _live["seq"], "events": [e for e in _live["events"] if e["seq"] > seq],
                "working": tasks_now(), "busy": status["busy"]}


def tts():
    global _tts
    with _tts_lock:
        if _tts is None:
            from make_short import load_tts
            _tts = load_tts()
    return _tts


def stimme_ausfall(grund, folge):
    """ElevenLabs geht nicht: merken (Baukasten zeigt es) und einmal am Tag aufs Handy."""
    stimmen.ausfall(grund)
    push.alert(f"eleven:{store.now():%Y-%m-%d}", f"{grund}. {folge}", tag="microphone")


def video_voice(vid="", lang="de"):
    """Stimme für die Videos: ElevenLabs oder Fish Audio, wenn eingerichtet, sonst die eingebaute Piper-Stimme.
    vid: Stimmen-ID aus der Stimmen-Reihe (stimmen.py), dann braucht es keine feste Stimme in der Config."""
    cfg = store.config()
    if cfg.get("eleven_key") and (vid or cfg.get("eleven_voice")):
        v = elevenlabs.Voice(tts(), cfg["eleven_key"], vid or cfg["eleven_voice"], "", vid or cfg.get("eleven_voice_warm", ""))
        v.language, v.figuren = lang, stimmen.figuren(vid or cfg["eleven_voice"], lang)
        return v
    if cfg.get("fish_key") and cfg.get("fish_voice"):
        import fishtts
        return fishtts.Voice(tts(), cfg["fish_key"], cfg["fish_voice"], cfg.get("fish_voice_dark", ""),
                             cfg.get("fish_voice_warm", ""))
    return tts()


# --- Arbeit ------------------------------------------------------------------

def post_next(slot, manual=False, long=False, firma=False):
    """Rendert das nächste Skript und lädt es hoch. long: ein langes Video (eigene Warteschlange, eigener Sendeplan).

    firma: die tägliche Folge des Firmen-Spiels, zusätzlich zu den normalen Sendeplätzen (eigener Sendeplan).
    Liegt schon ein fertig gerenderter Short im Vorrat, wird nur der hochgeladen (dauert wenige Minuten).
    """
    if not long and not firma and not manual:
        cap = store.shorts_cap(store.config())   # Schutz: ab dem ca. 11. Upload am Tag sieht niemand das Video mehr
        if cap and store.shorts_today() >= cap:
            store.log("warn", f"Sendeplatz ausgelassen: heute sind schon {cap} Shorts online, weitere würden kaum Aufrufe bekommen.")
            if slot:
                store.mark_slot(slot, "done_slots")
            return
    if not long and not firma and store.ready_items():
        try:
            return post_ready(slot, manual)
        finally:
            if manual:
                status["busy"] = ""  # "Startet …" vom Knopf „Jetzt posten“ wieder freigeben
    done = "long_slots" if long else "firma_slots" if firma else "done_slots"
    if relax_waiting.is_set() or not work_lock.acquire(blocking=False):
        return
    try:
        with working("planer", task="Wählt das nächste Video"):
            if firma:
                extra = firma_episode()
                if not extra:
                    store.mark_slot(slot, done)
                    return
                planned = [extra]
            else:
                planned = store.planned_queue(ready_only=True, long=long, with_ready=False)  # nach Lernmodus
            cfg = store.config()
            # Mit eigenem Clip-Kanal laufen Clips getrennt (post_clip_slot), sonst ersetzen sie hier Sendeplätze
            clip = None if (cfg["clip_token"] or long or firma) else clips.choose_for_slot(
                slot, store.hours_for(cfg, store.now()), agents.settings(cfg)["publisher"]["clips_per_day"],
                store.state()["uploads"], scripts_left=bool(planned))
        if clip:
            return post_clip(clip, slot, manual)
        if not planned:
            store.log("warn", ("Langes Video verpasst: " if long else "Sendeplatz verpasst: ") + (
                "Kein freigegebenes Video in der Warteschlange." if store.config()["approval"]
                else "Die Warteschlange ist leer."))
            if slot:
                store.mark_slot(slot, done)
            return
        file, spec = planned[0]
        status["busy"] = "Prüft die Verbindung zu YouTube"
        with working("publisher", task="Prüft die YouTube-Verbindung"):
            yt.check(store.config())
        status["busy"] = f"Erstelle Video: {spec['title']}"
        r = render_short(spec)
        publish(file, r["spec"], r["video"], r["total"], r["timings"], r["look"], slot, manual, done, long, show=True)
    except Exception as e:
        upload_failed(e, slot, done)
    finally:
        status["busy"] = ""
        work_lock.release()


def render_short(spec):
    """Rendert ein Skript zum fertigen Video. Gibt Video, Länge, Satzzeiten, Look und (ergänztes) Skript zurück."""
    n = len(store.state()["uploads"]) + 1  # laufende Nummer für die Sprechblasen
    from make_short import build_video
    ag = agents.settings(store.config())
    # Untertitel-Stil, Übergang und Kopfzeile, die bisher am besten liefen (oder fest im Video-Studio)
    look = agents.apply_look(store.next_look(), ag)
    if spec.get("stil") == "cartoon":  # Stimme passend zur Stimmung, gelernt (oder fest im Skript)
        # lange Videos: immer die klare Stimme (Julius, 19.11.2026), Shorts lernen
        look["stimme"] = spec.get("stimme") or ("klar" if spec.get("laenge") == "lang" else store.next_voice(spec))
        if spec.get("laenge") != "lang":  # Test: starke Soundeffekte auf der Auflösung gegen dezente
            look["effekte"] = spec.get("effekte") or store.next_effects()
            if spec.get("format") != "firma":  # Test: Spannung (Herzschlag + Countdown) gegen normale Shorts
                lay = store.next_layout()
                look["aufbau"] = spec["aufbau"] if spec.get("aufbau") in learn.LAYOUTS else lay
                # Test Tempo: schnelle Schnitte wie in Julius' Vorbild-Reels (nicht zusammen mit Spannung)
                tem = store.next_tempo()
                look["tempo"] = spec["tempo"] if spec.get("tempo") in learn.TEMPOS else (
                    "normal" if look["aufbau"] == "spannung" else tem)
                if look["tempo"] == "schnell" and not spec.get("stimme"):
                    import cartoon
                    look["stimme"] = cartoon.FAST_VOICE   # schnell geschnitten, aber klar gesprochen (Julius, 21.11.2026)
                # Vorbild-Taktiken (Test seit 25.11.2026): Musik-Stil, Übergang, Dranbleiben (Frage oben / Balken), gelernt
                ex = store.next_extras(spec)
                for k in ("musik", "uebergang", "halten", "rhythmus", "kino", "dopamin"):
                    look[k] = spec.get(k) or ex.get(k)
                if spec.get("welt") != "block":
                    look["kino"] = None        # Kino-Look gibt es nur in der 3D-Blockwelt
                if look["tempo"] == "schnell":
                    look["uebergang"] = None   # schnell hat eigene harte Schnitte, der Übergang zählt dort nicht
                    look["rhythmus"] = None    # ... und eigene Zwischenschnitte, der Rhythmus zählt dort nicht
            if learn.abo_ok(spec):  # Test Abo-Aufruf am Ende (gesprochen / nur eingeblendet / ohne)
                mode, line = store.next_abo(spec)
                if spec.get("abo") in learn.ABO_MODES:   # zum Ausprobieren fest im Skript
                    mode = spec["abo"]
                    line = line or learn.abo_lines(spec)[0]
                if mode == "gesprochen" and str(spec.get("ende", "")).lower() == "loop":
                    mode = "eingeblendet"   # ein gesprochener Satz nach dem offenen Schluss würde den Loop zerstören
                look["abo"] = mode
                look["abo_text"] = line if mode != "ohne" else None
    if spec.get("welt") == "block" and store.rundkopf_on(store.config()):
        look["kopf"] = "rund"   # seit 12.12.2026 alle Blockwelt-Videos im Rundkopf-Look (gemalte Welt, Schauspiel)
    # Stimmen-Reihe (19.12.2026): mit ElevenLabs-Schlüssel spricht die zum Kanal gehörende Stimme, das Lernsystem testet sie gegeneinander
    cfgv = store.config()
    if cfgv.get("eleven_key") and stimmen.plugged(cfgv, "haupt") and spec.get("laenge") != "lang":
        pv = store._safe(lambda: stimmen.choose("haupt", spec, learn.feature_scores(store.learnable(store.posted_items()), store.now()), n), None)
        if pv:
            look["stimme_el"] = pv["name"]
            look["_stimme_id"] = pv["voice_id"]
    key = store.config().get("stock_key", "")
    if not key:
        look["hintergrund"] = "animation"
    info = {}
    voice = video_voice(look.get("_stimme_id", ""))
    look.pop("_stimme_id", None)
    with working("sprecher", task=f"Spricht Video #{n}"), working("studio", task=f"Rendert Video #{n}"):
        video, total, timings = build_video({**spec, **look, "voice_speed": agents.voice_speed(ag)},
                                            store.path("out"), voice, stock_key=key, info=info)
    if getattr(voice, "error", None):
        store.log("warn", f"{voice.error}. Dieses Video spricht die eingebaute Stimme.", agent="sprecher")
        if getattr(voice, "name", "") == "ElevenLabs":
            stimme_ausfall(voice.error, "Der Hauptkanal spricht so lange mit der Ersatz-Stimme, die neuen Kanäle warten.")
    if total and total <= videocheck.MAX_SECONDS and spec.get("laenge") != "lang":
        # Video-Prüfung (seit 28.11.2026, Idee aus contentskills): Format, Lautheit, Stille, schwarze/stehende Bilder.
        # Hochgeladen wird trotzdem, das Ergebnis steht am Upload (look["pruefung"]) und in der Zentrale.
        qa = store._safe(lambda: videocheck.check(video, short=True), None)
        if qa:
            look["pruefung"] = {"status": qa["status"], "issues": [i["msg"] for i in qa["issues"]][:4], "lufs": qa.get("lufs")}
            if qa["status"] != "ok":
                store.log("warn" if qa["status"] == "hinweis" else "error",
                          f"{videocheck.summary(qa)} ({spec.get('title', '')})", agent="studio")
            if qa["status"] == "fehler":
                store._safe(lambda: push.alert("qa:" + str(spec.get("slug")), f"Video-Prüfung: Fehler bei „{spec.get('title', '')}“. "
                                         + "; ".join(i["msg"] for i in qa["issues"][:2])), None)
    if look.get("hintergrund") == "clips" and not info.get("stock"):
        look["hintergrund"] = "animation"  # kein Clip gefunden, das Video ist animiert
    if info.get("stock"):  # Pixabay und Pexels bitten um einen Hinweis auf die Quelle
        import stock
        src = stock.CREDIT.get(info["stock"][0].get("provider"), "Pixabay")
        spec = {**spec, "description": spec.get("description", "") + f"\n\nHintergrundvideos: {src}"}
    return {"video": video, "total": total, "timings": [list(t) for t in timings], "look": look, "spec": spec}


def publish(file, spec, video, total, timings, look, slot, manual, done, long, show=False):
    """Thumbnail, Upload, Eintrag in die Liste der Uploads. Die Videodatei wird danach gelöscht.

    show: den Schritt oben in der Zentrale anzeigen (nicht beim Hochladen aus dem Vorrat, während etwas anderes rendert).
    """
    n = len(store.state()["uploads"]) + 1
    if show:
        status["busy"] = f"Baut das Thumbnail: {spec['title']}"
    with working("studio", task=f"Baut das Thumbnail für Video #{n}"):
        thumb_files = make_thumbs(spec)
    if show:
        status["busy"] = f"Lade hoch: {spec['title']}"
    with working("publisher", task=f"Lädt Video #{n} hoch"):
        video_id = yt.upload(store.config(), video, spec)
    thumb = None
    if thumb_files:
        choice = _safe_variant(long)
        thumb = {"set": apply_thumb(video_id, thumb_files, choice[:1])}
        if thumb["set"]:
            look["thumbnail"] = choice  # Lern-Merkmal nur, wenn YouTube das Bild angenommen hat
    marks = [round(s / total, 4) for s, _ in timings]  # Satzanfänge, für die Abschalt-Kurve
    store.mark_posted(file, slot, spec, video_id, marks=marks, duration=round(total, 1), look=look, done=done,
                      thumb=thumb)
    if spec.get("format") == "firma" and spec.get("firma_state"):
        store.write("firma.json", spec["firma_state"])  # Spielstand erst nach dem Upload weiterzählen
    for a in ("planer", "sprecher", "studio", "publisher"):
        store.agent_done(a)
    if not long:
        try:
            store.keep_for_share(video, video_id)  # für TikTok und Instagram, bevor die Datei gelöscht wird
        except OSError as e:
            store.log("warn", f"Kopie für TikTok/Instagram nicht gespeichert: {e}")
        try:
            zusammenschnitt.keep(video, video_id, spec)  # für den Sonntags-Zusammenschnitt (8 Tage, die besten)
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"Kopie für den Zusammenschnitt nicht gespeichert: {e}")
    try:
        os.remove(video)
    except OSError:
        pass
    store.log("ok", f"Gepostet: {spec['title']}" + (" (manuell)" if manual else ""),
              agent="publisher", kind="posted", source="youtube")
    refresh_stats()


def upload_failed(e, slot, done):
    if yt.is_expired(e):
        connection_expired()
        return  # Sendeplatz bleibt offen und wird nach dem Neu-Verbinden nachgeholt
    traceback.print_exc()
    store.agent_done("publisher", error=e)
    store.log("error", f"Upload fehlgeschlagen: {e}", agent="publisher", kind="error")
    if slot:  # nicht endlos wiederholen, der nächste Platz versucht es erneut
        store.mark_slot(slot, done)


upload_lock = threading.Lock()  # fertige Shorts aus dem Vorrat hochladen, auch während gerade etwas rendert


def post_ready(slot, manual=False):
    """Lädt den ältesten fertig gerenderten Short aus dem Vorrat hoch."""
    if not upload_lock.acquire(blocking=False):
        return
    try:
        items = store.ready_items()
        if not items:
            return
        item = items[0]
        file = store.path("queue", item["file"])
        cfg = store.config()
        if cfg["approval"] and item["file"] not in set(store.state()["approved"]):
            # Freigabe zurückgenommen: Video wegwerfen, das Skript wartet wieder normal
            store.drop_ready(item)
            return post_ready_next(slot, manual)
        with working("publisher", task="Prüft die YouTube-Verbindung"):
            yt.check(cfg)
        try:
            publish(file, item["spec"], item["video"], item["total"], item["timings"], item["look"],
                    slot, manual, "done_slots", False)
        except Exception as e:
            if not yt.is_expired(e):
                store.ready_failed(item)  # nach 2 Fehlversuchen wird das Video verworfen und neu gerendert
            raise
        store.drop_ready(item)
    except Exception as e:
        upload_failed(e, slot, "done_slots")
    finally:
        upload_lock.release()


def post_ready_next(slot, manual):
    """Nach einem verworfenen Vorrats-Video: nächstes versuchen (ohne Sperre, die hält schon der Aufrufer)."""
    items = [i for i in store.ready_items()
             if not store.config()["approval"] or i["file"] in set(store.state()["approved"])]
    if not items:
        return
    item = items[0]
    yt.check(store.config())
    publish(store.path("queue", item["file"]), item["spec"], item["video"], item["total"], item["timings"],
            item["look"], slot, manual, "done_slots", False)
    store.drop_ready(item)


def prerender():
    """Rendert den nächsten Short in den Vorrat, wenn der Server gerade frei ist.

    Lange Videos und die Firmen-Folge haben Vorrang: Sind sie dran, wird nicht vorgerendert.
    """
    cfg = store.config()
    ag = agents.settings(cfg)
    if not cfg["refresh_token"] or not ag["publisher"]["on"] or status["busy"]:
        return
    if store.due_long(store.long_per_week(cfg, ag["publisher"])) or store.due_firma(store.firma_hour(cfg)):
        return
    if en.wants_render(cfg):   # englischer Kanal hat keinen fertigen Short: der kommt zuerst dran
        return
    if store.ready_full():
        return
    if relax_waiting.is_set() or not work_lock.acquire(blocking=False):
        return
    try:
        planned = store.planned_queue(ready_only=True, with_ready=False)
        if not planned:
            return
        file, spec = planned[0]
        r = render_short(spec)
        store.add_ready(os.path.basename(file), r)
        store.log("info", f"Fertig gerendert, wartet auf den Sendeplatz: {spec['title']}", agent="studio")
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        store.log("warn", f"Vorrendern fehlgeschlagen: {e}", agent="studio")
        time.sleep(600)  # nicht im Kreis rendern, wenn etwas kaputt ist
    finally:
        work_lock.release()


def ready_worker():
    while True:
        try:
            prerender()
        except Exception:
            traceback.print_exc()
        time.sleep(30)


def make_thumbs(spec):
    """Baut beide Thumbnail-Varianten (thumbnail.py). Ein Fehler hier stoppt nie den Upload."""
    try:
        import thumbnail
        return thumbnail.build(spec, store.path("thumbs", "custom"))
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        store.log("warn", f"Thumbnail nicht erstellt, YouTube nimmt ein Bild aus dem Video: {e}", agent="studio")
        return None


def speak_klar(text):
    """Ein Satz mit der Stimme „klar“ (Intro und Überleitungen im Zusammenschnitt): (samples, rate)."""
    import make_short
    t = tts()
    pitch, speed, _ = make_short.VOICES["klar"]
    x = make_short._repitch(make_short.speak_piper(t, text, "klar", length_scale=speed), pitch)
    return x, t.config.sample_rate


def wochen_thumbs(spec, video_id):
    files = make_thumbs(spec)
    if not files:
        return None
    choice = _safe_variant(True)
    return choice if apply_thumb(video_id, files, choice[:1]) else None


def run_wochenschnitt():
    """Sonntags-Zusammenschnitt: ab 14 Uhr bauen, ab 17 Uhr hochladen (statt des langen Videos um 19 Uhr)."""
    def upload(path, spec):
        yt.check(store.config())
        with working("publisher", task="Lädt den Zusammenschnitt hoch"):
            return yt.upload(store.config(), path, spec)
    with working("studio", task="Baut den Zusammenschnitt der Woche"):
        zusammenschnitt.run(speak=speak_klar, upload=upload, thumbs=wochen_thumbs)
    if zusammenschnitt.load()["status"] == "hochgeladen":
        refresh_stats()


def run_ganze():
    """„Die ganze Geschichte“ am Samstag: ab 6 Uhr rendern (wartet auf den Renderer), ab 19 Uhr hochladen, 5 Ausschnitte."""
    def render(spec):
        relax_waiting.set()   # kein neuer Short fängt an, solange die ganze Geschichte auf den Renderer wartet
        try:
            got = work_lock.acquire(timeout=3 * 3600)
        finally:
            relax_waiting.clear()
        if not got:
            raise RuntimeError("Der Renderer war 3 Stunden belegt")
        try:
            status["busy"] = f"Rendert die ganze Geschichte: {spec.get('thema') or spec['title']}"
            with working("studio", task="Rendert die ganze Geschichte (dauert Stunden)"):
                return render_short(spec)
        finally:
            status["busy"] = ""
            work_lock.release()

    def upload(path, spec):
        yt.check(store.config())
        with working("publisher", task="Lädt die ganze Geschichte hoch"):
            return yt.upload(store.config(), path, spec)

    def thumbs(spec, vid):
        files = make_thumbs(spec)
        return apply_thumb(vid, files, _safe_variant(True)[:1]) if files else None

    ganze.run(render=render, upload=upload, thumbs=thumbs)
    if ganze.load()["status"] == "hochgeladen":
        refresh_stats()


def post_ganze_cut(slot):
    """Ein Ausschnitt aus der ganzen Geschichte auf einem normalen Sendeplatz (1 pro Tag ab 12 Uhr). True: Platz erledigt."""
    def upload(path, spec):
        yt.check(store.config())
        with working("publisher", task="Lädt einen Ausschnitt der ganzen Geschichte hoch"):
            return yt.upload(store.config(), path, spec)
    try:
        return ganze.post_cut(slot, upload)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        store.log("warn", f"Ausschnitt nicht hochgeladen ({e}). Der Platz bleibt beim normalen Short.", agent="publisher")
        return False


def _safe_variant(long):
    try:
        return store.next_thumb(long)
    except Exception:  # noqa: BLE001
        return learn.THUMBS[0]


def apply_thumb(video_id, files, variant):
    """Setzt das Thumbnail auf YouTube. Gibt die Variante zurück, oder None, wenn YouTube es ablehnt."""
    try:
        yt.set_thumbnail(store.config(), video_id, files[variant])
    except Exception as e:  # noqa: BLE001
        print(f"Thumbnail für {video_id} abgelehnt: {e!r}", flush=True)
        if yt.is_limit(e):
            store.set_thumb_status(False, "limit", e)
            store.log("warn", "Thumbnail nicht gesetzt: YouTube-Tageslimit erreicht.", agent="publisher")
        elif yt.thumb_not_allowed(e):
            first = (store.state().get("thumb_status") or {}).get("reason") != "verify"
            store.set_thumb_status(False, "verify", e)
            if first:
                store.log("warn", "Eigene Thumbnails gehen erst, wenn dein Kanal bestätigt ist: youtube.com/verify "
                                  "öffnen und mit Handynummer bestätigen.", agent="publisher")
        else:
            store.set_thumb_status(False, str(e)[:200], e)
            store.log("warn", f"Thumbnail nicht gesetzt: {e}", agent="publisher")
        return None
    store.set_thumb_status(True)
    return variant


def retry_thumbs():
    """Setzt Thumbnails für die letzten Uploads, bei denen YouTube sie noch nicht angenommen hat (z. B. nach der
    Kanal-Bestätigung). Hört beim ersten „nicht erlaubt“ auf, damit nicht 30 Mal derselbe Fehler kommt."""
    import thumbnail
    ups = [u for u in store.state()["uploads"] if u.get("kind") != "clip" and u.get("video_id")]
    todo = [u for u in ups[-store.THUMB_RETRY_MAX:] if not (u.get("thumb") or {}).get("set")]
    done = 0
    for u in reversed(todo):   # neueste zuerst
        spec = store.find_spec(u["slug"])
        if not spec:
            continue
        variant = _safe_variant(bool(u.get("lang")))[:1]
        file = store.thumb_path(u["slug"], variant)
        try:
            if not os.path.exists(file):
                with thumb_lock:
                    thumbnail.build(spec, os.path.dirname(file))
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"Thumbnail nicht erstellt ({u['title']}): {e}", agent="studio")
            continue
        if not apply_thumb(u["video_id"], {variant: file}, variant):
            break
        store.set_upload_thumb(u["video_id"], variant)
        done += 1
    st = store.state().get("thumb_status") or {}
    if done:
        store.log("ok", f"Thumbnails nachgeholt: {done} Videos.", agent="publisher", kind="input")
    elif not st.get("ok"):
        store.log("warn", "Thumbnails nachholen: YouTube lehnt noch ab. " + (st.get("detail") or ""), agent="publisher")


def firma_episode():
    """Firmen-Spiel: baut die Folge des Tages mit der echten Abozahl (Sendezeit: store.due_firma).

    Jeden Abend ist eine andere Firma dran (Autofirma, Burgerladen, Raketenfirma, Spielestudio, siehe firma.THEMES),
    jede mit eigenem Spielstand, damit man an den Aufrufen sieht, welche am besten ankommt.

    Gibt (datei, skript) für die Warteschlange zurück, sonst None. Namen kommen von Abonnenten mit öffentlichen
    Abos und aus Kommentaren mit Wunschjob (siehe firma.py).
    """
    import firma

    cfg = store.config()
    st = store.read("firma.json", {})
    today = store.now().date()
    if st.get("last_day") == today.isoformat():
        return None
    ch = store.read("channel.json", {})
    if not ch.get("id"):
        return None
    comments, subs = [], []
    try:
        comments = yt.recent_comments(cfg, ch["id"])
    except Exception as e:
        store.log("warn", f"Firmen-Spiel: Kommentare nicht geladen ({e})", agent="planer")
    try:
        subs = yt.public_subscribers(cfg)
    except Exception as e:
        store.log("warn", f"Firmen-Spiel: Abonnenten-Namen nicht geladen ({e})", agent="planer")
    for old in glob.glob(store.path("firma", "*.json")):  # alte, nicht gesendete Folge: Zahlen veraltet
        os.remove(old)
    spec, new_state = firma.episode(ch.get("subscribers", 0), st, comments, subs, today=today, own_channel=ch["id"])
    spec["firma_state"] = new_state
    file = store.path("firma", f"0000-{spec['slug']}.json")  # eigener Ordner, nicht in der normalen Warteschlange
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    th = spec["firma_thema"]
    store.log("info", f"Firmen-Spiel ({firma.THEMES[th]['firma']}): Tag {new_state['themen'][th]['tag']} "
              f"mit {new_state['themen'][th]['mitarbeiter']} Mitarbeitern",
              agent="planer")
    return file, spec


def clip_target():
    """Zugang für Clip-Uploads: der eigene Clip-Kanal, wenn verbunden, sonst der Hauptkanal."""
    cfg = store.config()
    return ({**cfg, "refresh_token": cfg["clip_token"]}, True) if cfg["clip_token"] else (cfg, False)


def post_clip(item, slot, manual=False, done="done_slots", busy=True, extra=None):
    """Lädt einen freigegebenen Clip hoch (läuft innerhalb von post_next bzw. mit work_lock).
    busy=False: Clipi-Upload nebenher, die Anzeige „beschäftigt“ des Hauptkanals bleibt unberührt."""
    c, clip = item
    cfg, own = clip_target()
    if busy:
        status["busy"] = f"Lade Clip hoch: {clip['title']}"
    try:
        with working("publisher", task="Prüft die YouTube-Verbindung"):
            yt.check(cfg)
        with working("publisher", task=f"Lädt Clip „{clip['title'][:28]}“ hoch"):
            video_id = yt.upload(cfg, clips.clip_path(c, clip), clips.upload_spec(c, clip))
    except Exception as e:
        if own and yt.is_expired(e):  # nur der Clip-Kanal ist betroffen, der Hauptkanal läuft weiter
            clip_connection_expired()
            raise RuntimeError("Die Verbindung zum Clip-Kanal ist abgelaufen.") from e
        raise
    clips.mark_posted(c["id"], clip["n"], video_id)
    if c.get("program"):  # Content-Rewards-Clip: steht jetzt in der Einreich-Station (Absenden macht Julius selbst)
        try:
            einreichen.ready(c, {**clip, "video_id": video_id})
        except Exception as e:  # noqa: BLE001  (darf den Upload nie scheitern lassen)
            print("Einreich-Station:", repr(e), flush=True)
    record = clips.upload_record(c, clip, slot, video_id)
    if own:
        record["channel"] = "clips"
    record.update(extra or {})
    store.mark_clip_posted(slot, record, done=done)
    store.agent_done("publisher")
    store.log("ok", f"Clip gepostet{' auf dem Clip-Kanal' if own else ''}: {clip['title']}" + (" (manuell)" if manual else ""),
              agent="publisher", kind="posted", source="youtube")
    refresh_stats()


def post_clip_slot(slot, manual=False):
    """Sendeplatz des eigenen Clip-Kanals (Clipi): postet das nächste Video aus der Warteschlange.

    Läuft im eigenen Faden (clipi_worker) mit eigenem Lock, damit Clipi nicht wartet, während der
    Hauptkanal ein Video baut. Tageslimit: Einstellung „Clipi pro Tag“. Content-Rewards-Clips sind nie dabei.
    Ist die Warteschlange leer, bleibt der Platz offen und wird nachgeholt, sobald ein Video da ist."""
    if not clipi_lock.acquire(blocking=False):
        return False
    try:
        cfg = store.config()
        per = agents.settings(cfg)["publisher"]["clipi_per_day"]
        today = store.now().date().isoformat()
        done_today = sum(1 for u in store.state()["uploads"]
                         if u.get("channel") == "clips" and (u.get("posted_at") or "")[:10] == today)
        if done_today >= per and not manual:
            if slot:
                store.mark_slot(slot, "clipi_slots")
            return False
        if not manual and store.clipi_room(cfg, store.state()) <= 0:
            if slot:  # Tagestopf von YouTube (100 pro Projekt) gehört auch dem Hauptkanal, darum hier stoppen
                store.mark_slot(slot, "clipi_slots")
            return False
        ready = clips.ready_clips(auto=True)
        if not ready:
            return False
        store.clipi_posted()
        post_clip(ready[0], slot, done="clipi_slots", busy=False, manual=manual)
        if slot is None:
            store.agent_done("publisher")
        return True
    except Exception as e:
        if slot:
            store.mark_slot(slot, "clipi_slots")
        if yt.is_limit(e):  # YouTube nimmt heute nichts mehr an: morgen weiter, das Video bleibt in der Warteschlange
            until = (store.now() + dt.timedelta(days=1)).replace(hour=9, minute=30, second=0, microsecond=0)
            store.pause_clipi(until)
            store.agent_done("publisher")
            store.log("warn", "YouTube nimmt heute keine weiteren Clipi-Uploads an (Tageslimit des Kanals). "
                      "Es geht morgen um 9:30 Uhr weiter, nichts geht verloren.", agent="publisher", kind="error")
            return False
        traceback.print_exc()
        store.agent_done("publisher", error=e)
        store.log("error", f"Clipi-Upload fehlgeschlagen: {e}", agent="publisher", kind="error")
        return False
    finally:
        clipi_lock.release()


def post_abgabe(slot):
    """Sendeplatz ab Nr. X (Publisher-Einstellung, Standard 11): Clipi lädt statt eines KI-Shorts den
    wertvollsten freigegebenen Content-Rewards-Clip hoch (abgabe.py). Danach steht er in der Einreich-Station,
    absenden macht Julius selbst. True: Platz erledigt. False: der Hauptkanal lädt wie immer."""
    try:
        cfg = store.config()
        item = abgabe.choose(slot, cfg)
    except Exception:  # noqa: BLE001  (darf den Sendeplatz nie blockieren)
        traceback.print_exc()
        return False
    if not item or not clipi_lock.acquire(timeout=300):
        return False
    try:
        c, clip, camp = item
        extra = abgabe.record_extra(cfg, slot)
        post_clip((c, clip), slot, done="done_slots", busy=False, extra=extra)
        store.log("info", f"Platz Nr. {extra['slot_nr']} an Clipi abgegeben: „{clip['title']}“ ({camp.get('title') or 'Kampagne'}). "
                  "Jetzt unter Kampagnen > Einreichen einreichen.", agent="publisher", kind="input")
        return True
    except Exception as e:  # noqa: BLE001
        if yt.is_limit(e):
            until = (store.now() + dt.timedelta(days=1)).replace(hour=9, minute=30, second=0, microsecond=0)
            store.pause_clipi(until)
        traceback.print_exc()
        store.log("warn", f"Platz konnte nicht an Clipi gehen ({e}). Er bleibt beim Hauptkanal.", agent="publisher")
        return False
    finally:
        clipi_lock.release()


def remember_base(host):
    """Merkt sich die Adresse der Zentrale (für Links in Push-Nachrichten), z. B. http://192.168.178.98:8090."""
    if not host or not re.fullmatch(r"[A-Za-z0-9.\-]+(:\d{1,5})?", host) or host.split(":")[0] in ("localhost", "127.0.0.1"):
        return
    base = "http://" + host
    if store.config().get("base_url") != base:
        store.save_config(base_url=base)


def skript_stand():
    """Je Kanal mit eigenen Skripten: {name: (sendet gerade, Anzahl ungesendeter Skripte, Videos am Tag)}."""
    import pixelkoerper
    cfg = store.config()
    pixel = bool(_pixel_token(cfg)) and bool(cfg["relax_on"]) and cfg.get("relax_mode", "pixel") == "pixel"
    return {"den Hauptkanal": (True, len(store._safe(store.planned_queue, []) or []), store.shorts_cap(cfg) or 5),
            cfg.get("en_name") or "Tiny Town Tales": (en.active(cfg), len(store._safe(en.waiting, []) or []), len(en.hours(cfg))),
            **store._safe(_server_skripte, {}), **store._safe(_pc_skripte, {}),
            _qn({**cfg, "relax_mode": "pixel"}): (pixel, store._safe(pixel_vorrat, 0) if pixel else 0,
                                                     len(cfg.get("relax_pixel_hours") or pixelkoerper.HOURS))}


def _server_skripte():
    """Dasselbe für die Kanäle, deren Videos der Server baut (serverbau.py)."""
    import serverbau
    return serverbau.stand()


def _pc_skripte():
    """Und für die Kanäle, deren Videos Julius' PC baut."""
    import durchblick_inbox
    return durchblick_inbox.skript_stand()


def pixel_vorrat():
    """Wie viele Pixelkörper-Skripte noch nicht gesendet sind."""
    import pixelkoerper
    return len(pixelkoerper.pending(u["pixel"] for u in (store.read("relax.json", {}) or {}).get("uploads") or [] if u.get("pixel")))


def relax_faellig(cfg, st):
    """Ist beim dritten Kanal ein Sendeplatz offen? Pixelkörper lässt bei wenig Vorrat Plätze aus (nachschub.strecken)."""
    import entspannung
    import pixelkoerper

    def offen(c):
        return entspannung.is_due({**c, "relax_token": _pixel_token(c)}, st.get("relax_last"), store.now(), st.get("relax_tried"), st.get("relax_today_n"))
    if not offen(cfg) or cfg.get("relax_mode", "pixel") != "pixel":
        return offen(cfg)
    stunden = nachschub.strecken(cfg.get("relax_pixel_hours") or pixelkoerper.HOURS, pixel_vorrat())
    return offen({**cfg, "relax_pixel_hours": stunden})


_guard = {"t": 0.0}


def script_guard(now=None):
    """Skript-Wächter (19.12.2026, seit 22.12. für alle Kanäle mit Skripten): Reicht der Vorrat eines Kanals keine 3 Tage mehr,
    holt die App gleich neue von GitHub und schickt einmal am Tag eine Push-Meldung (17. bis 19.12. fiel deshalb alles aus)."""
    now = now or time.time()
    if now - _guard["t"] < 30 * 60:
        return
    _guard["t"] = now
    knapp = nachschub.knapp(skript_stand())
    if knapp:
        background(sync_scripts)
    for name, n, tage in knapp:
        push.alert(f"skripte:{name}:" + store.now().strftime("%Y-%m-%d" if tage < 7 else "%G-W%V"),   # lange Videos: einmal pro Woche reicht
                   f"Nur noch {n} Skripte für {name}" + (f", das reicht ca. {tage} Tag{'e' if tage != 1 else ''}" if n else "")
                   + ". Neue kommen jeden Morgen von selbst. Kommen morgen keine, sag Claude Bescheid.")


_sicherung_pause = [0.0]


def sicherung_tick():
    """Nächtliche Sicherungskopie. Klappt sie nicht (Platte voll), steht es im Log und der nächste Versuch ist in 3 Stunden."""
    if time.time() < _sicherung_pause[0]:
        return
    try:
        if sicherung.tick():
            store.log("ok", "Sicherungskopie von Einstellungen, Verlauf und Lernstand gemacht", agent="publisher")
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        _sicherung_pause[0] = time.time() + 3 * 3600
        store.log("error", f"Die Sicherungskopie hat nicht geklappt ({type(e).__name__}). Ist die Festplatte voll?", agent="publisher", kind="error")


def push_worker():
    """Eigener Faden: jede Minute Push-Prüfungen, Sofort-Meldungen (max. 1/Std.), Tages- und Wochenbericht."""
    store.LISTENERS.append(push.on_log)
    while True:
        try:
            push.tick()
            script_guard()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        sicherung_tick()
        time.sleep(60)


def anruf_worker():
    """Eigener Faden: ruft auf dem Handy an, wenn ohne Julius nichts weitergeht (anruf.py). Ein zweiter hört zu, was er antwortet."""
    threading.Thread(target=anruf.zuhoeren, daemon=True).start()
    while True:
        pause = 60
        try:
            pause = anruf.tick()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        anruf.warten(pause)


def ki_worker():
    """Eigener Faden: alle 5 Minuten schauen, ob das KI-Team heute schon gearbeitet hat (nur Berichte, keine Änderungen)."""
    while True:
        try:
            ki.tick(store)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        time.sleep(300)


def mia_worker():
    """Eigener Faden: jede Minute Mia-PC und Twitch prüfen (Sendezeit mitzählen, Push wenn Mia ausfällt)."""
    while True:
        try:
            if store.config().get("mia_on") and (mia.settings()["host"] or mia.settings()["twitch"]):
                mia.refresh()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        time.sleep(mia.EVERY)


def clipi_worker():
    """Eigener Faden für Clipi: schaut jede Minute, ob ein Clipi-Platz dran ist."""
    while True:
        try:
            cfg = store.config()
            ag = agents.settings(cfg)
            if cfg["clip_token"] and ag["publisher"]["on"]:
                slot = store.due_clipi(ag["publisher"]["clipi_per_day"])
                if slot:
                    post_clip_slot(slot)
        except Exception:
            traceback.print_exc()
        time.sleep(60)


def post_clip_now(cid, n):
    """„Jetzt posten“ für einen einzelnen Clip aus der Freigabe-Station."""
    if not work_lock.acquire(blocking=False):
        return
    try:
        c = clips.load(cid)
        clip = next(x for x in c["clips"] if x["n"] == n)
        if clip["status"] == "neu":
            clips.set_clip(cid, n, "approve")
            clip["status"] = "freigegeben"
        post_clip((c, clip), None, manual=True)
    except Exception as e:
        if yt.is_expired(e):
            connection_expired()
            return
        traceback.print_exc()
        store.agent_done("publisher", error=e)
        store.log("error", f"Clip-Upload fehlgeschlagen: {e}", agent="publisher", kind="error")
    finally:
        status["busy"] = ""
        work_lock.release()


# --- Video-Clipper -----------------------------------------------------------------

_clip_wake = threading.Event()


def clip_worker():
    """Eigener Faden: holt Videos aus dem Eingangsordner und schneidet bestätigte Kampagnen, eine nach der anderen."""
    while True:
        try:
            ag = agents.settings(store.config())["clipper"]
            if ag["on"]:
                clips.scan_inbox(auto_start=ag["auto_start"])
            job = clips.next_job()
            if job:
                run_clip_job(job["id"], ag)
                continue
        except Exception:
            traceback.print_exc()
        _clip_wake.wait(20)
        _clip_wake.clear()


def run_clip_job(cid, settings):
    start_work("clipper", task="Startet")
    try:
        c = clips.process(cid, settings, task=lambda text: set_task("clipper", text))
        n = len(c["clips"])
        store.agent_done("clipper")
        wait = ", er wartet auf deine Freigabe." if n == 1 else ", sie warten auf deine Freigabe."
        store.log("ok", f"{n} Clip{'s' if n != 1 else ''} aus „{c['name']}“ fertig"
                  + (" und in der Clipi-Warteschlange." if clips.is_clipi(c) else wait if settings["freigabe"] else " und freigegeben."),
                  agent="clipper", kind="clips", source="clipper")
    except Exception as e:
        traceback.print_exc()
        store.agent_done("clipper", error=e)
        store.log("error", f"Clipping fehlgeschlagen: {e}", agent="clipper", kind="error")
    finally:
        stop_work("clipper")


def webhook_video(h):
    """POST /webhook/video: neues Video für eine Kampagne (geschützt mit dem Webhook-Schlüssel)."""
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(h.path).query)
    token = h.headers.get("X-Webhook-Token") or q.get("token", [""])[0]
    expected = store.config().get("webhook_token") or ""
    if not expected or not secrets.compare_digest(token.encode(), expected.encode()):
        return h.send(401, {"error": "Falscher oder fehlender Schlüssel (X-Webhook-Token)."})
    try:
        length = int(h.headers.get("Content-Length") or 0)
    except ValueError:
        length = 0
    one = lambda k, d="": q.get(k, [d])[0]
    try:
        if (h.headers.get("Content-Type") or "").startswith("application/json"):
            if length > 100_000:
                return h.send(413, {"error": "Zu groß."})
            data = json.loads(h.rfile.read(length) or b"{}")
            rights, credit, name = bool(data.get("rights")), str(data.get("credit") or ""), data.get("name")
            if data.get("file"):
                path = os.path.join(clips.inbox_dir(), os.path.basename(str(data["file"])))
                if not os.path.isfile(path):
                    return h.send(404, {"error": "Datei nicht im Eingangsordner gefunden."})
                c = clips.add_file(path, "webhook", rights, credit, name)
            elif data.get("url"):
                url = str(data["url"])
                clips.check_url(url)
                background(_download, url, rights, credit, name)
                return h.send(202, {"ok": True, "text": "Video wird geladen, die Kampagne erscheint gleich."})
            else:
                return h.send(400, {"error": "Bitte url, file oder die Videodatei selbst schicken."})
        else:
            filename = one("filename") or h.headers.get("X-Filename") or "video.mp4"
            c = clips.add_stream(h.rfile, length, filename, "webhook", one("rights") in ("1", "true", "ja"),
                                 one("credit"), one("name") or None)
    except ValueError as e:
        return h.send(400, {"error": str(e)})
    _clip_wake.set()
    h.send(200, {"ok": True, "campaign": c["id"], "status": c["status"],
                 "text": "Wird geschnitten." if c["status"] == "wartet" else "Bitte im Bereich Kampagnen die Rechte bestätigen."})


def _download(url, rights, credit, name, source="webhook", program=None):
    try:
        with working("clipper", task="Lädt das Video vom Link"):
            c = clips.add_url(url, rights, credit, name, source)
        if program:
            c = clips.update(c["id"], lambda k: k.__setitem__("program", program))
        store.log("info", f"Video vom Link geladen: {c['name']}", agent="clipper", kind="input")
        _clip_wake.set()
    except Exception as e:
        store.log("error", f"Video vom Link konnte nicht geladen werden: {e}", agent="clipper", kind="error")


_last_refresh = [0.0]


binge_lock = threading.Lock()


def run_binge():
    """Frage-Kommentar unter neuen Uploads und Geschichten-Playlist pflegen (binge.py). Läuft im eigenen Faden."""
    if not binge_lock.acquire(blocking=False):
        return
    try:
        cfg = store.config()
        if not cfg["refresh_token"]:
            return
        with store.LOCK:
            d = binge.load()
            if not store.read(binge.FILE, {}).get("since"):
                binge.save(d)   # Startzeit merken: nur Uploads ab jetzt bekommen eine Frage
        uploads = store.state()["uploads"]
        specs = binge.posted_specs()
        if d["settings"]["fragen"]:
            binge_questions(cfg, d, uploads, specs)
        if d["settings"]["playlist"]:
            binge_playlist(cfg, uploads, specs)
    except Exception as e:
        if not yt.is_expired(e):
            traceback.print_exc()
    finally:
        binge_lock.release()


def binge_questions(cfg, d, uploads, specs):
    todo = binge.pending_questions(d, uploads, specs)
    if not todo:
        return
    if not (cfg.get("analytics_token") and "youtube.force-ssl" in cfg.get("analytics_scopes", "")):
        with store.LOCK:
            d = binge.load()
            d["status"]["fragen_error"] = ("Für den Frage-Kommentar im Reiter Zuschauer einmal neu verbinden "
                                           "(Google fragt nach dem Recht, Kommentare zu schreiben).")
            binge.save(d)
        return
    client = yt.reply_client(cfg)
    for i, (u, spec) in enumerate(todo):
        with store.LOCK:
            d = binge.load()
            text = binge.question(spec, learn.video_type(spec), d["step"], playlist=bool(d["playlist"].get("id")))
        try:
            cid = yt.post_comment(client, u["video_id"], text)
        except Exception as e:
            reason, msg = comments.error_text(e)
            with store.LOCK:
                d = binge.load()
                if reason in ("aus", "text"):   # Kommentare aus oder Text abgelehnt: nicht nochmal versuchen
                    d["asked"][u["video_id"]] = {"id": None, "text": text, "title": u.get("title", ""), "skip": msg,
                                                 "at": store.now().isoformat(timespec="seconds")}
                else:
                    d["status"]["fragen_error"] = msg
                binge.save(d)
            if reason not in ("aus", "text"):
                store.log("warn", "Frage-Kommentar: " + msg, kind="comments")
                return
            continue
        with store.LOCK:
            d = binge.load()
            d["asked"][u["video_id"]] = {"id": cid, "text": text, "title": u.get("title", ""),
                                         "video_id": u["video_id"], "at": store.now().isoformat(timespec="seconds")}
            if not clean_own(spec):
                d["step"] += 1
            d["status"].pop("fragen_error", None)
            binge.save(d)
        store.log("ok", f"Frage unter „{u.get('title', '')}“ geschrieben.", kind="comments")
        if i + 1 < len(todo):
            time.sleep(random.uniform(15, 40))


def clean_own(spec):
    return bool(binge.clean_question(spec.get("frage")))


def binge_playlist(cfg, uploads, specs):
    ids = binge.story_ids(uploads, specs)
    with store.LOCK:
        pl = binge.load()["playlist"]
    if not ids and not pl.get("id"):
        return   # noch keine Geschichte online: keine leere Playlist anlegen
    pid = pl.get("id")
    if pid and not pl.get("checked") == store.now().date().isoformat():
        if not yt.playlist_exists(cfg, pid):   # von Hand gelöscht: neu anlegen
            pid = None
        _binge_pl(checked=store.now().date().isoformat())
    if not pid:
        pid = yt.create_playlist(cfg, binge.PLAYLIST_TITLE, binge.PLAYLIST_DESC)
        _binge_pl(id=pid, items={}, section=None, ordered_at=None)
        store.log("ok", "Playlist „" + binge.PLAYLIST_TITLE + "“ angelegt.", kind="posted")
    with store.LOCK:
        pl = binge.load()["playlist"]
    if not pl.get("section") and not pl.get("section_error"):
        try:
            _binge_pl(section=yt.add_channel_section(cfg, pid))
        except Exception as e:   # z. B. schon 12 Abschnitte: Playlist gibt es trotzdem
            _binge_pl(section_error=str(e)[:200])
    items = dict(pl.get("items", {}))
    added = 0
    for vid in ids:
        if vid in items or added >= binge.MAX_ADD_PER_RUN:
            continue
        try:
            items[vid] = yt.playlist_add(cfg, pid, vid)
        except Exception as e:
            if "videoNotFound" in str(e) or "notFound" in str(e):
                items[vid] = None   # Video gelöscht: überspringen
                continue
            raise
        added += 1
        _binge_pl(items=items)
    today = store.now().date().isoformat()
    if pl.get("ordered_at") != today and len([v for v in items.values() if v]) > 1:
        views = store.read("stats.json", {"videos": {}})["videos"]
        live = yt.playlist_items(cfg, pid)   # echte Reihenfolge (Julius kann die Playlist von Hand ändern)
        order = binge.wanted_order([v for v in live if v in ids], {k: (views.get(k) or {}).get("views", 0) for k in ids})
        current = list(live)
        for pos, vid in enumerate(order[:binge.TOP_ORDER]):
            if pos < len(current) and current[pos] == vid:
                continue
            yt.playlist_move(cfg, pid, live[vid], vid, pos)
            current.remove(vid)
            current.insert(pos, vid)
        _binge_pl(items={**items, **live}, ordered_at=today)


def _binge_pl(**changes):
    with store.LOCK:
        d = binge.load()
        d["playlist"].update(changes)
        binge.save(d)


def refresh_xk_channels(cfg):
    """Name, Abos und Aufrufe der Kanäle aus „Kanal hinzufügen“ neu holen (vorher blieb der Stand vom Verbinden stehen)."""
    for xid, x in store.xk_state().items():
        token = (cfg.get("xk") or {}).get(xid, {}).get("token")
        if not token:
            continue
        try:
            store.write(f"xkchannel_{xid}.json", yt.channel({**cfg, "refresh_token": token}))
        except Exception as e:  # noqa: BLE001 - ein Kanal darf die anderen nicht aufhalten
            print(f"Kanalzahlen {xid}: {e}")


def refresh_stats():
    cfg = store.config()
    if not cfg["refresh_token"]:
        return
    _last_refresh[0] = time.time()
    try:
        with working("analyst", task="Holt Aufrufe und Likes"):
            ch = yt.channel(cfg)
            store.write("channel.json", ch)
            ups = store.state()["uploads"]
            ids = [u["video_id"] for u in ups]
            videos = yt.video_stats(cfg, ids) if ids else {}
        store.write("stats.json", {"updated_at": store.now().isoformat(timespec="seconds"), "videos": videos})
        own = {u["video_id"] for u in ups if u.get("channel") == "clips"}  # Clip-Kanal zählt nicht zum Hauptkanal
        import gewinner
        for key, text in gewinner.nur_neue(gewinner.tiktok(ch.get("title") or "60 Sekunden Wissen", [
                {"id": u["video_id"], "titel": u.get("title") or "", "aufrufe": videos[u["video_id"]]["views"]} for u in ups
                if u["video_id"] in videos and u.get("kind") != "clip" and u["video_id"] not in own])):
            push.alert(key, text, tag="chart_with_upwards_trend")
            store.log("ok", text, agent="analyst")
        cch = None
        if cfg["clip_token"]:
            try:
                cch = yt.channel({**cfg, "refresh_token": cfg["clip_token"]})
                store.write("clipchannel.json", cch)
            except Exception as e:
                if yt.is_expired(e):
                    clip_connection_expired()
        if cfg["relax_token"]:
            try:
                store.write("relaxchannel.json", yt.channel({**cfg, "refresh_token": cfg["relax_token"]}))
                relax_refresh_stats(cfg)
            except Exception as e:
                if yt.is_expired(e):
                    relax_connection_expired()
        if cfg.get("pxen_token"):   # Pixel Body: Abos und Aufrufe für die Startseite (17.12.2026)
            try:
                store.write("pxenchannel.json", yt.channel({**cfg, "refresh_token": cfg["pxen_token"]}))
                if not cfg["relax_token"] and _pixel_token(cfg):
                    relax_refresh_stats(cfg)
            except Exception:  # noqa: BLE001
                pass
        refresh_xk_channels(cfg)
        others = {k: store.read(f, None) for k, f, tok in (("wissen", "relaxchannel.json", "relax_token"), ("pxen", "pxenchannel.json", "pxen_token"),
                                                        ("en", "enchannel.json", "en_token")) if cfg.get(tok)}
        store.record_history(sum(v["views"] for k, v in videos.items() if k not in own), ch.get("subscribers", 0), clip=cch, chans=others)
        store.agent_done("analyst")
    except Exception as e:
        store.agent_done("analyst", error=e)
        if yt.is_expired(e):
            return connection_expired()
        store.log("error", f"Statistiken konnten nicht geladen werden: {e}", agent="analyst", kind="error")


def refresh_analytics():
    """Holt von YouTube Analytics, wie lange Zuschauer dranbleiben (Ø angesehen und Kurve je Video).

    YouTube liefert diese Daten mit 1 bis 3 Tagen Verzögerung. Kurven werden je Video höchstens
    alle 12 Stunden neu geholt, damit es schnell bleibt.
    """
    cfg = store.config()
    if not cfg["analytics_token"]:
        return
    data = store.read("analytics.json", {"videos": {}})
    videos = data.get("videos", {})
    uploads = store.state()["uploads"]
    today = store.now().date()
    start = min([u["posted_at"][:10] for u in uploads] or [str(today - dt.timedelta(days=28))])
    start_work("zuschauer", task="Holt Zuschauer-Daten")
    try:
        summary = yt.analytics_summary(cfg, start, str(today))
        fetched = 0
        for u in reversed(uploads):  # neueste zuerst
            vid, age_h = u["video_id"], (store.now() - dt.datetime.fromisoformat(u["posted_at"])).total_seconds() / 3600
            entry = {**videos.get(vid, {}), **summary.get(vid, {})}
            stale = time.time() - entry.get("curve_ts", 0) > 12 * 3600
            if age_h >= 24 and stale and fetched < 30:
                curve = yt.retention_curve(cfg, vid, u["posted_at"][:10], str(today))
                fetched += 1
                if curve:
                    entry["curve"] = [[r, w] for i, (r, w) in enumerate(curve) if i % 2 == 1 or len(curve) <= 50]
                entry["curve_ts"] = time.time()
            if entry:
                videos[vid] = entry
        store.write("analytics.json", {"updated_at": store.now().isoformat(timespec="seconds"),
                                       "videos": videos, "error": None})
        store.agent_done("zuschauer")
    except Exception as e:
        text = str(e)
        if yt.is_expired(e):
            store.save_config(analytics_token="", analytics_scopes="")
            error = "Der Zugang für die Zuschauer-Daten ist abgelaufen. Bitte im Reiter Kanal neu verbinden."
        elif "accessNotConfigured" in text or "has not been used" in text or "is disabled" in text:
            error = "Die YouTube Analytics API ist im Google-Projekt noch nicht aktiviert."
        else:
            error = f"Zuschauer-Daten konnten nicht geladen werden: {text[:200]}"
        store.write("analytics.json", {**data, "error": error})
        store.agent_done("zuschauer", error=error)
        store.log("error", error, agent="zuschauer", kind="error")
    finally:
        stop_work("zuschauer")


comments_lock = threading.Lock()


def comments_reset_access():
    """Nach neuem Verbinden: alte Zugangs-Fehler vergessen, damit die Kommentar-Antworten neu prüfen."""
    with store.LOCK:
        d = comments.load()
        d["status"] = {k: v for k, v in d["status"].items() if k not in ("reason", "error", "channel_ok")}
        comments.save(d)


def check_comments(force=False):
    """Liest neue Kommentare und antwortet auf die einfachen (siehe comments.py). Läuft im eigenen Faden."""
    if not comments_lock.acquire(blocking=False):
        return
    try:
        cfg = store.config()
        d = comments.load()
        if not force and not comments.due(d):
            return
        acc = comments.access(cfg)
        ch = store.read("channel.json", None) or {}
        with store.LOCK:
            d = comments.load()
            d["status"]["checked_at"] = store.now().isoformat(timespec="seconds")
            if acc != "ok" or not ch.get("id"):
                d["status"].update(reason=acc if acc != "ok" else "kanal_fehlt", error=None)
                return comments.save(d)
            comments.save(d)
        client = yt.reply_client(cfg)
        if d["status"].get("channel_ok") != ch["id"]:
            mine = yt.my_channel_id(client)
            if mine != ch["id"]:
                with store.LOCK:
                    d = comments.load()
                    d["status"].update(reason="kanal", error="Der Zugang gehört zu einem anderen Kanal. Bitte im "
                                       "Reiter Zuschauer neu verbinden und dabei den Kanal „" + ch.get("title", "") + "“ wählen.")
                    return comments.save(d)
        threads = yt.comment_threads(client, ch["id"], ch["id"])
        with store.LOCK:
            d = comments.load()
            d["status"].update(channel_ok=ch["id"], reason=None, error=None)
            send = comments.process(threads, d, ch["id"], comments.videos())
            comments.save(d)
        for i, (entry, text) in enumerate(send):
            if i:
                time.sleep(random.uniform(20, 60))  # nicht alles in derselben Sekunde
            try:
                yt.reply(client, entry["id"], text)
            except Exception as e:
                reason, msg = comments.error_text(e)
                with store.LOCK:
                    d = comments.load()
                    if reason in ("aus", "text"):
                        d["seen"][entry["id"]] = store.now().isoformat(timespec="seconds")
                        comments.save(d)
                        continue
                    d["status"].update(reason=reason, error=msg)
                    if reason == "quota":
                        tomorrow = (store.now() + dt.timedelta(days=1)).replace(hour=comments.HOURS[0], minute=5)
                        d["status"]["pause_until"] = tomorrow.isoformat(timespec="seconds")
                    d["seen"].pop(entry["id"], None)   # später noch einmal versuchen
                    comments.save(d)
                store.log("error", msg, kind="error")
                break
            with store.LOCK:
                d = comments.load()
                comments.record_sent(d, entry, text)
                comments.save(d)
        if send:
            store.log("ok", f"Auf {len(send)} Kommentar{'e' if len(send) != 1 else ''} geantwortet.", kind="comments")
    except Exception as e:
        if yt.is_expired(e):
            store.save_config(analytics_token="", analytics_scopes="")
        reason, msg = comments.error_text(e)
        with store.LOCK:
            d = comments.load()
            d["status"].update(reason=reason, error=msg)
            comments.save(d)
        traceback.print_exc()
    finally:
        comments_lock.release()


def clip_connection_expired():
    store.save_config(clip_token="", clip_expired=True)
    status["connect_clip"] = {"status": "idle"}
    store.log("warn", "Die Verbindung zum Clip-Kanal ist abgelaufen. Bitte im Reiter Kanäle neu verbinden.")


def connect_clip_channel():
    cfg = store.config()
    try:
        code = yt.device_start(cfg["client_id"])
        status["connect_clip"] = {"status": "code", "user_code": code["user_code"],
                                  "verification_url": code.get("verification_url", "https://www.google.com/device"),
                                  "expires_at": code["expires_at"]}
        token = yt.device_wait(cfg["client_id"], cfg["client_secret"], code)
        ch = yt.channel({**cfg, "refresh_token": token})
        main = store.read("channel.json", {}) or {}
        if main.get("id") and ch["id"] == main["id"]:
            raise RuntimeError("Das ist derselbe Kanal wie dein Hauptkanal. Wähle bei Google den anderen Kanal aus.")
        store.write("clipchannel.json", ch)
        store.save_config(clip_token=token, clip_expired=False)
        status["connect_clip"] = {"status": "verbunden"}
        store.log("ok", f"Clip-Kanal verbunden: {ch.get('title', 'YouTube')}. Clips gehen ab jetzt dorthin.")
    except Exception as e:
        status["connect_clip"] = {"status": "fehler", "message": str(e)}
        store.log("error", f"Clip-Kanal-Verbindung fehlgeschlagen: {e}")


def relax_connection_expired():
    store.save_config(relax_token="", relax_expired=True)
    status["connect_relax"] = {"status": "idle"}
    store.log("warn", "Die Verbindung zum Entspannungskanal ist abgelaufen. Bitte im Reiter Kanäle neu verbinden.")


def connect_relax_channel():
    cfg = store.config()
    try:
        code = yt.device_start(cfg["client_id"])
        status["connect_relax"] = {"status": "code", "user_code": code["user_code"],
                                   "verification_url": code.get("verification_url", "https://www.google.com/device"),
                                   "expires_at": code["expires_at"]}
        token = yt.device_wait(cfg["client_id"], cfg["client_secret"], code)
        ch = yt.channel({**cfg, "refresh_token": token})
        others = [(store.read("channel.json", {}) or {}).get("id"), (store.read("clipchannel.json", {}) or {}).get("id")]
        if ch["id"] in [o for o in others if o]:
            raise RuntimeError("Das ist ein Kanal, der schon verbunden ist. Wähle bei Google den neuen Entspannungskanal aus.")
        store.write("relaxchannel.json", ch)
        store.save_config(relax_token=token, relax_expired=False)
        status["connect_relax"] = {"status": "verbunden"}
        store.log("ok", f"Entspannungskanal verbunden: {ch.get('title', 'YouTube')}. Ab jetzt kommt dort täglich ein langes Video.")
        relax_apply_branding()
    except Exception as e:
        status["connect_relax"] = {"status": "fehler", "message": str(e)}
        store.log("error", f"Entspannungskanal-Verbindung fehlgeschlagen: {e}")


def en_connection_expired():
    store.save_config(en_token="", en_expired=True)
    status["connect_en"] = {"status": "idle"}
    store.log("warn", "Die Verbindung zum englischen Kanal ist abgelaufen. Bitte unter Kanäle > Englisch neu verbinden.")


def connect_en_channel():
    cfg = store.config()
    try:
        code = yt.device_start(cfg["client_id"])
        status["connect_en"] = {"status": "code", "user_code": code["user_code"],
                                "verification_url": code.get("verification_url", "https://www.google.com/device"),
                                "expires_at": code["expires_at"]}
        token = yt.device_wait(cfg["client_id"], cfg["client_secret"], code)
        ch = yt.channel({**cfg, "refresh_token": token})
        others = [(store.read(f, {}) or {}).get("id") for f in ("channel.json", "clipchannel.json", "relaxchannel.json")]
        if ch["id"] in [o for o in others if o]:
            raise RuntimeError("Das ist ein Kanal, der schon verbunden ist. Wähle bei Google den neuen englischen Kanal aus.")
        store.write("enchannel.json", ch)
        store.save_config(en_token=token, en_expired=False)
        status["connect_en"] = {"status": "verbunden"}
        store.log("ok", f"Englischer Kanal verbunden: {ch.get('title', 'YouTube')}. Ab jetzt kommen dort 2 Shorts am Tag.")
    except Exception as e:
        status["connect_en"] = {"status": "fehler", "message": str(e)}
        store.log("error", f"Verbindung zum englischen Kanal fehlgeschlagen: {e}")


def en_cfg():
    cfg = store.config()
    return {**cfg, "refresh_token": cfg["en_token"], "privacy": "public"}


def render_en(name, spec):
    """Rendert ein englisches Skript (englische Stimme und Untertitel, eigener Lernmodus) in den EN-Vorrat."""
    from make_short import build_video
    ag = agents.settings(store.config())
    look = en.choose_look(spec)
    vid = look.pop("_stimme_id", "")
    with working("sprecher", task="Spricht ein Video für den englischen Kanal"), \
            working("studio", task="Rendert ein Video für den englischen Kanal"):
        video, total, timings = build_video({**spec, **look, "voice_speed": agents.voice_speed(ag)},
                                            store.path("out-en"), video_voice(vid, "en") if vid else tts())
    d = en.load()
    d["ready"] = {"name": name, "slug": spec.get("slug"), "title": spec["title"], "video": video, "total": total, "look": look,
                  "timings": [list(t) for t in timings]}
    d["error"] = None
    en.save(d)
    store.log("info", f"Englischer Short fertig gerendert: {spec['title']}", agent="studio")


def upload_en(slot):
    """Lädt den fertigen englischen Short auf den EN-Kanal (eigener Token), mit eigenem Thumbnail."""
    d = en.load()
    r = d.get("ready") or {}
    spec = next((s for n, s in en.scripts() if n == r.get("name")), None)
    if not spec or not os.path.exists(r.get("video") or ""):
        d["ready"] = None
        en.save(d)
        return
    cfg = en_cfg()
    up = en.upload_spec(spec)
    with working("publisher", task="Lädt auf den englischen Kanal hoch"):
        video_id = yt.upload(cfg, r["video"], up)
    thumb = None
    try:
        files = make_thumbs(spec)
        if files:
            import thumbnail
            want = (r.get("look") or {}).get("thumbnail")   # vom EN-Lernsystem gewählt, zählt nur, wenn YouTube es annimmt
            letter = "AB"[thumbnail.VARIANTS.index(want)] if want in thumbnail.VARIANTS else "A"
            yt.set_thumbnail(cfg, video_id, files[letter])
            thumb = letter
    except Exception as e:  # noqa: BLE001  ohne eigenes Bild nimmt YouTube eins aus dem Video
        print("EN-Thumbnail:", repr(e), flush=True)
    en.record(r["name"], spec, video_id, slot, r["look"], round(r["total"], 1), thumb)
    try:
        os.remove(r["video"])
    except OSError:
        pass
    store.log("ok", f"Gepostet (Englisch): {spec['title']}", agent="publisher", kind="posted", source="youtube")


def en_refresh_stats(cfg):
    ids = [u["video_id"] for u in en.load()["uploads"] if u.get("video_id")]
    if ids:
        en.set_stats(yt.video_stats({**cfg, "refresh_token": cfg["en_token"]}, ids))


def en_step():
    """Ein Durchgang des EN-Kanals: vorrendern, wenn nichts bereit ist; hochladen, wenn ein Platz offen ist."""
    cfg = store.config()
    if not en.active(cfg) or not cfg.get("client_id"):
        return
    d = en.load()
    slot = en.due_slot(cfg, d=d)
    import durchblick_inbox as di
    if slot and di.ersatz_heute("stadt"):      # heute kommt dort schon ein Video vom PC, 1 am Tag reicht
        en.mark_done(slot)
        slot = None
    if d.get("ready") and slot:
        try:
            upload_en(slot)
        except Exception as e:  # noqa: BLE001
            if yt.is_expired(e):
                en_connection_expired()
                return
            traceback.print_exc()
            store.log("error", f"Upload fehlgeschlagen (englischer Kanal): {e}", agent="publisher", kind="error")
            en.mark_done(slot)
        return
    if slot and not d.get("ready") and not en.next_script(d):
        en.mark_done(slot)
        store.log("warn", "Englischer Kanal: kein neues Skript in seed-en/. Platz ausgelassen.", agent="publisher")
        return
    nxt = None if d.get("ready") else en.next_script(d)
    if nxt:
        import make_short
        if make_short.voice_model(en.VOICE) is None:   # sonst läse die deutsche Stimme englischen Text vor
            if d.get("error") != en.NO_VOICE:
                d["error"] = en.NO_VOICE
                en.save(d)
                store.log("warn", en.NO_VOICE, agent="studio")
            return
    if nxt and not relax_waiting.is_set() and work_lock.acquire(blocking=False):
        try:
            render_en(*nxt)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            d = en.load()
            d["failed"] = (d.get("failed") or []) + [nxt[0]]
            d["error"] = f"„{nxt[1].get('title')}“ ließ sich nicht rendern: {e}"[:300]
            en.save(d)
            store.log("warn", f"Englischer Short nicht gerendert: {e}", agent="studio")
        finally:
            work_lock.release()


def en_apply_branding():
    """Setzt Banner, Wasserzeichen, Beschreibung und Stichwörter auf dem englischen Kanal (Name und Profilbild nur von Hand in YouTube Studio)."""
    import en_brand
    cfg = store.config()
    if not cfg.get("en_token"):
        return False
    name = cfg.get("en_name") or en_brand.NAME
    try:
        files = en_brand.branding(store.path("en-brand"), name)
        c = en_cfg()
        yt.set_branding(c, files["en-banner.jpg"], en_brand.description(name), en_brand.KEYWORDS, language="en", country="US")
        try:
            yt.set_watermark(c, files["en-wasserzeichen.png"])
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"Englischer Kanal: Wasserzeichen nicht gesetzt: {e}")
        d = en.load()
        d["branded"] = {"name": name, "at": store.now().isoformat(timespec="seconds")}
        en.save(d)
        store.log("ok", f"Englischer Kanal: Banner, Wasserzeichen und Beschreibung gesetzt ({name}).")
        return True
    except Exception as e:  # noqa: BLE001
        store.log("warn", f"Englischer Kanal: Auftritt nicht gesetzt: {e}")
        return False


def pc_upload(kanal, spec, path):
    """Ein Video vom PC auf den passenden Kanal laden (durchblick_inbox.KANAELE). Abgelaufener Zugang: Kanal als getrennt merken."""
    import durchblick_inbox as di
    cfg = di.zugang(kanal)
    if not cfg:
        raise RuntimeError("Kein YouTube-Kanal verbunden.")
    try:
        video_id = yt.upload(cfg, path, spec)
    except Exception as e:
        if yt.is_expired(e):
            if cfg["refresh_token"] == store.config().get("en_token"):
                en_connection_expired()
            elif cfg["refresh_token"] == store.config().get("refresh_token"):
                connection_expired()
            else:
                store.xk_set(kanal, token="", expired=True)
            store.log("error", f"{di.KANAELE[kanal]['name']}: Der Zugang ist abgelaufen. Im Baukasten auf Kanal hinzufügen tippen und neu verbinden.",
                      agent="publisher", kind="error")
        raise
    bild = os.path.splitext(path)[0] + ".jpg"
    if os.path.exists(bild):      # das Video ist schon online: ein Fehler beim Vorschaubild darf keinen zweiten Upload auslösen
        try:
            yt.set_thumbnail(cfg, video_id, bild)
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"{di.KANAELE[kanal]['name']}: Vorschaubild nicht gesetzt. " + ("Bitte den Kanal einmal auf youtube.com/verify mit dem Telefon bestätigen." if yt.thumb_not_allowed(e) else str(e)[:150]),
                      agent="publisher")
    return video_id


PC_AUFTRITT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "pc-kanaele")


@functools.lru_cache(maxsize=32)
def profil_klein(kanal):
    """Unser Profilbild eines Kanals als kleines PNG (YouTube zeigt das alte, bis Julius es in YouTube Studio tauscht)."""
    pfad = ablauf.profil_pfad(kanal)
    if not pfad:
        return b""
    from PIL import Image
    aus = io.BytesIO()
    with Image.open(pfad) as im:
        im.convert("RGB").resize((160, 160), Image.LANCZOS).save(aus, "PNG", optimize=True)
    return aus.getvalue()


def pc_auftritt():
    """Banner, Wasserzeichen und Kanaltext für PC-Kanäle mit „auftritt“, je verbundenem Kanal einmal (bei Fehler einmal am Tag neu).
    Name und Profilbild gehen nur von Hand in YouTube Studio."""
    import durchblick_inbox as di
    for kanal, k in di.KANAELE.items():
        x = (store.config().get("xk") or {}).get(kanal) or {}
        ordner = os.path.join(PC_AUFTRITT, kanal)
        if not k.get("auftritt") or not x.get("token") or x.get("auftritt") == k["auftritt"] or time.time() - (x.get("auftritt_versuch") or 0) < 86400:
            continue
        store.xk_set(kanal, auftritt_versuch=time.time())
        try:
            with open(os.path.join(ordner, "text.json"), encoding="utf-8") as fh:
                text = json.load(fh)
            cfg = di.zugang(kanal)
            yt.set_branding(cfg, os.path.join(ordner, "banner.jpg"), text["beschreibung"], text["stichwoerter"],
                            **({"language": "de", "country": "DE"} if k.get("sprache") == "de" else {"language": "en", "country": "US"}))
            store.xk_set(kanal, auftritt=k["auftritt"])
            store.log("ok", f"{k['name']}: Banner und Kanaltext gesetzt. Name „{k['auftritt']}“ und Profilbild bitte selbst in YouTube Studio ändern.")
            yt.set_watermark(cfg, os.path.join(ordner, "wasserzeichen.png"))
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"{k['name']}: Auftritt nicht ganz gesetzt: {e}")


def alte_videos_privat():
    """Umgebauter Kanal mit „alt_privat“ (Julius 23.12.2026: alte Pixelkörper-Videos auf privat, nichts löschen): stellt alles, was vor dem Umbau
    hochgeladen wurde, einmal auf privat, höchstens 30 am Tag (YouTube-Tageslimit). Nur auf genau dem Kanal, dessen ID in KANAELE steht oder beim
    Umbau gemerkt wurde (Pixel Body, Julius 24.12.2026)."""
    import durchblick_inbox as di
    for kanal, k in di.KANAELE.items():
        x = (store.config().get("xk") or {}).get(kanal) or {}
        alt = k.get("alt_privat") or x.get("alt_privat")      # fest eingetragen oder beim Umbau gemerkt
        if not alt or not x.get("token") or x.get("expired") or x.get("privat_fertig") or time.time() - (x.get("privat_versuch") or 0) < 86400:
            continue
        bis = x.get("privat_bis") or time.time()
        store.xk_set(kanal, privat_versuch=time.time(), privat_bis=bis)
        try:
            cfg = di.zugang(kanal)
            if yt.channel(cfg)["id"] != alt:
                store.xk_set(kanal, privat_fertig=True)          # ein anderer, neuer Kanal: dort bleibt alles, wie es ist
                continue
            n, offen = yt.auf_privat(cfg, yt.uploads_vor(cfg, bis))
            if n:
                store.log("ok", f"{k['name']}: {n} alte Videos auf privat gestellt" + (f", {offen} folgen in den nächsten Tagen." if offen else ". Das waren alle, gelöscht wurde nichts."))
            if not offen:
                store.xk_set(kanal, privat_fertig=True)
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"{k['name']}: alte Videos noch nicht auf privat gestellt, morgen geht es weiter: {str(e)[:160]}")


def _pc_lage():
    """Für die Startseite: PC-Kanäle, was der PC gerade rendert und welches Video in welcher Bahn unterwegs ist."""
    import durchblick_inbox as di
    import pc_status
    out = {"pc": [], "pc_status": {}, "pc_videos": {}}
    try:                         # darf die Startseite nie leer machen
        out["pc"] = di.overview()["kanaele"]
        out["pc_status"] = pc_status.zeigen()
        out["pc_videos"] = pc_status.video_je_kanal(out["pc"], out["pc_status"], status.get("baut"))
    except Exception as e:  # noqa: BLE001
        print("PC-Übersicht:", repr(e), flush=True)
    return out


def pc_aufrufe(kanal, ids):
    """Aufrufe der Videos eines PC-Kanals: {video_id: Aufrufe}. Ohne verbundenen Kanal leer."""
    import durchblick_inbox as di
    cfg = di.zugang(kanal)
    return {i: s["views"] for i, s in yt.video_stats(cfg, ids).items()} if cfg else {}


_zahlen_lock = threading.Lock()


def zahlen_holen():
    """Der Selbst-Verbesserer (dranbleiben.py): Abschalt-Kurven der freigegebenen Kanäle holen und daraus lernen."""
    if not _zahlen_lock.acquire(blocking=False):
        return []
    try:
        import durchblick_inbox as di
        xk = store.xk_state()
        ersatz = tuple(k for k, d in di.KANAELE.items() if d.get("ersatz") and not (xk.get(k) or {}).get("connected"))
        neu = dranbleiben.holen(laeuft.videos(ersatz), yt, str(store.now().date()))
        laeuft.frisch()
        return neu
    except Exception as e:  # noqa: BLE001  Statistik darf den Upload nie aufhalten
        print("Zuschauer-Zahlen:", repr(e)[:300], flush=True)
        return []
    finally:
        _zahlen_lock.release()


def serverbau_worker():
    """Baut die Videos der Kanäle, die der Server selbst rendert (serverbau.py), immer eins nach dem anderen, bis genug Vorrat da ist."""
    import serverbau
    time.sleep(180)               # erst den Rest der App hochkommen lassen
    while True:
        try:
            dran = serverbau.naechstes()
            if dran:
                kanal, sk = dran
                relax_waiting.set()       # der Hauptkanal rendert auf Vorrat: nach dem laufenden Short ist hier dran
                try:
                    got = work_lock.acquire(timeout=4 * 3600)
                finally:
                    relax_waiting.clear()
                if got:
                    try:
                        status["busy"] = f"Baut {serverbau.name(kanal)}: {sk['titel']}"
                        status["baut"] = {"kanal": kanal, "titel": sk["titel"]}      # für den Baukasten (pc_status.video_je_kanal)
                        with working("studio", task=f"Baut ein Video für {serverbau.name(kanal)}"):
                            r = serverbau.baue(kanal, sk, tts(), store.config())
                    finally:
                        status["busy"] = ""
                        status["baut"] = None
                        work_lock.release()
                    if r.get("ok"):
                        store.log("ok", f"{serverbau.name(kanal)}: Video fertig, {sk['titel']}" + (f" (wartet auf dich: {r['hinweis']})" if r.get("hinweis") else ""), agent="studio")
                    elif r.get("wartet"):
                        store.log("warn", f"{serverbau.name(kanal)} wartet: {r['fehler']}. In einer Stunde versucht es die App wieder.", agent="sprecher")
                        stimme_ausfall(r["fehler"], "Die neuen Kanäle warten, bis die Stimme wieder geht.")
                    else:
                        store.log("warn", f"{serverbau.name(kanal)}: {sk['datei']} ging nicht: {r.get('fehler')}", agent="studio")
        except Exception as e:  # noqa: BLE001
            print("Server-Videos:", repr(e), flush=True)
        time.sleep(120)


def durchblick_worker():
    """Jede Minute: Videos vom PC und vom Server zur Sendezeit hochladen (Durchblick nach Freigabe, die anderen von selbst). Ohne verbundenen Kanal passiert nichts.
    Alle 3 Stunden: Aufrufe holen, Gewinner und Urteil melden (gewinner.py)."""
    import durchblick_inbox as di
    import gewinner
    import kanal_lernen
    last_clean = last_stats = 0.0
    try:
        for neu, alt in di.umwandeln():
            store.log("ok", f"Der Kanal „{alt}“ ist jetzt der Kanal für {neu}. Neue Videos laufen ab sofort dort.")
    except Exception as e:  # noqa: BLE001
        print("PC-Kanal umwandeln:", repr(e), flush=True)
    while True:
        try:
            pc_auftritt()
            alte_videos_privat()
            for name in di.upload_due(pc_upload):
                meta = di.meta_of(name)
                store.log("ok", f"Gepostet ({di.KANAELE[di.kanal_von(meta)]['name']}): {meta.get('titel', name)}", agent="publisher", kind="posted", source="youtube")
                if meta.get("frage"):
                    _pixel_comment(di.zugang(di.kanal_von(meta)), (di.state_of(name) or {}).get("video_id"), meta["frage"])
            if time.time() - last_clean > 6 * 3600:
                last_clean = time.time()
                di.aufraeumen()
                elevenlabs.aufraeumen()
            if guthaben.faellig():
                guthaben.pruefen()
            if guthaben.netz_zurueck(store.config().get("eleven_key")):
                store.log("ok", "ElevenLabs ist wieder erreichbar.", agent="publisher")
            if time.time() - last_stats > 3 * 3600:
                last_stats = time.time()
                neues = gewinner.messen(pc_aufrufe)
                neues += zahlen_holen() or []
                kanal_lernen.rechnen()
                for key, text in neues:
                    push.alert(key, text, tag="chart_with_upwards_trend")
                    store.log("ok", text, agent="analyst")
        except Exception as e:  # noqa: BLE001
            print("PC-Upload:", repr(e), flush=True)
        time.sleep(60)


# --- Kunden (25.12.2026): eigener Bereich, getrennt von Julius' Kanälen --------------------------------------

_kunden_schnitt_neu, _kunden_neu = threading.Event(), threading.Event()


def kunden_schnitt():
    """Baut den nächsten geänderten Clip neu oder schneidet das nächste Kundenvideo. True, wenn es etwas zu tun gab."""
    c = kunden.naechster_umbau()
    if c:
        try:
            kunden.umbau_fertig(c["id"])
        except Exception:  # noqa: BLE001  steht als Hinweis am Clip
            traceback.print_exc()
        return True
    v = kunden.naechstes()
    if not v:
        return False
    try:
        fertig = kunden.schneiden(v["id"], lambda text: kunden.video_setzen(v["id"], schritt=text))
        n = len(fertig)
        push.alert(f"kunden:{fertig[0]['id']}", f"Kunden: {n} neue{'s Kurzvideo wartet' if n == 1 else ' Kurzvideos warten'} auf deine Freigabe", tag="scissors", ziel="#kunden")
    except Exception:  # noqa: BLE001  steht am Video
        traceback.print_exc()
        push.alert(f"kunden:{v['id']}:{time.time():.0f}", "Kunden: Ein Video ließ sich nicht schneiden, der Schnitt hat nicht geklappt", ziel="#kunden")
    finally:
        try:
            kunden.video_setzen(v["id"], schritt="")
        except KeyError:
            pass
    return True


def kunden_schnitt_worker():
    while True:
        try:
            if kunden_schnitt():
                continue
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        _kunden_schnitt_neu.wait(20)
        _kunden_schnitt_neu.clear()


def kunden_minute():
    """Postet freigegebene Clips, deren Sendeplatz da ist. Nichts geht ohne Freigabe raus."""
    for k, c in kunden.senden():
        if c["status"] == "fehler":
            push.alert(f"kunden:{c['id']}:{c.get('frei_at')}", "Kunden: Ein freigegebenes Video ließ sich nicht posten", ziel="#kunden")


def kunden_worker():
    """Jede Minute posten, alle 2 Minuten nach angekommenen Videos sehen, einmal am Tag aufräumen."""
    geholt = geraeumt = 0.0
    while True:
        try:
            kunden_minute()
            if time.time() - geholt > 120:
                geholt = time.time()
                briefkasten.nachsehen()
                _kunden_schnitt_neu.set()
            if time.time() - geraeumt > 86400:
                geraeumt = time.time()
                kunden.aufraeumen()
                if store.config().get("drive_token"):
                    briefkasten.aufraeumen()
        except briefkasten.Fehler as e:
            if e.code == 401:
                push.alert(f"kunden:drive:{store.now():%Y-%m-%d}", "Kunden: Google Drive ist nicht mehr verbunden, Kunden können gerade nichts hochladen", ziel="#kunden")
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        _kunden_neu.wait(60)
        _kunden_neu.clear()


def en_worker():
    last_stats = 0.0
    last_brand = 0.0
    while True:
        try:
            en_step()
            cfg = store.config()
            if cfg.get("en_token") and not cfg.get("en_expired") and not (en.load().get("branded") or {}).get("name") == (cfg.get("en_name") or "Tiny Town Tales") \
                    and time.time() - last_brand > 1800:
                last_brand = time.time()   # einmal automatisch, bei Fehler alle 30 Minuten neu
                en_apply_branding()
            if cfg.get("en_token") and time.time() - last_stats > 3600:
                last_stats = time.time()
                try:
                    store.write("enchannel.json", yt.channel({**cfg, "refresh_token": cfg["en_token"]}))
                    en_refresh_stats(cfg)
                except Exception as e:  # noqa: BLE001
                    if yt.is_expired(e):
                        en_connection_expired()
        except Exception:
            traceback.print_exc()
        time.sleep(30)


def relax_brand_files():
    """Banner und Profilbilder für Quiet Corner (einmal gebaut, dann aus dem Speicher). Gibt {name: pfad} zurück.
    Im Modus „wissen“ (seit 09.12.2026) der neue Auftritt im Flat-Look mit dem Kanalnamen aus relax_name."""
    import entspannung
    folder = store.path("relax-brand")
    cfg = store.config()
    if cfg.get("relax_mode", "pixel") == "pixel":   # seit 14.12.2026: Pixelkörper im Pixel-Look
        import pixelkoerper
        out = {}
        for lang, name in (("de", cfg.get("relax_name") or pixelkoerper.NAME), ("en", cfg.get("pxen_name") or pixelkoerper.NAME_EN)):
            want = [f"pixel-{lang}-banner.jpg", f"pixel-{lang}-profil.png", f"pixel-{lang}-wasserzeichen.png", f"pixel-{lang}-kanaltext.txt"]
            try:
                with open(os.path.join(folder, f"pixel-{lang}-name.txt"), encoding="utf-8") as f:
                    same = f.read() == name
            except OSError:
                same = False
            if not same or not all(os.path.exists(os.path.join(folder, f)) for f in want):
                pixelkoerper.branding(folder, lang, name)
                with open(os.path.join(folder, f"pixel-{lang}-name.txt"), "w", encoding="utf-8") as f:
                    f.write(name)
            out.update({f: os.path.join(folder, f) for f in want})
            # gleiche Namen wie bei den Varianten A/B/C, damit die Karte „Banner“ in der Zentrale sie zeigt
            out[f"pixel-{lang}-banner-A.jpg"], out[f"pixel-{lang}-profil-A.png"] = out[want[0]], out[want[1]]
        return out
    if cfg.get("relax_mode", "wissen") == "wissen":
        import wissen
        name = cfg.get("relax_name") or wissen.NAME
        want = [f"wissen-{k}-{v}.{'jpg' if k == 'banner' else 'png'}" for v in wissen.BRAND_VARIANTS for k in ("banner", "profil")]
        want += ["wissen-wasserzeichen.png", "wissen-kanaltext.txt"]
        try:
            with open(os.path.join(folder, "wissen-name.txt"), encoding="utf-8") as f:
                same = f.read() == name
        except OSError:
            same = False
        if not same or not all(os.path.exists(os.path.join(folder, f)) for f in want):
            wissen.branding(folder, name)
        return {f: os.path.join(folder, f) for f in want}
    want = [f"quiet-corner-{k}-{v}.{'jpg' if k == 'banner' else 'png'}" for v in entspannung.BRAND_VARIANTS for k in ("banner", "profil")]
    if not all(os.path.exists(os.path.join(folder, f)) for f in want):
        entspannung.branding(folder)
    wm = os.path.join(folder, "quiet-corner-wasserzeichen.png")
    if not os.path.exists(wm):
        entspannung.watermark(wm)
    return {f: os.path.join(folder, f) for f in want + ["quiet-corner-kanaltext.txt", "quiet-corner-wasserzeichen.png"]}


def relax_apply_branding(variant=None):
    """Setzt Banner, Beschreibung und Stichwörter auf dem Entspannungskanal (Profilbild geht nur von Hand in YouTube Studio)."""
    import entspannung
    cfg = store.config()
    if not cfg["relax_token"]:
        return False
    variant = variant or cfg.get("relax_banner", "A")
    try:
        files = relax_brand_files()
        mode = cfg.get("relax_mode", "pixel")
        pre, wm = "quiet-corner", "quiet-corner-wasserzeichen.png"
        if mode == "pixel":    # seit 14.12.2026: Pixelkörper
            import pixelkoerper
            desc, keys, lang = pixelkoerper.channel_description("de", cfg.get("relax_name")), pixelkoerper.KEYWORDS["de"], "de"
            pre, wm, variant = "pixel-de", "pixel-de-wasserzeichen.png", None
        elif mode == "wissen":   # seit 09.12.2026: animierte Erklärvideos auf Deutsch, neuer Name, Banner und Wasserzeichen
            import wissen
            desc, keys, lang = wissen.channel_description(cfg.get("relax_name") or wissen.NAME), wissen.CHANNEL_KEYWORDS, "de"
            pre, wm = "wissen", "wissen-wasserzeichen.png"
        elif mode == "doku":   # seit 30.11.2026: Doku zum Einschlafen auf Deutsch
            import doku
            desc, keys, lang = doku.CHANNEL_DESCRIPTION, doku.CHANNEL_KEYWORDS, "de"
        else:
            desc, keys, lang = entspannung.CHANNEL_DESCRIPTION, entspannung.CHANNEL_KEYWORDS, "en"
        yt.set_branding({**cfg, "refresh_token": cfg["relax_token"]}, files[f"{pre}-banner-{variant}.jpg" if variant else f"{pre}-banner.jpg"],
                        desc, keys, language=lang, country="DE")
        try:
            yt.set_watermark({**cfg, "refresh_token": cfg["relax_token"]}, files[wm])
            store.log("ok", "Quiet Corner: Wasserzeichen gesetzt.")
        except Exception as e:
            store.log("warn", f"Quiet Corner: Wasserzeichen nicht gesetzt: {e}")
        info = store.read("relax.json", {}) or {}
        info["branded"] = {"variant": variant, "at": store.now().isoformat(timespec="seconds"), "lang": lang, "mode": mode,
                           "name": cfg.get("relax_name") if mode in ("wissen", "pixel") else None}
        store.write("relax.json", info)
        store.log("ok", f"Quiet Corner: Banner {variant} und Kanalbeschreibung gesetzt.")
        return True
    except Exception as e:
        traceback.print_exc()
        store.log("warn", f"Quiet Corner: Banner konnte nicht gesetzt werden: {e}")
        return False


def relax_phase(text):
    """Merkt sich, was Quiet Corner gerade macht, damit die Zentrale es anzeigen kann."""
    with store.LOCK:
        st = store.state()
        st["relax_phase"] = text
        store.write("state.json", st)


RELAX_DOKU_WAIT = ("Quiet Corner macht jetzt „Doku zum Einschlafen“ (ca. 1 Stunde). YouTube erlaubt dem Kanal aber nur 15 Minuten, "
                   "bis du ihn per Telefon bestätigst: youtube.com/verify (ca. 2 Minuten, kostenlos). Bis dahin lädt Quiet Corner nichts hoch, "
                   "damit keine abgelehnten Videos entstehen. Danach startet es von selbst.")


def post_relax(manual=False):
    """Quiet Corner: seit 09.12.2026 Standard „Wissen“ (wissen.py, animierte Erklärvideos), sonst Doku oder die alte Mischung."""
    mode = store.config().get("relax_mode", "pixel")
    if mode == "pixel":
        return post_relax_pixel(manual)
    if mode == "wissen":
        return post_relax_wissen(manual)
    if mode == "doku":
        return post_relax_doku(manual)
    return post_relax_mixed(manual)


def _relax_tried(note=None):
    with store.LOCK:
        st = store.state()
        st["relax_tried"] = store.now().isoformat(timespec="seconds")
        store.write("state.json", st)
    if note is not None:
        info = store.read("relax.json", {}) or {}
        info["notice"] = note
        store.write("relax.json", info)


def pxen_cfg():
    cfg = store.config()
    return {**cfg, "refresh_token": cfg["pxen_token"], "privacy": "public"}


def pxen_connection_expired():
    store.save_config(pxen_token="", pxen_expired=True)
    status["connect_pxen"] = {"status": "idle"}
    store.log("warn", "Die Verbindung zu Pixel Body (englisch) ist abgelaufen. Bitte unter Pixelkörper neu verbinden.")


def connect_pxen_channel():
    """Englischer Pixel-Kanal „Pixel Body“ (seit 14.12.2026): eigener Token, bekommt dieselben Pixel-Videos mit englischen Texten."""
    cfg = store.config()
    try:
        code = yt.device_start(cfg["client_id"])
        status["connect_pxen"] = {"status": "code", "user_code": code["user_code"],
                                  "verification_url": code.get("verification_url", "https://www.google.com/device"),
                                  "expires_at": code["expires_at"]}
        token = yt.device_wait(cfg["client_id"], cfg["client_secret"], code)
        ch = yt.channel({**cfg, "refresh_token": token})
        others = [(store.read(f, {}) or {}).get("id") for f in ("channel.json", "clipchannel.json", "relaxchannel.json", "enchannel.json")]
        if ch["id"] in [o for o in others if o]:
            raise RuntimeError("Das ist ein Kanal, der schon verbunden ist. Wähle bei Google den neuen Kanal „Pixel Body“ aus.")
        store.write("pxenchannel.json", ch)
        store.save_config(pxen_token=token, pxen_expired=False)
        status["connect_pxen"] = {"status": "verbunden"}
        store.log("ok", f"Pixel Body verbunden: {ch.get('title', 'YouTube')}. Ab jetzt kommt jedes Pixel-Video auch auf Englisch.")
        pxen_apply_branding()
    except Exception as e:
        status["connect_pxen"] = {"status": "fehler", "message": str(e)}
        store.log("error", f"Verbindung zu Pixel Body fehlgeschlagen: {e}")


def stimmen_targets(cfg):
    """Kanäle, an die die Stimmen-Reihe angesteckt ist (nur Anzeige, Standard: alle Kanäle mit Stimme)."""
    return [x for x in ki.PLUGGABLE if stimmen.plugged(cfg, x)]


def connect_xk_channel(xid):
    """Einen Kanal aus ablauf.PLAN_CHANNELS verbinden: Gerätecode wie bei Pixel Body, nur Token und Kanalinfo werden gespeichert."""
    import ablauf
    name = next((n for i, n, *_ in ablauf.PLAN_CHANNELS if i == xid), xid)
    cfg = store.config()
    try:
        code = yt.device_start(cfg["client_id"])
        status["connect_xk"][xid] = {"status": "code", "user_code": code["user_code"],
                                     "verification_url": code.get("verification_url", "https://www.google.com/device"),
                                     "expires_at": code["expires_at"]}
        token = yt.device_wait(cfg["client_id"], cfg["client_secret"], code)
        ch = yt.channel({**cfg, "refresh_token": token})
        others = [(store.read(f, {}) or {}).get("id") for f in ("channel.json", "clipchannel.json", "relaxchannel.json", "enchannel.json", "pxenchannel.json")]
        others += [(store.read(f"xkchannel_{o}.json", {}) or {}).get("id") for o in store.xk_state() if o != xid]
        if ch["id"] in [o for o in others if o]:
            raise RuntimeError(f"Das ist ein Kanal, der schon verbunden ist. Wähle bei Google den neuen Kanal „{name}“ aus.")
        neu = {} if (store.read(f"xkchannel_{xid}.json", None) or {}).get("id") == ch["id"] else {"auftritt": "", "auftritt_versuch": 0}
        store.write(f"xkchannel_{xid}.json", ch)
        store.xk_set(xid, token=token, expired=False, **neu)          # anderer Kanal als vorher: Banner und Kanaltext noch einmal setzen
        status["connect_xk"][xid] = {"status": "verbunden"}
        store.log("ok", f"{name} verbunden: {ch.get('title', 'YouTube')}. Sobald dein PC Videos schickt, lädt die App sie hoch.")
    except Exception as e:
        status["connect_xk"][xid] = {"status": "fehler", "message": str(e)}
        store.log("error", f"Verbindung zu {name} fehlgeschlagen: {e}")


def pxen_apply_branding():
    """Banner, Wasserzeichen, englische Beschreibung auf Pixel Body (Name und Profilbild nur von Hand in YouTube Studio)."""
    import pixelkoerper
    cfg = store.config()
    if not cfg.get("pxen_token"):
        return False
    name = cfg.get("pxen_name") or pixelkoerper.NAME_EN
    try:
        files = pixelkoerper.branding(store.path("pxen-brand"), "en", name)
        c = pxen_cfg()
        yt.set_branding(c, files["pixel-en-banner.jpg"], pixelkoerper.channel_description("en", name), pixelkoerper.KEYWORDS["en"],
                        language="en", country="US")
        try:
            yt.set_watermark(c, files["pixel-en-wasserzeichen.png"])
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"Pixel Body: Wasserzeichen nicht gesetzt: {e}")
        info = store.read("relax.json", {}) or {}
        info["pxen_branded"] = {"name": name, "at": store.now().isoformat(timespec="seconds")}
        store.write("relax.json", info)
        store.log("ok", f"Pixel Body: Banner, Wasserzeichen und Beschreibung gesetzt ({name}).")
        return True
    except Exception as e:  # noqa: BLE001
        store.log("warn", f"Pixel Body: Auftritt nicht gesetzt: {e}")
        return False


def _pixel_comment(rcfg, video_id, text):
    """Frage-Kommentar unter dem Video. Klappt nur, wenn der Zugang Kommentare erlaubt, sonst still weiter."""
    try:
        yt.post_comment(yt.reply_client(rcfg), video_id, text)
    except Exception as e:  # noqa: BLE001
        store.log("info", f"Frage-Kommentar nicht gesetzt ({e})"[:200])


def post_relax_pixel(manual=False):
    """Pixelkörper (seit 14.12.2026, Julius: „jeden Tag 3 Videos, verschiedene Themen, dazu ein englischer Kanal“):
    nächstes ungesendetes Skript aus pixelkoerper/ rendern (pixel/film.py, ca. 1 bis 2 Minuten, beide Sprachen auf einmal),
    deutsch auf den dritten Kanal, englisch auf Pixel Body, wenn verbunden. Keine Stimme, kein Chromium."""
    import shutil
    import pixelkoerper
    if not relax_lock.acquire(blocking=False):
        return False
    folder = store.path("relax")
    try:
        cfg = store.config()
        nur_en = not cfg["relax_token"]          # Pixelkörper ist umgebaut; ist auch Pixel Body umgebaut (24.12.2026), endet hier alles
        if not _pixel_token(cfg):
            return False
        ups = (store.read("relax.json", {}) or {}).get("uploads") or []
        sk = pixelkoerper.pick(ups)
        if not sk:
            _relax_tried("Kein neues Pixel-Video da. Die tägliche Skript-Aufgabe legt jeden Tag drei in pixelkoerper/ an.")
            relax_phase("")
            return False
        sk = {**sk, "stil": sk.get("stil") or pixelkoerper.choose_stil(ups, store.now().date(), len(ups))}   # Bild-Stil lernt mit (18.12.2026)
        relax_phase("Wartet, bis der Server frei ist (ein laufender Short wird noch fertig)")
        relax_waiting.set()
        try:
            got = work_lock.acquire(timeout=4 * 3600 if not manual else 30 * 60)
        finally:
            relax_waiting.clear()
        if not got:
            raise RuntimeError("Der Server rendert gerade einen anderen Short, später noch einmal.")
        try:
            relax_phase("Baut das Pixel-Video (Deutsch und Englisch, ca. 2 Minuten)")
            shutil.rmtree(folder, ignore_errors=True)
            status["busy"] = f"Baut {_qn(cfg)}: {sk['titel']['de']}"
            with working("studio", task=f"Baut ein Pixel-Video für {_qn(cfg)}"):
                files = pixelkoerper.render(sk, folder)
        finally:
            status["busy"] = ""
            work_lock.release()
        relax_phase("Lädt das Pixel-Video hoch")
        rcfg, lang = (pxen_cfg(), "en") if nur_en else ({**cfg, "refresh_token": cfg["relax_token"], "privacy": "public"}, "de")
        with working("publisher", task=f"Lädt ein Pixel-Video auf {_qn(cfg)} hoch"):
            video_id = yt.upload(rcfg, files[lang], pixelkoerper.meta(sk, lang))
        _pixel_comment(rcfg, video_id, pixelkoerper.frage(sk, lang))
        en_id, en_err = (video_id if nur_en else None), None
        if not nur_en and cfg.get("pxen_token") and cfg.get("pxen_on", True):
            try:
                ecfg = pxen_cfg()
                en_id = yt.upload(ecfg, files["en"], pixelkoerper.meta(sk, "en"))
                _pixel_comment(ecfg, en_id, pixelkoerper.frage(sk, "en"))
            except Exception as e:  # noqa: BLE001
                en_err = str(e)[:200]
                store.log("warn", f"Pixel Body: englisches Video nicht hochgeladen: {e}")
                if yt.is_expired(e):
                    pxen_connection_expired()
        day = store.now().date().isoformat()
        with store.LOCK:
            st = store.state()
            st["relax_today_n"] = (int(st.get("relax_today_n", 1)) + 1) if st.get("relax_last") == day else 1
            st["relax_last"], st["relax_n"] = day, int(st.get("relax_n", 0)) + 1
            store.write("state.json", st)
        info = store.read("relax.json", {}) or {}
        info["error"], info["notice"] = None, ""
        info["uploads"] = (info.get("uploads") or [])[-200:] + [{
            "video_id": video_id, "title": sk["titel"][lang], "idea": None, "scene": "pixel", "minutes": 0.3,
            "at": day, "hour": store.now().hour, "thumb": False, "teaser_id": None, "views": 0, "pixel": sk["id"],
            "intro": sk["intro"], "stil": sk["stil"], "short": True, "lang": lang, "en_video_id": en_id, "en_error": en_err}]
        store.write("relax.json", info)
        relax_phase("")
        store.log("ok", f"{_qn(cfg)}: Pixel-Video hochgeladen: {sk['titel'][lang]}" + (" (auch auf Pixel Body)" if en_id and not nur_en else ""))
        br = info.get("branded") or {}
        if not nur_en and (br.get("mode") != "pixel" or br.get("name") != cfg.get("relax_name")):
            relax_apply_branding()   # Beschreibung, Banner und Wasserzeichen auf Pixelkörper umstellen
        if cfg.get("pxen_token") and not info.get("pxen_branded"):
            pxen_apply_branding()
        return True
    except Exception as e:
        traceback.print_exc()
        relax_phase("")
        info = store.read("relax.json", {}) or {}
        info["error"] = str(e)[:300]
        store.write("relax.json", info)
        _relax_tried()
        if yt.is_expired(e):
            (relax_connection_expired if store.config()["relax_token"] else pxen_connection_expired)()
        store.log("error", f"Pixel-Video für {_qn(cfg)} fehlgeschlagen: {e}", kind="error")
        return False
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        relax_lock.release()


def post_relax_wissen(manual=False):
    """Wissen (seit 09.12.2026, Julius: „zu einem Erklär-Kanal umbauen“): nächstes ungesendetes Skript aus wissen/ mit der
    flachen Welt (cartoon/web/flach.js) bauen und hochladen. Shorts und lange Videos bis ca. 13 Minuten, also auch ohne
    Telefon-Bestätigung des Kanals (dann werden nur zu lange Skripte übersprungen)."""
    import shutil
    import cartoon
    import wissen
    if not relax_lock.acquire(blocking=False):
        return False
    folder = store.path("relax")
    try:
        cfg = store.config()
        if not cfg["relax_token"]:
            return False
        try:
            relax_check_uploads(cfg)
        except Exception:
            traceback.print_exc()
        try:
            verified = yt.long_uploads_status({**cfg, "refresh_token": cfg["relax_token"]}) == "allowed"
        except Exception:
            verified = False
        ups = (store.read("relax.json", {}) or {}).get("uploads") or []
        spec = wissen.pick([u.get("wissen") for u in ups if u.get("wissen")], verified, ups, store.now().date(),
                           int(store.state().get("relax_n", 0)))
        if not spec:
            _relax_tried("Kein neues Wissen-Video da. Die tägliche Skript-Aufgabe legt jeden Tag zwei in wissen/ an.")
            relax_phase("")
            return False
        spec = {**spec, "stimme": spec.get("stimme") or "klar", "effekte": spec.get("effekte") or "stark"}
        relax_phase("Wartet, bis der Server frei ist (ein laufender Short wird noch fertig)")
        relax_waiting.set()
        try:
            got = work_lock.acquire(timeout=4 * 3600 if not manual else 30 * 60)
        finally:
            relax_waiting.clear()
        if not got:
            raise RuntimeError("Der Server rendert gerade einen anderen Short, später noch einmal.")
        long = cartoon.is_long(spec)
        try:
            relax_phase("Baut das Wissen-Video" + (" (lang, ca. 30 bis 60 Minuten)" if long else " (ca. 2 Minuten)"))
            shutil.rmtree(folder, ignore_errors=True)
            os.makedirs(folder, exist_ok=True)
            status["busy"] = f"Baut {_qn(cfg)}: {spec['title']}"
            with working("studio", task=f"Baut ein Wissen-Video für {_qn(cfg)}"):
                mp4, dur, _ = cartoon.build_video(spec, folder, video_voice())
                thumb_path = os.path.join(folder, "thumb.jpg")
                try:
                    cartoon.render_thumbnail(spec, thumb_path, width=1280 if long else 720)
                except Exception:
                    traceback.print_exc()
                    thumb_path = None
        finally:
            status["busy"] = ""
            work_lock.release()
        rcfg = {**cfg, "refresh_token": cfg["relax_token"], "privacy": "public"}
        up = {k: v for k, v in wissen.meta(spec).items() if v is not None}
        if long:
            up["chunksize"] = 64 * 1024 * 1024
        relax_phase("Lädt das Wissen-Video hoch")
        with working("publisher", task=f"Lädt ein Wissen-Video auf {_qn(cfg)} hoch"):
            video_id = yt.upload(rcfg, mp4, up)
        thumb = False
        if thumb_path:
            try:
                yt.set_thumbnail(rcfg, video_id, thumb_path)
                thumb = True
            except Exception as e:
                store.log("warn", f"Thumbnail für das Wissen-Video nicht gesetzt: {e}")
        day = store.now().date().isoformat()
        with store.LOCK:
            st = store.state()
            st["relax_today_n"] = (int(st.get("relax_today_n", 1)) + 1) if st.get("relax_last") == day else 1
            st["relax_last"], st["relax_n"] = day, int(st.get("relax_n", 0)) + 1
            store.write("state.json", st)
        info = store.read("relax.json", {}) or {}
        info["error"], info["notice"] = None, ""
        info["uploads"] = (info.get("uploads") or [])[-200:] + [{
            "video_id": video_id, "title": spec["title"], "idea": None, "scene": "wissen", "minutes": round(dur / 60, 1),
            "at": day, "hour": store.now().hour, "thumb": thumb, "teaser_id": None, "views": 0, "wissen": spec["slug"],
            "short": not long, "lang": "de", "art": wissen.art(spec), "nachbau": spec.get("nachbau")}]
        store.write("relax.json", info)
        relax_phase("")
        store.log("ok", f"{_qn(cfg)}: Wissen-Video hochgeladen: {spec['title']}")
        br = info.get("branded") or {}
        if br.get("mode") != "wissen" or br.get("name") != cfg.get("relax_name"):
            relax_apply_branding()   # Kanalbeschreibung, Banner und Wasserzeichen auf das neue Format umstellen
        return True
    except Exception as e:
        traceback.print_exc()
        relax_phase("")
        info = store.read("relax.json", {}) or {}
        info["error"] = str(e)[:300]
        store.write("relax.json", info)
        _relax_tried()
        if yt.is_expired(e):
            relax_connection_expired()
        store.log("error", f"Wissen-Video für {_qn(cfg)} fehlgeschlagen: {e}", kind="error")
        return False
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        relax_lock.release()


def post_relax_doku(manual=False):
    """Doku zum Einschlafen (Deutsch): nächstes ungesendetes Skript aus doku/ bauen (Szene passend zum Skript),
    hochladen, Teaser-Short mit Stimme dazu. Ohne bestätigten Kanal (nur 15 Minuten erlaubt) oder ohne neues Skript
    wird nichts gebaut, die Zentrale zeigt den Grund."""
    import shutil
    import doku
    import entspannung
    import sleepstory
    if not relax_lock.acquire(blocking=False):
        return False
    folder = store.path("relax")
    try:
        cfg = store.config()
        if not cfg["relax_token"]:
            return False
        try:
            relax_check_uploads(cfg)
        except Exception:
            traceback.print_exc()
        if relax_long_cap(cfg):   # Kanal nicht bestätigt: eine Doku wäre zu lang, also gar nicht erst bauen
            _relax_tried(RELAX_DOKU_WAIT)
            relax_phase("Wartet auf die Bestätigung des Kanals (youtube.com/verify)")
            try:
                import push
                push.alert("relax:verify", "Quiet Corner wartet: Kanal auf youtube.com/verify bestätigen, dann kommen die Dokus.")
            except Exception:
                pass
            return False
        ups = (store.read("relax.json", {}) or {}).get("uploads") or []
        script = doku.pick([u.get("doku") for u in ups if u.get("doku")])
        if not script:
            _relax_tried("Keine neue Doku zum Einschlafen da. Die tägliche Skript-Aufgabe legt jeden Tag eine in doku/ an.")
            relax_phase("")
            return False
        if not sleepstory.available("de"):
            raise RuntimeError("Die deutsche Stimme (Thorsten) fehlt auf dem Server.")
        idea = next((i["id"] for i in entspannung.IDEAS if i["scene"] == script.get("scene")), entspannung.IDEAS[0]["id"])
        relax_phase("Wartet, bis der Server frei ist (ein laufender Short wird noch fertig)")
        relax_waiting.set()
        try:
            got = work_lock.acquire(timeout=4 * 3600 if not manual else 30 * 60)
        finally:
            relax_waiting.clear()
        if not got:
            raise RuntimeError("Der Server rendert gerade einen anderen Short, später noch einmal.")
        st = store.state()
        n = int(st.get("relax_n", 0))
        try:
            relax_phase("Spricht und baut die Doku (ca. 20 bis 60 Minuten)")
            shutil.rmtree(folder, ignore_errors=True)
            status["busy"] = f"Baut Quiet-Corner-Doku: {script['title']}"
            with working("studio", task="Baut eine Doku zum Einschlafen"):
                r = entspannung.build(idea, 60, folder, seed=n + 1, teaser=True, doku=script)
            minutes = r.get("minutes", 60)
        finally:
            status["busy"] = ""
            work_lock.release()
        with open(r["info"], encoding="utf-8") as f:
            meta = json.load(f)
        rcfg = {**cfg, "refresh_token": cfg["relax_token"], "privacy": "public"}
        spec = {**meta, "laenge": "lang", "footer": "", "chunksize": 64 * 1024 * 1024}
        relax_phase("Lädt die Doku hoch")
        with working("publisher", task="Lädt eine Doku zum Einschlafen hoch"):
            video_id = yt.upload(rcfg, r["video"], spec)
        thumb = False
        try:
            yt.set_thumbnail(rcfg, video_id, r["thumb"])
            thumb = True
        except Exception as e:
            store.log("warn", f"Thumbnail für die Doku nicht gesetzt: {e}")
        teaser_id, teaser_pending = None, False
        if r.get("teaser"):
            tm = doku.teaser_meta(script, minutes, video_id)
            for attempt in range(3):
                try:
                    teaser_id = yt.upload(rcfg, r["teaser"], {**tm, "footer": ""})
                    break
                except Exception as e:
                    store.log("warn", f"Quiet Corner: Doku-Teaser nicht hochgeladen (Versuch {attempt + 1} von 3): {e}")
                    time.sleep(30 * (attempt + 1))
            if not teaser_id:
                try:
                    keep = store.path("relax-teasers")
                    os.makedirs(keep, exist_ok=True)
                    shutil.copy(r["teaser"], os.path.join(keep, video_id + ".mp4"))
                    teaser_pending = True
                except Exception:
                    traceback.print_exc()
        day = store.now().date().isoformat()
        with store.LOCK:
            st = store.state()
            st["relax_today_n"] = (int(st.get("relax_today_n", 1)) + 1) if st.get("relax_last") == day else 1
            st["relax_last"], st["relax_n"] = day, int(st.get("relax_n", 0)) + 1
            store.write("state.json", st)
        info = store.read("relax.json", {}) or {}
        info["error"], info["notice"] = None, ""
        info["uploads"] = (info.get("uploads") or [])[-200:] + [{
            "video_id": video_id, "title": meta["title"], "idea": idea, "scene": entspannung.IDEA[idea]["scene"],
            "minutes": minutes, "at": day, "hour": store.now().hour, "thumb": thumb, "teaser_id": teaser_id,
            "teaser_pending": teaser_pending, "views": 0, "doku": script["id"], "lang": "de"}]
        store.write("relax.json", info)
        relax_phase("")
        store.log("ok", f"Quiet Corner: Doku hochgeladen: {meta['title']}" + (" (plus Teaser-Short)" if teaser_id else ""))
        if (info.get("branded") or {}).get("lang") != "de":
            relax_apply_branding()   # Kanalbeschreibung auf Deutsch umstellen
        return True
    except Exception as e:
        traceback.print_exc()
        relax_phase("")
        info = store.read("relax.json", {}) or {}
        info["error"] = str(e)[:300]
        store.write("relax.json", info)
        _relax_tried()
        if yt.is_expired(e):
            relax_connection_expired()
        store.log("error", f"Doku zum Einschlafen fehlgeschlagen: {e}", kind="error")
        return False
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        relax_lock.release()


def post_relax_mixed(manual=False):
    """Quiet Corner (alte Mischung, relax_mode „alt“): wählt die nächste Idee (Lernmodus), baut das lange Video plus Teaser-Short und lädt beides hoch.

    Rendert nur eine Minute Bild (plus 30 s Teaser), der Rest ist ffmpeg-Kopie. Braucht kurz den Renderer (work_lock),
    damit nicht gleichzeitig ein Short rendert. Dateien werden nach dem Upload gelöscht.
    """
    import shutil
    import entspannung
    if not relax_lock.acquire(blocking=False):
        return False
    folder = store.path("relax")
    try:
        cfg = store.config()
        if not cfg["relax_token"]:
            return False
        relax_phase("Wartet, bis der Server frei ist (ein laufender Short wird noch fertig)")
        relax_waiting.set()
        try:
            got = work_lock.acquire(timeout=4 * 3600 if not manual else 30 * 60)
        finally:
            relax_waiting.clear()
        if not got:
            raise RuntimeError("Der Server rendert gerade einen anderen Short, später noch einmal.")
        try:
            relax_phase("Baut das Video (ca. 10 bis 20 Minuten)")
            st = store.state()
            n = int(st.get("relax_n", 0))
            ups = (store.read("relax.json", {}) or {}).get("uploads") or []
            try:
                relax_check_uploads(cfg)   # erst nachsehen, ob YouTube die letzten Videos angenommen hat
                st = store.state()
                ups = (store.read("relax.json", {}) or {}).get("uploads") or []
            except Exception:
                traceback.print_exc()
            vcap = relax_long_cap(cfg)   # Kanal nicht bestätigt: nur Videos bis 15 Minuten
            st = store.state()
            caps = [c for c in (st.get("relax_cap"), vcap) if c]
            idea, minutes = entspannung.choose(ups, cfg.get("relax_length", "auto"), store.now().date(), n, min(caps) if caps else None)
            shutil.rmtree(folder, ignore_errors=True)
            styles = entspannung.choose_style(ups, store.now().date(), n)
            story = history = None
            # Geschichten und Sleep History sind mindestens 1 Stunde lang: bei Längen-Grenze (Kanal nicht bestätigt) nur die Szene,
            # sonst lehnt YouTube jedes Video ab (Fehler bis 30.11.2026)
            short_only = bool(caps) and min(caps) < 60
            # Sleep History seit 26.11.2026 (Phase I): ca. 2 pro Woche, Häufigkeit lernt sleephistory.gap_days
            if cfg.get("relax_history", True) and not short_only:
                import sleephistory
                import sleepstory
                if sleepstory.available() and sleephistory.due(ups, store.now().date()):
                    history = sleephistory.pick([u.get("history") for u in ups if u.get("history")])
                    if history and history.get("scene") in entspannung.SCENES:
                        idea = next((i["id"] for i in entspannung.IDEAS if i["scene"] == history["scene"]), idea)
            # Einschlaf-Geschichten seit 24.11.2026; ohne neue Geschichte läuft nur die Szene. Laufen reine Szenen sicher besser,
            # kommt die Geschichte nur noch in jedem 2. Video (Lernmodus, entspannung.use_story)
            if not history and not short_only and cfg.get("relax_stories", True) and entspannung.use_story(ups, store.now().date(), n):
                import sleepstory
                if sleepstory.available():
                    story = sleepstory.pick([u.get("story") for u in ups if u.get("story")])
                    if story and story.get("scene") in entspannung.SCENES:
                        idea = next((i["id"] for i in entspannung.IDEAS if i["scene"] == story["scene"]), idea)
            status["busy"] = (f"Baut Quiet-Corner-Sleep-History: {history['title']}" if history else
                              f"Baut Quiet-Corner-Geschichte: {story['title']}" if story else
                              f"Baut Quiet-Corner-Video: {entspannung.IDEA[idea]['title']}, {entspannung.dauer_text(minutes)}")
            with working("studio", task="Baut ein langes Entspannungsvideo"):
                r = entspannung.build(idea, minutes, folder, seed=n + 1, teaser=True, story=story, styles=styles, history=history)
            minutes = r.get("minutes", minutes)
        finally:
            status["busy"] = ""
            work_lock.release()
        if history:
            with open(r["info"], encoding="utf-8") as f:
                meta = json.load(f)   # Titel, Kapitel mit Zeitmarken, Quellen (sleephistory.meta)
        else:
            meta = entspannung.story_meta(story, idea, minutes, n) if story else entspannung.meta(idea, minutes, n, styles["title_style"])
        rcfg = {**cfg, "refresh_token": cfg["relax_token"], "privacy": "public"}
        spec = {**meta, "laenge": "lang", "footer": "", "category": "22", "language": "en", "chunksize": 64 * 1024 * 1024}
        relax_phase("Lädt hoch (bei 8 bis 10 Std. dauert das ein paar Stunden)")
        with working("publisher", task="Lädt ein Entspannungsvideo hoch"):
            video_id = yt.upload(rcfg, r["video"], spec)
        thumb = False
        try:
            yt.set_thumbnail(rcfg, video_id, r["thumb"])
            thumb = True
        except Exception as e:  # Thumbnails brauchen einen bestätigten Kanal (youtube.com/verify)
            store.log("warn", f"Thumbnail für das Entspannungsvideo nicht gesetzt: {e}")
        teaser_id, teaser_pending = None, False
        if r.get("teaser"):   # Julius 25.11.: zu jedem langen Video immer ein Teaser-Short, darum mehrere Versuche und später nachholen
            tm = entspannung.teaser_meta(idea, minutes, video_id)
            for attempt in range(3):
                try:
                    teaser_id = yt.upload(rcfg, r["teaser"], {**tm, "footer": "", "category": "22", "language": "en"})
                    break
                except Exception as e:
                    store.log("warn", f"Quiet Corner: Teaser-Short nicht hochgeladen (Versuch {attempt + 1} von 3): {e}")
                    time.sleep(30 * (attempt + 1))
            if not teaser_id:
                try:
                    keep = store.path("relax-teasers")
                    os.makedirs(keep, exist_ok=True)
                    shutil.copy(r["teaser"], os.path.join(keep, video_id + ".mp4"))
                    teaser_pending = True
                except Exception:
                    traceback.print_exc()
        day = store.now().date().isoformat()
        with store.LOCK:
            st = store.state()
            st["relax_today_n"] = (int(st.get("relax_today_n", 1)) + 1) if st.get("relax_last") == day else 1
            st["relax_last"], st["relax_n"] = day, int(st.get("relax_n", 0)) + 1
            store.write("state.json", st)
        info = store.read("relax.json", {}) or {}
        info["error"] = None
        info["uploads"] = (info.get("uploads") or [])[-200:] + [{
            "video_id": video_id, "title": meta["title"], "idea": idea, "scene": entspannung.IDEA[idea]["scene"],
            "minutes": minutes, "at": day, "hour": store.now().hour, "thumb": thumb, "teaser_id": teaser_id, "teaser_pending": teaser_pending, "views": 0,
            **({"story": story["id"]} if story else {}), **({"history": history["id"]} if history else {}), **styles}]
        store.write("relax.json", info)
        relax_phase("")
        store.log("ok", f"Quiet Corner: hochgeladen: {meta['title']}" + (" (plus Teaser-Short)" if teaser_id else ""))
        if not info.get("branded"):
            relax_apply_branding()
        return True
    except Exception as e:
        traceback.print_exc()
        relax_phase("")
        info = store.read("relax.json", {}) or {}
        info["error"] = str(e)[:300]
        store.write("relax.json", info)
        with store.LOCK:
            st = store.state()
            st["relax_tried"] = store.now().isoformat(timespec="seconds")
            store.write("state.json", st)
        if yt.is_expired(e):
            relax_connection_expired()
        store.log("error", f"Entspannungsvideo fehlgeschlagen: {e}", kind="error")
        return False
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        relax_lock.release()


def relax_retry_teasers(cfg):
    """Holt Teaser-Shorts nach, die beim Video-Upload nicht geklappt haben (die Datei liegt in relax-teasers/)."""
    import entspannung
    info = store.read("relax.json", {}) or {}
    todo = [u for u in info.get("uploads") or [] if u.get("teaser_pending") and not u.get("teaser_id")]
    if not todo:
        return
    rcfg = {**cfg, "refresh_token": cfg["relax_token"], "privacy": "public"}
    for u in todo:
        f = os.path.join(store.path("relax-teasers"), u["video_id"] + ".mp4")
        if not os.path.exists(f):
            u["teaser_pending"] = False
            continue
        try:
            if u.get("doku"):
                import doku
                h = next((x for x in doku.scripts() if x["id"] == u["doku"]), {"title": u["title"], "teaser": ""})
                tm = {**doku.teaser_meta(h, u.get("minutes") or 60, u["video_id"]), "footer": ""}
            else:
                tm = {**entspannung.teaser_meta(u.get("idea") or entspannung.IDEAS[0]["id"], u.get("minutes") or 60, u["video_id"]),
                      "footer": "", "category": "22", "language": "en"}
            u["teaser_id"] = yt.upload(rcfg, f, tm)
            u["teaser_pending"] = False
            os.remove(f)
            store.log("ok", f"Quiet Corner: Teaser-Short nachgeholt für {u['title']}")
        except Exception as e:
            store.log("warn", f"Quiet Corner: Teaser-Short weiter nicht hochladbar: {e}")
            break
    cur = store.read("relax.json", {}) or {}
    by = {u["video_id"]: u for u in todo}
    for u in cur.get("uploads") or []:
        if u["video_id"] in by:
            u["teaser_id"], u["teaser_pending"] = by[u["video_id"]].get("teaser_id"), by[u["video_id"]].get("teaser_pending", False)
    store.write("relax.json", cur)


VERIFY_TEXT = ("Dein Quiet-Corner-Kanal ist noch nicht per Telefon bestätigt. Darum darf er nur Videos bis 15 Minuten hochladen. "
               "Bestätige ihn auf youtube.com/verify (dauert ca. 2 Minuten), dann kommen wieder lange Videos von selbst.")


def relax_long_cap(cfg):
    """Fragt YouTube, ob der Kanal lange Videos darf. Nein: Länge auf die kürzeste Stufe (15 Min.) und Hinweis im Reiter.
    Wieder ja: Begrenzung und Hinweis zurücknehmen. Unbekannt oder Fehler: nichts ändern (None)."""
    import entspannung
    try:
        s = yt.long_uploads_status({**cfg, "refresh_token": cfg["relax_token"]})
    except Exception:
        return None
    info = store.read("relax.json", {}) or {}
    if s and s != "allowed":
        if not info.get("verify") or info.get("notice") != VERIFY_TEXT:
            info["verify"], info["notice"] = True, VERIFY_TEXT
            store.write("relax.json", info)
        return entspannung.LADDER[-1]
    if s == "allowed" and info.get("verify"):
        info["verify"], info["notice"] = False, ""
        store.write("relax.json", info)
        with store.LOCK:
            st = store.state()
            st["relax_cap"] = None
            store.write("state.json", st)
        store.log("ok", "Quiet Corner: Kanal ist bestätigt, lange Videos sind wieder erlaubt.")
    return None


def relax_check_uploads(cfg):
    """Prüft, ob YouTube die letzten Quiet-Corner-Videos wirklich angenommen hat. Zu lange werden abgelehnt:
    dann kürzer weitermachen und den Platz des Tages neu vergeben (Neu-Upload in kürzerer Form)."""
    import entspannung
    try:
        relax_retry_teasers(cfg)
    except Exception:
        traceback.print_exc()
    info = store.read("relax.json", {}) or {}
    today = store.now().date()
    recent = [u for u in info.get("uploads") or [] if not u.get("ok")]   # auch ältere: abgelehnte Videos sollen nicht liegen bleiben
    if not recent:
        return
    states = yt.upload_states({**cfg, "refresh_token": cfg["relax_token"]}, [u["video_id"] for u in recent])
    bad = {i: x for i, x in states.items() if x["upload"] in ("rejected", "failed")}
    info = store.read("relax.json", {}) or {}
    keep, lost, cap = [], [], None
    for u in info.get("uploads") or []:
        x = bad.get(u["video_id"])
        if x:
            lost.append(u)
            if x["reason"] == "length" or x["upload"] == "rejected":
                cap = min(cap or 10 ** 6, entspannung.next_cap(u.get("minutes") or 600))
            continue
        if states.get(u["video_id"], {}).get("upload") == "processed":
            u["ok"] = True
        keep.append(u)
    if not lost:
        store.write("relax.json", info)
        return
    for u in lost:   # kaputte Videos und ihre Teaser vom Kanal nehmen (sie lassen sich nicht abspielen)
        for vid in (u["video_id"], u.get("teaser_id")):
            if vid:
                try:
                    yt.delete_video({**cfg, "refresh_token": cfg["relax_token"]}, vid)
                except Exception as e:
                    store.log("warn", f"Quiet Corner: abgelehntes Video {vid} nicht gelöscht: {e}")
    info["uploads"] = keep
    info["rejected"] = (info.get("rejected") or [])[-20:] + [{"video_id": u["video_id"], "title": u["title"], "minutes": u.get("minutes"), "at": u["at"]} for u in lost]
    if cap and not info.get("verify"):
        info["notice"] = (f"YouTube hat ein Video wegen der Länge abgelehnt. Neue Videos sind jetzt höchstens {entspannung.dauer_text(cap)} lang. "
                          "Wenn du den Kanal auf youtube.com/verify bestätigt hast, in „Länge“ wieder eine längere wählen.")
    store.write("relax.json", info)
    with store.LOCK:
        st = store.state()
        if cap:
            st["relax_cap"] = cap
        for u in lost:   # der Platz zählt nicht als erledigt, dann baut die Zentrale sofort ein neues, kürzeres Video
            if u["at"] == st.get("relax_last") and int(st.get("relax_today_n", 1)) > 0:
                st["relax_today_n"] = int(st.get("relax_today_n", 1)) - 1
        st["relax_tried"] = None
        store.write("state.json", st)
    store.log("warn", f"Quiet Corner: {len(lost)} Video(s) von YouTube abgelehnt (zu lang). Es kommt ein kürzeres neu." if cap
              else f"Quiet Corner: {len(lost)} Video(s) von YouTube nicht angenommen.")


def relax_refresh_stats(cfg):
    """Aufrufe der Quiet-Corner-Videos (für den Lernmodus und die Übersicht)."""
    info = store.read("relax.json", {}) or {}
    ups = info.get("uploads") or []
    ids = [u["video_id"] for u in ups] + [u["teaser_id"] for u in ups if u.get("teaser_id")]
    if not ids:
        return
    if cfg["relax_token"]:
        try:
            relax_check_uploads(cfg)
        except Exception:
            traceback.print_exc()
    stats = yt.video_stats({**cfg, "refresh_token": _pixel_token(cfg)}, ids)
    info = store.read("relax.json", {}) or {}
    for u in info.get("uploads") or []:
        if u["video_id"] in stats:
            u["views"], u["likes"] = stats[u["video_id"]]["views"], stats[u["video_id"]]["likes"]
        if u.get("teaser_id") in stats:
            u["teaser_views"] = stats[u["teaser_id"]]["views"]
    en_ids = [u["en_video_id"] for u in info.get("uploads") or [] if u.get("en_video_id")]
    if en_ids and cfg.get("pxen_token"):   # Pixel Body: Aufrufe der englischen Fassung
        try:
            est = yt.video_stats({**cfg, "refresh_token": cfg["pxen_token"]}, en_ids)
            for u in info.get("uploads") or []:
                if u.get("en_video_id") in est:
                    u["en_views"] = est[u["en_video_id"]]["views"]
        except Exception as e:  # noqa: BLE001
            if yt.is_expired(e):
                pxen_connection_expired()
    info["stats_at"] = store.now().isoformat(timespec="seconds")
    store.write("relax.json", info)


def relax_worker():
    """Eigener Faden: einmal pro Tag ab der eingestellten Uhrzeit ein langes Entspannungsvideo."""
    try:
        relax_phase("")  # nach einem Neustart steht nichts mehr „in Arbeit“
    except Exception:
        pass
    while True:
        try:
            st = store.state()
            if relax_faellig(store.config(), st):
                post_relax()
        except Exception:
            traceback.print_exc()
        time.sleep(60)


def connection_expired():
    """Google nimmt den Zugang nicht mehr an: Kanal als getrennt markieren, damit die Website es anzeigt."""
    store.save_config(refresh_token="", expired=True)
    status["connect"] = {"status": "idle"}
    store.log("warn", "Die Verbindung zu YouTube ist abgelaufen. Bitte im Reiter Kanal neu verbinden.")


NACHSCHUB_NAMEN = {"seed-en": "Tiny Town Tales", "pixelkoerper": "Pixelkörper und Pixel Body", "ps1/skripte": "Schiefstadt", "ps1/lang": "die langen Videos",
                   "pc/stadt/skripte": "In this town", "pc/vergleich/skripte": "Size Ladder", "pc/technik/skripte": "Machine Marrow", "pc/durchblick/skripte": "Durchblick", "pc/hauptkanal/skripte": "Hauptkanal in 3D",
                   "pc/aura/skripte": "Held mit Superkraft"}


def sync_scripts():
    """Holt neue Skripte aus dem GitHub-Repo: seed/ (Hauptkanal), dazu die anderen Kanäle (nachschub.py). Gelesen werden main und der Zweig claude/skripte."""
    if not SCRIPTS_REPO:
        return 0

    def get(url):
        headers = {"User-Agent": "shorts-zentrale"}
        if GITHUB_TOKEN and url.startswith("https://api.github.com/"):   # raw.githubusercontent.com sagt bei einem abgelaufenen Schlüssel 404
            headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
        # GitHub antwortet manchmal kurz mit 5xx: mehrmals mit Pause versuchen
        for wait in (3, 8, 20, None):
            try:
                # Lesen gehört in den Versuch: bricht die Verbindung mitten im Text ab (IncompleteRead), wird es wiederholt
                with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code < 500 or wait is None:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, OSError):
                if wait is None:
                    raise
            time.sleep(wait)

    start_work("autor", task="Holt neue Skripte")
    try:
        listen = nachschub.listen(get, SCRIPTS_REPO)
        known = set(store.state()["known"])
        files = {}
        for item in listen.get("seed", []):
            if item["name"] not in known:
                files[item["name"]] = json.dumps(get(item["url"]), ensure_ascii=False, indent=2)
        added = store.add_scripts(files)
        store.agent_done("autor")
        if added:
            store.log("ok", f"{added} neue Skripte in die Warteschlange gelegt.", agent="autor", kind="scripts",
                      source="github")
            warm_thumbs()
        try:   # die anderen Kanäle: ein Fehler hier hält den Hauptkanal nicht auf
            import pixelkoerper
            import serverbau
            for ordner, n in nachschub.sync(get, listen, {"seed-en": en.DIR, "pixelkoerper": pixelkoerper.DIR, "ps1/skripte": serverbau.DIR, "ps1/lang": serverbau.DIR_LANG}).items():
                store.log("ok", f"{n} neue Skripte für {NACHSCHUB_NAMEN[ordner]} geholt.", agent="autor", kind="scripts", source="github")
                added += n
        except Exception as e:  # noqa: BLE001
            store.log("warn", f"Neue Skripte für die anderen Kanäle konnten nicht geladen werden: {e}", agent="autor")
        return added
    except Exception as e:
        store.agent_done("autor", error=e)
        store.log("error", f"Neue Skripte konnten nicht geladen werden: {e}", agent="autor", kind="error")
        return 0
    finally:
        stop_work("autor")


def connect_channel():
    cfg = store.config()
    try:
        code = yt.device_start(cfg["client_id"])
        status["connect"] = {"status": "code", "user_code": code["user_code"],
                             "verification_url": code.get("verification_url", "https://www.google.com/device"),
                             "expires_at": code["expires_at"]}
        token = yt.device_wait(cfg["client_id"], cfg["client_secret"], code)
        store.save_config(refresh_token=token, expired=False)
        refresh_stats()
        ch = store.read("channel.json", {}) or {}
        status["connect"] = {"status": "verbunden"}
        store.log("ok", f"Kanal verbunden: {ch.get('title', 'YouTube')}")
        apply_branding()
    except Exception as e:
        status["connect"] = {"status": "fehler", "message": str(e)}
        store.log("error", f"Kanal-Verbindung fehlgeschlagen: {e}")


def apply_branding(force=False):
    """Setzt Banner, Beschreibung und Stichwörter auf YouTube, einmal je Design-Version."""
    import branding

    cfg, st = store.config(), store.state()
    wk = cfg.get("post_hours_weekend") or cfg["post_hours"]
    version = f"{branding.VERSION}|{','.join(map(str, cfg['post_hours']))}|{','.join(map(str, wk))}"  # neue Sendezeiten = neues Banner
    if not cfg["refresh_token"] or (not force and st.get("branding_version") == version):
        return
    start_work("designer", task="Setzt Banner und Beschreibung")
    try:
        title = (store.read("channel.json", {}) or {}).get("title") or "60 Sekunden Wissen"
        banner, profile = branding.render_all(title, cfg["post_hours"], store.path("branding"))
        yt.set_branding(cfg, banner, branding.description(title, cfg["post_hours"], wk), branding.KEYWORDS)
        with store.LOCK:
            st = store.state()
            st["branding_version"] = version
            st["branding_at"] = store.now().isoformat(timespec="seconds")
            store.write("state.json", st)
        store.agent_done("designer")
        store.log("ok", "Kanal-Design gesetzt: Banner, Beschreibung und Stichwörter.", agent="designer",
                  kind="branding", source="youtube")
    except Exception as e:
        store.agent_done("designer", error=e)
        if yt.is_expired(e):
            return connection_expired()
        store.log("error", f"Kanal-Design konnte nicht gesetzt werden: {e}", agent="designer", kind="error")
    finally:
        stop_work("designer")


def warm_thumbs():
    """Erstellt fehlende Vorschaubilder im Hintergrund, damit die Website sofort Bilder zeigt."""
    from make_short import render_thumbnail
    for f in store.queue_files() + glob.glob(store.path("posted", "*.json")):
        try:
            spec = store.load_spec(f)
            target = store.path("thumbs", spec["slug"] + ".jpg")
            if not os.path.exists(target):
                render_thumbnail(spec, target)
        except Exception as e:
            print(f"Vorschaubild fehlgeschlagen ({f}): {e}", flush=True)


def community_posts():
    import community
    cfg = store.config()
    posted = store.posted_items()
    planned = [sp for _, sp in store.planned_queue(posted)]
    return community.overview(store, posted, planned, store.read("channel.json", None) or {}, cfg["post_hours"],
                              firma=store.firma_hour(cfg) is not None)["posts"]


def watermark_file():
    import community
    file = store.path("branding", "wasserzeichen.png")
    if not os.path.exists(file):
        os.makedirs(os.path.dirname(file), exist_ok=True)
        community.watermark().save(file, optimize=True)
    return file


def set_watermark():
    """Lädt das Wasserzeichen für lange Videos auf YouTube hoch (nur auf Knopfdruck)."""
    cfg = store.config()
    with working("designer", task="Setzt das Wasserzeichen"):
        yt.set_watermark(cfg, watermark_file())
    with store.LOCK:
        st = store.state()
        st["watermark_at"] = store.now().isoformat(timespec="seconds")
        store.write("state.json", st)
    store.log("ok", "Wasserzeichen gesetzt. Es erscheint unten rechts in langen Videos.", agent="designer",
              kind="branding", source="youtube")


def background(fn, *args):
    threading.Thread(target=fn, args=args, daemon=True).start()


social_lock = threading.Lock()


def post_social():
    """Je Plattform höchstens ein Short pro Durchgang (siehe social.py). Nie zwei Durchgänge gleichzeitig."""
    if not social_lock.acquire(blocking=False):
        return
    try:
        social.run_once()
        tiktok_konten.run_once()
    finally:
        social_lock.release()
    try:  # Zahlen für den Reiter „Insta & TikTok“ (höchstens alle 6 Stunden, siehe social.STATS_EVERY)
        if social.summary()["buffer"]["connected"] or social.load()["instagram"]["token"]:
            social.refresh_stats()
    except Exception as e:  # nie den Planer stören
        store.log("error", f"Insta/TikTok-Zahlen: {e}")


vorbilder_lock = threading.Lock()
_vb_try = [0.0]   # letzter Versuch (ohne Netz nicht alle 30 s neu probieren)


def refresh_vorbilder():
    if not vorbilder_lock.acquire(blocking=False):
        return
    _vb_try[0] = time.time()
    try:
        ours = [u.get("title", "") for u in reversed(store.state().get("uploads", []))
                if u.get("channel") != "clips" and not u.get("lang")]
        vorbilder.refresh(ours[:40])
    finally:
        vorbilder_lock.release()


def scheduler():
    last_stats = last_sync = last_analytics = last_whop = last_social = last_binge = 0.0
    last_vorschlag = time.time() - (vorschlaege.EVERY_HOURS - 0.1) * 3600  # erster Lauf ca. 6 Min. nach dem Start
    while True:
        try:
            if time.time() - last_whop > whop.REFRESH_HOURS * 3600:
                last_whop = time.time()
                if whop.load():
                    background(whop.refresh)
            if time.time() - last_vorschlag > vorschlaege.EVERY_HOURS * 3600:
                last_vorschlag = time.time()
                background(vorschlaege.refresh)
            cfg = store.config()
            ag = agents.settings(cfg)
            if cfg["refresh_token"]:
                slot = store.due_slot() if ag["publisher"]["on"] else None
                if slot and post_abgabe(slot):
                    pass  # Platz ab Nr. X ging an Clipi (Content-Rewards-Clip)
                elif slot and store.long_on(cfg) and ganze.cut_due() and post_ganze_cut(slot):
                    pass  # Ausschnitt aus der ganzen Geschichte (1 pro Tag)
                elif slot and store.ready_items():
                    post_ready(slot)  # fertiger Short aus dem Vorrat: nur hochladen, auch wenn gerade etwas rendert
                elif slot and not status["busy"]:
                    post_next(slot)
                # Firmen-Folge und langes Video rendern im Hintergrund, damit Sendeplätze weiterlaufen
                fslot = store.due_firma(store.firma_hour(cfg)) if ag["publisher"]["on"] else None
                if fslot and not status["busy"] and not work_lock.locked():
                    background(post_next, fslot, False, False, True)  # Firmen-Spiel: zusätzlich zu den normalen
                lslot = store.due_long(store.long_per_week(cfg, ag["publisher"])) if ag["publisher"]["on"] else None
                long_ok = ag["publisher"]["on"] and store.long_on(cfg)   # seit 05.12. pausiert (Schalter lang_on)
                if long_ok and zusammenschnitt.due():
                    background(run_wochenschnitt)  # Sonntag: Zusammenschnitt der besten Shorts statt des langen Videos
                if long_ok and ganze.due():
                    background(run_ganze)  # Samstag: die ganze Geschichte statt des normalen langen Videos
                if lslot and ganze.active():
                    lslot = None   # gehört heute der ganzen Geschichte (klappt sie nicht, kommt das normale lange Video)
                if lslot and not fslot and not status["busy"] and not work_lock.locked():
                    background(post_next, lslot, False, True)
                if time.time() - last_stats > ag["analyst"]["minutes"] * 60:  # kostet kaum API-Quote
                    refresh_stats()
                    if ag["designer"]["on"]:
                        apply_branding()
                    last_stats = time.time()
            if comments.load()["settings"]["on"]:
                background(check_comments)
            if cfg["refresh_token"] and time.time() - last_binge > 5 * 60:  # Frage-Kommentar + Geschichten-Playlist
                last_binge = time.time()
                background(run_binge)
            if vorbilder.due() and time.time() - _vb_try[0] > 3600:  # Vorbilder: neueste Titel und Aufrufe (öffentlicher RSS-Feed, keine Quote)
                background(refresh_vorbilder)
            if time.time() - last_social > 5 * 60:  # die besten Shorts zu Instagram (Reel) und TikTok (Entwurf)
                last_social = time.time()
                background(post_social)
            if cfg["analytics_token"] and time.time() - last_analytics > ag["zuschauer"]["hours"] * 3600:
                last_analytics = time.time()
                refresh_analytics()
            if ag["autor"]["on"] and time.time() - last_sync > ag["autor"]["hours"] * 3600:
                sync_scripts()
                last_sync = time.time()
        except Exception:
            traceback.print_exc()
        time.sleep(30)


# --- Website -----------------------------------------------------------------

FALSCHE_ADRESSE = ("Diese Adresse kennt die Shorts-Zentrale nicht. Bitte öffne sie über die Adresse deines Servers im Heimnetz, "
                   "zum Beispiel mit der IP-Adresse und :8090 dahinter.")


class Handler(BaseHTTPRequestHandler):
    server_version = "ShortsZentrale"

    def log_message(self, *args):
        pass

    def authorized(self):
        if not PASSWORD:
            return True
        expected = "Basic " + base64.b64encode(f"admin:{PASSWORD}".encode()).decode()
        given = self.headers.get("Authorization") or ""
        if secrets.compare_digest(given.encode(), expected.encode()):
            return True
        if given:   # falsches Passwort: Durchprobieren ausbremsen
            time.sleep(1)
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Shorts-Zentrale"')
        self.end_headers()
        return False

    def adresse_ok(self):
        """Wurde die Zentrale über ihre eigene Adresse geöffnet? Eine fremde Webseite kann ihren Namen auf eine Adresse im Heimnetz umbiegen
        (DNS-Rebinding) und sähe dann aus wie die Zentrale. IP-Adressen und Namen aus dem Heimnetz kann sie nicht nachmachen.
        Mit gesetztem PASSWORD ist das egal, dann kommt niemand ohne Passwort rein. Eigener Name im Internet: ERLAUBTE_HOSTS=name1,name2."""
        host = (self.headers.get("Host") or "").strip().lower()
        if PASSWORD or not host:          # Browser schicken Host immer mit
            return True
        name = urllib.parse.urlsplit("//" + host).hostname or ""
        try:
            ipaddress.ip_address(name)
            return True
        except ValueError:
            pass
        name = name.rstrip(".")
        eigene = {urllib.parse.urlsplit(store.config().get("base_url") or "").hostname or ""}
        eigene |= {n.strip().lower() for n in os.environ.get("ERLAUBTE_HOSTS", "").split(",")}
        return bool(name) and ("." not in name or name.endswith((".local", ".lan", ".home", ".internal", ".home.arpa", ".fritz.box", ".localhost"))
                               or name in eigene)

    def fremde_seite(self):
        """Kommt der Befehl von einer anderen Webseite (CSRF)? Browser schicken bei jedem POST „Origin“ mit, Programme (PC, ntfy) nicht."""
        origin = self.headers.get("Origin")
        if not origin:
            return False
        eigene = {(self.headers.get(k) or "").strip().lower() for k in ("Host", "X-Forwarded-Host")} - {""}
        return urllib.parse.urlsplit(origin).netloc.lower() not in eigene

    def wegwerfen(self, n):
        """Anfrage zu Ende lesen, ohne sie zu behalten (sonst bricht die Verbindung ab, bevor die Antwort ankommt)."""
        while n > 0:
            teil = self.rfile.read(min(n, 65536))
            if not teil:
                break
            n -= len(teil)

    def send(self, code, body, ctype="application/json; charset=utf-8", cache="no-store"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def send_file(self, path, ctype, download=None, ext="mp4"):
        """Datei mit Range-Unterstützung (damit man im Video-Player spulen kann)."""
        size = os.path.getsize(path)
        start, end, code = 0, size - 1, 200
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", (self.headers.get("Range") or "").strip())
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            code = 206
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-cache")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download:
            safe = re.sub(r"[^A-Za-z0-9._-]+", "-", download).strip("-") or "clip"
            self.send_header("Content-Disposition", f"attachment; filename=\"{safe}.{ext}\"; "
                             f"filename*=UTF-8''{urllib.parse.quote(download)}.{ext}")
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(left, 256 * 1024))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.path.startswith("/webhook/"):
            return self.send(200, {"ok": True, "info": "Shorts-Zentrale: Video-Webhook. Videos per POST schicken."})
        if not self.adresse_ok():
            return self.send(403, FALSCHE_ADRESSE, "text/plain; charset=utf-8")
        p = self.path.split("?")[0]
        if p == "/anruf":            # Anruf-Seite: ohne Passwort, sie zeigt nur etwas, wenn der Einmal-Code aus der Nachricht stimmt
            return self.send(200, open(os.path.join(HERE, "docs", "anruf.html"), "rb").read(), "text/html; charset=utf-8")
        if p == "/anruf/film":       # Vorschau des Videos, nach dem gefragt wird, auch nur mit dem Code
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            nr = q.get("n", ["0"])[0]
            datei = anruf.video(q.get("c", [""])[0], int(nr)) if re.fullmatch(r"\d", nr) else None
            return self.send_file(datei, "video/mp4") if datei else self.send(404, {"error": "Nicht gefunden"})
        if re.fullmatch(r"/anruf/[a-z0-9-]{2,30}\.(mp3|jpg|png|webmanifest)", p):       # Stimme und Bilder der Anruf-Seite, dieselben Dateien liegen auf der Homepage
            datei = os.path.join(HERE, "docs", *p.split("/"))
            art = {"mp3": "audio/mpeg", "jpg": "image/jpeg", "png": "image/png"}.get(p.rsplit(".", 1)[1], "application/manifest+json")
            return self.send_file(datei, art) if os.path.exists(datei) else self.send(404, {"error": "Nicht gefunden"})
        if not self.authorized():
            return
        if p in ("/", "/index.html"):
            page = PAGE_HEAD + open(os.path.join(WEB, "index.html"), encoding="utf-8").read() + "</body></html>"
            return self.send(200, page, "text/html; charset=utf-8")
        if p.startswith("/static/"):
            return self.static_file(p[len("/static/"):])
        if p in ("/icon.png", "/favicon.ico"):
            return self.send(200, open(os.path.join(WEB, "icon.png"), "rb").read(), "image/png", cache="max-age=86400")
        if p.startswith("/relax-brand/"):
            name = p[len("/relax-brand/"):]
            if not re.fullmatch(r"(quiet-corner|wissen|pixel-de|pixel-en)-(banner-[ABC]\.jpg|profil-[ABC]\.png|kanaltext\.txt|wasserzeichen\.png)", name):
                return self.send(404, {"error": "Nicht gefunden"})
            try:
                file = relax_brand_files().get(name)
                if not file:
                    return self.send(404, {"error": "Nicht gefunden"})
            except Exception as e:
                return self.send(500, {"error": f"Bilder konnten nicht gebaut werden: {e}"})
            typ = {"jpg": "image/jpeg", "png": "image/png", "txt": "text/plain; charset=utf-8"}[name.rsplit(".", 1)[1]]
            return self.send(200, open(file, "rb").read(), typ, cache="max-age=3600")
        if p == "/api/durchblick/liste":
            import durchblick_inbox as di
            return self.send(200, di.overview())
        if p.startswith("/durchblick/video/") and p.endswith(".mp4"):
            import durchblick_inbox as di
            name = p[len("/durchblick/video/"):-4]
            if not di.valid_name(name) or not os.path.exists(di.video_path(name)):
                return self.send(404, {"error": "Nicht gefunden"})
            return self.send_file(di.video_path(name), "video/mp4")
        if p == "/api/pc/bild":            # kleines Bild: letztes vom PC (ohne name) oder aus einem Video in der Annahmestelle
            import pc_status
            name = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("name", [""])[0]
            bild = pc_status.bild_von(name)
            if not bild:
                return self.send(404, {"error": "Nicht gefunden"})
            return self.send(200, open(bild, "rb").read(), "image/jpeg", cache="max-age=86400")
        if p == "/api/pc/bogen":           # Bilder-Übersicht: ein ganzes Video auf einen Blick
            import pc_status
            bogen = pc_status.bogen_von(urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("name", [""])[0])
            return self.send(200, open(bogen, "rb").read(), "image/jpeg", cache="max-age=86400") if bogen else self.send(404, {"error": "Nicht gefunden"})
        if p == "/api/pc/profil":          # neues Profilbild eines Kanals (assets/pc-kanaele), klein für die Zentrale
            bild = profil_klein(urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("id", [""])[0])
            return self.send(200, bild, "image/png", cache="max-age=3600") if bild else self.send(404, {"error": "Nicht gefunden"})
        if p == "/api/dashboard":
            remember_base(self.headers.get("Host"))
            if time.time() - _last_refresh[0] > 5 * 60:  # Website offen: Aufrufe frisch holen
                _last_refresh[0] = time.time()
                background(refresh_stats)
            dash = store.dashboard({"busy": status["busy"], "connect": status["connect"], "connect_clip": status["connect_clip"], "connect_relax": status["connect_relax"], "connect_en": status["connect_en"], "connect_pxen": status["connect_pxen"],
                                                   "connect_xk": status["connect_xk"], "xk": store.xk_state(), **_pc_lage(), "stimmen_ziele": stimmen_targets(store.config()),
                                                   "version": VERSION, "oauth_page": OAUTH_PAGE,
                                                   "live_seq": live_since(10 ** 12)["seq"], "whop": whop.summary(), "einreichen": store._safe(einreichen.overview, {}),
                                                   "vorschlaege": store._safe(vorschlaege.overview, {}),
                                                   "social": social.summary(), "social_view": social.overview(), "tiktok_konten": store._safe(tiktok_konten.overview, {}) or {}, "vorbilder": vorbilder.summary(),
                                                   "mia": store._safe(mia.summary, {}) if store.config().get("mia_on") else {"aus": True}},
                                                  working=tasks_now(), repo=bool(SCRIPTS_REPO))
            dash["ki"] = store._safe(lambda: ki.summary(store), {})  # KI-Team (17.12.2026), vor dem Ablauf, damit die KI-Bahn stimmt
            dash["ablauf"] = store._safe(lambda: ablauf.build(dash, store.now()), {})  # Ablauf-Übersicht wie n8n (12.12.2026)
            LAST["ablauf"] = dash["ablauf"]  # für den Knopf „Beheben“ (17.12.2026)
            dash["laeuft"] = store._safe(lambda: laeuft.zeigen(dash["ablauf"].get("kanaele") or []), {})  # Seite „Was läuft“ (24.12.2026)
            dash["hilfe"] = (store.read("hilfe.json", []) or [])[-5:]
            dash["kunden_offen"] = store._safe(kunden.offen, {})   # nur zwei Zahlen für den Schalter, alles andere bleibt in #kunden
            return self.send(200, dash)
        if p == "/api/kunden":
            return self.send(200, {**kunden.uebersicht(seite=briefkasten.SEITE), "drive": {**briefkasten.stand(), "anmeldung": bool(OAUTH_PAGE and store.config().get("analytics_client_id"))}})
        m = re.fullmatch(r"/kunden/(clip|bild)/([a-z0-9-]+)\.(?:mp4|jpg)", p)
        if m:
            return self.kunden_datei(m.group(1), m.group(2))
        if p == "/api/kunden/qr.svg":
            try:
                k = kunden.kunde(self.frage("id"))
            except KeyError:
                return self.send(404, {"error": "Diesen Kunden gibt es nicht."})
            return self.send(200, push.qr_svg(f"{briefkasten.SEITE}#{k['code']}"), "image/svg+xml")
        if p == "/api/live":
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            try:
                since = int(q.get("since", ["0"])[0])
            except ValueError:
                since = 0
            return self.send(200, live_since(since))
        m = re.fullmatch(r"/api/clip/([a-z0-9-]+)/(\d+)\.(mp4|jpg)", p)
        if m:
            return self.clip_file(m.group(1), int(m.group(2)), m.group(3))
        if p == "/api/voice-sample.wav":
            return self.voice_sample()
        if p == "/api/preview.jpg":
            return self.preview()
        if p == "/api/analytics/callback":
            return self.analytics_callback()
        if p == "/api/tiktok/callback":
            return self.tiktok_callback()
        if p == "/api/social/paket.zip":  # beste Shorts + Texte, zum Planen ohne Entwickler-App
            dest = store.path("share", "paket.zip")
            try:
                social.build_package(dest)
            except ValueError as e:
                return self.send(404, {"error": str(e)})
            return self.send_file(dest, "application/zip", download="shorts-fuer-insta-und-tiktok", ext="zip")
        m = re.fullmatch(r"/api/share/([A-Za-z0-9_-]+)\.mp4", p)
        if m:
            u = next((x for x in store.state()["uploads"] if x.get("video_id") == m.group(1)), None)
            if not u or not os.path.exists(store.share_path(m.group(1))):
                return self.send(404, {"error": "Video nicht mehr gespeichert"})
            return self.send_file(store.share_path(m.group(1)), "video/mp4", download=u["title"])
        m = re.fullmatch(r"/api/community/([a-z]+-[0-9a-f]{10})\.png", p)
        if m:
            return self.community_image(m.group(1))
        if p == "/api/push/qr.svg":
            topic = push.settings()["topic"]
            if not topic:
                return self.send(404, {"error": "Noch kein Thema"})
            return self.send(200, push.qr_svg(push.subscribe_url(topic)), "image/svg+xml")
        if p == "/api/watermark.png":
            return self.send_png(watermark_file(), "60-sekunden-wissen-wasserzeichen.png")
        m = re.fullmatch(r"/api/thumbx/([a-z0-9-]+)-([AB])\.jpg", p)
        if m:
            return self.custom_thumb(m.group(1), m.group(2))
        m = re.fullmatch(r"/api/thumb/([a-z0-9-]+)\.jpg", p)
        if m:
            return self.thumb(m.group(1))
        self.send(404, {"error": "Nicht gefunden"})

    def send_png(self, path, name):
        data = open(path, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(data)

    def community_image(self, pid):
        """Bild eines Community-Post-Vorschlags, zum Herunterladen und in YouTube Studio hochladen."""
        import community

        post = next((x for x in community_posts() if x["id"] == pid and x["type"] == "bild"), None)
        if not post:
            return self.send(404, {"error": "Dieser Vorschlag ist nicht mehr aktuell. Bitte Seite neu laden."})
        file = store.path("community", pid + ".png")
        if not os.path.exists(file):
            os.makedirs(os.path.dirname(file), exist_ok=True)
            title = (store.read("channel.json", {}) or {}).get("title") or "60 Sekunden Wissen"
            community.render(post, title).save(file)
        self.send_png(file, f"community-{post['image']}-{store.now():%Y-%m-%d}.png")

    def analytics_callback(self):
        """Google hat über die Weiterleitungsseite einen Code geschickt: gegen einen Zugang tauschen."""
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        nonce = (q.get("state", [""])[0]).split(".")[0]
        ok = nonce and status["oauth_states"].pop(nonce, None)
        kanal = ok.get("kanal") if isinstance(ok, dict) else None
        if isinstance(ok, dict) and ok.get("drive"):
            return self.drive_callback(q)
        if kanal:
            return self.zahlen_callback(kanal, q)
        note = ""
        if q.get("error"):
            note = "abgebrochen"
        elif not ok:
            note = "ungueltig"
        else:
            cfg = store.config()
            try:
                token, scopes = yt.analytics_exchange(cfg["analytics_client_id"], cfg["analytics_client_secret"],
                                                      OAUTH_PAGE, q.get("code", [""])[0])
                store.save_config(analytics_token=token, analytics_scopes=scopes)
                comments_reset_access()
                store.write("analytics.json", {**store.read("analytics.json", {"videos": {}}), "error": None})
                store.log("ok", "Zuschauer-Daten verbunden. Die ersten Werte kommen in den nächsten Minuten.")
                background(refresh_analytics)
                note = "ok"
            except Exception as e:
                store.log("error", f"Zuschauer-Daten: Verbindung fehlgeschlagen: {e}")
                note = "fehler"
        self.send_response(303)
        self.send_header("Location", f"/?analytics={note}#zuschauer")
        self.end_headers()

    def drive_callback(self, q):
        """Google Drive für Kundenvideos: eigener Zugang, die Zuschauer-Daten bleiben, wie sie sind."""
        note = "abgebrochen"
        if not q.get("error"):
            try:
                cfg = store.config()
                note = "ok" if briefkasten.verbinden(*yt.analytics_exchange(cfg["analytics_client_id"], cfg["analytics_client_secret"], OAUTH_PAGE, q.get("code", [""])[0])) else "pruefen"
            except ValueError:
                note = "haken"
            except Exception as e:  # noqa: BLE001
                store.log("error", f"Google Drive: Verbindung fehlgeschlagen ({type(e).__name__})")
                note = "fehler"
        self.send_response(303)
        self.send_header("Location", f"/?drive={note}#kunden")
        self.end_headers()

    def frage(self, feld):
        return urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get(feld, [""])[0]

    def kunden_datei(self, art, cid):
        try:
            c = kunden.clip(cid)
        except KeyError:
            return self.send(404, {"error": "Nicht gefunden"})
        pfad = c.get("datei" if art == "clip" else "bild") and kunden.pfad(c, c["datei" if art == "clip" else "bild"])
        if not pfad or not os.path.exists(pfad):
            return self.send(404, {"error": "Nicht mehr gespeichert"})
        if art == "bild":
            return self.send(200, open(pfad, "rb").read(), "image/jpeg", cache="max-age=3600")
        self.send_file(pfad, "video/mp4", download=c["titel"] if self.frage("download") else None)

    def kunden_upload(self):
        """Video, das Julius selbst für einen Kunden hochlädt (Datei als Body)."""
        n = int(self.headers.get("Content-Length") or 0)
        gelesen = [0]
        strom = types.SimpleNamespace(read=lambda k: gelesen.append(len(s := self.rfile.read(k))) or s)
        try:
            v = kunden.annehmen(self.frage("kunde"), strom, n, self.frage("filename"), self.frage("notiz"))
        except (KeyError, ValueError) as e:
            self.wegwerfen(n - sum(gelesen))   # sonst sieht der Browser nur „Verbindung weg“ statt der Meldung
            return self.send(404 if isinstance(e, KeyError) else 400, {"error": "Diesen Kunden gibt es nicht." if isinstance(e, KeyError) else str(e)})
        _kunden_schnitt_neu.set()
        self.send(200, {"ok": True, "id": v["id"]})

    def kunden_post(self, was, d):
        """Alle Knöpfe im Bereich Kunden. Unbekannte Kunden, Videos und Clips: 404, falsche Eingaben: 400 mit einem klaren Satz."""
        id_ = str(d.get("id") or "")
        try:
            if was == "neu":
                k = kunden.neu(d.get("name"), d.get("aufruf") or "", d.get("text") or "")
                briefkasten.wecken()
                return self.send(200, {"ok": True, "id": k["id"]})
            if was == "aendern":
                if not isinstance(d.get("felder"), dict):
                    raise ValueError("Es gibt nichts zu ändern.")
                kunden.aendern(id_, d["felder"])
            elif was == "link":
                kunden.neuer_code(id_)
                briefkasten.wecken()
            elif was == "loeschen":
                k, hinweis = kunden.kunde(id_), ""
                kunden.loeschen(id_)
                briefkasten.wecken()
                try:
                    briefkasten.kunde_weg(k)
                except briefkasten.Fehler:
                    hinweis = "Der Ordner dieses Kunden liegt noch in deinem Google Drive unter „Kundenvideos“. Bitte dort von Hand löschen."
                return self.send(200, {"ok": True, "hinweis": hinweis})
            elif was == "buffer":
                if d.get("key"):
                    kunden.buffer_verbinden(id_, str(d["key"]).strip())
                else:
                    kunden.buffer_trennen(id_)
            elif was == "video":
                fn = {"nochmal": kunden.video_nochmal, "loeschen": kunden.video_loeschen}.get(d.get("was"))
                if not fn:
                    raise ValueError("Das geht hier nicht.")
                fn(id_)
                _kunden_schnitt_neu.set()
            elif was == "clip":
                self.kunden_clip(id_, d)
            elif was == "drive":
                return self.kunden_drive(d)
            else:
                return self.send(404, {"error": "Nicht gefunden"})
        except KeyError:
            return self.send(404, {"error": "Das gibt es nicht mehr. Bitte die Seite neu laden."})
        except (ValueError, TypeError) as e:
            return self.send(400, {"error": str(e) if isinstance(e, ValueError) else "Ungültige Angabe."})
        self.send(200, {"ok": True})

    def kunden_clip(self, cid, d):
        was = d.get("was")
        if was == "aendern":
            kunden.clip_aendern(cid, {f: d[f] for f in ("titel", "text") if f in d})
        elif was == "neubauen":
            kunden.umbauen(cid, d.get("haken"), d.get("worte"))
            _kunden_schnitt_neu.set()
        elif was in ("freigeben", "jetzt"):
            kunden.freigeben(cid, sofort=was == "jetzt")
            _kunden_neu.set()
        elif was in ("ablehnen", "zurueck"):
            (kunden.ablehnen if was == "ablehnen" else kunden.zuruecknehmen)(cid)
        else:
            raise ValueError("Das geht hier nicht.")

    def kunden_drive(self, d):
        if d.get("was") == "trennen":
            briefkasten.trennen()
            return self.send(200, {"ok": True})
        if d.get("was") == "test":
            return self.send(200, {"ok": briefkasten.selbsttest()})
        cfg, origin = store.config(), str(d.get("origin", ""))
        if not (cfg["analytics_client_id"] and cfg["analytics_client_secret"] and OAUTH_PAGE):
            raise ValueError("Zuerst die Google-Anmeldung unter Auswertung > Zuschauer einrichten.")
        if d.get("was") != "start" or not re.fullmatch(r"https?://[\w.\-\[\]:]+", origin):
            raise ValueError("Ungültige Adresse.")
        nonce = secrets.token_urlsafe(16)
        status["oauth_states"] = {**dict(list(status["oauth_states"].items())[-5:]), nonce: {"origin": origin, "drive": True}}
        state = nonce + "." + base64.urlsafe_b64encode(origin.encode()).decode().rstrip("=")
        self.send(200, {"url": yt.analytics_auth_url(cfg["analytics_client_id"], OAUTH_PAGE, state, briefkasten.SCOPE)})

    def zahlen_callback(self, kanal, q):
        """Zuschauer-Zahlen eines weiteren Kanals (dranbleiben.py): nur merken, wenn bei Google der richtige Kanal gewählt wurde."""
        cfg, note, mehr = store.config(), "abgebrochen", ""
        if not q.get("error"):
            try:
                cid, secret = cfg["analytics_client_id"], cfg["analytics_client_secret"]
                token, scopes = yt.analytics_exchange(cid, secret, OAUTH_PAGE, q.get("code", [""])[0])
                if yt.ANALYTICS_SCOPE not in scopes:
                    raise RuntimeError("Bei Google fehlte ein Haken")
                ch, soll = yt.channel({**cfg, "refresh_token": token, "client_id": cid, "client_secret": secret}), dranbleiben.youtube_id(kanal)
                if not soll or ch["id"] != soll:
                    note, mehr = "falsch", ch.get("title", "")
                else:
                    dranbleiben.merken(kanal, token, soll)
                    laeuft.frisch()
                    store.log("ok", f"Zuschauer-Zahlen freigegeben: {ch.get('title', kanal)}. Die ersten Werte kommen in den nächsten Minuten.")
                    background(zahlen_holen)
                    note = "ok"
            except Exception as e:  # noqa: BLE001
                store.log("error", f"Zuschauer-Zahlen {kanal}: Freigabe fehlgeschlagen: {str(e)[:200]}")
                note = "fehler"
        self.send_response(303)
        self.send_header("Location", "/?" + urllib.parse.urlencode({"zahlen": note, "kanal": kanal, **({"war": mehr[:60]} if mehr else {})}) + "#zentrale/laeuft")
        self.end_headers()

    def voice_sample(self):
        """Ein Satz mit dem eingestellten Sprechtempo, zum Probehören im Panel des Sprechers."""
        import io
        import wave

        import numpy as np
        from piper import SynthesisConfig

        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        ag = agents.settings(store.config())
        try:
            tempo = agents.validate("sprecher", {"tempo": q.get("tempo", [ag["sprecher"]["tempo"]])[0]})["tempo"]
        except ValueError:
            tempo = ag["sprecher"]["tempo"]
        voice = tts()
        cfg = SynthesisConfig(length_scale=round(agents.BASE_SPEED * 100 / tempo, 3))
        text = "Hallo! So klingt die Stimme deiner Shorts mit diesem Sprechtempo."
        conf = store.config()
        which = q.get("fish", [""])[0]
        eleven = q.get("eleven", [""])[0]
        if eleven and conf.get("eleven_key"):  # Hörprobe der ElevenLabs-Stimme (normal oder warm)
            vid = (conf.get("eleven_voice_warm") if eleven == "warm" else "") or conf.get("eleven_voice")
            if not vid:
                return self.send(400, {"error": "Bitte zuerst eine Stimme eintragen."})
            try:
                with working("sprecher", task="Spricht eine Hörprobe mit ElevenLabs"):
                    audio = elevenlabs.speak("Vor hundertfünfzig Jahren hämmert ein Golfer absichtlich Dellen in seinen "
                                             "neuen Ball. Siehst du, genau deshalb fliegt er weiter.", conf["eleven_key"],
                                             vid, voice.config.sample_rate)
            except Exception as e:
                return self.send(502, {"error": str(e)})
        elif which and conf.get("fish_key"):  # Hörprobe der Fish-Audio-Stimme (normal oder dunkel)
            import fishtts
            vid = {"dark": conf.get("fish_voice_dark"), "warm": conf.get("fish_voice_warm")}.get(which) or conf.get("fish_voice")
            if not vid:
                return self.send(400, {"error": "Bitte zuerst eine Stimme eintragen."})
            try:
                with working("sprecher", task="Spricht eine Hörprobe mit Fish Audio"):
                    audio = fishtts.speak("Hallo! So klingt die neue Stimme deiner Shorts.", conf["fish_key"], vid,
                                          voice.config.sample_rate)
            except Exception as e:
                return self.send(502, {"error": str(e)})
        elif q.get("stimme", [""])[0]:  # Hörprobe einer Cartoon-Stimme (z. B. die freundliche für Geschichten)
            import make_short
            name = q["stimme"][0]
            if name not in make_short.VOICES:
                return self.send(400, {"error": "Diese Stimme gibt es nicht."})
            pitch, slower, _ = make_short.VOICES[name]
            story = "Meine Oma hat mir einen alten Schlüssel geschenkt. Sie hat nur gelächelt und gesagt: Du wirst schon sehen."
            with working("sprecher", task="Spricht eine Hörprobe"):
                audio = make_short.speak_piper(voice, story, name, length_scale=cfg.length_scale * slower * pitch)
                audio = make_short.voice_color(audio, voice.config.sample_rate, name)
        else:
            with working("sprecher", task="Spricht eine Hörprobe"):
                audio = np.concatenate([c.audio_float_array for c in voice.synthesize(text, syn_config=cfg)])
        buf = io.BytesIO()
        with wave.open(buf, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(voice.config.sample_rate)
            f.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
        self.send(200, buf.getvalue(), "audio/wav")

    def preview(self):
        """Bild aus dem nächsten Video mit dem Look, den das Video-Studio gerade wählen würde."""
        import io

        from make_short import Scene, estimated_timings

        planned = store.planned_queue()
        if not planned:
            return self.send(404, {"error": "Die Warteschlange ist leer."})
        spec = planned[0][1]
        look = agents.apply_look(store.next_look(), agents.settings(store.config()))
        spec = {**spec, **look}
        timings, total = estimated_timings(spec)
        with working("studio", task="Rendert eine Vorschau"):
            img = Scene(spec, timings, total).frame(min(2.2, timings[0][1]))
        buf = io.BytesIO()
        img.resize((540, 960)).save(buf, "JPEG", quality=86)
        self.send(200, buf.getvalue(), "image/jpeg")

    def clip_file(self, cid, n, ext):
        try:
            c = clips.load(cid)
            clip = next(x for x in c["clips"] if x["n"] == n)
            path = clips.clip_path(c, clip, ext)
        except (OSError, ValueError, StopIteration):
            return self.send(404, {"error": "Clip nicht gefunden"})
        if not os.path.exists(path):
            return self.send(404, {"error": "Clip nicht gefunden"})
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        if ext == "jpg":
            return self.send(200, open(path, "rb").read(), "image/jpeg", cache="max-age=3600")
        self.send_file(path, "video/mp4", download=clip["title"] if q.get("download") else None)

    STATIC_TYPES = {".js": "text/javascript; charset=utf-8", ".html": "text/html; charset=utf-8",
                    ".css": "text/css; charset=utf-8", ".woff2": "font/woff2", ".jpg": "image/jpeg",
                    ".png": "image/png", ".svg": "image/svg+xml", ".txt": "text/plain; charset=utf-8"}

    def static_file(self, rel):
        """Feste Dateien der Website (HyperFrames-Player, Film, Schriften) aus web/static."""
        ext = os.path.splitext(rel)[1].lower()
        root = os.path.realpath(os.path.join(WEB, "static"))
        path = os.path.realpath(os.path.join(root, rel))
        if (not re.fullmatch(r"[A-Za-z0-9._/-]+", rel) or ".." in rel.split("/")
                or not path.startswith(root + os.sep) or ext not in self.STATIC_TYPES or not os.path.isfile(path)):
            return self.send(404, {"error": "Nicht gefunden"})
        with open(path, "rb") as f:
            return self.send(200, f.read(), self.STATIC_TYPES[ext], cache="max-age=86400")

    def thumb(self, slug):
        if slug.startswith("clip-"):  # geposteter Clip: Vorschaubild aus der Kampagne
            file = clips.thumb_file(slug)
            if file and os.path.exists(file):
                return self.send(200, open(file, "rb").read(), "image/jpeg", cache="max-age=86400")
            return self.send(404, {"error": "Unbekanntes Video"})
        file = store.path("thumbs", slug + ".jpg")
        if not os.path.exists(file):
            spec = store.find_spec(slug)
            if not spec:
                return self.send(404, {"error": "Unbekanntes Video"})
            from make_short import render_thumbnail
            render_thumbnail(spec, file)
        self.send(200, open(file, "rb").read(), "image/jpeg", cache="max-age=86400")

    def custom_thumb(self, slug, variant):
        """Eigenes Thumbnail (Variante A oder B). Fehlt es, baut die App es jetzt (dauert ein paar Sekunden)."""
        file = store.thumb_path(slug, variant)
        if not os.path.exists(file):
            spec = store.find_spec(slug)
            if not spec:
                return self.send(404, {"error": "Unbekanntes Video"})
            with thumb_lock:
                if not os.path.exists(file):
                    import thumbnail
                    thumbnail.build(spec, os.path.dirname(file))
        self.send(200, open(file, "rb").read(), "image/jpeg", cache="max-age=600")

    def tiktok_callback(self):
        """TikTok hat über die Weiterleitungsseite einen Code geschickt (state beginnt mit "tt-")."""
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        nonce = (q.get("state", [""])[0]).split(".")[0]
        ok = nonce.startswith("tt-") and status["oauth_states"].pop(nonce, None)
        if q.get("error"):
            note = "abgebrochen"
        elif not ok:
            note = "ungueltig"
        else:
            try:
                social.tt_exchange(q.get("code", [""])[0], OAUTH_PAGE)
                store.log("ok", "TikTok verbunden. Die besten Shorts kommen ab jetzt als Entwurf in deine TikTok-App.")
                note = "ok"
            except Exception as e:
                store.log("error", f"TikTok: Verbindung fehlgeschlagen: {e}")
                note = "fehler"
        self.send_response(303)
        self.send_header("Location", f"/?tiktok={note}#kanal")
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path == "/webhook/video":
            return webhook_video(self)
        if path == "/ki/antwort":   # Knopf Ja/Nein aus der ntfy-Nachricht: ohne Passwort, nur mit Einmal-Code des Vorschlags
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 2048:   # ohne Passwort erreichbar: nur kleine Anfragen lesen
                    return self.send(413, {"error": "Zu groß."})
                data = json.loads(self.rfile.read(n) or b"{}") if n else {}
                if not isinstance(data, dict):
                    raise ValueError("kein Objekt")
            except ValueError:
                return self.send(400, {"error": "Kaputte Anfrage."})
            vid = ki.by_token(store, data.get("t"))
            if not vid:
                return self.send(404, {"error": "Diese Frage ist schon beantwortet oder abgelaufen."})
            st, body = ki_vorschlag(vid, bool(data.get("ja")))
            if body.get("offen"):
                return self.send(st, {"ok": True, "text": "Das ging gerade nicht. Die Frage bleibt offen, bitte später noch einmal."})
            return self.send(st, {"ok": True, "text": body.get("did") or ("Nachricht an Claude geschickt." if body.get("sent") else "Erledigt.")})
        if path in ("/api/pc/inbox", "/api/durchblick/inbox"):   # Videos vom PC: ohne Passwort, nur mit Schlüssel (Bearer)
            import durchblick_inbox as di
            n = int(self.headers.get("Content-Length") or 0)
            if n > di.MAX_BYTES + 65536:
                return self.send(413, {"ok": False, "fehler": "Datei zu groß"})
            if not di.key_ok(di.bearer(self.headers.get("Authorization"))):   # erst der Schlüssel, dann bis zu 100 MB in den Speicher
                self.wegwerfen(n)
                return self.send(401, {"ok": False, "fehler": "Schlüssel falsch"})
            code, body = di.receive(self.headers.get("Authorization"), self.headers.get("Content-Type"),
                                    self.rfile.read(n) if n else b"")
            if code == 201:
                store.log("ok", f"Neues Video vom PC: {body['datei']}, {body['status']}", agent="publisher")
            return self.send(code, body)
        if path == "/api/pc/status":   # was der PC gerade rendert (24.12.2026), gleicher Schlüssel
            import durchblick_inbox as di
            import pc_status
            n = int(self.headers.get("Content-Length") or 0)
            if not di.key_ok(di.bearer(self.headers.get("Authorization"))):
                return self.send(401, {"ok": False, "fehler": "Schlüssel falsch"})
            if not 0 < n <= pc_status.MAX_KOERPER:
                return self.send(413, {"ok": False, "fehler": "Anfrage leer oder zu groß"})
            try:
                return self.send(200, pc_status.melden(self.rfile.read(n)))
            except (ValueError, TypeError) as e:
                return self.send(400, {"ok": False, "fehler": str(e)[:200]})
        if path == "/api/pc/sicherung":   # Sicherung ohne Zugänge für den PC (24.12.2026), gleicher Schlüssel
            import durchblick_inbox as di
            n = int(self.headers.get("Content-Length") or 0)
            if not di.key_ok(di.bearer(self.headers.get("Authorization"))):
                return self.send(401, {"ok": False, "fehler": "Schlüssel falsch"})
            if n > 2048:
                return self.send(413, {"ok": False, "fehler": "Anfrage zu groß"})
            self.wegwerfen(n)
            try:
                inhalt = base64.b64encode(sicherung.fuer_pc()).decode()
            except (OSError, RuntimeError) as e:
                store.log("warn", f"Sicherung für den PC hat nicht geklappt ({type(e).__name__})", agent="publisher")
                return self.send(500, {"ok": False, "fehler": "Sicherung hat nicht geklappt"})
            sicherung.pc_geholt()
            return self.send(200, {"ok": True, "zip": inhalt})
        if path in ("/api/pc/stimme", "/api/pc/stand"):   # Stimme und Vorrat für Blender-Videos: gleicher Schlüssel wie die Annahme
            import durchblick_inbox as di
            import pc_stimme
            n = int(self.headers.get("Content-Length") or 0)
            if not di.key_ok(di.bearer(self.headers.get("Authorization"))):
                return self.send(401, {"ok": False, "fehler": "Schlüssel falsch"})
            if not 0 < n <= pc_stimme.MAX_KOERPER:
                return self.send(413, {"ok": False, "fehler": "Anfrage leer oder zu groß"})
            anfrage = self.rfile.read(n)
            import pc_status
            pc_status.gesehen()
            if path == "/api/pc/stand":
                return self.send(200, {"ok": True, "kanaele": di.stand()})
            try:
                antwort = pc_stimme.sprechen(json.loads(anfrage.decode("utf-8")), tts(), store.config())
                return self.send(200, antwort)
            except elevenlabs.Wartet as e:
                stimme_ausfall(str(e), "Die Videos vom PC warten, bis die Stimme wieder geht.")
                return self.send(503, {"ok": False, "fehler": f"{e}. Das Video wartet, die Ersatz-Stimme spricht hier nie."})
            except (ValueError, TypeError) as e:
                return self.send(400, {"ok": False, "fehler": str(e)[:200]})
        if not self.adresse_ok():
            return self.send(403, {"error": FALSCHE_ADRESSE})
        if self.fremde_seite():
            return self.send(403, {"error": "Diese Anfrage kommt von einer fremden Seite. Bitte die Zentrale direkt öffnen."})
        if path in ("/anruf/frage", "/anruf/antwort"):      # Anruf-Seite: ohne Passwort, nur mit dem Einmal-Code der Frage
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 2048:
                    return self.send(413, {"error": "Zu groß."})
                data = json.loads(self.rfile.read(n) or b"{}") if n > 0 else {}
                if not isinstance(data, dict):
                    raise ValueError("kein Objekt")
            except ValueError:
                return self.send(400, {"error": "Kaputte Anfrage."})
            antwort = anruf.frage(data.get("c")) if path == "/anruf/frage" else anruf.antwort_seite(data.get("c"), data.get("a"))
            return self.send(200, antwort) if antwort else self.send(404, {"error": "Diese Frage ist schon beantwortet oder abgelaufen."})
        if not self.authorized():
            return
        if path == "/api/campaign/upload":
            return self.campaign_upload()
        if path == "/api/musik/upload":
            return self.musik_upload()
        if path == "/api/kunden/upload":
            return self.kunden_upload()
        if path == "/api/whop/logo":
            return self.whop_logo()
        p, data = self.path, self.body()
        if p.startswith("/api/kunden/"):
            return self.kunden_post(p[len("/api/kunden/"):], data if isinstance(data, dict) else {})
        if p in ("/api/durchblick/key", "/api/durchblick/freigeben", "/api/durchblick/ablehnen", "/api/pc/kanal", "/api/pc/verlinkt"):
            import durchblick_inbox as di
            if p == "/api/pc/kanal":
                try:
                    return self.send(200, {"ok": True, **di.set_einstellungen(str(data.get("kanal", "")), data.get("freigabe"), data.get("pause"))})
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
            if p == "/api/durchblick/key":
                return self.send(200, {"ok": True, "key": di.ensure_key()})
            name = str(data.get("name", ""))
            if not di.valid_name(name):
                return self.send(400, {"error": "Unbekanntes Video."})
            res = di.verlinkt(name) if p.endswith("verlinkt") else di.approve(name) if p.endswith("freigeben") else di.reject(name)
            return self.send(200 if res.get("ok") else 400, res)
        if p == "/api/community/done":
            import community
            try:
                community.mark(store, data.get("id"), bool(data.get("done", True)))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            return self.send(200, {"ok": True})
        if p == "/api/community/per-day":
            import community
            try:
                community.set_per_day(store, data.get("n"))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            return self.send(200, {"ok": True})
        if p == "/api/community/shuffle":
            import community
            community.reshuffle(store)
            return self.send(200, {"ok": True})
        if p == "/api/watermark/set":
            if not store.config()["refresh_token"]:
                return self.send(400, {"error": "Bitte zuerst den Kanal verbinden."})
            try:
                set_watermark()
            except Exception as e:  # noqa: BLE001
                if yt.is_expired(e):
                    connection_expired()
                store.log("error", f"Wasserzeichen konnte nicht gesetzt werden: {e}", agent="designer", kind="error")
                return self.send(502, {"error": "YouTube hat das Wasserzeichen nicht angenommen. Lade die Datei "
                                                "in YouTube Studio > Anpassung > Branding hoch."})
            return self.send(200, {"ok": True})
        if p == "/api/settings":
            changes = {}
            if isinstance(data.get("stock_key"), str):
                changes["stock_key"] = data["stock_key"].strip()  # leer = Clips ausschalten
            if isinstance(data.get("fish_key"), str):
                changes["fish_key"] = data["fish_key"].strip()  # leer = eingebaute Stimme
            if isinstance(data.get("eleven_key"), str):
                changes["eleven_key"] = data["eleven_key"].strip()  # leer = ElevenLabs aus
                stimmen.ausfall("")                                  # neuer Schlüssel: gleich wieder versuchen
                guthaben.vergessen()
            for k in ("eleven_voice", "eleven_voice_warm"):
                if isinstance(data.get(k), str):
                    vid = elevenlabs.voice_id(data[k])
                    if data[k].strip() and not vid:
                        return self.send(400, {"error": "Das ist keine ElevenLabs-Stimme. Bitte die Voice ID "
                                                        "(„Copy voice ID“ in der Voice Library) einfügen."})
                    changes[k] = vid
            for k in ("fish_voice", "fish_voice_dark", "fish_voice_warm"):
                if isinstance(data.get(k), str):
                    import fishtts
                    vid = fishtts.voice_id(data[k])
                    if data[k].strip() and not vid:
                        return self.send(400, {"error": "Das ist keine Fish-Audio-Stimme. Bitte den Link der Stimme "
                                                        "(fish.audio/m/…) oder ihre ID einfügen."})
                    changes[k] = vid
            for key in ("client_id", "client_secret", "analytics_client_id", "analytics_client_secret"):
                if isinstance(data.get(key), str) and data[key].strip():
                    changes[key] = data[key].strip()
            if any(c in changes.get(k, "") for k in ("client_secret", "analytics_client_secret") for c in "*•"):
                return self.send(400, {"error": "Das ist nur die verdeckte Anzeige. Bitte in Google Cloud "
                                                "„Secret hinzufügen“ klicken und den neuen Schlüssel kopieren."})
            if any(changes.get(k) and not changes[k].endswith(".apps.googleusercontent.com")
                   for k in ("client_id", "analytics_client_id")):
                return self.send(400, {"error": "Die Client-ID endet auf .apps.googleusercontent.com. Bitte prüfen."})
            if changes.get("client_id") and changes["client_id"] != store.config()["client_id"]:
                changes["refresh_token"] = ""  # die alte Verbindung gehört zum alten Client
            for key, label in (("post_hours", ""), ("post_hours_weekend", " fürs Wochenende")):
                if key in data:
                    hours = sorted({int(h) for h in data[key] if 0 <= int(h) <= 23})
                    if not 1 <= len(hours) <= 10:
                        return self.send(400, {"error": f"Bitte 1 bis 10 Sendezeiten{label} wählen."})
                    changes[key] = hours
            if data.get("privacy") in ("public", "unlisted", "private"):
                changes["privacy"] = data["privacy"]
            if isinstance(data.get("firma_on"), bool):
                changes["firma_on"] = data["firma_on"]  # Firmen-Spiel an/aus (Daten und Code bleiben)
            if isinstance(data.get("mia_on"), bool):
                changes["mia_on"] = data["mia_on"]  # Mia (Twitch) in der Zentrale zeigen (seit 24.12. aus, Daten und Code bleiben)
            if isinstance(data.get("lang_on"), bool):
                changes["lang_on"] = data["lang_on"]  # lange Videos des Hauptkanals an/aus (seit 05.12. aus)
            if isinstance(data.get("rundkopf_alle"), bool):
                changes["rundkopf_alle"] = data["rundkopf_alle"]  # alle Blockwelt-Videos mit Rundköpfen (seit 12.12. an)
            if isinstance(data.get("horror_on"), bool):
                changes["horror_on"] = data["horror_on"]  # Horror-Skripte senden oder liegen lassen (seit 03.12. aus)
            store.save_config(**changes)
            return self.send(200, {"ok": True})
        if p == "/api/connect":
            cfg = store.config()
            if not (cfg["client_id"] and cfg["client_secret"]):
                return self.send(400, {"error": "Bitte zuerst Client-ID und Clientschlüssel speichern."})
            status["connect"] = {"status": "start"}
            background(connect_channel)
            return self.send(200, {"ok": True})
        if p == "/api/clipchannel/connect":
            cfg = store.config()
            if not (cfg["client_id"] and cfg["client_secret"] and cfg["refresh_token"]):
                return self.send(400, {"error": "Bitte zuerst deinen Hauptkanal verbinden."})
            status["connect_clip"] = {"status": "start"}
            background(connect_clip_channel)
            return self.send(200, {"ok": True})
        if p == "/api/clipchannel/disconnect":
            store.save_config(clip_token="", clip_expired=False)
            store.write("clipchannel.json", None)
            status["connect_clip"] = {"status": "idle"}
            store.log("warn", "Clip-Kanal getrennt. Clips laufen wieder auf dem Hauptkanal mit.")
            return self.send(200, {"ok": True})
        if p == "/api/relax/connect":
            cfg = store.config()
            if cfg.get("relax_umgebaut"):
                return self.send(400, {"error": f"Pixelkörper heißt jetzt „{cfg['relax_umgebaut']}“. Verbinde ihn im Baukasten unter Kanal hinzufügen."})
            if not (cfg["client_id"] and cfg["client_secret"] and cfg["refresh_token"]):
                return self.send(400, {"error": "Bitte zuerst deinen Hauptkanal verbinden."})
            status["connect_relax"] = {"status": "start"}
            background(connect_relax_channel)
            return self.send(200, {"ok": True})
        if p == "/api/en/connect":
            cfg = store.config()
            if not (cfg["client_id"] and cfg["client_secret"] and cfg["refresh_token"]):
                return self.send(400, {"error": "Bitte zuerst deinen Hauptkanal verbinden."})
            status["connect_en"] = {"status": "start"}
            background(connect_en_channel)
            return self.send(200, {"ok": True})
        if p == "/api/pxen/connect":
            cfg = store.config()
            if cfg.get("pxen_umgebaut"):
                return self.send(400, {"error": f"Pixel Body ist jetzt der Kanal für {cfg['pxen_umgebaut']}. Verbinde ihn im Baukasten unter Kanal hinzufügen."})
            if not (cfg["client_id"] and cfg["client_secret"] and cfg["refresh_token"]):
                return self.send(400, {"error": "Bitte zuerst deinen Hauptkanal verbinden."})
            status["connect_pxen"] = {"status": "start"}
            background(connect_pxen_channel)
            return self.send(200, {"ok": True})
        if p == "/api/stimmen/settings":
            import ablauf
            ids = [i for i, *_ in ablauf.PLAN_CHANNELS] + list(ki.PLUGGABLE)
            store.save_config(stimmen_ziele=[x for x in (data.get("targets") or []) if x in ids], stimmen_bekannt=list(ids))
            return self.send(200, {"ok": True})
        if p in ("/api/xk/connect", "/api/xk/disconnect"):
            import ablauf
            xid = str(data.get("id", ""))
            if xid not in [i for i, *_ in ablauf.PLAN_CHANNELS]:
                return self.send(400, {"error": "Unbekannter Kanal."})
            if p == "/api/xk/disconnect":
                store.xk_set(xid, token="", expired=False)
                dranbleiben.merken(xid, "", None)
                store.write(f"xkchannel_{xid}.json", None)
                status["connect_xk"][xid] = {"status": "idle"}
                return self.send(200, {"ok": True})
            cfg = store.config()
            if not (cfg["client_id"] and cfg["client_secret"] and cfg["refresh_token"]):
                return self.send(400, {"error": "Bitte zuerst deinen Hauptkanal verbinden."})
            status["connect_xk"][xid] = {"status": "start"}
            background(connect_xk_channel, xid)
            return self.send(200, {"ok": True})
        if p == "/api/pxen/disconnect":
            store.save_config(pxen_token="", pxen_expired=False)
            store.write("pxenchannel.json", None)
            status["connect_pxen"] = {"status": "idle"}
            store.log("warn", "Pixel Body getrennt. Die Pixel-Videos laufen nur noch auf Deutsch.")
            return self.send(200, {"ok": True})
        if p == "/api/pxen/branding":
            if not store.config().get("pxen_token"):
                return self.send(400, {"error": "Pixel Body ist nicht verbunden."})
            background(pxen_apply_branding)
            return self.send(200, {"ok": True})
        if p == "/api/en/disconnect":
            store.save_config(en_token="", en_expired=False)
            dranbleiben.merken("en", "", None)
            store.write("enchannel.json", None)
            status["connect_en"] = {"status": "idle"}
            store.log("warn", "Englischer Kanal getrennt.")
            return self.send(200, {"ok": True})
        if p == "/api/mia/settings":
            try:
                ms = mia.save(data.get("host"), data.get("twitch"))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            background(mia.refresh)
            return self.send(200, {"ok": True, **ms})
        if p == "/api/mia/check":
            return self.send(200, mia.refresh())
        if p == "/api/en/settings":
            store.save_config(en_on=bool(data.get("on")))
            return self.send(200, {"ok": True})
        if p == "/api/relax/disconnect":
            store.save_config(relax_token="", relax_expired=False)
            store.write("relaxchannel.json", None)
            status["connect_relax"] = {"status": "idle"}
            store.log("warn", "Entspannungskanal getrennt.")
            return self.send(200, {"ok": True})
        if p == "/api/relax/settings":
            import entspannung
            ch = {}
            if "minutes" in data:   # alt: feste Länge in Minuten
                if int(data["minutes"]) not in entspannung.MINUTES:
                    return self.send(400, {"error": "Länge: 3, 5, 8 oder 10 Stunden."})
                ch["relax_minutes"] = int(data["minutes"])
                ch["relax_length"] = str(int(data["minutes"]))
            if "length" in data:
                with store.LOCK:   # eine neue Wahl hebt die Notbremse wieder auf (z. B. nach youtube.com/verify)
                    st0 = store.state()
                    st0["relax_cap"] = None
                    store.write("state.json", st0)
                v = str(data["length"])
                if v != "auto" and (not v.isdigit() or int(v) not in entspannung.MINUTES):
                    return self.send(400, {"error": "Länge: automatisch oder 3, 5, 8, 10 Stunden."})
                ch["relax_length"] = v
            if "hour" in data:
                if int(data["hour"]) not in entspannung.HOURS:
                    return self.send(400, {"error": "Uhrzeit von 0 bis 23."})
                ch["relax_hour"] = int(data["hour"])
            if "on" in data:
                ch["relax_on"] = bool(data["on"])
            if "per_day" in data:
                if int(data["per_day"]) not in (1, 2, 3):
                    return self.send(400, {"error": "1, 2 oder 3 Videos am Tag."})
                ch["relax_per_day"] = int(data["per_day"])
            if "shorts" in data:
                ch["relax_shorts"] = bool(data["shorts"])
            if "mode" in data:   # „doku“ (Doku zum Einschlafen, Standard seit 30.11.2026) oder „alt“ (alte Mischung)
                if data["mode"] not in entspannung.MODES:
                    return self.send(400, {"error": "Modus wissen, doku oder alt."})
                ch["relax_mode"] = data["mode"]
            if "doku_hour" in data:
                if int(data["doku_hour"]) not in entspannung.HOURS:
                    return self.send(400, {"error": "Uhrzeit von 0 bis 23."})
                ch["relax_doku_hour"] = int(data["doku_hour"])
            if "banner" in data:
                if data["banner"] not in entspannung.BRAND_VARIANTS:
                    return self.send(400, {"error": "Banner A, B oder C."})
                ch["relax_banner"] = data["banner"]
            store.save_config(**ch)
            return self.send(200, {"ok": True})
        if p == "/api/en/branding":
            if not store.config().get("en_token"):
                return self.send(400, {"error": "Der englische Kanal ist nicht verbunden."})
            if "name" in data:
                name = re.sub(r"\s+", " ", str(data["name"] or "")).strip()
                if not 2 <= len(name) <= 30:
                    return self.send(400, {"error": "Name mit 2 bis 30 Zeichen."})
                store.save_config(en_name=name)
            background(en_apply_branding)
            return self.send(200, {"ok": True})
        if p == "/api/relax/branding":
            if not store.config()["relax_token"]:
                return self.send(400, {"error": "Der Entspannungskanal ist nicht verbunden."})
            v = data.get("banner") or store.config().get("relax_banner", "A")
            if v not in ("A", "B", "C"):
                return self.send(400, {"error": "Banner A, B oder C."})
            if "name" in data:   # neuer Kanalname (Wissen): Banner und Beschreibung werden damit neu gebaut
                name = re.sub(r"\s+", " ", str(data["name"] or "")).strip()
                if not 2 <= len(name) <= 30 or re.search(r"(?i)kurzgesagt|zack", name):
                    return self.send(400, {"error": "Name mit 2 bis 30 Zeichen, ohne Namen anderer Kanäle."})
                store.save_config(relax_name=name)
            store.save_config(relax_banner=v)
            background(relax_apply_branding, v)
            return self.send(200, {"ok": True})
        if p == "/api/relax/now":
            if not store.config()["relax_token"]:
                return self.send(400, {"error": "Der Entspannungskanal ist nicht verbunden."})
            if relax_lock.locked():
                return self.send(400, {"error": "Es wird gerade schon ein Entspannungsvideo gebaut."})
            background(post_relax, True)
            return self.send(200, {"ok": True})
        if p == "/api/socials":
            socials = dict(store.config()["socials"])
            for k in clips.PLATFORMS:
                if k in data:
                    v = str(data[k] or "").strip().split("?")[0]
                    v = re.sub(r"^https?://(www\.)?(tiktok\.com|instagram\.com)/", "", v).strip("/").lstrip("@")
                    if v and not re.fullmatch(r"[A-Za-z0-9._]{1,30}", v):
                        return self.send(400, {"error": "Bitte nur den Namen eingeben, zum Beispiel @deinname."})
                    socials[k] = v
            store.save_config(socials=socials)
            return self.send(200, {"ok": True, "socials": socials})
        if p == "/api/social/settings":
            try:
                keys = {k: data[k] for k in ("app_id", "app_secret", "client_key", "client_secret") if k in data}
                return self.send(200, social.set_settings(str(data.get("platform", "")), on=data.get("on"),
                                                          per_day=data.get("per_day"), **keys))
            except (ValueError, TypeError) as e:
                return self.send(400, {"error": str(e)})
        if p == "/api/social/instagram/connect":
            try:
                r = social.ig_connect(str(data.get("app_id", "")), str(data.get("app_secret", "")), str(data.get("token", "")))
                store.log("ok", f"Instagram verbunden: @{r['username']}.")
                return self.send(200, r)
            except (ValueError, KeyError, social.ApiError, OSError) as e:
                return self.send(400, {"error": f"Instagram: {e}"})
        if p == "/api/social/tiktok/start":
            if not OAUTH_PAGE:
                return self.send(400, {"error": "Keine Weiterleitungsseite eingestellt (SCRIPTS_REPO oder OAUTH_PAGE)."})
            origin = str(data.get("origin", ""))
            if not re.fullmatch(r"https?://[\w.\-\[\]:]+", origin):
                return self.send(400, {"error": "Ungültige Adresse."})
            nonce = "tt-" + secrets.token_urlsafe(16)
            status["oauth_states"] = {**dict(list(status["oauth_states"].items())[-5:]), nonce: origin}
            state = nonce + "." + base64.urlsafe_b64encode(origin.encode()).decode().rstrip("=")
            try:
                return self.send(200, {"url": social.tt_auth_url(OAUTH_PAGE, state)})
            except ValueError as e:
                return self.send(400, {"error": str(e)})
        if p == "/api/social/test":
            try:
                return self.send(200, {"ok": True, "message": social.test(str(data.get("platform", "")))})
            except (ValueError, KeyError, social.ApiError, OSError) as e:
                return self.send(400, {"error": str(e)})
        if p == "/api/social/disconnect":
            d = social.load()
            plat = str(data.get("platform", ""))
            if plat == "instagram":
                d["instagram"].update(token="", ig_id="", username="", page="", on=False, error=None)
            elif plat == "tiktok":
                d["tiktok"].update(access="", refresh="", expires=0, open_id="", username="", on=False, error=None)
            else:
                return self.send(400, {"error": "Unbekannte Plattform."})
            social.save(d)
            b = social.buffer_load()
            if (b.get("channels") or {}).pop(plat, None):
                social.buffer_save(b if b["channels"] else {})
            return self.send(200, {"ok": True})
        if p == "/api/social/buffer/connect":
            try:
                r = social.buffer_connect(str(data.get("key", "")))
                store.log("ok", "Buffer verbunden: " + ", ".join({"instagram": "Instagram", "tiktok": "TikTok"}[k] for k in r["found"]) + ".")
                return self.send(200, r)
            except (ValueError, KeyError, social.ApiError, OSError) as e:
                return self.send(400, {"error": str(e)})
        if p == "/api/tiktok/konto":  # Karte „TikTok-Konten“: Quelle, Anzahl am Tag, an/aus
            try:
                return self.send(200, tiktok_konten.set_konto(str(data.get("id", "")), on=data.get("on"), quelle=data.get("quelle"),
                                                              per_day=data.get("per_day")))
            except (ValueError, TypeError) as e:
                return self.send(400, {"error": str(e)})
        if p == "/api/tiktok/konten/neu":  # neue Konten aus Buffer holen
            try:
                social.buffer_reload()
                return self.send(200, tiktok_konten.overview())
            except (ValueError, KeyError, social.ApiError, OSError) as e:
                return self.send(400, {"error": str(e)})
        if p == "/api/social/buffer/disconnect":
            social.buffer_disconnect()
            return self.send(200, {"ok": True})
        if p == "/api/social/refresh":  # Knopf „Zahlen neu holen“ im Reiter Insta & TikTok
            try:
                social.refresh_stats(force=True)
            except Exception as e:
                return self.send(400, {"error": str(e)[:200]})
            return self.send(200, {"ok": True})
        if p == "/api/social/profil":  # Checkliste „Profil fertig?“
            try:
                return self.send(200, {"done": social.set_done(str(data.get("key", "")), bool(data.get("done")))})
            except ValueError as e:
                return self.send(400, {"error": str(e)})
        if p == "/api/social/now":
            plat = str(data.get("platform", ""))
            if plat not in social.DEFAULTS:
                return self.send(400, {"error": "Unbekannte Plattform."})
            if not social.summary()[plat]["connected"]:
                return self.send(400, {"error": "Bitte zuerst verbinden."})
            u = social.pick(store.posted_items(), plat, store.now())
            if not u:
                return self.send(400, {"error": "Gerade kein passender Short (der beste der letzten 2 Tage ist schon dort)."})
            def once():
                with social_lock:
                    social.post_now(plat)
            background(once)
            return self.send(200, {"ok": True, "title": u.get("title", "")})
        if p == "/api/short/shared":
            try:
                store.set_short_shared(str(data.get("video_id", "")), str(data.get("platform", "")), bool(data.get("done")))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            return self.send(200, {"ok": True})
        if p == "/api/clip/shared":
            try:
                clips.set_shared(str(data.get("id", "")), int(data.get("n", 0)), str(data.get("platform", "")),
                                 bool(data.get("done")))
            except (OSError, ValueError, TypeError) as e:
                return self.send(400, {"error": str(e) if isinstance(e, ValueError) else "Unbekannter Clip."})
            return self.send(200, {"ok": True})
        if p == "/api/analytics/start":
            cfg = store.config()
            if not (cfg["analytics_client_id"] and cfg["analytics_client_secret"]):
                return self.send(400, {"error": "Bitte zuerst Client-ID und Clientschlüssel der Webanwendung speichern."})
            if not OAUTH_PAGE:
                return self.send(400, {"error": "Keine Weiterleitungsseite eingestellt (SCRIPTS_REPO oder OAUTH_PAGE)."})
            origin = str(data.get("origin", ""))
            if not re.fullmatch(r"https?://[\w.\-\[\]:]+", origin):
                return self.send(400, {"error": "Ungültige Adresse."})
            kanal = str(data.get("kanal") or "")
            if kanal and not dranbleiben.youtube_id(kanal):
                return self.send(400, {"error": "Dieser Kanal ist noch nicht verbunden."})
            nonce = secrets.token_urlsafe(16)
            status["oauth_states"] = {**dict(list(status["oauth_states"].items())[-5:]), nonce: {"origin": origin, "kanal": kanal}}
            state = nonce + "." + base64.urlsafe_b64encode(origin.encode()).decode().rstrip("=")
            return self.send(200, {"url": yt.analytics_auth_url(cfg["analytics_client_id"], OAUTH_PAGE, state, yt.ZAHLEN_SCOPE if kanal else None)})
        if p == "/api/comments/settings":
            try:
                s = comments.set_settings(on=data.get("on"), mode=data.get("mode"), per_day=data.get("per_day"))
            except (ValueError, TypeError) as e:
                return self.send(400, {"error": str(e)})
            if s["on"]:
                background(check_comments, True)
            return self.send(200, {"ok": True, "settings": s})
        if p == "/api/binge/settings":
            s = binge.set_settings(fragen=data.get("fragen"), playlist=data.get("playlist"))
            background(run_binge)
            return self.send(200, {"ok": True, "settings": s})
        if p == "/api/comments/check":
            background(check_comments, True)
            return self.send(200, {"ok": True})
        if p in ("/api/comments/reply", "/api/comments/dismiss"):
            cid, text = str(data.get("id", "")), str(data.get("text", "")).strip()
            with store.LOCK:
                d = comments.load()
                item = next((t for t in d["todo"] if t["id"] == cid), None)
                if not item:
                    return self.send(404, {"error": "Diesen Kommentar gibt es nicht mehr."})
                if p.endswith("dismiss"):
                    d["todo"] = [t for t in d["todo"] if t["id"] != cid]
                    comments.save(d)
                    return self.send(200, {"ok": True})
            if not 1 <= len(text) <= 500:
                return self.send(400, {"error": "Die Antwort muss 1 bis 500 Zeichen lang sein."})
            cfg = store.config()
            if comments.access(cfg) != "ok":
                return self.send(400, {"error": "Zum Antworten bitte zuerst im Reiter Zuschauer neu verbinden."})
            try:
                yt.reply(yt.reply_client(cfg), cid, text)
            except Exception as e:
                return self.send(400, {"error": comments.error_text(e)[1]})
            with store.LOCK:
                d = comments.load()
                entry = {k: v for k, v in item.items() if k not in ("draft", "why", "at")}
                comments.record_sent(d, entry, text, by="du" if text != item.get("draft") else "freigabe")
                comments.save(d)
            return self.send(200, {"ok": True})
        if p == "/api/analytics/disconnect":
            store.save_config(analytics_token="", analytics_scopes="")
            store.log("warn", "Zuschauer-Daten getrennt.")
            return self.send(200, {"ok": True})
        if p == "/api/disconnect":
            store.save_config(refresh_token="", expired=False)
            store.write("channel.json", None)
            status["connect"] = {"status": "idle"}
            store.log("warn", "Kanal getrennt.")
            return self.send(200, {"ok": True})
        if p == "/api/post-now":
            if not store.config()["refresh_token"]:
                return self.send(400, {"error": "Es ist noch kein Kanal verbunden."})
            if status["busy"]:
                return self.send(409, {"error": "Es läuft gerade schon ein Upload."})
            status["busy"] = "Startet …"
            background(post_next, None, True)
            return self.send(200, {"ok": True})
        if p == "/api/agent":
            try:
                agent = str(data.get("id", ""))
                changes = agents.validate(agent, data.get("settings") or {})
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            saved = store.config().get("agents") or {}
            saved[agent] = {**(saved.get(agent) or {}), **changes}
            store.save_config(agents=saved)
            if agent == "clipper" and changes.get("freigabe") is False:
                clips.approve_waiting()
            return self.send(200, {"ok": True, "settings": agents.settings(store.config())[agent]})
        if p == "/api/agent/run":
            return self.run_agent(str(data.get("id", "")))
        if p == "/api/beheben":
            return self.send(*beheben(str(data.get("lane", "")), str(data.get("node", ""))))
        if p == "/api/kanalwunsch":
            return self.send(*kanalwunsch(str(data.get("name", "")), str(data.get("idee", ""))))
        if p == "/api/approval":
            store.save_config(approval=bool(data.get("on")))
            store.log("info", "Freigabe-Pflicht eingeschaltet: Nur freigegebene Videos gehen online."
                      if data.get("on") else "Freigabe-Pflicht ausgeschaltet: Alle Videos gehen automatisch online.")
            return self.send(200, {"ok": True})
        if p in ("/api/approve", "/api/reject", "/api/restore"):
            name = str(data.get("file", ""))
            try:
                {"/api/approve": store.approve, "/api/reject": store.reject, "/api/restore": store.restore}[p](name)
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            if p == "/api/reject":
                store.log("warn", f"Skript abgelehnt: {name}")
            return self.send(200, {"ok": True})
        if p == "/api/campaign/link":
            url = str(data.get("url") or "").strip()
            if not data.get("rights"):
                return self.send(400, {"error": "Bitte bestätigen, dass du das Video verwenden darfst."})
            try:
                clips.check_url(url)
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            prog = str(data.get("program") or "")
            item = whop.find(prog) if prog else None
            if prog and not item:
                return self.send(400, {"error": "Unbekannte Kampagne."})
            store.log("info", "Link verknüpft, das Video wird geladen" + (f" (für „{item['title']}“)" if item else ""),
                      agent="clipper", kind="input")
            background(_download, url, True, str(data.get("credit") or (item or {}).get("brand") or "")[:80],
                       (str(data.get("name") or "").strip()[:80] or None), "whop" if item else "link", item and item["id"])
            return self.send(200, {"ok": True, "text": "Verknüpft. Das Video wird geladen und dann geschnitten."})
        if p == "/api/whop/add":
            try:
                item = whop.add(str(data.get("url") or ""))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            except Exception:
                return self.send(502, {"error": "Die Kampagnen-Seite war gerade nicht erreichbar. Bitte gleich nochmal."})
            store.log("info", f"Whop-Kampagne verknüpft: {item['title']}", agent="clipper", kind="input")
            return self.send(200, {"ok": True, "item": item})
        if p in ("/api/vorschlaege/link", "/api/vorschlaege/hide"):
            pid = str(data.get("id") or "")
            try:
                if p.endswith("/link"):
                    item = vorschlaege.link(pid)
                    store.log("info", f"Kampagne aus den Vorschlägen verknüpft: {item['title']}. Beitreten machst du selbst auf Content Rewards.",
                              agent="clipper", kind="input")
                    return self.send(200, {"ok": True, "item": item})
                vorschlaege.hide(pid)
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            except Exception:  # noqa: BLE001
                return self.send(502, {"error": "Die Kampagnen-Seite war gerade nicht erreichbar. Bitte gleich nochmal."})
            return self.send(200, {"ok": True})
        if p == "/api/ganze/settings":
            return self.send(200, {"ok": True, **ganze.save(on=bool(data.get("on")))})
        if p == "/api/wochenschnitt/settings":
            return self.send(200, {"ok": True, **zusammenschnitt.save(on=bool(data.get("on")))})
        if p == "/api/vorschlaege/refresh":
            background(vorschlaege.refresh)
            return self.send(200, {"ok": True})
        if p.startswith("/api/ki/"):
            act = p[len("/api/ki/"):]
            try:
                if act == "add":
                    kid = ki.add(store, data.get("provider", ""), data.get("key", ""), data.get("label", ""), data.get("model", ""),
                                 data.get("base_url", ""))
                    return self.send(200, {"ok": True, "id": kid, "test": ki.test(store, kid)})
                if act == "test":
                    return self.send(200, {"ok": True, "test": ki.test(store, str(data.get("id", "")))})
                if act == "remove":
                    ki.remove(store, str(data.get("id", "")))
                    return self.send(200, {"ok": True})
                if act == "toggle":
                    ki.set_on(store, str(data.get("id", "")), bool(data.get("on")))
                    return self.send(200, {"ok": True})
                if act == "settings":
                    ch = {}
                    if "on" in data:
                        ch["ki_on"] = bool(data["on"])
                    if "hour" in data:
                        hr = int(data["hour"])
                        if not 0 <= hr <= 23:
                            return self.send(400, {"error": "Die Uhrzeit muss zwischen 0 und 23 Uhr liegen."})
                        ch["ki_hour"] = hr
                    if "hour2" in data:
                        h2 = int(data["hour2"])
                        if not 0 <= h2 <= 23:
                            return self.send(400, {"error": "Die Uhrzeit muss zwischen 0 und 23 Uhr liegen."})
                        ch["ki_hour2"] = h2
                    if "auto_sicher" in data:
                        ch["ki_auto_sicher"] = bool(data["auto_sicher"])
                    if "max_calls" in data:
                        mc = int(data["max_calls"])
                        if not 1 <= mc <= 100:
                            return self.send(400, {"error": "Die Zahl der Aufrufe pro Tag muss zwischen 1 und 100 liegen."})
                        ch["ki_max_calls"] = mc
                    if "targets" in data:
                        ch["ki_ziele"] = [x for x in data["targets"] if x in ki.PLUGGABLE]
                    store.save_config(**ch)
                    return self.send(200, {"ok": True})
                if act == "vorschlag":
                    st, body = ki_vorschlag(str(data.get("id", "")), bool(data.get("ja")))
                    return self.send(st, body)
                if act == "run":
                    if ki.RUNNING["on"]:
                        return self.send(200, {"ok": True, "running": True})
                    if not ki.active_keys(store.config()):
                        return self.send(400, {"error": "Kein funktionierender Schlüssel. Bitte erst einen eintragen und testen."})
                    background(ki.run, store)
                    return self.send(200, {"ok": True, "running": True})
            except (ValueError, TypeError) as e:
                return self.send(400, {"error": str(e)})
            return self.send(404, {"error": "Unbekannt."})
        if p == "/api/push/settings":
            changes = {}
            if "on" in data:
                changes["ntfy_on"] = bool(data["on"])
            if "hour" in data:
                try:
                    hour = int(data["hour"])
                except (TypeError, ValueError):
                    return self.send(400, {"error": "Bitte eine Uhrzeit angeben."})
                if not 6 <= hour <= 23:
                    return self.send(400, {"error": "Die Uhrzeit muss zwischen 6 und 23 Uhr liegen."})
                changes["ntfy_hour"] = hour
            if data.get("new_topic"):
                changes["ntfy_topic"] = push.new_topic()
            if data.get("topic"):
                if not push.valid_topic(data["topic"]):
                    return self.send(400, {"error": "Das Thema braucht 12 bis 64 Zeichen: Buchstaben, Ziffern, - oder _."})
                changes["ntfy_topic"] = str(data["topic"]).strip()
            store.save_config(**changes)
            return self.send(200, {"ok": True, "push": push.overview(store.config())})
        if p == "/api/anruf/settings":
            changes = {}
            if "on" in data:
                changes["anruf_on"] = bool(data["on"])
            try:
                z = {**anruf.zeiten(store.config()), **{k: int(data[k]) for k in ("von", "we", "bis") if k in data}}
            except (TypeError, ValueError):
                return self.send(400, {"error": "Bitte eine Uhrzeit angeben."})
            if not (6 <= z["von"] < z["bis"] <= 22 and 6 <= z["we"] < z["bis"]):
                return self.send(400, {"error": "Angerufen wird zwischen 6 und 22 Uhr, und das Ende muss nach dem Anfang liegen."})
            store.save_config(**changes, anruf_von=z["von"], anruf_we=z["we"], anruf_bis=z["bis"])
            return self.send(200, {"ok": True, "anruf": anruf.overview(store.config())})
        if p == "/api/anruf/probe":
            if not push.settings()["topic"]:
                return self.send(400, {"error": "Erst die Nachrichten aufs Handy einrichten (Karte darüber)."})
            if not anruf.probe():
                return self.send(502, {"error": "ntfy.sh war gerade nicht erreichbar. Bitte gleich noch einmal versuchen."})
            return self.send(200, {"ok": True, "anruf": anruf.overview(store.config())})
        if p == "/api/push/test":
            try:
                ok = push.send("Test aus der Shorts-Zentrale", "Klappt! Ab jetzt kommen hier Tagesbericht und wichtige Meldungen.",
                               tags=["white_check_mark"], click=push.link(push.settings()["base"], "#kanal"), force=True)
            except Exception as e:  # noqa: BLE001
                return self.send(502, {"error": f"ntfy.sh war nicht erreichbar: {e}"})
            if not ok:
                return self.send(400, {"error": "Noch kein Thema."})
            return self.send(200, {"ok": True})
        if p in ("/api/einreichen/submit", "/api/einreichen/undo", "/api/einreichen/skip"):
            fn = {"submit": einreichen.submit, "undo": einreichen.undo, "skip": einreichen.skip}[p.rsplit("/", 1)[1]]
            try:
                entry = fn(str(data.get("id") or ""), data.get("n"))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            return self.send(200, {"ok": True, "entry": entry})
        if p == "/api/whop/rules":
            try:
                rules = whop.set_rules(str(data.get("id") or ""), data)
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            store.log("info", "Vorgaben der Whop-Kampagne gespeichert", agent="clipper", kind="input")
            return self.send(200, {"ok": True, "rules": rules})
        if p == "/api/thumb/retry":  # fehlende Thumbnails der letzten Uploads nachholen
            background(retry_thumbs)
            return self.send(200, {"ok": True})
        if p == "/api/thumb/set":  # andere Thumbnail-Variante für ein hochgeladenes Video setzen
            vid, variant = str(data.get("video_id") or ""), str(data.get("variant") or "")
            u = next((x for x in store.state()["uploads"] if x.get("video_id") == vid and x.get("kind") != "clip"), None)
            if not u or variant not in ("A", "B"):
                return self.send(400, {"error": "Unbekanntes Video oder Variante."})
            spec = store.find_spec(u["slug"])
            file = store.thumb_path(u["slug"], variant)
            try:
                if not os.path.exists(file):
                    if not spec:
                        return self.send(400, {"error": "Das Skript zu diesem Video gibt es nicht mehr."})
                    import thumbnail
                    with thumb_lock:
                        thumbnail.build(spec, os.path.dirname(file))
            except Exception as e:  # noqa: BLE001
                return self.send(500, {"error": f"Thumbnail nicht erstellt: {e}"})
            if not apply_thumb(vid, {variant: file}, variant):
                st = store.state().get("thumb_status") or {}
                msg = ("YouTube nimmt eigene Thumbnails erst, wenn dein Kanal bestätigt ist (youtube.com/verify)."
                       if st.get("reason") == "verify" else "YouTube hat das Thumbnail abgelehnt: " + st.get("reason", ""))
                return self.send(400, {"error": msg})
            store.set_upload_thumb(vid, variant)
            store.log("ok", f"Thumbnail {variant} gesetzt: {u['title']}", agent="publisher", kind="input")
            return self.send(200, {"ok": True})
        if p == "/api/clipi/now":
            if not store.config()["clip_token"]:
                return self.send(400, {"error": "Der Clip-Kanal ist nicht verbunden."})
            if not clips.ready_clips(auto=True):
                return self.send(400, {"error": "Es wartet gerade kein fertiger Clip."})
            if clipi_lock.locked():
                return self.send(400, {"error": "Clipi lädt gerade schon einen Clip hoch."})
            background(post_clip_slot, None, True)
            return self.send(200, {"ok": True})
        if p == "/api/money/add":
            try:
                item = money.add(data.get("amount"), data.get("currency") or "€", data.get("source") or "Content Rewards",
                                 data.get("date"), data.get("note"))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            store.log("info", "Auszahlung eingetragen: %s %s (%s)" % (item["currency"], ("%.2f" % item["amount"]).replace(".", ","), item["source"]))
            return self.send(200, {"ok": True, "item": item})
        if p == "/api/money/delete":
            if not money.remove(str(data.get("id") or "")):
                return self.send(400, {"error": "Diese Auszahlung gibt es nicht."})
            return self.send(200, {"ok": True})
        if p in ("/api/whop/refresh", "/api/whop/delete"):
            pid = str(data.get("id") or "")
            if not whop.find(pid):
                return self.send(400, {"error": "Unbekannte Whop-Kampagne."})
            if p.endswith("delete"):
                whop.remove(pid)
                store.log("warn", "Whop-Kampagne entfernt (Clips bleiben)", agent="clipper")
            else:
                whop.refresh(pid)
            return self.send(200, {"ok": True})
        if p == "/api/whop/video":
            item = whop.find(str(data.get("id") or ""))
            url = str(data.get("url") or "").strip()
            if not item:
                return self.send(400, {"error": "Unbekannte Whop-Kampagne."})
            if not data.get("rights"):
                return self.send(400, {"error": "Bitte bestätigen, dass die Kampagne das Schneiden erlaubt."})
            try:
                clips.check_url(url)
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            store.log("info", f"Video für „{item['title']}“ wird geladen", agent="clipper", kind="input")
            background(_download, url, True, item.get("brand") or "", item["title"][:80], "whop", item["id"])
            return self.send(200, {"ok": True, "text": "Das Video wird geladen und für diese Kampagne geschnitten."})
        if p == "/api/musik/delete":
            import musik
            try:
                musik.remove(str(data.get("file", "")))
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            return self.send(200, {"ok": True})
        if p in ("/api/campaign/confirm", "/api/campaign/retry", "/api/campaign/delete"):
            cid = str(data.get("id", ""))
            try:
                if p.endswith("confirm"):
                    c = clips.confirm(cid, data.get("credit"))
                    store.log("info", f"Rechte bestätigt, wird geschnitten: {c['name']}", agent="clipper", kind="input")
                elif p.endswith("retry"):
                    clips.retry(cid)
                else:
                    name = clips.load(cid)["name"]
                    clips.delete(cid)
                    store.log("warn", f"Kampagne gelöscht: {name}", agent="clipper")
            except (OSError, ValueError) as e:
                return self.send(400, {"error": str(e) if isinstance(e, ValueError) else "Unbekannte Kampagne."})
            _clip_wake.set()
            return self.send(200, {"ok": True})
        if p == "/api/clip":
            try:
                c = clips.set_clip(str(data.get("id", "")), int(data.get("n", 0)), str(data.get("action", "")),
                                   data.get("title"))
            except (OSError, ValueError, TypeError) as e:
                return self.send(400, {"error": str(e) if isinstance(e, ValueError) else "Unbekannter Clip."})
            if data.get("action") == "reject":
                store.log("warn", f"Clip abgelehnt: {c['name']} #{data.get('n')}", agent="clipper")
            return self.send(200, {"ok": True})
        if p == "/api/clip/post":
            if not (store.config()["refresh_token"] or store.config()["clip_token"]):
                return self.send(400, {"error": "Es ist noch kein Kanal verbunden."})
            if status["busy"]:
                return self.send(409, {"error": "Es läuft gerade schon ein Upload."})
            try:
                cid, n = str(data.get("id", "")), int(data.get("n", 0))
                clip = next(x for x in clips.load(cid)["clips"] if x["n"] == n)
            except (OSError, ValueError, TypeError, StopIteration):
                return self.send(400, {"error": "Unbekannter Clip."})
            if clip["status"] in ("gepostet", "abgelehnt"):
                return self.send(400, {"error": "Dieser Clip kann nicht gepostet werden."})
            status["busy"] = "Startet …"
            background(post_clip_now, cid, n)
            return self.send(200, {"ok": True, "text": "Der Clip wird hochgeladen."})
        if p == "/api/sync":
            background(sync_scripts)
            background(refresh_stats)
            background(refresh_analytics)
            return self.send(200, {"ok": True})
        self.send(404, {"error": "Nicht gefunden"})


    def whop_logo(self):
        """Logo (PNG) einer Whop-Kampagne als Datei-Body: ?id=…  Ohne Datei (Länge 0) wird das Logo entfernt."""
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        pid = q.get("id", [""])[0]
        if not whop.find(pid):
            return self.send(400, {"error": "Unbekannte Whop-Kampagne."})
        n = int(self.headers.get("Content-Length") or 0)
        target = clips.logo_path(pid)
        if n == 0:
            if os.path.exists(target):
                os.remove(target)
            return self.send(200, {"ok": True})
        if n > 5_000_000:
            return self.send(400, {"error": "Das Logo ist zu groß (höchstens 5 MB)."})
        data = self.rfile.read(n)
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return self.send(400, {"error": "Bitte eine PNG-Datei nehmen."})
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(data)
        store.log("info", "Logo der Whop-Kampagne gespeichert", agent="clipper", kind="input")
        return self.send(200, {"ok": True})

    def musik_upload(self):
        """Eigene Musik für Clipi (Datei-Body, ?filename=…&title=…&source=…&license=…)."""
        import musik
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        one = lambda k: q.get(k, [""])[0]
        try:
            t = musik.add_upload(self.rfile, int(self.headers.get("Content-Length") or 0), one("filename"), one("title"),
                                 one("source"), one("license"), one("credit"))
        except ValueError as e:
            return self.send(400, {"error": str(e)})
        store.log("info", f"Musik für Clipi hochgeladen: {t['title']}", agent="clipper", kind="input")
        return self.send(200, {"ok": True, **t})

    def campaign_upload(self):
        """Upload eines Videos von der Website, als Datei-Body (?name=…&credit=…&rights=1&filename=…)."""
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        one = lambda k: q.get(k, [""])[0]
        if one("rights") != "1":
            return self.send(400, {"error": "Bitte bestätigen, dass du das Video verwenden darfst."})
        item = whop.find(one("program")) if one("program") else None
        if one("program") and not item:
            return self.send(400, {"error": "Unbekannte Kampagne."})
        try:
            # Clipi-Warteschlange: "ganz" (so posten), "musik" (ganz, mit Musik darunter) oder "kurz" (~20-s-Clips)
            mode = "" if item else one("clipi")
            c = clips.add_stream(self.rfile, int(self.headers.get("Content-Length") or 0), one("filename"),
                                 "clipi" if mode else "upload", True, one("credit") or (item or {}).get("brand", ""),
                                 one("name") or None, ready=mode in ("ganz", "musik"), quick=mode == "kurz",
                                 music=mode == "musik")
        except ValueError as e:
            return self.send(400, {"error": str(e)})
        if item:
            c = clips.update(c["id"], lambda k: k.__setitem__("program", item["id"]))
        _clip_wake.set()
        return self.send(200, {"ok": True, "campaign": c["id"]})


RUNNERS = {"autor": sync_scripts, "analyst": refresh_stats, "zuschauer": refresh_analytics,
           "designer": lambda: apply_branding(force=True)}


def _run_agent(self, agent):
    cfg = store.config()
    if agent == "publisher":
        if not cfg["refresh_token"]:
            return self.send(400, {"error": "Es ist noch kein Kanal verbunden."})
        if status["busy"]:
            return self.send(409, {"error": "Es läuft gerade schon ein Upload."})
        status["busy"] = "Startet …"
        background(post_next, None, True)
        return self.send(200, {"ok": True, "text": "Das nächste Video wird erstellt und hochgeladen. Das dauert ein paar Minuten."})
    if agent == "clipper":
        background(clips.scan_inbox, agents.settings(cfg)["clipper"]["auto_start"])
        _clip_wake.set()
        return self.send(200, {"ok": True, "text": "Der Clipper prüft den Eingang. Neue Videos erscheinen gleich im Bereich Kampagnen."})
    if agent not in RUNNERS:
        return self.send(400, {"error": "Dieser Agent lässt sich nicht von Hand starten."})
    if agent in tasks_now():
        return self.send(409, {"error": "Der Agent arbeitet gerade schon."})
    if agent in ("analyst", "designer") and not cfg["refresh_token"]:
        return self.send(400, {"error": "Es ist noch kein Kanal verbunden."})
    if agent == "zuschauer" and not cfg["analytics_token"]:
        return self.send(400, {"error": "Die Zuschauer-Daten sind noch nicht verbunden."})
    if agent == "autor" and not SCRIPTS_REPO:
        return self.send(400, {"error": "Kein Skript-Repo eingestellt (SCRIPTS_REPO)."})
    start_work(agent)  # sofort sichtbar, auch bevor der Thread startet

    def job():
        try:
            RUNNERS[agent]()
        finally:
            stop_work(agent)
    background(job)
    return self.send(200, {"ok": True, "text": "Läuft."})


Handler.run_agent = _run_agent

LAST = {"ablauf": None}


def safe_run(agent, cfg):
    """Ein sicherer Schritt, den die App selbst tun darf (Skripte holen, Zahlen laden, Eingang prüfen). Nie hochladen oder posten.
    Gibt den Satz zurück, was getan wurde (leer, wenn gerade nichts möglich ist). Für „Beheben“ und die Vorschläge des KI-Teams."""
    if agent == "clipper":
        background(clips.scan_inbox, agents.settings(cfg)["clipper"]["auto_start"])
        _clip_wake.set()
        return hilfe.SAFE[agent]
    if agent in hilfe.SAFE and agent not in tasks_now() and (agent != "analyst" or cfg["refresh_token"]) and (agent != "autor" or SCRIPTS_REPO):
        start_work(agent)

        def job():
            try:
                RUNNERS[agent]()
            finally:
                stop_work(agent)
        background(job)
        return hilfe.SAFE[agent]
    return ""


def ki_vorschlag(vid, ja):
    """Julius sagt Ja oder Nein zu einem Vorschlag des KI-Teams (seit 18.12.2026). Ja: sichere Schritte macht die App sofort, alles
    andere geht als Aufgabe an Claude (ntfy #ki) mit Prompt zum Kopieren. Gibt (Status, Antwort) zurück."""
    v = ki.decide(store, vid, ja)
    pub = ki._public_step(v)   # nie den Einmal-Code zurückgeben
    if not ja or not v.get("neu"):   # Nein, schon entschieden oder ein zweiter Tap gleichzeitig: nichts doppelt tun
        return 200, {"ok": True, "vorschlag": pub}
    cfg = store.config()
    if v["art"] == "aktion":
        did = safe_run(v["aktion"], cfg)
        if did:
            ki.finish(store, vid, did)
        else:   # nichts passiert: offen lassen, damit Julius es später noch einmal versuchen kann
            ki.finish(store, vid, "Das ging gerade nicht (läuft schon oder ist nicht eingerichtet). Bitte später noch einmal.", status="offen")
        store.log("info", f"KI-Vorschlag {'umgesetzt' if did else 'nicht möglich'}: {v['titel'][:80]}. {did}")
        return 200, {"ok": True, "did": did, "offen": not did, "vorschlag": pub}
    text = ki.task_prompt(v)
    sent = False
    try:
        sent = push.send("KI-Vorschlag für Claude", f"{v['titel'][:120]}\n#ki", tags=["bulb"],
                         click=push.link((cfg.get("base_url") or "").rstrip("/"), "#zentrale/ki"), priority=3, force=True)
    except Exception as e:  # ntfy nicht erreichbar: dann eben nur der Prompt
        store.log("warn", f"KI-Nachricht ging nicht raus: {e}")
    ki.finish(store, vid, "Nachricht an Claude geschickt." if sent else "Prompt zum Kopieren ist bereit.")
    store.log("info", f"KI-Vorschlag an Claude: {v['titel'][:80]}")
    return 200, {"ok": True, "sent": sent, "prompt": text, "vorschlag": pub}


def ki_ask(v, cfg):
    """Fragt Julius per ntfy, ob das KI-Team einen Vorschlag umsetzen darf (seit 18.12.2026, Julius' Wunsch).
    Die Knöpfe Ja/Nein schickt das Handy direkt an die Zentrale (geht nur, wenn das Handy die Zentrale erreicht, zum Beispiel im
    WLAN zu Hause). Der Knopf trägt nur einen Einmal-Code für genau diesen Vorschlag, kein Passwort."""
    base = (cfg.get("base_url") or "").rstrip("/")
    was = "Die App macht das selbst (sicher)." if v["art"] == "aktion" else "Claude setzt das im Repo um."
    text = f"{v['titel'][:140]}\n{(v.get('warum') or '')[:200]}\n{was}\n#ki"
    actions = []
    if base:
        url = base + "/ki/antwort"
        actions = [{"action": "http", "label": "Ja, umsetzen", "url": url, "method": "POST", "clear": True,
                    "headers": {"Content-Type": "application/json"}, "body": json.dumps({"t": v["token"], "ja": True})},
                   {"action": "http", "label": "Nein", "url": url, "method": "POST", "clear": True,
                    "headers": {"Content-Type": "application/json"}, "body": json.dumps({"t": v["token"], "ja": False})},
                   {"action": "view", "label": "Ansehen", "url": push.link(base, "#zentrale/heute")}]
    else:
        text += "\nAntworten bitte in der Zentrale unter Heute (die Adresse der Zentrale kennt die App noch nicht)."
    return push.send("Die KI fragt: Darf ich?", text, tags=["robot"], click=push.link(base, "#zentrale/heute"), actions=actions)


def beheben(lane_id, node_id):
    """Knopf „Beheben“ (17.12.2026): sicherer Schritt der App + Nachricht über ntfy + Prompt zum Kopieren.
    Lädt nie etwas hoch und postet nichts. Gibt (Status, Antwort) zurück."""
    lane, node = hilfe.find(LAST.get("ablauf"), lane_id, node_id)
    if not lane or not node:
        return 404, {"error": "Diese Station kenne ich nicht. Bitte die Seite neu laden."}
    if hilfe.needs_connect(lane, node):
        return 200, {"ok": True, "connect": lane["id"], "text": "Hier fehlt die Verbindung. Bitte den Kanal neu verbinden."}
    cfg = store.config()
    did = safe_run(hilfe.safe_step(node), cfg)
    errors = hilfe.recent_errors(store.state().get("events"))
    text = hilfe.prompt(lane, node, errors)
    sent = False
    try:
        sent = push.send(f"Beheben: {lane.get('name')}", hilfe.message(lane, node, did, errors), tags=["wrench"],
                         click=push.link((cfg.get("base_url") or "").rstrip("/"), "#zentrale/heute"), force=True)
    except Exception as e:  # ntfy nicht erreichbar: dann eben nur der Prompt
        store.log("warn", f"Beheben-Nachricht ging nicht raus: {e}")
    hilfe.record(store, {"at": store.now().isoformat(timespec="seconds"), "lane": lane["id"], "node": node.get("id"),
                         "name": f"{lane.get('name')} · {node.get('name')}", "did": did, "sent": sent})
    store.log("info", f"Beheben gedrückt: {lane.get('name')} · {node.get('name')}." + (f" {did}" if did else ""))
    return 200, {"ok": True, "did": did, "sent": sent, "prompt": text}


def kanalwunsch(name, idee):
    """„Ganz neuer Kanal“: braucht neuen Code, darum Nachricht an Claude (ntfy) und Prompt zum Kopieren."""
    name = name.strip()
    if not name:
        return 400, {"error": "Bitte einen Namen für den Kanal eintragen."}
    text = hilfe.wunsch_prompt(name, idee)
    sent = False
    try:
        sent = push.send("Neuer Kanal gewünscht", f"{name[:60]}: {idee[:300]}\n#neuerkanal", tags=["tv"], force=True)
    except Exception as e:
        store.log("warn", f"Kanal-Wunsch ging nicht raus: {e}")
    hilfe.record(store, {"at": store.now().isoformat(timespec="seconds"), "lane": "neu", "node": "", "name": f"Neuer Kanal: {name[:60]}",
                         "did": "", "sent": sent})
    return 200, {"ok": True, "sent": sent, "prompt": text}


def main():
    store.init()
    import durchblick_inbox
    store._safe(durchblick_inbox.uhr_richten, 0)
    store._safe(durchblick_inbox.superkraft_einplanen, [])
    neu, online = store._safe(durchblick_inbox.verlorene, ([], []))
    if neu or online:
        store.log("warn", f"Sicherung zurückgespielt: {len(neu)} geplante Videos fehlen, Server und PC liefern sie neu. {len(online)} sind wahrscheinlich schon online und kommen nicht noch einmal.")
    elevenlabs.MERKEN = store.path("stimmen")
    elevenlabs.DARF_GEFUEHL = guthaben.gefuehl_drin
    ki.CHANNELS_SOURCE = lambda: (LAST.get("ablauf") or {}).get("kanaele", [])
    ki.EXECUTOR = safe_run
    ki.ASK = ki_ask
    ki.PUSH_ALERT = push.alert
    store.LISTENERS.append(live_push)
    clips.stale_cleanup()
    kunden.nach_neustart()
    for faden in (briefkasten.hoeren, kunden_worker, kunden_schnitt_worker):
        threading.Thread(target=faden, daemon=True).start()
    threading.Thread(target=scheduler, daemon=True).start()
    threading.Thread(target=clip_worker, daemon=True).start()
    threading.Thread(target=clipi_worker, daemon=True).start()
    threading.Thread(target=push_worker, daemon=True).start()
    threading.Thread(target=anruf_worker, daemon=True).start()
    threading.Thread(target=relax_worker, daemon=True).start()
    threading.Thread(target=en_worker, daemon=True).start()
    threading.Thread(target=durchblick_worker, daemon=True).start()
    threading.Thread(target=serverbau_worker, daemon=True).start()
    threading.Thread(target=mia_worker, daemon=True).start()
    threading.Thread(target=ki_worker, daemon=True).start()
    threading.Thread(target=ready_worker, daemon=True).start()
    background(warm_thumbs)
    print(f"Shorts-Zentrale läuft auf Port {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
