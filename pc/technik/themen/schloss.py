"""Schließzylinder im Schnitt: fünf Stiftpaare, Federn, falscher und richtiger Schlüssel, Riegel. Dazu das Holzschloss aus Ägypten.

Die Stifte sind nicht von Hand animiert: Ihre Höhe folgt der Kante des Schlüssels, wie im echten Schloss.
"""
import math

import basis
from studio import Schild, feder, weich

X = (-1.9, -0.95, 0.0, 0.95, 1.9)                  # Lage der fünf Bohrungen
KERBE = (-0.36, 0.12, -0.16, 0.30, -0.26)          # Tiefe der Einschnitte beim richtigen Schlüssel
FALSCH = (-0.36, 0.12, -0.16, 0.30, -0.26 + 0.42)  # beim falschen passt der letzte Einschnitt nicht
R, BODEN, OBEN = 1.25, -0.55, 0.46                 # Radius des Kerns (= Trennlinie), tiefste Stiftlage, Oberkante des Schlüssels
STIFT, FEDER_OBEN = 0.95, 3.62
ARM = 1.9
AEGYPTEN = 40.0


def kante(kerben, x):
    """Höhe der Schlüsselkante an der Stelle x (Schlüssel steckt ganz drin)."""
    if x > 2.62:
        return -9.0
    h = min([OBEN] + [c + 1.15 * max(0.0, abs(x - xi) - 0.13) for c, xi in zip(kerben, X)])
    return min(h, -0.72 + 1.5 * (2.62 - x))


class Thema:
    def __init__(self, st):
        self.st = st
        m = st.stoff
        stahl, messing = m("Gehäuse", (0.33, 0.40, 0.47), "metall"), m("Messing", (0.95, 0.62, 0.20), "metall")
        rot, blau = m("Stift unten", (0.90, 0.10, 0.06), "lack"), m("Stift oben", (0.08, 0.32, 0.92), "lack")
        silber = m("Silber", (0.85, 0.87, 0.90), "metall")
        # Gehäuse, vorn aufgeschnitten
        self.haus = st.ohne(st.kiste("Haus", (-2.75, 0, -1.8), (2.85, 1.75, 4.1), stahl, fase=0),
                            [self._bohrung(R + 0.015, 8, "x")] + [self._bohrung(0.31, 4.6, "z", (x, 0, 1.4)) for x in X])
        # Kern: hintere Hälfte Messing, vordere Glas, dreht sich um x
        import bpy
        self.kern = bpy.data.objects.new("Kern", None)
        bpy.context.scene.collection.objects.link(self.kern)
        hinten = st.ohne(st.rolle("Kern hinten", R, 5.5, messing, "x", teile=96, fase=0),
                         [st.kiste("weg", (-9, -3, -3), (9, 0, 3), None, 0)] + [self._bohrung(0.31, 2.6, "z", (x, 0, BODEN + 1.3)) for x in X]
                         + [st.kiste("weg", (-9, -0.14, -1.0), (2.68, 0.14, 0.52), None, 0)])
        vorn = st.ohne(st.rolle("Kern vorn", R, 5.5, m("Glas", (0.75, 0.92, 1.0), "glas"), "x", teile=96, fase=0), [st.kiste("weg", (-9, 0, -3), (9, 3, 3), None, 0)])
        vorn.visible_shadow = False
        arm = st.profil("Arm", self._arm(), 0.36, messing)
        for o in (hinten, vorn):
            o.parent = self.kern
        # Der Arm liegt in der y/z-Ebene am Ende des Kerns
        halter = bpy.data.objects.new("Armhalter", None)
        bpy.context.scene.collection.objects.link(halter)
        halter.parent = self.kern
        halter.location, halter.rotation_euler = (3.42, 0, 0), (math.radians(-45), 0, 0)
        arm.rotation_euler = (math.pi / 2, 0, math.pi / 2)
        arm.parent = halter
        nabe = st.rolle("Nabe", 0.55, 1.1, messing, "x")
        nabe.parent, nabe.location = self.kern, (3.15, 0, 0)
        # Stifte und Federn
        self.unten, self.oben, self.federn, self.ringe = [], [], [], []
        gold = m("Trennlinie", (1.0, 0.78, 0.05), "leuchtet")
        for x, c in zip(X, KERBE):
            lang = R - c
            self.unten.append(st.drehteil("Stift unten", [(0.09, 0), (0.26, 0.2), (0.26, lang - 0.02), (0.235, lang)], rot))
            self.oben.append(st.drehteil("Stift oben", [(0.235, 0), (0.26, 0.03), (0.26, STIFT - 0.03), (0.235, STIFT)], blau))
            self.federn.append(st.spirale("Feder", 0.19, 1.0, 6, 0.035, silber))
            self.ringe.append(st.rolle("Ring", 0.315, 0.05, gold, "z", fase=0))
        for o in self.unten:
            o.parent = self.kern
        self.linie = st.kiste("Linie", (-2.8, -0.36, R - 0.022), (2.9, -0.32, R + 0.022), gold, 0)
        # Schlüssel
        self.richtig = self._schluessel("Schlüssel", KERBE, m("Schlüssel", (0.93, 0.95, 1.0), "metall"))
        self.falsch = self._schluessel("Falscher Schlüssel", FALSCH, m("Falsch", (0.10, 0.09, 0.12), "lack"))
        for o in (*self.richtig, *self.falsch):
            o.parent = self.kern
        # Riegel mit Schließblech, der Riegel läuft quer zum Schlüssel
        self.riegel = st.ohne(st.kiste("Riegel", (2.95, -4.6, -2.75), (3.9, 1.0, -1.15), silber, 0), [st.kiste("weg", (2.0, -0.42, -2.35), (5, 0.42, 0), None, 0)])
        self.blech = st.ohne(st.kiste("Blech", (2.35, -4.1, -3.9), (4.5, -3.75, 0.1), stahl, 0), [st.kiste("weg", (2.85, -6, -2.85), (4.0, 0, -1.05), None, 0)])
        self._aegypten()
        self.schilder = {n: Schild(st, t, f) for n, (t, f) in {
            "feder": ("Springs", (0.92, 0.95, 1.0)), "paar": ("Pin pairs", (1.0, 0.45, 0.38)), "trenn": ("Split", (1.0, 0.80, 0.08)),
            "zu": ("Blocked", (1.0, 0.30, 0.22)), "hoch": ("Too high", (1.0, 0.30, 0.22)), "eine": ("One line", (1.0, 0.80, 0.08)),
            "arm": ("Arm", (1.0, 0.72, 0.25)), "riegel": ("Bolt", (0.92, 0.95, 1.0))}.items()}

    def _bohrung(self, r, laenge, achse, ort=(0, 0, 0)):
        o = self.st.rolle("weg", r, laenge, None, achse, fase=0, teile=64)
        o.location = ort
        return o

    @staticmethod
    def _arm():
        n = 14
        p = [(0.62 * math.cos(math.pi * k / n), 0.62 * math.sin(math.pi * k / n)) for k in range(n + 1)]
        return p + [(-0.34, -ARM + 0.3)] + [(-0.34 * math.cos(math.pi * k / n), -ARM + 0.3 - 0.34 * math.sin(math.pi * k / n)) for k in range(1, n)] + [(0.34, -ARM + 0.3)]

    def _schluessel(self, name, kerben, stoff):
        """Bart als Umriss mit echten Einschnitten, dazu der runde Griff mit Loch."""
        n = 260
        oben = [(-2.9 + 5.52 * k / n, kante(kerben, -2.9 + 5.52 * k / n)) for k in range(n + 1)]
        bart = [(-3.4, -0.95), (2.3, -0.95), (2.62, -0.74)] + oben[::-1][1:] + [(-2.95, OBEN), (-2.95, OBEN + 0.12), (-3.4, OBEN + 0.12)]
        kreis = lambda cx, cz, rx, rz, m: [(cx + rx * math.cos(2 * math.pi * k / m), cz + rz * math.sin(2 * math.pi * k / m)) for k in range(m)]  # noqa: E731
        griff = self.st.profil(name + " Griff", kreis(-4.55, -0.25, 1.45, 1.3, 56), 0.34, stoff, 0.08, [kreis(-5.2, -0.25, 0.33, 0.33, 28)])
        return self.st.profil(name + " Bart", bart, 0.22, stoff, 0.015), griff

    def _aegypten(self):
        st, a = self.st, AEGYPTEN
        holz, dunkel, hell = st.stoff("Holz", (0.62, 0.33, 0.13)), st.stoff("Holz dunkel", (0.36, 0.13, 0.04)), st.stoff("Holz hell", (0.93, 0.64, 0.30))
        lager = [a - 1.2, a, a + 1.2]
        st.ohne(st.kiste("Pfosten", (a - 2.6, 0.0, -2.2), (a + 2.6, 1.6, 3.4), holz, 0),
                [st.kiste("weg", (x - 0.3, -1, -1.0), (x + 0.3, 0.55, 2.7), None, 0) for x in lager] + [st.kiste("weg", (a - 9, -1, -1.45), (a + 9, 1.0, 0.03), None, 0)])
        self.balken = st.ohne(st.kiste("Balken", (a - 5.4, 0.0, -1.4), (a + 4.2, 0.95, 0.0), hell, 0),
                              [st.kiste("weg", (x - 0.3, -1, -0.95), (x + 0.3, 0.55, 1), None, 0) for x in lager] + [st.kiste("weg", (a - 9, -1, -1.12), (a + 2.0, 0.5, -0.55), None, 0)])
        self.zapfen = [st.kiste("Zapfen", (x - 0.24, -0.3, 0), (x + 0.24, 0.4, 1.7), dunkel) for x in lager]
        self.stab = [st.kiste("Stab", (a - 6.4, -0.25, -1.08), (a + 1.65, 0.3, -0.84), dunkel)] + [
            st.kiste("Zahn", (x - 0.17, -0.2, -0.9), (x + 0.17, 0.28, -0.60), dunkel) for x in lager]

    # --- Ablauf ---------------------------------------------------------------
    def setzen(self, t, z):
        """z: Beginn jedes Satzes. Stellt alles auf die Zeit t."""
        import bpy
        ab = lambda i, d=0.0, dauer=1.0: weich((t - z[i] - d) / dauer)  # noqa: E731
        weg = -8.2
        ende = z[9]
        self.st.licht_bei(AEGYPTEN if z[8] <= t < z[9] else 0.0)
        # Schlüssel: 0 = steckt, weg = draußen
        gut = ab(1, -0.10, 0.75) - ab(5, 0.50, 0.85) + ab(8, 0, 0.01) - ab(8, 0.02, 0.01)
        schlecht = 1 - ab(4, 0.0, 1.0) + ab(5, 0.0, 0.5)
        gx, sx = weg * min(1, max(0, gut)), weg * min(1, max(0, schlecht))
        # Drehung des Kerns: Einstieg, Ruckeln wenn gesperrt, freie Fahrt
        dreh = 90 * (ab(0, 0.25, 0.95) - ab(1, -0.75, 0.55)) + 90 * (ab(6, 0.55, 1.0) - ab(7, -0.30, 0.45)) + 90 * ab(7, 0.75, 0.9)
        if t >= ende - 0.35:
            dreh *= 1 - ab(9, -0.35, 0.3)
        ruck = 0.0
        for von, bis in ((z[3] + 0.9, z[4] - 0.1), (z[4] + 1.35, z[5] - 0.05)):
            if von < t < bis:
                ruck = 3.2 * abs(math.sin((t - von) * 9.5)) * min(1, (bis - t) / 0.2)
        self.kern.rotation_euler = (math.radians(dreh + ruck), 0, 0)
        for teile, x, da in ((self.richtig, gx, gx > weg + 0.05), (self.falsch, sx, sx > weg + 0.05)):
            for o in teile:
                o.location.x, o.hide_render = x, not da
        # Stifte folgen der Schlüsselkante
        gedreht = abs(dreh) > 4
        self.punkte = []
        glanz = max(ab(2, 0.5, 0.4) - ab(3, 0.6, 0.4), ab(5, 1.3, 0.3) - ab(6, 0.3, 0.4))
        for i, x in enumerate(X):
            h = max(BODEN, kante(KERBE, x - gx), kante(FALSCH, x - sx))
            self.unten[i].location = (x, 0, h)
            split = R if gedreht else h + (R - KERBE[i])
            self.oben[i].location = (x, 0, split + 0.004)
            unten = split + STIFT
            self.federn[i].location, self.federn[i].scale = (x, 0, unten), (1, 1, FEDER_OBEN - unten)
            self.ringe[i].location, self.ringe[i].hide_render = (x, 0, split), glanz < 0.02
            s = 0.6 + 0.4 * glanz
            self.ringe[i].scale = (s, s, 1)
            self.punkte.append(split)
        b = ab(5, 1.35, 0.45) - ab(6, 0.3, 0.4)
        self.linie.hide_render = b < 0.02
        self.linie.scale.x = max(0.01, b)
        # Riegel hängt am Arm
        self.riegel.location.y = ARM * math.sin(math.radians(dreh + ruck - 45)) * 0.86
        da = 1 - ab(1, -0.15, 0.4) + ab(7, -0.2, 0.55)      # in den Nahaufnahmen ist der Riegel nicht im Bild
        for o in (self.riegel, self.blech):
            o.location.z, o.hide_render = -9 * (1 - da), da < 0.02
        # Ägypten
        hoch = 0.98 * ab(8, 1.7, 0.7)
        fahrt = 2.6 * ab(8, 2.6, 1.0)
        for o in self.zapfen:
            o.location.z = -0.62 + hoch
        self.balken.location.x = fahrt
        rein = -5.5 * (1 - ab(8, 0.6, 1.0))
        for o in self.stab:
            o.location.x, o.location.z = rein + fahrt, hoch * 0.36
        bpy.context.view_layer.update()

    def hintergrund(self, t, z):
        return ((0.80, 0.42, 0.12), (1.0, 0.80, 0.46)) if z[8] <= t < z[9] else ((0.02, 0.10, 0.17), (0.10, 0.44, 0.52))

    def kamera(self, t, z):
        """(Ziel, Breite, Drehung, Höhe). Zwischen zwei Sätzen fliegt die Kamera, in Ägypten wird hart geschnitten."""
        lagen = [((-0.4, -0.5, 0.35), 11.4, 32, 15), ((-0.1, 0, 1.45), 6.0, 12, 7), ((0.4, 0, 1.0), 4.7, -7, 4), ((-0.7, 0, 1.0), 4.9, 20, 10),
                 ((1.35, 0, 1.0), 3.5, 9, 6), ((0, 0, 1.15), 6.1, 2, 4), ((-0.1, 0, 0.5), 7.0, -24, 14), ((3.1, -1.5, -0.7), 8.0, 58, 12),
                 ((AEGYPTEN - 0.5, 0, 0.45), 7.6, 14, 9), ((-0.4, -0.5, 0.35), 11.4, 32, 15)]
        i = max(k for k in range(len(z)) if z[k] <= t + 1e-6)
        if i in (0, 8, 9):
            vor, a, u = lagen[i], lagen[i], 1.0
        else:
            vor, a, u = lagen[i - 1], lagen[i], weich((t - z[i] + 0.12) / 0.85)
        misch = lambda p, q: p + (q - p) * u  # noqa: E731
        drift = min(4.0, t - z[i])
        ziel = tuple(misch(p, q) for p, q in zip(vor[0], a[0]))
        return ziel, misch(vor[1], a[1]) * (1 - 0.018 * drift), misch(vor[2], a[2]) + 1.3 * drift, misch(vor[3], a[3])

    def beschriften(self, t, z):
        an = lambda i, d, bis=None: weich((t - z[i] - d) / 0.35) * (1 - weich((t - (bis if bis is not None else z[i + 1] - 0.1)) / 0.2))  # noqa: E731
        s, p = self.schilder, self.punkte
        s["paar"].setzen((X[1], -0.3, p[1] - 0.45), (-0.20, 0.60), an(1, 0.5, z[1] + 1.6))
        s["feder"].setzen((X[3], -0.2, 3.1), (0.20, 0.60), an(1, 1.9))
        s["trenn"].setzen((X[3], -0.32, p[3]), (0.16, 0.60), an(2, 0.7))
        s["zu"].setzen((X[1], -0.3, R), (-0.10, 0.60), an(3, 0.6))
        s["hoch"].setzen((X[4], -0.3, p[4]), (0.02, 0.60), an(4, 1.3))
        s["eine"].setzen((X[2], -0.36, R), (0.0, 0.60), an(5, 1.5))
        s["arm"].setzen((3.6, 0.3, -0.2), (0.24, 0.60), an(7, 0.3))
        s["riegel"].setzen((3.4, -2.6, -1.3), (-0.26, 0.30), an(7, 0.8))
