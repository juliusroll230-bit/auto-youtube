"""Wetter für die Folgen: Himmel, der umschlägt (Sturm mit Wirbel), Tornado, Blitze, Regenbogen, Schnee auf allem, Eiszapfen. from wetter import *"""
import math

import bpy

import effekte as X
import netz as N
import reise as Z
import welt as W
from kopf import raus, weich
from netz import V, ding, kugel, leer, licht_stoff, stoff, straehne

R = math.radians


# ---------- Himmel ----------
class Himmel:
    """Hängt an die Welt von netz.himmel einen Sturmhimmel mit Wirbel. stell(sturm 0..1, zeit, blitz)."""

    def __init__(self, welt, sonne=None, mitte=(0.0, 1.9), dunkel="#141228", hell="#6f6a94", rand="#8fa39a", tief=.42):
        k = N.Knoten(welt.node_tree)
        self.w, self.so = welt, sonne
        self.kraft = sonne.data.energy if sonne else 0
        self.farbe = tuple(sonne.data.color) if sonne else None
        hg = [n for n in welt.node_tree.nodes if n.bl_idname == "ShaderNodeBackground"]
        self.v = {}
        for n in ("sturm", "drehung", "blitz"):
            self.v[n] = k("Value")
            self.v[n].name = n
            self.v[n].outputs[0].default_value = 0
        st, dr, bl = (self.v[n].outputs[0] for n in ("sturm", "drehung", "blitz"))
        s = k("SeparateXYZ", {0: k("TexCoord").outputs["Generated"]})
        zz = k.rechne("MAXIMUM", s.outputs[2], 0.0)
        nen = k.rechne("ADD", zz, .20)
        x = k.rechne("SUBTRACT", k.rechne("DIVIDE", s.outputs[0], nen), mitte[0])
        y = k.rechne("SUBTRACT", k.rechne("DIVIDE", s.outputs[1], nen), mitte[1])
        r = k.rechne("SQRT", k.rechne("ADD", k.rechne("MULTIPLY", x, x), k.rechne("MULTIPLY", y, y)))
        w = k.rechne("ADD", dr, k.rechne("DIVIDE", 2.6, k.rechne("ADD", r, .45)))
        ro = k("VectorRotate", {"Vector": k("CombineXYZ", {0: x, 1: y, 2: 0.0}).outputs[0], "Angle": w}, rotation_type="Z_AXIS").outputs[0]
        n = k("TexNoise", {"Vector": ro, "Scale": 1.25, "Detail": 8.0, "Roughness": .58, "Distortion": .35}).outputs[0]
        n2 = k("TexNoise", {"Vector": k("VectorMath", {0: ro, 1: (.10, .16, 0)}, operation="ADD").outputs[0], "Scale": 1.25, "Detail": 8.0, "Roughness": .58, "Distortion": .35}).outputs[0]
        li = k.rechne("ADD", .30, k.rechne("ADD", k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, n2), 4.0), k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), .9)), klemm=True)
        c = k("Mix", {0: li, 6: (*N.hexf(dunkel), 1), 7: (*N.hexf(hell), 1)}, data_type="RGBA").outputs[2]
        au = k.rechne("POWER", k.rechne("SUBTRACT", 1.0, k.rechne("DIVIDE", r, .55), klemm=True), 1.5)
        c = k("Mix", {0: k.rechne("MULTIPLY", au, .8), 6: c, 7: (*N.hexf("#c8d8c0"), 1)}, data_type="RGBA").outputs[2]
        ho = k.rechne("POWER", k.rechne("SUBTRACT", 1.0, zz, klemm=True), 9.0)
        c = k("Mix", {0: k.rechne("MULTIPLY", ho, .85), 6: c, 7: (*N.hexf(rand), 1)}, data_type="RGBA").outputs[2]
        fl = k.rechne("MULTIPLY", bl, k.rechne("ADD", .25, k.rechne("MULTIPLY", li, 1.6)))
        c = k("Mix", {0: 1.0, 6: c, 7: k("CombineColor", {0: k.rechne("MULTIPLY", fl, .80), 1: k.rechne("MULTIPLY", fl, .92), 2: fl}).outputs[0]}, data_type="RGBA", blend_type="ADD").outputs[2]
        # Der Sturm zieht von oben her zu: erst der Zenit, dann der Rand
        deck = k.rechne("MULTIPLY", k.rechne("ADD", k.rechne("SUBTRACT", k.rechne("MULTIPLY", st, 2.4), 1.35), k.rechne("ADD", k.rechne("MULTIPLY", zz, 1.1), k.rechne("MULTIPLY", n, .5))), 2.2, klemm=True)
        deck = k.rechne("MULTIPLY", deck, k.rechne("MULTIPLY", st, 6.0, klemm=True))
        for b in hg:
            alt = b.inputs[0].links[0].from_socket if b.inputs[0].links else tuple(b.inputs[0].default_value)
            voll = b is hg[0]
            neu = c if voll else (*[q * tief for q in N.hexf("#8a90b8")], 1)
            m = k("Mix", {0: deck if voll else st, 6: alt, 7: neu}, data_type="RGBA").outputs[2]
            k.l.new(m, b.inputs[0])

    def stell(self, sturm, zeit=0.0, blitz=0.0, kalt=0.0):
        for n, x in (("sturm", sturm), ("drehung", zeit), ("blitz", blitz)):
            self.v[n].outputs[0].default_value = x
        if self.so:
            self.so.data.energy = self.kraft * (1 - .90 * sturm)
            u = max(sturm, kalt)
            self.so.data.color = [a + (b - a) * u for a, b in zip(self.farbe, (.62, .74, 1.0))]


# ---------- Tornado ----------
def _trichterstoff(hell, dunkel, dichte, streif, rand=.55):
    m = bpy.data.materials.new("trichter")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = N.Knoten(m.node_tree)
    a = k("Attribute", attribute_name="ruhe").outputs["Vector"]
    z = k("SeparateXYZ", {0: a}).outputs[2]
    dr, si = k("Value"), k("Value")
    dr.name, si.name = "drehung", "sicht"
    si.outputs[0].default_value = 1
    w = k.rechne("ADD", dr.outputs[0], k.rechne("MULTIPLY", z, -5.5))
    ro = k("SeparateXYZ", {0: k("VectorRotate", {"Vector": a, "Angle": w}, rotation_type="Z_AXIS").outputs[0]})
    p = k("CombineXYZ", {0: k.rechne("MULTIPLY", ro.outputs[0], 1.1), 1: k.rechne("MULTIPLY", ro.outputs[1], 1.1), 2: k.rechne("MULTIPLY", z, streif)}).outputs[0]
    n = k("TexNoise", {"Vector": p, "Scale": 1.7, "Detail": 7.0, "Roughness": .62, "Distortion": .4}).outputs[0]
    f = k("LayerWeight", {0: .5}).outputs["Facing"]
    al = k.rampe(n, [(.34, (.02,) * 3), (.52, (.70,) * 3), (.68, (1, 1, 1))], "EASE")
    al = k.rechne("MULTIPLY", k.rechne("MULTIPLY", al, k.rechne("POWER", k.rechne("SUBTRACT", 1.0, f), rand)), dichte, klemm=True)
    al = k.rechne("MULTIPLY", al, k.rechne("MULTIPLY", k.rechne("SUBTRACT", .98, k.rechne("FRACT", z)), 3.4, klemm=True))      # oben geht er in die Wolken über
    al = k.rechne("MULTIPLY", al, si.outputs[0], klemm=True)
    c = k.rampe(k.rechne("ADD", n, k.rechne("MULTIPLY", z, .10)), [(.32, N.hexf(dunkel)), (.66, N.hexf(hell))])
    b = k("BsdfPrincipled", {"Base Color": c, "Roughness": 1.0, "Emission Color": c, "Emission Strength": .16})
    k.l.new(k("MixShader", {0: al, 1: k("BsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    return m


class Tornado:
    """Wirbelnder Trichter von ort bis hoch, oben weit, unten schmal. stell(t, tief 0..1): wie weit er schon herunter reicht."""

    def __init__(self, ort=(0, 14, 0), hoch=16, oben=7.5, unten=.75, hell="#b0a8cc", dunkel="#2c2650", ringe=44, s=56, staub=16, saat=3):
        self.ort, self.hoch, self.ob, self.un, self.n, self.s = V(ort), hoch, oben, unten, ringe, s
        self.o = []
        for j, (br, di, str_, ra) in enumerate(((1.0, 1.0, 3.2, .8), (.80, 1.4, 4.2, .55), (1.28, .55, 2.4, 1.6))):
            ps = [(0, 0, 0)] * ((ringe + 1) * s)
            fs = [(i * s + q, i * s + (q + 1) % s, (i + 1) * s + (q + 1) % s, (i + 1) * s + q) for i in range(ringe) for q in range(s)]
            o = ding(N.netz(ps, fs), _trichterstoff(hell, dunkel, di, str_, ra), name="tornado")
            at = o.data.attributes.new("ruhe", "FLOAT_VECTOR", "POINT")
            at.data.foreach_set("vector", [x for i in range(ringe + 1) for q in range(s) for x in (math.cos(q * 2 * math.pi / s), math.sin(q * 2 * math.pi / s), .999 * i / ringe + j * 3)])
            self.o.append((o, br, 1 + .22 * j))
        z = N.zufall(saat)
        self.st = [(ding(kugel(1, 18, lambda p, i=i: p * (1 + .3 * N.rausch(p + V((i * 1.7, 0, 0)), 1.5))), W.rauch(("#a898b8", "#7d6f98", "#c8b4b8")[i % 3], .42, 1.2, .12)), z.random() * 6.28, z.uniform(.7, 1.5), z.uniform(.6, 1.3)) for i in range(staub)]
        self.kr = Z.Schwarm(150, stoff("#5a4a4a", rau=1), kugel(1, 5), saat)
        self.kw = self.kr.r.random((150, 4))

    def achse(self, u, t):
        """Mitte des Trichters in Höhe u (0..1)"""
        return self.ort + V((math.sin(t * 1.3 + u * 3.2) * .10 * self.hoch * (1 - u) * (.35 + u), math.cos(t * 1.0 + u * 2.6) * .05 * self.hoch * (1 - u) * (.35 + u), self.hoch * u))

    def breit(self, u):
        return self.un + (self.ob - self.un) * (.22 * u + .78 * u ** 3.0)

    def stell(self, t, tief=1.0, sicht=1.0, tempo=5.0):
        for o, br, v in self.o:
            o.hide_render = sicht <= .01 or tief <= .01
            ps = []
            for i in range(self.n + 1):
                u = 1 - tief * (1 - i / self.n)
                m = self.achse(u, t)
                r = self.breit(u) * br * (1 if tief > .98 else min(1, (i / self.n * 5 + .04)))
                for q in range(self.s):
                    w = q * 2 * math.pi / self.s
                    b = r * (1 + .07 * math.sin(3 * w + 9 * u - 7 * t) + .04 * math.sin(5 * w - 6 * t + 14 * u))
                    ps += [m.x + b * math.cos(w), m.y + b * math.sin(w), m.z]
            o.data.vertices.foreach_set("co", ps)
            o.data.update()
            k = o.active_material.node_tree.nodes
            k["drehung"].outputs[0].default_value = -t * tempo * v
            k["sicht"].outputs[0].default_value = sicht
        a = max(0, (tief - .85) / .15) * sicht
        fu = self.achse(0, t)
        for o, w, r, g in self.st:
            o.hide_render = a <= .02
            q = w + t * 3.2 / r
            o.location = fu + V((math.cos(q) * r * self.un * 2.3, math.sin(q) * r * self.un * 2.3, .35 * g * self.un))
            o.scale = (self.un * g * (.55 + .5 * a) * 1.15,) * 3
            o.active_material.node_tree.nodes["sicht"].outputs[0].default_value = a
        p, gr = [], []
        for a_, b_, c_, d_ in self.kw:
            u = (b_ + t * .25 * (0.5 + c_)) % 1.0
            m = self.achse(u, t)
            r = self.breit(u) * (1.05 + .7 * d_) + .3
            q = a_ * 6.28 + t * (5.5 - 2.5 * u)
            p.append((m.x + r * math.cos(q), m.y + r * math.sin(q), m.z))
            gr.append(.05 * (1 + 2 * d_) * a * self.hoch / 16)
        self.kr.stell(p, gr)

    def bahn(self, t, u, phase, weit=1.0, tempo=1.6, wippen=.03):
        """Platz für etwas, das um den Trichter kreist: Höhe u, Startwinkel phase (Grad)."""
        u = u + wippen * math.sin(t * 1.7 + phase)
        m = self.achse(u, t)
        r = (self.breit(u) + 1.0) * weit
        q = R(phase) + t * tempo
        return m + V((math.cos(q) * r, math.sin(q) * r, 0)), math.degrees(q)


# ---------- Blitz ----------
class Blitz:
    """Gezackter Blitz mit Ästen von a nach b, dazu ein Licht am Boden."""

    def __init__(self, a, b, dick=.07, saat=1, farbe="#cfe6ff", licht=6000, aeste=4):
        z = N.zufall(saat)
        A, B_ = V(a), V(b)
        L = (B_ - A).length
        def zack(p, q, n, g):
            return [p.lerp(q, i / n) + (V((z.uniform(-1, 1), z.uniform(-.4, .4), z.uniform(-.3, .3))) * g if 0 < i < n else V()) for i in range(n + 1)]
        P = zack(A, B_, 11, L * .055)
        t = [self._strang(P, dick)]
        for i in range(aeste):
            j = z.randrange(2, 9)
            e = P[j] + V((z.choice((-1, 1)) * z.uniform(.12, .26), z.uniform(-.05, .05), -z.uniform(.14, .26))) * L
            t.append(self._strang(zack(P[j], e, 5, L * .035), dick * .5))
        self.o = N.zusammen([ding(m, licht_stoff("#f4faff", 26, "blitz")) for m in t], "blitz")
        h = [ding(self._strang(P, dick * 5), W.gluehen(farbe, 5, .55, 2.2, "blitzhof"))]
        self.h = h[0]
        self.l = N.punktlicht(B_ + (A - B_) * .12 + V((0, -.4, 0)), farbe, licht, .5)
        self.kraft = licht

    @staticmethod
    def _strang(P, d):
        ps, fs = [], []
        for p in P:
            ps += [p + V((d * math.cos(w), d * math.sin(w), 0)) for w in (0, 1.57, 3.14, 4.71)]
        for i in range(len(P) - 1):
            fs += [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for q in range(4)]
        return N.netz(ps, fs)

    def stell(self, t, ab):
        h = blitzen(t, (ab,))
        an = h > .12
        self.o.hide_render = self.h.hide_render = not an
        self.l.data.energy = self.kraft * h
        return h


def blitzen(t, wann, stark=1.0):
    """Helligkeit 0..1: zweimal kurz zucken, dann ausklingen"""
    s = 0
    for a in wann:
        x = t - a
        if 0 <= x < .5:
            s = max(s, 1 if x < .07 else .15 if x < .11 else .85 if x < .17 else .5 * math.exp(-9 * (x - .17)))
    return s * stark


# ---------- Regenbogen ----------
def regenbogen(ort=(0, 60, -4), r=34, breit=5.5, kraft=1.5, umgekehrt=False, n=90):
    """Bogen in der Ebene quer zur Blickrichtung. stell(auf 0..1, sicht): wächst von links nach rechts."""
    ps, fs, at = [], [], []
    for i in range(n + 1):
        w = math.pi * (1 - i / n)
        for j in (0, 1):
            q = r + breit * j
            ps.append((q * math.cos(w), 0, q * math.sin(w)))
            at += [1 - j if umgekehrt else j, i / n, 0]
    fs = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
    m = bpy.data.materials.new("regenbogen")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = N.Knoten(m.node_tree)
    s = k("SeparateXYZ", {0: k("Attribute", attribute_name="ruhe").outputs["Vector"]})
    f = k.rampe(s.outputs[0], [(.06, N.hexf("#8a4dff")), (.22, N.hexf("#3a7bff")), (.38, N.hexf("#2fd0d8")), (.52, N.hexf("#58e070")), (.68, N.hexf("#ffe14a")), (.82, N.hexf("#ff9a3a")), (.95, N.hexf("#ff4a5a"))])
    a = k.rampe(s.outputs[0], [(0, (0, 0, 0)), (.14, (1, 1, 1)), (.86, (1, 1, 1)), (1, (0, 0, 0))], "EASE")
    au, si = k("Value"), k("Value")
    au.name, si.name = "auf", "sicht"
    au.outputs[0].default_value = si.outputs[0].default_value = 1
    zu = k.rechne("MULTIPLY", k.rechne("SUBTRACT", k.rechne("MULTIPLY", au.outputs[0], 1.08), s.outputs[1]), 14.0, klemm=True)
    al = k.rechne("MULTIPLY", k.rechne("MULTIPLY", a, zu), k.rechne("MULTIPLY", si.outputs[0], .72), klemm=True)
    e = k("Emission", {0: f, 1: kraft})
    k.l.new(k("MixShader", {0: al, 1: k("BsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    o = ding(N.netz(ps, fs, False), m, None, ort)
    o.data.attributes.new("ruhe", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", at)

    def f_(auf, sicht=1.0):
        o.hide_render = auf <= 0 or sicht <= 0
        au.outputs[0].default_value, si.outputs[0].default_value = auf, sicht
    return f_


# ---------- Schnee ----------
def einschneien(ohne=()):
    """Alle Stoffe der Szene bekommen Schnee auf den Flächen, die nach oben zeigen. stell(menge 0..1). Erst aufrufen, wenn die Szene steht."""
    w = []
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.split(".")[0] in ohne:
            continue
        b = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
        if not b:
            continue
        k = N.Knoten(m.node_tree)
        v = k("Value")
        v.outputs[0].default_value = 0
        g = k("NewGeometry")
        n = k("TexNoise", {"Vector": g.outputs["Position"], "Scale": 3.2, "Detail": 4.0, "Roughness": .6}).outputs[0]
        nz = k("SeparateXYZ", {0: g.outputs["True Normal"]}).outputs[2]
        nz = k("SeparateXYZ", {0: g.outputs["Normal"]}).outputs[2]
        a = k.rechne("MULTIPLY", k.rechne("SUBTRACT", k.rechne("ADD", nz, k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .5), 1.0)), k.rechne("SUBTRACT", 1.75, k.rechne("MULTIPLY", v.outputs[0], 1.42))), 7.0, klemm=True)
        reif = k.rechne("ADD", a, k.rechne("MULTIPLY", v.outputs[0], .16), klemm=True)
        for name, neu in (("Base Color", (.90, .95, 1.0, 1)), ("Roughness", .7), ("Metallic", 0.0), ("Coat Weight", 0.0)):
            e = b.inputs[name]
            if name == "Base Color":
                alt = e.links[0].from_socket if e.links else tuple(e.default_value)
                k.l.new(k("Mix", {0: reif, 6: alt, 7: neu}, data_type="RGBA").outputs[2], e)
            else:
                alt = e.links[0].from_socket if e.links else e.default_value
                k.l.new(k.rechne("ADD", k.rechne("MULTIPLY", alt, k.rechne("SUBTRACT", 1.0, a)), k.rechne("MULTIPLY", a, neu)), e)
        w.append(v)

    def f(menge):
        for v in w:
            v.outputs[0].default_value = menge
    return f


def eiszapfen(linie, n=9, lang=(.12, .40), dick=.07, saat=1, eltern=None, st=None):
    """Zapfen entlang einer Linie (Punkte a, b), hängen nach unten."""
    z = N.zufall(saat)
    a, b = V(linie[0]), V(linie[1])
    st = st or Z.eisstoff(risse=0, leucht=.35)
    t = []
    for i in range(n):
        l = z.uniform(*lang)
        p = a.lerp(b, (i + .5 + z.uniform(-.3, .3)) / n)
        t.append(ding(straehne([p + V((0, 0, .02)), p - V((0, 0, l * .5)), p - V((z.uniform(-.01, .01), 0, l))], dick * z.uniform(.7, 1.2), dick, oben=(0, 1, 0), rillen=0, tief=0, spitz=.05, anfang=1, voll=.05, n=8, s=8), st, eltern))
    return N.zusammen(t, "zapfen")


# ---------- Wolken ----------
def wolke(n=9, farbe="#4a4668", b=1.6, h=.7, saat=2, dichte=.95, leucht=.10, gross=.62):
    """Bauschige Wolke aus weichen Kugeln, Mitte bei 0. Gibt die Halterung zurück."""
    e = leer("wolke")
    z = N.zufall(saat)
    m = W.rauch(farbe, dichte * 1.7, .55, leucht)
    for i in range(n):
        x = (i + .5) / n * 2 - 1
        g = gross * (1 - .45 * abs(x)) * z.uniform(.8, 1.2)
        ding(kugel(g, 24, lambda p, i=i: p * (1 + .34 * N.rausch(p / gross + V((i * 2.1, saat, 0)), 1.5))), m, e, (x * b, z.uniform(-.25, .25) * b * .5, z.uniform(-.2, .6) * h * (1 - abs(x))))
    return e
