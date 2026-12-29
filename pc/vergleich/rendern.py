"""3D-Vergleiche in Blender: Dinge von klein nach groß im echten Größenverhältnis, die Kamera fliegt immer weiter hinaus.

    blender -b --factory-startup -P rendern.py -- --skript skripte/nische-0001-….json --aus C:\\Videos\\nische
Die Kamera bleibt stehen, die Welt schrumpft um sie herum. So passt eine Ameise neben einen Berg, ohne dass Blender ungenau wird.
Aufbau der Skripte: pc/agenten/nische.md, Prüfung: python pruefen.py skript.json
"""
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER), os.path.join(os.path.dirname(HIER), "stadt")]
import numpy as np  # noqa: E402

import anfang  # noqa: E402
import basis  # noqa: E402
import figur  # noqa: E402
import formen  # noqa: E402
import klang  # noqa: E402
import stimme  # noqa: E402
from untertitel import Untertitel, bloecke, worte  # noqa: E402

LINSE, FLUG = 40, 0.55          # Sekunden für den Flug zum nächsten Ding
FARBWELT = {                    # Boden, Linien, Himmel unten, Himmel oben: Anfang und Ende des Videos
    "wiese": (((0.16, 0.46, 0.12), (0.30, 0.62, 0.20), (0.72, 0.90, 1.0), (0.16, 0.50, 0.95)), ((0.05, 0.10, 0.26), (0.14, 0.26, 0.55), (0.30, 0.20, 0.55), (0.01, 0.01, 0.06))),
    "sand": (((0.72, 0.46, 0.20), (0.90, 0.66, 0.34), (1.0, 0.86, 0.62), (0.96, 0.46, 0.26)), ((0.20, 0.05, 0.12), (0.45, 0.13, 0.22), (0.70, 0.16, 0.26), (0.05, 0.01, 0.08))),
    "nacht": (((0.03, 0.09, 0.16), (0.08, 0.32, 0.42), (0.10, 0.30, 0.44), (0.01, 0.03, 0.10)), ((0.08, 0.02, 0.16), (0.34, 0.12, 0.60), (0.34, 0.08, 0.44), (0.01, 0.00, 0.05))),
}


def weich(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Bild:
    def __init__(self, a, sk, plan):
        import bpy
        self.a, self.sk, self.plan = a, sk, plan
        bpy.ops.wm.read_factory_settings(use_empty=True)
        formen.leeren()
        self.s = s = bpy.context.scene
        self._welt()
        so = bpy.data.lights.new("Sonne", "SUN")
        so.energy, so.angle, so.color = 2.8, math.radians(5), (1, 0.95, 0.87)
        o = basis.objekt("Sonne", so)
        o.rotation_euler = (math.radians(46), math.radians(6), math.radians(-32))
        cam = bpy.data.cameras.new("Kamera")
        cam.lens, cam.sensor_width, cam.sensor_fit, cam.clip_start, cam.clip_end = LINSE, 36, "HORIZONTAL", 0.05, 400
        self.kamera = basis.objekt("Kamera", cam)
        s.camera = self.kamera
        dist, neig, hoch = LINSE / 36, math.radians(7), 0.2 * 16 / 9          # Bildbreite = 1 Einheit
        self.kamera.location = (0, -dist * math.cos(neig), hoch + dist * math.sin(neig))
        self.kamera.rotation_euler = (math.pi / 2 - neig, 0, 0)
        self.name = Untertitel(self.kamera, LINSE, hoehe=0.345, gross=0.105)
        self.zahl = Untertitel(self.kamera, LINSE, hoehe=0.275, gross=0.088)
        self.unter = Untertitel(self.kamera, LINSE, hoehe=-0.27, gross=0.098, kontur=0.11)
        self.dinge = [self._ding(d) for d in sk["dinge"]]
        x, self.x, self.sicht = 0.0, [], []
        for i, d in enumerate(self.dinge):
            if i:
                v = self.dinge[i - 1]
                x += v["b"] / 2 + 0.55 * self.sicht[-1] + d["b"] / 2
            self.x.append(x)
            self.sicht.append(max(1.35 * d["b"], 1.42 * d["h"]))       # oben bleibt Platz für Name und Größe
        h = sk["haken"].split()                                                # Einstieg in zwei Zeilen, damit er groß ist
        self.haken = min((" ".join(h[:i]) + "\n" + " ".join(h[i:]) for i in range(1, len(h))), key=lambda z: max(map(len, z.split("\n"))), default=sk["haken"])
        self.netze = [self._netz(i) for i in range(2)]

    def _ding(self, d):
        """Baut das Ding und misst es aus: Höhe wird genau „meter“, Unterkante steht auf dem Boden."""
        import bpy
        from mathutils import Vector
        if d.get("was") == "mensch":
            f = figur.Figur("mensch", d.get("aussehen") or {})
            f.sichtbar(True)
            f.setzen("steht", 1.0)
            g = f.wurzel
        else:
            f, g = None, formen.gruppe(d.get("teile") or formen.DINGE[d["was"]], d["name"])
        bpy.context.view_layer.update()
        teile = list(f.alle if f else g.children)
        ecken = [o.matrix_world @ Vector(e) for o in teile if not o.hide_render for e in o.bound_box]
        z = [e.z for e in ecken]
        xs = [e.x for e in ecken]
        eins = d["meter"] / max(1e-6, max(z) - min(z))
        h = formen.gruppe([], "Halter")
        g.parent = h
        g.location = (-(max(xs) + min(xs)) / 2, 0, -min(z))
        return {"halter": h, "teile": teile, "figur": f, "eins": eins, "h": d["meter"], "b": (max(xs) - min(xs)) * eins}

    def _welt(self):
        import bpy
        w = bpy.data.worlds.new("Welt")
        self.s.world = w
        w.use_nodes = True
        n = w.node_tree
        n.nodes.clear()
        aus, hg, ra, xyz, ko = (n.nodes.new("ShaderNode" + x) for x in ("OutputWorld", "Background", "ValToRGB", "SeparateXYZ", "TexCoord"))
        for v, z in ((ko.outputs["Generated"], xyz.inputs[0]), (xyz.outputs["Z"], ra.inputs[0]), (ra.outputs[0], hg.inputs[0]), (hg.outputs[0], aus.inputs[0])):
            n.links.new(v, z)
        ra.color_ramp.elements[1].position = 0.6
        hg.inputs[1].default_value = 0.85
        self.himmel = ra.color_ramp
        m, b = basis.material("Boden", **{"Roughness": 0.9})
        self.boden = b
        me = bpy.data.meshes.new("Boden")
        me.from_pydata([(-200, -5, 0), (200, -5, 0), (200, 300, 0), (-200, 300, 0)], [], [(0, 1, 2, 3)])
        basis.objekt("Boden", me, m).location = (0, 0, -0.002)

    def _netz(self, i):
        """Linien am Boden, Abstand immer eine Zehnerpotenz: so sieht man, wie schnell es größer wird."""
        import bpy
        v, f, n = [], [], 40
        for k in range(-n, n + 1):
            for quer in (0, 1):
                d = 0.012
                p = [(k - d, -n, 0), (k + d, -n, 0), (k + d, n, 0), (k - d, n, 0)]
                f.append(tuple(range(len(v), len(v) + 4)))
                v += [(y, x, 0.0003) if quer else (x, y, 0) for x, y, _ in p]
        me = bpy.data.meshes.new("Netz")
        me.from_pydata(v, [], f)
        m, b = basis.material(f"Netz{i}", **{"Roughness": 0.9})
        o = basis.objekt(f"Netz{i}", me, m)
        o.visible_shadow = False
        return o, b

    def blick(self, t):
        """(Mitte x, Bildbreite in Metern, Nummer des Dings, Zeit seit Ankunft)."""
        an = self.plan["an"]                                                   # Ankunftszeit je Ding
        n = len(an)
        if t < an[0]:                                                          # Einstieg: vom größten in einem Zug zum kleinsten
            u = weich((t - 0.35) / max(0.2, an[0] - 0.35))
            return self._zwischen(n - 1, 0, u) + (n - 1 if u < 0.5 else 0, t)
        i = max(k for k in range(n) if an[k] <= t)
        if i + 1 < n and t > an[i + 1] - FLUG:
            return self._zwischen(i, i + 1, weich((t - an[i + 1] + FLUG) / FLUG)) + (i, t - an[i])
        return (self.x[i], self.sicht[i] * (1 - 0.012 * min(3, t - an[i])), i, t - an[i])

    def _zwischen(self, i, j, u):
        a, b = self.sicht[i], self.sicht[j]
        v = math.exp(math.log(a) * (1 - u) + math.log(b) * u)
        w = u if abs(a - b) / max(a, b) < 0.02 else (v - a) / (b - a)
        return (self.x[i] + (self.x[j] - self.x[i]) * w, v)

    def bild(self, k):
        t = k / self.a.fps
        cx, v, i, seit = self.blick(t)
        for j, d in enumerate(self.dinge):
            g = d["h"] / v
            weg = g < 0.004 or abs((self.x[j] - cx) / v) - d["b"] / v / 2 > 30
            for o in d["teile"]:
                if o.hide_render != weg and not (d["figur"] and not weg):
                    o.hide_render = weg
            if weg:
                continue
            wipp = 1 + (0.05 * math.exp(-6 * seit) * math.sin(22 * seit) if j == i and t >= self.plan["an"][0] else 0)
            d["halter"].location = ((self.x[j] - cx) / v, 0, 0)
            d["halter"].scale = (d["eins"] / v / wipp ** 0.5, d["eins"] / v / wipp ** 0.5, d["eins"] / v * wipp)
            if d["figur"]:
                d["figur"].sichtbar(True)
                ort = tuple(d["figur"].wurzel.location)
                d["figur"].setzen("winkt" if j == i else "steht", max(0, seit) if j == i else 1.0, ort)
        # Farben: Anfang nach Ende
        p = weich((self.x[i] and math.log(v / self.sicht[0]) / math.log(self.sicht[-1] / self.sicht[0])) if self.sicht[-1] > self.sicht[0] else 0)
        a, b = FARBWELT[self.sk.get("farbwelt", "wiese")]
        f = [tuple(x + (y - x) * p for x, y in zip(m, n)) for m, n in zip(a, b)]
        self.boden.inputs["Base Color"].default_value = (*f[0], 1)
        self.himmel.elements[0].color, self.himmel.elements[1].color = (*f[2], 1), (*f[3], 1)
        zehn = math.log10(v)
        for m, (o, stoff) in enumerate(self.netze):
            schritt = 10.0 ** (math.floor(zehn) + m)
            an = 1 - (zehn - math.floor(zehn)) if m == 0 else 1.0              # feines Netz verblasst, grobes bleibt
            o.scale = (schritt / v,) * 3
            o.location = (-(cx % schritt) / v, 0, 0.0004 * m)
            stoff.inputs["Base Color"].default_value = (*[x * (1 - an) + y * an for x, y in zip(f[0], f[1])], 1)
        # Schrift
        start = self.plan["an"][0]
        if t < start - 0.15:
            self.name.setzen([(self.haken, 0.0, 1, False, 0)], t + 0.4)
            self.zahl.setzen(None, t)
        else:
            j = max([n for n, z in enumerate(self.plan["an"]) if z - 0.15 <= t] or [0])
            z = self.plan["an"][j] - 0.15
            d = self.sk["dinge"][j]
            self.name.setzen([(d["name"], z, 1, False, j)], t)
            self.zahl.setzen([(d["groesse_text"], z + 0.05, 1, True, j)], t)
        self.unter.setzen(next((b for b in reversed(self.plan["bloecke"]) if b[0][1] <= t + 0.02), None) if t >= start - 0.15 else None, t)


def planen(sk, ton, rate, zeiten, fps):
    """Ein Satz je Ding, der erste Satz ist der Einstieg. Das Ding kommt an, wenn sein Satz beginnt."""
    dauer = zeiten[-1][1] + 0.6
    saetze = [sk["haken_satz"]] + [d["satz"] for d in sk["dinge"]]
    return {"an": [max(0.6, z[0] - 0.05) for z in zeiten[1:]], "bloecke": bloecke(worte(saetze, zeiten)), "dauer": dauer, "bilder": int(round(dauer * fps))}


def main():
    a = basis.argumente(skript=dict(required=True))
    with open(a.skript, encoding="utf-8") as f:
        sk = anfang.nehmen(json.load(f), a.anfang)
    import pruefen
    fehler, _ = pruefen.skript(sk)
    if fehler:
        raise SystemExit("Skript nicht in Ordnung:\n- " + "\n- ".join(fehler))
    aus, name = os.path.abspath(a.aus), sk["datei"]
    ordner = basis.bildordner(a, aus, name)
    saetze = [{"text": s.replace("*", ""), "hoehe": 1.0} for s in [sk["haken_satz"]] + [d["satz"] for d in sk["dinge"]]]
    ton, rate, zeiten = stimme.holen(saetze, "klar" if sk.get("sprache") == "de" else "english", sk.get("tempo", 0.9), os.path.join(aus, "stimmen"), basis.kanal(sk, "nische"))
    plan = planen(sk, ton, rate, zeiten, a.fps)
    print(f"{name}: {plan['bilder']} Bilder, {plan['dauer']:.1f} s, {len(sk['dinge'])} Dinge", flush=True)
    b = Bild(a, sk, plan)
    basis.einstellen(b.s, a, plan["bilder"])
    basis.bilder(b.s, a, ordner, plan["bilder"], b.bild, sk["titel"])
    if a.bilder:
        return
    st = klang.mischen(ton, rate, plan["bilder"] / a.fps, [x - 0.3 for x in plan["an"]], sum(map(ord, name)), sk.get("musik", "tension"), plan["an"], plan["an"][-1])
    basis.fertig(a, sk, ordner, st, plan["bilder"], aus, plan["dauer"], basis.kanal(sk, "nische"), [z[0] for z in zeiten])


if __name__ == "__main__":
    main()
