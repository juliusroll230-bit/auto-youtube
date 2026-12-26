"""Hauptkanal in 3D (26.12.2026): Skripte, Baukasten je Skript, Zugang des Hauptkanals und weniger alte Shorts am selben Tag."""
import datetime
import glob
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path[:0] = [ROOT, os.path.join(ROOT, "pc")]
import store  # noqa: E402
store.init()
import ablauf  # noqa: E402
import bauen  # noqa: E402
import durchblick_inbox as di  # noqa: E402
import laeuft  # noqa: E402
import pruefen  # noqa: E402
import stimmen  # noqa: E402

# Skripte: alle gültig, Deutsch, jeder Baukasten gibt es wirklich
pfade = sorted(glob.glob(ROOT + "/pc/hauptkanal/skripte/*.json"))
assert len(pfade) >= 5
for p in pfade:
    d = json.load(open(p, encoding="utf-8"))
    assert not pruefen.skript(d)[0], (p, pruefen.skript(d)[0])
    assert os.path.exists(f"{ROOT}/pc/{bauen.baukasten('hauptkanal', ['--skript', p])}/rendern.py")
d = json.load(open(pfade[0], encoding="utf-8"))
assert pruefen.skript({**d, "bauart": "quatsch"})[0] and pruefen.skript({**d, "sprache": "en"})[0]
assert bauen.baukasten("nische", []) == "vergleich"

# Stimmen: Kevin auf dem Hauptkanal, froh in der Stadt; der grüne Stecker des Hauptkanals gilt mit
assert stimmen.PC["hauptkanal"] == "kevin" and stimmen.by_id(stimmen.PC["stadt"])
assert stimmen.plugged({"stimmen_ziele": ["haupt"]}, "hauptkanal") and not stimmen.plugged({"stimmen_ziele": ["en"], "stimmen_bekannt": ["haupt", "en"]}, "hauptkanal")

# Zugang: der Hauptkanal selbst, ohne eigenen Kanal kein Umweg über den englischen
cfg = {**store.config(), "refresh_token": "HAUPT", "en_token": "EN"}
assert di.zugang("hauptkanal", cfg)["refresh_token"] == "HAUPT" and di.zugang("stadt", cfg)["refresh_token"] == "EN"
assert di.KANAELE["hauptkanal"]["freigabe"] and "auftritt" not in di.KANAELE["hauptkanal"]

# Sendezeiten: je neuem Video ein alter Short weniger, zwei bleiben immer, andere Tage und Kanäle zählen nicht
werktag = datetime.date(2026, 12, 29)
wann = lambda h, t=werktag: datetime.datetime(t.year, t.month, t.day, h).timestamp()  # noqa: E731
cfg = {**store.config(), "post_hours": [12, 15, 16, 17, 18], "post_hours_weekend": [11, 13, 15, 17, 18]}
stunden = lambda t=werktag: store.hours_for(cfg, t)  # noqa: E731
assert stunden() == [12, 15, 16, 17, 18]
geplant = lambda h, k="hauptkanal", s="geplant": {"status": s, "kanal": k, "zeit": wann(h), "hochgeladen": wann(h)}  # noqa: E731
store.write(di.STATE_FILE, {"hauptkanal-0001-a": geplant(12), "stadt-0001-a": geplant(18, "stadt"), "hauptkanal-0009-x": geplant(16, s="abgelehnt")})
assert stunden() == [15, 16, 17, 18] and stunden(datetime.date(2026, 12, 30)) == [12, 15, 16, 17, 18]
store.write(di.STATE_FILE, {f"hauptkanal-000{h % 10}-a": geplant(h, s="hochgeladen" if h == 12 else "geplant") for h in (12, 15, 18)})
assert stunden() == [16, 17] and cfg["post_hours"] == [12, 15, 16, 17, 18]
store.write(di.STATE_FILE, {f"hauptkanal-00{h}-a": geplant(h) for h in (12, 15, 16, 18)})
assert len(stunden()) == 2
samstag = datetime.date(2027, 1, 2)
store.write(di.STATE_FILE, {f"hauptkanal-00{h}-a": {**geplant(h), "zeit": wann(h, samstag)} for h in (12, 15, 18)})
assert stunden(samstag) == [13, 17]

# Zahlen: ein Video zählt beim Hauptkanal mit, nicht als eigener oder englischer Kanal
now = time.time()
store.write(di.STATE_FILE, {"hauptkanal-0001-a": {"status": "hochgeladen", "kanal": "hauptkanal", "hochgeladen": now - 3 * 86400, "zeit": now - 3 * 86400, "video_id": "v1", "aufrufe": 5}})
je = laeuft.sammeln([], [], now, ("hauptkanal", "stadt"))
assert "hauptkanal" not in je and not je["en"] and [v["id"] for v in je["haupt"]] == ["v1"], je

# Zentrale: eine Station in der Bahn des Hauptkanals
bahn = ablauf.main_lane({"pc": [{"id": "hauptkanal", "wartet": 2}]}, datetime.datetime.now())
assert next(n for n in bahn["nodes"] if n["id"] == "neu3d")["status"] == "warn"
assert not any(n["id"] == "neu3d" for n in ablauf.main_lane({}, datetime.datetime.now())["nodes"])
print("hauptkanal ok")
