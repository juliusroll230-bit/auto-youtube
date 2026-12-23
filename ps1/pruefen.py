"""Wortschatz und Prüfung der Schiefstadt-Skripte (PS1-Look). Aufbau und Regeln stehen in ps1/skript.md.

Fehler halten das Rendern an, Hinweise (·) sind Tipps für besseres Dranbleiben.
"""
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
PC = os.path.join(os.path.dirname(HIER), "pc")
if PC not in sys.path:
    sys.path.append(PC)
import figur  # noqa: E402
import formen  # noqa: E402
import pruefen as pc_pruefen  # noqa: E402

VORNE = "schief"
ORTE = ("strasse", "platz", "park", "wiese", "strand", "dach", "wolken", "zimmer", "kueche", "schule", "laden", "amt")
INNEN = ORTE[7:]
LICHT = ("tag", "morgen", "abend", "nacht", "regen")
KAMERA = ("nah", "halb", "ganz", "weit", "oben", "unten", "schraeg")
BEWEGT = ("", "schwebt", "faehrt", "fliegt", "huepft", "steigt", "faellt", "dreht", "wackelt", "zittert", "waechst", "schrumpft", "kreist",
          "kommt", "geht_weg", "kippt", "platzt", "oeffnet")
TUT = figur.TUT + ("staunt", "nickt", "zieht", "hebt", "schleppt", "niest", "springt", "schwebt", "zappelt", "kniet", "dreht", "haelt", "redet")
FORM = ("strasse", "reihe", "kreis", "haufen", "himmel")
EFFEKT = ("grau", "kopfueber", "blitz", "wackeln", "traum", "staub", "konfetti", "regen", "schnee")
FARBEN = ("warm", "mint", "beere", "sand", "himmel")
MUSIK = ("light", "warm", "tension")
KLANG = ("glocke", "klingel", "bellen", "dumpf", "klopf", "wind", "pfiff_hoch", "pfiff_runter", "blop", "puff", "niesen", "muenze", "donner", "tuer",
         "vogel", "trommel", "zauber", "knarz")
AN = ("ruecken", "kopf", "arm", "hand", "hand_l")
FIGURFELDER = ("jacke", "hose", "schuhe", "haut", "haarfarbe", "muster", "hutfarbe")


def _dinge():
    """Alle Namen, die es als Ding gibt: pc/formen.py und die eigenen aus ps1/web/welt.js."""
    with open(os.path.join(HIER, "web", "welt.js"), encoding="utf-8") as f:
        t = f.read()
    mehr = re.findall(r"^ (\w+):\[", t[t.index("const MEHR="):t.index("function tuer(")], re.M)
    eigen = re.findall(r"(\w+):\(?c?\)?=>", t[t.index("const EIGEN="):t.index("function ding(")])
    return tuple(sorted(set(formen.DINGE) | set(mehr) | set(eigen)))


DINGE = _dinge()


def _trage(x, o, f):
    for t in x if isinstance(x, list) else [x]:
        q = {"was": t} if isinstance(t, str) else t
        if "teile" in q:
            pc_pruefen.teile(q["teile"], o, f)
        elif q.get("was") not in DINGE:
            f.append(f"{o}: traegt „{q.get('was')}“ unbekannt")
        if q.get("wo", "ruecken") not in AN:
            f.append(f"{o}: traegt.wo: {', '.join(AN)}")


def pruefe(d):
    """Gibt (Fehler, Hinweise)."""
    f, h = [], []
    pc_pruefen._kopf(d, VORNE, f)
    leute, sz = d.get("figuren") or {}, d.get("szenen") or []
    if "ich" not in leute:
        f.append("figuren: die Hauptfigur heißt „ich“")
    if not 1 <= len(leute) <= 7:
        f.append("figuren: 1 bis 7")
    for n, x in leute.items():
        for feld, ok in (("haare", figur.HAARE), ("hut", figur.HUETE), ("groesse", ("kind", "klein", "mittel", "gross"))):
            if x.get(feld) is not None and x[feld] not in ok:
                f.append(f"Figur {n}: {feld} „{x[feld]}“ unbekannt, erlaubt: {', '.join(ok)}")
        for feld in FIGURFELDER:
            if x.get(feld) is not None and not pc_pruefen._farbe(x[feld]):
                f.append(f"Figur {n}: Farbe „{x[feld]}“ unbekannt")
        if not 0.75 <= float(x.get("stimme", 1)) <= 1.35:
            f.append(f"Figur {n}: stimme 0.75 bis 1.35")
        if x.get("traegt"):
            _trage(x["traegt"], f"Figur {n}", f)
    if not 12 <= len(sz) <= 26:
        f.append(f"szenen: 12 bis 26 (sind {len(sz)})")
    if d.get("musik", "light") not in MUSIK:
        f.append("musik: " + ", ".join(MUSIK))
    if d.get("farben") and d["farben"] not in FARBEN:
        f.append("farben: " + ", ".join(FARBEN))
    woerter = 0
    for i, s in enumerate(sz, 1):
        o, text = f"Szene {i}", str(s.get("text", ""))
        n = len(text.split())
        woerter += n
        if not 1 <= n <= 18:
            f.append(f"{o}: 1 bis 18 Wörter (sind {n})")
        if text.count("*") % 2:
            f.append(f"{o}: *Schlüsselwort* braucht zwei Sternchen")
        if "–" in text or "—" in text:
            f.append(f"{o}: kein Gedankenstrich")
        for feld, ok, sonst in (("ort", ORTE, "strasse"), ("licht", LICHT, "tag"), ("kamera", KAMERA, "halb")):
            if s.get(feld, sonst) not in ok:
                f.append(f"{o}: {feld} „{s.get(feld)}“ unbekannt, erlaubt: {', '.join(ok)}")
        for feld, ok in (("effekt", EFFEKT), ("klang", KLANG)):
            w = s.get(feld) or []
            for e in [w] if isinstance(w, str) else w:
                if e not in ok:
                    f.append(f"{o}: {feld} „{e}“ unbekannt, erlaubt: {', '.join(ok)}")
        namen = [x.get("wer") for x in s.get("figuren", [])]
        sprecher = namen + [x.get("name") or x.get("was") for x in s.get("dinge", []) if x.get("gesicht")]
        if s.get("sagt") and s["sagt"] not in sprecher:
            f.append(f"{o}: „{s['sagt']}“ spricht, ist aber nicht im Bild (ein Ding braucht \"gesicht\": true)")
        if s.get("fokus") and s["fokus"] not in namen + [x.get("name") or x.get("was") for x in s.get("dinge", [])]:
            f.append(f"{o}: fokus „{s['fokus']}“ ist nicht im Bild")
        if not s.get("figuren") and not s.get("dinge") and not s.get("menge"):
            f.append(f"{o}: leeres Bild")
        for x in s.get("figuren", []):
            if x.get("wer") not in leute:
                f.append(f"{o}: Figur „{x.get('wer')}“ fehlt oben unter figuren")
            if x.get("als") and x["als"] not in leute:
                f.append(f"{o}: als „{x['als']}“ fehlt oben unter figuren")
            if x.get("tut", "steht") not in TUT:
                f.append(f"{o}: tut „{x.get('tut')}“ unbekannt, erlaubt: {', '.join(TUT)}")
            if x.get("gefuehl", "froh") not in figur.GEFUEHLE:
                f.append(f"{o}: gefuehl „{x.get('gefuehl')}“ unbekannt, erlaubt: {', '.join(figur.GEFUEHLE)}")
            if not isinstance(x.get("wo", "mitte"), list) and x.get("wo", "mitte") not in pc_pruefen.WO:
                f.append(f"{o}: wo „{x.get('wo')}“ unbekannt, erlaubt: {', '.join(pc_pruefen.WO)} oder [x, y]")
            if not isinstance(x.get("blick", "vorne"), (int, float)) and x.get("blick", "vorne") not in figur.BLICKE:
                f.append(f"{o}: blick: {', '.join(figur.BLICKE)} oder Grad")
            if x.get("traegt"):
                _trage(x["traegt"], o, f)
        for x in s.get("dinge", []):
            if "teile" in x:
                pc_pruefen.teile(x["teile"], o, f)
            elif x.get("was") not in DINGE:
                f.append(f"{o}: Ding „{x.get('was')}“ unbekannt, erlaubt: {', '.join(DINGE)} (oder eigene teile)")
            w = x.get("wo")
            if isinstance(w, str) and w.split(":")[0] not in AN + pc_pruefen.WO:
                f.append(f"{o}: Ding wo „{w}“ unbekannt")
            if isinstance(w, str) and ":" in w and w.split(":")[1] not in namen:
                f.append(f"{o}: „{w}“, die Figur ist nicht im Bild")
        for x in s.get("figuren", []) + s.get("dinge", []) + _liste(s.get("menge")):
            if x.get("bewegt", "") not in BEWEGT:
                f.append(f"{o}: bewegt „{x.get('bewegt')}“ unbekannt, erlaubt: {', '.join(BEWEGT[1:])}")
        for m in _liste(s.get("menge")):
            was = m.get("was", "leute")
            for w in was if isinstance(was, list) else [was]:
                if w != "leute" and w not in DINGE:
                    f.append(f"{o}: menge „{w}“ unbekannt")
            if m.get("form", "strasse") not in FORM:
                f.append(f"{o}: menge.form: {', '.join(FORM)}")
            for t in m["tut"] if isinstance(m.get("tut"), list) else [m.get("tut", "steht")]:
                if t not in TUT:
                    f.append(f"{o}: menge tut „{t}“ unbekannt")
            if m.get("traegt"):
                _trage(m["traegt"], o, f)
        for a in s.get("faden") or []:
            alle = namen + [x.get("name") or x.get("was") for x in s.get("dinge", [])]
            if not (isinstance(a, list) and len(a) == 2 and all(q in alle for q in a)):
                f.append(f"{o}: faden verbindet zwei Namen aus dem Bild, z. B. [\"ich\", \"oma\"]")
    if f:
        return f, h
    if not 95 <= woerter <= 165:
        h.append(f"{woerter} Wörter, gut sind 105 bis 150 (ca. 32 bis 45 s)")
    if not sz[0]["text"].lower().startswith("in dieser stadt"):
        h.append("Der erste Satz soll mit „In dieser Stadt …“ anfangen (die Regel)")
    if len(sz[0]["text"].split()) > 12:
        h.append("Erster Satz: höchstens 12 Wörter")
    if (sz[0].get("figuren") or [{}])[0].get("tut", "steht") == "steht" and not sz[0].get("menge"):
        h.append("Erste Szene: es soll sofort etwas passieren")
    if not any(s.get("wendung") for s in sz):
        h.append("Eine Szene braucht \"wendung\": true, etwa bei 65 bis 75 %")
    if sum(s["text"].count("*") // 2 for s in sz) < 4:
        h.append("Mindestens 4 *Schlüsselwörter* setzen")
    if sz[-1]["text"].rstrip()[-1:] in ".!?":
        h.append("Letzter Satz ohne Schlusspunkt, damit er in den ersten zurückläuft")
    if len({s.get("ort", "strasse") for s in sz}) < 3:
        h.append("Mindestens 3 verschiedene Orte")
    for i in range(len(sz) - 1):
        a, b = ({k: v for k, v in s.items() if k != "text"} for s in sz[i:i + 2])
        if json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True):
            h.append(f"Szene {i + 1} und {i + 2} sehen gleich aus")
    if not any(s.get("sagt") for s in sz):
        h.append("Eine andere Figur sollte einen Satz selbst sagen („sagt“)")
    return f, h


def _liste(m):
    return m if isinstance(m, list) else [m] if m else []
