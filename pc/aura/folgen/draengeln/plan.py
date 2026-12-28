"""Zeitplan der Folge "In dieser Stadt draengelt niemand vor". Alles in Sekunden, 24 Bilder pro Sekunde."""
import json
import os
import wave
import numpy as np

FPS = 24
_S = [("b01", 2.30), ("b02", 4.45), ("b03", 6.20), ("b04", 8.80), ("b05", 10.60), ("b06", 12.35), ("b07", 14.05), ("b08", 15.55), ("b09", 17.15), ("b10", 19.55), ("b11", 21.55), ("b12", 22.95), ("b13", 24.10), ("b14", 26.50), ("b15", 28.25), ("b16", 31.85), ("b17", 32.95), ("b18", 36.20)]
EINSTELLUNGEN = [(n, _S[i - 1][1] if i else 0.0, b) for i, (n, b) in enumerate(_S)]
ENDE = EINSTELLUNGEN[-1][2]
# Stimme, Quelle von, Quelle bis, Start im Film
STIMMEN = [("held", 0.04, 2.12, 0.08), ("held", 3.14, 3.86, 2.42), ("held", 4.14, 5.34, 3.16), ("held", 6.46, 7.77, 4.62), ("ritter", 0.02, 1.00, 6.28), ("ritter", 1.14, 2.62, 7.28), ("held", 8.84, 9.84, 9.45), ("ritter", 4.14, 4.36, 10.90), ("ritter", 5.00, 5.84, 11.30),
           ("held", 10.76, 12.01, 12.55), ("held", 12.88, 13.46, 15.85), ("held", 14.38, 14.97, 17.30), ("held", 15.43, 16.50, 18.05), ("riese", 0.22, 0.98, 19.65), ("riese", 1.36, 2.36, 20.50), ("riese", 2.79, 3.95, 21.62), ("held", 17.22, 17.75, 23.30), ("riese", 5.20, 5.73, 24.20), ("riese", 6.15, 7.05, 24.80),
           ("held", 18.68, 19.38, 26.60), ("held", 19.68, 20.31, 27.45), ("bram", 0.10, 0.88, 28.35), ("bram", 1.07, 3.76, 29.15), ("held", 21.28, 22.55, 33.10), ("held", 23.04, 24.02, 34.45)]
U = [(.08, .80, "In dieser Stadt", "tuerkis"), (.82, 1.39, "drängelt", "tuerkis"), (1.41, 2.24, "*niemand* vor", "gold"), (2.42, 3.12, "Ich?", "tuerkis"), (3.16, 4.42, "Ich wollte nur ein *Brötchen*", "gold"), (4.62, 6.05, "Dann kam ein *Ritter*", "tuerkis"),
     (6.28, 7.26, "*PLATZ DA!*", "koralle"), (7.28, 8.78, "Der *Ritter* zuerst!", "koralle"), (9.45, 10.52, "*Hinten* anstellen.", "gold"), (10.90, 11.26, "Oh ...", "koralle"), (11.30, 12.30, "Verzeihung.", "koralle"),
     (12.55, 13.95, "Dann kam ein *Meteor*", "tuerkis"), (15.85, 16.60, "Du *auch.*", "gold"), (17.30, 18.00, "Und dann ...", "tuerkis"), (18.05, 19.30, "wurde es *dunkel*", "tuerkis"),
     (19.65, 20.46, "*ICH*", "koralle"), (20.50, 21.54, "*HABE*", "koralle"), (21.62, 22.85, "*HUNGER!*", "koralle"), (23.30, 24.05, "*Hinten.*", "gold"), (24.20, 24.76, "Hmm ...", "koralle"), (24.80, 25.72, "na gut.", "koralle"),
     (26.60, 27.40, "*Endlich.*", "tuerkis"), (27.45, 28.20, "Ich bin *dran.*", "tuerkis"), (28.35, 29.13, "Oh ...", "koralle"), (29.15, 30.62, "das *letzte* Brötchen", "koralle"), (30.68, 31.82, "ist gerade *weg!*", "koralle"),
     (33.65, 34.38, "Na gut.", "tuerkis"), (34.45, 35.60, "*Hinten* anstellen.", "gold")]
# Einschlaege: (Zeit, Blitz, Farbrand, Stoss-Zoom)
SCHLAG = [(4.45, .10, .5, .03), (6.20, .35, .9, .06), (7.44, .20, .6, .04), (9.16, .60, 1.1, .06), (10.60, .15, .3, .03), (14.67, .95, 1.6, .09), (16.33, .15, .3, .02), (19.55, .30, .9, .05), (21.55, .40, 1.2, .07), (22.07, .30, 1.0, .05), (25.76, .35, 1.0, .06), (30.17, .10, .3, .03), (31.85, .35, .8, .06)]
# Reiss-Zoom ueber den Schnitt: (Zeit, Bilder davor, Bilder danach, Staerke)
REISS = [(4.45, 2, 2, .12), (8.80, 2, 3, .14), (12.35, 3, 3, .16), (14.05, 2, 3, .16), (17.15, 2, 2, .10), (22.95, 2, 2, .12), (28.25, 2, 2, .10), (34.29, 3, 3, .16)]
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
