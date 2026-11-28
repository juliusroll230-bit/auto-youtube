"""Test Zeichenstil „Kreidetafel“ (seit 28.11.2026): 2 von 8 2D-Shorts, Merkmal im Lernmodus, Plan an den Zeichner."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="stil-test-")
import store, learn, cartoon  # noqa: E402

store.DATA = os.environ["DATA_DIR"]
store.init()
picks = [learn.choose_style(n, {}) for n in range(16)]
assert picks.count("kreide") == 4 and picks[2] == "kreide" and picks[0] == "strich", picks
# klarer Gewinner bekommt 2 Plätze mehr
win = {"zeichenstil": {"strich": {"videos": 6, "score": 1.0, "rel": 1.0}, "kreide": {"videos": 6, "score": 2.0, "rel": 1.6}}}
assert [learn.choose_style(n, win) for n in range(8)].count("kreide") == 4
lose = {"zeichenstil": {"strich": {"videos": 6, "score": 2.0, "rel": 1.6}, "kreide": {"videos": 6, "score": 1.0, "rel": 1.0}}}
assert [learn.choose_style(n, lose) for n in range(8)].count("kreide") == 2
# Zähler im Zustand
a, b, c = store.next_zeichenstil([]), store.next_zeichenstil([]), store.next_zeichenstil([])
assert (a, b, c) == ("strich", "strich", "kreide") and store.state()["stil_n"] == 3
# Merkmal nur bei 2D-Shorts
s2 = {"stil": "cartoon", "niche": "Erklären", "title": "X", "segments": [{"text": "a"}]}
assert learn.features(s2, {"zeichenstil": "kreide"})["zeichenstil"] == "kreide"
assert learn.features({**s2, "welt": "block"}, {"zeichenstil": "kreide"})["zeichenstil"] is None
assert "zeichenstil" in learn.FEATURE_NAMES
# Plan: Blockwelt und lange Videos bleiben Strich, falsche Werte meldet validate
assert cartoon.zeichenstil({**s2, "zeichenstil": "kreide"}) == "kreide"
assert cartoon.zeichenstil({**s2, "zeichenstil": "kreide", "welt": "block"}) == "strich"
assert cartoon.zeichenstil({**s2, "zeichenstil": "kreide", "laenge": "lang"}) == "strich"
assert any("Zeichenstil" in e for e in cartoon.validate({**s2, "zeichenstil": "oel"}))
print("zeichenstil ok")
