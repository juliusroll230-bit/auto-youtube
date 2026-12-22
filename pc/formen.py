"""Bausteine für alle Blender-Bilder: Farben, Grundformen und eine Sammlung fertiger Dinge aus diesen Formen.

Ein „Teil“ ist ein dict: {"form": "kiste", "pos": [x, y, z], "groesse": [b, t, h], "farbe": "rot", "dreh": [x, y, z in Grad], "leuchtet": true}.
x = rechts, y = nach hinten, z = nach oben, Boden bei z = 0, eine Figur ist 1.75 hoch und schaut nach vorn (-y).
Die Namen hier sind der Wortschatz der Skripte (pruefen.py). Ohne Blender importierbar, bpy wird erst beim Bauen geladen.
"""
import math

import basis

FARBEN = {
    "weiss": (0.92, 0.92, 0.90), "creme": (0.92, 0.78, 0.55), "schwarz": (0.03, 0.03, 0.04), "grau": (0.42, 0.44, 0.48), "hellgrau": (0.55, 0.58, 0.63),
    "rot": (0.80, 0.07, 0.07), "orange": (0.95, 0.33, 0.04), "gelb": (1.00, 0.68, 0.04), "gruen": (0.10, 0.50, 0.12), "hellgruen": (0.36, 0.72, 0.18),
    "tuerkis": (0.05, 0.58, 0.56), "blau": (0.05, 0.22, 0.75), "hellblau": (0.32, 0.66, 0.95), "lila": (0.36, 0.12, 0.62), "rosa": (0.95, 0.38, 0.55),
    "braun": (0.28, 0.13, 0.06), "holz": (0.50, 0.27, 0.11), "sand": (0.80, 0.56, 0.28), "haut": (0.96, 0.66, 0.46), "gold": (0.95, 0.62, 0.12), "wasser": (0.08, 0.42, 0.72),
}
FORMEN = ("kiste", "kugel", "zylinder", "kegel", "ring", "text")
METALL = {"gold"}
_netze, _stoffe = {}, {}


def leeren():
    """Nach read_factory_settings: alte Netze und Stoffe vergessen."""
    _netze.clear()
    _stoffe.clear()


def farbe(name):
    if isinstance(name, str) and name.startswith("#") and len(name) == 7:
        return tuple((int(name[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
    return FARBEN.get(name) or FARBEN["grau"]


def stoff(name, leuchtet=False):
    key = (name, leuchtet)
    if key not in _stoffe:
        f = farbe(name)
        if leuchtet:
            _stoffe[key] = basis.leuchten(f"L-{name}", f, 1.6)
        else:
            _stoffe[key], _ = basis.material(f"S-{name}", **{"Base Color": (*f, 1), "Roughness": 0.25 if name in METALL else 0.55,
                                             "Metallic": 0.9 if name in METALL else 0.0, "Coat Weight": 0.25, "Coat Roughness": 0.3})
    return _stoffe[key]


def netz(form, groesse=(1, 1, 1)):
    """Netz mit echter Größe (die Kanten bleiben so überall gleich rund)."""
    import bmesh
    import bpy
    b, t, h = (max(0.004, float(x)) for x in groesse)
    key = (form, round(b, 3), round(t, 3), round(h, 3))
    if key in _netze:
        return _netze[key]
    me = bpy.data.meshes.new(form)
    bm = bmesh.new()
    if form == "kugel":
        bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=22, radius=0.5)
    elif form == "ring":     # liegt flach, b = Durchmesser, h = Dicke
        n, k = 40, 12
        dick = h / max(b, 1e-6) / 2
        v = [[bm.verts.new(((0.5 - dick + dick * math.cos(q)) * math.cos(p), (0.5 - dick + dick * math.cos(q)) * math.sin(p), 0.5 * math.sin(q)))
              for q in (2 * math.pi * j / k for j in range(k))] for p in (2 * math.pi * i / n for i in range(n))]
        for i in range(n):
            for j in range(k):
                bm.faces.new((v[i][j], v[(i + 1) % n][j], v[(i + 1) % n][(j + 1) % k], v[i][(j + 1) % k]))
    elif form in ("zylinder", "kegel"):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=0.5, radius2=0.5 if form == "zylinder" else 0.02, depth=1)
    else:
        bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(b, t, h))
    if form in ("kiste", "zylinder", "kegel"):
        r = min(0.045, 0.22 * min(b, t, h))
        kanten = [e for e in bm.edges if form == "kiste" or (len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.7)]
        bmesh.ops.bevel(bm, geom=kanten, offset=r, segments=3, profile=0.6, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    if form != "kugel" and form != "ring":
        me.set_sharp_from_angle(angle=math.radians(42))
    _netze[key] = me
    return me


def teil(t, eltern=None, name="Teil"):
    """Baut ein Teil. Gibt das Blender-Objekt."""
    import bpy
    st = stoff(t.get("farbe", "grau"), bool(t.get("leuchtet")))
    g = t.get("groesse", [1, 1, 1])
    g = [g, g, g] if isinstance(g, (int, float)) else list(g)
    if t.get("form") == "text":
        o = basis.text(name, str(t.get("text", ""))[:40], g[2], (0, 0, 0), st)
        o.data.extrude = 0.01
        grund = math.pi / 2
    else:
        o = bpy.data.objects.new(name, netz(t.get("form", "kiste"), g))
        bpy.context.scene.collection.objects.link(o)
        if not o.data.materials:
            o.data.materials.append(st)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = st
        grund = 0
    d = t.get("dreh", [0, 0, 0])
    o.rotation_euler = (grund + math.radians(d[0]), math.radians(d[1]), math.radians(d[2]))
    o.location = t.get("pos", [0, 0, 0])
    if eltern:
        o.parent = eltern
    return o


def gruppe(teile, name="Ding", ort=(0, 0, 0), dreh=0.0, mass=1.0, eltern=None):
    """Mehrere Teile an einem leeren Objekt: so lassen sie sich zusammen bewegen."""
    import bpy
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location, e.scale, e.rotation_euler = ort, (mass,) * 3, (0, 0, math.radians(dreh))
    if eltern:
        e.parent = eltern
    for i, t in enumerate(teile):
        teil(t, e, f"{name}-{i}")
    return e


# --- fertige Dinge ----------------------------------------------------------------------------------------
def k(form, pos, groesse, farbe, dreh=None, leuchtet=False, text=None):
    t = {"form": form, "pos": pos, "groesse": groesse, "farbe": farbe}
    if dreh:
        t["dreh"] = dreh
    if leuchtet:
        t["leuchtet"] = True
    if text:
        t["text"] = text
    return t


def _tier(fell, bauch, ohren, schwanz=True):
    t = [k("kugel", [0, 0.12, 0.26], [0.30, 0.50, 0.28], fell), k("kugel", [0, -0.17, 0.46], [0.30, 0.28, 0.28], fell), k("kugel", [0, -0.30, 0.41], [0.15, 0.13, 0.11], bauch),
         k("kugel", [0, -0.37, 0.44], [0.05, 0.04, 0.04], "schwarz")]
    for x in (-0.09, 0.09):
        t += [k("zylinder", [x, -0.02, 0.09], [0.08, 0.08, 0.18], fell), k("zylinder", [x, 0.27, 0.09], [0.08, 0.08, 0.18], fell),
              k("kugel", [x * 0.75, -0.295, 0.52], [0.045, 0.03, 0.06], "schwarz")]
        t.append(k("kegel", [x, -0.14, 0.62], [0.11, 0.06, 0.15], fell) if ohren == "spitz" else k("kugel", [x * 1.65, -0.15, 0.46], [0.06, 0.12, 0.20], bauch))
    if schwanz:
        t.append(k("zylinder", [0, 0.42, 0.40], [0.05, 0.05, 0.26], fell, [-35, 0, 0]))
    return t


DINGE = {
    "ball": [k("kugel", [0, 0, 0.16], 0.32, "rot"), k("ring", [0, 0, 0.16], [0.335, 0.335, 0.05], "weiss", [20, 0, 0])],
    "ballon": [k("kugel", [0, 0, 1.0], [0.42, 0.42, 0.50], "rot"), k("kegel", [0, 0, 0.74], [0.08, 0.08, 0.06], "rot"), k("zylinder", [0, 0, 0.36], [0.012, 0.012, 0.72], "weiss")],
    "bank": [k("kiste", [0, 0, 0.42], [1.5, 0.42, 0.07], "holz"), k("kiste", [0, 0.20, 0.72], [1.5, 0.06, 0.34], "holz")] + [k("kiste", [x, 0, 0.2], [0.08, 0.38, 0.4], "schwarz") for x in (-0.6, 0.6)],
    "baum": [k("zylinder", [0, 0, 0.7], [0.26, 0.26, 1.4], "braun"), k("kugel", [0, 0, 2.0], [1.7, 1.7, 1.5], "gruen"), k("kugel", [0.5, -0.2, 1.7], [1.0, 1.0, 0.9], "hellgruen"), k("kugel", [-0.5, -0.1, 1.9], [1.0, 1.0, 0.9], "gruen")],
    "blume": [k("zylinder", [0, 0, 0.18], [0.03, 0.03, 0.36], "gruen"), k("kugel", [0, -0.02, 0.38], [0.09, 0.07, 0.09], "gelb")]
             + [k("kugel", [0.09 * math.cos(w), 0, 0.38 + 0.09 * math.sin(w)], [0.10, 0.05, 0.10], "rosa") for w in (i * math.pi / 3 for i in range(6))],
    "brief": [k("kiste", [0, 0, 0.14], [0.40, 0.03, 0.27], "creme"), k("kugel", [0, -0.02, 0.14], [0.07, 0.02, 0.07], "rot")],
    "buch": [k("kiste", [0, 0, 0.17], [0.27, 0.09, 0.34], "blau"), k("kiste", [0.015, 0, 0.17], [0.25, 0.07, 0.31], "creme")],
    "eis": [k("kegel", [0, 0, 0.16], [0.18, 0.18, 0.32], "sand", [180, 0, 0]), k("kugel", [0, 0, 0.36], 0.21, "rosa"), k("kugel", [0, 0, 0.50], 0.17, "creme")],
    "ente": [k("kugel", [0, 0.04, 0.16], [0.26, 0.38, 0.24], "gelb"), k("kugel", [0, -0.14, 0.35], 0.20, "gelb"), k("kegel", [0, -0.27, 0.34], [0.09, 0.09, 0.10], "orange", [90, 0, 0]),
             k("kugel", [-0.06, -0.225, 0.39], 0.035, "schwarz"), k("kugel", [0.06, -0.225, 0.39], 0.035, "schwarz")],
    "fernrohr": [k("zylinder", [0, -0.1, 1.0], [0.16, 0.16, 0.7], "gold", [70, 0, 0])] + [k("zylinder", [0.18 * math.cos(w), 0.18 * math.sin(w), 0.48], [0.04, 0.04, 1.0], "holz", [12 * math.sin(w), -12 * math.cos(w), 0]) for w in (0.5, 2.6, 4.7)],
    "fisch": [k("kugel", [0, 0, 0.14], [0.42, 0.13, 0.22], "orange"), k("kegel", [0.25, 0, 0.14], [0.20, 0.05, 0.16], "orange", [0, -90, 0]), k("kugel", [-0.14, -0.055, 0.17], 0.04, "schwarz")],
    "geschenk": [k("kiste", [0, 0, 0.2], [0.42, 0.42, 0.4], "rot"), k("kiste", [0, 0, 0.2], [0.10, 0.43, 0.41], "gold"), k("kiste", [0, 0, 0.2], [0.43, 0.10, 0.41], "gold"), k("kugel", [-0.08, 0, 0.45], [0.16, 0.08, 0.11], "gold"), k("kugel", [0.08, 0, 0.45], [0.16, 0.08, 0.11], "gold")],
    "glocke": [k("kegel", [0, 0, 0.22], [0.44, 0.44, 0.42], "gold"), k("ring", [0, 0, 0.04], [0.46, 0.46, 0.08], "gold"), k("kugel", [0, 0, 0.0], 0.10, "braun"), k("kugel", [0, 0, 0.45], 0.10, "gold")],
    "giesskanne": [k("zylinder", [0, 0, 0.16], [0.28, 0.28, 0.30], "tuerkis"), k("zylinder", [-0.24, 0, 0.22], [0.05, 0.05, 0.34], "tuerkis", [0, -45, 0]), k("ring", [0.16, 0, 0.18], [0.26, 0.26, 0.04], "tuerkis", [90, 0, 0])],
    "haus": [k("kiste", [0, 0, 1.0], [2.2, 1.8, 2.0], "gelb"), k("kegel", [0, 0, 2.55], [3.0, 2.6, 1.2], "rot"), k("kiste", [0, -0.91, 0.55], [0.55, 0.06, 1.1], "braun")]
            + [k("kiste", [x, -0.91, 1.25], [0.48, 0.05, 0.48], "hellblau") for x in (-0.68, 0.68)],
    "huhn": [k("kugel", [0, 0.03, 0.24], [0.28, 0.36, 0.30], "weiss"), k("kugel", [0, -0.13, 0.44], [0.17, 0.17, 0.20], "weiss"), k("kegel", [0, -0.24, 0.43], [0.05, 0.05, 0.08], "orange", [90, 0, 0]),
             k("kugel", [0, -0.12, 0.55], [0.04, 0.13, 0.08], "rot"), k("kugel", [-0.055, -0.20, 0.47], 0.03, "schwarz"), k("kugel", [0.055, -0.20, 0.47], 0.03, "schwarz"),
             k("zylinder", [-0.06, 0.02, 0.06], [0.025, 0.025, 0.14], "orange"), k("zylinder", [0.06, 0.02, 0.06], [0.025, 0.025, 0.14], "orange")],
    "hund": _tier("holz", "creme", "haengend"),
    "katze": _tier("orange", "weiss", "spitz"),
    "hut": [k("zylinder", [0, 0, 0.03], [0.52, 0.52, 0.04], "schwarz"), k("zylinder", [0, 0, 0.19], [0.32, 0.32, 0.30], "schwarz"), k("zylinder", [0, 0, 0.08], [0.33, 0.33, 0.06], "rot")],
    "kiste": [k("kiste", [0, 0, 0.24], [0.56, 0.46, 0.46], "holz"), k("kiste", [0, -0.235, 0.24], [0.56, 0.02, 0.07], "braun"), k("kiste", [0, 0, 0.47], [0.60, 0.50, 0.05], "braun")],
    "koffer": [k("kiste", [0, 0, 0.24], [0.62, 0.22, 0.42], "braun"), k("ring", [0, 0, 0.47], [0.20, 0.20, 0.04], "schwarz", [90, 0, 0]), k("kiste", [-0.18, -0.115, 0.24], [0.05, 0.02, 0.43], "gold"), k("kiste", [0.18, -0.115, 0.24], [0.05, 0.02, 0.43], "gold")],
    "kuchen": [k("zylinder", [0, 0, 0.10], [0.50, 0.50, 0.20], "holz"), k("zylinder", [0, 0, 0.22], [0.52, 0.52, 0.06], "rosa"), k("zylinder", [0, 0, 0.33], [0.32, 0.32, 0.16], "creme"), k("zylinder", [0, 0, 0.47], [0.03, 0.03, 0.13], "weiss"), k("kugel", [0, 0, 0.57], [0.05, 0.05, 0.09], "gelb", leuchtet=True)],
    "kuh": [k("kugel", [0, 0.2, 0.85], [0.75, 1.25, 0.75], "weiss"), k("kugel", [0.2, 0.05, 1.0], [0.42, 0.5, 0.42], "schwarz"), k("kugel", [-0.24, 0.45, 0.95], [0.36, 0.46, 0.40], "schwarz"), k("kugel", [0, -0.55, 1.15], [0.45, 0.50, 0.46], "weiss"),
            k("kugel", [0, -0.78, 1.05], [0.36, 0.22, 0.26], "rosa"), k("kugel", [-0.13, -0.76, 1.24], 0.07, "schwarz"), k("kugel", [0.13, -0.76, 1.24], 0.07, "schwarz")]
           + [k("zylinder", [x, y, 0.28], [0.16, 0.16, 0.56], "weiss") for x in (-0.22, 0.22) for y in (-0.15, 0.6)],
    "laterne": [k("zylinder", [0, 0, 1.3], [0.09, 0.09, 2.6], "schwarz"), k("kugel", [0, 0, 2.7], 0.34, "creme", leuchtet=True), k("kegel", [0, 0, 2.92], [0.40, 0.40, 0.18], "schwarz"), k("zylinder", [0, 0, 0.06], [0.26, 0.26, 0.12], "schwarz")],
    "leiter": [k("kiste", [x, 0, 1.0], [0.06, 0.06, 2.0], "holz") for x in (-0.22, 0.22)] + [k("kiste", [0, 0, 0.25 + 0.3 * i], [0.44, 0.05, 0.05], "holz") for i in range(6)],
    "megafon": [k("kegel", [0, -0.16, 0.16], [0.36, 0.36, 0.42], "rot", [-90, 0, 0]), k("ring", [0, -0.37, 0.16], [0.38, 0.38, 0.05], "weiss", [90, 0, 0]), k("zylinder", [0, 0.06, 0.02], [0.05, 0.05, 0.18], "schwarz")],
    "muenze": [k("zylinder", [0, 0, 0.17], [0.34, 0.34, 0.05], "gold", [90, 0, 0]), k("ring", [0, 0, 0.17], [0.36, 0.36, 0.05], "gold", [90, 0, 0])],
    "pflanze": [k("kegel", [0, 0, 0.12], [0.28, 0.28, 0.26], "orange", [180, 0, 0]), k("kugel", [0, 0, 0.36], [0.30, 0.30, 0.30], "gruen"), k("kugel", [0.10, 0, 0.50], [0.20, 0.20, 0.24], "hellgruen"), k("kugel", [-0.10, 0, 0.48], [0.18, 0.18, 0.22], "gruen")],
    "pizza": [k("zylinder", [0, 0, 0.03], [0.60, 0.60, 0.05], "sand"), k("zylinder", [0, 0, 0.05], [0.52, 0.52, 0.04], "gelb")] + [k("zylinder", [0.16 * math.cos(w), 0.16 * math.sin(w), 0.075], [0.10, 0.10, 0.02], "rot") for w in (0.3, 1.6, 2.8, 4.1, 5.3)],
    "radio": [k("kiste", [0, 0, 0.17], [0.52, 0.18, 0.34], "rot"), k("zylinder", [-0.12, -0.09, 0.17], [0.20, 0.20, 0.03], "schwarz", [90, 0, 0]), k("kiste", [0.13, -0.09, 0.22], [0.16, 0.02, 0.08], "creme"), k("zylinder", [0.2, 0, 0.45], [0.015, 0.015, 0.26], "hellgrau", [0, 15, 0])],
    "regenschirm": [k("kegel", [0, 0, 1.05], [1.15, 1.15, 0.34], "rot"), k("zylinder", [0, 0, 0.55], [0.03, 0.03, 1.1], "braun")],
    "schild": [k("zylinder", [0, 0, 0.55], [0.07, 0.07, 1.1], "holz"), k("kiste", [0, -0.05, 1.15], [1.0, 0.07, 0.56], "creme"), k("text", [0, -0.10, 1.15], [0, 0, 0.26], "schwarz", text="NO!")],
    "schuh": [k("kugel", [0, -0.06, 0.08], [0.17, 0.34, 0.15], "rot"), k("zylinder", [0, 0.06, 0.15], [0.14, 0.14, 0.12], "rot"), k("kiste", [0, -0.05, 0.02], [0.17, 0.36, 0.04], "weiss")],
    "stern": [k("kugel", [0, 0, 0.3], 0.26, "gelb", leuchtet=True)] + [k("kegel", [0.18 * math.cos(w), 0, 0.3 + 0.18 * math.sin(w)], [0.16, 0.10, 0.22], "gelb", [0, 90 - math.degrees(w), 0], True) for w in (math.pi / 2 + i * 2 * math.pi / 5 for i in range(5))],
    "stuhl": [k("kiste", [0, 0, 0.42], [0.46, 0.46, 0.06], "holz"), k("kiste", [0, 0.21, 0.78], [0.46, 0.05, 0.62], "holz")] + [k("zylinder", [x, y, 0.2], [0.05, 0.05, 0.4], "holz") for x in (-0.18, 0.18) for y in (-0.18, 0.18)],
    "telefon": [k("kiste", [0, 0, 0.17], [0.17, 0.03, 0.34], "schwarz"), k("kiste", [0, -0.017, 0.17], [0.15, 0.01, 0.30], "hellblau", leuchtet=True)],
    "tisch": [k("kiste", [0, 0, 0.74], [1.3, 0.75, 0.07], "holz")] + [k("zylinder", [x, y, 0.36], [0.08, 0.08, 0.72], "braun") for x in (-0.55, 0.55) for y in (-0.28, 0.28)],
    "topf": [k("zylinder", [0, 0, 0.15], [0.42, 0.42, 0.28], "hellgrau"), k("zylinder", [0, 0, 0.31], [0.44, 0.44, 0.04], "grau"), k("kugel", [0, 0, 0.36], 0.07, "schwarz")],
    "uhr": [k("zylinder", [0, 0, 0.30], [0.60, 0.60, 0.10], "gold", [90, 0, 0]), k("zylinder", [0, -0.05, 0.30], [0.52, 0.52, 0.03], "weiss", [90, 0, 0]), k("kiste", [0, -0.075, 0.39], [0.03, 0.02, 0.19], "schwarz"), k("kiste", [0.06, -0.075, 0.30], [0.14, 0.02, 0.03], "schwarz")],
    "wolke": [k("kugel", [0, 0, 0.3], [0.9, 0.6, 0.6], "weiss"), k("kugel", [-0.45, 0, 0.22], [0.6, 0.45, 0.42], "weiss"), k("kugel", [0.45, 0, 0.24], [0.66, 0.5, 0.46], "weiss")],
    "auto": [k("kiste", [0, 0, 0.45], [2.4, 1.1, 0.5], "rot"), k("kiste", [-0.1, 0, 0.88], [1.3, 1.0, 0.5], "hellblau"), k("kiste", [-0.1, 0, 1.14], [1.2, 1.02, 0.08], "rot"), k("kugel", [1.2, -0.35, 0.5], [0.1, 0.2, 0.2], "creme", leuchtet=True)]
            + [k("zylinder", [x, y, 0.24], [0.48, 0.48, 0.2], "schwarz", [90, 0, 0]) for x in (-0.72, 0.72) for y in (-0.52, 0.52)],
}
