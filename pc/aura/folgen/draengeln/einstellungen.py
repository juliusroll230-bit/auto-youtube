"""Die Einstellungen der Folge "In dieser Stadt draengelt niemand vor". Jede Funktion baut ihre Szene und gibt eine Funktion bild(t) zurück (t = Sekunden seit Schnitt)."""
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


# ================================================================ Folge "In dieser Stadt draengelt niemand vor"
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


def ritter_hinten(t, schaut=0, gesicht=None, saat=0):
    r = Q.Ritter()
    s = Q.Schwert()

    def f(t, schaut=0, gesicht=None, hop=0):
        x, y = Q.RITTER_ORT
        r.p.pose(ort=(x, y, hop), hoch=-.01 + .01 * math.sin(t * 2), kopf=(schaut, 0, 6 * math.sin(t * .8)), r=(.62, -.62, .34), handr="halten", l=(-.80, -.14, .06), handl="locker")
        r.visier(1)
        r.p.g.setzen(**(gesicht or dict(lid=(30, 30), braue=(-12, -12), brauez=(.03, .03), mund=(.10, -.01, 0))))
        r.tuch.wind(t, .2)
        s.zeig(r.p, (.15, -.2, 1), (1, 0, 0))
        s.bieg(lambda u: 250 * u * u + 5 * math.sin(t * 5) * u)
    return f


def b01():
    stadt()
    Q.Baeckerei()
    h = Held()
    q = Q.Schlange()
    ta = Q.Taube(1.15)
    lampen((0, 0, 1.9), 300, 120)

    def f(t):
        G = START["b01"] + t
        q.stell(t)
        steht(h, t, G, trink=K(t, (.0, 0), (.1, 0)), kopf=(K(t, (0, 4), (1.2, 0)), 0, K(t, (0, -10), (1.6, 0))))
        ta.stell((-.62, -1.74, 1.07), 150 + 20 * math.sin(t * 2), 6 * math.sin(t * 7), (10 * math.sin(t * 8), 30 * math.sin(t * 3)))
        u = raus(t / 2.3, 2)
        cam(lerp((.95, -3.02, 1.62), (.38, -3.0, 1.92), u) + hand(t), lerp((-.10, 0, 1.55), (.12, 0, 1.88), u), lerp((20, 0, 0), (27, 0, 0), u).x, K(t, (0, -7), (2.2, 0)))
    return f


def b02():
    stadt()
    h = Held()
    q = Q.Schlange()
    lampen((0, 0, 1.9), 330, 140)
    TR = (1.18, 1.62, 2.04)
    st = X.Kruemel(26, 4, (.012, .035), ("#94808c", "#6b5a66"))

    def f(t):
        G = START["b02"] + t
        e = glocken(t, TR)
        q.stell(t, "ruhig" if t < 1.25 else "schreck", weich((t - 1.2) / .3), hop=.10 * e)
        steht(h, t, G, trink=K(t, (0, 1), (.06, 0)), dreh=K(t, (0, 8), (.5, 0)), kopf=(K(t, (0, 6), (.25, -3), (.8, 0)), K(t, (.1, 0), (.35, 5), (1.0, 0)), 0), ort=(0, 0, .02 * e),
              gesicht=dict(braue=(-4, K(t, (.05, 3), (.22, 17), (.8, 6))), brauez=(-.02, K(t, (.05, 0), (.22, .035), (.8, .01)))))
        st.stell(t, (0, -.4, .02), .5, 2.2, (.9, .5, .02), ab=1.18)
        cam(lerp((.45, -3.5, 1.95), (.16, -2.85, 2.05), weich(t / 1.9)) + hand(t) + zitter(t, 1.5 * e), V((.06, 0, 1.98)) + zitter(t + 3, .8 * e), 34, K(t, (0, 3), (2, -1)), (0, -.35, 2.0), 1.1)
    return f


def marsch(r, s, t, y, x=-2.3, tempo=1.15):
    lw = r.p.lauf(t, tempo, .46, .34)
    r.p.pose(ort=(x, y, 0), neig=(4, 0, 5 * math.sin(6.28 * t * tempo)), kopf=(2, 0, 0), r=(.95, -.35, .78), handr="halten", l=(-.95, -.35 * math.sin(6.28 * t * tempo), .28), handl="faust", **lw)


def b03():
    stadt()
    h = Held()
    q = Q.Schlange()
    r, s = Q.Ritter(), Q.Schwert()
    r.visier(0)
    lampen((0, 0, 1.6), 260, 120)
    N.flaeche((-5.5, .5, 7), (-2.3, 6, 4), "#ffd2a8", 1500, 2.5), N.flaeche((3, 13, 7), (-2, 7, 5), "#ff8a50", 1800, 2.5), N.flaeche((-6, 0, 5), (-2.3, 7, 4), "#ffe0c0", 1500, 2)
    st = X.Kruemel(40, 4, (.03, .08), ("#94808c", "#6b5a66"))
    TR = (.02, .45, .89, 1.32)

    def f(t):
        G = START["b03"] + t
        e = glocken(t, TR)
        y = 9.4 - 3.3 * t
        marsch(r, s, t, y)
        s.zeig(r.p, (.25, -.25, 1), (0, 1, 0))
        r.tuch.wind(t, .7, .2)
        q.stell(t, "schreck", 1, hop=.16 * e, neben=weich(t / .8))
        steht(h, t, G, trink=K(t, (.0, 0), (1.35, 0), (1.6, 1)), kopf=(0, 0, 0), wind=(.7, (.5, -.5), 8))
        st.stell(t % .44 + .1, (-2, y - 2, .05), 1.5, 5, (1.5, 1.5, .05))
        cam(lerp((1.1, -4.4, .70), (.75, -3.9, .85), t / 1.75) + zitter(t, 2.4 * e), lerp((-.7, 4, 2.75), (-.85, 3, 3.0), t / 1.75) + zitter(t + 2, 1.6 * e), 24, K(t, (0, 5), (1.7, -2)))
    return f


RP = (-2.15, 1.75, 0)
SG, SR, SB = V((-1.22, -.02, 1.52)), V((1, -.50, .03)), (0, -.75, 1)


def b04():
    stadt()
    h = Held()
    q = Q.Schlange()
    r, s = Q.Ritter(), Q.Schwert()
    r.visier(0)
    lampen((-1, 0, 2.4), 420, 200, d=1.3)
    N.flaeche((-6, -2, 7), (-2, 2, 5.2), "#ffd9b0", 1100, 2), N.flaeche((2.5, 6, 7), (-2, 2, 5), "#ff7a40", 1400, 2)
    CUT = .98

    def f(t):
        G = START["b04"] + t
        o, z = lippen("ritter", G)
        a = rein((t - 1.02) / .22, 2)
        hk = V((-.35, 1.2, 5.6)).lerp(SG, a)
        s.halt(r.p, hk, V((.25, -.15, 1)).lerp(SR, a), SB, ort=RP, dreh=K(t, (.9, 0), (1.2, 22)), neig=(4 + 18 * a - 5 * o, 0, 0), kopf=(K(t, (0, 10), (1.0, 14)) - 9 * o, 3 * math.sin(t * 17) * o, 0), handr="halten", polr=(1, .5, -.2), l=(-.98, -.30, .30), handl="faust", hoch=-.02 + .04 * o - .16 * a)
        w = 9 * math.exp(-6 * max(0, t - 1.24)) * math.sin(40 * (t - 1.24)) if t > 1.24 else 0
        s.bieg(lambda u: w * u * u)
        for i, g in enumerate(r.auge):
            g.scale = (1 + .5 * o,) * 3
        r.tuch.wind(t, .5 + .4 * o, .2)
        q.stell(t, "schreck", 1, neben=1)
        steht(h, t, None, trink=1, kopf=(K(t, (0, 0), (2.3, 0), (2.5, -8)), 0, 0), gesicht=dict(lid=(K(t, (1.3, 0), (1.6, 8)),) * 2, blick=(0, 0)))
        if t < CUT:
            u = raus(t / CUT, 2)
            cam(lerp((-.4, -4.2, 3.3), (-.9, -2.6, 3.9), u) + zitter(t, 3 * o), V(lerp((-2.0, 2, 4.9), (-2.05, 2, 5.15), u)) + zitter(t + 1, 2 * o), 40, K(t, (0, -10), (.9, -4)))
        else:
            e = glocken(t, (1.24,))
            u = raus((t - CUT) / 1.6, 2)
            cam(lerp((1.5, -7.0, 1.5), (.9, -6.3, 1.7), u) + zitter(t, 1.5 * o + 3 * e), lerp((-.75, 0, 2.85), (-.75, 0, 2.85), u), 31, K(t, (1, 5), (2.6, 1)))
    return f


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


def b05():
    stadt()
    h = Held()
    q = Q.Schlange()
    r, s = Q.Ritter(), Q.Schwert()
    r.visier(0)
    lampen((0, 0, 1.9), 330, 140)
    N.flaeche((-6, -2, 7), (-2, 2, 5.2), "#ffd9b0", 900, 2), N.flaeche((2.5, 6, 7), (-2, 2, 5), "#ff7a40", 1200, 2)
    rg = ringe(3)
    fu = X.Kruemel(26, 9, (.008, .024), ("#fff2c0", "#ffd050"))
    T = .36

    def f(t):
        G = START["b05"] + t
        x = max(0, t - T)
        s.halt(r.p, SG + V((-.08, .08, .10)) * raus(x / .2) + V((0, 0, .06 * math.sin(38 * x) * math.exp(-3 * x))) * (x > 0), SR, SB, ort=RP, dreh=22, hoch=-.18, neig=(22 - 8 * raus(x / .3), 0, 0), kopf=(14 - 6 * raus(x / .3), 0, 0), handr="halten", polr=(1, .5, -.2), l=(-.98, -.30, .30), handl="faust")
        c = 250 * raus(x / .55, 2) if x > 0 else 0
        w = 95 * math.exp(-2.6 * x) * math.sin(26 * x) if x > 0 else 0
        s.bieg(lambda u: c * max(0, u - .12) ** 1.7 + w * u * u * (1.2 - .4 * u))
        r.tuch.wind(t, .4, .2)
        q.stell(t, "schreck", 1, neben=1)
        d = V((0, -.80, .55)).normalized()
        z = V((-.10, -.50, .50))
        l = K(t, (0, (-.48, -.08, .02)), (.30, tuple(z - V((0, .06, .10)))), (T, tuple(z)), (T + .1, tuple(z + V((0, -.06, .05)))), (1.3, tuple(z + V((0, 0, .02)))))
        steht(h, t, G, links=l, handl="zeig" if t > .10 else "locker", poll=(-.9, .1, -.5), hdl=(0, 0, 0), kopf=(K(t, (0, -2), (.4, 0)), 0, K(t, (.4, 0), (.8, -7))), wind=(.3 + .8 * math.exp(-4 * x) * (x > 0), (.4, .9), 8), gesicht=dict(lid=(K(t, (0, 8), (.4, 0), (.6, -4)),) * 2, blick=(0, 0), braue=(-6, 6)))
        bpy.context.view_layer.update()
        p = h.p.haende["l"].w.matrix_world @ V((0, -.08, -.36))
        ring_stell(rg, t, p, (0, -1, 0), 1.7, .5, T)
        fu.stell(t, p, 1.1, 1.4, (.05, .05, .05), ab=T)
        e = glocken(t, (T,))
        cam(lerp((.75, -4.7, 2.15), (.45, -4.1, 2.10), raus(t / 1.7, 2)) + zitter(t, 2.4 * e), lerp((-.02, 0, 2.05), (-.0, 0, 2.02), t / 1.8) + zitter(t + 2, 1.4 * e), 33, K(t, (0, -3), (1.8, 2)), (0, -.5, 2.0), 2.0)
    return f


def b06():
    stadt()
    h = Held()
    q = Q.Schlange()
    r, s = Q.Ritter(), Q.Schwert()
    lampen((-2, .6, 5), 700, 330, d=1.2)
    N.flaeche((2.5, 6, 7), (-2, 2, 5), "#ff7a40", 1200, 2)

    def f(t):
        G = START["b06"] + t
        o, z = lippen("ritter", G)
        a = feder(max(0, t - .10) / .30, 9, 6) if t > .10 else 0
        r.visier(min(.86, .8 * a))
        b = weich((t - .55) / .3)
        r.p.pose(ort=V(RP), dreh=K(t, (0, 24), (.6, 18), (1.5, 6)), neig=(6 + 5 * b, 0, 0), kopf=(6 - 1 * b - 3 * o, K(t, (.4, 0), (.8, 9)), 0), r=(.70, -.78, .62), handr="halten", polr=(1, .3, -.3), l=K(t, (.5, (-.98, -.30, .30)), (.80, (-.66, .02, 1.36))), poll=(-1, .1, .2), handl="flach" if t > .6 else "faust", hoch=-.02 - .06 * b)
        s.zeig(r.p, (.55, -.35, .8), (.7, -.2, .3))
        s.bieg(lambda u: 250 * u * u + 26 * math.exp(-1.5 * t) * math.sin(19 * t) * u)
        r.p.g.setzen(lid=(K(t, (.1, 60), (.6, 56), (.9, 26)) - 60 * zwinker(t, [.52, 1.2]),) * 2, unterlid=(-70 + 25 * b,) * 2, braue=(-20, -20), brauez=(.05, .05), blick=(K(t, (.3, 8), (.8, 20), (1.2, -10)), 14), mund=(.09 + .05 * z + .02 * o, -.025 + .02 * b, .02 + .16 * o), zaehne=1 if o > .3 else 0)
        r.tuch.wind(t, .2, .1)
        q.stell(t, "ruhig", neben=1)
        h.stell(t)
        cam(lerp((-.55, -3.9, 4.25), (-.75, -3.2, 4.45), weich(t / 1.7)) + hand(t), lerp((-1.95, 2, 4.78), (-1.95, 2, 4.85), t / 1.7), 38, K(t, (0, 4), (1.7, -1)))
    return f


FL_D = V((-.60, .42, .68)).normalized()
M_R = 2.0
FLUG = V((.74, -.12, -.66))


def b07():
    hi, so, H = stadt(glut=True, stark=2.0, loch=(-.30, 1, .55))
    h = Held()
    q = Q.Schlange()
    rh = ritter_hinten(0)
    m = Q.MeteorMann(7.5, flamme, 4.0)
    lampen((0, 0, 1.6), 260, 140)
    gl = N.sonne((-.35, 1, .55), "#ff7a2e", .3, 8)
    fr = Z.funkenregen(150, 5, (14, 20, 10))
    fl_ = N.punktlicht((0, 0, 0), "#ffd2a0", 0, 4)

    def f(t):
        G = START["b07"] + t
        u = weich(t / 1.7) * .4 + .6 * t / 1.7
        c = V((-62, 150, 118)).lerp(V((-19, 52, 38)), u)
        fl_.location, fl_.data.energy = c + V((6, -26, -6)), 60000 * u
        m.stell(t, c, (.80, -.55, -.72), 1, 0, neig=(8, 0, 22), gesicht=dict(lid=(14, 14), braue=(24, 24), brauez=(-.02, -.02), mund=(.18, -.03, .12), zaehne=1))
        gl.data.energy = .5 + 6 * u
        q.stell(t, "hoch" if t > .25 else "ruhig", weich((t - .25) / .3), hop=.05 * (t > .9))
        rh(t, -20 * weich(t / .4), Q.SCHRECK)
        steht(h, t, G, kopf=(0, 0, K(t, (.5, 0), (.8, -10), (1.4, 0))), wind=(.3 + .6 * u, (.5, -.7), 9), gesicht=dict(blick=(K(t, (.5, 0), (.75, -26), (1.3, -26), (1.5, 0)), 0)))
        fr(t, (0, 5, 4))
        cam(lerp((.55, -4.9, .85), (.35, -4.4, .95), t / 1.7) + zitter(t, .3 + 1.2 * u), lerp((-.25, 3, 2.75), (-.45, 3, 2.95), t / 1.7), 23, K(t, (0, -5), (1.7, 3)))
    return f


def finger(h, t, q):
    """Linker Arm hoch zum Brocken, ein Finger."""
    S = V((-.50, 0, .67))
    return V((-.48, -.08, .02)).lerp(S + FL_D * .73, q)


def tip(h):
    bpy.context.view_layer.update()
    return h.p.haende["l"].w.matrix_world @ V((0, -.07, -.36))


def staub(n=14, farbe="#c9a090", saat=2):
    z = N.zufall(saat)
    return [(ding(kugel(1, 16, lambda p, i=i: p * (1 + .22 * N.rausch(p + V((i, 0, 0)), 1.5))), W.rauch(farbe, .38, 1.3, .16)), 6.283 * i / n + z.random() * .3, z.random()) for i in range(n)]


def staub_stell(L, t, ort, ab, weit=6, gross=.7, zeit=1.0, hoch=.5):
    for o, w, a in L:
        u = (t - ab) / zeit / (.8 + .4 * a)
        o.hide_render = not 0 < u < 1
        if 0 < u < 1:
            r = weit * raus(u, 2) * (.7 + .4 * a)
            o.location = V(ort) + V((math.cos(w) * r, math.sin(w) * r, gross * .5 + hoch * u))
            o.scale = (gross * (.4 + 1.1 * u),) * 3
            o.active_material.node_tree.nodes["sicht"].outputs[0].default_value = (1 - u) ** 1.3


def b08():
    stadt(glut=True, stark=1.6)
    h = Held()
    q = Q.Schlange()
    m = Q.MeteorMann(M_R, flamme, 4.0)
    lampen((0, 0, 1.8), 300, 150)
    pl = N.punktlicht((0, 0, 0), "#ff7a26", 0, 1.2)
    tk = N.punktlicht((0, 0, 0), "#4ff5e4", 0, .3)
    fr = Z.funkenregen(150, 5, (9, 12, 7))
    wl = [X.welle(1, .1, "#bffff8", 5), X.welle(1, .1, "#ffd9a0", 4)]
    rg = ringe(4, dick=.03)
    sb = staub(18)
    st = X.Kruemel(50, 3, (.03, .10), ("#94808c", "#6b5a66", "#ff8a30"))
    T = .62

    def f(t):
        x = max(0, t - T)
        steht(h, t, None, trink=K(t, (0, 1), (.5, 1)), links=finger(h, t, raus((t - .22) / .26)), handl="zeig" if t > .25 else "locker", poll=(-1, -.2, -.6), ort=(0, 0, -.0), hoch=-.02 - .10 * math.exp(-5 * x) * (x > 0) , kopf=(K(t, (0, 0), (T, 0), (T + .05, 5), (T + .4, 0)), 0, 0),
              wind=(.6 + 1.9 * math.exp(-2.2 * x) * (x > 0), (.9, -.9), 12), gesicht=dict(lid=(4, 4), braue=(-6, 6)))
        p = tip(h)
        if t < T:
            c = p + FL_D * M_R * .98 - FLUG * 17 * (1 - t / T)
        else:
            c = p + FL_D * (M_R * .98 - .16 * math.exp(-9 * x) * math.cos(24 * x) + .05 * math.sin(60 * x) * math.exp(-3 * x))
        e = glocken(t, (T,))
        m.stell(t, c, FLUG, 1, 0, neig=(24, 0, 34), mass=1, gesicht=dict(lid=(10 if t < T else 70,) * 2, braue=(24 if t < T else -18,) * 2, brauez=(-.02 if t < T else .05,) * 2, mund=(.18, -.03, .12) if t < T else (.10, -.02, .16), zaehne=1 if t < T else 0, blick=(0, 0) if t < T else (18, 24)))
        if x > 0:
            m.e.scale = [1 + .10 * math.exp(-8 * x) * math.cos(22 * x)] * 3
        pl.location = c + V((.6, -2.6, -.8))
        pl.data.energy = 700 * min(1, t / T) ** 2 + 1200 * e
        tk.location = p + V((0, -.3, 0))
        tk.data.energy = 500 * e
        q.stell(t, "schreck" if t < T else "wind", 1 if t < T else .3 + .7 * math.exp(-2 * x), hop=.12 * e)
        for i, w in enumerate(wl):
            u = (t - T - .05 * i) / .55
            X.sicht(w, (1 - u) ** 1.3 if 0 < u < 1 else 0)
            w.location, w.rotation_euler = p, FL_D.to_track_quat("X", "Z").to_euler()
            w.scale = (1, .2 + 8 * raus(u, 2), .2 + 8 * raus(u, 2))
        ring_stell(rg, t, p, FL_D, 2.6, .6, T, .08)
        staub_stell(sb, t, (0, 0, 0), T, 7, .8, .9)
        st.stell(t, (0, 0, .1), 4, 7, (1.2, 1.2, .1), ab=T)
        fr(t, (0, 1, 3), 1 + 3 * e)
        cam(lerp((1.15, -6.6, 1.05), (.85, -5.6, 1.25), raus(t / 1.5, 2)) + zitter(t, .8 * min(1, t / T) + 6 * e), lerp((-.75, 0, 2.55), (-.85, 0, 2.7), t / 1.5) + zitter(t + 2, 4 * e), 26, K(t, (0, 8), (T, 4), (T + .1, -4), (1.5, 0)))
    return f


def b09():
    stadt(glut=True, stark=1.8)
    h = Held()
    q = Q.Schlange()
    m = Q.MeteorMann(M_R, flamme, 4.0)
    lampen((0, 0, 1.9), 320, 150)
    N.flaeche((-4.2, -5, 6.5), (-2.2, 1, 4), "#ffd2b0", 500, 2)
    pl = N.punktlicht((0, 0, 0), "#ff7a26", 0, 1.2)

    def f(t):
        G = START["b09"] + t
        w = raus((t - .78) / .30)                                          # Flamme geht aus
        fort = rein((t - 1.05) / .75, 2)
        k = weich((t - .95) / .25)
        l = V(finger(h, t, 1)).lerp(V((-.60, -.28, .80)), k)
        steht(h, t, G, links=l, handl="zeig", poll=(-1, -.2, -.6), kopf=(0, 0, K(t, (0, 0), (.2, -16), (.9, -16), (1.2, 0))), gesicht=dict(blick=(K(t, (0, 0), (.15, -20), (.9, -20), (1.15, 0)), K(t, (0, 0), (.15, 14), (.9, 14), (1.15, 0))), braue=(-6, 8), brauez=(-.02, .015)), wind=(.5 - .3 * w, (.7, -.5), 8))
        p = V((-1.16, .47, 2.33))
        c = p + FL_D * (M_R * .98 + .03 * math.sin(t * 9)) + V((-.4, 6, 1.6)) * fort
        o = .0
        m.stell(t, c, FLUG, 1 - w, w, neig=(24 - 8 * w, 5 * math.sin(t * 3), 34 - 14 * fort), gesicht=dict(lid=(K(t, (0, 70), (.75, 66), (1.0, 20)) - 60 * zwinker(t, [.35, 1.3]),) * 2, unterlid=(-70,) * 2, braue=(K(t, (0, -18), (.8, -26)),) * 2, brauez=(.05,) * 2, blick=(K(t, (0, 18), (.8, 18), (1.05, -14)), 24), mund=(.09, -.035 * (1 - w) - .02, .10 * (1 - w)), zaehne=0))
        pl.location = c + V((.6, -2.6, -.8))
        pl.data.energy = 600 * (1 - .85 * w)
        q.stell(t, "schreck" if t < .9 else "ruhig", 1)
        cam(lerp((.75, -5.6, 1.55), (.55, -5.1, 1.7), weich(t / 1.6)) + hand(t) + zitter(t, .4 * (1 - w)), lerp((-.85, 0, 2.75), (-.80, 0, 2.70), t / 1.6), 28, K(t, (0, 0), (1.6, 2)))
    return f


def meteor_hinten():
    m = Q.MeteorMann(M_R, flamme, 3.2)

    def f(t, gesicht=None, hop=0):
        x, y, z = Q.METEOR_ORT
        m.stell(t, (x, y, z + .22 * math.sin(t * 2.1) + hop), (0, .2, -1), .10, .8, neig=(10, 4 * math.sin(t * 1.5), 6), gesicht=gesicht or dict(lid=(30 - 60 * zwinker(t, [1.1]),) * 2, unterlid=(-60, -60), braue=(-10, -10), brauez=(.03, .03), blick=(0, 10), mund=(.10, .0, 0)))
    return f


RIES = V((-2, 150, 0))


def riesenlicht(kraft=1.0, warm="#ffb884", x=-1):
    a = N.sonne((-.9 * x, -.55, .55), warm, 1.6 * kraft, 6)
    b = N.sonne((.9 * x, .35, .4), "#7a8cff", 1.5 * kraft, 6)
    return a, b


def welt_kraft():
    n = [k for k in bpy.context.scene.world.node_tree.nodes if k.type == "BACKGROUND"]
    v = [k.inputs[1].default_value for k in n]

    def f(x):
        for k, a in zip(n, v):
            k.inputs[1].default_value = a * x
    return f


def b10():
    hi, so, H = stadt(sonne=(-.02, 1, .40), stark=3.4, dunst=("#7c3f78", 460, .60))
    hell = welt_kraft()
    h = Held()
    q = Q.Schlange()
    rh, mh = ritter_hinten(0), meteor_hinten()
    ri = Q.Riese()
    lp = lampen((0, 0, 1.6), 260, 120)
    kante = N.sonne((-.02, 1, .55), "#ffb060", 0, 4)

    def f(t):
        G = START["b10"] + t
        u = weich((t - .25) / 1.75)
        e = glocken(t, (.35, .85, 1.35))
        ri.p.pose(ort=RIES + V((0, 0, -142 * (1 - u))), l=(-.95, -.35, .20 + .1 * u), r=(.95, -.35, .20 + .1 * u), handl="krall", handr="krall", kopf=(4, 0, 0), neig=(4, 0, 0))
        ri.p.g.setzen(lid=(16, 16), braue=(16, 16), mund=(.17, -.02, 0))
        d = weich((t - .55) / 1.2)
        hell(1 - .45 * d)
        so.data.energy = 3.4 * (1 - .92 * d)
        kante.data.energy = 5 * d
        for l_ in lp:
            l_.data.energy = l_.data.energy
        lp[0].data.energy, lp[1].data.energy = 260 * (1 - .55 * d), 120 * (1 + .6 * d)
        q.stell(t, "ruhig" if t < .9 else "hoch", weich((t - .9) / .3), hop=.08 * e)
        rh(t, -26 * weich((t - 1) / .4), Q.SCHRECK if t > 1 else None, hop=.05 * e)
        mh(t, Q.SCHRECK if t > 1.1 else None)
        steht(h, t, G, trink=K(t, (1.95, 0), (2.2, 1)), kopf=(0, 0, 0), gesicht=dict(blick=(0, K(t, (.75, 0), (1.0, -24), (1.5, -24), (1.8, 0)))))
        cam(lerp((.75, -5.2, .75), (.45, -4.7, .70), t / 2.4) + zitter(t, .2 + 1.6 * e), lerp((-.2, 4, 2.7), (-.25, 4, 4.0), weich(t / 2.0)) + zitter(t + 2, 1.0 * e), 22, K(t, (0, 3), (2.4, -1)))
    return f


def riese_beugt(ri, t, o, z, tief=1.0, ort=RIES, hoch=0):
    ri.p.pose(ort=ort, neig=(24 * tief - 5 * o, 0, 2 * math.sin(t * 2)), kopf=(10 * tief - 7 * o, 2 * math.sin(t * 11) * o, 0), l=(-.90, -.75, .20 + .05 * o), r=(.90, -.75, .20 + .05 * o), handl="krall", handr="krall", hoch=hoch)
    ri.p.g.setzen(**dict(dict(lid=(34, 34), unterlid=(-55, -55), braue=(12 + 10 * o, 12 + 10 * o), brauez=(.01, .01), blick=(0, 26)), **Q.riese_rede(o, z)))


def b11():
    hi, so, H = stadt(sonne=(-.02, 1, .30), stark=.6, dunst=("#b0608a", 300, .60))
    welt_kraft()(.55)
    h = Held()
    q = Q.Schlange()
    ri = Q.Riese()
    rh, mh = ritter_hinten(0), meteor_hinten()
    riesenlicht(2.6)
    N.sonne((.25, 1, .6), "#ffae60", 4.0, 4)
    lampen((0, 0, 1.6), 200, 200)

    def f(t):
        G = START["b11"] + t
        o, z = lippen("riese", G)
        a = weich(t / .5)
        riese_beugt(ri, t, o, z, .5 + .5 * a, RIES + V((0, -28 * a, 0)))
        q.stell(t, "hoch", 1, hop=.12 * o)
        rh(t, -24, Q.SCHRECK, hop=.06 * o)
        mh(t, Q.SCHRECK)
        steht(h, t, None, trink=1, wind=(.4 + 1.0 * o, (.3, -1), 10), gesicht=dict(lid=(8, 8)))
        cam(lerp((.95, -4.6, .55), (.75, -4.2, .60), t / 2) + zitter(t, .3 + 2.6 * o), lerp((-.2, 4, 4.9), (-.25, 4, 4.7), t / 2) + zitter(t + 2, 1.8 * o), 20, K(t, (0, 5), (2, -3)))
    return f


def b12():
    hi, so, H = stadt(sonne=(-.02, 1, .30), stark=.8, dunst=("#b0608a", 300, .60))
    welt_kraft()(.6)
    h = Held()
    q = Q.Schlange()
    ri = Q.Riese()
    riesenlicht(2.4)
    N.sonne((.25, 1, .6), "#ffae60", 4.0, 4)
    lampen((0, 0, 1.8), 260, 160)
    zi = N.zufall(5)
    D = []
    for i in range(46):
        f_ = [("#a8402e", .34, .26, .06), ("#ffd23c", .22, .02, .26), ("#8a5a34", .26, .26, .26), ("#6f8f3a", .10, .02, .10), ("#36c9b8", .22, .02, .26)][i % 5]
        D.append((ding(klotz(*f_[1:], .2, arc=1, flach=1), stoff(f_[0], rau=.7, fleck=.1)), zi.uniform(-4.5, 4.5), zi.uniform(.4, 5), zi.random(), zi.random()))
    s = Z.Schwarm(160, W.gluehen("#fff0d8", 1.6, .6, .5), None, 3)
    a = s.r.random((160, 4))
    CUT = .52
    kopfz = 0

    def f(t):
        G = START["b12"] + t
        o, z = lippen("riese", G)
        riese_beugt(ri, t, min(1.5, 1.7 * max(o, .4 * (t > .1))), z, 1.0, RIES + V((0, -28, 0)))
        x = t - CUT
        q.stell(t, "wind", 1)
        steht(h, t, None, trink=1, wind=(2.2, (.4, -1.2), 15), neig=(-3, 0, 0), kopf=(2, 0, 0), gesicht=dict(lid=(-10, -10), braue=(-4, 3)))
        for b, x_, z_, u, v in D:
            y = 14 - ((u * 26 + t * 24) % 26)
            b.location = (x_ + math.sin(9 * t + u * 9) * .4, y, z_ + math.cos(8 * t + v * 9) * .5)
            b.rotation_euler = (t * 11 + u * 6, t * 9 * v, v * 6)
            b.hide_render = t < CUT or (abs(x_) < 1.1 and y < 1.0)
        p = np.stack([a[:, 0] * 12 - 6, 14 - ((a[:, 1] * 22 + t * (26 + 10 * a[:, 3])) % 22), a[:, 2] * 5.5 + .1], 1)
        p[:, 0] += np.where(np.abs(p[:, 0]) < .8, 1.5 * np.sign(p[:, 0]), 0)
        s.stell(p, .010 + .012 * a[:, 3], np.outer(.55 + .5 * a[:, 3], (0, 1, 0)))
        s.o.hide_render = t < CUT
        if t < CUT:
            bpy.context.view_layer.update()
            c = ri.p.kopf.matrix_world.translation
            u = raus(t / CUT, 2)
            cam(c + V(lerp((18, -92, -20), (8, -74, -22), u)) + zitter(t, 26 * o), c + V((0, -10, -10)) + zitter(t + 2, 14 * o), 34, K(t, (0, -8), (CUT, 4)))
        else:
            cam(lerp((.55, -4.2, 1.45), (.40, -3.8, 1.6), x / .9) + zitter(t, 2.6), V((.05, 0, 1.75)) + zitter(t + 2, 1.6), 28, 4 * math.sin(t * 9), (0, -.4, 2), 2.8)
    return f


def b13():
    hi, so, H = stadt(sonne=(-.3, 1, .30), stark=1.6, dunst=("#b0608a", 300, .60), leinen=False)
    welt_kraft()(.7)
    h = Held()
    q = Q.Schlange()
    ri = Q.Riese()
    riesenlicht(1.8)
    lampen((0, 0, 1.9), 330, 150)

    def f(t):
        G = START["b13"] + t
        ri.p.pose(ort=(4, 128, -76), neig=(12, 0, 0), kopf=(8, 0, 0))
        ri.p.g.setzen(lid=(40 - 70 * zwinker(t, [.75], .2),) * 2, unterlid=(-60, -60), braue=(K(t, (.55, 16), (.8, -14)),) * 2, brauez=(K(t, (.55, 0), (.8, .04)),) * 2, blick=(0, 24), mund=(.15, -.02, K(t, (.5, .16), (.8, .02))))
        q.stell(t, "schreck", 1)
        k = raus((t - .16) / .22)
        l = V((-.48, -.08, .02)).lerp(V((-.52, -.34, .92)), k)
        steht(h, t, G, trink=K(t, (0, 1), (.10, 1), (.30, 0)), links=l, handl=((82, 92), (84, 94), (86, 94), (88, 94), -40) if k > .3 else "locker", poll=(-.8, .2, -.7), hdl=(-95 * k, 0, 0), kopf=(K(t, (0, 4), (.3, -2)), 0, 0), wind=(.5 * math.exp(-3 * t) + .2, (.3, -.8), 8), gesicht=dict(lid=(K(t, (0, -8), (.3, 2)) - 60 * zwinker(t, [.95]),) * 2, blick=(0, 0)))
        cam(lerp((.35, -3.6, 1.72), (.20, -3.2, 1.80), weich(t / 1.1)) + hand(t), V((.10, 0, 2.12)), 27, K(t, (0, -2), (1.1, 1)))
    return f


def b14():
    hi, so, H = stadt(sonne=(-.30, 1, .22), stark=3.0, dunst=("#d9708f", 320, .60))
    h = Held()
    q = Q.Schlange()
    ri = Q.Riese()
    rh, mh = ritter_hinten(0), meteor_hinten()
    riesenlicht(1.2)
    lampen((0, 0, 1.8), 330, 150)
    N.flaeche((-2, -2, 9), (1.4, 6, 2), "#ffd2a8", 1500, 4)
    sb = staub(22, "#d9a890", 5)
    T = 1.66

    def f(t):
        G = START["b14"] + t
        o, z = lippen("riese", G)
        e = glocken(t, (T,))
        s = rein((t - 1.38) / (T - 1.38), 2) if t < T else 1 + .05 * math.exp(-5 * (t - T)) * math.cos(20 * (t - T)) - .05
        b = K(t, (0, .75), (1.3, .1))
        ri.p.pose(ort=RIES + V((0, 0, 0)), hoch=-.62 * s, neig=(22 * b - 6 * s, 0, 0), kopf=(6 - 4 * o, K(t, (.05, 0), (.35, 8), (.9, 0)), 0), fl=(-.32, -.95 * s, .06 * s), fr=(.32, -.95 * s, .06 * s), l=V((-.90, -.45, .20)).lerp(V((-.60, -.62, .16)), s), r=K(t, (.05, (.90, -.45, .20)), (.35, (.26, -.62, .70)), (.9, (.26, -.62, .70)), (1.3, (.60, -.62, .16))), handr="zeig" if t < 1.1 else "locker")
        ri.p.g.setzen(**dict(dict(lid=(30 - 70 * zwinker(t, [.7], .2),) * 2, unterlid=(-55, -55), braue=(-12, -12), brauez=(.03, .05), blick=(K(t, (.1, 0), (.35, 14), (.75, 14), (.95, 0)), K(t, (.1, 20), (.35, -16), (.75, -16), (.95, 14)))), **Q.riese_rede(o, z, .8)))
        q.stell(t, "ruhig" if t < T else "schreck", 1, hop=.7 * e)
        rh(t, 0, Q.SCHRECK if t > T else None, hop=.8 * e * math.sin(min(1, (t - T) * 4) * math.pi) if t > T else 0)
        mh(t, None, .5 * e)
        steht(h, t, None, trink=1, ort=(0, 0, .18 * e * (t > T)), wind=(.2 + 1.2 * e, (.2, -1), 9))
        for i, h_ in enumerate(H):
            h_.location.z = .35 * abs(math.sin((t - T) * 16 + i)) * e if t > T else 0
        for (o_, w, a) in sb:
            u = (t - T) / 1.1
            o_.hide_render = not 0 < u < 1
            if 0 < u < 1:
                o_.location = V(RIES) + V((math.cos(w) * 95 * raus(u, 2), -20 + math.sin(w) * 60 * raus(u, 2), 6 + 9 * u))
                o_.scale = (12 + 20 * u,) * 3
                o_.active_material.node_tree.nodes["sicht"].outputs[0].default_value = (1 - u) ** 1.2
        cam(lerp((-2.5, -6.0, 3.0), (-2.1, -7.6, 3.4), weich(t / 1.6)) + zitter(t, 7 * e), lerp((-.05, 4, 6.6), (.35, 4, 4.6), weich((t - .5) / 1.1)) + zitter(t + 2, 4 * e), 21, K(t, (0, -3), (2.4, 1)))
    return f


def b15():
    hi, so, H = stadt(sonne=(-.30, 1, .22), stark=3.0, dunst=("#d9708f", 320, .60))
    ba = Q.Baeckerei(korb_leer=True)
    ba.korb.location.x = 1.35
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.type == "MESH" and -4 < o.matrix_world.translation.y < -.5 and o.matrix_world.translation.z > 2.4 and abs(o.matrix_world.translation.x) < 3:
            o.hide_render = True
    h = Held()
    q = Q.Schlange()
    ri = Q.Riese()
    rh, mh = ritter_hinten(0), meteor_hinten()
    riesenlicht(1.2)
    lampen((0, -.9, 1.9), 260, 120)

    def f(t):
        G = START["b15"] + t
        u = weich(t / .62)
        lw = h.p.lauf(t, 1.5, .26, .12) if t < .60 else {}
        ri.p.pose(ort=RIES, hoch=-.62, fl=(-.32, -.95, .06), fr=(.32, -.95, .06), l=(-.60, -.62, .16), r=(.60, -.62, .16), kopf=(6, 0, 4 * math.sin(t)))
        ri.p.g.setzen(lid=(30, 30), braue=(-10, -10), brauez=(.03, .03), blick=(0, 14), mund=(.17, .03, 0))
        q.stell(t), rh(t), mh(t)
        steht(h, t, G, ort=(0, .25 - 1.05 * u, 0), links=K(t, (.7, (-.48, -.08, .02)), (1.05, (-.34, -.56, .30))), handl="flach", **lw, kopf=(K(t, (.6, 0), (.9, 4)), 0, 0), gesicht=dict(lid=(K(t, (0, 2), (.5, 6), (.9, 12)) - 60 * zwinker(t, [.75]),) * 2, braue=(2, 4), brauez=(.0, .008)))
        cam(lerp((.62, -3.02, 1.80), (.36, -2.92, 1.88), weich(t / 1.6)) + hand(t), lerp((.02, 0, 2.12), (.06, 0, 2.14), t / 1.7), lerp((19, 0, 0), (21, 0, 0), t / 1.7).x, K(t, (0, -3), (1.7, 1)))
    return f


def baecker(b, t, G):
    o, z = lippen("bram", G)
    b.pose(ort=(-.10, -2.92, -.42), dreh=180, neig=(4 - 4 * o, K(t, (0, 0), (.5, -4), (1.9, 4)), 0), kopf=(-2 - 5 * o, 5 * math.sin(t * 2.2), K(t, (1.75, 0), (2.05, 34), (3.6, 34))), l=(-.66, -.46, K(t, (.7, .55), (.95, .86))), r=K(t, (0, (.66, -.46, .55)), (.9, (.66, -.46, .86)), (1.75, (.66, -.46, .86)), (2.05, (.95, -.34, .72))), handl="flach", handr="flach" if t < 1.9 else "zeig", hoch=.02 * o)
    b.g.setzen(**dict(bram_rede(G), lid=(44 - 60 * zwinker(t, [.45, 2.6]),) * 2, braue=(-18, -18), brauez=(.045, .045), blick=(K(t, (1.7, 0), (1.95, 24)), 10)))
    return o


def b16():
    stadt(sonne=(.2, -1, .30), stark=2.2, voll=False)
    ba = Q.Baeckerei(korb_leer=True)
    ba.korb.location.x = .25
    b = F.bram()
    Q.muetze(b)
    h = Held()
    ta = Q.Taube(1.5)
    br = Q.broetchen(None, .95)
    kr = X.Kruemel(22, 3, (.006, .018), ("#f0c070", "#d98a34"))
    a = N.flaeche((2.4, .8, 3.2), (0, -2.8, 2.1), "#ffd9b0", 260, 1.4)
    N.flaeche((-2.6, .4, 2.6), (0, -2.8, 2.0), "#9a9cff", 90, 2)
    pf = N.flaeche((-1.6, -.2, 2.5), (-1.45, -1.9, 1.2), "#ffe2b0", 60, .6)
    krm = X.Kruemel(1, 1)

    def f(t):
        G = START["b16"] + t
        o = baecker(b, t, G)
        steht(h, t, None, ort=(.72, -.55, 0), dreh=8, kopf=(K(t, (.9, 0), (1.2, 8), (1.8, 0)), 0, K(t, (1.9, 0), (2.2, 26))))
        pick = max(0, math.sin(t * 15)) ** 3
        P = V((-1.42, -1.72, 1.06))
        ta.stell(P, K(t, (2.7, 168), (2.95, 150)), 10 * pick, (34 * pick if t < 2.95 else -8, K(t, (2.9, 0), (3.05, 18))))
        br.location, br.rotation_euler = P + V((.20, .30, 0)), (0, 0, R(18))
        kr.stell(t % .42, P + V((.05, .30, .12)), .22, 1.6, (.03, .03, .03))
        e = weich((t - 1.92) / .32)
        u = weich(t / 1.8)
        cam(V(lerp((.10, 1.9, 2.05), (.0, 1.15, 2.10), u)).lerp(V((-1.05, .25, 1.55)), e).lerp(V((-1.20, -.05, 1.42)), weich((t - 2.3) / 1.3)) + hand(t), V(lerp((-.05, -2.8, 2.05), (-.05, -2.8, 2.02), u)).lerp(V((-1.40, -1.62, 1.27)), e), lerp((31, 0, 0), (36, 0, 0), e).x, K(t, (0, 2), (1.9, -2), (2.1, 5), (3.6, 0)))
    return f


def b17():
    hi, so, H = stadt(sonne=(-.30, 1, .22), stark=3.0, dunst=("#d9708f", 320, .60))
    h = Held()
    q = Q.Schlange()
    ri = Q.Riese()
    rh, mh = ritter_hinten(0), meteor_hinten()
    riesenlicht(1.2)
    lampen((0, 0, 1.8), 330, 150)
    N.flaeche((-2, -2, 9), (1.4, 6, 2), "#ffd2a8", 1500, 4)

    def f(t):
        a = feder(t / .30, 9, 6)
        S_ = dict(Q.SCHRECK, mund=(.12, -.02, .22 * a))
        ri.p.pose(ort=RIES, hoch=-.62, fl=(-.32, -.95, .06), fr=(.32, -.95, .06), neig=(10 * a, 0, 0), kopf=(4, 0, 0), l=(-.46, -.34, 1.05), r=(.46, -.34, 1.05), poll=(-1, 0, -.4), polr=(1, 0, -.4), handl="flach", handr="flach")
        ri.p.g.setzen(**dict(S_, blick=(0, 16)))
        q.stell(t, "schreck", a)
        rh(t, 0, S_)
        mh(t, dict(S_, blick=(0, 10)))
        steht(h, t, None, trink=0, kopf=(0, 0, 0), gesicht=dict(lid=(K(t, (0, 12), (.4, 2)) - 60 * zwinker(t, [.35, .75]),) * 2, braue=(2, 2), brauez=(-.005, -.005), mund=(.085, -.012, 0)))
        cam(lerp((-1.0, -5.4, 1.35), (-.6, -4.4, 1.65), raus(t / 1.1, 2)) + hand(t), lerp((.25, 4, 3.55), (.15, 4, 3.15), raus(t / 1.1, 2)), 22, K(t, (0, -4), (1.1, 0)))
    return f


def b18():
    CUT = 1.34
    stadt(sonne=(-.30, 1, .22), stark=3.0, dunst=("#d9708f", 320, .60))
    h = Held()
    q = Q.Schlange()
    rh, mh = ritter_hinten(0), meteor_hinten()
    la = lampen((0, 0, 1.9), 320, 140)
    ri = Q.Riese()
    riesenlicht(1.0)
    N.sonne((.5, 1, .5), "#ffc08a", 2.4, 5)
    wiese = [o for o in bpy.data.objects if o.name.startswith("d") and o.type == "MESH" and abs(o.location.y) > 70 and o.parent and o.parent.name.startswith("huegel")]
    HO = V((1.2, 232, 0))
    for x, y, g, k in ((-7.5, -9, 1.0, 1), (-10, -16, 1.3, 2), (8.5, -12, 1.1, 0), (12, -22, 1.4, 3), (-15, -30, 1.5, 4), (5.2, -5, .7, 2)):
        W.baum((HO.x + x, HO.y + y, 0), g, ("#4f7a34", "#6f8f3a", "#b0782f")[k % 3], k)
    N.flaeche(HO + V((0, 9, 6)), HO + V((0, -3, 0)), "#ffc890", 700, 6)
    N.flaeche(HO + V((3.5, 4.5, 4.5)), HO + V((0, 0, 1.8)), "#ffd2a8", 250, 2), N.flaeche(HO + V((-4, 3, 3)), HO + V((0, 0, 1.8)), "#8a8cff", 220, 2)

    def f(t):
        G = START["b18"] + t
        if t < CUT:
            for w in wiese:
                w.hide_render = False
            ri.p.pose(ort=RIES, hoch=-.62, fl=(-.32, -.95, .06), fr=(.32, -.95, .06), l=(-.60, -.62, .16), r=(.60, -.62, .16), kopf=(6, 0, 0))
            ri.p.g.setzen(lid=(30, 30), braue=(-16, -16), brauez=(.04, .04), blick=(0, 14), mund=(.12, -.03, 0))
            q.stell(t, "ruhig"), rh(t), mh(t)
            s = K(t, (0, 0), (.25, 1), (.62, -1), (.9, -.6))
            steht(h, t, G, hoch=-.012 + .028 * s, neig=(-2 * s, 0, 0), kopf=(K(t, (0, -8), (.3, -14), (.65, 10), (1.0, 0)), 0, K(t, (1.05, 0), (1.34, -40))), dreh=K(t, (1.0, 0), (1.34, -50)), gesicht=dict(lid=(K(t, (0, 0), (.25, -40), (.62, -30), (.8, 2)),) * 2, braue=(4, 4), brauez=(.0, .0)))
            cam(lerp((.30, -3.4, 1.95), (.12, -2.95, 2.0), weich(t / 1.3)) + hand(t), (.03, 0, 2.02), 34, K(t, (0, 2), (1.3, -2)), (0, -.35, 2.0), 1.4)
            return
        x = t - CUT
        for w in wiese:
            w.hide_render = True
        ri.p.pose(ort=RIES, hoch=-.62, fl=(-.32, -.95, .06), fr=(.32, -.95, .06), l=(-.60, -.62, .16), r=(.60, -.62, .16), kopf=(K(x, (1.0, 0), (1.5, 4)), 0, K(x, (.75, 0), (1.25, 96))))
        g = min(x, .72)
        lw = h.p.lauf(x, 1.4, .30, .14) if x < .72 else {}
        steht(h, t, G, ort=HO + V((-1.9 * (1 - g / .72) + 0, 0, 0)), dreh=K(x, (.42, 90), (.70, 160), (1.15, 160), (1.60, 24)), trink=K(x, (1.45, 0), (1.7, 1)), kopf=(0, 0, 0), wind=(.4, (.5, .6), 6), **lw)
        cam(HO + V(lerp((.9, 6.4, 1.15), (.6, 7.2, 1.5), weich(x / 1.8))) + hand(t), HO + V(lerp((0, 0, 3.9), (0, 0, 4.1), x / 1.8)), 23, K(x, (0, 4), (1.8, 0)))
    return f
