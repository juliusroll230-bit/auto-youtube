"""Holt einmal am Tag eine Sicherung der Zentrale auf den PC (Verlauf, Lernstand, Einstellungen, KEINE Zugänge) und behält die letzten 14."""
import base64
import io
import os
import re
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stimme  # noqa: E402

BEHALTEN = 14


def holen(ordner, tag=None):
    """Gibt True, wenn die Sicherung von heute da ist. Ein Fehler hält das Rendern nie auf."""
    ziel = os.path.join(ordner, f"zentrale-{tag or time.strftime('%Y-%m-%d')}.zip")
    if os.path.exists(ziel):
        return True
    try:
        code, d = stimme.fragen("/api/pc/sicherung", b"{}", zeit=120)
        if code != 200:
            print(f"Sicherung: nicht bekommen (Code {code}).", flush=True)
            return False
        roh = base64.b64decode(d["zip"])
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            if z.testzip():
                raise ValueError("ZIP kaputt")
        os.makedirs(ordner, exist_ok=True)
        with open(ziel + ".teil", "wb") as f:
            f.write(roh)
        os.replace(ziel + ".teil", ziel)
        for alt in sorted(n for n in os.listdir(ordner) if re.fullmatch(r"zentrale-\d{4}-\d\d-\d\d\.zip", n))[:-BEHALTEN]:
            os.remove(os.path.join(ordner, alt))
        print("Sicherung der Zentrale liegt auf dem PC.", flush=True)
        return True
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, SystemExit) as e:   # SystemExit: Zentrale gerade nicht erreichbar
        print(f"Sicherung: hat nicht geklappt ({type(e).__name__}).", flush=True)
        return False


if __name__ == "__main__":
    sys.exit(0 if holen(sys.argv[1] if len(sys.argv) > 1 else "sicherung") else 1)
