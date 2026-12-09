"""Video-Clipper: macht aus langen Videos fertige Shorts (9:16, Untertitel Wort für Wort, Hook-Text).

Eine Kampagne ist ein Eingangsvideo und die Clips daraus:
  1. Eingang   Datei im Ordner DATA_DIR/inbox (auf ZimaOS: AppData/shorts-zentrale/inbox), Upload auf der
               Website oder Webhook (POST /webhook/video, siehe server.py)
  2. Rechte    Geschnitten wird erst nach der Bestätigung „Das Video ist von mir oder ich darf es verwenden“
               (Einstellung „Ordner-Videos sofort schneiden“ setzt sie für den Ordner automatisch)
  3. Abhören   faster-whisper schreibt auf dem Server mit, was gesagt wird, mit Zeit für jedes Wort
  4. Auswahl   Abschnitte zwischen min_len und max_len Sekunden, die an Satzgrenzen beginnen und enden.
               Punkte gibt es für einen starken ersten Satz (Frage, Zahl, „du“, starke Wörter), für die
               Stichwörter aus den Einstellungen, ein gutes Sprechtempo und laute Stellen.
  5. Schnitt   ffmpeg: 9:16 (Mitte oder ganzes Bild mit unscharfem Rahmen), Untertitel als ASS mit dem
               gerade gesprochenen Wort in Orange, Hook-Text in den ersten Sekunden, Lautheit -14 LUFS
  6. Freigabe  Clips warten in der Freigabe-Station. Freigegebene postet der Publisher verteilt auf die
               Sendeplätze (Einstellung „Clips pro Tag“).

Gespeichert wird in DATA_DIR/campaigns/<id>/: campaign.json, source.<endung>, transcript.json, clips/.
"""
import datetime as dt
import json
import os
import re
import secrets
import shutil
import subprocess
import time
import unicodedata
import zlib
import urllib.parse

import numpy as np

import musik
import store

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi")
MAX_UPLOAD = 16 * 1024 ** 3  # 16 GB
ID_RE = re.compile(r"[a-z0-9-]{3,60}")
W, H = 1080, 1920

# Wörter, die einen ersten Satz stark machen (klein geschrieben, ohne Satzzeichen)
HOOK_WORDS = set("""warum wieso weshalb wie was wer geheim geheimnis niemand nie niemals immer fehler trick tricks wahrheit
verrückt krass unglaublich wichtig wichtigste eigentlich achtung problem lösung geld million millionen milliarden
schnell sofort heimlich verboten gefährlich besten beste schlimmste größte kleinste stell stellt einfach genial
why how what who secret nobody never always mistake truth crazy insane important problem money million fastest
best worst biggest stop imagine""".split())
YOU = {"du", "dich", "dir", "dein", "deine", "deinen", "deinem", "ihr", "euch", "euer", "eure", "you", "your"}
FILLER = {"also", "ähm", "äh", "ähh", "und", "ja", "so", "okay", "ok", "genau", "naja", "um", "uh", "so,", "and", "yeah"}
NUMBER_WORDS = set("""eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf zwanzig dreißig hundert tausend
million millionen one two three four five ten hundred thousand""".split())

TRANSCRIBE = None  # Tests setzen hier eine eigene Funktion ein (path, language, model, progress) -> words


# --- Speicher ---------------------------------------------------------------------

def inbox_dir():
    return store.path("inbox")


def camp_dir(cid, *parts):
    if not ID_RE.fullmatch(cid or ""):
        raise ValueError("Unbekannte Kampagne.")
    return store.path("campaigns", cid, *parts)


def load(cid):
    with open(camp_dir(cid, "campaign.json"), encoding="utf-8") as f:
        return json.load(f)


def save(c):
    path = camp_dir(c["id"], "campaign.json")
    with store.LOCK:
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=2)
        os.replace(path + ".tmp", path)


def update(cid, fn):
    """Liest, ändert und speichert eine Kampagne unter der Sperre."""
    with store.LOCK:
        c = load(cid)
        fn(c)
        save(c)
        return c


def all_campaigns():
    out = []
    root = store.path("campaigns")
    for cid in os.listdir(root) if os.path.isdir(root) else []:
        try:
            out.append(load(cid))
        except (OSError, ValueError):
            continue
    out.sort(key=lambda c: c.get("created_at") or "", reverse=True)
    return out


def source_path(c):
    return camp_dir(c["id"], c["file"])


def clip_path(c, clip, ext="mp4"):
    return camp_dir(c["id"], "clips", f"{clip['n']:02d}.{ext}")


def _slug(name):
    t = unicodedata.normalize("NFKD", name.lower().replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue"))
    t = re.sub(r"[^a-z0-9]+", "-", t.encode("ascii", "ignore").decode()).strip("-")
    return (t[:40].strip("-") or "video")


def _new_id(name):
    while True:
        cid = f"{_slug(name)}-{secrets.token_hex(2)}"
        if not os.path.exists(store.path("campaigns", cid)):
            return cid


def _nice_name(filename):
    base = os.path.splitext(os.path.basename(filename))[0]
    return re.sub(r"[_\s]+", " ", base).strip()[:80] or "Video"


def _clean_text(value, limit):
    return " ".join(str(value or "").split())[:limit]


def create(name, origin, rights=False, credit="", ext=".mp4", ready=False, quick=False, music=False):
    """Legt eine leere Kampagne an. Danach die Quelldatei nach camp_dir(id, file) schreiben und attach() aufrufen.

    ready=True: fertiges Video für den Clip-Kanal (Clipi). Es wird nicht geschnitten, sondern so wie es ist
    in die Warteschlange gelegt und automatisch gepostet.
    quick=True: für Clipi in viele kurze Clips (~20 s) mit Hook und Untertiteln schneiden, gleich freigegeben."""
    name = _clean_text(name, 80) or "Video"
    cid = _new_id(name)
    os.makedirs(store.path("campaigns", cid, "clips"), exist_ok=True)
    c = {"id": cid, "name": name, "origin": origin, "credit": _clean_text(credit, 80), "rights": bool(rights),
         "created_at": store.now().isoformat(timespec="seconds"), "file": "source" + ext.lower(),
         "status": "laedt", "progress": 0, "error": None, "duration": None, "clips": []}
    if ready:
        c["ready"] = True
        if music:  # Clipi „ganz, mit Musik“: Bild unverändert, YouTube-sichere Musik darunter (musik.py)
            c["music"] = True
    elif quick:
        c["quick"] = True
    save(c)
    return c


def attach(cid):
    """Die Quelldatei ist vollständig da: Kampagne wartet jetzt auf Bestätigung oder aufs Schneiden."""
    c = update(cid, lambda c: c.update(status="wartet" if c["rights"] else "neu", progress=0))
    store.log("info", f"Neues Video im Eingang: {c['name']}" + ("" if c["rights"] else " (bitte Rechte bestätigen)"),
              agent="clipper", kind="input", source=c["origin"])
    return c


def add_file(path, origin, rights=False, credit="", name=None, move=True):
    ext = os.path.splitext(path)[1].lower()
    c = create(name or _nice_name(path), origin, rights, credit, ext if ext in VIDEO_EXT else ".mp4")
    (shutil.move if move else shutil.copyfile)(path, source_path(c))
    return attach(c["id"])


def add_stream(rfile, length, filename, origin, rights=False, credit="", name=None, ready=False, quick=False,
               music=False):
    """Speichert einen Upload direkt in eine neue Kampagne, Stück für Stück (auch mehrere GB)."""
    if not 0 < length <= MAX_UPLOAD:
        raise ValueError("Die Datei ist leer oder größer als 16 GB.")
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in VIDEO_EXT:
        raise ValueError("Bitte ein Video hochladen (mp4, mov, mkv, webm).")
    c = create(name or _nice_name(filename), origin, rights, credit, ext, ready=ready, quick=quick, music=music)
    target, left = source_path(c), length
    try:
        with open(target + ".part", "wb") as f:
            while left > 0:
                chunk = rfile.read(min(left, 1024 * 1024))
                if not chunk:
                    raise ValueError("Der Upload wurde abgebrochen.")
                f.write(chunk)
                left -= len(chunk)
        os.replace(target + ".part", target)
    except Exception:
        shutil.rmtree(store.path("campaigns", c["id"]), ignore_errors=True)
        raise
    return attach(c["id"])


def check_url(url):
    if not re.match(r"https?://", url or ""):
        raise ValueError("Bitte einen Link einfügen, der mit http:// oder https:// beginnt.")
    if re.search(r"(youtube\.com|youtu\.be|tiktok\.com|instagram\.com)", url):
        raise ValueError("Links zu YouTube, TikTok oder Instagram werden nicht geladen. "
                         "Nimm den Link zur Videodatei, zum Beispiel aus Google Drive oder Dropbox.")


def direct_link(url):
    """Macht aus Freigabe-Links von Google Drive und Dropbox einen direkten Download-Link."""
    url = (url or "").strip()
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^#]*&)?id=)([\w-]{10,})", url)
    if m:
        return f"https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t"
    if re.search(r"(^https?://)(www\.)?dropbox\.com/", url):
        url = re.sub(r"([?&])dl=0", r"\1dl=1", url)
        if not re.search(r"[?&]dl=1", url):
            url += ("&" if "?" in url else "?") + "dl=1"
    return url


def _link_filename(r, url):
    cd = r.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*=UTF-8''([^;]+)", cd) or re.search(r'filename="?([^";]+)"?', cd)
    if m:
        return os.path.basename(urllib.parse.unquote(m.group(1)))
    return os.path.basename(urllib.parse.urlsplit(url).path) or "video.mp4"


def add_url(url, rights=False, credit="", name=None, source="webhook"):
    """Lädt eine Videodatei von einem Link (Google Drive, Dropbox oder direkte Adresse). Keine YouTube-Links."""
    import urllib.request

    check_url(url)
    url = direct_link(url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (shorts-zentrale)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        ctype = r.headers.get("Content-Type", "")
        if ctype.startswith("text/html"):
            raise ValueError("Unter dem Link liegt kein Video. Bei Google Drive oder Dropbox den Link auf "
                             "„Jeder mit dem Link“ stellen und den Link zur Datei nehmen, nicht zum Ordner.")
        if not (ctype.startswith("video/") or "octet-stream" in ctype or ctype.startswith("binary/")):
            raise ValueError("Unter dem Link liegt kein Video.")
        filename = _link_filename(r, url)
        if os.path.splitext(filename)[1].lower() not in VIDEO_EXT:
            filename += ".mp4"
        length = int(r.headers.get("Content-Length") or 0)
        if length:
            return add_stream(r, length, filename, source, rights, credit, name)
        c = create(name or _nice_name(filename), source, rights, credit, os.path.splitext(filename)[1])
        size = 0
        with open(source_path(c), "wb") as f:
            while chunk := r.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD:
                    shutil.rmtree(store.path("campaigns", c["id"]), ignore_errors=True)
                    raise ValueError("Die Datei ist größer als 16 GB.")
                f.write(chunk)
        return attach(c["id"])


_sizes = {}


def scan_inbox(auto_start=False):
    """Übernimmt fertig kopierte Videos aus dem Eingangsordner (Größe zwei Durchläufe lang gleich)."""
    folder = inbox_dir()
    os.makedirs(folder, exist_ok=True)
    added = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name.startswith(".") or not name.lower().endswith(VIDEO_EXT) or not os.path.isfile(path):
            continue
        size = os.path.getsize(path)
        if _sizes.get(name) != size or time.time() - os.path.getmtime(path) < 15:
            _sizes[name] = size
            continue
        _sizes.pop(name, None)
        try:
            added.append(add_file(path, "ordner", rights=auto_start))
        except OSError as e:
            store.log("error", f"Video aus dem Eingang konnte nicht übernommen werden ({name}): {e}", agent="clipper")
    return added


def inbox_count():
    folder = inbox_dir()
    try:
        return sum(1 for n in os.listdir(folder) if n.lower().endswith(VIDEO_EXT) and not n.startswith("."))
    except OSError:
        return 0


# --- Aktionen aus der Website -----------------------------------------------------------

def confirm(cid, credit=None):
    def go(c):
        c["rights"] = True
        if credit is not None:
            c["credit"] = _clean_text(credit, 80)
        if c["status"] == "neu":
            c["status"] = "wartet"
    return update(cid, go)


def retry(cid):
    def go(c):
        if c["status"] != "fehler":
            raise ValueError("Die Kampagne läuft schon oder ist fertig.")
        c.update(status="wartet" if c["rights"] else "neu", error=None, progress=0)
    return update(cid, go)


def delete(cid):
    path = camp_dir(cid)
    if not os.path.isdir(path):
        raise ValueError("Unbekannte Kampagne.")
    if _running.get("id") == cid:
        raise ValueError("Die Kampagne wird gerade geschnitten. Bitte warten, bis sie fertig ist.")
    shutil.rmtree(path)


def set_clip(cid, n, action, title=None):
    def go(c):
        clip = next((x for x in c["clips"] if x["n"] == n), None)
        if not clip:
            raise ValueError("Unbekannter Clip.")
        if clip["status"] == "gepostet":
            raise ValueError("Der Clip ist schon online.")
        if action == "approve":
            clip["status"] = "freigegeben"
        elif action == "reject":
            clip["status"] = "abgelehnt"
        elif action == "restore":
            clip["status"] = "neu"
        elif action == "title":
            t = _clean_text(title, 90)
            if len(t) < 3:
                raise ValueError("Der Titel ist zu kurz.")
            clip["title"] = t
        else:
            raise ValueError("Unbekannte Aktion.")
    return update(cid, go)


PLATFORMS = ("tiktok", "instagram")


def set_shared(cid, n, platform, done):
    """Merkt sich, dass ein Clip von Hand auf TikTok oder Instagram gepostet wurde."""
    if platform not in PLATFORMS:
        raise ValueError("Unbekannte Plattform.")

    def go(c):
        clip = next((x for x in c["clips"] if x["n"] == n), None)
        if not clip:
            raise ValueError("Unbekannter Clip.")
        shared = dict(clip.get("shared") or {})
        if done:
            shared[platform] = store.now().isoformat(timespec="seconds")
        else:
            shared.pop(platform, None)
        clip["shared"] = shared
    return update(cid, go)


def caption(c, clip):
    """Text zum Einfügen bei TikTok oder Instagram: Titel, Quelle, Hashtags."""
    tags = ["#" + re.sub(r"\W+", "", k) for k in re.split(r"[,;]\s*|\s+", c.get("keywords") or "") if re.sub(r"\W+", "", k)][:5]
    out = clip.get("title", "")
    if c.get("credit"):
        out += f"\n\nOriginal: {c['credit']}"
    if (clip.get("music") or {}).get("credit"):
        out += "\n" + clip["music"]["credit"]
    return out + "\n\n" + " ".join(tags + ["#fyp", "#clips"])


def approve_waiting():
    """Alle wartenden Clips freigeben (wenn die automatische Freigabe eingeschaltet wird)."""
    def go(c):
        for x in c["clips"]:
            if x["status"] == "neu":
                x["status"] = "freigegeben"
    for c in all_campaigns():
        if any(x["status"] == "neu" for x in c["clips"]):
            update(c["id"], go)


# --- Posten ------------------------------------------------------------------------------

def auto_allowed(c):
    """Darf die Zentrale Clips dieser Kampagne selbst posten? Nicht bei Content-Rewards- bzw. Whop-Kampagnen:
    dort muss Julius den Link innerhalb von 30 Minuten nach dem Posten einreichen, sonst zählt der Clip nicht.
    Solche Clips postet er mit „Jetzt posten“, wenn er am Rechner ist."""
    return not c.get("program")


def is_clipi(c):
    """Video aus der Clipi-Warteschlange (fertig oder Schnellschnitt): läuft nur auf dem Clip-Kanal."""
    return bool(c.get("ready") or c.get("quick"))


def ready_clips(auto=False, main=False):
    """Freigegebene, noch nicht gepostete Clips. Verteilt über die Kampagnen (nicht alle aus einer am Stück).

    auto=True: nur Clips, die automatisch auf einem Sendeplatz laufen dürfen (siehe auto_allowed).
    main=True: für den Hauptkanal, also ohne die Clipi-Warteschlange.
    """
    out = []
    for c in all_campaigns():
        if auto and not auto_allowed(c):
            continue
        if main and is_clipi(c):
            continue
        posted = sum(1 for x in c["clips"] if x["status"] == "gepostet")
        for clip in c["clips"]:
            if clip["status"] == "freigegeben" and os.path.exists(clip_path(c, clip)):
                out.append((posted, c.get("created_at") or "", clip["n"], c, clip))
    out.sort(key=lambda x: x[:3])
    return [(c, clip) for *_, c, clip in out]


def posted_today(uploads, day=None):
    day = day or store.now().date().isoformat()
    return sum(1 for u in uploads if u.get("kind") == "clip" and (u.get("posted_at") or "")[:10] == day)


def choose_for_slot(slot, hours, per_day, uploads, scripts_left=True):
    """Ob zu diesem Sendeplatz ein Clip statt eines KI-Shorts kommt (gleichmäßig über den Tag verteilt)."""
    if per_day <= 0 or posted_today(uploads) >= per_day:
        return None
    ready = ready_clips(auto=True, main=True)
    if not ready:
        return None
    if not scripts_left:
        return ready[0]
    if not slot:
        return None
    hrs = sorted(int(h) for h in hours)
    hour = int(slot.rsplit("-", 1)[-1])
    idx = hrs.index(hour) if hour in hrs else 0
    per_day = min(per_day, len(hrs))
    positions = {min(len(hrs) - 1, int((i + 0.5) * len(hrs) / per_day)) for i in range(per_day)}
    return ready[0] if idx in positions else None


def upload_spec(c, clip):
    lang = (c.get("language") or "de")[:2]
    rules = rules_for(c)
    tags = ["shorts", "clip"] + [k for k in re.split(r"[,;]\s*|\s+", c.get("keywords") or "") if k][:8]
    if (rules.get("caption") or "").strip():  # Pflicht-Text der Kampagne, unverändert (nichts anhängen)
        title = (rules.get("screen_text") or "").strip()[:95] or clip["title"]
        return {"title": title, "description": rules["caption"].strip(), "tags": tags, "language": lang}
    desc = clip.get("text", "")
    if len(desc) > 280:
        desc = desc[:277].rsplit(" ", 1)[0] + " …"
    if c.get("credit"):
        desc += f"\n\nOriginal: {c['credit']}"
    if (clip.get("music") or {}).get("credit"):  # Namensnennung, wenn die Lizenz des Tracks sie verlangt
        desc += "\n" + clip["music"]["credit"]
    return {"title": clip["title"], "description": desc + "\n\n#shorts", "tags": tags, "language": lang}


def mark_posted(cid, n, video_id):
    def go(c):
        for x in c["clips"]:
            if x["n"] == n:
                x.update(status="gepostet", video_id=video_id, posted_at=store.now().isoformat(timespec="seconds"))
    return update(cid, go)


def upload_record(c, clip, slot, video_id):
    """Eintrag für state.json → uploads (wie bei KI-Shorts, mit kind="clip")."""
    return {"slot": slot, "slug": f"clip-{c['id']}-{clip['n']}", "video_id": video_id, "title": clip["title"],
            "posted_at": store.now().isoformat(timespec="seconds"), "marks": clip.get("marks"),
            "duration": clip.get("duration"), "kind": "clip", "campaign": c["id"], "n": clip["n"],
            "niche": "Clip", "sentences": clip.get("sentences"), "features": clip.get("variant")}


# --- Übersicht für die Website -------------------------------------------------------------

def summary():
    camps = all_campaigns()
    today = store.now().date().isoformat()
    clips = [x for c in camps for x in c["clips"]]
    active = [c for c in camps if not c.get("ready") and (c["status"] in ("laedt", "neu", "wartet", "hoert", "schneidet")
              or any(x["status"] in ("neu", "freigegeben") for x in c["clips"]))]
    # Jedes hochgeladene Video ist intern eine "Kampagne". Für die Anzeige zählen echte Whop-Kampagnen:
    # Videos derselben Whop-Kampagne zusammen, Videos ohne Whop-Kampagne einzeln.
    groups = {c.get("program") or "video:" + c["id"] for c in active}
    out = []
    for c in [c for c in camps if not c.get("ready")][:30]:  # fertige Clipi-Videos stehen in der eigenen Warteschlange
        out.append({k: c.get(k) for k in ("id", "name", "origin", "credit", "rights", "created_at", "status",
                                          "progress", "error", "duration", "language", "finished_at", "program")}
                   | {"clips": [{k: x.get(k) for k in ("n", "start", "end", "duration", "title", "hook", "score",
                                                         "status", "video_id", "posted_at", "text", "shared")}
                                | {"caption": caption(c, x)}
                                for x in c["clips"]]})
    return {
        "campaigns": out,
        "totals": {"campaigns": len(camps), "active": len(groups), "active_videos": len(active), "clips": len(clips),
                   "clips_today": sum(1 for c in camps if (c.get("finished_at") or "")[:10] == today
                                      for _ in c["clips"]),
                   "waiting": sum(1 for x in clips if x["status"] == "neu"),
                   "approved": sum(1 for x in clips if x["status"] == "freigegeben"),
                   "posted": sum(1 for x in clips if x["status"] == "gepostet"),
                   "unconfirmed": sum(1 for c in camps if c["status"] == "neu"),
                   "inbox": inbox_count()},
        "running": _running.get("id"),
    }


# --- Verarbeitung -----------------------------------------------------------------------------

_running = {}


def next_job():
    waiting = [c for c in all_campaigns() if c["status"] == "wartet" and c.get("rights")]
    return min(waiting, key=lambda c: c.get("created_at") or "") if waiting else None


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                         capture_output=True, text=True, timeout=120)
    if out.returncode:
        raise RuntimeError("Die Datei ist kein lesbares Video.")
    info = json.loads(out.stdout)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        raise RuntimeError("Die Datei enthält kein Bild.")
    dur = float(info.get("format", {}).get("duration") or v.get("duration") or 0)
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    rot = 0
    for sd in v.get("side_data_list") or []:
        rot = int(sd.get("rotation") or 0) or rot
    if abs(rot) in (90, 270):
        w, h = h, w
    return {"duration": dur, "width": w, "height": h,
            "audio": any(s.get("codec_type") == "audio" for s in info.get("streams", []))}


def loudness(path):
    """Lautstärke (RMS) je halbe Sekunde, 8 kHz Mono reicht dafür."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    vals = []
    while True:
        b = p.stdout.read(8000)
        if not b:
            break
        a = np.frombuffer(b[: len(b) // 2 * 2], dtype=np.int16).astype(np.float32)
        vals.append(float(np.sqrt(np.mean(a * a))) if len(a) else 0.0)
    p.wait()
    return vals


_models = {}


def _whisper(model_name):
    from faster_whisper import WhisperModel

    if model_name not in _models:
        _models.clear()  # immer nur ein Modell im Speicher
        baked = os.path.join(HERE, "models", "whisper", model_name)  # „base“ liegt im Docker-Image bereit
        threads = max(1, (os.cpu_count() or 2) // 2)  # die andere Hälfte bleibt für Uploads und Website
        _models[model_name] = WhisperModel(baked if os.path.isfile(os.path.join(baked, "model.bin")) else model_name, device="cpu",
                                           compute_type="int8", cpu_threads=threads,
                                           download_root=store.path("models"))
    return _models[model_name]


def pcm16k(path):
    """Ton als 16-kHz-Mono für Whisper. Über ffmpeg statt PyAV: neuere PyAV-Versionen passen nicht zu faster-whisper."""
    out = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True, timeout=3600).stdout
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768.0


def whisper_words(path, language, model_name, progress):
    model = _whisper(model_name)
    segments, info = model.transcribe(pcm16k(path), language=None if language == "auto" else language, beam_size=1,
                                      word_timestamps=True, vad_filter=True)
    words, total = [], info.duration or 1
    for seg in segments:
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                words.append({"w": text, "s": round(w.start, 2), "e": round(w.end, 2)})
        progress(min(1.0, seg.end / total))
    return {"language": info.language, "words": words}


def sentences(words):
    """Wörter zu Sätzen: Ende bei . ! ? oder einer Pause über 1,2 s."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if re.search(r"[.!?…]$", w["w"]) or not nxt or nxt["s"] - w["e"] > 1.2 or len(cur) >= 40:
            out.append({"s": cur[0]["s"], "e": cur[-1]["e"], "words": cur, "text": " ".join(x["w"] for x in cur)})
            cur = []
    return out


def _plain(word):
    return re.sub(r"[^\wäöüß]", "", word.lower())


def hook_points(sentence):
    ws = [_plain(w["w"]) for w in sentence["words"]]
    pts = 0.0
    if sentence["text"].rstrip().endswith("?"):
        pts += 2
    if any(re.search(r"\d", w["w"]) for w in sentence["words"]) or any(w in NUMBER_WORDS for w in ws):
        pts += 1
    if any(w in YOU for w in ws):
        pts += 1
    pts += min(2, sum(1 for w in ws if w in HOOK_WORDS))
    if len(ws) <= 12:
        pts += 1
    if ws and ws[0] in FILLER:
        pts -= 1.5
    return pts


CONNECT = {"und", "aber", "weil", "denn", "also", "oder", "sondern", "dass", "deshalb", "deswegen", "außerdem", "and", "but", "because", "so"}
STOPWORDS = set("""der die das den dem des ein eine einen einem einer ist sind war waren hat haben wird werden nicht auch noch nur
schon mal man es sie er wir ich du ihr sich mit von zu im in am an auf für bei aus nach wie was wenn als dann da hier ja nein
the a an of to is are was in on and for it that this""".split())


def completeness_points(part):
    """Ganzer Gedanke (Idee aus AutoClip: Struktur): beginnt nicht mitten im Satz, endet mit einem Satzzeichen."""
    pts = 0.0
    first = _plain(part[0]["words"][0]["w"]) if part[0]["words"] else ""
    if first in CONNECT:
        pts -= 1.0  # setzt einen vorigen Satz fort
    last = part[-1]["text"].rstrip()
    pts += 1.0 if re.search(r"[.!?…]$", last) else -1.0
    return pts


def density_points(part):
    """Informationsdichte (Idee aus AutoClip): viele verschiedene Inhaltswörter, wenig Füllwörter."""
    ws = [_plain(w["w"]) for s in part for w in s["words"]]
    ws = [w for w in ws if w]
    if len(ws) < 8:
        return 0.0
    content = [w for w in ws if w not in STOPWORDS and w not in FILLER and len(w) > 3]
    variety = len(set(content)) / len(ws)
    return max(-1.0, min(1.5, (variety - 0.35) * 5))


def candidates(sents, rms, keywords, min_len, max_len):
    target = (min_len + max_len) / 2
    mean = (sum(rms) / len(rms)) if rms else 0
    p90 = sorted(rms)[int(len(rms) * 0.9)] if rms else 0
    kws = [k.lower() for k in re.split(r"[,;]\s*|\s+", keywords or "") if len(k) > 2]
    out = []
    for i, first in enumerate(sents):
        for j in range(i, len(sents)):
            dur = sents[j]["e"] - first["s"]
            if dur > max_len:
                break
            if dur < min_len:
                continue
            part = sents[i:j + 1]
            text = " ".join(s["text"] for s in part).lower()
            n_words = sum(len(s["words"]) for s in part)
            score = hook_points(first)
            score += min(6, 1.5 * sum(text.count(k) for k in kws))
            wps = n_words / dur
            score += 1 if 2.2 <= wps <= 4.2 else -1 if wps < 1.2 else 0
            if rms and mean > 0:
                seg = rms[int(first["s"] * 2):int(sents[j]["e"] * 2) + 1] or [0]
                ratio = (sum(seg) / len(seg)) / mean
                score += max(-1, min(1.5, (ratio - 1) * 3))
                score += 0.5 if max(seg) >= p90 else 0
            if len(part[-1]["words"]) <= 10:
                score += 0.5  # kurzer letzter Satz: wirkt wie eine Pointe
            score += completeness_points(part) + density_points(part)
            score -= 1.5 * abs(dur - target) / target
            out.append({"start": first["s"], "end": sents[j]["e"], "score": score, "i": i, "j": j})
    return out


MIN_CLIP = 8  # kürzester Clip in Sekunden, wenn ein kurzes Video auf mehrere Clips verteilt wird


def energy_windows(rms, duration, length, count):
    """Ohne Sprache: die lautesten Abschnitte."""
    if not rms:  # Video ohne Ton: gleichmäßig verteilt
        n = max(1, int(duration // max(1.0, length)))
        return [{"start": k * length, "end": min(duration, (k + 1) * length), "score": 0} for k in range(n)]
    step = max(1, int(length * 2))
    wins = []
    for k in range(0, max(1, len(rms) - step + 1), 2 if count > 1 else max(1, step // 2)):
        wins.append({"start": k / 2, "end": min(duration, k / 2 + length), "score": sum(rms[k:k + step]) / step})
    return wins or [{"start": 0, "end": min(duration, length), "score": 0}]


def clip_lengths(duration, count, min_len, max_len, hard=0):
    """Clip-Länge passend zum Video: Bei kurzen Videos (z. B. Trailern) werden die Clips kürzer,
    damit trotzdem die eingestellte Zahl herauskommt."""
    lo, hi = sorted((min_len, max_len))
    hi = min(hi, max(lo, duration))
    floor = max(MIN_CLIP, hard)
    if count > 1 and 0.75 * duration < count * hi:
        hi = max(floor, min(hi, 0.75 * duration / count))  # Luft lassen, damit alle Clips nebeneinander passen
        lo = max(floor * 0.75, min(lo, hi * 0.6))
    if hard:  # Vorgabe der Kampagne (z. B. "mindestens 10 Sekunden")
        hi = max(hi, hard)
        lo = max(lo, hard)
    return lo, hi


def choose_parts(sents, rms, duration, settings):
    """Die besten Stellen. Zuerst ganze Sätze; fehlen dann noch Clips, füllen die lautesten
    Abschnitte auf (wichtig bei Trailern mit wenig Sprache)."""
    count = settings["clips"]
    lo, hi = clip_lengths(duration, count, settings["min_len"], settings["max_len"], settings.get("min_clip") or 0)
    chosen = pick(candidates(sents, rms, settings["keywords"], lo, hi), count)
    if len(chosen) < count:
        chosen = pick(energy_windows(rms, duration, min(hi, duration), count), count, taken=chosen)
    while len(chosen) < count:  # notfalls die größte freie Lücke nehmen
        edges = [0.0] + [x for c in sorted(chosen, key=lambda c: c["start"]) for x in (c["start"], c["end"])] + [duration]
        free = max(((edges[k], edges[k + 1]) for k in range(0, len(edges), 2)), key=lambda g: g[1] - g[0])
        if free[1] - free[0] - 1.0 < max(MIN_CLIP * 0.75, settings.get("min_clip") or 0):
            break
        a = free[0] + (0.5 if free[0] > 0 else 0)
        b = min(free[1] - (0.5 if free[1] < duration else 0), a + hi)
        chosen = sorted(chosen + [{"start": a, "end": b, "score": 0}], key=lambda c: c["start"])
    hard = settings.get("min_clip") or 0
    return [c for c in chosen if c["end"] - c["start"] >= hard - 0.01] if hard else chosen


# --- Vorgaben einer Whop-Kampagne (Text, Logo, Mindestlänge, Sprache) --------------------------

def logo_path(pid):
    return store.path("whop-logos", f"{pid}.png")


def rules_for(c):
    """Vorgaben der Whop-Kampagne, zu der das Video gehört (leer ohne Kampagne)."""
    if not c.get("program"):
        return {}
    import whop
    item = whop.find(c["program"]) or {}
    rules = dict(item.get("rules") or {})
    if os.path.exists(logo_path(item.get("id", ""))) if item else False:
        rules["logo_file"] = logo_path(item["id"])
    return rules


def banned_hit(text, banned):
    """Erstes verbotenes Wort im Text (ganze Wörter, ohne Groß-/Kleinschreibung), sonst None."""
    plain = " " + re.sub(r"[^\w\s]", " ", (text or "").lower()) + " "
    plain = " ".join(plain.split())
    for w in banned or []:
        if w and f" {w} " in f" {plain} ":
            return w
    return None


def apply_rules(settings, rules):
    """Einstellungen des Clippers mit den Vorgaben der Kampagne überschreiben."""
    out = dict(settings)
    if rules.get("min_len"):
        out["min_clip"] = int(rules["min_len"])
    if rules.get("language") in ("de", "en", "auto"):
        out["sprache"] = rules["language"]
    out["_rules"] = rules
    return out


def pick(cands, count, gap=1.0, taken=()):
    chosen = list(taken)
    if len(chosen) >= count:
        return sorted(chosen, key=lambda c: c["start"])
    for c in sorted(cands, key=lambda c: -c["score"]):
        if all(c["end"] + gap <= x["start"] or c["start"] >= x["end"] + gap for x in chosen):
            chosen.append(c)
            if len(chosen) == count:
                break
    return sorted(chosen, key=lambda c: c["start"])


def _trim_filler(sentence_text):
    words = sentence_text.split()
    while words and _plain(words[0]) in FILLER and len(words) > 3:
        words = words[1:]
    if words:
        words[0] = words[0][:1].upper() + words[0][1:]
    return words


def hook_text(sentence_text, max_words=9):
    """Erster Satz als Text oben im Bild; zu lange Sätze enden mit „…“ (nicht nach „im“, „der“ usw.)."""
    words = _trim_filler(sentence_text)
    if len(words) > max_words:
        words = words[:max_words - 1]
        while len(words) > 3 and len(_plain(words[-1])) <= 3:
            words.pop()
        words[-1] = words[-1].rstrip(",;:") + " …"
    return " ".join(words).rstrip(",;:")


def title_text(sentence_text, limit=90):
    import hookcheck  # unslop: Gedankenstriche, „!!“, Begrüßung und Schlusspunkt raus
    text = hookcheck.polish(" ".join(_trim_filler(sentence_text)), "title")
    if len(text) > limit:
        text = text[:limit - 2].rsplit(" ", 1)[0].rstrip(",;:") + " …"
    return text


def score_label(raw):
    """Rohpunkte zu 1–99 für die Anzeige („Einschätzung“), keine echte Vorhersage."""
    return int(max(1, min(99, round(100 / (1 + np.exp(-(raw - 2.5) / 1.6))))))


# --- Untertitel (ASS) -----------------------------------------------------------------------

ACCENT = "&H000066FF&"  # #ff6600 in ASS-Reihenfolge (BBGGRR)


def _ass_time(t):
    t = max(0.0, t)
    h, rest = divmod(t, 3600)
    m, s = divmod(rest, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _ass_escape(text):
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ")


def caption_groups(words, max_words=3, max_chars=20):
    groups, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(cur) >= max_words or len(" ".join(x["w"] for x in cur + [w])) > max_chars
                    or w["s"] - cur[-1]["e"] > 0.6):
            groups.append(cur)
            cur = []
        cur.append(w)
        if re.search(r"[.!?]$", w["w"]):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def ass(words, t0, dur, style="pop", hook="", hold=False):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Display Black,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,7,4,2,90,90,560,1
Style: Box,Inter Display Black,82,&H00FFFFFF,&H00FFFFFF,&H28120A0E,&H28120A0E,0,0,0,0,100,100,0,0,3,20,0,2,90,90,560,1
Style: Hook,Inter Display Black,72,&H00FFFFFF,&H00FFFFFF,&H000066FF,&H000066FF,0,0,0,0,100,100,0,0,3,24,0,8,90,90,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if hook:
        wrapped, line = [], ""
        for w in hook.split():
            if line and len(line) + 1 + len(w) > 18:
                wrapped.append(line)
                line = w
            else:
                line = f"{line} {w}".strip()
        wrapped.append(line)
        text = r"\N".join(_ass_escape(x) for x in wrapped)
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(dur if hold else min(3.2, dur))},Hook,,0,0,0,,"
                     r"{\fad(120,260)\fscx86\fscy86\t(0,160,\fscx100\fscy100)}" + text)
    cap = "Box" if style == "kasten" else "Cap"
    on = {"pop": r"{\c" + ACCENT + r"\fscx114\fscy114}", "unterstrich": r"{\c" + ACCENT + r"\u1}",
          "kasten": r"{\c" + ACCENT + "}"}.get(style, r"{\c" + ACCENT + "}")
    groups = caption_groups([w for w in words if t0 - 0.05 <= w["s"] < t0 + dur])
    for g_i, g in enumerate(groups):
        nxt_start = groups[g_i + 1][0]["s"] if g_i + 1 < len(groups) else t0 + dur
        for k, w in enumerate(g):
            start = w["s"] - t0
            end = (g[k + 1]["s"] if k + 1 < len(g) else min(nxt_start, g[-1]["e"] + 0.35)) - t0
            if end - start < 0.05:
                end = start + 0.05
            parts = [(on + _ass_escape(x["w"]) + r"{\r}") if x is w else _ass_escape(x["w"]) for x in g]
            lines.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(min(end, dur))},{cap},,0,0,0,,{' '.join(parts)}")
    return head + "\n".join(lines) + "\n"


# --- Schnitt ------------------------------------------------------------------------------

def _ffmpeg(args, cwd=None, timeout=3600):
    cmd = (["nice", "-n", "10"] if shutil.which("nice") else []) + ["ffmpeg", "-y", "-v", "error"] + args
    out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if out.returncode:
        raise RuntimeError("ffmpeg: " + (out.stderr.strip().splitlines() or ["unbekannter Fehler"])[-1][:200])


def write_music(path, seconds, seed):
    """Hintergrundmusik als WAV (mono, 24 kHz) aus audio.py, pro Clip eine eigene Variante."""
    import wave
    import audio
    rate = 24000
    data = audio.music(seconds + 0.2, rate, zlib.crc32(seed.encode()) % (2 ** 31))
    pcm = (np.clip(data / max(1.0, float(np.abs(data).max()) / 0.9), -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return path


def render(c, clip, info, words, settings):
    folder = camp_dir(c["id"], "clips")
    start = max(0.0, clip["start"] - 0.15)
    end = min(info["duration"], clip["end"] + 0.4)
    dur = end - start
    name = f"{clip['n']:02d}"
    with open(os.path.join(folder, name + ".ass"), "w", encoding="utf-8") as f:
        rules = settings.get("_rules") or {}
        hold = bool((rules.get("screen_text") or "").strip())  # Text im Bild dauerhaft, wenn die Kampagne ihn verlangt
        f.write(ass(words, start, dur, settings["untertitel"],
                    clip.get("hook") if (settings["hook"] or hold) else "", hold=hold))
    crop = settings["crop"]
    landscape = info["width"] > info["height"] * 1.05
    face = None
    if landscape and crop in ("auto", "gesicht"):  # Sprecher im Bild halten (facecrop.py)
        try:
            import facecrop
            face = facecrop.plan(source_path(c), start, dur, info["width"], info["height"], W, H)
        except Exception:
            face = None
        if face and crop == "auto" and face[0] < 0.5:
            face = None  # nur ab und zu ein Gesicht (z. B. Folien): lieber das ganze Bild zeigen
    if crop in ("auto", "gesicht"):
        crop = "gesicht" if face else ("rahmen" if landscape else "mitte")
    if crop == "gesicht" and not face:
        crop = "rahmen"
    if crop == "gesicht":
        base = f"[0:v]scale={face[1]}:{H},crop={W}:{H}:x={face[2]}:y=0,setsar=1"
    elif crop == "mitte":
        base = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    else:
        base = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"gblur=sigma=28,eq=brightness=-0.12:saturation=1.15[bg];"
                f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1")
    logo = rules.get("logo_file")
    if logo:  # Logo der Kampagne oben links, über dem Bildtext (y=60, Text beginnt bei 250)
        graph = (f"{base},fps=30,subtitles={name}.ass:fontsdir='{FONTS}'[vs];"
                 f"[1:v]scale=260:-1[lg];[vs][lg]overlay=40:60,format=yuv420p[v]")
    else:
        graph = f"{base},fps=30,subtitles={name}.ass:fontsdir='{FONTS}'[v]"
    args = ["-ss", f"{start:.2f}", "-i", source_path(c)] + (["-i", logo] if logo else [])
    music = None
    ducked = False
    if rules.get("music"):  # eigene, selbst erzeugte Hintergrundmusik (audio.py), leise unter dem Originalton
        music = write_music(os.path.join(folder, name + ".music.wav"), dur, seed=c["id"] + name)
        args += ["-i", music]
    elif settings.get("musik") and settings["musik"] != "ohne" and info["audio"] and \
            musik.has_music(source_path(c), start, dur):  # Video hat schon Musik: keine zweite darunter
        clip["music_skip"] = True
    elif settings.get("musik") and settings["musik"] != "ohne":  # Clipi: Julius' Musik (musik.py), duckt sich
        wav = os.path.join(folder, name + ".music.wav")
        meta = musik.bed(settings["musik"], dur, c["id"] + name, wav)
        if meta:
            clip["music"] = meta
            music, ducked = wav, True
            args += ["-i", music]
    args += ["-t", f"{dur:.2f}"]
    if ducked:
        graph += ";" + musik.graph("0:a", f"{2 if logo else 1}:a", has_speech=info["audio"])
    elif info["audio"] and music:
        mi = 2 if logo else 1
        graph += (f";[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[sp];[{mi}:a]volume=0.16,aresample=48000[mu];"
                  f"[sp][mu]amix=inputs=2:duration=first:normalize=0[a]")
    elif info["audio"]:
        graph += ";[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]"
    elif music:
        mi = 2 if logo else 1
        graph += f";[{mi}:a]volume=0.5,aresample=48000[a]"
    info = {**info, "audio": info["audio"] or bool(music)}
    args += ["-filter_complex", graph, "-map", "[v]"]
    args += ["-map", "[a]", "-c:a", "aac", "-b:a", "160k"] if info["audio"] else []
    args += ["-c:v", "libx264", "-preset", "fast", "-crf", "20", "-profile:v", "high", "-pix_fmt", "yuv420p",
             "-map_metadata", "-1", "-movflags", "+faststart", name + ".mp4"]
    _ffmpeg(args, cwd=folder)
    _ffmpeg(["-ss", "0.8", "-i", name + ".mp4", "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", name + ".jpg"],
            cwd=folder, timeout=120)
    return round(dur, 2)


def process(cid, settings, task=lambda text: None):
    """Schneidet eine Kampagne. task(text) meldet den Fortschritt für die Sprechblase."""
    _running["id"] = cid
    try:
        if load(cid).get("ready"):
            return process_ready(cid, task)
        c = update(cid, lambda c: c.update(status="hoert", progress=1, error=None))
        settings = apply_rules(settings, rules_for(c))
        info = probe(source_path(c))
        variant_step = None
        if c.get("quick"):
            variant_step = learn_step()
            laenge = learn_choice("laenge", variant_step)
            settings = quick_settings(settings, info["duration"], laenge)
            update(cid, lambda c: c.update(laenge=laenge))
        if info["duration"] < 8:
            raise RuntimeError("Das Video ist zu kurz (unter 8 Sekunden).")
        update(cid, lambda c: c.update(duration=round(info["duration"], 1)))
        tpath = camp_dir(cid, "transcript.json")
        if os.path.exists(tpath):
            with open(tpath, encoding="utf-8") as f:
                tr = json.load(f)
        elif info["audio"]:
            last = [0.0]

            def progress(x):
                pct = int(5 + 60 * x)
                task(f"Hört „{c['name'][:24]}“ ab ({int(x * 100)} %)")
                if time.time() - last[0] > 3:
                    last[0] = time.time()
                    update(cid, lambda c: c.update(progress=pct))
            task(f"Hört „{c['name'][:24]}“ ab")
            tr = (TRANSCRIBE or whisper_words)(source_path(c), settings["sprache"], settings["modell"], progress)
            with open(tpath, "w", encoding="utf-8") as f:
                json.dump(tr, f, ensure_ascii=False)
        else:
            tr = {"language": None, "words": []}
        task("Sucht die stärksten Stellen")
        c = update(cid, lambda c: c.update(status="schneidet", progress=66, language=tr.get("language"),
                                           keywords=settings["keywords"]))
        rms = loudness(source_path(c)) if info["audio"] else []
        sents = sentences(tr["words"])
        if settings["_rules"].get("whole") and info["duration"] <= 180:  # Kampagne ohne automatischen Schnitt
            chosen = [{"start": 0.0, "end": info["duration"], "score": 0, "i": 0, "j": 0}]
        else:
            chosen = choose_parts(sents, rms, info["duration"], settings)
        banned = settings["_rules"].get("banned") or []
        if banned:  # Kampagne verbietet Wörter (auch in Untertiteln): solche Stellen weglassen
            def spoken(ch):
                return " ".join(w["w"] for w in tr["words"] if ch["start"] - 0.2 <= w["s"] <= ch["end"] + 0.4)
            kept = [ch for ch in chosen if not banned_hit(spoken(ch), banned)]
            if len(kept) < len(chosen):
                store.log("warn", f"{len(chosen) - len(kept)} Clip(s) wegen verbotener Wörter weggelassen: {c['name'][:40]}",
                          agent="clipper", kind="input")
            chosen = kept
        clips = []
        for n, ch in enumerate(chosen, 1):
            task(f"Schneidet Clip {n}/{len(chosen)}")
            part = [s for s in sents if ch["start"] - 0.01 <= s["s"] and s["e"] <= ch["end"] + 0.01]
            hook = (settings["_rules"].get("screen_text") or "").strip() or (hook_text(part[0]["text"]) if part else "")
            clip_settings, variant = settings, None
            if variant_step is not None:  # Clipi-Schnellschnitt: Hook-Art und Untertitel testen und lernen
                hook, used = quick_hook(part, learn_choice("hook", variant_step + n))
                sub = learn_choice("untertitel", variant_step + n + 1)
                mus = pick_music(variant_step + n + 2)
                clip_settings = {**settings, "untertitel": sub, "musik": mus}
                variant = {"hook": used, "untertitel": sub, "laenge": settings.get("_laenge"), "musik": mus}
            text = " ".join(s["text"] for s in part)
            clip = {"n": n, "start": round(ch["start"], 2), "end": round(ch["end"], 2), "hook": hook,
                    "title": (title_text(part[0]["text"]) if part else "") or f"{c['name']} (Teil {n})",
                    "text": text, "score": score_label(ch["score"]) if part else None,
                    "status": "neu" if settings["freigabe"] else "freigegeben",
                    "sentences": [s["text"] for s in part]}
            if variant:
                clip["variant"] = variant
            clip["duration"] = render(c, clip, info, tr["words"], clip_settings)
            if variant and clip.get("music_skip"):  # hatte schon Musik: zählt nicht fürs Musik-Lernen
                variant.pop("musik", None)
            elif variant and "musik" in variant:  # tatsächlich genutzt (leere Bibliothek → ohne)
                variant["musik"] = (clip.get("music") or {}).get("style") or "ohne"
            t0 = max(0.0, clip["start"] - 0.15)
            clip["marks"] = [round(max(0.0, s["s"] - t0) / clip["duration"], 4) for s in part] or None
            clips.append(clip)
            update(cid, lambda c, k=n: c.update(progress=66 + int(34 * k / len(chosen))))
        c = update(cid, lambda c: c.update(status="fertig", progress=100, clips=clips,
                                           finished_at=store.now().isoformat(timespec="seconds")))
        return c
    except Exception as e:
        update(cid, lambda c: c.update(status="fehler", error=str(e)[:300]))
        raise
    finally:
        _running.pop("id", None)


def process_ready(cid, task=lambda text: None):
    """Fertiges Video (Clipi-Warteschlange): nicht schneiden, nur sauber als MP4 ablegen und freigeben.

    Kein neues Rendern: Bild und Ton bleiben, wie sie sind (geht schnell, auch bei vielen Videos)."""
    c = update(cid, lambda c: c.update(status="schneidet", progress=10, error=None))
    task(f"Legt „{c['name'][:24]}“ in die Warteschlange")
    src = source_path(c)
    folder = camp_dir(cid, "clips")
    out = os.path.join(folder, "01.mp4")
    if not os.path.exists(src) and os.path.exists(out):  # Neustart mitten drin: Datei liegt schon fertig da
        src = out
    info = probe(src)
    if info["duration"] < 1:
        raise RuntimeError("Das Video ist leer oder kaputt.")
    clip = {"n": 1, "start": 0.0, "end": round(info["duration"], 2), "hook": "", "title": c["name"][:90] or "Video",
            "text": "", "score": None, "status": "freigegeben", "sentences": [], "marks": None,
            "duration": round(info["duration"], 2), "ready": True}
    os.makedirs(folder, exist_ok=True)
    if c.get("music") and src != out and info["audio"] and musik.has_music(src, 0, min(120.0, info["duration"])):
        store.log("info", f"„{c['name'][:40]}“ hat schon Musik, Clipi legt keine zweite darunter.",
                  agent="clipper", kind="input")
        clip["music_skip"] = True
    elif c.get("music") and src != out:  # „Ganz posten, mit Musik“: Bild bleibt, Ton bekommt Musik darunter
        mus = pick_music(learn_step())
        try:
            meta = musik.add_to_file(src, out, mus, c["id"], info["duration"], info["audio"])
        except Exception as e:  # noqa: BLE001  (lieber ohne Musik posten als gar nicht)
            store.log("warn", f"Musik ging nicht, Video läuft ohne: {str(e)[:120]}", agent="clipper", kind="input")
            meta = None
        if meta:
            clip.update(music=meta, variant={"musik": meta["style"]})
    if src != out and not clip.get("music"):
        try:  # nur umverpacken (MP4, Metadaten weg aus Datenschutzgründen)
            _ffmpeg(["-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", "-map_metadata", "-1",
                     "-movflags", "+faststart", out], timeout=900)
        except Exception:  # Format passt nicht in MP4: dann doch umwandeln
            _ffmpeg(["-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                     "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-map_metadata", "-1",
                     "-movflags", "+faststart", out])
    _ffmpeg(["-ss", f"{min(0.8, info['duration'] / 2):.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=540:-2",
             "-q:v", "3", os.path.join(folder, "01.jpg")], timeout=120)
    try:
        if src != out:
            os.remove(src)  # die Kopie in clips/ reicht, spart Speicher
    except OSError:
        pass
    return update(cid, lambda c: c.update(status="fertig", progress=100, clips=[clip], duration=clip["duration"],
                                          finished_at=store.now().isoformat(timespec="seconds")))


QUICK_LEN = (15, 25)  # Clipi-Schnellschnitt: kurze Clips um 20 Sekunden


def quick_settings(settings, duration, laenge="mittel"):
    """Clipper-Einstellungen für den Schnellschnitt: kurz (Standard 15–25 s), Hook oben, Untertitel, sofort frei.
    Pro angefangene halbe Minute Video ein Clip (mind. 1, höchstens 15)."""
    lo, hi = LENGTHS.get(laenge, QUICK_LEN)
    out = dict(settings)
    out.update(min_len=lo, max_len=hi, hook=True, freigabe=False, _laenge=laenge,
               clips=max(1, min(15, int(duration // 30) or 1)))
    return out


# --- Clipi lernt: welche Hook-Art, Länge und Untertitel bringen die meisten Aufrufe ---------------
# Wie der Lernmodus der KI-Shorts (learn.py): 3 von 4 Clips nehmen das Beste, jeder 4. testet etwas anderes.

LENGTHS = {"kurz": (12, 18), "mittel": (16, 25), "lang": (25, 35)}
LEARN_OPTIONS = {
    "hook": ["satz", "kurz", "frage", "ohne"],
    "laenge": ["mittel", "kurz", "lang"],
    "untertitel": ["pop", "kasten", "unterstrich"],
    "musik": [],  # seit 30.11.2026: welcher von Julius' hochgeladenen Tracks (musik.options(), wechselt)
}
LEARN_LABELS = {
    "hook": ("Hook oben", {"satz": "Starker Satz", "kurz": "Kurz mit „…“", "frage": "Frage", "ohne": "Ohne Hook"}),
    "laenge": ("Länge", {"kurz": "12–18 s", "mittel": "16–25 s", "lang": "25–35 s"}),
    "untertitel": ("Untertitel", {"pop": "Pop", "kasten": "Kasten", "unterstrich": "Unterstrich"}),
    "musik": ("Musik", {}),  # Namen kommen aus musik.labels()
}


def quick_hook(part, kind):
    """Text oben im Bild nach Hook-Art. Gibt (Text, tatsächlich genutzte Art) zurück; ohne Sprache (None)."""
    if not part:
        return "", None
    if kind == "ohne":
        return "", "ohne"
    if kind == "kurz":
        return hook_text(part[0]["text"], max_words=5), "kurz"
    if kind == "frage":
        q = next((s for s in part[:3] if s["text"].rstrip().endswith("?")), None)
        if q:
            return hook_text(q["text"]), "frage"
    return hook_text(part[0]["text"]), "satz"


def learn_step():
    """Zähler für den Wechsel zwischen „Bestes nehmen“ und „Testen“: alle bisher geschnittenen Lern-Clips."""
    return sum(len(c["clips"]) for c in all_campaigns() if c.get("quick"))


def learn_scores(now=None):
    """Je Merkmal und Wert: Ø Wert der geposteten Clipi-Clips (Aufrufe hochgerechnet auf 3 Tage)."""
    import learn
    now = now or store.now()
    stats = store.read("stats.json", {"videos": {}}).get("videos") or {}
    posted = []
    for u in store.state()["uploads"]:
        if u.get("kind") != "clip" or not u.get("features") or u.get("video_id") not in stats:
            continue
        posted.append({"features": u["features"], "posted_at": u["posted_at"],
                       "views": stats[u["video_id"]].get("views")})
    return learn.feature_scores(posted, now)


def learn_choice(name, step, scores=None, options=None):
    """Bester Wert (3 von 4 Mal), sobald alle Werte bewertet sind; sonst reihum testen (am wenigsten Bewertete zuerst).
    options: nur aus diesen Werten wählen (Musik: „bibliothek“ nur mit lizenzierten Tracks, „ohne“ nicht bei „mit Musik“)."""
    import learn
    scores = (learn_scores() if scores is None else scores).get(name, {})
    if options is None:
        options = musik.options() if name == "musik" else LEARN_OPTIONS[name]
    rated = {o: scores[o]["score"] for o in options if o in scores and scores[o]["videos"] >= learn.MIN_VIDEOS}
    if len(rated) == len(options) and step % learn.EXPLORE_EVERY != learn.EXPLORE_EVERY - 1:
        return max(rated, key=rated.get)
    fewest = min(scores.get(o, {}).get("videos", 0) for o in options)
    pool = [o for o in options if scores.get(o, {}).get("videos", 0) == fewest]
    return pool[step % len(pool)]


def pick_music(step):
    """Track für einen Clip: nur Julius' hochgeladene Musik (Zentrale > Clipi > „Deine Musik für Clipi“).
    Clipi lernt, welcher Track die meisten Aufrufe bringt. Ohne hochgeladene Musik: „ohne“."""
    opts = musik.options()
    return learn_choice("musik", step, options=opts) if opts else "ohne"


def learn_summary():
    """Für die Website: je Merkmal die Werte nach Ø Aufrufen sortiert, das Beste zuerst."""
    import learn
    scores = learn_scores()
    rows = []
    for name, (label, names) in LEARN_LABELS.items():
        if name == "musik":
            names = musik.labels()
        vals = scores.get(name, {})
        ranked = sorted(vals.items(), key=lambda kv: kv[1]["score"], reverse=True)
        rows.append({"key": name, "label": label,
                     "values": [{"value": names.get(v, v), "score": round(x["score"]), "videos": x["videos"],
                                 "best": i == 0 and x["videos"] >= learn.MIN_VIDEOS} for i, (v, x) in enumerate(ranked)]})
    return rows


def queue_info(per_day):
    """Kurzinfo für die Website: wie viele fertige Videos auf Clipi warten und wie lange sie reichen."""
    ready = ready_clips(auto=True)
    camps = all_campaigns()
    mine = [c for c in camps if c.get("ready") or c.get("quick")]
    busy = sum(1 for c in mine if c["status"] in ("laedt", "wartet", "hoert", "schneidet"))
    failed = [{"id": c["id"], "name": c["name"], "error": c.get("error")}
              for c in mine if c["status"] == "fehler"]
    days = -(-len(ready) // per_day) if per_day else None
    return {"waiting": len(ready), "busy": busy, "failed": failed, "days": days,
            "items": [{"id": c["id"], "n": clip["n"], "title": clip["title"], "ready": bool(c.get("ready"))}
                      for c, clip in ready[:100]]}


def thumb_file(slug):
    """Vorschaubild eines geposteten Clips (slug clip-<kampagne>-<nummer>)."""
    cid, _, n = slug[5:].rpartition("-")
    try:
        return camp_dir(cid, "clips", f"{int(n):02d}.jpg")
    except ValueError:
        return None


def stale_cleanup():
    """Nach einem Neustart: Kampagnen, die mitten im Schneiden waren, starten neu; halbe Uploads fliegen raus."""
    for c in all_campaigns():
        try:
            _stale_one(c)
        except Exception as e:  # noqa: BLE001  (eine kaputte Kampagne darf den Start nicht verhindern)
            print("Aufräumen übersprungen:", c.get("id"), repr(e), flush=True)


def _stale_one(c):
    if c.get("status") in ("hoert", "schneidet"):
        update(c["id"], lambda c: c.update(status="wartet", progress=0))
    elif c.get("status") == "laedt":
        age = store.now() - dt.datetime.fromisoformat(c["created_at"])
        if age.total_seconds() > 3600:
            shutil.rmtree(store.path("campaigns", c["id"]), ignore_errors=True)
