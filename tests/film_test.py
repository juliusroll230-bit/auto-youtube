"""Film-Look (seit 05.12.2026, Julius: „unsere Videos sollen wie kleine Filme werden“).

- Filmmusik "film" (Streicher, Klavier, Pauke auf Schnitten, Aufschwung auf der Auflösung) läuft bei Erklärvideos und Geschichten mit.
- Kino-Look: 4 von 5 Blockwelt-Shorts, jedes 5. "normal" als Gegentest.
"""
import datetime as dt
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="film-test-")

import audio  # noqa: E402
import cartoon  # noqa: E402
import learn  # noqa: E402

assert "film" in learn.MUSIC_FOR_MOOD["neugierig"] and "film" in learn.MUSIC_FOR_MOOD["warm"]
assert "film" not in learn.MUSIC_FOR_MOOD["gruselig"]
rate = 22050
bed = audio.film_music(6.0, rate, 3, cuts=(1.0, 2.5), lift=4.0)
assert len(bed) >= int(5.9 * rate) and np.isfinite(bed).all() and 0.05 < np.abs(bed).max() <= 1.0
late, early = np.sqrt(np.mean(bed[int(4.2 * rate):int(5.8 * rate)] ** 2)), np.sqrt(np.mean(bed[int(0.2 * rate):int(0.9 * rate)] ** 2))
assert late > early, "nach dem Aufschwung voller als am Anfang"
voice = np.zeros(int(6 * rate), dtype=np.float32)
assert len(audio.mix(voice, rate, [1.0, 2.5], 3, mood="neugierig", style="film", drop=4.0)) == len(voice)
spec = {"stil": "cartoon", "slug": "x", "title": "Warum?", "welt": "block", "musik": "film",
        "segments": [{"text": "Warum ist das so?"}, {"text": "Darum."}]}
assert not [e for e in cartoon.validate(spec) if "Musik" in e], cartoon.validate(spec)
assert [e for e in cartoon.validate(dict(spec, musik="techno")) if "Musik" in e]

looks = [learn.choose_kino({}, n, dt.date(2026, 12, 6)) for n in range(10)]
assert looks.count("kino") == 8 and looks.count("normal") == 2
assert learn.choose_kino({}, 0, dt.date(2026, 12, 5)) is None
print("film ok")
