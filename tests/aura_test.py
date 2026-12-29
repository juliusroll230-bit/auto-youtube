"""Superkraft-Videos (28.12.2026, Julius: „2 Videos am Tag auf dem Hauptkanal“): Skripte, Bau mit falschem Blender, Sendeplätze, nichts doppelt."""
import datetime
import glob
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp()
os.environ["DATA_DIR"], os.environ["AUSGABE"] = os.path.join(TMP, "daten"), os.path.join(TMP, "videos")
sys.path[:0] = [ROOT, os.path.join(ROOT, "pc"), os.path.join(ROOT, "pc", "aura")]
import store  # noqa: E402
store.init()
import bau  # noqa: E402
import bauen  # noqa: E402
import durchblick_inbox as di  # noqa: E402
import einrichten  # noqa: E402
import linkfrei  # noqa: E402
import melden  # noqa: E402
import pruefen  # noqa: E402

# Skripte: gültig, Zeiten passen zum Film, die Einstellungen decken ihn lückenlos ab und stehen alle in einstellungen.py
pfade = sorted(glob.glob(ROOT + "/pc/aura/skripte/*.json"))
assert len(pfade) >= 3
for p in pfade:
    d = json.load(open(p, encoding="utf-8"))
    assert not pruefen.skript(d)[0], (p, pruefen.skript(d)[0])
    assert linkfrei.clean(d["beschreibung"]) == d["beschreibung"]
    plan = bau.plan(d["folge"])
    e = plan.EINSTELLUNGEN
    assert e[0][1] == 0 and all(a[2] == b[1] for a, b in zip(e, e[1:])) and d["ab"][-1] < plan.ENDE < 60
    code = open(f"{ROOT}/pc/aura/folgen/{d['folge']}/einstellungen.py", encoding="utf-8").read()
    assert all(f"def {n}(" in code or f"\n{n} = " in code for n, _, _ in e), p
gut = json.load(open(pfade[0], encoding="utf-8"))
assert pruefen.skript({**gut, "folge": "../weg"})[0] and pruefen.skript({**gut, "folge": "fehlt"})[0] and pruefen.skript({**gut, "ab": [1]})[0]

# Bau: alle Bilder, vier Teile, zusammensetzen, aufräumen. Bricht Blender ab, bleiben die Bilder liegen und der nächste Lauf macht weiter.
n = round(bau.plan(gut["folge"]).ENDE * bau.plan(gut["folge"]).FPS)
rufe, aus = [], os.path.join(TMP, "aus")
os.makedirs(aus)
halb = True


class Blender:
    def __init__(self, befehl, env, creationflags):
        programm, args = os.path.basename(befehl[befehl.index("--python") + 1]), befehl[befehl.index("--") + 1:]
        assert env["FOLGE"] == gut["folge"] and env["AURA_GPU"] == "1"
        rufe.append(programm)
        if programm == "rendern.py":
            for i in range(n - 1 if halb else n):
                open(f"{args[1]}/{i:05d}.jpg", "wb").close()
        elif len(args) == 4:
            k, von = map(int, args[3].split("/"))
            os.makedirs(args[1], exist_ok=True)
            for i in range(k, n, von):
                open(f"{args[1]}/{i:05d}.jpg", "wb").close()
        else:
            open(args[2], "wb").close()

    def wait(self):
        return 0


name = gut["datei"]
assert bau.bauen("blender", pfade[0], aus, Blender) is False and rufe == ["rendern.py"] * 2
assert melden.lage(f"{aus}/{name}-bilder")[:3] == (n - 1, n, gut["titel"]) and not os.path.exists(f"{aus}/{name}.json")
halb = False
rufe.clear()
assert bau.bauen("blender", pfade[0], aus, Blender) is True and rufe == ["rendern.py"] + ["fertig.py"] * 5
assert sorted(os.listdir(aus)) == [name + ".json", name + ".mp4"]
m = json.load(open(f"{aus}/{name}.json", encoding="utf-8"))
assert m["kanal"] == "aura" and m["titel_b"] and m["saetze"][0] == [gut["ab"][0], gut["saetze"][0]] and m["fuer_kinder"] is False and "folge" not in m

# Der PC bekommt die Schrift mit, der Kanal steht in bauen.py
assert all(einrichten.ziel_von(x) for x in ("fonts/DMSerifDisplay-Regular.ttf", "pc/aura/folgen/milch/mix.ogg")) and bauen.BAUEN["aura"] == "aura"

# Zentrale: Hauptkanal, zwei Plätze, ohne Freigabe (Julius 28.12.); dafür fallen alte Shorts weg, zusammen bleiben es 5 am Tag
k = di.KANAELE["aura"]
assert not k["freigabe"] and k["auf"] == "haupt" and len(k["slots"]) == 2 and di.zugang("aura", {**store.config(), "refresh_token": "HAUPT"})["refresh_token"] == "HAUPT"
tag = datetime.date(2026, 12, 29)
wann = lambda h: datetime.datetime(2026, 12, 29, h).timestamp()  # noqa: E731
v = lambda h, kanal: {"status": "geplant", "kanal": kanal, "zeit": wann(h)}  # noqa: E731
cfg = {**store.config(), "post_hours": [12, 15, 16, 17, 18]}
store.write(di.STATE_FILE, {"aura-0001-a": v(16, "aura"), "aura-0002-a": v(19, "aura"), "hauptkanal-0001-a": v(12, "hauptkanal")})
assert store.hours_for(cfg, tag) == [15, 17], store.hours_for(cfg, tag)

# Schon als „hauptkanal“ abgegeben (28.12. von Hand): der PC sieht den Titel und baut die Folge nicht noch einmal
for x in (name + ".mp4", name + ".json"):
    os.replace(f"{aus}/{x}", os.path.join(di.inbox_dir(), x))
m["kanal"] = "hauptkanal"
json.dump(m, open(os.path.join(di.inbox_dir(), name + ".json"), "w", encoding="utf-8"))
store.write(di.STATE_FILE, {name: {"status": "hochgeladen", "kanal": "hauptkanal", "zeit": time.time(), "hochgeladen": time.time()}})
s = di.stand()["aura"]
assert gut["titel"] in s["titel"] and s["pro_tag"] == 2 and gut["titel"] not in di.stand()["stadt"]["titel"]
os.makedirs(bauen.AUSGABE, exist_ok=True)
assert bauen.naechstes("aura", s["nummer"], schon=s["titel"])[0] == json.load(open(pfade[1], encoding="utf-8"))["datei"]

# Beim Start: Was als „hauptkanal“ ankam, zieht um und bekommt die nächsten Plätze (28.12.). Gepostetes und Abgelehntes bleibt liegen, Kaputtes wartet.
for x in os.listdir(di.inbox_dir()):
    os.remove(os.path.join(di.inbox_dir(), x))
heute = lambda h, tg=28: datetime.datetime(2026, 12, tg, h).timestamp()  # noqa: E731
for i, kanal in ((1, "hauptkanal"), (2, "hauptkanal"), (3, "hauptkanal"), (4, "aura"), (5, "hauptkanal"), (6, "aura")):
    json.dump({"datei": f"aura-000{i}-x", "kanal": kanal, "titel": f"T{i}"}, open(os.path.join(di.inbox_dir(), f"aura-000{i}-x.json"), "w", encoding="utf-8"))
    open(os.path.join(di.inbox_dir(), f"aura-000{i}-x.mp4"), "wb").close()
json.dump({"datei": "hauptkanal-0001-x", "kanal": "hauptkanal", "titel": "H"}, open(os.path.join(di.inbox_dir(), "hauptkanal-0001-x.json"), "w", encoding="utf-8"))
open(os.path.join(di.inbox_dir(), "hauptkanal-0001-x.mp4"), "wb").close()
store.write(di.STATE_FILE, {"aura-0002-x": {"status": "geplant", "kanal": "hauptkanal", "zeit": heute(12, 29)}, "aura-0003-x": {"status": "hochgeladen", "kanal": "hauptkanal", "zeit": 1},
                            "aura-0005-x": {"status": "abgelehnt", "kanal": "hauptkanal", "zeit": None}})
echt, di.pruefen = di.pruefen, lambda pfad, lang=False: "kaputt" if "0006" in pfad else ""
assert di.superkraft_einplanen(heute(17)) == ["aura-0001-x", "aura-0002-x", "aura-0004-x"]
z = store.read(di.STATE_FILE, {})
assert [(z[f"aura-000{i}-x"]["kanal"], z[f"aura-000{i}-x"]["zeit"]) for i in (1, 2, 4)] == [("aura", heute(19)), ("aura", heute(16, 29)), ("aura", heute(19, 29))], z
assert z["aura-0003-x"]["status"] == "hochgeladen" and z["aura-0005-x"]["status"] == "abgelehnt" and "aura-0006-x" not in z and "hauptkanal-0001-x" not in z
assert di.superkraft_einplanen(heute(17)) == [] and store.read(di.STATE_FILE, {}) == z      # zweiter Start ändert nichts mehr
raus = []
di.upload_due(lambda kanal, spec, pfad: raus.append((kanal, spec["title"])) or "id", now=heute(19) + 30, zugang_da=lambda kanal: True)
assert raus == [("aura", "T1")], raus
os.remove(os.path.join(di.inbox_dir(), "aura-0006-x.json"))
store.save_config(pc_kanaele={"aura": {"freigabe": True}})                                     # Schalter „Erst mich fragen“ an: nichts geht von selbst raus
json.dump({"datei": "aura-0007-x", "kanal": "hauptkanal", "titel": "T7"}, open(os.path.join(di.inbox_dir(), "aura-0007-x.json"), "w", encoding="utf-8"))
open(os.path.join(di.inbox_dir(), "aura-0007-x.mp4"), "wb").close()
assert di.superkraft_einplanen(heute(17)) == [] and di.meta_of("aura-0007-x")["kanal"] == "aura"
di.pruefen = echt
print("aura ok")
