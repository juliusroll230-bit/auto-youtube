"""Mehr Szenarien (seit 12.12.2026, Julius: „Figuren unterschiedlich, Typen, Flugzeug mit einem Sitzen drin, Tiere“).

Prüft die neuen Skript-Felder (Beruf, Haare, Bart, Statur, Tiere, sitzt, neue Fahrzeuge) und rendert ein Bild davon."""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cartoon  # noqa: E402

base = json.load(open(os.path.join(HERE, "seed", "0468-wahr-block-golfball-dellen.json"), encoding="utf-8"))
assert cartoon.validate(base) == []

def with_seg(sc, figur=None):
    s = json.loads(json.dumps(base))
    s["segments"][0]["szene"] = sc
    if figur:
        s["segments"][0]["szene"]["figur"] = figur
    return cartoon.validate(s)

# gültig: Berufe, Aussehen, Tiere, Sitzen in neuen Fahrzeugen
assert with_seg({"typ": "figur", "ort": "feld", "aktion": "zeigt", "tiere": ["hund", {"art": "kuh", "aktion": "grast"}]},
                {"beruf": "bauer", "bart": "vollbart", "haare": "kurz", "haarfarbe": "grau", "statur": "kraeftig", "brille": True}) == []
for m in ("doppeldecker", "auto", "traktor", "kutsche", "fahrrad", "ruderboot"):
    assert with_seg({"typ": "modell", "modell": m, "sitzt": True, "bewegung": "faehrt", "ort": "feld"}) == [], m
assert with_seg({"typ": "figur", "ort": "feld", "aktion": "zeigt", "tiere": []}) == []   # Hintergrund-Tiere abschalten
# ungültig
assert any("Tier" in e for e in with_seg({"typ": "figur", "ort": "feld", "aktion": "zeigt", "tiere": ["drache"]}))
assert any("tiere" in e for e in with_seg({"typ": "figur", "ort": "feld", "aktion": "zeigt", "tiere": ["hund"] * 6}))
assert any("sitzt" in e for e in with_seg({"typ": "modell", "modell": "rakete", "sitzt": True, "ort": "feld"}))
assert any("sitzt" in e for e in with_seg({"typ": "figur", "ort": "feld", "aktion": "zeigt", "sitzt": True}))
assert any("beruf" in e for e in with_seg({"typ": "figur", "ort": "feld", "aktion": "zeigt"}, {"beruf": "zauberer"}))
assert any("haare" in e for e in with_seg({"typ": "figur", "ort": "feld", "aktion": "zeigt"}, {"haare": "irokese"}))
assert "pilot" in cartoon.HATS and "doppeldecker" in cartoon.MODELS

# Rendern: Doppeldecker mit Pilot, Bauer mit Tieren, gemischte Gruppe (nur, wenn Chromium da ist)
try:
    import playwright  # noqa: F401
    ok_browser = True
except ImportError:
    ok_browser = False
if ok_browser and os.environ.get("SKIP_RENDER") != "1":
    s = json.loads(json.dumps(base))
    s["segments"] = s["segments"][:3]
    s["segments"][0]["szene"] = {"typ": "modell", "modell": "doppeldecker", "sitzt": True, "bewegung": "faehrt", "ort": "feld", "figur": {"beruf": "pilot"}}
    s["segments"][1]["szene"] = {"typ": "figur", "ort": "feld", "aktion": "zeigt", "figur": {"beruf": "bauer"}, "tiere": ["hund", "schaf", "huhn"]}
    s["segments"][1].pop("sagt", None)
    s["segments"][2]["szene"] = {"typ": "gruppe", "ort": "dorf", "anzahl": 5, "aktion": "zeigt"}
    tim = [(i * 2.0, i * 2.0 + 2.0) for i in range(3)]
    p = cartoon.plan({**s, "kino": "comic", "effekte": "dezent"}, tim, 6.0)
    with tempfile.TemporaryDirectory() as tmp:
        cartoon.stage(p, tmp)
        pw, br, page = cartoon.open_page(tmp, False)
        try:
            shots = list(cartoon.frames(page, [1.0, 3.0, 5.0]))   # open_page bricht bei JS-Fehlern selbst ab
        finally:
            br.close()
            pw.stop()
    assert len(shots) == 3 and all(len(j) > 20000 for j in shots), [len(j) for j in shots]
print("szenarien ok")
