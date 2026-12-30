"""Zeitplan: Einstellungen, Stimmen-Stücke, Lippen. Alles in Sekunden, 24 Bilder pro Sekunde."""
import json
import os
import wave
import numpy as np

FPS = 24
_S = [("c01", 1.55), ("c02", 2.85), ("c03", 4.85), ("c04", 6.05), ("c05", 7.30), ("c06", 8.65), ("c07", 10.20), ("c08", 11.35), ("c09", 13.40), ("c10", 15.05), ("c11", 17.65), ("c12", 19.30),
      ("c13", 21.00), ("c14", 23.10), ("c15", 24.75), ("c16", 26.00), ("c17", 27.95), ("c18", 29.65), ("c19", 31.10), ("c20", 33.60)]
EINSTELLUNGEN = [(n, a, b) for (n, b), a in zip(_S, [0.0] + [b for _, b in _S])]
ENDE = _S[-1][1]
# Stimme, Quelle von, Quelle bis, Start im Film
STIMMEN = [("held", .03, 2.75, .05), ("held", 3.88, 6.95, 2.90), ("bram", .05, 1.22, 6.10), ("held", 7.88, 9.30, 8.72), ("bram", 2.80, 3.72, 10.30), ("lola", .10, 2.00, 11.40),
           ("held", 10.20, 11.72, 13.50), ("lola", 3.50, 5.95, 15.10), ("held", 12.58, 14.02, 17.70), ("lola", 7.22, 8.48, 19.35), ("held", 14.93, 16.46, 23.20),
           ("bram", 5.17, 6.95, 26.05), ("held", 17.48, 19.12, 28.00), ("bram", 8.38, 9.70, 29.70), ("held", 19.78, 20.45, 31.20)]
# (von, bis, Text, Farbe des *Schluesselworts*)
U = [(.08, 1.50, "Um *zwölf* setzt sie sich", "gold"), (1.52, 2.80, "auf unsere *STADT!*", "gold"),
     (2.95, 4.80, "Hier versteht nur *einer*", "tuerkis"), (4.85, 6.00, "*Tauben.* Ich.", "tuerkis"), (6.12, 7.28, "Was will sie *denn?!*", "koralle"),
     (7.40, 8.60, "*GURR.*", "gold"), (8.74, 10.15, "Sie will ihr *Ei* zurück.", "tuerkis"), (10.32, 11.30, "Welches *Ei?*", "koralle"),
     (11.42, 13.35, "Äh. *Dieses* hier?", "gold"), (13.52, 15.00, "Gib es ihr. *Schnell.*", "tuerkis"), (15.12, 16.10, "*Nein!*", "gold"), (16.12, 17.60, "Ich wollte ein *Haustier!*", "gold"),
     (17.72, 19.20, "Dann wird dein Haus ihr *Sofa.*", "tuerkis"), (19.38, 20.65, "*Okay,* okay, okay!", "gold"), (23.22, 24.70, "Siehst du? Ganz *ruhig.*", "tuerkis"),
     (26.08, 27.85, "Und warum guckt der *MICH* so an?", "koralle"), (28.02, 29.60, "Er hat Hunger. Auf *Brot.*", "tuerkis"), (29.72, 31.05, "Ich bin *Bäcker!*", "koralle"), (31.22, 32.30, "*Eben.*", "tuerkis")]
# Einschlaege: (Zeit, Blitz, Farbrand, Stoss-Zoom)
SCHLAG = [(.90, .15, 1.0, .06), (7.40, .25, 1.4, .10), (19.20, .15, 1.0, .06), (22.20, .30, .8, .05), (25.05, .45, 1.2, .08), (32.55, .30, 1.6, .10)]
# Reiss-Zoom ueber den Schnitt: (Zeit, Bilder davor, Bilder danach, Staerke)
REISS = [(1.55, 2, 3, .18), (6.05, 2, 2, .12), (7.30, 2, 3, .18), (11.35, 2, 2, .12), (17.65, 3, 3, .20), (26.00, 2, 3, .14), (31.10, 3, 3, .18)]
# Zaehler oben: (ab, Text, geschafft)
ZAEHLER_TEXT = "BIS 12: {}"
ZAEHLER = [(2.90, "*3 Minuten*", False), (10.25, "*2 Minuten*", False), (17.70, "*10 Sekunden*", False), (21.05, "*gerettet*", True), (26.00, "*Hunger*", False)]
AUS = [(0, 2.88), (6.05, 8.65), (11.35, 13.45), (15.05, 17.65), (19.30, 21.00), (23.10, 26.00), (29.65, 99)]              # dann kein Zaehler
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
