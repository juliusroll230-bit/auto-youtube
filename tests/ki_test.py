"""KI-Team: Schlüssel speichern, nie ausgeben, testen, Team laufen lassen. Läuft ohne Netz (HTTP ersetzt)."""
import json
import os
import sys
import tempfile
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import ki  # noqa: E402
import store  # noqa: E402

store.init()
FAKE = "sk-ant-TESTTESTTESTTESTTEST1234"
calls = []


def fake_http(req, timeout):
    body = json.loads(req.data.decode())
    calls.append((req.full_url, dict(req.header_items()), body))
    if "FEHLER" in req.get_header("X-api-key", ""):
        raise urllib.error.HTTPError(req.full_url, 401, "x", {}, None)
    if "api.anthropic.com" in req.full_url:
        msg = body["messages"][0]["content"]
        if "Du bist der Chef" in msg:
            txt = json.dumps({"schritte": [
                {"titel": "Neue Skripte holen", "warum": "Der Vorrat ist leer.", "art": "aktion", "aktion": "autor", "kanal": "haupt"},
                {"titel": "Titel kürzer machen", "warum": "Kurze Titel laufen besser.", "art": "aufgabe", "aktion": "", "kanal": "haupt"},
                {"titel": "Gefährlich", "warum": "x", "art": "aktion", "aktion": "hochladen", "kanal": "nix"}]})
            return {"content": [{"type": "text", "text": "Hier der Plan: " + txt + " Ende."}]}
        if "Antworte NUR als JSON-Objekt" in msg:
            return {"content": [{"type": "text", "text": json.dumps({"haupt": "Mehr Körper-Themen.", "unbekannt": "x"})}]}
        return {"content": [{"type": "text", "text": "- ok " + msg[:20]}]}
    if "generativelanguage" in req.full_url:
        return {"candidates": [{"content": {"parts": [{"text": "gemini ok"}]}}]}
    return {"choices": [{"message": {"content": "openai ok"}}]}


ki._http = fake_http

# Schlüssel prüfen
for bad in ("kurz", "mit leer zeichen mit leer zeichen"):
    try:
        ki.add(store, "anthropic", bad)
        raise SystemExit("hätte abgelehnt werden müssen")
    except ValueError:
        pass
try:
    ki.add(store, "kompatibel", FAKE + "x", base_url="http://unsicher", model="m")
    raise SystemExit("http muss abgelehnt werden")
except ValueError:
    pass
assert ki.guess_provider(FAKE) == "anthropic" and ki.guess_provider("AIzaSyAAAAAAAAAAAAAAAAAA") == "google" and ki.guess_provider("sk-abc") == "openai"

kid = ki.add(store, "", FAKE, label="Haupt")
try:
    ki.add(store, "", FAKE)
    raise SystemExit("Doppelter Schlüssel")
except ValueError:
    pass
res = ki.test(store, kid)
assert res["ok"], res
assert calls[-1][1].get("X-api-key") == FAKE

# Oberfläche bekommt nie den Schlüssel
summ = json.dumps(ki.summary(store))
assert FAKE not in summ and "TESTTESTTEST" not in summ and '"tail": "1234"' in summ

# Fehlerfall: Schlüssel steht nicht im Fehlertext
bad = ki.add(store, "anthropic", "sk-ant-FEHLERFEHLERFEHLERFEHLER99")
r = ki.test(store, bad)
assert not r["ok"] and "FEHLERFEHLER" not in r["msg"] and "Schlüssel wird nicht angenommen" in r["msg"], r
assert len(ki.active_keys(store.config())) == 1   # der kaputte zählt nicht

# Team läuft: 5 Agenten + Chef, nur Berichte und Vorschläge
n = len(calls)
did = []
ki.EXECUTOR = lambda a, cfg: did.append(a) or "Ich hole die neuen Skripte noch einmal."
out = ki.run(store, digest_text="- vor 1 T | Short | Test | 12 | Aufrufe 500 | Titel")
assert out["ok"] and len(out["results"]) == 6 and all(x["ok"] for x in out["results"]), out
assert len(calls) - n == 6
assert not did   # ohne Schalter wird nichts von selbst getan
sm = ki.summary(store)
assert len(sm["offen"]) == 3 and sm["kanaele"] == {"haupt": "Mehr Körper-Themen."}, sm
assert sm["offen"][2]["art"] == "aufgabe" and sm["offen"][2]["aktion"] == "" and sm["offen"][2]["kanal"] == ""   # unbekannte Aktion wird Aufgabe
assert sm["calls"]["heute"] == 6
data = store.read("ki.json", {})
assert data["runs"][0]["results"][-1]["agent"] == "chef" and data["last_day"] == store.now().date().isoformat()
assert FAKE not in json.dumps(data)

# Chef bekommt die Berichte der anderen
assert "Berichte des Teams" in calls[-1][2]["messages"][0]["content"]

# Ja / Nein: Ja merkt sich, Nein ebenso, doppelt geht nicht
v1, v2 = sm["offen"][0], sm["offen"][1]
r1 = ki.decide(store, v1["id"], True)
assert r1["status"] == "umgesetzt"
ki.finish(store, v1["id"], "Ich hole die neuen Skripte noch einmal.")
r2 = ki.decide(store, v2["id"], False)
assert r2["status"] == "verworfen"
assert ki.decide(store, v1["id"], False)["status"] == "umgesetzt"   # schon entschieden
try:
    ki.decide(store, "gibtsnicht", True)
    raise SystemExit("unbekannter Vorschlag")
except ValueError:
    pass
assert "Julius hat zuletzt übernommen: Neue Skripte holen" in ki._learn_text(store.read("ki.json", {}))
assert "Claude" in ki.task_prompt(v2) or "Repo" in ki.task_prompt(v2)

# Sichere Schritte auf Wunsch gleich tun
store.save_config(ki_auto_sicher=True)
ki.RUNNING.update(on=False, step="")
store.write("ki.json", dict(store.read("ki.json", {}), vorschlaege=[]))
ki.run(store, digest_text="x")
assert did == ["autor"], did
assert any(v["status"] == "umgesetzt" and "automatisch" in v.get("ergebnis", "") for v in ki.summary(store)["erledigt"])
store.save_config(ki_auto_sicher=False)

# Tageslimit
store.save_config(ki_max_calls=7)
n = len(calls)
out = ki.run(store, digest_text="x", slot="abend")
assert len(calls) - n <= 1, len(calls) - n   # heute schon 12 gebraucht? Limit 7 gilt
store.save_config(ki_max_calls=12)

# Abend-Lauf: nur Analyst und Chef, zählt als eigener Slot
data0 = store.read("ki.json", {})
store.write("ki.json", dict(data0, calls={"day": "2000-01-01", "n": 0}))
n = len(calls)
out = ki.run(store, digest_text="x", slot="abend")
assert [r["agent"] for r in out["results"]] == ["analyst", "chef"] and len(calls) - n == 2
assert "abend" in store.read("ki.json", {})["slots"][store.now().date().isoformat()]

# Täglich nur einmal
n = len(calls)
store.save_config(ki_hour=0, ki_hour2=0)
assert ki.tick(store) is False and len(calls) == n   # heute schon gelaufen (morgen und abend)

# Ohne Schlüssel kein Lauf, Pausieren
ki.remove(store, kid)
assert ki.run(store)["ok"] is False
# Google und kompatibel
g = ki.add(store, "google", "AIzaSyAAAAAAAAAAAAAAAAAAAAAA")
assert ki.test(store, g)["ok"] and "x-goog-api-key" in {k.lower() for k in calls[-1][1]}
o = ki.add(store, "kompatibel", "abcdefghijklmnopqrstuvwxyz", base_url="https://api.beispiel.test/v1", model="m1")
assert ki.test(store, o)["ok"] and calls[-1][0] == "https://api.beispiel.test/v1/chat/completions"
ki.set_on(store, o, False)
assert o not in [k["id"] for k in ki.active_keys(store.config())]

# Frage per ntfy: jeder neue Vorschlag einmal, Einmal-Code nie in der Oberfläche
asked = []
ki.ASK = lambda v, cfg: asked.append(v)
k2 = ki.add(store, "anthropic", "sk-ant-ZWEITERZWEITERZWEITER77")
store.write("ki.json", dict(store.read("ki.json", {}), vorschlaege=[], calls={}))
ki.run(store, digest_text="x")
assert len(asked) == 3 and all(len(v["token"]) >= 32 for v in asked), asked
assert "token" not in json.dumps(ki.summary(store))
assert ki.by_token(store, asked[0]["token"]) == asked[0]["id"]
assert ki.by_token(store, "falsch" * 8) is None and ki.by_token(store, "") is None
ki.decide(store, asked[0]["id"], False)
assert ki.by_token(store, asked[0]["token"]) is None   # beantwortet: Knopf geht nicht mehr
print("ki_test ok")
