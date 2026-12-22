"""Schnitt-Baukasten (Stufe B): Beispiel-Skripte in pixelschnitt/ (Pflanze, Motor, Kühlschrank) gültig, 14 bis 24 s,
linkfrei, Teile kommen aus den Skript-Daten, Bewegung in jeder Szene, kein Standbild über 0,6 s, gleiches Bild bei zweitem Rendern,
Fehler bei falschen Teilen, Teilchen, Bewegungen und Leitungen. Die alten Bühnen (Haut, Tier) bleiben unverändert."""
import copy
import glob
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import linkfrei
import pixelkoerper
from pixel import film, schnitt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "pixelschnitt")
tmp = tempfile.mkdtemp()

pfade = sorted(glob.glob(os.path.join(DIR, "*.json")))
assert len(pfade) >= 3, pfade
kulissen = set()
for path in pfade:
    sk = film.laden(path)
    tid = os.path.basename(path)[:-5]
    assert sk["id"] == tid, (tid, sk["id"])
    assert sk.get("bühne") == "schnitt"
    err = film.pruefen(sk)
    assert not err, (tid, err)
    kulissen.add(sk["intro"])
    for lang in ("de", "en"):
        for feld in ("titel", "beschreibung", "frage"):
            assert not linkfrei.has_link(sk[feld][lang]), (tid, feld, lang)
    for q in sk["quellen"]:
        assert not linkfrei.has_link(q), (tid, q)
    fm = film.Film(sk)
    assert 14 <= fm.dur <= 24, (tid, fm.dur)
    # Zoom und Hinweis zeigen auf das Teil aus dem Skript
    for p in fm.phasen:
        ziel = p.get("nach") if p["ereignis"] == "fluss" else p["teil"]
        x, y = schnitt._mitte(fm.teile[ziel])
        assert fm.ev(p)["zc"] == (int(x), int(y)), (tid, p["ereignis"])
    art = sk["intro"]
    a0 = np.asarray(schnitt.SZENEN[art](1.0, "de"), np.int16)
    a1 = np.asarray(schnitt.SZENEN[art](3.5, "de"), np.int16)
    assert np.abs(a1 - a0).mean() > 0.3, f"Außen-Szene steht still: {art}"
    n0 = np.asarray(schnitt.NAH[art](11.0, "de")[0], np.int16)
    n1 = np.asarray(schnitt.NAH[art](13.5, "de")[0], np.int16)
    assert np.abs(n1 - n0).mean() > 0.3, f"Nahaufnahme steht still: {art}"
    s0 = np.asarray(schnitt.section(fm.phasen[0]["s0"] + 1, 4.0, fm, "de"), np.int16)
    s1 = np.asarray(schnitt.section(fm.phasen[-1]["s0"] + 1, 7.0, fm, "de"), np.int16)
    assert np.abs(s1 - s0).mean() > 0.3, f"Schnitt steht still: {art}"
    r = film.pruefblatt(fm, os.path.join(tmp, f"{tid}-blatt.png"))
    assert r["gleich"], f"{tid}: zweites Rendern weicht ab"
    assert r["still"] <= film.STILL_MAX, (tid, "Standbild zu lang", r)
assert {"pflanze", "motor", "kuehlschrank"} <= kulissen, kulissen

# Teile aus dem Skript: ändern, ergänzen, ausblenden
sk0 = film.laden(pfade[0])
sk = copy.deepcopy(sk0)
sk["teile"] = [{"id": "blatt", "farbe": "rot"},
               {"id": "kaefer", "form": "rund", "pos": [300, 420], "groesse": [30, 20], "farbe": "#223344"}]
sk["teile_aus"] = ["erde"]
t = schnitt.teile_von(sk)
assert t["blatt"]["farbe"] == "rot" and t["blatt"]["form"] == "blatt"
assert t["kaefer"]["farbe"] == "#223344" and "erde" not in t
assert not film.pruefen(sk), film.pruefen(sk)


def fehler(change):
    s = copy.deepcopy(sk0)
    change(s)
    return " | ".join(film.pruefen(s))


assert "gibt es nicht" in fehler(lambda s: s["phasen"][0].update(nach="mond"))
assert "teilchen eins von" in fehler(lambda s: s["phasen"][0].update(teilchen="lava"))
assert '"von" fehlt' in fehler(lambda s: s["phasen"][0].pop("von"))
assert "bewegung eins von" in fehler(lambda s: s["phasen"].__setitem__(0, dict(s["phasen"][0], ereignis="bewegen", teil="blatt", bewegung="tanzt")))
assert "verschieden" in fehler(lambda s: s["phasen"][0].update(von="blatt", nach="blatt"))
assert "neues Teil braucht" in fehler(lambda s: s.__setitem__("teile", [{"id": "neu", "form": "rund"}]))
assert "außerhalb" in fehler(lambda s: s.__setitem__("teile", [{"id": "blatt", "pos": [999, 10]}]))
assert "form eins von" in fehler(lambda s: s.__setitem__("teile", [{"id": "blatt", "form": "stern"}]))
assert "farbe unbekannt" in fehler(lambda s: s.__setitem__("teile", [{"id": "blatt", "farbe": "regenbogen"}]))
assert "leitungen" in fehler(lambda s: s.__setitem__("leitungen", [["wurzel"]]))
assert "gibt es nicht" in fehler(lambda s: s.__setitem__("leitungen", [["wurzel", "mond"]]))
assert "intro muss" in fehler(lambda s: s.__setitem__("intro", "rakete"))

# Haut- und Tier-Skripte laufen weiter wie vorher
for path in sorted(glob.glob(os.path.join(pixelkoerper.DIR, "*.json"))):
    sk = film.laden(path)
    assert not film.pruefen(sk), (path, film.pruefen(sk))
    if sk.get("bühne") == "koerper":      # Körper-Baukasten nutzt die Ereignisse von hier, eigener Test: pixel_koerper_test.py
        continue
    fm = film.Film(sk)
    for p in fm.phasen:
        assert fm.ev(p) is fm._sc.EREIGNISSE[p["ereignis"]]

print(f"ok: pixel_schnitt ({len(pfade)} Skripte, Kulissen {', '.join(sorted(kulissen))})")
