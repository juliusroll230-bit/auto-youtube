"""Rezept „Wahre Geschichte“ (Julius 08.12.2026, Stil nach dem Vorbild Rick's Clips): Prüfung, Lernmerkmal, Start nach der Stadt-Woche."""
import datetime as dt
import glob
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp(prefix="wahr-test-"))
import cartoon, hookcheck, learn, store, viral  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(glob.glob(os.path.join(HERE, "seed", "*.json")))
wahr = [(f, json.load(open(f, encoding="utf-8"))) for f in files]
wahr = [(f, s) for f, s in wahr if s.get("format") == "wahr"]
assert wahr, "Vorbild seed/0468 fehlt"

# Jedes Skript im Repo erfüllt das Rezept
for f, s in wahr:
    name = os.path.basename(f)
    assert cartoon.validate(s) == [], (name, cartoon.validate(s))
    assert hookcheck.wahr_tips(s) == [], (name, hookcheck.wahr_tips(s))
    assert hookcheck.check(s)["score"] >= 7, name
    assert s["welt"] == "block" and s.get("niche") == "Erklären" and s.get("frage"), name
    assert "nachgespielt" in s["description"] and "Fakten sind echt" in s["description"], name
    assert learn.video_type(s) == "Wahre Geschichte (wirkt dumm, ist richtig)"
    assert learn.features(s, {})["wahr_dauer"] == f"{s['dauer']} s"
    assert cartoon.head_style(s) == "rund"
    assert not s["segments"][0]["text"].strip().endswith("?"), "Start mit der Handlung, nicht mit einer Frage"

# Fehlende Pflichtfelder fallen auf
base = dict(wahr[0][1])
for key in ("dauer", "wahr", "quellen"):
    bad = {k: v for k, v in base.items() if k != key}
    assert cartoon.validate(bad), key
bad = dict(base, segments=[dict(base["segments"][0], szene={"typ": "figur", "licht": "abend"})] + base["segments"][1:])
assert any("Licht" in e for e in cartoon.validate(bad))

# Frage am Anfang und fehlender Wendepunkt geben Tipps
q = dict(base, segments=[dict(base["segments"][0], text="Warum hämmert er Dellen in den Ball?")] + base["segments"][1:])
assert any("Frage" in t for t in hookcheck.wahr_tips(q))
nopiv = dict(base, segments=[dict(x, text=x["text"].replace("Siehst du, ", "")) for x in base["segments"]])
assert any("Wendepunkt" in t for t in hookcheck.wahr_tips(nopiv))

# Andere Formate bleiben unberührt
assert cartoon.head_style({"format": "technik"}) is None
assert learn.features({"stil": "cartoon", "title": "x"}, {})["wahr_dauer"] is None
assert not any("Wahre Geschichte" in t for t in viral.dopamin_tips({"format": "technik", "segments": base["segments"]}))

# Länge reihum, Start erst nach der Stadt-Woche
assert [learn.wahr_dauer_next(i) for i in range(4)] == [30, 45, 60, 30]
assert learn.WAHR_START == dt.date(2026, 12, 14)
real = store.now
try:
    store.now = lambda: dt.datetime(2026, 12, 10, 12)
    assert store.paused(base, {})
    store.now = lambda: dt.datetime(2026, 12, 14, 9)
    assert not store.paused(base, {})
finally:
    store.now = real

# Rundkopf-Figur im 3D-Code
js = open(os.path.join(HERE, "cartoon", "web", "block3d.js"), encoding="utf-8").read()
assert "PLAN.kopf === 'rund'" in js and "sc.licht === 'nacht'" in js
print("ok")
