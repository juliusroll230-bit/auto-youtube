"""Kugel-Mühle: fünf verschiedene Videos am Tag, jede Mühle verdoppelt bis die Glaskugel voll ist, nichts fällt heraus, Texte sauber. Ohne Blender."""
import os, re, sys
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pc")
sys.path[:0] = [P, os.path.join(P, "kugeln")]
import numpy as np
import simulation, texte


def eins(auftrag):
    """Rechnet eine Mühle und misst, was der Zuschauer sehen soll."""
    seed, kw = auftrag
    m, bilder, e = simulation.lauf(seed, 24, **kw)
    mahlen = [b for b in bilder if b["phase"] == 0]
    # gequetscht ist eine Kugel flacher als ihr Radius, darum zählt r * stauch
    weit = max(float((np.hypot(b["p"][:, 0], b["p"][:, 2]) + b["r"] * b["stauch"]).max()) for b in mahlen)
    return {"art": kw["art"], "n": e["n"], "voll": m.voll, "start": mahlen[0]["n"], "erste": e["teilungen"][0][0], "ende": e["ende"], "weit": weit,
            "je": len(e["teilungen"]), "dreht": abs(mahlen[-1]["teile"][0][2] - mahlen[0]["teile"][0][2])}


if __name__ == "__main__":
    assert [simulation.PLAN[(s - 1) % 5] for s in range(6, 11)] == list(simulation.PLAN) and len(set(simulation.PLAN)) == 5, "fünf verschiedene am Tag"
    auftraege = [(100 * k, {"art": art}) for k, art in enumerate(simulation.ARTEN, 1)] + [(300 + k, {**kw, "voll": simulation.DUELL_BIS}) for k, kw in enumerate(simulation.DUELLE[1][1:])]
    with ProcessPoolExecutor(4) as ex:
        laeufe = list(ex.map(eins, auftraege))
    for a in laeufe:
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in a.items()})
        assert a["start"] == 1 and a["je"] == a["n"] - 1, "eine Kugel am Anfang, jeder Treffer macht genau eine dazu"
        assert a["n"] >= a["voll"], "die Glaskugel wird voll"
        assert a["weit"] < 1.03, "keine Kugel fällt aus der Glaskugel"
        assert a["erste"] < 2.5 and a["dreht"] > 3 and 8 < a["ende"] < 40, "es geht sofort los und passt in einen Short"

    # Auswahl: ein Video, das nicht voll wird oder zu langsam startet, wird neu gerechnet; beim Duell gewinnt, wer zuerst voll ist
    class M: voll = 100
    versuche = []
    def attrappe(seed, fps=30, **kw):
        versuche.append(seed)
        gut = len(versuche) >= 3
        return M, [], {"n": 100 if gut else 60, "teilungen": [(0.5, 0, 2)], "ende": 20, "voll": 20.0}
    echt, simulation.lauf = simulation.lauf, attrappe
    assert simulation.video(7)[0] == "sicheln" and versuche == [700, 701, 702]
    def duell(seed, fps=30, voll=None, **kw):
        ende = 10.0 if seed % 2 else 13.0
        return M, [], {"n": voll, "teilungen": [(ende * k / voll, 0, k + 1) for k in range(1, voll)], "ende": ende + 3, "voll": ende}
    simulation.lauf = duell
    art, paar, name, sieger = simulation.video(3)
    assert (art, len(paar), name, sieger) == ("duell", 2, "zahl", 1), "rechts war schneller"
    assert [simulation.video(3 + 5 * k)[2] for k in range(5)] == [d[0] for d in simulation.DUELLE], "jeden Tag ein anderes Duell"
    art, paar, name, sieger = simulation.video(1, art="duell")
    assert art == "duell" and [simulation.video(k, art="duell")[2] for k in range(1, 6)] == [d[0] for d in simulation.DUELLE], "läuft nur noch das Duell, ist jedes Video ein anderes"
    simulation.lauf = echt

    for art in simulation.PLAN:
        for sprache in ("en", "de"):
            titel = set()
            for runde in range(5):
                duell = simulation.DUELLE[runde][0] if art == "duell" else None
                for melodie in texte.STUECK:
                    t = texte.bauen(1 + runde * 5, sprache, 300, melodie, art, duell)
                    alles = " ".join([t["titel"], t["beschreibung"], t["haken"], *t["tags"]])
                    assert not re.search(r"http|www\.|@|\{|\u2014|\u2013", alles), alles
                    assert len(t["titel"]) <= 70 and len(t["haken"]) <= 34, t["titel"]
                titel.add(t["titel"])
            assert len(titel) == 5, (art, sprache, "jeden Tag ein anderer Titel")
    # Gewinner-Mühle: 13 Videos nacheinander derselben Art haben 13 verschiedene Titel
    for sprache in ("en", "de"):
        for art in simulation.PLAN:
            alle = [texte.bauen(n, sprache, 300, "tetris" if "tetris" in texte.STUECK else list(texte.STUECK)[0], art, simulation.DUELLE[(n - 1) % 5][0] if art == "duell" else None, nur_diese=True) for n in range(1, 14)]
            assert len({t["titel"] for t in alle}) == 13, (art, sprache, [t["titel"] for t in alle])
            for t in alle:
                assert len(t["titel"]) <= 70 and len(t["haken"]) <= 34 and not re.search(r"http|www\.|@|\{|\u2014|\u2013", t["titel"] + t["haken"]), t
    print("kugeln ok")
