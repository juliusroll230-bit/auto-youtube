"""Video-Prüfung nach dem Rendern: Format, Lautheit, Stille, schwarze und stehende Bilder.

Idee aus Julius' Paket „contentskills“ (blotato, AGPL-3.0, Skill „quality-check“: kein Video ist fertig, bevor es
geprüft ist). Nur die Idee und die Grenzwerte übernommen, eigener Code mit ffmpeg:

- Format: Shorts 1080x1920 (9:16), 3 Sekunden bis 3 Minuten.
- Ton: vorhanden, Lautheit nahe -14 LUFS (YouTube-Standard), Spitze nicht über -0,5 dBFS,
  keine Stille vor dem ersten Wort, keine Pause über 1,5 s mitten im Video.
- Bild: keine schwarzen Stellen (außer ganz kurz), nichts, das 2 s oder länger stillsteht.

Ergebnis: {"status": "ok"|"hinweis"|"fehler", "issues": [{"check", "level", "msg", "at"}], ...}.
Die App lädt trotzdem hoch (sonst fiele ein Sendeplatz aus), merkt sich das Ergebnis am Upload und meldet Fehler.

    python3 videocheck.py video.mp4
"""
import json
import re
import subprocess
import sys

TARGET_LUFS = -14.0
LUFS_FAIL = (-21.0, -10.0)    # außerhalb davon klingt es auf dem Handy zu leise oder übersteuert
LUFS_WARN = 2.5               # mehr als so viel daneben: Hinweis
PEAK_MAX = -0.5
LEAD_SILENCE = 0.6            # so lange darf es am Anfang still sein
PAUSE_MAX = 1.5
FREEZE_S = 2.0
BLACK_S = 0.5
MAX_SECONDS = 180
# Die ersten Sekunden (anfang). Grenzen an 15 eigenen Videos gemessen (25.12.2026): gute liegen weit darüber
ANFANG = 3
DUNKEL, LEER = 35, 12         # Helligkeit und Kontrast des ersten Bildes (0 bis 255)
STEHT, GLEICH = 0.6, 14       # Unterschied von Bild zu Bild und vom ersten zum letzten
SPAET = 0.4                   # so lange darf es am Anfang still sein
SATZ = 5.0                    # so lang darf der erste Satz dauern


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                         capture_output=True, text=True, timeout=60)
    return json.loads(out.stdout or "{}")


def _analyse(path, has_audio):
    vf = f"blackdetect=d={BLACK_S}:pix_th=0.08,freezedetect=n=0.002:d={FREEZE_S}"
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf", vf]
    if has_audio:
        cmd += ["-af", f"silencedetect=n=-45dB:d={min(LEAD_SILENCE, PAUSE_MAX)},ebur128=peak=true"]
    cmd += ["-f", "null", "-"]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600).stderr


def _floats(rx, text):
    return [float(m) for m in re.findall(rx, text)]


def check(path, short=True):
    """Prüft eine fertige Videodatei. short=True: Regeln für Shorts (9:16, höchstens 3 Minuten)."""
    issues = []

    def add(check_, level, msg, at=None):
        issues.append({"check": check_, "level": level, "msg": msg, **({"at": round(at, 1)} if at is not None else {})})

    try:
        info = _probe(path)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return {"status": "fehler", "issues": [{"check": "datei", "level": "fehler", "msg": f"Video nicht lesbar: {e}"}]}
    streams = info.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur = float((info.get("format") or {}).get("duration") or 0)
    if not video:
        return {"status": "fehler", "issues": [{"check": "datei", "level": "fehler", "msg": "Kein Bild in der Datei."}]}

    w, h = int(video.get("width") or 0), int(video.get("height") or 0)
    if short:
        if (w, h) != (1080, 1920):
            add("format", "fehler" if w >= h else "hinweis", f"Bildgröße {w}x{h}, für Shorts 1080x1920 (9:16).")
        if dur < 3:
            add("format", "fehler", f"Nur {dur:.1f} s lang.")
        elif dur > MAX_SECONDS:
            add("format", "fehler", f"{dur:.0f} s lang, Shorts dürfen höchstens 3 Minuten haben.")
    if not audio:
        add("ton", "fehler", "Kein Ton im Video.")

    try:
        log = _analyse(path, bool(audio))
    except (OSError, subprocess.SubprocessError) as e:
        add("pruefung", "hinweis", f"Prüfung mit ffmpeg nicht möglich: {e}")
        log = ""

    lufs = None
    if audio and log:
        summary = log[log.rfind("Summary:"):] if "Summary:" in log else ""
        ii = _floats(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", summary.replace("-inf", "-99"))
        lufs = ii[0] if ii else None
        peaks = _floats(r"Peak:\s+(-?[\d.]+)\s+dBFS", summary)
        if lufs is None or lufs <= -70:
            add("ton", "fehler", "Der Ton ist stumm.")
        elif not LUFS_FAIL[0] <= lufs <= LUFS_FAIL[1]:
            add("ton", "fehler", f"Lautheit {lufs:.1f} LUFS, Ziel {TARGET_LUFS:.0f}.")
        elif abs(lufs - TARGET_LUFS) > LUFS_WARN:
            add("ton", "hinweis", f"Lautheit {lufs:.1f} LUFS, Ziel {TARGET_LUFS:.0f}.")
        if peaks and peaks[0] > PEAK_MAX:
            add("ton", "hinweis", f"Spitze {peaks[0]:.1f} dBFS, kann auf dem Handy krachen.")
        starts = _floats(r"silence_start:\s*(-?[\d.]+)", log)
        ends = _floats(r"silence_end:\s*([\d.]+)", log)
        for i, s in enumerate(starts):
            e = ends[i] if i < len(ends) else dur
            if s <= 0.05 and e > LEAD_SILENCE:
                add("stille", "hinweis", f"{e:.1f} s Stille vor dem ersten Wort. Die ersten Sekunden entscheiden.", 0)
            elif s > 0.05 and e < dur - 0.6 and e - s > PAUSE_MAX:
                add("stille", "hinweis", f"{e - s:.1f} s Pause mitten im Video, da wischen Leute weg.", s)

    if log:
        bs = _floats(r"black_start:\s*([\d.]+)", log)
        bd = _floats(r"black_duration:\s*([\d.]+)", log)
        black = sum(bd)
        if dur and black > dur * 0.3:
            add("bild", "fehler", f"{black:.1f} s schwarzes Bild, da ist beim Rendern etwas schiefgegangen.", bs[0] if bs else None)
        elif bd:
            add("bild", "hinweis", f"{black:.1f} s schwarzes Bild.", bs[0] if bs else None)
        fs = _floats(r"freeze_start:\s*([\d.]+)", log)
        fd = _floats(r"freeze_duration:\s*([\d.]+)", log)
        if len(fd) < len(fs):   # steht bis zum Schluss still: ffmpeg meldet dann kein Ende
            fd.append(max(0.0, dur - fs[len(fd)]))
        for s, d in zip(fs, fd):
            if dur and d > dur * 0.5:
                add("bild", "fehler", f"Das Bild steht {d:.1f} s still.", s)
                break
            add("bild", "hinweis", f"Bild steht {d:.1f} s still. Etwas bewegen (Zoom, Grafik, Schnitt).", s)
            break

    levels = {i["level"] for i in issues}
    status = "fehler" if "fehler" in levels else "hinweis" if issues else "ok"
    return {"status": status, "issues": issues, "seconds": round(dur, 1), "lufs": lufs, "size": f"{w}x{h}"}


def anfang(path, saetze=None):
    """Die ersten 3 Sekunden, am fertigen Video gemessen: Dort entscheidet sich, ob jemand bleibt.
    saetze: [[Sekunde, Satz], …] wie im Begleitzettel. Gibt {"stark": bool, "punkte": [was stört], "worte": Wörter bis Sekunde 3} oder None."""
    import numpy as np
    def lesen(*was):
        return subprocess.run(["ffmpeg", "-v", "error", "-t", str(ANFANG), "-i", path, *was, "-"], capture_output=True, timeout=60).stdout
    try:
        roh = lesen("-an", "-vf", "fps=10,scale=96:96,format=gray", "-f", "rawvideo")
        ton = np.frombuffer(lesen("-vn", "-ac", "1", "-ar", "8000", "-f", "s16le"), np.int16).astype(float) / 32768
    except (OSError, subprocess.SubprocessError):
        return None
    bilder = np.frombuffer(roh[:len(roh) // 9216 * 9216], np.uint8).reshape(-1, 96, 96).astype(float)
    if len(bilder) < 10:
        return None
    punkte, stufen = [], np.abs(np.diff(bilder, axis=0)).mean((1, 2))
    if bilder[0].mean() < DUNKEL:
        punkte.append("Das erste Bild ist sehr dunkel.")
    if bilder[0].std() < LEER:
        punkte.append("Auf dem ersten Bild ist fast nichts zu sehen.")
    if (stufen < STEHT).mean() > 0.6:
        punkte.append("Am Anfang bewegt sich kaum etwas.")
    elif np.abs(bilder[-1] - bilder[0]).mean() < GLEICH:
        punkte.append("Nach 3 Sekunden sieht man noch fast dasselbe Bild.")
    laut = [i * 0.05 for i in range(len(ton) // 400) if np.sqrt((ton[i * 400:i * 400 + 400] ** 2).mean()) > 0.018]      # -35 dB
    if not laut or laut[0] > SPAET:
        punkte.append(f"Der Ton fängt erst nach {laut[0]:.1f} Sekunden an.".replace(".", ",", 1) if laut else "Am Anfang ist kein Ton zu hören.")
    saetze, worte = [(float(t), str(x)) for t, x in saetze or []], None
    if saetze:
        enden = [t for t, _ in saetze[1:]] + [saetze[-1][0] + 0.4 * len(saetze[-1][1].split())]
        worte = round(sum(len(x.split()) * max(0.0, min(1.0, (ANFANG - t) / ((b - t) or 1))) for (t, x), b in zip(saetze, enden)))
        if enden[0] - saetze[0][0] > SATZ:
            punkte.append(f"Der erste Satz dauert {enden[0] - saetze[0][0]:.1f} Sekunden.".replace(".", ",", 1))
    return {"stark": not punkte, "punkte": punkte, **({"worte": worte} if worte is not None else {})}


def summary(result):
    """Ein Satz für Log und Zentrale."""
    if not result:
        return ""
    if result["status"] == "ok":
        return "Video-Prüfung ok"
    return "Video-Prüfung: " + "; ".join(i["msg"] for i in result["issues"][:3])


if __name__ == "__main__":
    for f in sys.argv[1:]:
        r = check(f)
        print(f"{r['status']:8} {f}")
        for i in r["issues"]:
            print(f"   {i['level']:8} {i['msg']}")
