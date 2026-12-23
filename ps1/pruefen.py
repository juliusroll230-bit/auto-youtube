"""Wortschatz und Prüfung der Skripte im PS1-Look: Schiefstadt (Shorts, ps1/skript.md) und lange Videos („laenge“: „lang“, ps1/skript-lang.md).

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
LANG = ("reich", "rich", "kindheit")   # Kanäle mit langen Videos im Querformat, so fängt auch der Dateiname an
DRAUSSEN = ("strasse", "platz", "park", "wiese", "strand", "dach", "wolken", "stadion", "laufbahn", "fluss", "friedhof", "bahnhof", "meer")
INNEN = ("zimmer", "kueche", "schule", "laden", "amt", "werkstatt", "fabrik", "buero", "kabine", "zelle", "bunker", "wohnzimmer", "buehne", "haibauch")
ORTE = DRAUSSEN + INNEN
BLICKE = ("welt", "europa", "deutschland", "amerika", "asien", "afrika")   # Ausschnitte der Landkarte, sonst [Länge, Breite, Breite des Bilds in Grad]
LICHT = ("tag", "morgen", "abend", "nacht", "regen")
KAMERA = ("nah", "halb", "ganz", "weit", "oben", "unten", "schraeg")
BEWEGT = ("", "schwebt", "faehrt", "fliegt", "huepft", "steigt", "faellt", "dreht", "wackelt", "zittert", "waechst", "schrumpft", "kreist",
          "kommt", "geht_weg", "kippt", "platzt", "oeffnet")
TUT = figur.TUT + ("staunt", "nickt", "zieht", "hebt", "schleppt", "niest", "springt", "schwebt", "zappelt", "kniet", "dreht", "haelt", "redet", "bindet")
FORM = ("strasse", "reihe", "kreis", "haufen", "himmel")
EFFEKT = ("grau", "kopfueber", "blitz", "wackeln", "traum", "staub", "konfetti", "regen", "schnee")
FARBEN = ("warm", "mint", "beere", "sand", "himmel")
MUSIK = ("light", "warm", "tension")
KLANG = ("glocke", "klingel", "bellen", "dumpf", "klopf", "wind", "pfiff_hoch", "pfiff_runter", "blop", "puff", "niesen", "muenze", "donner", "tuer",
         "vogel", "trommel", "zauber", "knarz")
AN = ("ruecken", "kopf", "arm", "hand", "hand_l")
FIGURFELDER = ("jacke", "hose", "schuhe", "haut", "haarfarbe", "muster", "hutfarbe")


def _lies(n):
    with open(os.path.join(HIER, "web", n), encoding="utf-8") as f:
        return f.read()


def _dinge():
    """Alle Namen, die es als Ding gibt: pc/formen.py und die eigenen aus ps1/web/welt.js und lang.js."""
    t, l = _lies("welt.js"), _lies("lang.js")
    mehr = t[t.index("const MEHR="):t.index("function tuer(")] + l[l.index("Object.assign(MEHR,{"):l.index("const fabrikhaus=")]
    eigen = t[t.index("const EIGEN="):t.index("function ding(")] + l[l.index("Object.assign(EIGEN,{"):l.index("// ---------- Neue Orte")]
    return tuple(sorted(set(formen.DINGE) | set(re.findall(r"^ (\w+):\[", mehr, re.M)) | set(re.findall(r"(\w+):\(?c?\)?=>", eigen))))


DINGE = _dinge()
LAENDER = tuple(json.loads(_lies("karte.json"))["laender"])


def _trage(x, o, f):
    for t in x if isinstance(x, list) else [x]:
        q = {"was": t} if isinstance(t, str) else t
        if "teile" in q:
            pc_pruefen.teile(q["teile"], o, f)
        elif q.get("was") not in DINGE:
            f.append(f"{o}: traegt „{q.get('was')}“ unbekannt")
        if q.get("wo", "ruecken") not in AN:
            f.append(f"{o}: traegt.wo: {', '.join(AN)}")


def _nase(w):
    w = w if isinstance(w, list) else [w, w]
    return len(w) == 2 and all(isinstance(q, (int, float)) and .5 <= q <= 12 for q in w)


def ist_lang(d):
    return d.get("laenge") == "lang"


def _punkt(p):
    return isinstance(p, list) and len(p) == 2 and all(isinstance(q, (int, float)) for q in p) and -180 <= p[0] <= 180 and -60 <= p[1] <= 82


def _bilder(s, o, f):
    """Landkarte, Balken, große Zahl, Kapitel und Schilder (vor allem für lange Videos)."""
    for feld, n in (("kapitel", 32), ("zahl", 12), ("zahl_text", 40), ("tafel", 9)):
        if len(str(s.get(feld) or "")) > n:
            f.append(f"{o}: {feld} höchstens {n} Zeichen")
    if s.get("musik") and s["musik"] not in MUSIK:
        f.append(f"{o}: musik: {', '.join(MUSIK)}")
    if s.get("zahl_wo") and s["zahl_wo"] not in ("links", "mitte", "rechts"):
        f.append(f"{o}: zahl_wo: links, mitte, rechts")
    for x in s.get("figuren", []) + s.get("dinge", []):
        if len(str(x.get("schild") or "")) > 24:
            f.append(f"{o}: schild höchstens 24 Zeichen")
    b = s.get("balken")
    if b is not None and not (isinstance(b, list) and 2 <= len(b) <= 5 and all(isinstance(x.get("wert"), (int, float)) and 0 < len(str(x.get("name", ""))) <= 18 for x in b)):
        f.append(f"{o}: balken: 2 bis 5 mal {{name, wert (Zahl), text, farbe, ding}}")
    k = s.get("karte")
    if k is None:
        return
    for q in ("blick", "von", "nach"):
        w = k.get(q)
        if w is not None and w not in BLICKE and not (isinstance(w, list) and len(w) == 3 and _punkt(w[:2]) and 1 <= w[2] <= 360):
            f.append(f"{o}: karte.{q}: {', '.join(BLICKE)} oder [Länge, Breite, Bildbreite in Grad]")
    for n in k.get("laender") or {}:
        if n not in LAENDER:
            f.append(f"{o}: Land „{n}“ steht nicht in der Karte (englische Namen, z. B. Germany)")
    for x in k.get("orte") or []:
        if not _punkt(x.get("pos")) or len(str(x.get("name", ""))) > 26:
            f.append(f"{o}: karte.orte: {{name, pos: [Länge, Breite]}}")
        w = x.get("ding")
        if w and (w if isinstance(w, str) else w.get("was")) not in DINGE:
            f.append(f"{o}: karte ding „{w}“ unbekannt")
    for x in k.get("wege") or []:
        if not _punkt(x.get("von")) or not _punkt(x.get("nach")) or (x.get("ding") and x["ding"] not in DINGE):
            f.append(f"{o}: karte.wege: {{von: [Länge, Breite], nach: [Länge, Breite], ding}}")


def _tipps_lang(d, sz, woerter):
    h, kap = [], [i for i, s in enumerate(sz) if s.get("kapitel")]
    if not 1200 <= woerter <= 1900:
        h.append(f"{woerter} Wörter, gut sind 1300 bis 1700 (ca. 8 bis 11 Minuten)")
    if not 5 <= len(kap) <= 14:
        h.append(f"{len(kap)} Kapitel, gut sind 6 bis 10")
    if any(b - a < 6 for a, b in zip(kap, kap[1:] + [len(sz)])):
        h.append("Ein Kapitel ist sehr kurz (unter 6 Szenen)")
    if len({s.get("ort", "strasse") for s in sz if not s.get("karte")}) < 8:
        h.append("Mindestens 8 verschiedene Orte")
    if sum(1 for s in sz if s.get("karte")) < 3:
        h.append("Mindestens 3 Szenen mit Landkarte")
    if not any(s.get("sagt") for s in sz):
        h.append("Ein paar Sätze soll eine Figur selbst sagen („sagt“)")
    if not d.get("thumb"):
        h.append("thumb fehlt (Szene und Text für das Vorschaubild)")
    lange = [i + 1 for i, s in enumerate(sz) if len(s["text"].split()) > 20]
    if len(lange) > 4:
        h.append(f"Viele lange Sätze (Szenen {lange[:6]}), besser teilen")
    return h + _gleiche(sz)


def _gleiche(sz):
    h = []
    for i in range(len(sz) - 1):
        a, b = ({k: v for k, v in s.items() if k != "text"} for s in sz[i:i + 2])
        if json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True):
            h.append(f"Szene {i + 1} und {i + 2} sehen gleich aus")
    return h


def pruefe(d):
    """Gibt (Fehler, Hinweise)."""
    f, lang, aus = [], ist_lang(d), d.get("ausschnitt")      # aus = Short aus einer langen Geschichte: der Erzähler spricht, keine Figur „ich“
    pc_pruefen._kopf(d, next((k for k in LANG if str(d.get("datei", "")).startswith(k + "-")), LANG[0]) if lang else aus.split("-")[0] + "kurz" if aus else VORNE, f)
    leute, sz = d.get("figuren") or {}, d.get("szenen") or []
    if not lang and not aus and "ich" not in leute:
        f.append("figuren: die Hauptfigur heißt „ich“")
    if not 1 <= len(leute) <= (45 if lang else 14 if aus else 7):
        f.append("figuren: 1 bis " + ("45" if lang else "14" if aus else "7"))
    for n, x in leute.items():
        for feld, ok in (("haare", figur.HAARE), ("hut", (*figur.HUETE, "teig")), ("ohren", ("esel", "spitz")), ("groesse", ("kind", "klein", "mittel", "gross"))):
            if x.get(feld) is not None and x[feld] not in ok:
                f.append(f"Figur {n}: {feld} „{x[feld]}“ unbekannt, erlaubt: {', '.join(ok)}")
        for feld in FIGURFELDER:
            if x.get(feld) is not None and not pc_pruefen._farbe(x[feld]):
                f.append(f"Figur {n}: Farbe „{x[feld]}“ unbekannt")
        if not _nase(x.get("nase", 1)):
            f.append(f"Figur {n}: nase 0.5 bis 12 oder [von, bis]")
        if not 0.75 <= float(x.get("stimme", 1)) <= 1.35:
            f.append(f"Figur {n}: stimme 0.75 bis 1.35")
        if x.get("traegt"):
            _trage(x["traegt"], f"Figur {n}", f)
    von, bis = (60, 260) if lang else (8, 22) if aus else (12, 26)
    if not von <= len(sz) <= bis:
        f.append(f"szenen: {von} bis {bis} (sind {len(sz)})")
    if d.get("musik", "light") not in MUSIK:
        f.append("musik: " + ", ".join(MUSIK))
    if d.get("farben") and d["farben"] not in FARBEN:
        f.append("farben: " + ", ".join(FARBEN))
    woerter = 0
    for i, s in enumerate(sz, 1):
        o, text = f"Szene {i}", str(s.get("text", ""))
        n = len(text.split())
        woerter += n
        if not 1 <= n <= (26 if lang or aus else 18):
            f.append(f"{o}: 1 bis {26 if lang or aus else 18} Wörter (sind {n})")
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
        if not any(s.get(q) for q in ("figuren", "dinge", "menge", "karte", "balken")) and not (lang and s.get("kamera") == "weit"):
            f.append(f"{o}: leeres Bild")
        _bilder(s, o, f)
        for x in s.get("figuren", []):
            if x.get("wer") not in leute:
                f.append(f"{o}: Figur „{x.get('wer')}“ fehlt oben unter figuren")
            if not _nase(x.get("nase", 1)) or x.get("ohren", "esel") not in ("esel", "spitz"):
                f.append(f"{o}: nase 0.5 bis 12 oder [von, bis], ohren „esel“ oder „spitz“")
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
    if lang:
        q = d.get("quellen") or []
        if len(q) < 4 or not all(isinstance(x, str) and x for x in q):
            f.append("quellen: mindestens 4 (werden geprüft, im Text stehen nur ihre Namen)")
        t = d.get("thumb")
        if t and (not isinstance(t.get("szene"), dict) or not 3 <= len(str(t.get("text", ""))) <= 40):
            f.append("thumb: {szene: {…}, text: „Zeile 1|Zeile 2“ (höchstens 40 Zeichen)}")
        if not f:
            f += _shorts(d)
        return f, [] if f else _tipps_lang(d, sz, woerter)
    if aus:
        return f, []
    return f, [] if f else _tipps(sz, woerter)


def _shorts(d):
    """Die Shorts der Geschichte: jede Szene muss es geben, dazu dieselbe Prüfung wie bei allen Skripten, 25 bis 58 Sekunden und ein kurzer Haken."""
    from ps1 import film
    f, liste = [], d.get("shorts") or []
    if not isinstance(liste, list) or len(liste) > 6:
        return ["shorts: Liste mit höchstens 6 Einträgen"]
    try:
        fertig = film.kurz(d)
    except (IndexError, KeyError, TypeError, AttributeError):
        return ["shorts: „szenen“ nennt eine Szene, die es nicht gibt"]
    if len({k.get("datei") for k in fertig}) < len(fertig):
        f.append("shorts: jeder braucht einen eigenen Namen (datei)")
    for k in fertig:
        o = f"Short {k.get('datei')}: "
        f += [o + x for x in pruefe(k)[0]]
        if len(str(k["szenen"][0].get("text", "")).split()) > 14:
            f.append(o + "der erste Satz ist der Haken, höchstens 14 Wörter")
        if not f and not 25 <= film._schaetze(k)[1] <= 58:
            f.append(o + f"25 bis 58 Sekunden (geschätzt {film._schaetze(k)[1]:.0f})")
    return f


def _tipps(sz, woerter):
    h = []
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
    h += _gleiche(sz)
    if not any(s.get("sagt") for s in sz):
        h.append("Eine andere Figur sollte einen Satz selbst sagen („sagt“)")
    return h


def _liste(m):
    return m if isinstance(m, list) else [m] if m else []
