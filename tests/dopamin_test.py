"""Dopamin-Loop und Pause der langen Videos (seit 05.12.2026, Julius' Wunsch).

- lang_on (Standard aus): kein langes Video, kein Zusammenschnitt, keine ganze Geschichte auf dem Hauptkanal.
- Dopamin-Loop (gelernt ab 06.12.): Aha-Zähler je *Schlüsselwort* (Bild + Ton gleiche Zeiten), Loop-Naht bei Loop-Shorts.
- Übergang "durch" (Push-through) und Dopamin-Takt-Tipps im Skript.
"""
import datetime as dt
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="dopamin-test-")

import cartoon  # noqa: E402
import learn  # noqa: E402
import make_short  # noqa: E402
import store  # noqa: E402
import viral  # noqa: E402

store.DATA = os.environ["DATA_DIR"]

# --- lange Videos pausiert ---------------------------------------------------------------------
assert store.DEFAULT_CONFIG["lang_on"] is False
pub = {"long_per_week": 7}
assert store.long_per_week({"lang_on": False}, pub) == 0
assert store.long_per_week({"lang_on": True}, pub) == 7
assert store.due_long(store.long_per_week({"lang_on": False}, pub), at=dt.datetime(2026, 12, 7, 20)) is None
assert not store.long_on({}) and store.long_on({"lang_on": True})

# --- Dopamin-Loop wird gelernt, erst ab 06.12. ---------------------------------------------------
assert learn.choose_dopamin({}, 0, dt.date(2026, 12, 5)) is None
assert learn.choose_dopamin({}, 0, dt.date(2026, 12, 6)) in learn.DOPAMIN
assert "durch" in learn.CARTOON_TRANSITIONS
spec = {"stil": "cartoon", "slug": "x", "title": "Warum ist das so?", "welt": "block", "ende": "loop", "dopamin": "an",
        "segments": [{"text": "Warum ist der *Himmel* blau?"}, {"text": "Das Licht wird gestreut."},
                     {"text": "Aber *Blau* streut stärker."}, {"text": "Rot kommt fast gerade durch."},
                     {"text": "Darum siehst du den *Himmel* blau, also frag dich noch mal:"}]}
assert learn.features(spec, {"dopamin": "an"})["dopamin"] == "an"
assert not cartoon.validate(dict(spec, dopamin="vielleicht")) == []
timings = [(i * 2.5, i * 2.5 + 2.2) for i in range(5)]
p = cartoon.plan(spec, timings, 12.8)
assert p["dopamin"] == "an" and p["loop"] is True
assert 2 <= len(p["aha"]) <= 4, p["aha"]
assert p["aha"] == make_short.aha_hits(spec["segments"], timings), "Bild und Ton müssen dieselben Zeiten haben"
off = cartoon.plan(dict(spec, dopamin="aus"), timings, 12.8)
assert off["dopamin"] == "aus" and off["aha"] == []
assert cartoon.plan(dict(spec, segments=[dict(s, text=s["text"].replace("*", "")) for s in spec["segments"]]),
                    timings, 12.8)["aha"] == [], "ohne Schlüsselwörter kein Zähler"
assert cartoon.plan(dict(spec, laenge="lang"), timings, 12.8)["dopamin"] == "aus"

# --- Dopamin-Takt im Skript ---------------------------------------------------------------------
assert viral.dopamin_tips(spec) == []
assert any("Loop-Ende" in t for t in viral.dopamin_tips(dict(spec, ende=None)))
dry = dict(spec, segments=[{"text": "Warum ist der Himmel blau?"}] + [{"text": "Das Licht kommt von der Sonne her."}] * 5)
assert any("ohne Überraschung" in t for t in viral.dopamin_tips(dry))
print("dopamin ok")
