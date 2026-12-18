"""Tier-Bühne (Stufe A): 6 Tier-Skripte (0004 bis 0009), Texte, Länge 14 bis 24 s, Ereignisse,
Bewegung in jeder Szene, kein Standbild über 0,6 s, Linkfreiheit, deterministisches Rendern."""
import copy
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import linkfrei
import pixelkoerper
from pixel import film, tier

TIER_IDS = (
    "0004-chamaeleon-zunge",
    "0005-oktopus-tarnung",
    "0006-kolibri-fluegel",
    "0007-igel-winterschlaf",
    "0008-katzen-schnurren",
    "0009-giraffen-blutdruck",
)

tmp = tempfile.mkdtemp()

# 1) Alle 6 Tier-Skripte vorhanden, gültig, 14..24 s, linkfrei, Bewegung in jeder Szene, kein Standbild > 0,6 s
for tid in TIER_IDS:
    path = os.path.join(pixelkoerper.DIR, tid + ".json")
    assert os.path.isfile(path), f"Skript fehlt: {path}"
    sk = film.laden(path)
    assert sk.get("bühne") == "tier", (tid, sk.get("bühne"))
    err = film.pruefen(sk)
    assert not err, (tid, err)
    assert sk["id"] == tid
    # Linkfreiheit in allen Texten und Quellen
    for lang in ("de", "en"):
        for feld in ("titel", "beschreibung", "frage"):
            assert not linkfrei.has_link(sk[feld][lang]), (tid, feld, lang)
        for tag in sk["tags"][lang]:
            assert not linkfrei.has_link(tag), (tid, tag)
    for q in sk["quellen"]:
        assert not linkfrei.has_link(q), (tid, q)
    # Länge & Zeitachse
    fm = film.Film(sk)
    assert 14 <= fm.dur <= 24, (tid, fm.dur)
    # Bewegung in jeder Szene prüfen (Außen, Nah, Schnitt, Schluss)
    art = sk["intro"]
    a0 = np.asarray(tier.SZENEN[art](1.0, "de"), np.int16)
    a1 = np.asarray(tier.SZENEN[art](3.5, "de"), np.int16)
    assert np.abs(a1 - a0).mean() > 0.5, f"Außen-Szene steht still: {art}"
    n0 = np.asarray(tier.NAH[art](11.0, "de")[0], np.int16)
    n1 = np.asarray(tier.NAH[art](13.5, "de")[0], np.int16)
    assert np.abs(n1 - n0).mean() > 0.5, f"Nahaufnahme steht still: {art}"
    s0 = np.asarray(tier.section(18.0, 4.0, fm.st, "de", art=art), np.int16)
    s1 = np.asarray(tier.section(30.0, 7.0, fm.st, "de", art=art), np.int16)
    assert np.abs(s1 - s0).mean() > 0.5, f"Innen-Schnitt steht still: {art}"
    h0 = np.asarray(tier.HEIL[art](0.5, "de")[0], np.int16)
    h1 = np.asarray(tier.HEIL[art](4.0, "de")[0], np.int16)
    assert np.abs(h1 - h0).mean() > 0.3, f"Schluss-Szene steht still: {art}"
    # Prüfblatt: kein Standbild > 0,6 s und deterministisch
    r = film.pruefblatt(fm, os.path.join(tmp, f"{tid}-blatt.png"))
    assert r["gleich"], f"{tid}: zweites Rendern weicht ab"
    assert r["still"] <= film.STILL_MAX, (tid, "Standbild zu lang", r)

# 2) Fehler-Prüfung: Vorbedingung, falsches Tier-Ereignis, unbekannte Bühne
sk0 = film.laden(os.path.join(pixelkoerper.DIR, TIER_IDS[0] + ".json"))
bad_order = copy.deepcopy(sk0)
bad_order["phasen"].pop(0)  # kollagen_feder braucht zunge_laden
err = film.pruefen(bad_order)
assert any("braucht vorher" in e for e in err), err

bad_mix = copy.deepcopy(sk0)
bad_mix["phasen"][0]["ereignis"] = "auge_scan"  # Oktopus-Ereignis im Chamäleon-Skript
err = film.pruefen(bad_mix)
assert any("passt nicht zu Tier" in e for e in err), err

bad_stage = copy.deepcopy(sk0)
bad_stage["bühne"] = "unbekannt"
err = film.pruefen(bad_stage)
assert any("bühne muss" in e for e in err), err

# 3) Kurzer Render (DE + EN) für 0004 prüft Video- & Tonspur
fm0 = film.Film(sk0)
outs = {l: os.path.join(tmp, f"tier-{l}.mp4") for l in ("de", "en")}
assert fm0.render(outs, frames=20)
for p in outs.values():
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", p],
        capture_output=True, text=True,
    )
    st = json.loads(r.stdout)["streams"]
    assert any(s["codec_type"] == "audio" for s in st)
    assert any(s.get("width") == 1080 and s.get("height") == 1920 for s in st)

print("ok: pixel_tier (6 Skripte, Bewegung, Standbild <= 0.6 s, Render DE+EN)")
