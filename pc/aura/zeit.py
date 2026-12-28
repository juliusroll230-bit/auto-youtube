"""Teile fuer die Folge "Zeit anhalten": Mond mit Gesicht, eingefrorene Welt, Bart, Leiter, fliegende Taube, die Leute auf dem Platz."""
import math

import bpy
import numpy as np

import effekte as X
import figuren as F
import netz as N
import reise as Z
import schlange as Q
import welt as W
from kopf import ANGST, K, R, flamme, lerp, weich
from netz import V, ding, klotz, kugel, leer, stoff, straehne, licht_stoff


def _kalt(tree, stark=1.0):
    """Schaltet vor jeden Hintergrund einen Regler "kalt": 0 = wie gemalt, 1 = eingefrorenes Blau."""
    k = N.Knoten(tree)
    w = k("Value")
    w.name = "kalt"
    w.outputs[0].default_value = 0
    for b in [n for n in tree.nodes if n.type == "BACKGROUND"]:
        c = b.inputs[0].links[0].from_socket
        g = k("RGBToBW", {0: c}).outputs[0]
        blau = k.rampe(g, [(0, N.hexf("#050b2a")), (.20, N.hexf("#0d2f78")), (.50, N.hexf("#2f8fd0")), (.85, N.hexf("#b8f4ff"))])
        k.l.new(k("Mix", {0: w.outputs[0], 6: c, 7: blau}, data_type="RGBA").outputs[2], b.inputs[0])
    return w


class Frost:
    """Zeit steht: Himmel, Dunst und Sonne werden kalt, Lichtstaub haengt in der Luft."""

    def __init__(self, hi, so, dunst=("#d9708f", 150, .75), n=170, saat=3, box=((-4, -1.3, .2), (4, 7, 5)), gross=(.004, .011), sonne2="#6fb4ff"):
        self.w, self.so, self.d = _kalt(hi.node_tree), so, dunst
        self.c0, self.e0, self.c1 = V(so.data.color), so.data.energy, V(N.hexf(sonne2))
        self.st = Z.Schwarm(n, licht_stoff("#7feaff", 4, "frost"), kugel(1, 6))
        r = np.random.default_rng(saat)
        self.p = r.uniform(box[0], box[1], (n, 3))
        self.g = r.uniform(*gross, n)

    def stell(self, x, t=0.0):
        self.w.outputs[0].default_value = x
        self.so.data.color, self.so.data.energy = self.c0.lerp(self.c1, x), self.e0 * (1 - .35 * x)
        a, b = V(N.hexf(self.d[0])), V(N.hexf("#3f86c4"))
        g = N.dunst()
        g.nodes["farbe"].inputs[0].default_value = (*a.lerp(b, x), 1)
        self.st.stell(self.p + np.array((0, 0, .03 * math.sin(t))), self.g * x * (1 + .25 * np.sin(t * 5 + self.p[:, 0] * 9)))


def kopfhaar_strang(pts, b, d, st, e, **w):
    return ding(straehne(pts, b, d, oben=(0, -1, .2), rillen=4, **w), st, e)


def bart(p, stufe=3, farbe="#1d2447", streif="#22d3c5"):
    """1 = Stoppeln, 2 = kurzer Vollbart, 3 = bis zum Bauch."""
    st, bl = stoff(farbe, "haar", rau=.36, fleck=.10, glanz=.25), stoff(streif, "haar", rau=.34, fleck=.10, glanz=.25, leucht=.12)
    e = leer("bart", p.kopf)
    y, zu = -p.kt / 2, -p.kh / 2
    if stufe == 1:
        r = N.zufall(4)
        for i in range(70):
            x, z = r.uniform(-.27, .27), r.uniform(-.31, -.10)
            if abs(x) < .15 and -.235 < z < -.13:
                continue
            ding(kugel(.0085, 6), st, e, (x, y - .006 + .03 * max(0, abs(x) - .22), z))
        return e
    lang = .16 if stufe == 2 else 1.02
    for i in range(11):                                                 # Kinn bis Koteletten
        u = i / 10 * 2 - 1
        a = abs(u)
        l = lang * (1 - .55 * a ** 1.5) * (1 + .12 * math.sin(i * 5.1))
        x0 = u * .345
        o = V((x0, y - .02 + .16 * a ** 3, -.245 + .20 * a ** 2.2))
        m = bl if i == 7 else st
        kopfhaar_strang([o + V((0, .05, .05)), o + V((u * .03, -.05, -.05)), o + V((-u * .04, -.075, -.05 - l * .45)), o + V((-u * .20 * (lang > .5), -.05 - .03 * math.sin(i * 3), -.06 - l))], .125 if stufe == 3 else .11, .10, m, e, spitz=.15, voll=.35, anfang=.6)
    for v in (-1, 1):                                                   # Schnurrbart
        kopfhaar_strang([(v * .0, y - .04, -.118), (v * .10, y - .065, -.135), (v * .20, y - .05, -.175 - .05 * (stufe == 3)), (v * .27, y - .02, -.24 - .12 * (stufe == 3))], .070, .06, st, e, spitz=.15, voll=.25, anfang=.75)
    return e


class Flieger:
    """Taube mit offenen Fluegeln."""

    def __init__(self, g=1.0):
        self.t = Q.Taube(g)
        self.f = []
        gr, dk = stoff("#7d8aa6", rau=.6, fleck=.1), stoff("#4c5673", rau=.6, fleck=.08)
        for v in (-1, 1):
            a = leer("fluegel", self.t.k, (v * .09, .0, .07))
            ding(kugel(1, 20, lambda p: V((p.x * .16 + v * .15, p.y * .11, p.z * .022))), gr, a)
            b = leer("spitze", a, (v * .28, 0, 0))
            for j in range(4):
                ding(kugel(1, 14, lambda p: V((p.x * .13 + v * .11, p.y * .032, p.z * .014))), dk if j > 1 else gr, b, (0, -.055 + .045 * j, 0), (0, 0, v * (12 - 16 * j)))
            self.f.append((a, b, v))

    def stell(self, ort, dreh=0, schlag=0.0, nick=-14, kopf=(0, 0)):
        self.t.stell(ort, dreh, nick, kopf)
        for a, b, v in self.f:
            a.rotation_euler = (0, R(-v * (10 + 48 * math.sin(schlag))), 0)
            b.rotation_euler = (0, R(-v * 30 * math.sin(schlag - .8)), 0)


def pflaster(r, eltern, ort, dreh=0, g=1.0):
    """Zwei gekreuzte Pflaster, die sich der Kugel r anlegen. Gibt die Ecke zum Abloesen zurueck."""
    st, mi = stoff("#e8a878", "tuch", rau=.7, fleck=.08), stoff("#f6d8b8", "tuch", rau=.8, fleck=.05)
    e = leer("pflaster", eltern)
    d = V(ort).normalized()
    e.rotation_mode = "QUATERNION"
    e.rotation_quaternion = d.to_track_quat("Z", "Y") @ N.Matrix.Rotation(R(dreh), 3, "Z").to_quaternion()
    ec = []
    for i, w in enumerate((40, -40)):
        a = leer("streifen", e, (0, 0, 0), (0, 0, w))
        def form(p, l=1.0):
            q = V((p.x, p.y, 0))
            return V((0, 0, 0)) + V((p.x, p.y, math.sqrt(max(0, r * r - q.x ** 2 - q.y ** 2)) + p.z + .012 * r * (1 + i)))
        o = ding(klotz(.26 * g * r, .95 * g * r, .022 * r, .45, form, arc=5, flach=14), st, a)
        ding(klotz(.20 * g * r, .24 * g * r, .030 * r, .40, form, flach=8), mi, a)
        ec.append(o)
        for k in range(8):
            ding(kugel(.010 * r, 8), stoff("#b87848", rau=.9), a, form(V((.05 * r * g * (1 if k % 2 else -1), (.20 + .065 * (k // 2)) * r * g * (1 if k < 4 else 1), .011 * r))))
            ding(kugel(.010 * r, 8), stoff("#b87848", rau=.9), a, form(V((.05 * r * g * (1 if k % 2 else -1), -(.20 + .065 * (k // 2)) * r * g, .011 * r))))
    return e


class Mond:
    """Runder Mond mit Kratern und Gesicht. Mittelpunkt bei ort, Gesicht nach -Y."""

    def __init__(self, r=10.0, feuer=False, pflaster_an=False, licht=.45):
        self.r = r
        self.e = leer("mond")
        z = N.zufall(11)
        kr = []
        while len(kr) < 26:
            d = V((z.gauss(0, 1), z.gauss(0, 1), z.gauss(0, 1))).normalized()
            if d.y < -.55 and abs(d.x) < .62 and -.62 < d.z < .45:      # Gesicht frei lassen
                continue
            kr.append((d, z.uniform(.09, .26)))

        def form(p):
            d = p.normalized()
            h = .010 * N.rausch(d * 2.2, 1.6)
            for c, g in kr:
                a = (d - c).length / g
                if a < 1.35:
                    h += (-.050 * (1 - a * a) if a < 1 else 0) * g * 3 + .035 * math.exp(-((a - 1) / .16) ** 2) * g * 3
            return d * r * (1 + h)
        m = X.mondstoff(r)
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Strength"].default_value = licht
        self.b = b
        self.k = ding(kugel(1, 160, form), m, self.e)
        g = leer("gesicht", self.e, (0, -r * .50, r * .02))
        g.scale = (r * 1.65,) * 3
        a = dict(name="mond", iris="#4a6fd0", auge=.118, augenab=.18, haarfarbe="#a99fb8", braue="#a99fb8", brauendick=.060, lippe="#9a7f98", wimper="#6a6484", irisw=30, _haut=stoff("#cfc6d2", "fels", rau=.9, fleck=.12))
        self.g = F.Gesicht(g, -.30, a)
        for v in (-1, 1):
            ding(kugel(1, 20, lambda p: V((p.x * .07, p.y * .02, p.z * .045))), stoff("#e8a8b8", rau=.9), g, (v * .30, -.245, -.165), (0, 0, v * 28))
        for o in g.children_recursive:                                     # Gesicht leuchtet mit dem Mond mit, sonst werden die Augen im Abendlicht schwarz
            for s in getattr(o, "material_slots", ()):
                n = next((n for n in s.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if n is None or not licht:
                    continue
                s.link, m = "OBJECT", s.material.copy()
                s.material, bs = m, m.node_tree.nodes[n.name]
                q = bs.inputs["Base Color"]
                if q.is_linked:
                    m.node_tree.links.new(q.links[0].from_socket, bs.inputs["Emission Color"])
                else:
                    bs.inputs["Emission Color"].default_value = q.default_value
                bs.inputs["Emission Strength"].default_value = licht * .8
        self.pf = pflaster(r * 1.012, self.e, (.30, -.80, .62), 10, .62) if pflaster_an else None
        self.fl = []
        if feuer:
            self.fl = [flamme("#ff7a1e", "#d42a10", 1.6, 5.2 * r, 1.46 * r, .70, 1.0), flamme("#ffb43c", "#ff5a14", 2.3, 3.8 * r, 1.26 * r, .75, 1.2), flamme("#fff0b0", "#ffa030", 3.0, 2.5 * r, 1.10 * r, .75, 1.4)]

    def stell(self, t, ort, flug=(.3, 1, -.8), brennt=1.0, neig=(0, 0, 0), gesicht=None):
        self.e.location, self.e.rotation_euler = ort, [R(w) for w in neig]
        q = (-V(flug)).to_track_quat("Z", "Y").to_euler()
        for i, f in enumerate(self.fl):
            f.hide_render = brennt < .03
            f.location, f.rotation_euler = ort, q
            f.scale = (1 + .04 * math.sin(t * 31 + i * 2), 1 + .04 * math.sin(t * 27 + i), max(.02, brennt) * (1 + .12 * math.sin(t * 23 + i * 1.7)))
            f.active_material.node_tree.nodes["zeit"].outputs[0].default_value = t * (1.6 + .5 * i)
        self.g.setzen(**(gesicht or MOND_RUHE))


MOND_RUHE = dict(lid=(-8, -8), unterlid=(-46, -46), braue=(-10, -10), brauez=(.02, .02), mund=(.11, .035, 0))
MOND_SCHREI = dict(lid=(74, 74), unterlid=(-84, -84), braue=(-22, -22), brauez=(.03, .03), mund=(.13, -.02, .20), zaehne=0)
MOND_SCHLAF = dict(lid=(-72, -72), unterlid=(-46, -46), braue=(-10, -10), brauez=(.02, .02), mund=(.10, .03, 0))


def leiter(h, b=.62, sprosse=.34):
    e = leer("leiter")
    ho = stoff("#b8783c", "holz")
    for v in (-1, 1):
        ding(klotz(.075, .095, h, .3), ho, e, (v * b / 2, 0, h / 2))
    for i in range(int(h / sprosse)):
        ding(klotz(b, .055, .055, .4, arc=2), ho, e, (0, 0, .2 + i * sprosse))
    return e


class Menge:
    """Der volle Platz. tc = Zeit der Leute (steht sie, stehen alle)."""

    def __init__(self, lola=True, eis=True, taube=True):
        self.a, self.b, self.c, self.d = F.leute(0), F.leute(4), F.leute(5), F.leute(2)
        self.bram = F.bram()
        self.eis = X.eis(self.bram.rumpf) if eis else None
        self.lola = F.lola() if lola else None
        self.ball = ding(kugel(.17, 24), stoff("#ff5a3c", "streifen", rau=.35, zweite="#fff4e0", stark=.6))
        self.ta = Flieger(1.25) if taube else None
        z = N.zufall(8)
        rot, gr = stoff("#e0263a", rau=.22, fleck=.12, glanz=.8), stoff("#8fc23a", rau=.25, fleck=.12, glanz=.7)
        self.aepfel = []
        for i in range(13):
            o = ding(kugel(.082, 20, lambda p: V((p.x, p.y, p.z * .92 - .16 * p.z * (1 - (p.x ** 2 + p.y ** 2) / .0067)))), gr if i % 4 == 3 else rot)
            ding(klotz(.012, .012, .06, .4, arc=2), stoff("#4a2a14", rau=.8), o, (0, 0, .075))
            self.aepfel.append((o, V((z.uniform(-.2, 1.1), z.uniform(-1.7, -.7), z.uniform(1.6, 3.1))), z.random()))
        self.korb = ding(N.rohr(.17, .25, .24, zu=False, form=lambda p, u, c: V((p.x, p.y, p.z)) * (1 + .03 * math.sin(c * 16 + u * 9))), stoff("#b07a3c", "holz", rau=.8))
        self.korb.modifiers.new("d", "SOLIDIFY").thickness = .03

    def stell(self, t, tc, eis=True, bram=None, lola=None, weg=None):
        a, b, c, d = self.a, self.b, self.c, self.d
        s = lambda f, ph=0: math.sin(6.283 * tc * f + ph)
        a.pose(ort=(-3.4 + 2.5 * tc, 3.1, .10 * abs(s(1.1))), dreh=82, neig=(16, 0, 0), l=(-.55, -.45 * s(1.1), .28), r=(.55, .45 * s(1.1), .28), handl="faust", handr="faust", **a.lauf(tc, 2.2, .55, .40))
        a.g.setzen(**LACHT)
        # stolpert, Korb und Aepfel fliegen; spaeter rennt sie weg
        x = weich((tc - .85) / .8)
        if weg:
            b.pose(ort=weg, dreh=-50, neig=(18, 0, 0), kopf=(-10, 0, 40), l=(-.60, -.40, 1.35), r=(.60, -.42, 1.30), handl="flach", handr="flach", **b.lauf(tc, 2.4, .5, .4))
        else:
            b.pose(ort=(-2.05 + .25 * tc, 1.35 - .35 * tc, .05 + .24 * x), dreh=38, neig=(8 + 42 * x, 0, 5 * x), kopf=(-26 * x, 0, 0), l=lerp((-.35, -.50, .35), (-.62, -.62, .95), x), r=lerp((.35, -.50, .35), (.62, -.70, .85), x), handl="flach", handr="flach",
                   fl=lerp((-.2, -.2, 0), (-.2, .62, .34), x), fr=lerp((.2, .3, .1), (.2, .42, -.10), x), fussdreh=(42 * x, 0))
        b.g.setzen(**(ANGST if x > .1 else LACHT))
        q = max(0, tc - 1.0)
        o = V((-1.70, .55, 1.25))
        self.korb.location, self.korb.rotation_euler = (o if q == 0 else o + V((.35 * q, -.55 * q, 1.2 * q - 2.6 * q * q))), (R(-10 - 110 * q), R(60 * q), 0)
        self.korb.location.z = max(.16, self.korb.location.z)
        for p, v, w in self.aepfel:
            h = o + V((0, 0, .12)) + v * q * .85 + V((.10 * (w - .5), .08 * math.sin(w * 9), .08 * w))
            h.z -= 3.0 * q * q
            boden = h.z < .08
            h.z = max(.08, h.z)
            p.location, p.rotation_euler = h, (9 * q * w, 7 * q, 3 * w)
        c.pose(ort=(2.9 - .75 * tc, 4.7, 0), dreh=-68, l=(-.55, -.4 * s(.8, 1), .25), r=(.62, -.25 + .1 * s(1.5), 1.35), handr="flach", **c.lauf(tc, 1.6, .40, .22))
        c.g.setzen(**LACHT)
        d.pose(ort=(-2.0 + .5 * tc, 7.4, 0), dreh=60, l=(-.55, -.4 * s(.9), .25), r=(.55, .4 * s(.9), .25), **d.lauf(tc, 1.8, .42, .24))
        d.g.setzen(**LACHT)
        # Bram kurz vor dem Schlecken
        u = weich((tc - .3) / 1.2)
        bx = lerp((.10, -.66, .62), (.02, -.66, .90), u)
        if self.eis:
            self.eis.hide_render = False
            for k in self.eis.children:
                k.hide_render = not eis
            self.eis.location, self.eis.rotation_euler = bx, (R(12), 0, 0)
        w = dict(ort=(1.45, .95, 0), dreh=-24, neig=(4 * u, 0, 0), kopf=(6 * u, 0, 0), r=bx + V((.13, .10, .0)), handr="halten", l=(-.70, -.20, .10), handl="locker", hoch=-.02 + .01 * s(.5))
        w.update((bram or {}).get("pose", {}))
        self.bram.pose(**w)
        self.bram.g.setzen(**(bram or {}).get("g", dict(lid=(-20, -20), unterlid=(-30, -30), braue=(-12, -12), brauez=(.03, .03), mund=(.13, .02, .03 + .16 * u), zaehne=0)))
        if self.lola:
            h = .55 * math.sin(math.pi * min(1, max(0, (tc - 1.15) / 1.0))) if tc > 1.15 else 0
            w = dict(ort=(.25, 3.9, h), dreh=8, l=(-.42, -.12, 1.30), r=(.42, -.12, 1.30), handl="flach", handr="flach", kopf=(-24, 0, 0), fl=(-.2, .10 + .2 * h, .28 * (h > .02)), fr=(.2, -.05, 0), fussdreh=(-20 * h, 0))
            w.update((lola or {}).get("pose", {}))
            self.lola.pose(**w)
            self.lola.g.setzen(**(lola or {}).get("g", LACHT))
            for z_, v in self.lola.zoepfe:
                z_.rotation_euler = (R(-12 - 70 * h), R(v * 8), 0)
        self.ball.location, self.ball.rotation_euler = (.25, 3.55, 2.45 + 1.1 * math.sin(math.pi * min(1, tc / 2.4))), (tc * 4, 0, tc * 2)
        if self.ta:
            self.ta.stell((-1.25 + .42 * tc, -.55, 2.15 + .06 * tc + 1.6 * max(0, tc - 1.7)), 70, tc * 26, -20, (0, -20))


LACHT = dict(lid=(-12, -12), unterlid=(-34, -34), braue=(-10, -10), brauez=(.02, .02), mund=(.17, .06, .10), zaehne=1)
SCHNIPP0, SCHNIPP1 = ((6, 10), (48, 62), (70, 84), (78, 88), 62), ((4, 6), (86, 94), (86, 94), (88, 94), 44)


def schnipp(t, T, ziel=(-.66, -.46, 1.02), ab=(-.50, -.10, .02), zurueck=None):
    """Linke Hand hebt sich, schnippt bei T. Gibt links/handl/poll fuer Held.stell."""
    p = [(T - .42, ab), (T - .12, tuple(V(ziel) + V((0, 0, -.03)))), (T, ziel), (T + .05, tuple(V(ziel) + V((-.02, -.05, .07)))), (T + .35, tuple(V(ziel) + V((0, 0, .03))))]
    if zurueck:
        p += [(zurueck, tuple(V(ziel) + V((0, 0, .03)))), (zurueck + .4, ab)]
    h = "locker" if t < T - .34 or (zurueck and t > zurueck + .2) else SCHNIPP0 if t < T else SCHNIPP1
    return dict(links=K(t, *p), handl=h, poll=(-.8, .3, -.9))
