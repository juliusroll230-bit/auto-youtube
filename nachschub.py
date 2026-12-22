"""Skript-Nachschub für alle Kanäle (seit 22.12.2026, Julius: „die Skripte gehen manchmal aus“).

Früher holte die App nur den Ordner seed/ (Hauptkanal) laufend von GitHub. seed-en/ und pixelkoerper/ kamen nur mit
einem neuen Image auf den Server, also erst nach dem Shorts-Updater. Jetzt holt sync() auch diese Ordner und legt
fehlende Dateien in <DATA>/nachschub/<ordner>/ ab. Die Kanäle lesen beide Orte (dateien), der Stand im Image gewinnt.
"""
import base64
import json
import os
import re

import store

ORDNER = ("seed-en", "pixelkoerper")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,90}\.json$")   # nur einfache Dateinamen, nie ein Pfad
MAX_JE_LAUF = 12          # GitHub erlaubt ohne Schlüssel nur 60 Abfragen pro Stunde
MAX_BYTES = 200_000
WENIG = 3                 # ab so wenigen Skripten warnt die App


def dateien(ordner, image_dir):
    """Alle Skript-Dateien eines Ordners als Pfade, nach Dateiname sortiert: Image zuerst, dazu Nachgeholtes."""
    out = {}
    for d in (os.path.join(store.DATA, "nachschub", ordner), image_dir):
        try:
            namen = os.listdir(d)
        except OSError:
            continue
        out.update({n: os.path.join(d, n) for n in namen if n.endswith(".json")})
    return [out[n] for n in sorted(out)]


def sync(get, repo, image_dirs):
    """Holt neue Skripte je Ordner. `get(url)` liefert die JSON-Antwort von GitHub. Gibt {ordner: Anzahl} zurück.
    Ein kaputter Ordner oder eine kaputte Datei hält die anderen nicht auf."""
    neu, fehler = {}, None
    for ordner in ORDNER:
        try:
            liste = get(f"https://api.github.com/repos/{repo}/contents/{ordner}")
            da = {os.path.basename(p) for p in dateien(ordner, image_dirs[ordner])}
            fehlt = [i for i in liste if NAME.match(i.get("name", "")) and i["name"] not in da and i.get("size", 0) <= MAX_BYTES]
            for item in fehlt[:MAX_JE_LAUF]:
                text = base64.b64decode(get(item["url"])["content"]).decode("utf-8")
                if not isinstance(json.loads(text), dict):
                    continue
                ziel = store.path("nachschub", ordner, item["name"])
                os.makedirs(os.path.dirname(ziel), exist_ok=True)
                with open(ziel + ".neu", "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(ziel + ".neu", ziel)
                neu[ordner] = neu.get(ordner, 0) + 1
        except Exception as e:  # noqa: BLE001
            fehler = fehler or e
    if fehler and not neu:
        raise fehler
    return neu


def knapp(stand):
    """Aus {Kanalname: (an, Anzahl)} die Kanäle, denen gerade die Skripte ausgehen: [(name, n)]."""
    return [(name, n) for name, (an, n) in stand.items() if an and n < WENIG]
