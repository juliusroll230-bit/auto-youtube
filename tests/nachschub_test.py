"""Skript-Nachschub: seed-en/ und pixelkoerper/ kommen direkt von GitHub, Warnung, wenn ein Kanal fast leer ist (22.12.2026)."""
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
import serverbau  # noqa: E402

ok = 0


def check(name, cond):
    global ok
    assert cond, name
    ok += 1
    print("ok", name)


DIRS = {"seed-en": en.DIR, "pixelkoerper": pixelkoerper.DIR, serverbau.ORDNER: serverbau.DIR, serverbau.LANG: serverbau.DIR_LANG}
stadt = next(s for _, s in en.scripts() if s.get("format") == "stadt")
pix = pixelkoerper.scripts()[0]
INHALT = {
    "seed-en": {"9001-en-neu.json": {**stadt, "slug": "en-neu-9001"}, "../boese.json": {"segments": [1], "slug": "x"},
                "9002-kaputt.json": None, sorted(os.listdir(en.DIR))[0]: {"slug": "alt"}},
    "pixelkoerper": {"9001-neu.json": {**pix, "id": "9001-neu"}},
    "ps1/skripte": {},
    "pc/stadt/skripte": {}, "pc/vergleich/skripte": {}, "pc/durchblick/skripte": {}, "pc/hauptkanal/skripte": {}, "pc/technik/skripte": {"technik-9001-neu.json": {"datei": "technik-9001-neu", "titel": "Neu"}},
    "ps1/lang": {"reich-9001-neu.json": {**serverbau.skripte("reich")[0], "datei": "reich-9001-neu"}},
}
ZWEIG = {}      # Ordner -> Dateien, die nur im Zweig claude/skripte liegen
anfragen = []


def get(url):
    anfragen.append(url)
    if url.startswith("https://api.github.com/"):
        ref = url.split("/git/trees/")[1].removesuffix("?recursive=1")
        assert ref in ("main", "claude/skripte"), ref
        if ref != "main" and not ZWEIG:
            raise OSError("404")
        return {"tree": [{"path": f"{o}/{n}", "type": "blob", "size": 500} for o, d in (INHALT if ref == "main" else ZWEIG).items() for n in d]
                + [{"path": "pc", "type": "tree"}]}
    zweig, wo = ("/refs/heads/main/", INHALT) if "/refs/heads/main/" in url else ("/refs/heads/claude/skripte/", ZWEIG)
    ordner, _, name = url.split(zweig)[1].rpartition("/")
    if wo[ordner][name] is None:
        raise ValueError("kein json")
    return wo[ordner][name]


def lauf():
    return nachschub.sync(get, nachschub.listen(get, "x/y"), DIRS)


vorher_en, vorher_px = len(en.scripts()), len(pixelkoerper.scripts())
neu = lauf()
check("neue Datei je Ordner geholt, kaputte Datei hält den anderen Ordner nicht auf", neu == {"seed-en": 1, "pixelkoerper": 1, "ps1/lang": 1, "pc/technik/skripte": 1})
import durchblick_inbox  # noqa: E402
check("Skripte für den PC zählen mit, auch nachgeholte, ohne die schon gebauten",
      durchblick_inbox.skripte_offen("technik", {"technik-9001-neu"}) + 1 == durchblick_inbox.skripte_offen("technik", set()) == 1 + len([f for f in os.listdir(os.path.join(nachschub.HIER, "pc", "technik", "skripte")) if f.endswith(".json")]))
check("Kugeln brauchen keine Skripte", durchblick_inbox.skripte_offen("kugeln", set()) is None)
check("neues langes Skript ist da", any(s["datei"] == "reich-9001-neu" for s in serverbau.offen("reich")))
check("kein Pfad aus einem Dateinamen", not any("boese" in f for _, _, fs in os.walk(store.DATA) for f in fs))
check("Datei, die schon im Image liegt, wird nicht geholt", not any(sorted(os.listdir(en.DIR))[0] in a for a in anfragen))
check("höchstens 2 Abfragen bei der GitHub-API für alle Ordner", len([a for a in anfragen if "api.github.com" in a]) == 2)
check("englisches Skript ist im Kanal", len(en.scripts()) == vorher_en + 1 and "9001-en-neu.json" in en.waiting())
check("Pixel-Skript ist im Kanal", len(pixelkoerper.scripts()) == vorher_px + 1 and any(s["id"] == "9001-neu" for s in pixelkoerper.pending([])))

INHALT["seed-en"].pop("9002-kaputt.json")
check("zweiter Lauf holt nichts doppelt", lauf() == {})

# Zweig claude/skripte: neue Skripte kommen ohne Merge an, bei gleichem Namen gilt main
sk = {**serverbau.skripte("schief")[1], "datei": "schief-9001-neu"}
ZWEIG["ps1/skripte"] = {"schief-9001-neu.json": sk}
ZWEIG["pixelkoerper"] = {"9001-neu.json": {**pix, "id": "falsch"}}
check("Skript nur im Zweig wird geholt", lauf() == {"ps1/skripte": 1})
check("und der Server baut es", any(s["datei"] == "schief-9001-neu" for s in serverbau.offen("schief")))


def tot(url):
    raise OSError("kein Netz")


try:
    nachschub.sync(tot, nachschub.listen(tot, "x/y"), DIRS)
    check("kein Netz meldet einen Fehler", False)
except OSError:
    check("kein Netz meldet einen Fehler", True)

check("knapp: nur Kanäle, die senden und keine 3 Tage mehr haben",
      nachschub.knapp({"A": (True, 5, 2), "B": (True, 6, 2), "C": (False, 0, 3), "D": (True, 0, 3)}) == [("A", 5, 2), ("D", 0, 0)])
check("lange Videos (eins pro Woche): warnen, wenn nur noch eins da ist", [x[0] for x in nachschub.knapp({"L": (True, 1, 1 / 7), "M": (True, 2, 1 / 7)})] == ["L"])

# Wenig Vorrat: seltener senden statt leer laufen, der Abend bleibt
check("genug da: alle Plätze", nachschub.strecken([12, 16, 19], 6) == [12, 16, 19])
check("5 da: 3 Plätze, 4 da: 2 Plätze, 2 da: 1 Platz",
      [nachschub.strecken([12, 16, 19], n) for n in (5, 4, 2)] == [[12, 16, 19], [16, 19], [19]])
check("nachts und abends: 21 Uhr bleibt", nachschub.strecken([21, 1], 2) == [21])
vorrat, tage = 23, 0
while vorrat > 0:
    vorrat -= len(nachschub.strecken([12, 16, 19], vorrat))
    tage += 1
check("23 Skripte reichen mindestens 9 Tage", tage >= 9)
check("ganz leer: Plätze bleiben offen, neue Skripte laufen sofort", nachschub.strecken([12, 16, 19], 0) == [19])

# Wächter im Server: meldet jeden knappen Kanal und holt gleich nach
import push  # noqa: E402
import server  # noqa: E402

gemeldet, geholt = [], []
server.push.alert = lambda key, text, **k: gemeldet.append((key, text))
server.background = lambda f, *a: geholt.append(f)
stand = server.skript_stand()
check("Stand nennt je Kanal an, Anzahl und Videos am Tag", len(stand) == 12 and all(len(v) == 3 and v[2] > 0 for v in stand.values()))
check("Schiefstadt zählt mit, sendet aber erst nach dem Verbinden", stand["Schiefstadt"][0] is False and stand["Schiefstadt"][1] >= 10)
server.skript_stand = lambda: {"Tiny Town Tales": (True, 0, 2), "den Hauptkanal": (True, 20, 5)}
server._guard["t"] = 0.0
server.script_guard(now=10_000)
check("Wächter meldet nur den leeren Kanal", len(gemeldet) == 1 and "Tiny Town Tales" in gemeldet[0][1])
check("Wächter holt gleich neue Skripte", geholt == [server.sync_scripts])
server.script_guard(now=10_060)
check("Wächter fragt höchstens alle 30 Minuten", len(gemeldet) == 1)

# Pixelkörper: bei wenig Vorrat ist mittags kein Platz offen, abends schon
import datetime  # noqa: E402

cfg = {**store.config(), "relax_token": "x", "relax_on": True, "relax_mode": "pixel"}
tag = datetime.datetime(2026, 12, 23, 12, 5)
for n, stunde, soll in ((20, 12, True), (2, 12, False), (2, 19, True)):
    server.pixel_vorrat = lambda n=n: n
    server.store.now = lambda s=stunde: tag.replace(hour=s)
    check(f"Vorrat {n}, {stunde} Uhr: {'sendet' if soll else 'wartet'}", server.relax_faellig(cfg, {}) is soll)
print(f"{ok} Prüfungen ok")
