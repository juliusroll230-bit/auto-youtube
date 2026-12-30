"""Zeitplan: Einstellungen, Stimmen-Stücke, Lippen. Alles in Sekunden, 24 Bilder pro Sekunde."""
import json
import os
import wave
import numpy as np

FPS = 24
_S = [("c01", 2.70), ("c02", 4.85), ("c03", 7.70), ("c04", 10.35), ("c05", 12.55), ("c06", 14.10), ("c07", 15.45), ("c08", 17.30), ("c09", 19.10), ("c10", 21.25), ("c11", 22.55), ("c12", 24.70), ("c13", 27.00), ("c14", 28.60), ("c15", 31.55), ("c16", 33.05), ("c17", 35.40)]
EINSTELLUNGEN = [(n, a, b) for (n, b), a in zip(_S, [0.0] + [b for _, b in _S])]
ENDE = _S[-1][1]
# Stimme, Quelle von, Quelle bis, Start im Film
STIMMEN = [("held", 0.03, 2.60, 0.05), ("held", 3.20, 5.15, 2.92), ("held", 6.02, 7.30, 5.20), ("bram", 0.18, 1.45, 6.42), ("held", 7.90, 8.75, 7.95), ("held", 8.97, 10.18, 9.00), ("lola", 0.10, 2.15, 10.48), ("held", 10.52, 11.42, 12.80),
           ("bram", 1.93, 3.62, 15.55), ("lola", 2.74, 3.22, 19.45), ("lola", 3.55, 4.35, 20.15), ("held", 11.88, 12.50, 24.85), ("held", 12.79, 13.98, 25.62), ("bram", 4.16, 7.15, 28.62), ("held", 14.33, 15.42, 31.75), ("held", 15.97, 16.40, 33.10), ("held", 16.89, 17.70, 33.80)]
# (von, bis, Text, Farbe des *Schluesselworts*)
U = [(.08, .92, "In dieser Stadt", "tuerkis"), (.94, 1.55, "macht das *Wetter*,", "tuerkis"), (1.57, 2.55, "was ich *fühle*", "tuerkis"), (2.95, 3.80, "Zum Glück bin ich", "gold"), (3.82, 4.80, "immer *entspannt*", "gold"),
     (5.22, 6.38, "Wo ist mein *Keks?*", "tuerkis"), (6.45, 7.65, "Welcher *Keks?*", "koralle"), (7.98, 8.90, "Kein *Problem.*", "tuerkis"), (9.02, 10.30, "Ich bin nicht *sauer.*", "tuerkis"),
     (10.52, 11.30, "Du bist", "gold"), (11.32, 12.50, "*TOTAL SAUER!*", "gold"), (12.82, 13.90, "Bin ich *nicht.*", "tuerkis"), (15.58, 16.25, "Ich kauf dir", "koralle"), (16.27, 17.25, "einen *NEUEN!*", "koralle"),
     (19.48, 20.05, "*Hier.*", "gold"), (20.18, 21.15, "Nimm *meinen.*", "gold"), (24.88, 25.55, "Siehst du?", "tuerkis"), (25.65, 26.90, "Ganz *entspannt.*", "tuerkis"), (29.80, 30.45, "Und warum", "koralle"), (30.47, 31.50, "*SCHNEIT* es jetzt?", "koralle"),
     (31.78, 32.95, "*Rosinen.*", "gold"), (33.82, 34.80, "Alles *gut.*", "tuerkis")]
# Einschlaege: (Zeit, Blitz, Farbrand, Stoss-Zoom)
SCHLAG = [(1.60, .85, 1.6, .09), (9.72, .70, 1.4, .06), (10.35, .30, .8, .04), (11.70, .55, 1.1, .05), (13.35, .30, 1.0, .05), (14.10, .40, 1.2, .08), (17.45, .75, 1.6, .08), (18.60, .55, 1.2, .05), (22.60, 1.0, 2.0, .12), (24.05, .12, .8, .05), (26.45, .10, .7, .05), (28.30, .60, 1.4, .06), (34.05, .35, .8, .04)]
# Reiss-Zoom ueber den Schnitt: (Zeit, Bilder davor, Bilder danach, Staerke)
REISS = [(4.85, 2, 2, .10), (10.35, 2, 3, .16), (14.10, 3, 3, .20), (15.45, 2, 3, .14), (17.30, 2, 2, .12), (22.55, 3, 3, .20), (28.60, 2, 3, .14)]
# Zaehler oben: (ab, Text, geschafft)
ZAEHLER_TEXT = "LAUNE {}"
ZAEHLER = [(2.90, "*entspannt*", True), (6.40, "*geht so*", False), (9.05, "*nicht sauer*", False), (12.85, "*GAR nicht sauer*", False), (17.45, "*ÜBERHAUPT nicht*", False), (22.70, "*entspannt*", True), (28.35, "*Rosinen*", False)]
AUS = [(0, 2.88), (4.85, 6.38), (7.70, 9.02), (10.35, 12.82), (14.10, 14.12), (19.10, 22.65), (24.70, 28.33), (31.55, 99)]              # dann kein Zaehler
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
