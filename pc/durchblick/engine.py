"""Bausteine fuer Erklaer-Shorts in Blender: Figur, Wasser, Glas, Studio.
Einheiten: Meter. Die Figur schaut nach -Y, oben ist +Z."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

FPS = 30


# ---------- kleine Helfer ----------
def smooth(t, a, b):
    """0 vor a, 1 nach b, weich dazwischen."""
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def pop(t, a, d=0.35):
    """Aufploppen mit leichtem Ueberschwingen."""
    x = min(1, max(0, (t - a) / d))
    if x <= 0:
        return 0.0001
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def mix(a, b, f):
    return a + (b - a) * f


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------- Material-Baukasten ----------
class Mat:
    """Duenne Huelle um einen Node-Tree. Regler (dials) lassen sich pro Bild setzen."""

    def __init__(self, name, blended=False):
        self.m = bpy.data.materials.new(name)
        self.nt = self.m.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")
        self.m.surface_render_method = "BLENDED" if blended else "DITHERED"
        self.dials = {}

    def node(self, kind, **props):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        n = self.node("Math", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        if len(n.inputs) > 1:
            self.put(n.inputs[1], b)
        return n.outputs[0]

    def dial(self, name, v=0.0):
        if name not in self.dials:
            self.dials[name] = self.node("Value")
            self.dials[name].outputs[0].default_value = v
        return self.dials[name].outputs[0]

    def set(self, **kw):
        for k, v in kw.items():
            if k in self.dials:
                self.dials[k].outputs[0].default_value = v

    def pos(self):
        g = self.node("NewGeometry")
        s = self.node("SeparateXYZ")
        self.put(s.inputs[0], g.outputs["Position"])
        return g, s.outputs[0], s.outputs[1], s.outputs[2]

    def color_mix(self, f, a, b):
        n = self.node("Mix", data_type="RGBA")
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def shader_mix(self, f, a, b):
        n = self.node("MixShader")
        self.put(n.inputs[0], f)
        self.put(n.inputs[1], a)
        self.put(n.inputs[2], b)
        return n.outputs[0]

    def principled(self, color, rough=0.5, emit=None, strength=0.0, normal=None, sss=0.0, metal=0.0, coat=0.0):
        n = self.node("BsdfPrincipled")
        self.put(n.inputs["Base Color"], color)
        n.inputs["Roughness"].default_value = rough
        n.inputs["Metallic"].default_value = metal
        n.inputs["Coat Weight"].default_value = coat
        if sss:
            n.inputs["Subsurface Weight"].default_value = sss
            n.inputs["Subsurface Radius"].default_value = (0.03, 0.012, 0.008)
        if emit is not None:
            self.put(n.inputs["Emission Color"], emit)
            self.put(n.inputs["Emission Strength"], strength)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        return n.outputs[0]

    def emission(self, color, strength=1.0):
        n = self.node("Emission")
        self.put(n.inputs[0], color)
        self.put(n.inputs[1], strength)
        return n.outputs[0]

    def transparent(self):
        return self.node("BsdfTransparent").outputs[0]

    def facing(self, blend=0.5):
        n = self.node("LayerWeight")
        n.inputs[0].default_value = blend
        return n.outputs["Facing"]

    def finish(self, shader):
        self.put(self.out.inputs[0], shader)
        return self


def solid(name, color, rough=0.5, scan=True, **kw):
    """Normales Material. Sichtbar nur zwischen den Hoehen lo und hi, mit Leuchtkante."""
    m = Mat(name)
    sh = m.principled(color, rough, **kw)
    if scan:
        _, _, _, z = m.pos()
        lo, hi = m.dial("lo", -9), m.dial("hi", 9)
        near = m.math("MINIMUM", m.math("ABSOLUTE", m.math("SUBTRACT", z, lo)),
                      m.math("ABSOLUTE", m.math("SUBTRACT", z, hi)))
        edge = m.math("LESS_THAN", near, 0.014)
        sh = m.shader_mix(edge, sh, m.emission((0.5, 0.95, 1.0), 2.2))
        keep = m.math("MULTIPLY", m.math("GREATER_THAN", z, lo), m.math("LESS_THAN", z, hi))
        sh = m.shader_mix(keep, m.transparent(), sh)
    return m.finish(sh)


def glass(name="Glas", tint=(0.75, 0.93, 1.0), base=0.03, edge=0.8, scan=True):
    m = Mat(name, blended=True)
    m.m.use_backface_culling = True
    m.m.use_transparent_shadow = True
    f = m.math("POWER", m.facing(0.40), 2.2)
    fac = m.math("ADD", m.math("MULTIPLY", f, edge), base, clamp=True)
    body = m.principled(tint, 0.08, emit=tint, strength=0.35, coat=1.0)
    sh = m.shader_mix(fac, m.transparent(), body)
    g = m.node("BsdfGlossy")
    g.inputs["Roughness"].default_value = 0.12
    g.inputs[0].default_value = (0.07, 0.08, 0.09, 1)
    add = m.node("AddShader")
    m.put(add.inputs[0], sh)
    m.put(add.inputs[1], g.outputs[0])
    sh = add.outputs[0]
    if scan:
        _, _, _, z = m.pos()
        sh = m.shader_mix(m.math("GREATER_THAN", z, m.dial("ghi", -9)), m.transparent(), sh)
    return m.finish(sh)


def wave_level(m, x, y):
    """Wasserhoehe an jeder Stelle: Stand + Neigung + kleine Wellen."""
    lvl = m.dial("lvl", -9)
    a = m.math("ADD", lvl, m.math("MULTIPLY", x, m.dial("tilt", 0)))
    w1 = m.math("SINE", m.math("ADD", m.math("MULTIPLY", x, m.dial("freq", 26)), m.dial("ph", 0)))
    w2 = m.math("SINE", m.math("ADD", m.math("MULTIPLY", y, 31.0), m.math("MULTIPLY", m.dial("ph", 0), 1.3)))
    return m.math("ADD", a, m.math("MULTIPLY", m.math("ADD", w1, w2), m.dial("amp", 0.004)))


LIQUID = dict(wasser=((0.0, 0.16, 0.80), (0.03, 0.55, 1.0), (0.45, 0.88, 1.0)), blut=((0.45, 0.0, 0.01), (0.95, 0.05, 0.05), (1.0, 0.45, 0.4)),
              gelb=((0.75, 0.38, 0.0), (1.0, 0.75, 0.05), (1.0, 0.95, 0.5)), gruen=((0.02, 0.35, 0.03), (0.2, 0.85, 0.12), (0.7, 1.0, 0.5)),
              lava=((0.75, 0.08, 0.0), (1.0, 0.45, 0.02), (1.0, 0.9, 0.3)), lila=((0.2, 0.03, 0.5), (0.6, 0.2, 0.95), (0.85, 0.65, 1.0)))


def water_color(m, scale=1.0, kind="wasser"):
    """Blau mit hellem Rand und aufsteigenden Blasen."""
    f = m.facing(0.4)
    base = m.color_mix(f, LIQUID[kind][0], LIQUID[kind][1])
    g = m.node("NewGeometry")
    mp = m.node("Mapping")
    m.put(mp.inputs["Vector"], g.outputs["Position"])
    comb = m.node("CombineXYZ")
    m.put(comb.inputs[2], m.dial("rise", 0))
    m.put(mp.inputs["Location"], comb.outputs[0])
    vo = m.node("TexVoronoi")
    vo.inputs["Scale"].default_value = 22 * scale
    m.put(vo.inputs["Vector"], mp.outputs[0])
    bub = m.math("MULTIPLY", m.math("LESS_THAN", vo.outputs["Distance"], 0.17), 0.65)
    return m.color_mix(bub, base, LIQUID[kind][2])


def water(name="Wasser", scale=1.0, over=None, kind="wasser"):
    """Wasser bis zur Hoehe lvl. Rueckseiten zeigen die Oberflaeche (Deckel-Trick).
    over = Farbe/Normal-Funktion fuer den Teil ueber dem Wasser, sonst durchsichtig."""
    m = Mat(name)
    g, x, y, z = m.pos()
    lvl = wave_level(m, x, y)
    col = water_color(m, scale, kind)
    foam = m.math("LESS_THAN", m.math("SUBTRACT", lvl, z), m.dial("foam", 0.010))
    col = m.color_mix(foam, col, (0.75, 0.97, 1.0))
    body = m.principled(col, 0.12, emit=col, strength=0.38, coat=0.6)
    below = m.math("LESS_THAN", z, lvl)
    if over is None:
        top = m.emission((0.30, 0.80, 1.0) if kind == "wasser" else LIQUID[kind][2], 1.0)
        sh = m.shader_mix(g.outputs["Backfacing"], body, top)
        sh = m.shader_mix(below, m.transparent(), sh)
    else:
        sh = m.shader_mix(below, over(m), body)
    return m.finish(sh)


def eye_mat(iris=(0.10, 0.32, 0.12), skin=(0.85, 0.5, 0.34)):
    """Auge komplett im Shader: Iris, Pupille, Glanzpunkt, Lid."""
    m = Mat("Auge")
    tc = m.node("TexCoord")
    n = m.node("VectorMath", operation="NORMALIZE")
    m.put(n.inputs[0], tc.outputs["Object"])

    def dot(vec):
        d = m.node("VectorMath", operation="DOT_PRODUCT")
        m.put(d.inputs[0], n.outputs[0])
        m.put(d.inputs[1], vec)
        return d.outputs["Value"]

    look = m.node("CombineXYZ")
    m.put(look.inputs[0], m.dial("lx", 0))
    look.inputs[1].default_value = -1
    m.put(look.inputs[2], m.dial("lz", 0))
    ln = m.node("VectorMath", operation="NORMALIZE")
    m.put(ln.inputs[0], look.outputs[0])
    d = dot(ln.outputs[0])
    col = m.color_mix(m.math("GREATER_THAN", d, 0.80), (0.95, 0.95, 0.95), iris)
    col = m.color_mix(m.math("GREATER_THAN", d, 0.925), col, (0.01, 0.01, 0.012))
    col = m.color_mix(m.math("GREATER_THAN", dot(Vector((-0.28, -1, 0.38)).normalized()), 0.982), col, (1, 1, 1))
    s = m.node("SeparateXYZ")
    m.put(s.inputs[0], n.outputs[0])
    col = m.color_mix(m.math("GREATER_THAN", s.outputs[2], m.dial("lid", 0.85)), col, skin)
    return m.finish(m.principled(col, 0.15, emit=col, strength=0.15, coat=1.0))


def mouth_mat():
    m = Mat("Mund")
    tc = m.node("TexCoord")
    s = m.node("SeparateXYZ")
    m.put(s.inputs[0], tc.outputs["Object"])
    col = m.color_mix(m.math("GREATER_THAN", s.outputs[2], 0.45), (0.16, 0.01, 0.02), (0.95, 0.95, 0.93))
    col = m.color_mix(m.math("LESS_THAN", s.outputs[2], -0.45), col, (0.8, 0.18, 0.2))
    return m.finish(m.principled(col, 0.4))


# ---------- Formen ----------
def sphere_pts(c, r, n=14):
    rx, ry, rz = r if isinstance(r, tuple) else (r, r, r)
    pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        for j in range(2 * n):
            b = math.pi * j / n
            pts.append((c[0] + rx * math.sin(a) * math.cos(b), c[1] + ry * math.sin(a) * math.sin(b), c[2] + rz * math.cos(a)))
            if i in (0, n):
                break
    return pts


def hull_into(bm, pts):
    vs = [bm.verts.new(p) for p in pts]
    r = bmesh.ops.convex_hull(bm, input=vs)
    junk = [v for v in r["geom_interior"] + r["geom_unused"] if isinstance(v, bmesh.types.BMVert) and v.is_valid]
    bmesh.ops.delete(bm, geom=list(set(junk)), context="VERTS")


def blob(name, parts, voxel=0.009, smooth_it=6, floor=None):
    """Teile (Kapseln, Ellipsoide) zu einer weichen Haut verschmelzen.
    Teil = (p0, r0, p1, r1) oder (mitte, radius)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for p in parts:
        pts = sphere_pts(p[0], p[1])
        if len(p) == 4:
            pts += sphere_pts(p[2], p[3])
        hull_into(bm, pts)
    if floor is not None:
        for v in bm.verts:
            v.co.z = max(v.co.z, floor)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.5, smooth_it
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = new
    new.polygons.foreach_set("use_smooth", np.ones(len(new.polygons), bool))
    new.materials.clear()
    return o


def shrunk_copy(o, d, name):
    me = o.data.copy()
    n = len(me.vertices)
    co, no = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", no)
    me.vertices.foreach_set("co", co - no * d)
    me.update()
    return link(bpy.data.objects.new(name, me))


def ball(name, loc, r, mat, seg=32):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    o = link(bpy.data.objects.new(name, me))
    o.location = loc
    o.scale = r if isinstance(r, tuple) else (r, r, r)
    me.materials.append(mat.m)
    return o


def lathe(name, profile, mat, seg=64):
    """Drehkoerper aus (radius, z)-Punkten."""
    me = bpy.data.meshes.new(name)
    vs, fs = [], []
    for r, z in profile:
        vs += [(r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z) for k in range(seg)]
    for i in range(len(profile) - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            fs.append((a, b, b + seg, a + seg))
    me.from_pydata(vs, [], fs)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat.m)
    return link(bpy.data.objects.new(name, me))


def level_for(o, share, n=5000):
    """Hoehe (Welt-Z), unter der der Anteil `share` des Volumens liegt."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    tree = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])
    ev.to_mesh_clear()
    a = np.array(vs)
    lo, hi = a.min(0), a.max(0)
    rng = random.Random(4)
    zs = []
    while len(zs) < n:
        p = Vector([rng.uniform(lo[i], hi[i]) for i in range(3)])
        q, hits = p.copy(), 0
        while hits < 40:
            h = tree.ray_cast(q, Vector((0, 1, 0)))
            if h[0] is None:
                break
            hits += 1
            q = h[0] + Vector((0, 1e-5, 0))
        if hits % 2:
            zs.append(p.z)
    return float(np.quantile(zs, share))


# ---------- Figur ----------
ADULT = dict(ankle=(0.105, 0, 0.075), knee=(0.10, -0.01, 0.45), hip=(0.09, 0, 0.84), spine=0.88, chest=1.08, neck=1.34,
             head=(0, -0.01, 1.60), hr=(0.175, 0.17, 0.20), sho=(0.185, 0, 1.285), up=0.27, fo=0.25,
             r_leg=(0.088, 0.060, 0.043), r_arm=(0.056, 0.045, 0.036), foot=0.17, rf=0.046, hand=1.0, voxel=0.009)
BABY = dict(ankle=(0.075, 0, 0.05), knee=(0.075, -0.005, 0.135), hip=(0.065, 0, 0.235), spine=0.26, chest=0.34, neck=0.45,
            head=(0, -0.01, 0.60), hr=(0.165, 0.16, 0.165), sho=(0.10, 0, 0.415), up=0.105, fo=0.095,
            r_leg=(0.068, 0.054, 0.042), r_arm=(0.042, 0.038, 0.031), foot=0.085, rf=0.034, hand=0.62, voxel=0.006)
ARM_DIR = Vector((0.64, 0, -0.77)).normalized()


def joints(p):
    j = {}
    for s, n in ((1, "L"), (-1, "R")):
        fl = lambda v: Vector((v[0] * s, v[1], v[2]))
        d = Vector((ARM_DIR.x * s, 0, ARM_DIR.z))
        j["ankle" + n], j["knee" + n], j["hip" + n], j["sho" + n] = fl(p["ankle"]), fl(p["knee"]), fl(p["hip"]), fl(p["sho"])
        j["toe" + n] = fl((p["ankle"][0] + 0.02, -p["foot"] + 0.02, p["rf"]))
        j["elb" + n] = j["sho" + n] + d * p["up"]
        j["wri" + n] = j["elb" + n] + d * p["fo"]
        j["tip" + n] = j["wri" + n] + d * 0.16 * p["hand"]
    return j


def body_parts(p, grow=0.0, only=None):
    j, b = joints(p), p is BABY
    g = grow
    torso, arms, legs, head, feet, sleeves, pants = [], [], [], [], [], [], []
    if b:
        torso += [((0, 0.0, 0.245), (0.118 + g, 0.105 + g, 0.10 + g)), ((0, -0.012, 0.32), (0.112 + g, 0.105 + g, 0.11 + g)),
                  ((0, 0, 0.40), (0.105 + g, 0.08 + g, 0.06 + g))]
    else:
        for s in (1, -1):
            torso += [((0.055 * s, 0, 0.90), 0.108 + g, (0.075 * s, 0, 1.20), 0.112 + g),
                      ((0.06 * s, 0, 1.2), 0.11 + g, (0.15 * s, 0, 1.285), 0.066 + g)]
    nk = 0.052 if not b else 0.05
    head += [((0, 0, p["neck"] - 0.06), nk + g, (0, 0, p["head"][2] - 0.08), nk + g)]
    hx, hy, hz = p["hr"]
    c = p["head"]
    head += [(c, (hx + g, hy + g, hz + g)), ((0, c[1] - 0.02, c[2] - hz * 0.48), (hx * 0.74 + g, hy * 0.78 + g, hz * 0.56 + g)),
             ((0, c[1] - hy * 0.98, c[2] - hz * 0.16), (0.030, 0.034, 0.028) if not b else (0.02, 0.02, 0.018))]
    for s in (1, -1):
        head.append(((s * hx * 1.0, c[1] + 0.01, c[2] - hz * 0.12), (0.022, 0.034, 0.045)))
    for s, n in ((1, "L"), (-1, "R")):
        ra, rl = p["r_arm"], p["r_leg"]
        d = Vector((ARM_DIR.x * s, 0, ARM_DIR.z))
        arms += [(j["sho" + n], ra[0] + g, j["elb" + n], ra[1] + g), (j["elb" + n], ra[1] + g, j["wri" + n], ra[2] + g)]
        sleeves += [(j["sho" + n], ra[0] + g * 1.5, j["sho" + n].lerp(j["elb" + n], 0.55), ra[0] + g * 1.9)]
        h = p["hand"]
        side = Vector((0, 1, 0))
        w = j["wri" + n]
        arms.append((w + d * 0.02 * h, 0.036 * h, w + d * 0.07 * h, 0.040 * h))
        for k in range(4):
            off = side * (k - 1.5) * 0.023 * h
            ln = (0.135, 0.155, 0.16, 0.14)[k] * h
            arms.append((w + d * 0.07 * h + off, 0.0155 * h, w + d * ln + off * 1.25, 0.0135 * h))
        arms.append((w + d * 0.03 * h - side * 0.03 * h, 0.019 * h, w + d * 0.085 * h - side * 0.07 * h, 0.0155 * h))
        legs += [(j["hip" + n], rl[0] + g, j["knee" + n], rl[1] + g), (j["knee" + n], rl[1] + g, j["ankle" + n], rl[2] + g)]
        pants += [(j["hip" + n], rl[0] + g * 0.6, j["hip" + n].lerp(j["knee" + n], 0.72) + Vector((0.012 * s, 0, 0)), rl[0] - 0.006)]
        rf = p["rf"]
        feet += [((j["ankle" + n].x, 0.025, rf), rf + g, j["toe" + n], rf * 1.05 + g),
                 (j["ankle" + n], rl[2] + g, (j["ankle" + n].x, 0.0, rf), rf + g)]
    sets = dict(torso=torso, arms=arms, legs=legs, head=head, feet=feet, sleeves=sleeves, pants=pants)
    names = only or ("torso", "arms", "legs", "head", "feet")
    return [x for n in names for x in sets[n]]


class Human:
    def __init__(self, p=ADULT, shirt=(0.95, 0.30, 0.06), skin=(0.86, 0.50, 0.34), with_glass=True, clothed=True, face=True, hair="kurz", hair_col=(0.10, 0.045, 0.02), kind="wasser"):
        self.p, self.j = p, joints(p)
        self.hair, self.hair_col = hair, hair_col
        self.mats, self.objs = [], []
        self.rig = self._rig()
        self.body = blob("Koerper", body_parts(p), p["voxel"], floor=0.0)
        self._skin(self.body)
        self.clothes = []
        if with_glass:
            self.water_mat = water("Wasser", 1.0 if p is ADULT else 1.6, kind=kind)
            w = shrunk_copy(self.body, 0.006 if p is ADULT else 0.004, "Wasser")
            self._skin(w)
            w.data.materials.append(self.water_mat.m)
            self.water = w
            self.glass_mat = glass()
            gl = shrunk_copy(self.body, 0.0, "Glas")
            self._skin(gl)
            gl.data.materials.append(self.glass_mat.m)
            gl.visible_shadow = False
            self.glass = gl
            self.mats += [self.water_mat, self.glass_mat]
        if clothed:
            self._dress(shirt, skin)
        else:
            self.body.hide_render = True
        if face:
            self._face(skin)

    # -- Skelett
    def _rig(self):
        p, j = self.p, self.j
        arm = bpy.data.armatures.new("Rig")
        o = link(bpy.data.objects.new("Rig", arm))
        o.rotation_mode = "XYZ"
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        top = p["head"][2] + p["hr"][2]
        spec = [("spine", (0, 0, p["spine"]), (0, 0, p["chest"]), None), ("chest", (0, 0, p["chest"]), (0, 0, p["neck"]), "spine"),
                ("head", (0, 0, p["neck"] + 0.03), (0, 0, top), "chest")]
        for n in "LR":
            spec += [("arm" + n, j["sho" + n], j["elb" + n], "chest"), ("fore" + n, j["elb" + n], j["wri" + n], "arm" + n),
                     ("hand" + n, j["wri" + n], j["tip" + n], "fore" + n), ("leg" + n, j["hip" + n], j["knee" + n], None),
                     ("shin" + n, j["knee" + n], j["ankle" + n], "leg" + n), ("foot" + n, j["ankle" + n], j["toe" + n], "shin" + n)]
        for n, a, b, par in spec:
            e = arm.edit_bones.new(n)
            e.head, e.tail = a, b
            if par:
                e.parent = arm.edit_bones[par]
        bpy.ops.object.mode_set(mode="OBJECT")
        big = 0.10 if p is ADULT else 0.09
        rad = dict(spine=big, chest=big, head=0.15 if p is ADULT else 0.14)
        for n in "LR":
            rad.update({"arm" + n: p["r_arm"][0], "fore" + n: p["r_arm"][1], "hand" + n: 0.04 * p["hand"], "leg" + n: p["r_leg"][0],
                        "shin" + n: p["r_leg"][1], "foot" + n: p["rf"]})
        self.bones = [(n, Vector(a), Vector(b), rad[n]) for n, a, b, _ in spec]
        o.hide_render = True
        self.rest = {b.name: b.matrix_local.to_3x3() for b in arm.bones}
        return o

    def _skin(self, o):
        """Gewichte nach Abstand zum Knochen."""
        me = o.data
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        W = []
        for name, a, b, r in self.bones:
            a, d = np.array(a), np.array(b - a)
            t = np.clip(((co - a) @ d) / (d @ d), 0, 1)
            dist = np.linalg.norm(co - (a + t[:, None] * d), axis=1)
            w = 1 / np.maximum(dist / r, 0.35) ** 7
            if name[-1] == "L" and name != "spine":
                w = w * np.clip((co[:, 0] + 0.02) / 0.04, 0, 1)
            if name[-1] == "R":
                w = w * np.clip((0.02 - co[:, 0]) / 0.04, 0, 1)
            W.append(w)
        W = np.array(W)
        W[W < np.sort(W, axis=0)[-3]] = 0
        W /= W.sum(0)
        for k, (name, *_) in enumerate(self.bones):
            g = o.vertex_groups.new(name=name)
            q = np.round(W[k] * 50).astype(int)
            for v in range(1, 51):
                idx = np.nonzero(q == v)[0]
                if len(idx):
                    g.add(idx.tolist(), v / 50, "REPLACE")
        m = o.modifiers.new("Rig", "ARMATURE")
        m.object = self.rig
        o.parent = self.rig
        self.objs.append(o)

    def _cloth(self, name, parts, mat, **kw):
        o = blob(name, parts, self.p["voxel"], **kw)
        o.data.materials.append(mat.m)
        self._skin(o)
        self.mats.append(mat)
        self.clothes.append(o)
        return o

    def _haut_unterm_shirt(self):
        """Die Haut unter dem Shirt ist etwas schmaler, sonst blitzt sie an der Achsel durch, sobald der Arm hochgeht."""
        me = self.body.data
        co, no = (np.empty(len(me.vertices) * 3, np.float32) for _ in range(2))
        me.vertices.foreach_get("co", co)
        me.vertices.foreach_get("normal", no)
        co, no = co.reshape(-1, 3), no.reshape(-1, 3)
        weg = np.clip((co[:, 2] - 0.92) / 0.05, 0, 1) * np.clip((1.27 - co[:, 2]) / 0.05, 0, 1) * (np.abs(co[:, 0]) < 0.20)
        for n in "LR":
            a, b = np.array(self.j["sho" + n]), np.array(self.j["elb" + n])
            t = (co - a) @ (b - a) / ((b - a) @ (b - a))
            nah = np.linalg.norm(co - (a + np.clip(t, 0, 1)[:, None] * (b - a)), axis=1) < 0.09
            weg = np.maximum(weg, nah * np.clip((0.45 - t) / 0.15, 0, 1))
        me.vertices.foreach_set("co", (co - no * (weg * 0.018)[:, None]).ravel())
        me.update()

    def _dress(self, shirt, skin):
        p, baby = self.p, self.p is BABY
        sk = solid("Haut", skin, 0.55, sss=0.12)
        self.body.data.materials.append(sk.m)
        self.mats.append(sk)
        self.clothes.append(self.body)
        if baby:
            self._cloth("Windel", [((0, 0.0, 0.235), (0.135, 0.122, 0.085))] +
                        [(self.j["hip" + n], 0.083, self.j["hip" + n].lerp(self.j["knee" + n], 0.3), 0.082) for n in "LR"],
                        solid("Windel", (0.92, 0.95, 0.98), 0.8))
        else:
            self._haut_unterm_shirt()
            self._cloth("Shirt", body_parts(p, 0.016, ("torso", "sleeves")), solid("Shirt", shirt, 0.75))
            self._cloth("Hose", body_parts(p, 0.020, ("pants",)) + [((-0.055, 0, 0.885), 0.128, (0.055, 0, 0.885), 0.128)],
                        solid("Hose", (0.05, 0.09, 0.25), 0.8))
            self._cloth("Schuhe", body_parts(p, 0.014, ("feet",)), solid("Schuhe", (0.95, 0.95, 0.97), 0.4), floor=0.0)
        c, (hx, hy, hz) = Vector(p["head"]), p["hr"]
        rng, parts = random.Random(3), []
        if baby:
            parts = [(c + Vector((0.0, -0.02, hz * 1.0)), 0.018, c + Vector((0.03, -0.05, hz * 1.28)), 0.008),
                     (c + Vector((0.0, -0.01, hz * 1.0)), 0.016, c + Vector((-0.03, -0.03, hz * 1.24)), 0.007)]
        else:
            for i in range(150):
                z = 1 - 1.35 * (i + 0.5) / 150
                a = i * 2.39996
                q = math.sqrt(max(0, 1 - z * z))
                v = Vector((q * math.cos(a), q * math.sin(a), z))
                if v.z < 0.66 and v.y < 0.12:
                    continue
                r = rng.uniform(0.030, 0.044)
                parts.append((c + Vector((v.x * hx, v.y * hy, v.z * hz)), r))
            for i in range(9):
                x = -0.10 + i * 0.025
                parts.append((c + Vector((x, -0.100, hz * 0.90)), 0.034, c + Vector((x + 0.035, -0.14, hz * 1.12 + 0.02 * math.sin(i * 2))), 0.020))
        if self.hair == "lang" and not baby:
            for s in (1, -1):
                for i in range(5):
                    y = 0.02 + i * 0.03
                    parts.append((c + Vector((s * (0.165 - i * 0.012), y, 0.04)), 0.040, c + Vector((s * (0.160 - i * 0.02), y + 0.03, -0.30 - 0.01 * i)), 0.030))
            for i in range(7):
                parts.append((c + Vector((-0.12 + i * 0.04, 0.15, 0.03)), 0.045, c + Vector((-0.12 + i * 0.04, 0.155, -0.32)), 0.034))
        self._cloth("Haare", parts, solid("Haare", self.hair_col, 0.6), smooth_it=3)

    # -- Gesicht, haengt am Kopfknochen
    def _face(self, skin):
        p = self.p
        b = p is BABY
        c, (hx, hy, hz) = Vector(p["head"]), p["hr"]
        self.eye = eye_mat(skin=tuple(x * 0.92 for x in skin), iris=(0.12, 0.30, 0.55) if b else (0.16, 0.33, 0.10))
        er = 0.046 if not b else 0.040
        self.eyes = [ball("Auge", c + Vector((s * hx * 0.38, -hy * 0.80, hz * 0.10)), (er, er * 0.8, er * 1.12), self.eye) for s in (1, -1)]
        self.mouth = ball("Mund", c + Vector((0, -hy * 0.865, -hz * 0.50)), (0.045, 0.016, 0.02), mouth_mat())
        bm = solid("Brauen", (0.08, 0.035, 0.015) if not b else (0.45, 0.27, 0.15), 0.6, scan=False)
        for v in self.mouth.data.vertices:
            v.co.z += 0.95 * v.co.x ** 2 - 0.35
        self.brows = []
        for s in (1, -1):
            o = ball("Braue", c + Vector((s * hx * 0.40, -hy * 0.92, hz * 0.47)), (0.042, 0.012, 0.0095) if not b else (0.026, 0.008, 0.006), bm, 20)
            self.brows.append(o)
        bpy.context.view_layer.update()
        pb = self.rig.pose.bones["head"]
        inv = (self.rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))).inverted()
        self.home = {}
        for o in self.eyes + [self.mouth] + self.brows:
            o.parent, o.parent_type, o.parent_bone = self.rig, "BONE", "head"
            o.matrix_parent_inverse = inv
            self.home[o.name] = (o.location.copy(), o.scale.copy())
            self.objs.append(o)

    def face(self, look=(0, 0), blink=0.0, mouth=0.4, width=1.0, brow=0.0, angry=0.0):
        self.eye.set(lx=look[0], lz=look[1], lid=mix(0.85, -1.1, blink))
        loc, sc = self.home[self.mouth.name]
        self.mouth.scale = (sc.x * width, sc.y, sc.z * max(0.16, mouth * 1.6))
        for s, o in zip((1, -1), self.brows):
            loc, sc = self.home[o.name]
            o.location = loc + Vector((0, 0, brow * 0.03))
            o.rotation_euler = (0, s * math.radians(-2 + 6 * brow - angry * 25), 0)

    # -- Haltung: Winkel in Grad um die Weltachsen, links angegeben, rechts gespiegelt
    def pose(self, **a):
        for pb in self.rig.pose.bones:
            e = a.get(pb.name)
            if e is None and pb.name[-1] in "LR":
                e = a.get(pb.name[:-1])
                if e is not None and pb.name[-1] == "R":
                    e = (e[0], -e[1], -e[2])
            e = e or (0, 0, 0)
            R = Euler([math.radians(x) for x in e], "XYZ").to_matrix()
            B = self.rest[pb.name]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = (B.inverted() @ R @ B).to_quaternion()

    def place(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        self.rig.location = loc
        self.rig.rotation_euler = [math.radians(x) for x in rot]
        self.rig.scale = (scale,) * 3

    def set(self, **kw):
        for m in self.mats:
            m.set(**kw)

    def show(self, clothes=None, glass=None, water=None):
        if clothes is not None:
            for o in self.clothes:
                o.hide_render = not clothes
        if glass is not None:
            self.glass.hide_render = not glass
        if water is not None:
            self.water.hide_render = not water


def blink(T, every=2.7, off=0.4):
    x = (T + off) % every
    return max(0, 1 - abs(x - 0.09) / 0.09)


# ---------- Requisiten ----------
def bucket_parts(gm, metal):
    g = lathe("Eimer", [(0.0, 0.0), (0.10, 0.0), (0.145, 0.29)], gm)
    rim = lathe("Rand", [(0.140, 0.285), (0.152, 0.285), (0.154, 0.297), (0.140, 0.297), (0.140, 0.285)], metal)
    bot = lathe("Boden", [(0.0, -0.002), (0.104, -0.002), (0.106, 0.014), (0.1, 0.014)], metal)
    cu = bpy.data.curves.new("Henkel", "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", 0.005
    sp = cu.splines.new("POLY")
    sp.points.add(24)
    for i, pt in enumerate(sp.points):
        a = math.pi * i / 24
        pt.co = (0.15 * math.cos(a), -0.06 * math.sin(a) - 0.005, 0.28 - 0.115 * math.sin(a), 1)
    cu.materials.append(metal.m)
    h = link(bpy.data.objects.new("Henkel", cu))
    g.visible_shadow = False
    return [g, rim, bot, h]


def brain(scale=1.0):
    """Gehirn: Ellipsoide mit Windungen aus gefaltetem Rauschen."""
    parts = []
    for s in (1, -1):
        parts += [((s * 0.046, 0.0, 0.004), (0.062, 0.138, 0.082)), ((s * 0.045, -0.06, -0.01), (0.056, 0.075, 0.066)),
                  ((s * 0.070, -0.005, -0.038), (0.044, 0.085, 0.042))]
    o = blob("Gehirn", parts, 0.0026, smooth_it=14)
    me = o.data
    n = len(me.vertices)
    co, no = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", no)
    co, no = co.reshape(-1, 3), no.reshape(-1, 3)
    d = np.empty(n, np.float32)
    for i in range(n):
        v = Vector(co[i])
        warp = noise.noise_vector(v * 17) * 0.022
        a = noise.noise((v + warp) * 40 + Vector((7, 3, 1)))
        groove = math.exp(-(a / 0.10) ** 2)
        mid = math.exp(-(v.x / 0.006) ** 2) if v.z > -0.02 else 0
        d[i] = 0.004 - 0.0105 * groove - 0.012 * mid
    co += no * d[:, None]
    me.vertices.foreach_set("co", co.ravel())
    a = me.attributes.new("tiefe", "FLOAT", "POINT")
    a.data.foreach_set("value", np.clip((0.004 - d) / 0.0105, 0, 1))
    me.update()
    cer = blob("Kleinhirn", [((0.035, 0.095, -0.072), (0.045, 0.04, 0.032)), ((-0.035, 0.095, -0.072), (0.045, 0.04, 0.032)),
                             ((0, 0.04, -0.06), 0.022, (0, 0.055, -0.15), 0.014)], 0.003, smooth_it=6)

    def over(m):
        at = m.node("Attribute", attribute_name="tiefe")
        c = m.color_mix(at.outputs["Fac"], (0.95, 0.42, 0.42), (0.50, 0.08, 0.12))
        return m.principled(c, 0.35, sss=0.1, coat=0.5, emit=c, strength=0.08)

    mt = Mat("GehirnMat")
    g, x, y, z = mt.pos()
    lvl = wave_level(mt, x, y)
    at = mt.node("Attribute", attribute_name="tiefe")
    wc = mt.color_mix(at.outputs["Fac"], (0.03, 0.50, 1.0), (0.0, 0.08, 0.50))
    foam = mt.math("LESS_THAN", mt.math("SUBTRACT", lvl, z), mt.dial("foam", 0.003))
    wc = mt.color_mix(foam, wc, (0.8, 0.98, 1.0))
    wet = mt.principled(wc, 0.12, emit=wc, strength=0.40, coat=0.8)
    mt.finish(mt.shader_mix(mt.math("LESS_THAN", z, lvl), over(mt), wet))
    for q in (o, cer):
        q.data.materials.append(mt.m)
    cer.parent = o
    return o, mt


def bone():
    parts = [((0, 0, -0.42), 0.052, (0, 0, 0.42), 0.050), ((0, 0, -0.42), 0.054, (0, 0, -0.60), 0.088), ((0, 0, 0.42), 0.054, (0, 0, 0.60), 0.085)]
    for z in (-0.68, 0.68):
        for s in (1, -1):
            parts.append(((s * 0.088, 0, z), 0.102))
    o = blob("Knochen", parts, 0.009, smooth_it=10)

    def over(m):
        nz = m.node("TexNoise")
        nz.inputs["Scale"].default_value = 14
        c = m.color_mix(nz.outputs[0], (0.98, 0.90, 0.72), (0.80, 0.66, 0.44))
        bu = m.node("Bump")
        bu.inputs["Strength"].default_value = 0.12
        m.put(bu.inputs["Height"], nz.outputs[0])
        return m.principled(c, 0.45, normal=bu.outputs[0], coat=0.2)

    mt = water("KnochenWasser", 0.7, over)
    o.data.materials.append(mt.m)
    return o, mt


# ---------- Studio ----------
class Stage:
    def __init__(self, top=(0.04, 0.30, 0.90), low=(0.34, 0.70, 1.0), floor=(0.16, 0.50, 0.95), has_floor=True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = self.s = bpy.context.scene
        r = s.render
        r.engine = "BLENDER_EEVEE"
        r.resolution_x, r.resolution_y, r.fps = 1080, 1920, FPS
        r.use_persistent_data = True
        r.image_settings.file_format = "JPEG"
        r.image_settings.quality = 96
        s.view_settings.view_transform = "Standard"
        e = s.eevee
        e.taa_render_samples = 24
        e.use_raytracing = True
        e.use_shadows = True
        w = s.world = bpy.data.worlds.new("Himmel")
        nt = w.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*low, 1), (*top, 1)
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.30, 1.0
        nt.links.new(tc.outputs["Window"], sep.inputs[0])
        nt.links.new(sep.outputs[1], ramp.inputs[0])
        bg, amb, mx, lp = [nt.nodes.new("ShaderNode" + k) for k in ("Background", "Background", "MixShader", "LightPath")]
        nt.links.new(ramp.outputs[0], bg.inputs[0])
        amb.inputs[0].default_value = (0.72, 0.86, 1.0, 1)
        amb.inputs[1].default_value = 0.34
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
        nt.links.new(amb.outputs[0], mx.inputs[1])
        nt.links.new(bg.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        if has_floor:
            m = Mat("Boden")
            _, x, y, z = m.pos()
            d = m.math("SQRT", m.math("ADD", m.math("MULTIPLY", x, x), m.math("MULTIPLY", y, y)))
            fade = m.math("SUBTRACT", 1.0, m.math("DIVIDE", m.math("SUBTRACT", d, 1.0), 3.0), clamp=True)
            m.finish(m.shader_mix(fade, m.transparent(), m.principled(floor, 0.55)))
            me = bpy.data.meshes.new("Boden")
            me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
            me.materials.append(m.m)
            link(bpy.data.objects.new("Boden", me))
        self.light("SUN", (2.5, -3, 5), 2.1, (1, 0.95, 0.86), angle=0.12)
        self.light("AREA", (-2.6, -2.6, 2.0), 30, (0.75, 0.9, 1), size=2.5)
        self.light("AREA", (1.2, 2.6, 2.6), 110, (0.85, 0.95, 1), size=1.5)
        cd = bpy.data.cameras.new("Kamera")
        cd.sensor_fit, cd.clip_start = "VERTICAL", 0.01
        self.cam = link(bpy.data.objects.new("Kamera", cd))
        s.camera = self.cam
        self._bloom()

    def light(self, kind, loc, power, color, size=1.0, angle=0.1, aim=(0, 0, 0.9)):
        l = bpy.data.lights.new(kind, kind)
        l.energy, l.color = power, color
        if kind == "AREA":
            l.size = size
        if kind == "SUN":
            l.angle = angle
        o = link(bpy.data.objects.new(kind, l))
        o.location = loc
        o.rotation_euler = (Vector(loc) - Vector(aim)).to_track_quat("Z", "Y").to_euler()
        return o

    def _bloom(self):
        ng = bpy.data.node_groups.new("Finish", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl, gl, out = ng.nodes.new("CompositorNodeRLayers"), ng.nodes.new("CompositorNodeGlare"), ng.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Bloom"
        gl.inputs["Threshold"].default_value = 1.1
        gl.inputs["Strength"].default_value = 0.35
        gl.inputs["Size"].default_value = 0.5
        ng.links.new(rl.outputs[0], gl.inputs["Image"])
        ng.links.new(gl.outputs[0], out.inputs[0])
        self.s.compositing_node_group = ng

    def look(self, pos, at, height, roll=0):
        """Kamera an pos, Ziel at; height = sichtbare Hoehe am Ziel."""
        pos, at = Vector(pos), Vector(at)
        self.cam.location = pos
        q = (pos - at).to_track_quat("Z", "Y")
        self.cam.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
        self.cam.data.angle = 2 * math.atan(height / 2 / (pos - at).length)
