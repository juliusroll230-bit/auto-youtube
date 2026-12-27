"""Ideen aus der Repo-Suche im Video (seit 12.12.2026, Julius: „füge die Repos zu den Videos hinzu, die was bringen“).

Mundformen nach den Lauten (Idee aus Rhubarb Lip Sync / lipsync-engine), warme Lichtstrahlen und hereinfliegende Gegenstände
in Rundkopf-Videos. Kein fremder Code. Prüft die Mundformen mit node an einem nachgebauten Wort-Plan."""
import json, os, re, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(HERE, "cartoon", "web", "block3d.js"), encoding="utf-8").read()

vis = re.search(r"  const VIS_OF = .*?\n", src).group(0)
fn = re.search(r"  function visemeAt\(t, line\) \{.*?\n  \}\n", src, re.S).group(0)
words = [{"w": "Mama,", "s": 1.0, "e": 1.6, "line": 2}, {"w": "Oh", "s": 1.6, "e": 2.0, "line": 2}, {"w": "fliegt", "s": 2.0, "e": 2.6, "line": 2}]
js = "const PLAN = {words: %s};\n%s%s\nconst r = [0.5, 1.02, 1.12, 1.62, 1.95, 2.01, 3.0].map(t => visemeAt(t, 2)).concat([visemeAt(1.02, 3)]);\nconsole.log(JSON.stringify(r));" % (json.dumps(words), vis, fn)
out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
assert out[0] == "X", out          # vor dem Satz: Ruhe
assert out[1] == "M", out          # „M“ von Mama: Lippen zu
assert out[2] == "A", out          # „a“: weit offen
assert out[3] == "O", out          # „Oh“: rund
assert out[4] == "X", out          # nach dem kurzen Wort wieder zu (zügig gesprochen)
assert out[5] == "F", out          # „f“ von fliegt
assert out[6] == "X", out          # nach dem Satz
assert out[7] == "X", out          # anderer Satz: nichts

assert "function zeichneGesicht(g, F, lid, b)" in src and "visemeAt((sc.start || 0) + t, sc.i)" in src
assert "if (ROUND && world.sunDir && !world.indoor && !night)" in src   # Lichtstrahlen nur draußen am Tag
# Gegenstände als gemalte 3D-Figur statt Sticker (Julius 12.12.: „diese Sticker … wir brauchen da eine Alternative“)
assert "function cutout(ch, size)" in src and "world.cut = c" in src and "world.held = hold" in src
assert "if (ROUND) { /* Rundkopf-Videos: Gegenstände stehen als gemalte 3D-Figur" in src   # kein Sticker über dem Bild
assert "alphaTest: m.alphaTest" in src   # Comic-Zellschattierung behält die Form des Ausschnitts
subprocess.run(["node", "--check", os.path.join(HERE, "cartoon", "web", "block3d.js")], check=True)
print("OK")
