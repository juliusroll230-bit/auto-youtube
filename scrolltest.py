"""Scroll-Test: zehn gedachte Zuschauer schauen ein Skript Sekunde für Sekunde und sagen, wann sie wegwischen.

Idee aus Julius' Skill „scroll-test“ (12.12.2026, Julius: „kannst du das mit einbauen und die videos besser machen“).
Übernommen ist nur das Vorgehen, kein Text:
1. Das Skript als Zeitleiste nach Sekunden (ca. 2,7 Wörter pro Sekunde, Stadt/Wahr ca. 4, Sekunde 0 bis 3 = Haken).
2. Zehn Zuschauer, nicht zehn Wunsch-Zuschauer: 3 ideale, 3 aus der Nähe, 2 zufällige Wischer, 1 Skeptiker, 1 Fan.
3. Jeder schaut allein und sagt: Sekunde, an der er wegwischt (oder „bis zum Ende“), was gerade lief, warum.
4. Ein Moderator zählt: weg bis 3 s, weg bis 10 s, bis zum Ende, Median. Ein Grund von 3+ Zuschauern ist ein Befund.

Ehrlich: Das hier ist eine Probe, keine Vorhersage. Dieses Modul spielt die zehn Zuschauer mit festen Faustregeln
(jeder hat eigene Geduld und eigene Auslöser), darum gilt es sofort für alle alten Skripte, und der Lernmodus kann
unter „Scroll-Test (Panel)“ prüfen, ob das Panel zu den echten Aufrufen passt (Schritt „nach dem Posten“ des Skills).
Für die tägliche Aufgabe spielt Claude die Zuschauer zusätzlich selbst (`--rollen` gibt Zeitleiste und Rollen aus).
Ohne Abhängigkeiten außer viral/nische, damit es auch in GitHub Actions läuft.

    python3 scrolltest.py seed/0500-x.json [weitere.json]     Panel, Befunde und Fixes
    python3 scrolltest.py --rollen seed/0500-x.json           Zeitleiste + 10 Rollen zum Selberspielen
"""
import json
import statistics
import sys

import viral

WPS = 2.7            # Wörter pro Sekunde (normale Stimme mit kurzen Pausen)
WPS_FAST = 4.0       # Stadt und Wahre Geschichte werden schneller gesprochen (cartoon.STADT_SPEED)
HOOK_END = 3.0       # Sekunde 0 bis 3 ist der Haken

# Wer sitzt im Panel. Geduld = so viele Sätze am Stück ohne Belohnung, bevor er geht.
# Auslöser: start (schwacher Anfang), lang1 (erster Satz zu lang), statisch (erste Szene steht),
# aussage (Einstieg ohne Frage/Lücke), beweis (keine echte Zahl bis ca. 8 s), frueh (Antwort zu früh),
# mitte (keine zweite Schleife bis ca. 65 %), langsatz (Satz über 18 Wörter), lang (Video über 50 s),
# haken (Haken hat weniger als 3 von 4 Stärken), zaeh (Video über 40 s: wer wenig Geduld hat, geht bei ca. 35 s).
PANEL = [
    ("ideal-1", "ideal", 4, {"frueh", "lang"}),
    ("ideal-2", "ideal", 4, {"frueh", "mitte"}),
    ("ideal-3", "ideal", 5, {"frueh"}),
    ("nah-1", "nah", 2, {"aussage", "mitte", "lang"}),
    ("nah-2", "nah", 2, {"start", "langsatz", "zaeh"}),
    ("nah-3", "nah", 3, {"aussage", "frueh", "haken"}),
    ("wischer-1", "wischer", 1, {"start", "lang1", "statisch", "langsatz", "lang", "haken", "zaeh"}),
    ("wischer-2", "wischer", 1, {"start", "lang1", "aussage", "lang", "haken", "zaeh"}),
    ("skeptiker", "skeptiker", 2, {"aussage", "beweis", "frueh", "start", "zaeh"}),
    ("fan", "fan", 6, set()),
]

# Wer die Zuschauer sind, je Video-Typ (nur für die Anzeige und für --rollen)
PROFILE = {
    "erklaer": {
        "ideal": ["Schülerin, 15, schaut abends Wissens-Shorts und will einen Aha-Moment",
                  "Pendler, 28, liebt „Was passiert, wenn …?“, hat gerade ein Körper-Video gesehen",
                  "Mutter, 40, schaut Fakten, die sie beim Essen erzählen kann"],
        "nah": ["Gamer, 17, schaut eigentlich Spiele-Clips", "Studentin, 22, scrollt nach Lifehacks",
                "Rentner, 66, mag Dokus, findet Shorts zu hektisch"],
    },
    "geschichte": {
        "ideal": ["Mädchen, 13, liebt kurze warme Geschichten", "Vater, 38, schaut Storytime vor dem Schlafen",
                  "Azubi, 19, mag Wendungen am Schluss"],
        "nah": ["Schüler, 14, schaut eher lustige Memes", "Frau, 30, sucht Rezepte", "Mann, 50, will nur Nachrichten"],
    },
    "witz": {
        "ideal": ["Schüler, 12, liebt „In dieser Stadt“-Memes", "Schülerin, 16, teilt lustige Shorts in der Gruppe",
                  "Student, 20, mag absurden Humor"],
        "nah": ["Mädchen, 11, schaut Tier-Videos", "Mann, 35, schaut Fußball-Clips", "Frau, 45, schaut Kochvideos"],
    },
}
REST = {"wischer": ["scrollt im Bus ohne Ziel, hat gerade einen Tanz-Clip gesehen",
                    "liegt im Bett, Daumen fliegt, hat gerade Werbung weggewischt"],
        "skeptiker": ["hat solche KI-Erklär-Shorts schon hundertmal gesehen und will Beweise"],
        "fan": ["liebt das Thema und schaut fast alles dazu"]}

REASONS = {
    "start": "Die ersten Wörter ziehen nicht, sieht aus wie Anlauf.",
    "lang1": "Erster Satz zu lang, ich weiß nach 3 Sekunden nicht, worum es geht.",
    "statisch": "Erstes Bild steht still, nichts passiert.",
    "aussage": "Klingt wie eine Feststellung, keine Frage, kein Rätsel. Warum bleiben?",
    "beweis": "Noch keine echte Zahl, das kann jeder behaupten.",
    "frueh": "Die Antwort kam schon, mehr brauche ich nicht.",
    "mitte": "Nichts Neues mehr, ich ahne den Rest.",
    "langsatz": "Ein langer Satz, das Bild bleibt ewig gleich.",
    "lang": "Zu lang für einen Short.",
    "haken": "Der Anfang ist okay, aber nicht stark genug, um meinen Daumen zu stoppen.",
    "zaeh": "Gut, aber es zieht sich, nach einer halben Minute bin ich raus.",
    "trocken": "Mehrere Sätze ohne Überraschung, langweilig.",
}
FIXES = {
    "start": "Erstes Wort = stärkstes Wort (Zahl, „du“, Frage, Verbot). Anlauf wie „Es gibt“, „Das ist“ streichen.",
    "lang1": "Ersten Satz auf höchstens 10 Wörter kürzen, Rest in Satz 2.",
    "statisch": "Erste Szene mit Aktion (zeigt, rennt, zittert, schockiert) und erkennbarem Objekt.",
    "aussage": "Einstieg als Frage, Paradox oder offene Lage formulieren, deren Antwort erst hinten kommt.",
    "beweis": "Bis ca. Sekunde 6 eine echte, geprüfte Zahl bringen.",
    "frueh": "Das „weil/denn/deshalb“ nach hinten schieben (ab ca. 60 %), vorn nur zeigen, was passiert.",
    "mitte": "Bis ca. 65 % eine zweite Schleife öffnen („Aber dann …“, „Doch das Seltsamste …“).",
    "langsatz": "Satz über 18 Wörter teilen, jeder Teil mit eigener Szene.",
    "lang": "Kürzen: Shorts unter ca. 45 Sekunden halten.",
    "haken": "Haken mit allen 4 Stärken: höchstens 9 Wörter, starke ersten 3 Wörter, Frage/Zahl/Paradox, erstes Bild in Aktion mit Objekt.",
    "zaeh": "Unter ca. 35 Sekunden bleiben oder in der zweiten Hälfte öfter etwas einlösen.",
    "trocken": "Dort eine Zahl, ein *Schlüsselwort*, eine Wendung oder einen Satz einer Figur einbauen.",
}


def _group(spec):
    niche = str(spec.get("niche", "")).lower()
    if niche == "witz" or spec.get("format") == "stadt":
        return "witz"
    if niche == "erzählung":
        return "geschichte"
    return "erklaer"


def timeline(spec):
    """Liste je Satz: Start- und Endsekunde, Text, Szene (Typ, Aktion, Objekt/Text)."""
    wps = WPS_FAST if spec.get("format") in ("stadt", "wahr") else WPS
    out, t = [], 0.0
    for seg in spec.get("segments") or []:
        text = str(seg.get("text", "")).replace("*", "").strip()
        dur = max(1.0, len(text.split()) / wps)
        sz = seg.get("szene") or {}
        bild = " ".join(str(x) for x in (sz.get("typ"), sz.get("aktion"), sz.get("objekt") or sz.get("text") or sz.get("modell")) if x)
        out.append({"von": round(t, 1), "bis": round(t + dur, 1), "text": text, "bild": bild,
                    "sagt": seg.get("sagt"), "stern": "*" in str(seg.get("text", ""))})
        t += dur
    return out


def _events(spec, tl):
    """Wann welcher Auslöser greift: {auslöser: (sekunde, satznummer ab 0)}."""
    ev = {}
    if not tl:
        return ev
    texts = [x["text"] for x in tl]
    n, total = len(tl), tl[-1]["bis"]
    if viral.first_three(spec) is False:
        ev["start"] = (1.0, 0)
    if len(texts[0].split()) > 12:
        ev["lang1"] = (HOOK_END, 0)
    sz0 = (spec.get("segments") or [{}])[0].get("szene") or {}
    if sz0.get("typ") in ("figur", "zwei", "gruppe") and sz0.get("aktion") in (None, "steht"):
        ev["statisch"] = (1.5, 0)
    if viral.hook_type(spec) == "Aussage":
        ev["aussage"] = (2.0, 0)
    strong = sum([viral.first_three(spec) is not False, len(texts[0].split()) <= 9,
                  viral.hook_type(spec) not in ("Aussage", None),
                  sz0.get("typ") not in ("figur", "zwei", "gruppe") or (sz0.get("aktion") not in (None, "steht") and bool(sz0.get("objekt")))])
    if strong < 3:
        ev["haken"] = (2.5, 0)
    if total > 40 and spec.get("format") not in ("wahr", "stadt"):
        i = next((i for i, x in enumerate(tl) if x["bis"] >= 35), n - 1)
        ev["zaeh"] = (35.0, i)
    num = next((i for i, x in enumerate(texts) if viral.SPECIFIC.search(x)), None)
    if num is None or tl[num]["von"] > 6:
        i = next((i for i, x in enumerate(tl) if x["bis"] >= 6), n - 1)
        ev["beweis"] = (min(6.0, total), i)
    if spec.get("format") != "wahr":
        for i, x in enumerate(texts[1:int(n * 0.4) + 1], start=1):
            if viral.EARLY_ANSWER.search(x):
                ev["frueh"] = (tl[i]["bis"] + 1.0, i)
                break
    marks = viral.loop_marks(spec)
    if n >= 5 and not any(3 <= m <= max(3, round(n * 0.65)) for m in marks):
        i = min(n - 1, round(n * 0.65))
        ev["mitte"] = (tl[i]["von"], i)
    for i, x in enumerate(texts):
        if len(x.split()) > 18:
            ev["langsatz"] = (tl[i]["von"] + 3.0, i)
            break
    if total > 50 and spec.get("format") != "wahr":
        i = next((i for i, x in enumerate(tl) if x["bis"] >= 45), n - 1)
        ev["lang"] = (45.0, i)
    return ev


def _dry(spec, tl, patience):
    """Sekunde, an der jemand mit dieser Geduld wegen zu vieler Sätze ohne Belohnung geht (oder None)."""
    run = 0
    for i, x in enumerate(tl):
        if i == 0:
            continue   # der Haken zählt nicht als trocken, dafür gibt es eigene Auslöser
        reward = (x["stern"] or x["sagt"] or viral.SPECIFIC.search(x["text"]) or viral.SURPRISE.search(x["text"])
                  or x["text"].endswith("?"))
        run = 0 if reward else run + 1
        if run > patience:
            return x["bis"], i
    return None


def run(spec):
    """Das Faustregel-Panel. None für lange Videos."""
    if str(spec.get("laenge", "")).lower() == "lang":
        return None
    tl = timeline(spec)
    if not tl:
        return None
    total = tl[-1]["bis"]
    ev = _events(spec, tl)
    group = _group(spec)
    prof = PROFILE[group]
    count = {"ideal": 0, "nah": 0}
    viewers = []
    for name, kind, patience, triggers in PANEL:
        if kind in count:
            who = prof[kind][count[kind]]
            count[kind] += 1
        else:
            who = REST[kind][0 if name.endswith("1") or kind != "wischer" else 1]
        hits = [(sec, i, k) for k, (sec, i) in ev.items() if k in triggers]
        d = _dry(spec, tl, patience)
        if d:
            hits.append((d[0], d[1], "trocken"))
        if hits:
            sec, i, why = min(hits)
            viewers.append({"name": name, "art": kind, "wer": who, "weg": round(min(sec, total), 1),
                            "moment": tl[i]["text"], "satz": i + 1, "grund": why, "warum": REASONS[why]})
        else:
            viewers.append({"name": name, "art": kind, "wer": who, "weg": None, "moment": "", "satz": None,
                            "grund": None, "warum": "bis zum Ende geschaut"})
    secs = [v["weg"] if v["weg"] is not None else total for v in viewers]
    reasons = {}
    for v in viewers:
        if v["grund"]:
            reasons[v["grund"]] = reasons.get(v["grund"], 0) + 1
    ranked = sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0]))
    return {
        "dauer": round(total, 1),
        "weg_3s": sum(1 for v in viewers if v["weg"] is not None and v["weg"] <= HOOK_END),
        "weg_10s": sum(1 for v in viewers if v["weg"] is not None and v["weg"] <= 10),
        "bis_ende": sum(1 for v in viewers if v["weg"] is None),
        "median": round(statistics.median(secs), 1),
        "zuschauer": viewers,
        "befunde": [{"grund": k, "zahl": c, "befund": c >= 3, "warum": REASONS[k], "fix": FIXES[k]} for k, c in ranked],
        "timeline": tl,
    }


def label(spec):
    """Lern-Merkmal „Scroll-Test (Panel)“: wie viele der 10 bis zum Ende bleiben."""
    try:
        r = run(spec)
    except Exception:  # noqa: BLE001
        return None
    if not r:
        return None
    n = r["bis_ende"]
    return "7 bis 10 bleiben" if n >= 7 else "4 bis 6 bleiben" if n >= 4 else "0 bis 3 bleiben"


def headline(r):
    return (f"Scroll-Test: {r['weg_3s']}/10 weg bis 3 s, {r['weg_10s']}/10 bis 10 s, {r['bis_ende']}/10 bis zum Ende "
            f"(Median {r['median']:.0f} s von {r['dauer']:.0f} s)")


def tips(spec):
    """Kurze Tipps für hookcheck.py (zählen nicht zur Note): Kopfzeile + Befunde mit Satznummer."""
    r = run(spec)
    if not r:
        return []
    out = [headline(r) + ". Ziel: höchstens 2 weg bis 3 s, mindestens 6 bis zum Ende."]
    for b in r["befunde"][:3]:
        sats = sorted({v["satz"] for v in r["zuschauer"] if v["grund"] == b["grund"] and v["satz"]})
        where = f" (Satz {', '.join(map(str, sats))})" if sats else ""
        out.append(f"Scroll-Test: {b['zahl']} Zuschauer gehen{where}: {b['warum']} Fix: {b['fix']}")
    return out


def report(spec, name=""):
    r = run(spec)
    if not r:
        return f"{name}: kein Short (lange Videos testet der Scroll-Test nicht)"
    lines = [f"{name}", "  " + headline(r)]
    for v in r["zuschauer"]:
        when = "Ende" if v["weg"] is None else f"{v['weg']:>4.1f} s"
        lines.append(f"  {v['name']:<10} {when:>7}  {v['warum']}" + (f"  „{v['moment'][:50]}“" if v["moment"] else ""))
    for b in r["befunde"][:3]:
        tag = "Befund" if b["befund"] else "Notiz"
        lines.append(f"  {tag} ({b['zahl']}×): {b['warum']} Fix: {b['fix']}")
    lines.append("  Probe mit gedachten Zuschauern nach Faustregeln, keine Vorhersage der Aufrufe.")
    return "\n".join(lines)


def roles(spec):
    """Zeitleiste und Rollen, damit Claude die zehn Zuschauer selbst spielt (jeder allein, nicht nett)."""
    tl = timeline(spec)
    group = _group(spec)
    lines = ["ZEITLEISTE (Sekunde 0 bis 3 = Haken)"]
    for x in tl:
        lines.append(f"  {x['von']:>4.1f}-{x['bis']:>4.1f} s  {x['text']}   [Bild: {x['bild']}]")
    lines.append("ROLLEN (jede schaut allein: Sekunde zum Wegwischen oder „bis zum Ende“, Moment, Grund in eigener Stimme,"
                 " was sie 5 Sekunden länger gehalten hätte)")
    prof = PROFILE[group]
    people = [("ideal", p) for p in prof["ideal"]] + [("nah", p) for p in prof["nah"]] + \
             [("wischer", p) for p in REST["wischer"]] + [("skeptiker", REST["skeptiker"][0]), ("fan", REST["fan"][0])]
    for i, (kind, p) in enumerate(people, 1):
        lines.append(f"  {i:>2}. {kind}: {p}")
    lines.append("Danach als Moderator: weg bis 3 s / bis 10 s / bis zum Ende, Median, Gründe zählen (3+ = Befund),"
                 " Top 3 Fixes mit neu geschriebener Zeile, neue erste 5 Sekunden.")
    return "\n".join(lines)


def main(argv):
    rollen = "--rollen" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        print(__doc__)
        return 1
    for name in files:
        with open(name, encoding="utf-8") as f:
            spec = json.load(f)
        print(roles(spec) if rollen else report(spec, name))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
