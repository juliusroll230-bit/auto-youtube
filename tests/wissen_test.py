"""Quiet Corner „Wissen“ (seit 09.12.2026): Skripte in wissen/ gültig, Sendeplätze 2 am Tag, zu lange Videos ohne
bestätigten Kanal übersprungen, Upload-Daten mit Quellen, und die flache Welt zeichnet jeden Szenentyp ohne Fehler.
Läuft ohne Netz und ohne Stimme (Standbilder mit geschätzten Zeiten)."""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import cartoon  # noqa: E402
import entspannung  # noqa: E402
import wissen  # noqa: E402

# 1. Skripte gültig und eindeutig
got = wissen.scripts()
names = sorted(n for n in os.listdir(wissen.DIR) if n.endswith(".json"))
assert len(got) == len(names), ("ungültige Skripte in wissen/",
                                {n: wissen.validate(json.load(open(os.path.join(wissen.DIR, n), encoding="utf-8"))) for n in names})
slugs = [s["slug"] for _, s in got]
assert len(slugs) == len(set(slugs)), "doppelter slug in wissen/"

# 2. Prüfung findet Fehler
bad = {"slug": "x", "stil": "cartoon", "title": "Ein Titel – mit Strich", "segments": [{"text": "kurz", "szene": {"typ": "planet", "koerper": ["pluto"]}}]}
errs = " ".join(wissen.validate(bad))
for part in ("welt", "format", "Quellen", "frage", "Gedankenstrich", "planet"):
    assert part.lower() in errs.lower(), (part, errs)
assert any("flachen Welt" in e for e in cartoon.validate({**bad, "welt": "strich"})), "flache Szene in anderer Welt muss auffallen"

# 3. Sendeplätze und Auswahl
assert entspannung.slots({"relax_mode": "wissen"}) == wissen.HOURS
assert entspannung.slots({"relax_mode": "wissen"}) == wissen.HOURS
assert entspannung.slots({}) == [12, 16, 19], "Standard-Modus ist seit 14.12.2026 pixel (Pixelkörper)"
first = wissen.pick([])
assert first and first["slug"] == slugs[0]
assert wissen.pick(slugs) is None
long = {**first, "laenge": "lang", "segments": first["segments"] * 1}
orig = wissen.scripts
wissen.scripts = lambda: [("0001.json", {**long, "slug": "lang", "segments": [{"text": "wort " * 300, "szene": {"typ": "objekt", "objekt": "💡"}}] * 8}),
                          ("0002.json", first)]
assert wissen.pick([], verified=False)["slug"] == first["slug"], "zu langes Video ohne Bestätigung überspringen"
assert wissen.pick([], verified=True)["slug"] == "lang"
wissen.scripts = orig

# 4. Upload-Daten
m = wissen.meta(first)
assert "Quellen" in m["description"] and wissen.DISCLOSURE in m["description"] and m["language"] == "de" and m["footer"] == ""

# 5. Jede flache Szene zeichnet ohne Fehler (Hochformat und Querformat)
segs = [
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "planet", "koerper": [{"name": "erde"}, {"name": "saturn", "groesse": 9}], "text": "Zwei Körper"}},
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "koerper", "organ": "gehirn"}},
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "teilchen", "art": "viren", "text": "Viren"}},
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "welle", "objekt": "💥"}},
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "skala", "punkte": ["🧍 Du", "🏙️ Stadt", "🌍 Erde"]}},
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "liste", "text": "Drei Dinge", "punkte": ["☀️ Licht", "💧 Wasser"]}},
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "zwei", "ort": "stadt", "gefuehl": "staunen", "aktion": "zeigt"}},
    {"text": "Eins zwei drei vier fünf.", "szene": {"typ": "karte", "objekt": "📍", "text": "Hier"}},
]
spec = {"slug": "test-flach", "stil": "cartoon", "welt": "flach", "format": "wissen", "title": "Test", "segments": segs}
assert not [e for e in cartoon.validate(spec) if "Wörter" not in e], cartoon.validate(spec)
out = tempfile.mkdtemp()
paths = cartoon.stills(spec, [0.9, 4, 7, 10, 13, 16, 19, 22], out)
assert len(paths) == 8 and all(os.path.getsize(p) > 20000 for p in paths)
paths = cartoon.stills({**spec, "laenge": "lang"}, [1.0, 12.0], out)
assert len(paths) == 2

# 6. Server: baut das nächste Skript, lädt hoch, merkt es sich; ohne neue Skripte nur ein Hinweis
import server  # noqa: E402
import store  # noqa: E402
import yt  # noqa: E402

store.save_config(relax_token="x", relax_mode="wissen")
built, sent = [], []
cartoon_build, cartoon_thumb = cartoon.build_video, cartoon.render_thumbnail
cartoon.build_video = lambda spec, folder, voice, **k: built.append(spec) or (os.path.join(folder, "v.mp4"), 40.0, [])
cartoon.render_thumbnail = lambda spec, path, width=360: open(path, "wb").write(b"x")
server.video_voice = lambda: None
server.relax_apply_branding = lambda *a, **k: True
yt.upload_states = lambda c, ids: {}
yt.long_uploads_status = lambda c: "eligible"
yt.upload = lambda c, path, spec: sent.append(spec) or "vid1"
yt.set_thumbnail = lambda c, vid, path: None
assert server.post_relax() is True
assert built[0]["slug"] == slugs[0] and built[0]["stimme"] == "klar" and sent[0]["title"] == first["title"]
up = store.read("relax.json", {})["uploads"][-1]
assert up["wissen"] == slugs[0] and up["video_id"] == "vid1" and up["short"] is True
ov = store.relax_overview(store.config(), store.state())
assert ov["mode"] == "wissen" and ov["per_day"] == 2 and ov["doku_open"] == len(slugs) - 1, ov
store.write("relax.json", {"uploads": [{"video_id": f"v{k}", "title": "x", "at": "2026-12-09", "wissen": sl} for k, sl in enumerate(slugs)]})
with store.LOCK:
    st = store.state(); st.pop("relax_tried", None); store.write("state.json", st)
assert server.post_relax() is False and "Kein neues Wissen-Video" in store.read("relax.json", {})["notice"]
cartoon.build_video, cartoon.render_thumbnail = cartoon_build, cartoon_thumb
assert up["art"] == wissen.art(first)
ov = store.relax_overview(store.config(), store.state())
assert ov["brand_prefix"] == "wissen" and ov["name"] == "Bohne erklärt" and "art" in ov["learn"] and "gewinner" in ov

# ---------- Formate, Lernsystem, Gewinner (09.12.2026) ----------
import datetime as _dt
T0 = _dt.date(2026, 12, 20)
assert wissen.art({"title": "Was wäre, wenn der Mond verschwindet?"}) == "whatif"
assert wissen.art({"title": "Wie viele Zellen …?", "art": "serie"}) == "serie"
assert wissen.art({"title": "Wie viele Zellen …?"}) == "erklaerung"
assert any("art muss" in e for e in wissen.validate({**first, "art": "quatsch"}))
arts = {wissen.art(sp) for _, sp in wissen.scripts()}
assert arts == set(wissen.ARTEN), arts   # Probe-Skripte decken alle vier Formate ab
# erst jedes Format einmal: nach einem Erklärvideo kommt ein anderes Format
ups1 = [{"wissen": "wissen-zellen-neu", "at": "2026-12-10", "views": 100, "short": True, "art": "erklaerung"}]
assert wissen.choose_art(ups1, set(wissen.ARTEN), T0) != "erklaerung"
nxt = wissen.pick(["wissen-zellen-neu"], True, ups1, T0)
assert nxt and wissen.art(nxt) != "erklaerung"
# Gewinner: ab 4 bewerteten Shorts, 1,5x Median
ups4 = [{"wissen": f"s{k}", "title": f"T{k}", "at": "2026-12-10", "views": v, "short": True, "art": a}
        for k, (v, a) in enumerate([(100, "erklaerung"), (120, "whatif"), (90, "geschichte"), (1000, "serie")])]
g = wissen.gewinner(ups4, T0)
assert [x["slug"] for x in g] == ["s3"] and g[0]["faktor"] >= 1.5, g
assert wissen.gewinner(ups4[:3], T0) == []
assert wissen.gewinner([{**ups4[0], "views": 20000}], T0)[0]["slug"] == "s0"   # ab 10.000 Aufrufen immer Gewinner
# ein Nachbau eines Gewinners geht vor
orig_scripts = wissen.scripts
wissen.scripts = lambda: orig_scripts() + [("9999-nachbau.json", {**first, "slug": "nb", "nachbau": "s3"})]
assert wissen.pick([], True, ups4, T0)["slug"] == "nb"
wissen.scripts = orig_scripts
rows = wissen.learn_rows(ups4, T0)
assert [r["key"] for r in rows["art"]] == list(wissen.ARTEN) and rows["art"][3]["n"] == 1
assert {r["key"] for r in rows["nachbau_ja"]} == {"ja", "nein"}
assert "Bohne erklärt" in wissen.channel_description()

# Banner, Profilbild, Wasserzeichen im Flat-Look
import tempfile
from PIL import Image
with tempfile.TemporaryDirectory() as tmp:
    files = wissen.branding(tmp, "Testname")
    assert Image.open(files["wissen-banner-A.jpg"]).size == (2560, 1440)
    assert Image.open(files["wissen-profil-C.png"]).size == (800, 800)
    wm = Image.open(files["wissen-wasserzeichen.png"])
    assert wm.size == (300, 300) and wm.mode == "RGBA" and wm.getpixel((2, 2))[3] == 0
    assert "Testname" in open(files["wissen-kanaltext.txt"], encoding="utf-8").read()
print("ok")
