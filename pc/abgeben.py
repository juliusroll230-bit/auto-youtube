"""Fertige Videos an die Zentrale schicken: python abgeben.py ordner

Für jedes <name>.mp4 mit <name>.json daneben: hochladen, danach in den Unterordner „abgegeben“ schieben (nach 14 Tagen wird dort aufgeräumt).
"""
import json
import os
import sys
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import melden  # noqa: E402
import stimme  # noqa: E402

BEHALTEN = 14 * 86400


def paket(daten, video):
    grenze = "----" + uuid.uuid4().hex
    kopf = (f'--{grenze}\r\nContent-Disposition: form-data; name="daten"\r\nContent-Type: application/json\r\n\r\n').encode() + json.dumps(daten, ensure_ascii=False).encode()
    kopf += f'\r\n--{grenze}\r\nContent-Disposition: form-data; name="video"; filename="{daten["datei"]}.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode()
    return kopf + video + f"\r\n--{grenze}--\r\n".encode(), f"multipart/form-data; boundary={grenze}"


def schicken(ordner, name):
    """Gibt True, wenn das Video jetzt (oder schon vorher) in der Zentrale liegt."""
    with open(os.path.join(ordner, name + ".json"), encoding="utf-8") as f:
        daten = json.load(f)
    with open(os.path.join(ordner, name + ".mp4"), "rb") as f:
        koerper, typ = paket(daten, f.read())
    melden.sage("schickt", daten.get("kanal") or "durchblick", name, daten.get("titel") or "")
    code, antwort = stimme.fragen("/api/pc/inbox", koerper, typ, 900)
    print(f"{name}: " + {201: "angekommen", 409: "war schon da"}.get(code, f"Fehler {code}, {antwort.get('fehler', '')}"), flush=True)
    return code in (201, 409)


def alle(ordner):
    fertig = os.path.join(ordner, "abgegeben")
    os.makedirs(fertig, exist_ok=True)
    offen = 0
    for fn in sorted(os.listdir(ordner)):
        name = fn[:-4]
        if not fn.endswith(".mp4") or fn.endswith(".teil.mp4") or not os.path.exists(os.path.join(ordner, name + ".json")):
            continue
        if schicken(ordner, name):
            for e in (".mp4", ".json"):
                os.replace(os.path.join(ordner, name + e), os.path.join(fertig, name + e))
        else:
            offen += 1
    for fn in os.listdir(fertig):
        p = os.path.join(fertig, fn)
        if fn.endswith(".mp4") and time.time() - os.path.getmtime(p) > BEHALTEN:
            os.remove(p)
    return offen


if __name__ == "__main__":
    sys.exit(1 if alle(sys.argv[1] if len(sys.argv) > 1 else "ausgabe") else 0)
