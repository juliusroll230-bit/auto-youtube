"""Musik unter Clipi-Clips (seit 30.11.2026, Julius' Wunsch: „gute und virale Musik unter die Clipi-Videos“).

Nur Musik, die auf YouTube sicher ist (keine Copyright-Sperre, kein Content-ID-Anspruch):

1. Eigene Stile, im Code erzeugt (audio.py). Eigenes Werk, keine Rechte Dritter, darum immer sicher.
   „Viral“ heißt hier: die Stile, die unter Shorts gerade oft laufen (Drift-Phonk, Lo-Fi, treibender Beat,
   Spannung), aber selbst gebaut. Bekannte Chart-Songs gehen nicht: ohne Lizenz gibt es Sperren oder
   YouTube gibt das Werbegeld an die Rechteinhaber.
2. Optional eine eigene Bibliothek auf dem Server: Ordner <DATA>/musik/ mit Audiodateien und einer Liste
   musik.json. Jeder Eintrag braucht Quelle und Lizenz, sonst wird er nicht benutzt:
     [{"file": "track.mp3", "title": "…", "artist": "…", "source": "https://…", "license": "YouTube Audio Library",
       "credit": "optional: Pflicht-Text für die Beschreibung"}]
   Erlaubt: YouTube Audio Library / YouTube-Audiomediathek, CC0, gemeinfrei / Public Domain, CC BY, CC BY-SA,
   eigene Musik. Nicht erlaubt: NC (nicht kommerziell, Clipi soll Geld bringen), ND (keine Bearbeitung),
   Lizenz unbekannt. Bei CC BY / BY-SA und „Namensnennung“ schreibt die App die Quelle selbst in die Beschreibung.

Welcher Stil die meisten Aufrufe bringt, lernt Clipi wie Hook, Länge und Untertitel (clips.learn_choice „musik“),
mit „ohne“ als Gegentest. Lautstärke: Die Musik duckt sich unter die Sprache (Sidechain), die Stimme bleibt vorne.
"""
import json
import os
import re
import subprocess
import wave
import zlib

import numpy as np

import store

RATE = 48000
BED_LUFS = -21      # Musik allein (in Sprechpausen) so laut, unter der Sprache wird sie noch leiser
SPEECH_LUFS = -14   # wie der Rest der Clips

SELF_LICENSE = "Eigenes Werk, im Code erzeugt (audio.py). Keine Rechte Dritter, kein Content ID."

# Eigene Stile: Quelle und Lizenz je Stil (die „Liste“ der Tracks)
STYLES = {
    "phonk": {"name": "Phonk", "fn": "phonk_music", "source": "audio.phonk_music (selbst erzeugt)",
              "license": SELF_LICENSE},
    "beat": {"name": "Treibender Beat", "fn": "music", "source": "audio.music (selbst erzeugt)",
             "license": SELF_LICENSE},
    "lofi": {"name": "Lo-Fi", "fn": "lofi_music", "source": "audio.lofi_music (selbst erzeugt)",
             "license": SELF_LICENSE},
    "spannung": {"name": "Spannung", "fn": "tension_music", "source": "audio.tension_music (selbst erzeugt)",
                 "license": SELF_LICENSE},
}
# Clipi nimmt nur Julius' hochgeladene Musik (Julius 30.11.2026: „für Clipi ein eigenes Feld … dann wird nur die
# Musik genommen“). Die eigenen Stile oben bleiben für den Hauptkanal bzw. Tests da, laufen aber nicht auf Clipi.

ALLOWED = re.compile(r"youtube[\s-]*audio|audiomediathek|audio[\s-]*library|\bcc0\b|public\s*domain|gemeinfrei|"
                     r"\bcc[\s-]*by\b|eigen|own\s*work|selbst", re.I)
FORBIDDEN = re.compile(r"\bnc\b|non[\s-]*commercial|nicht[\s-]*kommerziell|\bnd\b|no[\s-]*deriv|keine[\s-]*bearbeitung",
                       re.I)
NEEDS_CREDIT = re.compile(r"\bcc[\s-]*by\b|attribution|namensnennung", re.I)
NO_CREDIT = re.compile(r"kein\w*\s+namensnennung|no\s+attribution|attribution\s+not\s+required|ohne\s+namensnennung", re.I)


def library_dir():
    return store.path("musik")


def library():
    """Gültige Tracks aus <DATA>/musik/musik.json. Ungültige (Lizenz fehlt/verboten, Datei fehlt) mit Grund in skipped."""
    folder = library_dir()
    try:
        with open(os.path.join(folder, "musik.json"), encoding="utf-8") as f:
            items = json.load(f)
    except (OSError, ValueError):
        return {"tracks": [], "skipped": []}
    tracks, skipped = [], []
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict):
            continue
        name = str(it.get("file") or "")
        lic = str(it.get("license") or "")
        why = None
        if not name or os.path.basename(name) != name or not os.path.exists(os.path.join(folder, name)):
            why = "Datei fehlt"
        elif not (it.get("source") or "").strip():
            why = "Quelle fehlt"
        elif not lic or FORBIDDEN.search(lic) or not ALLOWED.search(lic):
            why = "Lizenz fehlt oder ist nicht erlaubt"
        if why:
            skipped.append({"file": name, "why": why})
            continue
        credit = (it.get("credit") or "").strip()
        if not credit and NEEDS_CREDIT.search(lic) and not NO_CREDIT.search(lic):
            credit = f"Musik: {it.get('title') or name}" + (f" von {it['artist']}" if it.get("artist") else "") + \
                     f" ({lic}), {it['source']}"
        tracks.append({"file": os.path.join(folder, name), "title": it.get("title") or name,
                       "artist": it.get("artist") or "", "source": it["source"], "license": lic, "credit": credit})
    return {"tracks": tracks, "skipped": skipped}


def options():
    """Was Clipi wählen darf: die Dateinamen von Julius' gültigen Tracks (leer = keine Musik)."""
    return [os.path.basename(t["file"]) for t in library()["tracks"]]


def labels():
    """Dateiname → Name des Tracks (für „Was Clipi lernt“)."""
    out = {os.path.basename(t["file"]): t["title"] for t in library()["tracks"]}
    out["ohne"] = "Ohne Musik"
    return out


def _write_wav(path, data, rate):
    pcm = (np.clip(data / max(1.0, float(np.abs(data).max()) / 0.9), -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def _ffmpeg(args, timeout=600):
    out = subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, capture_output=True, text=True, timeout=timeout)
    if out.returncode:
        raise RuntimeError("ffmpeg: " + (out.stderr.strip().splitlines() or ["unbekannter Fehler"])[-1][:200])


def bed(style, seconds, seed, path):
    """Schreibt die Musik für einen Clip als WAV (48 kHz, mono, auf BED_LUFS gebracht, Ein-/Ausblenden).

    Gibt {"style", "track", "source", "license", "credit"} zurück oder None bei „ohne“/leerer Bibliothek."""
    if style in (None, "ohne"):
        return None
    seconds = max(1.0, float(seconds))
    num = zlib.crc32(str(seed).encode()) % (2 ** 31)
    raw = path + ".raw.wav"
    if style not in STYLES:  # ein Track aus der Bibliothek (Dateiname), „bibliothek“ = irgendeiner davon
        tracks = library()["tracks"]
        pick = [t for t in tracks if os.path.basename(t["file"]) == style] or (tracks if style == "bibliothek" else [])
        if not pick:
            return None
        tr = pick[num % len(pick)]
        _ffmpeg(["-stream_loop", "-1", "-i", tr["file"], "-t", f"{seconds + 0.3:.2f}", "-ac", "1", "-ar", str(RATE), raw])
        meta = {"style": os.path.basename(tr["file"]), "track": tr["title"], "source": tr["source"], "license": tr["license"],
                "credit": tr["credit"]}
    else:
        import audio
        st = STYLES[style]
        rate = 24000
        _write_wav(raw, getattr(audio, st["fn"])(seconds + 0.3, rate, num), rate)
        meta = {"style": style, "track": st["name"], "source": st["source"],
                "license": st["license"], "credit": ""}
    fade = min(1.0, seconds / 4)
    _ffmpeg(["-i", raw, "-af", f"loudnorm=I={BED_LUFS}:TP=-3:LRA=11,aresample={RATE},"
             f"afade=t=in:d=0.3,afade=t=out:st={max(0.0, seconds - fade):.2f}:d={fade:.2f}",
             "-t", f"{seconds:.2f}", "-ac", "1", path])
    try:
        os.remove(raw)
    except OSError:
        pass
    return meta


def graph(speech_in, music_in, out="a", has_speech=True):
    """ffmpeg-Filter: Sprache auf -14 LUFS, Musik duckt sich darunter (Sidechain), Limiter gegen Übersteuern.

    speech_in/music_in sind Eingänge wie "0:a" oder "2:a". Ohne Sprache läuft nur die Musik, etwas lauter."""
    if not has_speech:
        return f"[{music_in}]aresample={RATE},volume=4dB,alimiter=limit=0.89[{out}]"
    return (f"[{speech_in}]loudnorm=I={SPEECH_LUFS}:TP=-1.5:LRA=11,aresample={RATE},asplit=2[sp][key];"
            f"[{music_in}]aresample={RATE}[mu0];"
            f"[mu0][key]sidechaincompress=threshold=0.04:ratio=4:attack=15:release=350[mu];"
            f"[sp][mu]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[{out}]")


QUIET_DB = -35.0    # Fenster so viel leiser als die lauten Stellen gilt als „Pause“
QUIET_SHARE = 0.06  # Sprache allein hat viele Pausen; mit Musik darunter fast keine


def has_music(path, start=0.0, dur=None, rate=16000):
    """Erkennt, ob unter dem Ton schon Musik liegt (Clipi legt dann keine zweite darunter).

    Sprache allein hat zwischen Wörtern und Sätzen viele leise Stellen. Liegt ein Musikteppich darunter,
    fällt der Ton fast nie ab. Gemessen in 50-ms-Fenstern: weniger als QUIET_SHARE leise Fenster = Musik.
    Kein Ton, zu kurz oder Fehler beim Lesen: False (dann verhält sich Clipi wie bisher)."""
    args = ["ffmpeg", "-v", "error"]
    if start:
        args += ["-ss", f"{float(start):.2f}"]
    args += ["-i", path]
    if dur:
        args += ["-t", f"{float(dur):.2f}"]
    args += ["-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"]
    try:
        out = subprocess.run(args, capture_output=True, timeout=300)
    except Exception:  # noqa: BLE001
        return False
    if out.returncode or not out.stdout:
        return False
    data = np.frombuffer(out.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    win = rate // 20
    n = len(data) // win
    if n < 80:  # unter 4 s: zu wenig zum Urteilen
        return False
    rms = np.sqrt(np.mean(data[:n * win].reshape(n, win) ** 2, axis=1)) + 1e-9
    db = 20 * np.log10(rms)
    top = np.percentile(db, 95)
    if top < -60:  # praktisch stumm
        return False
    quiet = float(np.mean(db < top + QUIET_DB))
    return quiet < QUIET_SHARE


def add_to_file(src, dst, style, seed, duration, has_audio):
    """Fertiges Video (Clipi „ganz, mit Musik“): Bild bleibt unverändert (kopiert), nur der Ton wird neu gemischt."""
    folder = os.path.dirname(dst)
    wav = os.path.join(folder, os.path.splitext(os.path.basename(dst))[0] + ".music.wav")
    meta = bed(style, duration, seed, wav)
    if not meta:
        return None
    try:
        g = graph("0:a", "1:a", has_speech=has_audio)
        _ffmpeg(["-i", src, "-i", wav, "-filter_complex", g, "-map", "0:v:0", "-map", "[a]", "-c:v", "copy",
                 "-c:a", "aac", "-b:a", "160k", "-shortest", "-map_metadata", "-1", "-movflags", "+faststart", dst],
                timeout=1800)
    finally:
        try:
            os.remove(wav)
        except OSError:
            pass
    return meta


def tracklist():
    """Für die Zentrale und docs: alle Musik-Quellen mit Lizenz."""
    rows = [{"key": k, "name": v["name"], "source": v["source"], "license": v["license"]} for k, v in STYLES.items()]
    lib = library()
    rows += [{"key": "bibliothek", "file": os.path.basename(t["file"]),
              "name": t["title"] + (f" · {t['artist']}" if t["artist"] else ""),
              "source": t["source"], "license": t["license"]} for t in lib["tracks"]]
    return {"tracks": rows, "skipped": lib["skipped"], "folder": library_dir()}


# --- Eigene Musik hochladen (Zentrale, Reiter Clipi, seit 30.11.2026, Julius' Wunsch) ----------------------------

AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus")
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
MAX_UPLOAD = 500 * 1024 ** 2
LICENSES = {  # Auswahl in der Zentrale -> Lizenz-Text in musik.json
    "youtube": "YouTube Audio Library (keine Namensnennung nötig)",
    "youtube-by": "YouTube Audio Library, Namensnennung",
    "cc0": "CC0 / gemeinfrei",
    "ccby": "CC BY 4.0",
    "eigen": "Eigene Musik (selbst gemacht)",
}


def _list_raw():
    try:
        with open(os.path.join(library_dir(), "musik.json"), encoding="utf-8") as f:
            items = json.load(f)
        return items if isinstance(items, list) else []
    except (OSError, ValueError):
        return []


def _save_raw(items):
    path = os.path.join(library_dir(), "musik.json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def add_upload(rfile, length, filename, title, source, license_key, credit=""):
    """Speichert hochgeladene Musik (Audio oder ein Video mit der Musik) als MP3 in der Bibliothek.

    Bei Videos wird nur der Ton genommen. Ohne erlaubte Lizenz und Quelle wird nichts gespeichert."""
    if not 0 < length <= MAX_UPLOAD:
        raise ValueError("Die Datei ist leer oder größer als 500 MB.")
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in AUDIO_EXT + VIDEO_EXT:
        raise ValueError("Bitte eine Musik-Datei (mp3, wav, m4a …) oder ein Video mit der Musik hochladen.")
    lic = LICENSES.get(license_key)
    if not lic:
        raise ValueError("Bitte angeben, woher die Musik ist (Lizenz). Charts-Songs ohne Lizenz gehen nicht.")
    source = (source or "").strip()[:300]
    if license_key != "eigen" and not source:
        raise ValueError("Bitte die Quelle angeben (Link oder z. B. „YouTube Audio Library“).")
    title = re.sub(r"\s+", " ", (title or "").strip())[:80] or os.path.splitext(os.path.basename(filename))[0][:80]
    folder = library_dir()
    os.makedirs(folder, exist_ok=True)
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "musik"
    name, k = base + ".mp3", 2
    while os.path.exists(os.path.join(folder, name)):
        name, k = f"{base}-{k}.mp3", k + 1
    tmp = os.path.join(folder, ".upload" + ext)
    left = length
    try:
        with open(tmp, "wb") as f:
            while left > 0:
                chunk = rfile.read(min(left, 1024 * 1024))
                if not chunk:
                    raise ValueError("Der Upload wurde abgebrochen.")
                f.write(chunk)
                left -= len(chunk)
        try:
            _ffmpeg(["-i", tmp, "-vn", "-map", "0:a:0", "-ac", "2", "-ar", "44100", "-b:a", "192k",
                     os.path.join(folder, name)], timeout=900)
        except RuntimeError:
            raise ValueError("In der Datei ist kein Ton, den ich lesen kann.")
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    items = _list_raw()
    items.append({"file": name, "title": title, "artist": "", "source": source or "selbst gemacht", "license": lic,
                  "credit": (credit or "").strip()[:200], "added_at": store.now().isoformat(timespec="seconds")})
    _save_raw(items)
    return {"file": name, "title": title}


def remove(name):
    items = _list_raw()
    keep = [it for it in items if not (isinstance(it, dict) and it.get("file") == name)]
    if len(keep) == len(items):
        raise ValueError("Diesen Track gibt es nicht.")
    _save_raw(keep)
    path = os.path.join(library_dir(), os.path.basename(name))
    if os.path.exists(path):
        os.remove(path)
