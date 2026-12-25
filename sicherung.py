"""Sicherungskopie der Zentrale (24.12.2026, Idee aus Julius' zweiter Meinung: „Kein Backup, eine kaputte Festplatte löscht alles“).

Jede Nacht ab 3 Uhr packt die App alle Einstellungen, den Verlauf und den Lernstand in `<DATA>/sicherung/sicherung-JJJJ-MM-TT.zip`
(nur .json, keine Videos) und behält die letzten 7. Weil die auf derselben Platte liegen, holt sich der PC einmal am Tag
eine zweite Fassung (`pc/sichern.py`). In der zweiten Fassung stehen KEINE Zugänge: keine Tokens, Schlüssel oder Passwörter.
Nach einem Plattenschaden müssen darum nur die Kanäle neu verbunden werden, alles andere ist da.

Zurückspielen: App anhalten, ZIP in den leeren Datenordner entpacken, App starten (tests/sicherung_zurueck_test.py macht genau das).
Videos stehen nicht drin. Beim Start merkt die App das (durchblick_inbox.verlorene): Was noch nicht dran war, baut der Server neu oder der PC
schickt es noch einmal, was schon dran war, geht nie doppelt raus. Bei der Fassung vom PC danach: Kanäle neu verbinden, Schlüssel neu eintragen.
Videos, die in Clipi hochgeladen waren, muss Julius noch einmal hochladen.
"""
import datetime as dt
import io
import json
import os
import re
import zipfile

import kunden
import store

ORDNER = "sicherung"
BEHALTEN = 7
STUNDE = 3
MAX_DATEI = 20 * 1024 * 1024
MAX_PC = 60 * 1024 * 1024
OHNE_PC = store.GEHEIM - {"config.json"}          # bestehen fast nur aus Zugängen, bleiben ganz hier
# In den Einstellungen fliegt jedes Feld raus, das nach Zugang klingt. In den anderen Dateien nur eindeutige Namen (dort heißt vieles „key“).
GEHEIM_CONFIG = re.compile(r"token|secret|passw|key|topic|refresh|credential|client_id", re.I)
GEHEIM_SONST = re.compile(r"^(token|t|key|secret|topic|(access|refresh|page|bearer|api|client|webhook)_?(token|secret|key))$", re.I)


def _name(tag):
    return f"sicherung-{tag}.zip"


def dateien():
    """Alle .json im Datenordner als (Pfad, Name im ZIP), ohne die Sicherungen selbst und ohne den Ordner der Kundenvideos
    (Mitschriften und Schnittpläne: die App löscht sie nach festen Fristen, eine Kopie würde das aushebeln)."""
    for wurzel, ordner, namen in os.walk(store.DATA):
        ordner[:] = sorted(o for o in ordner if not (wurzel == store.DATA and o in (ORDNER, kunden.ORDNER)) and not o.startswith("."))
        for n in sorted(namen):
            p = os.path.join(wurzel, n)
            if n.endswith(".json") and not os.path.islink(p) and os.path.getsize(p) <= MAX_DATEI:
                yield p, os.path.relpath(p, store.DATA).replace(os.sep, "/")


def bauen(jetzt=None):
    """Baut die Sicherung von heute, prüft sie und räumt alte weg. Gibt den Pfad."""
    jetzt = jetzt or store.now()
    ziel = store.path(ORDNER)
    os.makedirs(ziel, mode=0o700, exist_ok=True)
    fertig = os.path.join(ziel, _name(jetzt.date()))
    teil = fertig + ".teil"
    with os.fdopen(os.open(teil, os.O_RDWR | os.O_CREAT | os.O_TRUNC, 0o600), "w+b") as f:   # Zugänge stehen drin: nur für die App lesbar
        with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
            for p, name in dateien():
                try:
                    z.write(p, name)
                except FileNotFoundError:      # gerade aufgeräumt
                    pass
    with zipfile.ZipFile(teil) as z:
        if z.testzip() or "config.json" not in z.namelist() or not isinstance(json.loads(z.read("config.json")), dict):
            raise RuntimeError("Die Sicherung ist nicht lesbar.")
    os.replace(teil, fertig)
    for alt in alle()[:-BEHALTEN]:
        os.remove(os.path.join(ziel, alt))
    return fertig


def alle():
    try:
        return sorted(n for n in os.listdir(store.path(ORDNER)) if re.fullmatch(r"sicherung-\d{4}-\d\d-\d\d\.zip", n))
    except OSError:
        return []


def ohne_zugaenge(wert, muster):
    """Kopie ohne die Werte von Feldern, die nach Zugang klingen (auch verschachtelt)."""
    if isinstance(wert, dict):
        return {k: (type(v)() if isinstance(v, (str, list, dict)) else v) if muster.search(str(k)) else ohne_zugaenge(v, muster) for k, v in wert.items()}
    if isinstance(wert, list):
        return [ohne_zugaenge(v, muster) for v in wert]
    return wert


def _werte(wert, muster, drin=False):
    """Alle Texte, die in Feldern mit Zugangs-Namen stehen."""
    if isinstance(wert, dict):
        for k, v in wert.items():
            yield from _werte(v, muster, drin or bool(muster.search(str(k))))
    elif isinstance(wert, list):
        for v in wert:
            yield from _werte(v, muster, drin)
    elif drin and isinstance(wert, str) and len(wert) >= 12:
        yield wert


def fuer_pc():
    """ZIP als Bytes, ohne Zugänge. Eine kaputte Datei fehlt lieber, als dass ein Zugang durchrutscht."""
    b = io.BytesIO()
    geheim = set()
    for name in store.GEHEIM:
        geheim |= set(_werte(store.read(name, {}), GEHEIM_CONFIG))
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for p, name in dateien():
            if name in OHNE_PC:
                continue
            try:
                with open(p, encoding="utf-8") as f:
                    d = json.load(f)
            except (OSError, ValueError):
                continue
            text = json.dumps(ohne_zugaenge(d, GEHEIM_CONFIG if name == "config.json" else GEHEIM_SONST), ensure_ascii=False)
            for wert in geheim:      # falls ein Zugang irgendwo unter anderem Namen steht
                text = text.replace(json.dumps(wert, ensure_ascii=False)[1:-1], "")
            z.writestr(name, text)
    if b.tell() > MAX_PC:
        raise RuntimeError("Die Sicherung ist zu groß für den PC.")
    return b.getvalue()


def pc_geholt(jetzt=None):
    store.write("sicherung.json", {"pc": (jetzt or store.now()).isoformat(timespec="seconds")})


def tick(jetzt=None):
    """Jede Minute gefragt: ab 3 Uhr einmal am Tag sichern. Gibt den Pfad, wenn gerade gesichert wurde."""
    jetzt = jetzt or store.now()
    if jetzt.hour < STUNDE or os.path.exists(os.path.join(store.path(ORDNER), _name(jetzt.date()))):
        return None
    return bauen(jetzt)


def stand(jetzt=None):
    """Für die Zentrale: wann zuletzt hier und auf dem PC gesichert wurde."""
    jetzt, da = jetzt or store.now(), alle()
    pc = store.read("sicherung.json", {}).get("pc") or ""
    tag = da[-1][10:20] if da else ""
    alt = (jetzt.date() - dt.date.fromisoformat(tag)).days if tag else None
    pc_alt = (jetzt - dt.datetime.fromisoformat(pc)).days if pc else None
    return {"tag": tag, "anzahl": len(da), "ok": alt is not None and alt <= 1, "pc": pc, "pc_ok": pc_alt is not None and pc_alt <= 7}
