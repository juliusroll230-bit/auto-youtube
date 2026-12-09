"""Prüft die Musik unter Clipi-Clips (musik.py): Stile, Lizenz-Liste, Lautstärke (Sprache bleibt vorne), Lernen.
    python tests/musik_test.py
"""
import io
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="musik-test-")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agents  # noqa: E402
import clips  # noqa: E402
import musik  # noqa: E402
import store  # noqa: E402

tmp = tempfile.mkdtemp()


def pcm(path, start=0.0, dur=None):
    """Ton einer Datei als float-Array (48 kHz mono)."""
    args = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path] + (["-t", str(dur)] if dur else []) + \
           ["-ac", "1", "-ar", "48000", "-f", "s16le", "-"]
    raw = subprocess.run(args, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768


def energy(x):
    return float(np.mean(x ** 2)) if len(x) else 0.0


# 1. Jeder eigene Stil hat Quelle und Lizenz und ergibt eine Musik in der richtigen Länge
for key, st in musik.STYLES.items():
    assert st["source"] and "Eigenes Werk" in st["license"], key
    wav = os.path.join(tmp, key + ".wav")
    meta = musik.bed(key, 6, "seed-" + key, wav)
    assert meta["style"] == key and meta["license"] and not meta["credit"], meta
    x = pcm(wav)
    assert 5.8 < len(x) / 48000 < 6.2 and np.abs(x).max() > 0.05, (key, len(x))
assert musik.bed("ohne", 6, "x", os.path.join(tmp, "o.wav")) is None
assert musik.options() == [] and clips.pick_music(0) == "ohne"  # ohne Uploads: Clipi ohne Musik

# 2. Bibliothek: nur Tracks mit Quelle und erlaubter Lizenz, Namensnennung kommt in die Beschreibung
lib = musik.library_dir()
os.makedirs(lib, exist_ok=True)
for name in ("yt.wav", "ccby.wav", "nc.wav", "ohne.wav"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=330:d=3", os.path.join(lib, name)], check=True)
with open(os.path.join(lib, "musik.json"), "w", encoding="utf-8") as f:
    json.dump([
        {"file": "yt.wav", "title": "Sunny Road", "artist": "Test", "source": "https://studio.youtube.com (Audio Library)",
         "license": "YouTube Audio Library, keine Namensnennung nötig"},
        {"file": "ccby.wav", "title": "Night Drive", "artist": "Jemand", "source": "https://example.org/night",
         "license": "CC BY 4.0"},
        {"file": "nc.wav", "title": "Verboten", "source": "https://example.org/nc", "license": "CC BY-NC 4.0"},
        {"file": "ohne.wav", "title": "Ohne Quelle", "license": "CC0"},
        {"file": "fehlt.mp3", "source": "x", "license": "CC0"},
        {"file": "../etc.wav", "source": "x", "license": "CC0"},
    ], f)
L = musik.library()
assert [t["title"] for t in L["tracks"]] == ["Sunny Road", "Night Drive"], L
assert not L["tracks"][0]["credit"] and "Night Drive" in L["tracks"][1]["credit"] and "CC BY" in L["tracks"][1]["credit"]
assert {s["file"]: s["why"] for s in L["skipped"]} == {"nc.wav": "Lizenz fehlt oder ist nicht erlaubt",
                                                        "ohne.wav": "Quelle fehlt", "fehlt.mp3": "Datei fehlt",
                                                        "../etc.wav": "Datei fehlt"}, L["skipped"]
assert musik.options() == ["yt.wav", "ccby.wav"] and musik.labels()["ccby.wav"] == "Night Drive"
assert musik.bed("nc.wav", 7, "abc", os.path.join(tmp, "nc.wav")) is None  # verbotene Lizenz nie
meta = musik.bed("ccby.wav", 7, "abc", os.path.join(tmp, "lib.wav"))  # Track ist 3 s lang: wird wiederholt
assert meta["style"] == "ccby.wav" and meta["track"] == "Night Drive" and meta["credit"] and meta["source"] and 6.8 < len(pcm(os.path.join(tmp, "lib.wav"))) / 48000 < 7.2
assert len(musik.tracklist()["tracks"]) == len(musik.STYLES) + 2

# 3. Lautstärke: unter der Sprache duckt sich die Musik (mind. 14 dB leiser als die Sprache), in Pausen ist sie hörbar
src = os.path.join(tmp, "sprache.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=360x640:d=6:r=30", "-f", "lavfi", "-i",
                "aevalsrc='if(lt(t,3),0.5*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*3*t)),0)':d=6:s=48000",
                "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", src], check=True)
mixed, ref = os.path.join(tmp, "mix.mp4"), os.path.join(tmp, "ref.mp4")
meta = musik.add_to_file(src, mixed, "phonk", "laut", 6, True)
assert meta["style"] == "phonk"
silent = os.path.join(tmp, "still.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "6", silent], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", silent, "-filter_complex", musik.graph("0:a", "1:a"),
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", ref], check=True)
e_mix, e_ref = energy(pcm(mixed, 0.8, 1.8)), energy(pcm(ref, 0.8, 1.8))
music_under_speech = max(e_mix - e_ref, 1e-9)
ratio = 10 * np.log10(e_ref / music_under_speech)
assert ratio >= 14, f"Musik zu laut unter der Sprache: nur {ratio:.1f} dB Abstand"
pause = energy(pcm(mixed, 4.0, 1.2))
assert 10 * np.log10(pause) > -45, "Musik in den Sprechpausen kaum hörbar"
assert subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of",
                       "csv=p=0", mixed], capture_output=True, text=True).stdout.strip() == "h264"  # Bild nur kopiert
print(f"Lautstärke ok: Sprache {ratio:.1f} dB über der Musik")

# 4. Clipi „ganz, mit Musik“: Bild bleibt, Musik kommt darunter, nie „ohne“
data = open(src, "rb").read()
c = clips.add_stream(io.BytesIO(data), len(data), "fertig.mp4", "clipi", True, ready=True, music=True)
assert c.get("music") and c["ready"]
c = clips.process(c["id"], agents.settings({})["clipper"])
clip = c["clips"][0]
assert c["status"] == "fertig" and clip["music"]["style"] in musik.options() and clip["variant"]["musik"] == clip["music"]["style"], clip
assert clip["music"]["license"]
# „ganz, wie es ist“ bleibt ohne Musik
c2 = clips.add_stream(io.BytesIO(data), len(data), "pur.mp4", "clipi", True, ready=True)
c2 = clips.process(c2["id"], agents.settings({})["clipper"])
assert "music" not in c2["clips"][0] and not c2["clips"][0].get("variant")

# 5. Schnellschnitt: Musik-Stil wird gelernt, im Clip vermerkt, Namensnennung landet in der Beschreibung
long_src = os.path.join(tmp, "lang.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:d=40:r=30", "-f", "lavfi", "-i",
                "aevalsrc='if(between(mod(t,1),0.1,0.8),0.5*sin(2*PI*200*t),0)':d=40:s=48000", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", long_src], check=True)
words = []
for k in range(36):
    words.append({"w": ["Warum", "ist", "das", "so?"][k % 4], "s": k * 1.0 + 0.1, "e": k * 1.0 + 0.8})
clips.TRANSCRIBE = lambda path, lang, model, progress: {"language": "de", "words": words}
data = open(long_src, "rb").read()
c3 = clips.add_stream(io.BytesIO(data), len(data), "lang.mp4", "clipi", True, quick=True)
c3 = clips.process(c3["id"], agents.settings({})["clipper"])
assert c3["status"] == "fertig" and c3["clips"], c3.get("error")
used = [x["variant"]["musik"] for x in c3["clips"]]
assert used and all(u in musik.options() for u in used), used
for x in c3["clips"]:
    assert x["music"]["style"] == x["variant"]["musik"]
cc = {"credit": "", "keywords": ""}
spec = clips.upload_spec(cc, {"title": "T", "text": "x", "music": {"credit": "Musik: Night Drive von Jemand (CC BY 4.0)"}})
assert "Night Drive" in spec["description"]
assert "Night Drive" in clips.caption(cc, {"title": "T", "music": {"credit": "Musik: Night Drive von Jemand (CC BY 4.0)"}})
row = next(r for r in clips.learn_summary() if r["key"] == "musik")
assert row["label"] == "Musik"
# Bibliothek leer → keine Musik mehr
lib_items = json.load(open(os.path.join(lib, "musik.json")))
os.remove(os.path.join(lib, "musik.json"))
assert clips.pick_music(3) == "ohne"
print("Musik unter Clipi ok")

# 5b. Video hat schon Musik (durchgehender Ton ohne Pausen): Clipi legt keine zweite darunter, lernt nichts daraus
json.dump(lib_items, open(os.path.join(lib, "musik.json"), "w"))
song_src = os.path.join(tmp, "song.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:d=40:r=30", "-f", "lavfi", "-i",
                "sine=f=200:d=40", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", song_src], check=True)
data = open(song_src, "rb").read()
c4 = clips.add_stream(io.BytesIO(data), len(data), "song.mp4", "clipi", True, quick=True)
c4 = clips.process(c4["id"], agents.settings({})["clipper"])
assert c4["status"] == "fertig" and c4["clips"], c4.get("error")
for x in c4["clips"]:
    assert "music" not in x and x.get("music_skip") and "musik" not in x["variant"], x
os.remove(os.path.join(lib, "musik.json"))
print("Schon Musik im Video: keine zweite ok")

# 6. Upload über die Zentrale: Video mit Musik → nur der Ton landet als MP3 in der Bibliothek
data = open(src, "rb").read()
try:
    musik.add_upload(io.BytesIO(data), len(data), "lied.mp4", "Mein Lied", "", "youtube-by")
    raise AssertionError("ohne Quelle darf nichts gespeichert werden")
except ValueError:
    pass
try:
    musik.add_upload(io.BytesIO(data), len(data), "lied.mp4", "Charts", "https://x", "charts")
    raise AssertionError("ohne erlaubte Lizenz darf nichts gespeichert werden")
except ValueError:
    pass
t = musik.add_upload(io.BytesIO(data), len(data), "lied.mp4", "Mein Lied", "YouTube Audio Library", "youtube")
t2 = musik.add_upload(io.BytesIO(data), len(data), "lied.mp4", "Mein Lied", "https://example.org", "ccby")
assert t["file"] == "mein-lied.mp3" and t2["file"] == "mein-lied-2.mp3", (t, t2)
L = musik.library()
assert [x["title"] for x in L["tracks"]] == ["Mein Lied", "Mein Lied"] and not L["tracks"][0]["credit"] and L["tracks"][1]["credit"]
assert pcm(os.path.join(musik.library_dir(), t["file"])).size > 48000
# Clipi nimmt nur hochgeladene Tracks
assert {clips.pick_music(k) for k in range(8)} <= {"mein-lied.mp3", "mein-lied-2.mp3"}
musik.remove(t2["file"])
assert not os.path.exists(os.path.join(musik.library_dir(), t2["file"])) and len(musik.library()["tracks"]) == 1
print("Musik-Upload ok")
