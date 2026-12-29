"""Prüft Skripte vor dem Rendern (ohne Blender): python pruefen.py stadt/skripte/*.json vergleich/skripte/*.json technik/skripte/*.json durchblick/skripte/*.json

Fehler halten das Rendern an, Hinweise (·) sind Tipps für besseres Dranbleiben.
"""
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "stadt")]
sys.path += [os.path.join(HIER, "technik"), os.path.join(HIER, "durchblick")]
import anfang  # noqa: E402
import baukasten  # noqa: E402
import figur  # noqa: E402
import formen  # noqa: E402
import orte  # noqa: E402
import regeln  # noqa: E402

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
    b = d.get("titel_b")                  # zweiter Titel, anderer Aufbau: die Zentrale nimmt beim Hochladen den, der gerade besser läuft
    if b is not None and not (isinstance(b, str) and 8 <= len(b) <= 70 and b != t):
        f.append("titel_b: 8 bis 70 Zeichen und anders als titel")
    f += anfang.fehler(d)
    t += str(b or "")
    if "–" in t or "—" in t:
        f.append("titel: kein Gedankenstrich")
    if not 20 <= len(str(d.get("beschreibung", ""))) <= 1500:
        f.append("beschreibung: 20 bis 1500 Zeichen")
    if not 4 <= len(d.get("tags") or []) <= 15:
        f.append("tags: 4 bis 15")
    for feld in ("titel", "titel_b", "beschreibung"):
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


def vergleich(d, vorne="nische"):
    f, h = [], []
    _kopf(d, vorne, f)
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
        if not isinstance(x.get("meter"), (int, float)) or not 1e-10 <= x["meter"] <= 1e22:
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


# Technik: welche Felder jede Form braucht und welche sie kennt (falsch geschriebene Felder fallen so sofort auf)
IMMER = {"id", "form", "pos", "farbe", "art", "dreh", "achse", "an", "mal", "schnitt", "versteckt", "folgt", "phase", "fase"}
FORMFELDER = {"kiste": ("groesse", ""), "rolle": ("r laenge", "r2"), "rohr": ("r innen laenge", "boden offen loecher"), "kugel": ("r", "offen"), "ring": ("r dick", "offen"),
              "drehteil": ("punkte", "offen"), "profil": ("punkte dicke", "ausschnitte"), "zahnrad": ("r zaehne dicke", "tiefe loch"), "riemen": ("scheiben dicke", "staerke"),
              "spirale": ("r hoehe", "windungen draht"), "schlauch": ("punkte r", ""), "klumpen": ("r", "nummer flach"), "wasser": ("", "r laenge groesse stand wellen"),
              "waesche": ("trommel r laenge farben", "anzahl stueck bogen"), "gruppe": ("", "")}
SOFORT = 0.2                    # so früh muss sich im ersten Bild etwas bewegen (Machine Marrow), sonst wischen die Leute weg
TUTFELDER = {"dreht": "tempo", "kippt": "grad", "faehrt": "nach", "fuellt": "auf", "da": "", "weg": "", "groesse": "auf", "wackelt": "", "glueht": ""}
FOLGTFELDER = {"getriebe": "faktor", "kolben": "hub pleuel", "pleuel": "hub pleuel", "nocken": "von bis nach", "blitz": "von bis"}


def _punkt(x, n=3):
    return isinstance(x, (list, tuple)) and len(x) == n and all(isinstance(v, (int, float)) for v in x)


def _felder(wo, d, pflicht, erlaubt, f):
    fehlt = [k for k in pflicht if k not in d]
    fremd = sorted(set(d) - set(pflicht) - set(erlaubt))
    if fehlt:
        f.append(f"{wo}: {', '.join(fehlt)} fehlt")
    if fremd:
        f.append(f"{wo}: Feld {', '.join(fremd)} gibt es nicht")
    return not fehlt and not fremd


def _maschinenteil(t, i, ids, f):
    wo = f"Teil {t.get('id') or i}"
    if not NAME.match(str(t.get("id", ""))) or t["id"] in ids:
        f.append(f"{wo}: id fehlt, ist doppelt oder hat falsche Zeichen (a-z, 0-9, -)")
    form = t.get("form")
    if form not in FORMFELDER:
        f.append(f"{wo}: form muss eine von {', '.join(baukasten.FORMEN)} sein")
        return
    pflicht, darf = FORMFELDER[form]
    _felder(wo, t, ["id", *pflicht.split()], IMMER | set(darf.split()), f)
    if form == "wasser" and not ("groesse" in t or {"r", "laenge"} <= set(t)):
        f.append(f"{wo}: wasser braucht groesse oder r und laenge")
    if not _farbe(t.get("farbe", "grau")) or not all(_farbe(x) for x in t.get("farben", ())):
        f.append(f"{wo}: Farbe unbekannt (Name oder #rrggbb)")
    if t.get("art", "matt") not in baukasten.ARTEN:
        f.append(f"{wo}: art muss eine von {', '.join(baukasten.ARTEN)} sein")
    if not _punkt(t.get("pos", (0, 0, 0))) or not _punkt(t.get("dreh", (0, 0, 0))) or ("groesse" in t and not _punkt(t["groesse"])):
        f.append(f"{wo}: pos, dreh und groesse sind Listen mit 3 Zahlen")
    if t.get("achse", "y") not in ("x", "y", "z"):
        f.append(f"{wo}: achse x, y oder z")
    if t.get("an") and t["an"] not in ids:
        f.append(f"{wo}: hängt an „{t['an']}“, das muss weiter oben in teile stehen")
    if form == "waesche" and t.get("trommel") not in ids:
        f.append(f"{wo}: trommel „{t.get('trommel')}“ muss weiter oben in teile stehen")
    g = t.get("folgt")
    if g:
        if g.get("art") not in FOLGTFELDER:
            f.append(f"{wo}: folgt.art muss eine von {', '.join(baukasten.FOLGT)} sein")
        elif _felder(f"{wo}, folgt", g, ["art", "teil", *FOLGTFELDER[g["art"]].split()], {"phase", "faktor", "hub", "pleuel"}, f) and g["teil"] not in ids:
            f.append(f"{wo}: folgt „{g['teil']}“, das muss weiter oben in teile stehen")


def technik(d, vorne="technik"):
    """Maschinen von innen (Kanal Machine Marrow): ein Skript für pc/technik/baukasten.py."""
    f, h = [], []
    _kopf(d, vorne, f)
    if d.get("thema"):                          # altes Thema mit eigenem Code in technik/themen/
        return f, h
    teile_, szenen, ids = d.get("teile") or [], d.get("szenen") or [], []
    if not 3 <= len(teile_) <= 120:
        f.append(f"{len(teile_)} Teile, gut sind 10 bis 60 (höchstens 120)")
    for i, t in enumerate(teile_, 1):
        _maschinenteil(t, i, ids, f)
        ids.append(t.get("id"))
    if not 6 <= len(szenen) <= 16:
        f.append(f"{len(szenen)} Szenen, nötig sind 6 bis 16")
    for i, s in enumerate(szenen, 1):
        wo = f"Szene {i}"
        if not _felder(wo, s, ["text"], {"kamera", "tut", "stroeme", "schilder", "gross", "farbwelt", "wendung"}, f):
            continue
        n = len(str(s["text"]).split())
        if not 2 <= n <= 24:
            f.append(f"{wo}: text mit 2 bis 24 Wörtern")
        elif n > 18:
            h.append(f"{wo}: {n} Wörter auf einem Bild, lieber teilen")
        k = s.get("kamera") or {}
        _felder(f"{wo}, kamera", k, [], {"auf", "weit", "dreh", "hoch", "hart"}, f)
        if "auf" in k and not (_punkt(k["auf"]) or k["auf"] in ids):
            f.append(f"{wo}: kamera.auf ist ein Punkt [x, y, z] oder ein Teil")
        if s.get("farbwelt", "petrol") not in baukasten.FARBWELTEN:
            f.append(f"{wo}: farbwelt muss eine von {', '.join(baukasten.FARBWELTEN)} sein")
        for x in s.get("tut", []):
            if x.get("art") not in TUTFELDER:
                f.append(f"{wo}: tut.art muss eine von {', '.join(baukasten.TUT)} sein")
            elif _felder(f"{wo}, {x['art']}", x, ["teil", "art", *TUTFELDER[x["art"]].split()], {"ab", "dauer", "bis", "feder", "farbe", "weite", "tempo"}, f) and x["teil"] not in ids:
                f.append(f"{wo}: Teil „{x['teil']}“ gibt es nicht")
        for x in s.get("stroeme", []):
            if _felder(f"{wo}, strom", x, ["was", "weg"], {"an", "mal", "menge", "dick", "tempo", "breit", "ab", "bis"}, f):
                if x["was"] not in baukasten.STROEME:
                    f.append(f"{wo}: strom.was muss eins von {', '.join(baukasten.STROEME)} sein")
                if len(x["weg"]) < 2 or not all(_punkt(p) for p in x["weg"]):
                    f.append(f"{wo}: strom.weg braucht mindestens 2 Punkte [x, y, z]")
                if x.get("an") and x["an"] not in ids:
                    f.append(f"{wo}: strom.an „{x['an']}“ gibt es nicht")
        for x in s.get("schilder", []):
            if _felder(f"{wo}, schild", x, ["text"], {"teil", "punkt", "wo", "farbe", "ab", "bis", "dreht_mit"}, f):
                if not 1 <= len(str(x["text"])) <= 16:
                    f.append(f"{wo}: Schild „{x['text']}“ ist zu lang (höchstens 16 Zeichen)")
                if x.get("teil") and x["teil"] not in ids:
                    f.append(f"{wo}: Schild zeigt auf „{x['teil']}“, das gibt es nicht")
                if x.get("farbe", "weiss") not in baukasten.SCHILDFARBEN:
                    f.append(f"{wo}: Schildfarbe {', '.join(baukasten.SCHILDFARBEN)}")
        if s.get("gross") and not 1 <= len(str(s["gross"].get("text", ""))) <= 14:
            f.append(f"{wo}: gross.text 1 bis 14 Zeichen")
    if szenen and not any(x.get("ab", 0) <= SOFORT for x in [*szenen[0].get("tut", []), *szenen[0].get("stroeme", [])]):
        f.append(f"Szene 1: in der ersten Sekunde bewegt sich nichts, ein tut oder strom mit ab höchstens {SOFORT} setzen")
    text = " ".join(str(s.get("text", "")) for s in szenen)
    n = len(text.split())
    if not 70 <= n <= 170:
        f.append(f"{n} Wörter, nötig sind 70 bis 170 (gut: 100 bis 140)")
    if LINK.search(text):
        f.append("text: keine Links oder @-Namen")
    if not d.get("haken") or len(d["haken"]) > 34:
        f.append("haken: 1 bis 34 Zeichen, steht im ersten Bild")
    if len(d.get("quellen") or []) < 2:
        f.append("quellen: mindestens 2, jede Zahl belegt")
    if d.get("farbwelt", "petrol") not in baukasten.FARBWELTEN:
        f.append("farbwelt: " + ", ".join(baukasten.FARBWELTEN))
    if d.get("musik", "tension") not in MUSIK:
        f.append("musik: " + ", ".join(MUSIK))
    if not f:
        if not any(s.get("wendung") for s in szenen):
            h.append("keine Szene mit wendung: die stärkste bekommt so einen Schlag im Ton")
        if not 2 <= len(re.findall(r"\*[^*]+\*", text)) <= 14:
            h.append("2 bis 14 *Schlüsselwörter* setzen")
        if str(szenen[-1]["text"]).rstrip().endswith((".", "!")):
            h.append("letzter Satz offen enden lassen, damit das Short in den Anfang läuft")
        if re.match(r"(why|how)\b", str(d["titel"]), re.I):
            h.append("titel: „What happens …“ läuft besser als „Why …“ oder „How …“")
    return f, h


def durchblick(d, vorne="durchblick"):
    """Durchblick (Körper, Natur und Weltall von innen): ein Skript für pc/durchblick. Was es alles gibt, steht in durchblick/regeln.py."""
    f, h = [], []
    _kopf(d, vorne, f)
    regeln.pruefen(d, f, h)
    if d.get("musik", "light") not in MUSIK:
        f.append("musik: " + ", ".join(MUSIK))
    schnitte = [s for s in d.get("schnitte") or [] if isinstance(s, dict)]
    text = " ".join(str(s.get("text", "")) for s in schnitte)
    if LINK.search(text):
        f.append("text: keine Links oder @-Namen")
    if d.get("anfang_b") and schnitte and not str(schnitte[0].get("text", "")).rstrip("* ").endswith((".", "!", "?")):
        f.append("anfang_b ersetzt nur die erste Einstellung, ihr Text muss darum ein ganzer Satz sein")
    if not f and not 2 <= len(re.findall(r"\*[^*]+\*", text)) <= 14:
        h.append("2 bis 14 *Schlüsselwörter* setzen")
    return f, h


BAUART = {"vergleich": vergleich, "durchblick": durchblick, "technik": technik}


def hauptkanal(d):
    """60 Sekunden Wissen in 3D: ein deutsches Skript für einen der drei Baukästen, „bauart“ nennt ihn."""
    if d.get("bauart") not in BAUART:
        return ["bauart: " + ", ".join(BAUART)], []
    f, h = BAUART[d["bauart"]](d, "hauptkanal")
    if d.get("sprache") != "de":
        f.append("sprache muss „de“ sein, sonst spricht die Stimme englisch")
    return f, h


def aura(d):
    """Superkraft-Videos: Text und Titel stehen im Skript, Bild und Ton im Ordner aura/folgen/<folge>/."""
    f, folge = [], str(d.get("folge", ""))
    _kopf(d, "aura", f)
    da = os.path.join(HIER, "aura", "folgen", folge)
    if not NAME.match(folge) or not all(os.path.exists(os.path.join(da, x)) for x in ("plan.py", "einstellungen.py", "lippen.json", "mix.ogg")):
        f.append("folge: in aura/folgen/ fehlt der Ordner oder eine Datei (plan.py, einstellungen.py, lippen.json, mix.ogg)")
    if d.get("sprache") != "de":
        f.append("sprache muss „de“ sein")
    s, ab = d.get("saetze") or [], d.get("ab") or []
    if not s or len(s) != len(ab) or list(ab) != sorted(ab):
        f.append("saetze und ab: gleich viele, ab in Sekunden aufsteigend")
    return f, []


PRUEFER = {"stadt": stadt, "nische": vergleich, "technik": technik, "durchblick": durchblick, "hauptkanal": hauptkanal, "aura": aura}


def skript(d):
    """(Fehler, Hinweise) für ein Skript, der Kanal steht vorne im Dateinamen."""
    return PRUEFER.get(str(d.get("datei", "")).split("-")[0], stadt)(d)


def main(pfade):
    schlecht = 0
    for p in pfade:
        with open(p, encoding="utf-8") as x:
            d = json.load(x)
        f, h = skript(d)
        schlecht += bool(f)
        print(("FEHLER " if f else "ok     ") + os.path.basename(p))
        for x in f:
            print("  -", x)
        for x in h:
            print("  ·", x)
    return 1 if schlecht else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
