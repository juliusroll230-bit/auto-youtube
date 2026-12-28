"""Zeitplan: Einstellungen, Stimmen-Stücke, Lippen. Alles in Sekunden, 24 Bilder pro Sekunde."""
import json
import os
import wave
import numpy as np

FPS = 24
_S = [("c01", 2.55), ("c02", 4.15), ("c03", 6.10), ("c04", 8.35), ("c05", 10.00), ("c06", 12.05), ("c07", 13.95), ("c08", 16.60), ("c09", 18.40), ("c10", 20.45), ("c11", 22.45), ("c12", 24.05), ("c13", 26.65), ("c14", 27.75), ("c15", 30.00), ("c16", 34.40)]
EINSTELLUNGEN = [(n, a, b) for (n, b), a in zip(_S, [0.0] + [b for _, b in _S])]
ENDE = _S[-1][1]
# Stimme, Quelle von, Quelle bis, Start im Film
STIMMEN = [("held", 0.03, 2.40, 0.08), ("held", 4.00, 5.14, 2.76), ("held", 6.50, 8.16, 4.28), ("bram", 0.04, 1.76, 6.62), ("held", 9.24, 10.58, 8.52), ("bram", 3.24, 5.16, 10.10), ("held", 11.64, 12.02, 12.25), ("held", 12.24, 12.92, 12.72),
           ("held", 13.92, 14.73, 14.95), ("held", 15.92, 16.85, 16.95), ("held", 18.03, 19.08, 20.95), ("held", 20.22, 20.67, 23.15), ("lola", 0.10, 0.58, 24.72), ("lola", 0.92, 2.31, 25.22), ("held", 21.52, 22.41, 26.75), ("lola", 3.75, 5.96, 27.72), ("held", 23.49, 25.23, 30.25), ("held", 11.64, 12.02, 33.35)]
# (von, bis, Text, Farbe des *Schluesselworts*)
U = [(.10, .92, "In dieser Stadt", "tuerkis"), (.94, 1.50, "kann ich die", "tuerkis"), (1.52, 2.52, "*Zeit anhalten*", "tuerkis"), (2.78, 3.30, "Aber nur", "gold"), (3.32, 4.10, "*eine Sekunde*", "gold"), (4.32, 5.05, "Reicht genau", "gold"), (5.07, 6.05, "für ein *Eis*", "gold"),
     (6.66, 7.24, "*HEY!*", "koralle"), (7.32, 8.30, "Mein *Eis!*", "koralle"), (8.56, 9.10, "Dann fiel", "koralle"), (9.12, 9.95, "der *Mond* runter", "koralle"), (10.14, 11.00, "*DER MOND!*", "koralle"), (11.04, 12.00, "*ER FÄLLT!*", "koralle"),
     (12.74, 13.45, "Na gut.", "tuerkis"), (14.98, 15.85, "*Eine* Sekunde", "gold"), (16.98, 17.90, "Und *noch eine*", "gold"), (20.98, 22.05, "Und noch ... *eine*", "gold"), (23.17, 23.75, "*Hält.*", "tuerkis"),
     (24.74, 25.20, "Hä?", "gold"), (25.24, 25.80, "Wo ist der", "gold"), (25.82, 26.62, "*Mond* hin?", "gold"), (26.77, 27.62, "Welcher *Mond?*", "tuerkis"), (27.74, 28.62, "Und warum hast du", "gold"), (28.64, 29.90, "einen *BART?*", "koralle"), (30.27, 31.02, "War eine", "tuerkis"), (31.04, 32.20, "*lange* Sekunde", "tuerkis")]
# Einschlaege: (Zeit, Blitz, Farbrand, Stoss-Zoom)
SCHLAG = [(1.70, .75, 1.6, .06), (6.12, .35, .9, .04), (8.40, .20, .8, .04), (10.10, .10, .6, .05), (11.05, .15, .8, .06), (13.60, .85, 1.8, .08), (18.62, .10, .5, .03), (19.12, .10, .5, .03), (19.62, .15, .6, .04), (22.75, .15, .5, .04), (24.35, .60, 1.4, .05), (32.70, .10, .6, .04), (34.05, 1.0, 1.8, .10)]
# Reiss-Zoom ueber den Schnitt: (Zeit, Bilder davor, Bilder danach, Staerke)
REISS = [(4.15, 2, 3, .14), (8.35, 2, 3, .16), (12.05, 2, 2, .12), (16.60, 3, 3, .18), (18.40, 2, 2, .14), (20.45, 3, 3, .16), (24.05, 2, 3, .16)]
# Zaehler oben: (ab, Text, geschafft)
ZAEHLER_TEXT = "SEKUNDE *{}*"
ZAEHLER = [(1.70, "1", False), (13.62, "1", False), (16.62, "2", False), (17.30, "17", False), (17.90, "60", False)] + [(18.45 + i * .105, z, False) for i, z in enumerate("312 895 2.044 3.600 7.215 11.980 18.402 25.777 33.019 41.236 48.650 55.921 62.307 68.114 73.480 78.226 81.950 84.377 85.640".split())] + [(20.95, "86.399", False), (23.15, "86.400", True)]
AUS = [(6.10, 13.60), (24.30, 99)]                                        # dann kein Zaehler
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
