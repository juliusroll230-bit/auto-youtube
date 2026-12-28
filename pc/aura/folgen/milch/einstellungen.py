"""Die Einstellungen der Folge "Ich wollte nur Milch". Jede Funktion baut ihre Szene und gibt eine Funktion bild(t) zurück (t = Sekunden seit Schnitt)."""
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


# ================================================================ Folge "Ich wollte nur Milch"
def kopf_kalt(h, st):
    """Reif auf Haaren und Schultern: weisse Haube, Zapfen an Haaren und Nase."""


def m01():
    Z.kueche()
    ks = Z.Kuehlschrank()
    ks.e.location = (0, 1.25, 0)
    h = Held(saft=False)
    lampen((-.5, -.8, 1.8), 210, 60)
    ru = N.flaeche((.9, .2, 1.4), (-.7, -1.1, 1.8), "#4fd8ff", 0, 1.2)
    ru.visible_camera = False

    def f(t):
        G = START["m01"] + t
        o = K(t, (.42, 0), (.60, 10), (1.15, 92), (2.05, 104), art=lambda x: raus(x, 2))
        ks.stell(t + 4, o)
        ru.data.energy = 130 * min(1, o / 60)
        a = R(o)
        griff = V((1.55 / 2 - .02 - 1.35 * math.cos(a) - .28 * math.sin(a), 1.25 - .60 - .34 - 1.35 * math.sin(a), 1.62))
        q = weich((t - .85) / .35)
        ort = V((-.98, -.95, 0))
        z = griff - ort - V((0, 0, .94))
        r = V(z).lerp(V((.46, -.44, .30)), q)
        h.stell(t, ort=ort, dreh=K(t, (0, 14), (1.0, 0)), r=r, handr="halten" if q < .5 else "locker", links=(-.44, -.12, .02), kopf=(K(t, (0, 2), (1, -2)), 0, K(t, (.2, 22), (.7, 0))), neig=(0, -2 * (1 - q), 0),
                wind=(.25 + .9 * min(1, o / 60), (-.6, -.8), 9), gesicht=dict(h.rede(G), lid=(K(t, (0, 6), (1.5, 0)) - 60 * zwinker(t, [.45, 1.7]),) * 2, blick=(K(t, (.2, 18), (.7, 0)), 0), braue=(-6, 6), brauez=(-.02, .005)))
        u = raus(t / 2.0, 2)
        cam(lerp((.55, -7.4, 2.15), (.12, -5.9, 1.95), u) + hand(t) + zitter(t, .9 * math.exp(-5 * max(0, t - .6)) * (t > .6)), lerp((-.10, 0, 1.72), (-.20, 0, 1.72), u), 34, K(t, (0, 2), (2, -1.5)))
    return f


def m02():
    Z.kueche()
    ks = Z.Kuehlschrank(tief=16)
    ks.e.location = (0, 1.25, 0)
    ks.st.node_tree.nodes["kraft"].outputs[0].default_value = 1.7
    h = Held(saft=False)
    N.flaeche((0, .9, 1.9), (-.5, -1.5, 1.6), "#58d8ff", 340, 1.3).visible_camera = False
    lampen((-.6, -1.2, 1.9), 40, 40)
    D = []
    r = N.zufall(6)
    for i in range(16):
        fa = ("#ffd23c", "#ff6b57", "#7ee07a", "#fff4e0", "#8f7af0")[i % 5]
        D.append((ding(kugel(r.uniform(.05, .10), 16, lambda p, i=i: V((p.x, p.y * (1 + .5 * (i % 3)), p.z))), stoff(fa, rau=.3, glanz=.6)), r.uniform(-1.8, 1.8), r.uniform(.3, 3.0), r.uniform(-4.0, -1.5), r.random()))

    def f(t):
        ks.stell(t * 1.6 + 6, 104, 1.3)
        q = rein((t - .25) / .95, 2.0)                                      # Sog
        h.stell(t + 2, ort=(-.40 + .42 * q, -1.10 + 6.5 * q, .55 * q), dreh=180, neig=(-4 + 30 * q, 0, 0), kopf=(4 - 10 * q, 0, 0), wind=(1.1 + 1.2 * q, (0, -1.0), 11), links=lerp((-.46, -.10, .02), (-.40, -.50, .80), q), r=lerp((.46, -.10, .02), (.40, -.50, .86), q), handl="flach" if q > .1 else "locker", handr="flach" if q > .1 else "locker",
                fl=(-.14, .10 * q, .25 * q), fr=(.14, .30 * q, .15 * q))
        for o, x, z, y, a in D:
            v = rein((t - .10 - .35 * a) / 1.0, 2)
            o.location = V((x, y, z)).lerp(V((0, 4 + 5 * v, 1.6)), min(1, v * 1.2)) + V((.35 * math.sin(9 * v + 6 * a), 0, .35 * math.cos(9 * v + 6 * a))) * math.sin(math.pi * min(1, v))
            o.rotation_euler = (5 * t + a * 6, 3 * t, 0)
        e = rein((t - .60) / 1.05, 2.4)
        cam(V((1.0 * (1 - raus((t - .2) / .75, 2)), -5.0 + 11.5 * e, 2.5 - .88 * e)) + hand(t) + zitter(t, .4 + 2.2 * e), lerp((-.02, 1.2, 1.60), (0, 16, 1.65), e), K(t, (0, 32), (.6, 32), (1.65, 19)), 26 * e)
    return f


def dinge_im_strudel():
    r = N.zufall(9)
    L = []
    gelb, rot, gr, we, or_ = stoff("#ffcf4a", rau=.35, glanz=.5, fleck=.05), stoff("#f0463c", rau=.2, glanz=.9), stoff("#5fc04a", rau=.4, fleck=.1), stoff("#fff6ea", rau=.4, fleck=.03), stoff("#ff8a2a", rau=.45, fleck=.08)
    def moehre():
        e = leer("m")
        ding(X.dreh([(0, -.42), (.03, -.40), (.10, .05), (.12, .16), (.07, .22), (0, .22)], 24), or_, e)
        for w in range(5):
            ding(straehne([(0, 0, .2), (.05 * math.cos(w * 1.3), .05 * math.sin(w * 1.3), .36), (.12 * math.cos(w * 1.3), .12 * math.sin(w * 1.3), .48)], .05, .03, rillen=0, n=8, s=8), gr, e)
        return e
    def kaese():
        e = leer("k")
        ding(N.netz([(-.3, -.2, 0), (.3, -.2, 0), (0, .35, 0), (-.3, -.2, .28), (.3, -.2, .28), (0, .35, .28)], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], False), gelb, e)
        for x, y, z, g in ((-.12, -.2, .15, .06), (.13, -.2, .10, .045), (.02, -.2, .22, .035), (0, 0, .28, .06)):
            ding(kugel(g, 16), stoff("#d89a20", rau=.6), e, (x, y, z))
        return e
    def ei():
        e = leer("e")
        ding(kugel(.15, 28, lambda p: V((p.x, p.y, p.z * (1.32 if p.z > 0 else 1.05)))), we, e)
        return e
    def tomate():
        e = leer("t")
        ding(kugel(.19, 28, lambda p: V((p.x, p.y, p.z * .84))), rot, e)
        for w in range(5):
            ding(straehne([(0, 0, .155), (.07 * math.cos(w * 1.26), .07 * math.sin(w * 1.26), .19), (.15 * math.cos(w * 1.26), .15 * math.sin(w * 1.26), .15)], .05, .02, rillen=0, n=6, s=6), gr, e)
        return e
    for i, b in enumerate((moehre, kaese, ei, tomate, ei, kaese, moehre, tomate, ei, moehre, kaese, tomate)):
        L.append((b(), r.uniform(0, 6.28), r.uniform(1.35, 2.5), r.uniform(-1.5, 7), r.uniform(.7, 1.4), r.random()))
    return L


def m03():
    st = Z.strudel_stoff(farben=("#08104a", "#1a50f0", "#2adcff", "#f0ffff"), dreh_=.22, kraft=1.15, laenge=1.6, arme=4)
    Z.tunnel(st)
    w = bpy.data.worlds.new("nix")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .12, .35, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .8
    N.dunst_setzen(1e6, "#000000", 0)
    ding(kugel(1), licht_stoff("#e8ffff", 5, "ende"), None, (2.0, 68, -9)).scale = (4, .1, 4)
    h = Held(saft=True)
    lampen((0, 0, 1.5), 300, 0)
    N.flaeche((2.6, 2.6, 2.6), (0, 0, 1.6), "#4fe0ff", 420, 1.6), N.flaeche((-2.8, 2.2, .4), (0, 0, 1.4), "#7a6aff", 380, 1.6)
    L = dinge_im_strudel()
    s = Z.Schwarm(150, licht_stoff("#dffcff", 5, "strich"), kugel(1, 6), 4)
    a = s.r.random((150, 3))

    def f(t):
        G = START["m03"] + t
        st.node_tree.nodes["zeit"].outputs[0].default_value = 3 + t * 1.5
        q = weich(t / 2.05)
        h.stell(t, ort=(.05 * math.sin(t * 3), 0, .10 * math.sin(t * 2.2)), dreh=K(t, (0, -20), (.8, 0), (2, 8)), trink=K(t, (0, 1), (.35, 1), (.70, 0)), neig=(-8, 5 * math.sin(t * 2), 0), kopf=(6, 0, 0), links=(-.62, -.10, .62 + .05 * math.sin(t * 4)), handl="locker",
                fl=(-.17, -.20 + .05 * math.sin(t * 5), .30), fr=(.17, .28 + .05 * math.sin(t * 5 + 1), .12), fussdreh=(-22, 0), wind=(1.5, (.25, .9), 12),
                gesicht=dict(h.rede(G), lid=(K(t, (0, -8), (.8, 4)) - 60 * zwinker(t, [.62]),) * 2, braue=(K(t, (0, 0), (.3, -4)), K(t, (0, 4), (.3, 16))), brauez=(-.01, .03)))
        for i, (o, w_, r, y, g, v) in enumerate(L):
            yy = ((y + 2.0 - t * (2.2 + 2.0 * v)) % 9.5) - 2.6
            ww = w_ + t * (1.3 + .6 * v)
            o.location = (r * math.cos(ww), yy, 1.3 + r * 1.15 * math.sin(ww))
            o.rotation_euler = (t * 2.4 + v * 6, t * 1.7 + v * 4, v * 6)
            o.scale = (g * 1.25,) * 3
        y = (a[:, 1] * 60 - t * 45) % 60 - 6
        ww = a[:, 0] * 6.28 + t * .8
        r = 1.9 + 1.2 * a[:, 2]
        s.stell(np.stack([r * np.cos(ww), y, 1.3 + r * np.sin(ww)], 1), .008 + .010 * a[:, 2], np.stack([0 * y, 0 * y + .9, 0 * y], 1))
        cam(lerp((.55, -4.9, 1.0), (-.25, -3.7, 1.75), q) + hand(t, 2), (.02, 0, K(t, (0, 1.45), (2, 1.72))), 30, K(t, (0, -24), (1.0, -6), (2.05, 9)))
    return f


def m04():
    Z.eishalle()
    ks = Z.Kuehlschrank()
    ks.e.location, ks.e.rotation_euler = (1.35, 1.0, 0), (0, 0, R(-20))
    h = Held(saft=True)
    N.flaeche((-2.5, -3.5, 3.2), (0, 0, 1.4), "#ffd8b0", 300, 1.6), N.flaeche((2.8, 3.0, 3.4), (0, 0, 1.6), "#8fe8ff", 420, 1.6)
    fl = Z.flocken()

    def f(t):
        G = START["m04"] + t
        ks.stell(t + 9, K(t, (0, 100), (1.8, 84)))
        g = min(1, t / 1.0)
        h.stell(t, ort=(.25 - .55 * raus(g, 2), .2 - 1.1 * raus(g, 2), 0), dreh=K(t, (0, -20), (1.2, 172), (1.8, 176)) if False else 176, kopf=(K(t, (.3, 0), (1.3, -26)), 0, K(t, (0, -10), (1.6, 8))), wind=(.8, (.5, .3), 7), links=(-.46, -.08, .03), trink=0)
        fl(t, (0, 2, 3.5))
        u = weich(t / 1.8)
        cam(lerp((-.2, -5.0, 1.2), (.35, -12.5, 2.7), raus(t / 1.7, 2.2)) + hand(t), lerp((0, 0, 1.9), (0, 6, 5.4), raus(t / 1.5, 2)), lerp((36, 0, 0), (22, 0, 0), u).x, K(t, (0, -4), (1.8, 2)))
    return f


def m05():
    Z.eishalle(6.5)
    d = Z.Drache()
    d.w.scale = (1.25,) * 3
    h = Held(saft=True)
    N.flaeche((-2.2, -3.4, 2.8), (0, -1, 1.9), "#ffd8b0", 260, 1.4)
    N.flaeche((5, 1, 9), (0, 5, 6), "#d8f8ff", 1500, 3), N.flaeche((-6, 0, 3), (0, 5, 5), "#7a8aff", 900, 3)
    fl = Z.flocken()

    def f(t):
        G = START["m05"] + t
        q = raus((t - .10) / 1.0, 2.4)
        d.stell(kopf=(.5 - .4 * q, 2.4 - .9 * q, 1.2 + 3.7 * q), dreh_=(K(t, (0, 34), (.9, 27)), 0, 6 - 6 * q), maul=.08 + .10 * weich((t - 1.0) / .3), lid=K(t, (.40, -80), (.70, 26)), braue=22, glut=K(t, (.45, .2), (.75, 3.4)), pupille=.75, blick=(0, 20), rumpf=(0, 6.2, 1.2 + .6 * q), fluegel=K(t, (.2, -50), (1.35, 8), art=lambda x: raus(x, 2)), rachen=30)
        h.stell(t + 1, ort=(0, -1.6, 0), kopf=(0, 0, K(t, (.5, 0), (.95, 10))), trink=K(t, (0, 0), (.75, 0), (1.15, 1)), links=(-.46, -.08, .02), wind=(.5, (.4, -.5), 7), gesicht=dict(h.rede(G), lid=(K(t, (0, 2), (.7, -6)) - 60 * zwinker(t, [.35]),) * 2, blick=(K(t, (.55, 0), (.75, 22), (1.2, 22)), 0), braue=(-4, K(t, (.4, 4), (.7, 16))), brauez=(-.02, .02)))
        fl(t, (0, 0, 3.5))
        cam(lerp((.15, -7.6, 1.15), (.05, -7.0, 1.0), weich(t / 1.35)) + hand(t) + zitter(t, .8 * math.exp(-4 * abs(t - .75))), lerp((0, 0, 2.6), (0, 0, 3.25), raus(t / 1.0, 2)), 27, K(t, (0, 2), (1.35, -2)))
    return f


def eisatem(n=230):
    fl = [flamme("#a8f4ff", "#1a7aff", .8, 7.5, .95, 1.0, 1.1), flamme("#e8ffff", "#58d0ff", 1.5, 5.5, .42, 1.1, 1.5)]
    s = Z.Schwarm(n, licht_stoff("#f4ffff", 3, "eissplitter"), None, 8)
    a = s.r.random((n, 4))

    def f(t, von, richtung, q):
        d = V(richtung).normalized()
        for i, o in enumerate(fl):
            o.hide_render = q <= .02
            o.location = von
            o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            o.scale = (.20 + .55 * q, .20 + .55 * q, max(.01, q))
            flackern(o, t * (3.0 + i))
        x = V((d.y, -d.x, 0)).normalized()
        y = d.cross(x)
        u = (a[:, 0] + t * (1.4 + a[:, 3])) % 1.0
        w, r = a[:, 1] * 6.28 + 3 * u, .10 + (1.5 * a[:, 2] ** .6) * u
        p = np.array(von)[None] + np.outer(u * 8 * q, d) + np.outer(r * np.cos(w), x) + np.outer(r * np.sin(w), y)
        s.stell(p, (.008 + .020 * a[:, 2]) * (q > .05), np.outer(.18 * np.ones(n), d))
    return f


def m06():
    Z.eishalle(6.5)
    d = Z.Drache()
    N.flaeche((3.5, -5, 7), (0, 0, 5), "#fff0dc", 900, 2.4), N.flaeche((-5, -2, 2.5), (0, 0, 4.4), "#6a8aff", 700, 3), N.flaeche((0, 4, 9), (0, 0, 5), "#c8f8ff", 1200, 3)
    fl = Z.flocken(300)
    at = eisatem()

    def f(t):
        G = START["m06"] + t
        o, z = lippen("drache", G)
        b = raus((t - .10) / .25)
        aus = weich((t - 1.75) / .25)
        mu = max(.10, min(1, .30 * b + 1.0 * o))
        w = zitter(t, 1.6 * o)
        k = V((.0, .4 - 1.4 * b, 4.7 + .25 * math.sin(3 * t))) + w * 1.5
        d.stell(kopf=k, dreh_=(K(t, (0, -14), (.25, 8), (1.9, 12)) - 4 * o, 3 * math.sin(t * 5), 4 * math.sin(t * 2.3)), maul=mu, lid=K(t, (0, 10), (.2, 36)), braue=26, glut=3.4 + 2 * o, pupille=.55, blick=(0, 14), rumpf=(0, 5.0, 1.6), fluegel=14 * math.sin(t * 3.1) + 6, rachen=520 * mu)
        bpy.context.view_layer.update()
        m = d.kopf.matrix_world
        at(t, m @ V((0, -2.35, -.95)), (-.55 + .1 * math.sin(t * 6), -1, -1.15), raus((t - .20) / .55, 2) * (1 - .5 * aus))
        fl(t, (0, -1, 4), wind=(.2, -2.8, -.4))
        cam(lerp((.9, -7.0, 2.3), (.45, -6.0, 2.6), t / 2.0) + zitter(t, .5 + 3.0 * o), lerp((.0, 0, 4.4), (.05, 0, 4.5), t / 2), lerp((27, 0, 0), (30, 0, 0), t / 2).x, K(t, (0, -7), (2, 5)))
    return f


def reif(h):
    """Weisse Haube, Zapfen an Haar, Nase und Aermeln, alles am Kopf fest."""
    we = Z.eisstoff("#ffffff", "#a8dcff", .3, .30, .5)
    p = h.p
    sn = stoff("#f6fbff", "stein", rau=.8, fleck=.03, leucht=.10, stark=.6)
    f = lambda q: V((q.x, q.y, q.z)) * (1 + .06 * N.rausch(q, 6))
    ding(kugel(1, 40, lambda q: V((q.x * .40, q.y * .36, q.z * (.17 if q.z > 0 else .05)))* (1 + .10 * N.rausch(q, 2.2))), sn, p.kopf, (.06, .0, p.kh / 2 + .25))
    for v in (-1, 1):
        ding(kugel(1, 28, lambda q: V((q.x * .20, q.y * .19, q.z * .09)) * (1 + .12 * N.rausch(q, 2.2))), sn, p.rumpf, (v * .44, 0, p.th + .015))
        ding(kugel(1, 20, lambda q: V((q.x * .13, q.y * .035, q.z * .035))), sn, p.kopf, (v * .155, -p.kt / 2 - .03, .165))
    r = N.zufall(4)
    for i in range(13):
        x = -.34 + .057 * i
        o = Z.kristall(r.uniform(.07, .20), .020, we, i, .1, p.kopf)
        o.location, o.rotation_euler = (x, -p.kt / 2 - .09 + .5 * abs(x) ** 2, p.kh / 2 - .03 - .05 * r.random()), (R(180), 0, 0)
    o = Z.kristall(.13, .028, we, 40, .1, p.kopf)
    o.location, o.rotation_euler = (0, -p.kt / 2 - .05, -.095), (R(180), 0, 0)


def m07():
    Z.eishalle()
    h = Held(saft=True)
    reif(h)
    N.flaeche((-2.4, -3.6, 2.8), (0, 0, 2), "#ffe0c0", 300, 1.6), N.flaeche((2.6, 2.4, 3.0), (0, 0, 1.9), "#8fe8ff", 380, 1.4), N.flaeche((-2.8, 2.0, 1.8), (0, 0, 1.9), "#7a9aff", 240, 1.4)
    fl = Z.flocken(200, weit=(6, 9, 6))
    na = [ding(kugel(.12, 24), W.rauch("#f4fbff", .30, 1.4, .5)) for _ in range(5)]

    def f(t):
        G = START["m07"] + t
        h.stell(t, trink=K(t, (0, 0), (1.3, 0)), links=(-.46, -.08, .02), kopf=(K(t, (0, -8), (.4, -12)), 0, 0), wind=(.6 * math.exp(-2 * t) + .15, (-.3, .9), 8), gesicht=dict(h.rede(G), lid=(K(t, (.05, -70), (.28, 2)) - 60 * zwinker(t, [.95]),) * 2, blick=(0, K(t, (.2, 0), (.35, -14))), braue=(-4, K(t, (.3, 2), (.5, 14))), brauez=(-.015, .02)))
        fl(t, (0, 0, 2.2), wind=(.1, .9, -.6))
        for i, o in enumerate(na):
            x = (t - .30 - .13 * i) / .8
            o.hide_render = not 0 < x < 1
            if 0 < x < 1:
                o.location = (.05 + .10 * i, -.55 - .9 * x, 2.0 + .25 * x)
                o.scale = (.5 + 1.8 * x,) * 3
                o.active_material.node_tree.nodes["sicht"].outputs[0].default_value = 1 - x
        cam(lerp((.12, -3.9, 1.95), (.0, -3.1, 2.02), weich(t / 1.3)) + hand(t), (0, 0, 1.98), 36, K(t, (0, -2), (1.3, 1)), (0, -.4, 2.0), 1.2)
    return f


def m08():
    Z.eishalle(6.0)
    d = Z.Drache()
    N.flaeche((3.5, -5, 6), (0, 0, 4), "#fff0dc", 800, 2.4), N.flaeche((-5, -2, 3), (0, 0, 3.6), "#8a9aff", 420, 3), N.flaeche((0, 4, 8), (0, 0, 4), "#c8f8ff", 1000, 3)
    fl = Z.flocken(160)
    h = Held(saft=True)
    reif(h)
    wu = Z.eisstoff("#ffffff", "#28c8ff", .2, .35, .45)
    W_ = [ding(klotz(.60, .60, .60, .16), wu) for _ in range(3)]

    def f(t):
        G = START["m08"] + t
        o, z = lippen("drache", G)
        q = weich((t - .08) / .40)
        k = V((.15 + .06 * math.sin(t * 7) * (1 - q), -.2, 4.3 - .75 * q))
        d.stell(kopf=k, dreh_=(4 + 5 * q, -9 * q, K(t, (0, 0), (.4, 8), (1.0, 8), (1.2, 0))), maul=.02 + .55 * o, lid=62 * (1 - .9 * max(zwinker(t, [.55, .85, 1.9], .2), 0)), unterlid=-70, braue=K(t, (0, 14), (.35, -26)), brauez=.12 * q, glut=.8, pupille=K(t, (0, .6), (.4, 1.35)), blick=(K(t, (.2, 0), (.35, 20), (.95, 20), (1.1, 0)), 10), rumpf=(0, 4.6, 1.3), fluegel=K(t, (0, 5), (.5, -34)), rachen=20)
        bpy.context.view_layer.update()
        mu = d.kiefer.matrix_world @ V((0, -1.6, .15))                     # Wuerfel purzeln aus dem Maul und bleiben vor ihm liegen
        for i, o_ in enumerate(W_):
            y = t - 1.00 - .14 * i
            o_.hide_render = y <= 0
            fa = .30 + .03 * i
            zi = V(((-1.15, -.42, .28)[i], -1.55 - .30 * (i % 2), .30))
            u = min(1, max(0, y) / fa)
            hu = abs(math.sin(math.pi * (y - fa) / .30)) * .55 * math.exp(-5.5 * (y - fa)) if y > fa else 0
            p = mu.lerp(zi, u)
            p.z = mu.z + (zi.z - mu.z) * u * u + hu
            o_.location = p
            q_ = 1 - math.exp(-5 * max(0, y))
            o_.rotation_euler = (2 * math.pi * q_, 0, .4 + i * .9 + 2 * q_)
            o_.scale = (min(1, max(.01, y / .10)),) * 3
        h.stell(t, ort=(.95, -3.4, 0), dreh=190, links=(-.46, -.08, .02), kopf=(-14, 0, 0), wind=(.2, (.3, .4), 6))
        fl(t, (0, 0, 3.5), wind=(.1, -.1, -.4))
        cam(lerp((-.55, -7.6, 2.4), (-.35, -6.9, 2.7), weich(t / 2.5)) + hand(t), lerp((.05, 0, 3.15), (.08, 0, 3.10), t / 2.5), 30, K(t, (0, 3), (2.5, -2)))
    return f


def m09():
    la, fe = Z.lavawelt()
    o = Z.lavafels(2.6, 2.0, fe, 3, .9)
    o.location = (0, 0, -1.2)
    ks = Z.Kuehlschrank(strudel=Z.strudel_stoff(farben=("#2a0a08", "#e03a0a", "#ffa024", "#fff0b0")))
    ks.licht.data.color = N.hexf("#ff8a3a")
    ks.e.location, ks.e.rotation_euler = (1.0, .5, .80), (0, 0, R(-16))
    h = Held(saft=True)
    N.flaeche((-2.6, -3.4, 3.6), (0, 0, 2.4), "#ffe0c0", 620, 1.6), N.flaeche((2.8, 3, 1.6), (0, 0, 2), "#ff5a1a", 600, 1.8), N.flaeche((-3, 2.6, 2), (0, 0, 2), "#ff7a2a", 380, 1.8)
    fu = Z.funkenregen()
    ge = [(flamme("#fff0a0", "#ff5a10", 3.2, 9, 1.0, 1.1, 1.2), x, y, a) for x, y, a in ((-4.6, 9, .25), (5.2, 13, .75), (-2.0, 26, 1.0))]

    def f(t):
        G = START["m09"] + t
        la.node_tree.nodes["zeit"].outputs[0].default_value = t
        ks.stell(t + 3, K(t, (0, 20), (.35, 104)))
        g = raus(t / .9, 2)
        h.stell(t, ort=(.45 - .95 * g, .1 - .9 * g, .80), dreh=K(t, (0, 0), (.6, 12), (1.1, 16)), links=(-.46, -.08, .02), kopf=(0, 0, K(t, (.5, 0), (.9, 26), (1.4, 10))), wind=(.9, (.5, .4), 8), gesicht=dict(h.rede(G), lid=(-4 - 60 * zwinker(t, [.5]),) * 2, blick=(K(t, (.5, 0), (.8, 22), (1.4, 0)), 0), braue=(-6, 8), brauez=(-.02, .01)))
        for o_, x, y, a in ge:
            q = raus((t - a) / .35, 2) * (1 - .35 * weich((t - a - .5) / .8))
            o_.hide_render = q <= 0
            o_.location, o_.scale = (x, y, 0), (.5 + .7 * q,) * 2 + (max(.01, q),)
            flackern(o_, t * 3)
        fu(t, (0, 5, 4), 1.4)
        u = raus(t / 1.8, 2)
        cam(lerp((.2, -5.6, 2.2), (.6, -8.6, 3.3), u) + hand(t) + zitter(t, .5), lerp((0, 0, 2.5), (.1, 6, 4.6), u), lerp((36, 0, 0), (25, 0, 0), u).x, K(t, (0, 5), (1.9, -3)))
    return f


def m10():
    la, fe = Z.lavawelt()
    o = Z.lavafels(2.6, 2.0, fe, 3, .9)
    o.location = (0, 0, -1.2)
    h = Held(saft=False)
    N.flaeche((-2.4, -3.4, 3.4), (0, 0, 2.6), "#ffd8b0", 330, 1.6), N.flaeche((2.8, 3, 2.6), (0, 0, 2.6), "#ff5a1a", 620, 1.8), N.flaeche((-3, 2.6, 3), (0, 0, 2.4), "#ff8a2a", 420, 1.8)
    fu = Z.funkenregen()
    k = Z.karton(None, 1.0)
    kae = stoff("#ffe600", rau=.22, fleck=.04, glanz=.8, leucht=.35)
    ha = ding(kugel(1, 40, lambda p: V((p.x * .30, p.y * .30, p.z * .20)) * (1 + .14 * N.rausch(p, 2))), kae)
    lo = stoff("#b87400", rau=.6, leucht=.1)
    for x, y, z_, g in ((-.10, -.25, .07, .055), (.12, -.235, .06, .04), (.0, -.22, .135, .035), (.20, -.17, .10, .035), (-.21, -.16, .12, .04)):
        ding(kugel(g, 16), lo, ha, (x, y, z_))
    z = N.zufall(3)
    fa = [(ding(N.netz([(0, 0, 0)] * (9 * 10), [(i * 10 + j, i * 10 + (j + 1) % 10, (i + 1) * 10 + (j + 1) % 10, (i + 1) * 10 + j) for i in range(8) for j in range(10)]), kae), 2 * math.pi * i / 7 + .3, z.uniform(.25, .75), z.random()) for i in range(7)]
    fb = [ding(kugel(1.0, 44, lambda p, i=i: p * (1 + .30 * N.rausch(p + V((i * 3, 0, 0)), 1.4, 4))), W.feuerball(.8)) for i in range(12)]
    rr = [(z.uniform(-1, 1), z.uniform(0, 1), z.uniform(.7, 1.4), z.uniform(0, .22)) for _ in fb]
    X_ = X.welle(1, farbe="#ffd890", kraft=4)
    li = N.punktlicht((0, 16, 6), "#ff9a3a", 0, 2)

    def f(t):
        G = START["m10"] + t
        la.node_tree.nodes["zeit"].outputs[0].default_value = 2 + t
        h.stell(t, ort=(0, 0, .80), r=(.40, -.62, .52), handr="halten", polr=(.9, .5, -.6), links=(-.46, -.08, .02), dreh=-4, kopf=(K(t, (0, 12), (.55, 10), (.9, -2)), 0, K(t, (0, -14), (.55, -14), (.9, 0))),
                wind=(.6 + 2.0 * math.exp(-2.4 * max(0, t - 1.38)) * (t > 1.38), (.1, -1.0), 9), gesicht=dict(h.rede(G), lid=(K(t, (0, 8), (.8, 0)) - 60 * zwinker(t, [.75]),) * 2, blick=(K(t, (0, -16), (.7, -16), (.85, 0)), K(t, (0, 12), (.8, 0))), braue=(-2, 6), brauez=(-.005, .01)))
        bpy.context.view_layer.update()
        m = h.p.haende["r"].w.matrix_world.translation
        c = V((m.x - .02, m.y - .22, m.z - .30 + .02 * math.sin(6 * t)))
        k.location, k.rotation_euler = c, (R(6), R(-7), R(18))
        ha.location = c + V((0, 0, .56))
        for o_, w, l, a in fa:
            L_ = l * (.45 + .75 * weich((t + .2) / 1.6))
            x0 = V((math.cos(w) * .25, math.sin(w) * .25, .58))
            P = N.catmull([c + V((0, 0, .60)), c + x0, c + V((math.cos(w) * .29, math.sin(w) * .29, .58 - L_ * .5)), c + V((math.cos(w) * .285, math.sin(w) * .285, .58 - L_))], 8)
            V_ = []
            for i, p in enumerate(P):
                g = (.075, .080, .070, .055, .042, .036, .042, .062, .016)[i] * (1 + .4 * a)
                V_ += [p + V((math.cos(2 * math.pi * j / 10) * g, math.sin(2 * math.pi * j / 10) * g, 0)) for j in range(10)]
            o_.data.vertices.foreach_set("co", [q for v in V_ for q in v])
            o_.data.update()
        x = t - 1.30                                                        # hinter ihm geht der Vulkan hoch, er schaut nicht hin
        li.data.energy = 60000 * max(0, 1 - abs(x - .15) / .6) if x > 0 else 0
        for o_, (a, b, g, v) in zip(fb, rr):
            y = x - v
            o_.hide_render = y <= 0
            if y > 0:
                q = raus(y / .55, 2)
                o_.location = (a * 7 * q, 22, .5 + (2 + 10 * b) * q)
                o_.scale = (g * 3.6 * q + .1,) * 3
                o_.active_material.node_tree.nodes["hitze"].outputs[0].default_value = 1.15 - 1.0 * y
        X_.location, X_.rotation_euler = (0, 21, 4), (0, 0, R(90))
        X_.scale = (1, 26 * raus(x / .6, 2) + .01, 26 * raus(x / .6, 2) + .01)
        X.sicht(X_, 1 - x / .5 if x > 0 else 0)
        fu(t, (0, 4, 4), 1.6 + 6 * (x > 0))
        cam(lerp((.45, -4.0, 2.55), (.05, -5.0, 2.45), weich((t - .6) / 1.2)) + hand(t) + zitter(t, 2.4 * math.exp(-3 * max(0, x)) * (x > 0)), lerp((.18, 0, 2.30), (.05, 0, 2.55), weich((t - .6) / 1.2)), 33, K(t, (0, 3), (2, -2)), (.2, -.4, 2.4) if t < .9 else None, 1.6 if t < .9 else 0)
    return f


def eisblock_insel():
    fe = stoff("#7a7f9a", "fels", rau=.9, fleck=.12, leucht=.03)
    f = lambda p: V((p.x * (1 + .18 * N.rausch(p, 1.2)), p.y * (1 + .18 * N.rausch(p + V((3, 0, 0)), 1.2)), p.z * (.10 if p.z > 0 else .75) * (1 + .5 * N.rausch(p, 2.0))))
    return ding(kugel(1.7, 48, f), fe, None, (0, 0, -.12))


def m11():
    Z.tiefes_all()
    ga = Z.Galaxie()
    ga.e.location, ga.e.rotation_euler, ga.e.scale = (-2, 60, 25), (R(56), R(-16), 0), (36, 36, 36)
    eisblock_insel()
    ks = Z.Kuehlschrank(strudel=Z.strudel_stoff(farben=("#140a3c", "#6a3af0", "#d08aff", "#fff4ff")))
    ks.licht.data.color = N.hexf("#c08aff")
    ks.e.location, ks.e.rotation_euler = (1.55, -.10, .0), (0, 0, R(-64))
    h = Held(saft=False)
    N.flaeche((-2.4, -3.0, 2.4), (0, 0, 1.4), "#ffd8c0", 160, 1.6), N.flaeche((1.0, 5, 3.6), (0, 0, 1.7), "#cfd8ff", 520, 2.4), N.flaeche((-3, 3, 1), (0, 0, 1.3), "#a07aff", 300, 2)
    st = X.Steine(16, 3, 30, (.10, .6), saat=8, farben=("#6a6f8a", "#54507a"))
    for i, s in enumerate(st.t):
        s["o"].location = (s["x"] * (5 + .5 * s["y"]), s["y"], -1 + 8 * s["a"])
        s["o"].scale = (s["g"],) * 3
    gl = Z.Glas(None, 1.0)
    gl.voll(0)

    def f(t):
        G = START["m11"] + t
        ks.stell(t + 5, K(t, (0, 100), (2.8, 80)))
        ga.stell(t * 1.6)
        h.stell(t, ort=(-.35, -.35, .02), dreh=K(t, (0, 150), (1.2, 178)), kopf=(K(t, (.2, 0), (1.5, -16)), 0, 0), links=(-.46, -.08, .02), r=(.44, -.10, .06), handr="halten", wind=(.55, (.4, .6), 4))
        bpy.context.view_layer.update()
        m = h.p.haende["r"].w.matrix_world
        gl.e.location = m @ V((0, -.10, -.42))
        for s in st.t:
            s["o"].rotation_euler = s["d"] * (1 + .3 * t)
        u = weich(t / 2.6)
        cam(lerp((-1.2, -4.2, 1.9), (-.35, -9.5, 1.3), u) + hand(t), lerp((-.2, 0, 1.75), (0, 14, 6.6), weich(t / 2.0)), lerp((40, 0, 0), (24, 0, 0), u).x, K(t, (0, -7), (2.8, 3)))
    return f


def m12():
    Z.tiefes_all()
    ga = Z.Galaxie()
    ga.e.location, ga.e.rotation_euler, ga.e.scale = (0, 16, 12.5), (R(52), R(-12), 0), (14, 14, 14)
    eisblock_insel()
    h = Held(saft=False)
    N.flaeche((-2.4, -3.0, 2.4), (0, 0, 1.4), "#ffd8c0", 190, 1.6), N.flaeche((1.0, 5, 3.6), (0, 0, 1.7), "#cfd8ff", 520, 2.4)
    gl = Z.Glas(None, 1.25)
    ru = N.punktlicht((0, 0, 0), "#e8e0ff", 0, .3)
    ws = Z.Schwarm(260, licht_stoff("#fff0dc", 6, "platz"), None, 11)
    wa = ws.r.normal(size=(260, 3))
    wa /= np.linalg.norm(wa, axis=1)[:, None]
    wb = .5 + 1.4 * ws.r.random(260)
    strom = ding(kugel(1), W.gluehen("#f0ecff", 4.5, 1.0, 1.2))

    def f(t):
        so = K(t, (.05, 0), (1.25, 1), art=lambda x: x ** 1.5)
        h.stell(t, ort=(-.10, -.2, .02), dreh=-8, r=K(t, (0, (.52, -.30, .95)), (.22, (.62, -.34, 1.36)), art=lambda x: raus(x, 2)), polr=(1, .4, .2), handr="halten", hdr=(0, 0, 0), links=(-.46, -.08, .02), kopf=(-20, 0, 12), wind=(.9 + 1.4 * so, (-.2, .6), 11),
                gesicht=dict(lid=(8, 8), blick=(16, -14), braue=(-4, 8), brauez=(-.01, .02), mund=(.11, .015, 0), schief=.03))
        bpy.context.view_layer.update()
        m = h.p.haende["r"].w.matrix_world.translation
        g = V((m.x, m.y - .15, m.z - .26))
        gl.e.location = g
        gl.voll(weich((t - .45) / .85), t, 60)
        bpy.context.view_layer.update()
        z = ga.e.matrix_world.inverted() @ (g + V((0, 0, .40)))
        ga.stell(3 + t * 2, so, z, 1.0)
        k = weich((t - .30) / .25) * (1 - weich((t - 1.14) / .10))
        a, b = g + V((0, 0, .42)), g + V((0, 0, .42)).lerp(V(ga.e.location) - g, .42)
        strom.hide_render = k <= .01
        strom.location = (a + b) / 2
        strom.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
        strom.scale = (.09 * k + .001, .09 * k + .001, (b - a).length / 2)
        ru.location = g + V((0, -.3, .5))
        ru.data.energy = 90 * k + 700 * math.exp(-9 * max(0, t - 1.10)) * (t > 1.10)
        x = t - 1.10
        q = raus(max(0, x) / .55, 2.5)
        ws.stell(np.array(g + V((0, 0, .45)))[None] + wa * (2.4 * q * wb)[:, None], (.014 * (1 - min(1, max(0, x) / .55)) * wb) if x > 0 else 0 * wb, wa * .10 * (1 - q))
        cam(lerp((.6, -5.4, .95), (.45, -4.4, 1.2), weich(t / 1.6)) + hand(t) + zitter(t, .3 + 1.6 * k + 3 * math.exp(-6 * max(0, x)) * (x > 0)), lerp((.15, 0, 2.75), (.22, 0, 2.60), t / 1.6), 25, K(t, (0, 8), (1.65, -5)))
    return f


def m13():
    Z.tiefes_all()
    eisblock_insel()
    h = Held(saft=False)
    lampen((0, 0, 2.0), 200, 110)
    N.flaeche((2.4, 2.4, 3.0), (0, 0, 1.9), "#b8a0ff", 300, 1.4)
    gl = Z.Glas(None, 1.3)
    s = Z.Schwarm(40, licht_stoff("#fff4e0", 6, "restfunke"), None, 5)
    a = s.r.random((40, 4))

    def f(t):
        G = START["m13"] + t
        h.stell(t, r=(.30, -.56, .58), handr="halten", polr=(.9, .5, -.5), links=(-.46, -.08, .02), kopf=(4, 0, K(t, (0, -10), (.25, 0))), wind=(.35, (.5, .4), 5), gesicht=dict(h.rede(G), lid=(-6 - 60 * zwinker(t, [.12, 1.0]),) * 2, blick=(K(t, (.08, -14), (.24, 0)), 0), braue=(-4, 12), brauez=(-.015, .018)))
        bpy.context.view_layer.update()
        m = h.p.haende["r"].w.matrix_world.translation
        g = V((m.x - .02, m.y - .16, m.z - .30))
        gl.e.location = g
        gl.voll(1, 2 + t, 9)
        u = (a[:, 0] + t * .5) % 1
        s.stell(np.stack([g.x + .22 * np.cos(a[:, 1] * 6.3 + 3 * u) * (1 + u), g.y + .22 * np.sin(a[:, 1] * 6.3 + 3 * u), g.z + .15 + .75 * u], 1), .008 * np.sin(np.pi * u) + .001)
        cam(lerp((.35, -3.4, 2.05), (.10, -2.9, 1.98), weich(t / 1.2)) + hand(t), (.06, 0, 1.90), 36, K(t, (0, 3), (1.2, 0)), (.1, -.5, 1.9), 1.4)
    return f


def m14():
    Z.kueche()
    ks = Z.Kuehlschrank()
    ks.e.location = (0, 1.25, 0)
    b = F.bram()
    ti = X.tisch(.80, .98)
    ti.location = (-.05, -1.25, 0)
    te = X.teller()
    te.location = (-.40, -1.45, .98)
    k = Z.karton(None, 1.05)
    k.location, k.rotation_euler = (.34, -1.45, .98), (0, 0, R(-14))
    kk, kl, kr = X.keks(.14)
    kk.location, kk.rotation_euler = (-.40, -1.45, 1.05), (R(-70), 0, 0)
    h = Held(saft=False)
    lampen((-.2, -1.0, 1.9), 230, 60)
    pf = N.flaeche((.2, -3.4, 2.6), (.34, -1.4, 1.3), "#fff0c8", 0, .5)
    gl = Z.Glas(None, 1.3)

    def f(t):
        G = START["m14"] + t
        ks.stell(t + 8, K(t, (0, 60), (.35, 4)))
        o, z = lippen("bram", G)
        q = weich((t - .55) / .35)
        b.pose(ort=(-.72, -.10, 0), dreh=K(t, (0, 14), (.6, 4)), hoch=-.02, neig=(8, 3 * math.sin(t * 3), 0), kopf=(-2 + 4 * o, 0, K(t, (0, 22), (.7, 4), (1.3, 22), (2, 24))), l=(-.52, -.52, .22), handl="flach", r=K(t, (.55, (.50, -.50, .22)), (.95, (.50, -.76, .42)), art=lambda x: raus(x, 2)), handr="zeig", hdr=(-60 * q, 0, 0))
        b.g.setzen(**dict(bram_rede(G), lid=(52 - 60 * zwinker(t, [.5, 1.9]),) * 2, braue=(12, 12), brauez=(.03 + .03 * q, .05 + .03 * q), blick=(K(t, (0, 22), (.6, 12), (1.2, 20)), K(t, (.6, 0), (.9, 14), (1.4, 0)))))
        h.stell(t, ort=(1.30, -.45, 0), dreh=-26, r=(.20, -.56, .52), handr="halten", polr=(.9, .5, -.5), links=(-.46, -.08, .02), kopf=(K(t, (1.0, 0), (1.6, 10)), 0, K(t, (0, -6), (.8, -20))), gesicht=dict(lid=(K(t, (1.2, 2), (1.9, 20)) - 60 * zwinker(t, [1.4, 2.3]),) * 2, blick=(K(t, (.8, 0), (1.2, -20)), K(t, (1.1, 0), (1.4, 12))), braue=(-4, 10), brauez=(-.01, .012)))
        bpy.context.view_layer.update()
        m = h.p.haende["r"].w.matrix_world.translation
        gl.e.location = V((m.x - .05, m.y - .15, m.z - .30))
        gl.voll(1, t, 6)
        pf.data.energy = 90 * weich((t - 1.0) / .4)
        u = weich(t / 1.0)
        e = weich((t - 1.95) / .35)
        cam(V(lerp((.25, -6.6, 2.35), (.15, -5.9, 2.15), u)).lerp(V((.42, -4.0, 1.75)), e) + hand(t), V(lerp((.05, 0, 1.55), (.05, 0, 1.55), u)).lerp(V((.36, -1.4, 1.38)), e), 32, K(t, (0, -2), (2.7, 1.5)))
    return f


def m15():
    Z.kueche()
    ks = Z.Kuehlschrank(strudel=Z.strudel_stoff(farben=("#1c0a05", "#7a3a14", "#e08a3a", "#fff0c8"), kraft=1.5))
    ks.licht.data.color = N.hexf("#ffa050")
    ks.e.location = (0, 1.25, 0)
    h = Held(saft=False)
    lampen((-.5, -.8, 1.8), 210, 60)
    ru = N.flaeche((.9, .2, 1.4), (-.7, -1.1, 1.8), "#ff9a4a", 0, 1.2)
    ru.visible_camera = False
    gl = Z.Glas(None, 1.3)
    r = N.zufall(8)
    M = [(ding(klotz(.16, .13, .12, .45), stoff(("#fff6f0", "#ffc8d8")[i % 2], rau=.6, fleck=.02)), r.uniform(-.55, .55), r.random(), r.random()) for i in range(16)]

    def f(t):
        G = START["m15"] + t
        o = K(t, (1.40, 0), (1.55, 12), (1.95, 98), (2.2, 104), art=lambda x: raus(x, 2))
        ks.stell(t + 4, o)
        ru.data.energy = 130 * min(1, o / 60)
        a = R(o)
        griff = V((1.55 / 2 - .02 - 1.35 * math.cos(a) - .28 * math.sin(a), 1.25 - .60 - .34 - 1.35 * math.sin(a), 1.62))
        ort = V((-.98, -.95, 0))
        z = griff - ort - V((0, 0, .94))
        q = weich((t - 1.0) / .38)
        h.stell(t, ort=ort, dreh=K(t, (1.0, 0), (1.4, 14)), r=V((.44, -.12, .04)).lerp(z, q), handr="halten" if q > .3 else "locker", links=(-.34, -.55, .55), handl="halten", poll=(-.9, .5, -.5), kopf=(K(t, (0, 8), (.5, 0)), 0, K(t, (0, 16), (.5, 4), (1.1, 22))),
                wind=(.25 + .9 * min(1, o / 60), (-.6, -.8), 9), gesicht=dict(h.rede(G), lid=(K(t, (0, 10), (.6, 2)) - 60 * zwinker(t, [.45, 1.2]),) * 2, blick=(K(t, (0, 10), (.5, 0), (1.0, 0), (1.2, 18)), 0), braue=(K(t, (.4, 0), (.7, -6)), K(t, (.4, 4), (.7, 14))), brauez=(-.01, .02)))
        bpy.context.view_layer.update()
        m = h.p.haende["l"].w.matrix_world.translation
        gl.e.location = V((m.x + .04, m.y - .16, m.z - .30))
        gl.voll(1, t, 6)
        for o_, x, v, w in M:
            y = (t - 1.62 - .30 * v) / .5
            o_.hide_render = y <= 0
            if y > 0:
                o_.location = (x + x * 1.6 * y, .6 - 3.2 * y, 1.5 + (w - .3) * 1.8 * y - .8 * y * y + .4 * y)
                o_.rotation_euler = (7 * t * v, 5 * t, w * 6)
        u = raus(t / 2.0, 2)
        cam(lerp((-.25, -5.2, 1.95), (.55, -7.2, 2.12), weich((t - .7) / 1.4)) + hand(t), lerp((-.62, 0, 1.80), (-.10, 0, 1.72), weich((t - .7) / 1.4)), 34, K(t, (0, -1.5), (2.2, 2)))
    return f
