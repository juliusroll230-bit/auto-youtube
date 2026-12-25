"""Lernsystem der neuen Kanäle (24.12.2026): Art von Titel und erstem Satz, Wahl des zweiten Titels, Reihenfolge der Skripte, „weitergeschaut“."""
import datetime as dt
import json
import os
import sys
import tempfile
import time

os.environ["DATA_DIR"] = tempfile.mkdtemp()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "pc")]
import store

store.init()
import durchblick_inbox as di
import kanal_lernen as kl
import learn

T = "Was passiert, wenn …"
# 1. Arten: deutsch und englisch gleich benannt, Emoji und Sternchen stören nicht
for text, art in (("What Happens If a Washer Loses Its Concrete? 🧺", T), ("Was passiert, wenn du nie schläfst? 😴", T), ("Why is it red?", "Warum …"), ("How big is it?", "Wie …"),
                  ("In this town, nobody may sit", "In dieser Stadt …"), ("Left or right: which mill wins? 🔴", "Wahl"), ("Every squeeze makes two 🔴", "Aussage"), ("", None)):
    assert kl.titel_art(text) == art, (text, kl.titel_art(text))
assert kl.einstieg_art({"szenen": [{"text": "There's *concrete* in your washer. It weighs 25 kilos."}]}) == "Spricht dich an", "nur der erste Satz zählt"
assert kl.einstieg_art({"szenen": [{"text": "It fires *twenty-five* times a second."}]}) == "Zahl"
assert kl.einstieg_art({"haken_satz": "How deep is it?", "dinge": [{"satz": "x"}]}) == "Frage" and kl.einstieg_art({}) is None

# 2. Auswerten: nur innerhalb eines Kanals verglichen, ein großer Kanal färbt nicht auf die Art ab
now = time.time()
V = lambda titel, n, tage, e=None: {"titel": titel, "einstieg": e, "aufrufe": n, "zeit": now - tage * 86400}
gross = [V("What happens inside?", 90_000, 4 + i, "Zahl") for i in range(5)] + [V("Why is it so?", 30_000, 4 + i, "Frage") for i in range(5)]
klein = [V("What happens now?", 300, 4 + i, "Zahl") for i in range(5)] + [V("Every ball counts", 100, 4 + i) for i in range(5)]
w = kl.auswerten({"a": gross, "b": klein, "c": [V("How big?", 5, 5)]}, now)
assert w["titel"][T]["videos"] == 10 and w["titel"][T]["rel"] > 1.3 > 1 > w["titel"]["Warum …"]["rel"], w["titel"]
assert w["titel"]["Aussage"]["rel"] < 1 and "Wie …" not in w["titel"] and set(w["einstieg"]) == {"Zahl", "Frage"}, w
tab = kl.tabelle(w)
assert [t["label"] for t in tab] == ["Titel", "Erster Satz"] and tab[0]["values"][0]["value"] == T and tab[0]["values"][0]["chance"] > 80, tab
assert kl.tabelle({}) == [{"key": "titel", "label": "Titel", "values": []}, {"key": "einstieg", "label": "Erster Satz", "values": []}]

# 3. Zwei Titel: erst jede Art testen, dann die bessere; kaputte oder gleiche Titel ändern nichts
meta = {"titel": "Why does it shake?", "titel_b": "What happens when it shakes?"}
assert kl.titel("technik", "technik-0001-x", meta) == meta["titel"], "ohne Zahlen der erste"
store.write(kl.DATEI, {"titel": {"Warum …": w["titel"]["Warum …"]}})
assert kl.titel("technik", "technik-0001-x", meta) == meta["titel_b"], "die ungetestete Art ist dran"
store.write(kl.DATEI, w)
assert kl.titel("technik", "technik-0001-x", meta) == meta["titel_b"], "die bessere Art"
assert kl.titel("technik", "technik-0001-x", {**meta, "titel": meta["titel_b"], "titel_b": meta["titel"]}) == meta["titel_b"], "egal, welcher zuerst steht"
for b in ("", None, "kurz", "Why is it so loud?", 7):
    assert kl.titel("technik", "technik-0001-x", {**meta, "titel_b": b}) == meta["titel"], b
assert kl.titel("reich", "reich-0001-x", meta) == meta["titel"], "lange Videos bleiben, wie sie sind"
store.write(kl.DATEI, ["kaputt"])
assert kl.titel("technik", "technik-0001-x", meta) == meta["titel"], "ein Fehler hält nie einen Upload auf"
store.write(kl.DATEI, w)

# 4. Hochladen: der gewählte Titel geht zu YouTube und steht danach auch in der Zentrale
oben = []
di.store_file("technik-0001-x", "json", json.dumps({"datei": "technik-0001-x", "kanal": "technik", **meta}).encode())
di.store_file("technik-0001-x", "mp4", b"x")
di.mark("technik-0001-x", "geplant", kanal="technik", zeit=now - 5)
assert di.upload_due(lambda k, spec, p: oben.append(spec["title"]) or "vid", now, lambda k: True) == ["technik-0001-x"]
assert oben == [meta["titel_b"]] and di.meta_of("technik-0001-x")["titel"] == meta["titel_b"] and di.meta_of("technik-0001-x")["titel_b"] == meta["titel"], oben

# 5. Reihenfolge: gute Art zuerst, jedes vierte Mal das älteste, zu wenig Videos ändern nichts
sk = [{"datei": "a", "titel": "Why is it so?"}, {"datei": "b", "titel": "Every ball counts"}, {"datei": "c", "titel": "What happens inside?"}]
name = lambda liste: [s["datei"] for s in liste]
assert name(kl.sortieren("technik", sk))[0] == "c", kl.sortieren("technik", sk)
for i in range(2, 4):
    di.mark(f"technik-000{i}-y", "hochgeladen", kanal="technik", video_id=str(i), hochgeladen=now)
assert name(kl.sortieren("technik", sk)) == ["a", "b", "c"], "drei sind online, das vierte testet"
assert name(kl.sortieren("nische", sk))[0] == "c" and name(kl.sortieren("reich", sk)) == ["a", "b", "c"]
wenig = {"titel": {T: {**w["titel"][T], "videos": kl.AB - 1}}}
store.write(kl.DATEI, wenig)
assert name(kl.sortieren("nische", sk)) == ["a", "b", "c"]
reihe = kl.reihe("technik", {"technik-0001-washing-machine"})
assert "technik-0002-engine" in reihe and "technik-0001-washing-machine" not in reihe and di.stand()["technik"]["reihe"] and di.stand()["kugeln"]["reihe"] == []

# 6. Der PC baut in dieser Reihenfolge, Gewinner bleiben vorn, eine alte Zentrale ohne „reihe“ geht weiter
import bauen
bauen.SKRIPTE, bauen.AUSGABE = tempfile.mkdtemp(), tempfile.mkdtemp()
n = lambda **k: bauen.naechstes("technik", 0, **k)[0]
assert n() == "technik-0001-washing-machine" and n(reihe=["technik-0003-dishwasher", "technik-0002-engine"]) == "technik-0003-dishwasher"
assert n(reihe=["technik-0003-dishwasher"], kaputt=["technik-0003-dishwasher"]) == "technik-0001-washing-machine"

# 7. rechnen(): aus den echten Uploads, mit dem ersten Satz aus dem Skript
for i, (titel, zahl) in enumerate([("What happens inside?", 9000), ("Why is it so?", 1000), ("What happens now?", 8000)]):
    nm = "technik-0002-engine" if i == 0 else f"technik-01{i}0-z"
    di.store_file(nm, "json", json.dumps({"datei": nm, "kanal": "technik", "titel": titel}).encode())
    di.mark(nm, "hochgeladen", kanal="technik", video_id=nm, hochgeladen=now - 4 * 86400, aufrufe=zahl)
r = kl.rechnen(now)
assert r["titel"][T]["videos"] == 2 and r["titel"][T]["rel"] > r["titel"]["Warum …"]["rel"] and sum(s["videos"] for s in r["einstieg"].values()) == 1, r
assert kl.werte() == json.loads(json.dumps(r)) and di.overview()["lernen"][0]["values"][0]["value"] == T

# 8. „weitergeschaut“ zählt beim Hauptkanal mit: gleiche Aufrufe, aber mehr bleiben dran
jetzt = dt.datetime(2026, 12, 24, 12)
P = lambda weiter, k: {"views": 1000, "posted_at": (jetzt - dt.timedelta(days=4, hours=k)).isoformat(), "weiter_pct": weiter, "features": {"hook": "gut" if weiter and weiter > 60 else "schwach"}}
fs = learn.feature_scores([P(80, i) for i in range(4)] + [P(50, i) for i in range(4, 8)], jetzt)["hook"]
assert fs["gut"]["rel"] > 1.05 > 0.95 > fs["schwach"]["rel"], fs
gleich = learn.feature_scores([P(None, i) for i in range(4)] + [P(50, 5)], jetzt)["hook"]
assert abs(gleich["schwach"]["rel"] - 1) < 1e-6, "zu wenig Zahlen: niemand wird bestraft"
assert learn.video_score(1000, 72) == 1000 and learn.video_score(1000, 72, None, 9) == 1400 and learn.video_score(1000, 72, None, 0.1) == 700
# 10. Zwei Erzähler auf einem Kanal: Wie viel angesehen wird, zählt zur Hälfte mit. Ohne Test gibt es die Zeile nicht
import stimmen
S_ = lambda wer, gesehen, i, n=1000: {"titel": "Das Haus", "stimme": wer, "aufrufe": n, "gesehen": gesehen, "zeit": now - (4 + i / 10) * 86400}
w = kl.auswerten({"schief": [S_("Finn", 90, i) for i in range(4)] + [S_("Julian", 70, i) for i in range(4)]}, now)
assert w["stimme"]["Finn"]["rel"] > 1.05 > .95 > w["stimme"]["Julian"]["rel"] and [z["key"] for z in kl.tabelle(w)] == ["titel", "einstieg", "stimme"], w["stimme"]
assert not kl.auswerten({"schief": [S_(None, 90, 1), S_(None, 80, 2)]}, now)["stimme"]
stimmen.PC_TEST = {"schief": ["julian", "finn"], "reich": ["finn"]}
assert kl.erzaehler("reich") is None and kl.erzaehler("schief") == "julian"
for nm, kan, wer in (("schief-0901-a", "schief", "julian"), ("schief-0902-b", "schief", None), ("kindheit-0901-c", "kindheit", "finn")):
    di.store_file(nm, "json", json.dumps({"datei": nm, "kanal": kan, "titel": nm, **({"erzaehler": wer} if wer else {})}).encode())
open(os.path.join(di.inbox_dir(), "kaputt.json"), "w").write("{")
assert kl.erzaehler("schief") == "finn", "Julian hat schon eins, das wartet noch; andere Kanäle und kaputte Dateien zählen nicht"
os.remove(os.path.join(di.inbox_dir(), "kaputt.json"))
# 9. Jedes fertige Skript hat einen zweiten Titel anderer Art, sonst lernt der Kanal nichts
import glob
for p in sum((glob.glob(os.path.join(ROOT, g, "*.json")) for g in ("pc/technik/skripte", "pc/stadt/skripte", "pc/vergleich/skripte", "ps1/skripte")), []):
    d = json.load(open(p, encoding="utf-8"))
    if os.path.basename(p).split("-")[0] in ("reich", "rich", "kindheit"):
        continue
    assert d.get("titel_b") and kl.titel_art(d["titel_b"]) != kl.titel_art(d["titel"]), (p, d["titel"], d.get("titel_b"))
import pruefen
def kopf(**k):
    f = []
    pruefen._kopf({"datei": "technik-0001-x", "titel": "Why does it shake?", "beschreibung": "x", "tags": [], **k}, "technik", f)
    return [x for x in f if "titel" in x]
assert kopf() == [] and kopf(titel_b="What happens when it shakes?") == []
for b in ("kurz", 5, "Why does it shake?", "What happens – and why?", "What happens on example.com?"):
    assert kopf(titel_b=b), b
print("kanal_lernen ok")
