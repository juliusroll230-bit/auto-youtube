"""Maschinen-Baukasten: Ein Thema kommt ganz aus dem Skript (Teile, Bewegungen, Kamera, Schilder), ohne neuen Code.

x = rechts, y = nach hinten, z = nach oben, die Kamera steht vorn (-y). Winkel in Grad, positiv dreht um y im Uhrzeigersinn (von vorn gesehen).
Anleitung mit allen Feldern: pc/agenten/technik.md. Ohne Blender importierbar (pruefen.py), bpy wird erst beim Bauen geladen.
"""
import math

FORMEN = ("kiste", "rolle", "rohr", "kugel", "ring", "drehteil", "profil", "zahnrad", "riemen", "spirale", "schlauch", "klumpen", "wasser", "waesche", "gruppe")
ARTEN = ("matt", "metall", "lack", "glas", "gummi", "stein", "tuch", "wasser", "leuchtet")
TUT = ("dreht", "kippt", "faehrt", "da", "weg", "groesse", "wackelt", "glueht", "fuellt")
FOLGT = ("getriebe", "kolben", "pleuel", "nocken", "blitz")
STROEME = {"wasser": ((0.10, 0.45, 0.95), "wasser"), "luft": ((0.75, 0.92, 1.0), "leuchtet"), "benzin": ((1.0, 0.62, 0.10), "leuchtet"),
           "abgas": ((0.16, 0.15, 0.15), "matt"), "strom": ((1.0, 0.85, 0.10), "leuchtet"), "waerme": ((1.0, 0.25, 0.05), "leuchtet"),
           "kaelte": ((0.30, 0.75, 1.0), "leuchtet"), "oel": ((0.75, 0.42, 0.05), "lack")}
FARBWELTEN = {"petrol": ((0.02, 0.10, 0.17), (0.10, 0.44, 0.52)), "sand": ((0.80, 0.42, 0.12), (1.0, 0.80, 0.46)), "himmel": ((0.03, 0.17, 0.48), (0.30, 0.66, 0.95)),
              "beere": ((0.16, 0.03, 0.22), (0.62, 0.20, 0.50)), "nacht": ((0.01, 0.02, 0.07), (0.07, 0.12, 0.32)), "glut": ((0.18, 0.02, 0.02), (0.85, 0.30, 0.10))}
SCHILDFARBEN = {"weiss": (0.92, 0.95, 1.0), "gelb": (1.0, 0.80, 0.08), "rot": (1.0, 0.33, 0.26), "blau": (0.45, 0.80, 1.0), "gruen": (0.50, 0.95, 0.45)}
TAKT = 720.0                    # ein Arbeitsspiel beim Viertakter in Grad der Kurbelwelle
TRAGEN, FALLEN = 160.0, 75.0    # Wäsche: so weit nimmt die Trommel sie mit, so lange fällt sie (in Grad Trommeldrehung)
RASTER = 240


def weich(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def feder(u):
    return 0.0 if u <= 0 else 1 - math.exp(-5.5 * u) * math.cos(9 * u)


def mischen(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * u


class Spur:
    """Wert über die Zeit: Startwert und weiche Übergänge [(ab, dauer, ziel, feder)]."""

    def __init__(self, start):
        self.start, self.punkte = start, []

    def dazu(self, ab, dauer, ziel, federt=False):
        self.punkte.append((ab, max(0.01, dauer), ziel, federt))
        self.punkte.sort(key=lambda p: p[0])

    def __call__(self, t):
        w = self.start
        for ab, dauer, ziel, federt in self.punkte:
            if t > ab:
                u = (t - ab) / dauer
                w = mischen(w, ziel, feder(u * 0.9) if federt else weich(u))
        return w


class Lauf:
    """Umdrehungen über die Zeit aus wechselndem Tempo (Umdrehungen pro Sekunde), einmal vorgerechnet."""

    def __init__(self, tempo, dauer):
        self.tempo, self.summe, x = tempo, [0.0], 0.0
        for k in range(int((dauer + 1) * RASTER)):
            x += tempo(k / RASTER) / RASTER
            self.summe.append(x)

    def __call__(self, t):
        i = max(0.0, t * RASTER)
        k = min(int(i), len(self.summe) - 2)
        return self.summe[k] + (self.summe[k + 1] - self.summe[k]) * (i - k)


def kurbel(grad, hub, pleuel):
    """(x und z des Kurbelzapfens, Höhe des Kolbenbolzens, Neigung des Pleuels in Grad) über der Mitte der Kurbelwelle."""
    a = math.radians(grad)
    x, z = hub * math.sin(a), hub * math.cos(a)
    h = math.sqrt(max(1e-6, pleuel ** 2 - x ** 2))
    return x, z, z + h, math.degrees(math.atan2(-x, h))


def im_takt(grad, von, bis):
    """0 bis 1: wie weit eine Stelle im Arbeitsspiel (von bis bis, Grad) gerade läuft, sonst None."""
    g = grad % TAKT
    laenge = (bis - von) % TAKT or TAKT
    d = (g - von) % TAKT
    return d / laenge if d < laenge else None


def waesche_ort(grad, tempo, i, n, r, bogen=360.0):
    """(x, z) eines Wäschestücks in der Trommel (Radius r bis zur Mitte des Stücks). Langsam: mitnehmen und fallen lassen, schnell: klebt an der Wand,
    verteilt auf bogen Grad (unter 360 liegt die Wäsche auf einer Seite: Unwucht)."""
    runde = TRAGEN + FALLEN
    p = (grad + i * runde / n) % runde
    ort = lambda b: (-r * math.sin(math.radians(b)), -r * math.cos(math.radians(b)))  # noqa: E731
    if p < TRAGEN:
        x, z = ort(p - 25)
    else:
        u, (x0, z0), (x1, z1) = (p - TRAGEN) / FALLEN, ort(TRAGEN - 25), ort(-25)
        x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u * u + 0.35 * r * u * (1 - u)
    k = weich((abs(tempo) - 1.1) / 0.8)
    a = math.radians(grad + i * bogen / n)
    return x + (r * math.sin(a) - x) * k, z + (r * math.cos(a) - z) * k


def _drehung(achse, grad):
    from mathutils import Matrix
    return Matrix.Rotation(math.radians(grad), 4, achse.upper())


class Teil:
    def __init__(self, d, objekte, eltern):
        self.d, self.objekte, self.eltern = d, objekte, eltern
        self.achse, self.folgt = d.get("achse", "y"), d.get("folgt")
        self.pos = tuple(d.get("pos", (0, 0, 0)))
        self.weg, self.kipp, self.gross, self.fuell = Spur((0.0, 0.0, 0.0)), Spur(0.0), Spur(0.0 if d.get("versteckt") else 1.0), Spur(float(d.get("stand", 0)))
        self.tempo, self.lauf, self.wackeln, self.gluehen = Spur(0.0), None, [], []


class Thema:
    """Baut die Teile aus dem Skript und stellt sie auf die Zeit t. Gleiche Schnittstelle wie die Themen in themen/."""

    def __init__(self, studio, sk, zeiten, dauer):
        self.st, self.sk, self.z = studio, sk, zeiten
        self.enden = [*zeiten[1:], dauer]
        self.szenen = sk["szenen"]
        self.leuchtend = {t["teil"] for s in self.szenen for t in s.get("tut", []) if t["art"] == "glueht"}
        self.teile = {}
        for d in sk["teile"]:
            self._bauen(d)
        self._ablauf(dauer)
        self.stroeme = [x for i, s in enumerate(self.szenen) for f in s.get("stroeme", []) for x in rundum(f, lambda g: self._strom(i, g))]
        from studio import Schild
        self.schilder = [(i, d, Schild(studio, d["text"], SCHILDFARBEN[d.get("farbe", "weiss")])) for i, s in enumerate(self.szenen) for d in s.get("schilder", [])]
        self.lagen = self._kamera()

    # --- Bauen ----------------------------------------------------------------
    def _stoff(self, d):
        import formen
        farbe, art = d.get("farbe", "grau"), d.get("art", "matt")
        name = f"T-{d['id']}" if d["id"] in self.leuchtend else f"{farbe}-{art}"
        return self.st.stoff(name, formen.farbe(farbe), art)

    def _bauen(self, d):
        import bpy
        from mathutils import Euler, Matrix, Vector
        eltern = self.teile[d["an"]].objekte[0] if d.get("an") else None
        n, achse = int((d.get("mal") or {}).get("anzahl", 1)), (d.get("mal") or {}).get("achse", "y")
        schritt = (d.get("mal") or {}).get("schritt")
        objekte = []
        for k in range(n):
            if k and d["form"] != "waesche":
                o = objekte[0].copy()
                bpy.context.scene.collection.objects.link(o)
            else:
                o = self._form(d)
            o.name = d["id"]
            lage = Matrix.Translation(Vector(schritt) * k) if schritt else _drehung(achse, 360 * k / n)
            o["lage"] = [x for zeile in lage for x in zeile]
            innen = o["innen"] if "innen" in o else [x for zeile in o.matrix_basis for x in zeile]
            o["innen"] = innen
            o.parent = eltern
            if d.get("art") in ("glas", "wasser"):
                o.visible_shadow = False
            objekte.append(o)
        t = Teil(d, objekte, d.get("an"))
        t.grund = Euler([math.radians(x) for x in d.get("dreh", (0, 0, 0))]).to_matrix().to_4x4()
        t.lagen = [Matrix([list(o["lage"])[i * 4:i * 4 + 4] for i in range(4)]) for o in objekte]
        t.innen = [Matrix([list(o["innen"])[i * 4:i * 4 + 4] for i in range(4)]) for o in objekte]
        self.teile[d["id"]] = t

    def _form(self, d):
        import bpy
        st, f, stoff, name = self.st, d["form"], self._stoff(d), d["id"]
        achse, fase = d.get("achse", "y"), d.get("fase", 0.04)
        if f == "gruppe":
            o = bpy.data.objects.new(name, None)
            bpy.context.scene.collection.objects.link(o)
            return o
        if f == "kiste":
            b, t, h = d["groesse"]
            o = st.kiste(name, (-b / 2, -t / 2, -h / 2), (b / 2, t / 2, h / 2), stoff, 0 if d.get("schnitt") else min(fase, min(b, t, h) / 3))
        elif f == "rolle":
            o = st.rolle(name, d["r"], d["laenge"], stoff, achse, d.get("r2"), 64, 0 if d.get("schnitt") else min(fase, d["r"] / 4, d["laenge"] / 4))
        elif f in ("rohr", "ring", "drehteil", "kugel"):
            o = st.dreh(name, self._umriss(d), stoff, achse, *d.get("offen", (0, 0)))
            if d.get("loecher"):
                st.punkte(o, d, st.stoff("Loch", (0.02, 0.025, 0.035), "matt"))
        elif f == "profil":
            o = st.profil(name, d["punkte"], d["dicke"], stoff, min(fase, d["dicke"] / 3), d.get("ausschnitte", ()))
        elif f == "zahnrad":
            o = st.profil(name, zahnrad(d["r"], d["zaehne"], d.get("tiefe", 0.0)), d["dicke"], stoff, min(fase, d["dicke"] / 4, 0.02), [kreis(d["loch"])] if d.get("loch") else ())
        elif f == "riemen":
            o = st.profil(name, riemen(d["scheiben"], d.get("staerke", 0.08)), d["dicke"], stoff, 0.01, [riemen(d["scheiben"], 0.0)])
        elif f == "spirale":
            o = st.spirale(name, d["r"], d["hoehe"], d.get("windungen", 6), d.get("draht", 0.05), stoff)
        elif f == "schlauch":
            o = st.schlauch(name, d["punkte"], d["r"], stoff)
        elif f == "klumpen":
            o = st.klumpen(name, d["r"], stoff, d.get("nummer", 1), d.get("flach", 0.6))
        elif f == "wasser":
            o = st.wasser(name, d, stoff)
        else:                                     # waesche: Stücke einzeln, der Halter ist leer
            o = bpy.data.objects.new(name, None)
            bpy.context.scene.collection.objects.link(o)
            import formen
            n, r = d.get("anzahl", 7), d["r"]
            o_teile = []
            for i in range(n):
                g = d.get("stueck", 0.30) * r * (0.85 + 0.3 * ((i * 7) % 5) / 4)
                farbe = d["farben"][i % len(d["farben"])]
                w = st.klumpen(f"{name} {i}", g, st.stoff(f"{farbe}-tuch", formen.farbe(farbe), "tuch"), i + 1, 0.62)
                w.parent = o
                o_teile.append((w, g, (((i * 5) % n) / max(1, n - 1) - 0.5) * (d["laenge"] - 1.2 * g)))
            self.waesche = getattr(self, "waesche", {})
            self.waesche[name] = o_teile
            return o
        if d.get("schnitt"):
            o = st.ohne(o, [self._messer(x) for x in d["schnitt"]])
        return o

    def _messer(self, x):
        """Weggeschnittener Körper: {"von": [..], "bis": [..]} oder {"r": .., "laenge": .., "achse": "y", "pos": [..]}, Maße im Teil selbst."""
        if "von" in x:
            return self.st.kiste("weg", x["von"], x["bis"], None, 0)
        o = self.st.rolle("weg", x["r"], x["laenge"], None, x.get("achse", "y"), None, 72, 0)
        o.location = x.get("pos", (0, 0, 0))
        return o

    @staticmethod
    def _umriss(d):
        f = d["form"]
        if f == "drehteil":
            return [tuple(p) for p in d["punkte"]]
        if f == "kugel":
            r = d["r"]
            return [(r * math.sin(math.pi * k / 24), -r * math.cos(math.pi * k / 24)) for k in range(25)]
        if f == "ring":
            return [(d["r"] + d["dick"] * math.cos(2 * math.pi * k / 16), d["dick"] * math.sin(2 * math.pi * k / 16)) for k in range(16)]
        r, i, w = d["r"], d["innen"], d["laenge"] / 2
        u = [(i, -w), (r, -w), (r, w)]
        b = d.get("boden", 0)                     # Rückwand am hinteren Ende
        return u + ([(0, w), (0, w - b), (i, w - b)] if b else [(i, w)])

    # --- Ablauf ---------------------------------------------------------------
    def _zeit(self, i, x, dauer=0.8):
        ab = self.z[i] + x.get("ab", 0.0)
        d = x.get("dauer", dauer)
        return ab, (self.enden[i] - ab) if d == "szene" else d

    def _ablauf(self, dauer):
        for i, s in enumerate(self.szenen):
            for x in s.get("tut", []):
                t, (ab, d) = self.teile[x["teil"]], self._zeit(i, x)
                a = x["art"]
                if a == "dreht":
                    t.tempo.dazu(ab, x.get("dauer", 0.7) if x.get("dauer") != "szene" else d, float(x["tempo"]))
                elif a == "kippt":
                    t.kipp.dazu(ab, d, float(x["grad"]), x.get("feder", False))
                elif a == "faehrt":
                    t.weg.dazu(ab, d, tuple(x["nach"]), x.get("feder", False))
                elif a in ("da", "weg", "groesse"):
                    t.gross.dazu(ab, x.get("dauer", 0.45) if x.get("dauer") != "szene" else d, {"da": 1.0, "weg": 0.0}.get(a, x.get("auf", 1.0)), a == "da")
                elif a == "fuellt":
                    t.fuell.dazu(ab, d, float(x["auf"]))
                else:
                    ende = self.z[i] + x["bis"] if x.get("bis") else self.enden[i]
                    (t.wackeln if a == "wackelt" else t.gluehen).append((ab, ende, x))
        for t in self.teile.values():
            if t.tempo.punkte:
                t.lauf = Lauf(t.tempo, dauer)

    def winkel(self, tid, t):
        """Ganzer Drehwinkel eines Teils in Grad (Lauf, Kippen und Getriebe)."""
        p = self.teile[tid]
        g = p.kipp(t) + (360 * p.lauf(t) if p.lauf else 0.0)
        if p.folgt and p.folgt["art"] == "getriebe":
            g += self.winkel(p.folgt["teil"], t) * p.folgt["faktor"]
        return g + p.d.get("phase", 0.0)

    def drehzahl(self, tid, t):
        return (self.winkel(tid, t + 0.02) - self.winkel(tid, t - 0.02)) / 0.04 / 360

    def setzen(self, t, z):
        import bpy
        from mathutils import Matrix, Vector
        da = {None: True}
        for tid, p in self.teile.items():
            ort, grad, gross = Vector(p.pos) + Vector(p.weg(t)), self.winkel(tid, t), p.gross(t)
            f = p.folgt
            if f and f["art"] != "getriebe":
                g = self.winkel(f["teil"], t) + f.get("phase", 0.0)
                if f["art"] == "kolben":
                    ort.z += kurbel(g, f["hub"], f["pleuel"])[2]
                elif f["art"] == "pleuel":
                    x, h, _, neigung = kurbel(g, f["hub"], f["pleuel"])
                    ort += Vector((x, 0, h))
                    grad += neigung
                else:
                    u = im_takt(g * f.get("faktor", 1.0), f["von"], f["bis"])
                    if f["art"] == "nocken":
                        ort += Vector(f["nach"]) * (math.sin(math.pi * u) if u is not None else 0.0)
                    else:
                        gross *= math.sin(math.pi * u ** 0.45) if u is not None and u > 0 else 0.0
            for ab, ende, x in p.wackeln:
                if ab < t < ende:
                    k, w = weich((t - ab) / 0.4) * weich((ende - t) / 0.3) * x.get("weite", 0.05), 2 * math.pi * x.get("tempo", 5) * (t - ab)
                    ort += Vector((k * math.sin(w), 0, 0.7 * k * math.sin(1.7 * w + 1)))
            da[tid] = da[p.eltern] and gross > 0.01 and (p.d["form"] != "wasser" or p.fuell(t) > 0.004)
            m = Matrix.Translation(ort) @ _drehung(p.achse, grad) @ p.grund
            for o, lage, innen in zip(p.objekte, p.lagen, p.innen):
                o.matrix_basis = lage @ m @ innen @ Matrix.Diagonal((*(max(1e-4, gross),) * 3, 1))
                o.hide_render = not da[tid]
            if tid in self.leuchtend:
                self._gluehen(p, t)
            if p.d["form"] == "wasser":
                self.st.wasser_setzen(p.objekte[0], p.d, p.fuell(t), t)
            if p.d["form"] == "waesche":
                g, v = self.winkel(p.d["trommel"], t), self.drehzahl(p.d["trommel"], t)
                for i, (o, gr, y) in enumerate(self.waesche[tid]):
                    x, h = waesche_ort(g, v, i, len(self.waesche[tid]), p.d["r"] - 0.62 * gr, p.d.get("bogen", 360.0))
                    o.hide_render = not da[tid]
                    o.location, o.rotation_euler = (x, y, h), (0.6 * i, math.atan2(x, h) + 1.57 * weich((abs(v) - 1.1) / 0.8) + (1 - weich((abs(v) - 1.1) / 0.8)) * g / 70, 0.4 * i)
        self._stroemen(t)
        bpy.context.view_layer.update()

    def _gluehen(self, p, t):
        b = self.st.stoffe[f"T-{p.d['id']}"][1]
        an = max((weich((t - a) / 0.3) * weich((e - t) / 0.3) * (0.75 + 0.25 * math.sin(7 * (t - a))) for a, e, _ in p.gluehen if a < t < e), default=0.0)
        import formen
        b.inputs["Emission Color"].default_value = (*formen.farbe(p.gluehen[0][2].get("farbe", "gold")), 1)
        b.inputs["Emission Strength"].default_value = 0.9 * an + (3.0 if p.d.get("art") == "leuchtet" else 0.0)

    # --- Ströme ---------------------------------------------------------------
    def _strom(self, i, f):
        """Tropfen, die einen Weg entlang laufen (Wasser, Luft, Benzin, Abgas, Strom …), nur in ihrer Szene."""
        farbe, art = STROEME[f["was"]]
        stoff = self.st.stoff("Strom-" + f["was"], farbe, art)
        n = f.get("menge", 14)
        eltern = self.teile[f["an"]].objekte[0] if f.get("an") else None
        tropfen = [self.st.klumpen("Tropfen", f.get("dick", 0.09), stoff, 1, 1.0, fein=2) if not k else None for k in range(n)]
        import bpy
        for k in range(1, n):
            tropfen[k] = tropfen[0].copy()
            bpy.context.scene.collection.objects.link(tropfen[k])
        for o in tropfen:
            o.parent, o.visible_shadow = eltern, False
        w = f["weg"]
        laengen = [math.dist(a, b) for a, b in zip(w, w[1:])]
        return {"i": i, "f": f, "tropfen": tropfen, "laengen": laengen, "ganz": sum(laengen)}

    def _stroemen(self, t):
        for s in self.stroeme:
            f, i = s["f"], s["i"]
            ab, ende = self.z[i] + f.get("ab", 0.0), self.z[i] + f["bis"] if f.get("bis") else self.enden[i]
            an = ab < t < ende
            for k, o in enumerate(s["tropfen"]):
                strecke = f.get("tempo", 3.0) * (t - ab) - k * s["ganz"] / len(s["tropfen"])
                o.hide_render = not an or strecke < 0
                if o.hide_render:
                    continue
                d = strecke % s["ganz"]
                u = d / s["ganz"]
                for a, b, l in zip(f["weg"], f["weg"][1:], s["laengen"]):
                    if d <= l or l is s["laengen"][-1]:
                        break
                    d -= l
                p = mischen(a, b, min(1.0, d / max(l, 1e-6)))
                streu = f.get("breit", 0.12)
                o.location = tuple(x + streu * math.sin(k * (3.1 + 1.7 * j) + j) * (0.4 + 0.6 * u) for j, x in enumerate(p))
                g = min(1.0, 7 * u, 7 * (1 - u)) * (0.75 + 0.5 * ((k * 7) % 5) / 4)
                o.scale = (max(0.02, g),) * 3

    # --- Bild -----------------------------------------------------------------
    def _kamera(self):
        out, alt = [], {"auf": [0, 0, 0], "weit": 10, "dreh": 20, "hoch": 12}
        for s in self.szenen:
            alt = {**alt, **{k: v for k, v in (s.get("kamera") or {}).items() if k != "hart"}}
            out.append({**alt, "hart": bool((s.get("kamera") or {}).get("hart"))})
        return out

    def _ort(self, auf):
        return self.teile[auf].objekte[0].matrix_world.translation if isinstance(auf, str) else auf

    def _szene(self, t):
        return max(k for k in range(len(self.z)) if self.z[k] <= t + 1e-6)

    def kamera(self, t, z):
        i = self._szene(t)
        a = self.lagen[i]
        vor, u = (a, 1.0) if i == 0 or a["hart"] else (self.lagen[i - 1], weich((t - z[i] + 0.12) / 0.85))
        drift = min(5.0, t - z[i])
        m = lambda k: mischen(vor[k], a[k], u)  # noqa: E731
        return mischen(tuple(self._ort(vor["auf"])), tuple(self._ort(a["auf"])), u), m("weit") * (1 - 0.016 * drift), m("dreh") + 1.3 * drift, m("hoch")

    def hintergrund(self, t, z):
        i = self._szene(t)
        return FARBWELTEN[self.szenen[i].get("farbwelt") or self.sk.get("farbwelt", "petrol")]

    def beschriften(self, t, z):
        for i, d, schild in self.schilder:
            ende = z[i] + d["bis"] if d.get("bis") else self.enden[i] - 0.1
            an = weich((t - z[i] - d.get("ab", 0.4)) / 0.35) * (1 - weich((t - ende) / 0.2)) if t >= z[i] else 0.0
            punkt = d.get("punkt", (0, 0, 0))
            if an > 0.01 and d.get("teil"):
                from mathutils import Vector
                o = self.teile[d["teil"]].objekte[0]
                punkt = o.matrix_world.translation + o.matrix_world.to_3x3() @ Vector(punkt) if d.get("dreht_mit") else o.matrix_world.translation + Vector(punkt)
            schild.setzen(punkt, d.get("wo", (0.0, 0.60)), an)

    def gross(self, t, z):
        """Große Zahl oben im Bild: (Text, Beginn) oder None."""
        i = self._szene(t)
        g = self.szenen[i].get("gross")
        return (g["text"], z[i] + g.get("ab", 0.3)) if g and t >= z[i] + g.get("ab", 0.3) and t < self.enden[i] - 0.05 else None


def rundum(f, bauen):
    """Ein Strom oder, mit "mal": {"anzahl": n}, derselbe Weg n-mal rund um die y-Achse."""
    n = int((f.get("mal") or {}).get("anzahl", 1))
    out = []
    for k in range(n):
        w = 2 * math.pi * k / n
        out.append(bauen({**f, "weg": [(x * math.cos(w) + z * math.sin(w), y, z * math.cos(w) - x * math.sin(w)) for x, y, z in f["weg"]]}))
    return out


# --- Umrisse ------------------------------------------------------------------
def kreis(r, n=48, mitte=(0, 0)):
    return [(mitte[0] + r * math.cos(2 * math.pi * k / n), mitte[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def zahnrad(r, zaehne, tiefe=0.0):
    """Umriss mit schrägen Zähnen, r = Außenradius."""
    innen, p = r - (tiefe or 2.2 * r / zaehne), []
    for k in range(zaehne):
        for anteil, rr in ((0.0, innen), (0.22, innen), (0.36, r), (0.64, r), (0.78, innen)):
            w = 2 * math.pi * (k + anteil) / zaehne
            p.append((rr * math.sin(w), rr * math.cos(w)))
    return p


def riemen(scheiben, dazu):
    """Umriss eines Riemens um zwei Scheiben [[x, z, r], [x, z, r]]."""
    (x1, z1, r1), (x2, z2, r2) = scheiben
    d, w = math.hypot(x2 - x1, z2 - z1), math.atan2(z2 - z1, x2 - x1)
    b = math.acos(max(-1.0, min(1.0, (r1 - r2) / d)))
    p = []
    for (x, z, r), von, bis in (((x1, z1, r1), w + b, w + 2 * math.pi - b), ((x2, z2, r2), w - b, w + b)):
        p += [(x + (r + dazu) * math.cos(von + (bis - von) * k / 28), z + (r + dazu) * math.sin(von + (bis - von) * k / 28)) for k in range(29)]
    return p
