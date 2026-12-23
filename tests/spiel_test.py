"""Schauspiel der Rundkopf-Figuren (seit 23.12.2026, Julius: bessere Animation auf dem Hauptkanal, gleicher Look).

Prüft mit node: jede Aktion liefert zu jeder Zeit gültige Werte, gleiche Zeit = gleiches Bild, Arme und Beine reißen nie ab.
Und in cartoon.py: die Bewegung passt zum Satz."""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cartoon

WEB = os.path.join(HERE, "cartoon", "web")
JS = """
const S = require(process.argv[1]), aus = {akt: Object.keys(S.AKT), kaputt: [], ungleich: [], lang: 0, sprung: []};
const zahl = v => Array.isArray(v) ? v.every(zahl) : typeof v !== 'number' || Number.isFinite(v);
for (const a of aus.akt) {
  const plan = S.ablauf(a, 4, 1, null, null);
  let vor = null;
  for (let i = 0; i <= 120; i++) {
    const t = i / 30, p = S.pose(plan, t, 1.3, 0), q = S.pose(plan, t, 1.3, 0);
    if (!Object.values(p).every(zahl)) aus.kaputt.push(a + '@' + t);
    if (JSON.stringify(p) !== JSON.stringify(q)) aus.ungleich.push(a);
    for (const [s, z, pol, L] of [[[-.6, 3.8, 0], p.hL, p.eL, S.ARM], [S.SCHULTER, p.hR, p.eR, S.ARM]]) {
      const r = S.glied(s, z, pol, L), knick = Math.hypot(...r.knick.map((v, k) => v - s[k])), rest = Math.hypot(...r.ende.map((v, k) => v - r.knick[k]));
      aus.lang = Math.max(aus.lang, Math.abs(knick - L[0]), Math.abs(rest - L[1]));
    }
    if (vor) for (const h of ['hL', 'hR']) if (Math.max(...p[h].map((v, k) => Math.abs(v - vor[h][k]))) > (a === 'schlaegt' || a === 'wirft' ? 1.25 : .95)) aus.sprung.push(a + '@' + t.toFixed(2));
    vor = p;
  }
}
console.log(JSON.stringify(aus));
"""
r = subprocess.run(["node", "-e", JS, os.path.join(WEB, "spiel.js")], capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-600:]
o = json.loads(r.stdout)
assert not o["kaputt"], o["kaputt"][:5]
assert not o["ungleich"], o["ungleich"]          # gleiches Bild bei jedem Rendern
assert o["lang"] < 1e-6, o["lang"]                # Ober- und Unterarm behalten ihre Länge
assert not o["sprung"], o["sprung"][:8]           # keine Hand springt von einem Bild zum nächsten (Schlag und Wurf dürfen schneller sein)
assert len(o["akt"]) >= 25, len(o["akt"])

# Jede Aktion, die cartoon.py vergibt oder ein Skript nennen darf, kennt das Schauspiel auch
assert {a for a, _ in cartoon.TATEN} <= set(o["akt"]), {a for a, _ in cartoon.TATEN} - set(o["akt"])

FIG = {"typ": "figur", "aktion": "steht"}
for satz, soll in [("Du *trinkst* jeden Morgen Kaffee.", "trinkt"), ("Er schläft im Bus ein.", "schlaeft"), ("Sie zählte die Schritte.", "zaehlt"),
                   ("Er trinkt nie Wasser.", None), ("Niemand schläft hier.", None), ("Das Haus ist rot.", None)]:
    assert cartoon.tat(satz, FIG) == soll, (satz, cartoon.tat(satz, FIG))
assert cartoon.tat("Er trinkt Tee.", {"typ": "figur", "aktion": "rennt"}) is None   # das Skript geht vor
assert cartoon.tat("Er trinkt Tee.", {"typ": "vergleich"}) is None

html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
assert html.index("spiel.js") < html.index("block3d.js")   # wird vor der 3D-Welt geladen
for f in ("spiel.js", "block3d.js", "main.js"):
    subprocess.run(["node", "--check", os.path.join(WEB, f)], check=True)
print("spiel_test ok")
