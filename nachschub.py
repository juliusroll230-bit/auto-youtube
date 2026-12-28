"""Skript-Nachschub für alle Kanäle (seit 22.12.2026, Julius: „die Skripte gehen manchmal aus“).

Früher holte die App nur den Ordner seed/ (Hauptkanal) laufend von GitHub. seed-en/ und pixelkoerper/ kamen nur mit
einem neuen Image auf den Server, also erst nach dem Shorts-Updater. Jetzt holt sync() auch diese Ordner und legt
fehlende Dateien in <DATA>/nachschub/<ordner>/ ab. Die Kanäle lesen beide Orte (dateien), der Stand im Image gewinnt.

Damit ein Kanal nie ganz leer wird: knapp() warnt drei Tage vorher, strecken() lässt bei wenig Vorrat Sendeplätze aus.
"""
import json
import os
import re

import store

HIER = os.path.dirname(os.path.abspath(__file__))
PC = ("pc/stadt/skripte", "pc/vergleich/skripte", "pc/technik/skripte", "pc/durchblick/skripte", "pc/hauptkanal/skripte", "pc/aura/skripte")   # baut der PC, der Server zählt sie nur (durchblick_inbox.skripte_offen)
ORDNER = ("seed-en", "pixelkoerper", "ps1/skripte", "ps1/lang", *PC)
ZWEIG = "claude/skripte"  # hier legt die tägliche Aufgabe neue Skripte ab (23.12.2026), die App nimmt sie ohne Merge. main gewinnt.
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,90}\.json$")   # nur einfache Dateinamen, nie ein Pfad
MAX_JE_LAUF = 25          # je Ordner, der Rest kommt beim nächsten Lauf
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


def listen(get, repo):
    """Alle Skript-Dateien im Repo: {ordner: [{name, size, url}]}, main und dazu alles Neue vom Skript-Zweig (main gewinnt).
    Zwei Abfragen für alle Ordner zusammen: GitHub erlaubt ohne Schlüssel nur 60 pro Stunde, und der PC zu Hause teilt sich
    die Grenze mit dem Server (27.12.2026: „rate limit exceeded“). Die Dateien selbst kommen von raw.githubusercontent.com, das zählt nicht mit."""
    out = {}
    for zweig in ("main", ZWEIG):
        try:
            baum = get(f"https://api.github.com/repos/{repo}/git/trees/{zweig}?recursive=1")["tree"]
        except Exception:  # noqa: BLE001
            if zweig == "main":
                raise
            break          # Skript-Zweig gibt es (noch) nicht
        for x in baum:
            ordner, _, name = x["path"].rpartition("/")
            if x.get("type") == "blob" and NAME.match(name):
                out.setdefault(ordner, {}).setdefault(name, {"name": name, "size": x.get("size", 0),
                                                             "url": f"https://raw.githubusercontent.com/{repo}/refs/heads/{zweig}/{x['path']}"})
    return {ordner: list(d.values()) for ordner, d in out.items()}


def sync(get, listen, image_dirs):
    """Holt neue Skripte je Ordner. `get(url)` liefert das gelesene JSON, `listen` kommt von listen(). Gibt {ordner: Anzahl} zurück.
    Ein kaputter Ordner oder eine kaputte Datei hält die anderen nicht auf."""
    neu, fehler = {}, None
    for ordner in ORDNER:
        try:
            da = {os.path.basename(p) for p in dateien(ordner, image_dirs.get(ordner) or os.path.join(HIER, *ordner.split("/")))}
            fehlt = [i for i in listen.get(ordner, []) if i["name"] not in da and i["size"] <= MAX_BYTES]
            for item in fehlt[:MAX_JE_LAUF]:
                skript = get(item["url"])
                if not isinstance(skript, dict):
                    continue
                ziel = store.path("nachschub", ordner, item["name"])
                os.makedirs(os.path.dirname(ziel), exist_ok=True)
                with open(ziel + ".neu", "w", encoding="utf-8") as f:
                    json.dump(skript, f, ensure_ascii=False, indent=1)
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
