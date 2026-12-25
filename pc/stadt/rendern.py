"""„In this town“ in Blender: ein Skript (JSON) wird ein fertiger Short mit Stimme, Untertiteln, Musik und Geräuschen.

    blender -b --factory-startup -P rendern.py -- --skript skripte/stadt-0001-….json --aus C:\\Videos\\stadt
Probebilder:  … --bilder 1,200,400        Zum Testen ohne Grafikkarte: --motor cycles --breite 360 --proben 6 --fps 12
Aufbau der Skripte: pc/agenten/stadt.md, Prüfung: python pruefen.py skript.json
"""
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER)]
import numpy as np  # noqa: E402

import anfang  # noqa: E402
import basis  # noqa: E402
import figur  # noqa: E402
import formen  # noqa: E402
import klang  # noqa: E402
import orte  # noqa: E402
import stimme  # noqa: E402
from untertitel import Untertitel, bloecke, worte  # noqa: E402

ABSTAND = 60          # so weit stehen die Orte auseinander
BREITE = {"nah": 1.25, "halb": 1.75, "ganz": 2.5, "weit": 5.4, "oben": 3.4}
HOEHE = {"nah": 1.22, "halb": 1.02, "ganz": 0.86, "weit": 1.5, "oben": 0.75}
WO = {"links": -0.95, "mitte": 0.0, "rechts": 0.95, "ganzlinks": -1.7, "ganzrechts": 1.7}
NACHLAUF = 0.35


class Bild:
    def __init__(self, a, skript, plan):
        import bpy
        self.a, self.sk, self.plan = a, skript, plan
        bpy.ops.wm.read_factory_settings(use_empty=True)
        formen.leeren()
        self.s = s = bpy.context.scene
        self.welt = bpy.data.worlds.new("Welt")
        s.world = self.welt
        self.welt.use_nodes = True
        self._himmel()
        self.sonne, self.fuell = bpy.data.lights.new("Sonne", "SUN"), bpy.data.lights.new("Fuell", "AREA")
        self.sonne.angle, self.fuell.size = math.radians(6), 4
        so = basis.objekt("Sonne", self.sonne)
        so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-34))
        self.fuell_o = basis.objekt("Fuell", self.fuell)
        cam = bpy.data.cameras.new("Kamera")
        cam.lens, cam.sensor_width, cam.sensor_fit, cam.clip_start, cam.clip_end = 42, 36, "HORIZONTAL", 0.05, 200
        self.kamera = basis.objekt("Kamera", cam)
        s.camera = self.kamera
        self.unter = Untertitel(self.kamera, cam.lens)
        self.orte = {}
        for i, name in enumerate(dict.fromkeys(x["ort"] for x in skript["szenen"])):
            teile, dinge, drin = orte.bauen(name, skript.get("ort_seed", 1))
            g = formen.gruppe(teile, name, (i * ABSTAND, 0, 0))
            for d, x, y, dreh, mass in dinge:
                formen.gruppe(formen.DINGE[d], d, (x, y, 0), dreh, mass, g)
            self.orte[name] = (i * ABSTAND, g, [o for o in self._alle(g) if o.type != "EMPTY"], drin)
        self.figuren = {n: figur.Figur(n, f) for n, f in skript["figuren"].items()}
        self.dinge = []
        for i, sz in enumerate(skript["szenen"]):
            for d in sz.get("dinge", []):
                self.dinge.append((i, d, self._ding(d)))
        self.jetzt = None

    @staticmethod
    def _alle(o):
        for c in o.children:
            yield c
            yield from Bild._alle(c)

    def _ding(self, d):
        teile = d.get("teile") or formen.DINGE[d["was"]]
        if d.get("text"):
            teile = [{**t, "text": d["text"]} if t["form"] == "text" else t for t in teile]
        g = formen.gruppe(teile, d.get("was", "eigen"))
        return g, [o for o in self._alle(g)]

    def _himmel(self):
        n = self.welt.node_tree
        n.nodes.clear()
        aus, hg, ra, xyz, ko = (n.nodes.new("ShaderNode" + x) for x in ("OutputWorld", "Background", "ValToRGB", "SeparateXYZ", "TexCoord"))
        n.links.new(ko.outputs["Generated"], xyz.inputs[0])
        n.links.new(xyz.outputs["Z"], ra.inputs[0])
        n.links.new(ra.outputs[0], hg.inputs[0])
        n.links.new(hg.outputs[0], aus.inputs[0])
        ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = 0.0, 0.55
        self.hg, self.verlauf = hg, ra.color_ramp

    def _licht(self, licht, drin):
        f = orte.HIMMEL[licht]
        self.verlauf.elements[0].color = (*[min(1, 0.55 + 0.45 * c) if licht != "nacht" else 0.6 * c + 0.02 for c in f], 1)
        self.verlauf.elements[1].color = (*f, 1)
        self.hg.inputs[1].default_value = {"tag": 0.68, "abend": 0.55, "nacht": 1.0, "regen": 0.7}[licht] * (0.8 if drin else 1)
        self.sonne.energy = {"tag": 2.7, "abend": 2.1, "nacht": 0.35, "regen": 0.9}[licht] * (0.25 if drin else 1)
        self.sonne.color = {"tag": (1, 0.95, 0.86), "abend": (1, 0.70, 0.48), "nacht": (0.5, 0.62, 1), "regen": (0.85, 0.9, 1)}[licht]
        self.fuell.energy = {"tag": 16, "abend": 20, "nacht": 45, "regen": 26}[licht] * (4.2 if drin else 1)
        self.fuell.color = (1, 0.93, 0.82) if drin or licht != "nacht" else (0.6, 0.7, 1)

    def bild(self, k):
        t = k / self.a.fps
        i = max(j for j, sz in enumerate(self.plan["szenen"]) if sz["von"] <= t + 1e-6)
        sz, zeit = self.sk["szenen"][i], self.plan["szenen"][i]
        u, d = t - zeit["von"], zeit["bis"] - zeit["von"]
        ox, _, _, drin = self.orte[sz["ort"]]
        neu = i != self.jetzt
        if neu:
            self.jetzt = i
            for name, (_, _, teile, _) in self.orte.items():
                for o in teile:
                    o.hide_render = name != sz["ort"]
            self._licht(sz.get("licht", "tag"), drin)
            for name, f in self.figuren.items():
                f.sichtbar(any(x["wer"] == name for x in sz.get("figuren", [])))
        # Figuren
        laut = float(self.plan["mund"][min(k, len(self.plan["mund"]) - 1)])
        xs, hoch = [], 1.75
        for j, f in enumerate(sz.get("figuren", [])):
            x, y = f["wo"] if isinstance(f.get("wo"), list) else (WO[f.get("wo", "mitte")], 0.0)
            tut, dreh = f.get("tut", "steht"), figur.BLICKE[f.get("blick", "vorne")] if not isinstance(f.get("blick"), (int, float)) else f["blick"]
            if tut in ("geht", "rennt", "schleicht", "schiebt"):
                seite = -1 if f.get("blick") == "links" else 1
                dreh = seite * 62
                x += seite * {"geht": 0.75, "rennt": 1.9, "schleicht": 0.4, "schiebt": 0.45}[tut] * (u - d / 2) * (1 if f.get("weg", True) else 0)
            sprich = laut if sz.get("sagt") == f["wer"] else 0.0
            fig = self.figuren[f["wer"]]
            fig.setzen(tut, u, (ox + x, y, f.get("z", 0)), dreh, f.get("gefuehl", "froh"), sprich, 0.37 * j)
            xs.append((x, y, fig.mass))
        # Dinge
        for n, ding, (g, teile) in self.dinge:
            an = n == i
            if neu or g.name not in self.zuletzt_an:
                for o in teile:
                    o.hide_render = not an
            if not an:
                continue
            wo, mass = ding.get("wo", [0.75, -0.1, 0]), ding.get("mass", 1.0)
            pop = 1 - math.exp(-10 * u) * math.cos(13 * u) if i or ding.get("spaeter") else 1.0
            if ding.get("spaeter"):
                pop = 0.0 if u < ding["spaeter"] else 1 - math.exp(-10 * (u - ding["spaeter"])) * math.cos(13 * (u - ding["spaeter"]))
            if isinstance(wo, str):       # „hand“ oder „hand:oma“
                wer = wo.split(":")[1] if ":" in wo else sz["figuren"][0]["wer"]
                g.parent = self.figuren[wer].hand
                g.location, g.rotation_euler = (0, -0.05, -0.06), (math.radians(90 if ding.get("quer", True) else 0), 0, 0)
            else:
                b, w = ding.get("bewegt", ""), 2 * math.pi * u
                g.location = (ox + wo[0] + (0.25 * math.sin(0.6 * w) if b == "schwebt" else 1.4 * (u - d / 2) if b == "faehrt" else 0), wo[1],
                              wo[2] + (abs(math.sin(1.6 * w)) * 0.22 if b == "huepft" else 0.12 * math.sin(0.5 * w) + 0.1 if b == "schwebt" else 1.1 * u if b == "steigt" else max(0.0, 3.2 - 7.5 * u * u) if b == "faellt" else 0))
                g.rotation_euler = (0, 0, math.radians(ding.get("dreh", 0) + (150 * u if b == "dreht" else 0)))
                if b == "wackelt":
                    g.rotation_euler.y = math.radians(7 * math.sin(3.5 * w))
            g.scale = (max(0.001, mass * pop),) * 3
        self.zuletzt_an = {g.name for n, _, (g, _) in self.dinge}
        self._kamera(sz, zeit, u, d, ox, xs, drin, t)
        self.unter.setzen(next((b for b in reversed(self.plan["bloecke"]) if b[0][1] <= t + 0.02), None), t)

    zuletzt_an = set()

    def _kamera(self, sz, zeit, u, d, ox, xs, drin, t):
        from mathutils import Vector
        art = sz.get("kamera", "halb")
        if d > 3.0 and u > d * 0.55 and art in ("ganz", "weit", "halb"):     # langer Satz: ein Schnitt näher heran
            art, u0 = {"weit": "ganz", "ganz": "halb", "halb": "nah"}[art], d * 0.55
        else:
            u0 = 0.0
        ziel = sz.get("auf")
        if ziel is None and art in ("ganz", "weit", "oben"):
            xs = xs + [(x["wo"][0], x["wo"][1], 0.0) for x in sz.get("dinge", []) if isinstance(x.get("wo"), list) and x["wo"][1] < 1.5]
        leute = [x for x in xs if ziel is None or x is xs[min(ziel, len(xs) - 1)]] or [(0, 0, 1)]
        mitte = (max(x[0] for x in leute) + min(x[0] for x in leute)) / 2
        spanne = max(x[0] for x in leute) - min(x[0] for x in leute)
        klein = max(x[2] for x in leute) or 0.6
        b = max(BREITE[art], spanne + 1.4)
        nr = self.jetzt
        seite = (-1) ** nr
        b *= 1.05 - 0.10 * min(1, (u - u0) / max(1.2, d))                    # fährt langsam heran
        if zeit.get("schlag"):
            b *= 1 - 0.10 * math.exp(-7 * u)
        dist = b * self.kamera.data.lens / 36
        winkel = math.radians(seite * (13 if not drin else 8) + seite * 3 * (u - u0))
        hoch = HOEHE[art] * klein if art != "weit" else HOEHE[art]
        z = Vector((ox + mitte, leute[0][1], hoch - 0.16 * b))               # Blick etwas tiefer: Kopf oben, Platz für den Untertitel
        neig = math.radians({"oben": 48, "weit": 7}.get(art, 4))
        ort = z + Vector((dist * math.sin(winkel) * math.cos(neig), -dist * math.cos(winkel) * math.cos(neig), dist * math.sin(neig)))
        ort.z = max(0.25, ort.z)
        wackel = 0.05 * math.exp(-8 * u) if zeit.get("schlag") else 0.0
        ort += Vector((wackel * math.sin(60 * u), 0, wackel * math.cos(47 * u)))
        self.kamera.location = ort
        self.kamera.rotation_euler = (z - ort).to_track_quat("-Z", "Y").to_euler()
        self.fuell_o.location = ort + Vector((-1.2, 0, 1.6))
        self.fuell_o.rotation_euler = (z - self.fuell_o.location).to_track_quat("-Z", "Y").to_euler()


def planen(skript, ton, rate, zeiten, fps):
    """Szenenzeiten, Untertitel und Mundbewegung aus der Stimme."""
    n = len(skript["szenen"])
    dauer = zeiten[-1][1] + NACHLAUF
    von = [0.0] + [max(0.0, zeiten[i][0] - 0.05) for i in range(1, n)]
    sz = [{"von": von[i], "bis": von[i + 1] if i + 1 < n else dauer, "schlag": bool(skript["szenen"][i].get("wendung"))} for i in range(n)]
    w = worte([s["text"] for s in skript["szenen"]], zeiten)
    bilder = int(round(dauer * fps))
    return {"szenen": sz, "worte": w, "bloecke": bloecke(w), "dauer": dauer, "bilder": bilder, "mund": klang.lautstaerke(ton, rate, bilder, fps)}


def main():
    a = basis.argumente(skript=dict(required=True))
    with open(a.skript, encoding="utf-8") as f:
        sk = anfang.nehmen(json.load(f), a.anfang)
    import pruefen
    fehler, _ = pruefen.stadt(sk)
    if fehler:
        raise SystemExit("Skript nicht in Ordnung:\n- " + "\n- ".join(fehler))
    aus = os.path.abspath(a.aus)
    name = sk["datei"]
    ordner = basis.bildordner(a, aus, name)
    hoehen = {n: f.get("stimme", 1.0) for n, f in sk["figuren"].items()}
    saetze = [{"text": s["text"].replace("*", ""), "hoehe": hoehen.get(s.get("sagt"), 1.0)} for s in sk["szenen"]]
    ton, rate, zeiten = stimme.holen(saetze, "english", sk.get("tempo", 0.86), os.path.join(aus, "stimmen"), "stadt")
    plan = planen(sk, ton, rate, zeiten, a.fps)
    print(f"{name}: {plan['bilder']} Bilder, {plan['dauer']:.1f} s, {len(sk['szenen'])} Szenen", flush=True)
    b = Bild(a, sk, plan)
    basis.einstellen(b.s, a, plan["bilder"])
    basis.bilder(b.s, a, ordner, plan["bilder"], b.bild, sk["titel"])
    if a.bilder:
        return
    schlag = next((x["von"] for x in plan["szenen"] if x["schlag"]), None)
    st = klang.mischen(ton, rate, plan["bilder"] / a.fps, [x["von"] for x in plan["szenen"]], sum(map(ord, name)), sk.get("musik", "light"),
                       [x[1] for x in plan["worte"] if x[3]], schlag)
    basis.fertig(a, sk, ordner, st, plan["bilder"], aus, plan["dauer"], "stadt", [z[0] for z in zeiten])


if __name__ == "__main__":
    main()
