"""Der tägliche Lauf auf dem PC: fehlende Videos rendern (Blender, Grafikkarte) und an die Zentrale schicken.

    python bauen.py                       alle Kanäle, bis überall genug Vorrat da ist
    python bauen.py --nur stadt --hoechstens 1
    python bauen.py --probe datei.json    nur 8 kleine Probebilder eines Skripts (zum Prüfen)
    python bauen.py --stand               nur nachsehen und stand.json schreiben (Gewinner und Vorrat für die Agenten, ohne Schlüssel)
Umgebungsvariablen: DURCHBLICK_SCHLUESSEL (Pflicht), ZENTRALE, BLENDER (Pfad zu blender.exe), AUSGABE (Ordner für Videos, Standard: videos/ neben pc/).
Kugeln brauchen kein Skript. „stadt“, „nische“, „technik“, „durchblick“, „hauptkanal“ und „aura“ nehmen das nächste Skript aus skripte/ neben pc/ (schreiben die Agenten) oder die Vorbilder aus pc/.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import abgeben  # noqa: E402
import melden  # noqa: E402
import pruefen  # noqa: E402
import sichern  # noqa: E402
import stimme  # noqa: E402

AUSGABE = os.path.abspath(os.environ.get("AUSGABE") or os.path.join(HIER, "..", "videos"))
SKRIPTE = os.path.abspath(os.path.join(HIER, "..", "skripte"))
SICHERUNG = os.path.abspath(os.path.join(HIER, "..", "sicherung"))
STAND = os.path.abspath(os.path.join(HIER, "..", "stand.json"))
BAUEN = {"kugeln": "kugeln", "stadt": "stadt", "nische": "vergleich", "technik": "technik", "durchblick": "durchblick", "hauptkanal": "hauptkanal", "aura": "aura"}      # Ordner mit skripte/ und (außer hauptkanal) rendern.py
TAGE = 2        # so viele Tage Vorrat je Kanal
MUEHLEN = ("kranz", "sicheln", "duell", "schnitte", "mahlwerk")  # wie kugeln/simulation.PLAN (dort braucht es numpy)


def blender():
    p = os.environ.get("BLENDER")
    if p and os.path.exists(p):
        return p
    funde = glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe") + glob.glob("/usr/bin/blender") + glob.glob("/Applications/Blender.app/Contents/MacOS/Blender")
    if not funde:
        raise SystemExit("Blender nicht gefunden. Umgebungsvariable BLENDER auf blender.exe setzen.")
    return max(funde, key=lambda x: [int(z) for z in re.findall(r"\d+", x)] or [0])


def baukasten(kanal, extra):
    """Ordner mit dem rendern.py. Der Hauptkanal hat keinen eigenen, sein Skript nennt ihn („bauart“: vergleich, durchblick oder technik)."""
    if kanal != "hauptkanal":
        return BAUEN[kanal]
    with open(extra[extra.index("--skript") + 1], encoding="utf-8") as f:
        return json.load(f)["bauart"]


def rendern(kanal, *extra):
    """Startet Blender. Gibt True, wenn es ohne Fehler durchlief."""
    if kanal == "aura":                 # eigener Weg: Einzelbilder mit Cycles, danach Kino-Look (aura/bau.py)
        sys.path.insert(0, os.path.join(HIER, "aura"))
        import bau
        return bau.bauen(blender(), extra[extra.index("--skript") + 1], AUSGABE)
    skript = os.path.join(HIER, baukasten(kanal, extra), "rendern.py")
    r = subprocess.run([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", skript, "--", "--aus", AUSGABE, *extra])
    return r.returncode == 0


def skripte(kanal):
    """Alle Skripte eines Kanals, Nummer aufsteigend, eigene vor denen aus dem Repo."""
    out = {}
    for ordner in (os.path.join(HIER, BAUEN[kanal], "skripte"), SKRIPTE):
        for p in glob.glob(os.path.join(ordner, kanal + "-*.json")):
            out[os.path.basename(p)[:-5]] = p
    return [out[n] for n in sorted(out)]


def gebaut(name):
    return any(os.path.exists(os.path.join(AUSGABE, o, name + e)) for o in ("", "abgegeben") for e in (".json",))


def nochmal(stand):
    """Videos, die der Zentrale nach dem Zurückspielen einer Sicherung fehlen: aus „abgegeben“ zurücklegen, damit sie noch einmal rausgehen.
    Ist die Videodatei dort schon aufgeräumt, wird nur der Merker gelöscht, dann baut der PC das Video neu."""
    n = 0
    for name in [x for s in stand.values() for x in s.get("fehlt") or [] if re.fullmatch(r"[a-z]+-\d+[a-z0-9-]*", x)]:
        alt = os.path.join(AUSGABE, "abgegeben", name)
        if os.path.exists(alt + ".mp4") and os.path.exists(alt + ".json"):
            for e in (".mp4", ".json"):
                os.replace(alt + e, os.path.join(AUSGABE, name + e))
            n += 1
        elif os.path.exists(alt + ".json"):
            os.remove(alt + ".json")
    return n


def naechstes(kanal, nummer, kaputt=(), gewinner=(), reihe=(), anfang_b=(), schon=()):
    """(Name, Argumente) für das nächste Video oder None (kein Skript mehr da). „kaputt“: in diesem Lauf schon gescheitert.
    „gewinner“: Familien mit einem Video über 10.000 Aufrufen (gewinner.py), davon werden Varianten gebaut, bei Skripten zuerst.
    „reihe“: Skriptnamen in der Reihenfolge der Zentrale (kanal_lernen.py: was gut läuft, zuerst). Unbekannte kommen danach.
    „anfang_b“: Skripte, die mit ihrem zweiten Anfang gebaut werden sollen (kanal_lernen.anfang).
    „schon“: die letzten Titel in der Zentrale. Steht einer davon im Skript, gibt es das Video schon (z. B. mit einem anderen Dateinamen abgegeben)."""
    if kanal == "kugeln":
        n = nummer + 1
        while gebaut(f"kugeln-{n:04d}") or f"kugeln-{n:04d}" in kaputt:
            n += 1
        arten = [g for g in gewinner if g in (*MUEHLEN, "zwei")]          # „zwei“ läuft nur noch im Duell und als Gewinner
        return f"kugeln-{n:04d}", ["--seed", str(n), *(["--art", arten[n % len(arten)]] if arten else [])]
    alle = skripte(kanal)
    platz = {n: i for i, n in enumerate(reihe)}
    for p in sorted(alle, key=lambda p: (bool(gewinner) and variante_von(p) not in gewinner, platz.get(os.path.basename(p)[:-5], len(platz)))):
        name = os.path.basename(p)[:-5]
        if gebaut(name) or name in kaputt:
            continue
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        fehler, _ = pruefen.PRUEFER[kanal](d)
        if not fehler and {d.get("titel"), d.get("titel_b")} & set(schon):
            print(f"{name} übersprungen: das Video gibt es in der Zentrale schon.", flush=True)
            continue
        if fehler:
            print(f"{os.path.basename(p)} übersprungen: {fehler[0]}", flush=True)
            continue
        return name, ["--skript", p, *(["--anfang", "b"] if name in anfang_b else [])]
    return None


def variante_von(pfad):
    try:
        with open(pfad, encoding="utf-8") as f:
            return json.load(f).get("variante_von") or "-"
    except (OSError, ValueError, AttributeError):
        return "-"


def stand_schreiben(stand):
    """stand.json neben pc/: was die Agenten zum Schreiben wissen müssen. Kein Schlüssel, keine Zugangsdaten."""
    out = {k: {"name": s["name"], "vorrat": s["vorrat"], "pro_tag": s["pro_tag"], "gewinner": s.get("gewinner") or [], "titel": s.get("titel") or []}
           for k, s in stand.items() if k in BAUEN}
    with open(STAND, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


def probe(pfad):
    kanal = os.path.basename(pfad).split("-")[0]
    kanal = kanal if kanal in pruefen.PRUEFER else "stadt"
    with open(pfad, encoding="utf-8") as f:
        d = json.load(f)
    fehler, hinweise = pruefen.PRUEFER[kanal](d)
    print("\n".join(["Fehler: " + x for x in fehler] + ["· " + x for x in hinweise]) or "Skript ok")
    if fehler:
        return 1
    if kanal == "aura":
        return 0
    n = len(d.get("szenen") or d.get("dinge") or d.get("schnitte"))
    je = 100 if "technik" in (kanal, d.get("bauart")) else 60                                 # Bilder je Szene, damit die Probe bis zum Schluss reicht
    bilder = ",".join(str(int(10 + je * k * n / 8)) for k in range(8))
    ok = rendern(kanal, "--skript", os.path.abspath(pfad), "--breite", "360", "--proben", "8", "--bilder", bilder)
    print("Probebilder: " + os.path.join(AUSGABE, d["datei"] + "-probe"))
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--nur", choices=list(BAUEN))
    p.add_argument("--hoechstens", type=int, default=14, help="so viele Videos in einem Lauf (gebraucht werden ca. 11 am Tag)")
    p.add_argument("--probe")
    p.add_argument("--stand", action="store_true")
    a = p.parse_args()
    os.makedirs(AUSGABE, exist_ok=True)
    os.makedirs(SKRIPTE, exist_ok=True)
    if a.probe:
        return probe(a.probe)
    if not a.stand:
        abgeben.alle(AUSGABE)
    code, antwort = stimme.fragen("/api/pc/stand", b"{}")
    if code != 200:
        raise SystemExit(f"Die Zentrale antwortet nicht richtig (Code {code}): {antwort.get('fehler', '')}")
    stand, fertig, aus, kaputt = antwort["kanaele"], 0, set(), []
    stand_schreiben(stand)
    if a.stand:
        return 0
    sichern.holen(SICHERUNG)
    if nochmal(stand):
        print("Die Zentrale vermisst Videos, ich schicke sie noch einmal.", flush=True)
        abgeben.alle(AUSGABE)
        stand = stimme.fragen("/api/pc/stand", b"{}")[1].get("kanaele") or stand
    while fertig < a.hoechstens:
        # der Kanal mit dem kleinsten Vorrat (in Tagen) kommt zuerst, bei Gleichstand die Superkraft-Folgen zuletzt (rechnen etwa 2 Stunden)
        offen = [(s["vorrat"] / max(1, s["pro_tag"]), k == "aura", k) for k, s in stand.items() if k in BAUEN and k not in aus and not s["pause"] and (not a.nur or k == a.nur)
                 and s["vorrat"] < TAGE * s["pro_tag"]]
        if not offen:
            break
        kanal = min(offen)[2]
        was = naechstes(kanal, stand[kanal]["nummer"], kaputt, [g["familie"] for g in stand[kanal].get("gewinner") or []], stand[kanal].get("reihe") or [],
                        stand[kanal].get("anfang_b") or [], stand[kanal].get("titel") or [])
        if not was:
            print(f"{stand[kanal]['name']}: kein neues Skript da.", flush=True)
            aus.add(kanal)
            continue
        with melden.Melder(kanal, was[0], os.path.join(AUSGABE, was[0] + "-bilder")):
            ok = rendern(kanal, *was[1])
        if not ok:
            print(f"{stand[kanal]['name']}: {was[0]} abgebrochen, das nächste kommt dran.", flush=True)
            kaputt.append(was[0])
            if len(kaputt) >= 3:            # dann liegt es nicht am Skript (Zentrale aus, Platte voll …)
                print("Dreimal abgebrochen, ich höre für heute auf.", flush=True)
                break
            continue
        abgeben.alle(AUSGABE)
        stand[kanal]["vorrat"] += 1
        fertig += 1
    melden.sage("fertig")
    print("Stand: " + ", ".join(f"{s['name']} {s['vorrat']} auf Vorrat" for k, s in stand.items() if k in BAUEN) + f". Neu gebaut: {fertig}.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
