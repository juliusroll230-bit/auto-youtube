"""Scroll-Test (Idee aus Julius' Skill „scroll-test“, 12.12.2026): Panel aus 10 gedachten Zuschauern."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import scrolltest  # noqa: E402


def seg(text, typ="objekt", **kw):
    return {"text": text, "szene": {"typ": typ, "objekt": "⚡", **kw}}


gut = {"niche": "Erklären", "stil": "cartoon", "title": "Wie heiß ist ein Blitz? ⚡", "ende": "loop", "segments": [
    {"text": "Wie heiß ist ein *Blitz*?", "szene": {"typ": "figur", "aktion": "zeigt", "objekt": "⚡"}},
    seg("Viele tippen auf tausend Grad."),
    seg("Aber dann misst man fast dreißigtausend Grad."),
    seg("Das ist fünfmal heißer als die *Sonne*."),
    seg("Doch das Seltsamste kommt erst noch."),
    seg("Der Donner ist die Luft, die platzt."),
    seg("Pro drei Sekunden ist er einen Kilometer weg."),
    seg("Also frag dich beim nächsten Gewitter:"),
]}
r = scrolltest.run(gut)
assert len(r["zuschauer"]) == 10
assert r["weg_3s"] == 0 and r["bis_ende"] >= 6, scrolltest.report(gut)
assert scrolltest.label(gut) in ("7 bis 10 bleiben", "4 bis 6 bleiben")

schwach = {"niche": "Erklären", "stil": "cartoon", "title": "Blitze", "segments": [
    {"text": "Es gibt auf der Welt jeden Tag sehr viele Gewitter mit Blitzen und Donner überall.",
     "szene": {"typ": "figur", "aktion": "steht"}},
    seg("Das liegt daran, dass Luft aufsteigt."),
    seg("Die Wolken werden dann größer."),
    seg("Sie laden sich dabei auf."),
    seg("Dann entlädt sich das Ganze."),
    seg("Man sieht dann den Blitz am Himmel."),
]}
r2 = scrolltest.run(schwach)
assert r2["weg_3s"] >= 3, scrolltest.report(schwach)
assert r2["bis_ende"] < r["bis_ende"]
grunde = {b["grund"] for b in r2["befunde"]}
assert {"start", "lang1", "statisch"} & grunde, grunde
assert any(b["befund"] for b in r2["befunde"])   # Grund von 3+ Zuschauern
assert scrolltest.tips(schwach)[0].startswith("Scroll-Test:")
assert "ZEITLEISTE" in scrolltest.roles(schwach) and "skeptiker" in scrolltest.roles(schwach)

assert scrolltest.run({"laenge": "lang", "segments": [seg("x")]}) is None
assert scrolltest.label({"laenge": "lang", "segments": [seg("x")]}) is None

# läuft ohne Absturz über alle Skripte
for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "seed", "*.json")))[-60:] + \
        sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "wissen", "*.json"))):
    with open(f, encoding="utf-8") as fh:
        scrolltest.label(json.load(fh))
print("scrolltest ok")
