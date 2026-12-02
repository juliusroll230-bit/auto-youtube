"""Schnitt-Rhythmus "steigernd" (seit 02.12.2026 gebaut, aktiv ab 06.12.2026, Idee aus Julius' Paket „Editkin“)."""
import datetime as dt
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
import cartoon
import learn
import make_short
import viral

# vor dem Start: nichts (die Auswertung am 05.12. bleibt sauber), danach reihum gelernt
assert learn.choose_rhythm({}, 0, dt.date(2026, 12, 5)) is None
picks = [learn.choose_rhythm({}, n, dt.date(2026, 12, 6)) for n in range(2)]
assert set(picks) <= set(learn.RHYTHMS) and picks[0] in learn.RHYTHMS
fs = {"rhythmus": {"gleich": {"videos": 6, "score": 900}, "steigernd": {"videos": 0, "score": 0}}}
assert learn.choose_rhythm(fs, 3, dt.date(2026, 12, 7)) == "steigernd"   # wer noch zu wenig Videos hat, kommt zuerst
assert "rhythmus" in learn.FEATURE_NAMES

spec = {"stil": "cartoon", "niche": "Erklären", "title": "X", "segments": [{"text": "a b"}]}
assert learn.features(spec, {"rhythmus": "steigernd"})["rhythmus"] == "steigernd"
assert learn.features({**spec, "laenge": "lang"}, {"rhythmus": "steigernd"})["rhythmus"] is None
assert learn.features(spec, {})["rhythmus"] is None   # alte Videos zählen nicht mit

# Schnitte: nur vor der Auflösung, Abstände werden zum Schluss kürzer, Atempause davor, nie am Satzanfang
timings = [(0.0, 3.0), (3.0, 7.5), (7.5, 12.0), (12.0, 15.0), (15.0, 17.0)]
acc = make_short.accent_time(timings)
cuts = make_short.crescendo_cuts(timings, 17.5)
assert cuts and all(1.2 < c <= acc - make_short.RISE_PAUSE + 1e-6 for c in cuts), cuts
assert all(min(abs(c - s) for s, _ in timings) >= 0.45 for c in cuts)
gaps = [b - a for a, b in zip(cuts, cuts[1:])]
assert gaps[-1] < gaps[0], gaps
assert make_short.crescendo_cuts(timings[:3], 12.0) == []   # ohne Auflösung keine Schnitte

# nur bei Tempo normal und nie bei langen Videos
assert cartoon.rising({"rhythmus": "steigernd"})
assert not cartoon.rising({"rhythmus": "steigernd", "tempo": "schnell"})
assert not cartoon.rising({"rhythmus": "steigernd", "laenge": "lang"})
assert cartoon.validate({"rhythmus": "wild", "segments": []})

# Bildwechsel-Tipp: zu langer Satz
long = {"segments": [{"text": " ".join(["wort"] * 22)}, {"text": "kurz"}]}
assert viral.still_tips(long) and not viral.still_tips({"segments": [{"text": "kurz und gut"}]})
assert not viral.still_tips({**long, "laenge": "lang"})
print("ok")
