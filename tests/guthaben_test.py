"""ElevenLabs-Guthaben (guthaben.py): lesen, Tempo, reicht es, Warnung. Kein Netz, kein echter Schlüssel."""
import io
import json
import os
import sys
import tempfile
import urllib.error

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import store

store.DATA = os.environ["DATA_DIR"]
import ablauf
import guthaben
import push

TAG = 86400
START = 1_798_000_000
NEU = START + 20 * TAG
antwort = {}
gefragt = []


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake(req, timeout=0):
    gefragt.append((req.full_url, req.get_header("Xi-api-key"), req.data))
    if isinstance(antwort["was"], Exception):
        raise antwort["was"]
    return Resp(json.dumps(antwort["was"]).encode())


guthaben.urllib.request.urlopen = fake
meldungen = []
push.alert = lambda key, text, tag="": meldungen.append((key, text))
store.config = lambda: {"eleven_key": "geheim-123"}


def lies(tag, weg, grenze=131000, neu=NEU):
    antwort["was"] = {"character_count": weg, "character_limit": grenze, "next_character_count_reset_unix": neu, "tier": "creator"}
    guthaben.pruefen(START + tag * TAG)
    return guthaben.stand()


assert guthaben.stand() == {} and guthaben.faellig(START)
s = lies(0, 80000)
assert gefragt[0][0].startswith("https://api.elevenlabs.io/") and gefragt[0][2] is None, "nur lesen, nichts schicken"
assert s["rest"] == 51000 and s["prozent"] == 39 and "51.000 von 131.000" in s["text"] and "Nach einem Tag" in s["text"] and not guthaben.knapp(s)
assert not guthaben.faellig(START + 3600) and guthaben.faellig(START + 7 * 3600)

# 2.000 am Tag: 51.000 reichen für die 20 Tage bis zum neuen Guthaben
s = lies(2, 84000)
assert s["reicht"] and s["je_tag"] == 2000 and s["text"].endswith("das reicht.") and not guthaben.knapp(s) and not meldungen

# Plötzlich 10.000 am Tag: reicht nicht mehr. Gewarnt wird erst ab drei Tagen Messung, und nur einmal
s = lies(2.5, 100000)
assert s["reicht"] is False and guthaben.knapp(s) and "leer" in s["text"] and not meldungen
s = lies(4, 110000)
assert len(meldungen) == 1 and meldungen[0][0] == f"guthaben:tempo:{NEU}" and "spricht die eingebaute Stimme" in meldungen[0][1]

# Unter 15 % eigene Meldung, kurz vor dem neuen Guthaben keine mehr
lies(5, 120000)
assert meldungen[-1][0] == f"guthaben:leer:{NEU}"
n = len(meldungen)
lies(19, 130500)
assert len(meldungen) == n

# Neuer Monat: der Zähler fängt bei 0 an, das Tempo bleibt richtig (nicht negativ)
s = lies(20.5, 3000, neu=NEU + 30 * TAG)
assert s["rest"] == 128000 and s["je_tag"] == 2000, s

# Kein Netz: der letzte Stand bleibt. Recht fehlt: klarer Satz, was zu tun ist. Der Schlüssel taucht nirgends auf
antwort["was"] = OSError("weg")
guthaben.pruefen(START + 21 * TAG)
assert guthaben.stand()["rest"] == 128000 and not guthaben.faellig(START + 21 * TAG + 60)
antwort["was"] = urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(b'{"detail":{"status":"missing_permissions"}}'))
guthaben.pruefen(START + 22 * TAG)
s = guthaben.stand()
assert "User" in s["text"] and "Read" in s["text"] and "rest" not in s
s = lies(23, 9000, neu=NEU + 30 * TAG)
assert "fehler" not in s and s["rest"] == 122000, "sobald das Recht da ist, geht es weiter"
assert "geheim" not in open(store.path("guthaben.json")).read() + json.dumps(meldungen) + json.dumps(s)

# Baukasten: Prozent am Modul, orange, wenn es nicht reicht
el = ablauf.stimmen_lane({"eleven": {"has_key": True, "guthaben": s}}, None)["nodes"][0]
assert "93 % übrig" in json.dumps(el, ensure_ascii=False) and "122.000" in json.dumps(el, ensure_ascii=False)
el = ablauf.stimmen_lane({"eleven": {"has_key": True, "guthaben": {**s, "reicht": False}}}, None)["nodes"][0]
assert "warn" in el.values()
assert "Schlüssel da" in json.dumps(ablauf.stimmen_lane({"eleven": {"has_key": True}}, None)["nodes"][0], ensure_ascii=False)

guthaben.vergessen()
assert guthaben.stand() == {} and guthaben.faellig(START)
print("guthaben ok")
