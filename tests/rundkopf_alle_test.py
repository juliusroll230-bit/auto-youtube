"""Alle Blockwelt-Videos im Rundkopf-Look (seit 12.12.2026, Julius: „jedes unserer Videos, die wir posten, soll so aussehen“).
Läuft ohne Netz und ohne Browser."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import cartoon  # noqa: E402
import en  # noqa: E402
import store  # noqa: E402

store.init()

# Schalter: Standard an, aus nur mit False
assert store.DEFAULT_CONFIG["rundkopf_alle"] is True
assert store.rundkopf_on({}) and store.rundkopf_on({"rundkopf_alle": True})
assert not store.rundkopf_on({"rundkopf_alle": False})

# head_style: App-Look "kopf" wirkt nur in der Blockwelt, Würfelkopf im Skript geht vor
hs = cartoon.head_style
assert hs({"welt": "block", "kopf": "rund", "format": "stadt"}) == "rund"
assert hs({"welt": "block", "kopf": "rund", "figur": {"farbe": "blau"}}) == "rund"
assert hs({"welt": "block"}) is None                       # ohne App-Look wie früher
assert hs({"kopf": "rund"}) is None                         # 2D-Strichmännchen bleiben
assert hs({"welt": "flach", "kopf": "rund"}) is None        # Wissen-Kanal bleibt flach
assert hs({"welt": "block", "kopf": "rund", "figur": {"kopf": "wuerfel"}}) is None
assert hs({"format": "wahr", "welt": "block"}) == "rund"    # Wahre Geschichte immer rund
assert hs({"format": "wahr", "figur": "kaputt"}) == "rund"  # figur ohne dict stört nicht

# Englischer Kanal bekommt denselben Look
spec = {"welt": "block", "slug": "en-test"}
assert en.block_look(spec, {}, 1).get("kopf") == "rund"
store.save_config(rundkopf_alle=False)
assert "kopf" not in en.block_look(spec, {}, 1)
store.save_config(rundkopf_alle=True)
assert en.block_look({"welt": "flach"}, {}, 1) == {}

# Server setzt den Look vor dem Rendern, Zentrale zeigt und speichert den Schalter
src = open(os.path.join(ROOT, "server.py"), encoding="utf-8").read()
assert 'look["kopf"] = "rund"' in src and 'changes["rundkopf_alle"]' in src
html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8").read()
assert 'id="rundkopfAlle"' in html and 'rundkopf_alle: $("rundkopfAlle").value === "1"' in html
print("ok: rundkopf_alle")

# Vorrat: alt gerenderte Würfelkopf-Shorts werden weggeworfen
import store as _s  # noqa: E402
assert _s._old_look({"spec": {"welt": "block"}, "look": {}}) is True
assert _s._old_look({"spec": {"welt": "block"}, "look": {"kopf": "rund"}}) is False
assert _s._old_look({"spec": {"welt": "block", "figur": {"kopf": "wuerfel"}}, "look": {}}) is False
assert _s._old_look({"spec": {"welt": "2d"}, "look": {}}) is False
print("vorrat ok")

# Englischer Vorrat: alter Look wird verworfen
import en as _en  # noqa: E402
_n = "0005-in-this-town-schritte.json"
assert _en.old_look({"name": _n, "look": {}}) is True
assert _en.old_look({"name": _n, "look": {"kopf": "rund"}}) is False
assert _en.old_look({"name": "0001-sleep-days.json", "look": {}}) is False
print("en vorrat ok")
