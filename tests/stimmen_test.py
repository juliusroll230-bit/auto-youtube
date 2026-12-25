"""Stimmen-Reihe: Zuordnung je Kanal und Lernen (19.12.2026)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import stimmen

ids = {v["id"]: v for v in stimmen.register()}
for (chan, role), lst in stimmen.TEST.items():
    assert lst and all(i in ids for i in lst), (chan, role)
    assert all(ids[i]["lang"] == stimmen.LANG[chan] for i in lst), (chan, role, "Sprache")
assert all(len(v["voice_id"]) == 20 for v in ids.values())
assert stimmen.role({"niche": "Erzählung"}) == "geschichten" and stimmen.role({"niche": "Fakten"}) == "erklaerung"
assert stimmen.plugged({}, "haupt") and stimmen.plugged({"stimmen_ziele": ["en"]}, "en")
assert not stimmen.plugged({"stimmen_ziele": ["en"]}, "haupt")
# erst jede Stimme einmal, dann nach Aufrufen
spec = {"niche": "Fakten"}
seen = {stimmen.choose("haupt", spec, {}, n)["name"] for n in range(2)}
assert seen <= {"Basti Boom", "Finn"}, seen
sc = {"stimme_el": {"Basti Boom": {"videos": 9, "mu": 2.0, "sd": 0.05, "score": 2.0},
                    "Finn": {"videos": 9, "mu": -1.0, "sd": 0.05, "score": 0.3}}}
assert all(stimmen.choose("haupt", spec, sc, n)["name"] == "Basti Boom" for n in range(20))
assert stimmen.choose("en", {"niche": "Erzählung"}, {}, 0)["name"] in ("Hope", "Marcus")
# fröhliche Stimmen überall (Julius 24.12.2026): die ruhigen von früher erzählen nirgends mehr, sie sprechen nur noch Figuren
ruhig = {"marius", "leo", "alma", "alan", "george", "liam", "alice"}
assert not ruhig & (set(stimmen.PC.values()) | {i for lst in stimmen.TEST.values() for i in lst})
# Stimmen-Test auf einem neuen Kanal: ohne zweite Stimme keiner, sonst abwechselnd, nach je JE_STIMME Videos meist die bessere
assert all(len(v) < 2 or len({stimmen.by_id(i)["lang"] for i in v}) == 1 for v in stimmen.PC_TEST.values()) and all(v[0] == stimmen.PC[k] for k, v in stimmen.PC_TEST.items())
fest, stimmen.PC_TEST = stimmen.PC_TEST, {"schief": ["julian"]}
assert stimmen.erzaehler("schief", ["julian"] * 3) is None and stimmen.erzaehler("reich") is None
stimmen.PC_TEST, bisher = {"schief": ["julian", "finn"]}, []
for _ in range(2 * stimmen.JE_STIMME):
    bisher.append(stimmen.erzaehler("schief", bisher, {"Finn": {"videos": 9, "mu": 5.0, "sd": .01}}))
assert bisher == ["julian", "finn"] * stimmen.JE_STIMME, bisher
w = {"Finn": {"videos": 9, "mu": 1.0, "sd": .05, "score": 1}, "Julian": {"videos": 9, "mu": -1.0, "sd": .05, "score": 1}}
assert {stimmen.erzaehler("schief", bisher, w, n) for n in range(20)} == {"finn"}
stimmen.PC_TEST = {"schief": ["julian", "gibt-es-nicht"]}
assert stimmen.erzaehler("schief") is None, "unbekannte Stimme: kein Test, kein Fehler"
stimmen.PC_TEST = fest
print("ok")
