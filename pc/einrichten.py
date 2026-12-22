"""Holt die neueste Fassung aus dem öffentlichen Repo und legt den Arbeitsordner für den PC an (oder frischt ihn auf).

    python einrichten.py C:\\Users\\…\\Documents\\Videokanaele
Es kommen nur die Blender-Teile, die Schrift, der Ton-Baukasten und die Anleitungen für die Agenten an, nicht das ganze Repo.
Nichts wird installiert, kein Schlüssel wird gespeichert, eigene Skripte und Videos bleiben unberührt.
"""
import io
import os
import sys
import urllib.request
import zipfile

ZIP = "https://github.com/juliusroll230-bit/auto-youtube/archive/refs/heads/main.zip"
MIT = ("pc/", "fonts/InterDisplay-Black.otf", "fonts/LICENSE-Inter.txt", "audio.py")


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


if __name__ == "__main__":
    ordner = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    with urllib.request.urlopen(ZIP, timeout=120) as r:
        print(f"{auspacken(r.read(), ordner)} Dateien aufgefrischt in {ordner}")
