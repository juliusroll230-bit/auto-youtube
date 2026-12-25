"""Durchblick auf dem PC (24.12.2026): Skripte, Zeiten, Untertitel, Geräusche und Anschluss an die Zentrale, alles ohne Blender."""
import ast, copy, glob, json, os, re, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TMP = tempfile.mkdtemp()
os.environ["DATA_DIR"] = os.path.join(TMP, "data")
sys.path[:0] = [ROOT, os.path.join(ROOT, "pc"), os.path.join(ROOT, "pc", "durchblick"), os.path.join(ROOT, "tools")]
import store

store.init()
import anfang, bauen, einrichten, pruefen, regeln, takt, toene, vorlagen
import ablauf, durchblick_inbox as di, nachschub, pc_feed, pc_stimme, server, stimmen

HIER = os.path.join(ROOT, "pc", "durchblick")
SK = {os.path.basename(p)[:-5]: json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(HIER + "/skripte/*.json"))}
quelle = lambda n: open(os.path.join(HIER, n), encoding="utf-8").read()

# 1. Jedes Skript ist sauber, mit beiden Anfängen, und kein Thema ist doppelt
assert len(SK) >= 9
for name, d in SK.items():
    f, h = pruefen.PRUEFER["durchblick"](d)
    assert d["datei"] == name and not f, (name, f)
    for a in "ab":
        texte = [s["text"] for s in regeln.ausgebaut(anfang.nehmen(copy.deepcopy(d), a))[0]]
        assert 48 <= sum(len(t.split()) for t in texte) <= 90 and all(t.strip() for t in texte), (name, a)
    assert d["titel"] != d["titel_b"] and max(len(d["titel"]), len(d["titel_b"])) <= 60
    assert anfang.nehmen(copy.deepcopy(d), "b")["schnitte"][0]["text"].replace("*", "") != d["schnitte"][0]["text"].replace("*", "")
assert len({d["titel"] for d in SK.values()} | {d["titel_b"] for d in SK.values()}) == 2 * len(SK)

# 2. Kaputte Skripte lehnt die Prüfung ab, bevor Blender startet
d0 = SK["durchblick-0002-herz-badewannen"]
eigene = next(i for i, s in enumerate(d0["schnitte"]) if s.get("dinge") and not s.get("vorlage"))
mit_vorlage = next(i for i, s in enumerate(d0["schnitte"]) if s.get("vorlage"))


def kaputt(aendern):
    d = copy.deepcopy(d0)
    aendern(d)
    return pruefen.PRUEFER["durchblick"](d)[0]


for was, aendern in {
    "unbekannter Hintergrund": lambda d: d["schnitte"][eigene].update(hintergrund="kariert"),
    "unbekanntes Ding": lambda d: d["schnitte"][eigene]["dinge"][0].update(name="toaster"),
    "unbekannter Effekt": lambda d: d["schnitte"][eigene]["dinge"][0].update(effekt="explodiert"),
    "unbekannte Vorlage": lambda d: d["schnitte"][mit_vorlage].update(vorlage="zauber"),
    "eine Quelle": lambda d: d.update(quellen=d["quellen"][:1]),
    "Link im Text": lambda d: d.update(beschreibung="Mehr auf www.beispiel.de"),
    "zu kurz": lambda d: d.update(schnitte=d["schnitte"][:6]),
    "Satz zu lang": lambda d: d["schnitte"][eigene].update(text="eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf"),
    "falscher Dateiname": lambda d: d.update(datei="stadt-0002-herz"),
    "Tempo zu hoch": lambda d: d.update(tempo=1.6),
}.items():
    assert kaputt(aendern), was
print("skripte ok")

# 3. Die Listen der Prüfung passen zu dem, was der Baukasten wirklich kann
namen = re.search(r"NAMEN = \{f\.__name__: f for f in \((.*?)\)\}", quelle("dinge.py"), re.S).group(1)
assert set(re.findall(r"\w+", namen)) == set(regeln.DINGE), set(re.findall(r"\w+", namen)) ^ set(regeln.DINGE)
szenen = quelle("szenen.py")
for liste, muster in ((regeln.AKTION, r'name == "(\w+)"|name in \(([^)]*)\)'), (regeln.BEWEGUNG, r'bew == "(\w+)"|bew in \(([^)]*)\)'), (regeln.EFFEKT, r'eff == "(\w+)"|eff in \(([^)]*)\)'),
                      (regeln.MUSTER, r'mus == "(\w+)"|mus in \(([^)]*)\)')):
    da = {w for a, b in re.findall(muster, szenen) for w in ([a] if a else re.findall(r"\w+", b))}
    assert set(liste) - da <= {"stehen", "still"}, (muster, set(liste) - da)
fluessig = next(n.value for n in ast.parse(quelle("engine.py")).body if isinstance(n, ast.Assign) and n.targets[0].id == "LIQUID")
assert set(regeln.STOFFE) == ({k.value for k in fluessig.keys} if isinstance(fluessig, ast.Dict) else {k.arg for k in fluessig.keywords})
anleitung = open(os.path.join(ROOT, "pc", "agenten", "durchblick.md"), encoding="utf-8").read()
fehlt = [w for w in (*regeln.HG, *regeln.BLICK, *regeln.DINGE, *vorlagen.ALLE) if not re.search(rf"\b{w}\b", anleitung)]
assert not fehlt, ("steht nicht in der Anleitung", fehlt)
print("baukasten ok")

# 4. Zeiten: ganze Sätze für die Stimme, Schnitt genau dort, wo die Einstellung gesprochen wird
s, lage = takt.saetze(["Dein Herz schlägt", "ohne *Pause*.", "Jeden Tag!"])
assert s == ["Dein Herz schlägt ohne *Pause*.", "Jeden Tag!"] and lage == [[0, 0, 0, 1, 1], [2, 2]]
assert [takt.ziffern(w) for w in ("siebzig", "hunderttausend", "zwei", "Dreißigtausend", "Tausendsassa")][:4] == ["70", "100.000", "zwei", "30.000"]
for name, d in SK.items():
    schnitte = regeln.ausgebaut(anfang.nehmen(copy.deepcopy(d), "a"))[0]
    texte = [x["text"] for x in schnitte]
    plan = takt.planen(texte, takt.geschaetzt(texte), 30)
    ab = plan["ab"]
    assert len(ab) == len(texte) + 1 and ab[0] == 0 and all(b - a >= 10 for a, b in zip(ab, ab[1:])), name
    assert 20 <= plan["dauer"] <= 36, (name, plan["dauer"])
    gesagt = [w for t in texte for w in t.replace("*", "").split()]
    gezeigt = [x for b in plan["bloecke"] for x in b]
    assert len(gesagt) == len(gezeigt) and all(1 <= len(b) <= 3 for b in plan["bloecke"]), name
    assert all(x[1] <= y[1] for x, y in zip(gezeigt, gezeigt[1:])), name
    spur = toene.spur(schnitte, [k / 30 for k in ab])
    assert abs(len(spur) / toene.SR - plan["dauer"]) < 0.6 and 0 < abs(spur).max() <= 1.5, name
stufen = takt.hochzaehlen({"von": 0, "bis": 60, "einheit": " %"}, 100, 160)
assert stufen[0][0] == "0 %" and stufen[-1][0] == "60 %" and stufen[-1][2] == 160 and all(a[2] == b[1] for a, b in zip(stufen, stufen[1:]))
assert takt.hochzaehlen({"text": "3 Tage"}, 10, 50) == [("3 Tage", 12, 50)]
print("zeiten ok")

# 5. Anschluss: PC, Nachschub, Zentrale und Stimme kennen den Kanal, Freigabe bleibt bei Julius
assert bauen.BAUEN["durchblick"] == "durchblick" and nachschub.PC and "pc/durchblick/skripte" in nachschub.PC
assert einrichten.SKRIPT_ORDNER["pc/durchblick/skripte"] == "durchblick-" and server.NACHSCHUB_NAMEN["pc/durchblick/skripte"] == "Durchblick"
assert di.KANAELE["durchblick"]["freigabe"] is True and di.KANAELE["durchblick"]["skripte"] == "pc/durchblick/skripte"
assert pc_feed.KANAELE["durchblick"][1] == "pc/durchblick/skripte"
bauen.AUSGABE, bauen.SKRIPTE = os.path.join(TMP, "videos"), os.path.join(TMP, "skripte")
erstes = bauen.naechstes("durchblick", 1)
assert erstes[0] == sorted(SK)[0] and erstes[1][0] == "--skript"
zweites = bauen.naechstes("durchblick", 1, schon=(SK[sorted(SK)[0]]["titel_b"],))
assert zweites[0] == sorted(SK)[1], "gibt es das Video schon unter einem seiner Titel, kommt das nächste"
assert bauen.naechstes("durchblick", 1, anfang_b=(sorted(SK)[0],))[1][-2:] == ["--anfang", "b"]
kevin = next(v for v in stimmen.VOICES if v[0] == stimmen.PC["durchblick"])
assert kevin[1] == "Kevin" and kevin[2] == "de"

# 6. Alter Stand der grünen Stecker (ohne Durchblick): einmal anstecken, danach gilt, was Julius einstellt
cfg = store.config()
assert cfg["durchblick_stecker"] is True
cfg.pop("durchblick_stecker")
cfg["stimmen_ziele"] = ["haupt", "stadt"]
store.write("config.json", cfg)
store.init()
assert store.config()["stimmen_ziele"] == ["haupt", "stadt", "durchblick"]
store.write("config.json", {**store.config(), "stimmen_ziele": ["haupt"]})
store.init()
assert store.config()["stimmen_ziele"] == ["haupt"], "ausgesteckt bleibt ausgesteckt"
assert "durchblick" in ablauf.PC_BAHNEN and ablauf.PC_BAHNEN["durchblick"][-1] == "Kevin"
print("anschluss ok")
