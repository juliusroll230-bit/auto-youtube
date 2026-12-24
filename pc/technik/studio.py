"""Studio für 3D-Technik: Schnitt-Modell vor ruhigem Hintergrund, Kamerafahrten je Satz, Schilder mit Linie zum Teil.

Jedes Thema ist eine Datei in themen/ mit einer Klasse Thema(studio): baut die Teile und stellt sie in setzen(t) auf die Zeit t.
"""
import math

import basis
import bpy  # noqa: F401  (macht mathutils auffindbar, wenn Blender als Python-Modul läuft)
from mathutils import Vector

LINSE = 50


def weich(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def feder(u):
    """0 nach 1 mit kurzem Überschwingen, für alles, was einrastet."""
    return 0.0 if u <= 0 else 1 - math.exp(-5.5 * u) * math.cos(9 * u)


class Studio:
    def __init__(self, hinten=(0.02, 0.10, 0.16), vorne=(0.10, 0.42, 0.50)):
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.s = bpy.context.scene
        self.stoffe = {}
        w = bpy.data.worlds.new("Welt")
        self.s.world = w
        w.use_nodes = True
        n = w.node_tree
        n.nodes.clear()
        # Kamera sieht einen Farbverlauf, das Metall spiegelt helle Lichtflächen (sonst wäre es schwarz)
        aus, hg, spi, misch, weg, ra, sep, ko = (n.nodes.new("ShaderNode" + x) for x in (
            "OutputWorld", "Background", "Background", "MixShader", "LightPath", "ValToRGB", "SeparateXYZ", "TexCoord"))
        ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = 0.15, 0.85
        ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = (*vorne, 1), (*hinten, 1)
        self.verlauf = ra.color_ramp
        r2 = n.nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.elements[0].position, r2.color_ramp.elements[0].color = 0.35, (0.10, 0.14, 0.18, 1)
        r2.color_ramp.elements[1].position, r2.color_ramp.elements[1].color = 0.75, (1.0, 0.98, 0.94, 1)
        for v, z in ((ko.outputs["Window"], sep.inputs[0]), (sep.outputs["Y"], ra.inputs[0]), (ra.outputs[0], hg.inputs[0]),
                     (weg.outputs["Is Camera Ray"], misch.inputs[0]), (spi.outputs[0], misch.inputs[1]), (hg.outputs[0], misch.inputs[2]), (misch.outputs[0], aus.inputs[0])):
            n.links.new(v, z)
        s2, k2 = n.nodes.new("ShaderNodeSeparateXYZ"), n.nodes.new("ShaderNodeTexCoord")
        for v, z in ((k2.outputs["Generated"], s2.inputs[0]), (s2.outputs["Z"], r2.inputs[0]), (r2.outputs[0], spi.inputs[0])):
            n.links.new(v, z)
        spi.inputs[1].default_value = 0.75
        self.lichter = []
        for name, ort, staerke, gross, farbe in (("Haupt", (-6, -9, 10), 900, 5, (1, 0.93, 0.82)), ("Kante", (8, 5, 7), 700, 4, (0.55, 0.85, 1.0)),
                                                 ("Fuell", (7, -10, 0), 220, 7, (0.9, 0.95, 1.0))):
            li = bpy.data.lights.new(name, "AREA")
            li.energy, li.size, li.color = staerke, gross, farbe
            o = basis.objekt(name, li)
            o.location = ort
            self.lichter.append((o, ort[0]))
            o.rotation_euler = (Vector((0, 0, 0.8)) - Vector(ort)).to_track_quat("-Z", "Y").to_euler()
        cam = bpy.data.cameras.new("Kamera")
        cam.lens, cam.sensor_width, cam.sensor_fit, cam.clip_start, cam.clip_end = LINSE, 36, "HORIZONTAL", 0.05, 400
        self.kamera = basis.objekt("Kamera", cam)
        self.s.camera = self.kamera

    # --- Stoffe ---------------------------------------------------------------
    def stoff(self, name, farbe, art="matt"):
        if name not in self.stoffe:
            werte = {"Base Color": (*farbe, 1), "Roughness": 0.45}
            if art == "metall":
                werte.update({"Metallic": 1.0, "Roughness": 0.27})
            elif art == "lack":
                werte.update({"Roughness": 0.22, "Coat Weight": 0.6, "Coat Roughness": 0.1})
            elif art == "glas":
                werte.update({"Alpha": 0.06, "Roughness": 0.05})
            elif art == "wasser":
                werte.update({"Alpha": 0.62, "Roughness": 0.06, "Emission Color": (*farbe, 1), "Emission Strength": 0.25})
            elif art in ("gummi", "tuch", "stein"):
                werte.update({"Roughness": {"gummi": 0.6, "tuch": 0.9, "stein": 0.95}[art]})
            elif art == "leuchtet":
                werte.update({"Emission Color": (*farbe, 1), "Emission Strength": 3.0})
            m, b = basis.material(name, **werte)
            if art in ("glas", "wasser") and hasattr(m, "surface_render_method"):
                m.surface_render_method = "BLENDED"
            if art == "stein":                       # grobe Körner, damit es wie Beton aussieht
                n = m.node_tree
                korn, bu = n.nodes.new("ShaderNodeTexNoise"), n.nodes.new("ShaderNodeBump")
                korn.inputs["Scale"].default_value, korn.inputs["Detail"].default_value, bu.inputs["Strength"].default_value = 9.0, 8.0, 0.55
                n.links.new(korn.outputs[0], bu.inputs["Height"])
                fleck, mix = n.nodes.new("ShaderNodeTexVoronoi"), n.nodes.new("ShaderNodeValToRGB")
                fleck.inputs["Scale"].default_value = 5.0
                mix.color_ramp.elements[0].color, mix.color_ramp.elements[1].color = (*[0.35 * x for x in farbe], 1), (*farbe, 1)
                mix.color_ramp.elements[0].position, mix.color_ramp.elements[1].position = 0.08, 0.2
                n.links.new(fleck.outputs[0], mix.inputs[0])
                n.links.new(mix.outputs[0], b.inputs["Base Color"])
                n.links.new(bu.outputs[0], b.inputs["Normal"])
            self.stoffe[name] = (m, b)
        return self.stoffe[name][0]

    # --- Formen ---------------------------------------------------------------
    def _aus_bmesh(self, name, bm, stoff, fase=0.0, glatt=True):
        import bpy
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = basis.objekt(name, me, stoff)
        if glatt:
            for p in me.polygons:
                p.use_smooth = True
            me.set_sharp_from_angle(angle=math.radians(35))
        if fase:
            f = o.modifiers.new("Fase", "BEVEL")
            f.width, f.segments, f.limit_method, f.angle_limit = fase, 3, "ANGLE", math.radians(40)
        return o

    def kiste(self, name, von, bis, stoff, fase=0.05):
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((von[i] + (v.co[i] + 0.5) * (bis[i] - von[i]) for i in range(3)))
        return self._aus_bmesh(name, bm, stoff, fase, glatt=False)

    def rolle(self, name, r, laenge, stoff, achse="z", r2=None, teile=48, fase=0.03):
        """Zylinder (oder Kegel mit r2) um den Ursprung, Mitte bei 0."""
        import bmesh
        from mathutils import Matrix
        bm = bmesh.new()
        dreh = {"z": Matrix(), "x": Matrix.Rotation(math.pi / 2, 4, "Y"), "y": Matrix.Rotation(math.pi / 2, 4, "X")}[achse]
        bmesh.ops.create_cone(bm, cap_ends=True, segments=teile, radius1=r, radius2=r if r2 is None else r2, depth=laenge, matrix=dreh)
        return self._aus_bmesh(name, bm, stoff, fase)

    def drehteil(self, name, punkte, stoff, teile=40):
        """Drehkörper um z aus (Radius, Höhe), von unten nach oben."""
        import bmesh
        bm = bmesh.new()
        ringe = [[bm.verts.new((r * math.cos(2 * math.pi * k / teile), r * math.sin(2 * math.pi * k / teile), z)) for k in range(teile)] if r > 1e-6
                 else [bm.verts.new((0, 0, z))] for r, z in punkte]
        for a, b in zip(ringe, ringe[1:]):
            for k in range(teile):
                j = (k + 1) % teile
                ecken = [a[k % len(a)], a[j % len(a)], b[j % len(b)], b[k % len(b)]]
                ecken = list(dict.fromkeys(ecken))
                if len(ecken) > 2:
                    bm.faces.new(ecken)
        for r, um in ((ringe[0], True), (ringe[-1], False)):
            if len(r) > 1:
                bm.faces.new(r[::-1] if um else r)
        return self._aus_bmesh(name, bm, stoff)

    def profil(self, name, punkte, dicke, stoff, fase=0.02, loecher=()):
        """Flaches Teil aus einem Umriss in x/z, Dicke in y (Mitte bei 0). loecher: weitere Umrisse."""
        import bpy
        c = bpy.data.curves.new(name, "CURVE")
        c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution = "2D", "BOTH", dicke / 2 - fase, fase, 2
        for umriss in (punkte, *loecher):
            sp = c.splines.new("POLY")
            sp.points.add(len(umriss) - 1)
            for p, (x, z) in zip(sp.points, umriss):
                p.co = (x, z, 0, 1)
            sp.use_cyclic_u = True
        o = basis.objekt(name, c, stoff)
        o.rotation_euler = (math.pi / 2, 0, 0)
        return o

    def spirale(self, name, r, hoehe, windungen, draht, stoff):
        import bpy
        c = bpy.data.curves.new(name, "CURVE")
        c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", draht, 4
        n = int(windungen * 20)
        sp = c.splines.new("POLY")
        sp.points.add(n)
        for k, p in enumerate(sp.points):
            w = 2 * math.pi * windungen * k / n
            p.co = (r * math.cos(w), r * math.sin(w), hoehe * k / n, 1)
        sp.use_smooth = True
        return basis.objekt(name, c, stoff)

    def dreh(self, name, umriss, stoff, achse="z", von=0, bis=0, teile=72):
        """Drehkörper aus einem geschlossenen Umriss (Radius, Höhe). von/bis: Grad, die offen bleiben (Schnitt), 0 = rechts, 90 = oben."""
        import bmesh
        voll = abs(bis - von) < 1e-6
        a0, weite = (0.0, 2 * math.pi) if voll else (math.radians(bis), math.radians(360 - (bis - von)))
        n = teile if voll else max(3, int(teile * weite / (2 * math.pi)))
        bm = bmesh.new()

        def punkt(r, h, w):
            x, y = r * math.cos(w), r * math.sin(w)
            return {"z": (x, y, h), "y": (x, h, y), "x": (h, x, y)}[achse]
        ringe = [[bm.verts.new(punkt(r, h, a0 + weite * k / n)) for r, h in umriss] for k in range(n if voll else n + 1)]
        m = len(umriss)
        for a, b in zip(ringe, ringe[1:] + ([ringe[0]] if voll else [])):
            for j in range(m):
                q = (j + 1) % m
                if umriss[j][0] > 1e-6 or umriss[q][0] > 1e-6:
                    bm.faces.new((a[j], a[q], b[q], b[j]))
        if not voll:
            bm.faces.new(ringe[0])
            bm.faces.new(ringe[-1][::-1])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._aus_bmesh(name, bm, stoff)

    def punkte(self, o, d, stoff):
        """Dunkle Löcher auf der Wand eines Rohrs, innen und außen. d["loecher"]: [rundum, längs, Radius]."""
        import bmesh
        from mathutils import Matrix
        rund, laengs, r = d["loecher"]
        o.data.materials.append(stoff)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        von, bis = d.get("offen", (0, 0))
        achse, tief = d.get("achse", "y"), d.get("boden", 0)
        for k in range(rund * laengs):
            grad = 360 * (k % rund + 0.5 * (k // rund % 2)) / rund
            if von < grad % 360 < bis:
                continue
            w, h = math.radians(grad), -d["laenge"] / 2 + (d["laenge"] - tief) * (k // rund + 0.5) / laengs
            for rr in (d["innen"] - 0.006, d["r"] + 0.006):
                x, y = rr * math.cos(w), rr * math.sin(w)
                ort, nach = {"z": ((x, y, h), (x, y, 0)), "y": ((x, h, y), (x, 0, y)), "x": ((h, x, y), (0, x, y))}[achse]
                neu = bmesh.ops.create_circle(bm, cap_ends=True, segments=10, radius=r, matrix=Matrix.Translation(ort) @ Vector(nach).to_track_quat("Z", "Y").to_matrix().to_4x4())
                for v in neu["verts"]:
                    for fl in v.link_faces:
                        fl.material_index = 1
        bm.to_mesh(o.data)
        bm.free()

    def schlauch(self, name, punkte, r, stoff):
        import bpy
        c = bpy.data.curves.new(name, "CURVE")
        c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u, c.use_fill_caps = "3D", r, 5, 10, True
        sp = c.splines.new("BEZIER")
        sp.bezier_points.add(len(punkte) - 1)
        for p, ort in zip(sp.bezier_points, punkte):
            p.co, p.handle_left_type, p.handle_right_type = ort, "AUTO", "AUTO"
        return basis.objekt(name, c, stoff)

    def klumpen(self, name, r, stoff, nummer=1, flach=0.6, fein=4):
        """Zerknülltes Tuch (flach < 1) oder glatter Tropfen (flach = 1)."""
        import bmesh
        from mathutils import noise
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=fein, radius=r)
        if flach < 1:
            for v in bm.verts:                       # weiche Beulen, dazu scharfe Falten wie bei zerknülltem Stoff
                q = v.co / r * 1.3 + Vector((nummer * 7.3, 0, nummer))
                v.co *= 0.94 + 0.34 * noise.noise(q) + 0.2 * (0.5 - 2.4 * abs(noise.noise(q * 2.1)))
                v.co.z *= flach
            for g in bm.faces:
                g.smooth = True
        return self._aus_bmesh(name, bm, stoff)

    def wasser(self, name, d, stoff):
        """Wasserkörper mit bewegter Oberfläche: in einer liegenden Trommel ("r", "laenge") oder in einem Becken ("groesse")."""
        import bpy
        n = self.WELLE + self.BOGEN
        me = bpy.data.meshes.new(name)
        ecken = [(0, 0, 0)] * (2 * n)
        me.from_pydata(ecken, [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)])
        return basis.objekt(name, me, stoff)

    WELLE, BOGEN = 24, 40

    def wasser_setzen(self, o, d, stand, t):
        if stand <= 0.004:
            return
        if "groesse" in d:
            b, tief, h = d["groesse"]
            oben, halb = -h / 2 + h * stand, b / 2
            unten = [(halb, -h / 2)] * (self.BOGEN // 2) + [(-halb, -h / 2)] * (self.BOGEN // 2)
        else:
            r, tief = d["r"], d["laenge"]
            oben = -r + 2 * r * min(0.98, stand)
            halb = math.sqrt(max(1e-6, r * r - oben * oben))
            a = math.atan2(oben, halb)
            unten = [(r * math.cos(a - (math.pi + 2 * a) * k / self.BOGEN), r * math.sin(a - (math.pi + 2 * a) * k / self.BOGEN)) for k in range(1, self.BOGEN + 1)]
        w = d.get("wellen", 0.04)
        flach = [(-halb + 2 * halb * k / (self.WELLE - 1), oben + w * math.sin(math.pi * k / (self.WELLE - 1)) * math.sin(5 * t + 0.9 * k)) for k in range(self.WELLE)]
        rand = flach + unten
        for k, (x, z) in enumerate(rand):
            o.data.vertices[k].co, o.data.vertices[k + len(rand)].co = (x, -tief / 2, z), (x, tief / 2, z)
        o.data.update()

    def ohne(self, o, andere):
        """Zieht die Körper andere von o ab (Bohrungen, Schnitte) und löscht sie."""
        import bpy
        for b in andere:
            m = o.modifiers.new("Bohrung", "BOOLEAN")
            m.operation, m.object, m.solver = "DIFFERENCE", b, "EXACT"
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        o.data = me
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
        for b in andere:
            bpy.data.objects.remove(b, do_unlink=True)
        f = o.modifiers.new("Fase", "BEVEL")
        f.width, f.segments, f.limit_method, f.angle_limit = 0.025, 2, "ANGLE", math.radians(40)
        return o

    def licht_bei(self, x):
        """Schiebt alle Lampen zur Stelle x (zweite Kulisse neben der ersten)."""
        for o, start in self.lichter:
            o.location.x = start + x

    # --- Kamera ---------------------------------------------------------------
    def blick(self, ziel, weit, dreh, hoch, wippen=0.0):
        """weit: sichtbare Breite in Einheiten, dreh/hoch: Winkel in Grad (0/0 = gerade von vorn)."""
        d = weit * LINSE / 36
        a, h = math.radians(dreh + wippen), math.radians(hoch)
        ort = Vector(ziel) + d * Vector((math.sin(a) * math.cos(h), -math.cos(a) * math.cos(h), math.sin(h)))
        self.kamera.location = ort
        self.kamera.rotation_euler = (Vector(ziel) - ort).to_track_quat("-Z", "Y").to_euler()


class Schild:
    """Beschriftung an der Kamera mit Linie zu einem Punkt im Modell."""

    def __init__(self, studio, inhalt, farbe=(1, 1, 1), gross=0.064):
        import bpy
        self.st, self.gross = studio, gross
        self.breite = 0.6 * 36 / LINSE
        self.stoff = basis.leuchten("Schild-" + inhalt, farbe)
        dunkel = basis.leuchten("Schild-dunkel", (0.0, 0.0, 0.0))
        self.t = basis.text("Schild", inhalt.upper(), gross * self.breite, (0, 0, -0.58), self.stoff)
        self.rand = [basis.text("Schildrand", inhalt.upper(), gross * self.breite, (0, 0, -0.582), dunkel) for _ in range(8)]
        for o in (self.t, *self.rand):
            o.rotation_euler, o.parent, o.visible_shadow = (0, 0, 0), studio.kamera, False
        me = bpy.data.meshes.new("Linie")
        me.from_pydata([(0, -0.5, 0), (1, -0.5, 0), (1, 0.5, 0), (0, 0.5, 0)], [], [(0, 1, 2, 3)])
        self.linie = basis.objekt("Linie", me, self.stoff)
        self.linie.parent, self.linie.visible_shadow = studio.kamera, False

    def setzen(self, punkt, lage, an):
        """punkt: Stelle in der Welt, lage: Ort des Texts im Bild (x -0.5..0.5, y -0.9..0.9 in Bildbreiten), an: 0 bis 1."""
        import bpy
        alle = (self.t, *self.rand, self.linie)
        for o in alle:
            o.hide_render = an <= 0.01
        if an <= 0.01:
            return
        x, y = lage[0] * self.breite, lage[1] * self.breite
        g = 0.7 + 0.3 * feder(an * 1.2) if an < 1 else 1.0
        self.t.scale = (g,) * 3
        self.t.location = (x, y, -0.58)
        r = 0.09 * self.gross * self.breite
        for i, o in enumerate(self.rand):
            w = 2 * math.pi * i / len(self.rand)
            o.scale, o.location = (g,) * 3, (x + r * math.cos(w), y + r * math.sin(w), -0.582)
        bpy.context.view_layer.update()
        p = self.st.kamera.matrix_world.inverted() @ Vector(punkt)
        px, py = p.x / -p.z * 0.58, p.y / -p.z * 0.58
        sy = y + (-1 if py < y else 1) * 0.75 * self.gross * self.breite
        dx, dy = (px - x) * weich(an), (py - sy) * weich(an)
        self.linie.location = (x, sy, -0.581)
        self.linie.rotation_euler = (0, 0, math.atan2(dy, dx))
        self.linie.scale = (math.hypot(dx, dy), 0.006 * self.breite, 1)
