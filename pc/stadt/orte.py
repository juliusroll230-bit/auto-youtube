"""Orte der Stadt aus einfachen Formen. Jeder Ort: (Teile, Dinge [(name, x, y, dreh, mass)], Himmelfarbe, drinnen?).

Die Figuren stehen um x = 0, y = 0, die Kamera schaut von vorn (-y). Vor y = -0.6 steht nichts, sonst verdeckt es die Figuren.
"""
import math
import random

from formen import k

HIMMEL = {"tag": (0.30, 0.66, 1.0), "abend": (1.0, 0.45, 0.22), "nacht": (0.02, 0.03, 0.12), "regen": (0.36, 0.42, 0.50)}
LICHTER = tuple(HIMMEL)


def _haus(x, y, b, h, wand, dach, rng, flach=False):
    t = [k("kiste", [x, y, h / 2], [b, 2.4, h], wand), k("kiste", [x, y - 1.21, 0.16], [b + 0.06, 0.08, 0.32], "grau")]
    if flach:
        t.append(k("kiste", [x, y, h + 0.08], [b + 0.2, 2.6, 0.22], dach))
    else:
        # Satteldach aus zwei schrägen Platten und Giebelstufen
        for s in (-1, 1):
            t.append(k("kiste", [x + s * b * 0.27, y, h + b * 0.20], [b * 0.68, 2.7, 0.12], dach, [0, s * 38, 0]))
        t += [k("kiste", [x, y, h + b * 0.10], [b * 0.66, 2.36, b * 0.22], wand), k("kiste", [x, y, h + b * 0.26], [b * 0.30, 2.36, b * 0.16], wand)]
    tuer = rng.choice([-0.28, 0, 0.28]) * b
    t += [k("kiste", [x + tuer, y - 1.22, 0.62], [0.62, 0.08, 1.24], rng.choice(["braun", "blau", "gruen", "rot"])), k("kugel", [x + tuer + 0.2, y - 1.28, 0.62], 0.06, "gold"),
          k("kiste", [x + tuer, y - 1.42, 1.38], [0.9, 0.46, 0.06], dach)]
    z = 0.95
    while z < h - 0.4:
        for fx in (-0.30, 0.30) if b < 2.5 else (-0.34, 0, 0.34):
            if z < 1.5 and abs(fx * b - tuer) < 0.55:
                continue
            fx = x + fx * b
            t += [k("kiste", [fx, y - 1.20, z], [0.56, 0.07, 0.66], "weiss"), k("kiste", [fx, y - 1.225, z], [0.44, 0.06, 0.54], "hellblau"), k("kiste", [fx, y - 1.25, z], [0.03, 0.05, 0.54], "weiss"),
                  k("kiste", [fx, y - 1.30, z - 0.36], [0.60, 0.16, 0.08], "holz"), k("kugel", [fx - 0.14, y - 1.32, z - 0.28], 0.15, rng.choice(["rot", "gelb", "rosa"])), k("kugel", [fx + 0.12, y - 1.32, z - 0.28], 0.15, "hellgruen")]
        z += 1.15
    return t


def _haeuser(rng, y, von=-13, bis=13):
    t, x, letzte = [], von, None
    waende = ["gelb", "rosa", "hellblau", "creme", "orange", "tuerkis", "hellgruen", "lila"]
    while x < bis:
        b, h = rng.uniform(2.1, 3.0), rng.choice([2.2, 2.6, 3.4, 3.8])
        wand = rng.choice([w for w in waende if w != letzte])
        letzte = wand
        t += _haus(x + b / 2, y, b, h, wand, rng.choice(["rot", "braun", "blau", "grau"]), rng, rng.random() < 0.25)
        x += b + 0.12
    return t


def strasse(rng):
    t = [k("kiste", [0, 0, -0.06], [60, 5.0, 0.12], "hellgrau"), k("kiste", [0, -6.0, -0.10], [60, 7.0, 0.10], "grau"), k("kiste", [0, 9, -0.09], [60, 14, 0.12], "hellgruen"),
         k("kiste", [0, -2.5, -0.02], [60, 0.22, 0.16], "weiss")]
    t += [k("kiste", [x, -5.6, -0.045], [1.4, 0.18, 0.02], "weiss") for x in range(-18, 19, 3)]
    t += [k("kiste", [x * 1.25, 0, 0.0], [0.02, 5.0, 0.012], "grau") for x in range(-12, 13)]
    t += _haeuser(rng, 4.6)
    d = [("laterne", x, 1.9, 0, 1) for x in (-7.2, -2.7, 2.9, 7.4)] + [("baum", x, 2.0, rng.uniform(0, 360), 1) for x in (-9.4, -4.9, 5.2, 9.7)]
    d += [("bank", 4.0, 2.3, 0, 1), ("pflanze", -1.6, 2.7, 0, 1.6), ("pflanze", 1.5, 2.7, 0, 1.6)]
    return t, d, None, False


def park(rng):
    t = [k("kiste", [0, 4, -0.08], [60, 40, 0.16], "hellgruen"), k("zylinder", [0, -0.3, 0.0], [5.4, 3.6, 0.05], "sand"), k("zylinder", [3.4, 5.0, 0.0], [5.0, 3.0, 0.06], "wasser")]
    t += [k("kugel", [rng.uniform(-20, 20), rng.uniform(15, 20), -1.2], [rng.uniform(7, 13), 6, rng.uniform(4, 7)], rng.choice(["gruen", "hellgruen"])) for _ in range(9)]
    d = [("baum", rng.choice([-1, 1]) * rng.uniform(2.6, 11), rng.uniform(3.0, 11), rng.uniform(0, 360), rng.uniform(1.0, 1.5)) for _ in range(16)]
    d += [("blume", rng.uniform(-6, 6), rng.uniform(1.9, 4.2), rng.uniform(0, 360), rng.uniform(0.8, 1.2)) for _ in range(26)]
    d += [("bank", -2.0, 2.0, 0, 1), ("ente", 2.6, 4.4, 40, 1.1), ("ente", 3.6, 4.9, -30, 1.1), ("laterne", 2.0, 2.2, 0, 0.9)]
    return t, d, None, False


def platz(rng):
    t = [k("kiste", [0, 0, -0.06], [60, 30, 0.12], "sand")]
    t += [k("kiste", [x * 1.6, y * 1.6, 0.003], [0.76, 0.76, 0.012], "creme") for x in range(-6, 7) for y in range(-1, 4) if (x + y) % 2]
    t += [k("zylinder", [0, 3.4, 0.24], [2.8, 2.8, 0.48], "hellgrau"), k("zylinder", [0, 3.4, 0.46], [2.5, 2.5, 0.08], "wasser"), k("zylinder", [0, 3.4, 0.9], [0.34, 0.34, 1.0], "hellgrau"),
          k("zylinder", [0, 3.4, 1.42], [1.3, 1.3, 0.12], "hellgrau"), k("kugel", [0, 3.4, 1.62], [0.9, 0.9, 0.42], "hellblau")]
    t += _haeuser(rng, 8.0)
    for x, f in ((-3.4, "rot"), (3.4, "tuerkis")):   # Marktstände
        t += [k("kiste", [x, 2.6, 0.42], [1.7, 0.8, 0.84], "holz"), *[k("zylinder", [x + a, 2.6 + b, 1.0], [0.06, 0.06, 2.0], "braun") for a in (-0.8, 0.8) for b in (-0.36, 0.36)]]
        t += [k("kiste", [x - 0.72 + 0.36 * i, 2.5, 2.05], [0.36, 1.3, 0.07], f if i % 2 == 0 else "weiss", [14, 0, 0]) for i in range(5)]
        t += [k("kugel", [x - 0.6 + 0.24 * i, 2.45, 0.92], 0.2, ["rot", "orange", "hellgruen", "gelb"][i % 4]) for i in range(6)]
    d = [("laterne", x, 4.6, 0, 1) for x in (-5.4, 5.4)] + [("baum", x, 5.4, 0, 0.9) for x in (-7.4, 7.4)]
    return t, d, None, False


def _raum(wand, boden, streifen=None):
    t = [k("kiste", [0, 0, -0.05], [9, 7, 0.1], boden), k("kiste", [0, 3.0, 3.2], [9, 0.12, 6.4], wand), k("kiste", [-3.4, 0.5, 3.2], [0.12, 5, 6.4], wand), k("kiste", [3.4, 0.5, 3.2], [0.12, 5, 6.4], wand),
         k("kiste", [0, 2.92, 0.10], [9, 0.08, 0.2], "weiss")]
    if streifen:
        t += [k("kiste", [-3.0 + 0.75 * i, 2.93, 3.2], [0.26, 0.04, 6.3], streifen) for i in range(9)]
    return t


def zimmer(rng):
    t = _raum("creme", "holz", "sand")
    t += [k("kiste", [-1.5, 2.9, 1.75], [1.15, 0.08, 1.35], "weiss"), k("kiste", [-1.5, 2.87, 1.75], [0.98, 0.06, 1.18], "hellblau", leuchtet=True), k("kiste", [-1.5, 2.84, 1.75], [0.05, 0.06, 1.2], "weiss"), k("kiste", [-1.5, 2.84, 1.75], [1.0, 0.06, 0.05], "weiss"),
          *[k("kiste", [-1.5 + s * 0.72, 2.80, 1.72], [0.30, 0.12, 1.6], "rot") for s in (-1, 1)],
          k("kiste", [1.6, 2.35, 0.28], [2.0, 0.85, 0.42], "tuerkis"), k("kiste", [1.6, 2.72, 0.66], [2.0, 0.26, 0.84], "tuerkis"), k("kiste", [0.62, 2.35, 0.46], [0.26, 0.9, 0.62], "tuerkis"), k("kiste", [2.58, 2.35, 0.46], [0.26, 0.9, 0.62], "tuerkis"),
          k("kiste", [1.15, 2.5, 0.66], [0.42, 0.18, 0.40], "gelb", [14, 0, 8]), k("kiste", [1.6, 2.9, 1.95], [1.05, 0.06, 0.72], "braun"), k("kiste", [1.6, 2.87, 1.95], [0.92, 0.05, 0.60], "hellgruen"), k("kugel", [1.75, 2.86, 2.05], [0.2, 0.04, 0.2], "gelb"),
          k("zylinder", [0, 0.2, 0.012], [3.4, 2.6, 0.03], "rot"), k("zylinder", [0, 0.2, 0.02], [2.9, 2.2, 0.03], "creme"),
          k("zylinder", [-2.8, 2.3, 0.85], [0.05, 0.05, 1.7], "schwarz"), k("kegel", [-2.8, 2.3, 1.8], [0.62, 0.62, 0.46], "gelb", leuchtet=True)]
    return t, [("pflanze", -2.55, 1.5, 0, 1.6)], None, True


def kueche(rng):
    t = _raum("hellblau", "hellgrau")
    t += [k("kiste", [-3.0 + 0.6 * x, -1.6 + 0.6 * y, 0.004], [0.58, 0.58, 0.014], "weiss" if (x + y) % 2 else "tuerkis") for x in range(11) for y in range(8)]
    t += [k("kiste", [0.2, 2.5, 0.45], [5.0, 0.8, 0.9], "weiss"), k("kiste", [0.2, 2.45, 0.93], [5.1, 0.9, 0.08], "holz"), *[k("kiste", [-1.9 + 0.84 * i, 2.09, 0.46], [0.74, 0.03, 0.68], "creme") for i in range(6)],
          *[k("kugel", [-1.62 + 0.84 * i, 2.05, 0.62], 0.06, "gold") for i in range(6)], k("kiste", [-0.9, 2.75, 2.3], [2.4, 0.45, 0.8], "creme"), k("kiste", [2.95, 2.4, 1.05], [0.8, 0.85, 2.1], "hellgrau"), k("kiste", [2.62, 1.95, 1.2], [0.05, 0.05, 0.5], "grau"),
          k("kiste", [1.2, 2.9, 2.0], [1.0, 0.08, 1.0], "weiss"), k("kiste", [1.2, 2.87, 2.0], [0.86, 0.06, 0.86], "hellblau", leuchtet=True)]
    return t, [("topf", -0.6, 2.4, 0, 1), ("pflanze", 1.9, 2.5, 0, 0.8)], None, True


def schule(rng):
    t = _raum("hellgruen", "holz")
    t += [k("kiste", [0, 2.9, 1.95], [3.6, 0.08, 1.5], "holz"), k("kiste", [0, 2.86, 1.95], [3.4, 0.06, 1.32], "gruen"), k("text", [0, 2.80, 2.15], [0, 0, 0.42], "weiss", text="1 + 1 = ?"), k("kiste", [0.9, 2.82, 1.6], [0.7, 0.04, 0.04], "weiss"),
          k("zylinder", [2.6, 2.9, 2.7], [0.5, 0.5, 0.06], "weiss", [90, 0, 0])]
    return t, [("tisch", x, 1.7, 0, 0.72) for x in (-2.2, 0, 2.2)] + [("buch", -2.2, 1.6, 20, 0.8), ("pflanze", 2.9, 2.4, 0, 1.4)], None, True


def laden(rng):
    t = _raum("creme", "sand")
    for x in (-2.0, 0.2, 2.4):
        t += [k("kiste", [x, 2.6, 1.2], [1.9, 0.5, 2.4], "holz")]
        for z in (0.45, 1.05, 1.65, 2.2):
            t.append(k("kiste", [x, 2.32, z - 0.18], [1.8, 0.30, 0.05], "creme"))
            t += [k(rng.choice(["kiste", "zylinder", "kugel"]), [x - 0.7 + 0.28 * i, 2.26, z], [0.20, 0.20, 0.28], rng.choice(["rot", "gelb", "blau", "hellgruen", "rosa", "orange", "weiss"])) for i in range(6)]
    t += [k("kiste", [-2.3, 0.9, 0.5], [1.5, 0.7, 1.0], "tuerkis"), k("kiste", [-2.3, 0.9, 1.02], [1.6, 0.8, 0.07], "holz"), k("kiste", [-2.3, 0.9, 1.2], [0.42, 0.34, 0.30], "grau")]
    return t, [], None, True


def amt(rng):
    t = _raum("hellgrau", "braun", "weiss")
    t += [k("kiste", [0, 1.7, 0.46], [2.6, 0.9, 0.92], "holz"), k("kiste", [0, 1.7, 0.95], [2.8, 1.1, 0.08], "braun"), k("kiste", [0, 2.6, 1.0], [0.9, 0.2, 2.0], "rot"), k("zylinder", [-2.5, 2.3, 1.2], [0.05, 0.05, 2.4], "gold"), k("kiste", [-2.1, 2.3, 2.0], [0.8, 0.04, 0.55], "blau"),
          k("kugel", [-2.1, 2.27, 2.0], [0.24, 0.03, 0.24], "gelb"), k("kiste", [0.8, 1.55, 1.10], [0.4, 0.3, 0.24], "weiss")]
    return t, [("uhr", 1.9, 2.75, 0, 1.3), ("pflanze", 2.8, 2.2, 0, 1.7)], None, True


def strand(rng):
    t = [k("kiste", [0, 0, -0.06], [60, 9, 0.12], "sand"), k("kiste", [0, 24, -0.10], [90, 40, 0.12], "wasser"), k("kiste", [0, 4.4, -0.03], [60, 0.7, 0.07], "weiss")]
    t += [k("kugel", [rng.uniform(-14, 14), rng.uniform(9, 26), 0], [rng.uniform(1.2, 2.6), 0.14, 0.10], "weiss") for _ in range(16)]
    for x in (-3.0, 3.3):   # Palmen
        t += [k("zylinder", [x + 0.10 * i * (1 if x < 0 else -1), 2.6, 0.3 + 0.5 * i], [0.26, 0.26, 0.56], "holz", [0, 11 if x < 0 else -11, 0]) for i in range(5)]
        t += [k("kugel", [x + (0.5 if x < 0 else -0.5) + 0.62 * math.cos(w), 2.6 + 0.62 * math.sin(w), 2.72], [1.3, 0.34, 0.14], "gruen", [0, 20, math.degrees(w)]) for w in (i * math.pi / 3 for i in range(6))]
    return t, [("ball", 1.5, 1.4, 0, 1.4)], None, False


ORTE = {"strasse": strasse, "park": park, "platz": platz, "zimmer": zimmer, "kueche": kueche, "schule": schule, "laden": laden, "amt": amt, "strand": strand}


def bauen(name, seed=1):
    teile, dinge, _, drin = ORTE[name](random.Random(f"{name}-{seed}"))
    return teile, dinge, drin
