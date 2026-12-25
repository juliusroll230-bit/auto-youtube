"""Untertitel im Bild: Wortzeiten aus der Stimme, höchstens 3 Wörter, Schlüsselwörter gelb, dicke schwarze Kontur."""
import math
import re

import basis


def worte(saetze, zeiten):
    """Zeit für jedes Wort aus der Satzzeit (nach Buchstaben verteilt). Gibt [(Wort, von, bis, wichtig, Satz)]."""
    aus = []
    for i, (satz, (a, b)) in enumerate(zip(saetze, zeiten)):
        w = re.findall(r"\S+", satz)
        g = [len(re.sub(r"\W", "", x)) + 1.6 + (2.2 if x[-1] in ".,!?:" else 0) for x in w]
        t, je = a, (b - a) / sum(g)
        wichtig = False
        for x, l in zip(w, g):
            wichtig = wichtig or x.lstrip("\"'(").startswith("*")
            aus.append((x.replace("*", ""), t, t + l * je, wichtig, i))
            if "*" in x.lstrip("\"'(*"):
                wichtig = False
            t += l * je
    return aus


def bloecke(w):
    """Wörter zu Untertiteln: höchstens 3 Wörter oder 15 große Zeichen, nie über einen Satz und möglichst nicht über ein Komma hinweg."""
    aus, block = [], []
    for x in w:
        lang = sum(len(y[0].upper()) + 1 for y in block) + len(x[0].upper())
        if block and (x[4] != block[0][4] or len(block) >= 3 or lang > 15 or block[-1][0][-1] in ".!?:" or (len(block) > 1 and block[-1][0][-1] == ",")):
            aus.append(block)
            block = []
        block.append(x)
    return aus + ([block] if block else [])


class Untertitel:
    """Schrift, die an der Kamera hängt: weiß, wichtige Wörter gelb, dicke schwarze Kontur."""

    def __init__(self, kamera, linse, hoehe=-0.235, gross=0.135, kontur=0.085):
        """hoehe: Lage im Bild (-0.5 unten bis 0.5 oben), gross: Schriftgröße als Anteil der Bildbreite, kontur: Dicke des schwarzen Rands."""
        self.k, self.bild_breite, self.hoehe, self.max, self.kontur = kamera, 0.6 * 36 / linse, hoehe, gross, kontur
        self.weiss, self.gelb, self.schwarz = basis.leuchten("U-weiss", (1, 1, 1)), basis.leuchten("U-gelb", (1, 0.80, 0.02)), basis.leuchten("U-schwarz", (0.0, 0.0, 0.0))
        self.vorn = self._feld("vorn", [self.weiss, self.gelb], -0.600)
        self.rand = [self._feld("rand", [self.schwarz], -0.602)]              # Kontur: dieselbe Schrift, rundherum versetzt
        for _ in range(11):
            o = self.rand[0].copy()
            self.k.users_collection[0].objects.link(o)
            self.rand.append(o)
        self.text = None

    def _feld(self, name, stoffe, z):
        o = basis.text("U-" + name, "", 1, (0, 0, z), stoffe[0])
        for s in stoffe[1:]:
            o.data.materials.append(s)
        o.data.space_word = 1.35
        o.rotation_euler = (0, 0, 0)
        o.parent = self.k
        o.visible_shadow = False
        return o

    def setzen(self, block, t):
        import bpy
        if not block:
            for o in (self.vorn, *self.rand):
                o.hide_render = True
            return
        txt = " ".join(x[0] for x in block).upper()
        if txt != self.text:
            self.text = txt
            self.vorn.data.body = self.rand[0].data.body = txt
            pos = 0
            for wort, _, _, wichtig, _ in block:
                for i in range(pos, min(len(txt), pos + len(wort))):
                    self.vorn.data.body_format[i].material_index = 1 if wichtig else 0
                pos += len(wort) + 1
            self.vorn.scale = (1, 1, 1)
            bpy.context.view_layer.update()
            self.gross = min(self.max * self.bild_breite, 0.74 * self.bild_breite / max(0.01, self.vorn.dimensions.x))
        s = self.gross * (1 + 0.10 * math.exp(-16 * (t - block[0][1])))
        y = self.hoehe * self.bild_breite * 16 / 9
        self.vorn.hide_render, self.vorn.scale, self.vorn.location.y = False, (s,) * 3, y
        for i, o in enumerate(self.rand):
            w = 2 * math.pi * i / len(self.rand)
            o.hide_render, o.scale = False, (s,) * 3
            o.location = (self.kontur * s * math.cos(w), y + self.kontur * s * math.sin(w) - 0.012 * s, -0.602)
