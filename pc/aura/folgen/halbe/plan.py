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
# (von, bis, Text, Farbe des *Schluesselworts*, Groesse)
U = [(.12, .80, "In dieser Stadt", "tuerkis"), (.82, 1.55, "darf mich *niemand*", "tuerkis"), (1.57, 3.05, "bitten, zu *teilen*", "tuerkis"), (3.28, 4.14, "Ich teile nämlich", "tuerkis"), (4.16, 4.95, "*immer ...*", "tuerkis"), (4.97, 5.45, "*alles.*", "tuerkis"),
     (5.48, 6.22, "Gestern hatte ich", "tuerkis"), (6.24, 7.10, "einen *Keks*", "gold"), (7.26, 8.33, "*Halbe-halbe?*", "koralle"), (8.40, 9.35, "*NEIN!*", "koralle"), (9.38, 10.25, "Nicht *fragen!*", "koralle"), (10.46, 11.15, "Na gut.", "tuerkis"),
     (12.53, 13.63, "Erst der *Tisch*", "gold"), (13.66, 14.80, "Dann die *Straße*", "gold"), (14.92, 16.25, "Dann das *Meer*", "gold"), (16.44, 17.80, "Dann der *Berg*", "gold"), (17.93, 19.05, "Und dann ...", "tuerkis"), (19.07, 20.70, "der *Rest*", "tuerkis"),
     (21.36, 22.45, "Äh ...", "koralle"), (22.60, 23.40, "kriege ich die", "koralle"), (23.42, 24.42, "*größere* Hälfte?", "koralle"), (24.72, 25.40, "*Nein.*", "tuerkis"), (25.53, 26.03, "Zum *Glück*", "tuerkis"), (26.05, 26.52, "geht das auch", "tuerkis"), (26.54, 27.65, "*rückwärts*", "tuerkis"),
     (28.33, 29.05, "Nur den *Mond*", "gold"), (29.07, 29.90, "hab ich *vergessen*", "gold"), (29.93, 30.70, "Darum gibt's", "gold"), (30.72, 31.48, "*Halbmond*", "gold"), (31.58, 32.70, "Und dein *Eis?*", "koralle"), (33.00, 33.90, "*Halbe-halbe?*", "koralle")]
# Einschlaege: (Zeit, Blitz, Farbrand, Stoss-Zoom)
SCHLAG = [(.36, .55, 1.0, .07), (11.60, .12, .4, .02), (12.66, .80, .9, .05), (13.80, .25, .7, .05), (14.90, .45, .9, .06), (16.60, .35, .9, .06), (19.07, .72, 1.6, .09), (20.23, .20, .5, .02), (26.27, .25, .5, .03), (27.22, .75, 1.2, .07), (33.60, .15, .5, .02)]
# Reiss-Zoom ueber den Schnitt: (Zeit, Bilder davor, Bilder danach, Staerke)
REISS = [(3.20, 2, 3, .10), (12.50, 2, 1, .12), (13.65, 2, 2, .14), (14.85, 2, 2, .14), (16.35, 2, 2, .14), (17.85, 3, 2, .16), (26.60, 2, 2, .14), (28.00, 2, 2, .10)]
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
