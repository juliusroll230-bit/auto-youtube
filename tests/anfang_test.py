"""Zwei Anfänge je Skript (24.12.2026, pc/anfang.py): vom Skript über die Wahl der Zentrale bis zum fertigen Video. Kein Blender, kein Rendern, kein Netz."""
import glob
import json
import os
import sys
import tempfile
import time

os.environ["DATA_DIR"] = tempfile.mkdtemp()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "pc")]
import store  # noqa: E402

store.init()
import durchblick_inbox as di  # noqa: E402
import dranbleiben  # noqa: E402
import kanal_lernen as kl  # noqa: E402
from pc import anfang  # noqa: E402

# 1. Alle drei Arten Skript: Szenen (Stadt, Technik, Schiefstadt), Sätze (Schloss), Dinge mit Haken (Vergleich)
SZENEN = {"szenen": [{"text": "In this town, *ducks* rule.", "ort": "see"}, {"text": "They quack."}], "anfang_b": {"satz": "You met a *duck*."}}
SAETZE = {"haken": "Alt oder neu?", "saetze": ["Your key never touches it.", "Inside sit pins."], "anfang_b": {"satz": "How does it know?", "haken": "Wie geht das?"}}
DINGE = {"haken": "How small?", "haken_satz": "How small are you?", "dinge": [{"satz": "This is a ball."}, {"satz": "This is you."}], "anfang_b": {"satz": "You are tiny.", "haken": "You are tiny."}}
for sk, erster in ((SZENEN, "You met a duck."), (SAETZE, "How does it know?"), (DINGE, "You are tiny.")):
    vorher = json.dumps(sk)
    b = anfang.nehmen(sk, "b")
    assert anfang.saetze(b)[0] == erster and anfang.saetze(b)[1:] == anfang.saetze(sk)[1:] and b["anfang"] == "b", b
    assert anfang.nehmen(sk, "a") is sk and json.dumps(sk) == vorher, "das Skript selbst bleibt, wie es ist"
    assert b.get("haken") == sk["anfang_b"].get("haken") and not anfang.fehler(sk)
assert anfang.nehmen(SZENEN, "b")["szenen"][0]["ort"] == "see", "das Bild der ersten Szene bleibt"
assert anfang.nehmen({"szenen": [{"text": "x"}]}, "b") == {"szenen": [{"text": "x"}]} and anfang.saetze({}) == []
for kaputt in (5, {}, {"satz": ""}, {"satz": "In this town, ducks *rule*."}, {"satz": "wort " * 15}, {"satz": "Ganz anders hier.", "haken": "eins"}, {"satz": "Ganz anders hier.", "haken": "x " * 30}):
    assert anfang.fehler({**SZENEN, "anfang_b": kaputt}), kaputt
import pruefen  # noqa: E402
f = []
pruefen._kopf({"datei": "stadt-0001-x", "titel": "In this town, ducks rule", "beschreibung": "x", "tags": [], "szenen": SZENEN["szenen"], "anfang_b": {"satz": ""}}, "stadt", f)
assert any("anfang_b" in x for x in f), f

# 2. Jedes Skript mit zwei Titeln hat auch zwei Anfänge, und die sind verschiedener Art (sonst gibt es nichts zu lernen)
n = 0
for p in sum((glob.glob(os.path.join(ROOT, g, "*.json")) for g in ("pc/technik/skripte", "pc/stadt/skripte", "pc/vergleich/skripte", "ps1/skripte")), []):
    d = json.load(open(p, encoding="utf-8"))
    if not d.get("titel_b") or d.get("fest"):
        continue
    assert not anfang.fehler(d) and d.get("anfang_b"), (p, anfang.fehler(d))
    assert kl.einstieg_art(d) != kl.einstieg_art(anfang.nehmen(d, "b")) and kl.einstieg_art(d), (p, kl.einstieg_art(d))
    n += 1
assert n >= 27, n

# 3. Die Zentrale wählt: erst jede Art, dann die bessere, zwischendurch wird weiter getestet. Fehler halten nichts auf
now = time.time()
V = lambda art, i, aufrufe, halt=None: {"titel": "Every ball counts", "einstieg": art, "aufrufe": aufrufe, "halt": halt, "zeit": now - (4 + i / 10) * 86400}  # noqa: E731
frage = {"haken_satz": "How big is it?", "dinge": [], "anfang_b": {"satz": "You are tiny."}}
assert kl.einstieg_art(frage) == "Frage" and kl.einstieg_art(anfang.nehmen(frage, "b")) == "Spricht dich an"
assert kl.anfang(frage, 0, {}) in ("a", "b") and kl.anfang({"haken_satz": "How big is it?"}, 0, {}) == "a"
w = kl.auswerten({"nische": [V("Frage", i, 1000) for i in range(6)]}, now)
assert kl.anfang(frage, 1, w) == "b", "die ungetestete Art ist dran"
w = kl.auswerten({"nische": [V("Frage", i, 300) for i in range(8)] + [V("Spricht dich an", i, 3000) for i in range(8)]}, now)
assert [kl.anfang(frage, i, w) for i in range(40)].count("b") >= 36, "klar besser: fast immer"
knapp = kl.auswerten({"nische": [V("Frage", i, 1000) for i in range(6)] + [V("Spricht dich an", i, 1050 + 90 * (i % 3)) for i in range(6)]}, now)
assert 4 <= [kl.anfang(frage, i, knapp) for i in range(40)].count("a") <= 30, "knappes Rennen: beide laufen weiter"
assert kl.anfang({**frage, "anfang_b": {"satz": "How small is it?"}}, 1, w) == "a", "gleiche Art: kein Test"
assert kl.anfang(frage, 1, {"einstieg": 7}) == "a" and kl.anfang({"szenen": 5, "anfang_b": {"satz": "x"}}, 1, w) == "a", "ein Fehler hält kein Video auf"

# 4. Gleich viele Aufrufe, aber nach 3 Sekunden sind mehr noch da: das zählt für den ersten Satz, nicht für den Titel
w = kl.auswerten({"nische": [V("Frage", i, 1000, 60) for i in range(6)] + [V("Spricht dich an", i, 1000, 80) for i in range(6)]}, now)
assert w["einstieg"]["Spricht dich an"]["rel"] > 1.1 > 0.95 > w["einstieg"]["Frage"]["rel"], w["einstieg"]
assert abs(w["titel"]["Aussage"]["rel"] - 1) < 0.01

# 5. PC: die Zentrale nennt die Skripte für den zweiten Anfang, bauen.py gibt es an Blender weiter, eine alte Zentrale geht weiter
import bauen  # noqa: E402
bauen.SKRIPTE, bauen.AUSGABE = tempfile.mkdtemp(), tempfile.mkdtemp()
name, args = bauen.naechstes("nische", 0, anfang_b=["nische-0001-tallest-things"])
assert name == "nische-0001-tallest-things" and args[-2:] == ["--anfang", "b"], args
assert "--anfang" not in bauen.naechstes("nische", 0)[1] and "--anfang" not in bauen.naechstes("kugeln", 3, anfang_b=["x"])[1]
store.write(kl.DATEI, kl.auswerten({"nische": [V("Frage", i, 300) for i in range(6)]}, now))
st = di.stand()
assert "nische-0001-tallest-things" in st["nische"]["anfang_b"] and st["kugeln"]["anfang_b"] == [], st["nische"]

# 6. Vom PC kommt mit, welcher Anfang es war und wann jeder Satz anfängt: damit findet dranbleiben.py die Stelle
di.pruefen = lambda p, lang=False: ""
meta = {"datei": "nische-0001-tallest-things", "kanal": "nische", "titel": "How small are you?", "beschreibung": "x", "tags": [], "anfang": "b", "dauer": 20.0, "saetze": [[0, "You are about to feel very small."], [3, "This is a golf ball."]]}
g = "grenze"
teil = lambda n, typ, inhalt: f'--{g}\r\nContent-Disposition: form-data; name="{n}"; filename="{n}"\r\nContent-Type: {typ}\r\n\r\n'.encode() + inhalt + b"\r\n"  # noqa: E731
body = teil("daten", "application/json", json.dumps(meta).encode()) + teil("video", "video/mp4", b"MP4") + f"--{g}--\r\n".encode()
code, antwort = di.receive("Bearer " + di.ensure_key(), f"multipart/form-data; boundary={g}", body)
assert code == 201, antwort
assert dranbleiben.plan({"name": meta["datei"]}, {}) == (20.0, [(0.0, "You are about to feel very small."), (0.15, "This is a golf ball.")])
del meta["saetze"], meta["dauer"]
di.store_file("nische-0009-alt", "json", json.dumps({**meta, "datei": "nische-0009-alt"}).encode())
assert dranbleiben.plan({"name": "nische-0009-alt"}, {}) == (None, []), "ohne Zeiten und ohne Skript: keine Sätze, kein Fehler"

# 7. Schiefstadt baut der Server: der gewählte Anfang wird gesprochen, Anfang und Satz-Zeiten liegen beim Video
import serverbau as sb  # noqa: E402
from ps1 import film  # noqa: E402
sb.DIR = tempfile.mkdtemp()
sk = {"datei": "schief-0001-test", "titel": "Hier zählt jeder 🎈", "beschreibung": "Und du?", "tags": ["a"], "frage": "Und du?", "szenen": [{"text": "In dieser Stadt zählt *jeder*."}, {"text": "Laut."}],
      "anfang_b": {"satz": "Zähl hier bloß *deine* Schritte."}}
json.dump(sk, open(os.path.join(sb.DIR, sk["datei"] + ".json"), "w", encoding="utf-8"))
gesprochen = []


def attrappe(s, ordner, tts=None, cfg=None):
    os.makedirs(ordner, exist_ok=True)
    p = os.path.join(ordner, s["datei"] + ".mp4")
    open(p, "wb").write(b"MP4")
    gesprochen.append(anfang.saetze(s))
    json.dump({"dauer": 12.5, "saetze": [[0, gesprochen[-1][0]], [4.2, "Laut."]]}, open(p[:-4] + ".json", "w", encoding="utf-8"))
    return p


film.baue = attrappe
store.write(kl.DATEI, kl.auswerten({"schief": [V("Regel der Stadt", i, 300) for i in range(6)]}, now))
assert sb.baue(*sb.naechstes(), None, {})["ok"]
m = di.meta_of("schief-0001-test")
assert gesprochen == [["Zähl hier bloß deine Schritte.", "Laut."]] and (m["anfang"], m["dauer"], m["saetze"][1]) == ("b", 12.5, [4.2, "Laut."]), m

# 8. docs/pc.json zählt nur öffentliche Aufrufe und kennt den gebauten Anfang nicht: bei zwei Arten schweigt es über den ersten Satz
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import pc_feed  # noqa: E402
with tempfile.TemporaryDirectory() as ordner:
    ein = {"titel": "Ein Titel 🎈", "haken_satz": "How small is it?", "dinge": [{"satz": "Tiny."}]}
    for name, zweiter in (("a", None), ("b", "How big is it?"), ("c", "You will feel small.")):
        json.dump({**ein, "titel": f"Titel {name}", **({"anfang_b": {"satz": zweiter}} if zweiter else {})}, open(os.path.join(ordner, name + ".json"), "w", encoding="utf-8"))
    pc_feed.ROOT = ordner
    assert {v["name"]: v["einstieg"] for v in pc_feed.skripte("").values()} == {"a": "Frage", "b": "Frage", "c": None}
print("anfang ok")
