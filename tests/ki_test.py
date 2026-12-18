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
        return {"content": [{"type": "text", "text": "- ok " + (body["messages"][0]["content"][:20])}]}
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

# Team läuft: 4 Agenten + Chef, nur Berichte
n = len(calls)
out = ki.run(store, digest_text="- vor 1 T | Short | Test | 12 | Aufrufe 500 | Titel")
assert out["ok"] and len(out["results"]) == 5 and all(x["ok"] for x in out["results"]), out
assert len(calls) - n == 5
data = store.read("ki.json", {})
assert data["runs"][0]["results"][-1]["agent"] == "chef" and data["last_day"] == store.now().date().isoformat()
assert FAKE not in json.dumps(data)

# Chef bekommt die Berichte der anderen
assert "Berichte des Teams" in calls[-1][2]["messages"][0]["content"]

# Täglich nur einmal
n = len(calls)
store.save_config(ki_hour=0)
assert ki.tick(store) is False and len(calls) == n   # heute schon gelaufen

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
print("ki_test ok")
