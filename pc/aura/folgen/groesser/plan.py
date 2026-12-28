"""Zeitplan: Einstellungen, Stimmen-Stücke, Lippen. Alles in Sekunden, 24 Bilder pro Sekunde."""
import json
import os
import wave
import numpy as np

FPS = 24
_S = [("c01", 3.05), ("c02", 4.75), ("c03", 7.20), ("c04", 9.70), ("c05", 11.80), ("c06", 14.35), ("c07", 16.45), ("c08", 17.60), ("c09", 19.75), ("c10", 21.55), ("c11", 23.45), ("c12", 25.25), ("c13", 28.35), ("c14", 30.35), ("c15", 32.70), ("c16", 33.85), ("c17", 36.05)]
EINSTELLUNGEN = [(n, a, b) for (n, b), a in zip(_S, [0.0] + [b for _, b in _S])]
ENDE = _S[-1][1]
# Stimme, Quelle von, Quelle bis, Start im Film
STIMMEN = [("held", 0.03, 2.98, 0.05), ("held", 3.70, 5.05, 3.22), ("held", 5.88, 8.12, 4.92), ("held", 8.30, 9.10, 8.50), ("bram", 0.04, 2.45, 11.92), ("lola", 0.10, 1.92, 14.52), ("held", 9.55, 10.55, 16.55), ("held", 10.69, 12.25, 17.70),
           ("held", 12.48, 13.35, 21.62), ("bram", 3.08, 3.62, 22.82), ("held", 13.67, 14.70, 23.52), ("held", 14.90, 16.90, 25.32), ("held", 17.17, 18.85, 28.50), ("bram", 4.26, 6.50, 30.42), ("held", 19.26, 19.80, 32.95), ("held", 20.10, 22.35, 33.62)]
# (von, bis, Text, Farbe des *Schluesselworts*)
U = [(.08, .98, "In dieser Stadt", "tuerkis"), (1.00, 1.50, "kann ich alles", "tuerkis"), (1.52, 2.98, "*GRÖSSER* machen", "tuerkis"), (3.26, 3.82, "Nur *kleiner*", "gold"), (3.84, 4.65, "geht nicht", "gold"), (4.96, 5.72, "Ich wollte nur", "gold"), (5.74, 7.10, "einen größeren *Keks*", "gold"),
     (8.55, 9.55, "*Daneben.*", "koralle"), (11.96, 13.00, "*DIE TAUBE!*", "koralle"), (13.04, 14.30, "Sie ist *RIESIG!*", "koralle"), (14.58, 15.05, "Mach sie wieder", "gold"), (15.07, 16.40, "*KLEIN!*", "gold"), (16.58, 17.50, "Geht *nicht.*", "tuerkis"), (17.74, 18.45, "Also mach ich", "tuerkis"), (18.47, 19.45, "*MICH* groß", "tuerkis"),
     (21.66, 22.65, "Dann *Bram*", "tuerkis"), (22.84, 23.40, "*Huch!*", "koralle"), (23.56, 24.70, "Dann die *Häuser*", "tuerkis"), (25.38, 26.02, "Dann die", "tuerkis"), (26.04, 27.60, "*GANZE ERDE!*", "tuerkis"), (28.52, 29.18, "So.", "gold"), (29.20, 30.25, "*Passt wieder*", "gold"),
     (30.46, 31.24, "Äh, und", "gold"), (31.26, 32.65, "dein *KEKS?*", "gold"), (32.94, 33.75, "*Oh.*", "koralle"), (34.18, 35.10, "Na gut.", "tuerkis"), (35.18, 35.80, "*Noch mal*", "tuerkis")]
# Einschlaege: (Zeit, Blitz, Farbrand, Stoss-Zoom)
SCHLAG = [(1.80, .55, 1.4, .07), (7.62, .45, 1.2, .05), (8.05, .35, .9, .04), (10.02, .25, .8, .05), (10.62, .35, 1.1, .07), (11.22, .50, 1.6, .10), (15.62, .10, .7, .05), (19.10, .60, 1.5, .08), (20.30, .30, .9, .06), (22.55, .50, 1.3, .07), (24.30, .20, .7, .04), (24.62, .20, .7, .04), (24.94, .25, .8, .05), (26.75, .85, 1.9, .10), (27.45, .20, .9, .06), (35.76, .9, 1.8, .10)]
# Reiss-Zoom ueber den Schnitt: (Zeit, Bilder davor, Bilder danach, Staerke)
REISS = [(3.05, 2, 3, .14), (7.20, 2, 2, .12), (9.70, 2, 3, .16), (14.35, 2, 2, .12), (19.75, 3, 3, .18), (21.55, 2, 2, .12), (25.25, 3, 3, .18), (28.35, 3, 3, .18)]
# Zaehler oben: (ab, Text, geschafft)
ZAEHLER_TEXT = "{}"
ZAEHLER = [(9.75, "TAUBE *30 cm*", False), (10.02, "TAUBE *2 m*", False), (10.62, "TAUBE *8 m*", False), (11.22, "TAUBE *40 m*", False), (19.80, "ICH *250 m*", False), (22.60, "BRAM *260 m*", False), (24.30, "HÄUSER *1.200 m*", False), (25.30, "ERDE *12.742 km*", False), (26.78, "ERDE *200.000 km*", False), (27.10, "ERDE *900.000 km*", False), (27.45, "ERDE *1.600.000 km*", True)]
AUS = [(14.35, 19.78), (21.55, 22.58), (23.45, 24.28), (28.35, 99)]              # dann kein Zaehler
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
