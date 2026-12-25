"""Schnitt für Kundenvideos: Anlauf und Pausen weg, alle 2 bis 3 Sekunden ein neues Bild, Bild und Ton bleiben zusammen.

    DATA_DIR=/tmp/x python tests/kundenschnitt_test.py       (SCHAU=<Ordner> behält die fertigen Videos)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["DATA_DIR"] = tmp

import clips  # noqa: E402
import kunden  # noqa: E402
import kundenschnitt as ks  # noqa: E402
import store  # noqa: E402
import videocheck  # noqa: E402

store.init()


def sprich(*teile):
    """[(Sekunde, "Satz."), …] zu Wörtern mit Zeiten, 0,3 s je Wort."""
    out = []
    for t, satz in teile:
        for w in satz.split():
            out.append({"w": w, "s": round(t, 2), "e": round(t + 0.26, 2)})
            t += 0.3
    return out


def text(woerter):
    return " ".join(w["w"] for w in woerter)


# 1. Begrüßung, Vorstellung und Ankündigung fallen weg, der eigentliche Satz bleibt
s = ks.ohne_anlauf(clips.sentences(sprich((0, "Hallo Leute, willkommen zurück."), (3, "Ich bin Sabine von Friseur Müller."),
                                          (6, "Heute zeige ich euch, warum Haare im Winter brechen."), (10, "Es liegt nicht am Shampoo."))))
assert [x["text"] for x in s] == ["Warum Haare im Winter brechen.", "Es liegt nicht am Shampoo."], [x["text"] for x in s]
assert s[0]["s"] == 7.2, s[0]
s = ks.ohne_anlauf(clips.sentences(sprich((0, "Hallo zusammen, mein Name ist Tom und in diesem Video erkläre ich dir, wie der Lack glänzt."))))
assert s[0]["text"] == "Wie der Lack glänzt.", s[0]["text"]
s = ks.ohne_anlauf(clips.sentences(sprich((0, "Hallo zusammen, ich bin der Max und heute erzähle ich euch mal was aus der Backstube. Vor drei Jahren kam ein Kunde nicht mehr."))))
assert s[0]["text"] == "Vor drei Jahren kam ein Kunde nicht mehr.", "ein Rest ohne Inhalt fällt mit weg: " + s[0]["text"]
s = ks.ohne_anlauf(clips.sentences(sprich((0, "Er bekam einen Gratis-Kaffee. Er kam nie wieder."))))
assert len(s) == 2, "guter Anfang bleibt ganz"
s = ks.ohne_anlauf(clips.sentences(sprich((0, "Hallo Leute."))))
assert len(s) == 1, "es bleibt immer etwas übrig"

# 2. Pausen und Ähms fallen weg, kurze Atempausen bleiben
w = sprich((1, "Der Lack war stumpf."), (5, "Ähm, wir haben ihn poliert."), (6.9, "Jetzt glänzt er."))
st = ks.stuecke(w)
assert len(st) == 2, st
assert text(x for p in st for x in p["worte"]) == "Der Lack war stumpf. wir haben ihn poliert. Jetzt glänzt er."
assert st[0]["s"] < 1 and st[0]["e"] < 2.5 and 5.2 < st[1]["s"] < 5.35, st

# 3. Kein Bild steht länger als 3 Sekunden, der Zoom wechselt jedes Mal und ist am Ende am größten
lang = sprich((0, "Sie hat drei Friseure ausprobiert und jedes Mal war nach zwei Wochen alles wieder kaputt und niemand "
                  "konnte ihr sagen warum das so ist und was sie dagegen tun kann. Der Föhn war zu heiß."))
ab = ks.ablauf(clips.sentences(lang))
assert all(1.0 <= t["e"] - t["s"] <= 3.0 for t in ab), [(t["s"], t["e"]) for t in ab]
assert all(a["zoom"] != b["zoom"] for a, b in zip(ab, ab[1:])), [t["zoom"] for t in ab]
assert max(ab, key=lambda t: t["zoom"]) is ab[-1]
assert text(x for t in ab for x in t["worte"]) == text(lang)

# 3b. Zwei Themen in einer Aufnahme: nie zusammen in ein Kurzvideo, und die Überleitung fliegt raus
zwei = clips.sentences(sprich(
    (0, "Vor drei Jahren kam ein Kunde plötzlich nicht mehr."), (4, "Es lag nicht am Preis."), (7, "Wir haben ihn auf dem Markt gefragt."),
    (11, "Der Teig hatte zu wenig Zeit."), (14, "So, und jetzt noch was anderes."), (17, "Warum hat gutes Brot so große Löcher?"),
    (21, "Viele glauben, das ist Luft."), (24, "Das stimmt aber nicht."), (27, "Es ist Gas von der Hefe.")))
wahl = [[x["text"] for x in g] for g in ks.stellen(zwei, 45, 3)]
assert len(wahl) == 2, wahl
assert sorted(g[0] for g in wahl) == ["Vor drei Jahren kam ein Kunde plötzlich nicht mehr.", "Warum hat gutes Brot so große Löcher?"], wahl
assert not any("was anderes" in s for g in wahl for s in g), wahl
assert len(ks.stellen(zwei, 45, 1)) == 1, "nie mehr Kurzvideos als eingestellt"
kurz = clips.sentences(sprich((0, "Vor drei Jahren kam ein Kunde plötzlich nicht mehr."), (4, "Es lag nicht am Preis."), (7, "So, und jetzt noch was anderes."), (10, "Kommt vorbei.")))
assert len(ks.stellen(kurz, 45, 3)) == 1, "ein Rest von einer Sekunde ist kein eigenes Kurzvideo"

# 3c. Der Text im Bild bricht nicht mitten in der Aussage ab
assert ks.haken_text("Vor drei Jahren kam ein Stammkunde plötzlich nicht mehr zu uns.") == "Vor drei Jahren kam ein Stammkunde plötzlich nicht mehr zu uns"
assert ks.haken_text("Warum kam er nie wieder?") == "Warum kam er nie wieder?"
assert ks.haken_text("Und dann haben wir den ganzen Laden an einem einzigen Wochenende komplett umgebaut und neu gestrichen.").endswith(" …")

# 4. Schwacher Anfang: der stärkste Satz rückt nach vorn (ohne doppelt vorzukommen), aber nie die Auflösung
schwach = clips.sentences(sprich((0, "Also wir standen da so im Laden und haben geredet."), (4, "Warum kam er nie wieder?"),
                                 (7, "Der Preis war es nicht."), (10, "Er hat nur einmal dran genippt."), (13, "Der Kaffee war kalt.")))
ab = ks.ablauf(schwach)
assert text(ab[0]["worte"]) == "Warum kam er nie wieder?" and ab[0]["vorgezogen"], ab[0]
assert text(ab[1]["worte"]).startswith("Also wir standen"), ab[1]
assert text(x for t in ab for x in t["worte"]).endswith("geredet. Der Preis war es nicht. Er hat nur einmal dran genippt. Der Kaffee war kalt.")
stark = clips.sentences(sprich((0, "Warum kam er nie wieder?"), (3, "Der Preis war es nicht."), (6, "Er hat nur genippt."), (9, "Der Kaffee war kalt.")))
assert not ks.ablauf(stark)[0]["vorgezogen"], "starker Anfang bleibt vorn"
verrat = clips.sentences(sprich((0, "Wir standen da so im Laden."), (4, "Und dann haben wir geredet."), (8, "Das Geheimnis war der kalte Kaffee!")))
assert not ks.ablauf(verrat)[0]["vorgezogen"], "die Auflösung wird nicht verraten"

# 5. Untertitel sitzen auf der neuen Zeit
z = ks.zeiten(ks.ablauf(schwach))
assert z[0]["s"] < 0.2 and all(a["s"] <= b["s"] and a["e"] <= b["s"] + 0.02 for a, b in zip(z, z[1:])), z
assert z[-1]["e"] < sum(x["e"] - x["s"] for x in schwach) + 1

# 6. Korrigierte Untertitel behalten ihre Zeiten
alt = [{"w": x, "s": i, "e": i + 0.8} for i, x in enumerate("Der Kaffe war kalt".split())]
n = ks.worte_neu(alt, "Der Kaffee war kalt.")
assert [(x["w"], x["s"]) for x in n] == [("Der", 0), ("Kaffee", 1), ("war", 2), ("kalt.", 3)], n
n = ks.worte_neu(alt, "Der Espresso Macchiato war\nkalt")
assert [x["w"] for x in n] == ["Der", "Espresso", "Macchiato", "war", "kalt"] and n[1]["s"] == 1 and 1 < n[2]["s"] < 2 and n[3]["s"] == 2, n
n = ks.worte_neu(alt, "Der war wirklich kalt")
assert [x["w"] for x in n] == ["Der", "war", "wirklich", "kalt"] and all(a["s"] < b["s"] for a, b in zip(n, n[1:])), n
assert ks.worte_neu(alt, "  ") == []

# 7. Spannungs-Check: ehrlich, nur was sich messen lässt
c = ks.pruefung("Warum kam er nie wieder?", ks.ablauf(schwach), schwach)
assert [x["ok"] for x in c] == [True, True, True, True] and len({x["name"] for x in c}) == 4, c
assert ks.pruefung("Vor drei Jahren kam ein Stammkunde plötzlich nicht mehr zu uns", [], [])[1]["ok"], "auch ohne Fragezeichen will man wissen, warum"
c = ks.pruefung("Unser Laden", [{"s": 0, "e": 9, "worte": []}], [])
assert c[1]["ok"] is False and c[2]["ok"] is False, c


# --- Echte Videos --------------------------------------------------------------------------------

def film(pfad, sekunden, groesse="1280x720", blitze=(), ton=True):
    """Testbild mit Bewegung. Bei jedem Blitz wird das ganze Bild kurz weiß, dazu ein Piepser: so lässt sich messen, ob Bild und Ton passen."""
    an = "+".join(f"between(t,{b:.3f},{b + 0.12:.3f})" for b in blitze) or "0"
    args = ["-f", "lavfi", "-i", f"testsrc2=s={groesse}:r=30:d={sekunden}"]
    if ton:
        args += ["-f", "lavfi", "-i", f"aevalsrc='0.02*sin(2*PI*180*t)+0.6*sin(2*PI*1000*t)*({an})':s=48000:d={sekunden}"]
    clips._ffmpeg(args + ["-vf", f"eq=brightness=-0.35,drawbox=c=white:t=fill:enable='{an}'", "-pix_fmt", "yuv420p", "-c:v", "libx264",
                          "-preset", "ultrafast", "-c:a", "aac", "-shortest", pfad])


def blitze_messen(pfad):
    """(Zeiten im Bild, Zeiten im Ton) der Blitze."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", pfad, "-vf", "crop=200:200:440:1500,scale=8:8,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    hell = np.frombuffer(raw, np.uint8).reshape(-1, 64).mean(1) > 200
    bild = [i / 30 for i in range(len(hell)) if hell[i] and not (i and hell[i - 1])]
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", pfad, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout, np.int16) / 32768
    e = np.sqrt(np.convolve(a ** 2, np.ones(80) / 80, "same")) > 0.15
    i = np.flatnonzero(e & ~np.concatenate([[False], e[:-1]]))
    ton, letzter = [], -9
    for x in i / 16000:
        if x - letzter > 0.3:
            ton.append(x)
        letzter = x
    return bild, ton


rede = sprich((0.5, "Hallo Leute, willkommen zurück."), (3, "Also wir standen da so im Laden und haben geredet."), (8, "Warum kam er nie wieder?"),
              (12, "Der Preis war es nicht."), (15, "Er hat nur einmal dran genippt."), (19, "Der Kaffee war kalt."))
clips.TRANSCRIBE = lambda path, sprache, modell, melde: {"language": "de", "words": rede}
k = kunden.neu("Café Müller", aufruf="Jetzt Tisch reservieren")
kunden.aendern(k["id"], {"laenge": 30, "clips": 1})
k = kunden.kunde(k["id"])
ordner = store.path(kunden.ORDNER, k["id"])
quelle = os.path.join(tmp, "quer.mp4")
film(quelle, 22, blitze=(8.6, 12.3, 15.9, 19.6))
gemeldet = []
fertig = ks.schneiden(quelle, ordner, k, {"id": "v1", "notiz": ""}, gemeldet.append)
assert len(fertig) == 1 and gemeldet, (fertig, gemeldet)
f = fertig[0]
assert f["titel"] == "Warum kam er nie wieder?" and f["haken"] == "Warum kam er nie wieder?", f
assert "willkommen" not in f["worte"] and f["worte"].endswith("Der Kaffee war kalt."), f["worte"]
assert f["bis"] - f["von"] > 12 and f["sekunden"] < f["bis"] - f["von"], "Pausen sind raus"
for feld in ("datei", "bild", "plan", "roh"):
    assert os.path.getsize(os.path.join(ordner, f[feld])) > 200, feld
r = videocheck.check(os.path.join(ordner, f["datei"]))
assert r["size"] == "1080x1920" and r["status"] != "fehler" and abs(r["seconds"] - f["sekunden"]) < 0.15, (r, f["sekunden"])
assert -15.5 < r["lufs"] < -12.5, r
bild, ton = blitze_messen(os.path.join(ordner, f["datei"]))
assert len(bild) == len(ton) == 4, (bild, ton)
assert all(abs(b - t) < 0.06 for b, t in zip(bild, ton)), list(zip(bild, ton))
print("Bild und Ton zusammen, Abweichung höchstens", round(max(abs(b - t) for b, t in zip(bild, ton)) * 1000), "ms")

# Text im Bild und Untertitel ändern: geht ohne Original, gleiche Länge, nur der Text ist anders
os.remove(quelle)


def bildpunkte(pfad, t, bereich):
    x, y, b, h = bereich
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", pfad, "-frames:v", "1", "-vf", f"crop={b}:{h}:{x}:{y}", "-f", "rawvideo",
                                         "-pix_fmt", "gray", "-"], capture_output=True).stdout, np.uint8).astype(int)


oben = (140, 200, 800, 300)
vorher = bildpunkte(os.path.join(ordner, f["datei"]), 0.5, oben)
n = ks.neu_bauen(ordner, {**f, "haken": "Kalt?", "worte": f["worte"].replace("kalt.", "eiskalt.")}, k)
assert n["datei"] != f["datei"] and "eiskalt." in n["worte"] and n["haken"] == "Kalt?" and abs(n["sekunden"] - f["sekunden"]) < 0.05, n
nachher = bildpunkte(os.path.join(ordner, n["datei"]), 0.5, oben)
assert abs(vorher - nachher).mean() > 8, "neuer Text ist im Bild"
assert videocheck.check(os.path.join(ordner, n["datei"]))["status"] != "fehler"
assert "eiskalt." in json.dumps(json.load(open(os.path.join(ordner, n["plan"]), encoding="utf-8"))), "der Plan merkt sich die Korrektur"

# Hochkant ohne Ton und ohne Sprache: trotzdem Bewegung, Musik statt Stille, die Notiz wird zum Text im Bild
stumm = os.path.join(tmp, "stumm.mp4")
film(stumm, 14, groesse="720x1280", ton=False)
clips.TRANSCRIBE = lambda *a: (_ for _ in ()).throw(AssertionError("ohne Ton gibt es nichts zu verstehen"))
f = ks.schneiden(stumm, ordner, k, {"id": "v2", "notiz": "Aus alt mach neu: der Eichentisch"}, gemeldet.append)[0]
r = videocheck.check(os.path.join(ordner, f["datei"]))
assert r["size"] == "1080x1920" and r["status"] != "fehler" and r["lufs"] and r["lufs"] > -20, r
assert f["haken"] == "Aus alt mach neu: der Eichentisch" and f["worte"] == "", f

# iPhones filmen in HDR: das muss zu normalen Farben werden, sonst sieht es überall grau aus
hdr = os.path.join(tmp, "hdr.mp4")
clips._ffmpeg(["-f", "lavfi", "-i", "testsrc2=s=720x1280:r=30:d=8", "-f", "lavfi", "-i", "sine=300:d=8", "-pix_fmt", "yuv420p10le", "-c:v", "libx264", "-preset", "ultrafast",
               "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc", "-c:a", "aac", hdr])
assert ks.ist_hdr(hdr) and not ks.ist_hdr(stumm)
clips.TRANSCRIBE = lambda *a: {"language": "de", "words": []}
f = ks.schneiden(hdr, ordner, k, {"id": "v4", "notiz": ""}, gemeldet.append)[0]
aus = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", os.path.join(ordner, f["datei"])], capture_output=True).stdout)["streams"][0]
assert aus["pix_fmt"] == "yuv420p" and aus.get("color_transfer") == "bt709", aus
assert f["titel"] == "Café Müller", f

# Nochmal schneiden nimmt andere Stellen und schreibt den Text nicht ein zweites Mal mit
viel = sprich(*[(i * 6 + 0.5, f"Warum war Kunde Nummer {i} so sauer auf uns alle hier im Laden?") for i in range(20)])
rufe = []
clips.TRANSCRIBE = lambda *a: rufe.append(1) or {"language": "de", "words": viel}
quelle = os.path.join(ordner, "v3.mp4")
film(quelle, 122, groesse="320x568")
kunden.aendern(k["id"], {"laenge": 20, "clips": 2})
k = kunden.kunde(k["id"])
a = ks.schneiden(quelle, ordner, k, {"id": "v3", "notiz": ""}, gemeldet.append)
b = ks.schneiden(quelle, ordner, k, {"id": "v3", "notiz": "", "genutzt": [(x["von"], x["bis"]) for x in a]}, gemeldet.append)
assert len(a) == len(b) == 2 and len(rufe) == 1, (len(a), len(b), rufe)
alle = sorted((x["von"], x["bis"]) for x in a + b)
assert all(x[1] <= y[0] for x, y in zip(alle, alle[1:])), alle
assert len({x["datei"] for x in a + b}) == 4
try:
    ks.schneiden(quelle, ordner, k, {"id": "v3", "notiz": "", "genutzt": [(0, 122)]}, gemeldet.append)
    raise SystemExit("keine Stelle mehr frei, das muss gesagt werden")
except ValueError as e:
    assert "Stelle" in str(e), e

if os.environ.get("SCHAU"):
    shutil.copytree(ordner, os.environ["SCHAU"], dirs_exist_ok=True)
shutil.rmtree(tmp)
print("kundenschnitt_test ok")
