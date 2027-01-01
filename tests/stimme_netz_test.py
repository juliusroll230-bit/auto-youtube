"""War ElevenLabs „nicht erreichbar“, geht die Störung von selbst weg, sobald das Netz wieder da ist."""
import os, sys, tempfile, time, urllib.error
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import store, stimmen, guthaben

def frage(fehler=None):
    def f(key):
        if fehler:
            raise fehler
        return {}
    guthaben._fragen = f
    guthaben._probe = 0

def alt(grund):
    store.write(stimmen.AUSFALL, {"grund": grund, "zeit": time.time() - 600})

alt("ElevenLabs: nicht erreichbar")
frage(OSError("kein Netz"))
assert not guthaben.netz_zurueck("x") and stimmen.ausgefallen(86400)
frage(urllib.error.HTTPError("u", 503, "x", {}, None))
assert not guthaben.netz_zurueck("x") and stimmen.ausgefallen(86400)
frage(urllib.error.HTTPError("u", 401, "x", {}, None))       # Antwort kommt an: Netz geht
assert guthaben.netz_zurueck("x") and not stimmen.ausgefallen(86400)
alt("ElevenLabs: Guthaben leer")                              # andere Gründe bleiben stehen
frage()
assert not guthaben.netz_zurueck("x") and stimmen.ausgefallen(86400)
stimmen.ausfall("ElevenLabs: nicht erreichbar")               # gerade erst passiert: noch warten
assert not guthaben.netz_zurueck("x")
alt("ElevenLabs: nicht erreichbar")
assert not guthaben.netz_zurueck("")
assert guthaben.netz_zurueck("x")
print("OK")
