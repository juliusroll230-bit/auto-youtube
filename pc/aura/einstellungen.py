"""Die Einstellungen der Folge "Halbe-halbe". Jede Funktion baut ihre Szene und gibt eine Funktion bild(t) zurück (t = Sekunden seit Schnitt)."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import basis3d as B
import effekte as X
import figuren as F
import netz as N
import welt as W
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




# ================================================================ Folge "Halbe-halbe"
def gespaltene_stadt(kante, y, sonne=(-.10, 1, .12), nach=90, hinten=None, riss=True, tiefe=15, stark=2.6, umgebung=1.5, voll=True, ferne=None):
    """Stadt auf zwei Platten: Himmel mit Riss, Haeuser wandern mit."""
    hi = N.himmel(sonne=sonne, riss=riss, umgebung=umgebung)
    N.dunst_setzen(210, "#c46a90", .62)
    so = N.sonne((sonne[0] - .23, 1, .38), "#ff9a62", stark)
    vor = set(bpy.context.scene.objects)
    W.platz(voll, False, boden=False)
    neu = [o for o in bpy.context.scene.objects if o not in vor and o.parent is None]
    pl = X.Platten(y, kante, hoehe=ferne, weit=95, tiefe=tiefe, oben=X.fest(stoff("#94808c", "pflaster", rau=.6, fleck=.1)), oben2=X.fest(stoff("#74803f", "gras", rau=1.0, zweite="#c98a4a")), grenze=33, wand=X.felswand(tiefe), buckel=.9)
    # Kisten und andere Dinge ohne eigene Achse liegen bei 0, sie bleiben am Rand der Strasse
    L = [o for o in neu if abs(o.location.x) > .5]
    fahr = X.mitwandern(pl, L)
    return hi, so, pl, fahr


def himmel_riss(hi, x):
    hi.node_tree.nodes["riss"].outputs[0].default_value = x


def ferne_berge(x, y):
    """flach in der Stadt, dahinter Huegel, ganz hinten ein Berg genau in der Mitte"""
    f = np.clip((y - 40) / 30, 0, 1)
    f = f * f * (3 - 2 * f)
    h = f * (2.2 + 2.6 * np.sin(x * .07 + 1) * np.cos(y * .05) + 3.5 * np.clip((np.abs(x) - 25) / 40, 0, 1))
    d = np.sqrt((x / 34) ** 2 + ((y - 150) / 42) ** 2)
    return h + 34 * np.clip(1 - d, 0, 1) ** 1.25 * (1 + .10 * np.sin(x * .8) * np.sin(y * .5))


def y_reihe(a, b, n=150, p=1.7):
    return a + (b - a) * (np.arange(n + 1) / n) ** p


def e01():
    ka = X.zacken(3)
    kante = lambda y: ka(y) * np.clip((y - .2) / 3, 0, 1) * (1 + y * .012) + .75 * np.clip(y / 6, 0, 1)
    y = np.concatenate([[-7, -4, -2, -.5], y_reihe(.4, 178)])
    hi, so, pl, fahr = gespaltene_stadt(kante, y, ferne=ferne_berge)
    h = Held(saft=False)
    lampen((0, 0, 1.9), 300, 120)
    X.lichtboden(-1, 190, -14.8, kraft=7)
    sch = X.Schein([1.6, 2.6, 4, 6, 8.5, 12, 16, 21, 28, 36, 47, 60, 78, 100, 128, 160], kraft=1.5)
    st = X.Steine(70, 1.2, 90, (.07, .42))
    ri = X.nebenrisse(pl, 16)
    ke, kl, kr = X.keks(.17)
    li = [N.punktlicht((.5, yy, -1.5), "#3ff0e0", 0, .8) for yy in (2.2, 6, 13)]
    ru = N.flaeche((.2, 1.9, .3), (0, 0, 2.0), "#4ff5e6", 0, 1.4)
    t0 = .30
    ab = lambda yy: t0 + .10 + .62 * (max(0, yy) / 178) ** .62

    def f(t):
        G = START["e01"] + t
        T = np.array([ab(v) for v in pl.y])
        auf = np.clip((t - T) / .55, 0, 1)
        auf = 1 - (1 - auf) ** 3
        weit = np.clip((pl.y - .7) / 3.2, 0, 1) ** .7 * (1.9 + .085 * np.clip(pl.y, 0, None))
        pl.stell(weit * auf * (1 + .20 * np.clip(t - T, 0, 3)))
        fahr()
        hell = lambda yy: raus((t - ab(yy)) / .25) * (.50 + .5 * math.exp(-3 * max(0, t - ab(yy)))) * .75
        sch.stell(pl, hell, lambda yy: 3.2 + .16 * yy + 5 * math.exp(-4 * max(0, t - ab(yy))))
        st.stell(t, pl, ab, hoch=3.6)
        ri(t, ab)
        for l, yy in zip(li, (2.2, 6, 13)):
            l.data.energy = 900 * raus((t - ab(yy)) / .15) * (.45 + .9 * math.exp(-5 * max(0, t - ab(yy))))
        ru.data.energy = 150 * raus((t - t0) / .15)
        himmel_riss(hi, K(t, (t0 + .15, -.25), (t0 + 1.1, .20), (3.2, .27), art=lambda x: raus(x, 3)))
        # Keks bricht vor der Brust
        q = raus((t - t0) / .12)
        ab_ = .035 + .30 * q
        c = V((0, -.50, .62))
        h.stell(t, links=c + V((-.155 - ab_ / 2, .06, -.10)), handl="halten", poll=(-.9, .4, -.5), r=c + V((.155 + ab_ / 2, .06, -.10)), handr="halten", polr=(.9, .4, -.5),
                kopf=(-2 + 3 * math.exp(-6 * max(0, t - t0)) * (t > t0), 0, K(t, (0, -5), (.4, 0))), wind=(.35 + 1.5 * math.exp(-2.2 * max(0, t - t0 - .1)) * (t > t0 + .1) + .35 * (t > t0), (.2, -.9), 8),
                gesicht=dict(h.rede(G), lid=(K(t, (0, 0), (3, -4)) - 62 * zwinker(t, [1.7, 2.9]),) * 2, braue=(-6, 4), brauez=(-.02, .0), glut=3.5 * math.exp(-1.2 * max(0, t - t0)) * (t > t0 - .05) + 1.2))
        ke.location = V((0, 0, 0))
        bpy.context.view_layer.update()
        m = h.p.rumpf.matrix_world
        for s, a in ((-1, kl), (1, kr)):
            a.location = m @ (c + V((s * ab_ / 2 * .9, -.02, .04)))
            a.rotation_euler = (R(-8), R(s * 16 * q), 0)
        s = zitter(t, 3.4 * math.exp(-2.6 * max(0, t - t0)) * (t > t0) + .3)
        u = raus((t - t0) / 2.4, 2.0)
        o, z = V(lerp((.10, -3.6, 1.95), (.42, -5.2, 5.0), u)), V(lerp((0, 0, 1.98), (.50, 6.2, 2.60), u))
        e = max(0, t - 2.30) / .90                                         # Kamera stuerzt sich ueber die Schulter in den Spalt, der naechste Schnitt ist schon unten
        if e > 0:
            q = min(1, e) ** 2.0
            o = N.catmull([o, V((.62, -1.7, 4.3)), V((.82, 1.8, 2.3)), V((.92, 4.7, .1))], 200)[min(199, int(q * 199))]
            z = z.lerp(V((1.15, 15, -9.5)), weich(e * 1.05))
        cam(o + s * (1 + 1.2 * min(1, e)), z + s * .6, lerp((38, 0, 0), (25, 0, 0), u).x - 3 * min(1, e), K(t, (0, 0), (.6, -3), (2.2, 0), (3.2, 9)), (0, -.3, 2.0), 1.6 if e < .35 else 0)
    return f


def e02():
    ka = X.zacken(8, .8, .2)
    kante = lambda y: ka(y) * np.clip((-1.2 - y) / 5, 0, 1)
    y = -y_reihe(-14, 0, 14, 1)[::1]
    y = np.concatenate([-y_reihe(.95, 95, 150, 1.5)[::-1], [0, 2, 5, 10, 20, 40, 60]])
    hi, so, pl, fahr = gespaltene_stadt(kante, y, riss=True, tiefe=22, umgebung=1.2)
    h = Held(saft=False)
    X.lichtboden(-100, 0, -21, kraft=6)
    st = X.Steine(80, -60, -2.0, (.14, .85), saat=5)
    sch = X.Schein([-2, -4, -7, -11, -17, -26, -40, -60], kraft=.9)
    N.flaeche((0, -2.0, -.9), (0, 0, 1.6), "#3ff5e4", 13, .9)
    N.flaeche((-2.8, -3.6, 2.9), (0, 0, 2.0), "#ffd2a8", 420, 1.6), N.flaeche((2.4, 2.2, 3.0), (0, 0, 1.9), "#ff7a4a", 260, 1.2)
    N.punktlicht((0, -14, -10), "#3ff0e0", 2000, 2), N.punktlicht((0, -40, -10), "#3ff0e0", 9000, 2)
    ri = X.nebenrisse(pl, 14, 4, -9, -1.0)
    ke, kl, kr = X.keks(.17)

    def f(t):
        G = START["e02"] + t
        pl.stell(np.clip((-.95 - pl.y) / 6, 0, 1) ** .7 * (5.2 + .04 * np.abs(pl.y)) * (1 + .05 * t))
        fahr()
        sch.stell(pl, lambda yy: .42 * (1 - weich(t / 1.0)) * (yy < -9), lambda yy: 5.5)
        st.stell(t + 3.0, pl, lambda yy: 0, hoch=4.2, breit=.62)
        ri(9, lambda yy: 0)
        himmel_riss(hi, .20)
        c = V((0, -.10, .02))
        h.stell(t, ort=(0, -.35, 0), links=(-.52, -.16, .06), r=(.52, -.16, .06), handl="halten", handr="halten", kopf=(8, 0, K(t, (0, 6), (1.2, 0))), neig=(3, 0, 0), wind=(1.15, (.8, .5), 7.5),
                gesicht=dict(h.rede(G, .10), lid=(K(t, (0, -4), (1.6, -10)),) * 2, braue=(-10, -6), brauez=(-.026, -.016), glut=K(t, (0, 2.2), (1.5, 5.5))))
        bpy.context.view_layer.update()
        for s, a in ((-1, kl), (1, kr)):
            a.location = h.p.haende["l" if s < 0 else "r"].w.matrix_world @ V((0, -.06, -.20))
            a.rotation_euler = (R(10), R(s * 25), R(s * 20))
        u = raus(t / 1.75, 2.6)
        P = N.catmull([(1.2, -74, -9), (-1.4, -44, -11), (1.0, -20, -7), (-.35, -7.0, -.6), (-.12, -4.4, .75)], 100)
        i = min(99, int(u * 100))
        p = P[i].lerp(P[i + 1], u * 100 - i)
        dr = .10 * max(0, t - 1.6)
        cam(p + V((0, dr, 0)) + zitter(t, 1.6 * (1 - u) + .2), lerp((0, 0, -1.5), (0, -.2, 1.72), weich(u)), lerp((22, 0, 0), (34, 0, 0), u).x, 16 * (1 - u) * math.sin(6 * u + .6), None if u < .8 else (0, -.6, 2.0), 0 if u < .8 else 2.0)
    return f


def an_hand(h, wer, o, ab=(0, -.06, -.20), dr=(0, 0, 0)):
    """Setzt ein freies Objekt in die Hand."""
    bpy.context.view_layer.update()
    m = h.p.haende[wer].w.matrix_world
    o.location = m @ V(ab)
    o.rotation_euler = (m.to_3x3() @ Matrix.Rotation(0, 3, "X")).to_euler() if dr is None else [R(w) for w in dr]


def e03():
    stadt(voll=True, stark=3.4)
    h = Held(saft=False)
    ti, te, be = X.tisch(), X.teller(), X.becher()
    for o, p in ((ti, (0, -1.0, 0)), (te, (0, -1.02, 1.02)), (be, (.34, -.92, 1.02))):
        o.location = p
    lampen((0, -.4, 1.8), 300, 130)
    ke, kl, kr = X.keks(.17)
    ru = N.punktlicht((0, -.9, 2.3), "#ffd9a0", 9, .2)

    def f(t):
        G = START["e03"] + t
        c = V((0, -.56, .66 + .02 * math.sin(t * 2)))
        h.stell(t, ort=(0, .05, 0), links=c + V((-.155, .06, -.08)), handl="halten", poll=(-.9, .4, -.5), r=c + V((.155, .06, -.08)), handr="halten", polr=(.9, .4, -.5),
                kopf=(K(t, (0, 14), (1.5, 10)), 0, K(t, (0, -6), (1.5, 4))), gesicht=dict(h.rede(G), lid=(K(t, (0, 14), (1.6, 6)) - 60 * zwinker(t, [.85], .24),) * 2, blick=(0, 12), braue=(6, 10), brauez=(.012, .016)))
        bpy.context.view_layer.update()
        p = h.p.rumpf.matrix_world @ (c + V((0, -.02, .05)))
        for s, a in ((-1, kl), (1, kr)):
            a.location = p
            a.rotation_euler = (R(-14), R(3 * math.sin(t * 2)), 0)
        ru.location = p + V((.1, -.3, .5))
        u = weich(t / 1.65)
        cam(lerp((.75, -4.5, 2.35), (.25, -3.6, 2.15), u) + hand(t), lerp((.02, 0, 1.62), (0, 0, 1.78), u), 38, 0, (0, -.6, 1.95), .8)
    return f


def e04():
    stadt(voll=False, stark=3.2)
    h = Held(saft=False)
    b = F.bram()
    lampen((.4, -.3, 2.1), 330, 150)
    ke, kl, kr = X.keks(.17)

    def f(t):
        G = START["e04"] + t
        q = feder((t - .02) / .9, 10, 6)
        c = V((-.04, -.56, .62))
        h.stell(t, ort=(-.50, 0, 0), links=c + V((-.155, .06, -.08)), handl="halten", poll=(-.9, .4, -.5), r=c + V((.155, .06, -.08)), handr="halten", polr=(.9, .4, -.5),
                kopf=(4, 0, K(t, (.35, 0), (.60, 16), (1.25, 18))), neig=(0, K(t, (0, 0), (.5, -3)), 0), gesicht=dict(lid=(K(t, (.2, 6), (.55, -6)) - 60 * zwinker(t, [1.0]),) * 2, blick=(K(t, (.10, 0), (.24, 26)), K(t, (.10, 8), (.24, 2))), braue=(-6, 10), brauez=(-.02, .02)))
        bpy.context.view_layer.update()
        p = h.p.rumpf.matrix_world @ (c + V((0, -.02, .05)))
        for a in (kl, kr):
            a.location = p
            a.rotation_euler = (R(-14), 0, 0)
        o, z = lippen("bram", G)
        b.pose(ort=(1.95 - .72 * q, .85, 0), dreh=-24 - 6 * q, neig=(10 + 8 * q, -6 * q, 0), kopf=(-4 + 3 * o, -8 * q, -10), l=(-.55, -.62, .82 + .05 * math.sin(t * 9)), r=(.45, -.70, .78), handl="krall", handr="krall")
        b.g.setzen(**dict(bram_rede(G), lid=(46, 46), braue=(14, 14), brauez=(.05 + .02 * o,) * 2, blick=(-22, -16)))
        cam(V(lerp((.15, -4.9, 2.05), (.16, -4.1, 2.15), raus(t / 1.25, 2))) + hand(t), (.17, 0, 1.98), 37, K(t, (0, 0), (1.2, -3)), (-.3, -.4, 2.1), 1.0)
    return f


def e05():
    stadt(voll=True, stark=3.0)
    l = F.lola()
    P = [(F.leute(i), x, y, d, i) for i, (x, y, d) in enumerate(((-2.3, 3.2, 148), (-.9, 4.6, 172), (1.0, 4.0, 196), (2.5, 3.0, 214), (.1, 6.4, 180), (-3.4, 5.6, 150), (3.5, 5.4, 205)))]
    k = [N.flaeche((0, 0, 0), (0, 1, 0), "#ffd2a8", 230, 1.6), N.flaeche((0, 0, 0), (0, 1, 0), "#8a8cff", 110, 2)]
    lampen((0, 4, 1.6), 420, 160, d=1.2)

    def f(t):
        G = START["e05"] + t
        # Zeitlupe: Lola schwebt auf die Kamera zu, alle anderen rennen
        u = t / 1.9
        y, z, x = K(t, (0, 2.6), (.30, .6), (1.9, -1.35), art=lambda v: raus(v, 1.7)), 2.05 + .16 * math.sin(2.4 * u) - .25 * u, .10 - .15 * u
        fliegt(l, (x, y, z), (-.06, -1, .52), roll=K(t, (0, -26), (1.9, 10)), t=t * .5, blick=-46, arme=dict(l=(-.72, -.50, 1.05 + .05 * math.sin(t * 5)), r=(.72, -.50, 1.10 - .05 * math.sin(t * 5)), h="flach"))
        o, w = lippen("kind", G)
        l.g.setzen(lid=(66, 66), unterlid=(-60, -60), braue=(18, 18), brauez=(.05, .05), blick=(0, 0), mund=(.12 + .06 * w + .02 * o, -.02, .05 + .20 * o), zaehne=1)
        for i, a in enumerate(k):
            a.location = (x + (-2.0 if i == 0 else 2.4), y - 2.7, z + 1.1)
            a.rotation_euler = (V(a.location) - V((x, y, z))).to_track_quat("Z", "Y").to_euler()
        for p, x0, y0, d, i in P:
            v = t * (.55 + .1 * (i % 3))
            ph = t * 8.5 + i * 1.7
            s = math.sin(ph)
            p.pose(ort=(x0 - math.sin(R(180 - d)) * v * 1.6 * (1 if True else 0), y0 + v * 2.0, .10 * abs(math.cos(ph))), dreh=d, neig=(16, 0, 6 * s), l=(-.55, -.30, 1.30 + .15 * s), r=(.55, -.30, 1.30 - .15 * s), handl="flach", handr="flach", fl=(-.14, -.42 * s, .05 + .22 * max(0, -math.cos(ph))), fr=(.14, .42 * s, .05 + .22 * max(0, math.cos(ph))), kopf=(-10, 0, 30 * (1 if i % 2 else -1) if i in (1, 2, 4) else 0))
            p.g.setzen(**ANGST)
        cam(V(lerp((.25, -4.6, 1.35), (.10, -4.2, 1.75), u)) + hand(t), V(lerp((.05, 0, 1.95), (0, 0, 1.92), u)), 33, 5 - 8 * u, V((x, y - .2, z)), 1.0)
    return f


def e06():
    stadt()
    h = Held(saft=False)
    lampen((0, 0, 2.0), 190, 100, d=.85)
    tu = N.flaeche((0, -1.5, .9), (0, 0, 2.1), "#3ff5e4", 0, .6)
    ke, kl, kr = X.keks(.17)

    def f(t):
        G = START["e06"] + t
        g = weich((t - .52) / .22)
        h.stell(t + 5, links=(-.155, -.50, .46), r=(.155, -.50, .46), handl="halten", handr="halten", poll=(-.9, .4, -.5), polr=(.9, .4, -.5), kopf=(K(t, (0, 2), (.5, -3)), 0, K(t, (0, 6), (.4, 0))),
                gesicht=dict(h.rede(G, .10, .8), lid=(K(t, (0, -10), (.45, -14), (.66, 12)) - 60 * zwinker(t, [.10], .18),) * 2, braue=(K(t, (0, 4), (.55, -10)), K(t, (0, 6), (.55, -6))), brauez=(-.02, -.012), glut=7 * g), wind=(.4 + 1.2 * g, (.6, .4), 7))
        tu.data.energy = 12 * g
        bpy.context.view_layer.update()
        for a in (kl, kr):
            a.location, a.rotation_euler = h.p.rumpf.matrix_world @ V((0, -.58, .60)), (R(-10), 0, 0)
        cam(V(lerp((.06, -2.35, 2.02), (.02, -1.75, 2.10), rein(t / .9, 1.6))) + hand(t, .5) + zitter(t, .7 * g), (0, 0, 2.08), 42, K(t, (0, 2), (.9, -2)), (0, -.32, 2.12), .5)
    return f


def e07():
    stadt(voll=False, stark=2.6)
    h = Held(saft=False)
    lampen((0, -.5, 1.7), 150, 90, d=.8)
    ke, kl, kr = X.keks(.17)
    kr_ = X.Kruemel(46, 5)
    li = N.punktlicht((0, 0, 0), "#7ffcf0", 0, .02)
    gl = [ding(kugel(1, 24, lambda p: V((p.x * .012, p.y * .03, p.z * .165))), W.gluehen("#b8fff6", 9, 1.2, .6))]

    def f(t):
        # Riss laeuft, dann langsam auseinander
        q = .003 + .016 * weich(t / .55) + .085 * rein((t - .45) / .9, 1.6)
        c = V((0, -.52, .82))
        z = .004 * math.sin(t * 60) * weich(t / .5) * (1 - weich((t - .9) / .2))
        h.stell(t, links=c + V((-.165 - q / 2 + z, .08, -.10)), handl="halten", poll=(-.9, .4, -.5), r=c + V((.165 + q / 2 + z, .08, -.10)), handr="halten", polr=(.9, .4, -.5), kopf=(8, 0, 0), gesicht=dict(glut=4))
        bpy.context.view_layer.update()
        m = h.p.rumpf.matrix_world
        for s, a in ((-1, kl), (1, kr)):
            a.location = m @ (c + V((s * q / 2 + z, -.02, .04)))
            a.rotation_euler = (R(-6), R(s * 60 * q), 0)
        p = m @ (c + V((z, -.01, .04)))
        g = weich(t / .5) + 2.2 * rein((t - .5) / .85, 2)
        gl[0].location = p
        gl[0].scale = (.25 + q * 26, 1, 1)
        gl[0].active_material.node_tree.nodes["sicht"].outputs[0].default_value = min(1.6, g)
        li.location = p + V((0, -.03, 0))
        li.data.energy = 2.2 * g
        kr_.stell(t, p, weg=.30, fall=.35, weit=(.01, .05, .16), ab=.35, zeit=.9)
        u = weich(t / 1.35)
        cam(V(lerp((.18, -1.72, 1.86), (.0, -1.42, 1.62), u)) + zitter(t, .10 + .5 * rein((t - .6) / .7)), p + V((0, 0, .0)), 62, K(t, (0, -6), (1.3, 2)), p + V((0, -.03, 0)), .8)
    return f


def e08():
    stadt(voll=True, stark=2.8)
    h = Held(saft=False)
    b = F.bram()
    e = leer("t", None, (0, -1.15, 0))
    hell = stoff("#e8b070", "holz", rau=.6, stark=1.2)
    ti = X.tisch(.78)
    ti.parent = e
    te = X.teller()
    te.parent, te.location = e, (0, .12, 1.02)
    be = X.becher()
    be.parent, be.location = e, (0, -.34, 1.02)
    H = [X.halbiert(ti, .03, hell, 1), X.halbiert(te, .006, stoff("#ffffff", rau=.6, fleck=0), 2), X.halbiert(be, .008, stoff("#f0d8c8", rau=.5, fleck=0), 3)]
    lampen((0, -.8, 1.6), 300, 130)
    kl = X.klinge()
    li = N.punktlicht((0, -1.2, 1.2), "#6ff8ee", 0, .15)
    sp = X.Kruemel(40, 9, (.012, .05), ("#e8b070", "#8a5230", "#f4efe6"))
    ka = [ding(kugel(.02 * (1 + i % 3), 10), stoff("#5a2c18", rau=.15, glanz=.8, fleck=.02)) for i in range(9)]

    def f(t):
        ts = .16
        x = max(0, t - ts)
        r = lerp((.42, -.55, 1.55), (.30, -.72, .55), weich((t - .04) / .16))
        h.stell(t, ort=(0, .35, 0), links=(-.50, -.10, .02), r=r, handr="flach", polr=(.8, .2, -.3), kopf=(8, 0, 0), gesicht=dict(lid=(-8, -8), blick=(0, 14), glut=3.5, braue=(-6, 4)), wind=(.4 + 1.5 * math.exp(-4 * x) * (x > 0), (.0, 1), 8))
        w = min(1, 1.5 * x * x + .22 * raus(x / .12))
        for s in (-1, 1):
            i = 0 if s < 0 else 1
            T, P, C = H[0][i], H[1][i], H[2][i]
            T.location = (s * (.05 * raus(x / .06) + .55 * w), 0, 0)
            T.rotation_euler = (0, R(s * 62 * min(1, 1.15 * x * x)), 0)
            m = Matrix.Translation(T.location) @ T.rotation_euler.to_matrix().to_4x4()
            for O, q, hoch in ((P, V((s * .02, .12, 1.02)), 1.5), (C, V((s * .02, -.34, 1.02)), 1.9)):
                p = m @ q
                y = max(0, x - .03)
                O.location = V((s * (.05 * raus(x / .06) + .75 * y), q.y, 1.02 + hoch * y - 3.4 * y * y))
                O.rotation_euler = (R(20 * y), R(s * 95 * y), 0)
        k = max(0, 1 - x / .20) if t >= ts - .05 else 0
        X.sicht(kl, 1.6 * k)
        kl.location, kl.scale = (0, -1.15, 0), (1, 1.6, 2.0 + 2 * k)
        li.data.energy = 160 * k
        sp.stell(t, (0, -1.15, .95), weg=1.0, fall=3.2, weit=(.02, .6, .12), ab=ts)
        for i, o in enumerate(ka):
            y = max(0, x - .01 * i)
            o.hide_render = y <= 0
            o.location = (.10 * math.sin(i * 2.1) * (1 + 6 * y), -1.49 + .05 * math.cos(i * 3) - .5 * y, 1.18 + (1.0 + .12 * i) * y - 2.6 * y * y)
        an = feder(x / .5, 12, 7)
        b.pose(ort=(-1.75, 1.3, .10 * math.sin(min(1, x / .3) * 3.14)), dreh=26, neig=(-14 * an, 0, 0), kopf=(-6, 0, 0), l=lerp((-.5, -.3, .3), (-.75, -.30, 1.25), an), r=lerp((.5, -.3, .3), (.72, -.30, 1.25), an), handl="flach", handr="flach")
        b.g.setzen(**(dict(ANGST, blick=(16, 18)) if x > .06 else dict(lid=(30, 30), mund=(.2, .05, .02), blick=(16, 10))))
        s = zitter(t, 1.6 * math.exp(-6 * x) * (x > 0))
        cam(V(lerp((-.06, -4.9, 1.75), (.22, -4.3, 1.55), t / 1.15)) + s, V((-.06, -.6, 1.30)) + s * .6, 31, K(t, (0, -2), (1.1, 2)), (0, -1.1, 1.2), 1.4)
    return f


def e09():
    ka = X.zacken(12, .9, .2)
    kante = lambda y: ka(y) * np.clip((20 - y) / 6, 0, 1)
    y = np.concatenate([np.arange(-9, 21.01, .22), [23, 27, 33, 45, 70, 110, 170]])
    hi, so, pl, fahr = gespaltene_stadt(kante, y, sonne=(.0, 1, .11), stark=2.4, tiefe=18, voll=True)
    h = Held(saft=False)
    lampen((0, 21, 2.0), 700, 200, d=1.4)
    X.lichtboden(-10, 21, -17, kraft=6)
    st = X.Steine(60, -4, 19, (.08, .50), saat=8)
    ri = X.nebenrisse(pl, 16, 6, -4, 18)
    P = [(F.leute(i), x, yy, i) for i, (x, yy) in enumerate(((-.7, 5.2), (.75, 3.4), (-1.0, 1.2), (.7, 8.6), (-.6, 11.5)))]
    li = [N.punktlicht((0, yy, -2), "#3ff0e0", 0, .8) for yy in (15, 8, 2)]
    N.flaeche((-3, -5, 5), (0, 4, 1), "#ffc8a0", 500, 3)
    ab = lambda yy: .06 + .46 * ((20.5 - yy) / 28) ** .9 if yy < 20.5 else 99
    sch = X.Schein([18, 15, 12, 9, 6, 3.5], kraft=1.1)

    def f(t):
        T = np.array([ab(v) for v in pl.y])
        auf = 1 - (1 - np.clip((t - T) / .60, 0, 1)) ** 3
        pl.stell(np.clip((20.2 - pl.y) / 4, 0, 1) ** .7 * 3.0 * auf * (1 + .22 * np.clip(t - T, 0, 2)))
        fahr()
        st.stell(t, pl, ab, hoch=3.0)
        ri(t, ab)
        sch.stell(pl, lambda yy: (raus((t - ab(yy)) / .2) if t > ab(yy) else 0) * .55, lambda yy: 3.0)
        for l, yy in zip(li, (15, 8, 2)):
            l.data.energy = 1100 * raus((t - ab(yy)) / .12) * (.35 + math.exp(-4 * max(0, t - ab(yy)))) if t > ab(yy) else 0
        h.stell(t, ort=(0, 21.2, 0), links=(-.62, -.45, .75), r=(.62, -.45, .75), handl="flach", handr="flach", kopf=(-4, 0, 0), wind=(1.0, (.8, -.4), 8), gesicht=dict(glut=6, lid=(-10, -10), braue=(-10, -8)))
        for p, x0, yy, i in P:
            s = 1 if x0 > 0 else -1
            x = t - ab(yy) + .06
            u = max(0, min(1, x / .55))
            g = pl.breit(yy)
            xx = x0 + s * (1.5 * raus(u, 2) + g / 2)
            p.pose(ort=(xx, yy - .3 * u, 1.25 * math.sin(math.pi * u) if x > 0 else 0), dreh=(20 * s if x > 0 else 0) + 6 * i, neig=(0, s * 30 * math.sin(math.pi * u), 0), l=(-.60, -.25, 1.25) if x > 0 else (-.45, -.1, .1), r=(.60, -.25, 1.25) if x > 0 else (.45, -.1, .1), handl="flach", handr="flach", fl=(-.25, .1, .20 * math.sin(math.pi * u)), fr=(.25, -.15, .28 * math.sin(math.pi * u)))
            p.g.setzen(**(ANGST if x > -.05 else dict(lid=(30, 30), mund=(.1, 0, .03))))
        u = raus((t - .30) / .9, 2)
        s = zitter(t, 1.0 + 2.2 * math.exp(-7 * abs(t - .52)))
        cam(V(lerp((.35, -6.4, 1.5), (.0, -6.0, 5.4), u)) + s, V(lerp((0, 8, 2.0), (0, 7, 1.0), u)) + s * .5, lerp((26, 0, 0), (24, 0, 0), u).x, K(t, (0, 4), (1.2, -3)), (0, 8, 1), 4)
    return f


def e10():
    hi = N.himmel(sonne=(.0, 1, .10), umgebung=1.6)
    N.dunst_setzen(160, "#e08a90", .7)
    N.sonne((-.35, 1, .42), "#ffb070", 3.2)
    N.sonne((.5, -.8, .9), "#9fc0ff", .8)
    ka = X.zacken(21, .7, .10)
    y = np.concatenate([np.linspace(-14, 24, 120), y_reihe(24.5, 170, 34, 1.6)])
    we = lambda x, yy, t: .16 * np.sin(x * .9 + yy * .5 + t * 3) + .10 * np.sin(yy * 1.3 - x * .4 + t * 4)
    pl = X.Platten(y, ka, weit=120, nx=40, tiefe=9.5, nz=22, oben=X.wasser_oben(), wand=X.wasser_wand(9.5), buckel=.8, lippe=.55, welle=we)
    sa = stoff("#f0b878", "stein", rau=.8, fleck=.2, stark=1.2, leucht=.25)
    ding(N.netz([(-20, -20, -9.2), (20, -20, -9.2), (20, 180, -9.2), (-20, 180, -9.2)], [(0, 1, 2, 3)], False), sa)
    X.lichtboden(-20, 175, -9.1, kraft=5, b=.55)
    bo = X.boot()
    p = F.leute(1)
    fi, fl, fm = X.fisch()
    fi2, fl2, fm2 = X.fisch()
    fi.scale, fi2.scale = (1.75,) * 3, (1.15,) * 3
    li = [N.punktlicht((0, yy, -5), "#ffe0a8", 0, 1.5) for yy in (0, 12, 30)]
    N.flaeche((-2.5, -9, 5), (1, 0, 0), "#ffd2a8", 500, 3)
    r = N.zufall(4)
    tr = [(ding(kugel(.03 + .06 * r.random(), 8), stoff("#c8fff8", rau=.05, glanz=1, fleck=0, leucht=.3)), r.uniform(-12, 20), 1 if i % 2 else -1, r.random(), r.random()) for i in range(90)]
    ab = lambda yy: .05 + .55 * ((np.asarray(yy) + 14) / 184) ** .5

    def f(t):
        T = ab(pl.y)
        auf = 1 - (1 - np.clip((t - T) / .75, 0, 1)) ** 3
        pl.stell((5.6 + .02 * np.clip(pl.y, 0, None)) * auf * (1 + .06 * t), t)
        for o in pl.seiten:
            o[1].data.materials[2].node_tree.nodes["zeit"].outputs[0].default_value = t * .9
        for l in li:
            l.data.energy = 1500 * raus(t / .5)
        # Boot rutscht an die Kante und kippt vor und zurueck
        yb = 4.6
        k = pl.rand(yb, 1)
        w = 26 * raus((t - .25) / .5) + 10 * math.sin(t * 6)
        bo.location = (k + .20, yb, .10)
        bo.rotation_euler = (R(6 * math.sin(t * 4)), R(w), R(180 + 14))
        bpy.context.view_layer.update()
        q = bo.matrix_world @ V((-.35, 0, .18))
        p.pose(ort=q - V((0, 0, .55)), dreh=-30, neig=(-16 * raus((t - .2) / .3), 0, 0), l=(-.60, -.35, 1.15), r=(.60, -.35, 1.15), handl="flach", handr="flach", fl=(-.12, -.55, .45), fr=(.12, -.55, .45), kopf=(14, 0, 0))
        p.g.setzen(**dict(ANGST, blick=(-14, 14)))
        for o, yy, z, a, L, v in ((fi, 1.3, -1.25, 0, fl, .0), (fi2, 5.0, -3.4, 1, fl2, .8)):
            s = -1
            ra = pl.rand(yy, s)
            u = feder((t - .55 - .22 * a) / .8, 9, 5) if t > .55 + .22 * a else 0
            o.location = (ra - .80 + 1.35 * u, yy, z + .03 * math.sin(t * 8 + v))
            o.rotation_euler = (0, R(4 * math.sin(t * 6)), R(-42 - 10 * math.sin(3 * t + v)))
            for g_, s2 in zip(L, (-1, 1)):
                g_.rotation_euler = (R(s2 * 30 * math.sin(t * 24)), R(25), R(s2 * 25))
        for o, yy, s, a, b_ in tr:
            x = t - float(ab(yy)) - .1 * a
            o.hide_render = x <= 0
            o.location = (pl.rand(yy, s) - s * (.2 + 1.6 * a * min(1, x * 2)), yy, .2 + (2.5 + 4 * b_) * x - 4.5 * x * x)
        u = weich(t / 1.5)
        cam(V(lerp((.5, -10.5, 3.4), (.35, -7.2, .9), u)) + zitter(t, 1.2 * math.exp(-3 * t) + .2), lerp((.15, 4, .6), (.10, 6, -.2), u), 25, K(t, (0, -4), (1.5, 2)), (0, 0, 0), 5)
    return f


def e11():
    sicht_ = dict(zenit="#141a4a", mitte="#5a4a9a", rand="#ff9a8a", glut="#ffd08a", wolkenlicht="#ffc0b0", wolkendunkel="#6a5aa0")
    hi = N.himmel(sonne=(.0, 1, .16), sterne=1.0, umgebung=1.5, **sicht_)
    N.dunst_setzen(260, "#a88ad0", .55)
    N.sonne((-.9, .15, .55), "#ffb888", 3.0)
    N.sonne((.6, -.9, .7), "#8fa8ff", .9)

    def hoehe(x, yy):
        x, yy = np.asarray(x, float), np.asarray(yy, float)
        x, yy = np.broadcast_arrays(x, yy)
        d = np.sqrt((x / 17) ** 2 + ((yy - 34) / 20) ** 2)
        a = np.arctan2(yy - 34, x)
        g = 27 * np.clip(1 - d, 0, 1) ** 1.15 * (1 + .16 * np.sin(a * 7 + 1.5) * np.clip(d * 2, 0, 1))
        d2 = np.sqrt(((np.abs(x) - 27) / 14) ** 2 + ((yy - 46) / 18) ** 2)
        g2 = 17 * np.clip(1 - d2, 0, 1) ** 1.1 * (1 + .18 * np.sin(np.arctan2(yy - 46, np.abs(x) - 27) * 6))
        k = np.maximum(g, g2)
        n = X.rausch(x, yy, 2.0, .22, 4)
        flach = np.clip((yy - 5) / 8, 0, 1)
        return k + n * (1.6 * np.clip(k / 5, 0, 1) + .35 * flach) + flach * .6
    ka = X.zacken(31, .8, .16)
    y = np.concatenate([[-12, -8, -5, -3, -1], np.linspace(0, 62, 170), [70, 85, 110]])
    kante = lambda v: ka(v) * np.clip(np.abs(v - 3.2) / 3, .12, 1)
    pl = X.Platten(y, kante, hoehe=hoehe, weit=70, nx=56, tiefe=20, nz=26, oben=X.fest(X.schnee()), wand=X.felswand(20, X.SCHICHT_WARM, "#ffb347", 4.2, .16), buckel=1.0, lippe=.10)
    X.lichtboden(-14, 100, -19, "#ffc860", 9)
    sch = X.Schein([5, 9, 14, 20, 27, 34, 41], "#ffcf70", 1.5)
    zi = X.Ziege()
    ta = [X.tanne((x, yy, float(hoehe(x, yy)) - .05), g, i) for i, (x, yy, g) in enumerate(((-4.2, 6, 1.1), (4.8, 7.5, 1.3), (-6.5, 9, 1.5), (7.4, 11, 1.6), (-3.6, 11, 1.2), (5.0, 3.2, .9), (-5.6, 2.4, 1.0), (9.5, 7, 1.7), (-9.5, 6, 1.6)))]
    fahr = X.mitwandern(pl, ta, 4)
    st = X.Steine(60, 9, 50, (.12, .9), saat=14, farben=("#7a6a8a", "#a89ab8", "#e8ecff"))
    N.flaeche((-2.6, -2.5, 3.2), (0, 3, .8), "#ffd2a8", 150, 1.5)
    gu = N.punktlicht((0, 3.2, -1.2), "#ffb347", 0, .4)
    gf = N.punktlicht((0, 22, 9), "#ffb347", 0, 2)
    ab = lambda yy: .10 + .55 * (np.clip(np.asarray(yy, float), 0, 62) / 62) ** .8

    def f(t):
        T = ab(pl.y)
        auf = 1 - (1 - np.clip((t - T) / .80, 0, 1)) ** 2.6
        vor_ = np.clip((pl.y + 2) / 5, 0, 1)
        pl.stell(vor_ * (.95 + 3.6 * np.clip((pl.y - 4) / 22, 0, 1)) * auf * (1 + .12 * t))
        fahr()
        for i, (o, yy) in enumerate(sch.k):
            g = pl.breit(yy)
            o.location = (float(np.interp(yy, pl.y, pl.e)), yy, float(hoehe(float(np.interp(yy, pl.y, pl.e)), yy)) - 8)
            o.scale = (max(1e-3, g * .62), 1, 15)
            o.color = (1, 1, 1, .55 * raus((t - float(ab(yy))) / .3) if t > ab(yy) else 0)
            o.hide_render = bool(t <= float(ab(yy)))
        for s in st.t:
            x = t - float(ab(s["y"])) - .1 * s["a"]
            s["o"].hide_render = x <= 0
            if x > 0:
                e_ = float(np.interp(s["y"], pl.y, pl.e))
                z0 = float(hoehe(e_, s["y"]))
                s["o"].location = (e_ + s["x"] * (pl.breit(s["y"]) * .5 + 2.2 * x), s["y"], z0 - 1 + 7 * s["h"] * raus(x / 1.1) - 1.5 * x * x)
                s["o"].rotation_euler = s["d"] * 2.5 * x
                s["o"].scale = (s["g"],) * 3
        g = pl.breit(3.2)
        zi.stell((float(np.interp(3.2, pl.y, pl.e)), 3.2, -.02), max(0, g / 2 - .10), raus((t - .25) / .25), t)
        gu.data.energy = 120 * raus((t - .15) / .2)
        gf.data.energy = 9000 * raus((t - .35) / .3)
        s = zitter(t, 1.0 + 1.6 * math.exp(-6 * abs(t - .35)))
        u = weich(t / 1.5)
        cam(V(lerp((.35, -3.9, 1.35), (.05, -4.7, 2.0), u)) + s, V(lerp((0, 8, 3.6), (0, 8, 4.3), u)) + s * .5, 24, K(t, (0, 3), (1.4, -2)), (0, 5, 1), 5)
    return f


def _erde(r=1.0, zack=.02):
    return X.Planet(r, X.erdstoff(r), X._kernstoff(r), X.luftstoff(), saat=2, zack=zack)


def _spalt(pl, d, dreh, kipp=0.0, t=0.0):
    """Haelften auseinander, Schnittflaechen drehen sich zur Kamera."""
    for s, a in ((-1, pl.links), (1, pl.rechts)):
        a.location = (s * d, 0, s * kipp * .10)
        a.rotation_euler = (0, R(s * kipp * 6), R(s * dreh))


MOND = (1.30, 2.6, 2.20)
SPALT, DREH = .74, 36                                                      # so weit gehen die Erdhaelften auseinander und so weit drehen sie sich zur Kamera


def _lavafaden():
    """Halber Lavafaden entlang z, Laenge 1: dick an der Schnittflaeche, duenn in der Mitte."""
    return X.dreh([(0, -.06)] + [(.30 + .70 * (1 - u) ** 3, u) for u in np.linspace(0, .97, 12)] + [(0, 1.0)], 10)


def _zwischen(o, a, b, dick):
    d = b - a
    o.location, o.scale = a, (dick, dick, max(1e-4, d.length))
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = V((0, 0, 1)).rotation_difference(d)


def e12():
    weltraum()
    N.sonne((-.75, -.85, .45), "#fff0dc", 4.2, .01)
    N.sonne((.9, .5, .2), "#5a7aff", 1.3)
    pl = _erde()
    li = X.ringlinie(1.012, pl.jag, .013, 96)
    we = X.welle()
    we2 = X.welle(farbe="#ffd9a0", kraft=3)
    for o, n in ((we, (.16, -.30, .94)), (we2, (.05, -.22, .97))):         # Ring liegt schraeg um die Erde, nicht als Strich im Bild
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = V((1, 0, 0)).rotation_difference(V(n))
    mo = X.Planet(.27, X.mondstoff(.27), X._kernstoff(.27), None, saat=5, zack=.02, nt=26, np_=72)
    mo.e.location = MOND
    ker = N.punktlicht((0, -.1, 0), "#ffb050", 0, .15)
    r = N.zufall(3)
    fo = []
    for i in range(150):
        w, q = r.uniform(0, 6.283), r.random()
        ge = lambda p, i=i: p * (1 + .5 * N.rausch(p + V((i * 1.7, 0, 0)), 1.4))
        gluht = i % 4 == 0
        o = ding(kugel(1, 9, ge), licht_stoff("#ff9a30", 6, "glutstein") if gluht else stoff(("#8a5a48", "#5a3a3a", "#d8a860", "#3a7a4a")[i % 4], "fels", rau=.9))
        fo.append((o, w, .45 + .6 * q, r.uniform(-1, 1), r.uniform(.05, .085) if i % 9 == 1 else r.uniform(.008, .036), r.random()))
    # Licht bricht aus dem Spalt
    st = W.gluehen("#ffd98a", 4, .85, 2.6, "ausbruch")
    ball = ding(kugel(1, 20), st)
    ss = X.lichtstrahl()
    sm = X.dreh([(0, 0)] + [(.02 + .13 * u, u) for u in np.linspace(.02, 1, 10)] + [(0, 1.02)], 18)
    ra = []
    for i in range(22):
        w = 2 * math.pi * (i + r.uniform(-.4, .4)) / 22
        o = ding(sm, ss)
        ra.append((o, V((r.uniform(-.42, .42), -math.cos(w), math.sin(w))), r.uniform(1.5, 3.0), r.uniform(.5, 1.9)))
    # Lavafaeden ziehen sich zwischen den Haelften und reissen
    fs, fm = licht_stoff("#ff7a1c", 5, "lavafaden"), _lavafaden()
    fa = []
    for i in range(17):
        w, q = r.uniform(0, 6.283), .85 * math.sqrt(r.random())
        fa.append((ding(fm, fs), ding(fm, fs), V((0, q * math.cos(w), q * math.sin(w))), V((0, q * math.cos(w) + r.uniform(-.1, .1), q * math.sin(w) + r.uniform(-.1, .1))), r.uniform(.022, .055), r.uniform(.35, 1.75)))
    t1 = 1.22
    tm = 2.38

    def f(t):
        # Linie laeuft um die Erde
        q = weich((t - .30) / (t1 - .36))
        for o, w in li:
            a = min(w, 2 * math.pi - w) / math.pi                       # von oben in beide Richtungen
            o.hide_render = not (a < q and t < t1 + .05)
        x = max(0, t - t1)
        d = SPALT * raus(x / 1.7, 4) + .045 * x + .012 * (1 - math.exp(-60 * x))
        _spalt(pl, d, DREH * raus(x / 1.5, 3) + 1.5 * x, 1.7 * raus(x / 1.2))
        pl.e.rotation_euler = (R(8), R(-7 - 7 * raus(x / 1.6)), R(-6 + 5 * t))
        bpy.context.view_layer.update()
        ker.data.energy = 120 * raus(x / .15) * (x > 0)
        y = x / .50
        ball.scale = (.05 + 1.0 * d, .35 + .75 * raus(y), .35 + .75 * raus(y))
        X.sicht(ball, 1.25 * max(0, 1 - y) ** 1.3 if x > 0 else 0)
        X.sicht(ra[0][0], .95 * max(0, 1 - x / .75) ** 1.2 if x > 0 else 0)
        for o, n, l, g in ra:
            o.hide_render = not 0 < x < .75
            _zwischen(o, V((0, 0, 0)), n * l * (.55 + .9 * raus(x / .5)), g * (.6 + 1.2 * x))
        for o1, o2, p1, p2, g, weg in fa:
            a, b = pl.links.matrix_world @ p1, pl.rechts.matrix_world @ p2
            m = (a + b) * .5
            k = raus((x - weg) / .55, 3)                                 # nach dem Riss schnurrt jeder Teil zurueck
            duenn = 1 / (1 + 2.2 * (b - a).length)
            for o, c in ((o1, a), (o2, b)):
                o.hide_render = x <= 0
                _zwischen(o, c, c.lerp(m, max(.05, 1 - .9 * k)), g * (duenn + .5 * k * (1 - duenn)))
        for o, w, rr, vx, g, a in fo:
            o.hide_render = x <= 0
            if x > 0:
                k = raus((x - .04 * a) / 1.8, 3)
                rr2 = rr * (.95 + (.75 + .8 * a) * k) + .07 * x
                o.location = (vx * (.05 + .75 * k), -math.cos(w) * rr2 * 1.05, math.sin(w) * rr2)
                o.scale = (g, g * .8, g * .9)
                o.rotation_euler = (3 * x * vx, 4 * x * a, w)
        for o, v, stark, ab_ in ((we, 3.6, 1.7, 0), (we2, 2.3, 1.0, .10)):
            y = x - ab_
            o.scale = (1, .9 + v * max(0, y), .9 + v * max(0, y))
            X.sicht(o, stark * max(0, 1 - y / .95) ** 1.5 if y > 0 else 0)
        y = max(0, t - tm)
        mo.e.rotation_euler = (0, R(18), R(24))
        for s, a in ((-1, mo.links), (1, mo.rechts)):
            a.location = (s * (.17 * raus(y / .5) + .05 * y), 0, s * .04 * raus(y / .5))
            a.rotation_euler = (0, R(s * 10 * raus(y / .6)), R(s * 34 * raus(y / .6)))
        s = zitter(t, 2.3 * math.exp(-4 * x) * (x > 0) + .5 * math.exp(-7 * y) * (y > 0)) * .5
        u = weich(t / 1.1)
        z = raus(x / 1.5, 3)
        nah = max(0, x - .5)
        cam(V(lerp((.25, -3.6, .25), (.45, -5.7, .55), u)).lerp(V((.70, -8.35, .85)), z) + V((-.30 * nah, .28 * nah, -.10 * nah)) + s, V((.03 * z, 0, .05 + .22 * z)) + s * .6, 42, K(t, (0, -7), (1.2, 2), (3.3, 7)))
    return f


def _auf_haelften(b, h, pl, t):
    b.wurzel.parent, h.p.wurzel.parent = pl.links, pl.rechts


def e13():
    weltraum()
    N.sonne((-.7, -.9, .7), "#fff0dc", 3.6, .02)
    N.sonne((.9, .6, .3), "#6a7aff", 1.6)
    pl = X.Planet(2.9, X.erdstoff(2.9), X._kernstoff(2.9), None, saat=2, zack=.022)
    b, h = F.bram(), Held(saft=False)
    b.wurzel.parent, h.p.wurzel.parent = pl.links, pl.rechts
    ke, kl, kr = X.keks(.17)
    ker = N.punktlicht((0, -.6, .8), "#ffb050", 420, .5)
    N.flaeche((-1.6, -7, 6.2), (-1.0, 0, 4.4), "#ffd2a8", 420, 2.2), N.flaeche((3.5, -5, 4.8), (.6, 0, 4.2), "#8a8cff", 190, 2.4)
    ta = [X.tanne((0, 0, 0), .55, 1), X.tanne((0, 0, 0), .45, 2)]
    ha = W.haus(4, b=1.5, t=1.3, h=1.2).parent
    for o, p, ei, g in ((ha, pl.rechts, 52, .62), (ta[0], pl.links, -58, .5), (ta[1], pl.rechts, 30, .42)):
        o.parent = p
        w = R(ei)
        o.location = (2.88 * math.sin(w), .5, 2.88 * math.cos(w) * .985)
        o.rotation_euler = (0, w, 0)
        o.scale = (g,) * 3
    r = N.zufall(9)
    fo = [(ding(kugel(1, 9, lambda p, i=i: p * (1 + .5 * N.rausch(p + V((i * 1.7, 0, 0)), 1.4))), stoff(("#8a5a48", "#5a3a3a", "#d8a860", "#3a7a4a")[i % 4], "fels", rau=.9)), V((r.uniform(-3.4, 3.4), r.uniform(-1.5, 3), r.uniform(-3, 7))), r.uniform(.03, .16), r.random() * 6) for i in range(46)]

    def f(t):
        G = START["e13"] + t
        o, z = lippen("bram", G)
        for s, a in ((-1, pl.links), (1, pl.rechts)):
            a.location = (s * 1.20, 0, .10 * math.sin(t * 1.5 + s))
            a.rotation_euler = (0, R(s * (4 + 1.2 * math.sin(t * 1.3 + s))), R(s * 21))
        j = math.sin(t * 13)
        b.pose(ort=(-.62, .1, 2.80), dreh=20, neig=(5 + 5 * o, K(t, (0, 14), (.8, 8)), 0), kopf=(-8 + 3 * o, 0, K(t, (0, 10), (.9, 24), (3, 28))), l=(-.62, -.50, .80), r=lerp((.62, -.62, .55), (.80, -.62, .78), weich((t - 1.0) / .3)) + V((0, 0, .03 * j)), handr="zeig", handl="krall", polr=(.8, .2, -.5))
        b.g.setzen(**dict(bram_rede(G), lid=(K(t, (0, 60), (1.0, 40)),) * 2, braue=(K(t, (0, 14), (1.1, 10)), K(t, (0, 14), (1.1, 16))), brauez=(.05, .05 + .02 * o), blick=(K(t, (0, 0), (.9, 14)), 0)))
        c = V((0, -.56, .60))
        h.stell(t, ort=(.60, .1, 2.81), dreh=-14, neig=(0, -12, 0), links=(-.50, -.10, .02), r=(.26, -.50, .86), handr="halten", polr=(.9, .4, -.5), kopf=(0, 0, K(t, (0, 0), (1.3, 0), (1.7, -14))), gesicht=dict(lid=(-10 - 60 * zwinker(t, [.8, 2.5]),) * 2, blick=(K(t, (1.2, 0), (1.5, -20)), 0), braue=(-6, 6), brauez=(-.02, .01), mund=(.07, 0, .015 + .02 * abs(math.sin(t * 9)))), wind=(.7, (.7, .4), 3))
        bpy.context.view_layer.update()
        m = h.p.haende["r"].w.matrix_world
        kl.location, kl.rotation_euler = m @ V((0, -.05, -.18)), (R(-8), R(12), 0)
        kr.location = (0, 0, -50)
        for o_, p, g, a in fo:
            o_.location, o_.scale, o_.rotation_euler = p + V((.1 * math.sin(t + a), 0, .12 * math.sin(t * .9 + a))), (g, g * .8, g), (t * .4 + a, t * .3, a)
        u = weich(t / 2.6)
        cam(V(lerp((.0, -15.5, 2.6), (-.24, -11.7, 4.75), u)) + hand(t), V(lerp((0, 0, 2.05), (-.24, 0, 3.95), u)), 40, K(t, (0, 5), (3, -2)), (0, -.3, 4.3), 1.4)
    return f


def e14():
    weltraum()
    N.sonne((-.7, -.9, .7), "#fff0dc", 2.6, .02)
    pl = X.Planet(2.9, X.erdstoff(2.9), X._kernstoff(2.9), X.luftstoff(), saat=2, zack=.022)
    pl.e.location = (-3.2, 9.5, .6)
    h = Held(saft=False)
    lampen((0, 0, 2.0), 210, 120, d=.85)
    N.flaeche((-2.4, 2.2, 1.8), (0, 0, 2.0), "#ff9a40", 260, 1.2)
    ke, kl, kr = X.keks(.17)

    def f(t):
        G = START["e14"] + t
        for s, a in ((-1, pl.links), (1, pl.rechts)):
            a.location, a.rotation_euler = (s * 1.20, 0, 0), (0, R(s * 4), R(s * 21))
        ka = math.sin(t * 21) * (1 - weich((t - .20) / .10)) * (t < .32)
        red = h.rede(G, .10, .9)
        h.stell(t + 3, links=(-.50, -.10, .02), r=(.30, -.52, .78), handr="halten", polr=(.9, .4, -.5), kopf=(K(t, (0, 0), (.35, -3)) , 0, K(t, (0, -14), (.25, -3))),
                gesicht=dict(red if t > .30 else dict(mund=(.085, 0, .012 + .02 * abs(ka)), schief=.03 * ka), lid=(K(t, (0, -4), (.3, -10)) - 60 * zwinker(t, [.82], .2),) * 2, blick=(K(t, (0, -20), (.22, 0)), 0), braue=(-6, K(t, (.3, 2), (.45, 10))), brauez=(-.022, .012)), wind=(.7, (.7, .4), 3))
        bpy.context.view_layer.update()
        kl.location, kl.rotation_euler = h.p.haende["r"].w.matrix_world @ V((0, -.05, -.18)), (R(-8), R(12), 0)
        kr.location = (0, 0, -50)
        cam(V(lerp((.10, -2.75, 1.98), (.05, -2.35, 2.03), t)) + hand(t, .6), (.0, 0, 2.0), 41, 0, (0, -.32, 2.1), .7)
    return f


def e15a():
    weltraum()
    N.sonne((-.7, -.9, .7), "#fff0dc", 2.2, .02)
    h = Held(saft=False)
    lampen((0, -.4, 1.7), 170, 110, d=.8)
    ke, kl, kr = X.keks(.17)
    kr_ = X.Kruemel(34, 5)
    li = N.punktlicht((0, 0, 0), "#7ffcf0", 0, .03)
    ri = X.welle(farbe="#8ffcf2", kraft=5)

    def f(t):
        G = START["e15a"] + t
        q = K(t, (0, .30), (.55, .20), (.80, 0), art=lambda x: x * x)
        nach = max(0, t - .80)
        c = V((0, -.54, .74))
        h.stell(t, links=c + V((-.16 - q / 2, .08, -.10)), handl="halten", poll=(-.9, .4, -.5), r=c + V((.16 + q / 2, .08, -.10)), handr="halten", polr=(.9, .4, -.5), kopf=(6, 0, 0), gesicht=dict(h.rede(G), glut=4 + 3 * math.exp(-5 * nach) * (nach > 0), lid=(-6, -6), blick=(0, 14 if t < .8 else 0)), wind=(.7, (.7, .4), 3))
        bpy.context.view_layer.update()
        m = h.p.rumpf.matrix_world
        for s, a in ((-1, kl), (1, kr)):
            a.location = m @ (c + V((s * q / 2, -.02, .04)))
            a.rotation_euler = (R(-8), R(s * 40 * q), 0)
        p = m @ (c + V((0, -.02, .04)))
        # Kruemel fliegen zurueck
        kr_.stell(max(0, .82 - t), p, weg=.45, fall=0, weit=(.01, .05, .16), ab=0, zeit=1.6)
        li.location = p + V((0, -.12, 0))
        li.data.energy = 14 * math.exp(-7 * nach) * (nach > 0) + 1.2
        ri.location = p
        ri.rotation_euler = (0, 0, R(90))
        ri.scale = (.05, .1 + 3.0 * nach, .1 + 3.0 * nach)
        X.sicht(ri, 1.3 * max(0, 1 - nach / .32) if nach > 0 else 0)
        cam(V(lerp((-.12, -2.75, 1.95), (.02, -2.35, 1.90), t / 1.15)) + zitter(t, 1.0 * math.exp(-8 * nach) * (nach > 0)), (0, 0, 1.86), 42, 0, (0, -.5, 1.8), .9)
    return f


def e15b():
    weltraum()
    N.sonne((-.75, -.85, .45), "#fff0dc", 4.2, .01)
    N.sonne((.9, .5, .2), "#5a7aff", 1.3)
    pl = _erde()
    li = X.ringlinie(1.012, pl.jag, .013, 96)
    we = X.welle()
    we.rotation_mode = "QUATERNION"
    we.rotation_quaternion = V((1, 0, 0)).rotation_difference(V((.16, -.30, .94)))
    mo = X.Planet(.27, X.mondstoff(.27), X._kernstoff(.27), None, saat=5, zack=.02, nt=26, np_=72)
    mo.e.location, mo.e.rotation_euler = MOND, (0, R(18), R(24))
    ker = N.punktlicht((0, -.1, 0), "#ffb050", 0, .15)
    t1 = .62

    def f(t):
        u = rein(t / t1, 3)
        x = max(0, t - t1)
        _spalt(pl, 1.05 * SPALT * (1 - u) if t < t1 else 0, 1.05 * DREH * (1 - weich(t / t1)), 1.7 * (1 - u))
        pl.e.rotation_euler = (R(8), R(-14 + 7 * u), R(2 + 5 * t))
        f_ = 1 + .05 * math.exp(-7 * x) * math.sin(30 * x) * (x > 0)
        pl.e.scale = (2 - f_, f_, f_)
        ker.data.energy = 95 * (1 - u)
        for o, w in li:
            o.hide_render = not (0 < x < .42)
            k = max(1e-3, 1 - x / .42)
            o.scale = (1, 1, 1)
        X.sicht(we, 1.5 * max(0, 1 - x / .62) ** 1.6 if x > 0 else 0)
        we.scale = (1, 1 + 4.2 * x, 1 + 4.2 * x)
        for s, a in ((-1, mo.links), (1, mo.rechts)):
            a.location = (s * (.21 + .02 * t), 0, s * .04)
            a.rotation_euler = (0, R(s * 10), R(s * 34))
        s = zitter(t, 2.2 * math.exp(-6 * x) * (x > 0)) * .5
        cam(V(lerp((.60, -8.4, .85), (.70, -6.8, .75), weich(t / 1.4))) + s, V((.10, 0, .24)) + s * .6, 42, K(t, (0, 5), (1.4, 0)))
    return f


def e16():
    na = dict(zenit="#0a0f34", mitte="#1c2a6a", rand="#4a5aa8", glut="#5a6ab8", wolkenlicht="#7a8ac8", wolkendunkel="#1a2050")
    hi = N.himmel(sonne=(.3, -1, .25), sterne=1.6, umgebung=1.3, **na)
    N.dunst_setzen(190, "#4a5aa8", .5)
    N.sonne((.25, 1, .75), "#a8c0ff", 1.7)
    W.platz(True, True)
    h = Held(saft=False)
    N.flaeche((-2.8, -4.5, 3.2), (0, 0, 1.7), "#ffcf9a", 150, 2.4), N.flaeche((3.0, 2.6, 3.6), (0, 0, 2.0), "#a8c8ff", 420, 1.6), N.flaeche((-2.6, 2.4, 3.2), (0, 0, 2.0), "#8aa8ff", 260, 1.6)
    mo = X.Planet(6.2, X.mondstoff(6.2), X.mondstoff(6.2), None, saat=5, zack=.03, nt=36, np_=110)
    mo.e.location = (0, 62, 27)
    for a in mo.h:
        for o in a.children:
            m = o.data.materials[0]
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.15
    ho = ding(kugel(1, 40), W.gluehen("#cfe0ff", .8, .42, 2.6), None, (-.12, 75, 32.0))
    ei = X.eis()

    def f(t):
        G = START["e16"] + t
        w = K(t, (0, 0), (1.1, 0), (3.4, 1), art=lambda x: x ** 1.5)
        mo.links.location, mo.links.rotation_euler = (-.55 - .3 * w, 0, 0), (0, R(-4), R(6))
        mo.rechts.location, mo.rechts.rotation_euler = (.55 + 13 * w, 0, 3.0 * w), (0, R(4 + 70 * w), R(-6 - 30 * w))
        ho.scale = (12.5 * (1 - .9 * w),) * 3
        o, z = lippen("held", G)
        h.stell(t, ort=(.10, 0, 0), dreh=K(t, (0, 176), (2.0, 176), (2.35, 150)), links=(-.50, -.05, .02), r=(.26, -.50, .84), handr="halten", kopf=(K(t, (0, -16), (2.0, -16), (2.4, -4)), 0, K(t, (0, 0), (1.95, 0), (2.35, 52))), wind=(.75, (.8, .3), 4),
                gesicht=dict(h.rede(G), lid=(-8 - 60 * zwinker(t, [2.75], .2),) * 2, blick=(K(t, (2.0, 0), (2.3, 18)), 0), braue=(-4, 8), brauez=(-.018, .012)))
        bpy.context.view_layer.update()
        ei.location = h.p.haende["r"].w.matrix_world @ V((0, -.04, -.14))
        u = weich(t / 3.4)
        cam(V(lerp((.75, -5.6, 1.15), (.45, -4.6, 1.45), u)) + hand(t), V(lerp((.05, 4, 3.05), (.0, 4, 2.85), u)), 29, 0, (0, 0, 2), 2.2)
    return f


def e17():
    stadt(voll=True, stark=3.0)
    h = Held(saft=False)
    b = F.bram()
    lampen((.3, -.3, 2.1), 330, 150)
    ei = X.eis()
    L = [(F.leute(i + 1), x, y, d, i) for i, (x, y, d) in enumerate(((-2.0, 3.0, 20), (-1.0, 4.4, 8), (2.7, 3.6, -20), (1.2, 5.2, -6), (-3.0, 5.0, 24)))]
    tu = N.flaeche((-.2, -1.7, .9), (-.45, 0, 2.1), "#3ff5e4", 0, .6)
    ts = 2.02                                                             # alle begreifen es

    def f(t):
        G = START["e17"] + t
        q = feder((t - .02) / .9, 10, 6)
        g = weich((t - 2.10) / .3)
        c = V((.02, -.54, .70))
        h.stell(t, ort=(-.52, -.1, 0), links=(-.50, -.10, .02), r=c, handr="halten", polr=(.9, .4, -.5), kopf=(K(t, (1.9, 2), (2.3, -4)), 0, K(t, (.35, 0), (.65, 16), (1.65, 16), (1.95, 2))),
                gesicht=dict(lid=(K(t, (.2, 4), (.55, -8), (2.0, -10), (2.4, 10)) - 60 * zwinker(t, [1.45, 1.80], .2),) * 2, blick=(K(t, (.10, 0), (.24, 26), (1.60, 26), (1.85, 0)), 0), braue=(-6, K(t, (1.8, 4), (2.2, -4))), brauez=(-.02, K(t, (1.8, .012), (2.2, -.012))), mund=(K(t, (1.9, .08), (2.3, .125)), K(t, (1.9, 0), (2.3, .02)), 0), schief=K(t, (1.9, .015), (2.3, .05)), glut=6 * g), wind=(.45 + g, (.6, .5), 6))
        bpy.context.view_layer.update()
        ei.location = h.p.haende["r"].w.matrix_world @ V((0, -.04, -.14))
        o, z = lippen("bram", G)
        b.pose(ort=(1.95 - .72 * q, .80, 0), dreh=-24 - 6 * q, neig=(10 + 8 * q, -6 * q, 0), kopf=(-4 + 3 * o, -8 * q, -10), l=lerp((-.55, -.62, .82), (-.50, -.80, 1.05), weich((t - .9) / .3)) + V((0, 0, .04 * math.sin(t * 9))), r=(.45, -.70, .78), handl="zeig" if t > 1.05 else "krall", handr="krall")
        b.g.setzen(**dict(bram_rede(G), lid=(46, 46), braue=(14, 14), brauez=(.05 + .02 * o,) * 2, blick=(-22, -12)))
        for p, x0, y0, d, i in L:
            x = t - ts - .05 * i
            if x < 0:
                p.pose(ort=(x0, y0, 0), dreh=d, kopf=(0, 0, 0), l=(-.45, -.1, .1), r=(.45, -.1, .1))
                p.g.setzen(**(dict(lid=(20, 20), mund=(.1, .02, 0)) if t < 1.9 else ANGST))
            else:
                w = weich(x / .16)
                ph = x * 24 + i
                s = math.sin(ph)
                p.pose(ort=(x0 + (1 if x0 > 0 else -1) * 4.2 * x, y0 + 4.5 * x, .14 * abs(math.cos(ph)) + .3 * math.sin(math.pi * w)), dreh=d + (180 - d + (-28 if x0 > 0 else 28)) * w, neig=(16 * w, 0, 0), l=(-.55, -.30, 1.30 + .15 * s), r=(.55, -.30, 1.30 - .15 * s), handl="flach", handr="flach", fl=(-.14, -.42 * s, .05 + .2 * max(0, -math.cos(ph))), fr=(.14, .42 * s, .05 + .2 * max(0, math.cos(ph))))
                p.g.setzen(**ANGST)
        tu.data.energy = 12 * g
        u = weich((t - 1.55) / 1.1)
        cam(V(lerp((.15, -4.7, 2.05), (-.30, -3.0, 2.08), u)) + hand(t), V(lerp((.17, 0, 1.98), (-.38, 0, 2.06), u)), 37, K(t, (0, 0), (1.4, -2), (2.7, 0)), (-.5, -.4, 2.1), .9)
    return f
