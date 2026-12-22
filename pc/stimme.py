"""Stimme und Verbindung zur Zentrale. Der Schlüssel kommt nur aus der Umgebungsvariable DURCHBLICK_SCHLUESSEL, nie aus einer Datei im Repo."""
import base64
import hashlib
import io
import json
import os
import urllib.error
import urllib.request
import wave

import numpy as np

ZENTRALE = os.environ.get("ZENTRALE", "http://192.168.178.98:8090").rstrip("/")


def schluessel():
    s = os.environ.get("DURCHBLICK_SCHLUESSEL", "").strip()
    if not s:
        raise SystemExit("Der Schlüssel fehlt. In Windows die Umgebungsvariable DURCHBLICK_SCHLUESSEL setzen (Zentrale > Kanäle > PC-Videos > Schlüssel).")
    return s


def fragen(pfad, koerper, typ="application/json", zeit=600):
    """POST an die Zentrale. Gibt (Code, Antwort-dict)."""
    r = urllib.request.Request(ZENTRALE + pfad, data=koerper, method="POST", headers={"Authorization": "Bearer " + schluessel(), "Content-Type": typ})
    try:
        with urllib.request.urlopen(r, timeout=zeit) as a:
            return a.status, json.loads(a.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, OSError) as e:
        raise SystemExit(f"Die Zentrale {ZENTRALE} ist gerade nicht erreichbar ({type(e).__name__}). Läuft der Server, und ist der PC im selben WLAN?")


def holen(saetze, stimme, tempo, merken, kanal=""):
    """Sätze sprechen lassen. saetze: [{"text", "hoehe"}]. merken: Ordner, damit nach einem Abbruch nichts neu gesprochen wird.
    kanal: „stadt“ oder „nische“, dann spricht ElevenLabs, wenn es in der Zentrale eingerichtet ist.
    Gibt (Ton als float-Feld, Rate, [[von, bis], …])."""
    anfrage = json.dumps({"stimme": stimme, "tempo": tempo, "saetze": saetze, "kanal": kanal}, ensure_ascii=False, sort_keys=True).encode()
    os.makedirs(merken, exist_ok=True)
    datei = os.path.join(merken, hashlib.sha1(anfrage).hexdigest()[:16] + ".json")
    if os.path.exists(datei):
        with open(datei, encoding="utf-8") as f:
            d = json.load(f)
    else:
        code, d = fragen("/api/pc/stimme", anfrage)
        if code != 200:
            raise SystemExit(f"Die Zentrale hat keine Stimme geschickt (Code {code}): {d.get('fehler', 'keine Antwort')}")
        with open(datei, "w", encoding="utf-8") as f:
            json.dump(d, f)
    with wave.open(io.BytesIO(base64.b64decode(d["wav"]))) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    return x, d["rate"], d["zeiten"]
