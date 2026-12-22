"""Die Figur: großer runder Kopf, Jacke, Arme und Beine mit Gelenken. Posen und Gefühle kommen aus Formeln, nichts Fremdes.

Wortschatz für Skripte: TUT (was die Figur macht), GEFUEHLE (Gesicht), HUETE, HAARE.
"""
import math

import formen
from formen import k

TUT = ("steht", "geht", "rennt", "schleicht", "winkt", "zeigt", "jubelt", "tanzt", "denkt", "traegt", "ruft", "erschrickt", "traurig", "sitzt", "schlaeft",
       "faellt", "klatscht", "schaut", "schuettelt", "verbeugt", "schiebt", "psst")
GEFUEHLE = ("froh", "neutral", "traurig", "schock", "wuetend", "schlau")
HAARE = ("kurz", "lang", "zopf", "dutt", "locken", "keine")
HUETE = ("zylinder", "muetze", "koch", "polizei", "krone", "stroh", "keiner")
BLICKE = {"vorne": 0, "links": -65, "rechts": 65, "hinten": 180}


def _haare(art, f):
    if art == "keine":
        return []
    t = [k("kugel", [0, 0.075, 0.47], [0.79, 0.74, 0.66], f), k("kugel", [-0.15, -0.17, 0.70], [0.36, 0.28, 0.18], f), k("kugel", [0.12, -0.18, 0.715], [0.40, 0.26, 0.18], f)]
    if art == "lang":
        t += [k("kugel", [x, 0.12, 0.14], [0.24, 0.40, 0.66], f) for x in (-0.30, 0.30)] + [k("kugel", [0, 0.26, 0.10], [0.62, 0.26, 0.70], f)]
    if art == "zopf":
        t += [k("kugel", [0, 0.42, 0.52], 0.16, "rot"), k("kugel", [0, 0.50, 0.30], [0.18, 0.20, 0.46], f)]
    if art == "dutt":
        t += [k("kugel", [0, 0.10, 0.86], 0.30, f)]
    if art == "locken":
        t += [k("kugel", [0.34 * math.cos(w), 0.10 + 0.26 * math.sin(w), 0.56 + 0.10 * math.sin(3 * w)], 0.30, f) for w in (i * math.pi / 5 for i in range(11))]
        t += [k("kugel", [x, 0, 0.78], 0.32, f) for x in (-0.2, 0, 0.2)]
    return t


def _hut(art):
    if art == "zylinder":
        return [k("zylinder", [0, 0, 0.72], [0.80, 0.80, 0.05], "schwarz"), k("zylinder", [0, 0, 0.94], [0.52, 0.52, 0.42], "schwarz"), k("zylinder", [0, 0, 0.79], [0.54, 0.54, 0.09], "rot")]
    if art == "muetze":
        return [k("kugel", [0, 0.03, 0.60], [0.82, 0.80, 0.46], "rot"), k("ring", [0, 0.03, 0.57], [0.85, 0.85, 0.12], "weiss"), k("kugel", [0, 0.03, 0.86], 0.17, "weiss")]
    if art == "koch":
        return [k("zylinder", [0, 0, 0.78], [0.56, 0.56, 0.24], "weiss"), k("kugel", [0, 0, 0.98], [0.74, 0.74, 0.36], "weiss")]
    if art == "polizei":
        return [k("zylinder", [0, 0.02, 0.72], [0.72, 0.72, 0.14], "blau"), k("zylinder", [0, 0.0, 0.82], [0.84, 0.84, 0.10], "blau"), k("kugel", [0, -0.28, 0.66], [0.56, 0.42, 0.06], "schwarz"), k("kugel", [0, -0.37, 0.76], [0.12, 0.05, 0.12], "gold")]
    if art == "krone":
        return [k("zylinder", [0, 0, 0.74], [0.56, 0.56, 0.12], "gold")] + [k("kegel", [0.24 * math.cos(w), 0.24 * math.sin(w), 0.86], [0.14, 0.14, 0.18], "gold") for w in (i * math.pi / 3 for i in range(6))]
    if art == "stroh":
        return [k("zylinder", [0, 0, 0.68], [1.08, 1.08, 0.05], "sand"), k("kugel", [0, 0, 0.72], [0.62, 0.62, 0.42], "sand"), k("ring", [0, 0, 0.72], [0.65, 0.65, 0.08], "rot")]
    return []


def _leer(name, eltern, ort=(0, 0, 0)):
    import bpy
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = ort
    e.parent = eltern
    return e


def _bogen(name, breite, hoehe, dick, stoff):
    """Mundlinie als Kurve: hoehe > 0 lächelt, < 0 traurig, 0 gerade."""
    import bpy
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", dick, 3, True
    s = c.splines.new("POLY")
    s.points.add(14)
    for i, p in enumerate(s.points):
        x = -1 + 2 * i / 14
        p.co = (x * breite / 2, 0.10 * (x * breite) ** 2, hoehe * (x * x - 0.5), 1)
    o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    c.materials.append(stoff)
    return o


# Posen: Winkel in Grad. arm = (vor, zur Seite, Ellbogen), bein = (vor, Knie). Positiv „vor“ = nach vorn, „zur Seite“ = vom Körper weg.
def _pose(tut, t, tempo=1.0):
    s = math.sin
    p = {"arml": (4, 9, 12), "armr": (4, 9, 12), "beinl": (0, 0), "beinr": (0, 0), "neig": 0, "roll": 0, "kopf": (0, 0, 0), "hoch": 0.008 * s(2.2 * t), "liegt": 0, "dreh": 0}
    if tut in ("geht", "rennt", "schleicht", "schiebt"):
        f, w = {"geht": (9.5, 34), "rennt": (15.5, 58), "schleicht": (5.5, 24), "schiebt": (7, 28)}[tut]
        c = s(f * t * tempo)
        p["beinl"], p["beinr"] = (w * c, max(0, -c) * w * 1.1 + 6), (-w * c, max(0, c) * w * 1.1 + 6)
        p["arml"], p["armr"] = (-w * 0.9 * c, 8, 28 if tut != "rennt" else 85), (w * 0.9 * c, 8, 28 if tut != "rennt" else 85)
        p["hoch"] = abs(math.cos(f * t * tempo)) * {"geht": 0.045, "rennt": 0.11, "schleicht": 0.02, "schiebt": 0.02}[tut]
        p["neig"] = {"geht": 4, "rennt": 16, "schleicht": 14, "schiebt": 22}[tut]
        if tut == "schleicht":
            p["arml"], p["armr"] = (62 + 10 * c, 14, 80), (62 - 10 * c, 14, 80)
        if tut == "schiebt":
            p["arml"] = p["armr"] = (82, 4, 8)
    elif tut == "winkt":
        p["armr"] = (10, 150 + 16 * s(11 * t), 18)
    elif tut == "zeigt":
        p["armr"], p["kopf"] = (88, 26, 2), (0, 0, 14)
    elif tut == "jubelt":
        h = abs(s(7.5 * t))
        p.update(arml=(12, 152 + 8 * s(15 * t), 14), armr=(12, 152 - 8 * s(15 * t), 14), hoch=0.20 * h, beinl=(0, 26 * h), beinr=(0, 26 * h), kopf=(-10, 0, 0))
    elif tut == "tanzt":
        c = s(8 * t)
        p.update(arml=(30 + 40 * c, 70, 70), armr=(30 - 40 * c, 70, 70), roll=8 * c, hoch=0.05 * abs(c), beinl=(14 * c, 10), beinr=(-14 * c, 10), dreh=16 * s(4 * t), kopf=(0, -8 * c, 0))
    elif tut == "denkt":
        p.update(armr=(62, -14, 118), arml=(28, 2, 70), kopf=(-6, 10 + 3 * s(1.6 * t), 12))
    elif tut == "traegt":
        p.update(arml=(66, -4, 30), armr=(66, -4, 30), hoch=0.01 * s(3 * t))
    elif tut == "ruft":
        p.update(arml=(58, 34, 112), armr=(58, 34, 112), kopf=(-9, 0, 0), neig=6 + 3 * s(9 * t))
    elif tut == "erschrickt":
        z = 2.2 * s(46 * t)
        p.update(arml=(34, 74 + z, 86), armr=(34, 74 - z, 86), neig=-10, hoch=0.10 * math.exp(-5 * t) * abs(s(14 * t)), kopf=(-4, z, 0))
    elif tut == "traurig":
        p.update(arml=(6, 3, 6), armr=(6, 3, 6), neig=12, kopf=(20, 0, 6 * s(1.5 * t)))
    elif tut == "sitzt":
        p.update(beinl=(86, 80), beinr=(86, 80), arml=(34, 4, 44), armr=(34, 4, 44), hoch=-0.06 + 0.006 * s(2 * t), kopf=(0, 3 * s(1.3 * t), 0))
    elif tut == "schlaeft":
        p.update(liegt=90, hoch=0.012 * s(1.8 * t))
    elif tut == "faellt":
        u = min(1.0, t / 0.45)
        p.update(liegt=-88 * u * u, arml=(20, 120, 10), armr=(20, 120, 10), beinl=(26 * (1 - u) + 30, 20), beinr=(12, 34))
    elif tut == "klatscht":
        c = abs(s(12 * t))
        p.update(arml=(70, 16 * c - 12, 42), armr=(70, 16 * c - 12, 42), kopf=(-3, 4 * s(6 * t), 0))
    elif tut == "schaut":
        p["kopf"] = (0, 0, 38 * s(1.9 * t))
        p["dreh"] = 10 * s(1.9 * t)
    elif tut == "schuettelt":
        p.update(kopf=(4, 0, 22 * s(12 * t)), arml=(8, 34, 60), armr=(8, 34, 60))
    elif tut == "verbeugt":
        p.update(neig=38 * min(1, t / 0.4), armr=(40, -10, 80), arml=(-30, 10, 10))
    elif tut == "psst":
        p.update(armr=(84, -22, 112), neig=10, kopf=(3, 6, 0))
    return p


def _mische(a, b, u):
    return {n: tuple(x + (y - x) * u for x, y in zip(a[n], b[n])) if isinstance(a[n], tuple) else a[n] + (b[n] - a[n]) * u for n in b}


class Figur:
    """aussehen: {"jacke", "hose", "haare", "haarfarbe", "hut", "haut", "groesse", "brille", "bart"}"""

    def __init__(self, name, aussehen=None):
        a = aussehen or {}
        g, haut, jacke, hose = formen.gruppe, a.get("haut", "haut"), a.get("jacke", "blau"), a.get("hose", "grau")
        self.wurzel = g([], name)
        self.mass = {"kind": 0.72, "klein": 0.86, "gross": 1.12}.get(a.get("groesse"), 1.0)
        self.kippe = _leer(name + "-kippe", self.wurzel)
        self.huefte = _leer(name + "-huefte", self.kippe, (0, 0, 0.52))
        self.rumpf = _leer(name + "-rumpf", self.huefte)
        for t in [k("kugel", [0, 0, 0.30], [0.60, 0.42, 0.72], jacke), k("kugel", [0, 0, 0.10], [0.62, 0.44, 0.40], jacke), k("zylinder", [0, 0, -0.03], [0.50, 0.36, 0.12], hose),
                  k("kiste", [0, -0.205, 0.24], [0.022, 0.03, 0.42], "weiss"), k("ring", [0, 0, 0.555], [0.34, 0.34, 0.10], jacke)]:
            formen.teil(t, self.rumpf)
        self.arme, self.beine = {}, {}
        for seite, v in (("l", -1), ("r", 1)):
            schulter = _leer(f"{name}-schulter{seite}", self.rumpf, (v * 0.27, 0, 0.47))
            formen.teil(k("kugel", [0, 0, -0.11], [0.17, 0.17, 0.34], jacke), schulter)
            ellbogen = _leer(f"{name}-ellbogen{seite}", schulter, (0, 0, -0.23))
            formen.teil(k("kugel", [0, 0, -0.09], [0.155, 0.155, 0.30], jacke), ellbogen)
            formen.teil(k("kugel", [0, 0, -0.25], 0.155, haut), ellbogen)
            self.arme[seite] = (schulter, ellbogen, v)
            bein = _leer(f"{name}-bein{seite}", self.huefte, (v * 0.125, 0, 0))
            formen.teil(k("kugel", [0, 0, -0.11], [0.19, 0.19, 0.36], hose), bein)
            knie = _leer(f"{name}-knie{seite}", bein, (0, 0, -0.25))
            formen.teil(k("kugel", [0, 0, -0.08], [0.165, 0.165, 0.30], hose), knie)
            formen.teil(k("kugel", [0, -0.05, -0.215], [0.18, 0.31, 0.13], a.get("schuhe", "weiss")), knie)
            self.beine[seite] = (bein, knie)
        self.hand = _leer(name + "-hand", self.arme["r"][1], (0, 0, -0.27))
        self.kopf = _leer(name + "-kopf", self.rumpf, (0, 0, 0.56))
        formen.teil(k("kugel", [0, 0, 0.36], [0.76, 0.72, 0.74], haut), self.kopf)
        for v in (-1, 1):
            formen.teil(k("kugel", [v * 0.375, 0.01, 0.34], [0.10, 0.13, 0.17], haut), self.kopf)
            formen.teil(k("kugel", [v * 0.24, -0.285, 0.235], [0.13, 0.05, 0.08], "rosa"), self.kopf)
        formen.teil(k("kugel", [0, -0.365, 0.315], [0.075, 0.07, 0.065], haut), self.kopf)
        for t in _haare(a.get("haare", "kurz"), a.get("haarfarbe", "braun")) + _hut(a.get("hut", "keiner")):
            formen.teil(t, self.kopf)
        if a.get("brille"):
            for v in (-1, 1):
                formen.teil(k("ring", [v * 0.135, -0.372, 0.385], [0.21, 0.21, 0.025], "schwarz", [90, 0, 0]), self.kopf)
            formen.teil(k("kiste", [0, -0.382, 0.385], [0.06, 0.02, 0.02], "schwarz"), self.kopf)
        if a.get("bart"):
            formen.teil(k("kugel", [0, -0.19, 0.11], [0.52, 0.30, 0.26], a.get("haarfarbe", "weiss")), self.kopf)
        schwarz = formen.stoff("schwarz")
        self.augen, self.brauen = [], []
        for v in (-1, 1):
            auge = _leer(f"{name}-auge{v}", self.kopf, (v * 0.135, -0.330, 0.385))
            formen.teil(k("kugel", [0, 0, 0], [0.105, 0.06, 0.155], "schwarz"), auge)
            formen.teil(k("kugel", [0.018, -0.026, 0.036], 0.036, "weiss"), auge)
            self.augen.append(auge)
            self.brauen.append((formen.teil(k("kiste", [v * 0.14, -0.338, 0.515], [0.15, 0.03, 0.034], "grau" if a.get("haarfarbe") in ("weiss", "hellgrau", "gelb") else a.get("haarfarbe", "braun")), self.kopf), v))
        self.mund = {"froh": _bogen("froh", 0.20, 0.07, 0.013, schwarz), "traurig": _bogen("traurig", 0.17, -0.06, 0.013, schwarz), "neutral": _bogen("neutral", 0.12, 0.0, 0.013, schwarz)}
        for o in self.mund.values():
            o.parent, o.location = self.kopf, (0, -0.352, 0.205)
        self.offen = formen.teil(k("kugel", [0, -0.335, 0.20], [0.16, 0.06, 0.14], "schwarz"), self.kopf)
        formen.teil(k("kugel", [0, -0.024, -0.035], [0.10, 0.03, 0.06], "rot"), self.offen)
        self.alle = [o for o in self._kinder(self.wurzel) if o.type != "EMPTY"]
        self.sichtbar(False)

    def _kinder(self, o):
        for c in o.children:
            yield c
            yield from self._kinder(c)

    def sichtbar(self, an):
        for o in self.alle:
            o.hide_render = not an
        self.an = an

    def setzen(self, tut, t, ort=(0, 0, 0), dreh=0.0, gefuehl="froh", sprich=0.0, zufall=0.0):
        """Pose für die Zeit t seit Szenenbeginn. sprich: 0 bis 1, wie weit der Mund offen ist."""
        r = math.radians
        ziel = _pose(tut, t + zufall)
        # aus dem Stand in die Pose, mit leichtem Überschwingen (die erste Pose im Video steht sofort)
        u = 1 - math.exp(-9 * (t + 0.06)) * math.cos(11 * t)
        p = ziel if tut in ("geht", "rennt", "schleicht", "schiebt", "faellt", "schlaeft", "sitzt") else _mische(_pose("steht", t + zufall), ziel, u)
        self.wurzel.location, self.wurzel.scale = ort, (self.mass,) * 3
        self.wurzel.rotation_euler = (0, 0, r(dreh + p["dreh"]))
        self.kippe.rotation_euler = (r(p["liegt"]), 0, 0)
        self.kippe.location = (0, 0, 0.24 * abs(math.sin(r(p["liegt"]))))
        self.huefte.location = (0, 0, 0.52 + p["hoch"])
        self.rumpf.rotation_euler = (r(p["neig"]), r(p["roll"]), 0)
        nick, roll, seit = p["kopf"]
        self.kopf.rotation_euler = (r(nick - 0.6 * p["neig"]), r(roll), r(seit))
        for s in "lr":
            schulter, ellbogen, v = self.arme[s]
            vor, seite, knick = p["arm" + s]
            schulter.rotation_euler = (r(-vor), r(-v * seite), 0)
            ellbogen.rotation_euler = (r(-knick), 0, 0)
            bein, knie = self.beine[s]
            bein.rotation_euler = (r(-p["bein" + s][0]), 0, 0)
            knie.rotation_euler = (r(p["bein" + s][1]), 0, 0)
        # Gesicht
        gross = {"schock": 1.28, "schlau": 0.72, "wuetend": 0.80}.get(gefuehl, 1.0)
        blink = (t + 3.7 * zufall) % 2.9
        zu = 0.12 if tut == "schlaeft" or (blink < 0.12 and t > 0.3) else 1.0
        for a in self.augen:
            a.scale = (1.0 if gross >= 1 else 1.05, 1, gross * zu)
        for o, v in self.brauen:
            o.location.z = 0.515 + {"schock": 0.04, "wuetend": -0.035, "traurig": 0.02, "schlau": 0.05 if v > 0 else -0.015}.get(gefuehl, 0)
            o.rotation_euler = (0, r(-v * {"wuetend": 20, "traurig": -20, "schlau": -6}.get(gefuehl, -5)), 0)
        offen = max(sprich, {"schock": 0.95}.get(gefuehl, 0.0))
        linie = {"schock": "", "wuetend": "traurig", "schlau": "froh"}.get(gefuehl, gefuehl)
        for name, o in self.mund.items():
            o.hide_render = not self.an or offen > 0.12 or name != linie
        self.offen.hide_render = not self.an or offen <= 0.12
        for c in self.offen.children:
            c.hide_render = self.offen.hide_render
        self.offen.scale = (0.75 + 0.35 * offen, 1, 0.35 + 0.95 * offen)
