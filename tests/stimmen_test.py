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
print("ok")
