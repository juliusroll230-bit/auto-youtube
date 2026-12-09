"""Prüft, ob Clipi Musik im Video erkennt (musik.has_music) und dann keine zweite darunterlegt.
    python tests/musik_erkennen_test.py
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="musik-erkennen-")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import musik  # noqa: E402

RATE = 24000
tmp = tempfile.mkdtemp()
rng = np.random.default_rng(7)


def speech(sec):
    """Sprach-ähnlich: Silben (150-300 ms) mit kurzen Lücken, nach 2-4 s eine Atempause."""
    out, t = [], 0.0
    while t < sec:
        phrase = rng.uniform(1.5, 3.5)
        p = 0.0
        while p < phrase:
            n = int(rng.uniform(0.15, 0.3) * RATE)
            f0 = rng.uniform(110, 220)
            x = np.arange(n) / RATE
            syl = (np.sin(2 * np.pi * f0 * x) + 0.4 * np.sin(2 * np.pi * 2 * f0 * x)) * np.hanning(n)
            out.append(0.6 * syl * (1 + 0.2 * rng.standard_normal(n)))
            gap = int(rng.uniform(0.03, 0.12) * RATE)
            out.append(np.zeros(gap))
            p += (n + gap) / RATE
        pause = int(rng.uniform(0.3, 0.6) * RATE)
        out.append(np.zeros(pause))
        t += phrase + pause / RATE
    return np.concatenate(out)[:int(sec * RATE)]


def music(sec):
    """Musik-ähnlich: Akkord, der durchgehend klingt, dazu leichter Beat."""
    x = np.arange(int(sec * RATE)) / RATE
    chord = sum(np.sin(2 * np.pi * f * x) for f in (220, 277, 330))
    beat = 1 + 0.3 * (np.sin(2 * np.pi * 2 * x) > 0.9)
    return 0.15 * chord * beat


def write(name, data, video=False):
    wav = os.path.join(tmp, name + ".wav")
    pcm = (np.clip(data / max(1e-9, np.abs(data).max()) * 0.8, -1, 1) * 32767).astype(np.int16)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    if not video:
        return wav
    mp4 = os.path.join(tmp, name + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x568:r=10", "-i", wav,
                    "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", mp4], check=True)
    return mp4


def test_speech_alone_is_not_music():
    for i in range(3):
        assert not musik.has_music(write(f"sprache{i}", speech(20))), "Sprache allein wurde als Musik erkannt"


def test_speech_with_music_is_music():
    s = speech(20)
    assert musik.has_music(write("mit", s + music(20)[:len(s)]))
    # auch leise Musik (ca. 18 dB unter der Sprache) wird erkannt
    assert musik.has_music(write("leise", s + 0.12 * music(20)[:len(s)]))


def test_music_alone_and_video():
    assert musik.has_music(write("nurmusik", music(15), video=True))
    assert not musik.has_music(write("sprachvideo", speech(15), video=True))


def test_segment_and_edge_cases():
    s = speech(30)
    mixed = s.copy()
    mixed[int(15 * RATE):] += music(15)[:len(s) - int(15 * RATE)]
    path = write("halb", mixed)
    assert not musik.has_music(path, 0, 14)
    assert musik.has_music(path, 16, 12)
    assert not musik.has_music(write("kurz", music(2)))  # zu kurz zum Urteilen
    assert not musik.has_music(write("stumm", np.zeros(10 * RATE)))
    assert not musik.has_music(os.path.join(tmp, "gibtsnicht.mp4"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("Alle Tests bestanden.")
