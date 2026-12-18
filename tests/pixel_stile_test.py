"""Bild-Stile für Pixel-Videos (klassisch, klar, hell, neon): gleicher Inhalt, andere Optik, bei jedem Rendern gleich,
Prüfung des Felds stil, Lernmodus (erst jeder Stil einmal, dann der beste) und Lernzeilen für die Zentrale."""
import copy
import datetime
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pixelkoerper
from pixel import film

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
assert film.STILE == ("klassisch", "klar", "hell", "neon") and list(pixelkoerper.STIL_NAMEN) == list(film.STILE)

# 1) Jeder Stil auf jeder Bühne: gültig, anderes Bild als klassisch, gleiches Bild bei zweitem Rendern, Beschriftung im Bild
for pfad in ("pixelkoerper/0001-aufschuerfen.json", "pixelkoerper/0004-chamaeleon-zunge.json", "pixelschnitt/0003-kuehlschrank.json"):
    sk = film.laden(os.path.join(ROOT, pfad))
    base = film.Film(sk)
    t = base.T(base.phasen[1]["s0"] + 1.5)
    ref = np.asarray(base.frame(t, "de"), np.int16)
    for stil in film.STILE[1:]:
        s2 = dict(sk, stil=stil)
        assert not film.pruefen(s2), (pfad, stil, film.pruefen(s2))
        fm = film.Film(s2)
        a = np.asarray(fm.frame(t, "de"), np.int16)
        assert a.shape == ref.shape and np.abs(a - ref).mean() > 3, (pfad, stil, "sieht aus wie klassisch")
        assert np.array_equal(a, np.asarray(film.Film(s2).frame(t, "de"), np.int16)), (pfad, stil, "nicht deterministisch")
        assert np.array_equal(np.asarray(fm.frame(t, "en"), np.int16).shape, ref.shape)
        # Text liegt auf dunklem Balken: Streifen hinter der Überschrift ist dunkler als im Bild darunter
        assert a[24:62].mean() < a[100:300].mean() + 25, (pfad, stil)
sk0 = film.laden(os.path.join(ROOT, "pixelkoerper/0001-aufschuerfen.json"))
bad = copy.deepcopy(sk0)
bad["stil"] = "bunt"
assert any("stil muss" in e for e in film.pruefen(bad)), film.pruefen(bad)
assert film.Film(sk0).stil == "klassisch"

# 2) Lernmodus: alte Uploads ohne stil zählen als klassisch, dann kommen die anderen Stile dran
heute = datetime.date(2026, 12, 30)


def up(i, stil, views, tage):
    d = {"pixel": f"x{i}", "at": (heute - datetime.timedelta(days=tage)).isoformat(), "views": views}
    if stil:
        d["stil"] = stil
    return d


ups = [up(1, None, 900, 6)]
gewaehlt = []
for k in range(3):
    st = pixelkoerper.choose_stil(ups, heute, len(ups))
    assert st not in [u.get("stil") or "klassisch" for u in ups], (st, ups)
    gewaehlt.append(st)
    ups.append(up(len(ups) + 1, st, 500, 6))
assert sorted(gewaehlt + ["klassisch"]) == sorted(film.STILE), gewaehlt

# danach gewinnt der Stil mit klar mehr Aufrufen fast immer
ups = []
for i in range(12):
    stil = film.STILE[i % 4]
    ups.append(up(i, stil, 6000 if stil == "klar" else 600, 10 + i))
treffer = sum(pixelkoerper.choose_stil(ups, heute, n) == "klar" for n in range(60))
assert treffer >= 40, treffer

# 3) Lernzeilen für die Zentrale
rows = pixelkoerper.learn_rows(ups, heute)["stil"]
assert [r["key"] for r in rows] == list(film.STILE)
klar = next(r for r in rows if r["key"] == "klar")
assert klar["n"] == 3 and klar["per_day"] > 100 and klar["chance"] >= 80, klar
assert all(r["n"] == 3 for r in rows)
leer = pixelkoerper.learn_rows([], heute)["stil"]
assert all(r["n"] == 0 and r["per_day"] is None and r["chance"] is None for r in leer)

print("ok: pixel_stile")
