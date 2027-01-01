"""Enniah spricht mit Gefühl (v3), solange das Guthaben reicht. Kein Netz."""
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import elevenlabs
import guthaben
import store

ENNIAH, RATE = "WHaUUVTDq47Yqc9aDbkH", 24000
ton = lambda s: (np.full(int(s * RATE), 8000, dtype="<i2")).tobytes()
stille = lambda s: bytes(int(s * RATE) * 2)
gesendet, fehler = [], []


def holen(b, key, voice, timeout):
    gesendet.append(b)
    if b["model_id"] in fehler:
        raise elevenlabs.Wartet("ElevenLabs: Tarif reicht nicht")
    return ton(0.5) + stille(0.9) + ton(0.5)


elevenlabs._holen = holen
elevenlabs.stockt = lambda data, text: False
sag = lambda text, voice=ENNIAH, language="de": elevenlabs.speak(text, "k", voice, RATE, language=language)

# ohne Erlaubnis (kein Guthaben-Stand) spricht Flash, ohne Wort in Klammern
x = sag("Wer war das?")
assert gesendet[-1]["model_id"] == elevenlabs.MODEL and "[" not in gesendet[-1]["text"]

elevenlabs.DARF_GEFUEHL = lambda: True
x = sag("Wer war das?")
assert gesendet[-1]["model_id"] == "eleven_v3" and gesendet[-1]["text"].startswith("[curious] ")
assert gesendet[-1]["voice_settings"] == {"stability": 0.5}
assert 1.3 < len(x) / RATE < 1.5, "die lange Pause ist gekürzt"
assert sag("Lauf!") is not None and gesendet[-1]["text"].startswith("[excited] ")
sag("Er ging.")
assert gesendet[-1]["text"] == "Er ging."
sag("Wer war das?", voice="anderestimme00000000")
assert gesendet[-1]["model_id"] == elevenlabs.MODEL
sag("Who was it?", language="en")
assert gesendet[-1]["model_id"] == elevenlabs.MODEL

fehler.append("eleven_v3")        # v3 geht nicht: Flash, das Video wartet nicht
assert len(sag("Und jetzt?")) and gesendet[-1]["model_id"] == elevenlabs.MODEL

# Guthaben: ohne Messung nein, mit viel Rest ja, mit knappem Rest nein
jetzt = 2_000_000_000
assert guthaben.gefuehl_drin(jetzt) is False
def stand(weg):
    store.write(guthaben.DATEI, {"zeit": jetzt, "weg": weg, "grenze": 131000, "neu_am": jetzt + 18 * 86400,
                                 "punkte": [[jetzt - 2 * 86400, 0], [jetzt, 7000]]})
stand(48000)
assert guthaben.gefuehl_drin(jetzt) is True        # 83.000 Rest, 63.000 gebraucht, mit Puffer 75.600
stand(60000)
assert guthaben.gefuehl_drin(jetzt) is False
print("stimme_gefuehl_test: alles ok")
