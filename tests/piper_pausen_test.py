"""Atempausen an Kommas in speak_piper (seit 08.12.2026): Teile werden verbunden, kurze Teile nicht zerhackt. Ohne Modell."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import make_short as ms

calls = []
class T:
    class config: sample_rate = 22050

def fake(tts, text, voice=None, length_scale=1.0):
    calls.append(text)
    return np.ones(2205, np.float32) * 0.1

ms._speak_piper_one = fake
x = ms.speak_piper(T, "Alle lachen ihn aus, denn ein glatter Ball fliegt weiter: Das stimmt nicht.", "klar", 1.0)
assert len(calls) == 3, calls
assert len(x) == 3 * 2205 + 2 * int(ms.CLAUSE_PAUSE * 22050)
calls.clear()
ms.speak_piper(T, "Ja, genau, so geht das hier nicht.", "klar", 1.0)   # kurze Teile bleiben zusammen
assert all(len(c.split()) >= 3 for c in calls), calls
calls.clear()
ms.speak_piper(T, "Ein Satz ohne Komma.", "klar", 1.0)
assert calls == ["Ein Satz ohne Komma."]
calls.clear()
ms.speak_piper(T, "Es sind 1,5 Meter hoch.", "klar", 1.0)   # Zahl mit Komma wird nicht geteilt
assert len(calls) == 1
assert "equalizer=f=110" in ms.AUDIO_FILTER
print("piper pausen ok")
