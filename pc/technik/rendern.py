"""3D-Technik in Blender: Wie funktioniert etwas im Inneren? Schnitt-Modell, Kamerafahrt je Satz, Schilder.

    blender -b --factory-startup -P rendern.py -- --skript skripte/technik-0001-….json --aus C:\\Videos\\technik
Das Modell steckt in themen/<thema>.py, die Texte im Skript. Ein Satz im Skript = ein Abschnitt im Modell.
"""
import importlib
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "themen"), os.path.dirname(HIER)]
import basis  # noqa: E402
import klang  # noqa: E402
import stimme  # noqa: E402
from untertitel import Untertitel, bloecke, worte  # noqa: E402


def planen(sk, zeiten, fps):
    dauer = zeiten[-1][1] + 0.25
    w = worte(sk["saetze"], zeiten)
    return {"z": [0.0] + [a for a, _ in zeiten[1:]], "bloecke": bloecke(w), "wichtig": [x[1] for i, x in enumerate(w) if x[3] and not (i and w[i - 1][3])],
            "dauer": dauer, "bilder": int(round(dauer * fps))}


class Bild:
    def __init__(self, a, sk, plan):
        import studio
        self.a, self.sk, self.plan = a, sk, plan
        self.st = studio.Studio()
        self.thema = importlib.import_module(sk["thema"]).Thema(self.st)
        self.titel = Untertitel(self.st.kamera, studio.LINSE, hoehe=0.33, gross=0.098)
        self.unter = Untertitel(self.st.kamera, studio.LINSE, hoehe=-0.27, gross=0.070)
        h = sk["haken"].split()
        self.haken = min((" ".join(h[:i]) + "\n" + " ".join(h[i:]) for i in range(1, len(h))), key=lambda x: max(map(len, x.split("\n"))))

    def bild(self, k):
        t, z = k / self.a.fps, self.plan["z"]
        self.thema.setzen(t, z)
        unten, oben = self.thema.hintergrund(t, z)
        self.st.verlauf.elements[0].color, self.st.verlauf.elements[1].color = (*oben, 1), (*unten, 1)
        self.st.blick(*self.thema.kamera(t, z))
        self.thema.beschriften(t, z)
        self.titel.setzen([(self.haken, 0.0, 1, False, 0)] if t < z[1] - 0.1 else None, t + 0.4)
        self.unter.setzen(next((b for b in reversed(self.plan["bloecke"]) if b[0][1] <= t + 0.02), None), t)


def main():
    a = basis.argumente(skript=dict(required=True), stumm=dict(action="store_true"))
    with open(a.skript, encoding="utf-8") as f:
        sk = json.load(f)
    aus, name = os.path.abspath(a.aus), sk["datei"]
    ordner = basis.bildordner(a, aus, name)
    if a.stumm:                                                            # Probe ohne Stimme: Zeiten geschätzt
        zeiten, t = [], 0.15
        for s in sk["saetze"]:
            d = 0.32 * len(s.split()) + 0.25
            zeiten.append([t, t + d])
            t += d + 0.18
        ton, rate = None, 0
    else:
        ton, rate, zeiten = stimme.holen([{"text": s.replace("*", ""), "hoehe": 1.0} for s in sk["saetze"]], "english", sk.get("tempo", 0.9),
                                         os.path.join(aus, "stimmen"), "nische")
    plan = planen(sk, zeiten, a.fps)
    print(f"{name}: {plan['bilder']} Bilder, {plan['dauer']:.1f} s, Sätze ab {[round(x, 1) for x in plan['z']]}", flush=True)
    b = Bild(a, sk, plan)
    basis.einstellen(b.st.s, a, plan["bilder"])
    basis.bilder(b.st.s, a, ordner, plan["bilder"], b.bild, sk["titel"])
    if a.bilder or a.stumm:
        return
    st = klang.mischen(ton, rate, plan["bilder"] / a.fps, plan["z"][1:], sum(map(ord, name)), sk.get("musik", "tension"), plan["wichtig"], plan["z"][5])
    basis.fertig(a, sk, ordner, st, plan["bilder"], aus, plan["dauer"], "technik")


if __name__ == "__main__":
    main()
