"""Schnitt-Video für den Kugel-Kanal: dasselbe Ding bekommt 1, 10, 100 und 1.000 Schnitte und zerfällt jedes Mal zu einem feineren Haufen.

Ganz oben ohne Blender (nur numpy): Zellen, Zeitplan, Haufen. Darunter der Bau in Blender. Alles wird vor dem ersten Bild gerechnet,
darum sieht jedes Bild bei jedem Lauf gleich aus und ein Abbruch kann weitermachen (basis.bilder).
Eigene Dinge, eigene Sägeblätter, nichts nachgebaut. Bei 1.000 Schnitten zeigt das Bild ein gröberes Raster (sonst wären es Millionen Teile).
"""
import math

import numpy as np

R = 0.50                 # halbe Größe der Kugel
HALB = {"kugel": R, "wuerfel": 0.40}      # gleich viel Inhalt, darum gleich großer Haufen
MITTE = 0.30             # Höhe, in der es schwebt
BODEN = -0.86            # Oberkante der Scheibe
G = 9.0
# Schnitte gesamt, Zellen je Achse (x, y, z), Sekunden: warten, schneiden, Atempause, fallen und liegen
STUFEN = ((1, (2, 1, 1), (0.55, 0.25, 0.20, 1.70)), (10, (5, 4, 4), (0.40, 2.00, 0.25, 1.90)),
          (100, (35, 34, 34), (0.40, 2.70, 0.30, 2.10)), (1000, (61, 60, 60), (0.40, 3.30, 0.40, 2.30)))
WEG = 0.16               # so lange schrumpft der alte Haufen weg
FLUG = 0.24              # so lange fliegt ein Sägeblatt durchs Bild

# Ding: Form, Farben von innen nach außen (bis Anteil der Größe, Farbe), Name englisch, deutsch
DINGE = {
    "bonbon": ("kugel", ((0.16, "#ffffff"), (0.32, "#ff3d7f"), (0.46, "#ffd23f"), (0.60, "#2ec4ff"), (0.74, "#ffffff"), (0.86, "#7b4dff"), (0.955, "#3ddc84"), (2, "#ff5a5f")), "jawbreaker", "Riesenbonbon"),
    "planet": ("kugel", ((0.22, "#fff3b0"), (0.48, "#ffb703"), (0.84, "#e8471c"), (0.95, "#6b3a22"), (2, "#1d6fd6")), "planet", "Planet"),
    "melone": ("kugel", ((0.80, "#ff3b4e"), (0.86, "#ff9aa2"), (0.95, "#f4ffe0"), (2, "#1f8f3a")), "watermelon", "Wassermelone"),
    "geode": ("kugel", ((0.34, "#f3e0ff"), (0.60, "#b26bff"), (0.80, "#6a1fd0"), (0.90, "#ffffff"), (2, "#6d6a75")), "geode", "Kristallkugel"),
    "wuerfel": ("wuerfel", ((0.20, "#ff4d6d"), (0.36, "#ff9f1c"), (0.52, "#ffe14d"), (0.68, "#43d675"), (0.84, "#2ea8ff"), (2, "#8a4dff")), "rainbow cube", "Regenbogenwürfel"),
}


# --- Rechnen (ohne Blender) -------------------------------------------------------------------------------
def zeitplan():
    """Je Stufe: Beginn, Schnittbeginn, Schnittende, Fall, Ende (Sekunden)."""
    t, plan = 0.0, []
    for _, _, (warten, schneiden, pause, fallen) in STUFEN:
        a = t + warten
        b = a + schneiden
        plan.append(dict(an=t, schnitt=a, fertig=b, fall=b + pause, ende=b + pause + fallen))
        t = plan[-1]["ende"]
    return plan


def ebenen(teile):
    """Alle Schnittebenen in der Reihenfolge der Schnitte: (Achse, Nummer der Ebene). Achse für Achse, von der Mitte nach außen."""
    raus = []
    for achse in (0, 2, 1):
        n = teile[achse]
        raus += [(achse, k) for k in sorted(range(1, n), key=lambda k: (abs(k - n / 2), k))]
    if sum(teile) - 3 <= 12:                       # wenige Schnitte: Richtungen abwechseln, das sieht man
        je = [[e for e in raus if e[0] == a] for a in (0, 2, 1)]
        raus = [x[i] for i in range(max(map(len, je))) for x in je if i < len(x)]
    return raus


def schnittzeiten(plan, stufe):
    """Wann welche Ebene durch ist. Erst langsam, dann immer schneller."""
    teile = STUFEN[stufe][1]
    e = ebenen(teile)
    u = (np.arange(len(e)) + 1) / len(e)
    u = u ** 0.75 if len(e) > 1 else u
    return e, plan["schnitt"] + (plan["fertig"] - plan["schnitt"]) * u


def raster(teile, form):
    """Zellen eines feinen Rasters: (Mitte, 8 Ecken relativ zur Mitte, Zellennummer je Achse). Bei der Kugel sitzen die äußeren Ecken genau auf der Oberfläche."""
    r = HALB[form]
    kanten = [np.linspace(-r, r, n + 1) for n in teile]
    ijk = np.stack(np.meshgrid(*[np.arange(n) for n in teile], indexing="ij"), -1).reshape(-1, 3)
    lo = np.stack([kanten[a][ijk[:, a]] for a in range(3)], 1)
    hi = np.stack([kanten[a][ijk[:, a] + 1] for a in range(3)], 1)
    nah = np.clip(0.0, lo, hi)
    if form == "kugel":
        da = np.linalg.norm(nah, axis=1) < 0.997 * r
        ijk, lo, hi, nah = ijk[da], lo[da], hi[da], nah[da]
    ecken = np.stack([np.stack([np.where(b[a], hi[:, a], lo[:, a]) for a in range(3)], 1)
                      for b in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))], 1)
    if form == "kugel":                            # Ecke außerhalb: auf der Linie zum innersten Punkt der Zelle zurück bis zur Oberfläche
        d = ecken - nah[:, None]
        a = (d ** 2).sum(2) + 1e-12
        b = (d * nah[:, None]).sum(2)
        c = (nah ** 2).sum(1)[:, None] - r * r
        s = (-b + np.sqrt(np.maximum(b * b - a * c, 0))) / a
        ecken = nah[:, None] + d * np.minimum(s, 1)[..., None]
    mitte = ecken.mean(1)
    return mitte, ecken - mitte[:, None], ijk


SEITEN = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)])


def spalt(teile, ebene, zeit, t):
    """Wie weit jede Zellen-Reihe je Achse schon auseinander steht, wenn t Sekunden vorbei sind (drei Felder)."""
    raus = []
    for a in range(3):
        n = teile[a]
        breit = 0.05 if n <= 2 else 0.17 / (n - 1) if n < 10 else 0.15 / (n - 1)
        auf = np.zeros(n + 1)
        for (achse, k), z in zip(ebene, zeit):
            if achse == a and t > z:
                auf[k] = 1 - math.exp(-(t - z) * 22)
        davor = np.cumsum(auf)[:-1]
        raus.append(breit * (davor - auf.sum() / 2))
    return raus


def drehung(achse, winkel):
    """Drehmatrizen (n, 3, 3) aus Achsen und Winkeln."""
    x, y, z = achse.T
    c, s = np.cos(winkel), np.sin(winkel)
    d = 1 - c
    return np.stack([np.stack([c + x * x * d, x * y * d - z * s, x * z * d + y * s], 1), np.stack([y * x * d + z * s, c + y * y * d, y * z * d - x * s], 1),
                     np.stack([z * x * d - y * s, z * y * d + x * s, c + z * z * d], 1)], 1)


def halbe(mitten, form, bilder, fps):
    """Die zwei Hälften fallen auseinander und bleiben mit der Schnittfläche nach oben liegen, zum Zuschauer gekippt. Gleiche Ausgabe wie fallen()."""
    r = HALB[form]
    p, q = np.zeros((bilder, 2, 3)), np.zeros((bilder, 2, 3, 3))
    tief = r if form == "kugel" else r / 2                          # Höhe der Schnittfläche über der Scheibe, wenn alles liegt
    dauer = math.sqrt(2 * (MITTE - BODEN - tief) / G)
    for i, m in enumerate(mitten):
        rechts = math.copysign(1, m[0])
        for f in range(bilder):
            t = f / fps
            u, w = min(1.0, t / dauer), min(1.0, t / (dauer * 1.25))
            w = w * w * (3 - 2 * w)
            nach = max(0.0, t - dauer * 1.1)
            wippe = 0.22 * math.exp(-3.2 * nach) * math.sin(11 * nach) * (form == "kugel")
            hopp = 0.05 * math.exp(-5 * nach) * abs(math.sin(9 * nach))
            quer = drehung(np.array([[0.0, 1.0, 0.0]]), np.array([rechts * w * math.pi / 2]))[0]
            vor = drehung(np.array([[1.0, 0.0, 0.0]]), np.array([(0.62 * w + wippe) if form == "kugel" else 0.0]))[0]
            q[f, i] = vor @ quer
            # Mitte der Schnittfläche: von der Mitte des Dings nach links oder rechts unten
            flaeche = np.array([(m[0] - rechts * r / 2) * (1 - w) * (form != "kugel") + rechts * 0.53 * w, 0.0, MITTE + (BODEN + tief - MITTE) * u * u + hopp])
            p[f, i] = flaeche + q[f, i] @ np.array([rechts * abs(MITTE_HALB[form]), 0.0, 0.0])
    return p, q


MITTE_HALB = {"kugel": 0.0, "wuerfel": 0.0}        # Abstand Mitte der Ecken zur Schnittfläche, setzt Stufe beim Bauen


class Haufen:
    """Viele kleine Teile fallen und liegen als Kegel. Ohne Kollisionen: jedes Teil bekommt einen festen Platz im Kegel (unten landet, was unten war)."""

    def __init__(self, mitte, rng):
        n = len(mitte)
        self.p0 = mitte + (0, 0, MITTE)
        weit = 0.98
        hoch = weit * math.tan(math.radians(33 if n < 50000 else 31))
        # Punkte gleichmäßig in einem Kegel mit runder Spitze und unruhigem Rand
        h = np.zeros(0)
        r = np.zeros(0)
        while len(h) < n:
            rr, hh = weit * np.sqrt(rng.random(4 * n)), hoch * rng.random(4 * n)
            u = rr / weit
            ok = hh < hoch * (np.sqrt(1.0 + 0.045) - np.sqrt(u ** 2 + 0.045)) / 0.81
            r, h = np.append(r, rr[ok]), np.append(h, hh[ok])
        r, h = r[:n], h[:n]
        winkel = np.arctan2(mitte[:, 1], mitte[:, 0]) + rng.normal(0, 0.35, n)
        ziel, teil = np.argsort(h), np.argsort(mitte[:, 2] + rng.normal(0, 0.10, n))
        z, rad = np.empty(n), np.empty(n)
        innen = np.hypot(mitte[:, 0], mitte[:, 1]) + rng.normal(0, 0.08, n)
        for a in np.array_split(np.arange(n), 40):                 # in jeder Schicht: innen bleibt innen
            zi, te = ziel[a], teil[a]
            zi, te = zi[np.argsort(r[zi])], te[np.argsort(innen[te])]
            z[te], rad[te] = h[zi], r[zi]
        welle = 1 + 0.05 * np.sin(3 * winkel + 1.0) + 0.04 * np.sin(5 * winkel + 2.2)
        self.p1 = np.stack([rad * welle * np.cos(winkel), rad * welle * np.sin(winkel), BODEN + 0.012 + z], 1)
        self.start = 0.16 * rng.random(n) ** 2 + 0.30 * (mitte[:, 2] + R) / (2 * R)
        self.fall = np.sqrt(2 * np.maximum(self.p0[:, 2] - self.p1[:, 2], 0.01) / G)
        a = rng.normal(0, 1, (n, 3))
        self.achse = a / np.linalg.norm(a, axis=1)[:, None]
        self.dreh = rng.uniform(1.5, 7, n)
        self.hopp = rng.random(n) ** 3 * 0.12

    def lage(self, t):
        """Mitte und Drehung aller Teile, t Sekunden nach dem Loslassen."""
        s = np.maximum(t - self.start, 0)
        u = np.clip(s / self.fall, 0, 1)
        w = np.clip(s / (self.fall * 1.5), 0, 1)
        seit = w * w * (3 - 2 * w)                                          # rutscht nach dem Aufprall noch nach außen
        p = self.p0 + (self.p1 - self.p0) * seit[:, None]
        p[:, 2] = self.p0[:, 2] + (self.p1[:, 2] - self.p0[:, 2]) * u ** 2
        nach = np.clip((s - self.fall) / 0.22, 0, 1)
        p[:, 2] += self.hopp * 4 * nach * (1 - nach)
        return p, drehung(self.achse, self.dreh * seit)


# --- Bauen (in Blender) -----------------------------------------------------------------------------------
def _farbe(h):
    return (*[(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)], 1)


def stuecke(teile, form):
    """Wenige Schnitte: genaue Stücke mit sauberen Kanten. (Mitte, Ecken aller Stücke, Stück je Ecke, Flächen als Listen, Reihe je Achse)"""
    r = HALB[form]
    import bmesh
    ecken, wem, flaechen, mitten, reihen = [], [], [], [], []
    for i in range(teile[0]):
        for j in range(teile[1]):
            for k in range(teile[2]):
                bm = bmesh.new()
                if form == "kugel":
                    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=r)
                else:
                    bmesh.ops.create_cube(bm, size=2 * r)
                for a, nr in enumerate((i, j, k)):
                    for seite, wo in ((-1, nr), (1, nr + 1)):
                        if 0 < wo < teile[a]:
                            no = [0.0, 0.0, 0.0]
                            no[a] = float(seite)
                            co = [0.0, 0.0, 0.0]
                            co[a] = -r + 2 * r * wo / teile[a]
                            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True, dist=1e-6)
                            rand = [e for e in bm.edges if e.is_boundary]
                            if rand:
                                bmesh.ops.holes_fill(bm, edges=rand, sides=0)
                if bm.calc_volume() > 2e-5 * r:
                    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                    m = np.mean([v.co[:] for v in bm.verts], 0)
                    for f in bm.faces:                             # jede Fläche mit eigenen Ecken: Schnittkanten bleiben scharf
                        flaechen.append(range(len(ecken), len(ecken) + len(f.verts)))
                        ecken += [np.array(v.co[:]) for v in f.verts]
                        wem += [len(mitten)] * len(f.verts)
                    mitten.append(m)
                    reihen.append((i, j, k))
                bm.free()
    return np.array(mitten), np.array(ecken), np.array(wem), flaechen, np.array(reihen)


def fallen(mitten, ecken, wem, bilder, fps, rng):
    """Lässt die Stücke mit der Physik von Blender fallen: (Bilder, Stücke, 3) Orte und (Bilder, Stücke, 3, 3) Drehungen."""
    import bpy
    from mathutils import Euler
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = fps
    s.frame_start, s.frame_end = 1, bilder + 4
    bpy.ops.rigidbody.world_add()
    w = s.rigidbody_world
    w.substeps_per_frame, w.solver_iterations = 24, 30
    w.point_cache.frame_start, w.point_cache.frame_end = 1, bilder + 4

    def fest(o, art, huelle):
        bpy.ops.object.select_all(action="DESELECT")
        s.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.rigidbody.object_add(type=art)
        b = o.rigid_body
        b.collision_shape, b.friction, b.restitution, b.use_margin, b.collision_margin = huelle, 0.75, 0.12, True, 0.001
        return b

    def kasten(name, ort, mass):
        me = bpy.data.meshes.new(name)
        x, y, z = mass
        me.from_pydata([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [],
                       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o = bpy.data.objects.new(name, me)
        o.location = ort
        return o

    fest(kasten("Boden", (0, 0, BODEN - 0.5), (4, 4, 0.5)), "PASSIVE", "BOX")
    for k in range(24):                                           # unsichtbarer Rand, damit nichts von der Scheibe fällt
        v = 2 * math.pi * k / 24
        o = kasten("Rand", (1.17 * math.cos(v), 1.17 * math.sin(v), BODEN), (0.06, 0.18, 0.9))
        o.rotation_euler = (0, 0, v)
        fest(o, "PASSIVE", "BOX")
    os_ = []
    for i, m in enumerate(mitten):
        me = bpy.data.meshes.new(f"S{i}")
        me.from_pydata([tuple(p) for p in np.unique(np.round(ecken[wem == i] - m, 5), axis=0)], [], [])
        o = bpy.data.objects.new(f"S{i}", me)
        o.location = m + (0, 0, MITTE)
        b = fest(o, "ACTIVE", "CONVEX_HULL")
        b.mass = 1.0
        # ein kleiner Schubs nach außen: drei Bilder geführt, danach fällt es frei
        stoss = (0.030 if len(mitten) > 2 else 0.018) * m / R + rng.normal(0, 0.003, 3) * (len(mitten) > 2)
        dreh = Euler([float(x) for x in (rng.normal(0, 0.05, 3) if len(mitten) > 2 else (0, 0.10 * math.copysign(1, m[0]), 0))])
        b.kinematic = True
        for bild, u in ((1, 0), (4, 1)):
            o.location = m + (0, 0, MITTE) + 3 * u * stoss
            o.rotation_euler = [u * x for x in dreh]
            o.keyframe_insert("location", frame=bild)
            o.keyframe_insert("rotation_euler", frame=bild)
        b.keyframe_insert("kinematic", frame=1)
        b.kinematic = False
        b.keyframe_insert("kinematic", frame=4)
        os_.append(o)
    p, q = np.zeros((bilder, len(mitten), 3)), np.zeros((bilder, len(mitten), 3, 3))
    for f in range(bilder):
        s.frame_set(f + 1)
        tiefe = bpy.context.evaluated_depsgraph_get()
        for i, o in enumerate(os_):
            mat = np.array(o.evaluated_get(tiefe).matrix_world)
            p[f, i], q[f, i] = mat[:3, 3], mat[:3, :3]
    return p, q


class Stufe:
    """Ein Ding mit allen Teilen einer Stufe als ein einziges Netz."""

    def __init__(self, nr, form, plan, fps, seed):
        self.nr, self.plan, self.fps = nr, plan, fps
        self.schnitte, self.teile, _ = STUFEN[nr]
        self.ebene, self.zeit = schnittzeiten(plan, nr)
        rng = np.random.default_rng(seed * 10 + nr)
        self.bilder = int(math.ceil((plan["ende"] - plan["fall"]) * fps)) + 1
        if len(self.ebene) <= 12:
            self.mitte, ecken, self.wem, self.flaechen, self.reihe = stuecke(self.teile, form)
            if self.teile == (2, 1, 1):
                MITTE_HALB[form] = abs(self.mitte[0][0])
            self.p, self.q = halbe(self.mitte + self._auf(plan["fall"]), form, self.bilder, fps) if self.teile == (2, 1, 1) else fallen(self.mitte, ecken, self.wem, self.bilder, fps, rng)
            self.ort, self.haufen = ecken, None
        else:
            self.mitte, rel, self.reihe = raster(self.teile, form)
            n = len(self.mitte)
            self.wem = np.repeat(np.arange(n), 8)
            self.ort = (rel + self.mitte[:, None]).reshape(-1, 3)
            self.flaechen = (SEITEN[None] + 8 * np.arange(n)[:, None, None]).reshape(-1, 4)
            self.haufen = Haufen(self.mitte + self._auf(plan["fall"]), rng)
        self.rel = self.ort - self.mitte[self.wem]

    def _auf(self, t):
        s = spalt(self.teile, self.ebene, self.zeit, t)
        return np.stack([s[a][self.reihe[:, a]] for a in range(3)], 1)

    def bauen(self, material):
        import bpy
        from basis import objekt
        me = bpy.data.meshes.new(f"Stufe{self.nr}")
        zahl = np.array([len(f) for f in self.flaechen]) if self.haufen is None else np.full(len(self.flaechen), 4)
        alle = np.concatenate([np.asarray(f) for f in self.flaechen]) if self.haufen is None else self.flaechen.reshape(-1)
        me.vertices.add(len(self.ort))
        me.loops.add(len(alle))
        me.polygons.add(len(zahl))
        me.vertices.foreach_set("co", self.ort.astype("f").ravel())
        me.loops.foreach_set("vertex_index", alle.astype("i"))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(zahl)[:-1]]).astype("i"))
        at = me.attributes.new("ort", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", self.ort.astype("f").ravel())
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.zeros(len(zahl), dtype=bool))
        self.o = objekt(me.name, me, material)

    def getan(self, t):
        """Zähler: Schnitte bis jetzt."""
        return int(round(self.schnitte * np.count_nonzero(self.zeit <= t) / len(self.zeit)))

    def stellen(self, t):
        """Ecken für den Zeitpunkt t."""
        p = self.plan
        if t < p["fall"]:
            rein = min(1.0, (t - p["an"]) / 0.30) if self.nr or t > 0.3 else 1.0
            gross = max(0.02, 1 + 2.7 * (rein - 1) ** 3 + 1.7 * (rein - 1) ** 2)
            wippe = 0.012 * math.sin(5 * (t - p["an"]))
            v = (self.mitte + self._auf(t))[self.wem] + self.rel
            v = v * gross + (0, 0, MITTE + wippe * (t < p["schnitt"]))
        else:
            if self.haufen:
                m, q = self.haufen.lage(t - p["fall"])
            else:
                f = min(self.bilder - 1, int(round((t - p["fall"]) * self.fps)))
                m, q = self.p[f] + (self._auf(p["fall"]) * max(0.0, 1 - 6 * (t - p["fall"])) if len(self.mitte) > 2 else 0), self.q[f]
            klein = min(1.0, max(0.0, (p["ende"] - t) / WEG))
            v = m[self.wem] + klein * np.einsum("nij,nj->ni", q[self.wem], self.rel)
        self.o.data.vertices.foreach_set("co", v.astype("f").ravel())
        self.o.data.update()


def stoff(ding):
    """Material: Farbe nach dem Abstand von der Mitte im unzerschnittenen Ding. Gibt (Material, Regler „glatt“) zurück."""
    import bpy
    form, lagen = DINGE[ding][:2]
    m = bpy.data.materials.new("Ding")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Emission Strength"].default_value = 0.35, 0.35, 0.12

    def rechne(art, x, y=None, typ="ShaderNodeMath"):
        k = n.new(typ)
        k.operation = art
        for i, w in enumerate((x, y)):
            if w is None:
                continue
            if isinstance(w, (int, float, tuple)):
                k.inputs[i].default_value = w
            else:
                l.new(w, k.inputs[i])
        return k.outputs["Value"] if art in ("LENGTH",) else k.outputs[0]

    def mische(anteil, x, y):
        k = n.new("ShaderNodeMix")
        k.data_type = "RGBA"
        l.new(anteil, k.inputs["Factor"])
        for w, e in ((x, [i for i in k.inputs if i.name == "A" and i.type == "RGBA"][0]), (y, [i for i in k.inputs if i.name == "B" and i.type == "RGBA"][0])):
            if isinstance(w, tuple):
                e.default_value = w
            else:
                l.new(w, e)
        return [i for i in k.outputs if i.type == "RGBA"][0]

    ort = n.new("ShaderNodeAttribute")
    ort.attribute_name = "ort"
    ort = ort.outputs["Vector"]
    if form == "kugel":
        mass = rechne("LENGTH", ort, typ="ShaderNodeVectorMath")
    else:
        t = n.new("ShaderNodeSeparateXYZ")
        l.new(rechne("ABSOLUTE", ort, typ="ShaderNodeVectorMath"), t.inputs[0])
        mass = rechne("MAXIMUM", rechne("MAXIMUM", t.outputs[0], t.outputs[1]), t.outputs[2])
    mass = rechne("DIVIDE", mass, HALB[form])
    stufen = n.new("ShaderNodeValToRGB")
    r = stufen.color_ramp
    r.interpolation = "CONSTANT"
    r.elements[0].position, r.elements[0].color = 0.0, _farbe(lagen[0][1])
    r.elements.remove(r.elements[1])
    for (bis, _), (_, f) in zip(lagen, lagen[1:]):
        r.elements.new(bis).color = _farbe(f)
    l.new(mass, stufen.inputs[0])
    farbe = stufen.outputs["Color"]
    haut = rechne("GREATER_THAN", mass, lagen[-2][0])
    if ding in ("planet", "geode", "melone"):
        rausch = n.new("ShaderNodeTexNoise")
        rausch.inputs["Scale"].default_value = {"planet": 3.6, "geode": 9.0, "melone": 7.0}[ding]
        l.new(ort, rausch.inputs["Vector"])
        w = rausch.outputs[0]
        if ding == "melone":                                       # dunkle, etwas unruhige Streifen und Kerne
            t = n.new("ShaderNodeSeparateXYZ")
            l.new(ort, t.inputs[0])
            streif = rechne("SINE", rechne("ADD", rechne("MULTIPLY", rechne("ARCTAN2", t.outputs[1], t.outputs[0]), 9.0), rechne("MULTIPLY", w, 5.0)))
            farbe = mische(rechne("MULTIPLY", haut, rechne("GREATER_THAN", streif, 0.1)), farbe, _farbe("#0b4a1c"))
            kern = n.new("ShaderNodeTexVoronoi")
            kern.inputs["Scale"].default_value = 8.5
            l.new(ort, kern.inputs["Vector"])
            zone = rechne("MULTIPLY", rechne("GREATER_THAN", mass, 0.36), rechne("LESS_THAN", mass, 0.72))
            farbe = mische(rechne("MULTIPLY", zone, rechne("LESS_THAN", kern.outputs["Distance"], 0.26)), farbe, _farbe("#1c0f0a"))
        else:
            farbe = mische(rechne("MULTIPLY", haut, rechne("GREATER_THAN", w, 0.53)), farbe, _farbe({"planet": "#3fae49", "geode": "#8d8894"}[ding]))
    l.new(farbe, b.inputs["Base Color"])
    l.new(farbe, b.inputs["Emission Color"])
    glatt = n.new("ShaderNodeValue")                               # 1 = Kugel ist noch ganz: runde Schattierung statt kleiner Flächen
    glatt.outputs[0].default_value = 0.0
    if form == "kugel":
        geo = n.new("ShaderNodeNewGeometry")
        rund = rechne("NORMALIZE", ort, typ="ShaderNodeVectorMath")
        k = n.new("ShaderNodeMix")
        k.data_type = "VECTOR"
        l.new(rechne("MULTIPLY", glatt.outputs[0], rechne("GREATER_THAN", mass, 0.965)), k.inputs["Factor"])
        vek = [i for i in k.inputs if i.type == "VECTOR" and i.name in "AB"]
        l.new(geo.outputs["Normal"], vek[0])
        l.new(rund, vek[1])
        l.new([i for i in k.outputs if i.type == "VECTOR"][0], b.inputs["Normal"])
    return m, glatt.outputs[0]


def _zacken(innen, aussen, zahl, schief=0.0):
    """Umriss mit Zähnen (schief: Sägezahn)."""
    return [(r * math.cos(w), r * math.sin(w)) for k in range(zahl) for w, r in
            ((2 * math.pi * (k + d) / zahl, r) for d, r in ((0.0, innen), (0.22 + schief, aussen), (0.45 + schief, aussen) if not schief else (0.80, innen), (0.70 if not schief else 0.92, innen)))]


class Szene:
    BLAETTER = 12

    def __init__(self, a, ding, farben, text):
        import bpy
        import rendern
        from basis import leuchten, objekt, text as schrift
        from mathutils import Matrix, Vector
        self.a, self.text, self.plan = a, text, zeitplan()
        form = DINGE[ding][0]
        self.halb = HALB[form]
        self.stufen = [Stufe(i, form, p, a.fps, a.seed) for i, p in enumerate(self.plan)]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.s = s = bpy.context.scene
        mitte, rand, metall = rendern.FARBEN[farben][:3]
        welt = bpy.data.worlds.new("Welt")
        s.world = welt
        welt.use_nodes = True
        h = welt.node_tree.nodes["Background"]
        h.inputs[0].default_value, h.inputs[1].default_value = (*[0.5 * c + 0.08 for c in mitte], 1), 0.8
        rendern.Szene._hintergrund(self, mitte, rand)
        bpy.data.objects["Wand"].scale = (9, 1, 9)
        bpy.data.objects["Wand"].location = (0, 5, -1.5)
        rendern.Szene._licht(self)
        mat, self.glatt = stoff(ding)
        for x in self.stufen:
            x.bauen(mat)
        gold = rendern._metall("Scheibe", metall)
        teller = objekt("Scheibe", rendern._scheibe("Scheibe", _zacken(1.10, 1.17, 44), 0.09), gold)
        teller.rotation_euler, teller.location = (math.pi / 2, 0, 0), (0, 0, BODEN - 0.045)
        self.teller = teller
        stahl = rendern._metall("Blatt", (0.42, 0.48, 0.58, 0.55), rau=0.30)
        netz = rendern._scheibe("Blatt", _zacken(0.60, 0.68, 26, 0.45), 0.012)
        self.blatt = [objekt(f"Blatt{i}", netz.copy(), stahl) for i in range(self.BLAETTER)]
        self.richtung = (Matrix.Rotation(math.pi / 2, 4, "Z"), Matrix.Identity(4), Matrix.Rotation(math.pi / 2, 4, "X"))
        cam = bpy.data.cameras.new("Kamera")
        cam.lens, cam.sensor_width, cam.sensor_fit = 100, 36, "HORIZONTAL"
        self.cam = objekt("Kamera", cam)
        s.camera = self.cam
        self.ziel = Vector((0, 0, 0.02))
        weiss, gelb = leuchten("Schrift", (1, 1, 1), 1.0), leuchten("Zahl", (1.0, 0.86, 0.22), 1.0)
        self.kopf = schrift("Kopf", "1 CUT", 0.30, (0, 1.05, -5), gelb)
        self.zahl = schrift("Zahl", "0 / 1", 0.15, (0, 0.80, -5), weiss)
        self.haken = schrift("Haken", text["haken"], 0.125, (0, 1.31, -5), weiss, breit=1.65)
        for o in (self.kopf, self.zahl, self.haken):
            o.parent, o.rotation_euler = self.cam, (0, 0, 0)
        # Sägeblätter: jeder Schnitt bekommt eins, bei sehr vielen Schnitten nur jeder x-te (sonst sieht man nichts mehr)
        self.fluege = []
        for i, x in enumerate(self.stufen):
            jede = max(1, len(x.ebene) // 60)
            self.fluege += [(float(z), i, *e) for e, z in list(zip(x.ebene, x.zeit))[::jede]]

    def bild(self, k):
        from mathutils import Matrix, Vector
        t = k / self.a.fps
        nr = max(i for i, p in enumerate(self.plan) if t >= p["an"] - 1e-6)
        st, p = self.stufen[nr], self.plan[nr]
        for i, x in enumerate(self.stufen):
            x.o.hide_render = i != nr
        st.stellen(t)
        self.glatt.default_value = 1.0 if t < p["fall"] else 0.0
        an = [f for f in self.fluege if abs(t - f[0]) < FLUG / 2][:self.BLAETTER]
        s = spalt(st.teile, st.ebene, st.zeit, t)
        for i, o in enumerate(self.blatt):
            o.hide_render = i >= len(an)
            if i >= len(an):
                continue
            z, _, achse, ebene = an[i]
            u = (t - z) / FLUG + 0.5
            wo = [0.0, 0.0, MITTE]
            wo[achse] += -self.halb + 2 * self.halb * ebene / st.teile[achse] + (s[achse][ebene - 1] + s[achse][ebene]) / 2
            if achse == 0:
                wo[2] += 1.35 * max(0.0, 1 - 2 * u)
                wo[1] += 3.0 * max(0.0, 2 * u - 1)
            else:
                wo[0] += (1 if achse == 2 else -1) * 2.1 * (2 * u - 1)
            o.matrix_world = Matrix.Translation(wo) @ self.richtung[achse] @ Matrix.Rotation(-22 * t, 4, "Y")
        # Schrift
        n = st.schnitte
        kopf, zahl = self.text["stufen"][nr], f"{st.getan(t):,} / {n:,}".replace(",", self.text["tausend"])
        if self.kopf.data.body != kopf:
            self.kopf.data.body = kopf
        if self.zahl.data.body != zahl:
            self.zahl.data.body = zahl
        self.kopf.scale = (1 + 0.22 * math.exp(-9 * (t - p["an"])) * (nr > 0),) * 3
        self.zahl.scale = (1 + 0.10 * (p["schnitt"] < t < p["fertig"] + 0.1),) * 3
        # Kamera: von schräg oben, fährt je Stufe langsam heran, kurzer Stoß beim Aufprall
        rng = np.random.default_rng(k)
        auf = t - p["fall"] - 0.38
        wackel = 0.012 * math.exp(-7 * auf) if auf > 0 else 0.004 * (p["schnitt"] < t < p["fertig"]) * (nr > 0)
        weit = 7.5 - 0.35 * (t - p["an"]) / (p["ende"] - p["an"])
        w = math.radians(17)
        ort = Vector((0, -weit * math.cos(w), weit * math.sin(w))) + self.ziel
        self.cam.location = ort + Vector((*(rng.uniform(-1, 1, 2) * wackel), rng.uniform(-1, 1) * wackel))
        self.cam.rotation_euler = (math.pi / 2 - w, 0, 0)
        self.teller.rotation_euler = (math.pi / 2, 0, 0.10 * t)


def ereignisse(plan):
    """Für den Ton: Schnitte (Sekunde, Stufe), Fall und Dauer."""
    return {"schnitte": [(float(z), i) for i, p in enumerate(plan) for z in schnittzeiten(p, i)[1]], "stufen": plan, "ende": plan[-1]["ende"]}
