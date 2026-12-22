"""Prüft Skripte vor dem Rendern (ohne Blender): python pruefen.py stadt/skripte/*.json vergleich/skripte/*.json

Fehler halten das Rendern an, Hinweise (·) sind Tipps für besseres Dranbleiben.
"""
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "stadt")]
import figur  # noqa: E402
import formen  # noqa: E402
import orte  # noqa: E402

LINK = re.compile(r"https?:|www\.|@\w|\b[\w-]+\.(com|de|net|org|be|ly|io|tv)\b", re.I)
KAMERAS, BEWEGT = ("nah", "halb", "ganz", "weit", "oben"), ("", "schwebt", "faehrt", "huepft", "steigt", "faellt", "dreht", "wackelt")
WO = ("links", "mitte", "rechts", "ganzlinks", "ganzrechts")
MUSIK = ("light", "warm", "tension")
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")


def _kopf(d, vorne, f):
    if not NAME.match(str(d.get("datei", ""))) or not str(d["datei"]).startswith(vorne + "-"):
        f.append(f"datei muss „{vorne}-0001-kurzer-name“ heißen (klein, nur a-z, 0-9, -)")
    t = str(d.get("titel", ""))
    if not 8 <= len(t) <= 70:
        f.append("titel: 8 bis 70 Zeichen")
    if "–" in t or "—" in t:
        f.append("titel: kein Gedankenstrich")
    if not 20 <= len(str(d.get("beschreibung", ""))) <= 1500:
        f.append("beschreibung: 20 bis 1500 Zeichen")
    if not 4 <= len(d.get("tags") or []) <= 15:
        f.append("tags: 4 bis 15")
    for feld in ("titel", "beschreibung"):
        if LINK.search(str(d.get(feld, ""))):
            f.append(f"{feld}: keine Links, Adressen oder @-Namen")
    if any(LINK.search(str(x)) for x in d.get("tags") or []):
        f.append("tags: keine Links oder @-Namen")


def _farbe(x):
    return x in formen.FARBEN or bool(re.match(r"^#[0-9a-fA-F]{6}$", str(x)))


def teile(liste, ort, f):
    if not isinstance(liste, list) or not 1 <= len(liste) <= 80:
        f.append(f"{ort}: teile braucht 1 bis 80 Einträge")
        return
    for i, t in enumerate(liste):
        g = t.get("groesse", 1)
        if t.get("form") not in formen.FORMEN:
            f.append(f"{ort}, Teil {i + 1}: form muss eine von {', '.join(formen.FORMEN)} sein")
        if not _farbe(t.get("farbe", "grau")):
            f.append(f"{ort}, Teil {i + 1}: Farbe „{t.get('farbe')}“ unbekannt")
        if not (isinstance(g, (int, float)) or (isinstance(g, list) and len(g) == 3)) or not (isinstance(t.get("pos", [0, 0, 0]), list) and len(t.get("pos", [0, 0, 0])) == 3):
            f.append(f"{ort}, Teil {i + 1}: pos und groesse sind Listen mit 3 Zahlen")


def stadt(d):
    """Gibt (Fehler, Hinweise)."""
    f, h = [], []
    _kopf(d, "stadt", f)
    leute, sz = d.get("figuren") or {}, d.get("szenen") or []
    if not 1 <= len(leute) <= 6:
        f.append("figuren: 1 bis 6")
    for n, x in leute.items():
        for feld, ok in (("haare", figur.HAARE), ("hut", figur.HUETE)):
            if x.get(feld) is not None and x[feld] not in ok:
                f.append(f"Figur {n}: {feld} „{x[feld]}“ unbekannt, erlaubt: {', '.join(ok)}")
        for feld in ("jacke", "hose", "haarfarbe", "haut", "schuhe"):
            if x.get(feld) is not None and not _farbe(x[feld]):
                f.append(f"Figur {n}: Farbe „{x[feld]}“ unbekannt")
        if not 0.75 <= float(x.get("stimme", 1)) <= 1.35:
            f.append(f"Figur {n}: stimme 0.75 bis 1.35")
    if not 12 <= len(sz) <= 30:
        f.append(f"szenen: 12 bis 30 (sind {len(sz)})")
    if d.get("musik", "light") not in MUSIK:
        f.append("musik: " + ", ".join(MUSIK))
    woerter = 0
    for i, s in enumerate(sz, 1):
        o, text = f"Szene {i}", str(s.get("text", ""))
        n = len(text.split())
        woerter += n
        if not 1 <= n <= 16:
            f.append(f"{o}: 1 bis 16 Wörter (sind {n})")
        if text.count("*") % 2:
            f.append(f"{o}: *Schlüsselwort* braucht zwei Sternchen")
        if s.get("ort") not in orte.ORTE:
            f.append(f"{o}: ort „{s.get('ort')}“ unbekannt, erlaubt: {', '.join(orte.ORTE)}")
        if s.get("kamera", "halb") not in KAMERAS:
            f.append(f"{o}: kamera: {', '.join(KAMERAS)}")
        if s.get("licht", "tag") not in orte.LICHTER:
            f.append(f"{o}: licht: {', '.join(orte.LICHTER)}")
        if s.get("sagt") and s["sagt"] not in [x.get("wer") for x in s.get("figuren", [])]:
            f.append(f"{o}: „{s['sagt']}“ spricht, ist aber nicht im Bild")
        if not s.get("figuren") and not s.get("dinge"):
            f.append(f"{o}: leeres Bild")
        for x in s.get("figuren", []):
            if x.get("wer") not in leute:
                f.append(f"{o}: Figur „{x.get('wer')}“ fehlt oben unter figuren")
            if x.get("tut", "steht") not in figur.TUT:
                f.append(f"{o}: tut „{x.get('tut')}“ unbekannt, erlaubt: {', '.join(figur.TUT)}")
            if x.get("gefuehl", "froh") not in figur.GEFUEHLE:
                f.append(f"{o}: gefuehl „{x.get('gefuehl')}“ unbekannt, erlaubt: {', '.join(figur.GEFUEHLE)}")
            if not isinstance(x.get("wo", "mitte"), list) and x.get("wo", "mitte") not in WO:
                f.append(f"{o}: wo „{x.get('wo')}“ unbekannt, erlaubt: {', '.join(WO)} oder [x, y]")
            if not isinstance(x.get("blick", "vorne"), (int, float)) and x.get("blick", "vorne") not in figur.BLICKE:
                f.append(f"{o}: blick: {', '.join(figur.BLICKE)} oder Grad")
        for x in s.get("dinge", []):
            if "teile" in x:
                teile(x["teile"], o, f)
            elif x.get("was") not in formen.DINGE:
                f.append(f"{o}: Ding „{x.get('was')}“ unbekannt, erlaubt: {', '.join(sorted(formen.DINGE))} (oder eigene teile)")
            if x.get("bewegt", "") not in BEWEGT:
                f.append(f"{o}: bewegt: {', '.join(BEWEGT[1:])}")
    if f:
        return f, h
    if not 90 <= woerter <= 190:
        h.append(f"{woerter} Wörter, gut sind 110 bis 170 (ca. 35 bis 55 s)")
    if not sz[0]["text"].lower().startswith("in this town"):
        h.append("Der erste Satz soll mit „In this town, …“ anfangen (die Regel)")
    if len(sz[0]["text"].split()) > 12:
        h.append("Erster Satz: höchstens 12 Wörter")
    if (sz[0].get("figuren") or [{}])[0].get("tut", "steht") == "steht":
        h.append("Erste Szene: die Figur soll sofort etwas tun")
    if not any(s.get("wendung") for s in sz):
        h.append("Eine Szene braucht \"wendung\": true (Schlag, Kamera-Stoß), etwa bei 65 bis 75 %")
    if sum(s["text"].count("*") // 2 for s in sz) < 4:
        h.append("Mindestens 4 *Schlüsselwörter* setzen")
    if sz[-1]["text"].rstrip()[-1:] in ".!?":
        h.append("Letzter Satz ohne Schlusspunkt, damit er in den ersten zurückläuft")
    for i in range(len(sz) - 1):
        a, b = sz[i], sz[i + 1]
        if (a["ort"], a.get("kamera"), json.dumps(a.get("figuren"))) == (b["ort"], b.get("kamera"), json.dumps(b.get("figuren"))):
            h.append(f"Szene {i + 1} und {i + 2} sehen gleich aus")
    if len({s["ort"] for s in sz}) < 3:
        h.append("Mindestens 3 verschiedene Orte")
    return f, h


def vergleich(d):
    f, h = [], []
    _kopf(d, "nische", f)
    dinge = d.get("dinge") or []
    if not 6 <= len(dinge) <= 16:
        f.append("dinge: 6 bis 16")
    if len(d.get("quellen") or []) < 2:
        f.append("quellen: mindestens 2 (jede Größe mit zwei Quellen prüfen)")
    if not d.get("haken") or len(d["haken"]) > 34:
        f.append("haken: 1 bis 34 Zeichen, steht im ersten Bild")
    if not 3 <= len(str(d.get("haken_satz", "")).split()) <= 14:
        f.append("haken_satz: 3 bis 14 Wörter, den spricht die Stimme zuerst")
    if d.get("farbwelt", "wiese") not in ("wiese", "sand", "nacht"):
        f.append("farbwelt: wiese, sand oder nacht")
    if d.get("musik", "tension") not in MUSIK:
        f.append("musik: " + ", ".join(MUSIK))
    for i, x in enumerate(dinge, 1):
        if not isinstance(x.get("meter"), (int, float)) or not 1e-10 <= x["meter"] <= 1e13:
            f.append(f"Ding {i}: meter fehlt oder ist unmöglich")
        if not 1 <= len(str(x.get("name", ""))) <= 22:
            f.append(f"Ding {i}: name 1 bis 22 Zeichen")
        if not 1 <= len(str(x.get("groesse_text", ""))) <= 22:
            f.append(f"Ding {i}: groesse_text fehlt oder ist zu lang (so steht die Größe im Bild)")
        if not 1 <= len(str(x.get("satz", "")).split()) <= 14:
            f.append(f"Ding {i}: satz mit 1 bis 14 Wörtern (den spricht die Stimme)")
        if "teile" in x:
            teile(x["teile"], f"Ding {i}", f)
        elif x.get("was") != "mensch" and x.get("was") not in formen.DINGE:
            f.append(f"Ding {i}: was „{x.get('was')}“ unbekannt, sonst eigene teile")
    m = [x.get("meter", 0) for x in dinge]
    if not f and m != sorted(m):
        f.append("dinge müssen von klein nach groß stehen")
    if not f:
        for a, b in zip(dinge, dinge[1:]):
            if b["meter"] / a["meter"] < 1.12:
                h.append(f"{a['name']} und {b['name']} sind fast gleich groß")
    return f, h


def main(pfade):
    schlecht = 0
    for p in pfade:
        with open(p, encoding="utf-8") as x:
            d = json.load(x)
        f, h = (vergleich if str(d.get("datei", "")).startswith("nische") else stadt)(d)
        schlecht += bool(f)
        print(("FEHLER " if f else "ok     ") + os.path.basename(p))
        for x in f:
            print("  -", x)
        for x in h:
            print("  ·", x)
    return 1 if schlecht else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
