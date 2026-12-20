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
