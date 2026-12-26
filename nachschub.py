"""Skript-Nachschub für alle Kanäle (seit 22.12.2026, Julius: „die Skripte gehen manchmal aus“).

Früher holte die App nur den Ordner seed/ (Hauptkanal) laufend von GitHub. seed-en/ und pixelkoerper/ kamen nur mit
einem neuen Image auf den Server, also erst nach dem Shorts-Updater. Jetzt holt sync() auch diese Ordner und legt
fehlende Dateien in <DATA>/nachschub/<ordner>/ ab. Die Kanäle lesen beide Orte (dateien), der Stand im Image gewinnt.

Damit ein Kanal nie ganz leer wird: knapp() warnt drei Tage vorher, strecken() lässt bei wenig Vorrat Sendeplätze aus.
"""
import base64
import json
import os
import re

import store

HIER = os.path.dirname(os.path.abspath(__file__))
PC = ("pc/stadt/skripte", "pc/vergleich/skripte", "pc/technik/skripte", "pc/durchblick/skripte", "pc/hauptkanal/skripte")   # baut der PC, der Server zählt sie nur (durchblick_inbox.skripte_offen)
ORDNER = ("seed-en", "pixelkoerper", "ps1/skripte", "ps1/lang", *PC)
ZWEIG = "claude/skripte"  # hier legt die tägliche Aufgabe neue Skripte ab (23.12.2026), die App nimmt sie ohne Merge. main gewinnt.
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,90}\.json$")   # nur einfache Dateinamen, nie ein Pfad
MAX_JE_LAUF = 25          # GitHub erlaubt ohne Schlüssel nur 60 Abfragen pro Stunde, der Rest kommt beim nächsten Lauf
MAX_BYTES = 200_000
WARN_TAGE = 3             # reicht der Vorrat kürzer, warnt die App
STRECK_TAGE = 2           # reicht der Vorrat kürzer, sendet der Kanal seltener statt leer zu laufen
BESTE_ZEIT = 19           # beim Strecken bleiben die Plätze am Abend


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


def listen(get, repo, ordner):
    """Dateiliste eines Ordners von main, dazu alles Neue vom Skript-Zweig. Fehlt der Zweig oder der Ordner dort, zählt nur main."""
    url = f"https://api.github.com/repos/{repo}/contents/{ordner}"
    liste = list(get(url))
    da = {i.get("name") for i in liste}
    try:
        liste += [i for i in get(f"{url}?ref={ZWEIG}") if i.get("name") not in da]
    except Exception:  # noqa: BLE001  Zweig gibt es (noch) nicht
        pass
    return liste


def sync(get, repo, image_dirs):
    """Holt neue Skripte je Ordner. `get(url)` liefert die JSON-Antwort von GitHub. Gibt {ordner: Anzahl} zurück.
    Ein kaputter Ordner oder eine kaputte Datei hält die anderen nicht auf."""
    neu, fehler = {}, None
    for ordner in ORDNER:
        try:
            liste = listen(get, repo, ordner)
            da = {os.path.basename(p) for p in dateien(ordner, image_dirs.get(ordner) or os.path.join(HIER, *ordner.split("/")))}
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
    """Aus {Kanalname: (an, Anzahl, Videos am Tag)} die Kanäle, deren Vorrat keine WARN_TAGE mehr reicht: [(name, n, Tage)].
    Kanäle mit weniger als einem Video am Tag (lange Videos) warnen, sobald nur noch eins da ist."""
    return [(name, n, int(n / am_tag)) for name, (an, n, am_tag) in stand.items() if an and am_tag and n < max(WARN_TAGE * am_tag, 2 if am_tag < 1 else 0)]


def strecken(stunden, n):
    """Sendezeiten bei n wartenden Skripten: ab STRECK_TAGE Vorrat alle, darunter nur so viele, dass der Vorrat noch so
    viele Tage reicht (mindestens eine am Tag, die am nächsten an 19 Uhr)."""
    if n >= STRECK_TAGE * len(stunden):
        return list(stunden)
    k = max(1, -(-n // STRECK_TAGE))
    return sorted(sorted(stunden, key=lambda h: abs(h - BESTE_ZEIT))[:k])
