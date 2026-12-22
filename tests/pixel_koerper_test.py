"""Körper-Baukasten (seit 22.12.2026, pixel/koerper.py): Skripte in pixelkoerper/ mit "bühne": "koerper" brauchen keinen neuen Code.
Alle gültig und linkfrei, verschiedene Themen, jede Lage, jedes Innenbild und jeder Gegenstand lässt sich zeichnen, nichts steht still,
gleiches Bild bei zweitem Rendern, falsche Angaben werden gemeldet, "spaeter" blendet ein Teil erst mit seiner Phase ein."""
import copy
import glob
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import linkfrei
from pixel import film, koerper, schnitt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sks = [film.laden(p) for p in sorted(glob.glob(os.path.join(ROOT, "pixelkoerper", "*.json")))]
sks = [s for s in sks if s.get("bühne") == "koerper"]
assert len(sks) >= 23, len(sks)
assert len({s["titel"]["de"] for s in sks}) == len(sks), "Titel doppelt"
for sk in sks:
    assert not film.pruefen(sk), (sk["id"], film.pruefen(sk))
    assert len(sk["quellen"]) >= 2, sk["id"]
    for feld in ("titel", "beschreibung", "frage"):
        for lang in ("de", "en"):
            assert not linkfrei.has_link(sk[feld][lang]) and "—" not in sk[feld][lang], (sk["id"], feld, lang)


def anders(a, b):
    return np.abs(np.asarray(a.convert("RGB"), np.int16) - np.asarray(b.convert("RGB"), np.int16)).mean()


# jede Lage (Außen-Szene, Nahaufnahme, Schluss) und jedes Innenbild lebt
vor = sks[0]
for lage in koerper.LAGEN:
    sk = {k: v for k, v in vor.items() if k not in ("ort", "ding", "wo", "effekt")} | {"intro": lage}
    assert anders(koerper.szene(sk, 1.0, "de"), koerper.szene(sk, 3.5, "de")) > 0.05, ("Szene steht still", lage)
    assert anders(koerper.nah(sk, 11.0, "de")[0], koerper.nah(sk, 13.5, "de")[0]) > 0.05, ("Nahaufnahme steht still", lage)
    assert koerper.heil(sk, 2.0, "de")[0].size == (film.W, film.H)
for innen in koerper.INNEN:
    fm = film.Film({**{k: v for k, v in vor.items() if k not in ("teile", "teile_aus", "leitungen")}, "innen": innen})
    assert anders(schnitt.section(17.0, 4.0, fm), schnitt.section(17.0, 4.6, fm)) > 0.05, ("Innenbild steht still", innen)
for ding in koerper.DINGE:
    koerper.szene({**vor, "ding": ding}, 6.0, "de")
for effekt in koerper.EFFEKTE:
    koerper.szene({**vor, "effekt": effekt}, 6.0, "de")
    koerper.nah({**vor, "effekt": effekt}, 13.0, "de")

# falsche Angaben werden gemeldet, bevor etwas rendert
for feld, wert in (("innen", "keller"), ("ding", "auto"), ("effekt", "laser"), ("wo", "schwanz"), ("ort", "mond"), ("intro", "fliegen")):
    assert film.pruefen({**vor, feld: wert}), feld
falsch = copy.deepcopy(vor)
falsch["phasen"][0].update(ereignis="fluss", von="gibtsnicht", nach="gibtsnicht2", teilchen="lego")
assert len(film.pruefen(falsch)) >= 3

# "spaeter": das Teil erscheint erst mit seiner ersten Phase
ph = [{"ereignis": "zeigen", "teil": "a", "s0": 16}, {"ereignis": "zuenden", "teil": "riss", "s0": 22}]
assert schnitt._da({}, "riss", 17, ph) == 1.0
assert [schnitt._da({"spaeter": True}, "riss", s, ph) for s in (17, 21.9, 23)] == [0.0, 0.0, 1.0]

# ein Skript ganz: kein langes Standbild, zweites Rendern gleich
r = film.pruefblatt(film.Film(sks[-1]), os.path.join(tempfile.mkdtemp(), "blatt.png"))
assert r["gleich"] and r["still"] <= film.STILL_MAX, r
print("ok: pixel_koerper,", len(sks), "Skripte")
