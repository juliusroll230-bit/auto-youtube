"""Schiefstadt baut der Server selbst (serverbau.py): Reihenfolge, Vorrat, Varianten der Gewinner, Fehler, Weg bis zum Upload (kein Rendern, kein Netz)."""
import json, os, sys, tempfile, time
os.environ["DATA_DIR"] = tempfile.mkdtemp()
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import store
store.init()
import durchblick_inbox as di, serverbau as sb
from ps1 import film

SK = tempfile.mkdtemp()
sb.DIR = SK


def skript(n, **extra):
    name = f"schief-{n:04d}-test"
    d = {"datei": name, "titel": f"Titel {n} 🎈", "beschreibung": "Was denkst du?", "tags": ["a"], "frage": "Und du?", "szenen": [{"text": "x"}], **extra}
    json.dump(d, open(os.path.join(SK, name + ".json"), "w", encoding="utf-8"))
    return name


for n in range(1, 9):
    skript(n)
open(os.path.join(SK, "schief-0099-kaputt.json"), "w").write("{kein json")
json.dump([1], open(os.path.join(SK, "schief-0098-liste.json"), "w"))
json.dump({"titel": "x"}, open(os.path.join(SK, "schief-0097-leer.json"), "w"))
json.dump({"titel": "x", "szenen": [1]}, open(os.path.join(SK, "andere-0001.json"), "w"))
assert sb.kanaele() == ["schief"] and [s["datei"][7:11] for s in sb.offen("schief")] == [f"{n:04d}" for n in range(1, 9)], "nur lesbare Skripte dieses Kanals"

gebaut = []


def attrappe(sk, ordner, tts=None, cfg=None):
    if sk["datei"] in kaputt:
        raise RuntimeError("Stimme weg, Schlüssel GEHEIM123")
    os.makedirs(ordner, exist_ok=True)
    p = os.path.join(ordner, sk["datei"] + ".mp4")
    open(p, "wb").write(b"MP4")
    gebaut.append(sk["datei"])
    return p


kaputt, film.baue, di.pruefen = set(), attrappe, lambda p: ""


def runde(now=None):
    dran = sb.naechstes(now)
    return dran and sb.baue(*dran, None, {"eleven_key": "GEHEIM123"})


# baut der Reihe nach bis 2 Tage Vorrat da sind (2 Sendezeiten am Tag, also 4 Videos), jedes auf seinem Platz
antw = [runde() for _ in range(4)]
assert all(a["ok"] and a["status"] == "geplant" for a in antw) and [g[7:11] for g in gebaut] == ["0001", "0002", "0003", "0004"], (antw, gebaut)
assert runde() is None and len({a["zeit"] for a in antw}) == 4 and {time.localtime(a["zeit"]).tm_hour for a in antw} == {15, 20}
meta = di.meta_of("schief-0001-test")
assert meta["kanal"] == "schief" and meta["frage"] == "Und du?" and meta["fuer_kinder"] is False and not os.path.exists(store.path("serverbau")), meta
assert sb.stand() == {"Schiefstadt": (False, 8, 2)}, "ohne verbundenen Kanal sendet er nicht, 4 Videos und 4 Skripte liegen bereit"
print("vorrat ok")

# Upload über denselben Weg wie die Videos vom PC, ohne verbundenen Kanal bleibt alles geplant
hoch = []
z = antw[0]["zeit"]
assert di.upload_due(lambda *a: hoch.append(a) or "v1", now=z + 60) == []
assert di.upload_due(lambda *a: hoch.append(a) or "v1", now=z + 60, zugang_da=lambda k: True) == ["schief-0001-test"] and hoch[0][0] == "schief"
spec = hoch[0][1]
assert spec["title"].startswith("Titel 1") and "http" not in spec["description"]
assert runde()["ok"] and gebaut[-1] == "schief-0005-test", "nach dem Upload wird nachgebaut"

# Gewinner: Varianten kommen zuerst, ohne Variante geht es normal weiter
di.mark("schief-0001-test", "hochgeladen", aufrufe=20_000, reif=9_000)
skript(20, variante_von="schief-0001-test")
assert [s["datei"][7:11] for s in sb.reihe("schief")] == ["0020", "0006", "0007", "0008"]
di.mark("schief-0002-test", "hochgeladen", video_id="v2", hochgeladen=z)
assert runde()["ok"] and gebaut[-1] == "schief-0020-test" and di.meta_of("schief-0020-test")["variante_von"] == "schief-0001-test"
print("gewinner zuerst ok")

# Fehler: Schlüssel nie im Text, das nächste Skript kommt dran, nach 3 Stunden noch ein Versuch, dann ist Schluss
kaputt.add("schief-0006-test")
di.mark("schief-0003-test", "hochgeladen", video_id="v3", hochgeladen=z)
r = runde()
assert r["ok"] is False and "GEHEIM" not in json.dumps(r) and "GEHEIM" not in json.dumps(store.read(sb.STATE_FILE, {}))
assert sb.naechstes()[1]["datei"] == "schief-0007-test" and sb.naechstes(time.time() + sb.PAUSE + 60)[1]["datei"] == "schief-0006-test"
assert sb.baue("schief", {"datei": "schief-0006-test", "titel": "x"}, None, {})["ok"] is False
assert "schief-0006-test" not in [s["datei"] for s in sb.offen("schief")]
# Pause: nichts bauen. Prüfung nicht bestanden: wartet auf Julius statt von selbst online zu gehen
di.set_einstellungen("schief", pause=True)
assert sb.naechstes() is None
di.set_einstellungen("schief", pause=False)
di.pruefen = lambda p: "Kein Ton im Video."
r = runde()
assert r["status"] == "wartet auf Freigabe" and r["hinweis"] == "Kein Ton im Video." and sb.vorrat("schief") == 4 and sb.naechstes() is None
# doppelt geht nie, und der PC darf diesen Kanal nicht beliefern
assert sb.baue("schief", {"datei": "schief-0001-test", "titel": "x"}, None, {})["ok"] is False
print("fehler ok")

# Umbau: „Wie wird das gebaut?“ wird Schiefstadt
store.save_config(xk={"gebaut": {"token": {"t": 7}}})
store.write("xkchannel_gebaut.json", {"id": "UC9", "title": "Wie wird das gebaut?"})
assert ("Schiefstadt", "Wie wird das gebaut?") in di.umwandeln() and store.config()["xk"]["schief"]["token"] == {"t": 7} and "gebaut" not in store.config()["xk"]
assert sb.stand()["Schiefstadt"][0] is True
print("serverbau_test ok")
