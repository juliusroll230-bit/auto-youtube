"""Zeitplan: Einstellungen, Stimmen-Stücke, Lippen. Alles in Sekunden, 24 Bilder pro Sekunde."""
import json
import os
import wave
import numpy as np

FPS = 24
EINSTELLUNGEN = [("e01", 0.00, 3.20), ("e02", 3.20, 5.45), ("e03", 5.45, 7.10), ("e04", 7.10, 8.35), ("e05", 8.35, 10.25), ("e06", 10.25, 11.15), ("e07", 11.15, 12.50), ("e08", 12.50, 13.65), ("e09", 13.65, 14.85),
                 ("e10", 14.85, 16.35), ("e11", 16.35, 17.85), ("e12", 17.85, 21.20), ("e13", 21.20, 24.45), ("e14", 24.45, 25.45), ("e15a", 25.45, 26.60), ("e15b", 26.60, 28.00), ("e16", 28.00, 31.50), ("e17", 31.50, 34.30)]
ENDE = EINSTELLUNGEN[-1][2]
# Stimme, Quelle von, Quelle bis, Start im Film
STIMMEN = [("held", 0.03, 2.75, 0.15), ("held", 3.33, 5.50, 3.30), ("held", 7.08, 8.75, 5.50), ("bram", 0.50, 1.50, 7.28), ("kind", 0.04, 2.00, 8.35), ("held", 10.06, 10.68, 10.48), ("held", 12.02, 13.00, 12.55), ("held", 13.80, 14.80, 13.70),
           ("held", 15.54, 16.42, 14.98), ("held", 17.17, 18.10, 16.48), ("held", 18.86, 20.55, 17.95), ("bram", 2.98, 6.12, 21.28), ("held", 21.66, 22.05, 24.80), ("held", 23.14, 24.76, 25.55), ("held", 25.53, 26.98, 28.35), ("held", 27.49, 28.98, 29.95), ("bram", 7.41, 9.58, 31.60)]
_h = {}


def _huelle(name):
    if name not in _h and not os.path.exists(f"../ton/{name}.wav"):         # ohne Tondatei (am PC): fertige Mundkurven
        o, z = json.load(open("lippen.json"))[name]
        _h[name] = np.array(o), np.array(z)
    if name not in _h:
        w = wave.open(f"../ton/{name}.wav")
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
        n = int(sr * 0.045)
        k = int(len(x) / sr * 100)
        o, z = np.zeros(k), np.zeros(k)
        for i in range(k):
            a = x[max(0, int(i * sr / 100) - n // 2):int(i * sr / 100) + n // 2]
            if len(a) < 64:
                continue
            o[i] = np.sqrt((a * a).mean())
            f = np.abs(np.fft.rfft(a * np.hanning(len(a))))
            fr = np.fft.rfftfreq(len(a), 1 / sr)
            q = (fr > 250) & (fr < 4000)
            z[i] = (f[q] * fr[q]).sum() / (f[q].sum() + 1e-9)
        o /= np.percentile(o, 96)
        _h[name] = np.clip(o, 0, 1), np.clip((z - 700) / 1300, 0, 1)
    return _h[name]


def lippen(name, G):
    """Mundöffnung 0..1 und Breite 0..1 zur Filmzeit G."""
    for s, a, b, st in STIMMEN:
        if s == name and st <= G < st + b - a:
            o, z = _huelle(name)
            i = int((a + G - st) * 100)
            if i < len(o):
                v = o[max(0, i - 1):i + 2].mean()
                return (float(max(0, v - 0.06) ** 0.75), float(z[max(0, i - 3):i + 4].mean()))
    return 0.0, 0.5
