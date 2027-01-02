"""Blender-Kanäle auf dem PC: Skript-Prüfung, täglicher Lauf gegen einen echten Server, Auffrischen aus dem Repo (ohne Blender, ohne Netz)."""
import copy, glob, io, json, os, re, sys, tempfile, threading, zipfile, shutil
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TMP = tempfile.mkdtemp()
os.environ.update(DATA_DIR=os.path.join(TMP, "data"), AUSGABE=os.path.join(TMP, "videos"))
sys.path[:0] = [ROOT, os.path.join(ROOT, "pc")]
import pc_stimme, server, store, durchblick_inbox as di
from http.server import ThreadingHTTPServer

store.init()
server.PASSWORD = "pw"
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["ZENTRALE"] = f"http://127.0.0.1:{srv.server_address[1]}"
os.environ["DURCHBLICK_SCHLUESSEL"] = di.ensure_key()
import abgeben, bauen, einrichten, pruefen, stimme, untertitel

# 1. Vorbild-Skripte sind sauber, kaputte werden erkannt
SK = {"stadt": sorted(glob.glob(ROOT + "/pc/stadt/skripte/*.json")), "nische": sorted(glob.glob(ROOT + "/pc/vergleich/skripte/*.json")), "technik": sorted(glob.glob(ROOT + "/pc/technik/skripte/*.json")), "durchblick": sorted(glob.glob(ROOT + "/pc/durchblick/skripte/*.json")), "hauptkanal": sorted(glob.glob(ROOT + "/pc/hauptkanal/skripte/*.json")), "aura": sorted(glob.glob(ROOT + "/pc/aura/skripte/*.json"))}
lade = lambda p: json.load(open(p, encoding="utf-8"))
for kanal, fn in pruefen.PRUEFER.items():
    assert SK[kanal], kanal
    for p in SK[kanal]:
        d = lade(p)
        assert d["datei"] == os.path.basename(p)[:-5], p
        assert fn(d)[0] == [] and (kanal in ("technik", "durchblick", "hauptkanal") or fn(d)[1] == []), (p, fn(d))
s, v, w = lade(SK["stadt"][0]), lade(SK["nische"][0]), lade(SK["technik"][0])


def kaputt(d, fn, aendern):
    d = copy.deepcopy(d)
    aendern(d)
    return fn(d)[0]


assert kaputt(s, pruefen.stadt, lambda d: d.update(beschreibung="Mehr auf www.beispiel.de, was meinst du?"))
assert kaputt(s, pruefen.stadt, lambda d: d.update(datei="../boese"))
assert kaputt(s, pruefen.stadt, lambda d: d["szenen"][0].update(ort="mond"))
assert kaputt(s, pruefen.stadt, lambda d: d["szenen"][0]["figuren"][0].update(tut="fliegt"))
assert kaputt(s, pruefen.stadt, lambda d: d["szenen"][0]["figuren"][0].update(wer="niemand"))
assert kaputt(v, pruefen.vergleich, lambda d: d["dinge"].reverse())
assert kaputt(v, pruefen.vergleich, lambda d: d.update(quellen=[]))
# Machine Marrow (24.12.2026): das Modell kommt ganz aus dem Skript, darum prüft pruefen.technik jedes Teil und jede Bewegung
beispiel = lambda art: next(t for z in w["szenen"] for t in z.get("tut") or [] if t["art"] == art)
for name, aendern in {
    "unbekannte Form": lambda d: d["teile"][0].update(form="toaster"),
    "Maß fehlt": lambda d: d["teile"].append({"id": "x1", "form": "rolle", "r": 1}),
    "Teil doppelt": lambda d: d["teile"].append(dict(d["teile"][0])),
    "hängt an einem Teil, das es nicht gibt": lambda d: d["teile"][0].update(an="geist"),
    "unbekannte Bewegung": lambda d: d["szenen"][1].setdefault("tut", []).append({"teil": d["teile"][0]["id"], "art": "explodiert"}),
    "bewegt ein Teil, das es nicht gibt": lambda d: d["szenen"][1].setdefault("tut", []).append({"teil": "geist", "art": "dreht", "tempo": 1}),
    "unbekannter Strom": lambda d: d["szenen"][1].setdefault("stroeme", []).append({"was": "lava", "weg": [[0, 0, 0], [1, 0, 0]]}),
    "Schild zu lang": lambda d: d["szenen"][1].update(schilder=[{"text": "viel zu langer Text für ein Schild", "teil": d["teile"][0]["id"]}]),
    "Kamera auf nichts": lambda d: d["szenen"][1].update(kamera={"auf": "geist", "weit": 5}),
    "eine Quelle": lambda d: d.update(quellen=d["quellen"][:1]),
    "Link im Text": lambda d: d.update(beschreibung="Mehr auf www.beispiel.de"),
    "kein Dateiname von hier": lambda d: d.update(datei="stadt-0001-x"),
    "zu wenig Text": lambda d: d.update(szenen=d["szenen"][:2]),
    "am Anfang bewegt sich nichts": lambda d: [x.update(ab=0.5) for x in d["szenen"][0]["tut"]],
}.items():
    assert kaputt(w, pruefen.technik, aendern), name
assert any("Wendung" in x or "wendung" in x for x in pruefen.technik({**w, "szenen": [{k: v2 for k, v2 in z.items() if k != "wendung"} for z in w["szenen"]]})[1])
print("prüfung ok")

# 2. Stimme und Vorrat: nur mit Schlüssel, leere und falsche Anfragen sauber abgewiesen
gesprochen = []
code, d = stimme.fragen("/api/pc/stimme", json.dumps({"stimme": "english", "kanal": "stadt", "saetze": [{"text": "Hello."}]}).encode())
assert code == 503 and "wartet" in d["fehler"], (code, d)      # ohne ElevenLabs-Schlüssel wartet das Video, die Ersatz-Stimme spricht nie
pc_stimme_sprechen, pc_stimme.sprechen = pc_stimme.sprechen, lambda a, tts, cfg=None: gesprochen.append(a) or {"rate": 22050, "wav": "", "zeiten": []}
assert stimme.fragen("/api/pc/stimme", b'{"saetze": []}')[0] == 200 and gesprochen
pc_stimme.sprechen = pc_stimme_sprechen
assert stimme.fragen("/api/pc/stimme", b'{"saetze": []}')[0] == 400
assert stimme.fragen("/api/pc/stimme", b"kein json")[0] == 400
assert stimme.fragen("/api/pc/stimme", b"x" * (pc_stimme.MAX_KOERPER + 1))[0] in (413,)
code, stand = stimme.fragen("/api/pc/stand", b"{}")
assert code == 200 and {"kugeln", "stadt", "nische", "durchblick"} <= set(stand["kanaele"])
assert os.environ["DURCHBLICK_SCHLUESSEL"] not in json.dumps(stand)
echt = os.environ["DURCHBLICK_SCHLUESSEL"]
os.environ["DURCHBLICK_SCHLUESSEL"] = "falsch"
assert stimme.fragen("/api/pc/stand", b"{}")[0] == 401 and stimme.fragen("/api/pc/stimme", b"{}")[0] == 401
os.environ["DURCHBLICK_SCHLUESSEL"] = echt
# ElevenLabs nur mit Schlüssel, passendem Kanal und Stecker; geht es nicht, wartet das Video, nur bei leerem Guthaben spricht Piper
import elevenlabs, numpy as np
rufe, piper = [], []
el_echt, pi_echt = elevenlabs.speak, pc_stimme._piper
elevenlabs.speak = lambda text, key, vid, rate, speed=1.0, timeout=60, language="de": rufe.append((vid, round(speed, 2), language)) or np.full(rate, 0.3, np.float32)
pc_stimme._piper = lambda a, tts: piper.append(1) or {"piper": True}
frage = {"stimme": "english", "tempo": 0.84, "kanal": "stadt", "saetze": [{"text": "Hello."}, {"text": "Quack!", "hoehe": 1.25}]}
d = pc_stimme.sprechen(frage, None, {"eleven_key": "k"})
assert d["rate"] == 24000 and len(d["zeiten"]) == 2 and abs(d["zeiten"][1][1] - d["zeiten"][1][0] - 0.8) < 0.01 and not piper, d["zeiten"]
assert rufe == [("ftUW8TK9rpI1Npm4pJ3O", 1.12, "en"), ("ftUW8TK9rpI1Npm4pJ3O", 0.9, "en")], rufe
for f, c in ((dict(frage, kanal=""), {"eleven_key": "k"}), (dict(frage, kanal=["x"]), {"eleven_key": "k"}), (frage, {"eleven_key": "k", "stimmen_ziele": ["haupt"], "stimmen_bekannt": ["haupt", "stadt"]})):
    assert pc_stimme.sprechen(f, None, c) == {"piper": True}
def wartet(c):
    try:
        pc_stimme.sprechen(frage, None, c)
    except elevenlabs.Wartet as e:
        return str(e)
assert "Schlüssel" in wartet({}) and len(piper) == 3
assert pc_stimme.sprechen(frage, None, {"eleven_key": "k", "stimmen_ziele": ["haupt"]})["rate"] == 24000   # Stecker von früher, den Kanal gab es da noch nicht
def leer(*a, **k):
    rufe.append(1)
    if len(rufe) == 2: raise elevenlabs.Wartet("ElevenLabs: Guthaben leer")
    return np.full(24000, 0.3, np.float32)
rufe.clear(); elevenlabs.speak = leer
assert pc_stimme.sprechen(frage, None, {"eleven_key": "k"}) == {"piper": True} and len(rufe) == 2 and len(piper) == 4   # Guthaben leer: Piper (01.01.2027)
import stimmen
stimmen.ausfall("")
elevenlabs.speak, pc_stimme._piper = el_echt, pi_echt
print("stimme und stand ok")

# 3. Täglicher Lauf: rendert bis der Vorrat reicht, gibt ab, macht nichts doppelt, überspringt Kaputtes
bauen.SKRIPTE, bauen.STAND = os.path.join(TMP, "skripte"), os.path.join(TMP, "stand.json")
bauen.SICHERUNG = os.path.join(TMP, "sicherung")
# je Kanal ein Skript in einem eigenen Ordner: der Test hängt nicht davon ab, wie viele echte Skripte gerade daliegen
bauen.HIER = os.path.join(TMP, "pc")
for k, ordner in (("stadt", "stadt"), ("nische", "vergleich"), ("technik", "technik"), ("durchblick", "durchblick"), ("hauptkanal", "hauptkanal"), ("aura", "aura")):
    os.makedirs(os.path.join(bauen.HIER, ordner, "skripte"))
    shutil.copy(SK[k][0], os.path.join(bauen.HIER, ordner, "skripte"))
laeufe = []


def rendern(kanal, *extra):
    name = f"kugeln-{int(extra[1]):04d}" if kanal == "kugeln" else os.path.basename(extra[1])[:-5]
    laeufe.append(name)
    if name == "kugeln-0002":
        return False
    with open(os.path.join(bauen.AUSGABE, name + ".mp4"), "wb") as f:
        f.write(b"MP4" + name.encode())
    with open(os.path.join(bauen.AUSGABE, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"kanal": kanal, "datei": name, "titel": "Test " + name, "beschreibung": "Was meinst du?", "tags": ["a"]}, f)
    return True


bauen.rendern = rendern
sys.argv = ["bauen.py", "--hoechstens", "30"]
assert bauen.main() == 0
n = {k: sum(x.startswith(k) for x in laeufe) for k in ("kugeln", "stadt", "nische", "technik", "durchblick", "hauptkanal", "aura")}
stand = stimme.fragen("/api/pc/stand", b"{}")[1]["kanaele"]
assert stand["kugeln"]["vorrat"] == bauen.TAGE * stand["kugeln"]["pro_tag"] == n["kugeln"] - 1, (n, stand["kugeln"])
assert n["stadt"] == n["nische"] == n["technik"] == n["durchblick"] == n["hauptkanal"] == n["aura"] == 1, n
assert len(laeufe) == len(set(laeufe)), "nichts doppelt"
assert not glob.glob(bauen.AUSGABE + "/*.mp4") and len(glob.glob(bauen.AUSGABE + "/abgegeben/*.mp4")) == len(laeufe) - 1
# die Zentrale weiß, was der PC macht: das letzte Video bleibt stehen, der Lauf ist fertig
import base64, melden, pc_status
from PIL import Image
jetzt = pc_status.zeigen()
assert jetzt["zustand"] == "fertig" and not jetzt["live"] and jetzt["titel"].startswith("Test ") and jetzt["datei"] in laeufe, jetzt
bilder = os.path.join(TMP, "probe-bilder")
assert melden.lage(bilder) == (0, 0, "", None), "Ordner fehlt noch"
os.makedirs(bilder)
json.dump({"von": 4, "titel": "Kugeln, live"}, open(os.path.join(bilder, melden.LIVE), "w", encoding="utf-8"))
for i in (1, 2):
    Image.new("RGB", (540, 960), "red").save(os.path.join(bilder, f"{i:04d}.jpg"))
with melden.Melder("kugeln", "kugeln-0099", bilder) as m:
    for _ in range(100):
        if m.zuletzt:
            break
        threading.Event().wait(0.05)
jetzt = pc_status.zeigen()
assert jetzt["live"] and jetzt["prozent"] == 50 and jetzt["titel"] == "Kugeln, live" and jetzt["vorschau"] and jetzt["kanal"] == "kugeln", jetzt
alt, stimme.ZENTRALE = stimme.ZENTRALE, "http://127.0.0.1:9"
assert melden.sage("rendert", "kugeln", "kugeln-0099") is False, "Zentrale aus: kein Fehler, nur keine Anzeige"
stimme.ZENTRALE = alt
vorher = len(laeufe)
assert bauen.main() == 0 and len(laeufe) == vorher, "zweiter Lauf baut nichts, solange der Vorrat reicht"
assert stand["kugeln"]["nummer"] == max(int(x[-4:]) for x in laeufe if x.startswith("kugeln"))
# ein neues Skript der Agenten (stadt-0002) wird beim nächsten Lauf genommen, ein kaputtes nicht
os.makedirs(bauen.SKRIPTE, exist_ok=True)
for name, extra in (("stadt-0002-test", {}), ("stadt-0003-kaputt", {"tags": []})):
    json.dump({**s, "datei": name, **extra}, open(os.path.join(bauen.SKRIPTE, name + ".json"), "w", encoding="utf-8"))
bauen.main()
assert laeufe[vorher:] == ["stadt-0002-test"], laeufe[vorher:]
# stand.json für die Agenten: Vorrat und Gewinner je Kanal, kein Schlüssel
st = json.load(open(bauen.STAND, encoding="utf-8"))
assert set(st) == {"kugeln", "stadt", "nische", "technik", "durchblick", "hauptkanal", "aura"} and set(st["stadt"]) == {"name", "vorrat", "pro_tag", "gewinner", "titel"} and os.environ["DURCHBLICK_SCHLUESSEL"] not in open(bauen.STAND, encoding="utf-8").read()
# Video liegt schon in der Zentrale (Abbruch nach dem Hochladen): gilt als abgegeben
rendern("stadt", "--skript", "stadt-0002-test.json")
assert abgeben.alle(bauen.AUSGABE) == 0
print("täglicher lauf ok")

# 3b. Gewinner (gewinner.py): Kugeln bauen nur noch diese Mühle, Skripte mit „variante_von“ kommen zuerst, ohne Gewinner bleibt die Reihe
assert bauen.naechstes("kugeln", 900) == ("kugeln-0901", ["--seed", "901"])
assert bauen.naechstes("kugeln", 900, (), ["duell"])[1] == ["--seed", "901", "--art", "duell"]
assert {bauen.naechstes("kugeln", n, (), ["duell", "zwei"])[1][3] for n in (900, 901)} == {"duell", "zwei"}
assert bauen.naechstes("kugeln", 900, (), ["stadt-0001-x"])[1] == ["--seed", "901"], "Unbekanntes ändert nichts"
for name, extra in (("stadt-0004-normal", {}), ("stadt-0005-variante", {"variante_von": "stadt-0002-test"})):
    json.dump({**s, "datei": name, **extra}, open(os.path.join(bauen.SKRIPTE, name + ".json"), "w", encoding="utf-8"))
assert bauen.naechstes("stadt", 0)[0] == "stadt-0004-normal" and bauen.naechstes("stadt", 0, (), ["stadt-0002-test"])[0] == "stadt-0005-variante"
assert bauen.naechstes("stadt", 0, ("stadt-0005-variante",), ["stadt-0002-test"])[0] == "stadt-0004-normal", "gibt es keine Variante, geht es normal weiter"
print("gewinner am pc ok")

# 4. Ohne Zentrale: klare Meldung statt Absturz
alt, stimme.ZENTRALE = stimme.ZENTRALE, "http://127.0.0.1:9"
try:
    bauen.main()
    raise AssertionError("hätte aufhören müssen")
except SystemExit as e:
    assert "nicht erreichbar" in str(e)
stimme.ZENTRALE = alt

# 5. Auffrischen: nur die Blender-Teile, nichts außerhalb des Ordners, eigene Rechte und Skripte bleiben
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    for fn in ["server.py", "CLAUDE.md", "../../boese.py", "pc/../../boese.py", "audio.py"]:
        z.writestr("auto-youtube-main/" + fn, "x")
    for p in glob.glob(ROOT + "/pc/**/*", recursive=True):
        if os.path.isfile(p) and "__pycache__" not in p:
            z.write(p, "auto-youtube-main/" + os.path.relpath(p, ROOT))
ziel = os.path.join(TMP, "Videokanaele")
os.makedirs(ziel + "/.claude")
open(ziel + "/.claude/settings.json", "w").write("{}")
einrichten.auspacken(buf.getvalue(), ziel)
da = {os.path.relpath(p, ziel).replace(os.sep, "/") for o, _, fs in os.walk(ziel) for p in (os.path.join(o, f) for f in fs)}
assert {"CLAUDE.md", "start.bat", "audio.py", "pc/bauen.py", ".claude/agents/stadt-autor.md", ".claude/agents/nische-autor.md", ".claude/agents/pruefer.md"} <= da
assert "server.py" not in da and not any("boese" in x for x in da) and not os.path.exists(os.path.join(TMP, "boese.py"))
assert open(ziel + "/.claude/settings.json").read() == "{}"
assert "Videokanäle auf dem PC" in open(ziel + "/CLAUDE.md", encoding="utf-8").read(), "die kurze Anleitung, nicht die vom Repo"
modell = {n: re.search(r"^model: (\w+)$", open(f"{ziel}/.claude/agents/{n}.md", encoding="utf-8").read(), re.M).group(1) for n in ("stadt-autor", "nische-autor", "pruefer")}
assert modell == {"stadt-autor": "sonnet", "nische-autor": "sonnet", "pruefer": "opus"}
bat = open(ROOT + "/pc/start.bat", "rb").read()
assert b"\r\n" in bat and b"SCHLUESSEL" not in bat and b"dangerously" not in bat
json.load(open(ROOT + "/pc/agenten/settings.json", encoding="utf-8"))
print("auffrischen ok")

# 5b. Neue Skripte vom Zweig claude/skripte: nur saubere Namen und lesbares JSON, Vorhandenes bleibt, ohne Netz passiert nichts
def netz(url):
    if url.startswith("https://api.github.com/"):
        assert url.endswith("/git/trees/claude/skripte?recursive=1"), url
        return json.dumps({"tree": [{"path": "pc/stadt/skripte/" + n, "size": g} for n, g in (
            ("stadt-0095-kaputt.json", 500), ("stadt-0099-neu.json", 500), ("stadt-0001-x.json", 0), ("../stadt-0098-boese.json", 500), ("boese.py", 500), ("stadt-0097-gross.json", 900_000),
            ("stadt-0096-liste.json", 20))] + [{"path": "seed/stadt-0094-falsch.json", "size": 500}, {"path": "pc"}]}).encode()
    assert "/refs/heads/claude/skripte/pc/stadt/skripte/" in url, url
    if "kaputt" in url:
        raise OSError("kein Netz")
    return b"[]" if "liste" in url else b'{"titel": "Neu"}'
def ohne_netz(url):
    raise OSError("kein Netz")
assert einrichten.neue_skripte(ziel, ohne_netz) == 0
assert einrichten.neue_skripte(ziel, netz) == 1 and einrichten.neue_skripte(ziel, netz) == 0
da = [f for f in os.listdir(ziel + "/pc/stadt/skripte") if f[6:10] in ("0094", "0095", "0096", "0097", "0098", "0099")]
assert da == ["stadt-0099-neu.json"], da

# 6. Untertitel: Schlüsselwörter erkannt, Sternchen weg, kurze Blöcke, Zeiten lückenlos
w = untertitel.worte(["In this *town*, the *ducks are* the police.", "Me?"], [(0, 3), (3.2, 3.6)])
assert [x[0] for x in w if x[3]] == ["town,", "ducks", "are"] and not any("*" in x[0] for x in w), w
assert abs(w[7][2] - 3) < 1e-6 and w[8][1] == 3.2 and all(a[2] <= b[1] + 1e-6 for a, b in zip(w, w[1:]))
assert all(len(b) <= 3 and len({x[4] for x in b}) == 1 for b in untertitel.bloecke(w))

# 7. Weitermachen nach einem Abbruch: fertige Bilder bleiben nur, wenn Skript und Einstellungen gleich sind
import basis
from argparse import Namespace
sk = os.path.join(TMP, "sk.json")
open(sk, "w").write("{}")
a = Namespace(aus="x", bilder="", breite=1080, fps=30, skript=sk)
ordner = basis.bildordner(a, TMP, "stadt-0009")
open(ordner + "/0001.jpg", "w").write("x")
assert basis.bildordner(a, TMP, "stadt-0009") == ordner and os.path.exists(ordner + "/0001.jpg")
a.bilder = "5"
assert basis.bildordner(a, TMP, "stadt-0009").endswith("-probe") and os.path.exists(ordner + "/0001.jpg")
a.bilder = ""
open(sk, "w").write('{"neu": 1}')
assert basis.bildordner(a, TMP, "stadt-0009") == ordner and not os.path.exists(ordner + "/0001.jpg")

# 8. Lautheit: Messung stimmt mit der Norm (Prüfton 997 Hz bei -20 dB = -20 LUFS), leise und knallige Töne landen bei -14 LUFS ohne Übersteuern
import numpy as np
import lautheit
sr = 44100
t = np.arange(4 * sr) / sr
ton2 = lambda x: np.stack([x, x], 1)
assert abs(lautheit.lufs(ton2(0.1 * np.sin(2 * np.pi * 997 * t)), sr) + 20) < 0.05
schlaege = 0.05 * np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 90 * t) * np.exp(-30 * (t % 0.5))
for x in (0.01 * np.sin(2 * np.pi * 440 * t), schlaege):
    y = lautheit.angleichen(ton2(x), sr)
    assert y.shape == (len(t), 2) and abs(lautheit.lufs(y, sr) + 14) < 0.3 and lautheit.spitze(y).max() <= 10 ** (-2 / 20) + 1e-6, (lautheit.lufs(y, sr), lautheit.spitze(y).max())
assert np.isfinite(lautheit.angleichen(np.zeros((sr, 2)), sr)).all(), "Stille bleibt Stille"
import klang
y = klang.mischen(np.sin(2 * np.pi * 220 * t[:3 * sr]) * 0.3, sr, 4.0, [0, 2.0], 7, "tension", [1.0], 3.0)
assert abs(lautheit.lufs(y, sr) + 14) < 0.3, lautheit.lufs(y, sr)

# Geräusche zum Bild (24.12.2026): kommen aus den Bewegungen im Skript, nie eine Szene lang mehrfach dasselbe
import technik.geraeusche as ger
sz = [{"tut": [{"teil": "a", "art": "faehrt", "nach": [1, 0, 0], "ab": 0.1, "dauer": 0.8}, {"teil": "b", "art": "faehrt", "nach": [1, 0, 0], "ab": 0.15, "dauer": 0.8}]},
      {"tut": [{"teil": "c", "art": "dreht", "tempo": 2.0}, {"teil": "d", "art": "dreht", "tempo": 1.0}], "stroeme": [{"was": "wasser"}, {"was": "wasser"}, {"was": "strom"}]},
      {"tut": [{"teil": f"t{i}", "art": "da", "ab": i * 0.05} for i in range(40)]}, {}]
e = ger.ereignisse(sz, [0.0, 2.0, 4.0, 6.5], [2.0, 4.0, 6.5, 7.0])
arten = [x[0] for x in e]
assert (arten.count("wusch"), arten.count("klack"), arten.count("brummen"), arten.count("wasser")) == (1, 1, 1, 1) and 3 <= arten.count("tick") <= ger.MAX_TICKS, e
assert next(x for x in e if x[0] == "brummen")[1:] == (2.0, 4.0, 2.0) and next(x for x in e if x[0] == "klack")[1] == 0.9, e
g = ger.spur(sz, [0.0, 2.0, 4.0, 6.5], [2.0, 4.0, 6.5, 7.0], 7 * sr, sr, 5)
assert len(g) == 7 * sr and 0.05 < np.abs(g).max() < 0.4 and np.abs(g[int(1.4 * sr):int(1.9 * sr)]).max() == 0 and np.abs(g[int(6.6 * sr):]).max() == 0, "Geräusche nur, wo etwas passiert"
for p in SK["technik"][:3]:
    d = lade(p)
    k = len(d["szenen"])
    assert ger.ereignisse(d["szenen"], [3.0 * i for i in range(k)], [3.0 * i + 3 for i in range(k)]), p
y = klang.mischen(np.sin(2 * np.pi * 220 * t[:3 * sr]) * 0.3, sr, 4.0, [0, 2.0], 7, "tension", [1.0], 3.0, g[:4 * sr])
assert abs(lautheit.lufs(y, sr) + 14) < 0.3 and np.isfinite(y).all(), lautheit.lufs(y, sr)
print("pc ok")
