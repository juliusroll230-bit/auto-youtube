"""Ideen-Bank für „In dieser Stadt“ (17.12.2026, aus Julius' Opus-5.5-Paket): gültig, nichts doppelt, keine verbotenen Regeln."""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cartoon  # noqa: E402

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(root, "docs/stadt-ideen.json"), encoding="utf-8"))
ideen = data["ideen"]
assert len(ideen) >= 10
VERBOTEN = re.compile(r"\b(lüge\w*|lügen|feuer\w*|schneem\w*|einfrier\w*|leucht\w*|akku\w*|gans|gänse|augenfarbe|roblox|tod|tot|horror|grusel\w*)\b", re.I)
ids, regeln = set(), set()
for i in ideen:
    assert i["id"] not in ids, i["id"]
    ids.add(i["id"])
    assert i["de"].startswith("In dieser Stadt") and i["en"].startswith("In this town"), i
    assert len(i["de"].split()) <= 16, i["de"]
    assert not VERBOTEN.search(i["de"] + i["en"] + i["wendung"]), i["id"]
    assert i["liebt"] and i["wendung"] and i["anstoss"]
    regeln.add(i["de"].rstrip(".").lower())

# schon benutzte Regeln in seed/ dürfen keine freie Idee sein
for f in glob.glob(os.path.join(root, "seed", "*.json")):
    s = json.load(open(f, encoding="utf-8"))
    if s.get("format") != "stadt":
        continue
    first = str(s["segments"][0]["text"]).replace("*", "").rstrip(".").lower()
    rel = os.path.relpath(f, root)
    if first in regeln:
        assert any(i.get("skript") == rel for i in ideen), f"Regel doppelt, aber nicht als benutzt markiert: {rel}"

# benutzte Ideen zeigen auf gültige Skripte (DE und EN)
for i in ideen:
    for k in ("skript", "skript_en"):
        if i.get(k):
            s = json.load(open(os.path.join(root, i[k]), encoding="utf-8"))
            assert cartoon.validate(s) == [], (i[k], cartoon.validate(s))
            assert s.get("format") == "stadt" and (s["figur"] or {}).get("farbe") == "blau"
            assert s.get("ende") == "loop" and s.get("frage")
            words = sum(len(str(x["text"]).split()) for x in s["segments"])
            assert 150 <= words <= 240, (i[k], words)
print("stadt-ideen ok")
