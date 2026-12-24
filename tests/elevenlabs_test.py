"""ElevenLabs-Stimme (elevenlabs.py): ID erkennen, Anfrage bauen, Ton lesen, Rückfall auf Piper. Kein Netz."""
import io
import json
import time
import tempfile
import os
import sys
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np

import elevenlabs
import fishtts

VID = "21m00Tcm4TlvDq8ikWAM"
assert elevenlabs.voice_id(VID) == VID
assert elevenlabs.voice_id(f"https://elevenlabs.io/app/voice-library?voiceId=x  ") == ""
assert elevenlabs.voice_id(f"https://elevenlabs.io/app/voice-lab/share/{VID}") == VID
assert elevenlabs.voice_id("hallo welt") == ""

b = elevenlabs.body("Hallo", speed=2.0)
assert b["model_id"] == "eleven_flash_v2_5" and b["voice_settings"]["speed"] == 1.2 and b["language_code"] == "de"
assert elevenlabs.body("Es sind 3 Bälle.")["text"] == "Es sind drei Bälle." and elevenlabs.body("3 balls", 1, "en")["text"] == "three balls"
elevenlabs.MODEL = "eleven_multilingual_v2"      # dieses Modell nimmt keine Sprache an
assert "language_code" not in elevenlabs.body("Hallo")
elevenlabs.MODEL = "eleven_flash_v2_5"
assert elevenlabs.body("Hallo", speed=0.1)["voice_settings"]["speed"] == 0.7

# Ton: 0,1 s Stille, 0,5 s Sinus, 0,1 s Stille in 24 kHz -> 22,05 kHz, Stille gekürzt
t = np.arange(int(0.5 * 24000)) / 24000
x = np.concatenate([np.zeros(2400), 0.5 * np.sin(2 * np.pi * 220 * t), np.zeros(2400)])
pcm = (x * 32767).astype("<i2").tobytes()
y = elevenlabs.decode(pcm, 22050)
assert y.dtype == np.float32 and 0.5 < len(y) / 22050 < 0.65, len(y) / 22050

sent = {}


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_ok(req, timeout=0):
    sent["url"], sent["key"], sent["body"] = req.full_url, req.get_header("Xi-api-key"), json.loads(req.data)
    return Resp(pcm)


elevenlabs.urllib.request.urlopen = fake_ok
v = elevenlabs.Voice(None, "geheim", VID, "", "WARMvoice1234567890ab")
assert isinstance(v, fishtts.Voice) and v.name == "ElevenLabs"
out = v.say("Siehst du, so geht das.", "neugierig", "klar", 22050)
assert len(out) > 1000 and VID in sent["url"] and "pcm_24000" in sent["url"] and sent["key"] == "geheim"
v.say("Warm", "warm", None, 22050)
assert "WARMvoice1234567890ab" in sent["url"]


def fake_401(req, timeout=0):
    raise urllib.error.HTTPError(req.full_url, 401, "no", {}, None)


elevenlabs.urllib.request.urlopen = fake_401
try:
    elevenlabs.speak("x", "k", VID, 22050)
    raise SystemExit("Fehler erwartet")
except RuntimeError as e:
    assert "Schlüssel ungültig" in str(e)

# Leeres Guthaben meldet ElevenLabs auch mit 401: das soll nicht „Schlüssel ungültig“ heißen
elevenlabs.PAUSE, rufe = 0, []


def fehler(code, text=""):
    def f(req, timeout=0):
        rufe.append(1)
        raise urllib.error.HTTPError(req.full_url, code, "no", {}, io.BytesIO(text.encode()))
    return f


def grund(fn):
    rufe.clear()
    elevenlabs.urllib.request.urlopen = fn
    try:
        elevenlabs.speak("x", "k", VID, 22050)
    except RuntimeError as e:
        return str(e), type(e) is elevenlabs.Wartet, len(rufe)


def netz_weg(req, timeout=0):
    rufe.append(1)
    raise TimeoutError("zu langsam")


assert grund(fehler(401, '{"detail": {"status": "quota_exceeded"}}')) == ("ElevenLabs: Guthaben leer", True, 1)
assert grund(fehler(500))[1:] == (True, 2) and grund(netz_weg) == ("ElevenLabs: nicht erreichbar", True, 2)
assert grund(fehler(400))[1:] == (False, 1)       # am Text liegt es, warten hilft nicht

# Ein Satz wird gemerkt: der zweite Versuch eines Videos kostet nichts. Nach MERKEN_TAGE ist er weg.
with tempfile.TemporaryDirectory() as ordner:
    elevenlabs.MERKEN = os.path.join(ordner, "stimmen")
    zahl = []
    elevenlabs.urllib.request.urlopen = lambda req, timeout=0: zahl.append(1) or fake_ok(req)
    a, b2 = elevenlabs.speak("Hallo", "k", VID, 22050), elevenlabs.speak("Hallo", "k", VID, 22050)
    elevenlabs.speak("Hallo", "k", VID, 22050, speed=1.1)
    assert len(zahl) == 2 and np.array_equal(a, b2) and len(os.listdir(elevenlabs.MERKEN)) == 2
    elevenlabs.aufraeumen()
    assert len(os.listdir(elevenlabs.MERKEN)) == 2
    elevenlabs.aufraeumen(time.time() + (elevenlabs.MERKEN_TAGE + 1) * 86400)
    assert not os.listdir(elevenlabs.MERKEN)
    elevenlabs.MERKEN = None

# Hänger mitten im Satz: genau ein neuer, ruhigerer Versuch. Eine Pause an einem Satzzeichen ist keiner.
ton = (0.5 * np.sin(2 * np.pi * 220 * np.arange(12000) / 24000) * 32767).astype("<i2")
haenger, gut = np.concatenate([ton, np.zeros(15000, "<i2"), ton]).tobytes(), ton.tobytes()
assert elevenlabs.stockt(haenger, "Sie hängen ihn an die Eiche.") and not elevenlabs.stockt(gut, "Sie hängen ihn an die Eiche.")
assert not elevenlabs.stockt(haenger, "Dann, im Februar, steht er wieder da.")
bodies = []
def antwort(req, timeout=0):
    bodies.append(json.loads(req.data))
    return Resp(haenger if len(bodies) == 1 else gut)
elevenlabs.urllib.request.urlopen = antwort
assert len(elevenlabs.speak("Sie hängen ihn an die Eiche.", "k", VID, 24000)) < 16000
assert [b["voice_settings"]["stability"] for b in bodies] == [0.3, 0.5]

# make_short nimmt bei Fehler wieder Piper (gleicher Weg wie Fish Audio)
src = open(os.path.join(os.path.dirname(__file__), "..", "make_short.py"), encoding="utf-8").read()
assert ".say(" in src and "tts.name" in src
# Sätze, die eine Figur selbst sagt, spricht nie der Erzähler
import stimmen
for lang, vid in (("de", "marius"), ("de", "julian"), ("de", "leo"), ("de", "alma"), ("de", "basti"), ("de", "finn"), ("de", "enniah"), ("en", "liam"), ("en", "marcus"), ("en", "hope")):
    f = stimmen.figuren(stimmen.by_id(vid)["voice_id"], lang)
    assert len({f["held"], f["zweite"], stimmen.by_id(vid)["voice_id"]}) == 3, (vid, f)
v = object.__new__(elevenlabs.Voice)
v.voice = v.dark_voice = v.warm_voice = "erz"
v.figuren = {"held": "h", "zweite": "z"}
assert v.als(None) is v and v.als("zweite").pick("warm") == "z" and v.pick("warm") == "erz"
print("elevenlabs ok")
