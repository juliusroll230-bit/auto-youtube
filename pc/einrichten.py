"""Holt die neueste Fassung aus dem öffentlichen Repo und legt den Arbeitsordner für den PC an (oder frischt ihn auf).

    python einrichten.py C:\\Users\\…\\Documents\\Videokanaele
Es kommen nur die Blender-Teile, die Schrift, der Ton-Baukasten und die Anleitungen für die Agenten an, nicht das ganze Repo.
Dazu kommen neue Skripte für „In this town“ und die 3D-Vergleiche vom Zweig claude/skripte (schreibt Claude jeden Tag, niemand muss sie erst freigeben).
Nichts wird installiert, kein Schlüssel wird gespeichert, eigene Skripte und Videos bleiben unberührt.
"""
import io
import json
import os
import re
import sys
import urllib.request
import zipfile

ZIP = "https://github.com/juliusroll230-bit/auto-youtube/archive/refs/heads/main.zip"
SKRIPTE = "https://api.github.com/repos/juliusroll230-bit/auto-youtube/git/trees/claude/skripte?recursive=1"   # eine Abfrage für alle Ordner (GitHub erlaubt 60 pro Stunde)
DATEI = "https://raw.githubusercontent.com/juliusroll230-bit/auto-youtube/refs/heads/claude/skripte/"
SKRIPT_ORDNER = {"pc/stadt/skripte": "stadt-", "pc/vergleich/skripte": "nische-", "pc/technik/skripte": "technik-", "pc/durchblick/skripte": "durchblick-",
                 "pc/hauptkanal/skripte": "hauptkanal-"}
MIT = ("pc/", "fonts/InterDisplay-Black.otf", "fonts/LICENSE-Inter.txt", "fonts/DMSerifDisplay-Regular.ttf", "fonts/OFL-DMSerifDisplay.txt", "audio.py")


def ziel_von(name):
    """Pfad im Repo -> Pfad im Arbeitsordner (None: wird nicht gebraucht)."""
    if not name.startswith(MIT) or name.endswith("/") or ".." in name:
        return None
    if name.startswith("pc/agenten/agents/"):
        return ".claude/agents/" + os.path.basename(name)
    return {"pc/agenten/CLAUDE.md": "CLAUDE.md", "pc/agenten/settings.json": ".claude/settings.json", "pc/start.bat": "start.bat"}.get(name, name)


def auspacken(daten, ziel):
    n = 0
    with zipfile.ZipFile(io.BytesIO(daten)) as z:
        for eintrag in z.namelist():
            wohin = ziel_von(eintrag.split("/", 1)[1] if "/" in eintrag else eintrag)
            if not wohin:
                continue
            p = os.path.join(ziel, *wohin.split("/"))
            if wohin == ".claude/settings.json" and os.path.exists(p):
                continue                       # eigene Rechte-Einstellungen nie überschreiben
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(z.read(eintrag))
            n += 1
    return n


def holen(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "videokanaele"}), timeout=60) as r:
        return r.read()


def neue_skripte(ziel, holen=holen):
    """Skripte, die auf dem Zweig claude/skripte liegen und hier noch fehlen. Nur JSON mit einfachem Namen, geht etwas schief, bleibt alles, wie es ist."""
    n = 0
    try:
        baum = json.loads(holen(SKRIPTE))["tree"]
    except Exception as e:  # noqa: BLE001  kein Netz oder der Zweig fehlt: dann ohne neue Skripte weiter
        print(f"Neue Skripte nicht geholt: {str(e)[:100]}")
        return n
    for x in baum:
        ordner, _, name = str(x.get("path", "")).rpartition("/")
        vorn = SKRIPT_ORDNER.get(ordner)
        p = os.path.join(ziel, *ordner.split("/"), name)
        if not vorn or not re.fullmatch(vorn + r"[a-z0-9-]{4,80}\.json", name) or os.path.exists(p) or not 0 < x.get("size", 0) < 200_000:
            continue
        try:
            daten = holen(DATEI + x["path"])
            if not isinstance(json.loads(daten), dict):
                continue
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(daten)
            n += 1
        except Exception as e:  # noqa: BLE001  eine kaputte Datei hält die anderen nicht auf
            print(f"Neues Skript ({name}) nicht geholt: {str(e)[:100]}")
    return n


if __name__ == "__main__":
    ordner = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    with urllib.request.urlopen(ZIP, timeout=120) as r:
        print(f"{auspacken(r.read(), ordner)} Dateien aufgefrischt in {ordner}")
    print(f"{neue_skripte(ordner)} neue Skripte geholt")
