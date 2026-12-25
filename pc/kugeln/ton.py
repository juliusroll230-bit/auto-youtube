"""Ton zur Kugel-Mühle, komplett selbst erzeugt (nur numpy): jede zerquetschte Kugel spielt den nächsten Ton einer Melodie.

Melodien: nur alte, gemeinfreie Stücke (Grieg 1875, Beethoven 1810 und 1824, Pierpont 1857), selbst gespielt, keine fremde Aufnahme.
"""
import math
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lautheit  # noqa: E402

SR = 44100
_N = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """„A#4“ -> Frequenz."""
    n = _N[name[0]] + (1 if "#" in name else 0) - (1 if "b" in name[1:] else 0)
    return 440.0 * 2 ** ((n - 9 + (int(name[-1]) - 4) * 12) / 12)


MELODIEN = {
    "bergkoenig": ("A3 B3 C4 D4 E4 C4 E4 D#4 B3 D#4 D4 A#3 D4 A3 B3 C4 D4 E4 C4 E4 A4 G4 E4 C4 E4 G4 "
                   "A4 B4 C5 D5 E5 C5 E5 D#5 B4 D#5 D5 A#4 D5 A4 B4 C5 D5 E5 C5 E5 A5 G5 E5 C5 E5 G5").split(),
    "elise": ("E5 D#5 E5 D#5 E5 B4 D5 C5 A4 C4 E4 A4 B4 E4 G#4 B4 C5 E4 E5 D#5 E5 D#5 E5 B4 D5 C5 A4 C4 E4 A4 B4 E4 C5 B4 A4 "
              "B4 C5 D5 E5 G4 F5 E5 D5 F4 E5 D5 C5 E4 D5 C5 B4").split(),
    "freude": ("E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 E4 D4 D4 E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 D4 C4 C4 "
               "D4 D4 E4 C4 D4 E4 F4 E4 C4 D4 E4 F4 E4 D4 C4 D4 G4").split(),
    "jingle": ("E4 E4 E4 E4 E4 E4 E4 G4 C4 D4 E4 F4 F4 F4 F4 F4 E4 E4 E4 E4 D4 D4 E4 D4 G4 "
               "E4 E4 E4 E4 E4 E4 E4 G4 C4 D4 E4 F4 F4 F4 F4 F4 E4 E4 E4 G4 G4 F4 D4 C4").split(),
}


def _ton(f, laut, laenge=0.55):
    """Heller, runder Ton (Marimba mit etwas Glocke)."""
    t = np.arange(int(SR * laenge)) / SR
    k = np.sin(2 * math.pi * f * t) * np.exp(-7 * t)
    k += 0.35 * np.sin(2 * math.pi * f * 2 * t) * np.exp(-11 * t)
    k += 0.22 * np.sin(2 * math.pi * f * 3.93 * t) * np.exp(-24 * t)
    k[:60] *= np.linspace(0, 1, 60)
    return laut * k


def _plopp(rng, laut):
    """Weiches „Plopp“ beim Quetschen: kurzer Tonrutsch nach oben und ein Hauch Rauschen."""
    n = int(SR * 0.075)
    t = np.arange(n) / SR
    f = 190 + rng.uniform(0, 80) + 3600 * t
    p = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-38 * t)
    r = np.convolve(rng.normal(0, 1, n), np.ones(9) / 9, "same") * np.exp(-70 * t)
    return laut * (p + 0.5 * r)


def _dazu(spur, sek, klang):
    a = int(sek * SR)
    b = min(len(spur), a + len(klang))
    if 0 <= a < b:
        spur[a:b] += klang[: b - a]


def _rauschen(rng, n, weich):
    x = rng.normal(0, 1, n + weich)
    c = np.cumsum(x)
    return (c[weich:] - c[:-weich]) / math.sqrt(weich)


def mischen(ereignisse, seed=1, melodie=None):
    """Baut die Tonspur (Stereo, -1 bis 1) zum Video."""
    rng = np.random.default_rng(seed + 5000)
    name = melodie or list(MELODIEN)[int(rng.integers(len(MELODIEN)))]
    noten = MELODIEN[name]
    n = int((ereignisse["ende"] + 0.05) * SR)
    voll, knall = ereignisse["voll"], ereignisse["knall"]
    t = np.arange(n) / SR
    spur, breit = np.zeros(n), np.zeros(n)
    # Zahnrad: leises Klicken je Zahn (Sicheln: heller Schnitt, wenn sie sich kreuzen), tiefes Brummen, das mit der Füllung wächst
    for z in ereignisse["zahn"]:
        if ereignisse.get("schnitt"):
            k = np.arange(int(SR * 0.14)) / SR
            zisch = np.diff(rng.normal(0, 1, len(k) + 1)) * np.exp(-((k - 0.03) / 0.018) ** 2)
            _dazu(spur, z - 0.03, 0.05 * zisch + 0.05 * np.sin(2 * math.pi * 3150 * k) * np.exp(-34 * k) * (k > 0.03))
        else:
            k = np.arange(int(SR * 0.02)) / SR
            _dazu(spur, z, 0.07 * np.sin(2 * math.pi * 1250 * k) * np.exp(-260 * k))
    huelle = np.clip(t / max(voll, 1), 0, 1) * (t < knall)
    spur += 0.05 * (0.4 + huelle) * (t < knall) * np.sin(2 * math.pi * 55 * t) * (1 + 0.3 * np.sin(2 * math.pi * 5.5 * t))
    # jede Teilung: Plopp, dazu der nächste Ton der Melodie (höchstens 9 Töne pro Sekunde, sonst wird es Matsch)
    schritt, letzter = 0, -9.0
    for zeit, x, anzahl in ereignisse["teilungen"]:
        dicht = min(1.0, anzahl / ereignisse["n"])
        _dazu(spur, zeit, _plopp(rng, 0.30 - 0.16 * dicht))
        if zeit - letzter >= 0.11:
            klang = _ton(hz(noten[schritt % len(noten)]), 0.36)
            _dazu(spur, zeit, klang)
            _dazu(breit, zeit, klang * 0.5 * float(np.clip(x * 1.6, -1, 1)))
            schritt, letzter = schritt + 1, zeit
    # Spannung: Ton steigt an, dann Stille für einen Augenblick
    m = (t >= voll - 0.4) & (t < knall - 0.06)
    if m.any():
        u = np.linspace(0, 1, m.sum())
        f = 160 * 2 ** (2.6 * u)
        spur[m] += 0.22 * u * np.sin(2 * math.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sign(np.sin(2 * math.pi * (6 + 16 * u) * u)))
        spur[m] += 0.16 * u ** 2 * _rauschen(rng, m.sum(), 3)
    # Knall: tiefer Schlag, Rauschwolke, Glasscherben
    a = int(knall * SR)
    rest = n - a
    k = np.arange(rest) / SR
    schlag = np.sin(2 * math.pi * np.cumsum(38 + 95 * np.exp(-9 * k)) / SR) * np.exp(-3.0 * k)
    spur[a:] = spur[a:] * 0.2 + 0.95 * schlag + 0.42 * _rauschen(rng, rest, 24) * np.exp(-4.5 * k) + 0.30 * _rauschen(rng, rest, 2) * np.exp(-13 * k)
    for _ in range(90):
        zeit = knall + float(rng.exponential(0.32))
        f = rng.uniform(2300, 7200)
        q = np.arange(int(SR * 0.16)) / SR
        g = 0.085 * np.sin(2 * math.pi * f * q) * np.exp(-rng.uniform(22, 60) * q)
        _dazu(spur, zeit, g)
        _dazu(breit, zeit, g * rng.uniform(-0.7, 0.7))
    aus = int(0.25 * SR)
    spur[-aus:] *= np.linspace(1, 0, aus)
    breit[-aus:] *= np.linspace(1, 0, aus)
    st = np.stack([spur + breit, spur - breit], 1)
    return lautheit.angleichen(np.tanh(1.35 * st), SR), name   # weich begrenzen, dann genau -14 LUFS wie alle Shorts


def _ausklang(spur, breit):
    aus = int(0.25 * SR)
    spur[-aus:] *= np.linspace(1, 0, aus)
    breit[-aus:] *= np.linspace(1, 0, aus)
    return lautheit.angleichen(np.tanh(1.35 * np.stack([spur + breit, spur - breit], 1)), SR)


def schneiden(e, seed=1, melodie=None):
    """Tonspur zum Schnitt-Video: jeder Schnitt zischt und spielt den nächsten Ton, danach prasselt der Haufen (je feiner, desto weicher)."""
    rng = np.random.default_rng(seed + 5000)
    name = melodie or list(MELODIEN)[int(rng.integers(len(MELODIEN)))]
    noten = MELODIEN[name]
    n = int((e["ende"] + 0.05) * SR)
    spur, breit = np.zeros(n), np.zeros(n)
    k = np.arange(int(SR * 0.16)) / SR
    schritt, letzter, zisch_zuletzt = 0, -9.0, -9.0
    for zeit, stufe in e["schnitte"]:
        if zeit - zisch_zuletzt >= 0.045:
            zisch = np.diff(rng.normal(0, 1, len(k) + 1)) * np.exp(-((k - 0.05) / 0.028) ** 2)
            laut = (0.20, 0.13, 0.08, 0.06)[stufe]
            _dazu(spur, zeit - 0.05, laut * zisch + 0.5 * laut * np.sin(2 * math.pi * rng.uniform(2700, 3500) * k) * np.exp(-30 * k) * (k > 0.05))
            zisch_zuletzt = zeit
        if zeit - letzter >= 0.11:
            klang = _ton(hz(noten[schritt % len(noten)]), 0.36)
            _dazu(spur, zeit, klang)
            _dazu(breit, zeit, klang * 0.4 * float(rng.uniform(-1, 1)))
            schritt, letzter = schritt + 1, zeit
    for i, p in enumerate(e["stufen"]):
        if i:                                                      # das neue Ding ploppt ins Bild
            _dazu(spur, p["an"], _plopp(rng, 0.5))
        teile, tief = (2, 50, 420, 900)[i], (120, 210, 900, 1800)[i]
        auf = p["fall"] + (0.44, 0.40, 0.46, 0.46)[i]
        for _ in range(teile):                                     # einzelne Aufschläge
            zeit = auf + (abs(float(rng.normal(0, 0.02 if i == 0 else 0.20))) if i < 2 else float(rng.uniform(-0.12, 0.62)))
            q = np.arange(int(SR * (0.16 if i < 2 else 0.03))) / SR
            f = tief * float(rng.uniform(0.7, 1.6))
            g = (0.55, 0.13, 0.045, 0.025)[i] * np.sin(2 * math.pi * f * q) * np.exp(-(26, 45, 190, 260)[i] * q)
            _dazu(spur, zeit, g)
            _dazu(breit, zeit, g * float(rng.uniform(-0.7, 0.7)))
        if i >= 2:                                                 # Rieseln
            m = np.arange(int(SR * 1.3)) / SR
            riesel = _rauschen(rng, len(m), 5 if i == 2 else 3) * np.minimum(m / 0.12, 1) * np.exp(-3.6 * m)
            _dazu(spur, auf - 0.15, 0.16 * riesel)
        schlag = np.arange(int(SR * 0.5)) / SR                     # dumpfer Schlag darunter
        _dazu(spur, auf, (0.5, 0.45, 0.4, 0.4)[i] * np.sin(2 * math.pi * np.cumsum(45 + 70 * np.exp(-14 * schlag)) / SR) * np.exp(-9 * schlag))
    return _ausklang(spur, breit), name
