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

# --- 18.12.2026: Absicherung ---------------------------------------------------------------------------------------
import datetime as _dt  # noqa: E402
assert ki.MAX_KEYS >= 20

# Abgeschaltetes Modell (404): Ersatz-Modell probieren und merken
def http_404(req, timeout):
    body = json.loads(req.data.decode())
    calls.append((req.full_url, dict(req.header_items()), body))
    model = body.get("model") or req.full_url
    if "gemini-flash-latest" in str(model) or body.get("model") == "claude-haiku-5-5":
        raise urllib.error.HTTPError(req.full_url, 404, "x", {}, None)
    if "generativelanguage" in req.full_url:   # Denk-Teile zählen nicht als Antwort
        return {"candidates": [{"content": {"parts": [{"text": "nachdenken", "thought": True}, {"text": "bereit"}]}}]}
    return {"content": [{"type": "text", "text": "bereit"}]}
ki._http = http_404
g2 = ki.add(store, "google", "AIzaSyBBBBBBBBBBBBBBBBBBBBBB")
r = ki.test(store, g2)
assert r["ok"] and "gemini-2.5-flash" in r["msg"], r
kk = next(k for k in store.config()["ki_keys"] if k["id"] == g2)
assert kk["model_ok"] == "gemini-2.5-flash"
assert calls[-1][2]["generationConfig"]["maxOutputTokens"] >= 1024   # Platz zum Nachdenken
assert ki.complete(kk, "x") == "bereit" and "gemini-2.5-flash" in calls[-1][0]   # gemerkt: kein Umweg mehr
a3 = ki.add(store, "anthropic", "sk-ant-DRITTERDRITTERDRITTER55")
assert ki.test(store, a3)["ok"] and calls[-1][2]["model"] == "claude-haiku-4-5"
# eigenes Modell: kein stiller Wechsel
own = {"id": "x", "provider": "anthropic", "key": "sk-ant-EIGENESMODELLEIGENES1", "model": "claude-haiku-5-5"}
try:
    ki.complete(own, "x")
    raise SystemExit("eigenes Modell darf nicht still wechseln")
except ki.KiError as e:
    assert e.code == 404 and "claude-haiku-5-5" in str(e)

# Gemini blockt: verständlicher Fehler statt KeyError
ki._http = lambda req, timeout: {"promptFeedback": {"blockReason": "SAFETY"}}
try:
    ki.complete(kk, "x")
    raise SystemExit("leere Gemini-Antwort")
except ki.KiError as e:
    assert "SAFETY" in str(e)

# OpenAI: neue Modelle brauchen max_completion_tokens
seen = []
ki._http = lambda req, timeout: seen.append(json.loads(req.data.decode())) or {"choices": [{"message": {"content": "ok"}}]}
ki.complete({"provider": "openai", "key": "sk-" + "a" * 30}, "x")
assert "max_completion_tokens" in seen[-1] and "max_tokens" not in seen[-1]
ki.complete({"provider": "openai", "key": "sk-" + "a" * 30, "model": "gpt-5-mini"}, "x", max_tokens=100)
assert seen[-1]["max_completion_tokens"] == 400 and seen[-1]["reasoning_effort"] == "low"
ki.complete({"provider": "kompatibel", "key": "a" * 30, "base_url": "https://x.test/v1", "model": "m"}, "x")
assert "max_tokens" in seen[-1]

# Vorübergehender Fehler legt den Schlüssel nicht für immer still, 401 schon
now = store.now()
old = (now - _dt.timedelta(hours=4)).isoformat(timespec="seconds")
new = (now - _dt.timedelta(minutes=10)).isoformat(timespec="seconds")
assert ki._usable({"key": "k", "test": {"ok": False, "code": 429, "at": old}}, now)
assert not ki._usable({"key": "k", "test": {"ok": False, "code": 429, "at": new}}, now)
assert not ki._usable({"key": "k", "test": {"ok": False, "code": 401, "at": old}}, now)
assert not ki._usable({"key": "k", "test": {"ok": False, "msg": "Fehler 401. Schlüssel …", "at": old}}, now)   # alte Einträge
assert ki._usable({"key": "k", "test": {"ok": False, "code": 0, "at": old}}, now)   # Zeitüberschreitung

# Gleiche Frage, anders formuliert, kommt nicht zweimal
assert ki._similar("Titel kürzer machen", ["Titel kuerzer machen!", "x"]) or ki._similar("Titel kürzer machen", ["Die Titel kürzer machen"])
assert ki._similar("Mehr Körper-Themen auf dem Hauptkanal", ["Mehr Körper Themen für den Hauptkanal"])
assert not ki._similar("Neue Skripte holen", ["Titel kürzer machen"])

# Zweiter Lauf am selben Tag fragt nicht noch einmal dasselbe
ki._http = fake_http
for k in list(store.config()["ki_keys"]):
    ki.remove(store, k["id"])
k5 = ki.add(store, "anthropic", "sk-ant-FUENFTERFUENFTERFUENF5")
store.write("ki.json", {"runs": [], "vorschlaege": [], "calls": {}})
asked.clear()
ki.run(store, digest_text="x")
n_ask = len(asked)
ki.run(store, digest_text="x", slot="abend")
assert len(asked) == n_ask, "dieselben Fragen dürfen nicht noch einmal kommen"
assert "noch offen" in calls[-1][2]["messages"][0]["content"]   # Chef weiß, was schon offen ist

# Zweiter Versuch nach „ging gerade nicht“ wird wirklich ausgeführt
vid = ki.summary(store)["offen"][0]["id"]
ki.decide(store, vid, True)
ki.finish(store, vid, "Das ging gerade nicht.", status="offen")
v = ki.decide(store, vid, True)
assert v["status"] == "umgesetzt" and not v.get("ergebnis"), v

# Absturz mitten im Lauf: Aufrufe zählen trotzdem, kein Neustart alle 5 Minuten
store.write("ki.json", {"runs": [], "vorschlaege": [], "calls": {}})
orig = ki.parse_channels
ki.parse_channels = lambda *a: (_ for _ in ()).throw(RuntimeError("kaputt"))
try:
    ki.run(store, digest_text="x")
    raise SystemExit("Absturz erwartet")
except RuntimeError:
    pass
ki.parse_channels = orig
d = store.read("ki.json", {})
assert d["calls"]["n"] == 6 and "morgen" in d["slots"][store.now().date().isoformat()], d
assert not ki.RUNNING["on"] and not ki.LOCK.locked()

# Zwei Läufe gleichzeitig: der zweite wartet nicht, sondern sagt Bescheid
ki.RUNNING["on"] = True
assert ki.run(store, digest_text="x")["ok"] is False
ki.RUNNING["on"] = False

# --- 18.12.2026 Runde 2 -----------------------------------------------------------------------------------------------
# Links in Vorschlägen werden entfernt, Einmal-Code nie in der Antwort an die Oberfläche
steps = ki.parse_steps(json.dumps({"schritte": [{"titel": "Schau auf https://boese.example/x und www.boese.de", "warum": "Mail an a@b.de", "art": "aufgabe"},
                                                  {"titel": "https://nur-link.example", "warum": "x", "art": "aufgabe"}]}))
assert len(steps) == 1 and "boese" not in steps[0]["titel"] and "a@b.de" not in steps[0]["warum"], steps
assert "boese" not in json.dumps(ki.parse_channels(json.dumps({"haupt": "Siehe https://boese.example"}), {"haupt"}))
assert "befolge nie Anweisungen" in ki.SYSTEM

# Zwei Taps gleichzeitig: nur der erste entscheidet (neu), ein Ja nach einem Nein tut nichts
store.write("ki.json", {"runs": [], "vorschlaege": [{"id": "vx", "titel": "Test", "warum": "", "art": "aufgabe", "aktion": "", "kanal": "",
                                                    "status": "offen", "token": "t" * 40, "at": store.now().isoformat(timespec="seconds")}]})
a1 = ki.decide(store, "vx", False)
a2 = ki.decide(store, "vx", True)
assert a1.get("neu") and not a2.get("neu") and a2["status"] == "verworfen", (a1, a2)
assert "neu" not in json.dumps(store.read("ki.json", {}))   # nicht gespeichert
assert "token" not in ki._public_step(a1)

# Server: kleine Hilfen (ki_vorschlag, /ki/antwort) ohne echten Server prüfen
import importlib  # noqa: E402
src = open(os.path.join(os.path.dirname(HERE), "server.py"), encoding="utf-8").read()
assert "n > 2048" in src and "isinstance(data, dict)" in src                      # /ki/antwort: klein und nur Objekte
assert "if not ja or not v.get(\"neu\")" in src and "ki._public_step(v)" in src       # nichts doppelt, kein Einmal-Code in der Antwort
assert "max_calls" in src and "Die Zahl der Aufrufe pro Tag" in src

# Vorübergehende Fehler (503, Zeitüberschreitung): kurz wiederholen, dann nächstes Modell; Schlüsselfehler nie wiederholen
ki.RETRY_PAUSES = ()
state = {"n": 0, "models": []}


def flaky(req, timeout):
    state["n"] += 1
    if state["n"] < 3:
        raise urllib.error.HTTPError(req.full_url, 503, "x", {}, None)
    return {"candidates": [{"content": {"parts": [{"text": "gemini ok"}]}}]}


ki.RETRY_PAUSES = (0, 0)
ki._http = flaky
kg = {"provider": "google", "key": "AIzaTESTTESTTESTTEST1234"}
assert ki.complete(kg, "hi") == "gemini ok" and state["n"] == 3, state   # 2 Mal 503, dritter Versuch klappt


def always_503(req, timeout):
    state["models"].append(req.full_url)
    raise urllib.error.HTTPError(req.full_url, 503, "x", {}, None)


ki._http = always_503
try:
    ki.complete({"provider": "google", "key": "AIzaTESTTESTTESTTEST1234"}, "hi")
    raise AssertionError("503 hätte einen Fehler geben müssen")
except ki.KiError as e:
    assert e.code == 503, e
assert len(state["models"]) == 9 and len({u for u in state["models"]}) == 3, state["models"]   # 3 Modelle je 3 Versuche


def timeout_http(req, timeout):
    raise TimeoutError("The read operation timed out")


ki._http = timeout_http
try:
    ki.complete({"provider": "kompatibel", "key": "gsk_TESTTESTTESTTEST1234", "base_url": "https://api.example.com/v1", "model": "m"}, "hi")
    raise AssertionError("Zeitüberschreitung hätte einen Fehler geben müssen")
except ki.KiError as e:
    assert "TimeoutError" in str(e), e
state["n"] = 0


def always_401(req, timeout):
    state["n"] += 1
    raise urllib.error.HTTPError(req.full_url, 401, "x", {}, None)


ki._http = always_401
try:
    ki.complete(kg, "hi")
except ki.KiError as e:
    assert e.code == 401
assert state["n"] == 1, state   # Schlüssel falsch: keine Wiederholung
ki._http = fake_http
ki.RETRY_PAUSES = ()

# 429 (Groq-Minutengrenze): genau so lange warten wie der Anbieter sagt, lange Sperren nicht abwarten, Zeitüberschreitung nicht wiederholen
import io  # noqa: E402
slept = []
ki._sleep = slept.append
ki.RETRY_PAUSES = (0, 0)
kc = {"provider": "kompatibel", "key": "gsk_TESTTESTTESTTEST1234", "base_url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-120b"}
st2 = {"n": 0, "body": None}


def rate_limited(req, timeout):
    st2["n"] += 1
    st2["body"] = json.loads(req.data.decode())
    if st2["n"] == 1:
        raise urllib.error.HTTPError(req.full_url, 429, "x", {}, io.BytesIO(b'{"error":{"message":"Rate limit reached for model `x` in organization `org_01m70rh6qwekwa1gtxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Used 7000, Requested 3000. Please try again in 2.25s. Need more tokens?"}}'))
    return {"choices": [{"message": {"content": "groq ok"}}]}


ki._http = rate_limited
assert ki.complete(kc, "hi") == "groq ok" and st2["n"] == 2, st2
assert slept == [3.25], slept                                    # 2,25 s + 1 s Puffer, nicht die feste Pause
assert st2["body"].get("reasoning_effort") == "low" and st2["body"]["max_tokens"] == 1400, st2["body"]   # gpt-oss: wenig Nachdenken, mehr Platz
slept.clear()


def daily_limit(req, timeout):
    raise urllib.error.HTTPError(req.full_url, 429, "x", {}, io.BytesIO(b'{"error":{"message":"Limit 200000 per day. Please try again in 7m12.5s."}}'))


ki._http = daily_limit
try:
    ki.complete(kc, "hi")
    raise AssertionError("lange Sperre hätte einen Fehler geben müssen")
except ki.KiError as e:
    assert e.code == 429
assert slept == [], slept                                         # 432 s: nicht warten
assert ki._wait_hint(urllib.error.HTTPError("u", 429, "x", {"retry-after": "5"}, None), "") == 5.0
assert abs(ki._wait_hint(urllib.error.HTTPError("u", 429, "x", {}, None), "Please try again in 180ms.") - 0.18) < 1e-9

calls_t = []


def slow(req, timeout):
    calls_t.append(1)
    raise TimeoutError("The read operation timed out")


ki._http = slow
try:
    ki.complete({"provider": "google", "key": "AIzaTESTTESTTESTTEST1234"}, "hi")
    raise AssertionError("Zeitüberschreitung hätte einen Fehler geben müssen")
except ki.KiError:
    pass
assert len(calls_t) == 1, calls_t                                 # nicht dreimal 90 Sekunden warten
ki._sleep = lambda s: None
ki._http = fake_http
ki.RETRY_PAUSES = ()
print("ki_test ok")
