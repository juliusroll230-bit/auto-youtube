"""PS1-Look (Schiefstadt): Skripte, Schnitt, Untertitel-Zeiten, Ton und ein paar echte Bilder hoch und quer (braucht Chromium, keine Stimme)."""
import glob, json, os, sys, tempfile
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image
import linkfrei
from ps1 import film, pruefen, stimme, ton

# 1. Alle Skripte: gültig, Dateiname passt, Texte ohne Links und Gedankenstriche, jede Regel nur einmal
pfade = sorted(glob.glob(ROOT + "/ps1/skripte/*.json"))
alle = [film.lade(p) for p in pfade]
assert len(alle) >= 10 and film.main(["check", *pfade]) == 0
for p, d in zip(pfade, alle):
    text = " ".join([d["titel"], d["beschreibung"], d["frage"], *d["tags"]])
    assert linkfrei.clean(text) == text and "@" not in text and "—" not in text and "–" not in text, p
    assert len(d["titel"]) <= 60 and "ausgedachte Geschichte" in d["beschreibung"] and "synthetisch" in d["beschreibung"], p
assert len({d["titel"] for d in alle}) == len(alle)
erste = [d["szenen"][0]["text"] for d in alle if d.get("szenen")]
assert len(set(erste)) == len(erste) and all(t.lower().startswith("in dieser stadt") for t in erste)

# 2. Die Prüfung findet Fehler, bevor gerendert wird
d = next(x for x in alle if x.get("szenen"))


def mit(aendern):
    x = json.loads(json.dumps(d))
    aendern(x)
    return pruefen.pruefe(x)[0]


assert pruefen.pruefe(d) == ([], pruefen.pruefe(d)[1])
for was, aendern in {"ort": lambda x: x["szenen"][0].update(ort="mond"), "gedankenstrich": lambda x: x["szenen"][1].update(text="Na ja – so ist das."),
                     "zu lang": lambda x: x["szenen"][1].update(text="wort " * 19), "wer spricht": lambda x: x["szenen"][0].update(sagt="niemand"),
                     "zu kurz": lambda x: x.update(szenen=x["szenen"][:5]), "ding": lambda x: x["szenen"][0].update(dinge=[{"was": "raumschiffchen"}])}.items():
    assert mit(aendern), was
try:
    film.baue({**d, "szenen": d["szenen"][:3]}, tempfile.mkdtemp())
    raise AssertionError("kaputtes Skript darf nicht gerendert werden")
except ValueError as e:
    assert "szenen" in str(e)

# 3. Schnitt: lückenlos, keine Einstellung zu lang, Schnitte auf Wortanfängen
zeilen, dauer = film._schaetze(d)
plan = film.plane(d, zeilen, dauer, [0.5] * (int(dauer * 30) + 2))
s = plan["schnitt"]
assert s[0]["a"] == 0 and abs(s[-1]["e"] - round(dauer, 3)) < .01 and all(abs(a["e"] - b["a"]) < 1e-6 for a, b in zip(s, s[1:]))
assert max(x["e"] - x["a"] for x in s) < 5 and all(a["kamera"] != b["kamera"] for a, b in zip(s, s[1:]) if a["i"] == b["i"])
assert [w for _, ww in stimme.saetze("Das ist *mein Haus*, ja. Und *du*?") for w in ww] == [("Das", False), ("ist", False), ("mein", True), ("Haus,", True), ("ja.", False), ("Und", False), ("du?", True)]

# 4. Stimme und Ton mit einem künstlichen Sprecher: Zeiten steigen, Länge passt, Lautheit wie auf YouTube
sag = lambda text, wer, aussehen: (.4 * np.sin(np.arange(int(24000 * .06 * len(text))) * .06).astype(np.float32), 24000)
x, zeilen, dauer = stimme.sprich(d, sag)
w = [q for z in zeilen for q in z["worte"]]
assert len(zeilen) == len(d["szenen"]) and all(a[2] <= b[1] + .002 for a, b in zip(w, w[1:])) and abs(len(x) / stimme.SR - dauer) < .001
assert not any("*" in q[0] for q in w) and sum(q[3] for q in w) >= 4
plan = film.plane(d, zeilen, dauer, stimme.laut(x, dauer))
import lautheit
y = ton.mische(x, dauer, plan["szenen"], d.get("musik", "light"), 2)
assert y.shape == (round(dauer * 44100), 2) or abs(len(y) - dauer * 44100) < 50, y.shape
assert abs(lautheit.lufs(y, 44100) + 14) < .6 and np.abs(y).max() < 1, lautheit.lufs(y, 44100)
assert np.array_equal(y, ton.mische(x, dauer, plan["szenen"], d.get("musik", "light"), 2)), "dasselbe Skript klingt immer gleich"

# 5. Echte Bilder: Hochformat 270x480 und Querformat 640x360, nicht leer, zweimal gleich
with tempfile.TemporaryDirectory() as tmp:
    nr = [0, int(dauer * 15), int(dauer * 29)]
    for ziel, groesse, soll in (("hoch", None, (270, 480)), ("nochmal", None, (270, 480)), ("quer", film.QUER, film.QUER)):
        os.makedirs(f"{tmp}/{ziel}")
        film.zeichne(plan, nr, f"{tmp}/{ziel}", groesse=groesse)
        for i in range(3):
            b = Image.open(f"{tmp}/{ziel}/{i:05d}.png").convert("RGB")
            assert b.size == soll and np.asarray(b).std() > 20, (ziel, i, b.size)
    assert all(open(f"{tmp}/hoch/{i:05d}.png", "rb").read() == open(f"{tmp}/nochmal/{i:05d}.png", "rb").read() for i in range(3))

# 6. Lange Videos: gültig ohne Hinweise, lang genug für 8 Minuten, deutsch und englisch Szene für Szene gleich gebaut, keine Adresse im Text
import serverbau
lang = {os.path.basename(p)[:-5]: film.lade(p) for p in sorted(glob.glob(ROOT + "/ps1/lang/*.json"))}
assert len(lang) >= 2
for n, d in lang.items():
    assert pruefen.pruefe(d) == ([], []), (n, pruefen.pruefe(d))
    assert n == d["datei"] and sum(len(s["text"].split()) for s in d["szenen"]) >= 1300 and len(d["quellen"]) >= 4, n
    text = " ".join([d["titel"], d["beschreibung"], d["frage"], *d["tags"], *(s["text"] for s in d["szenen"])])
    assert linkfrei.clean(text) == text and not any(z in text for z in ("@", "http", "\u2014", "\u2013")) and "synthe" in d["beschreibung"] and len(d["titel"]) <= 100, n
    kapitel = film.kapitel([{**s, "a": i * 4} for i, s in enumerate(d["szenen"])], d["sprache"])
    assert kapitel[0][0] == 0 and len(kapitel) >= 6 and all(b[0] - a[0] >= 10 for a, b in zip(kapitel, kapitel[1:])), "YouTube zeigt Kapitel erst ab 10 Sekunden Länge"
de, en = lang["reich-0001-adidas-gegen-puma"], lang["rich-0001-adidas-vs-puma"]
assert len(de["szenen"]) == len(en["szenen"]) and [s["ort"] for s in de["szenen"]] == [s["ort"] for s in en["szenen"]] and de["sprache"] == "de" and en["sprache"] == "en"

# ElevenLabs: jede Sprache hat eigene Nebenstimmen, die Hauptstimme spricht nie eine Nebenrolle
import elevenlabs, stimmen
echt, elevenlabs.speak = elevenlabs.speak, lambda text, key, voice, sr, **k: gesagt.append((voice, k["language"])) or np.zeros(sr // 10, np.float32)
for kanal, sprache in (("reich", "de"), ("rich", "en"), ("schief", "de")):
    gesagt, sag = [], stimme.eleven("test", kanal, sprache)
    for wer, aussehen in (("erzaehler", {}), ("a", {}), ("b", {"haare": "dutt", "rock": True})):
        sag("Hallo.", wer, aussehen)
    von = {v["voice_id"]: v for v in stimmen.VOICES} if isinstance(stimmen.VOICES[0], dict) else {stimmen.by_id(v[0])["voice_id"]: stimmen.by_id(v[0]) for v in stimmen.VOICES}
    assert len({v for v, _ in gesagt}) == 3 and all(l == sprache and von[v]["lang"] == sprache for v, l in gesagt), (kanal, gesagt)
gesagt, sag = [], stimme.eleven("test", "schief", "de", "finn")       # Stimmen-Test: der andere Erzähler spricht, und auch er ist nie eine Nebenrolle
sag("Hallo.", "ich", {}), sag("Hallo.", "a", {}), sag("Hallo.", "b", {"rock": True})
assert gesagt[0][0] == stimmen.by_id("finn")["voice_id"] and len({v for v, _ in gesagt}) == 3, gesagt
elevenlabs.speak = echt

# Kapitel-Banner und Schild auf der Karte liegen nie übereinander: mit Banner rutscht das Schild darunter
with tempfile.TemporaryDirectory() as tmp:
    sz = {"text": "Hier.", "ort": "platz", "karte": {"blick": [10.6, 50, 8], "orte": [{"name": "Nordpunkt", "pos": [8.6, 52.2], "ab": 0}]}}
    bilder = []
    for i, zusatz in enumerate(({}, {"kapitel": "Ein langes Kapitel"})):
        x = {**de, "szenen": [{**sz, **zusatz}]}
        z, dauer = film._schaetze(x)
        plan = film.plane(x, z, max(dauer, 3), [0.0] * 120)
        film.zeichne(plan, [45], tmp, groesse=film.QUER)
        bilder.append(np.asarray(Image.open(f"{tmp}/00000.png").convert("RGB")).astype(int))
    dunkel = lambda b, von, bis: int((np.abs(b[von:bis, 60:580] - (0x2b, 0x20, 0x40)).sum(2) < 12).sum())      # Farbe der Schilder
    assert dunkel(bilder[0], 0, 62) > 200, "ohne Banner steht das Schild ganz oben"
    assert dunkel(bilder[1], 0, 62) < 60 and dunkel(bilder[1], 62, 110) > 200, (dunkel(bilder[1], 0, 62), dunkel(bilder[1], 62, 110))
# Markenzeichen: in jedem Skript sitzt die Katze mit dem blauen Eimer, nie am Anfang oder Ende, nie in ernsten Szenen

for p in sorted(glob.glob(os.path.join(ROOT, "ps1", "skripte", "*.json")) + glob.glob(os.path.join(ROOT, "ps1", "lang", "*.json"))):
    d = film.lade(p)
    if d.get("fest"):
        assert serverbau.katzenfrage(d) == ""
        continue
    wo = film.verstecke_katze(d, [dict(s) for s in d["szenen"]])
    assert wo and 0 not in wo and len(d["szenen"]) - 1 not in wo and not any(film._ernst(d["szenen"][i]["text"], d.get("sprache")) for i in wo), (p, wo)
    assert ("cat" if d.get("sprache") == "en" else "Katze") in serverbau.katzenfrage(d) and serverbau.katzenfrage({**d, "katze": False}) == ""

# Shorts aus den langen Geschichten (Julius 23.12.2026): Szenen der Geschichte, eigener Haken, Hochformat, Erzähler statt „ich“
for p in sorted(glob.glob(os.path.join(ROOT, "ps1", "lang", "*.json"))):
    d = film.lade(p)
    fertig = film.kurz(d)
    assert 3 <= len(fertig) <= 6, p
    for k in fertig:
        assert not film.ist_lang(k) and k["ausschnitt"] == d["datei"] and pruefen.pruefe(k) == ([], []), (k["datei"], pruefen.pruefe(k)[0])
        assert not any(s.get("kapitel") or s.get("musik") or "szene" in s for s in k["szenen"])
        assert "http" not in k["beschreibung"] and k["szenen"][-1]["text"][-1] == ":", "läuft in den Anfang zurück"
    gleich = [s["text"] for k in fertig for s in k["szenen"]]
    alt = {s["text"] for s in d["szenen"]}
    assert sum(q in alt for q in gleich) > .6 * len(gleich), "die meisten Sätze sind schon gesprochen und kosten nichts mehr"
q = {**d, "shorts": [{**d["shorts"][0], "szenen": [0, 999]}]}
assert "die es nicht gibt" in pruefen.pruefe(q)[0][0]
q = {**d, "shorts": [{**d["shorts"][0], "szenen": list(range(8, 40))}]}
assert any("szenen: 8 bis 22" in x for x in pruefen.pruefe(q)[0])
wer = []
kurz = film.kurz(d)[0]
stimme.sprich(kurz, lambda text, w, aus: (wer.append(w), (np.ones(2400, np.float32) * .3, 24000))[1])
assert set(wer) == {"erzaehler"} | {s["sagt"] for s in kurz["szenen"] if s.get("sagt")}, set(wer)
print("ps1_test ok")
