"""Stimme mit Energie und Betonung (seit 12.12.2026): Schlüsselwörter lauter, Sprechbogen, Filter. Ohne Modell."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import make_short as ms

R = 22050
x = np.ones(R * 2, np.float32) * 0.1
y = ms.emphasize(x, "Der Ball fliegt *weiter* als alle anderen", R)
assert len(y) == len(x) and y.max() > 0.1 * 1.3 and y[:200].max() == np.float32(0.1) and abs(y[-200:] - 0.1).max() < 1e-6
assert ms.emphasize(x, "Kein Schlüsselwort hier", R) is x          # ohne Sternchen unverändert
assert np.all(y >= 0.1 - 1e-6)
assert ms.arc_factor(0, 6) == ms.ARC_START and ms.arc_factor(4, 6) == ms.ARC_PAYOFF and ms.arc_factor(2, 6) == 1.0
assert ms.arc_factor(0, 2) == ms.ARC_START and ms.arc_factor(1, 2) == 1.0   # kurze Skripte: nur Einstieg
assert ms.SPEED < 0.88 and "equalizer=f=2800" in ms.AUDIO_FILTER and "equalizer=f=110" in ms.AUDIO_FILTER
print("stimme energie ok")
