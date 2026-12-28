"""Baut eine Folge der Superkraft-Videos („In dieser Stadt …“, Held mit gelbem Mantel) auf dem PC, ohne Handarbeit. Aufgerufen von bauen.py.

Skript: skripte/aura-NNNN-name.json (Titel, Text, Sätze), Feld „folge“ nennt den Ordner in folgen/ mit plan.py, einstellungen.py, lippen.json und mix.ogg.
Ablauf: alle Einzelbilder rendern (Cycles, Grafikkarte, ca. 6 bis 9 Sekunden je Bild), dann fertig.py (Kino-Look, Untertitel, Ton).
Bricht etwas ab, bleiben die fertigen Bilder liegen, der nächste Lauf macht dort weiter.
"""
import importlib.util
import json
import os
import shutil
import subprocess

HIER = os.path.dirname(os.path.abspath(__file__))
TEILE = 4                       # so viele Programme rechnen beim Zusammensetzen nebeneinander
BREITE, PROBEN = "1080", "48"


def plan(folge):
    """Der Zeitplan einer Folge (plan.py), ohne Blender lesbar."""
    s = importlib.util.spec_from_file_location("aura_plan_" + folge.replace("-", "_"), os.path.join(HIER, "folgen", folge, "plan.py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def fehlt(ordner, n):
    return sum(not os.path.exists(os.path.join(ordner, f"{i:05d}.jpg")) for i in range(n))


def daten(sk, dauer):
    """Die Angaben neben dem Video, so wie abgeben.py sie an die Zentrale schickt."""
    felder = {k: sk[k] for k in ("datei", "titel", "titel_b", "beschreibung", "tags", "frage", "variante_von") if k in sk}
    return {**felder, "saetze": [[a, s] for a, s in zip(sk["ab"], sk["saetze"])], "kanal": "aura", "sprache": "de", "kategorie": sk.get("kategorie", "24"),
            "fuer_kinder": False, "laenge": round(dauer, 1)}


def bauen(blender, pfad, aus, lauf=subprocess.Popen):
    """True, wenn <datei>.mp4 und <datei>.json danach in „aus“ liegen."""
    with open(pfad, encoding="utf-8") as f:
        sk = json.load(f)
    p, name = plan(sk["folge"]), sk["datei"]
    n = round(p.ENDE * p.FPS)
    roh, fertig, mp4 = (os.path.join(aus, name + e) for e in ("-bilder", "-fertig", ".mp4"))
    os.makedirs(roh, exist_ok=True)
    with open(os.path.join(roh, "live.json"), "w", encoding="utf-8") as f:       # für „Dein PC“ in der Zentrale (melden.py)
        json.dump({"von": n, "titel": sk["titel"]}, f, ensure_ascii=False)
    umgebung = {**os.environ, "FOLGE": sk["folge"], "AURA_GPU": "1"}

    def start(programm, *args):
        return lauf([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HIER, programm), "--", *args], env=umgebung,
                    creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))      # unter Windows: der PC bleibt nebenher benutzbar

    for _ in range(2):                                                            # rendern.py überspringt fertige Bilder
        if fehlt(roh, n):
            start("rendern.py", ",".join(e[0] for e in p.EINSTELLUNGEN), roh, BREITE, PROBEN).wait()
    if fehlt(roh, n):
        return False
    for x in [start("fertig.py", roh, fertig, mp4 + ".teil.mp4", f"{k}/{TEILE}") for k in range(TEILE)]:
        x.wait()
    if fehlt(fertig, n) or start("fertig.py", roh, fertig, mp4 + ".teil.mp4").wait() or not os.path.exists(mp4 + ".teil.mp4"):
        return False
    with open(os.path.join(aus, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(daten(sk, p.ENDE), f, ensure_ascii=False, indent=1)
    os.replace(mp4 + ".teil.mp4", mp4)
    for o in (roh, fertig):
        shutil.rmtree(o, ignore_errors=True)
    print(f"Fertig: {mp4}", flush=True)
    return True
