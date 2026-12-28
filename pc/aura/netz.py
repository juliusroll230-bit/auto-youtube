"""Netze, Stoffe und Himmel für den Helden-Look: runde Klötze, dicke Haarsträhnen, Dunst, Abendhimmel. Alles selbst erzeugt."""
import math
import random

import bpy  # bpy zuerst, sonst fehlt bmesh
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

V = Vector


def leer(name="e", eltern=None, ort=(0, 0, 0), dreh=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.parent = ort, eltern
    o.rotation_euler = [math.radians(w) for w in dreh]
    return o


def ding(netz, stoff=None, eltern=None, ort=(0, 0, 0), dreh=(0, 0, 0), name="d"):
    o = bpy.data.objects.new(name, netz)
    bpy.context.scene.collection.objects.link(o)
    if stoff:
        netz.materials.clear()
        netz.materials.append(stoff)
    o.location, o.parent = ort, eltern
    o.rotation_euler = [math.radians(w) for w in dreh]
    return o


def netz(punkte, flaechen, glatt=True, name="n"):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(p) for p in punkte], [], flaechen)
    m.update()
    if glatt:
        m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    return m


def klotz(b, t, h, rund=0.3, form=None, arc=4, flach=5):
    """Runder Klotz (Breite x, Tiefe y, Höhe z). rund: Anteil der kleinsten Kante. form(p) verformt jeden Punkt."""
    H = V((b / 2, t / 2, h / 2))
    r = min(H) * 2 * rund * 0.999
    achsen = []
    for i in range(3):
        k = H[i] - r
        a = [-k - r * math.sin(math.pi / 2 * (1 - j / arc)) for j in range(arc)]
        m = [-k + 2 * k * j / flach for j in range(flach + 1)] if k > 1e-4 else [0.0]
        achsen.append(a + m + [-x for x in reversed(a)])
    ps, idx, fs = [], {}, []

    def punkt(p):
        key = tuple(round(x, 6) for x in p)
        if key not in idx:
            q = V([max(-(H[i] - r), min(H[i] - r, p[i])) for i in range(3)])
            d = V(p) - q
            o = q + d.normalized() * r if d.length > 1e-7 else V(p)
            idx[key] = len(ps)
            ps.append(form(o) if form else o)
        return idx[key]
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        for sg in (-1, 1):
            for i in range(len(achsen[u]) - 1):
                for j in range(len(achsen[w]) - 1):
                    q = []
                    for a, c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = [0, 0, 0]
                        p[ax], p[u], p[w] = sg * H[ax], achsen[u][a], achsen[w][c]
                        q.append(punkt(p))
                    fs.append(q if sg > 0 else q[::-1])
    return netz(ps, fs)


def kugel(r=1.0, s=32, form=None):
    ps, fs = [], []
    n = s // 2
    for i in range(n + 1):
        for j in range(s):
            a, c = math.pi * i / n, 2 * math.pi * j / s
            p = V((r * math.sin(a) * math.cos(c), r * math.sin(a) * math.sin(c), r * math.cos(a)))
            ps.append(form(p) if form else p)
    for i in range(n):
        for j in range(s):
            fs.append((i * s + j, (i + 1) * s + j, (i + 1) * s + (j + 1) % s, i * s + (j + 1) % s))
    return netz(ps, fs)


def kappe(r, winkel, s=32, ringe=10):
    """Kugelkappe um die Achse -Y, winkel in Grad (90 = halbe Kugel)."""
    ps, fs = [V((0, -r, 0))], []
    for i in range(1, ringe + 1):
        a = math.radians(winkel) * i / ringe
        for j in range(s):
            c = 2 * math.pi * j / s
            ps.append(V((r * math.sin(a) * math.cos(c), -r * math.cos(a), r * math.sin(a) * math.sin(c))))
    for j in range(s):
        fs.append((0, 1 + j, 1 + (j + 1) % s))
    for i in range(ringe - 1):
        for j in range(s):
            a, b = 1 + i * s + j, 1 + i * s + (j + 1) % s
            fs.append((a, a + s, b + s, b))
    return netz(ps, fs)


def rohr(r1, r2, h, s=28, zu=True, form=None, ringe=1):
    ps, fs = [], []
    for i in range(ringe + 1):
        u = i / ringe
        for j in range(s):
            c = 2 * math.pi * j / s
            p = V(((r1 + (r2 - r1) * u) * math.cos(c), (r1 + (r2 - r1) * u) * math.sin(c), h * u))
            ps.append(form(p, u, c) if form else p)
    for i in range(ringe):
        for j in range(s):
            fs.append((i * s + j, i * s + (j + 1) % s, (i + 1) * s + (j + 1) % s, (i + 1) * s + j))
    m = netz(ps, fs)
    if zu:
        bm = bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
        for f in bm.faces:
            f.smooth = len(f.verts) == 4
        bm.to_mesh(m)
        bm.free()
    return m


def catmull(pts, n):
    P = [V(p) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    k = len(P) - 3
    aus = []
    for i in range(n + 1):
        x = min(k - 1e-6, i / n * k)
        j, t = int(x), x - int(x)
        a, b, c, d = P[j:j + 4]
        aus.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return aus


def straehne(pts, breit, dick, oben=(0, 0, 1), rillen=4, tief=0.13, spitz=0.08, anfang=0.55, n=26, s=22, voll=0.35):
    """Dicke Haarsträhne entlang der Punkte: Ellipse mit Rillen, läuft spitz zu."""
    P = catmull(pts, n)
    ps, fs = [], []
    up = V(oben)
    for i, p in enumerate(P):
        u = i / n
        t = (P[min(n, i + 1)] - P[max(0, i - 1)]).normalized()
        side = t.cross(up)
        side = side.normalized() if side.length > 1e-4 else V((1, 0, 0))
        nor = side.cross(t).normalized()
        up = nor * 0.7 + up * 0.3
        f = anfang + (1 - anfang) * math.sin(min(1, u / voll) * math.pi / 2) if u < voll else spitz + (1 - spitz) * max(0, 1 - ((u - voll) / (1 - voll)) ** 2.1) ** 0.72
        for j in range(s):
            c = 2 * math.pi * j / s
            g = 1 - tief * (0.5 + 0.5 * math.cos(rillen * 2 * c)) * min(1, 3 * u + .3)
            ps.append(p + side * (breit / 2 * f * g * math.cos(c)) + nor * (dick / 2 * f * g * math.sin(c)))
    for i in range(n):
        for j in range(s):
            fs.append((i * s + j, i * s + (j + 1) % s, (i + 1) * s + (j + 1) % s, (i + 1) * s + j))
    fs.append(tuple(range(s))[::-1])
    fs.append(tuple(n * s + j for j in range(s)))
    return netz(ps, fs)


def zusammen(objekte, name="z"):
    """Mehrere Objekte mit gleichem Eltern-Objekt zu einem verbinden (schneller)."""
    bm = bmesh.new()
    stoffe = []
    for o in objekte:
        vor = len(bm.faces)
        m = o.data.copy()
        m.transform(o.matrix_basis)
        bm.from_mesh(m)
        bm.faces.ensure_lookup_table()
        st = o.data.materials[0]
        if st not in stoffe:
            stoffe.append(st)
        for f in bm.faces[vor:]:
            f.material_index = stoffe.index(st)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    for st in stoffe:
        m.materials.append(st)
    e = objekte[0].parent
    for o in objekte:
        bpy.data.objects.remove(o)
    z = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(z)
    z.parent = e
    return z


# ---------- Stoffe ----------
def hexf(h):
    h = h.lstrip("#")
    return tuple(((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))


class Knoten:
    def __init__(self, baum):
        self.b, self.n, self.l = baum, baum.nodes, baum.links

    def __call__(self, art, _e=None, **w):
        k = self.n.new("ShaderNode" + art)
        for a, v in w.items():
            setattr(k, a, v)
        for a, v in (_e or {}).items():
            ein = k.inputs[a]
            if isinstance(v, bpy.types.NodeSocket):
                self.l.new(v, ein)
            else:
                ein.default_value = v
        return k

    def rechne(self, op, a, b=0.0, c=0.0, klemm=False):
        k = self.n.new("ShaderNodeMath")
        k.operation, k.use_clamp = op, klemm
        for i, v in enumerate((a, b, c)):
            if isinstance(v, bpy.types.NodeSocket):
                self.l.new(v, k.inputs[i])
            else:
                k.inputs[i].default_value = v
        return k.outputs[0]

    def rampe(self, fac, stufen, glatt="LINEAR"):
        k = self.n.new("ShaderNodeValToRGB")
        self.l.new(fac, k.inputs[0])
        k.color_ramp.interpolation = glatt
        e = k.color_ramp.elements
        while len(e) < len(stufen):
            e.new(0.5)
        for x, (p, f) in zip(e, stufen):
            x.position = p
            x.color = (*f, 1) if len(f) == 3 else f
        return k.outputs[0]


def dunst():
    """Gemeinsamer Dunst: je weiter weg, desto mehr Himmelsfarbe. Werte je Einstellung über dunst_setzen."""
    g = bpy.data.node_groups.get("Dunst")
    if g:
        return g
    g = bpy.data.node_groups.new("Dunst", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    k = Knoten(g)
    ein, aus = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    w = k("Value")
    w.name = "weite"
    w.outputs[0].default_value = 90
    m = k("Value")
    m.name = "max"
    m.outputs[0].default_value = 0.8
    d = k("CameraData").outputs["View Distance"]
    f = k.rechne("MULTIPLY", k.rechne("SUBTRACT", 1.0, k.rechne("EXPONENT", k.rechne("MULTIPLY", k.rechne("DIVIDE", d, w.outputs[0]), -1.0))), m.outputs[0])
    lp = k("LightPath")
    f = k.rechne("MULTIPLY", f, lp.outputs["Is Camera Ray"])
    e = k("Emission")
    e.name = "farbe"
    e.inputs[0].default_value = (*hexf("#c9708f"), 1)
    mix = k("MixShader", {0: f, 1: ein.outputs[0], 2: e.outputs[0]})
    g.links.new(mix.outputs[0], aus.inputs[0])
    return g


def dunst_setzen(weite, farbe, hoechst=0.8, kraft=1.0):
    g = dunst()
    g.nodes["weite"].outputs[0].default_value = weite
    g.nodes["max"].outputs[0].default_value = hoechst
    g.nodes["farbe"].inputs[0].default_value = (*hexf(farbe), 1)
    g.nodes["farbe"].inputs[1].default_value = kraft


_stoffe = {}


def stoff(farbe, art="glatt", rau=0.55, fleck=0.12, haut=0.0, metall=0.0, glanz=0.0, leucht=0.0, zweite=None, stark=1.0, name=None):
    """art: glatt, strick, tuch, leder, haar, holz, stein, putz, pflaster, dach, streifen, gras, fels, karo"""
    key = (farbe, art, rau, fleck, haut, metall, glanz, leucht, zweite, stark, name)
    if key in _stoffe:
        try:
            _stoffe[key].name
            return _stoffe[key]
        except ReferenceError:
            pass
    m = bpy.data.materials.new(name or art)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = Knoten(m.node_tree)
    f = hexf(farbe)
    ko = k("TexCoord").outputs["Object"]
    b = k("BsdfPrincipled", {"Roughness": rau, "Metallic": metall})
    b.inputs["Coat Weight"].default_value = glanz
    if haut:
        b.inputs["Subsurface Weight"].default_value = haut
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.05
    n1 = k("TexNoise", {"Vector": ko, "Scale": 5.0, "Detail": 3.0}).outputs[0]
    dunkel, hell = tuple(x * (1 - 1.6 * fleck) for x in f), tuple(min(1, x * (1 + 1.2 * fleck)) for x in f)
    col = k.rampe(n1, [(0.3, dunkel), (0.7, hell)])
    hoehe = None
    staerke, abst = 0.25 * stark, 0.02
    if art == "strick":                                  # Zopfmuster: Rippen mal Maschen
        x = k("SeparateXYZ", {0: ko})
        r = k.rechne("ABSOLUTE", k.rechne("SINE", k.rechne("MULTIPLY", x.outputs[0], 52.0)))
        ma = k.rechne("SINE", k.rechne("ADD", k.rechne("MULTIPLY", x.outputs[2], 120.0), k.rechne("MULTIPLY", r, 2.6)))
        hoehe = k.rechne("MULTIPLY", r, k.rechne("ADD", 1.0, k.rechne("MULTIPLY", ma, 0.35)))
        staerke, abst = 0.8 * stark, 0.02
        col = k("Mix", {0: k.rechne("MULTIPLY", hoehe, 0.8), 6: (*[c * 0.45 for c in f], 1), 7: (*hell, 1)}, data_type="RGBA").outputs[2]
    elif art == "tuch":
        a = k("TexNoise", {"Vector": ko, "Scale": 140.0, "Detail": 2.0}).outputs[0]
        c = k("TexNoise", {"Vector": ko, "Scale": 7.0, "Detail": 4.0, "Distortion": 0.6}).outputs[0]
        hoehe = k.rechne("ADD", k.rechne("MULTIPLY", a, 0.35), k.rechne("MULTIPLY", c, 1.0))
        staerke, abst = 0.45 * stark, 0.03
    elif art == "leder":
        hoehe = k("TexVoronoi", {"Vector": ko, "Scale": 60.0}, feature="DISTANCE_TO_EDGE").outputs[0]
        staerke, abst = 0.3 * stark, 0.01
    elif art == "haar":
        mp = k("Mapping", {"Vector": ko, "Scale": (60, 60, 9)})
        hoehe = k("TexNoise", {"Vector": mp.outputs[0], "Scale": 1.0, "Detail": 2.0}).outputs[0]
        staerke, abst = 0.35 * stark, 0.02
    elif art == "holz":
        mp = k("Mapping", {"Vector": ko, "Scale": (14, 14, 1.2)})
        hoehe = k("TexNoise", {"Vector": mp.outputs[0], "Scale": 2.0, "Detail": 5.0, "Distortion": 1.2}).outputs[0]
        col = k.rampe(hoehe, [(0.25, tuple(x * 0.45 for x in f)), (0.55, f), (0.8, hell)])
        staerke, abst = 0.5 * stark, 0.03
    elif art in ("stein", "putz", "fels"):
        gr = {"stein": 9.0, "putz": 22.0, "fels": 2.2}[art]
        hoehe = k("TexNoise", {"Vector": ko, "Scale": gr, "Detail": 7.0, "Roughness": 0.62}).outputs[0]
        col = k.rampe(hoehe, [(0.28, tuple(x * (0.55 if art != "putz" else 0.86) for x in f)), (0.72, hell)])
        staerke, abst = (0.6 if art != "putz" else 0.3) * stark, 0.05
    elif art == "pflaster":
        vo = k("TexVoronoi", {"Vector": ko, "Scale": 3.4, "Randomness": 0.55}, feature="DISTANCE_TO_EDGE").outputs[0]
        vc = k("TexVoronoi", {"Vector": ko, "Scale": 3.4, "Randomness": 0.55}).outputs["Color"]
        hoehe = k.rampe(vo, [(0.0, (0, 0, 0)), (0.10, (0.8,) * 3), (0.35, (1, 1, 1))])
        hue = k("SeparateColor", {0: vc}).outputs[0]
        co = k.rampe(hue, [(0.0, tuple(x * 0.7 for x in f)), (1.0, tuple(min(1, x * 1.35) for x in f))])
        col = k("Mix", {0: hoehe, 6: (*[x * 0.25 for x in f], 1), 7: co}, data_type="RGBA").outputs[2]
        staerke, abst = 0.9 * stark, 0.06
    elif art == "dach":                                   # Reihen sind echte Stufen, hier nur die Ziegel-Bögen
        x = k("SeparateXYZ", {0: ko})
        u = k.rechne("FRACT", k.rechne("ADD", k.rechne("MULTIPLY", x.outputs[0], 2.6), k.rechne("MULTIPLY", k.rechne("FLOOR", k.rechne("MULTIPLY", x.outputs[2], 3.1)), 0.5)))
        hoehe = k.rechne("POWER", k.rechne("SINE", k.rechne("MULTIPLY", u, math.pi)), 0.5)
        zell = k("TexWhiteNoise", {"Vector": k("CombineXYZ", {0: k.rechne("FLOOR", k.rechne("MULTIPLY", x.outputs[0], 2.6)), 1: k.rechne("FLOOR", k.rechne("MULTIPLY", x.outputs[2], 3.1))}).outputs[0]}).outputs[0]
        ton = k.rampe(zell, [(0.0, tuple(c * 0.72 for c in f)), (1.0, tuple(min(1, c * 1.25) for c in f))])
        col = k("Mix", {0: hoehe, 6: (*[c * 0.28 for c in f], 1), 7: ton}, data_type="RGBA").outputs[2]
        staerke, abst = 1.0 * stark, 0.10
    elif art in ("streifen", "karo"):
        x = k("SeparateXYZ", {0: ko})
        w1 = k.rechne("GREATER_THAN", k.rechne("SINE", k.rechne("MULTIPLY", x.outputs[2], 34.0 * stark)), 0.0)
        col = k("Mix", {0: w1, 6: (*hexf(zweite), 1), 7: (*f, 1)}, data_type="RGBA").outputs[2]
        hoehe = k("TexNoise", {"Vector": ko, "Scale": 120.0}).outputs[0]
        staerke = 0.2
    elif art == "gras":
        a = k("TexNoise", {"Vector": ko, "Scale": 0.35, "Detail": 6.0}).outputs[0]
        hoehe = k("TexNoise", {"Vector": ko, "Scale": 14.0, "Detail": 4.0}).outputs[0]
        col = k.rampe(k.rechne("ADD", k.rechne("MULTIPLY", a, 0.7), k.rechne("MULTIPLY", hoehe, 0.3)), [(0.3, dunkel), (0.55, f), (0.75, hexf(zweite) if zweite else hell)])
        staerke, abst = 0.8, 0.12
    k.l.new(col, b.inputs["Base Color"])
    if hoehe is not None:
        bu = k("Bump", {"Strength": min(1, staerke), "Distance": abst, "Height": hoehe})
        k.l.new(bu.outputs[0], b.inputs["Normal"])
    if leucht:
        b.inputs["Emission Color"].default_value = (*f, 1)
        b.inputs["Emission Strength"].default_value = leucht
    g = k("Group")
    g.node_tree = dunst()
    k.l.new(b.outputs[0], g.inputs[0])
    aus = k("OutputMaterial")
    k.l.new(g.outputs[0], aus.inputs[0])
    _stoffe[key] = m
    return m


def licht_stoff(farbe, kraft, name="licht", dunstig=False):
    key = (farbe, kraft, name)
    if key in _stoffe:
        try:
            _stoffe[key].name
            return _stoffe[key]
        except ReferenceError:
            pass
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = Knoten(m.node_tree)
    e = k("Emission", {0: (*hexf(farbe), 1), 1: kraft})
    k.l.new(e.outputs[0], k("OutputMaterial").inputs[0])
    _stoffe[key] = m
    return m


def sterne_knoten(k, d, zellen, radius, anteil):
    """Runde Sterne mit weichem Rand: nur ein Teil der Zellen traegt einen, jeder verschieden hell."""
    v = k("TexVoronoi", {"Vector": d, "Scale": float(zellen)})
    f = k("SeparateColor", {0: v.outputs["Color"]})
    rund = k.rechne("POWER", k.rechne("SUBTRACT", 1.0, k.rechne("DIVIDE", v.outputs["Distance"], radius), klemm=True), 1.4)
    an = k.rechne("LESS_THAN", f.outputs[0], anteil)
    return k.rechne("MULTIPLY", k.rechne("MULTIPLY", rund, an), k.rechne("ADD", .35, k.rechne("MULTIPLY", f.outputs[1], 1.6)))


def himmel(sonne=(-0.25, 1.0, 0.10), wolken=1.0, stufe=0.0, kraft=1.0, sterne=1.0, zenit="#1c1a4a", mitte="#6b3f86", rand="#e5789a", glut="#ffb070", wolkenlicht="#ff9fae", wolkendunkel="#5a3a72", loch=None, umgebung=1.6, riss=False, rissfarbe="#5ff5e6"):
    """Abendhimmel als Welt: Verlauf, Sterne, rosa Wolken, Glut um die Sonne. stufe: Zeit für ziehende Wolken."""
    w = bpy.data.worlds.new("Himmel")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    k = Knoten(w.node_tree)
    d = k("TexCoord").outputs["Generated"]
    s = k("SeparateXYZ", {0: d})
    z = s.outputs[2]
    zz = k.rechne("MAXIMUM", z, 0.0)
    grund = k.rampe(k.rechne("POWER", zz, 0.62), [(0.0, hexf(rand)), (0.30, hexf(rand)), (0.60, hexf(mitte)), (0.95, hexf(zenit))], "EASE")
    so = V(sonne).normalized()
    dot = k("VectorMath", {0: d, 1: so}, operation="DOT_PRODUCT").outputs["Value"]
    gl = k.rechne("POWER", k.rechne("MAXIMUM", dot, 0.0), 14.0)
    gl2 = k.rechne("POWER", k.rechne("MAXIMUM", dot, 0.0), 900.0)
    c1 = k("Mix", {0: k.rechne("MULTIPLY", gl, 0.85), 6: grund, 7: (*hexf(glut), 1)}, data_type="RGBA").outputs[2]
    # Sterne: wenige, weich, verschieden hell
    st = k.rechne("MULTIPLY", sterne_knoten(k, d, 95.0, .085, .16), k.rechne("MULTIPLY", k.rechne("POWER", zz, 1.5), 3.4 * sterne))
    c2 = k("Mix", {0: 1.0, 6: c1, 7: k("CombineColor", {0: st, 1: st, 2: st}).outputs[0]}, data_type="RGBA", blend_type="ADD").outputs[2]
    # Wolken auf einer Ebene über uns
    nen = k.rechne("ADD", zz, 0.16)
    zeit = k("Value")
    zeit.name = "zeit"
    zeit.outputs[0].default_value = stufe
    px = k.rechne("ADD", k.rechne("DIVIDE", s.outputs[0], nen), zeit.outputs[0])
    py = k.rechne("DIVIDE", s.outputs[1], nen)
    pos = k("CombineXYZ", {0: px, 1: py, 2: k.rechne("MULTIPLY", zeit.outputs[0], 0.6)}).outputs[0]
    n = k("TexNoise", {"Vector": pos, "Scale": 1.15, "Detail": 9.0, "Roughness": 0.56, "Distortion": 0.25}).outputs[0]
    pos2 = k("VectorMath", {0: pos, 1: (so.x * 0.22, so.y * 0.22, 0)}, operation="ADD").outputs[0]
    n2 = k("TexNoise", {"Vector": pos2, "Scale": 1.15, "Detail": 9.0, "Roughness": 0.56, "Distortion": 0.25}).outputs[0]
    dicht = k.rampe(n, [(0.47, (0, 0, 0)), (0.60, (1, 1, 1))], "EASE")
    hell = k.rechne("ADD", 0.45, k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, n2), 5.0), klemm=True)
    wf = k("Mix", {0: hell, 6: (*hexf(wolkendunkel), 1), 7: (*hexf(wolkenlicht), 1)}, data_type="RGBA").outputs[2]
    wf = k("Mix", {0: k.rechne("MULTIPLY", gl, 0.7), 6: wf, 7: (*hexf("#ffc090"), 1)}, data_type="RGBA").outputs[2]
    fw = k.rechne("MULTIPLY", dicht, wolken * 0.92)
    if loch:                                               # freigepustetes Loch in den Wolken
        lo = V(loch).normalized()
        dl = k("VectorMath", {0: d, 1: lo}, operation="DOT_PRODUCT").outputs["Value"]
        lr = k("Value")
        lr.name = "loch"
        lr.outputs[0].default_value = 1.01
        fw = k.rechne("MULTIPLY", fw, k.rechne("MULTIPLY", k.rechne("SUBTRACT", lr.outputs[0], dl), 26.0, klemm=True))
    if riss:                                               # Wolken reissen laengs der Ebene x = 0 auf, dahinter tiefe Nacht mit Sternen
        rw = k("Value")
        rw.name = "riss"
        rw.outputs[0].default_value = -.3
        rp = k("CombineXYZ", {0: k.rechne("MULTIPLY", px, 1.4), 1: k.rechne("MULTIPLY", py, .55), 2: 3.0}).outputs[0]
        rn = k("TexNoise", {"Vector": rp, "Scale": 1.5, "Detail": 3.0, "Roughness": .45}).outputs[0]
        rn2 = k("TexNoise", {"Vector": k("CombineXYZ", {0: 0.0, 1: k.rechne("MULTIPLY", py, .5), 2: 7.0}).outputs[0], "Scale": .8, "Detail": 2.0}).outputs[0]
        ab = k.rechne("ADD", k.rechne("ABSOLUTE", k.rechne("ADD", k.rechne("DIVIDE", s.outputs[0], nen), k.rechne("MULTIPLY", k.rechne("SUBTRACT", rn2, .5), .35))), k.rechne("MULTIPLY", k.rechne("SUBTRACT", rn, .5), .62))
        ri = k.rechne("SUBTRACT", rw.outputs[0], ab)
        vorn = k.rechne("MULTIPLY", k.rechne("ADD", s.outputs[1], .1), 5.0, klemm=True)
        offen = k.rechne("MULTIPLY", k.rechne("MULTIPLY", ri, 9.0, klemm=True), vorn)
        saum = k.rechne("MULTIPLY", k.rechne("MULTIPLY", k.rechne("SUBTRACT", 1.0, k.rechne("MULTIPLY", k.rechne("ABSOLUTE", k.rechne("SUBTRACT", ri, .0)), 13.0), klemm=True), vorn), k.rechne("MULTIPLY", k.rechne("ADD", rw.outputs[0], .1), 4.0, klemm=True))
        s2 = k.rechne("ADD", k.rechne("MULTIPLY", sterne_knoten(k, d, 80.0, .10, .42), 3.2), k.rechne("MULTIPLY", sterne_knoten(k, d, 170.0, .12, .5), 1.5))
        ne = k.rampe(k("TexNoise", {"Vector": d, "Scale": 3.0, "Detail": 7.0, "Roughness": .6, "Distortion": .6}).outputs[0], [(.36, hexf("#060a26")), (.54, hexf("#16206a")), (.70, hexf("#2a6fa8")), (.84, hexf("#8ff0e8"))], "EASE")
        nacht = k("Mix", {0: 1.0, 6: ne, 7: k("CombineColor", {0: s2, 1: s2, 2: s2}).outputs[0]}, data_type="RGBA", blend_type="ADD").outputs[2]
        c2 = k("Mix", {0: offen, 6: c2, 7: nacht}, data_type="RGBA").outputs[2]
        fw = k.rechne("MULTIPLY", fw, k.rechne("SUBTRACT", 1.0, offen))
        wulst = k.rechne("MULTIPLY", k.rechne("MULTIPLY", k.rechne("SUBTRACT", 1.0, k.rechne("MULTIPLY", k.rechne("ABSOLUTE", k.rechne("ADD", ri, .09)), 8.0), klemm=True), vorn), k.rechne("MULTIPLY", k.rechne("ADD", rw.outputs[0], .1), 4.0, klemm=True))
        fw = k.rechne("MAXIMUM", fw, k.rechne("MULTIPLY", wulst, 1.2, klemm=True))
    c3 = k("Mix", {0: fw, 6: c2, 7: wf}, data_type="RGBA").outputs[2]
    if riss:
        c3 = k("Mix", {0: k.rechne("MULTIPLY", saum, .75), 6: c3, 7: (*[x * 1.7 for x in hexf(rissfarbe)], 1)}, data_type="RGBA").outputs[2]
    c4 = k("Mix", {0: k.rechne("MULTIPLY", gl2, 1.0, klemm=True), 6: c3, 7: (3.0, 1.9, 1.0, 1)}, data_type="RGBA").outputs[2]
    hg = k("Background", {0: c4, 1: kraft})
    # Für Licht und Spiegelungen reicht ein einfacher Verlauf (viel schneller)
    ein = k("Background", {0: k.rampe(k.rechne("ADD", k.rechne("MULTIPLY", z, 0.5), 0.5), [(0.40, tuple(x * .35 for x in hexf(rand))), (0.52, hexf(rand)), (0.72, hexf(mitte)), (1.0, hexf(zenit))]), 1: kraft * umgebung})
    mi = k("MixShader", {0: k("LightPath").outputs["Is Camera Ray"], 1: ein.outputs[0], 2: hg.outputs[0]})
    k.l.new(mi.outputs[0], k("OutputWorld").inputs[0])
    w.cycles.sampling_method = "NONE"
    return w


def sonne(richtung, farbe, kraft, weich=3.0):
    l = bpy.data.lights.new("sonne", "SUN")
    l.energy, l.color, l.angle = kraft, hexf(farbe), math.radians(weich)
    o = bpy.data.objects.new("sonne", l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = V(richtung).to_track_quat("Z", "Y").to_euler()
    return o


def flaeche(ort, ziel, farbe, kraft, gross=2.0):
    l = bpy.data.lights.new("flaeche", "AREA")
    l.energy, l.color, l.size, l.shape = kraft, hexf(farbe), gross, "DISK"
    o = bpy.data.objects.new("flaeche", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = ort
    o.rotation_euler = (V(ort) - V(ziel)).to_track_quat("Z", "Y").to_euler()
    return o


def punktlicht(ort, farbe, kraft, r=0.1, eltern=None):
    l = bpy.data.lights.new("punkt", "POINT")
    l.energy, l.color, l.shadow_soft_size = kraft, hexf(farbe), r
    o = bpy.data.objects.new("punkt", l)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.parent = ort, eltern
    return o


def rausch(p, gross=1.0, oktaven=4):
    return noise.fractal(V(p) * gross, 1.0, 2.0, oktaven)


def zufall(n):
    return random.Random(n)
