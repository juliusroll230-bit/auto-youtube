"""Pixelkörper / Pixel Body (seit 14.12.2026): Skripte gültig, Zeitachse, Sendeplätze, Upload-Texte, Auftritt, kurzer Render."""
import os, sys, tempfile, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pixelkoerper, entspannung
from pixel import film
from PIL import Image

# alle Skripte im Ordner gültig, Länge 14 bis 24 s, jede id einmal
files = sorted(f for f in os.listdir(pixelkoerper.DIR) if f.endswith(".json"))
assert files, "keine Skripte in pixelkoerper/"
ids = set()
for f in files:
    sk = film.laden(os.path.join(pixelkoerper.DIR, f))
    err = film.pruefen(sk)
    assert not err, (f, err)
    assert sk["id"] == f[:-5], f
    assert sk["id"] not in ids
    ids.add(sk["id"])
    fm = film.Film(sk)
    assert 14 <= fm.dur <= 24, (f, fm.dur)
    # Ereignisse liegen auf Achteln (ganze Video-Schritte)
    for p in fm.phasen:
        assert float(p["v0"]).is_integer() and float(p["v1"]).is_integer()
    assert abs(fm.v_of(fm.s_of(37.0)) - 37.0) < 1e-9

# Prüfung findet Fehler
bad = film.laden(os.path.join(pixelkoerper.DIR, files[0]))
bad["phasen"][0]["text"]["de"] = ["DIESE ZEILE IST VIEL ZU LANG FÜR DAS BILD", "X"]
bad["phasen"].insert(0, {"ereignis": "kruste_ab", "text": {"de": ["A", "B"], "en": ["A", "B"]}})
err = film.pruefen(bad)
assert any("länger als" in e for e in err) and any("braucht vorher" in e for e in err), err

# Sendeplätze: Modus pixel = 3 am Tag
assert entspannung.slots({"relax_mode": "pixel"}) == [12, 16, 19]
assert entspannung.slots({"relax_mode": "pixel", "relax_pixel_hours": [9, 15]}) == [9, 15]

# nächstes Skript: ungesendet und möglichst anderes Thema als das letzte
first = pixelkoerper.pick([])
assert first["id"] == pixelkoerper.scripts()[0]["id"]
nxt = pixelkoerper.pick([{"pixel": first["id"], "intro": first["intro"]}])
assert nxt and nxt["id"] != first["id"] and nxt["intro"] != first["intro"]
assert pixelkoerper.pick([{"pixel": s["id"], "intro": s["intro"]} for s in pixelkoerper.scripts()]) is None

# Upload-Texte je Sprache mit Quellen und Hinweis
m = pixelkoerper.meta(first, "en")
assert m["language"] == "en" and "Sources:" in m["description"] and "Not medical advice" in m["description"]
assert pixelkoerper.meta(first, "de")["title"] == first["titel"]["de"]

# Auftritt
d = tempfile.mkdtemp()
for lang in ("de", "en"):
    out = pixelkoerper.branding(d, lang)
    for k, size in ((f"pixel-{lang}-banner.jpg", (2560, 1440)), (f"pixel-{lang}-profil.png", (800, 800)),
                    (f"pixel-{lang}-wasserzeichen.png", (150, 150))):
        assert Image.open(out[k]).size == size, (k, Image.open(out[k]).size)
    txt = open(out[f"pixel-{lang}-kanaltext.txt"], encoding="utf-8").read()
    assert ("Pixelkörper" if lang == "de" else "Pixel Body") in txt

# kurzer Render (20 Bilder) in beiden Sprachen
fm = film.Film(first)
outs = {l: os.path.join(d, f"t-{l}.mp4") for l in ("de", "en")}
assert fm.render(outs, frames=20)
for p in outs.values():
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", p],
                       capture_output=True, text=True)
    st = json.loads(r.stdout)["streams"]
    assert any(s["codec_type"] == "audio" for s in st)
    assert any(s.get("width") == 1080 and s.get("height") == 1920 for s in st)
# Ideen aus dem Opus-5.5-Paket (17.12.2026): Sprite-Schritte, Funken, kein langes Standbild, gleiches Bild bei jedem Rendern
fm = film.Film(first)
a, b = fm.sprite_s(1.0), fm.sprite_s(1.0 + 0.5 / film.SPRITE_FPS)
assert a == b and fm.sprite_s(1.0 + 1.0 / film.SPRITE_FPS) > a      # Pose wechselt nur 12-mal pro Sekunde
kt = fm.T(12) + 0.05
assert fm.funken_orte(kt / film.U, fm.s_of(kt / film.U), 100, 200), "Funken beim Kontakt fehlen"
r = film.pruefblatt(fm, os.path.join(d, "blatt.png"))
assert r["gleich"], "zweites Rendern gibt ein anderes Bild"
assert r["still"] <= film.STILL_MAX, ("Bild steht zu lange", r)
assert Image.open(os.path.join(d, "blatt.png")).size[0] == 8 * (film.W // 3)
print("ok: pixelkoerper")
