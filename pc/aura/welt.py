"""Die kleine Stadt am Abend, der Weltraum und der Brocken."""
import math

import bpy
from mathutils import Matrix, Vector

import netz as N
from netz import V, ding, klotz, kugel, leer, stoff, straehne, licht_stoff

R = math.radians
WAENDE = ["#e9c9a0", "#d98f6a", "#8fb0a8", "#e6b8b0", "#b99ad0", "#f0dcb4", "#7f9cc4", "#d8a45c"]
DAECHER = ["#a8402e", "#5b4a86", "#2f6f78", "#8a3350", "#c0622c", "#3f5a94"]


def fenster(t, e, x, y, z, seite, b=0.62, h=0.82, an=True, saat=0, kasten=False):
    """Fenster auf einer Wand. seite: 'v' vorn (-Y), 'h' hinten, 'l', 'r'."""
    d = {"v": 0, "h": 180, "l": -90, "r": 90}[seite]
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(d), 4, "Z")
    holz = stoff("#6b4128", "holz", rau=0.6)
    glut = licht_stoff(("#ffb84d", "#ffcf7a", "#ff9f45")[saat % 3], (3.2, 2.4, 2.8)[saat % 3], "fensterlicht") if an else stoff("#2a2c4a", rau=0.12, glanz=1.0, fleck=.1)

    def teil(nz, st, ort):
        o = ding(nz, st, e)
        o.matrix_basis = m @ Matrix.Translation(ort)
        t.append(o)
    teil(klotz(b, 0.05, h, 0.1, arc=1, flach=1), glut, (0, -0.02, 0))
    for v in (-1, 1):
        teil(klotz(0.09, 0.13, h + 0.18, 0.3, arc=2, flach=1), holz, (v * (b / 2 + 0.03), -0.05, 0))
        teil(klotz(b + 0.16, 0.13, 0.09, 0.3, arc=2, flach=1), holz, (0, -0.05, v * (h / 2 + 0.04)))
    teil(klotz(0.05, 0.07, h, 0.3, arc=1, flach=1), holz, (0, -0.05, 0))
    teil(klotz(b, 0.07, 0.05, 0.3, arc=1, flach=1), holz, (0, -0.05, h * 0.12))
    teil(klotz(b + 0.30, 0.24, 0.08, 0.35, arc=2, flach=1), stoff("#cdb9a0", "stein"), (0, -0.09, -h / 2 - 0.09))
    if kasten:
        teil(klotz(b + 0.10, 0.20, 0.17, 0.25, arc=2, flach=1), holz, (0, -0.14, -h / 2 + 0.03))
        for i in range(6):
            teil(kugel(0.085, 8), stoff(("#ff5f7a", "#ffd23c", "#ff8ad0")[(i + saat) % 3], rau=0.6), ((i - 2.5) * b / 5.2, -0.16 - 0.03 * (i % 2), -h / 2 + 0.17))


def haus(saat=0, b=4.2, t=3.8, h=3.6, stock=2, tuer=True, seiten="vlr", unten=False, name="haus"):
    e = leer(name)
    r = N.zufall(saat)
    teile = []

    def teil(nz, st, ort=(0, 0, 0), dreh=(0, 0, 0)):
        o = ding(nz, st, e, ort, dreh)
        teile.append(o)
        return o
    wf, df = WAENDE[saat % len(WAENDE)], DAECHER[(saat * 5 + 1) % len(DAECHER)]
    wand, dach, holz = stoff(wf, "putz", rau=0.85, fleck=0.12), stoff(df, "dach", rau=0.55, fleck=0.1), stoff("#5a3522", "holz", rau=0.65)
    teil(klotz(b, t, h, 0.05, arc=3, flach=3), wand, (0, 0, h / 2))
    teil(klotz(b + 0.22, t + 0.22, 0.5, 0.3, arc=2, flach=2), stoff("#8c8290", "stein"), (0, 0, 0.22))
    g = b * 0.50 if saat % 2 else b * 0.42                                # Dachhöhe, Giebel vorn
    ps = [(-b / 2, -t / 2, h), (b / 2, -t / 2, h), (0, -t / 2, h + g), (-b / 2, t / 2, h), (b / 2, t / 2, h), (0, t / 2, h + g)]
    teil(N.netz(ps, [(0, 1, 2), (4, 3, 5), (0, 2, 5, 3), (1, 4, 5, 2)], False), wand)
    reihen = 8
    ueb = 0.34
    for v in (-1, 1):
        A, B = V((v * (b / 2 + ueb), 0, h - ueb * g / (b / 2))), V((0, 0, h + g + 0.03))
        d = B - A
        w = math.degrees(math.atan2(d.z, abs(d.x)))
        for i in range(reihen):
            m = A + d * ((i + 0.5) / reihen)
            nz = klotz(t + 0.62, d.length / reihen * 1.32, 0.13, 0.42, arc=2, flach=2)
            nz.transform(Matrix.Rotation(R(90), 4, "Z"))
            o = teil(nz, dach, m + V((0, 0, 0.06 + 0.02 * r.random())), (0, v * (w - 7), 0))
    teil(klotz(0.26, t + 0.70, 0.22, 0.45, arc=3, flach=2), dach, (0, 0, h + g + 0.12))
    for v in (-1, 1):                                                       # Fachwerk
        for y in (-t / 2, t / 2):
            teil(klotz(0.17, 0.12, h, 0.2, arc=1, flach=1), holz, (v * (b / 2 - 0.10), y, h / 2))
    if saat % 3 != 1:
        for y in (-t / 2, t / 2):
            teil(klotz(b, 0.13, 0.17, 0.2, arc=1, flach=1), holz, (0, y, h * 0.52))
            teil(klotz(b * 0.98, 0.13, 0.17, 0.2, arc=1, flach=1), holz, (0, y, h - 0.03))
    dy = {"v": -t / 2, "h": t / 2}
    n = 2 if b < 4.6 else 3
    for s in seiten:
        for et in range(stock):
            z = h * (et + 0.56) / stock
            if s in "vh":
                for i in range(n):
                    if et == 0 and tuer and s == "v" and i == n // 2:
                        continue
                    fenster(teile, e, (i - (n - 1) / 2) * b / n * (1 if s == "v" else -1), dy[s] - (0.01 if s == "v" else -0.01), z, s, an=r.random() < 0.80, saat=r.randrange(9), kasten=et == 1 and r.random() < .7)
            else:
                for i in (-1, 1):
                    fenster(teile, e, (-1 if s == "l" else 1) * (b / 2 + 0.01), i * t * 0.23, z, s, an=r.random() < 0.72, saat=r.randrange(9), kasten=et == 1 and r.random() < .4)
    fenster(teile, e, 0, -t / 2 - 0.02, h + g * 0.36, "v", b=0.44, h=0.50, an=True, saat=saat)
    if tuer:
        x = (n // 2 - (n - 1) / 2) * b / n
        teil(klotz(1.02, 0.16, 1.62, 0.25, arc=2, flach=1), holz, (x, -t / 2 - 0.04, 0.86))
        teil(klotz(0.80, 0.14, 1.44, 0.25, arc=2, flach=1), stoff(("#2f7f78", "#b3402f", "#3d5fa8", "#d08a2a")[saat % 4], "holz", rau=0.5), (x, -t / 2 - 0.10, 0.80))
        teil(kugel(0.045, 10), stoff("#ffcf5a", rau=0.2, metall=1.0), (x + 0.28, -t / 2 - 0.20, 0.78))
        teil(klotz(1.25, 0.62, 0.16, 0.3, arc=2, flach=1), stoff("#a59a9e", "stein"), (x, -t / 2 - 0.26, 0.08))
        teil(klotz(1.35, 0.60, 0.10, 0.4, arc=2, flach=1), dach, (x, -t / 2 - 0.28, 1.82), (14, 0, 0))
    k = (-1 if saat % 2 else 1) * b * 0.26
    teil(klotz(0.50, 0.50, 1.5, 0.12, arc=2, flach=1), stoff("#a0604a", "stein"), (k, t * 0.12, h + g * 0.72))
    teil(klotz(0.62, 0.62, 0.14, 0.3, arc=2, flach=1), stoff("#8c8290", "stein"), (k, t * 0.12, h + g * 0.72 + 0.75))
    if unten:                                                              # herausgerissener Boden
        f = lambda p: V((p.x * (1 - 0.35 * max(0, -p.z)), p.y * (1 - .35 * max(0, -p.z)), p.z * (0.5 if p.z > 0 else 1) * 1.0)) + N.rausch(p, 1.4) * V((.22, .22, .30 if p.z < 0 else 0))
        teil(klotz(b + 0.7, t + 0.7, 1.3, 0.35, f, arc=4, flach=8), stoff("#5a3a2a", "fels", rau=0.95), (0, 0, -0.40))
        teil(klotz(b + 0.74, t + 0.74, 0.22, 0.45, arc=2, flach=4), stoff("#6f8f3a", "gras", zweite="#a8a84a"), (0, 0, 0.03))
    return N.zusammen(teile, name)


def laterne(ort, hell=60, licht=True):
    e = leer("laterne", None, ort)
    ei = stoff("#2c2a3c", rau=0.4, metall=0.6, fleck=.1)
    t = [ding(N.rohr(0.17, 0.12, 0.35), ei, e), ding(N.rohr(0.06, 0.05, 2.75), ei, e, (0, 0, 0.3)), ding(klotz(0.42, 0.42, 0.08, 0.3, arc=2, flach=1), ei, e, (0, 0, 3.02)),
         ding(N.rohr(0.30, 0.04, 0.26, 8), ei, e, (0, 0, 3.52)), ding(kugel(0.18, 20), licht_stoff("#ffc873", 9.0, "lampe"), e, (0, 0, 3.27))]
    N.zusammen(t, "laterne")
    if licht:
        N.punktlicht((0, 0, 3.27), "#ffb45e", hell, 0.2, e)
    return e


def baum(ort, gross=1.0, farbe="#5f8a3c", saat=1):
    e = leer("baum", None, ort, (0, 0, saat * 47))
    e.scale = (gross,) * 3
    t = [ding(N.rohr(0.24, 0.14, 1.7, 10), stoff("#5a3a28", "holz"), e)]
    r = N.zufall(saat)
    for i in range(5):
        w, q = i * 2.4, 0.55 if i else 0
        f = lambda p, s=i: p * (1 + 0.16 * N.rausch(p + V((s, saat, 0)), 2.2))
        t.append(ding(kugel(1.0 - 0.09 * i, 22, f), stoff(farbe, "gras", rau=0.9, zweite="#c9a23c"), e, (math.cos(w) * q, math.sin(w) * q, 2.2 + 0.28 * i)))
    return N.zusammen(t, "baum")


def wimpel(a, b, haengt=0.9, saat=0):
    e = leer("wimpel")
    A, B = V(a), V(b)
    P = [A.lerp(B, u) - V((0, 0, haengt * 4 * u * (1 - u))) for u in [i / 10 for i in range(11)]]
    t = [ding(straehne(P, 0.035, 0.035, rillen=0, tief=0, spitz=1, anfang=1, n=30, s=5), stoff("#e8dcc4", rau=.9), e)]
    n = max(6, int((B - A).length / 0.62))
    C = N.catmull(P, n)
    farben = ["#ff5f7a", "#ffd23c", "#36c9b8", "#f5efe2", "#7a6cf0"]
    d = (B - A).normalized()
    for i in range(1, n):
        c = C[i]
        q = N.netz([c - d * .20, c + d * .20, c + V((0.03, 0.04, -0.46))], [(0, 1, 2)], False)
        t.append(ding(q, stoff(farben[(i + saat) % 5], "tuch", rau=.7), e))
    return N.zusammen(t, "wimpel")


def huegel():
    e = leer("huegel")
    t = []
    for i, (x, y, r, h, f) in enumerate(((-46, 95, 42, 13, "#5f6f4a"), (18, 120, 60, 17, "#58608a"), (62, 90, 40, 14, "#5f6f4a"), (-95, 130, 60, 26, "#58608a"), (100, 150, 70, 30, "#58608a"), (-12, 74, 30, 5.5, "#75803f"))):
        fo = lambda p, i=i, h=h, r=r: V((p.x * r, p.y * r, p.z * h * (1 + .22 * N.rausch(p + V((i, 0, 0)), 2.0)))) if p.z > -.05 else V((p.x * r, p.y * r, -1))
        t.append(ding(kugel(1.0, 48, fo), stoff(f, "gras", rau=1.0, zweite="#c98a4a"), e, (x, y, 0)))
    return t


def platz(voll=True, leinen=True, boden=True):
    """Marktplatz: vorn Kopfsteinpflaster, links und rechts Häuser, in der Mitte offen zum Abendhimmel."""
    if boden:
        b = ding(N.netz([(-60, -40, 0), (60, -40, 0), (60, 46, 0), (-60, 46, 0)], [(0, 1, 2, 3)], False), stoff("#94808c", "pflaster", rau=0.6, fleck=.1), name="boden")
        ding(N.netz([(-300, 40, -.05), (300, 40, -.05), (300, 300, -.05), (-300, 300, -.05)], [(0, 1, 2, 3)], False), stoff("#6f7a42", "gras", rau=1.0, zweite="#c98a4a"))
    H = []
    plan = [(0, -8.6, 7.5, 62, 1.06), (1, 8.9, 8.2, -60, 1.0), (2, -7.4, 14.0, 24, 1.12), (3, 7.6, 14.6, -22, 1.16), (4, -12.6, 1.5, 84, 1.05), (5, 12.9, 1.0, -86, 1.12), (6, -13.0, 19.5, 30, 1.25), (7, 13.4, 20.0, -28, 1.2)]
    if voll:
        plan += [(1, -5.2, 24.0, 8, 1.15), (4, 5.6, 25.0, -10, 1.2), (3, -19, 11, 60, 1.3), (0, 19.5, 11, -60, 1.3)]
    for n, x, y, d, g in plan:
        h = haus(n, b=4.0 + (n % 3) * .7, h=(3.7, 4.3, 3.4, 4.6)[n % 4]).parent
        h.location, h.rotation_euler, h.scale = (x, y, 0), (0, 0, R(d)), (g, g, g)
        H.append(h)
    for i, (x, y) in enumerate(((-4.7, 4.2), (4.9, 4.6), (-4.0, 11.5), (4.2, 12.0), (-6.4, -2.5), (6.6, -2.8))):
        laterne((x, y, 0), 90, licht=i < 4)
    baum((-6.2, 11.0, 0), .95, "#6f8f3a", 1), baum((6.3, 11.6, 0), 1.05, "#b0782f", 2), baum((-10.5, 25, 0), 1.6, "#6f8f3a", 3), baum((10.2, 27, 0), 1.7, "#a8662c", 4)
    if leinen:
        wimpel((-6.6, 5.4, 4.6), (6.7, 6.0, 4.9), 1.1), wimpel((-5.6, 12.4, 4.7), (5.6, 12.9, 4.9), 1.0, 2), wimpel((-9.6, 2.4, 4.3), (6.9, 5.9, 4.7), 1.3, 3)
    if boden:
        huegel()
    # Kleinkram
    holz = stoff("#8a5a34", "holz")
    e = leer("kram")
    t = []
    for x, y, z, d, g in ((-5.6, 5.4, .4, 12, .8), (-6.3, 5.9, .4, 40, .8), (-5.8, 5.7, 1.12, 28, .66), (5.9, 6.2, .42, -20, .84), (6.6, 5.7, .36, 15, .72)):
        t.append(ding(klotz(g, g, g, .08, arc=1, flach=1), holz, e, (x, y, z), (0, 0, d)))
        for v in (-1, 1):
            t.append(ding(klotz(g * 1.04, g * 1.04, g * .13, .2, arc=1, flach=1), stoff("#5a3522", "holz"), e, (x, y, z + v * g * .42), (0, 0, d)))
    N.zusammen(t, "kisten")
    return H


def brocken(gross=1.0, glut=2.5, teilung=5, saat=0):
    """Glühender Felsbrocken aus dem All."""
    import bmesh
    m = bpy.data.meshes.new("brocken")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=teilung, radius=1.0)
    for v in bm.verts:
        p = v.co.copy()
        q = p + V((saat * 7.1, 0, 0))
        r = 1 + 0.30 * N.rausch(q, 0.9, 3) + 0.10 * N.rausch(q, 3.0, 4)
        c = N.noise.voronoi(q * 1.7)[0][0]
        r -= 0.16 * max(0, 0.42 - c) / 0.42                              # Krater
        v.co = p * r
    bm.to_mesh(m)
    bm.free()
    m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    s = bpy.data.materials.new("brockenstoff")
    s.use_nodes = True
    s.node_tree.nodes.clear()
    k = N.Knoten(s.node_tree)
    ko = k("TexCoord").outputs["Object"]
    n = k("TexNoise", {"Vector": ko, "Scale": 3.0, "Detail": 7.0, "Roughness": 0.65}).outputs[0]
    vk = k("VectorMath", {0: ko, 1: k("TexNoise", {"Vector": ko, "Scale": 2.0, "Detail": 3.0}).outputs[1]}, operation="ADD").outputs[0]
    ri = k("TexVoronoi", {"Vector": vk, "Scale": 1.7}, feature="DISTANCE_TO_EDGE").outputs[0]
    riss = k.rampe(ri, [(0.0, (1, 1, 1)), (0.014, (0.6,) * 3), (0.032, (0.07,) * 3), (0.12, (0, 0, 0))])
    col = k.rampe(n, [(0.3, N.hexf("#2b1d24")), (0.7, N.hexf("#8a6a64"))])
    b = k("BsdfPrincipled", {"Base Color": col, "Roughness": 0.9})
    b.inputs["Emission Color"].default_value = (*N.hexf("#ff6a1a"), 1)
    st = k.rechne("MULTIPLY", riss, glut)
    k.l.new(st, b.inputs["Emission Strength"])
    b.label = "stein"
    k.l.new(k("Bump", {"Strength": 0.8, "Distance": 0.12, "Height": n}).outputs[0], b.inputs["Normal"])
    k.l.new(b.outputs[0], k("OutputMaterial").inputs[0])
    o = ding(m, s)
    o.scale = (gross,) * 3
    return o


def feuer(farbe, spitze, kraft, dichte, laenge, r, fein=1.0):
    """Zuengelnde Flamme: Rauschen, das nach hinten zieht, vorn dicht, hinten zerrissen. Laenge entlang +Z."""
    m = bpy.data.materials.new("feuer")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = N.Knoten(m.node_tree)
    x = k("SeparateXYZ", {0: k("TexCoord").outputs["Object"]})
    ze = k("Value")
    ze.name = "zeit"
    u = k.rechne("DIVIDE", x.outputs[2], laenge, klemm=True)
    po = k("CombineXYZ", {0: k.rechne("DIVIDE", x.outputs[0], r), 1: k.rechne("DIVIDE", x.outputs[1], r), 2: k.rechne("SUBTRACT", k.rechne("DIVIDE", x.outputs[2], r * 3.2), ze.outputs[0])}).outputs[0]
    n = k("TexNoise", {"Vector": po, "Scale": 1.9 * fein, "Detail": 5.0, "Roughness": .6, "Distortion": .7}).outputs[0]
    g = k.rechne("SUBTRACT", k.rechne("ADD", k.rechne("MULTIPLY", n, 2.6), -.68), k.rechne("MULTIPLY", u, .85))
    a = k.rampe(g, [(.30, (0, 0, 0)), (.52, (1, 1, 1))], "EASE")
    f = k("LayerWeight", {0: .5}).outputs["Facing"]
    a = k.rechne("MULTIPLY", k.rechne("MULTIPLY", a, k.rechne("POWER", k.rechne("SUBTRACT", 1.0, f), .9)), dichte, klemm=True)
    fa = k.rampe(k.rechne("SUBTRACT", g, k.rechne("MULTIPLY", f, .25)), [(.30, N.hexf(spitze)), (.70, N.hexf(farbe))])
    e = k("Emission", {0: fa, 1: kraft})
    k.l.new(k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    return m


def feuerball(rand=1.0):
    """Explosionswolke: innen Glut, aussen Rauch. Knoten 'hitze' 1 = weissgelb, 0 = dunkler Rauch."""
    m = bpy.data.materials.new("feuerball")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = N.Knoten(m.node_tree)
    h = k("Value")
    h.name = "hitze"
    n = k("TexNoise", {"Vector": k("TexCoord").outputs["Object"], "Scale": 1.7, "Detail": 6.0, "Roughness": .62, "Distortion": .5}).outputs[0]
    f = k("LayerWeight", {0: .5}).outputs["Facing"]
    g = k.rechne("ADD", k.rechne("SUBTRACT", k.rechne("MULTIPLY", n, 1.7), .85), k.rechne("SUBTRACT", h.outputs[0], k.rechne("MULTIPLY", f, .45)))
    c = k.rampe(g, [(.05, N.hexf("#4a1c34")), (.24, N.hexf("#8e2a26")), (.42, N.hexf("#e2501a")), (.62, N.hexf("#ff9430")), (.85, N.hexf("#ffd879")), (1.0, N.hexf("#fff4d0"))])
    kr = k.rampe(g, [(.05, (.30,) * 3), (.42, (.55,) * 3), (1.0, (1, 1, 1))])
    e = k("Emission", {0: c, 1: k.rechne("MULTIPLY", kr, 1.9)})
    a = k.rechne("MULTIPLY", k.rechne("POWER", k.rechne("SUBTRACT", 1.0, f), .55 * rand), 1.5, klemm=True)
    k.l.new(k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    return m


def rauch(farbe, dichte=.5, rand=1.3, leucht=.12):
    """Weiche Rauchkugel, am Rand durchsichtig."""
    m = bpy.data.materials.new("rauch")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = N.Knoten(m.node_tree)
    f = k("LayerWeight", {0: 0.5}).outputs["Facing"]
    w = k("Value")
    w.name = "sicht"
    w.outputs[0].default_value = 1.0
    a = k.rechne("MULTIPLY", k.rechne("MULTIPLY", k.rechne("POWER", k.rechne("SUBTRACT", 1.0, f), rand), dichte), w.outputs[0], klemm=True)
    b = k("BsdfPrincipled", {"Base Color": (*N.hexf(farbe), 1), "Roughness": 1.0})
    b.inputs["Emission Color"].default_value = (*N.hexf(farbe), 1)
    b.inputs["Emission Strength"].default_value = leucht
    k.l.new(k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    return m


def gluehen(farbe, kraft, dichte=1.0, rand=2.0, name="gluehen"):
    """Durchsichtiges Leuchten, in der Mitte stark, am Rand weg (für Flammen, Wellen, Hüllen)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = N.Knoten(m.node_tree)
    f = k("LayerWeight", {0: 0.5}).outputs["Facing"]
    a = k.rechne("MULTIPLY", k.rechne("POWER", k.rechne("SUBTRACT", 1.0, f), rand), dichte, klemm=True)
    w = k("Value")
    w.name = "sicht"
    w.outputs[0].default_value = 1.0
    a = k.rechne("MULTIPLY", a, w.outputs[0])
    e = k("Emission", {0: (*N.hexf(farbe), 1), 1: kraft})
    mi = k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: e.outputs[0]})
    k.l.new(mi.outputs[0], k("OutputMaterial").inputs[0])
    return m
