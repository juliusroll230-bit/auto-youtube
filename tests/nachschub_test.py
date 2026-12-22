"""Skript-Nachschub: seed-en/ und pixelkoerper/ kommen direkt von GitHub, Warnung, wenn ein Kanal fast leer ist (22.12.2026)."""
import base64
import json
import os
import sys
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nachschub  # noqa: E402
import store  # noqa: E402

store.init()
import en  # noqa: E402
import pixelkoerper  # noqa: E402

ok = 0


def check(name, cond):
    global ok
    assert cond, name
    ok += 1
    print("ok", name)


DIRS = {"seed-en": en.DIR, "pixelkoerper": pixelkoerper.DIR}
stadt = next(s for _, s in en.scripts() if s.get("format") == "stadt")
pix = pixelkoerper.scripts()[0]
INHALT = {
    "seed-en": {"9001-en-neu.json": {**stadt, "slug": "en-neu-9001"}, "../boese.json": {"segments": [1], "slug": "x"},
                "9002-kaputt.json": None, sorted(os.listdir(en.DIR))[0]: {"slug": "alt"}},
    "pixelkoerper": {"9001-neu.json": {**pix, "id": "9001-neu"}},
}
anfragen = []


def get(url):
    anfragen.append(url)
    teile = url.split("/contents/")[1].split("/", 1)
    if len(teile) == 1:
        return [{"name": n, "size": 500, "url": f"{url}/{n}"} for n in INHALT[teile[0]]]
    text = "kein json" if INHALT[teile[0]][teile[1]] is None else json.dumps(INHALT[teile[0]][teile[1]])
    return {"content": base64.b64encode(text.encode()).decode()}


vorher_en, vorher_px = len(en.scripts()), len(pixelkoerper.scripts())
neu = nachschub.sync(get, "x/y", DIRS)
check("neue Datei je Ordner geholt, kaputte Datei hält den anderen Ordner nicht auf", neu == {"seed-en": 1, "pixelkoerper": 1})
check("kein Pfad aus einem Dateinamen", not any("boese" in f for _, _, fs in os.walk(store.DATA) for f in fs))
check("Datei, die schon im Image liegt, wird nicht geholt", not any(sorted(os.listdir(en.DIR))[0] in a for a in anfragen))
check("englisches Skript ist im Kanal", len(en.scripts()) == vorher_en + 1 and "9001-en-neu.json" in en.waiting())
check("Pixel-Skript ist im Kanal", len(pixelkoerper.scripts()) == vorher_px + 1 and any(s["id"] == "9001-neu" for s in pixelkoerper.pending([])))

INHALT["seed-en"].pop("9002-kaputt.json")
check("zweiter Lauf holt nichts doppelt", nachschub.sync(get, "x/y", DIRS) == {})


def tot(url):
    raise OSError("kein Netz")


try:
    nachschub.sync(tot, "x/y", DIRS)
    check("kein Netz meldet einen Fehler", False)
except OSError:
    check("kein Netz meldet einen Fehler", True)

check("knapp: nur Kanäle, die senden und unter 3 haben", nachschub.knapp({"A": (True, 2), "B": (True, 3), "C": (False, 0)}) == [("A", 2)])

# Wächter im Server: meldet jeden knappen Kanal und holt gleich nach
import push  # noqa: E402
import server  # noqa: E402

gemeldet, geholt = [], []
server.push.alert = lambda key, text, **k: gemeldet.append((key, text))
server.background = lambda f, *a: geholt.append(f)
server.skript_stand = lambda: {"Tiny Town Tales": (True, 0), "den Hauptkanal": (True, 20)}
server._guard["t"] = 0.0
server.script_guard(now=10_000)
check("Wächter meldet nur den leeren Kanal", len(gemeldet) == 1 and "Tiny Town Tales" in gemeldet[0][1])
check("Wächter holt gleich neue Skripte", geholt == [server.sync_scripts])
server.script_guard(now=10_060)
check("Wächter fragt höchstens alle 30 Minuten", len(gemeldet) == 1)
print(f"{ok} Prüfungen ok")
