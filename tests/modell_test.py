"""3D-Modelle, kleine Gespräche, Kino-Look und Hook-Formeln (seit 04.12.2026, Julius' Paket „viral-hooks“ + Vorbild Segment Zero)."""
import datetime as dt
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
import cartoon, hookcheck, hooks, learn, make_short, viral  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Modell-Namen in Python und JS gleich
js = open(os.path.join(HERE, "cartoon", "web", "modelle.js"), encoding="utf-8").read()
names = set(re.findall(r"^    (\w+): \{$", js, re.M))
assert names == cartoon.MODELS, (names ^ cartoon.MODELS)
assert '<script src="modelle.js"></script><script src="block3d.js">' in open(os.path.join(HERE, "cartoon", "web", "index.html")).read()


def spec(*segs, welt="block"):
    base = [{"text": f"Satz {k}.", "szene": {"typ": "figur", "aktion": "zeigt"}} for k in range(6)]
    return {"stil": "cartoon", "welt": welt, "title": "Test", "segments": list(segs) + base[len(segs):]}


M = {"text": "Warum sind Flugzeugfenster rund?", "szene": {"typ": "modell", "modell": "flugzeug", "bewegung": "faehrt"}}
assert cartoon.validate(spec(M)) == []
assert any("nur in der Blockwelt" in e for e in cartoon.validate(spec(M, welt="strich")))
assert any("Modell ufo" in e for e in cartoon.validate(spec({**M, "szene": {"typ": "modell", "modell": "ufo"}})))
assert any("Bewegung" in e for e in cartoon.validate(spec({**M, "szene": {**M["szene"], "bewegung": "fliegt"}})))
own = {"teile": [{"form": "rolle", "pos": [0, .2, 0], "groesse": [3, .3, 3], "farbe": "grau"},
                 {"form": "kiste", "groesse": [1, 1, 1], "farbe": "#336699", "leuchtet": True}]}
assert cartoon.validate(spec({"text": "x", "szene": {"typ": "modell", "modell": own}})) == []
bad = {"teile": [{"form": "stern", "pos": [0, 0], "groesse": [99, 1, 1], "farbe": "pink"}]}
errs = cartoon.validate(spec({"text": "x", "szene": {"typ": "modell", "modell": bad}}))
assert len(errs) == 4, errs   # Form, pos, groesse, Farbe

# Gespräche: "sagt" held/zweite, zweite braucht eine zweite Figur, höchstens 70 Zeichen
Z = {"text": "Eckige Fenster sehen besser aus.", "sagt": "zweite", "szene": {"typ": "zwei", "zweite": {"farbe": "blau"}}}
H = {"text": "Und warum ist der Deckel rund?", "sagt": "held", "szene": {"typ": "figur", "aktion": "denkt"}}
assert cartoon.validate(spec(Z, H)) == []
assert any("zweite Figur" in e for e in cartoon.validate(spec({**Z, "szene": {"typ": "figur"}})))
assert any("70 Zeichen" in e for e in cartoon.validate(spec({**H, "text": "x " * 40})))
assert any("sagt mama" in e for e in cartoon.validate(spec({**H, "sagt": "mama"})))
s = spec(M, Z, H)
p = cartoon.plan(s, [(k * 2.0, k * 2.0 + 1.8) for k in range(6)], 12.0)
assert p["rede"] == [1, 2] and p["scenes"][1]["rede"] == {"wer": "zweite", "text": "Eckige Fenster sehen besser aus."}
assert "rede" not in p["scenes"][0]
p2 = cartoon.plan({**s, "welt": "strich"}, [(k * 2.0, k * 2.0 + 1.8) for k in range(6)], 12.0)
assert p2["rede"] == [] and "rede" not in p2["scenes"][1]   # Strichmännchen: Untertitel bleiben, keine Blase

# Stimmen: die Figur spricht immer anders als der Erzähler
assert make_short.dialog_voice(None, "aufgeregt") == "aufgeregt"
assert make_short.dialog_voice("held", "aufgeregt") == "held" and make_short.dialog_voice("zweite", "aufgeregt") == "zweite"
assert make_short.dialog_voice("zweite", "erzaehlerin") == "zweite_tief"
assert {"held", "zweite", "zweite_tief"} <= set(make_short.VOICES)

# Kino-Look: erst ab 06.12., nur Blockwelt-Shorts
assert learn.choose_kino({}, 0, dt.date(2026, 12, 5)) is None
assert learn.choose_kino({}, 0, dt.date(2026, 12, 6)) in learn.KINO_LOOKS
tim = [(k * 2.0, k * 2.0 + 1.8) for k in range(6)]
assert cartoon.plan({**s, "kino": "kino"}, tim, 12.0)["kino"] == "kino"
assert cartoon.plan({**s, "kino": "kino", "welt": "strich"}, tim, 12.0)["kino"] == "normal"
assert any("Kino-Look" in e for e in cartoon.validate({**s, "kino": "gold"}))

# Hook-Arten aus viral-hooks und Formeln
S = lambda t, **kw: {"segments": [{"text": t, **kw}]}  # noqa: E731
assert viral.hook_type(S("Nicht die Kälte macht dir Gänsehaut.")) == "Verneinung"
assert viral.hook_type(S("POV: Du baust Flugzeuge, und die Fenster haben Ecken.")) == "POV"
assert viral.hook_type(S("Rate mal, wie schwer eine Wolke ist.")) == "Mitmachen/Wahl"
assert viral.hook_type(S("Eckige Fenster sehen besser aus.", sagt="zweite")) == "Figur spricht"
assert viral.first_three(S("Nicht die Kälte macht dir Gänsehaut.")) is True
for kind in ({}, {"niche": "Fakten"}, {"niche": "Erzählung"}, {"niche": "Witz"}, {"format": "technik"}):
    sug = hooks.suggest({"title": "Warum sind Flugzeugfenster rund?", **kind})
    assert len(sug) == 3 and len({f["id"] for f in sug}) == 3, (kind, sug)
    if kind != {"niche": "Erzählung"}:
        assert {f["rolle"] for f in sug} == {"stopp", "halten"}, (kind, [f["id"] for f in sug])
assert hooks.suggest({"title": "a"}) == hooks.suggest({"title": "a"})   # gleiche Auswahl für dasselbe Skript
seed = json.load(open(os.path.join(HERE, "seed", "0438-fakten-block-blitz-heisser-als-sonne.json"), encoding="utf-8"))
rows = hookcheck.compare_hooks(seed, ["Es gibt Blitze.", "27.000 Grad: so heiß wird ein Blitz."])
assert rows[0][0] >= rows[-1][0] and rows[-1][2] == "Es gibt Blitze."
assert sum(1 for r in rows if r[5]) == 1   # der bisherige Satz läuft mit

# Rendern: ein Bild mit Modell und eins mit Sprechblase (nur, wenn Chromium da ist)
try:
    import playwright  # noqa: F401
    ok_browser = True
except ImportError:
    ok_browser = False
if ok_browser and os.environ.get("SKIP_RENDER") != "1":
    p = cartoon.plan({**s, "kino": "kino", "effekte": "dezent"}, tim, 12.0)
    with tempfile.TemporaryDirectory() as tmp:
        cartoon.stage(p, tmp)
        pw, br, page = cartoon.open_page(tmp, False)
        try:
            shots = list(cartoon.frames(page, [1.0, 3.5]))   # open_page bricht bei JS-Fehlern selbst ab
        finally:
            br.close()
            pw.stop()
    assert len(shots) == 2 and all(len(j) > 20000 for j in shots), [len(j) for j in shots]
# Beispiel-Skripte (Technik-Warum mit Modell und Gespräch): gültig und mit starker Hook-Prüfung
import glob  # noqa: E402
for f in sorted(glob.glob(os.path.join(HERE, "seed", "*-technik-block-*.json"))):
    sp = json.load(open(f, encoding="utf-8"))
    assert cartoon.validate(sp) == [], (f, cartoon.validate(sp))
    assert sp.get("format") == "technik" and any(s.get("sagt") for s in sp["segments"]), f
    assert learn.video_type(sp) == "Erklärvideo: Technik-Warum (3D-Modell)" and learn.talk_label(sp) == "Gespräch (2+ Sätze)"
    assert viral.grade(sp)["note"] >= 8, (f, viral.grade(sp)["note"])
    assert len(sp.get("quellen", [])) >= 2 and sp.get("frage"), f
print("modell ok")
