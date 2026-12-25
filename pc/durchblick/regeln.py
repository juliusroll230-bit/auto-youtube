"""Was in einem Durchblick-Skript stehen darf, und die Prüfung davor. Läuft ohne Blender (pc/pruefen.py, Tests, Zentrale).

Aufbau eines Skripts: pc/agenten/durchblick.md. Jede Einstellung („schnitte“) hat einen kurzen Text und zeigt genau das, was gerade gesagt wird.
"""
import re

import vorlagen

# Hintergrund: oben, unten, Boden (None: schwebt im Raum)
HG = dict(blau=((0.04, 0.30, 0.90), (0.34, 0.70, 1.0), (0.16, 0.50, 0.95)), rot=((0.42, 0.03, 0.05), (0.98, 0.36, 0.30), (0.80, 0.16, 0.14)),
          gruen=((0.02, 0.35, 0.16), (0.55, 0.92, 0.50), (0.25, 0.70, 0.28)), orange=((0.85, 0.22, 0.02), (1.0, 0.74, 0.30), (0.95, 0.45, 0.10)),
          lila=((0.16, 0.04, 0.45), (0.72, 0.42, 0.98), (0.42, 0.18, 0.80)), dunkel=((0.005, 0.01, 0.04), (0.05, 0.12, 0.30), (0.03, 0.06, 0.16)),
          tuerkis=((0.0, 0.28, 0.38), (0.35, 0.92, 0.90), (0.08, 0.60, 0.64)), gelb=((0.95, 0.50, 0.02), (1.0, 0.90, 0.45), (0.98, 0.72, 0.15)),
          koerper=((0.42, 0.04, 0.12), (0.95, 0.36, 0.36), None), weltraum=((0.002, 0.003, 0.02), (0.02, 0.03, 0.12), None))
# Blick: Höhe der Bildmitte und sichtbare Höhe in Metern
BLICK = dict(ganz=(0.72, 3.0), oberkoerper=(1.30, 1.55), gesicht=(1.56, 0.90), bauch=(1.02, 1.05), beine=(0.35, 1.35), weit=(0.75, 4.2), objekt=(0.92, 2.1), nah=(0.95, 1.35))
BEWEGUNG = ("ran", "weg", "links", "rechts", "kreis", "hoch", "runter", "wackeln", "rein")
AKTION = ("stehen", "fragen", "staunen", "erschrecken", "winken", "jubeln", "zeigen", "denken", "gehen", "rennen", "huepfen", "tanzen", "zittern", "schwanken", "umfallen", "schlafen",
          "schweben", "traurig", "bauchhalten", "kopfhalten")
EFFEKT = ("still", "drehen", "huepfen", "puls", "schweben", "fallen", "wachsen", "schrumpfen", "zittern", "kreisen", "wirbeln")
MUSTER = ("reihe", "kreis", "regen", "haufen", "schwarm", "turm", "explosion", "karussell", "trupp", "rudel", "fliessband")
TYP = ("mann", "frau", "kind", "baby")
FARBEN = dict(rot=(0.85, 0.03, 0.03), orange=(0.95, 0.30, 0.03), gelb=(1.0, 0.68, 0.03), gruen=(0.08, 0.55, 0.08), tuerkis=(0.02, 0.60, 0.60),
              blau=(0.02, 0.25, 0.90), lila=(0.36, 0.07, 0.62), rosa=(0.95, 0.35, 0.48), weiss=(0.93, 0.94, 0.96), grau=(0.35, 0.37, 0.40),
              schwarz=(0.02, 0.02, 0.025), braun=(0.28, 0.12, 0.04), gold=(0.95, 0.60, 0.10), silber=(0.75, 0.78, 0.82), hautfarben=(0.86, 0.50, 0.34))
STOFFE = ("wasser", "blut", "gelb", "gruen", "lava", "lila")          # wie engine.LIQUID
DINGE = ("gehirn", "knochen", "herz", "lunge", "magen", "darm", "auge", "zahn", "zelle", "virus", "bakterie", "blutzelle", "dna", "muskel", "nerv", "schaedel", "pille", "fisch",
         "spinne", "tropfen", "flamme", "eiswuerfel", "erde", "mond", "sonne", "stern", "wolke", "blitz", "baum", "berg", "vulkan", "wasserglas", "flasche", "eimer", "apfel", "burger",
         "pizza", "uhr", "thermometer", "muenze", "handy", "gewicht", "rakete", "auto", "haus", "bett", "magnet", "batterie", "kreuz", "haken", "pfeil", "text", "fragezeichen",
         "ausrufezeichen", "kugel", "wuerfel")                         # wie dinge.NAMEN
ZEICHEN = {"kreuz", "haken", "pfeil", "text", "fragezeichen", "ausrufezeichen"}
SCHNITT = {"text", "hintergrund", "kamera", "figur", "dinge", "zahl"}
FIGUR = {"typ", "aktion", "aussehen", "verwandeln", "shirt", "x", "groesse", "innen", "fuellen"}
DING = {"name", "farbe", "text", "teile", "ort", "nach", "groesse", "davor", "anzahl", "muster", "effekt", "start", "bis", "dreh", "sofort"}
TEILE = {"kugel": 0, "kasten": 3, "zylinder": 2, "stab": 2}             # so viele Zahlen braucht „masse“ mindestens (0: eine Zahl)
TEMPO = (1.0, 1.25)


def ausgebaut(d):
    """Alle Einstellungen ohne Vorlagen, dazu die Fehler aus den Vorlagen."""
    aus, f = [], []
    for i, s in enumerate(d.get("schnitte") or [], 1):
        if not isinstance(s, dict):
            f.append(f"Einstellung {i}: muss ein Block mit Feldern sein")
            continue
        o, fehler = vorlagen.ausbauen(s)
        aus.append(o)
        f += [f"Einstellung {i}: {x}" for x in fehler]
    return aus, f


def _zahl(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _ding(x, wo, eines, f):
    if not isinstance(x, dict):
        f.append(f"{wo}: jedes Ding ist ein Block mit name, ort und groesse")
        return
    if set(x) - DING:
        f.append(f"{wo}: unbekannte Felder {', '.join(sorted(set(x) - DING))}")
    eines(x.get("name"), (*DINGE, "eigen"), wo + " name", leer=False)
    eines(x.get("farbe"), FARBEN, wo + " farbe")
    eines(x.get("effekt"), EFFEKT, wo + " effekt")
    eines(x.get("muster"), MUSTER, wo + " muster")
    for q in ("ort", "nach"):
        o = x.get(q)
        if o is None:
            continue
        if not (isinstance(o, list) and len(o) == 2 and all(map(_zahl, o))):
            f.append(f"{wo} {q}: [x, höhe] mit zwei Zahlen")
        elif x.get("muster") != "trupp" and q == "ort" and (abs(o[0]) > 0.75 or not -0.3 <= o[1] <= 2.2):
            f.append(f"{wo} {q}: x von -0.75 bis 0.75, höhe von -0.3 bis 2.2")
    n = x.get("anzahl", 1)
    if not isinstance(n, int) or not 1 <= n <= 40:
        f.append(f"{wo} anzahl: 1 bis 40")
    g = x.get("groesse", 0.4)
    if not _zahl(g) or not 0.02 <= g <= 3:
        f.append(f"{wo} groesse: 0.02 bis 3")
    if x.get("name") == "text" and not 1 <= len(str(x.get("text") or "")) <= 8:
        f.append(f"{wo} text: 1 bis 8 Zeichen")
    if x.get("name") == "eigen":
        t = x.get("teile")
        if not isinstance(t, list) or not 1 <= len(t) <= 40:
            f.append(f"{wo}: „eigen“ braucht 1 bis 40 teile")
            return
        for p in t:
            m = p.get("masse") if isinstance(p, dict) else None
            art = p.get("art") if isinstance(p, dict) else None
            if art not in TEILE or not (_zahl(m) if TEILE.get(art) == 0 and not isinstance(m, list) else isinstance(m, list) and len(m) >= TEILE.get(art, 0) and all(map(_zahl, m))):
                f.append(f"{wo} teile: art {', '.join(TEILE)} mit passender masse (Kugel: Radius, Kasten: 3 Zahlen, Zylinder und Stab: mindestens 2)")
            elif art == "stab" and len(p.get("bis") or []) != 3:
                f.append(f"{wo} teile: ein stab braucht bis [x, y, z]")
            else:
                eines(p.get("farbe"), FARBEN, wo + " teile farbe")


def _figur(x, wo, eines, f):
    if set(x) - FIGUR:
        f.append(f"{wo} figur: unbekannte Felder {', '.join(sorted(set(x) - FIGUR))}")
    eines(x.get("typ"), TYP, wo + " figur.typ")
    eines(x.get("aktion"), AKTION, wo + " figur.aktion")
    eines(x.get("aussehen"), ("normal", "glas"), wo + " figur.aussehen")
    eines(x.get("verwandeln"), ("glas",), wo + " figur.verwandeln")
    eines(x.get("shirt"), FARBEN, wo + " figur.shirt")
    voll = x.get("fuellen")
    if voll is not None:
        if not isinstance(voll, dict) or not _zahl(voll.get("bis")) or not 0 < voll["bis"] <= 100:
            f.append(f"{wo} figur.fuellen: bis von 1 bis 100")
        else:
            eines(voll.get("stoff"), STOFFE, wo + " figur.fuellen.stoff")
    for o in x.get("innen") or []:
        eines(o, vorlagen.ORGANE, wo + " figur.innen")
    if x.get("innen") and voll:
        f.append(f"{wo}: innen und fuellen gehen nicht zusammen, das Wasser verdeckt die Organe")
    if (x.get("innen") or voll) and "glas" not in (x.get("aussehen"), x.get("verwandeln")):
        f.append(f"{wo}: für innen oder fuellen muss die Figur aus Glas sein")


def pruefen(d, f, h):
    """Hängt Fehler an f und Hinweise an h. Titel, Tags und Links prüft pc/pruefen.py."""
    roh = d.get("schnitte")
    if not isinstance(roh, list) or not 10 <= len(roh) <= 18:
        f.append(f"schnitte: {len(roh) if isinstance(roh, list) else 0} Einstellungen, nötig sind 10 bis 18")
        return
    alle, fehler = ausgebaut(d)
    f += fehler
    if fehler:
        return

    def eines(wert, erlaubt, wo, leer=True):
        if wert is None and leer:
            return
        if not isinstance(wert, str) or wert not in erlaubt:
            f.append(f"{wo}: „{wert}“ gibt es nicht. Erlaubt: {', '.join(erlaubt)}")
    if sum("vorlage" in s for s in roh) < 5:
        f.append("mindestens 5 Einstellungen brauchen eine Action-Szene (vorlage)")
    if not _zahl(d.get("tempo", 1.15)) or not TEMPO[0] <= d.get("tempo", 1.15) <= TEMPO[1]:
        f.append(f"tempo: {TEMPO[0]} bis {TEMPO[1]}")
    texte = [str(s.get("text") or "") for s in alle]
    n = len(" ".join(texte).split())
    if not 48 <= n <= 80:
        f.append(f"{n} Wörter, nötig sind 48 bis 80 (gut: 55 bis 75)")
    if len(d.get("quellen") or []) < 2:
        f.append("quellen: mindestens 2, jede Zahl belegt")
    davor = None
    for i, (s, t) in enumerate(zip(alle, texte), 1):
        wo = f"Einstellung {i}"
        w = t.split()
        if not w or not any(c.isalnum() for c in t):
            f.append(f"{wo}: text fehlt")
            continue
        if len(w) > 10:
            f.append(f"{wo}: {len(w)} Wörter, höchstens 10, sonst steht das Bild zu lange")
        if any(not re.search(r"\w", x) for x in w):
            f.append(f"{wo}: einzelnes Zeichen ohne Buchstaben im Text (Gedankenstrich?)")
        if set(s) - SCHNITT:
            f.append(f"{wo}: unbekannte Felder {', '.join(sorted(set(s) - SCHNITT))}")
        k, fig = s.get("kamera") or {}, s.get("figur")
        eines(s.get("hintergrund"), HG, wo + " hintergrund")
        eines(k.get("blick"), BLICK, wo + " kamera.blick")
        eines(k.get("bewegung"), BEWEGUNG, wo + " kamera.bewegung")
        if fig:
            _figur(fig, wo, eines, f)
        if not fig and not s.get("dinge"):
            f.append(f"{wo}: weder Figur noch Dinge, das Bild wäre leer")
        for x in s.get("dinge") or []:
            _ding(x, wo + " dinge", eines, f)
        z = s.get("zahl")
        if z is not None and not (isinstance(z, dict) and ("text" in z and 1 <= len(str(z["text"])) <= 14 or _zahl(z.get("bis")))):
            f.append(f"{wo}: zahl braucht text (höchstens 14 Zeichen) oder bis")
        dinge = [x for x in s.get("dinge") or [] if isinstance(x, dict)]
        if not fig and dinge and all(x.get("name") in ZEICHEN for x in dinge):
            f.append(f"{wo}: nur ein Zeichen im Bild ist langweilig, zeig, was der Satz sagt")
        if not fig and len(dinge) == 1 and dinge[0].get("effekt", "still") == "still" and dinge[0].get("anzahl", 1) == 1:
            h.append(f"{wo}: nur ein stilles Ding, gib ihm Bewegung oder einen Partner")
        jetzt = (s.get("hintergrund", "blau"), k.get("blick", "ganz"), bool(fig))
        if jetzt == davor:
            h.append(f"{wo}: gleicher Hintergrund und Blick wie davor, der Schnitt fällt kaum auf")
        davor = jetzt
    if f:
        return
    if len(texte[0].split()) > 9:
        h.append("erster Satz: höchstens 9 Wörter, dann sitzt der Haken")
    for a, b in zip(roh, roh[1:]):
        if a.get("vorlage") and a.get("vorlage") == b.get("vorlage"):
            h.append(f"zweimal hintereinander vorlage {a['vorlage']}")
    mit = [s["figur"] for s in alle if s.get("figur")]
    if len(mit) < len(alle) * 0.45:
        h.append("Figur in weniger als der Hälfte der Bilder, Menschen halten die Zuschauer besser")
    if not any("glas" in (x.get("aussehen"), x.get("verwandeln")) for x in mit):
        h.append("keine Glasfigur im Video, sie ist das Erkennungszeichen des Kanals")
    if len({x.get("aktion", "stehen") for x in mit}) < 4:
        h.append("weniger als 4 verschiedene Aktionen")
    if len({s.get("hintergrund", "blau") for s in alle}) < 4:
        h.append("weniger als 4 verschiedene Hintergründe")
    if texte[-1].rstrip().endswith((".", "!")):
        h.append("letzter Satz offen enden lassen, damit das Short in den Anfang läuft")
