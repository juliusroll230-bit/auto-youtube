"""Gemeinsame Helfer der Folgen (ab Folge 4): weiche Bewegungen, Stadt, Licht, der Held. In einstellungen.py: from kopf import *"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import basis3d as B
import effekte as X
import figuren as F
import netz as N
import welt as W
import reise as Z
import schlange as Q
from netz import V, ding, klotz, kugel, leer, stoff, straehne, licht_stoff
from plan import EINSTELLUNGEN, lippen

R = math.radians
START = {n: a for n, a, b in EINSTELLUNGEN}
cam = B.kamera


def weich(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def raus(x, p=3):
    return 1 - (1 - max(0.0, min(1.0, x))) ** p


def rein(x, p=3):
    return max(0.0, min(1.0, x)) ** p


def feder(x, w=11, d=5):
    return 0 if x <= 0 else 1 - math.exp(-d * x) * math.cos(w * x)


def K(t, *punkte, art=weich):
    """Zwischenwert: K(t, (0, a), (1, b), ...) für Zahlen oder Tupel."""
    if t <= punkte[0][0]:
        return punkte[0][1]
    for (a, x), (b, y) in zip(punkte, punkte[1:]):
        if t < b:
            u = art((t - a) / (b - a))
            return tuple(p + (q - p) * u for p, q in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * u
    return punkte[-1][1]


def zitter(t, s=1.0, f=1.0):
    return V((math.sin(t * 61 * f) + math.sin(t * 37 * f + 1), math.sin(t * 53 * f + 2), math.sin(t * 71 * f + 4) + math.sin(t * 43 * f))) * 0.02 * s


def hand(t, s=1.0):
    """leichtes Schweben der Kamera"""
    return V((math.sin(t * 1.7) * .012, math.sin(t * 1.1 + 1) * .008, math.sin(t * 2.3 + 2) * .010)) * s


def lerp(a, b, u):
    return V(a).lerp(V(b), u)


def zwinker(t, wann, d=0.16):
    return max((1 - abs(t - w) / (d / 2)) for w in wann) if any(abs(t - w) < d / 2 for w in wann) else 0


def stadt(sonne=(-0.12, 1, 0.13), stark=3.2, dunst=("#d9708f", 150, .75), voll=True, glut=False, leinen=True, **h):
    w = dict(sonne=sonne)
    if glut:                                                              # Himmel unter dem Brocken: orange
        w.update(zenit="#1e1242", mitte="#74285f", rand="#e2684c", glut="#ff9a50", wolkenlicht="#ff9470", wolkendunkel="#3e1c48", umgebung=1.15)
    w.update(h)
    hi = N.himmel(**w)
    N.dunst_setzen(dunst[1] * (1.7 if glut else 1), dunst[0] if not glut else "#c85a50", dunst[2])
    so = N.sonne((sonne[0] - .23, 1, .38), "#ff9a62", stark)
    H = W.platz(voll, leinen)
    return hi, so, H


def lampen(ziel, front=330, kalt=140, warm="#ffd2a8", blau="#8a8cff", d=1.0):
    z = V(ziel)
    a = N.flaeche(z + V((-3.2, -4.6, 2.2)) * d, z, warm, front * d * d, 2.4 * d)
    b = N.flaeche(z + V((4.6, -2.8, 1.0)) * d, z, blau, kalt * d * d, 3 * d)
    return a, b


def orange(ziel, d=1.0, kraft=1.0):
    """Glut des Brockens: kräftige Kante von schräg hinten oben, etwas von rechts vorn."""
    z = V(ziel)
    N.flaeche(z + V((3.2, 3.4, 3.4)) * d, z, "#ff7a30", 620 * d * d * kraft, 2.2 * d)
    N.flaeche(z + V((-3.4, 3.0, 2.6)) * d, z, "#ff5a30", 380 * d * d * kraft, 2.0 * d)
    N.flaeche(z + V((3.6, -2.2, 3.2)) * d, z, "#ff8a48", 170 * d * d * kraft, 1.8 * d)


class Held:
    def __init__(self, saft=True):
        self.p = F.held()
        self.s = F.saft(self.p.rumpf) if saft else None

    def stell(self, t, trink=0.0, gesicht=None, box=None, wind=(.5, (.6, .5), 6.0), links=None, handl="faust", poll=None, hdl=(0, 0, 0), atem=1.0, **w):
        p = self.p
        w.setdefault("neig", (0, 0, 0))
        w.setdefault("hoch", -0.012 + 0.012 * atem * math.sin(t * 2.4))
        bx = V(box) if box else lerp((.20, -.52, .60 + .008 * math.sin(t * 2.4 + .5)), (.015, -.425, .735), trink)
        r = bx + lerp((.11, .10, -.05), (.12, .06, -.10), trink)
        if self.s:
            self.s.location = bx
            self.s.rotation_euler = (R(-6 + 4 * trink), R(-8 * (1 - trink)), 0)
            w.setdefault("handr", "halten")
            w.setdefault("r", r)
        p.pose(l=links or (-.50, -.10, .02), handl=handl, poll=poll, hdl=hdl, **w)
        p.mantel.wind(t, wind[0], wind[1], wind[2])
        g = dict(lid=(2, 2), braue=(-4, 3), brauez=(-.02, -.005), mund=(.10, 0, 0), schief=.02)
        g.update(gesicht or {})
        p.g.setzen(**g)

    def rede(self, G, w=.105, cool=1.0):
        o, z = lippen("held", G)
        return dict(mund=(w * (0.78 + .42 * z), 0.012 * (1 - o), .15 * o * cool), schief=.028 * (1 - o * .5), zaehne=1 if o > .3 else 0)


def bram_rede(G, weit=1.0):
    o, z = lippen("bram", G)
    return dict(mund=(.15 + .09 * z + .03 * o, .03 * o, .03 + .24 * o * weit), zaehne=2 if o > .35 else 1)


LACH = dict(lid=(-34, -34), unterlid=(-28, -28), braue=(-10, -10), brauez=(.02, .02), mund=(.23, .06, .20), zaehne=1)
ANGST = dict(lid=(70, 70), unterlid=(-80, -80), braue=(16, 16), brauez=(.055, .055), mund=(.12, -.03, .16), zaehne=0)


def haus_oben(saat=3):
    h = W.haus(saat, b=3.6, t=3.2, h=2.9, unten=True).parent
    return h


def flamme(farbe, spitze, kraft, l, r, dichte, fein=1.0):
    """Tropfen: Kopf bei 0, Schweif nach +Z."""
    f = lambda p: V((p.x * r * (1 - .75 * max(0, p.z) ** 1.2), p.y * r * (1 - .75 * max(0, p.z) ** 1.2), p.z * (r * .30 if p.z < 0 else l) + r * .12))
    return ding(kugel(1.0, 48, f), W.feuer(farbe, spitze, kraft, dichte, l, r, fein))


def flackern(o, t):
    o.active_material.node_tree.nodes["zeit"].outputs[0].default_value = t


def fliegt(l, ort, richtung, roll=0.0, t=0.0, arm=True, blick=-62, arme=None):
    d = V(richtung).normalized()
    a_ = arme or {}
    l.pose(l=a_.get("l", (-.22, -.05, 1.52) if arm else (-.45, .1, .2)), r=a_.get("r", (.30, -.05, 1.52) if arm else (.45, .1, .2)), handl=a_.get("h", "faust"), handr=a_.get("h", "faust"), kopf=(blick, 0, 0), fl=(-.14, .10 + .06 * math.sin(t * 9), .02), fr=(.14, .10 - .06 * math.sin(t * 9), .02), fussdreh=(-50, 0))
    q = d.to_track_quat("Z", "Y") if abs(d.z) < .98 else V((0, 0, 1)).to_track_quat("Z", "Y")
    # Bauch nach unten: -Y der Figur zeigt zum Boden
    z = d
    y = (V((0, 0, 1)) - z * z.z)
    y = y.normalized()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed() @ Matrix.Rotation(R(roll), 3, "Z")
    g = l.a.get("mass", 1.0)
    l.wurzel.rotation_euler = m.to_euler()
    l.wurzel.location = V(ort) - z * 1.4 * g
    for z_, v in l.zoepfe:
        z_.rotation_euler = (R(-60 + 12 * math.sin(t * 17 + v)), R(v * 10), 0)


def funken(n, farbe="#5ff5e6", kraft=9, r=.018):
    st = licht_stoff(farbe, kraft, "funke")
    rnd = N.zufall(7)
    return [(ding(kugel(r * (.5 + rnd.random()), 8), st), rnd.random() * 6.28, rnd.random(), rnd.random()) for _ in range(n)]


def weltraum():
    w = bpy.data.worlds.new("All")
    s = bpy.context.scene
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    k = N.Knoten(w.node_tree)
    d = k("TexCoord").outputs["Generated"]
    n = k("TexNoise", {"Vector": d, "Scale": 2.2, "Detail": 7.0, "Roughness": .6, "Distortion": .5}).outputs[0]
    ne = k.rampe(n, [(.36, N.hexf("#07071c")), (.55, N.hexf("#2a1750")), (.70, N.hexf("#7a2f7a")), (.84, N.hexf("#e07a8a"))], "EASE")
    st = 0
    for sc, gr, kr in ((70, .085, 3.0), (150, .11, 1.3)):
        st = k.rechne("ADD", st, k.rechne("MULTIPLY", N.sterne_knoten(k, d, sc, gr, .30), kr))
    c = k("Mix", {0: 1.0, 6: ne, 7: k("CombineColor", {0: st, 1: st, 2: st}).outputs[0]}, data_type="RGBA", blend_type="ADD").outputs[2]
    hg = k("Background", {0: c, 1: .8})
    ein = k("Background", {0: (*N.hexf("#3a2a6a"), 1), 1: .35})
    k.l.new(k("MixShader", {0: k("LightPath").outputs["Is Camera Ray"], 1: ein.outputs[0], 2: hg.outputs[0]}).outputs[0], k("OutputWorld").inputs[0])
    w.cycles.sampling_method = "NONE"
    N.dunst_setzen(1e6, "#000000", 0)


def steht(h, t, G=None, **w):
    """Der Held in Ruhe, eine Hand locker, eine am Saft."""
    g = dict(lid=(2 - 60 * zwinker(t, [.9, 2.6]),) * 2)
    if G is not None:
        g = dict(h.rede(G), **g)
    g.update(w.pop("gesicht", {}))
    h.stell(t, gesicht=g, **dict(dict(links=(-.48, -.08, .02), handl="locker"), **w))


def glocken(t, L):
    """Erschuetterung: L = Zeiten, danach klingt es schnell aus."""
    return sum(math.exp(-7 * (t - x)) for x in L if t >= x)


def ringe(n, farbe="#8ffff2", kraft=7, dick=.02):
    return [ding(N.straehne([(math.cos(w), 0, math.sin(w)) for w in [i * 6.2832 / 48 for i in range(49)]], dick, dick, rillen=0, tief=0, spitz=1, anfang=1, n=96, s=8), W.gluehen(farbe, kraft, 1.0, .5)) for _ in range(n)]


def ring_stell(R_, t, ort, richtung=(0, -1, 0), weit=2.0, zeit=.55, ab=0, takt=.09):
    for i, r in enumerate(R_):
        u = (t - ab - takt * i) / zeit
        r.hide_render = not 0 < u < 1
        if 0 < u < 1:
            r.location, r.rotation_euler = ort, V(richtung).to_track_quat("Y", "Z").to_euler()
            r.scale = (.08 + weit * raus(u, 2),) * 3
            r.active_material.node_tree.nodes["sicht"].outputs[0].default_value = (1 - u) ** 1.2
