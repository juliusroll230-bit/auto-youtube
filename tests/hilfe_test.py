"""Knopf „Beheben“ und „Neuer Kanal“ (hilfe.py + server.beheben/kanalwunsch). Ohne Netz: push über _send_impl."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import hilfe  # noqa: E402
import push  # noqa: E402
import server  # noqa: E402
import store  # noqa: E402

store.init()
sent = []
push._send_impl = sent.append

ablauf = {"lanes": [
    {"id": "haupt", "name": "Hauptkanal", "nodes": [
        {"id": "skript", "name": "Skripte", "status": "err", "info": "Keine Skripte mehr. token=abc123", "agent": "autor"},
        {"id": "render", "name": "Rendern", "status": "warn", "info": "Noch nichts vorgerendert.", "agent": "studio"},
        {"id": "kanal", "name": "Hauptkanal", "status": "ok", "info": "", "agent": None}]},
    {"id": "en", "name": "Englisch", "nodes": [
        {"id": "kanal", "name": "EN-Kanal", "status": "err", "info": "Abgelaufen", "agent": None}]}]}

# 1. Suche: ohne Station die schlechteste, unbekannte Bahn = nichts
lane, node = hilfe.find(ablauf, "haupt")
assert node["id"] == "skript", node
assert hilfe.find(ablauf, "gibtsnicht") == (None, None)
assert hilfe.find(ablauf, "haupt", "render")[1]["id"] == "render"

# 2. Verbindung fehlt -> neu verbinden statt Nachricht
assert hilfe.needs_connect(*hilfe.find(ablauf, "en", "kanal"))
assert not hilfe.needs_connect(*hilfe.find(ablauf, "haupt", "kanal")), "verbundener Kanal braucht nichts"

# 3. Sicherer Schritt nur für ungefährliche Agenten (nie Upload)
assert hilfe.safe_step({"agent": "autor"}) == "autor"
assert hilfe.safe_step({"agent": "publisher"}) is None
assert hilfe.safe_step({"agent": "studio"}) is None

# 4. Prompt und Nachricht ohne Zugangsdaten, eigene Fehlermeldungen zählen nicht
errs = hilfe.recent_errors([{"level": "error", "text": "Upload fehlgeschlagen"}, {"level": "info", "text": "ok"},
                            {"level": "warn", "text": "Beheben-Nachricht ging nicht raus: 403"}])
assert errs == ["Upload fehlgeschlagen"], errs
p = hilfe.prompt(lane, node, errs)
assert "abc123" not in p and "Skripte" in p and "Hauptkanal" in p, p
m = hilfe.message(lane, node, "Ich hole die neuen Skripte noch einmal.", errs)
assert "#beheben" in m and "abc123" not in m, m

# 5. Server: Station nicht bekannt -> 404, Verbindung -> connect, sonst Nachricht (force, auch wenn Push aus)
server.LAST["ablauf"] = ablauf
code, r = server.beheben("haupt", "nix")
assert code == 200 and r["prompt"], r  # unbekannte Station: schlechteste der Bahn
code, r = server.beheben("weg", "")
assert code == 404, r
code, r = server.beheben("en", "kanal")
assert r.get("connect") == "en", r
store.save_config(ntfy_topic="test-thema-abcdefghij", ntfy_on=False)
code, r = server.beheben("haupt", "render")
assert code == 200 and r["sent"] is True and r["did"] == "", r
assert sent and sent[-1]["topic"] == "test-thema-abcdefghij" and "Rendern" in sent[-1]["message"], sent
assert (store.read("hilfe.json", []) or [])[-1]["node"] == "render"

# 6. Neuer Kanal: Name Pflicht, sonst Nachricht + Prompt
code, r = server.kanalwunsch("", "x")
assert code == 400
code, r = server.kanalwunsch("Garten-Wissen", "Gartentipps auf Deutsch")
assert code == 200 and r["sent"] and "Garten-Wissen" in r["prompt"], r
assert "#neuerkanal" in sent[-1]["message"]
print("hilfe_test ok")
