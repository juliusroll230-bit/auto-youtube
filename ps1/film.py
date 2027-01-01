"""Videos im PS1-Look aus einem Skript (Schiefstadt und lange Videos, seit 23.12.2026, Julius' Auftrag: „das alles automatisiert durchlaufen kann“).

python -m ps1.film check  ps1/skripte/schief-0002-….json …     nur prüfen
python -m ps1.film blatt  skript.json bild.png                  Kontaktbogen (2 Bilder je Einstellung)
python -m ps1.film render skript.json ordner                    fertiges Video (1080x1920, 30 fps, Ton -14 LUFS)
python -m ps1.film thumb  skript.json bild.jpg                  Vorschaubild 1280x720 (nur lange Videos, Feld „thumb“)

Skripte mit „laenge“: „lang“ (ps1/lang/) werden Querformat 1920x1080, 8 bis 11 Minuten, mit Kapiteln, Landkarte und ruhigem Erzähler.

Läuft auf dem Server mit dem Chromium, das für die Cartoons schon da ist: gerechnet wird klein (270x480) und hart vergrößert,
das ist der Look und zugleich der Grund, warum ein Video in ca. 1 bis 5 Minuten fertig ist (Blender auf dem PC braucht dafür ca. 20).
"""
import asyncio
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HIER, "web")
CARTOON = os.path.join(os.path.dirname(HIER), "cartoon", "web")
FPS, LANGE_SZENE, LANGE_SZENE_QUER = 30, 2.3, 3.6
DATEIEN = {n: os.path.join(WEB, n) for n in ("index.html", "hochfallen.html", "ps1.js", "welt.js", "regie.js", "lang.js", "karte.json", "hochfallen.js")}
DATEIEN |= {"three.min.js": os.path.join(CARTOON, "vendor", "three.min.js"), "Poppins-Bold.ttf": os.path.join(CARTOON, "fonts", "Poppins-Bold.ttf")}
TYP = {".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".ttf": "font/ttf"}
ZWEITE = {"nah": "ganz", "halb": "nah", "ganz": "halb", "weit": "halb", "oben": "halb", "unten": "nah", "schraeg": "nah"}
QUER = (640, 360)   # lange Videos: Querformat, dreifach vergrößert auf 1920x1080 (Shorts: 270x480, vierfach)
STANDARD = ("ganz", "halb", "unten", "halb", "schraeg", "nah")


def nummer(d):
    z = "".join(c for c in str(d.get("datei", "")).split("-")[1:2][0] if c.isdigit()) if "-" in str(d.get("datei", "")) else ""
    return int(z or 1)


def ist_lang(d):
    return d.get("laenge") == "lang"


def kurz(d):
    """Die Shorts einer langen Geschichte (Feld „shorts“ im langen Skript) als fertige Skripte im Hochformat. „szenen“ mischt Nummern (Szene der Geschichte,
    die erste ist 0), {"szene": Nummer, …} (dieselbe Szene, einzelne Felder anders) und eigene Szenen, etwa für Haken und Schluss."""
    out = []
    for k in d.get("shorts") or []:
        szenen = []
        for s in k["szenen"]:
            s = {"szene": s} if isinstance(s, int) else s
            s = {**(d["szenen"][s["szene"]] if "szene" in s else {}), **s}
            if s.get("kamera") == "weit" and len(s.get("figuren") or []) > 1:      # im Hochformat stünden die beiden halb draußen
                s["kamera"] = "ganz"
            szenen.append({q: v for q, v in s.items() if q not in ("szene", "kapitel", "musik")})
        namen = {x.get(q) for s in szenen for x in s.get("figuren") or [] for q in ("wer", "als")} | {s.get("sagt") for s in szenen}
        out.append({**{q: d[q] for q in ("sprache", "farben", "leute") if d.get(q)}, "musik": "warm", **{q: v for q, v in k.items() if q != "szenen"},
                    "figuren": {n: v for n, v in d["figuren"].items() if n in namen}, "szenen": szenen, "ausschnitt": d["datei"]})
    return out


def schnitt(szenen, zeilen, lange=LANGE_SZENE):
    """Jede Szene ist eine Einstellung; dauert sie länger als 2,3 s (lange Videos 3,6 s), wird auf einem Wortanfang in eine zweite Kamera geschnitten."""
    r = []
    for i, (s, z) in enumerate(zip(szenen, zeilen)):
        k = s.get("kamera") or STANDARD[i % len(STANDARD)]
        teile = [(s["a"], k)]
        if s["e"] - s["a"] > lange and not any(s.get(q) for q in ("eine_kamera", "karte", "balken")):
            ziel = s["a"] + (s["e"] - s["a"]) * .54
            w = [q[1] for q in z["worte"][1:] if s["a"] + .8 < q[1] < s["e"] - .8]
            if w:
                teile.append((min(w, key=lambda t: abs(t - ziel)) - .03, s.get("kamera2") or ZWEITE[k]))
        for j, (a, kam) in enumerate(teile):
            r.append({"a": round(a, 3), "e": teile[j + 1][0] if j + 1 < len(teile) else s["e"], "i": i, "teil": j, "kamera": kam, "nr": len(r)})
    return r


KATZE_GEHT = ("strasse", "platz", "park", "wiese", "strand", "fluss", "bahnhof", "zimmer", "kueche", "schule", "laden", "amt", "werkstatt", "buero", "wohnzimmer")


# Bei ernsten Sätzen und in grauen Rückblenden hat eine Katze mit Eimer nichts zu suchen
ERNST = {"de": r"krieg|nazi|hitler|bombe|gefängnis|gestorben|begraben|beerdig|\b(tot|tod|tote[nr]?|starb(en)?|stirbt|grab|gräber[n]?)\b",
         "en": r"nazi|hitler|bomb|prison|buried|\b(wars?|dead|death|died|dies|graves?)\b"}


def _ernst(text, sprache=None):
    return bool(re.search(ERNST.get(sprache or "de", ERNST["de"]), text, re.I))


def verstecke_katze(d, szenen):
    """Markenzeichen der Geschichten-Kanäle: Die orange Katze mit dem blauen Eimer sitzt in genau einer Szene im Bild (lange Videos: je 25 Szenen einmal).
    Immer dieselbe Szene beim selben Skript. Steht sie schon selbst im Skript oder steht dort "katze": false, passiert nichts."""
    if d.get("katze") is False or any(q.get("was") == "eimerkatze" for s in szenen for q in s.get("dinge") or []):
        return []
    # nie in der ersten und letzten Szene (Haken und Pointe) und nicht auf Karten, in Massen oder ganz nah
    gut = [i for i, s in enumerate(szenen) if 0 < i < len(szenen) - 1 and s.get("ort") in KATZE_GEHT and not any(s.get(q) for q in ("karte", "balken", "menge", "wendung"))
           and "grau" not in (s.get("effekt") or "") and not _ernst(s.get("text") or "", d.get("sprache"))
           and (s.get("kamera") or STANDARD[i % len(STANDARD)]) in ("ganz", "weit", "halb", "schraeg") and len(s.get("figuren") or []) + len(s.get("dinge") or []) <= 3 and s.get("figuren")]
    teile, wahl = max(1, round(len(szenen) / 25)), []
    for k in range(teile):
        a, e = len(szenen) * k / teile, len(szenen) * (k + 1) / teile
        hier = [i for i in gut if a <= i < e]
        if hier:
            wahl.append(hier[(nummer(d) * 7 + k * 3) % len(hier)])
    for i in wahl:
        szenen[i]["katze"] = 1
    return wahl


def plane(d, zeilen, dauer, lautstaerke):
    """Alles, was die Seite zum Zeichnen braucht."""
    from ps1 import pruefen
    szenen = [dict(s) for s in d["szenen"]]
    for i, s in enumerate(szenen):
        s["a"] = 0.0 if i == 0 else round(zeilen[i]["a"] - .04, 3)
        s["e"] = round(zeilen[i + 1]["a"] - .04, 3) if i + 1 < len(szenen) else round(dauer, 3)
    verstecke_katze(d, szenen)
    return {"seed": nummer(d), "farben": d.get("farben"), "leute": d.get("leute"), "figuren": d["figuren"], "szenen": szenen, "zeilen": zeilen, "dauer": dauer,
            "schnitt": schnitt(szenen, zeilen, LANGE_SZENE_QUER if ist_lang(d) else LANGE_SZENE), "laut": lautstaerke, "teile": pruefen.formen.DINGE}


async def _zeichne(film, bilder, ordner, seite="index.html", seiten=None, groesse=None, stueck=None):
    """Malt die Bilder. stueck = Bilder je Teilfilm: dann landet jedes Stück sofort als teil-0000.mp4 im Ordner (18.000 PNG wären mehrere GB)."""
    from playwright.async_api import async_playwright
    seiten = max(1, min(seiten or min(4, os.cpu_count() or 1), len(bilder)))
    chrome = os.environ.get("CHROME_PATH", "")
    fehler = []

    async def datei(route):
        n = route.request.url.split("?")[0].rsplit("/", 1)[-1]
        if n == "film.json":
            return await route.fulfill(body=json.dumps(film), content_type="application/json")
        if n not in DATEIEN:
            return await route.fulfill(status=404, body="")
        with open(DATEIEN[n], "rb") as f:
            await route.fulfill(body=f.read(), content_type=TYP[os.path.splitext(n)[1]])

    async with async_playwright() as p:
        b = await p.chromium.launch(**({"executable_path": chrome} if chrome else {}),
                                    args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        try:
            async def auf():
                s = await b.new_page()
                s.on("pageerror", lambda e: fehler.append(str(e)))
                await s.route("http://ps1.test/**", datei)
                await s.goto("http://ps1.test/" + seite + ("?w=%d&h=%d" % groesse if groesse else ""))
                if fehler:
                    raise RuntimeError("PS1-Seite hat einen Fehler: " + fehler[0][:300])
                await s.evaluate("() => start()")
                return s

            async def male(s, n):
                return base64.b64decode((await s.evaluate("n => frame(n)", n)).split(",", 1)[1])

            async def einzeln(liste):   # zusammenhängende Bilder je Seite, dann baut sie jede Szene nur einmal
                s = await auf()
                for k, n in liste:
                    with open(os.path.join(ordner, f"{k:05d}.png"), "wb") as f:
                        f.write(await male(s, n))

            async def filmt():
                s = await auf()
                while offen and not fehler:
                    i, l = offen.pop(0)
                    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-", *_bild_args(True),
                                          os.path.join(ordner, f"teil-{i:04d}.mp4")], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
                    try:
                        for n in l:
                            b_ = await male(s, n)
                            await asyncio.to_thread(p.stdin.write, b_)
                    finally:
                        _, err = await asyncio.to_thread(p.communicate)
                    if p.returncode:
                        raise RuntimeError("ffmpeg: " + err.decode(errors="replace")[-300:])
            if stueck:
                l = list(bilder)
                offen = [(k, l[i:i + stueck]) for k, i in enumerate(range(0, len(l), stueck))]
                await asyncio.gather(*[filmt() for _ in range(min(seiten, len(offen)))])
            else:
                alle = list(enumerate(bilder))
                je = -(-len(alle) // seiten)
                await asyncio.gather(*[einzeln(alle[i:i + je]) for i in range(0, len(alle), je)])
        finally:
            await b.close()
    if fehler:
        raise RuntimeError("PS1-Seite hat einen Fehler: " + fehler[0][:300])


def zeichne(film, bilder, ordner, seite="index.html", seiten=None, groesse=None, stueck=None):
    asyncio.run(_zeichne(film, bilder, ordner, seite, seiten, groesse, stueck))


def sprecher(tts=None, cfg=None, kanal="schief", sprache="de", erzaehler=None):
    """Wer spricht: in der App ElevenLabs. Geht das gerade nicht, kommt elevenlabs.Wartet und das Video wird später gebaut. Piper spricht
    bei leerem Guthaben (stimmen.leer), ohne cfg (Probe von Hand) oder wenn Julius den grünen Stecker gezogen hat."""
    from ps1 import stimme
    import elevenlabs
    import stimmen
    if cfg is not None and stimmen.nur_eleven(cfg, kanal):
        if not cfg.get("eleven_key"):
            raise elevenlabs.Wartet("Kein ElevenLabs-Schlüssel eingetragen")
        return stimme.eleven(cfg["eleven_key"], kanal, sprache, erzaehler)
    if tts is None:
        import make_short
        tts = make_short.load_tts()
    return stimme.piper(tts, sprache)


def _sprich(d, tts, cfg):
    from ps1 import stimme
    import stimmen
    kanal = d["datei"].split("-")[0]
    import elevenlabs
    wer = lambda: sprecher(tts, cfg, kanal if kanal in stimmen.PC else "schief", d.get("sprache", "de"), d.get("erzaehler"))
    try:
        return stimme.sprich(d, wer())
    except elevenlabs.Wartet as e:
        if str(e) != stimmen.LEER:
            raise
        stimmen.ausfall(str(e))      # Guthaben leer: das ganze Video spricht Piper
        return stimme.sprich(d, wer())


def _wav(pfad, x, sr=44100):
    with wave.open(pfad, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def _bild_args(quer=False):
    return ["-vf", f"scale={'1920:1080' if quer else '1080:1920'}:flags=neighbor,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "28" if quer else "26", "-tune", "animation"]


def _packen(bilder, ton, ziel, quer=False):
    if quer:   # die Teilfilme sind schon fertig, nur aneinanderhängen
        liste = os.path.join(bilder, "liste.txt")
        with open(liste, "w", encoding="utf-8") as f:
            f.writelines(f"file '{n}'\n" for n in sorted(os.listdir(bilder)) if n.startswith("teil-"))
        ein, bild = ["-f", "concat", "-safe", "0", "-i", liste], ["-c:v", "copy"]
    else:
        ein, bild = ["-framerate", str(FPS), "-i", os.path.join(bilder, "%05d.png")], _bild_args()
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ein, "-i", ton, *bild,
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", ziel], capture_output=True, text=True)
    if r.returncode or not os.path.exists(ziel):
        raise RuntimeError("ffmpeg: " + r.stderr[-300:])


def lade(pfad):
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


def _fest(d, tts, cfg):
    """Das von Hand gebaute erste Video: Die Bilder stehen in einer eigenen Seite, gesprochen wird es wie jedes andere (Text in fest/<name>.json)."""
    from ps1 import stimme
    d = {**d, **lade(os.path.join(HIER, "fest", d["fest"] + ".json"))}
    x, zeilen, dauer = _sprich(d, tts, cfg)
    dauer = round(dauer * FPS) / FPS
    szenen = [{**s, "a": z["a"], "e": n["a"] if n else dauer} for s, z, n in zip(d["szenen"], zeilen, zeilen[1:] + [None])]
    return {"zeilen": zeilen, "laut": stimme.laut(x, dauer), "dauer": dauer}, x, szenen, d


def baue(d, ordner, tts=None, cfg=None, seiten=None):
    """Skript (dict) -> Pfad zum fertigen Video."""
    from ps1 import pruefen, stimme, ton
    os.makedirs(ordner, exist_ok=True)
    ziel, quer = os.path.join(ordner, d["datei"] + ".mp4"), ist_lang(d)
    with tempfile.TemporaryDirectory(dir=ordner) as tmp:
        if d.get("fest"):
            film, x, szenen, f = _fest(d, tts, cfg)
            dauer, seite, wav = film["dauer"], d["fest"] + ".html", os.path.join(tmp, "ton.wav")
            _wav(wav, ton.mische(x, dauer, szenen, f.get("musik", "light"), nummer(d)))
        else:
            f, _ = pruefen.pruefe(d)
            if f:
                raise ValueError("Skript hat Fehler: " + "; ".join(f[:4]))
            x, zeilen, dauer = _sprich(d, tts, cfg)
            dauer = round(dauer * FPS) / FPS
            film, seite, wav = plane(d, zeilen, dauer, stimme.laut(x, dauer)), "index.html", os.path.join(tmp, "ton.wav")
            _wav(wav, ton.mische_lang(x, dauer, film["szenen"], d.get("musik", "warm"), nummer(d)) if quer else ton.mische(x, dauer, film["szenen"], d.get("musik", "light"), nummer(d)))
        zeichne(film, range(round(dauer * FPS)), tmp, seite, seiten, **({"groesse": QUER, "stueck": FPS * 20} if quer else {}))
        _packen(tmp, wav, ziel, quer)
    texte = (f if d.get("fest") else d)["szenen"]            # wann welcher Satz kommt: für „Hier schalten die Leute ab“ (dranbleiben.py)
    with open(ziel[:-4] + ".json", "w", encoding="utf-8") as aus:
        json.dump({**({"kapitel": kapitel(film["szenen"], d.get("sprache"))} if quer else {}), "dauer": dauer,
                   "saetze": [[round(z["a"], 2), s["text"].replace("*", "")] for z, s in zip(film["zeilen"] if d.get("fest") else zeilen, texte)]}, aus, ensure_ascii=False)
    if quer and d.get("thumb"):
        thumb(d, ziel[:-4] + ".jpg")
    return ziel


def kapitel(szenen, sprache="de"):
    """[[Sekunde, Titel]] für die Beschreibung; YouTube will den ersten bei 0:00."""
    r = [[int(s["a"]), s["kapitel"]] for s in szenen if s.get("kapitel")]
    return r if not r or r[0][0] == 0 else [[0, "Intro" if sprache == "en" else "Vorspann"]] + r


def thumb(d, bild):
    """Vorschaubild 1280x720: eine eigene Szene aus dem Skript, darüber höchstens zwei große Zeilen."""
    from PIL import Image, ImageDraw, ImageFont
    s = {"text": "x", **d["thumb"]["szene"], "a": 0.0, "e": 3.0}
    film = {**plane({**d, "szenen": [s]}, [{"a": 0.0, "b": 3.0, "worte": []}], 3.0, [.7] * 95), "pur": True}
    film["schnitt"] = [{"a": 0, "e": 3.0, "i": 0, "teil": 0, "kamera": s.get("kamera") or "halb", "nr": int(d["thumb"].get("nr", 1))}]
    with tempfile.TemporaryDirectory() as tmp:
        zeichne(film, [int(float(d["thumb"].get("zeit", 1.2)) * FPS)], tmp, groesse=QUER)
        b = Image.open(os.path.join(tmp, "00000.png")).convert("RGB").resize((1280, 720), Image.NEAREST)
    m, y = ImageDraw.Draw(b), 26 if d["thumb"].get("wo", "oben") == "oben" else None
    zeilen = []
    for i, z in enumerate(str(d["thumb"]["text"]).split("|")[:2]):
        gr = 150
        while (f := ImageFont.truetype(DATEIEN["Poppins-Bold.ttf"], gr)).getlength(z) > 1180:
            gr -= 6
        zeilen.append((z, f, gr))
    if y is None:
        y = 700 - sum(int(g * 1.02) for _, _, g in zeilen)
    for i, (z, f, gr) in enumerate(zeilen):
        m.text(((1280 - f.getlength(z)) / 2, y - gr * .12), z, font=f, fill="#ffd62e" if i else "#ffffff", stroke_width=max(8, gr // 11), stroke_fill="#120c1a")
        y += int(gr * 1.02)
    b.save(bild, quality=92)
    return bild


def _schaetze(d):
    """Zeiten ohne Stimme (ca. 3,6 Wörter pro Sekunde), für Probebilder und Tests."""
    from ps1 import stimme
    t, zeilen = .04, []
    for s in d["szenen"]:
        w, a = [q for _, ww in stimme.saetze(s["text"]) for q in ww], t
        worte, lang = [], ist_lang(d)
        for q, st in w:
            n = (len(q) + 1.8) * (.063 if lang else .056)
            worte.append([q, round(t, 3), round(t + n, 3), int(st)])
            t += n
        zeilen.append({"a": round(a, 3), "b": round(t, 3), "worte": worte})
        t += .3 if lang else .1
    return zeilen, round(t * FPS) / FPS


def blatt(d, bild, je=2, spalten=12):
    """Kontaktbogen: je Einstellung ein paar Bilder, Zeiten geschätzt (braucht keine Stimme). Lange Videos: ein Bild je Einstellung, bild.png, bild-2.png, …"""
    from PIL import Image
    quer = ist_lang(d)
    if quer:
        je, spalten = 1, 6
    zeilen, dauer = _schaetze(d)
    n = int(dauer * FPS) + 2
    film = plane(d, zeilen, dauer, [abs(np.sin(i * .9)) * .9 for i in range(n)])
    zeiten = [s["a"] + (s["e"] - s["a"]) * q for s in film["schnitt"] for q in (np.linspace(.2, .85, je) if je > 1 else [.7])]
    with tempfile.TemporaryDirectory() as tmp:
        zeichne(film, [int(t * FPS) for t in zeiten], tmp, **({"groesse": QUER} if quer else {}))
        b = [Image.open(os.path.join(tmp, f"{i:05d}.png")).convert("RGB") for i in range(len(zeiten))]
        w, h = b[0].size
        seite = 48 if quer else len(b)
        for k in range(0, len(b), seite):
            q = b[k:k + seite]
            bogen = Image.new("RGB", (spalten * w, -(-len(q) // spalten) * h))
            for i, x in enumerate(q):
                bogen.paste(x, (i % spalten * w, i // spalten * h))
            bogen.save(bild if not k else "-{}".format(k // seite + 1).join(os.path.splitext(bild)))
    return film


def _von(pfad, name=None):
    """Skript laden, mit Namen: der Short dieses Namens aus der langen Geschichte."""
    d = lade(pfad)
    return next(k for k in kurz(d) if k["datei"] == name) if name else d


def main(a):
    from ps1 import pruefen
    if a[:1] == ["check"]:
        schlecht = 0
        for p in a[1:]:
            d = lade(p)
            f, h = ([], []) if d.get("fest") else pruefen.pruefe(d)
            for k in [] if f else kurz(d):
                h.append(f"Short {k['datei']}: {len(k['szenen'])} Szenen, ca. {_schaetze(k)[1]:.0f} s")
            if d.get("datei") != os.path.splitext(os.path.basename(p))[0]:
                f.append("datei muss wie die Datei heißen")
            schlecht += bool(f)
            print(("FEHLER " if f else "ok     ") + os.path.basename(p))
            for x in f:
                print("  -", x)
            for x in h:
                print("  ·", x)
        return 1 if schlecht else 0
    if a[:1] == ["blatt"] and len(a) >= 3:
        film = blatt(_von(a[1], *a[3:4]), a[2])
        print(len(film["schnitt"]), "Einstellungen, ca.", round(film["dauer"], 1), "s")
        return 0
    if a[:1] == ["thumb"] and len(a) >= 3:
        print(thumb(lade(a[1]), a[2]))
        return 0
    if a[:1] == ["render"] and len(a) >= 3:
        print(baue(_von(a[1], *a[3:4]), a[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
