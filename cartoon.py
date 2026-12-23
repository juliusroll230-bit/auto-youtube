"""Cartoon-Shorts: Strichmännchen-Szenen aus dem Baukasten in cartoon/web, gerendert im Browser.

Ein Skript mit "stil": "cartoon" hat pro Segment ein Feld "szene" (siehe cartoon/README.md).
Stimme und Musik kommen wie bei allen Shorts aus make_short.synthesize (Piper Thorsten).
Jedes Bild zeichnet Chromium (Playwright) auf eine Canvas, ffmpeg baut daraus das Video.

Aufruf zum Testen: python cartoon.py skript.json ausgabe-ordner
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import audio
import learn
import make_short
import numerals

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "cartoon", "web")
FPS = 30
PAUSE = 0.06  # kaum Pause zwischen den Sätzen: der Wisch-Übergang trägt den Schnitt
CHROME = os.environ.get("CHROME_PATH", "")


TYPES = {"figur", "zwei", "gruppe", "objekt", "zahl", "jahr", "liste", "vergleich", "horror", "monster", "titel",
         "akte", "raetsel", "karte", "firma", "modell"}
FLAT_TYPES = {"planet", "koerper", "teilchen", "welle", "skala"}   # nur in der flachen Welt ("welt": "flach", seit 09.12.2026)
FLAT_BODIES = {"erde", "mond", "sonne", "mars", "venus", "merkur", "jupiter", "saturn", "uranus", "neptun", "stern",
               "schwarzes_loch", "zelle", "atom"}
FLAT_ORGANS = {"gehirn", "herz", "lunge", "magen", "darm", "haut", "muskeln", "knochen", "augen", "blut"}
FLAT_PARTICLES = {"zellen", "viren", "blut", "wasser", "atome", "sterne"}
MOODS_VIDEO = set(learn.VOICES_FOR_MOOD)  # Stimmung des ganzen Videos: Musik, Licht, Stimme
PLACES = {"strand", "meer", "stadt", "wald", "feld", "nacht", "haus", "kinderzimmer", "keller", "schule", "buero",
          "labor", "weltall", "wueste", "burg", "dorf", "farbe", "friedhof", "spukhaus", "krankenhaus", "strasse",
          "dunkelwald", "koerper", "natur", "erde"}
MOODS = {"freude", "angst", "staunen", "wut", "traurig", "denken", "cool", "neutral", "k_o"}
ACTIONS = {"steht", "zeigt", "winkt", "jubelt", "rennt", "zittert", "denkt", "faellt", "schockiert", "haende",
           "schlurft", "versteckt", "tanzt", "schlaegt"}
BLOCK_ACTIONS = {"tanzt", "schlaegt"}   # nur in der Blockwelt (3D), seit 28.11.2026
WEATHER = {"regen", "nebel", "blitz", "schnee"}
MONSTERS = {"zombie", "geist", "schatten"}
COLORS = {"rot", "blau", "gelb", "gruen", "lila", "navy"}
WORLDS = {"strich", "block", "flach"}  # block: 3D-Blockfiguren (block3d.js), flach: Flat-Vektor-Wissen (flach.js)
HATS = {"keiner", "bandana", "matrose", "kapitaen", "krone", "zylinder", "helm", "muetze", "hexe", "ritter",
        "pilot", "koch", "stroh", "bauhelm", "tropenhelm"}   # die letzten fünf: Rundkopf-Figuren (seit 12.12.2026)
# Aussehen der Rundkopf-Figuren (Wahre Geschichte, seit 12.12.2026, Julius: „Figuren unterschiedlich, auch Typen“)
HAIRS = {"keine", "kurz", "lang", "locken", "zopf", "dutt"}
HAIR_COLORS = {"braun", "schwarz", "blond", "rot", "grau", "weiss"}
BEARDS = {"schnurrbart", "vollbart"}
BUILDS = {"schlank", "kraeftig", "gross", "klein", "kind"}
JOBS = {"pilot", "arzt", "koch", "bauer", "soldat", "matrose", "kapitaen", "forscher", "arbeiter", "lehrer", "sportler", "koenig", "erfinder"}
ANIMALS = {"hund", "katze", "kuh", "schaf", "pferd", "schwein", "ziege", "huhn", "ente", "vogel"}
ANIMAL_ACTS = {"steht", "laeuft", "grast", "pickt", "fliegt"}
# Szene "modell" (seit 04.12.2026, nach dem Vorbild von 3D-Technik-Shorts): fertige Modelle aus cartoon/web/modelle.js
# oder eigene Teile ("modell": {"teile": [{"form": "kiste", "pos": [x, y, z], "groesse": [b, h, t], "farbe": "rot"}, ...]}).
MODELS = {"zug", "auto", "flugzeug", "rakete", "schiff", "kran", "windrad", "ampel", "bruecke", "ballon",
          "doppeldecker", "fahrrad", "ruderboot", "traktor", "kutsche"}
SEAT_MODELS = {"auto", "schiff", "doppeldecker", "fahrrad", "ruderboot", "traktor", "kutsche"}   # "sitzt": true geht hier
MODEL_FORMS = {"kiste", "rolle", "rad", "kugel", "kegel"}
MODEL_COLORS = {"rot", "blau", "gelb", "gruen", "lila", "navy", "weiss", "schwarz", "grau", "braun", "orange", "silber", "holz", "glas"}
MOVES = {"steht", "faehrt", "dreht", "hebt_ab", "kippt", "wackelt", "schwebt"}
VIEWS = {"schraeg", "seite", "vorne", "hinten"}
# Kleine Gespräche (seit 04.12.2026): ein Segment mit "sagt" spricht eine Figur selbst, mit eigener Stimme und Sprechblase
SPEAKERS = {"held", "zweite"}
TALK_TYPES = {"figur", "zwei", "gruppe", "modell"}   # Szenen, in denen die 3D-Blockwelt eine Sprechblase zeigt


def model_errors(m, where):
    """Fehler in einem Modell der Szene "modell" (Name aus MODELS oder eigene Teile)."""
    if isinstance(m, str):
        return [] if m in MODELS else [f"{where}: Modell {m}, erlaubt: {', '.join(sorted(MODELS))} oder eigene teile"]
    if not isinstance(m, dict) or not isinstance(m.get("teile"), list) or not 1 <= len(m["teile"]) <= 60:
        return [f"{where}: modell braucht einen Namen oder 1 bis 60 teile"]
    errs = []
    for k, t in enumerate(m["teile"] + list(m.get("boden") or []), 1):
        if not isinstance(t, dict):
            errs.append(f"{where} Teil {k}: kein Objekt")
            continue
        if t.get("form", "kiste") not in MODEL_FORMS:
            errs.append(f"{where} Teil {k}: Form {t.get('form')}, erlaubt: {', '.join(sorted(MODEL_FORMS))}")
        for key, lo, hi in (("pos", -40, 40), ("groesse", 0.05, 40)):
            v = t.get(key)
            if v is None and key == "pos":
                continue
            if not (isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) and lo <= x <= hi for x in v)):
                errs.append(f"{where} Teil {k}: {key} braucht 3 Zahlen zwischen {lo} und {hi}")
        c = str(t.get("farbe", "grau"))
        if c not in MODEL_COLORS and not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
            errs.append(f"{where} Teil {k}: Farbe {c}")
    return errs


def flat_errors(sc, i):
    """Felder der flachen Szenen (cartoon/web/flach.js) prüfen."""
    errs, typ = [], sc.get("typ")
    names = [b if isinstance(b, str) else (b or {}).get("name") for b in sc.get("koerper") or []]
    if typ == "planet" and not (names or sc.get("objekt") in FLAT_BODIES):
        errs.append(f"Segment {i}: planet braucht koerper (1 bis 4) oder objekt")
    for n in names:
        if n not in FLAT_BODIES:
            errs.append(f"Segment {i}: Körper {n}, erlaubt: {', '.join(sorted(FLAT_BODIES))}")
    if len(names) > 4:
        errs.append(f"Segment {i}: höchstens 4 koerper")
    if typ == "koerper" and sc.get("organ") not in FLAT_ORGANS:
        errs.append(f"Segment {i}: organ {sc.get('organ')}, erlaubt: {', '.join(sorted(FLAT_ORGANS))}")
    if typ == "teilchen" and sc.get("art", "zellen") not in FLAT_PARTICLES:
        errs.append(f"Segment {i}: art {sc.get('art')}, erlaubt: {', '.join(sorted(FLAT_PARTICLES))}")
    if typ == "skala" and not 2 <= len(sc.get("punkte") or []) <= 5:
        errs.append(f"Segment {i}: skala braucht 2 bis 5 punkte")
    if sc.get("text") and len(str(sc["text"])) > 28:
        errs.append(f"Segment {i}: text länger als 28 Zeichen")
    return errs


def is_long(spec):
    """Langes Video (Querformat, ab 8 Minuten) statt Short."""
    return spec.get("laenge") == "lang"


def validate(spec):
    """Liste der Fehler in einem Cartoon-Skript (leer = in Ordnung)."""
    errs = []
    segs = spec.get("segments") or []
    words = sum(len(str(s.get("text", "")).split()) for s in segs)
    if is_long(spec) and spec.get("format") == "ganze":   # „Die ganze Geschichte“ (samstags): 15 bis 40 Minuten
        if not 120 <= len(segs) <= 450:
            errs.append(f"{len(segs)} Segmente, erlaubt sind 120 bis 450 (ganze Geschichte)")
        if not 2700 <= words <= 7500:
            errs.append(f"{words} Wörter, die ganze Geschichte braucht 2700 bis 7500 (ca. 15 bis 40 Minuten)")
    elif is_long(spec):
        if not 40 <= len(segs) <= 140:
            errs.append(f"{len(segs)} Segmente, erlaubt sind 40 bis 140 (lange Videos)")
        if not 1200 <= words <= 2600:
            errs.append(f"{words} Wörter, ein langes Video braucht 1200 bis 2600 (ca. 7 bis 14 Minuten)")
    elif spec.get("format") == "wissen":   # Quiet Corner Wissen (seit 09.12.2026): Erklär-Shorts 30 bis 60 s
        if not 6 <= len(segs) <= 16:
            errs.append(f"{len(segs)} Segmente, erlaubt sind 6 bis 16 (Wissen-Short)")
        if not 70 <= words <= 160:
            errs.append(f"{words} Wörter, ein Wissen-Short braucht 70 bis 160 (ca. 30 bis 60 s)")
    elif spec.get("format") == "stadt":   # Stadt-Geschichten (seit 06.12.2026): die Hits dauern 50 bis 180 s, zu kurze Kopien floppen
        if not 6 <= len(segs) <= 26:
            errs.append(f"{len(segs)} Segmente, erlaubt sind 6 bis 26 (Stadt-Geschichte)")
        if words > 240:
            errs.append(f"{words} Wörter, höchstens 240 (Stadt-Geschichte, ca. 55 s)")
    elif spec.get("format") == "wahr":   # Rezept „Wahre Geschichte“ (seit 08.12.2026): 30, 45 oder 60 s, ein Shot je Segment
        if not 5 <= len(segs) <= 15:
            errs.append(f"{len(segs)} Segmente, erlaubt sind 5 bis 15 (Wahre Geschichte, ein Shot je Segment)")
        if words > 230:
            errs.append(f"{words} Wörter, höchstens 230 (Wahre Geschichte, ca. 60 s)")
        if spec.get("dauer") not in learn.WAHR_DAUER:
            errs.append("Wahre Geschichte: Feld dauer fehlt (30, 45 oder 60)")
        w = spec.get("wahr") or {}
        if not w.get("fakten") or not w.get("erfunden"):
            errs.append("Wahre Geschichte: Feld wahr mit fakten und erfunden fehlt (Fakten und Ausgedachtes trennen)")
        if len(spec.get("quellen") or []) < 2:
            errs.append("Wahre Geschichte: mindestens 2 Quellen in quellen")
    else:
        if not 6 <= len(segs) <= 12:
            errs.append(f"{len(segs)} Segmente, erlaubt sind 6 bis 12")
        if words > 95:
            errs.append(f"{words} Wörter, höchstens 95 (kurz halten, sonst springen die Leute ab)")

    def fig(f, where):
        if not isinstance(f, dict):
            return
        if f.get("farbe") and f["farbe"] not in COLORS:
            errs.append(f"{where}: Farbe {f['farbe']}")
        if f.get("hut") and f["hut"] not in HATS:
            errs.append(f"{where}: Hut {f['hut']}")
        for key, ok in (("haare", HAIRS), ("haarfarbe", HAIR_COLORS), ("bart", BEARDS), ("statur", BUILDS), ("beruf", JOBS)):
            if f.get(key) and f[key] not in ok:
                errs.append(f"{where}: {key} {f[key]}, erlaubt: {', '.join(sorted(ok))}")

    fig(spec.get("figur"), "figur")
    if spec.get("stimmung") and spec["stimmung"] not in MOODS_VIDEO:
        errs.append(f"Stimmung {spec['stimmung']}, erlaubt: {', '.join(sorted(MOODS_VIDEO))}")
    if spec.get("aufbau") and spec["aufbau"] not in learn.LAYOUTS:
        errs.append(f"Aufbau {spec['aufbau']}, erlaubt: {', '.join(learn.LAYOUTS)}")
    if spec.get("abo") and spec["abo"] not in learn.ABO_MODES:
        errs.append(f"Abo-Aufruf {spec['abo']}, erlaubt: {', '.join(learn.ABO_MODES)}")
    if spec.get("tempo") and spec["tempo"] not in learn.TEMPOS:
        errs.append(f"Tempo {spec['tempo']}, erlaubt: {', '.join(learn.TEMPOS)}")
    # pausierte Stile (spannung, leicht, drop; Test Beat gegen Phonk seit 30.11.) bleiben im Skript erlaubt
    music_ok = {m for ms in learn.MUSIC_FOR_MOOD.values() for m in ms} | {"spannung", "leicht", "drop"}
    if spec.get("musik") and spec["musik"] not in music_ok:
        errs.append(f"Musik {spec['musik']}, erlaubt: {', '.join(sorted(music_ok))}")
    if spec.get("uebergang") and spec["uebergang"] not in learn.CARTOON_TRANSITIONS:
        errs.append(f"Übergang {spec['uebergang']}, erlaubt: {', '.join(learn.CARTOON_TRANSITIONS)}")
    if spec.get("kino") and spec["kino"] not in learn.KINO_LOOKS:
        errs.append(f"Kino-Look {spec['kino']}, erlaubt: {', '.join(learn.KINO_LOOKS)}")
    if spec.get("rhythmus") and spec["rhythmus"] not in learn.RHYTHMS:
        errs.append(f"Rhythmus {spec['rhythmus']}, erlaubt: {', '.join(learn.RHYTHMS)}")
    if spec.get("dopamin") and spec["dopamin"] not in learn.DOPAMIN:
        errs.append(f"Dopamin-Loop {spec['dopamin']}, erlaubt: {', '.join(learn.DOPAMIN)}")
    if spec.get("halten") and spec["halten"] not in learn.HOLDS:
        errs.append(f"Dranbleiben {spec['halten']}, erlaubt: {', '.join(learn.HOLDS)}")
    if spec.get("welt") and spec["welt"] not in WORLDS:
        errs.append(f"Welt {spec['welt']}, erlaubt: {', '.join(sorted(WORLDS))}")
    if spec.get("stimme") and spec["stimme"] not in make_short.VOICES:
        errs.append(f"Stimme {spec['stimme']}, erlaubt: {', '.join(make_short.VOICES)}")
    for i, seg in enumerate(segs, 1):
        sc = seg.get("szene")
        if not isinstance(sc, dict):
            errs.append(f"Segment {i}: Feld szene fehlt")
            continue
        typ = sc.get("typ")
        flat = spec.get("welt") == "flach"
        if typ not in TYPES and not (flat and typ in FLAT_TYPES):
            errs.append(f"Segment {i}: Typ {typ}" + (" (gibt es nur in der flachen Welt)" if typ in FLAT_TYPES else ""))
        if flat:
            errs += flat_errors(sc, i)
        if sc.get("ort") and sc["ort"] not in PLACES:
            errs.append(f"Segment {i}: Ort {sc['ort']}")
        if sc.get("gefuehl") and sc["gefuehl"] not in MOODS:
            errs.append(f"Segment {i}: Gefühl {sc['gefuehl']}")
        if sc.get("aktion") and sc["aktion"] not in ACTIONS:
            errs.append(f"Segment {i}: Aktion {sc['aktion']}")
        if sc.get("aktion") in BLOCK_ACTIONS and spec.get("welt") != "block":
            errs.append(f"Segment {i}: Aktion {sc['aktion']} gibt es nur in der Blockwelt")
        if sc.get("wetter") and sc["wetter"] not in WEATHER:
            errs.append(f"Segment {i}: Wetter {sc['wetter']}")
        m = sc.get("monster")
        if m and m not in MONSTERS and len(m) > 4:  # sonst ein einzelnes Emoji
            errs.append(f"Segment {i}: Monster {m}")
        if typ == "titel" and not (sc.get("serie") or sc.get("text")):
            errs.append(f"Segment {i}: titel braucht serie")
        fig(sc.get("figur"), f"Segment {i}")
        if sc.get("licht") and sc["licht"] not in ("tag", "nacht"):
            errs.append(f"Segment {i}: Licht {sc['licht']}, erlaubt: tag, nacht")
        fig(sc.get("zweite"), f"Segment {i} zweite")
        if typ == "zahl" and not isinstance(sc.get("zahl"), (int, float)):
            errs.append(f"Segment {i}: zahl muss eine Zahl sein")
        if typ == "jahr" and not sc.get("jahr"):
            errs.append(f"Segment {i}: jahr fehlt")
        if typ in ("liste", "akte") and not 2 <= len(sc.get("punkte") or []) <= 4:
            errs.append(f"Segment {i}: {typ} braucht 2 bis 4 punkte")
        for p in sc.get("punkte") or []:
            if len(str(p)) > 22:
                errs.append(f"Segment {i}: Punkt länger als 22 Zeichen")
        if typ == "vergleich" and not (sc.get("links") and sc.get("rechts")):
            errs.append(f"Segment {i}: vergleich braucht links und rechts")
        if typ == "objekt" and not sc.get("objekt"):
            errs.append(f"Segment {i}: objekt (Emoji) fehlt")
        tiere = sc.get("tiere")
        if tiere is not None:
            if not isinstance(tiere, list) or len(tiere) > 5:
                errs.append(f"Segment {i}: tiere braucht eine Liste mit höchstens 5 Tieren")
            else:
                for t in tiere:
                    art, akt = (t, None) if isinstance(t, str) else ((t or {}).get("art"), (t or {}).get("aktion"))
                    if art not in ANIMALS:
                        errs.append(f"Segment {i}: Tier {art}, erlaubt: {', '.join(sorted(ANIMALS))}")
                    if akt and akt not in ANIMAL_ACTS:
                        errs.append(f"Segment {i}: Tier-Aktion {akt}, erlaubt: {', '.join(sorted(ANIMAL_ACTS))}")
        if sc.get("sitzt") and (typ != "modell" or sc.get("modell") not in SEAT_MODELS):
            errs.append(f"Segment {i}: sitzt geht nur in Szene modell mit {', '.join(sorted(SEAT_MODELS))}")
        if typ == "modell":
            if spec.get("welt") != "block":
                errs.append(f"Segment {i}: modell gibt es nur in der Blockwelt")
            errs += model_errors(sc.get("modell", ""), f"Segment {i}")
            if sc.get("bewegung") and sc["bewegung"] not in MOVES:
                errs.append(f"Segment {i}: Bewegung {sc['bewegung']}, erlaubt: {', '.join(sorted(MOVES))}")
            if sc.get("blick") and sc["blick"] not in VIEWS:
                errs.append(f"Segment {i}: Blick {sc['blick']}, erlaubt: {', '.join(sorted(VIEWS))}")
        who = seg.get("sagt")
        if who:
            if who not in SPEAKERS:
                errs.append(f"Segment {i}: sagt {who}, erlaubt: held, zweite")
            elif who == "zweite" and not (typ == "zwei" or (typ == "modell" and sc.get("zweite"))):
                errs.append(f"Segment {i}: sagt zweite braucht eine zweite Figur (Szene zwei oder modell mit zweite)")
            if len(str(seg.get("text", "")).replace("*", "")) > 70:
                errs.append(f"Segment {i}: ein gesprochener Satz einer Figur ist höchstens 70 Zeichen lang (Sprechblase)")
        if len(str(sc.get("chat") or "")) > 40:
            errs.append(f"Segment {i}: chat länger als 40 Zeichen")
        for k in ("text", "tafel"):
            if len(str(sc.get(k) or "")) > 22:
                errs.append(f"Segment {i}: {k} länger als 22 Zeichen")
    return errs


def mood(spec):
    """Stimmung des Videos: aus dem Skript, sonst nach Thema (Horror ist gruselig, sonst mysteriös)."""
    return learn.cartoon_mood(spec)


def word_times(segments, timings, lang="de"):
    """Wort-Zeiten für die Untertitel: jeder Satz bekommt seine Zeit, die Wörter teilen sie nach Länge.
    Deutsche Zahlwörter werden als Ziffern gezeigt; englische Skripte (EN-Kanal) bleiben, wie sie sind."""
    show = numerals.display_word if lang == "de" else (lambda w: w)
    words = []
    for li, (seg, (s0, s1)) in enumerate(zip(segments, timings)):
        toks = re.sub(r"\*([^*]+)\*", lambda m: " ".join("*" + x for x in m.group(1).split()), seg["text"]).split()
        weights = [len(re.sub(r"\W", "", w)) + 2 + (4 if re.search(r"[,.:;?!]$", w) else 0) for w in toks]
        total, acc = sum(weights) or 1, 0
        for w, x in zip(toks, weights):
            st = s0 + (s1 - s0) * acc / total
            acc += x
            words.append({"w": show(w.replace("*", "")), "s": round(st, 3), "line": li, "k": "*" in w})
    for i, w in enumerate(words):
        nxt = words[i + 1]["s"] if i + 1 < len(words) else timings[-1][1]
        w["e"] = round(min(nxt, w["s"] + 1.2), 3)
    return words


def layout(spec):
    """"spannung" (Herzschlag + Countdown, Test) oder None (normal). Lange Videos immer normal."""
    return "spannung" if spec.get("aufbau") == "spannung" and not is_long(spec) else None


# Tempo "schnell": Stimme NICHT schneller (Julius 21.11.2026: „die Stimme muss klarer sein“), dafür kurze Atempause
# zwischen den Sätzen, damit jedes Wort ankommt. Das Tempo kommt aus den Schnitten, nicht aus der Stimme.
FAST_PAUSE = 0.12
# „In dieser Stadt“-Geschichten (seit 06.12.2026, Julius' Pakete in-this-town-story-skill, roblox-in-this-town, in-this-town-3d):
# die Hits sprechen ca. 4,4 Wörter pro Sekunde (244 bis 282 pro Minute), unsere Stimme sonst ca. 3,3. Darum schneller und kürzere Pausen.
STADT_SPEED = 0.8


def head_style(spec):
    """„rund“ = große weiße Rundköpfe mit dicker Kontur in der gemalten Welt, sonst Würfelkopf.

    Seit 12.12.2026 (Julius: „jedes unserer Videos, die wir posten, soll so aussehen“) bekommen alle Blockwelt-Shorts
    den Rundkopf-Look, wenn die App ihn setzt (`"kopf": "rund"` aus dem Look, Schalter `rundkopf_alle`).
    `"figur": {"kopf": "wuerfel"}` im Skript behält den alten Würfelkopf."""
    fig = spec.get("figur") if isinstance(spec.get("figur"), dict) else {}
    if fig.get("kopf") == "wuerfel":
        return None
    if spec.get("format") == "wahr" or fig.get("kopf") == "rund":
        return "rund"
    if spec.get("kopf") == "rund" and spec.get("welt") == "block":
        return "rund"
    return None


def stadt_story(spec):
    """Stadt-Geschichte als Short (nicht als langes Video)."""
    return spec.get("format") == "stadt" and not is_long(spec)
FAST_VOICE = "klar"   # Thorsten-high: die deutlichste Stimme


def fast(spec):
    """Tempo "schnell" (Test seit 21.11.2026): Schnitt alle ca. 1,3 s, flottere Stimme. Lange Videos nie."""
    return spec.get("tempo") == "schnell" and not is_long(spec)


def rising(spec):
    """Schnitt-Rhythmus "steigernd": nur Shorts mit Tempo "normal" (schnell hat eigene Schnitte), nie lange Videos."""
    return spec.get("rhythmus") == "steigernd" and not fast(spec) and not is_long(spec)


STICKERS = {"neugierig": "🤯", "gruselig": "😱", "mysterioes": "🤔", "warm": "🥹"}   # Reaktions-Sticker je Stimmung


def dopamin(spec):
    """Dopamin-Loop an? (Aha-Zähler und Loop-Naht, seit 06.12.2026, gelernt). Lange Videos nie."""
    return spec.get("dopamin") == "an" and not is_long(spec)


def aha_times(spec, timings):
    """Zeitpunkte für den Aha-Zähler: die *Schlüsselwörter* (2 bis 4), sonst keiner (ein Zähler mit 1 Punkt belohnt nichts)."""
    return make_short.aha_hits(spec["segments"], timings) if dopamin(spec) else []


def abo(spec):
    """Abo-Aufruf dieses Shorts: ("gesprochen" | "eingeblendet", Satz) oder (None, None). Lange Videos nie."""
    mode, line = spec.get("abo"), spec.get("abo_text")
    if is_long(spec) or mode not in ("gesprochen", "eingeblendet") or not line:
        return None, None
    if mode == "gesprochen" and str(spec.get("ende", "")).lower() == "loop":
        mode = "eingeblendet"   # beim Loop kein Satz nach dem offenen Schluss
    return mode, line


def plan(spec, timings, total, cta_at=None):
    segs = spec["segments"]
    fx = spec.get("effekte") if spec.get("effekte") in ("stark", "voll") and not is_long(spec) and make_short.accent_time(timings) else None
    scenes = []
    for i, seg in enumerate(segs):
        sc = dict(seg.get("szene") or {"typ": "objekt", "objekt": seg.get("emoji") or "❓"})
        sc.setdefault("ort", spec.get("ort") or "feld")
        sc["start"] = 0.0 if i == 0 else round(timings[i][0], 3)
        sc["end"] = round(timings[i + 1][0], 3) if i + 1 < len(segs) else round(total, 3)
        scenes.append(sc)
    for sc in scenes:  # gleiche Figur im ganzen Video, wenn die Szene nichts anderes sagt
        sc.setdefault("figur", spec.get("figur") or {"farbe": "rot"})
    if head_style(spec) == "rund":
        for seg, sc in zip(segs, scenes):   # was der Satz erzählt, macht die Figur auch (cartoon/web/spiel.js)
            t = tat(seg.get("text"), sc)
            if t:
                sc["tat"] = t
    rede = []   # Sätze, die eine Figur selbst sagt: in der Blockwelt als Sprechblase statt Untertitel
    for i, (seg, sc) in enumerate(zip(segs, scenes)):
        if seg.get("sagt") in SPEAKERS and spec.get("welt") == "block" and sc.get("typ") in TALK_TYPES:
            sc["rede"] = {"wer": seg["sagt"], "text": re.sub(r"\*", "", seg["text"]).strip()}
            rede.append(i)
    return {"scenes": scenes, "words": word_times(segs, timings, spec.get("language") or "de"), "dur": round(total, 3), "stimmung": mood(spec),
            "rede": rede,
            "welt": spec.get("welt") or "strich", "figur": spec.get("figur") or {},  # "block": 3D-Blockwelt
            "kopf": head_style(spec),   # "rund": große weiße Rundköpfe (Format „Wahre Geschichte“, seit 08.12.2026)
            "wide": is_long(spec),  # lange Videos: Querformat 1920x1080
            # Soundeffekte "stark": Bild-Stoß mit kurzem Aufblitzen auf der Auflösung
            "punch": make_short.accent_time(timings) if fx else None,
            "fx": spec.get("effekte") if fx else None,
            # Stufe "voll": Zoom auf Schlüsselwörtern, langsamer Kamera-Zug, Reaktions-Sticker auf der Auflösung
            "hits": make_short.key_hits(segs, timings) if fx == "voll" else [],
            "sticker": (spec.get("sticker") or STICKERS.get(mood(spec), "🤯")) if fx == "voll" else None,
            # Test Spannung: Herzschlag-Puls und Countdown bis zur Auflösung
            "aufbau": layout(spec),
            "reveal": make_short.accent_time(timings) if layout(spec) == "spannung" else None,
            "beats": audio.tension_beats(make_short.accent_time(timings)) if layout(spec) == "spannung" else [],
            # Test Tempo "schnell": Zwischenschnitte (gleiche Zeiten wie die Snaps im Ton)
            "tempo": "schnell" if fast(spec) else "normal",
            "stadt": stadt_story(spec),   # Stadt-Geschichte: Held groß ab dem ersten Bild, kein Kran von oben
            "cuts": make_short.fast_cuts(timings, total) if fast(spec) else [],
            # Test Abo-Aufruf: Abo-Knopf mit Satz am Ende (gesprochen ab cta_at, sonst ca. 2,6 s vor Schluss)
            "abo": abo_plan(spec, timings, total, cta_at),
            # Vorbild-Taktiken (Test seit 25.11.2026): Übergang zwischen den Szenen und Dranbleib-Element
            "uebergang": spec.get("uebergang") if spec.get("uebergang") in learn.CARTOON_TRANSITIONS and not is_long(spec) else "whip",
            "halten": spec.get("halten") if spec.get("halten") in learn.HOLDS and not is_long(spec) else "ohne",
            # Schnitt-Rhythmus "steigernd" (seit 06.12.2026, Editkin): Einstellungen werden bis zur Auflösung schneller und näher
            "rhythmus": "steigernd" if rising(spec) else "gleich",
            "rcuts": make_short.crescendo_cuts(timings, total) if rising(spec) else [],
            # Kino-Look der Blockwelt (seit 06.12.2026): Himmel, Berge, Gegenlicht, Staub, Filmfarben (block3d.js)
            # Dopamin-Loop (seit 06.12.2026): Aha-Zähler oben rechts, bei Loop-Shorts eine Naht ohne Bruch
            "dopamin": "an" if dopamin(spec) else "aus",
            "aha": aha_times(spec, timings),
            "loop": str(spec.get("ende", "")).lower() == "loop" and not is_long(spec),
            "kino": spec["kino"] if spec.get("kino") in learn.KINO_LOOKS and spec.get("welt") == "block" and not is_long(spec) else "normal",
            "frage": question(spec) if not is_long(spec) else None,
            "aufloesung": make_short.accent_time(timings) or (round(timings[-1][0], 3) if timings else None)}


# Bewegung aus dem Satz (seit 23.12.2026): steht im Skript keine oder nur eine allgemeine Aktion, macht die Figur, was erzählt wird.
# Nur eindeutige Verben (deutsch und englisch), das erste passende gewinnt. Die Aktionen stehen in cartoon/web/spiel.js (AKT).
TATEN = [
    ("schlaeft", r"schl[aä]f(e|st|t|en)|schlief\w*|eingeschlafen|einschl[aä]f\w*|sleeps?|asleep|sleeping"),
    ("gaehnt", r"g[aä]hn\w*|hundem[uü]de|todm[uü]de|yawn\w*"),
    ("trinkt", r"trink\w*|trank\w*|getrunken|drinks?|drinking|drank"),
    ("isst", r"isst|iss|esse|essen|a[sß]en?|gegessen|bei[sß]{1,2}t|bei[sß]{1,2}en|kau(e|st|t|en)|schluck(e|st|t|en)|eats?|eating|ate|bites?|chews?"),
    ("weint", r"wein(e|st|t|te|ten)|geweint|cr(ies|ying|ied)"),
    ("lacht", r"lach(e|st|t|te|ten|en)|gelacht|kicher\w*|laugh\w*|giggl\w*"),
    ("ruft", r"ruf(e|st|t|en)|rief\w*|schrei(e|st|t|en)|schrie\w*|br[uü]ll\w*|shouts?|shouted|yell\w*|screams?|screamed"),
    ("lauscht", r"h[oö]r(e|st|t|en|te|test|ten)|lausch\w*|hears?|heard|listens?|listening"),
    ("wirft", r"wirfst?|wirft|werfen?|warf\w*|geworfen|throws?|threw"),
    ("traegt", r"tr[aä]g(e|st|t|en)|trug\w*|schlepp\w*|bring(e|st|t|en)|brachte\w*|carr(y|ies|ied)|brings?|brought"),
    ("stemmt", r"heb(e|st|t|en)|hob\w*|stemm\w*|lifts?|lifted"),
    ("schiebt", r"schieb(e|st|t|en)|schob\w*|dr[uü]ck(e|st|t|en|te|ten)|push(es|ed)?"),
    ("graebt", r"gr[aä]b(e|st|t|en)|grub\w*|buddel\w*|schaufel(n|t|te)|digs?|digging|dug"),
    ("liest", r"lies|liest|lesen|las|lasen|gelesen|bl[aä]tter(t|te|n)|reads?|reading"),
    ("tippt", r"tipp(e|st|t|te|en)|schreib(e|st|t|en)|schrieb\w*|types?|typing|writes?|wrote"),
    ("zaehlt", r"z[aä]hl(e|st|t|te|ten|en)|gez[aä]hlt|counts?|counted|counting"),
    ("sucht", r"such(e|st|t|te|ten|en)|gesucht|search\w*|looks? for"),
    ("wischt", r"schwitz\w*|putz(e|st|t|te|en)|wisch\w*|sweat\w*|wipes?"),
    ("zittert", r"zitter\w*|frier(e|st|t|en)|fror\w*|bibber\w*|shiver\w*|freez(e|es|ing)"),
    ("kratzt", r"kratz(e|st|t|te|en)|juck(t|te|en)|scratch\w*|itch\w*"),
    ("klatscht", r"klatsch\w*|applaus|claps?|clapped"),
    ("geht", r"geh(e|st|t|en)|ging\w*|lauf(e|en)|l[aä]uf(st|t)|spazier\w*|walks?|walked|walking"),
]
ALLGEMEIN = {None, "", "steht", "zeigt"}   # sagt nichts über die Handlung


def tat(text, sc):
    """Aktion der Hauptfigur, die zum Satz passt, oder None. Eine echte Aktion im Skript (rennt, jubelt …) geht immer vor."""
    import re
    if sc.get("typ") not in ("figur", "zwei", "gruppe", "objekt", "raetsel") or sc.get("aktion") not in ALLGEMEIN:
        return None
    t = re.sub(r"\*", "", str(text or "")).lower()
    funde = [(m.start(), a) for a, muster in TATEN for m in [re.search(r"\b(?:" + muster + r")\b", t)] if m]
    funde = [f for f in funde if not re.search(r"\b(nicht|nie|niemand|kein\w*|never|nobody|not)\b", t[max(0, f[0] - 25):f[0] + 25])]
    a = min(funde)[1] if funde else None
    return a if a != "geht" or sc.get("typ") == "figur" else None


def question(spec):
    """Die Frage des Videos für das Dranbleib-Element „Frage oben“: der Titel ohne Emoji, höchstens 52 Zeichen (zwei Zeilen)."""
    import re
    t = re.sub(r"[^\w\s?!.,:;'’„“\"%-]", "", str(spec.get("title") or ""), flags=re.UNICODE).strip()
    t = re.sub(r"\s+", " ", t).rstrip(".!")
    if len(t) > 52:
        cut = t[:52].rsplit(" ", 1)[0]
        t = cut + " …" if cut else t[:52]
    return t or None


def abo_plan(spec, timings, total, cta_at=None):
    mode, line = abo(spec)
    if not mode:
        return None
    start = cta_at if mode == "gesprochen" and cta_at is not None else make_short.badge_time(timings, total)
    return {"mode": mode, "text": line.rstrip("."), "start": round(start, 3),
            "loop": str(spec.get("ende", "")).lower() == "loop"}


def stage(p, folder):
    """Legt die Seite mit dem Plan in einen eigenen Ordner."""
    shutil.copytree(WEB, folder, dirs_exist_ok=True)
    emoji_font = os.path.join(HERE, "fonts", "NotoColorEmoji.ttf")
    shutil.copy(emoji_font, os.path.join(folder, "fonts", "NotoColorEmoji.ttf"))
    with open(os.path.join(folder, "plan.js"), "w", encoding="utf-8") as f:
        f.write("const PLAN=" + json.dumps(p, ensure_ascii=False) + ";")


def open_page(folder, wide=False):
    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()
    browser = pw.chromium.launch(**({"executable_path": CHROME} if CHROME else {}),
                                 args=["--allow-file-access-from-files", "--no-sandbox", "--use-angle=swiftshader",
                                       "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])  # WebGL für 3D-Szenen
    page = browser.new_page(viewport={"width": 1920, "height": 1080} if wide else {"width": 1080, "height": 1920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("file://" + os.path.join(folder, "index.html"))
    page.wait_for_function("window.READY === true", timeout=20000)
    page.evaluate("async () => { await document.fonts.load('700 40px Poppins'); await document.fonts.load('40px CEmoji', '🦈'); }")
    if errors:
        browser.close()
        pw.stop()
        raise RuntimeError("Cartoon-Seite hat einen Fehler: " + errors[0])
    return pw, browser, page


def frames(page, times=None):
    """Gibt JPEG-Bilder zurück: alle Bilder des Videos oder nur die zu den Zeiten (Sekunden)."""
    total = page.evaluate("window.TOTAL_FRAMES")
    todo = [round(t * FPS) for t in times] if times else range(total)
    for f in todo:
        data = page.evaluate("f => { renderFrame(f); return grab(.9); }", min(f, total - 1))
        yield base64.b64decode(data.split(",", 1)[1])


def build_video(spec, out_dir, tts, stock_key=None, info=None):
    """Wie make_short.build_video, nur mit Cartoon-Bild. Gibt (mp4, dauer, satz-zeiten) zurück."""
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(out_dir, f"{spec['slug']}.wav")
    mp4 = os.path.join(out_dir, f"{spec['slug']}.mp4")
    timings, total = make_short.synthesize(tts, spec["segments"], wav, seed=sum(map(ord, spec["slug"])),
                                           speed=(spec.get("voice_speed") or make_short.SPEED) * (0.9 if is_long(spec) else STADT_SPEED if stadt_story(spec) or spec.get("format") == "wahr" else 1),
                                           voice=spec.get("stimme") or "erzaehler", mood=mood(spec), pause=FAST_PAUSE if fast(spec) or stadt_story(spec) or spec.get("format") == "wahr" else PAUSE,
                                           effects=None if is_long(spec) else spec.get("effekte"),
                                           layout=layout(spec), tempo=spec.get("tempo") if fast(spec) else None,
                                           cta=abo(spec)[1] if abo(spec)[0] == "gesprochen" else None,
                                           music=None if is_long(spec) else spec.get("musik"),
                                           badge=abo(spec)[0] == "eingeblendet", rewards=dopamin(spec))
    pause = FAST_PAUSE if fast(spec) else PAUSE
    cta_at = timings[-1][1] + pause if abo(spec)[0] == "gesprochen" else None
    total += make_short.TAIL
    if info is not None:
        info["stock"] = []
    with tempfile.TemporaryDirectory(prefix="cartoon-") as tmp:
        p = plan(spec, timings, total, cta_at)
        stage(p, tmp)
        pw, browser, page = open_page(tmp, p["wide"])
        try:
            ff = subprocess.Popen([
                "ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg",
                "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast" if is_long(spec) else "medium",
                "-crf", "20" if is_long(spec) else "19", "-profile:v", "high",
                "-g", str(FPS * 2), "-pix_fmt", "yuv420p", "-af", make_short.AUDIO_FILTER, "-ar", "48000",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4,
            ], stdin=subprocess.PIPE)
            for jpg in frames(page):
                ff.stdin.write(jpg)
            ff.stdin.close()
            if ff.wait() != 0:
                raise RuntimeError("ffmpeg konnte das Cartoon-Video nicht erstellen")
        finally:
            browser.close()
            pw.stop()
    os.remove(wav)
    return mp4, total, timings


def render_thumbnail(spec, path, width=360):
    """Vorschaubild: erste Szene nach 0,9 s, mit geschätzten Zeiten (ohne Stimme)."""
    from PIL import Image
    import io

    timings, total = make_short.estimated_timings(spec)
    with tempfile.TemporaryDirectory(prefix="cartoon-") as tmp:
        p = plan(spec, timings, total)
        stage(p, tmp)
        pw, browser, page = open_page(tmp, p["wide"])
        try:
            jpg = next(frames(page, [0.9]))
        finally:
            browser.close()
            pw.stop()
    img = Image.open(io.BytesIO(jpg)).convert("RGB")
    img.resize((width, int(width * img.height / img.width)), Image.LANCZOS).save(path, "JPEG", quality=84)


def stills(spec, times, out_dir):
    """Einzelbilder zum Prüfen (ohne Stimme, mit geschätzten Zeiten)."""
    os.makedirs(out_dir, exist_ok=True)
    timings, total = make_short.estimated_timings(spec)
    with tempfile.TemporaryDirectory(prefix="cartoon-") as tmp:
        p = plan(spec, timings, total)
        stage(p, tmp)
        pw, browser, page = open_page(tmp, p["wide"])
        try:
            paths = []
            for t, jpg in zip(times, frames(page, times)):
                p = os.path.join(out_dir, f"still_{t:05.2f}.jpg")
                open(p, "wb").write(jpg)
                paths.append(p)
            return paths
        finally:
            browser.close()
            pw.stop()


if __name__ == "__main__":
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    if len(sys.argv) > 2 and sys.argv[2] == "--check":
        bad = {s["slug"]: validate(s) for s in (data if isinstance(data, list) else [data])}
        bad = {k: v for k, v in bad.items() if v}
        print(json.dumps(bad, ensure_ascii=False) if bad else "ok")
        sys.exit(1 if any(bad.values()) else 0)
    tts = make_short.load_tts()
    for s in data if isinstance(data, list) else [data]:
        path, dur, _ = build_video(s, sys.argv[2], tts)
        print(f"{path}  {dur:.1f}s")
