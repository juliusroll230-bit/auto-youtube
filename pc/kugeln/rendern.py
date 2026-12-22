"""Kugel-Mühle in Blender rendern: große Glaskugel, Zahnrad, kleine Kugeln, Zähler, Knall. Ein Startwert = ein Video.

Auf dem PC (Blender 5.3, Grafikkarte):
    blender -b --factory-startup -P rendern.py -- --seed 12 --aus C:\\Videos\\kugeln
Zum Testen ohne Grafikkarte (pip install bpy numpy):
    python rendern.py --seed 12 --aus ordner --motor cycles --breite 540 --proben 12

Schreibt <aus>/<name>.mp4 und <aus>/<name>.json (Titel, Beschreibung, Tags für abgeben.py). Bricht das Rendern ab, macht der
nächste Aufruf beim letzten fertigen Bild weiter. Alles selbst gebaut, keine fremden Bilder, Töne oder Modelle.
"""
import colorsys
import json
import math
import os
import shutil
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER)]
import numpy as np  # noqa: E402

import basis  # noqa: E402
import simulation  # noqa: E402
import texte  # noqa: E402
import ton  # noqa: E402
from basis import kugel_netz as _kugel_netz, leuchten as _leuchten, material as _material, objekt as _objekt, text as _text  # noqa: E402

# name: Hintergrund Mitte / Rand, Zahnrad (Farbe, Metall), Farbton Start, Farbton je Teilung, Sättigung, Hell, Kugel-Metall
FARBEN = {
    "bonbon": ((0.16, 0.05, 0.30), (0.02, 0.01, 0.06), (1.00, 0.62, 0.12, 1.0), 0.93, 0.070, 0.80, 1.00, 0.0),
    "neon": ((0.02, 0.08, 0.22), (0.00, 0.01, 0.04), (0.75, 0.80, 0.90, 1.0), 0.50, 0.055, 0.90, 1.00, 0.0),
    "lava": ((0.26, 0.05, 0.02), (0.04, 0.01, 0.01), (0.20, 0.20, 0.24, 1.0), 0.14, -0.020, 0.95, 1.00, 0.0),
    "ozean": ((0.01, 0.20, 0.24), (0.00, 0.03, 0.06), (1.00, 0.35, 0.22, 0.2), 0.42, 0.035, 0.75, 1.00, 0.0),
    "gold": ((0.09, 0.08, 0.10), (0.01, 0.01, 0.01), (0.90, 0.16, 0.20, 0.6), 0.10, 0.006, 0.72, 1.00, 1.0),
    "wiese": ((0.10, 0.28, 0.10), (0.01, 0.06, 0.03), (1.00, 0.95, 0.90, 0.1), 0.20, 0.120, 0.78, 1.00, 0.0),
}


def argumente():
    return basis.argumente(seed=dict(type=int, default=1), sprache=dict(choices=["en", "de"], default="en"), farben=dict(choices=list(FARBEN)),
                           melodie=dict(choices=list(ton.MELODIEN)))


# --- Material ---------------------------------------------------------------------------------------------
def _kugel_material(metall):
    m, b = _material("Kugel", **{"Roughness": 0.16, "Metallic": 0.9 * metall, "Coat Weight": 0.6, "Coat Roughness": 0.05,
                                "Specular IOR Level": 0.6, "Emission Strength": 0.10})
    n = m.node_tree
    i = n.nodes.new("ShaderNodeObjectInfo")
    n.links.new(i.outputs["Color"], b.inputs["Base Color"])
    n.links.new(i.outputs["Color"], b.inputs["Emission Color"])
    return m


def _glas(name, rand, innen):
    """Glas ohne Lichtbrechung (schnell und klar): in der Mitte durchsichtig, am Rand hell."""
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    aus = n.nodes.new("ShaderNodeOutputMaterial")
    mix = n.nodes.new("ShaderNodeMixShader")
    klar = n.nodes.new("ShaderNodeBsdfTransparent")
    glanz = n.nodes.new("ShaderNodeBsdfPrincipled")
    glanz.inputs["Base Color"].default_value = (*rand, 1)
    glanz.inputs["Roughness"].default_value = 0.05
    glanz.inputs["Emission Color"].default_value = (*rand, 1)
    glanz.inputs["Emission Strength"].default_value = 0.55
    lage = n.nodes.new("ShaderNodeLayerWeight")
    lage.inputs["Blend"].default_value = 0.5
    kurve = n.nodes.new("ShaderNodeMapRange")
    kurve.inputs["From Min"].default_value = 0.62
    kurve.inputs["From Max"].default_value = 1.0
    kurve.inputs["To Min"].default_value = innen
    kurve.inputs["To Max"].default_value = 0.85
    n.links.new(lage.outputs["Facing"], kurve.inputs["Value"])
    n.links.new(kurve.outputs["Result"], mix.inputs["Fac"])
    n.links.new(klar.outputs[0], mix.inputs[1])
    n.links.new(glanz.outputs[0], mix.inputs[2])
    n.links.new(mix.outputs[0], aus.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


# --- Bauteile ---------------------------------------------------------------------------------------------
def _scheibe(name, umriss, dicke):
    """Prisma aus einem Umriss in der Ebene x/z (Liste von Punkten), Dicke in y, mit gebrochener Kante."""
    import bmesh
    import bpy
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vorn = [bm.verts.new((x, -dicke / 2, z)) for x, z in umriss]
    f = bm.faces.new(vorn)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, dicke, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return me


def _zahnrad(m, farbe):
    import bpy
    mat, _ = _material("Zahnrad", **{"Base Color": (*farbe[:3], 1), "Metallic": farbe[3], "Roughness": 0.27, "Coat Weight": 0.3})
    dunkel, _ = _material("Nabe", **{"Base Color": (*[c * 0.35 for c in farbe[:3]], 1), "Metallic": farbe[3], "Roughness": 0.4})
    w = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    g = m.profil(w) - 0.006
    rad = _objekt("Zahnrad", _scheibe("Zahnrad", list(zip(g * np.cos(w), g * np.sin(w))), 0.24), mat)
    b = rad.modifiers.new("Kante", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = 0.018, 3, "ANGLE", math.radians(50)
    kreis = np.linspace(0, 2 * math.pi, 48, endpoint=False)

    def deckel(name, x, z, r, dicke, material):
        o = _objekt(name, _scheibe(name, [(r * math.cos(a), r * math.sin(a)) for a in kreis], dicke), material)
        o.location = (x, 0, z)
        o.parent = rad
        k = o.modifiers.new("Kante", "BEVEL")
        k.width, k.segments, k.limit_method = 0.01, 2, "ANGLE"
        return o
    deckel("Ring", 0, 0, 0.300, 0.252, dunkel)
    deckel("Scheibe", 0, 0, 0.275, 0.262, mat)
    for i in range(5):
        a = i * 2 * math.pi / 5
        deckel(f"Loch{i}", 0.175 * math.cos(a), 0.175 * math.sin(a), 0.055, 0.270, dunkel)
    deckel("Nabe", 0, 0, 0.075, 0.300, dunkel)
    deckel("Achse", 0, 0, 0.045, 0.330, mat)
    rad.location = (0, 0, m.gz)
    bpy.context.view_layer.update()
    return rad


class Scherben:
    """Die große Kugel zerspringt: jedes Dreieck der Hülle fliegt und dreht sich für sich."""

    def __init__(self, rng, material):
        import bmesh
        import bpy
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        dreieck = np.array([[v.co[:] for v in f.verts] for f in bm.faces])
        bm.free()
        dreieck = dreieck[rng.random(len(dreieck)) < 0.55]
        n = len(dreieck)
        self.mitte = dreieck.mean(1)
        self.rest = (dreieck - self.mitte[:, None]) * rng.uniform(0.5, 1.15, n)[:, None, None]
        self.weg = self.mitte * rng.uniform(1.6, 4.4, n)[:, None] + rng.normal(0, 0.35, (n, 3))
        achse = rng.normal(0, 1, (n, 3))
        self.achse = achse / np.linalg.norm(achse, axis=1)[:, None]
        self.dreh = rng.uniform(3, 14, n)
        me = bpy.data.meshes.new("Scherben")
        me.from_pydata([tuple(v) for v in dreieck.reshape(-1, 3)], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)])
        self.me = me
        self.o = _objekt("Scherben", me, material)

    def setzen(self, weg):
        """weg = zurückgelegte Zeit seit dem Knall (Zeitlupe schon eingerechnet)."""
        w = (self.dreh * weg)[:, None, None]
        k = self.achse[:, None, :]
        v = self.rest
        gedreht = v * np.cos(w) + np.cross(np.broadcast_to(k, v.shape), v) * np.sin(w) + k * (v * k).sum(-1, keepdims=True) * (1 - np.cos(w))
        ort = self.mitte + self.weg * weg
        ort[:, 2] += 1.1 * simulation.G * weg * weg
        self.me.vertices.foreach_set("co", (gedreht + ort[:, None]).astype("f4").ravel())
        self.me.update()


# --- Szene ------------------------------------------------------------------------------------------------
class Szene:
    def __init__(self, a, m, bilder, ereignisse, farben, haken):
        import bpy
        self.a, self.m, self.bilder, self.e = a, m, bilder, ereignisse
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.s = s = bpy.context.scene
        mitte, rand, rad, h0, dh, satt, hell, metall = FARBEN[farben]
        self.ton = (h0, dh, satt, hell)
        welt = bpy.data.worlds.new("Welt")
        s.world = welt
        welt.use_nodes = True
        welt.node_tree.nodes["Background"].inputs[0].default_value = (*[0.5 * c + 0.05 for c in mitte], 1)
        welt.node_tree.nodes["Background"].inputs[1].default_value = 0.7
        self._hintergrund(mitte, rand)
        self._licht()
        cam = bpy.data.cameras.new("Kamera")
        cam.lens, cam.sensor_width, cam.sensor_fit = 100, 36, "HORIZONTAL"
        self.cam = _objekt("Kamera", cam)
        self.cam.rotation_euler = (math.pi / 2, 0, 0)
        s.camera = self.cam
        weiss = _leuchten("Schrift", (1, 1, 1), 1.0)
        gelb = _leuchten("Zahl", (1.0, 0.86, 0.22), 1.0)
        self.zahl = _text("Zahl", "1", 0.44, (0, -1.05, 1.13), gelb)
        self.haken = _text("Haken", haken, 0.128, (0, -1.05, 1.41), weiss, breit=1.7)
        self.rad = _zahnrad(m, rad)
        self.glas = _objekt("Glas", _kugel_netz("Glas", 96, 64), _glas("Glas", (0.80, 0.90, 1.0), 0.03))
        self.glas.scale = (1.022,) * 3
        self.scherben = Scherben(np.random.default_rng(a.seed + 99), _glas("Scherbe", (0.85, 0.94, 1.0), 0.45))
        netz = _kugel_netz("Kugel")
        netz.materials.append(_kugel_material(metall))
        self.kugeln = [_objekt(f"K{i}", netz) for i in range(ereignisse["n"])]
        rng = np.random.default_rng(a.seed + 7)
        self.tiefe = rng.uniform(-0.05, 0.05, ereignisse["n"])
        blitz = bpy.data.lights.new("Blitz", "POINT")
        blitz.color, blitz.shadow_soft_size = (1.0, 0.85, 0.6), 0.5
        self.blitz = _objekt("Blitz", blitz)
        self.zuletzt = None

    def _hintergrund(self, mitte, rand):
        import bpy
        mat = _leuchten("Hintergrund", mitte, 1.0)
        n = mat.node_tree
        e = next(x for x in n.nodes if x.type == "EMISSION")
        ko, gr, ra = n.nodes.new("ShaderNodeTexCoord"), n.nodes.new("ShaderNodeTexGradient"), n.nodes.new("ShaderNodeValToRGB")
        gr.gradient_type = "SPHERICAL"
        ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = (*rand, 1), (*mitte, 1)
        n.links.new(ko.outputs["Object"], gr.inputs[0])
        n.links.new(gr.outputs[0], ra.inputs[0])
        n.links.new(ra.outputs[0], e.inputs["Color"])
        me = bpy.data.meshes.new("Wand")
        me.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
        o = _objekt("Wand", me, mat)
        o.location, o.scale = (0, 5, 0), (6, 1, 6)

    def _licht(self):
        import bpy
        for name, ort, staerke, groesse, farbe in (("Haupt", (-2.6, -4.5, 3.8), 330, 2.6, (1, 0.97, 0.92)), ("Fuell", (3.4, -4.0, 0.6), 130, 3.0, (0.75, 0.85, 1)),
                                                   ("Kante", (1.5, 2.6, 3.2), 260, 1.6, (1, 1, 1)), ("Unten", (0, -2.5, -3.4), 60, 2.5, (1, 0.8, 0.9))):
            l = bpy.data.lights.new(name, "AREA")
            l.energy, l.size, l.color = staerke, groesse, farbe
            o = _objekt(name, l)
            o.location = ort
            from mathutils import Vector
            o.rotation_euler = (-Vector(ort)).to_track_quat("-Z", "Y").to_euler()

    def bild(self, k):
        """Stellt alles auf Bild k (ab 0)."""
        b = self.bilder[k]
        h0, dh, satt, hell = self.ton
        n = b["n"]
        for i, o in enumerate(self.kugeln):
            weg = i >= n
            if o.hide_render != weg:
                o.hide_render = weg
            if weg:
                continue
            r, st = float(b["r"][i]), float(b["stauch"][i])
            tiefe = self.tiefe[i] if b["phase"] < 2 else 0.0
            o.location = (float(b["p"][i, 0]), float(b["p"][i, 1]) + tiefe, float(b["p"][i, 2]))
            o.rotation_euler = (0, -float(b["achse"][i]), 0)
            quer = r / math.sqrt(st)
            o.scale = (r * st, quer, quer)
            o.color = (*[c ** 2.2 for c in colorsys.hsv_to_rgb((h0 + dh * float(b["farbe"][i])) % 1.0, satt, hell)], 1)
        self.rad.rotation_euler = (0, -b["winkel"], 0)
        knall = b["phase"] == 2
        self.glas.hide_render = knall
        self.scherben.o.hide_render = not knall
        weg = 0.0
        if knall:
            for j in range(int(round(b["seit"] * self.a.fps))):
                weg += (0.30 + 0.70 * min(1.0, j / self.a.fps / 0.75) ** 2) / self.a.fps
            self.scherben.setzen(weg)
            self.rad.location = (0, -0.6 * weg, self.m.gz + 0.8 * weg - 3.4 * weg * weg)
        self.blitz.data.energy = 900 * math.exp(-7 * b["seit"]) if knall else 260 * b["zittern"]
        # Zähler: springt kurz auf, wenn eine Kugel dazukommt
        neu = str(n)
        if self.zahl.data.body != neu:
            self.zahl.data.body = neu
        letzte = max((t for t, _, _ in self.e["teilungen"] if t <= b["t"]), default=-9)
        self.zahl.scale = (1 + 0.16 * math.exp(-11 * (b["t"] - letzte)),) * 3
        self.haken.hide_render = b["phase"] > 0
        # Kamera: fährt langsam heran, zittert vor dem Knall, Stoß beim Knall
        rng = np.random.default_rng(k)
        wackel = 0.020 * b["zittern"] + (0.075 * math.exp(-5 * b["seit"]) if knall else 0)
        dx, dz = rng.uniform(-1, 1, 2) * wackel
        fahrt = min(1.0, b["t"] / max(1.0, self.e["voll"]))
        self.cam.location = (dx, -(6.45 - 0.35 * fahrt) - (0.8 * (1 - math.exp(-2.5 * b["seit"])) if knall else 0), 0.10 + dz)

def gute_muehle(seed, fps):
    """Rechnet die Mühle. Kommt die erste Teilung zu spät oder wird das Video zu lang, wird der nächste Unter-Startwert genommen."""
    for versuch in range(12):
        m, bilder, e = simulation.lauf(seed * 100 + versuch, fps)
        erste = e["teilungen"][0][0] if e["teilungen"] else 99
        if e["n"] >= m.voll and erste < 1.3 and e["ende"] < 36:
            break
    return m, bilder, e


def main():
    a = argumente()
    rng = np.random.default_rng(a.seed + 31)
    farben = a.farben or list(FARBEN)[a.seed % len(FARBEN)]
    t0 = time.time()
    m, bilder, e = gute_muehle(a.seed, a.fps)
    st, melodie = ton.mischen(e, a.seed, a.melodie)
    text = texte.bauen(a.seed, a.sprache, e["n"], melodie, rng)
    name = f"kugeln-{a.seed:04d}"
    aus = os.path.abspath(a.aus)
    ordner = os.path.join(aus, name + "-bilder")
    print(f"{name}: {len(bilder)} Bilder, {e['ende']:.1f} s, {e['n']} Kugeln, Farben {farben}, Melodie {melodie}, Rechnen {time.time() - t0:.0f} s", flush=True)
    sz = Szene(a, m, bilder, e, farben, text["haken"])
    basis.einstellen(sz.s, a, len(bilder))
    basis.bilder(sz.s, a, ordner, len(bilder), sz.bild)
    if a.bilder:
        return
    wav = os.path.join(ordner, "ton.wav")
    ton.schreiben(wav, st)
    mp4 = os.path.join(aus, name + ".mp4")
    basis.video(ordner, wav, mp4 + ".teil.mp4", a, len(bilder))
    os.replace(mp4 + ".teil.mp4", mp4)
    with open(os.path.join(aus, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"datei": name, "kanal": "kugeln", **{k: v for k, v in text.items() if k != "haken"}, "sprache": a.sprache, "kategorie": "24",
                   "fuer_kinder": False, "laenge": round(e["ende"], 1), "farben": farben, "melodie": melodie, "seed": a.seed}, f, ensure_ascii=False, indent=1)
    shutil.rmtree(ordner, ignore_errors=True)
    print(f"Fertig: {mp4}", flush=True)


if __name__ == "__main__":
    main()
