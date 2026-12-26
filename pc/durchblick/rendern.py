"""Durchblick in Blender: Körper, Natur und Weltall von innen, jede Einstellung zeigt genau, was gesagt wird.

    blender -b --factory-startup -P rendern.py -- --skript skripte/durchblick-0002-….json --aus C:\\Videos\\durchblick
So sieht ein Skript aus: pc/agenten/durchblick.md. Baukasten: szenen.py (Bild), toene.py (Geräusche), takt.py (Zeiten), regeln.py (Prüfung).
"""
import bisect
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER)]
import anfang  # noqa: E402
import basis  # noqa: E402
import klang  # noqa: E402
import regeln  # noqa: E402
import stimme  # noqa: E402
import takt  # noqa: E402
import toene  # noqa: E402

GELB, WEISS, SCHWARZ = (1.0, 0.80, 0.02, 1), (1, 1, 1, 1), (0, 0, 0, 1)
GROSS, RAND, HOEHE, BREIT = 0.135, 0.085, 0.265, 0.88       # Untertitel wie auf den anderen Kanälen: Anteil der Bildbreite, Rand, Höhe von unten, größte Breite


class Film:
    """Stellt Bild k ein. Jede Einstellung ist eine eigene Bühne, sie wird erst gebaut, wenn sie dran ist."""

    def __init__(self, a, schnitte, ab):
        self.a, self.schnitte, self.ab, self.i, self.stelle = a, schnitte, ab, None, None

    @property
    def render(self):                                                       # basis.bilder fragt nach der Szene, und die ist nach jedem Schnitt neu
        import bpy
        return bpy.context.scene.render

    def setzen(self, k):
        i = min(bisect.bisect_right(self.ab, k), len(self.schnitte)) - 1
        if i != self.i:
            import szenen
            buehne, self.stelle = szenen.scene(self.schnitte[i], i + 1, (self.ab[i + 1] - self.ab[i]) / self.a.fps)
            basis.einstellen(buehne.s, self.a, self.ab[-1])
            self.i = i
        self.stelle((k - self.ab[i]) / self.a.fps)


def schrift(plan, schnitte, a):
    """Gibt die Funktion, die im Videoschnitt von Blender Untertitel und Zahlen über das Bild legt."""
    def legen(s, streifen):
        import blf
        import bpy
        datei = os.path.abspath(basis.SCHRIFT)
        font, mass, ende = bpy.data.fonts.load(datei, check_existing=True), blf.load(datei), plan["ab"][-1]
        blf.size(mass, 100)

        def breite(t):
            return blf.dimensions(mass, t)[0] / 100

        def wort(t, von, bis, x, y, gross, farbe, kanal, schwung):
            stufen = [(von, von + 1, 0.85), (von + 1, von + 2, 1.06), (von + 2, bis, 1.0)] if schwung and bis - von > 3 else [(von, bis, 1.0)]
            for p, q, f in stufen:
                e = streifen.new_effect(name="Text", type="TEXT", channel=kanal, frame_start=p + 1, length=q - p)
                e.text, e.font, e.font_size, e.location = t, font, gross * f, (0.5 + (x - 0.5) * f, y)
                e.anchor_x, e.anchor_y, e.alignment_x = "CENTER", "CENTER", "CENTER"
                e.color, e.use_outline, e.outline_color, e.outline_width = farbe, True, SCHWARZ, RAND
                e.use_shadow, e.shadow_color, e.shadow_blur, e.shadow_offset = True, (0, 0, 0, 0.6), 0.10, 0.04

        def zeile(woerter, von, bis, y, gross, kanal, schwung=True):
            """woerter: [(Text, Farbe)]. Jedes Wort ist ein eigener Streifen, damit nur das Schlüsselwort gelb wird."""
            von, bis = max(0, von), min(bis, ende)
            if bis <= von:
                return
            luecke = 0.30
            breiten = [breite(t) for t, _ in woerter]
            ganz = sum(breiten) + luecke * (len(woerter) - 1)
            gross = min(gross * a.breite, BREIT * a.breite / max(0.01, ganz))
            x = 0.5 - ganz * gross / a.breite / 2
            for n, ((t, farbe), b) in enumerate(zip(woerter, breiten)):
                wort(t, von, bis, x + b * gross / a.breite / 2, y, gross, farbe, kanal + n, schwung)
                x += (b + luecke) * gross / a.breite
        bl = plan["bloecke"]
        for k, b in enumerate(bl):
            bis = bl[k + 1][0][1] if k + 1 < len(bl) else plan["dauer"]
            if bis - b[-1][2] > 0.6:
                bis = b[-1][2] + 0.25
            zeile([(x[0].upper(), GELB if x[3] else WEISS) for x in b], round(b[0][1] * a.fps), round(bis * a.fps), HOEHE, GROSS, 3)
        for sch, von, bis in zip(schnitte, plan["ab"], plan["ab"][1:]):
            if sch.get("zahl"):
                teile = takt.hochzaehlen(sch["zahl"], von, bis)
                for n, (t, p, q) in enumerate(teile):
                    zeile([(t, GELB)], p, q, 0.90, 0.125, 8, len(teile) == 1 or n == len(teile) - 1)
    return legen


def main():
    a = basis.argumente(skript=dict(required=True), stumm=dict(action="store_true"))
    a.proben = min(a.proben, 24)                                            # reicht für diesen Look, spart ein Viertel der Zeit
    with open(a.skript, encoding="utf-8") as f:
        sk = anfang.nehmen(json.load(f), a.anfang)
    schnitte, fehler = regeln.ausgebaut(sk)
    if fehler:
        raise SystemExit("\n".join(fehler))
    aus, name, texte = os.path.abspath(a.aus), sk["datei"], [s["text"] for s in schnitte]
    ordner = basis.bildordner(a, aus, name)
    if a.stumm:                                                            # Probe ohne Stimme: Zeiten geschätzt
        ton, rate, zeiten = None, 0, takt.geschaetzt(texte)
    else:
        ton, rate, zeiten = stimme.holen([{"text": s.replace("*", ""), "hoehe": 1.0} for s in takt.saetze(texte)[0]], "klar", round(0.94 / sk.get("tempo", 1.15), 3),
                                         os.path.join(aus, "stimmen"), basis.kanal(sk, "durchblick"))
    plan = takt.planen(texte, zeiten, a.fps)
    ab, bilder = [k / a.fps for k in plan["ab"]], plan["ab"][-1]
    print(f"{name}: {bilder} Bilder, {plan['dauer']:.1f} s, Einstellungen ab {[round(x, 1) for x in ab[:-1]]}", flush=True)
    film = Film(a, schnitte, plan["ab"])
    basis.bilder(film, a, ordner, bilder, film.setzen, sk["titel"])
    if a.bilder or a.stumm:
        return
    st = klang.mischen(ton, rate, plan["dauer"], ab[1:-1], sum(map(ord, name)), sk.get("musik", "light"), geraeusche=toene.spur(schnitte, ab))
    basis.fertig(a, sk, ordner, st, bilder, aus, plan["dauer"], basis.kanal(sk, "durchblick"), ab[:-1], schrift(plan, schnitte, a))


if __name__ == "__main__":
    main()
