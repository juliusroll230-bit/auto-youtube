"""Zeitplan: Einstellungen, Stimmen-Stücke, Lippen. Alles in Sekunden, 24 Bilder pro Sekunde."""
import json
import os
import wave
import numpy as np

FPS = 24
EINSTELLUNGEN = [("m01", 0.00, 2.05), ("m02", 2.05, 3.70), ("m03", 3.70, 5.75), ("m04", 5.75, 7.55), ("m05", 7.55, 8.90), ("m06", 8.90, 10.90), ("m07", 10.90, 12.20), ("m08", 12.20, 14.75), ("m09", 14.75, 16.65), ("m10", 16.65, 18.65),
                 ("m11", 18.65, 21.45), ("m12", 21.45, 23.10), ("m13", 23.10, 24.30), ("m14", 24.30, 27.10), ("m15", 27.10, 29.30)]
ENDE = EINSTELLUNGEN[-1][2]
# Stimme, Quelle von, Quelle bis, Start im Film
STIMMEN = [("held", 0.03, 3.58, 0.10), ("held", 4.62, 6.64, 3.76), ("held", 7.72, 9.44, 5.82), ("held", 10.34, 11.64, 7.55), ("drache", 0.14, 1.98, 9.00), ("held", 12.44, 13.34, 11.20), ("drache", 3.58, 6.04, 12.26),
           ("held", 14.06, 15.92, 14.80), ("held", 16.74, 18.64, 16.72), ("held", 19.66, 22.40, 18.72), ("held", 23.18, 24.06, 23.30), ("bram", 0.08, 2.70, 24.36), ("held", 25.08, 26.12, 27.72)]
# (von, bis, Text, Farbe des *Schluesselworts*, Groesse)
U = [(.10, 1.05, "In dieser Stadt", "tuerkis"), (1.07, 1.84, "führt jeder", "tuerkis"), (1.86, 2.35, "*Kühlschrank*", "tuerkis"), (2.37, 3.68, "in eine *andere Welt*", "tuerkis"), (3.76, 4.70, "Ich?", "tuerkis"), (4.72, 5.72, "Ich wollte nur *Milch*", "gold"),
     (5.84, 6.95, "Erste Tür:", "tuerkis"), (6.98, 7.53, "*Eis*", "tuerkis"), (7.58, 8.86, "Und ein *Drache*", "tuerkis"), (9.04, 10.86, "*WER WAGT ES?*", "koralle"), (11.22, 12.16, "Hast du *Milch?*", "gold"), (12.30, 13.28, "Äh ...", "koralle"), (13.30, 14.72, "nur *Eiswürfel*", "tuerkis"),
     (14.84, 16.02, "Zweite Tür:", "koralle"), (16.05, 16.63, "*Lava*", "koralle"), (17.00, 17.92, "Da war die *Milch*", "gold"), (17.94, 18.63, "schon *Käse*", "gold"), (18.92, 19.80, "Und dann ...", "tuerkis"), (19.82, 20.50, "stand ich vor der", "tuerkis"), (20.52, 21.80, "*Milchstraße*", "gold"),
     (23.32, 24.28, "Na also.", "tuerkis"), (24.42, 25.10, "Äh ...", "koralle"), (25.12, 25.66, "die *Milch*", "gold"), (25.68, 26.38, "steht doch auf", "koralle"), (26.40, 27.08, "dem *Tisch!*", "koralle"), (27.72, 28.22, "Haben wir auch", "tuerkis"), (28.24, 29.20, "*Kakao?*", "gold")]
# Einschlaege: (Zeit, Blitz, Farbrand, Stoss-Zoom)
SCHLAG = [(.62, .45, .9, .05), (3.62, .85, 1.4, .06), (6.98, .20, .5, .03), (8.30, .25, .8, .05), (9.05, .35, 1.2, .07), (13.30, .10, .3, .02), (14.75, .30, .7, .04), (16.05, .35, 1.0, .06), (17.94, .30, .8, .04), (20.52, .35, .8, .03), (22.55, .90, 1.5, .08), (26.40, .10, .3, .02), (28.60, .55, 1.0, .06)]
# Reiss-Zoom ueber den Schnitt: (Zeit, Bilder davor, Bilder danach, Staerke)
REISS = [(3.70, 3, 3, .18), (5.75, 3, 3, .16), (8.90, 2, 2, .12), (14.75, 2, 3, .16), (18.65, 2, 3, .14), (23.10, 2, 2, .10), (24.30, 2, 2, .10)]
# Zaehler oben: (ab, Text, geschafft)
ZAEHLER = [(3.9, "0", False), (22.62, "1", True)]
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
