"""Videos im PS1-Look aus einem Skript (Kanal Schiefstadt, seit 23.12.2026, Julius' Auftrag: „das alles automatisiert durchlaufen kann“).

python -m ps1.film check  ps1/skripte/schief-0002-….json …     nur prüfen
python -m ps1.film blatt  skript.json bild.png                  Kontaktbogen (2 Bilder je Einstellung)
python -m ps1.film render skript.json ordner                    fertiges Video (1080x1920, 30 fps, Ton -14 LUFS)

Läuft auf dem Server mit dem Chromium, das für die Cartoons schon da ist: gerechnet wird klein (270x480) und hart vergrößert,
das ist der Look und zugleich der Grund, warum ein Video in ca. 1 bis 5 Minuten fertig ist (Blender auf dem PC braucht dafür ca. 20).
"""
import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HIER, "web")
CARTOON = os.path.join(os.path.dirname(HIER), "cartoon", "web")
FPS, LANGE_SZENE = 30, 2.3
DATEIEN = {n: os.path.join(WEB, n) for n in ("index.html", "hochfallen.html", "ps1.js", "welt.js", "regie.js", "hochfallen.js")}
DATEIEN |= {"three.min.js": os.path.join(CARTOON, "vendor", "three.min.js"), "Poppins-Bold.ttf": os.path.join(CARTOON, "fonts", "Poppins-Bold.ttf")}
TYP = {".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".ttf": "font/ttf"}
ZWEITE = {"nah": "ganz", "halb": "nah", "ganz": "halb", "weit": "halb", "oben": "halb", "unten": "nah", "schraeg": "nah"}
QUER = (640, 360)   # lange Videos: Querformat, dreifach vergrößert auf 1920x1080 (Shorts: 270x480, vierfach)
STANDARD = ("ganz", "halb", "unten", "halb", "schraeg", "nah")


def nummer(d):
    z = "".join(c for c in str(d.get("datei", "")).split("-")[1:2][0] if c.isdigit()) if "-" in str(d.get("datei", "")) else ""
    return int(z or 1)


def schnitt(szenen, zeilen):
    """Jede Szene ist eine Einstellung; dauert sie länger als 2,3 s, wird auf einem Wortanfang in eine zweite Kamera geschnitten."""
    r = []
    for i, (s, z) in enumerate(zip(szenen, zeilen)):
        k = s.get("kamera") or STANDARD[i % len(STANDARD)]
        teile = [(s["a"], k)]
        if s["e"] - s["a"] > LANGE_SZENE and not s.get("eine_kamera"):
            ziel = s["a"] + (s["e"] - s["a"]) * .54
            w = [q[1] for q in z["worte"][1:] if s["a"] + .8 < q[1] < s["e"] - .8]
            if w:
                teile.append((min(w, key=lambda t: abs(t - ziel)) - .03, s.get("kamera2") or ZWEITE[k]))
        for j, (a, kam) in enumerate(teile):
            r.append({"a": round(a, 3), "e": teile[j + 1][0] if j + 1 < len(teile) else s["e"], "i": i, "teil": j, "kamera": kam, "nr": len(r)})
    return r


def plane(d, zeilen, dauer, lautstaerke):
    """Alles, was die Seite zum Zeichnen braucht."""
    from ps1 import pruefen
    szenen = [dict(s) for s in d["szenen"]]
    for i, s in enumerate(szenen):
        s["a"] = 0.0 if i == 0 else round(zeilen[i]["a"] - .04, 3)
        s["e"] = round(zeilen[i + 1]["a"] - .04, 3) if i + 1 < len(szenen) else round(dauer, 3)
    return {"seed": nummer(d), "farben": d.get("farben"), "leute": d.get("leute"), "figuren": d["figuren"], "szenen": szenen, "zeilen": zeilen, "dauer": dauer,
            "schnitt": schnitt(szenen, zeilen), "laut": lautstaerke, "teile": pruefen.formen.DINGE}


async def _zeichne(film, bilder, ordner, seite="index.html", seiten=None, groesse=None):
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
            async def stueck(liste):   # zusammenhängende Bilder je Seite, dann baut sie jede Szene nur einmal
                s = await b.new_page()
                s.on("pageerror", lambda e: fehler.append(str(e)))
                await s.route("http://ps1.test/**", datei)
                await s.goto("http://ps1.test/" + seite + ("?w=%d&h=%d" % groesse if groesse else ""))
                if fehler:
                    raise RuntimeError("PS1-Seite hat einen Fehler: " + fehler[0][:300])
                await s.evaluate("() => start()")
                for k, n in liste:
                    u = await s.evaluate("n => frame(n)", n)
                    with open(os.path.join(ordner, f"{k:05d}.png"), "wb") as f:
                        f.write(base64.b64decode(u.split(",", 1)[1]))
            alle = list(enumerate(bilder))
            je = -(-len(alle) // seiten)
            await asyncio.gather(*[stueck(alle[i:i + je]) for i in range(0, len(alle), je)])
        finally:
            await b.close()
    if fehler:
        raise RuntimeError("PS1-Seite hat einen Fehler: " + fehler[0][:300])


def zeichne(film, bilder, ordner, seite="index.html", seiten=None, groesse=None):
    asyncio.run(_zeichne(film, bilder, ordner, seite, seiten, groesse))


def sprecher(tts=None, cfg=None):
    """Liste der Stimmen, die nacheinander versucht werden (ElevenLabs, dann Piper)."""
    from ps1 import stimme
    import stimmen
    r = []
    if cfg and cfg.get("eleven_key") and stimmen.plugged(cfg, "schief"):
        r.append(stimme.eleven(cfg["eleven_key"]))
    if tts is None:
        import make_short
        tts = make_short.load_tts()
    return r + [stimme.piper(tts)]


def _sprich(d, tts, cfg):
    from ps1 import stimme
    fehler = None
    for sag in sprecher(tts, cfg):
        try:
            return stimme.sprich(d, sag)
        except Exception as e:   # noqa: BLE001  Guthaben leer, Netz weg: dann spricht Piper alles
            fehler = e
            print("Schiefstadt-Stimme ging nicht, nächste:", str(e).replace((cfg or {}).get("eleven_key") or "\0", "…")[:150], flush=True)
    raise fehler


def _wav(pfad, x, sr=44100):
    with wave.open(pfad, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def _packen(bilder, ton, ziel, quer=False):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(bilder, "%05d.png"), "-i", ton,
                        "-vf", f"scale={'1920:1080' if quer else '1080:1920'}:flags=neighbor,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "26", "-tune", "animation",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", ziel], capture_output=True, text=True)
    if r.returncode or not os.path.exists(ziel):
        raise RuntimeError("ffmpeg: " + r.stderr[-300:])


def lade(pfad):
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


def _fest(d):
    """Das von Hand gebaute erste Video: Zeiten und Ton liegen fertig da, nur die Bilder werden gezeichnet."""
    o = os.path.join(HIER, "fest", d["fest"])
    z = lade(os.path.join(o, "zeiten.json"))
    return z, os.path.join(o, "ton.m4a"), d["fest"] + ".html", z["dauer"]


def baue(d, ordner, tts=None, cfg=None, seiten=None):
    """Skript (dict) -> Pfad zum fertigen Video."""
    from ps1 import pruefen, stimme, ton
    os.makedirs(ordner, exist_ok=True)
    ziel = os.path.join(ordner, d["datei"] + ".mp4")
    with tempfile.TemporaryDirectory(dir=ordner) as tmp:
        if d.get("fest"):
            film, wav, seite, dauer = _fest(d)
        else:
            f, _ = pruefen.pruefe(d)
            if f:
                raise ValueError("Skript hat Fehler: " + "; ".join(f[:4]))
            x, zeilen, dauer = _sprich(d, tts, cfg)
            dauer = round(dauer * FPS) / FPS
            film, seite, wav = plane(d, zeilen, dauer, stimme.laut(x, dauer)), "index.html", os.path.join(tmp, "ton.wav")
            _wav(wav, ton.mische(x, dauer, film["szenen"], d.get("musik", "light"), nummer(d)))
        zeichne(film, range(round(dauer * FPS)), tmp, seite, seiten)
        _packen(tmp, wav, ziel)
    return ziel


def _schaetze(d):
    """Zeiten ohne Stimme (ca. 3,6 Wörter pro Sekunde), für Probebilder und Tests."""
    from ps1 import stimme
    t, zeilen = .04, []
    for s in d["szenen"]:
        w, a = [q for _, ww in stimme.saetze(s["text"]) for q in ww], t
        worte = []
        for q, st in w:
            n = (len(q) + 1.8) * .056
            worte.append([q, round(t, 3), round(t + n, 3), int(st)])
            t += n
        zeilen.append({"a": round(a, 3), "b": round(t, 3), "worte": worte})
        t += .1
    return zeilen, round(t * FPS) / FPS


def blatt(d, bild, je=2, spalten=12):
    """Kontaktbogen: je Einstellung ein paar Bilder, Zeiten geschätzt (braucht keine Stimme)."""
    from PIL import Image
    zeilen, dauer = _schaetze(d)
    n = int(dauer * FPS) + 2
    film = plane(d, zeilen, dauer, [abs(np.sin(i * .9)) * .9 for i in range(n)])
    zeiten = [s["a"] + (s["e"] - s["a"]) * q for s in film["schnitt"] for q in np.linspace(.2, .85, je)]
    with tempfile.TemporaryDirectory() as tmp:
        zeichne(film, [int(t * FPS) for t in zeiten], tmp)
        b = [Image.open(os.path.join(tmp, f"{i:05d}.png")).convert("RGB") for i in range(len(zeiten))]
        w, h = b[0].size
        bogen = Image.new("RGB", (spalten * w, -(-len(b) // spalten) * h))
        for i, x in enumerate(b):
            bogen.paste(x, (i % spalten * w, i // spalten * h))
        bogen.save(bild)
    return film


def main(a):
    from ps1 import pruefen
    if a[:1] == ["check"]:
        schlecht = 0
        for p in a[1:]:
            d = lade(p)
            f, h = ([], []) if d.get("fest") else pruefen.pruefe(d)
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
        film = blatt(lade(a[1]), a[2])
        print(len(film["schnitt"]), "Einstellungen, ca.", round(film["dauer"], 1), "s")
        return 0
    if a[:1] == ["render"] and len(a) >= 3:
        print(baue(lade(a[1]), a[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
