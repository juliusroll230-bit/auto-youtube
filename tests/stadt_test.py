"""Blockwelt-Format „In dieser Stadt …“ (seit 28.11.2026): Lernmerkmal, Hook-Art, Block-Aktionen nur in der Blockwelt."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cartoon, learn, viral  # noqa: E402

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = json.load(open(os.path.join(root, "seed/0389-stadt-block-tanzen-verboten.json"), encoding="utf-8"))
b = json.load(open(os.path.join(root, "seed/0390-stadt-block-nicht-nach-oben.json"), encoding="utf-8"))
c = json.load(open(os.path.join(root, "seed/0391-stadt-nachts-kein-licht.json"), encoding="utf-8"))
for s in (a, b, c):
    assert cartoon.validate(s) == [], cartoon.validate(s)
    assert learn.features(s, {})["stadt"] == "In dieser Stadt"
    assert viral.hook_type(s) == "Regel/Countdown" and viral.first_three(s) is True
    blob = json.dumps(s, ensure_ascii=False).lower()
    assert "roblox" not in blob and '"chat"' not in blob and "server" not in blob and "spieler" not in blob   # keine Marken, kein Spiel
other = {**a, "format": None}
assert learn.features(other, {})["stadt"] == "anderes Format"
flat = {**a, "welt": None}
assert any("nur in der Blockwelt" in e for e in cartoon.validate(flat))
assert "stadt" in learn.FEATURE_NAMES
print("stadt ok")
