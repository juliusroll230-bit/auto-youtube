"""Weiche Gesichter der Rundkopf-Figuren (seit 27.12.2026): kein Sprung von Bild zu Bild, gleiches Bild bei jedem Rendern."""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cartoon

JS = """
const S = require(process.argv[1]), M = Object.keys(S.GESICHT), aus = {mienen: M, sprung: [], kaputt: [], ungleich: 0, ziel: [], laut: {}, pose: []};
const flach = g => Object.values(g).flat();
for (const a of M) for (const z of M) {
  const f = t => t < .5 ? a : z, A = flach(S.gesicht(0, f)), Z = flach(S.gesicht(2, f)), weg = A.map((v, i) => Math.abs(v - Z[i]));
  if (JSON.stringify(Z) !== JSON.stringify(flach(S.gesicht(9, () => z)))) aus.ziel.push(a + z);
  let vor = A;
  for (let i = 0; i < 30; i++) {
    const g = flach(S.gesicht(i / 30, f));
    if (!g.every(Number.isFinite)) aus.kaputt.push(a + z);
    if (JSON.stringify(g) !== JSON.stringify(flach(S.gesicht(i / 30, f)))) aus.ungleich++;
    if (g.some((v, k) => Math.abs(v - vor[k]) > weg[k] * .45 + 1e-6)) aus.sprung.push(a + '>' + z);
    vor = g;
  }
}
for (const v of 'MCFEOAX') { const g = S.gesicht(1, () => 'freude', () => v); aus.laut[v] = g.l - g.u; }
const p = S.pose([{t: 0, akt: 'steht'}], 1, 1), q = S.haltung(p, 'traurig', 1), r = S.pose([{t: 0, akt: 'rennt'}], 1, 1);
aus.pose = [q.head[0] > p.head[0], S.haltung(p, 'neutral', 1) === p, S.haltung(r, 'traurig', 1) === r];
aus.lid = [0, .25, .5, .75, 1].map(S.lid);
console.log(JSON.stringify(aus));
"""
r = subprocess.run(["node", "-e", JS, os.path.join(HERE, "cartoon", "web", "spiel.js")], capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-600:]
o = json.loads(r.stdout)
assert cartoon.MOODS <= set(o["mienen"]), cartoon.MOODS - set(o["mienen"])   # jedes Gefühl aus den Skripten hat ein Gesicht
assert not o["sprung"], o["sprung"][:5]      # ein Bild schafft höchstens knapp die Hälfte des Wegs
assert not o["kaputt"] and not o["ungleich"] and not o["ziel"], o
assert o["laut"]["M"] < 1 < o["laut"]["C"] < o["laut"]["A"], o["laut"]   # M schließt die Lippen, A ist weit offen
assert o["pose"] == [True, True, True], o["pose"]
assert o["lid"][0] > 0 and o["lid"][2] == 1 and o["lid"][4] == 0, o["lid"]
# Jede Geste nennt eine Miene, die es gibt
src = open(os.path.join(HERE, "cartoon", "web", "spiel.js"), encoding="utf-8").read()
assert set(re.findall(r"miene(?:: | = )'(\w+)'", src)) <= set(o["mienen"])
print("gesicht_test ok")
