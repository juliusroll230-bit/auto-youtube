"""Keine Links in Titeln, Beschreibungen, Tags und Kommentaren (Julius 15.12.2026: sonst geht das Video nicht online)."""
import glob
import json
import os
import sys
import types

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import linkfrei  # noqa: E402
import yt  # noqa: E402
import wissen  # noqa: E402
import pixelkoerper  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")

# --- clean: alles, was YouTube zu einem Link macht, fliegt raus ---
for bad in ["Mehr: https://youtu.be/abc", "http://example.org/x", "www.beispiel.de", "youtube.com/shorts/xyz",
            "Quelle: nature.com/articles/361615a0", "Schreib an info@firma.de", "Folge @WorldofWarcraftDE",
            "bit.ly/abc", "HTTPS://WWW.NASA.GOV/moon"]:
    out = linkfrei.clean(bad)
    assert not linkfrei.has_link(out), (bad, out)
    assert "://" not in out and "www." not in out.lower() and "@" not in out, (bad, out)

assert linkfrei.clean("Folge @WorldofWarcraftDE für mehr") == "Folge WorldofWarcraftDE für mehr"

# normaler Text bleibt unverändert
for ok in ["Was passiert, wenn du nicht schläfst? 😴", "Fast 1.000 Grad, z.B. 3.5 km und 1,8 ms.",
           "Quellen:\n• Wikipedia\n• NASA", "Wahre Geschichte in der Blockwelt.\n\n#shorts #wissen",
           "Ende 1999. Dann kam alles anders.", "In dieser Stadt zählt jeder Schritt | Teil der Blockwelt"]:
    assert linkfrei.clean(ok) == ok, (ok, linkfrei.clean(ok))
    assert not linkfrei.has_link(ok), ok

# Zeilen, die nur aus dem Link bestanden, verschwinden, Überschriften bleiben
assert linkfrei.clean("Quellen:\n• https://a.com/x\n• https://b.org\n\nEnde") == "Quellen:\n\nEnde"

# --- quelle: Name der Seite statt Adresse ---
assert linkfrei.quelle("https://en.wikipedia.org/wiki/Biosphere_2") == "Wikipedia"
assert linkfrei.quelle("https://www.nature.com/articles/361615a0 (Laskar 1993: Mond stabilisiert die Erdachse)") \
    == "Nature (Laskar 1993: Mond stabilisiert die Erdachse)"
assert linkfrei.quelle("https://science.nasa.gov/moon/tides/") == "NASA"
assert linkfrei.quelle("https://doi.org/10.1038/s41591-020-01182-9") == "Fachartikel, DOI 10.1038/s41591-020-01182-9"
assert linkfrei.quelle("Statistisches Bundesamt 2024") == "Statistisches Bundesamt 2024"

# --- alle Quellen in allen Skripten werden linkfrei ---
n = 0
for d in ("seed", "seed-en", "seed-long", "wissen", "pixelkoerper", "doku", "sleep-history"):
    for f in glob.glob(os.path.join(ROOT, d, "*.json")):
        spec = json.load(open(f, encoding="utf-8"))
        if not isinstance(spec, dict):
            continue
        for q in linkfrei.quellen(spec.get("quellen") or spec.get("sources") or []):
            assert q and not linkfrei.has_link(q), (f, q)
            n += 1
assert n > 20, n

for f in glob.glob(os.path.join(ROOT, "wissen", "*.json")):
    spec = json.load(open(f, encoding="utf-8"))
    if spec.get("title"):
        assert not linkfrei.has_link(wissen.meta(spec)["description"]), f
for sk in pixelkoerper.scripts() if hasattr(pixelkoerper, "scripts") else []:
    sk = sk[1] if isinstance(sk, tuple) else sk
    for lang in ("de", "en"):
        assert not linkfrei.has_link(pixelkoerper.meta(sk, lang)["description"]), sk.get("id")

# --- yt.upload: was wirklich zu YouTube geht, hat keinen Link ---
sent = {}


class _Req:
    def next_chunk(self):
        return None, {"id": "vid123"}


class _Videos:
    def insert(self, part, body, media_body):
        sent["body"] = body
        return _Req()


class _Client:
    def videos(self):
        return _Videos()


http = types.ModuleType("googleapiclient.http")
http.MediaFileUpload = lambda *a, **k: None
sys.modules.setdefault("googleapiclient", types.ModuleType("googleapiclient"))
sys.modules["googleapiclient.http"] = http
yt.client = lambda cfg: _Client()

spec = {"title": "Schau youtube.com/x an 🤯", "tags": ["wissen", "youtu.be/abc", "@kanal"],
        "description": "Ganzes Video: https://youtu.be/abc\nQuellen:\n• https://www.nasa.gov/moon\nPflicht: @blizzard_de #werbung"}
assert yt.upload({}, "/tmp/x.mp4", spec) == "vid123"
sn = sent["body"]["snippet"]
for text in [sn["title"], sn["description"], *sn["tags"]]:
    assert not linkfrei.has_link(text), text
assert "blizzard_de #werbung" in sn["description"] and "wissen" in sn["tags"], sn

print("linkfrei_test ok,", n, "Quellen geprüft")
