"""3D-Technik in Blender: Wie funktioniert etwas im Inneren? Schnitt-Modell, Kamerafahrt je Satz, Schilder.

    blender -b --factory-startup -P rendern.py -- --skript skripte/technik-0001-….json --aus C:\\Videos\\technik
Modell, Bewegung und Kamera stehen im Skript (baukasten.py). Nur das Türschloss hat noch ein eigenes Modell in themen/ ("thema": "schloss").
"""
import importlib
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "themen"), os.path.dirname(HIER)]
import anfang  # noqa: E402
import basis  # noqa: E402
import geraeusche  # noqa: E402
import klang  # noqa: E402
import stimme  # noqa: E402
from untertitel import Untertitel, bloecke, worte  # noqa: E402


def saetze(sk):
    return sk["saetze"] if "thema" in sk else [s["text"] for s in sk["szenen"]]


def planen(sk, zeiten, fps):
    dauer = zeiten[-1][1] + 0.25
    w = worte(saetze(sk), zeiten)
    return {"z": [0.0] + [a for a, _ in zeiten[1:]], "bloecke": bloecke(w), "wichtig": [x[1] for i, x in enumerate(w) if x[3] and not (i and w[i - 1][3])],
            "dauer": dauer, "bilder": int(round(dauer * fps))}


class Bild:
    def __init__(self, a, sk, plan):
        import studio
        self.a, self.sk, self.plan = a, sk, plan
        self.st = studio.Studio()
        if "thema" in sk:
            self.thema = importlib.import_module(sk["thema"]).Thema(self.st)
        else:
            import baukasten
            self.thema = baukasten.Thema(self.st, sk, plan["z"], plan["dauer"])
        self.titel = Untertitel(self.st.kamera, studio.LINSE, hoehe=0.33, gross=0.098)
        self.unter = Untertitel(self.st.kamera, studio.LINSE, hoehe=-0.255, gross=0.098, kontur=0.12)
        h = sk["haken"].split()
        self.haken = min((" ".join(h[:i]) + "\n" + " ".join(h[i:]) for i in range(1, len(h))), key=lambda x: max(map(len, x.split("\n"))))

    def bild(self, k):
        t, z = k / self.a.fps, self.plan["z"]
        self.thema.setzen(t, z)
        unten, oben = self.thema.hintergrund(t, z)
        self.st.verlauf.elements[0].color, self.st.verlauf.elements[1].color = (*oben, 1), (*unten, 1)
        self.st.blick(*self.thema.kamera(t, z))
        self.thema.beschriften(t, z)
        g = self.thema.gross(t, z) if hasattr(self.thema, "gross") else None
        self.titel.setzen([(self.haken, 0.0, 1, False, 0)] if t < z[1] - 0.1 else [(g[0], g[1], 1, True, 0)] if g else None, t + (0.4 if t < z[1] - 0.1 else 0))
        self.unter.setzen(next((b for b in reversed(self.plan["bloecke"]) if b[0][1] <= t + 0.02), None), t)


def main():
    a = basis.argumente(skript=dict(required=True), stumm=dict(action="store_true"))
    with open(a.skript, encoding="utf-8") as f:
        sk = anfang.nehmen(json.load(f), a.anfang)
    aus, name = os.path.abspath(a.aus), sk["datei"]
    ordner = basis.bildordner(a, aus, name)
    if a.stumm:                                                            # Probe ohne Stimme: Zeiten geschätzt
        zeiten, t = [], 0.15
        for s in saetze(sk):
            d = 0.32 * len(s.split()) + 0.25
            zeiten.append([t, t + d])
            t += d + 0.18
        ton, rate = None, 0
    else:
        ton, rate, zeiten = stimme.holen([{"text": s.replace("*", ""), "hoehe": 1.0} for s in saetze(sk)], "klar" if sk.get("sprache") == "de" else "english", sk.get("tempo", 0.9),
                                         os.path.join(aus, "stimmen"), basis.kanal(sk, "technik"))
    plan = planen(sk, zeiten, a.fps)
    print(f"{name}: {plan['bilder']} Bilder, {plan['dauer']:.1f} s, Sätze ab {[round(x, 1) for x in plan['z']]}", flush=True)
    b = Bild(a, sk, plan)
    basis.einstellen(b.st.s, a, plan["bilder"])
    basis.bilder(b.st.s, a, ordner, plan["bilder"], b.bild, sk["titel"])
    if a.bilder or a.stumm:
        return
    wendung = next((i for i, s in enumerate(sk.get("szenen", [])) if s.get("wendung")), 5)
    samen, dauer = sum(map(ord, name)), plan["bilder"] / a.fps
    laute = geraeusche.spur(sk["szenen"], plan["z"], [*plan["z"][1:], dauer], int(dauer * basis.SR) + 1, basis.SR, samen) if "szenen" in sk else None
    st = klang.mischen(ton, rate, dauer, plan["z"][1:], samen, sk.get("musik", "tension"), plan["wichtig"], plan["z"][wendung], laute)
    basis.fertig(a, sk, ordner, st, plan["bilder"], aus, plan["dauer"], basis.kanal(sk, "technik"), [z[0] for z in zeiten])


if __name__ == "__main__":
    main()
