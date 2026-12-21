"""Test der Annahmestelle für Durchblick (ohne Netz, ohne echten Schlüssel)."""
import json, os, sys, tempfile, time
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import store, durchblick_inbox as di

store.config = lambda: {"durchblick_key": "TESTSCHLUESSEL", "durchblick_slots": [10, 16]}
assert di.key_ok("TESTSCHLUESSEL") and not di.key_ok("falsch") and not di.key_ok("")
assert di.valid_name("2026-12-20-kuss") and not di.valid_name("../x")
print("schluessel ok")

assert di.store_file("kuss", "json", json.dumps({"titel": "Test", "beschreibung": "B"}).encode())["ok"]
assert di.store_file("kuss", "mp4", b"x" * 10)["ok"]
assert di.ready("kuss") and not di.ready("fehlt")
assert di.pending() == [{"name": "kuss", "titel": "Test", "beschreibung": "B"}]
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
def fake_upload(spec, path):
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
def boom(spec, path): raise RuntimeError("quota")
assert di.upload_due(boom, now=n0 + 3700) == [] and di.state_of("boese")["status"] == "fehler"
print("fehler ok")
ov = di.overview()
assert ov["slots"] == [10, 16] and ov["key_da"]
print("durchblick upload ok")
