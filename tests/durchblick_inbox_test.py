"""Test der Annahmestelle für Durchblick (ohne Netz, ohne echten Schlüssel)."""
import json, os, sys, tempfile, time
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import store, durchblick_inbox as di
echt_config, echt_zugang = store.config, di.zugang
di.zugang = lambda kanal, cfg=None: {"refresh_token": "TEST"}   # Kanal gilt als verbunden, kein YouTube

store.config = lambda: {"durchblick_key": "TESTSCHLUESSEL", "durchblick_slots": [10, 16]}
assert di.key_ok("TESTSCHLUESSEL") and not di.key_ok("falsch") and not di.key_ok("")
assert di.valid_name("2026-12-20-kuss") and not di.valid_name("../x")
print("schluessel ok")

assert di.store_file("kuss", "json", json.dumps({"titel": "Test", "beschreibung": "B"}).encode())["ok"]
assert di.store_file("kuss", "mp4", b"x" * 10)["ok"]
assert di.ready("kuss") and not di.ready("fehlt")
assert di.pending() == [{"name": "kuss", "titel": "Test", "beschreibung": "B", "kanal": "durchblick"}]
print("ankunft ok")

now = time.mktime((2026, 12, 20, 9, 0, 0, 0, 0, -1))
r = di.approve("kuss", now=now)
assert r["ok"] and time.localtime(r["zeit"]).tm_hour == 10
assert di.due(now) == [] and di.due(now + 3700) == ["kuss"]
assert di.pending() == []
print("freigabe ok")

di.mark("kuss", "hochgeladen")
assert di.due(now + 3700) == []
di.store_file("alt", "json", b"{}"); di.store_file("alt", "mp4", b"x")
di.reject("alt")
assert di.state_of("alt")["status"] == "abgelehnt"
print("ablehnen ok")
print("durchblick inbox ok")

# Annahme vom PC (multipart, Bearer-Schlüssel)
import durchblick_inbox as di2
store.config = lambda: {"durchblick_key": "TESTSCHLUESSEL"}
boundary = "XYZ"
daten = json.dumps({"kanal": "durchblick", "titel": "Kuss", "beschreibung": "B", "sprache": "de",
                    "kategorie": "27", "fuer_kinder": False, "datei": "2026-12-20-kuss", "status": "fertig"})
body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"daten\"\r\n\r\n{daten}\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"video\"; filename=\"v.mp4\"\r\n"
        f"Content-Type: video/mp4\r\n\r\n").encode() + b"VIDEO" + f"\r\n--{boundary}--\r\n".encode()
ct = f"multipart/form-data; boundary={boundary}"
assert di2.receive("Bearer falsch", ct, body)[0] == 401
code, resp = di2.receive("Bearer TESTSCHLUESSEL", ct, body)
assert code == 201 and resp["status"] == "wartet auf Freigabe", (code, resp)
assert di2.receive("Bearer TESTSCHLUESSEL", ct, body)[0] == 409
assert di2.ready("2026-12-20-kuss") and di2.pending()[0]["name"] == "2026-12-20-kuss"
print("annahme ok")

# Upload zur Sendezeit
store.config = lambda: {"durchblick_key": "TESTSCHLUESSEL", "durchblick_slots": [10, 16]}
sent = []
def fake_upload(kanal, spec, path):
    sent.append((spec["title"], os.path.exists(path)))
    return "vid123"
n0 = time.mktime((2026, 12, 21, 9, 0, 0, 0, 0, -1))
di.approve("2026-12-20-kuss", now=n0)
assert di.upload_due(fake_upload, now=n0) == []
assert di.upload_due(fake_upload, now=n0 + 3700) == ["2026-12-20-kuss"]
assert sent == [("Kuss", True)]
assert di.state_of("2026-12-20-kuss")["video_id"] == "vid123"
assert di.upload_due(fake_upload, now=n0 + 9999) == []   # nie doppelt
print("upload ok")

# Für Kinder: nie automatisch
di.store_file("kind", "json", json.dumps({"titel": "K", "fuer_kinder": True}).encode()); di.store_file("kind", "mp4", b"x")
di.approve("kind", now=n0)
assert di.upload_due(fake_upload, now=n0 + 3700) == [] and di.state_of("kind")["status"] == "fehler"
# Fehler in einem Video stoppt die anderen nicht
di.store_file("boese", "json", json.dumps({"titel": "B"}).encode()); di.store_file("boese", "mp4", b"x")
di.approve("boese", now=n0)
def boom(kanal, spec, path): raise RuntimeError("quota")
t = n0 + 3700
for versuch in (1, 2, 3):   # dreimal probieren, jedes Mal auf dem nächsten Platz, dann Fehler
    assert di.upload_due(boom, now=t) == []
    v = di.state_of("boese")
    assert v["versuche"] == versuch and v["status"] == ("fehler" if versuch == 3 else "geplant"), v
    t = v["zeit"] + 60
print("fehler ok")
ov = di.overview()
assert ov["slots"] == [10, 16] and ov["key_da"]
print("durchblick upload ok")

# Mehrere Kanäle (22.12.2026): Kugeln laufen ohne Freigabe, aber nur nach bestandener Prüfung
def sende(name, kanal, **extra):
    d = json.dumps({"kanal": kanal, "titel": name, "beschreibung": "B", "datei": name, **extra})
    b = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"daten\"\r\n\r\n{d}\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"video\"; "
         f"filename=\"v.mp4\"\r\n\r\n").encode() + b"VIDEO" + f"\r\n--{boundary}--\r\n".encode()
    return di.receive("Bearer TESTSCHLUESSEL", ct, b)

di.pruefen = lambda path: ""
assert sende("x-1", "gibtsnicht")[0] == 400
antw = [sende(f"kugeln-{i}", "kugeln")[1] for i in range(6)]
assert all(a["status"] == "geplant" for a in antw)
zeiten = [a["zeit"] for a in antw]
assert zeiten == sorted(set(zeiten)) and {time.localtime(z).tm_hour for z in zeiten} == {10, 13, 16, 19, 21}, "jedes Video ein eigener Platz"
assert sende("stadt-1", "stadt")[1]["status"] == "geplant"
di.pruefen = lambda path: "Kein Ton im Video."
a = sende("kugeln-stumm", "kugeln")[1]
assert a["status"] == "wartet auf Freigabe" and next(p for p in di.pending() if p["name"] == "kugeln-stumm")["hinweis"] == "Kein Ton im Video."
di.pruefen = lambda path: ""
assert sende("kugeln-kind", "kugeln", fuer_kinder=True)[1]["status"] == "wartet auf Freigabe"
# Die ersten 3 Sekunden stehen beim Video, halten es aber nie auf (auch nicht, wenn die Messung scheitert)
import videocheck
echt_anfang, videocheck.anfang = videocheck.anfang, lambda path, saetze=None: {"stark": False, "punkte": ["Am Anfang bewegt sich kaum etwas."], "worte": len(saetze)}
assert sende("stadt-0901-a", "stadt", saetze=[[0, "A"], [2, "B"]])[1]["status"] == "geplant" and di.meta_of("stadt-0901-a")["start"]["worte"] == 2
z = next(v for v in di.overview()["verlauf"] if v["name"] == "stadt-0901-a")
assert not z["start"]["stark"] and z["da"] and z["titel"], z
videocheck.anfang = lambda *a: 1 / 0
assert sende("stadt-0902-b", "stadt")[1]["status"] == "geplant" and "start" not in di.meta_of("stadt-0902-b")
videocheck.anfang = echt_anfang
print("kanaele ok")

# Ein Video je Kanal und Durchgang, Pause und fehlende Verbindung lassen es geplant, verpasste Plätze rücken nach
wohin = []
hoch = lambda kanal, spec, path: wohin.append(kanal) or "v"
z = zeiten[0]
assert di.upload_due(hoch, now=z + 60, zugang_da=lambda k: False) == [] and di.state_of("kugeln-0")["status"] == "geplant"
basis = dict(store.config())
store.config = lambda: {**basis, "pc_kanaele": {"kugeln": {"pause": True}}}
assert "kugeln-0" not in di.upload_due(hoch, now=z + 60)
store.config = lambda: basis
assert "kugeln-0" in di.upload_due(hoch, now=z + 60) and wohin.count("kugeln") == 1
spaet = zeiten[5] + 5 * 3600
assert not [n for n in di.upload_due(hoch, now=spaet) if n.startswith("kugeln")] and di.state_of("kugeln-1")["zeit"] > spaet
assert len({di.state_of(f"kugeln-{i}")["zeit"] for i in (1, 2, 3, 4, 5)}) == 5
k = {x["id"]: x for x in di.overview()["kanaele"]}
assert k["kugeln"]["geplant"] == 5 and k["kugeln"]["wartet"] == 2 and k["kugeln"]["hochgeladen"] == 1 and k["durchblick"]["freigabe"], k
# Alte Dateien verschwinden, die Merkliste bleibt
os.utime(di.video_path("kugeln-0"), (1, 1))
assert di.aufraeumen() == 1 and not os.path.exists(di.video_path("kugeln-0")) and sende("kugeln-0", "kugeln")[0] == 409
print("pc-kanaele ok")

# Umbau (22.12.2026): „How Is It Built?“ wird zum Kugel-Kanal, genau einmal und nie über eine bestehende Verbindung hinweg
store.config, di.zugang = echt_config, echt_zugang
store.save_config(xk={"built": {"token": {"t": 1}}, "wissen": {"token": {"t": 2}}})
store.write("xkchannel_built.json", {"id": "UC1", "title": "How Is It Built?"})
assert di.umwandeln() == [("Kugel-Mühle", "How Is It Built?")] and di.umwandeln() == []
xk = store.config()["xk"]
assert xk["kugeln"]["token"] == {"t": 1} and "built" not in xk and xk["wissen"]["token"] == {"t": 2}, "nur dieser eine Kanal zieht um"
assert store.xk_state()["kugeln"]["channel"]["id"] == "UC1" and di.zugang("kugeln")
store.save_config(xk={"built": {"token": {"t": 3}}, "kugeln": {"token": {"t": 1}}})
assert di.umwandeln() == [] and store.config()["xk"]["built"]["token"] == {"t": 3}
print("umbau ok")

# Schiefstadt (23.12.2026): baut der Server selbst (serverbau.py), der PC darf dort nichts abgeben; Videos vom Server nehmen denselben Weg
store.config = lambda: {"durchblick_key": "TESTSCHLUESSEL"}
di.pruefen = lambda path, lang=False: ""
assert sende("schief-0001-x", "schief")[0] == 400 and not os.path.exists(di.video_path("schief-0001-x"))
quelle = os.path.join(os.environ["DATA_DIR"], "fertig.mp4")
open(quelle, "wb").write(b"MP4")
r = di.aufnehmen({"datei": "schief-0001-x", "kanal": "schief", "titel": "T", "beschreibung": "B"}, quelle)
assert r["ok"] and r["status"] == "geplant" and not os.path.exists(quelle) and open(di.video_path("schief-0001-x"), "rb").read() == b"MP4"
for boese in ({"datei": "schief-0001-x", "kanal": "schief", "titel": "T"}, {"datei": "../x", "kanal": "schief", "titel": "T"}, {"datei": "x-1", "kanal": "gibtsnicht", "titel": "T"}):
    open(quelle, "wb").write(b"ANDERS")
    try:
        di.aufnehmen(boese, quelle)
        raise AssertionError(boese)
    except ValueError:
        pass
assert open(di.video_path("schief-0001-x"), "rb").read() == b"MP4", "ein vorhandenes Video wird nie überschrieben"
assert "schief" not in di.stand() and {"kugeln", "stadt", "nische"} <= set(di.stand())
print("server-kanal ok")
