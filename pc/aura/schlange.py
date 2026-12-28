"""Bausteine fuer "In dieser Stadt draengelt niemand vor": Baeckerei, Ritter, Gummischwert, Meteor mit Gesicht, Bergriese, Taube."""
import math

import bpy
import numpy as np
from mathutils import Matrix

import figuren as F
import netz as N
import welt as W
from netz import V, ding, klotz, kugel, leer, licht_stoff, stoff, straehne

R = math.radians
KRUSTE = "#d98a34"


# ---------- Gebaeck ----------
def broetchen(eltern=None, g=1.0, biss=0.0):
    """Goldenes Broetchen mit hellem Schnitt, liegt auf z = 0."""
    e = leer("broetchen", eltern)
    f = lambda p: V((p.x * .165, p.y * .115, (p.z * .095 if p.z > 0 else p.z * .045) + .045)) * (1 + .03 * N.rausch(p, 3))
    o = ding(kugel(1.0, 40, f), stoff(KRUSTE, rau=.42, fleck=.13, glanz=.25), e)
    ding(kugel(1.0, 28, lambda p: V((p.x * .125, p.y * .030, p.z * .022 + .134 - .20 * abs(p.x) ** 2 * .16))), stoff("#f8dca4", rau=.75, fleck=.06), e)
    e.scale = (g,) * 3
    return e


def laib(eltern=None, lang=.42, farbe="#a8622a"):
    e = leer("laib", eltern)
    t = [ding(kugel(1.0, 36, lambda p: V((p.x * lang / 2, p.y * .13, (p.z * .13 if p.z > 0 else p.z * .05) + .05)) * (1 + .03 * N.rausch(p, 3))), stoff(farbe, rau=.55, fleck=.14, glanz=.1), e)]
    for i in range(3):
        t.append(ding(kugel(1.0, 14, lambda p: V((p.x * .018, p.y * .085, p.z * .02))), stoff("#f2d3a0", rau=.8), e, ((i - 1) * lang * .24, 0, .172 - .02 * abs(i - 1)), (0, 0, 28)))
    return N.zusammen(t, "laib").parent


def brezel(eltern=None, g=1.0, dick=.10, gold=False):
    """Brezel in der XZ-Ebene, Mitte bei 0, etwa 1 breit."""
    e = leer("brezel", eltern)
    P = [(-.20, .02, -.36), (-.02, -.05, -.08), (.20, -.03, .12), (.42, 0, .22), (.50, 0, .02), (.36, 0, -.24), (0, 0, -.38), (-.36, 0, -.24), (-.50, 0, .02), (-.42, 0, .22), (-.20, .05, .12), (.02, .05, -.08), (.20, .02, -.36)]
    P = [(x, y, -z) for x, y, z in P]
    st = stoff("#ffc24a", rau=.22, metall=1.0, fleck=.04) if gold else stoff("#b8621e", rau=.3, fleck=.12, glanz=.6)
    ding(straehne(P, dick * 1.5, dick * 1.5, oben=(0, 1, 0), rillen=0, tief=0, spitz=.6, anfang=.6, n=90, s=16, voll=.2), st, e)
    e.scale = (g,) * 3
    return e


class Baeckerei:
    """Laden mit Theke. Lokal schaut er nach -Y: Theke bei y = -1.55, Hauswand bei y = 0, dazwischen steht der Baecker."""

    def __init__(self, ort=(0, -3.55, 0), dreh=180, korb_leer=False):
        self.e = e = leer("baeckerei", None, ort, (0, 0, dreh))
        h = W.haus(5, b=5.2, t=3.6, h=4.7, tuer=False, seiten="lr").parent
        h.parent, h.location = e, (0, 1.85, 0)
        holz, dunkel, creme = stoff("#8a5230", "holz", rau=.5), stoff("#5a3420", "holz", rau=.55), stoff("#f4e4c6", rau=.6, fleck=.05)
        t = []

        def teil(nz, st, ort_, dr=(0, 0, 0)):
            t.append(ding(nz, st, e, ort_, dr))
        teil(klotz(3.9, .08, 2.55, .05, arc=1, flach=1), licht_stoff("#ffb558", 1.3, "ladenlicht"), (0, -.02, 2.15))
        for x in (-2.0, 2.0):
            teil(klotz(.20, .22, 2.9, .2, arc=2, flach=1), dunkel, (x, -.06, 2.1))
        teil(klotz(4.3, .24, .20, .2, arc=2, flach=1), dunkel, (0, -.06, 3.48))
        for z in (1.32, 1.92, 2.50, 3.05):                                        # Regale
            teil(klotz(3.8, .34, .06, .2, arc=1, flach=1), holz, (0, -.20, z))
        r = N.zufall(3)
        for z in (1.35, 1.95, 2.53, 3.08):
            for i in range(8):
                x = -1.65 + i * .47
                b = laib(e, r.uniform(.34, .46), ("#a8622a", "#c27a34", "#8a4c22")[(i + int(z * 3)) % 3]) if (i + int(z * 10)) % 3 else broetchen(e, 1.2)
                b.location, b.rotation_euler = (x, -.22, z + .02), (0, 0, r.uniform(-.3, .3))
        # Theke
        teil(klotz(3.9, .62, .96, .08, arc=2, flach=2), stoff("#2f8f86", "holz", rau=.5), (0, -1.55, .48))
        for i in range(5):
            teil(klotz(.62, .05, .66, .2, arc=2, flach=1), creme, (-1.52 + i * .76, -1.87, .48))
        teil(klotz(4.1, .82, .10, .35, arc=2, flach=1), holz, (0, -1.55, 1.01))
        # Markise
        for x in (-2.05, 2.05):
            teil(N.rohr(.05, .05, 3.15), dunkel, (x, -2.05, 0))
        for i in range(11):
            f = stoff(("#e8453c", "#fff2dc")[i % 2], "tuch", rau=.65, fleck=.05)
            x = -2.05 + i * .41
            teil(klotz(.412, 2.35, .06, .3, arc=1, flach=2), f, (x, -1.12, 3.42), (15, 0, 0))
            teil(kugel(1, 16, lambda p: V((p.x * .205, p.y * .035, p.z * .17))), f, (x, -2.26, 3.08))
        N.zusammen(t, "laden")
        self.schild = brezel(e, 1.35, gold=True)
        self.schild.location = (0, -.55, 4.55)
        # Korb auf der Theke
        k = leer("korb", e, (-.15, -1.62, 1.06))
        ding(N.rohr(.30, .40, .20, 40, zu=False), stoff("#c89048", "strick", rau=.7), k)
        ding(N.rohr(.29, .29, .02, 32), stoff("#a87434", "strick", rau=.8), k)
        ding(straehne([(math.cos(w) * .40, math.sin(w) * .40, .20) for w in [i * 6.2832 / 24 for i in range(25)]], .06, .06, rillen=0, tief=0, spitz=1, anfang=1, n=60, s=8), stoff("#b87e38", "strick", rau=.7), k)
        self.korb = k
        if not korb_leer:
            for i, (x, y, z, d) in enumerate(((-.15, .08, .13, 20), (.15, .10, .13, -30), (0, -.14, .13, 5), (-.04, .04, .24, 60), (.10, -.05, .23, -10))):
                b = broetchen(k, 1.05)
                b.location, b.rotation_euler = (x, y, z), (0, 0, R(d))
        for x in (-1.2, 0, 1.2):
            N.punktlicht((x, -.75, 3.05), "#ffc070", 26, .12, e)


# ---------- Taube ----------
class Taube:
    """Dicke Taube, Fuesse bei 0, schaut nach -Y."""

    def __init__(self, g=1.0, mit=True):
        self.e = leer("taube")
        self.e.scale = (g,) * 3
        gr, dk, hals = stoff("#9aa6bd", rau=.6, fleck=.08), stoff("#4c5673", rau=.6, fleck=.08), stoff("#3aa892", rau=.28, metall=.45, fleck=.25)
        self.k = leer("leib", self.e, (0, 0, .19))
        ding(kugel(1, 32, lambda p: V((p.x * .135, p.y * .20, p.z * .135 + .05 * max(0, -p.y)))), gr, self.k)
        for v in (-1, 1):
            ding(kugel(1, 24, lambda p: V((p.x * .035, p.y * .19, p.z * .095 - .03 * p.y))), stoff("#7d8aa6", rau=.6, fleck=.1), self.k, (v * .125, .04, .01))
            for j in range(2):
                ding(kugel(1, 14, lambda p: V((p.x * .038, p.y * .022, p.z * .085))), dk, self.k, (v * .128, .07 + .06 * j, 0), (18, 0, 0))
            ding(straehne([(v * .05, .0, -.10), (v * .055, .01, -.17), (v * .06, -.01, -.19)], .022, .022, rillen=0, n=6, s=8, spitz=1), stoff("#e8705a", rau=.5), self.k)
            for w in (-28, 0, 28):
                ding(straehne([(v * .06, 0, -.18), (v * .06 + math.sin(R(w)) * .07, -math.cos(R(w)) * .07, -.183)], .020, .016, rillen=0, n=5, s=6, spitz=.4), stoff("#e8705a", rau=.5), self.k)
        ding(kugel(1, 20, lambda p: V((p.x * .075 * (1 + .4 * p.y), p.y * .13, p.z * .022))), dk, self.k, (0, .25, .01), (-12, 0, 0))
        self.h = leer("kopf", self.k, (0, -.13, .10))
        ding(kugel(1, 24, lambda p: V((p.x * .085, p.y * .085, p.z * .12))), hals, self.h, (0, .01, .03))
        ding(kugel(.080, 24), gr, self.h, (0, -.03, .16))
        ding(straehne([(0, -.095, .155), (0, -.14, .145), (0, -.165, .125)], .042, .034, rillen=0, n=8, s=10, spitz=.3, anfang=1), stoff("#f0a83c", rau=.4), self.h)
        for v in (-1, 1):
            ding(kugel(.030, 18), stoff("#ff9a2a", rau=.2, glanz=1.0), self.h, (v * .060, -.065, .180))
            ding(kugel(.018, 14), stoff("#0a0a10", rau=.1, glanz=1.0), self.h, (v * .072, -.082, .182))
            ding(kugel(.006, 8), licht_stoff("#ffffff", 3, "taubenglanz"), self.h, (v * .076, -.096, .190))

    def stell(self, ort, dreh=0, nick=0, kopf=(0, 0), hoch=0):
        self.e.location, self.e.rotation_euler = ort, (0, 0, R(dreh))
        self.k.rotation_euler = (R(nick), 0, 0)
        self.h.rotation_euler = (R(kopf[0]), 0, R(kopf[1]))
        self.h.location.z = .10 + hoch


# ---------- Ritter ----------
class Umhang:
    """Tuch am Ruecken, haengt an den Schultern und weht."""

    def __init__(self, p, farbe="#c8202e", breit=1.0, lang=1.75):
        self.p, self.n, self.m_, self.b, self.lang = p, 22, 26, breit, lang
        n, m = self.n, self.m_
        self.o = ding(N.netz([(0, 0, 0)] * (n * m), [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]), stoff(farbe, "tuch", rau=.6, fleck=.08), p.rumpf)
        s = self.o.modifiers.new("dick", "SOLIDIFY")
        s.thickness = .035
        self.wind(0)

    def wind(self, t, kraft=.4, seit=.0):
        p, k = self.p, []
        for j in range(self.m_):
            v = j / (self.m_ - 1)
            for i in range(self.n):
                u = i / (self.n - 1) * 2 - 1
                b = p.tb * (.46 + .34 * v) * self.b
                f = math.sin(5 * u + 5 * t + 3 * v) * .05 + math.sin(9 * u - 7 * t + 5 * v) * .03
                k += [u * b + seit * kraft * v * v, p.tt / 2 + .05 + .10 * v + v * v * kraft * 1.3 + f * v * (1 + kraft) - .10 * abs(u) ** 3 * (1 - v), p.th - .02 - self.lang * v * (1 - .28 * kraft * v) - .05 * abs(u) ** 2]
        self.o.data.vertices.foreach_set("co", k)
        self.o.data.update()


class Ritter:
    def __init__(self, mass=2.2):
        st, dk, gold = stoff("#c4cde0", rau=.24, metall=1.0, fleck=.06), stoff("#59617a", rau=.34, metall=1.0, fleck=.08), stoff("#ffc24a", rau=.22, metall=1.0, fleck=.05)
        rot = stoff("#c8202e", "haar", rau=.5, fleck=.12, glanz=.2)
        self.p = p = F.Puppe("Ritter", mass=mass, breit=1.42, tief=.62, rumpfh=.96, bein=.84, beind=.38, armd=.35, arm=.44, haut="#efb391", oben=st, hose=dk, aermel=dk, unterarm=st, buendchen=gold, socke=st, schuh="#7c86a0", sohle="#3a4056",
                              kopf=(.74, .64, .70), halsl=.0, halsstoff=dk, iris="#5a7a3a", haarfarbe="#c98a3a", braue="#a86a24", brauendick=.05, auge=.100, augenab=.155, nase=(.13, .12, .12), nasez=-.06, mundh=-.20, ohren=False, wimper="#7a4a28")
        y = -p.kt / 2
        ding(klotz(p.kb * 1.15, p.kt * 1.02, p.kh * 1.12, .40, arc=5, flach=6), st, p.kopf, (0, .095, .03))                                  # Helm
        ding(klotz(p.kb * 1.19, p.kt * .98, .09, .45, arc=3, flach=4), gold, p.kopf, (0, .085, .235))
        ding(klotz(.09, p.kt * 1.06, p.kh * .62, .45, arc=3, flach=4), gold, p.kopf, (0, .10, .16))
        self.v = leer("visier", p.kopf, (0, .02, .10))                                                                                       # Visier, Drehpunkt an den Schlaefen
        f = lambda q: V((q.x, q.y - .10 * max(0, 1 - (q.x / .42) ** 2) - .05 * max(0, .5 - abs(q.z + .05) * 2), q.z))
        ding(klotz(p.kb * 1.20, .16, p.kh * .80, .42, f, arc=4, flach=8), st, self.v, (0, y - .06, -.12))
        ding(klotz(p.kb * .86, .05, .075, .45, lambda q: V((q.x, q.y - .13 * max(0, 1 - (q.x / .42) ** 2), q.z)), arc=3, flach=8), stoff("#0b0b12", rau=.9), self.v, (0, y - .125, .02))
        for i in range(5):
            ding(klotz(.028, .05, .20, .45, arc=2, flach=2), stoff("#0b0b12", rau=.9), self.v, ((i - 2) * .095, y - .262 + .02 * abs(i - 2) ** 2, -.24))
        for v in (-1, 1):
            ding(kugel(.085, 20), gold, p.kopf, (v * p.kb * .60, .02, .10))
        self.auge = [ding(kugel(1, 18, lambda q: V((q.x * .052, q.y * .02, q.z * .026))), licht_stoff("#ffb02a", 14, "ritterauge"), self.v, (v * .150, y - .262, .02)) for v in (-1, 1)]
        t = []                                                                                                                               # Federbusch
        for i in range(9):
            a = (i - 4) * .055
            t.append(ding(straehne([(a * .3, -.02, .40), (a, .02, .62 + .05 * math.sin(i * 2)), (a * 1.6, .26, .74 - .02 * abs(i - 4)), (a * 2.2, .52, .52), (a * 2.6, .62 + .03 * (i % 3), .22)], .17, .13, oben=(0, -1, .4), rillen=3), rot, p.kopf))
        self.busch = N.zusammen(t, "busch")
        for s, (u, w, v) in p.arme.items():
            ding(kugel(1, 28, lambda q: V((q.x * .27, q.y * .27, q.z * .21))), st, u, (v * .01, 0, .0))
            ding(kugel(1, 24, lambda q: V((q.x * .285, q.y * .285, q.z * .07))), gold, u, (v * .01, 0, -.09))
            ding(kugel(.20, 22), st, w, (0, 0, .02))
        ding(klotz(p.tb * 1.0, p.tt * 1.05, .12, .3), stoff("#4a2714", "leder", rau=.45), p.rumpf, (0, 0, .10))
        ding(klotz(.24, .07, .18, .3), gold, p.rumpf, (0, -p.tt / 2 - .03, .10))
        ding(klotz(p.tb * .84, .16, .60, .45, arc=4, flach=6), st, p.rumpf, (0, -p.tt / 2 + .015, .56))
        br = brezel(p.rumpf, .40, .13, gold=True)
        br.location = (0, -p.tt / 2 - .10, .58)
        self.tuch = Umhang(p)

    def visier(self, auf):
        """0 = zu, 1 = offen (Gesicht frei)."""
        self.v.rotation_euler = (R(-98 * auf), 0, 0)
        self.v.location = (0, .02 + .0 * auf, .10 + .10 * auf)
        for a in self.auge:
            a.hide_render = auf > .25


class Schwert:
    """Schwert, dessen Klinge sich wie Gummi biegen kann. Griff bei 0, Klinge entlang +Z, biegt sich in Richtung +Y."""

    def __init__(self, lang=1.7, breit=.17):
        self.e, self.L, self.b, self.n = leer("schwert"), lang, breit, 110
        fl = [tuple(j * 4 + a for a in (i, (i + 1) % 4)) + tuple((j + 1) * 4 + a for a in ((i + 1) % 4, i)) for j in range(self.n) for i in range(4)]
        self.m = N.netz([(0, 0, 0)] * (4 * (self.n + 1)), fl, False)
        self.o = ding(self.m, stoff("#e4ebfa", rau=.14, metall=1.0, fleck=.03, leucht=.05), self.e)
        gold = stoff("#ffc24a", rau=.22, metall=1.0, fleck=.05)
        ding(klotz(.56, .11, .10, .45, arc=3, flach=4), gold, self.e, (0, 0, .02))
        for v in (-1, 1):
            ding(kugel(.075, 18), gold, self.e, (v * .28, 0, .02))
        ding(N.rohr(.045, .045, .30), stoff("#5a2a1a", "leder"), self.e, (0, 0, -.30))
        ding(kugel(.085, 20), gold, self.e, (0, 0, -.33))
        self.bieg(lambda u: 0)

    def bieg(self, w):
        """w(u): Winkel in Grad entlang der Klinge, u = 0 am Griff, 1 an der Spitze."""
        p, k, d = V((0, 0, .05)), [], self.L / self.n
        for i in range(self.n + 1):
            u = i / self.n
            a = R(w(u))
            t, q = V((0, math.sin(a), math.cos(a))), V((0, math.cos(a), -math.sin(a)))
            b = self.b / 2 * (1 if u < .82 else max(.02, (1 - u) / .18) ** .8)
            for x, y in ((-b, 0), (0, -.024), (b, 0), (0, .024)):
                k += list(p + V((x, 0, 0)) + q * y * (b / self.b * 2))
            p = p + t * d
        self.m.vertices.foreach_set("co", k)
        self.m.update()

    def zeig(self, p, richtung, bieg=(0, 0, 1), s="r", ab=(0, -.02, -.19), g=None):
        """Griff in der Hand, Klinge zeigt nach richtung und biegt sich nach bieg (Weltachsen)."""
        bpy.context.view_layer.update()
        z = V(richtung).normalized()
        y = V(bieg) - z * z.dot(V(bieg))
        y = y.normalized()
        x = y.cross(z)
        g = g or p.a.get("mass", 1)
        self.e.matrix_world = Matrix.Translation(p.haende[s].w.matrix_world @ V(ab)) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Scale(g, 4)

    def halt(self, p, ziel, richtung, bieg=(0, 0, 1), s="r", **w):
        """Pose so, dass die Hand (moeglichst) am Weltpunkt ziel ist, dann Schwert hinein."""
        p.pose(**w)
        bpy.context.view_layer.update()
        p.pose(**dict(w, **{s: p.rumpf.matrix_world.inverted() @ V(ziel)}))
        self.zeig(p, richtung, bieg, s)

    def in_hand(self, p, s="r", dr=(90, 0, 0), ab=(0, -.02, -.19)):
        bpy.context.view_layer.update()
        self.e.matrix_world = p.haende[s].w.matrix_world @ Matrix.Translation(ab) @ (Matrix.Rotation(R(dr[2]), 4, "Z") @ Matrix.Rotation(R(dr[1]), 4, "Y") @ Matrix.Rotation(R(dr[0]), 4, "X"))


# ---------- Meteor mit Gesicht ----------
class MeteorMann:
    """Der Brocken: aussen Glut und Flammen, vorn ein Gesicht, das erst boese und dann ganz klein wird."""

    def __init__(self, r=2.0, flamme=None, glut=3.0):
        self.r = r
        self.e = leer("meteormann")
        self.fels = W.brocken(r, glut, 5)
        self.fels.parent = self.e
        self.fels.rotation_euler = (0, 0, R(200))
        self.kraft = [n for n in self.fels.active_material.node_tree.nodes if n.type == "MATH" and n.operation == "MULTIPLY"][-1]
        self.glut = glut
        g = leer("gesicht", self.e, (0, -r * .46, r * .08))
        g.scale = (r * 1.75,) * 3
        a = dict(name="meteor", iris="#ff8a1e", auge=.105, augenab=.17, haarfarbe="#1c1216", braue="#1c1216", brauendick=.075, lippe="#2a1016", wimper="#1c1216", irisw=30, _haut=stoff("#5a434a", "fels", rau=.9, fleck=.15))
        self.g = F.Gesicht(g, -.40, a)
        self.fl = []
        if flamme:
            self.fl = [flamme("#ff7a1e", "#d42a10", 1.8, 7.5 * r, 1.62 * r, .85, 1.0), flamme("#ffb43c", "#ff5a14", 2.6, 5.2 * r, 1.36 * r, .9, 1.2), flamme("#fff0b0", "#ffa030", 3.4, 3.2 * r, 1.16 * r, .9, 1.4)]
        self.dampf = []
        z = N.zufall(5)
        for i in range(9):
            self.dampf.append((ding(kugel(1, 18, lambda p, i=i: p * (1 + .2 * N.rausch(p + V((i, 0, 0)), 1.6))), W.rauch("#e8dcea", .42, 1.3, .3)), z.uniform(-.7, .7), z.uniform(-.2, .5), z.random()))

    def stell(self, t, ort, flug=(0, -1, -.4), brennt=1.0, dampf=0.0, neig=(0, 0, 0), gesicht=None, mass=1.0):
        self.e.location, self.e.rotation_euler, self.e.scale = ort, [R(w) for w in neig], (mass,) * 3
        self.kraft.inputs[1].default_value = self.glut * (.12 + .88 * brennt)
        q = (-V(flug)).to_track_quat("Z", "Y").to_euler()
        for i, f in enumerate(self.fl):
            f.hide_render = brennt < .03
            f.location, f.rotation_euler = ort, q
            s = mass * (.35 + .65 * min(1, brennt))
            f.scale = (s * (1 + .06 * math.sin(t * 31 + i * 2)), s * (1 + .06 * math.sin(t * 27 + i)), mass * max(.02, brennt) * (1 + .14 * math.sin(t * 23 + i * 1.7)))
            f.active_material.node_tree.nodes["zeit"].outputs[0].default_value = t * (1.6 + .5 * i)
        for o, x, y, a in self.dampf:
            u = (a + t * .55) % 1
            o.hide_render = dampf <= .02
            o.location = V(ort) + V((x * self.r, y * self.r, self.r * (.75 + 1.7 * u))) * mass
            o.scale = (self.r * mass * (.16 + .42 * u),) * 3
            o.active_material.node_tree.nodes["sicht"].outputs[0].default_value = dampf * math.sin(math.pi * u)
        if gesicht:
            self.g.setzen(**gesicht)


# ---------- Bergriese ----------
class Riese:
    """Ein Berg, der aufsteht: Haut wie Fels, Bart aus Moos, Wald als Haar."""

    def __init__(self, mass=56):
        self.p = p = F.Puppe("Riese", mass=mass, breit=1.40, tief=.66, rumpfh=.98, bauch=.10, bein=.78, beind=.42, armd=.36, arm=.46, haut="#a58c86", oben=stoff("#5f7a3c", "gras", rau=.95, zweite="#b0943c"), hose=stoff("#6a5a5e", "fels", rau=.95), aermel=stoff("#a58c86", "fels", rau=.85, fleck=.1),
                             kopf=(.86, .74, .76), halsl=-.06, iris="#ffb02a", irisglut=False, haarfarbe="#4f6b30", braue="#4f6b30", brauendick=.085, auge=.105, augenab=.175, augenh=.07, nase=(.22, .22, .20), nasez=-.055, mundh=-.30, lippe="#6a4a4a", wimper="#4a3a3a", schuh="#6a5a5e", sohle="#4a3e44")
        moos, moos2 = stoff("#55752f", "gras", rau=.95, zweite="#a89a3a"), stoff("#6b8a3a", "gras", rau=.95, zweite="#c0a040")
        y, t, z = -p.kt / 2, [], N.zufall(4)
        for i in range(11):                                                 # Bart
            w = (i - 5) / 5
            x = w * .40
            t.append(ding(straehne([(x, y + .02 + .22 * abs(w) ** 2, -.20 + .20 * abs(w) ** 2 - .27 * max(0, 1 - 1.9 * w * w)), (x * 1.05, y - .10 + .20 * abs(w) ** 2, -.36 - .16 * max(0, 1 - 1.9 * w * w)), (x * .85, y - .10 + .14 * abs(w), -.62 - .16 * (1 - abs(w))), (x * .7, y - .02, -.68 - .26 * (1 - abs(w)))], .20, .15, oben=(0, -1, .2), rillen=3), (moos, moos2)[i % 2], p.kopf))
        for v in (-1, 1):
            t.append(ding(straehne([(0, y - .08, -.150), (v * .16, y - .10, -.165), (v * .32, y - .04, -.21), (v * .40, y + .04, -.32)], .10, .08, oben=(0, -1, .2), rillen=3, anfang=.8), moos2, p.kopf))
        t.append(ding(klotz(p.kb * 1.10, p.kt * 1.06, .30, .45, lambda q: q * (1 + .10 * N.rausch(q, 3)), arc=4, flach=8), moos, p.kopf, (0, .03, p.kh / 2 - .02)))
        for v in (-1, 1):
            t.append(ding(klotz(.46, .52, .24, .48, lambda q: q * (1 + .12 * N.rausch(q, 4)), arc=4, flach=6), moos2, p.rumpf, (v * p.tb * .50, .02, p.th - .02)))
        N.zusammen([o for o in t if o.parent == p.kopf], "moos")
        for o in p.g.mund_o.values():                                       # Mund vor den Bart
            o.location.y -= .06
        def wald(eltern, n, ort, saat):
            z = N.zufall(saat)
            for i in range(n):
                x, y_, h = ort(z)
                b = W.baum((x, y_, h), z.uniform(.040, .070), ("#4f7a34", "#6f8f3a", "#b0782f")[i % 3], i % 5)
                (b.parent or b).parent = eltern
        wald(p.kopf, 26, lambda z: (z.uniform(-.40, .40), z.uniform(-.28, .32), p.kh / 2 + .10), 2)
        moosr = ding(klotz(1.06, .20, .80, .4, lambda q: q * (1 + .16 * N.rausch(q, 3)), arc=5, flach=10), moos2, p.rumpf, (0, p.tt / 2 - .01, .52))
        ding(klotz(.80, .24, .66, .5, lambda q: q * (1 + .14 * N.rausch(q, 3.5)), arc=5, flach=10), moos, p.kopf, (0, p.kt / 2 - .02, .04))
        wald(p.rumpf, 22, lambda z: (z.uniform(-.46, .46), p.tt / 2 + z.uniform(.04, .09), z.uniform(.12, .86)), 11)
        wald(p.kopf, 9, lambda z: (z.uniform(-.34, .34), p.kt / 2 + z.uniform(.06, .10), z.uniform(-.20, .24)), 12)
        for v in (-1, 1):
            wald(p.rumpf, 7, lambda z, v=v: (v * z.uniform(.40, .66), z.uniform(-.15, .20), p.th + .06), 7 + v)


def riese_rede(o, z, weit=1.0):
    return dict(mund=(.17 + .07 * z + .03 * o, .02 * o, .03 + .24 * o * weit), zaehne=1 if o > .3 else 0)


def muetze(p):
    """Baeckermuetze und Schuerze fuer Bram."""
    we = stoff("#fff8ec", "tuch", rau=.75, fleck=.03)
    ding(N.rohr(.34, .36, .22, 40, form=lambda q, u, c: V((q.x, q.y * .92, q.z))), we, p.kopf, (0, .03, .27))
    ding(kugel(1, 40, lambda q: V((q.x * .47, q.y * .43, q.z * .22)) * (1 + .05 * math.sin(7 * math.atan2(q.y, q.x)))), we, p.kopf, (0, .03, .58))
    ding(klotz(p.tb * .80, .06, .74, .3, lambda q: V((q.x * (1 - .22 * max(0, q.z)), q.y - .10 * max(0, math.cos(q.z * 3.0)), q.z)), arc=3, flach=8), we, p.rumpf, (0, -p.tt / 2 - .03, .42))


ORTE = [(.62, 1.55), (1.02, 3.0), (1.62, 4.45), (2.02, 5.9)]
RITTER_ORT, METEOR_ORT, RIESE_ORT = (2.75, 9.2), (-.6, 14.5, 4.3), (-2, 150)
SCHRECK = dict(lid=(66, 66), unterlid=(-78, -78), braue=(-16, -16), brauez=(.05, .05), mund=(.09, -.02, .13), zaehne=0)


class Schlange:
    """Die Wartenden hinter dem Helden. Stimmung: ruhig, schreck, hoch (schauen nach oben), wind."""

    def __init__(self, n=4, ab=0):
        self.l = [F.leute((0, 1, 4, 3, 5, 6)[i + ab]) for i in range(n)]

    def stell(self, t, art="ruhig", staerke=1.0, hop=0.0, blick=0, neben=0.0, puls=None):
        for i, p in enumerate(self.l):
            x, y = ORTE[i]
            a = i * 1.7
            w = dict(ort=(x + neben * (.25 + .1 * i), y, max(0, hop * math.sin(math.pi * ((t * 2.6 + .13 * i) % 1)))), dreh=6 * math.sin(a) + blick, hoch=-.012 + .012 * math.sin(t * 2.2 + a), kopf=(0, 0, 10 * math.sin(t * .9 + a * 2)))
            g = dict(lid=(24, 24), unterlid=(-60, -60), braue=(2, 2), mund=(.09, .012, 0))
            if art == "schreck":
                q = staerke
                w.update(kopf=(-8 * q, 4 * math.sin(t * 9 + a), 14 * math.sin(a * 3)), neig=(-8 * q, 0, 0), l=(-.42, -.42, .92 + .02 * math.sin(t * 23 + i)), r=(.42, -.42, .92 + .02 * math.sin(t * 21 + i)), handl="krall", handr="krall")
                g = SCHRECK
            elif art == "hoch":
                w.update(kopf=(-30 * staerke, 0, 160 * 0 + 12 * math.sin(a * 3)), neig=(-6 * staerke, 0, 0))
                g = SCHRECK
            elif art == "wind":
                q = staerke
                w.update(neig=(26 * q, 8 * math.sin(t * 13 + a) * q, 0), kopf=(-14 * q, 0, 6 * math.sin(t * 17 + a)), l=(-.62, -.55, .80 + .06 * math.sin(t * 25 + a)), r=(.62, -.55, .80 + .06 * math.sin(t * 23 + a)), handl="flach", handr="flach", fl=(-.2, -.22, 0), fr=(.2, .30, 0))
                g = dict(SCHRECK, lid=(-20, -20), unterlid=(-10, -10), mund=(.15, -.05, .10), zaehne=1)
            p.pose(**w)
            p.g.setzen(**g)
