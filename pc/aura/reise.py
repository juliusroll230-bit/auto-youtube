"""Bausteine fuer die Reise durch die Kuehlschraenke: Strudel, Eishalle, Drache, Lavawelt, Milchstrasse, Kueche. Alles eigene Formen und Stoffe."""
import math

import bpy
import numpy as np

import effekte as X
import netz as N
import welt as W
from effekte import _dunstig, _neu, dreh
from netz import V, ding, hexf, klotz, kugel, leer, licht_stoff, rohr, stoff, straehne

R = math.radians


def wert(o, name, x):
    for m in o.data.materials:
        n = m.node_tree.nodes.get(name)
        if n:
            n.outputs[0].default_value = x


# ---------- Strudel ----------
def strudel_stoff(farben=("#050a3c", "#1450e0", "#25d8ff", "#eaffff"), dreh_=1.3, kraft=1.6, laenge=1.0, arme=3):
    """Leuchtender Wirbel um die Y-Achse. Knoten 'zeit' und 'kraft'."""
    m, k = _neu("strudel")
    ko = k("TexCoord").outputs["Object"]
    s = k("SeparateXYZ", {0: ko})
    ze, kr = k("Value"), k("Value")
    ze.name, kr.name = "zeit", "kraft"
    kr.outputs[0].default_value = kraft
    y = k.rechne("DIVIDE", s.outputs[1], laenge)
    w = k.rechne("ADD", k.rechne("MULTIPLY", y, dreh_), k.rechne("MULTIPLY", ze.outputs[0], 2.2))
    q = k("VectorRotate", {"Vector": k("CombineXYZ", {0: s.outputs[0], 1: 0.0, 2: s.outputs[2]}).outputs[0], "Angle": w}, rotation_type="Y_AXIS").outputs[0]
    q = k("VectorMath", {0: q}, operation="NORMALIZE").outputs[0]
    z = k("SeparateXYZ", {0: q})
    p = k("CombineXYZ", {0: k.rechne("MULTIPLY", z.outputs[0], 1.5), 1: k.rechne("SUBTRACT", k.rechne("MULTIPLY", y, .55), k.rechne("MULTIPLY", ze.outputs[0], 1.4)), 2: k.rechne("MULTIPLY", z.outputs[2], 1.5)}).outputs[0]
    n = k("TexNoise", {"Vector": p, "Scale": 1.5, "Detail": 7.0, "Roughness": .60, "Distortion": .9}).outputs[0]
    wi = k("Math", {0: z.outputs[0], 1: z.outputs[2]}, operation="ARCTAN2").outputs[0]
    ar = k.rechne("SINE", k.rechne("ADD", k.rechne("MULTIPLY", wi, float(arme)), k.rechne("MULTIPLY", n, 5.0)))
    g = k.rechne("ADD", k.rechne("MULTIPLY", n, .95), k.rechne("MULTIPLY", ar, .11))
    c = k.rampe(g, [(.30, hexf(farben[0])), (.48, hexf(farben[1])), (.62, hexf(farben[2])), (.80, hexf(farben[3]))], "EASE")
    st = k.rampe(g, [(.30, (.25,) * 3), (.55, (.55,) * 3), (.80, (1.7,) * 3)])
    k.l.new(k("Emission", {0: c, 1: k.rechne("MULTIPLY", st, kr.outputs[0])}).outputs[0], k("OutputMaterial").inputs[0])
    return m


def trichter(b, h, tief, st, enge=.16, n=30):
    """Vom Rechteck (Kuehlschrank) in einen runden Schlund, nach +Y. Mitte vorn bei 0."""
    s, P, F = 72, [], []
    for i in range(n + 1):
        u = i / n
        for j in range(s):
            a = 2 * math.pi * j / s
            c, d = math.cos(a), math.sin(a)
            q = 1 / max(abs(c), abs(d))
            e = min(1, u * 2.2)
            r = q * (1 - e) + e
            g = 1 - (1 - enge) * (1 - (1 - u) ** 1.8)
            P.append((c * r * b / 2 * g, tief * u, d * r * (h / 2 * (1 - e) + b / 2 * 1.25 * e) * g))
    for i in range(n):
        F += [(i * s + j, (i + 1) * s + j, (i + 1) * s + (j + 1) % s, i * s + (j + 1) % s) for j in range(s)]
    o = ding(N.netz(P, F), st)
    ding(kugel(1), licht_stoff("#f4ffff", 5, "schlund"), o, (0, tief, 0)).scale = (b * enge * .55, .05, b * enge * .55)
    return o


def tunnel(st, r=3.4, l=90, y0=-14):
    ph = lambda y: (math.sin(y * .07) * 1.2, math.cos(y * .055) * 1.0 - 1)
    f = lambda p, u, c: V((p.x + ph(p.z)[0] * max(0, p.z - 8) * .06, p.z + y0, p.y + ph(p.z)[1] * max(0, p.z - 8) * .06))
    o = ding(rohr(r, r, l, 64, False, f, 70), st)
    o.visible_shadow = False
    return o


class Schwarm:
    """Viele kleine Dinge in einem Netz, jedes Bild neu gesetzt (schnell)."""

    def __init__(self, n, st, form=None, saat=1):
        f = form or kugel(1, 6)
        v = np.array([x.co for x in f.vertices])
        fl = [tuple(p.vertices) for p in f.polygons]
        self.v, self.n = v, n
        self.o = ding(N.netz([(0, 0, 0)] * (len(v) * n), [tuple(i + k * len(v) for i in p) for k in range(n) for p in fl]), st)
        self.r = np.random.default_rng(saat)

    def stell(self, ort, gross, zug=None):
        """zug: Richtung und Laenge der Streckung je Punkt (n x 3) fuer Bewegungs-Striche."""
        g = np.asarray(gross, float).reshape(-1, 1, 1)
        p = self.v[None] * g + np.asarray(ort)[:, None]
        if zug is not None:
            p = p + np.asarray(zug)[:, None] * np.sign(self.v[None, :, 1:2]) * (abs(self.v[None, :, 1:2]) > .3)
        self.o.data.vertices.foreach_set("co", p.ravel())
        self.o.data.update()


# ---------- Kueche ----------
def karton(eltern=None, g=1.0, kaese=False):
    """Milchpackung mit Giebel, Boden bei 0."""
    e = leer("milch", eltern)
    e.scale = (g,) * 3
    w, b = stoff("#fbf8f0", rau=.35, fleck=.02, glanz=.4), stoff("#1f8fe0", rau=.35, fleck=.04, glanz=.4)
    t = [ding(klotz(.30, .30, .50, .08, arc=2), w, e, (0, 0, .25)), ding(klotz(.306, .306, .15, .06, arc=2), b, e, (0, 0, .085))]
    t.append(ding(N.netz([(-.148, -.148, .49), (.148, -.148, .49), (.148, .148, .49), (-.148, .148, .49), (-.148, 0, .66), (.148, 0, .66)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], False), b, e))
    t.append(ding(klotz(.30, .022, .07, .2, arc=2), w, e, (0, 0, .69)))
    t.append(ding(kugel(.075, 24, lambda p: V((p.x, p.y * .12, p.z + max(0, p.z) * .8 * (1 - abs(p.x) / .075)))), stoff("#fff" "fff", rau=.2, glanz=.8, fleck=0), e, (0, -.152, .30)))
    t.append(ding(kugel(.090, 24, lambda p: V((p.x, p.y * .10, p.z + max(0, p.z) * .8 * (1 - abs(p.x) / .09)))), b, e, (0, -.150, .30)))
    N.zusammen(t, "karton")
    return e


class Kuehlschrank:
    """Runder alter Kuehlschrank, Vorderseite nach -Y, Boden bei 0. offen(Grad) dreht die Tuer nach vorn rechts."""

    def __init__(self, farbe="#ff6f59", tief=2.2, strudel=None, b=1.55, h=2.95, t=1.15):
        self.b, self.h = b, h
        e = self.e = leer("kuehlschrank")
        la = stoff(farbe, rau=.22, fleck=.03, glanz=.9)
        cr = stoff("#e8e6ea", rau=.18, metall=1.0, fleck=.03)
        in_ = stoff("#f2fbff", rau=.35, fleck=.02, glanz=.4)
        w = .13
        ox, ob, un = b - 2 * w, h - w, .30
        t_ = []
        for v in (-1, 1):
            t_.append(ding(klotz(w * 1.6, t, h - .16, .45), la, e, (v * (b / 2 - w * .8), 0, h / 2 + .08)))
        t_.append(ding(klotz(b, t, .30, .48), la, e, (0, 0, h - .06)))
        t_.append(ding(klotz(b, t, .30, .45), la, e, (0, 0, .23)))
        for x in (-.55, .55):
            for y in (-.4, .4):
                t_.append(ding(rohr(.05, .07, .12, 16), cr, e, (x, y, 0)))
        N.zusammen(t_, "rahmen")
        self.st = strudel or strudel_stoff(laenge=1.0)
        self.tr = trichter(ox + .06, ob - un + .1, tief, self.st)
        self.tr.parent, self.tr.location = e, (0, -t / 2 + .10, (ob + un) / 2)
        a = self.tuer = leer("tuer", e, (b / 2 - .02, -t / 2 - .02, 0))
        d = .20
        z = [ding(klotz(b, d, h - .18, .46, arc=6), la, a, (-b / 2 + .02, -d / 2, h / 2 + .06)), ding(klotz(b - .16, .07, h - .40, .4), in_, a, (-b / 2 + .02, .02, h / 2 + .06))]
        z.append(ding(straehne([(-b + .20, -d - .01, 1.28), (-b + .19, -d - .12, 1.40), (-b + .19, -d - .12, 1.82), (-b + .20, -d - .01, 1.94)], .07, .06, oben=(1, 0, 0), rillen=0, tief=0, spitz=1, anfang=1), cr, a))
        z.append(ding(klotz(b - .20, .03, .05, .4, arc=2), cr, a, (-b / 2 + .02, -d - .005, 2.30)))
        z.append(ding(klotz(.34, .03, .10, .45, arc=3), cr, a, (-b / 2 + .02, -d - .01, 2.52)))
        for zz, wi in ((.75, .9), (1.35, .9), (1.95, .9)):
            z.append(ding(klotz(b - .30, .22, .05, .3, arc=2), cr, a, (-b / 2 + .02, .14, zz)))
        N.zusammen(z, "tuer")
        # Magnete
        for (x, zz), f, g in (((-.55, 2.05), "#ffd23c", .07), ((-1.0, 2.12), "#4fd0ff", .06), ((-.42, 1.60), "#7ee07a", .06)):
            ding(kugel(g, 18, lambda p: V((p.x, p.y * .4, p.z))), stoff(f, rau=.25, glanz=.7), a, (x, -d - .01, zz))
        ding(klotz(.34, .012, .42, .1, arc=2), stoff("#fff6e0", rau=.8), a, (-.60, -d - .006, 1.78), (0, 5, 0))
        self.licht = N.flaeche((0, -t / 2 + .05, 1.55), (0, -4, 1.5), "#58d8ff", 0, 1.3)
        self.licht.parent = e
        self.licht.visible_camera = False

    def stell(self, t, offen, hell=1.0):
        self.tuer.rotation_euler = (0, 0, R(offen))
        q = min(1, max(0, offen / 45))
        self.st.node_tree.nodes["zeit"].outputs[0].default_value = t
        self.licht.data.energy = 260 * q * hell


def schachboden():
    m, k = _neu("kacheln")
    ko = k("TexCoord").outputs["Object"]
    c = k("TexChecker", {"Vector": ko, "Scale": 1.45, "Color1": (*hexf("#f3e6cc"), 1), "Color2": (*hexf("#2e7f86"), 1)}).outputs[0]
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": .22})
    b.inputs["Coat Weight"].default_value = .4
    k.l.new(b.outputs[0], k("OutputMaterial").inputs[0])
    return m


def kueche(loch=True, nacht=True):
    """Kleine warme Kueche. Kuehlschrank steht bei (0, 1.2)."""
    N.himmel(sonne=(-.3, 1, .05), zenit="#0a1040", mitte="#2a2a7a", rand="#7a5aa0", glut="#c07aa0", wolkenlicht="#8a7ac0", wolkendunkel="#20205a", umgebung=.55)
    N.dunst_setzen(400, "#2a2a5a", .2)
    wa = stoff("#e9a85c", "putz", rau=.8, fleck=.05)
    un = stoff("#2f8c88", rau=.45, fleck=.05)
    y = 1.86
    ding(N.netz([(-6, -9, 0), (6, -9, 0), (6, y, 0), (-6, y, 0)], [(0, 1, 2, 3)], False), schachboden())
    def wand(x0, x1, z0, z1, s=wa, yy=y):
        ding(N.netz([(x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1)], [(0, 1, 2, 3)], False), s)
    f0, f1, g0, g1 = -2.85, -1.45, 1.75, 3.25                              # Fenster
    wand(-6, f0, 0, 9), wand(f1, -.62, 0, 9), wand(f0, f1, 0, g0), wand(f0, f1, g1, 9), wand(-.62, .62, 2.9, 9), wand(.62, 6, 0, 9)
    ra = stoff("#fbf3e4", rau=.4)
    t = [ding(klotz(f1 - f0 + .2, .16, .13, .3, arc=2), ra, None, ((f0 + f1) / 2, y - .04, z)) for z in (g0, g1)] + [ding(klotz(.12, .14, g1 - g0, .3, arc=2), ra, None, (x, y - .04, (g0 + g1) / 2)) for x in (f0, f1)]
    t += [ding(klotz(.06, .10, g1 - g0, .3, arc=2), ra, None, ((f0 + f1) / 2, y - .02, (g0 + g1) / 2)), ding(klotz(f1 - f0, .10, .06, .3, arc=2), ra, None, ((f0 + f1) / 2, y - .02, (g0 + g1) / 2))]
    N.zusammen(t, "fenster")
    # Unterschraenke mit Platte, links und rechts
    ho = stoff("#a5643a", "holz", rau=.4, stark=1.2)
    kn = stoff("#ffd77a", rau=.25, metall=1.0, fleck=.05)
    for x0, n in ((-1.62, 3), (1.62, 3)):
        v = 1 if x0 > 0 else -1
        for i in range(n):
            x = x0 + v * i * .92
            ding(klotz(.90, .85, .92, .08, arc=2), un, None, (x, y - .45, .50))
            ding(klotz(.76, .05, .72, .15, arc=2), stoff("#3aa39c", rau=.4, fleck=.05), None, (x, y - .89, .50))
            ding(kugel(.04, 14), kn, None, (x - v * .28, y - .94, .72))
        ding(klotz(n * .92 + .06, .95, .09, .3, arc=2), ho, None, (x0 + v * (n - 1) * .46, y - .47, 1.0))
    # Regal rechts mit Glaesern
    ding(klotz(2.3, .42, .08, .3, arc=2), ho, None, (2.55, y - .22, 2.35))
    r = N.zufall(3)
    for i, f in enumerate(("#ff6b57", "#ffd23c", "#7ee07a", "#8f7af0", "#ff9ab8")):
        ding(dreh([(0, 0), (.13, 0), (.15, .04), (.15, .26 + .05 * (i % 2)), (.11, .32 + .05 * (i % 2)), (.12, .38 + .05 * (i % 2)), (0, .39 + .05 * (i % 2))], 24), stoff(f, rau=.15, fleck=.04, glanz=.9), None, (1.65 + i * .43, y - .24, 2.39))
    # Topf und Pflanze
    ding(dreh([(0, 0), (.20, 0), (.24, .05), (.24, .28), (.26, .30), (0, .30)], 32), stoff("#d8503c", rau=.2, glanz=.8), None, (1.75, y - .45, 1.045))
    ding(dreh([(0, 0), (.13, 0), (.18, .26), (0, .26)], 28), stoff("#f0d0a0", rau=.7), None, (-1.5, y - .42, 1.045))
    gr = stoff("#4fae4a", rau=.5, fleck=.15)
    for i in range(11):
        w = i * 2.4
        ding(straehne([(-1.5, y - .42, 1.28), (-1.5 + .13 * math.cos(w), y - .42 + .11 * math.sin(w), 1.50 + .10 * (i % 3)), (-1.5 + .33 * math.cos(w), y - .42 + .20 * math.sin(w), 1.46 + .14 * (i % 3))], .10, .025, rillen=1, n=10, s=8), gr)
    # Haengelampe
    ding(rohr(.012, .012, 6.0, 8), stoff("#201820"), None, (-1.15, -.5, 3.50))
    ding(dreh([(0, .34), (.07, .34), (.10, .26), (.36, .02), (.38, 0), (.34, 0), (.09, .22), (0, .24)], 40), stoff("#d6263b", rau=.3, glanz=.8), None, (-1.15, -.5, 3.20))
    ding(kugel(.10, 20), licht_stoff("#ffe2a8", 14, "birne"), None, (-1.15, -.5, 3.24))
    N.punktlicht((-1.15, -.5, 3.05), "#ffc27a", 190, .18)
    N.flaeche((-4.2, -1.0, 3.4), (0, .5, 1.2), "#ffb27a", 130, 2.2)


# ---------- Eis ----------
def eisstoff(hell="#e6fbff", tief="#1c78d8", risse=1.0, leucht=.22, gr=1.0):
    m, k = _neu("eis")
    ko = k("TexCoord").outputs["Object"]
    f = k("LayerWeight", {0: .45}).outputs["Facing"]
    n = k("TexNoise", {"Vector": ko, "Scale": 1.1 / gr, "Detail": 6.0, "Roughness": .6, "Distortion": 1.0}).outputs[0]
    vk = k("VectorMath", {0: ko, 1: k("TexNoise", {"Vector": ko, "Scale": .9 / gr, "Detail": 3.0}).outputs[1]}, operation="ADD").outputs[0]
    ri = k.rampe(k("TexVoronoi", {"Vector": vk, "Scale": 1.3 / gr}, feature="DISTANCE_TO_EDGE").outputs[0], [(0, (1, 1, 1)), (.018, (.45,) * 3), (.06, (0, 0, 0))])
    g = k.rechne("ADD", k.rechne("ADD", k.rechne("MULTIPLY", f, .75), k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .35), .9)), k.rechne("MULTIPLY", ri, .55 * risse))
    c = k.rampe(g, [(.05, hexf(tief)), (.45, hexf("#5cb8f4")), (.95, hexf(hell))])
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": .14, "Emission Color": c, "Emission Strength": leucht})
    b.inputs["Coat Weight"].default_value = .8
    k.l.new(k("Bump", {"Strength": .35, "Distance": .05 * gr, "Height": n}).outputs[0], b.inputs["Normal"])
    _dunstig(k, b.outputs[0])
    return m


def kristall(h, r, st, saat=1, spitz=.18, eltern=None):
    """Sechseckiger Eiszapfen, unten dick, oben spitz."""
    z = N.zufall(saat)
    s = z.choice((5, 6, 6, 7))
    q = [z.uniform(.8, 1.15) for _ in range(s)]
    P, F = [], []
    for u, g in ((0, 1), (.55, .92), (.80, .62), (.93, spitz)):
        P += [(r * g * q[j] * math.cos(2 * math.pi * j / s), r * g * q[j] * math.sin(2 * math.pi * j / s), h * (u + (.04 * (q[j] - 1) if u else 0))) for j in range(s)]
    P.append((0, 0, h))
    for i in range(3):
        F += [(i * s + j, i * s + (j + 1) % s, (i + 1) * s + (j + 1) % s, (i + 1) * s + j) for j in range(s)]
    F += [(3 * s + j, 3 * s + (j + 1) % s, 4 * s) for j in range(s)]
    o = ding(N.netz(P, F, False), st, eltern)
    b = o.modifiers.new("kante", "BEVEL")
    b.width, b.segments = r * .05, 1
    return o


def eishalle(mitte=5.0, lang=46):
    """Hohe Halle aus Eis, Gang entlang Y, Boden spiegelt."""
    N.himmel(sonne=(.05, 1, .22), zenit="#061a5a", mitte="#1f5fc8", rand="#8fe6ff", glut="#dcffff", wolkenlicht="#9fe8ff", wolkendunkel="#2a62b8", umgebung=1.1)
    N.dunst_setzen(48, "#7fd0ff", .86)
    N.sonne((.25, .9, .75), "#d8f4ff", 2.2)
    st = [eisstoff(), eisstoff("#f4ffff", "#2a5fd0", leucht=.18, gr=1.6), eisstoff("#c8f4ff", "#1450b0", leucht=.28, gr=.8)]
    bo = eisstoff("#dcf8ff", "#2f86d0", 1.6, .10, 2.2)
    ding(N.netz([(-60, -30, 0), (60, -30, 0), (60, 120, 0), (-60, 120, 0)], [(0, 1, 2, 3)], False), bo)
    r = N.zufall(11)
    T = []
    for i in range(44):
        v = 1 if i % 2 else -1
        y = -6 + lang * (i // 2) / 22 + r.uniform(-.8, .8)
        x = v * (mitte + r.uniform(0, 3.4) + .03 * y)
        h = r.uniform(5, 15)
        o = kristall(h, r.uniform(.7, 1.7), st[i % 3], i)
        o.location, o.rotation_euler = (x, y, -.4), (R(r.uniform(-7, 7)), R(v * r.uniform(-2, 13)), r.random() * 6)
    for i in range(46):                                                    # kleine Kristalle am Boden
        v = 1 if i % 2 else -1
        o = kristall(r.uniform(.4, 2.2), r.uniform(.12, .42), st[(i + 1) % 3], i + 60)
        o.location, o.rotation_euler = (v * r.uniform(mitte - 2.0, mitte + .6), -4 + lang * .8 * i / 46, -.1), (R(r.uniform(-25, 25)), R(v * r.uniform(-10, 35)), 0)
    for i in range(34):                                                    # Zapfen von oben
        o = kristall(r.uniform(2, 7), r.uniform(.3, .95), st[i % 3], i + 120, .08)
        o.location, o.rotation_euler = (r.uniform(-7, 7), -2 + lang * i / 34, 15.5), (R(180), 0, r.random() * 6)
    for i, (x, y, z) in enumerate(((-3.2, 8, 13), (2.6, 14, 14), (-1.0, 24, 15))):
        l = ding(rohr(.5, 2.4, 1, 32, False), X.lichtstrahl("#c8f6ff", .55))
        l.location, l.scale = (x, y, z), (1, 1, 15)
        l.rotation_euler = (R(180 - 8), R(8 + 4 * i), 0)
    return st


def flocken(n=260, saat=4, weit=(7, 16, 9)):
    s = Schwarm(n, licht_stoff("#f2fdff", 1.6, "flocke"), kugel(1, 6), saat)
    a = s.r.random((n, 3))
    g = .012 + .030 * s.r.random(n) ** 2

    def f(t, mitte=(0, 3, 4), wind=(.4, -.3, -.7), sog=1.0):
        q = (a + np.array(wind) * t / np.array(weit) * sog) % 1.0 - .5
        q[:, 0] += .03 * np.sin(t * 2 + a[:, 1] * 9)
        s.stell(q * np.array(weit) + np.array(mitte), g)
    return f


# ---------- Drache ----------
def schuppen(farbe, zweite, gr=1.0, leucht=.03):
    m, k = _neu("schuppen")
    ko = k("TexCoord").outputs["Object"]
    d = k("TexVoronoi", {"Vector": ko, "Scale": 6.5 / gr}, feature="DISTANCE_TO_EDGE").outputs[0]
    z = k("SeparateColor", {0: k("TexVoronoi", {"Vector": ko, "Scale": 6.5 / gr}).outputs["Color"]}).outputs[0]
    n = k("TexNoise", {"Vector": ko, "Scale": 1.2 / gr, "Detail": 3.0}).outputs[0]
    f = k("LayerWeight", {0: .35}).outputs["Facing"]
    c = k.rampe(k.rechne("ADD", k.rechne("MULTIPLY", z, .35), k.rechne("MULTIPLY", n, .7)), [(.25, hexf(farbe)), (.80, hexf(zweite))])
    c = k("Mix", {0: k.rampe(d, [(0, (1, 1, 1)), (.06, (0, 0, 0))]), 6: c, 7: (*[x * .35 for x in hexf(farbe)], 1)}, data_type="RGBA").outputs[2]
    c = k("Mix", {0: k.rechne("MULTIPLY", k.rechne("POWER", f, 2.5), .7), 6: c, 7: (*hexf("#d8f6ff"), 1)}, data_type="RGBA").outputs[2]
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": .32, "Emission Color": c, "Emission Strength": leucht})
    b.inputs["Coat Weight"].default_value = .4
    k.l.new(k("Bump", {"Strength": .7, "Distance": .05 * gr, "Height": k.rampe(d, [(0, (0, 0, 0)), (.16, (1, 1, 1))], "EASE")}).outputs[0], b.inputs["Normal"])
    _dunstig(k, b.outputs[0])
    return m


class Drache:
    """Eisdrache. Kopf schaut nach -Y, Kopfmitte steht frei (kopf.location), Hals und Koerper gehoeren zur Wurzel."""

    def __init__(self, koerper=True, eis=None):
        self.w = leer("drache")
        h = schuppen("#26107a", "#6a34e8", leucht=.06)
        bl, ho, za = stoff("#9fe6ff", "leder", rau=.4, fleck=.05), eis or eisstoff("#f4ffff", "#5fb8f4", .5, .25, .8), stoff("#fbffff", rau=.15, glanz=.9, fleck=.02)
        ko = self.kopf = leer("kopf", self.w)
        t = [ding(klotz(2.0, 1.75, 1.30, .42, arc=6, flach=8), h, ko, (0, .25, .10)),
             ding(klotz(1.42, 1.55, .72, .44, lambda p: V((p.x * (1 - .16 * max(0, -p.y)), p.y, p.z + .10 * max(0, -p.y - .3))), arc=6, flach=8), h, ko, (0, -1.15, -.06))]
        for v in (-1, 1):
            t.append(ding(kugel(.17, 20, lambda p: V((p.x, p.y * 1.2, p.z * .8))), h, ko, (v * .38, -1.80, .30)))
            t.append(ding(kugel(.075, 14), stoff("#08204a", rau=.6), ko, (v * .40, -1.98, .32)))
            t.append(ding(klotz(.34, .60, .42, .45), h, ko, (v * .98, .30, -.30), (0, 0, v * -14)))
            for i, (y, z, l, g) in enumerate(((.55, .75, 1.75, .42), (.85, .30, 1.15, .30), (.80, -.15, .85, .24))):      # Hoerner
                t.append(ding(straehne([(v * .72, y - .2, z - .25), (v * (1.05 + .1 * i), y + .30 * l, z + .20 * l - .1 * i), (v * (1.25 + .2 * i), y + .72 * l, z + .42 * l - .2 * i), (v * (1.05 + .25 * i), y + 1.0 * l, z + .82 * l - .3 * i)], g, g, oben=(v, 0, .3), rillen=5, tief=.12, spitz=.05, anfang=1, voll=.2), ho, ko))
        for i in range(4):                                                 # Zacken auf dem Kopf
            t.append(ding(straehne([(0, -.45 + .42 * i, .62), (0, -.30 + .46 * i, 1.0 + .10 * i), (0, .02 + .50 * i, 1.28 + .16 * i)], .15, .30, oben=(1, 0, 0), rillen=0, tief=0, spitz=.04, anfang=1, n=8, s=10), ho, ko))
        for i in range(7):                                                 # Zaehne oben
            for v in (-1, 1):
                y = -1.86 + .20 * i
                x = v * min(.62, .22 + .30 * i) if i < 2 else v * .63
                g = .19 if i in (1, 4) else .115
                t.append(ding(straehne([(x, y, -.32), (x, y - .01, -.40 - g * .6), (x * .98, y + .02, -.42 - g * 1.5)], g * .85, g * .85, oben=(1, 0, 0), rillen=0, tief=0, spitz=.05, anfang=1, n=6, s=10), za, ko))
        N.zusammen(t, "kopfteile")
        k = self.kiefer = leer("kiefer", ko, (0, -.10, -.42))
        u = [ding(klotz(1.30, 1.75, .30, .44, lambda p: V((p.x * (1 - .14 * max(0, -p.y)), p.y, p.z)), arc=5, flach=8), bl, k, (0, -.90, -.16)),
             ding(klotz(1.02, 1.45, .10, .4), stoff("#1a1446", rau=.7), k, (0, -.88, -.02)),
             ding(kugel(1, 24, lambda p: V((p.x * .32, p.y * .62, p.z * .11 + .06 * p.y * p.y))), stoff("#7a6af0", rau=.3, glanz=.5), k, (0, -.92, .03))]
        for i in range(6):
            for v in (-1, 1):
                y = -1.68 + .22 * i
                x = v * (.24 if i == 0 else .54)
                u.append(ding(straehne([(x, y, -.06), (x, y, .08), (x * .97, y + .02, .20 if i != 1 else .30)], .11, .11, oben=(1, 0, 0), rillen=0, tief=0, spitz=.05, anfang=1, n=6, s=10), za, k))
        for v in (-1, 0, 1):                                               # Eisbart
            u.append(ding(straehne([(v * .30, -1.45, -.26), (v * .34, -1.50, -.55), (v * .30, -1.38, -.85 - (.2 if v == 0 else 0))], .20, .14, oben=(0, 1, 0), rillen=2, spitz=.05, anfang=1, n=10, s=12), ho, k))
        N.zusammen(u, "kieferteile")
        ding(klotz(1.0, 1.2, .5, .4), licht_stoff("#0a0a30", .4, "rachen"), ko, (0, -.55, -.28))
        self.rachen = N.punktlicht((0, -1.2, -.35), "#7fe8ff", 0, .15, ko)
        # Augen
        self.iris, kk = _neu("drachenauge")
        g = kk("Value")
        g.name = "glut"
        g.outputs[0].default_value = 1.4
        kk.l.new(kk("Emission", {0: (*hexf("#ffc83a"), 1), 1: g.outputs[0]}).outputs[0], kk("OutputMaterial").inputs[0])
        self.augen, self.brauen = [], []
        r = .31
        for v in (-1, 1):
            e = leer("auge", ko, (v * .56, -.66, .42), (0, 0, v * 10))
            e.scale = (1.05, .55, 1)
            ding(kugel(r, 28), stoff("#f8fcff", rau=.2, glanz=.8, fleck=0), e)
            b = leer("blick", e)
            ding(N.kappe(r * 1.012, 36), self.iris, b)
            p = ding(N.kappe(r * 1.03, 18, ringe=5), stoff("#06060c", rau=.1, glanz=1.0, fleck=0), b)
            ding(N.kappe(r * 1.045, 7, ringe=3), licht_stoff("#ffffff", 3, "glanzpunkt"), e, dreh=(-20, 0, 18))
            o = leer("lid", e)
            ding(N.kappe(r * 1.08, 90), h, o, dreh=(-90, 0, 0))
            q = leer("lid2", e)
            ding(N.kappe(r * 1.07, 90), h, q, dreh=(90, 0, 0))
            self.augen.append((b, o, q, p))
            w = leer("braue", ko, (v * .58, -.80, .82))
            ding(klotz(.80, .30, .22, .45), h, w)
            ding(straehne([(v * .10, 0, .05), (v * .35, .10, .16), (v * .62, .30, .30)], .16, .16, rillen=0, tief=0, spitz=.05, anfang=1, n=8, s=10), ho, w)
            self.brauen.append((w, v))
        self.koerper = koerper
        self.hals = ding(self._hals_netz([(0, 1, 0), (0, 2, 0), (0, 3, -1), (0, 4, -3)]), h, self.w)
        self.stacheln = [ding(straehne([(0, 0, -.1), (0, .1, .35), (0, .35, .75)], .18, .42, oben=(1, 0, 0), rillen=0, tief=0, spitz=.04, anfang=1, n=8, s=10), ho, self.w) for _ in range(9)]
        if koerper:
            c = self.rumpf = leer("rumpf", self.w)
            ding(klotz(3.6, 4.2, 3.4, .44, arc=6, flach=8), h, c, (0, 1.2, 0))
            for i in range(6):
                ding(klotz(2.2 - .12 * abs(i - 2), .5, .62, .45), bl, c, (0, -.86 - .10 * math.sin(i * .7), 1.25 - .52 * i))
            self.arme = []
            for v in (-1, 1):
                a = leer("arm", c, (v * 1.75, -.3, .3))
                ding(klotz(.95, .95, 2.0, .45), h, a, (0, -.2, -.8), (14, 0, 0))
                p = leer("pranke", a, (0, -.95, -1.85))
                ding(klotz(1.15, 1.25, .62, .46), h, p)
                for i in (-1, 0, 1):
                    ding(straehne([(i * .34, -.50, .05), (i * .37, -.92, .06), (i * .38, -1.18, -.22)], .26, .26, rillen=0, tief=0, spitz=.05, anfang=1, n=8, s=10), ho, p)
                self.arme.append((a, p, v))
            self.fluegel = []
            fm = stoff("#c03aa8", "leder", rau=.45, fleck=.12, leucht=.16)
            for v in (-1, 1):
                a = leer("fluegel", c, (v * 1.3, 2.0, 1.3))
                S = [V((v * x, y, z)) for x, y, z in ((2.2, .3, 3.0), (5.8, .9, 4.2), (6.6, 1.2, .6), (5.0, 1.0, -1.6), (2.6, .6, -2.0))]
                ding(straehne([(0, 0, 0), S[0] * .55, S[0]], .55, .55, spitz=.7, anfang=1, rillen=0, tief=0, n=10, s=12), h, a)
                P, F = [], []
                n = 9
                for i, q in enumerate(S[1:]):
                    ding(straehne([S[0], S[0].lerp(q, .5) + V((v * .15, 0, .45)), q], .24, .24, spitz=.1, anfang=1, rillen=0, tief=0, n=12, s=10), h, a)
                S2 = [S[0].lerp(q, 1) for q in S[1:]] + [V((0, 0, -.6))]
                for i in range(len(S2) - 1):
                    k0 = len(P)
                    for j in range(n + 1):
                        for l in range(n + 1):
                            u, w_ = j / n, l / n
                            rand = S2[i].lerp(S2[i + 1], w_)
                            rand = rand.lerp(S[0], .28 * math.sin(math.pi * w_))
                            q = S[0].lerp(rand, u)
                            q.y += .5 * math.sin(math.pi * w_) * u
                            q.z += .45 * math.sin(math.pi * u) * (1 - w_) * (i == 0)
                            P.append(q)
                    F += [(k0 + j * (n + 1) + l, k0 + j * (n + 1) + l + 1, k0 + (j + 1) * (n + 1) + l + 1, k0 + (j + 1) * (n + 1) + l) for j in range(n) for l in range(n)]
                ding(N.netz(P, F), fm, a)
                self.fluegel.append((a, v))

    def _hals_netz(self, pts, breit=(1.5, 2.6)):
        P = N.catmull(pts, 30)
        s, ps = 22, []
        for i, p in enumerate(P):
            u = i / 30
            t = (P[min(30, i + 1)] - P[max(0, i - 1)]).normalized()
            x = V((1, 0, 0))
            x = (x - t * x.dot(t)).normalized()
            y = t.cross(x)
            g = (breit[0] + (breit[1] - breit[0]) * u) / 2
            self._mitte = P
            for j in range(s):
                a = 2 * math.pi * j / s
                c, d = math.cos(a), math.sin(a)
                e = (abs(c) ** 3 + abs(d) ** 3) ** (-1 / 3)
                ps.append(p + x * c * e * g + y * d * e * g)
        if getattr(self, "hals", None):
            self.hals.data.vertices.foreach_set("co", [c for p in ps for c in p])
            self.hals.data.update()
            return self.hals.data
        return N.netz(ps, [(i * s + j, i * s + (j + 1) % s, (i + 1) * s + (j + 1) % s, (i + 1) * s + j) for i in range(30) for j in range(s)])

    def stell(self, kopf=(0, 0, 6), dreh_=(0, 0, 0), maul=0.0, lid=30, braue=20, blick=(0, 0), glut=1.4, pupille=1.0, rumpf=(0, 4, 1.8), fluegel=0.0, unterlid=-50, rachen=0.0, brauez=0.0):
        """braue > 0 boese, < 0 traurig. maul 0 bis 1."""
        self.kopf.location = kopf
        self.kopf.rotation_euler = [R(w) for w in dreh_]
        self.kiefer.rotation_euler = (R(34 * maul), 0, 0)
        for (b, o, q, p), (w, v) in zip(self.augen, self.brauen):
            b.rotation_euler = (R(blick[1]), 0, R(blick[0]))
            o.rotation_euler, q.rotation_euler = (R(-lid), 0, 0), (R(-unterlid), 0, 0)
            p.scale = (pupille,) * 3 if pupille >= 1 else (pupille, 1, pupille)
            w.rotation_euler = (R(-8), R(v * -braue), R(v * 8))
            w.location.z = .82 + brauez - .003 * max(0, braue)
        self.iris.node_tree.nodes["glut"].outputs[0].default_value = glut
        self.rachen.data.energy = rachen
        k, c = V(kopf), V(rumpf)
        m = self.kopf.rotation_euler.to_matrix()
        a = k + m @ V((0, .55, -.15))
        self._hals_netz([a, k + m @ V((0, 1.7, -.15)), (k + c) / 2 + V((0, 1.7, .55)), c + V((0, .6, .8))])
        for i, s in enumerate(self.stacheln):
            j = 3 + int(i * 2.9)
            P = self._mitte
            t = (P[j + 1] - P[j - 1]).normalized()
            n = V((0, 0, 1)) - t * t.z
            n = n.normalized() if n.length > .1 else V((0, 1, 0))
            s.location = P[j] + n * (.70 + .5 * j / 30)
            s.rotation_euler = N.Matrix((t.cross(n), t, n)).transposed().to_euler()
        if self.koerper:
            self.rumpf.location = c
            for f, v in self.fluegel:
                f.rotation_euler = (0, R(v * -fluegel), R(v * -10))


# ---------- Lava ----------
def lava_stoff(gr=1.0, kraft=1.0):
    m, k = _neu("lava")
    ko = k("TexCoord").outputs["Object"]
    ze = k("Value")
    ze.name = "zeit"
    p = k("VectorMath", {0: ko, 1: k("CombineXYZ", {0: k.rechne("MULTIPLY", ze.outputs[0], .25), 1: k.rechne("MULTIPLY", ze.outputs[0], -.5), 2: k.rechne("MULTIPLY", ze.outputs[0], .2)}).outputs[0]}, operation="ADD").outputs[0]
    v2 = k("VectorMath", {0: p, 1: k("VectorMath", {0: k("TexNoise", {"Vector": p, "Scale": .55 / gr, "Detail": 4.0}).outputs[1], 1: (2.2 * gr,) * 3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    e = k("TexVoronoi", {"Vector": v2, "Scale": .42 / gr}, feature="DISTANCE_TO_EDGE").outputs[0]
    n = k("TexNoise", {"Vector": v2, "Scale": 1.5 / gr, "Detail": 8.0, "Roughness": .65}).outputs[0]
    g = k.rechne("ADD", k.rechne("MULTIPLY", e, 1.6), k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), .9))
    c = k.rampe(g, [(0, hexf("#ffe27a")), (.10, hexf("#ffa01e")), (.24, hexf("#f04a0a")), (.40, hexf("#7a1408")), (.55, hexf("#24080c"))])
    s = k.rampe(g, [(0, (1, 1, 1)), (.10, (.72,) * 3), (.24, (.34,) * 3), (.42, (.05,) * 3), (.55, (0, 0, 0))])
    b = k("BsdfPrincipled", {"Base Color": (.02, .012, .015, 1), "Roughness": .65, "Emission Color": c, "Emission Strength": k.rechne("MULTIPLY", s, 3.4 * kraft)})
    k.l.new(k("Bump", {"Strength": .6, "Distance": .3 * gr, "Height": g}).outputs[0], b.inputs["Normal"])
    _dunstig(k, b.outputs[0])
    return m


def lavafels(r, h, st, saat=0, spitz=.55):
    """Dunkle Felssaeule oder Insel, oben flach."""
    f = lambda p, u, c: V((p.x, p.y, p.z)) * 1.0 + V((math.cos(c), math.sin(c), 0)) * r * (.22 * N.rausch(V((math.cos(c) * 1.5 + saat * 5, math.sin(c) * 1.5, p.z * .35 / max(r, .3))), 1.1, 4)) + V((0, 0, .10 * r * N.rausch(V((p.x / r * 2 + saat, p.y / r * 2, 0)), 1.0, 3) * u))
    return ding(rohr(r, r * spitz, h, 40, True, f, 14), st)


def lavawelt():
    N.himmel(sonne=(.1, 1, .05), zenit="#16060f", mitte="#4a0f1c", rand="#d8401a", glut="#ffb040", wolkenlicht="#ff7a2a", wolkendunkel="#2a0a14", sterne=0, umgebung=.75)
    N.dunst_setzen(70, "#b8381a", .80)
    la = lava_stoff(1.6)
    ding(N.netz([(-140, -40, 0), (140, -40, 0), (140, 200, 0), (-140, 200, 0)], [(0, 1, 2, 3)], False), la)
    fe = stoff("#3a2a30", "fels", rau=.85, fleck=.12, stark=1.3)
    r = N.zufall(5)
    for i in range(30):
        v = 1 if i % 2 else -1
        y = -2 + 3.0 * (i // 2)
        o = lavafels(r.uniform(.9, 2.8), r.uniform(3, 13), fe, i, r.uniform(.25, .7))
        o.location = (v * (r.uniform(6, 15) + .15 * y), y, -.6)
    vu = ding(rohr(34, 6.5, 30, 72, False, lambda p, u, c: V((p.x, p.y, p.z)) * 1.0 + V((math.cos(c), math.sin(c), 0)) * (3.2 * N.rausch(V((math.cos(c) * 3, math.sin(c) * 3, u * 2)), 1.2, 4)) - V((p.x, p.y, 0)) * .42 * math.sin(math.pi * u), 40), fe)
    vu.location = (3, 84, -1)
    for i in range(6):                                                     # Lavabaeche am Vulkan
        w = R(-90 + (-46, -22, -4, 14, 33, 58)[i])
        P = []
        for j in range(12):
            u = 1 - j / 11 * .92
            rr = 34 + (6.5 - 34) * u
            rr *= 1 - .42 * math.sin(math.pi * u)
            a = w + .10 * math.sin(j * 1.3 + i)
            n_ = 3.2 * N.rausch(V((math.cos(a) * 3, math.sin(a) * 3, u * 2)), 1.2, 4)
            P.append((3 + math.cos(a) * (rr + n_ + .1), 84 + math.sin(a) * (rr + n_ + .1), 30 * u - 1))
        ding(straehne(P, 2.2, .9, oben=(math.cos(w), math.sin(w), .5), rillen=0, tief=0, spitz=.6, anfang=.7, n=40, s=10), licht_stoff("#ff7a18", 3.2, "bach"))
    ding(kugel(1), licht_stoff("#ffc050", 6, "schlund"), None, (3, 84, 29)).scale = (6.2, 6.2, 1.2)
    N.flaeche((0, 30, .8), (0, 30, 20), "#ff6a1a", 9000, 40)
    return la, fe


def funkenregen(n=170, saat=2, weit=(12, 22, 11), farbe="#ffb040", kraft=7, gross=(.012, .040)):
    s = Schwarm(n, licht_stoff(farbe, kraft, "glutfunke"), kugel(1, 6), saat)
    a = s.r.random((n, 3))
    g = gross[0] + (gross[1] - gross[0]) * s.r.random(n) ** 2

    def f(t, mitte=(0, 4, 4), tempo=1.0):
        q = (a + np.array((.05, -.03, .16)) * t * tempo) % 1.0 - .5
        q[:, 0] += .02 * np.sin(t * 5 + a[:, 1] * 9)
        s.stell(q * np.array(weit) + np.array(mitte), g * (.6 + .4 * np.sin(t * 13 + a[:, 2] * 40)))
    return f


# ---------- Milchstrasse ----------
class Galaxie:
    """Spirale aus Sternen und leuchtendem Nebel, Scheibe in der XY-Ebene (Radius 1), jedes Bild neu setzbar."""

    def __init__(self, n=5200, saat=3):
        r = np.random.default_rng(saat)
        self.e = leer("galaxie")
        self.rad = r.gamma(2.0, .22, n)
        self.rad = np.where(self.rad > 1.12, 1.12 * np.sqrt(r.random(n)), np.maximum(self.rad, .015))
        arm = r.integers(0, 2, n) * math.pi
        streu = r.normal(0, .30, n) * (1.25 - .7 * np.clip(self.rad, 0, 1)) * np.where(r.random(n) < .25, 2.6, 1)
        self.win = arm + 4.2 * np.log(self.rad + .10) + streu
        self.z = r.normal(0, .022, n) + r.normal(0, .06, n) * np.exp(-self.rad * 9)
        gross = .0022 + .0062 * r.random(n) ** 5
        self.teile = []
        farbe = np.where(self.rad < .22, 0, r.integers(1, 4, n))
        okt = N.netz([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], False)
        for i, (f, k_) in enumerate((("#ffe6b0", 3.2), ("#e8f4ff", 4.2), ("#8fc8ff", 3.6), ("#ff9ad0", 2.8))):
            q = np.nonzero(farbe == i)[0]
            s = Schwarm(len(q), licht_stoff(f, k_, "stern"), okt, i)
            s.o.parent = self.e
            self.teile.append((s, q, gross[q]))
        # Nebel als Scheibe
        m, k = _neu("nebel")
        ko = k("TexCoord").outputs["Object"]
        x = k("SeparateXYZ", {0: ko})
        rho = k.rechne("SQRT", k.rechne("ADD", k.rechne("POWER", x.outputs[0], 2.0), k.rechne("POWER", x.outputs[1], 2.0)))
        wi = k("Math", {0: x.outputs[1], 1: x.outputs[0]}, operation="ARCTAN2").outputs[0]
        n_ = k("TexNoise", {"Vector": ko, "Scale": 5.0, "Detail": 8.0, "Roughness": .62, "Distortion": .6}).outputs[0]
        ph = k.rechne("SUBTRACT", wi, k.rechne("MULTIPLY", k.rechne("LOGARITHM", k.rechne("ADD", rho, .10), math.e), 4.2))
        a = k.rechne("ADD", .5, k.rechne("MULTIPLY", k.rechne("COSINE", k.rechne("ADD", k.rechne("MULTIPLY", ph, 2.0), k.rechne("MULTIPLY", k.rechne("SUBTRACT", n_, .5), 3.0))), .5))
        ab = k.rampe(rho, [(0, (1, 1, 1)), (.30, (.72,) * 3), (.70, (.26,) * 3), (1.0, (0, 0, 0))], "EASE")
        kern = k.rechne("EXPONENT", k.rechne("MULTIPLY", rho, -13.0))
        h = k.rechne("ADD", k.rechne("MULTIPLY", k.rechne("MULTIPLY", k.rechne("POWER", a, 1.6), k.rechne("MULTIPLY", n_, 1.5)), ab), kern)
        w = k("Value")
        w.name = "sicht"
        w.outputs[0].default_value = 1.0
        c = k.rampe(k.rechne("ADD", rho, k.rechne("MULTIPLY", k.rechne("SUBTRACT", n_, .5), .5)), [(0, hexf("#fff2cc")), (.16, hexf("#ffd0a0")), (.32, hexf("#e88ad8")), (.58, hexf("#5a7aff")), (.95, hexf("#2ad0ff"))])
        k.l.new(k("AddShader", {0: k("BsdfTransparent").outputs[0], 1: k("Emission", {0: c, 1: k.rechne("MULTIPLY", k.rechne("MULTIPLY", h, 2.4), w.outputs[0])}).outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
        s = 96
        self.nebel = ding(N.netz([(0, 0, 0)] + [(1.05 * math.cos(2 * math.pi * i / s), 1.05 * math.sin(2 * math.pi * i / s), 0) for i in range(s)], [(0, 1 + i, 1 + (i + 1) % s) for i in range(s)], False), m, self.e)
        self.nebelstoff = m

    def stell(self, t, sog=0.0, ziel=(0, 0, 0), mass=1.0):
        """sog 0 bis 1: die Sterne stroemen als Wirbel ins Ziel (im Raum der Scheibe). mass: Groesse der Sterne."""
        z = np.asarray(ziel, float)
        # innere Sterne zuerst
        q = np.clip((sog * 1.9 - np.clip(self.rad, 0, 1) * .75 - .02), 0, 1)
        q = q * q * (3 - 2 * q)
        w = self.win + .10 * t / (self.rad + .25) + 5.0 * q
        r = self.rad * (1 - q) ** .8
        p = np.stack([r * np.cos(w), r * np.sin(w), self.z * (1 - q)], 1)
        # Schlauch zum Glas: erst zur Mitte, dann den Bogen hinunter
        b = np.clip(q * 1.25 - .25, 0, 1)[:, None]
        p = p * (1 - b) + (z * b ** 1.5) + np.stack([np.zeros_like(b[:, 0])] * 2 + [.10 * np.sin(math.pi * b[:, 0])], 1)
        fl = np.where(q >= .999, 0, 1)
        fu = 1 + .35 * np.sin(t * 7 + self.win * 5)
        for s, i, g in self.teile:
            s.stell(p[i], g * mass * fl[i] * fu[i] * (1 - .72 * np.sin(math.pi * .5 * q[i])))
        self.nebelstoff.node_tree.nodes["sicht"].outputs[0].default_value = max(0, 1 - sog * 1.5)
        k = max(.02, 1 - .85 * sog)
        self.nebel.scale = (k, k, k)
        self.nebel.rotation_euler = (0, 0, .25 * t + 2.5 * sog)


class Glas:
    """Milchglas, Boden bei 0. voll(0 bis 1) fuellt es mit leuchtender Sternenmilch."""

    def __init__(self, eltern=None, g=1.0):
        self.e = leer("glas", eltern)
        self.e.scale = (g,) * 3
        m, k = _neu("glas")
        f = k("LayerWeight", {0: .5}).outputs["Facing"]
        a = k.rampe(f, [(0, (.05,) * 3), (.55, (.12,) * 3), (.85, (.65,) * 3), (1, (.9,) * 3)])
        b = k("BsdfPrincipled", {"Base Color": (.85, .95, 1, 1), "Roughness": .06})
        k.l.new(k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
        ding(dreh([(0, 0), (.115, 0), (.125, .015), (.150, .40), (.143, .405), (.119, .03), (0, .03)], 48), m, self.e)
        m2, k = _neu("sternenmilch")
        ko = k("TexCoord").outputs["Object"]
        ze = k("Value")
        ze.name = "zeit"
        q = k("VectorRotate", {"Vector": ko, "Angle": k.rechne("ADD", k.rechne("MULTIPLY", ze.outputs[0], 1.2), k.rechne("MULTIPLY", k("SeparateXYZ", {0: ko}).outputs[2], 9.0))}, rotation_type="Z_AXIS").outputs[0]
        n = k("TexNoise", {"Vector": q, "Scale": 9.0, "Detail": 6.0, "Roughness": .6, "Distortion": .8}).outputs[0]
        st = N.sterne_knoten(k, ko, 48.0, .20, .55)
        c = k.rampe(n, [(.32, hexf("#8fb8ff")), (.50, hexf("#fff4e8")), (.66, hexf("#ffb8e0"))])
        k.l.new(k("Emission", {0: c, 1: k.rechne("ADD", 1.0, k.rechne("MULTIPLY", st, 5.0))}).outputs[0], k("OutputMaterial").inputs[0])
        self.milch = ding(dreh([(0, 0), (.116, 0), (.132, .3), (.134, .34), (0, .345)], 40), m2, self.e, (0, 0, .032))
        self.stoff = m2
        self.licht = N.punktlicht((0, -.05, .3), "#dfeaff", 0, .12, self.e)

    def voll(self, x, t=0.0, kraft=9):
        self.milch.hide_render = x <= .01
        self.milch.scale = (1 - .10 * (1 - x), 1 - .10 * (1 - x), max(.01, x))
        self.stoff.node_tree.nodes["zeit"].outputs[0].default_value = t
        self.licht.data.energy = kraft * x


def tiefes_all():
    w = bpy.data.worlds.new("All")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    k = N.Knoten(w.node_tree)
    d = k("TexCoord").outputs["Generated"]
    n = k("TexNoise", {"Vector": d, "Scale": 2.0, "Detail": 7.0, "Roughness": .6, "Distortion": .7}).outputs[0]
    ne = k.rampe(n, [(.34, hexf("#03030f")), (.52, hexf("#0c0a34")), (.68, hexf("#241a66")), (.86, hexf("#6a3a9a"))], "EASE")
    s = 0
    for sc, gr, kr in ((38, .075, 7.0), (90, .10, 4.0), (170, .13, 2.0)):
        s = k.rechne("ADD", s, k.rechne("MULTIPLY", N.sterne_knoten(k, d, sc, gr, .42), kr))
    c = k("Mix", {0: 1.0, 6: ne, 7: k("CombineColor", {0: s, 1: s, 2: s}).outputs[0]}, data_type="RGBA", blend_type="ADD").outputs[2]
    k.l.new(k("MixShader", {0: k("LightPath").outputs["Is Camera Ray"], 1: k("Background", {0: (*hexf("#4a4aa0"), 1), 1: .35}).outputs[0], 2: k("Background", {0: c, 1: .8}).outputs[0]}).outputs[0], k("OutputWorld").inputs[0])
    w.cycles.sampling_method = "NONE"
    N.dunst_setzen(1e6, "#000000", 0)
