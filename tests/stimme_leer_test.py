"""Guthaben leer: die eingebaute Stimme spricht. Andere Fehler: das Video wartet. Kein Netz."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import elevenlabs
import pc_stimme
import stimmen

cfg = {"eleven_key": "k"}
kanal = next(k for k in stimmen.PC if stimmen.plugged(cfg, k))
anfrage = {"kanal": kanal, "stimme": "klar", "saetze": [{"text": "Hallo."}]}
pc_stimme._piper = lambda a, t: "piper"


def geht_nicht(grund):
    def f(*a):
        raise elevenlabs.Wartet(grund)
    return f


assert stimmen.nur_eleven(cfg, kanal)
pc_stimme._eleven = geht_nicht("ElevenLabs: nicht erreichbar")
try:
    pc_stimme.sprechen(anfrage, None, cfg)
    raise AssertionError("hätte warten müssen")
except elevenlabs.Wartet:
    pass
pc_stimme._eleven = geht_nicht("ElevenLabs: zu viele Anfragen oder Guthaben leer")
try:
    pc_stimme.sprechen(anfrage, None, cfg)
    raise AssertionError("nur kurz zu viele Anfragen: warten")
except elevenlabs.Wartet:
    pass
pc_stimme._eleven = geht_nicht("ElevenLabs: Guthaben leer")
assert pc_stimme.sprechen(anfrage, None, cfg) == "piper"
assert stimmen.leer() and not stimmen.nur_eleven(cfg, kanal)
pc_stimme._eleven = geht_nicht("darf nicht mehr gefragt werden")
assert pc_stimme.sprechen(anfrage, None, cfg) == "piper"
stimmen.ausfall("")
assert stimmen.nur_eleven(cfg, kanal)
print("stimme_leer_test: alles ok")
