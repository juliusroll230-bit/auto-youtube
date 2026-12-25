"""Fertige Gegenstaende. Jeder ist um den Nullpunkt gebaut und hoechstens 1 Meter gross.
make(name, farbe, text) gibt ein leeres Elternobjekt zurueck, an dem alles haengt."""
import os

from engine import *
from regeln import FARBEN

SCHRIFT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fonts", "InterDisplay-Black.otf")      # wie basis.SCHRIFT


def col(c, default):
    return FARBEN.get(c, FARBEN[default])


def mat(c, rough=0.4, glow=0.12, metal=0.0):
    return solid("M", c, rough, scan=False, emit=c, strength=glow, coat=0.4, metal=metal)


def B(parts, m, voxel=0.016, it=5):
    o = blob("Form", parts, voxel, smooth_it=it)
    o.data.materials.append(m.m)
    return o


def box(size, loc, m, bevel=0.02, rot=(0, 0, 0)):
    me = bpy.data.meshes.new("Kasten")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    b = min(bevel, min(size) * 0.45)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=3, affect="EDGES", profile=0.5)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m.m)
    o = link(bpy.data.objects.new("Kasten", me))
    o.location, o.rotation_euler = loc, rot
    return o


def cyl(r, h, loc, m, rot=(0, 0, 0), r2=None, seg=48):
    r2 = r if r2 is None else r2
    e = min(0.012, h * 0.2)
    o = lathe("Zylinder", [(0, -h / 2), (max(r - e, 0), -h / 2), (r, -h / 2 + e), (r2, h / 2 - e), (max(r2 - e, 0), h / 2), (0, h / 2)], m, seg)
    o.location, o.rotation_euler = loc, rot
    return o


def poly(pts, depth, m, bevel=0.02):
    """Flache Form aus (x, z)-Punkten, nach hinten ausgezogen."""
    c = bpy.data.curves.new("Form", "CURVE")
    c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution = "2D", "BOTH", depth / 2, bevel, 3
    sp = c.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], 0, 1)
    sp.use_cyclic_u = True
    c.materials.append(m.m)
    o = link(bpy.data.objects.new("Form", c))
    o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def text3d(body, m, size=1.0):
    c = bpy.data.curves.new("Text", "FONT")
    c.body, c.size, c.extrude, c.bevel_depth = body, size, 0.08 * size, 0.02 * size
    c.font = bpy.data.fonts.load(os.path.abspath(SCHRIFT), check_existing=True)
    c.align_x, c.align_y = "CENTER", "CENTER"
    c.materials.append(m.m)
    o = link(bpy.data.objects.new("Text", c))
    o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def drop_mat(kind="wasser"):
    m = Mat("Tropfen")
    c = water_color(m, 0.6, kind)
    return m.finish(m.principled(c, 0.08, emit=c, strength=0.5, coat=1.0))


def noise_mat(a, b, scale, edge=None, glow=0.1, rough=0.6):
    """Zweifarbig nach Rauschen, z. B. Erde oder Mond."""
    m = Mat("Rauschen")
    tc, n = m.node("TexCoord"), m.node("TexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 6
    m.put(n.inputs["Vector"], tc.outputs["Object"])
    f = n.outputs[0] if edge is None else m.math("GREATER_THAN", n.outputs[0], edge)
    c = m.color_mix(f, a, b)
    return m.finish(m.principled(c, rough, emit=c, strength=glow))


# ---------- Koerper ----------
def gehirn(c, t):
    o, m = brain()
    m.set(lvl=-99)
    o.scale = (3.4,) * 3
    o.location.z = 0.1
    return [o]


def knochen(c, t):
    o, m = bone()
    m.set(lvl=-99)
    o.scale = (0.62,) * 3
    return [o]


def herz(c, t):
    r = mat((0.75, 0.02, 0.04), 0.25)
    v, a = mat((0.05, 0.12, 0.65), 0.3), mat((0.90, 0.12, 0.10), 0.3)
    return [B([((-0.12, 0, 0.08), 0.20, (0.07, -0.03, -0.30), 0.09), ((0.13, 0, 0.06), 0.19, (0.08, -0.03, -0.30), 0.09), ((0, 0, 0), (0.25, 0.2, 0.22))], r),
            B([((0.02, 0, 0.15), 0.065, (0.02, 0, 0.38), 0.06), ((0.02, 0, 0.38), 0.06, (0.16, 0, 0.42), 0.05), ((0.0, 0, 0.38), 0.05, (-0.02, 0, 0.48), 0.035)], a),
            B([((-0.16, 0.02, 0.15), 0.05, (-0.17, 0.02, 0.42), 0.045), ((0.12, -0.08, 0.18), 0.045, (0.24, -0.04, 0.28), 0.04)], v)]


def lunge(c, t):
    r, w = mat((0.90, 0.38, 0.40), 0.5), mat((0.95, 0.85, 0.80), 0.5)
    L = [B([((s * 0.20, 0, 0.18), 0.12, (s * 0.25, 0, -0.22), 0.19), ((s * 0.17, 0, -0.1), 0.14, (s * 0.15, 0, -0.28), 0.10)], r) for s in (1, -1)]
    return L + [B([((0, -0.02, 0.48), 0.045, (0, -0.02, 0.20), 0.045), ((0, -0.02, 0.2), 0.04, (0.12, -0.06, 0.08), 0.03), ((0, -0.02, 0.2), 0.04, (-0.12, -0.06, 0.08), 0.03)], w)]


def magen(c, t):
    return [B([((0.12, 0, 0.45), 0.05, (0.10, 0, 0.22), 0.07), ((0.12, 0, 0.16), 0.20, (0.06, 0, -0.14), 0.19), ((0.04, 0, -0.18), 0.17, (-0.22, 0, -0.16), 0.08),
               ((-0.22, 0, -0.16), 0.07, (-0.32, 0, -0.30), 0.05)], mat((0.92, 0.35, 0.36), 0.3))]


def darm(c, t):
    ps = []
    pts = [Vector((0.30 * math.cos(k * 0.9) * (1 - k / 90), -0.05 + 0.08 * math.sin(k * 2.1), 0.34 - k * 0.016)) for k in range(42)]
    for a, b in zip(pts, pts[1:]):
        ps.append((a, 0.062, b, 0.062))
    return [B(ps, mat((0.95, 0.50, 0.42), 0.3), 0.014, 3)]


def auge(c, t):
    m = eye_mat(iris=col(c, "blau"))
    m.set(lid=2)
    return [ball("Auge", (0, 0, 0), 0.5, m, 64)]


def zahn(c, t):
    return [B([((-0.14, 0, 0.16), 0.20, (-0.15, 0, -0.38), 0.07), ((0.14, 0, 0.16), 0.20, (0.15, 0, -0.38), 0.07), ((0, 0, 0.12), (0.30, 0.22, 0.20))], mat((0.95, 0.93, 0.87), 0.15))]


def zelle(c, t):
    n, o = mat(FARBEN["lila"], 0.3), mat(FARBEN["orange"], 0.35)
    L = [ball("Membran", (0, 0, 0), 0.5, glass("Membran", tuple(0.5 + x / 2 for x in col(c, "rosa")), 0.14, 0.9, False), 64), ball("Kern", (0.05, -0.2, 0), 0.18, n)]
    rng = random.Random(2)
    for _ in range(9):
        a, q = rng.uniform(0, 6.28), rng.uniform(0.24, 0.38)
        b = ball("O", (q * math.cos(a), -0.2, q * math.sin(a)), (0.05, 0.025, 0.025), o, 16)
        b.rotation_euler = (0, rng.uniform(0, 3), 0)
        L.append(b)
    return L


def virus(c, t):
    k = col(c, "gruen")
    m, s = mat(k, 0.45), mat(tuple(min(1, x * 1.5 + 0.1) for x in k), 0.4)
    L = [ball("Virus", (0, 0, 0), 0.33, m, 48)]
    for i in range(30):
        z = 1 - 2 * (i + 0.5) / 30
        a, q = i * 2.39996, math.sqrt(1 - z * z)
        d = Vector((q * math.cos(a), q * math.sin(a), z))
        L.append(B([(d * 0.32, 0.018, d * 0.44, 0.018), (d * 0.45, 0.042)], s, 0.02, 1))
    return L


def bakterie(c, t):
    m = mat(col(c, "gruen"), 0.35)
    ps = [((-0.22, 0, 0), 0.16, (0.18, 0, 0.03), 0.16)]
    for k in range(5):
        y = -0.1 + 0.05 * k
        for i in range(4):
            x = 0.30 + i * 0.05
            ps.append(((x, y, 0.06 * math.sin(i + k)), 0.014, (x + 0.05, y, 0.06 * math.sin(i + 1 + k)), 0.012))
    return [B(ps, m, 0.012, 2)]


def blutzelle(c, t):
    o = lathe("Blutzelle", [(0, -0.05), (0.2, -0.06), (0.32, -0.13), (0.44, -0.11), (0.5, 0), (0.44, 0.11), (0.32, 0.13), (0.2, 0.06), (0, 0.05)], mat((0.80, 0.03, 0.03), 0.3))
    o.rotation_euler = (1.1, 0.3, 0)
    return [o]


def dna(c, t):
    a, b = mat(FARBEN["blau"], 0.3), mat(FARBEN["rot"], 0.3)
    r = [mat(FARBEN[x], 0.4) for x in ("gelb", "gruen")]
    L, n = [], 22
    P = [[Vector((0.17 * math.cos(i * 0.42 + s), 0.17 * math.sin(i * 0.42 + s), -0.48 + i * 0.96 / n)) for i in range(n + 1)] for s in (0, math.pi)]
    for p, m in zip(P, (a, b)):
        L.append(B([(x, 0.032, y, 0.032) for x, y in zip(p, p[1:])], m, 0.014, 2))
    for i in range(0, n + 1, 2):
        L.append(B([(P[0][i], 0.018, P[1][i], 0.018)], r[i // 2 % 2], 0.014, 1))
    return L


def muskel(c, t):
    return [B([((0, 0, 0), (0.17, 0.15, 0.28))], mat((0.75, 0.08, 0.08), 0.35)),
            B([((0, 0, 0.22), 0.07, (0, 0, 0.48), 0.035), ((0, 0, -0.22), 0.07, (0, 0, -0.48), 0.035)], mat((0.95, 0.85, 0.75), 0.4))]


def nerv(c, t):
    m = mat(col(c, "gelb"), 0.35, 0.3)
    ps = [((0, 0, 0.22), 0.11), ((0, 0, 0.2), 0.035, (0.03, 0, -0.35), 0.03)]
    for i in range(7):
        a = i * 0.9
        d = Vector((math.cos(a), 0.4 * math.sin(2 * a), math.sin(a)))
        ps += [(Vector((0, 0, 0.22)), 0.04, Vector((0, 0, 0.22)) + d * 0.18, 0.022), (Vector((0, 0, 0.22)) + d * 0.18, 0.022, Vector((0.03, 0, 0.23)) + d * 0.27, 0.012)]
    for s in (-1, 0, 1):
        ps.append(((0.03, 0, -0.35), 0.026, (0.03 + s * 0.12, 0, -0.47), 0.018))
    return [B(ps, m, 0.012, 2)]


def schaedel(c, t):
    k, d = mat((0.95, 0.90, 0.78), 0.45), mat((0.03, 0.02, 0.02), 0.8, 0)
    L = [B([((0, 0.05, 0.12), (0.34, 0.38, 0.33)), ((0, -0.10, -0.12), (0.22, 0.22, 0.20)), ((-0.12, -0.16, -0.30), 0.09, (0.12, -0.16, -0.30), 0.09)], k)]
    L += [ball("Auge", (s * 0.13, -0.27, 0.03), (0.085, 0.07, 0.095), d) for s in (1, -1)] + [ball("Nase", (0, -0.315, -0.11), (0.035, 0.03, 0.055), d)]
    return L + [box((0.034, 0.03, 0.07), (-0.10 + i * 0.04, -0.255, -0.29), mat((1, 1, 1), 0.2), 0.008) for i in range(6)]


def pille(c, t):
    o = B([((-0.24, 0, 0), 0.20, (0.0, 0, 0), 0.20)], mat(col(c, "rot"), 0.2))
    return [o, B([((0.02, 0, 0), 0.198, (0.24, 0, 0), 0.198)], mat(FARBEN["weiss"], 0.2))]


# ---------- Natur ----------
def fisch(c, t):
    m = mat(col(c, "orange"), 0.3)
    return [B([((-0.05, 0, 0), (0.32, 0.13, 0.19))], m), poly([(0.20, 0), (0.46, 0.20), (0.40, 0), (0.46, -0.20)], 0.04, m, 0.015), poly([(-0.10, 0.16), (0.12, 0.30), (0.14, 0.12)], 0.03, m, 0.01),
            ball("A", (-0.23, -0.10, 0.05), 0.045, mat(FARBEN["weiss"])), ball("P", (-0.24, -0.135, 0.05), 0.024, mat(FARBEN["schwarz"]))]


def spinne(c, t):
    m = mat(col(c, "schwarz"), 0.5)
    ps = [((0, 0.12, 0.02), (0.19, 0.22, 0.17)), ((0, -0.14, 0), (0.12, 0.12, 0.10))]
    for s in (1, -1):
        for i in range(4):
            y = -0.16 + 0.09 * i
            ps += [((s * 0.08, y, 0), 0.022, (s * 0.28, y * 1.6, 0.20), 0.018), ((s * 0.28, y * 1.6, 0.20), 0.018, (s * 0.46, y * 2.2, -0.16), 0.010)]
    return [B(ps, m, 0.012, 2)] + [ball("A", (s * 0.05, -0.25, 0.05), 0.032, mat((0.9, 0.05, 0.05), 0.2, 0.8)) for s in (1, -1)]
def tropfen(c, t):
    k = {"rot": "blut", "gelb": "gelb", "gruen": "gruen", "orange": "lava", "lila": "lila"}.get(c, "wasser")
    return [B([((0, 0, -0.17), 0.30, (0, 0, 0.44), 0.03)], drop_mat(k), it=10)]


def flamme(c, t):
    a, b = mat((1.0, 0.22, 0.01), 0.5, 1.2), mat((1.0, 0.75, 0.08), 0.5, 1.8)
    return [B([((0, 0, -0.20), 0.28, (0.05, 0, 0.45), 0.02), ((-0.14, 0, -0.16), 0.16, (-0.22, 0, 0.16), 0.02), ((0.16, 0, -0.18), 0.15, (0.24, 0, 0.10), 0.02)], a),
            B([((0, -0.2, -0.26), 0.16, (0.02, -0.2, 0.12), 0.02)], b)]


def eiswuerfel(c, t):
    return [box((0.8, 0.8, 0.8), (0, 0, 0), glass("Eis", (0.7, 0.92, 1.0), 0.25, 0.7, False), 0.10), box((0.5, 0.5, 0.5), (0.05, 0, 0), glass("Eis", (0.9, 1, 1), 0.15, 0.5, False), 0.15, (0.3, 0.4, 0.2))]


def erde(c, t):
    return [ball("Erde", (0, 0, 0), 0.48, noise_mat((0.01, 0.16, 0.65), (0.08, 0.42, 0.07), 2.6, 0.53), 64),
            ball("Luft", (0, 0, 0), 0.5, glass("Luft", (0.5, 0.8, 1.0), 0.02, 0.8, False), 64)]


def mond(c, t):
    return [ball("Mond", (0, 0, 0), 0.5, noise_mat((0.30, 0.30, 0.32), (0.75, 0.74, 0.70), 4.5), 64)]


def sonne(c, t):
    m = mat((1.0, 0.55, 0.03), 0.6, 1.6)
    L = [ball("Sonne", (0, 0, 0), 0.32, m, 48)]
    for i in range(12):
        a = i * math.pi / 6
        d = Vector((math.cos(a), 0, math.sin(a)))
        L.append(B([(d * 0.39, 0.030, d * (0.49 if i % 2 else 0.45), 0.012)], m, 0.016, 1))
    return L


def stern(c, t):
    p = [((0.48 if i % 2 == 0 else 0.21) * math.sin(i * math.pi / 5), (0.48 if i % 2 == 0 else 0.21) * math.cos(i * math.pi / 5)) for i in range(10)]
    return [poly([tuple(x) for x in p], 0.12, mat(col(c, "gelb"), 0.3, 0.4))]


def wolke(c, t):
    return [B([((-0.25, 0, -0.05), 0.17), ((0, 0, 0.06), 0.24), ((0.24, 0, -0.03), 0.18), ((-0.28, 0, -0.12), 0.11, (0.28, 0, -0.12), 0.11)], mat(col(c, "weiss"), 0.9, 0.25))]


def blitz(c, t):
    return [poly([(0.08, 0.48), (-0.22, -0.04), (-0.03, -0.04), (-0.12, -0.48), (0.24, 0.10), (0.04, 0.10), (0.22, 0.48)], 0.12, mat(col(c, "gelb"), 0.3, 0.9))]


def baum(c, t):
    return [cyl(0.06, 0.45, (0, 0, -0.27), mat(FARBEN["braun"], 0.8), r2=0.045),
            B([((0, 0, 0.18), 0.24), ((-0.17, 0.02, 0.05), 0.17), ((0.17, 0, 0.06), 0.18), ((0.03, -0.1, 0.3), 0.17)], mat(col(c, "gruen"), 0.8))]


def berg(c, t):
    a, b = mat((0.30, 0.28, 0.30), 0.9), mat(FARBEN["weiss"], 0.7)
    return [cyl(0.5, 0.75, (0, 0, -0.05), a, r2=0.03, seg=9), cyl(0.185, 0.25, (0, 0, 0.21), b, r2=0.03, seg=9)]


def vulkan(c, t):
    return [cyl(0.5, 0.65, (0, 0, -0.15), mat((0.20, 0.11, 0.09), 0.9), r2=0.14, seg=12), cyl(0.125, 0.05, (0, 0, 0.17), mat((1.0, 0.25, 0.0), 0.5, 2.0)),
            B([((0.02, -0.13, 0.16), 0.035, (0.05, -0.36, -0.22), 0.04)], mat((1.0, 0.25, 0.0), 0.5, 1.6))]


# ---------- Alltag ----------
def wasserglas(c, t):
    w = water("GlasWasser", 1.0)
    w.set(lvl=99)
    return [lathe("Glas", [(0, -0.48), (0.22, -0.48), (0.29, 0.48)], glass("Glas", base=0.08, edge=0.7, scan=False)), cyl(0.22, 0.70, (0, 0, -0.11), drop_mat(), r2=0.262)]


def flasche(c, t):
    m = glass("Flasche", tuple(0.4 + 0.6 * x for x in col(c, "tuerkis")), 0.18, 0.7, False)
    return [lathe("Flasche", [(0, -0.5), (0.15, -0.5), (0.16, 0.12), (0.06, 0.30), (0.055, 0.44)], m), cyl(0.145, 0.5, (0, 0, -0.23), drop_mat()), cyl(0.065, 0.07, (0, 0, 0.46), mat(FARBEN["weiss"]))]


def eimer(c, t):
    L = bucket_parts(glass("EimerGlas", base=0.10, edge=0.6, scan=False), mat(FARBEN["silber"], 0.25, 0, 1.0)) + [cyl(0.099, 0.22, (0, 0, 0.13), drop_mat(), r2=0.133)]
    for o in L:
        o.location.z -= 0.15 if o.name.startswith(("Eimer", "Rand", "Boden", "Henkel")) else 0.15
    e = link(bpy.data.objects.new("E", None))
    for o in L:
        o.parent = e
    e.scale = (3.0,) * 3
    return [e]


def apfel(c, t):
    return [B([((-0.11, 0, 0.02), 0.28), ((0.11, 0, 0.02), 0.28), ((0, 0, -0.1), 0.26)], mat(col(c, "rot"), 0.2)),
            B([((0, 0, 0.25), 0.02, (0.04, 0, 0.44), 0.018)], mat(FARBEN["braun"])), B([((0.12, 0, 0.40), (0.10, 0.03, 0.045))], mat(FARBEN["gruen"]))]


def burger(c, t):
    bun = mat((0.80, 0.40, 0.10), 0.5)
    return [B([((0, 0, 0.13), (0.42, 0.42, 0.25))], bun), cyl(0.40, 0.14, (0, 0, -0.27), bun), cyl(0.42, 0.11, (0, 0, -0.11), mat((0.22, 0.07, 0.03), 0.8)),
            cyl(0.45, 0.03, (0, 0, -0.04), mat(FARBEN["gelb"])), cyl(0.46, 0.03, (0, 0, -0.18), mat((0.25, 0.65, 0.08)))]


def pizza(c, t):
    L = [poly([(-0.36, 0.34), (0.36, 0.34), (0, -0.48)], 0.06, mat((1.0, 0.66, 0.12), 0.4)), B([((-0.36, 0, 0.38), 0.065, (0.36, 0, 0.38), 0.065)], mat((0.75, 0.40, 0.12), 0.7))]
    for x, z in ((-0.14, 0.2), (0.15, 0.14), (0, -0.08)):
        L.append(cyl(0.075, 0.03, (x, -0.05, z), mat((0.75, 0.05, 0.03)), (math.pi / 2, 0, 0)))
    return L


def uhr(c, t):
    w, s, r = mat(FARBEN["weiss"], 0.4), mat(FARBEN["schwarz"], 0.4), mat(col(c, "rot"), 0.3)
    q = (math.pi / 2, 0, 0)
    L = [cyl(0.48, 0.12, (0, 0.02, 0), r, q), cyl(0.41, 0.04, (0, -0.06, 0), w, q), box((0.035, 0.02, 0.28), (0, -0.10, 0.12), s, 0.005), box((0.22, 0.02, 0.04), (0.09, -0.10, 0), s, 0.005)]
    for i in range(12):
        a = i * math.pi / 6
        L.append(box((0.025, 0.02, 0.06), (0.35 * math.sin(a), -0.085, 0.35 * math.cos(a)), s, 0.004, (0, a, 0)))
    return L


def thermometer(c, t):
    return [B([((0, 0, -0.38), 0.11, (0, 0, -0.36), 0.11), ((0, 0, -0.3), 0.06, (0, 0, 0.42), 0.06)], glass("Glas", base=0.12, edge=0.7, scan=False)),
            B([((0, 0, -0.38), 0.085), ((0, 0, -0.34), 0.028, (0, 0, 0.2), 0.028)], mat((0.95, 0.03, 0.02), 0.2, 0.5), 0.012)]


def muenze(c, t):
    g = mat(FARBEN["gold"], 0.2, 0.1, 0.8)
    o = text3d(t or "€", g, 0.55)
    o.location.y = -0.06
    return [cyl(0.46, 0.09, (0, 0, 0), g, (math.pi / 2, 0, 0)), o]


def handy(c, t):
    s = mat((0.10, 0.45, 1.0), 0.2, 0.9)
    L = [box((0.48, 0.06, 0.96), (0, 0, 0), mat(col(c, "schwarz"), 0.2), 0.03), box((0.43, 0.01, 0.88), (0, -0.032, 0), s, 0.004)]
    if t:
        o = text3d(t, mat(FARBEN["weiss"], 0.4, 0.6), 0.16)
        o.location.y = -0.05
        L.append(o)
    return L


def gewicht(c, t):
    m = mat(col(c, "grau"), 0.35)
    L = [B([((-0.22, 0, -0.30), 0.14, (0.22, 0, -0.30), 0.14), ((-0.14, 0, 0.10), 0.13, (0.14, 0, 0.10), 0.13), ((-0.2, 0, -0.2), 0.17, (0.2, 0, -0.2), 0.17)], m),
         B([((-0.10, 0, 0.2), 0.035, (-0.10, 0, 0.36), 0.035), ((-0.10, 0, 0.36), 0.035, (0.10, 0, 0.36), 0.035), ((0.10, 0, 0.36), 0.035, (0.10, 0, 0.2), 0.035)], m)]
    o = text3d(t or "kg", mat(FARBEN["weiss"], 0.4, 0.4), 0.22)
    o.location = (0, -0.19, -0.14)
    return L + [o]


def rakete(c, t):
    r, w = mat(col(c, "rot"), 0.3), mat(FARBEN["weiss"], 0.3)
    L = [lathe("R", [(0, -0.30), (0.10, -0.30), (0.15, -0.05), (0.13, 0.20)], w), lathe("S", [(0.132, 0.20), (0.08, 0.36), (0, 0.48)], r), cyl(0.06, 0.03, (0, -0.145, 0.08), mat(FARBEN["blau"], 0.1), (math.pi / 2, 0, 0)),
         B([((0, 0, -0.34), 0.07, (0, 0, -0.48), 0.015)], mat((1.0, 0.45, 0.02), 0.5, 2.0))]
    for s in (1, -1):
        L.append(poly([(s * 0.11, -0.10), (s * 0.28, -0.36), (s * 0.10, -0.28)], 0.03, r, 0.01))
    return L


def auto(c, t):
    m, s, g = mat(col(c, "rot"), 0.2), mat(FARBEN["schwarz"], 0.6), mat((0.35, 0.65, 0.85), 0.1)
    L = [box((0.96, 0.42, 0.20), (0, 0, -0.08), m, 0.06), box((0.50, 0.38, 0.20), (-0.02, 0, 0.10), m, 0.07), box((0.42, 0.39, 0.12), (-0.02, 0, 0.11), g, 0.03)]
    return L + [cyl(0.11, 0.08, (x, y, -0.18), s, (math.pi / 2, 0, 0)) for x in (-0.28, 0.28) for y in (-0.2, 0.2)]


def haus(c, t):
    L = [box((0.70, 0.5, 0.50), (0, 0, -0.22), mat(col(c, "weiss"), 0.7), 0.01), poly([(-0.45, 0.02), (0.45, 0.02), (0, 0.45)], 0.56, mat((0.65, 0.10, 0.05), 0.7), 0.01),
         box((0.14, 0.02, 0.26), (0, -0.255, -0.33), mat(FARBEN["braun"]), 0.005)]
    return L + [box((0.14, 0.02, 0.14), (x, -0.255, -0.15), mat((0.3, 0.7, 1.0), 0.2), 0.005) for x in (-0.22, 0.22)]


def bett(c, t):
    w = mat(FARBEN["weiss"], 0.8)
    return [box((0.96, 0.5, 0.10), (0, 0, -0.10), mat(FARBEN["braun"], 0.7)), box((0.92, 0.46, 0.12), (0, 0, 0), w, 0.05), box((0.60, 0.48, 0.10), (0.16, 0, 0.06), mat(col(c, "blau"), 0.8), 0.045),
            box((0.20, 0.36, 0.09), (-0.33, 0, 0.09), w, 0.045), box((0.05, 0.5, 0.42), (-0.48, 0, 0.05), mat(FARBEN["braun"], 0.7))]


def magnet(c, t):
    r, s = mat(FARBEN["rot"], 0.3), mat(FARBEN["silber"], 0.2, 0, 0.8)
    p = [Vector((0.28 * math.cos(a), 0, 0.12 + 0.28 * math.sin(a))) for a in [math.pi * i / 12 for i in range(13)]]
    p = [Vector((0.28, 0, -0.2))] + p + [Vector((-0.28, 0, -0.2))]
    return [B([(a, 0.10, b, 0.10) for a, b in zip(p, p[1:])], r)] + [cyl(0.102, 0.14, (x, 0, -0.33), s) for x in (0.28, -0.28)]


def batterie(c, t):
    return [cyl(0.22, 0.60, (0, 0, -0.16), mat(FARBEN["schwarz"], 0.3)), cyl(0.222, 0.26, (0, 0, 0.26), mat(FARBEN["gold"], 0.3, 0.1, 0.5)), cyl(0.08, 0.08, (0, 0, 0.43), mat(FARBEN["silber"], 0.2, 0, 0.8))]


# ---------- Zeichen ----------
def kreuz(c, t):
    m = mat(col(c, "rot"), 0.3, 0.5)
    return [B([((-0.38, 0, -0.38), 0.08, (0.38, 0, 0.38), 0.08)], m), B([((-0.38, 0, 0.38), 0.08, (0.38, 0, -0.38), 0.08)], m)]


def haken(c, t):
    return [B([((-0.38, 0, 0.0), 0.085, (-0.12, 0, -0.30), 0.085), ((-0.12, 0, -0.30), 0.085, (0.40, 0, 0.34), 0.085)], mat(col(c, "gruen"), 0.3, 0.5))]


def pfeil(c, t):
    return [poly([(0.48, 0), (0.12, 0.30), (0.12, 0.12), (-0.48, 0.12), (-0.48, -0.12), (0.12, -0.12), (0.12, -0.30)], 0.14, mat(col(c, "rot"), 0.3, 0.4))]


def text(c, t):
    t = t or "?"
    return [text3d(t, mat(col(c, "gelb"), 0.25, 0.35), min(1.2, 1.35 / max(1, len(t) * 0.8)))]


def fragezeichen(c, t):
    return text(c or "blau", "?")


def ausrufezeichen(c, t):
    return text(c or "rot", "!")


def kugel(c, t):
    return [ball("Kugel", (0, 0, 0), 0.5, mat(col(c, "blau"), 0.3), 64)]


def wuerfel(c, t):
    return [box((0.85, 0.85, 0.85), (0, 0, 0), mat(col(c, "orange"), 0.35), 0.06)]


NAMEN = {f.__name__: f for f in (gehirn, knochen, herz, lunge, magen, darm, auge, zahn, zelle, virus, bakterie, blutzelle, dna, muskel, nerv, schaedel, pille, fisch, spinne, tropfen, flamme, eiswuerfel, erde,
                                 mond, sonne, stern, wolke, blitz, baum, berg, vulkan, wasserglas, flasche, eimer, apfel, burger, pizza, uhr, thermometer, muenze, handy, gewicht,
                                 rakete, auto, haus, bett, magnet, batterie, kreuz, haken, pfeil, text, fragezeichen, ausrufezeichen, kugel, wuerfel)}
# so gross und hier im Koerper (Meter, Figur 1,78 m)
IM_KOERPER = dict(gehirn=((0, 0.0, 1.655), 0.30, "head"), herz=((0.03, -0.02, 1.17), 0.17, "chest"), lunge=((0, 0.02, 1.15), 0.30, "chest"), magen=((0.03, -0.02, 1.02), 0.20, "spine"),
                  darm=((0, -0.01, 0.91), 0.24, "spine"))


def skelett(h):
    """Knochengeruest, das jede Bewegung der Figur mitmacht."""
    p, j = h.p, h.j
    b = p is BABY
    k = 0.62 if b else 1.0
    m = mat((0.95, 0.90, 0.76), 0.45, 0.25)
    c, (hx, hy, hz) = Vector(p["head"]), p["hr"]
    ps = [(c + Vector((0, 0.01, hz * 0.20)), (hx * 0.74, hy * 0.78, hz * 0.62)), (c + Vector((0, -0.02, -hz * 0.42)), (hx * 0.46, hy * 0.56, hz * 0.34))]
    z0, z1 = p["spine"] - 0.02, c.z - hz * 0.5
    n = 15 if not b else 9
    ps += [((0, 0.035 * k, z0 + (z1 - z0) * i / n), 0.019 * k) for i in range(n + 1)] + [((0, 0.035 * k, z0), 0.010 * k, (0, 0.035 * k, z1), 0.010 * k)]
    sw, top = p["sho"][0], p["sho"][2]
    for i in range(6):
        z, w = top - 0.02 * k - i * 0.038 * k, sw * (0.50 + 0.10 * min(i, 3))
        for s in (1, -1):
            q = [Vector((s * w * math.sin(a), 0.035 * k - 0.065 * k * (1 - math.cos(a)), z - 0.012 * k * a)) for a in (0, 0.6, 1.2, 1.9, 2.6)]
            ps += [(x, 0.0085 * k, y, 0.0085 * k) for x, y in zip(q, q[1:])]
    for s, t in ((1, "L"), (-1, "R")):
        ps += [((0, -0.03 * k, top), 0.011 * k, j["sho" + t], 0.016 * k), ((s * 0.02, 0.02 * k, z0), 0.032 * k, j["hip" + t] + Vector((0, 0, 0.02)), 0.034 * k)]
        for a, e, r in (("sho", "elb", 0.016), ("elb", "wri", 0.013), ("hip", "knee", 0.020), ("knee", "ankle", 0.016)):
            A_, E_ = j[a + t], j[e + t]
            ps += [(A_, r * 0.85 * k, E_, r * 0.85 * k), (A_, r * 1.45 * k), (E_, r * 1.35 * k)]
        ps += [(j["wri" + t], 0.018 * k, j["tip" + t], 0.008 * k), (j["ankle" + t], 0.018 * k, j["toe" + t], 0.014 * k)]
    o = blob("Skelett", ps, 0.0062 if not b else 0.0042, smooth_it=2)
    o.data.materials.append(m.m)
    h._skin(o)
    return o


def eigen(teile, farbe):
    """Freie Form aus einfachen Teilen: [art, x, y, z, ...]."""
    L = []
    for p in teile:
        k, m = p["art"], mat(col(p.get("farbe", farbe), "grau"), 0.35)
        a = p["masse"]
        o = tuple(p.get("ort", (0, 0, 0)))
        rot = tuple(math.radians(x) for x in p.get("dreh", (0, 0, 0)))
        if k == "kugel":
            L.append(ball("K", o, tuple(a) if isinstance(a, list) else a, m))
        elif k == "kasten":
            L.append(box(a, o, m, 0.025, rot))
        elif k == "zylinder":
            L.append(cyl(a[0], a[1], o, m, rot, a[2] if len(a) > 2 else None))
        elif k == "stab":
            L.append(B([(o, a[0], tuple(p["bis"]), a[-1])], m, max(0.008, min(a) * 0.3), 1))
    return L


def make(name, farbe=None, txt=None, teile=None):
    e = link(bpy.data.objects.new("Ding", None))
    for o in eigen(teile, farbe) if name == "eigen" else NAMEN[name](farbe, txt):
        o.parent = e
    return e


def clone(e):
    """Kopie mit denselben Daten, spart Zeit bei vielen gleichen Dingen."""
    n = link(bpy.data.objects.new("Ding", None))

    def rec(src, dst):
        for c in src.children:
            k = link(c.copy())
            k.parent = dst
            rec(c, k)
    rec(e, n)
    return n
