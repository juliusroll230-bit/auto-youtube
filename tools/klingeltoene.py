"""Drei sanfte Klingeltöne für die Anrufe der Zentrale (docs/anruf/klingelton-*.mp3), komplett selbst erzeugt (nur numpy, keine fremden Klänge).
Aufruf: python3 tools/klingeltoene.py <zielordner>   schreibt sanft.wav, glocken.wav, gitarre.wav; danach mit ffmpeg nach mp3."""
import sys, wave
import numpy as np
SR = 44100
rng = np.random.default_rng(7)
TON = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
N = lambda name: 440.0 * 2 ** ((TON[name[0]] + 12 * (int(name[-1]) + 1) - 69) / 12)


def dazu(b, x, t, laut=1.0):
    i = int(t * SR)
    n = min(len(x), len(b) - i)
    if n > 0:
        b[i:i + n] += laut * x[:n]


def weich(x, an=.006, aus=.05):
    n, m = int(an * SR), int(aus * SR)
    x = x.copy()
    x[:n] *= .5 - .5 * np.cos(np.pi * np.arange(n) / n)
    x[-m:] *= .5 + .5 * np.cos(np.pi * np.arange(m) / m)
    return x


def marimba(f, dauer=1.8):
    t = np.arange(int(dauer * SR)) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.0) + .16 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 14) + .08 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 5)
    return weich(x, .008)


def glocke(f, dauer=3.4):
    t = np.arange(int(dauer * SR)) / SR
    x = sum(a * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t * d) for k, a, d, p in ((1, 1, 1.2, 0), (2.0, .28, 2.2, .4), (3.0, .10, 3.8, 1.1), (4.2, .03, 7, 2)))
    return weich(x, .014, .4)


def zupf(f, dauer=2.2):
    """Gezupfte Saite (Karplus-Strong). Erst in der Abtastrate rechnen, in der die Saite genau stimmt, dann umrechnen."""
    n = round(SR * 2 / f - .5)
    rate = f * (n + .5)
    k = np.arange(1, n // 2 + 1)                # Anschlag: Obertoene wie bei einer Nylonsaite, oben weich
    staerke = np.abs(np.sin(np.pi * k * .21)) / k * np.exp(-k * f / 2600)
    spek = np.zeros(n // 2 + 1, complex)
    spek[1:] = staerke * np.exp(1j * rng.uniform(0, 2 * np.pi, len(k)))
    r = np.fft.irfft(spek, n)
    m = int(dauer * rate) + 2 * n
    out = np.empty(m)
    halten = .5 ** (1 / (f * .75))              # nach 0,75 s halb so laut
    for i in range(0, m, n):
        k = min(n, m - i)
        out[i:i + k] = r[:k]
        vor = np.empty(n); vor[1:] = r[:-1]; vor[0] = out[i - 1] if i else r[-1]
        r = halten * .5 * (r + vor)
    x = np.interp(np.arange(int(dauer * SR)) / SR, np.arange(m) / rate, out)
    return weich(x / (np.abs(x).max() + 1e-9), .003, .4)


def flaeche(fs, dauer):
    t = np.arange(int(dauer * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * d * t + p) for f in fs for d, p in ((1, 0), (1.002, 1.3), (.998, 2.2)))
    return x / (3 * len(fs)) * np.minimum(1, t / .7) * np.minimum(1, (dauer - t) / 1.2)


def raum(x, laenge=1.5, anteil=.2):
    n = int(laenge * SR)
    h = rng.normal(0, 1, (2, n)) * np.exp(-np.arange(n) / SR * 4.2)
    h = np.fft.irfft(np.fft.rfft(h, axis=1) / (1 + (np.fft.rfftfreq(n, 1 / SR) / 2400) ** 2), n, axis=1)
    h /= np.sqrt((h ** 2).sum(axis=1, keepdims=True))
    m = len(x) + n
    nass = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m, axis=1), m, axis=1)[:, :len(x)]
    return (1 - anteil) * np.stack([x, x]) + anteil * nass * 1.3


def fertig(b, pfad, pegel=-20.0):
    t = np.arange(b.shape[1]) / SR
    b = b * (10 ** (pegel / 20) / np.sqrt((b ** 2).mean()))
    b *= .55 + .45 * np.minimum(1, t / 3.0)     # kommt sanft, wird in drei Sekunden lauter
    b *= min(1, 10 ** (-2 / 20) / np.abs(b).max())
    n = int(1.1 * SR)
    b[:, -n:] *= .5 + .5 * np.cos(np.pi * np.arange(n) / n)
    d = (np.clip(b.T, -1, 1) * 32767).astype("<i2")
    with wave.open(pfad, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
    return b.shape[1] / SR, 20 * np.log10(np.abs(b).max())


def sanft():
    """Holz-Klangstaebe: vier Takte, die nach Hause fuehren (C, Am, F, G), dann ein Schluss auf C."""
    takt = 2.6
    b = np.zeros(int((4 * takt + 2.9) * SR))
    akk = [("C4", "E4", "G4", "B4"), ("A3", "E4", "G4", "C5"), ("F3", "C4", "E4", "A4"), ("G3", "D4", "G4", "B4")]
    mel = [("E5", "G5", "B5", "G5", "E5"), ("C5", "E5", "G5", "E5", "C5"), ("A4", "C5", "E5", "G5", "E5"), ("D5", "G5", "B5", "A5", "G5")]
    wann = (0, .325, .65, 1.1375, 1.4625)
    for k in range(4):
        dazu(b, flaeche([N(x) for x in akk[k]], takt + .9), k * takt, .16)
        dazu(b, marimba(N(akk[k][0]), 2.4), k * takt, .42)
        dazu(b, marimba(N(akk[k][2]), 2.0), k * takt + 1.1375, .22)
        for i, x in enumerate(mel[k]):
            dazu(b, marimba(N(x)), k * takt + wann[i], .56 if i in (0, 2) else .44)
    for i, x in enumerate(("C4", "G4", "E5", "C5")):
        dazu(b, marimba(N(x), 2.7), 4 * takt + .02 + i * .11, .42)
    return raum(b)


def glocken():
    """Ruhige Glocken, viel Raum dazwischen."""
    b = np.zeros(int(12.8 * SR))
    for start, noten, grund in ((0, ("G5", "E5", "C5", "D5", "G5"), ("C4", "G4", "E4")), (3.7, ("A5", "E5", "C5", "D5", "E5"), ("A3", "E4", "C4")), (7.4, ("G5", "E5", "C5", "D5", "C5"), ("F3", "C4", "A4"))):
        for t, n, l in zip((0, .46, .92, 1.61, 2.07), noten, (.5, .44, .46, .44, .4)):
            dazu(b, glocke(N(n)), start + t, l)
        dazu(b, flaeche([N(x) for x in grund], 3.9), start, .2)
    dazu(b, glocke(N("C5"), 2.2), 11.0, .3); dazu(b, glocke(N("G5"), 2.0), 11.23, .22)
    return raum(b, 2.2, .28)


def gitarre():
    """Gezupfte Gitarre, freundlich und etwas flotter."""
    b = np.zeros(int(12.0 * SR))
    griffe = [("C4", "G4", "C5", "E5", "G5", "C5"), ("A3", "E4", "A4", "C5", "E5", "A4"), ("F3", "C4", "A4", "C5", "F5", "C5"), ("G3", "D4", "B4", "D5", "G5", "D5")]
    t, s = 0.0, .215
    for runde in range(2):
        for g in griffe:
            dazu(b, zupf(N(g[0]), 2.0), t, .6)
            for i, m in enumerate((2, 3, 4, 5, 4, 3)):
                dazu(b, zupf(N(g[m]), 1.5), t + i * s, .5 if i % 3 else .6)
            t += 6 * s
    for i, n in enumerate(("C4", "G4", "C5", "E5", "G5", "C6")):
        dazu(b, zupf(N(n), 1.6), t + i * .04, .5)
    return raum(b, 1.2, .16)


if __name__ == "__main__":
    for name, fn in (("sanft", sanft), ("glocken", glocken), ("gitarre", gitarre)):
        print(name, "%.1f s, Spitze %.1f dB" % fertig(fn(), f"{sys.argv[1]}/{name}.wav"))
