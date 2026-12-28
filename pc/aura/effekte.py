"""Grosse Effekte: Boden, Meer, Berg und Planeten teilen sich. Alles eigene Formen und Stoffe."""
import math

import bpy
import bmesh
import numpy as np
from mathutils import Vector

import netz as N
import welt as W
from netz import V, ding, klotz, kugel, leer, stoff, licht_stoff, hexf, Knoten

R = math.radians
_nr = np.vectorize(lambda x, y, z: N.noise.noise((x, y, z)), otypes=[float])


def rausch(x, y=0.0, z=0.0, mal=1.0, okt=3):
    a, s, g = 0.0, 0.0, 1.0
    for _ in range(okt):
        a = a + g * _nr(np.asarray(x) * mal, np.asarray(y) * mal, np.asarray(z) * mal)
        s, g, mal = s + g, g * .5, mal * 2.03
    return a / s * 1.6


def zacken(saat=0, gross=.55, fein=.16):
    """Gezackte Naht x = e(y)."""
    return lambda y: rausch(y, saat * 7.3, 0, .22, 2) * gross + rausch(y, saat * 3.1, 5, 1.3, 2) * fein * 1.4


def fest(m):
    """Kopie des Stoffs, der an der Ruhelage haftet (Attribut 'ruhe'), damit das Muster beim Verformen nicht schwimmt."""
    m = m.copy()
    b = m.node_tree
    at = b.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "ruhe"
    for l in list(b.links):
        if l.from_node.type == "TEX_COORD" and l.from_socket.name == "Object":
            z = l.to_socket
            b.links.remove(l)
            b.links.new(at.outputs["Vector"], z)
    return m


def _neu(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, Knoten(m.node_tree)


def _dunstig(k, sh):
    g = k("Group")
    g.node_tree = N.dunst()
    k.l.new(sh, g.inputs[0])
    k.l.new(g.outputs[0], k("OutputMaterial").inputs[0])


SCHICHT = ["#5a4436", "#8a5a3a", "#b9764a", "#7a3f3a", "#a85f4c", "#5f3a4e", "#8f5560", "#46355a", "#5e4a78", "#2c2a55"]
SCHICHT_WARM = ["#d8dcea", "#9aa4c0", "#6f6a86", "#8a5a52", "#b8713f", "#7a4238", "#c98a3f", "#8f4a2c", "#d89a3a", "#a85a20"]


def felswand(tiefe, farben=SCHICHT, licht="#2ff0e0", kraft=2.6, ab=.35):
    """Schichten im Fels, nach unten immer heller vom Licht aus der Tiefe. Hoehe 0 = Oberkante (Attribut 'tief')."""
    m, k = _neu("felswand")
    ko = k("Attribute", attribute_name="ruhe").outputs["Vector"]
    ti = k("Attribute", attribute_name="tief").outputs["Fac"]
    n = k("TexNoise", {"Vector": ko, "Scale": .55, "Detail": 5.0, "Roughness": .6}).outputs[0]
    n2 = k("TexNoise", {"Vector": ko, "Scale": 3.2, "Detail": 6.0, "Roughness": .65}).outputs[0]
    u = k.rechne("ADD", k.rechne("DIVIDE", ti, tiefe), k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), .16))
    st = []
    for i, f in enumerate(farben):
        a = i / len(farben)
        st += [(min(.999, a + .012), hexf(f)), (min(1, a + 1 / len(farben) - .012), tuple(x * .72 for x in hexf(f)))]
    c = k.rampe(u, st)
    c = k("Mix", {0: k.rechne("MULTIPLY", n2, .55), 6: c, 7: (.02, .012, .03, 1)}, data_type="RGBA").outputs[2]
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": .92})
    b.inputs["Emission Color"].default_value = (*hexf(licht), 1)
    ge = k.rechne("POWER", k.rechne("DIVIDE", k.rechne("SUBTRACT", k.rechne("DIVIDE", ti, tiefe), ab), 1 - ab, klemm=True), 2.0)
    ad = k("TexVoronoi", {"Vector": k("VectorMath", {0: ko, 1: k("TexNoise", {"Vector": ko, "Scale": 1.5, "Detail": 3.0}).outputs[1]}, operation="ADD").outputs[0], "Scale": .55}, feature="DISTANCE_TO_EDGE").outputs[0]
    ader = k.rampe(ad, [(0, (1, 1, 1)), (.018, (.5,) * 3), (.05, (0, 0, 0))])
    em = k.rechne("ADD", k.rechne("MULTIPLY", ge, k.rechne("ADD", .25, k.rechne("MULTIPLY", n2, 1.2))), k.rechne("MULTIPLY", ader, k.rechne("ADD", .04, k.rechne("MULTIPLY", ge, 1.1))))
    w = k("Value")
    w.name = "glut"
    w.outputs[0].default_value = kraft
    k.l.new(k.rechne("MULTIPLY", em, w.outputs[0]), b.inputs["Emission Strength"])
    k.l.new(k("Bump", {"Strength": .9, "Distance": .22, "Height": k.rechne("ADD", n2, k.rechne("MULTIPLY", k.rechne("SINE", k.rechne("MULTIPLY", u, 95.0)), .10))}).outputs[0], b.inputs["Normal"])
    _dunstig(k, b.outputs[0])
    return m


def wasser_oben():
    m, k = _neu("wasser")
    ko = k("Attribute", attribute_name="ruhe").outputs["Vector"]
    ti = k("Attribute", attribute_name="rand").outputs["Fac"]
    n = k("TexNoise", {"Vector": ko, "Scale": .9, "Detail": 6.0, "Roughness": .6, "Distortion": .4}).outputs[0]
    c = k.rampe(n, [(.35, hexf("#0b3f73")), (.55, hexf("#1b7fa6")), (.72, hexf("#5fd0d0"))])
    sch = k.rechne("MULTIPLY", k.rechne("SUBTRACT", k.rechne("ADD", k.rechne("EXPONENT", k.rechne("MULTIPLY", ti, -1.6)), k.rechne("MULTIPLY", n, .6)), .72), 5.0, klemm=True)
    c = k("Mix", {0: sch, 6: c, 7: (.92, .97, 1, 1)}, data_type="RGBA").outputs[2]
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": k.rechne("ADD", .10, k.rechne("MULTIPLY", sch, .7))})
    k.l.new(k("Bump", {"Strength": .7, "Distance": .18, "Height": n}).outputs[0], b.inputs["Normal"])
    _dunstig(k, b.outputs[0])
    return m


def wasser_wand(tiefe):
    """Stehende Wasserwand: oben helles Tuerkis mit Schaum, unten tiefblau, Schlieren laufen."""
    m, k = _neu("wasserwand")
    ko = k("Attribute", attribute_name="ruhe").outputs["Vector"]
    ti = k("Attribute", attribute_name="tief").outputs["Fac"]
    ze = k("Value")
    ze.name = "zeit"
    s = k("SeparateXYZ", {0: ko})
    po = k("CombineXYZ", {0: 0.0, 1: k.rechne("MULTIPLY", s.outputs[1], 1.3), 2: k.rechne("ADD", k.rechne("MULTIPLY", ti, .16), ze.outputs[0])}).outputs[0]
    n = k("TexNoise", {"Vector": po, "Scale": 1.6, "Detail": 7.0, "Roughness": .62, "Distortion": .8}).outputs[0]
    u = k.rechne("DIVIDE", ti, tiefe)
    c = k.rampe(k.rechne("ADD", u, k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), .35)), [(.0, hexf("#8ff5ea")), (.12, hexf("#39c9cf")), (.38, hexf("#137fae")), (.70, hexf("#0c4a88")), (1.0, hexf("#0a2a5c"))])
    li = k.rampe(n, [(.50, (0, 0, 0)), (.60, (.55,) * 3), (.66, (0, 0, 0))])
    sch = k.rechne("MULTIPLY", k.rechne("SUBTRACT", k.rechne("ADD", k.rechne("EXPONENT", k.rechne("MULTIPLY", ti, -1.3)), k.rechne("MULTIPLY", n, .55)), .78), 6.0, klemm=True)
    c = k("Mix", {0: k.rechne("MAXIMUM", sch, k.rechne("MULTIPLY", li, .55)), 6: c, 7: (.90, .98, 1, 1)}, data_type="RGBA").outputs[2]
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": .12})
    k.l.new(c, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = .42
    k.l.new(k("Bump", {"Strength": .55, "Distance": .25, "Height": n}).outputs[0], b.inputs["Normal"])
    _dunstig(k, b.outputs[0])
    return m


def schnee(grenze=7.0):
    m, k = _neu("schnee")
    ko = k("Attribute", attribute_name="ruhe").outputs["Vector"]
    n = k("TexNoise", {"Vector": ko, "Scale": .8, "Detail": 7.0, "Roughness": .62}).outputs[0]
    nz = k("SeparateXYZ", {0: k("NewGeometry").outputs["Normal"]}).outputs[2]
    z = k("SeparateXYZ", {0: ko}).outputs[2]
    a = k.rechne("MULTIPLY", k.rechne("ADD", k.rechne("SUBTRACT", k.rechne("ADD", nz, k.rechne("MULTIPLY", n, .7)), 1.02), k.rechne("MULTIPLY", k.rechne("SUBTRACT", z, grenze), .035)), 7.0, klemm=True)
    fe = k.rampe(n, [(.3, hexf("#3f3a5a")), (.7, hexf("#8f7f9a"))])
    c = k("Mix", {0: a, 6: fe, 7: (*hexf("#f2f4ff"), 1)}, data_type="RGBA").outputs[2]
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": .75})
    k.l.new(k("Bump", {"Strength": .7, "Distance": .35, "Height": n}).outputs[0], b.inputs["Normal"])
    _dunstig(k, b.outputs[0])
    return m


class Platten:
    """Zwei Platten, die an einer gezackten Naht genau zusammenpassen und auseinanderfahren."""

    def __init__(self, y, kante, hoehe=None, weit=60, nx=26, tiefe=14.0, nz=16, oben=None, oben2=None, grenze=1e9, wand=None, buckel=.6, lippe=.25, welle=None):
        self.y = y = np.asarray(y, float)
        self.lippe, self.welle = lippe, welle
        self.e = e = kante(y)
        hoehe = hoehe or (lambda x, yy: np.zeros_like(x + yy))
        n = len(y)
        d = weit * (np.arange(nx + 1) / nx) ** 2.6
        ti = tiefe * (np.arange(nz + 1) / nz) ** 1.15
        self.seiten = []
        bu = rausch(y[:, None], ti[None, :] * 1.3, 9.0, .45, 3) * buckel * np.minimum(1, ti / .8)[None, :]
        for s in (-1, 1):
            X = e[:, None] + s * d[None, :]
            Y = np.broadcast_to(y[:, None], X.shape)
            Z = hoehe(X, Y)
            Xw = np.broadcast_to(e[:, None], (n, nz + 1)) + bu
            Yw = np.broadcast_to(y[:, None], Xw.shape)
            z0 = hoehe(e, y)[:, None]
            Zw = z0 - ti[None, :]
            P = np.concatenate([np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([Xw, Yw, Zw], -1).reshape(-1, 3)])
            i = np.arange(n - 1)[:, None]

            def quads(m, v0):
                j = np.arange(m - 1)[None, :]
                a = v0 + i * m + j
                return np.stack([a, a + 1, a + m + 1, a + m], -1).reshape(-1, 4)
            fo, fw = quads(nx + 1, 0), quads(nz + 1, n * (nx + 1))
            if s < 0:
                fo = fo[:, ::-1]
            else:
                fw = fw[:, ::-1]
            m = bpy.data.meshes.new("platte")
            m.from_pydata(P.tolist(), [], np.concatenate([fo, fw]).tolist())
            m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
            mi = np.zeros(len(m.polygons), int)
            mi[:len(fo)] = np.where(np.repeat(y[:-1], nx) > grenze, 1, 0)
            mi[len(fo):] = 2
            for st in (oben, oben2 or oben, wand):
                m.materials.append(st)
            m.polygons.foreach_set("material_index", mi.tolist())
            m.attributes.new("ruhe", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.ravel().astype(np.float32))
            tf = np.concatenate([np.zeros(n * (nx + 1)), np.broadcast_to(ti[None, :], (n, nz + 1)).ravel()])
            m.attributes.new("tief", "FLOAT", "POINT").data.foreach_set("value", tf.astype(np.float32))
            rd = np.concatenate([np.broadcast_to(d[None, :], (n, nx + 1)).ravel(), np.zeros(n * (nz + 1))])
            m.attributes.new("rand", "FLOAT", "POINT").data.foreach_set("value", rd.astype(np.float32))
            m.update()
            o = bpy.data.objects.new("platte", m)
            bpy.context.scene.collection.objects.link(o)
            zeile = np.concatenate([np.repeat(np.arange(n), nx + 1), np.repeat(np.arange(n), nz + 1)])
            self.seiten.append((s, o, P, zeile, rd))
        self.g = np.zeros(n)

    def stell(self, g, t=0.0):
        """g: Breite der Spalte je y (Feld oder Funktion)."""
        g = np.asarray(g(self.y) if callable(g) else g, float) * np.ones(len(self.y))
        self.g = g
        for s, o, P, z, rd in self.seiten:
            Q = P.copy()
            Q[:, 0] += s * g[z] / 2
            Q[:, 2] += self.lippe * np.minimum(1, g[z] / 1.5) * np.exp(-rd / 1.8)
            if self.welle:
                Q[:, 2] += self.welle(P[:, 0], P[:, 1], t) * np.where(rd >= 0, 1, 1)
            o.data.attributes["position"].data.foreach_set("vector", Q.ravel().astype(np.float32))
            o.data.update()

    def breit(self, y):
        return float(np.interp(y, self.y, self.g))

    def rand(self, y, s):
        """Punkt der Kante auf Seite s."""
        return float(np.interp(y, self.y, self.e)) + s * self.breit(y) / 2


def mitwandern(pl, objekte, kipp=0.0):
    """Dinge links und rechts der Naht fahren mit ihrer Platte mit."""
    L = [(o, V(o.location), V(o.rotation_euler), (1 if o.location.x > np.interp(o.location.y, pl.y, pl.e) else -1)) for o in objekte]

    def f():
        for o, p, w, s in L:
            g = pl.breit(p.y)
            o.location = p + V((s * g / 2, 0, 0))
            if kipp:
                o.rotation_euler = w + V((0, s * kipp * min(1, g / 3), 0))
    return f


def lichtboden(y0, y1, z, farbe="#7ffaf0", kraft=6, b=40):
    """Leuchtender Grund der Spalte."""
    m, k = _neu("lichtboden")
    n = k("TexNoise", {"Vector": k("TexCoord").outputs["Object"], "Scale": .5, "Detail": 4.0, "Distortion": .8}).outputs[0]
    w = k("Value")
    w.name = "glut"
    w.outputs[0].default_value = kraft
    xa = k.rechne("ABSOLUTE", k.rechne("ADD", k("SeparateXYZ", {0: k("TexCoord").outputs["Object"]}).outputs[0], k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), 2.5)))
    kern = k.rechne("SUBTRACT", 1.0, k.rechne("MULTIPLY", xa, .7), klemm=True)
    c = k.rampe(k.rechne("ADD", k.rechne("MULTIPLY", kern, .75), k.rechne("MULTIPLY", n, .3)), [(.12, hexf("#0c6f80")), (.45, hexf(farbe)), (.80, (1, 1, 1))])
    k.l.new(k("Emission", {0: c, 1: k.rechne("MULTIPLY", k.rechne("ADD", .12, k.rechne("MULTIPLY", kern, .9)), w.outputs[0])}).outputs[0], k("OutputMaterial").inputs[0])
    return ding(N.netz([(-b, y0, z), (b, y0, z), (b, y1, z), (-b, y1, z)], [(0, 1, 2, 3)], False), m)


class Schein:
    """Lichtvorhang aus der Spalte: Karten quer zur Naht, oben weich weg. Farbe.a je Objekt = Helligkeit."""

    def __init__(self, ys, farbe="#8ffcf2", kraft=1.2):
        m, k = _neu("schein")
        x = k("SeparateXYZ", {0: k("TexCoord").outputs["Object"]})
        oi = k("ObjectInfo")
        n = k("TexNoise", {"Vector": k("CombineXYZ", {0: k.rechne("MULTIPLY", x.outputs[0], 2.6), 1: k.rechne("MULTIPLY", oi.outputs["Random"], 40.0), 2: 0.0}).outputs[0], "Scale": 1.4, "Detail": 3.0}).outputs[0]
        h = k.rechne("MULTIPLY", k.rechne("POWER", k.rechne("SUBTRACT", 1.0, x.outputs[2], klemm=True), 2.0), k.rechne("MULTIPLY", k.rechne("MULTIPLY", x.outputs[2], 2.6, klemm=True), 1.5))
        q = k.rechne("POWER", k.rechne("SUBTRACT", 1.0, k.rechne("ABSOLUTE", x.outputs[0]), klemm=True), 1.3)
        a = k.rechne("MULTIPLY", k.rechne("MULTIPLY", h, q), k.rechne("MULTIPLY", k.rechne("ADD", .25, k.rechne("MULTIPLY", n, 1.3)), oi.outputs["Alpha"]), klemm=True)
        lp = k("LightPath")
        a = k.rechne("MULTIPLY", a, lp.outputs["Is Camera Ray"])
        k.l.new(k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: k("Emission", {0: (*hexf(farbe), 1), 1: kraft}).outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
        self.k = []
        for y in ys:
            o = ding(N.netz([(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], False), m)
            self.k.append((o, y))

    def stell(self, pl, hell, hoch, tief=3.0, breiter=1.25):
        """hell(y), hoch(y)"""
        for o, y in self.k:
            g = pl.breit(y)
            o.location = (float(np.interp(y, pl.y, pl.e)), y, -tief)
            o.scale = (max(1e-3, g / 2 * breiter), 1, max(1e-3, hoch(y) + tief))
            o.color = (1, 1, 1, max(0, min(1, hell(y))))
            o.hide_render = g < .02 or hell(y) <= 0


class Steine:
    """Fels- und Pflasterbrocken, die aus der Spalte steigen und dann schweben."""

    def __init__(self, n, y0, y1, gross=(.10, .55), saat=1, farben=("#6a4a52", "#8a5a4a", "#54406a"), art="fels"):
        r = N.zufall(saat)
        self.t = []
        fo = []
        for i in range(8):
            f = lambda p, i=i: V([round(c * 2.2 + .35 * N.rausch(p + V((i * 3.1, 0, 0)), 1.2), 1) / 2.2 for c in p]) * (1 + .25 * N.rausch(p + V((i, 5, 0)), 1.7))
            m = kugel(1, 14, f)
            m.polygons.foreach_set("use_smooth", [False] * len(m.polygons))
            fo.append(m)
        for i in range(n):
            st = stoff(farben[i % len(farben)], art, rau=.9, leucht=.02)
            m = fo[i % 8].copy()
            o = ding(m, st)
            q = r.random()
            self.t.append(dict(o=o, y=y0 + (y1 - y0) * (i + r.random()) / n, x=r.uniform(-1, 1), g=gross[0] + (gross[1] - gross[0]) * q ** 2.2, v=r.uniform(.5, 1.3), h=r.uniform(.4, 1.6), d=V((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))), a=r.random()))

    def stell(self, t, pl, ab, hoch=3.0, breit=.9, schweb=.12):
        """ab(y): Zeit, zu der die Naht bei y reisst."""
        for s in self.t:
            x = t - ab(s["y"]) - .05 - .15 * s["a"]
            o = s["o"]
            if x <= 0:
                o.hide_render = True
                continue
            o.hide_render = False
            q = 1 - math.exp(-3.2 * s["v"] * x)
            g = pl.breit(s["y"])
            o.location = (float(np.interp(s["y"], pl.y, pl.e)) + s["x"] * (g / 2 * breit + .5 * q), s["y"], -1.2 + (1.2 + hoch * s["h"]) * q + schweb * math.sin(2 * x + 6 * s["a"]) + .25 * x)
            o.rotation_euler = s["d"] * (1.2 * q + .5 * x)
            k = s["g"] * (1 + .012 * s["y"])
            o.scale = (k, k * .85, k * .8)


def nebenrisse(pl, n, saat=3, y0=.5, y1=14, lang=(1.2, 3.2), farbe="#5ff5e6", kraft=5, hoehe=.012):
    """Feine leuchtende Risse, die seitlich von der Naht weglaufen."""
    r = N.zufall(saat)
    st = licht_stoff(farbe, kraft, "riss")
    du = stoff("#1a1220", rau=1, fleck=0)
    L = []
    for i in range(n):
        s = -1 if i % 2 else 1
        y = y0 + (y1 - y0) * (i + r.random() * .8) / n
        l = r.uniform(*lang)
        w = r.uniform(-.7, .7)
        P = [V((0, 0, 0))]
        for j in range(7):
            w += r.uniform(-.75, .75)
            w = max(-1.1, min(1.1, w))
            P.append(P[-1] + V((s * math.cos(w), math.sin(w), 0)) * l / 7)
        e = leer("riss", None, (0, y, 0))
        for mat, br, h in ((du, .085, hoehe), (st, .038, hoehe * 1.8)):
            ps, fs = [], []
            for j, p in enumerate(P):
                b = br * (1 - j / 7) ** .7
                ps += [p + V((0, -b, h)), p + V((0, b, h))]
            fs = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(7)]
            ding(N.netz(ps, fs, False), mat, e)
        L.append((e, y, s))

    def f(t, ab):
        for e, y, s in L:
            q = max(0, min(1, (t - ab(y)) / .22))
            e.location = (pl.rand(y, s), y, 0)
            e.scale = (max(1e-4, q), max(1e-4, q), 1)
    return f


# ---------- Planeten ----------
def _kernstoff(r):
    m, k = _neu("kern")
    ko = k("TexCoord").outputs["Object"]
    s = k("SeparateXYZ", {0: ko})
    rho = k.rechne("DIVIDE", k.rechne("SQRT", k.rechne("ADD", k.rechne("POWER", s.outputs[1], 2.0), k.rechne("POWER", s.outputs[2], 2.0))), r)
    fl = k("CombineXYZ", {0: 0.0, 1: s.outputs[1], 2: s.outputs[2]}).outputs[0]
    n = k("TexNoise", {"Vector": fl, "Scale": 3.4 / r, "Detail": 7.0, "Roughness": .62, "Distortion": .7}).outputs[0]
    u = k.rechne("ADD", rho, k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), .075))
    c = k.rampe(u, [(.0, hexf("#fff0b8")), (.27, hexf("#ffd24a")), (.300, hexf("#8a2408")), (.325, hexf("#ff9a18")), (.52, hexf("#ff6408")), (.545, hexf("#5a1210")), (.57, hexf("#c93a1c")), (.80, hexf("#8a2420")), (.86, hexf("#4a1c28")), (.905, hexf("#8a5a48")), (.955, hexf("#5a3a3a")), (.975, hexf("#d8a860"))])
    e = k.rampe(u, [(.0, (.62,) * 3), (.27, (.34,) * 3), (.300, (.06,) * 3), (.325, (.21,) * 3), (.52, (.15,) * 3), (.545, (.02,) * 3), (.57, (.07,) * 3), (.82, (.05,) * 3), (.88, (0, 0, 0))])
    vk = k("VectorMath", {0: fl, 1: k("VectorMath", {0: k("TexNoise", {"Vector": fl, "Scale": 2.6 / r, "Detail": 3.0}).outputs[1], 1: (r * .3,) * 3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    ad = k.rampe(k("TexVoronoi", {"Vector": vk, "Scale": 6.5 / r}, feature="DISTANCE_TO_EDGE").outputs[0], [(0, (1, 1, 1)), (.03, (.5,) * 3), (.08, (0, 0, 0))])
    im = k.rechne("MULTIPLY", k.rechne("GREATER_THAN", u, .55), k.rechne("LESS_THAN", u, .88))
    w = k("Value")
    w.name = "glut"
    w.outputs[0].default_value = 1.0
    st = k.rechne("MULTIPLY", k.rechne("ADD", k.rechne("MULTIPLY", e, 6.5), k.rechne("MULTIPLY", k.rechne("MULTIPLY", ad, im), 2.2)), w.outputs[0])
    ec = k("Mix", {0: k.rechne("MULTIPLY", ad, im), 6: c, 7: (*hexf("#ff9a30"), 1)}, data_type="RGBA").outputs[2]
    gc = k("Mix", {0: k.rechne("MULTIPLY", k.rechne("LESS_THAN", u, .86), .88), 6: c, 7: (0, 0, 0, 1)}, data_type="RGBA").outputs[2]   # Glut leuchtet selbst, Sonne macht sie sonst rosa
    b = k("BsdfPrincipled", {"Base Color": gc, "Roughness": .85})
    k.l.new(ec, b.inputs["Emission Color"])
    k.l.new(st, b.inputs["Emission Strength"])
    k.l.new(k("Bump", {"Strength": .8, "Distance": .03 * r, "Height": n}).outputs[0], b.inputs["Normal"])
    k.l.new(b.outputs[0], k("OutputMaterial").inputs[0])
    return m


def erdstoff(r, cartoon=1.0):
    m, k = _neu("erdhaut")
    ko = k("TexCoord").outputs["Object"]
    ko = k("VectorMath", {0: ko, 1: (r * 3.1, r * .4, 0)}, operation="ADD").outputs[0]
    n = k("TexNoise", {"Vector": ko, "Scale": 1.75 / r, "Detail": 9.0, "Roughness": .56}).outputs[0]
    land = k.rampe(n, [(.485, (0, 0, 0)), (.503, (1, 1, 1))])
    lf = k.rampe(k("TexNoise", {"Vector": ko, "Scale": 8.0 / r, "Detail": 6.0}).outputs[0], [(.3, hexf("#2f8a4a")), (.55, hexf("#8fbf4a")), (.75, hexf("#e0b060"))])
    wf = k.rampe(n, [(.30, hexf("#0a2f86")), (.44, hexf("#1a78c0")), (.485, hexf("#4fd0d8"))])
    c = k("Mix", {0: land, 6: wf, 7: lf}, data_type="RGBA").outputs[2]
    wo = k("TexNoise", {"Vector": ko, "Scale": 3.4 / r, "Detail": 9.0, "Roughness": .62, "Distortion": 1.1}).outputs[0]
    wd = k.rampe(wo, [(.53, (0, 0, 0)), (.68, (1, 1, 1))], "EASE")
    c = k("Mix", {0: wd, 6: c, 7: (.95, .94, .98, 1)}, data_type="RGBA").outputs[2]
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": k.rechne("ADD", .28, k.rechne("MULTIPLY", k.rechne("MAXIMUM", land, wd), .5))})
    k.l.new(k("Bump", {"Strength": .6, "Distance": .02 * r, "Height": k.rechne("ADD", wd, k.rechne("MULTIPLY", land, k.rechne("MULTIPLY", n, 1.4)))}).outputs[0], b.inputs["Normal"])
    k.l.new(b.outputs[0], k("OutputMaterial").inputs[0])
    return m


def mondstoff(r):
    m, k = _neu("mondhaut")
    ko = k("TexCoord").outputs["Object"]
    n = k("TexNoise", {"Vector": ko, "Scale": 2.2 / r, "Detail": 8.0, "Roughness": .6}).outputs[0]
    kr = k("TexVoronoi", {"Vector": ko, "Scale": 2.6 / r}).outputs["Distance"]
    k2 = k("TexVoronoi", {"Vector": ko, "Scale": 6.0 / r}).outputs["Distance"]
    kk = k.rechne("ADD", k.rampe(kr, [(.10, (.2,) * 3), (.26, (.35,) * 3), (.32, (1, 1, 1)), (.42, (.6,) * 3)]), k.rechne("MULTIPLY", k.rampe(k2, [(.10, (.2,) * 3), (.24, (.3,) * 3), (.30, (1, 1, 1)), (.40, (.6,) * 3)]), .4))
    c = k.rampe(k.rechne("ADD", k.rechne("MULTIPLY", n, .7), k.rechne("MULTIPLY", kk, .22)), [(.38, hexf("#8f8aa8")), (.55, hexf("#d8d0d8")), (.75, hexf("#fff4dc"))])
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": .9})
    k.l.new(c, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = .35
    k.l.new(k("Bump", {"Strength": .9, "Distance": .04 * r, "Height": kk}).outputs[0], b.inputs["Normal"])
    k.l.new(b.outputs[0], k("OutputMaterial").inputs[0])
    return m


class Planet:
    """Kugel aus zwei Haelften (Naht in der Ebene x = 0). links/rechts sind leere Achsen zum Bewegen."""

    def __init__(self, r, haut, innen, luft=None, saat=2, zack=.02, nt=44, np_=128):
        self.r = r
        self.e = leer("planet")
        ph = np.linspace(0, 2 * math.pi, np_, endpoint=False)
        jag = (rausch(np.cos(ph) * 2.2, np.sin(ph) * 2.2, saat, 1.6, 4)) * zack * r
        self.jag = lambda w: float(np.interp(w % (2 * math.pi), np.append(ph, 2 * math.pi), np.append(jag, jag[0])))
        self.h = []
        for s in (-1, 1):
            a = leer("haelfte", self.e)
            th = np.linspace(0, math.pi / 2, nt)
            P = [(s * r, 0, 0)]
            for i in range(1, nt):
                x, q = s * r * math.cos(th[i]), r * math.sin(th[i])
                w = (i / (nt - 1)) ** 8
                P += [(x + jag[j] * w, q * math.cos(ph[j]), q * math.sin(ph[j])) for j in range(np_)]
            F = [(0, 1 + j, 1 + (j + 1) % np_) for j in range(np_)]
            for i in range(nt - 2):
                F += [(1 + i * np_ + j, 1 + (i + 1) * np_ + j, 1 + (i + 1) * np_ + (j + 1) % np_, 1 + i * np_ + (j + 1) % np_) for j in range(np_)]
            ding(N.netz(P, F), haut, a)
            nr_ = 30
            Q = [(0, 0, 0)]
            for i in range(1, nr_ + 1):
                u = i / nr_
                Q += [(jag[j] * u ** 6 + zack * .5 * r * N.rausch(V((u * math.cos(ph[j]) * 3, u * math.sin(ph[j]) * 3, saat)), 1.3) * (1 - u ** 6) * u, r * u * math.cos(ph[j]), r * u * math.sin(ph[j])) for j in range(np_)]
            F = [(0, 1 + j, 1 + (j + 1) % np_) for j in range(np_)]
            for i in range(nr_ - 1):
                F += [(1 + i * np_ + j, 1 + (i + 1) * np_ + j, 1 + (i + 1) * np_ + (j + 1) % np_, 1 + i * np_ + (j + 1) % np_) for j in range(np_)]
            if s > 0:
                F = [tuple(reversed(x)) for x in F]
            ding(N.netz(Q, F), innen, a)
            if luft:
                P2 = [(p[0] * 1.035, p[1] * 1.035, p[2] * 1.035) for p in P]
                F2 = [(0, 1 + j, 1 + (j + 1) % np_) for j in range(np_)]
                for i in range(nt - 2):
                    F2 += [(1 + i * np_ + j, 1 + (i + 1) * np_ + j, 1 + (i + 1) * np_ + (j + 1) % np_, 1 + i * np_ + (j + 1) % np_) for j in range(np_)]
                ding(N.netz(P2, F2), luft, a)
            self.h.append(a)
        self.links, self.rechts = self.h


def luftstoff(farbe="#58c8ff", kraft=1.6):
    m, k = _neu("luft")
    f = k("LayerWeight", {0: .5}).outputs["Facing"]
    g = k("NewGeometry").outputs["Backfacing"]
    x = k.rampe(f, [(.0, (0, 0, 0)), (.55, (.08,) * 3), (.80, (.60,) * 3), (.93, (.25,) * 3), (1.0, (0, 0, 0))], "EASE")
    x = k.rechne("MULTIPLY", x, k.rechne("SUBTRACT", 1.0, k.rechne("MULTIPLY", g, .0)))
    k.l.new(k("MixShader", {0: x, 1: k("BsdfTransparent").outputs[0], 2: k("Emission", {0: (*hexf(farbe), 1), 1: kraft}).outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    return m


def ringlinie(r, jag=None, dick=.03, n=72, farbe="#9ffff4", kraft=14):
    """Leuchtlinie rund um den Planeten, stueckweise einblendbar. Start vorn oben."""
    st = licht_stoff(farbe, kraft, "naht")
    L = []
    for i in range(n):
        P = []
        for j in range(4):
            w = 2 * math.pi * (i + j / 3 * 1.05) / n
            P.append((jag(w) if jag else 0, math.cos(w) * r, math.sin(w) * r))
        L.append((ding(N.straehne(P, dick, dick, rillen=0, tief=0, spitz=1, anfang=1, n=5, s=6), st), 2 * math.pi * (i + .5) / n))
    return L


def welle(r=1.0, dick=.10, farbe="#bffff8", kraft=5):
    """Flacher Ring in der Ebene x = 0, Knoten 'sicht' fuer die Helligkeit."""
    m, k = _neu("druckwelle")
    s = k("SeparateXYZ", {0: k("TexCoord").outputs["Object"]})
    rho = k.rechne("SQRT", k.rechne("ADD", k.rechne("POWER", s.outputs[1], 2.0), k.rechne("POWER", s.outputs[2], 2.0)))
    n = k("TexNoise", {"Vector": k("TexCoord").outputs["Object"], "Scale": 5.0, "Detail": 5.0}).outputs[0]
    a = k.rampe(k.rechne("ADD", rho, k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), .05)), [(.72, (0, 0, 0)), (.90, (.10,) * 3), (.950, (.75,) * 3), (.975, (.28,) * 3), (.992, (0, 0, 0))])
    w = k("Value")
    w.name = "sicht"
    k.l.new(k("MixShader", {0: k.rechne("MULTIPLY", a, w.outputs[0]), 1: k("BsdfTransparent").outputs[0], 2: k("Emission", {0: (*hexf(farbe), 1), 1: kraft}).outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    n_ = 96
    P = [(0, 0, 0)] + [(0, math.cos(2 * math.pi * i / n_), math.sin(2 * math.pi * i / n_)) for i in range(n_)]
    return ding(N.netz(P, [(0, 1 + i, 1 + (i + 1) % n_) for i in range(n_)], False), m)


def lichtstrahl(farbe="#ffc45a", kraft=1.5):
    """Weicher Lichtstrahl entlang z (0 bis 1): innen hell, zu den Seiten und zur Spitze hin weg."""
    m, k = _neu("lichtstrahl")
    z = k("SeparateXYZ", {0: k("TexCoord").outputs["Object"]}).outputs[2]
    f = k.rechne("POWER", k.rechne("SUBTRACT", 1.0, k("LayerWeight", {0: .5}).outputs["Facing"]), 2.6)
    l = k.rampe(z, [(0, (0, 0, 0)), (.10, (1, 1, 1)), (.45, (.32,) * 3), (.98, (0, 0, 0))], "EASE")
    w = k("Value")
    w.name = "sicht"
    a = k.rechne("MULTIPLY", k.rechne("MULTIPLY", f, l), w.outputs[0], klemm=True)
    k.l.new(k("AddShader", {0: k("BsdfTransparent").outputs[0], 1: k("Emission", {0: (*hexf(farbe), 1), 1: k.rechne("MULTIPLY", a, kraft)}).outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    return m


def sicht(o, x):
    o.active_material.node_tree.nodes["sicht"].outputs[0].default_value = max(0, x)
    o.hide_render = x <= 0


# ---------- Kleine Dinge genau in der Mitte teilen ----------
def halbiert(o, zack=.012, innen=None, saat=1):
    """Teilt ein fertiges Objekt an seiner Ebene x = 0 in zwei passende Haelften (links, rechts), jede mit eigener Achse."""
    aus = []
    for s in (-1, 1):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_outer=s < 0, clear_inner=s > 0)
        k = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        nf = bmesh.ops.holes_fill(bm, edges=k)["faces"] if k else []
        if innen:
            for f in nf:
                f.material_index = len(o.data.materials)
                f.smooth = False
        for v in {v for e in k for v in e.verts}:
            v.co.x += zack * N.rausch(V((saat, v.co.y / max(zack, 1e-3) * .12, v.co.z / max(zack, 1e-3) * .12)), 1.0)
        m = bpy.data.meshes.new("haelfte")
        bm.to_mesh(m)
        bm.free()
        for st in o.data.materials:
            m.materials.append(st)
        if innen:
            m.materials.append(innen)
        a = leer("h", o.parent, o.location, [math.degrees(w) for w in o.rotation_euler])
        a.scale = o.scale
        h = bpy.data.objects.new("h", m)
        bpy.context.scene.collection.objects.link(h)
        h.parent = a
        aus.append(a)
    bpy.data.objects.remove(o)
    return aus


def keks(r=.17, saat=2):
    """Grosser Keks mit Schokostuecken, liegt in der Ebene x-z (Vorderseite -Y). Gibt zwei Haelften zurueck."""
    te = stoff("#d8944a", "stein", rau=.85, fleck=.18, stark=1.1)
    sch = stoff("#3a1a10", rau=.35, fleck=.1, glanz=.4)
    f = lambda p: V((p.x * r * (1 + .05 * N.rausch(V((p.x, p.z, saat)), 2.2)), p.y * r * .24 * (1 + .25 * N.rausch(p + V((saat, 0, 0)), 3)), p.z * r * (1 + .05 * N.rausch(V((p.z, p.x, saat)), 2.2))))
    t = [ding(kugel(1, 40, f), te)]
    z = N.zufall(saat)
    for i in range(13):
        w, q = i * 2.4, r * .82 * math.sqrt((i + .5) / 13)
        g = r * z.uniform(.09, .15)
        t.append(ding(klotz(g * 2, g * 1.6, g * 2, .4, arc=2, flach=2), sch, None, (math.cos(w) * q, -r * .19 * math.sqrt(max(.1, 1 - (q / r) ** 2)), math.sin(w) * q), (0, z.uniform(0, 90), 0)))
    o = N.zusammen(t, "keks")
    e = leer("keks")
    o.parent = e
    l, re = halbiert(o, r * .10, stoff("#f0b868", "stein", rau=.9, fleck=.2), saat)
    return e, l, re


def dreh(profil, s=56, form=None):
    """Geschlossener Drehkoerper aus einem Profil [(Radius, Hoehe), ...], erster und letzter Punkt auf der Achse."""
    ps, fs, r = [], [], []
    for a, z in profil:
        r.append(len(ps))
        ps += [(0, 0, z)] if a < 1e-6 else [(a * math.cos(2 * math.pi * j / s), a * math.sin(2 * math.pi * j / s), z) for j in range(s)]
    for i in range(len(profil) - 1):
        a, b = r[i], r[i + 1]
        ea, eb = profil[i][0] < 1e-6, profil[i + 1][0] < 1e-6
        for j in range(s):
            k = (j + 1) % s
            fs.append((a, b + k, b + j) if ea else (a + j, a + k, b) if eb else (a + j, a + k, b + k, b + j))
    if form:
        ps = [form(V(p)) for p in ps]
    m = N.netz(ps, fs)
    return m


def tisch(r=.62, h=1.02):
    """Runder Holztisch mit Mittelfuss, Platte bei h. Ein Objekt."""
    ho = stoff("#8a5230", "holz", rau=.42, stark=1.3)
    ho2 = stoff("#5e3420", "holz", rau=.5, stark=1.2)
    t = [ding(dreh([(0, h - .085), (r - .03, h - .085), (r, h - .06), (r, h - .02), (r - .02, h), (0, h)]), ho),
         ding(dreh([(0, .10), (.09, .10), (.07, .30), (.10, .46), (.055, .62), (.08, h - .14), (.20, h - .086), (0, h - .086)]), ho2),
         ding(dreh([(0, 0), (.36, 0), (.36, .04), (.22, .085), (.10, .11), (0, .11)]), ho2)]
    return N.zusammen(t, "tisch")


def teller():
    return ding(dreh([(0, 0), (.13, 0), (.24, .030), (.245, .038), (.235, .040), (.13, .014), (0, .014)]), stoff("#f4efe6", rau=.2, fleck=.02, glanz=.6))


def becher():
    """Becher mit Kakao und Henkel nach +X. Zwei Teile, ein Objekt."""
    k = stoff("#d8503c", rau=.25, fleck=.03, glanz=.6)
    t = [ding(dreh([(0, 0), (.085, 0), (.10, .02), (.105, .20), (.100, .21), (.090, .205), (.088, .15), (0, .15)]), k),
         ding(dreh([(0, .140), (.0885, .152), (0, .162)]), stoff("#5a2c18", rau=.15, glanz=.8, fleck=.02))]
    w = [i / 12 * math.pi for i in range(13)]
    t.append(ding(N.straehne([(.10 + .065 * math.sin(a), 0, .115 + .058 * math.cos(a)) for a in w], .014, .014, rillen=0, tief=0, spitz=1, anfang=1, n=20, s=8), k))
    return N.zusammen(t, "becher")


class Kruemel:
    def __init__(self, n, saat=1, gross=(.006, .022), farben=("#d8944a", "#f0b868", "#3a1a10")):
        r = N.zufall(saat)
        self.t = []
        for i in range(n):
            f = lambda p, i=i: p * (1 + .45 * N.rausch(p + V((i * 2.3, 0, 0)), 1.6))
            o = ding(kugel(r.uniform(*gross), 8, f), stoff(farben[i % len(farben)], rau=.9, fleck=.1))
            self.t.append((o, V((r.uniform(-1, 1), r.uniform(-1, .4), r.uniform(-.2, 1.1))), r.random(), r.random()))

    def stell(self, t, ort, weg=.5, fall=1.2, weit=(.02, .02, .12), ab=0.0, zeit=1.0):
        for o, d, a, b in self.t:
            x = (t - ab - .12 * a) * zeit
            o.hide_render = x <= 0
            if x > 0:
                o.location = V(ort) + V((d.x * weit[0], (b - .5) * weit[1], (a * 2 - 1) * weit[2])) + d * weg * (1 - math.exp(-3 * x)) / 1.0 - V((0, 0, .5 * fall * x * x))
                o.rotation_euler = d * 9 * x


def klinge(hoch=3.0, tief=2.0, farbe="#bffff8", kraft=9):
    """Duenne Lichtklinge in der Ebene x = 0 (Laenge entlang Y)."""
    m, k = _neu("klinge")
    x = k("SeparateXYZ", {0: k("TexCoord").outputs["Object"]})
    n = k("TexNoise", {"Vector": k("CombineXYZ", {0: 0.0, 1: k.rechne("MULTIPLY", x.outputs[1], 5.0), 2: k.rechne("MULTIPLY", x.outputs[2], .8)}).outputs[0], "Scale": 1.5, "Detail": 4.0}).outputs[0]
    w = k("Value")
    w.name = "sicht"
    a = k.rechne("MULTIPLY", k.rechne("MULTIPLY", k.rechne("SUBTRACT", 1.0, k.rechne("ABSOLUTE", x.outputs[1]), klemm=True), k.rechne("ADD", .3, n)), w.outputs[0], klemm=True)
    k.l.new(k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: k("Emission", {0: (*hexf(farbe), 1), 1: kraft}).outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    b = .012
    return ding(N.netz([(-b, -1, 0), (b, -1, 0), (b, 1, 0), (-b, 1, 0), (-b, -1, 1), (b, -1, 1), (b, 1, 1), (-b, 1, 1)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], False), m)


def fisch():
    """Runder Fisch, Nase nach +X, grosse Augen."""
    e = leer("fisch")
    o = stoff("#ff8a2e", rau=.25, fleck=.12, glanz=.6, zweite="#ffd27a")
    f = lambda p: V((p.x * .42, p.y * .26 * (1 - .35 * max(0, -p.x)), p.z * .32 * (1 - .30 * max(0, -p.x))))
    ding(kugel(1, 32, f), o, e)
    fl = stoff("#ff5a3a", rau=.35, glanz=.4)
    ding(kugel(1, 16, lambda p: V((p.x * .20, p.y * .03, p.z * .30 * (.5 + .5 * abs(p.x - 1) / 2 + .3)))), fl, e, (-.50, 0, .02))
    ding(kugel(1, 16, lambda p: V((p.x * .18, p.y * .025, p.z * .16))), fl, e, (-.02, 0, .32), (0, -20, 0))
    L = []
    for s in (-1, 1):
        L.append(ding(kugel(1, 14, lambda p: V((p.x * .12, p.y * .025, p.z * .09))), fl, e, (.02, s * .25, -.10), (0, 25, s * 25)))
        ding(kugel(.105, 20), stoff("#ffffff", rau=.12, fleck=0, glanz=.9), e, (.24, s * .16, .12))
        ding(kugel(.052, 16), stoff("#14121c", rau=.1, fleck=0, glanz=.9), e, (.325, s * .195, .125))
    m = ding(kugel(1, 16, lambda p: V((p.x * .05, p.y * .075, p.z * .06))), stoff("#5a1420", rau=.4, fleck=0), e, (.405, 0, -.07))
    ding(N.straehne([(.405 + .035 * math.cos(w) * 0, .085 * math.cos(w), -.07 + .07 * math.sin(w)) for w in [i * 2 * math.pi / 16 for i in range(17)]], .022, .022, rillen=0, tief=0, spitz=1, anfang=1, n=32, s=8), stoff("#ffb08a", rau=.3, glanz=.5), e)
    return e, L, m


def boot():
    """Holzboot mit Segel, Bug nach +X, Wasserlinie bei 0."""
    e = leer("boot")
    ho = stoff("#a0562c", "holz", rau=.45, stark=1.2)
    ho2 = stoff("#f2e6cc", "holz", rau=.45)
    P, F = [], []
    n, m = 22, 12
    for i in range(n + 1):
        u = i / n * 2 - 1
        b = .52 * (1 - abs(u) ** 2.6) ** .7 + .012
        h = .42 + .22 * u * u
        for j in range(m + 1):
            w = math.pi * j / m
            P.append((u * 1.25, -b * math.cos(w), h - (h + .25) * math.sin(w) ** .7 if 0 < j < m else h))
    for i in range(n):
        for j in range(m):
            a = i * (m + 1) + j
            F.append((a, a + 1, a + m + 2, a + m + 1))
    o = ding(N.netz(P, F), ho, e)
    d = o.modifiers.new("d", "SOLIDIFY")
    d.thickness = .06
    for s in (-1, 1):
        ding(N.straehne([(u * 1.25, s * (.52 * (1 - abs(u) ** 2.6) ** .7 + .012), .44 + .22 * u * u) for u in [i / 10 - 1 for i in range(21)]], .05, .05, rillen=0, tief=0, spitz=1, anfang=1, n=30, s=8), ho2, e)
    ding(klotz(.22, .9, .05, .2, arc=2, flach=1), ho2, e, (-.35, 0, .28))
    ding(N.rohr(.035, .028, 2.1, 12), ho2, e, (.28, 0, .0))
    se = stoff("#fff2dc", "streifen", rau=.8, zweite="#e8553c", stark=.9)
    Q, G = [], []
    for i in range(13):
        for j in range(13):
            u, v = i / 12, j / 12
            Q.append((.30 - u * 1.15 * (1 - v), .22 * math.sin(math.pi * u) * (1 - v) + .02, .62 + 1.4 * v))
    for i in range(12):
        for j in range(12):
            a = i * 13 + j
            G.append((a, a + 1, a + 14, a + 13))
    ding(N.netz(Q, G), se, e).modifiers.new("d", "SOLIDIFY").thickness = .015
    return e


class Ziege:
    """Kleine Bergziege, Koerper laengs X, Kopf bei -X, schaut zur Kamera (-Y)."""

    def __init__(self):
        self.e = leer("ziege")
        fe = stoff("#f4ede0", "tuch", rau=.95, fleck=.06, stark=1.4)
        du = stoff("#3a2c2a", rau=.6)
        ho = stoff("#8a6a4a", "holz", rau=.5)
        self.r = leer("rumpf", self.e, (0, 0, .82))
        ding(kugel(1, 36, lambda p: V((p.x * .55, p.y * .30, p.z * .32)) * (1 + .06 * N.rausch(p, 5))), fe, self.r)
        ding(kugel(1, 12, lambda p: V((p.x * .10, p.y * .06, p.z * .13))), fe, self.r, (.56, 0, .16), (0, 30, 0))
        self.k = leer("kopf", self.r, (-.52, -.10, .36))
        ding(kugel(1, 28, lambda p: V((p.x * .21, p.y * (.24 + .05 * (p.y < 0)), p.z * .23))), fe, self.k)
        ding(kugel(1, 20, lambda p: V((p.x * .15, p.y * .15, p.z * .115))), stoff("#e8cdb8", rau=.7, fleck=.03), self.k, (0, -.22, -.08))
        for s in (-1, 1):
            ding(kugel(.018, 8), du, self.k, (s * .05, -.365, -.05))
            ding(kugel(.085, 18), stoff("#ffffff", rau=.1, fleck=0, glanz=.9), self.k, (s * .105, -.19, .07))
            ding(kugel(.034, 12), stoff("#14121c", rau=.1, fleck=0, glanz=.9), self.k, (s * .100, -.262, .068))
            ding(N.straehne([(s * .08, .02, .18), (s * .11, .10, .34), (s * .16, .24, .42), (s * .20, .36, .36)], .045, .045, rillen=0, tief=0, spitz=.3, anfang=1, n=20, s=10), ho, self.k)
            ding(kugel(1, 14, lambda p: V((p.x * .14, p.y * .035, p.z * .06))), fe, self.k, (s * .27, .02, .06), (0, s * 18, 0))
        ding(N.straehne([(0, -.24, -.17), (0, -.25, -.28), (0, -.22, -.38)], .05, .05, rillen=0, tief=0, spitz=.2, anfang=1, n=12, s=8), fe, self.k)
        self.m = ding(kugel(1, 16, lambda p: V((p.x * .065, p.y * .03, p.z * .045))), stoff("#5a1420", rau=.4, fleck=0), self.k, (0, -.345, -.125))
        self.b = []
        for s in (-1, 1):
            for v in (-1, 1):
                a = leer("bein", self.r, (s * .36, v * .14, -.16))
                ding(N.rohr(.062, .042, -.60, 14), fe, a)
                ding(klotz(.10, .10, .09, .3, arc=2, flach=1), du, a, (0, 0, -.62))
                self.b.append((a, s, v))

    def stell(self, ort, spreiz=0.0, zappel=0.0, t=0.0):
        """spreiz: halbe Spaltenbreite, die Beine rutschen auseinander."""
        w = math.asin(min(.86, spreiz / .70))
        h = .70 * math.cos(w)
        self.e.location = ort
        self.r.location = (0, 0, h + .14)
        self.r.rotation_euler = (0, .04 * math.sin(t * 9) * zappel, 0)
        for a, s, v in self.b:
            a.rotation_euler = (0, -s * w + .05 * zappel * math.sin(t * 31 + s + v), 0)
        self.k.rotation_euler = (.10 * math.sin(t * 5), 0, .10 * math.sin(t * 23) * zappel)
        self.m.scale = (1, 1, .4 + 1.6 * zappel)


def tanne(ort, g=1.0, saat=0, schnee_=True):
    e = leer("tanne", None, ort)
    gr, we = stoff("#2f5a4a", "gras", rau=1), stoff("#f2f4ff", rau=.8, fleck=.03)
    t = [ding(N.rohr(.10, .07, .5, 10), stoff("#5a3a28", "holz"), e)]
    for i in range(4):
        r, z = .85 - .19 * i, .35 + .48 * i
        z_ = lambda p, u, c, i=i: p * (1 + (.12 * math.cos(c * 7 + saat + i)) * (1 - u))
        t.append(ding(N.rohr(r, .05, .75, 28, form=z_), gr, e, (0, 0, z)))
        t.append(ding(N.rohr(r * .80, .05, .62, 28, form=z_), we, e, (0, 0, z + .14)))
    N.zusammen(t, "tanne")
    e.scale = (g, g, g)
    return e


def eis(eltern=None):
    """Eis in der Waffel, Griff bei 0."""
    e = leer("eis", eltern)
    wa = stoff("#e0a050", "stein", rau=.7, stark=1.4)
    ding(dreh([(0, -.16), (.012, -.16), (.085, .10), (.092, .115), (0, .115)], 24), wa, e)
    ding(kugel(.105, 28, lambda p: V((p.x, p.y, p.z * .95)) * (1 + .06 * N.rausch(p, 14))), stoff("#ff9ab8", rau=.45, fleck=.06, glanz=.3), e, (0, 0, .17))
    ding(kugel(.090, 28, lambda p: p * (1 + .06 * N.rausch(p + V((3, 0, 0)), 16))), stoff("#fff0d0", rau=.45, fleck=.05, glanz=.3), e, (0, 0, .31))
    ding(kugel(.030, 14), stoff("#d01c30", rau=.15, fleck=0, glanz=.9), e, (0, 0, .415))
    return e
