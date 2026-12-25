"""Kugel-Mühle in Blender rendern: große Glaskugel, Zahnrad, kleine Kugeln, Zähler, Knall. Ein Startwert = ein Video.

Auf dem PC (Blender 5.3, Grafikkarte):
    blender -b --factory-startup -P rendern.py -- --seed 12 --aus C:\\Videos\\kugeln
Zum Testen ohne Grafikkarte (pip install bpy numpy):
    python rendern.py --seed 12 --aus ordner --motor cycles --breite 540 --proben 12

Schreibt <aus>/<name>.mp4 und <aus>/<name>.json (Titel, Beschreibung, Tags für abgeben.py). Bricht das Rendern ab, macht der
nächste Aufruf beim letzten fertigen Bild weiter. Alles selbst gebaut, keine fremden Bilder, Töne oder Modelle.
"""
import colorsys
import math
import os
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER)]
import numpy as np  # noqa: E402

import basis  # noqa: E402
import simulation  # noqa: E402
import schnitte  # noqa: E402
import texte  # noqa: E402
import ton  # noqa: E402
from basis import kugel_netz as _kugel_netz, leuchten as _leuchten, material as _material, objekt as _objekt, text as _text  # noqa: E402

# name: Hintergrund Mitte / Rand, Zahnrad (Farbe, Metall), Farbton Start, Farbton je Teilung, Sättigung, Hell, Kugel-Metall
FARBEN = {
    "bonbon": ((0.16, 0.05, 0.30), (0.02, 0.01, 0.06), (1.00, 0.62, 0.12, 1.0), 0.93, 0.070, 0.80, 1.00, 0.0),
    "neon": ((0.02, 0.08, 0.22), (0.00, 0.01, 0.04), (0.75, 0.80, 0.90, 1.0), 0.50, 0.055, 0.90, 1.00, 0.0),
    "lava": ((0.26, 0.05, 0.02), (0.04, 0.01, 0.01), (0.80, 0.80, 0.86, 1.0), 0.14, -0.020, 0.95, 1.00, 0.0),
    "ozean": ((0.01, 0.20, 0.24), (0.00, 0.03, 0.06), (1.00, 0.35, 0.22, 0.2), 0.42, 0.035, 0.75, 1.00, 0.0),
    "gold": ((0.09, 0.08, 0.10), (0.01, 0.01, 0.01), (0.90, 0.16, 0.20, 0.6), 0.10, 0.006, 0.72, 1.00, 1.0),
    "wiese": ((0.10, 0.28, 0.10), (0.01, 0.06, 0.03), (1.00, 0.95, 0.90, 0.1), 0.20, 0.120, 0.78, 1.00, 0.0),
}

# Duell: je Seite Mitte (x, z) und Größe der Mühle, Zahl (x, z, Größe), Name (x, z, Größe, höchste Breite),
# Balken (x, z, Breite, Höhe) oder None, dazu die Höhe vom Haken. Schrift steht näher an der Kamera, darum kleinere x-Werte
PLAETZE = {
    "neben": (((-0.56, 0.05), 0.50, (-0.47, 0.66, 0.30), (-0.47, -0.56, 0.12, 0.9), (-0.47, -0.74, 0.80, 0.085)),
              ((0.56, 0.05), 0.50, (0.47, 0.66, 0.30), (0.47, -0.56, 0.12, 0.9), (0.47, -0.74, 0.80, 0.085)), 1.10),
    "unter": (((0.0, 0.62), 0.74, (-0.78, 1.17, 0.24), (0.74, 1.20, 0.10, 0.6), None),
              ((0.0, -0.92), 0.74, (-0.78, -0.37, 0.24), (0.74, -0.34, 0.10, 0.6), None), 1.52),
}


def argumente():
    return basis.argumente(seed=dict(type=int, default=1), sprache=dict(choices=["en", "de"], default="en"), farben=dict(choices=list(FARBEN)),
                           melodie=dict(choices=list(ton.MELODIEN)), art=dict(choices=[*simulation.PLAN, "zwei"]),
                           ding=dict(choices=list(schnitte.DINGE)), duell=dict(choices=[d[0] for d in simulation.DUELLE]), anordnung=dict(choices=list(PLAETZE)))


# --- Material ---------------------------------------------------------------------------------------------
def _kugel_material(metall):
    m, b = _material("Kugel", **{"Roughness": 0.16, "Metallic": 0.9 * metall, "Coat Weight": 0.6, "Coat Roughness": 0.05,
                                "Specular IOR Level": 0.6, "Emission Strength": 0.10})
    n = m.node_tree
    i = n.nodes.new("ShaderNodeObjectInfo")
    n.links.new(i.outputs["Color"], b.inputs["Base Color"])
    n.links.new(i.outputs["Color"], b.inputs["Emission Color"])
    return m


def _glas(name, rand, innen, ab=0.62):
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
    kurve.inputs["From Min"].default_value = ab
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


def _kante(o, breit, stufen=3):
    k = o.modifiers.new("Kante", "BEVEL")
    k.width, k.segments, k.limit_method, k.angle_limit = breit, stufen, "ANGLE", math.radians(50)


def _metall(name, farbe, mal=1.0, rau=0.27):
    return _material(name, **{"Base Color": (*[c * mal for c in farbe[:3]], 1), "Metallic": farbe[3], "Roughness": rau, "Coat Weight": 0.3})[0]


def _zahnrad(w, farbe):
    """Zahnrad mit Ring, Löchern und Nabe, so groß wie in der Rechnung."""
    mat, dunkel = _metall("Zahnrad", farbe), _metall("Nabe", farbe, 0.35, 0.4)
    ab = np.hypot(w.umriss[:, 0], w.umriss[:, 1])[:, None]
    rad = _objekt("Zahnrad", _scheibe("Zahnrad", w.umriss * (1 - 0.006 / ab), 0.24), mat)
    _kante(rad, 0.018)
    fuss = float(ab.min())
    kreis = np.linspace(0, 2 * math.pi, 48, endpoint=False)

    def deckel(name, x, z, r, dicke, material):
        o = _objekt(name, _scheibe(name, [(r * math.cos(a), r * math.sin(a)) for a in kreis], dicke), material)
        o.location, o.parent = (x, 0, z), rad
        _kante(o, 0.03 * r, 2)
    deckel("Ring", 0, 0, 0.84 * fuss, 0.252, dunkel)
    deckel("Scheibe", 0, 0, 0.77 * fuss, 0.262, mat)
    for i in range(5):
        a = i * 2 * math.pi / 5
        deckel(f"Loch{i}", 0.49 * fuss * math.cos(a), 0.49 * fuss * math.sin(a), 0.155 * fuss, 0.270, dunkel)
    deckel("Nabe", 0, 0, 0.21 * fuss, 0.300, dunkel)
    deckel("Achse", 0, 0, 0.125 * fuss, 0.330, mat)
    return rad


def _band(name, a, b, dicke, zu=False):
    """Platte zwischen zwei gleich langen Punktreihen in der Ebene x/z (Zahnkranz, Klinge). zu = die Reihen sind geschlossene Ringe."""
    import bmesh
    import bpy
    n, h = len(a), dicke / 2
    v = [(x, y, z) for y in (-h, h) for q in (a, b) for x, z in q]         # vorn a, vorn b, hinten a, hinten b
    f = []
    for i in range(n if zu else n - 1):
        j = (i + 1) % n
        f += [(i, j, n + j, n + i), (2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j), (j, i, 2 * n + i, 2 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i)]
    if not zu:
        f += [(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return me


def _kranzstueck(innen, zu=False, mitte=(0, 0)):
    """Zahnkranz (oder ein Stück davon, um mitte herum) von der gezahnten Innenseite bis zum Außenkreis."""
    aussen = innen / np.hypot(innen[:, 0], innen[:, 1])[:, None] * 1.055
    return _band("Kranz", innen - mitte, aussen - mitte, 0.22, zu)


def _sichel(w, farbe, vorn):
    """Doppelklinge. Eine liegt vorn, eine hinten, so gehen sie aneinander vorbei wie bei einer Schere."""
    farbe = (*farbe[:3], 0.25)                     # wenig Metall, sonst spiegeln die Klingen nur den dunklen Hintergrund
    klinge, dunkel = _metall("Klinge", farbe, 1.0, 0.2), _metall("Nabe", farbe, 0.35, 0.4)
    kreis = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    o = _objekt("Sichel", _scheibe("Sichel", [(0.125 * math.cos(a), 0.125 * math.sin(a)) for a in kreis], 0.10), klinge)
    for hinten, vorne in w.arme:
        k = _objekt("Arm", _band("Arm", hinten, vorne, 0.095), klinge)
        k.parent = o
        _kante(k, 0.010, 2)
    if vorn:
        for name, r, dicke, mat in (("Nabe", 0.105, 0.16, dunkel), ("Achse", 0.060, 0.20, klinge)):
            k = _objekt(name, _scheibe(name, [(r * math.cos(a), r * math.sin(a)) for a in kreis], dicke), mat)
            k.parent = o
            _kante(k, 0.010, 2)
    return o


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


def _balken(platz, hell, dunkel):
    """Fortschrittsbalken fürs Duell: dunkler Grund, davor der helle Teil, der von links wächst. Gibt den hellen Teil zurück."""
    import bpy
    x, z, breit, hoch = platz
    teile = []
    for name, mat, y, rand in (("Balken Grund", dunkel, -1.04, 0.012), ("Balken", hell, -1.05, 0.0)):
        me = bpy.data.meshes.new(name)
        b, h = breit + 2 * rand, hoch / 2 + rand
        me.from_pydata([(0, 0, -h), (b, 0, -h), (b, 0, h), (0, 0, h)], [], [(0, 1, 2, 3)])
        o = _objekt(name, me, mat)
        o.location = (x - breit / 2 - rand, y, z)
        teile.append(o)
    return teile[1]


# --- Eine Mühle im Bild ------------------------------------------------------------------------------------
class Anlage:
    """Eine große Kugel mit allem darin. Beim Duell stehen zwei davon im Bild (ort = Mitte x/z, mass = Größe)."""

    def __init__(self, a, lauf, farben, ort, mass, stoff):
        import bpy
        self.a, (self.m, self.bilder, self.e) = a, lauf
        m = self.m
        _, _, rad, h0, dh, satt, hell, _ = FARBEN[farben]
        self.ton = (h0, dh, satt, hell)
        self.ort, self.mass = ort, mass
        self.halter = _objekt("Halter", None)
        self.halter.location, self.halter.scale = (ort[0], 0, ort[1]), (mass,) * 3
        zweit = (*colorsys.hsv_to_rgb((h0 + 0.5) % 1.0, 0.65, 0.95), rad[3])
        if m.art == "sicheln":
            self.teile = [_sichel(w, f, k == 0) for k, (w, f) in enumerate(zip(m.teile, (rad, zweit)))]
        else:
            self.teile = [_zahnrad(w, f) for w, f in zip(m.teile, (rad, zweit))]
        self.dazu_y = [-0.055, 0.055] if m.art == "sicheln" else [0.0, 0.0]
        self.kranz, self.stuecke = None, []
        huelle = 1.022
        if m.aussen:
            huelle = 1.085
            innen = simulation.kranz_umriss(m.aussen, m.rand_spitze, m.aussen * 48)
            mat = _metall("Kranz", (0.34, 0.38, 0.48, 0.9), 1.0, 0.34)
            self.kranz = _objekt("Kranz", _kranzstueck(innen, True), mat)
            _kante(self.kranz, 0.012, 2)
            je = np.vstack([innen, innen])
            for k in range(m.aussen):              # beim Knall fliegt jeder Zahn mit seinem Stück Rand davon
                teil = je[k * 48 + 24: k * 48 + 73]
                w = (k + 1) * 2 * math.pi / m.aussen
                mitte = np.array([math.cos(w), math.sin(w)])
                o = _objekt(f"Stueck{k}", _kranzstueck(teil, mitte=mitte), mat)
                self.stuecke.append((o, mitte))
        self.glas = _objekt("Glas", _kugel_netz("Glas", 96, 64), stoff["klar" if m.aussen else "glas"])
        self.glas.scale = (huelle,) * 3
        self.scherben = Scherben(np.random.default_rng(a.seed + 99), stoff["scherbe"])
        self.kugeln = [_objekt(f"K{i}", stoff["kugel"]) for i in range(self.e["n"])]
        rng = np.random.default_rng(a.seed + 7)
        self.tiefe = rng.uniform(-0.05, 0.05, self.e["n"])
        self.flug = rng.uniform(-1, 1, (len(self.stuecke) + 2, 5))
        blitz = bpy.data.lights.new("Blitz", "POINT")
        blitz.color, blitz.shadow_soft_size = (1.0, 0.85, 0.6), 0.5
        self.blitz = _objekt("Blitz", blitz)
        for o in [*self.teile, self.kranz, *[x[0] for x in self.stuecke], self.glas, self.scherben.o, *self.kugeln, self.blitz]:
            if o:
                o.parent = self.halter
        self.zahl = self.balken = None

    def bild(self, k, stehen=False):
        """Stellt die Mühle auf Bild k (ab 0). stehen: nach dem letzten Bild vor dem eigenen Knall nicht weiterlaufen (Verlierer im Duell)."""
        if stehen:
            k = min(k, int(self.e["voll"] * self.a.fps) - 1)
        b = self.bilder[min(k, len(self.bilder) - 1)]
        h0, dh, satt, hell = self.ton
        n, knall = b["n"], b["phase"] == 2
        for i, o in enumerate(self.kugeln):
            weg = i >= n
            if o.hide_render != weg:
                o.hide_render = weg
            if weg:
                continue
            r, st = float(b["r"][i]), float(b["stauch"][i])
            tiefe = self.tiefe[i] if not knall else 0.0
            o.location = (float(b["p"][i, 0]), float(b["p"][i, 1]) + tiefe, float(b["p"][i, 2]))
            o.rotation_euler = (0, -float(b["achse"][i]), 0)
            quer = r / math.sqrt(st)
            o.scale = (r * st, quer, quer)
            o.color = (*[c ** 2.2 for c in colorsys.hsv_to_rgb((h0 + dh * float(b["farbe"][i])) % 1.0, satt, hell)], 1)
        self.glas.hide_render = knall
        self.scherben.o.hide_render = not knall
        if self.kranz:
            self.kranz.hide_render = knall
        for o, _ in self.stuecke:
            o.hide_render = not knall
        weg = 0.0
        if knall:
            for j in range(int(round(b["seit"] * self.a.fps))):
                weg += (0.30 + 0.70 * min(1.0, j / self.a.fps / 0.75) ** 2) / self.a.fps
            self.scherben.setzen(weg)
            for (o, mitte), z in zip(self.stuecke, self.flug):
                tempo = 2.4 + 1.1 * z[0]
                o.location = (mitte[0] * (1 + tempo * weg), -1.6 * abs(z[1]) * weg, mitte[1] * (1 + tempo * weg) + 1.1 * simulation.G * weg * weg)
                o.rotation_euler = (5 * z[2] * weg, 7 * z[3] * weg, 5 * z[4] * weg)
        for o, (x, z, w), y, f in zip(self.teile, b["teile"], self.dazu_y, self.flug[::-1]):
            o.rotation_euler = (2.2 * f[2] * weg, -w - 4 * f[3] * weg, 0)
            o.location = (x * (1 + 1.4 * weg) + 0.8 * f[0] * weg, y - 0.6 * weg, z + 0.8 * weg - 3.4 * weg * weg)
        self.blitz.data.energy = (900 * math.exp(-7 * b["seit"]) if knall else 260 * b["zittern"]) * self.mass ** 2
        if self.balken:
            self.balken.scale = (n / self.m.voll, 1, 1)
        if self.zahl:                              # Zähler: springt kurz auf, wenn eine Kugel dazukommt
            neu = str(n)
            if self.zahl.data.body != neu:
                self.zahl.data.body = neu
            letzte = max((t for t, _, _ in self.e["teilungen"] if t <= b["t"]), default=-9)
            self.zahl.scale = (1 + 0.16 * math.exp(-11 * (b["t"] - letzte)),) * 3
        return b


# --- Szene ------------------------------------------------------------------------------------------------
class Szene:
    def __init__(self, a, laeufe, farben, text, sieger=None):
        import bpy
        self.a, self.sieger = a, sieger or 0
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.s = s = bpy.context.scene
        mitte, rand = FARBEN[farben][:2]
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
        weiss, gelb = _leuchten("Schrift", (1, 1, 1), 1.0), _leuchten("Zahl", (1.0, 0.86, 0.22), 1.0)
        dunkel = _leuchten("Dunkel", [0.25 * c for c in rand], 1.0)
        netz = _kugel_netz("Kugel")
        netz.materials.append(_kugel_material(FARBEN[farben][7]))
        stoff = {"kugel": netz, "glas": _glas("Glas", (0.80, 0.90, 1.0), 0.03), "klar": _glas("Glas klar", (0.80, 0.90, 1.0), 0.02, 0.84), "scherbe": _glas("Scherbe", (0.85, 0.94, 1.0), 0.45)}
        self.duell = len(laeufe) == 2
        if self.duell:
            self.anlagen, self.sieg = [], None
            # Julius: nebeneinander. Jedes zweite Duell übereinander (größer im Hochformat), so sieht man, was besser läuft
            platz = PLAETZE[a.anordnung or ("neben", "unter")[(a.seed - 1) // len(simulation.PLAN) % 2]]
            for k, l in enumerate(laeufe):
                andere = list(FARBEN)[(list(FARBEN).index(farben) + 3 * k) % len(FARBEN)]
                ort, mass, zahl, name = platz[k][:4]
                an = Anlage(a, l, farben if not k else andere, ort, mass, stoff)
                an.zahl = _text("Zahl", "1", zahl[2], (zahl[0], -1.05, zahl[1]), gelb)
                _text("Name", text["namen"][k], name[2], (name[0], -1.05, name[1]), weiss, breit=name[3])
                self.anlagen.append(an)
                an.balken = _balken(platz[k][4], gelb, dunkel) if platz[k][4] else None
                if k == self.sieger:
                    gross = 0.19 if mass < 0.6 else 0.30
                    self.sieg = _text("Sieg", text["sieg"], gross, (0.80 * ort[0], -1.25, 0.80 * ort[1]), gelb)
                    hinten = _text("Sieg dunkel", text["sieg"], gross, (0, 0, -0.02), dunkel)      # dunkler Rand, damit man es im Knall lesen kann
                    hinten.data.offset, hinten.parent, hinten.rotation_euler = 0.022, self.sieg, (0, 0, 0)
            self.haken = _text("Haken", text["haken"], 0.150, (0, -1.05, platz[2]), weiss, breit=1.8)
        else:
            an = Anlage(a, laeufe[0], farben, (0, 0), 1.0 if not laeufe[0][0].aussen else 0.965, stoff)
            an.zahl = _text("Zahl", "1", 0.44, (0, -1.05, 1.13), gelb)
            self.haken = _text("Haken", text["haken"], 0.128, (0, -1.05, 1.41), weiss, breit=1.7)
            self.anlagen, self.sieg = [an], None
        self.e = self.anlagen[self.sieger].e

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
        b = self.anlagen[self.sieger].bild(k)
        if self.duell:
            self.anlagen[1 - self.sieger].bild(k, stehen=True)
        knall = b["phase"] == 2
        if self.sieg:
            for o in (self.sieg, *self.sieg.children):
                o.hide_render = not knall or b["seit"] < 0.25
            auf = min(1.0, max(0.0, b["seit"] - 0.25) / 0.22)
            self.sieg.scale = (0.4 + 0.6 * (1 + 2.2 * (auf - 1) ** 3 + 1.2 * (auf - 1) ** 2),) * 3
        self.haken.hide_render = b["phase"] > 0 and not self.duell
        # Kamera: fährt langsam heran, zittert vor dem Knall, Stoß beim Knall
        rng = np.random.default_rng(k)
        wackel = (0.020 * b["zittern"] + (0.075 * math.exp(-5 * b["seit"]) if knall else 0)) * (0.6 if self.duell else 1)
        dx, dz = rng.uniform(-1, 1, 2) * wackel
        fahrt = min(1.0, b["t"] / max(1.0, self.e["voll"]))
        weg = 0.0 if self.duell else 0.8 * (1 - math.exp(-2.5 * b["seit"])) if knall else 0.0
        self.cam.location = (dx, -(6.45 - (0.15 if self.duell else 0.35) * fahrt) - weg, 0.10 + dz)


def gemeinsam(laeufe, sieger):
    """Ereignisse für den Ton: beim Duell beide Seiten zusammen, links und rechts verteilt."""
    if len(laeufe) == 1:
        return laeufe[0][2]
    e = dict(laeufe[sieger][2])
    bis = e["knall"]
    e["teilungen"] = sorted((t, (-0.6, 0.6)[k], n) for k, l in enumerate(laeufe) for t, _, n in l[2]["teilungen"] if t < bis)
    e["zahn"] = sorted(t for l in laeufe for t in l[2]["zahn"] if t < bis)
    e["schnitt"] = all(l[2]["schnitt"] for l in laeufe)
    return e


def schnitt_video(a, farben):
    """Dasselbe Ding mit 1, 10, 100 und 1.000 Schnitten (schnitte.py)."""
    ding = a.ding or texte.ding(a.seed, bool(a.art))
    e = schnitte.ereignisse(schnitte.zeitplan())
    bilder = int(e["ende"] * a.fps)
    st, melodie = ton.schneiden(e, a.seed, a.melodie)
    text = texte.bauen(a.seed, a.sprache, 1000, melodie, "schnitte", ding, bool(a.art))
    name = f"kugeln-{a.seed:04d}"
    aus = os.path.abspath(a.aus)
    ordner = basis.bildordner(a, aus, name)
    print(f"{name}: schnitte {ding}, {bilder} Bilder, {e['ende']:.1f} s, Farben {farben}, Melodie {melodie}", flush=True)
    sz = schnitte.Szene(a, ding, farben, text)
    basis.einstellen(sz.s, a, bilder)
    basis.bilder(sz.s, a, ordner, bilder, sz.bild, text["titel"])
    if a.bilder:
        return
    text = {k: v for k, v in text.items() if k not in ("stufen", "tausend")}
    basis.fertig(a, {**text, "art": "schnitte", "datei": name, "sprache": a.sprache}, ordner, st, bilder, aus, e["ende"], "kugeln")


def main():
    a = argumente()
    rng = np.random.default_rng(a.seed + 31)
    farben = a.farben or list(FARBEN)[(a.seed - 1 + (a.seed - 1) // len(simulation.PLAN)) % len(FARBEN)]
    t0 = time.time()
    if (a.art or simulation.PLAN[(a.seed - 1) % len(simulation.PLAN)]) == "schnitte":
        return schnitt_video(a, farben)
    art, laeufe, duell, sieger = simulation.video(a.seed, a.fps, a.art, a.duell)
    e = gemeinsam(laeufe, sieger)
    bilder = len(laeufe[sieger or 0][1])
    st, melodie = ton.mischen(e, a.seed, a.melodie)
    text = texte.bauen(a.seed, a.sprache, e["n"], melodie, art, duell, bool(a.art))
    name = f"kugeln-{a.seed:04d}"
    aus = os.path.abspath(a.aus)
    ordner = basis.bildordner(a, aus, name)
    print(f"{name}: {art} {duell or ''}, {bilder} Bilder, {e['ende']:.1f} s, {e['n']} Kugeln, Farben {farben}, Melodie {melodie}, Rechnen {time.time() - t0:.0f} s", flush=True)
    sz = Szene(a, laeufe, farben, text, sieger)
    basis.einstellen(sz.s, a, bilder)
    basis.bilder(sz.s, a, ordner, bilder, sz.bild, text["titel"])
    if a.bilder:
        return
    text = {k: v for k, v in text.items() if k not in ("namen", "sieg")}
    basis.fertig(a, {**text, "art": art, "datei": name, "sprache": a.sprache}, ordner, st, bilder, aus, e["ende"], "kugeln")


if __name__ == "__main__":
    main()
