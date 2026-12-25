"""Was Julius' PC gerade macht (seit 24.12.2026, Julius: „dass man wirklich sieht, was das für ein Video ist“).

Der PC meldet sich beim Rendern alle paar Sekunden: POST /api/pc/status mit demselben Schlüssel wie die Videos (pc/melden.py).
    {"zustand": "rendert", "kanal": "kugeln", "datei": "kugeln-0012", "titel": "…", "bild": 320, "von": 555,
     "sekunden_je_bild": 2.1, "vorschau": "<letztes fertiges Bild als JPG oder PNG, base64>"}
Gemerkt wird nur der letzte Stand und ein kleines Vorschaubild. `video_je_kanal` sagt für den Baukasten, welches Video in welcher Bahn gerade wo ist.
"""
import base64
import binascii
import io
import json
import math
import os
import re
import subprocess
import time

import durchblick_inbox as di
import store

DATEI = "pc-status.json"
BILD = "pc-status.jpg"
MAX_KOERPER = 5 * 1024 * 1024
ZUSTAENDE = ("rendert", "schneidet", "schickt", "fertig")
LIVE = 180              # so lange gilt eine Meldung als „jetzt“
STILL = 26 * 3600       # länger nichts gehört: der PC war einen ganzen Tag aus
GROSS = (270, 480)


def _text(x, n=120):
    return re.sub(r"[\x00-\x1f\x7f]+", " ", str(x or "")).strip()[:n]


def _zahl(x, hoechstens):
    try:
        x = float(x or 0)
    except (TypeError, ValueError):
        return 0
    return min(hoechstens, max(0, x)) if math.isfinite(x) else 0


def _klein(roh, ziel):
    """Bild verkleinert und neu gespeichert (nie die Datei vom PC selbst ausliefern). False, wenn es kein brauchbares Bild ist."""
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(roh), formats=("JPEG", "PNG"))
        if im.width * im.height > 12_000_000:
            return False
        im = im.convert("RGB")
        im.thumbnail(GROSS)
        im.save(ziel + ".teil", "JPEG", quality=82)
    except Exception:  # noqa: BLE001  kaputtes Bild: dann eben ohne Vorschau
        return False
    os.replace(ziel + ".teil", ziel)
    return True


def melden(koerper, now=None):
    """Eine Meldung vom PC übernehmen. ValueError, wenn sie nicht lesbar ist."""
    d = json.loads(koerper.decode("utf-8"))
    if not isinstance(d, dict) or d.get("zustand") not in ZUSTAENDE:
        raise ValueError("zustand fehlt, erlaubt: " + ", ".join(ZUSTAENDE))
    now = now or time.time()
    alt = store.read(DATEI, {}) or {}
    neu = {"zustand": d["zustand"], "kanal": d.get("kanal") if d.get("kanal") in di.KANAELE else "", "datei": d.get("datei") if di.valid_name(d.get("datei")) else "",
           "titel": _text(d.get("titel")), "bild": int(_zahl(d.get("bild"), 99999)), "von": int(_zahl(d.get("von"), 99999)),
           "sekunden_je_bild": round(_zahl(d.get("sekunden_je_bild"), 600), 2), "zeit": now, "gesehen": now}
    gleich = neu["datei"] and neu["datei"] == alt.get("datei")
    neu["titel"] = neu["titel"] or (alt.get("titel") if gleich else "") or ""
    neu["foto"] = alt.get("foto", 0) if gleich else 0          # ein neues Video zeigt nie das Bild vom alten
    if isinstance(d.get("vorschau"), str) and d["vorschau"]:
        try:
            if _klein(base64.b64decode(d["vorschau"], validate=True), store.path(BILD)):
                neu["foto"] = int(now)
        except (binascii.Error, ValueError):
            pass
    if neu["zustand"] == "fertig":           # Lauf zu Ende: das letzte Video bleibt als „zuletzt“ stehen
        neu.update({k: alt.get(k) or neu[k] for k in ("kanal", "datei", "titel", "foto")})
    with store.LOCK:
        store.write(DATEI, neu)
    return {"ok": True}


def gesehen(now=None):
    """Jede andere Anfrage vom PC (Stimme, Vorrat, Video) zeigt auch, dass er an ist."""
    with store.LOCK:
        d = store.read(DATEI, {}) or {}
        d["gesehen"] = now or time.time()
        store.write(DATEI, d)


def zeigen(now=None):
    """Für die Zentrale: Stand mit Prozent und Restzeit. Ohne Meldung nur {"da": False}."""
    now = now or time.time()
    d = store.read(DATEI, {}) or {}
    if not d.get("gesehen"):
        return {"da": False}
    live = bool(d.get("zeit")) and now - d["zeit"] < LIVE and d.get("zustand") != "fertig"
    von, bild = d.get("von") or 0, min(d.get("bild") or 0, d.get("von") or 0)
    k = di.KANAELE.get(d.get("kanal")) or {}
    return {"da": True, "live": live, "zustand": d.get("zustand") or "", "gesehen": d["gesehen"], "still": now - d["gesehen"] > STILL,
            "kanal": d.get("kanal") or "", "kanalname": k.get("name") or "", "datei": d.get("datei") or "", "titel": d.get("titel") or "",
            "bild": bild, "von": von, "prozent": round(100 * bild / von) if von else 0,
            "rest": round((von - bild) * d.get("sekunden_je_bild", 0)) if live and d.get("zustand") == "rendert" else 0,
            "vorschau": f"api/pc/bild?v={d['foto']}" if d.get("foto") else ""}


def bild_von(name=""):
    """Pfad zum kleinen Bild: ohne Namen das letzte vom PC, sonst ein Bild aus einem Video in der Annahmestelle (einmal gebaut, dann gemerkt)."""
    if not name:
        p = store.path(BILD)
        return p if os.path.exists(p) else None
    if not di.valid_name(name):
        return None
    ziel = os.path.join(di.inbox_dir(), name + ".klein.jpg")
    if os.path.exists(ziel):
        return ziel
    mp4 = di.video_path(name)
    if not os.path.exists(mp4):
        return None
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.5", "-i", mp4, "-frames:v", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return ziel if r.returncode == 0 and _klein(r.stdout, ziel) else None


def bogen_von(name):
    """Pfad zur Bilder-Übersicht: ein ganzes Video auf einen Blick, mit der Sekunde an jedem Bild. Die ersten drei liegen in den ersten 3 Sekunden."""
    if not di.valid_name(name):
        return None
    ziel, mp4 = os.path.join(di.inbox_dir(), name + ".bogen.jpg"), di.video_path(name)
    if os.path.exists(ziel) or not os.path.exists(mp4):
        return ziel if os.path.exists(ziel) else None
    from PIL import Image, ImageDraw, ImageFont
    import videocheck
    schrift = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cartoon", "web", "fonts", "Poppins-Bold.ttf"), 14)
    try:
        info = videocheck._probe(mp4)
        dauer, bild = float(info["format"]["duration"]), next(s for s in info["streams"] if s.get("codec_type") == "video")
        quer = bild["width"] > bild["height"]
        n, je, breite = (20, 5, 240) if quer else (12, 6, 180)
        zeiten = [0.1, 1.5, 3.0] + [3 + (dauer - 3.4) * i / (n - 3) for i in range(1, n - 2)] if dauer > 8 else [dauer * i / n for i in range(n)]
        hoehe = round(breite * bild["height"] / bild["width"])
        bogen = Image.new("RGB", (je * (breite + 6) + 6, n // je * (hoehe + 6) + 6), "#111")
        for i, t in enumerate(zeiten):
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", "-vf", f"scale={breite}:{hoehe}", "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", "3", "-"],
                               capture_output=True, timeout=30)
            if r.returncode or not r.stdout:
                continue
            kachel = Image.open(io.BytesIO(r.stdout)).convert("RGB")
            d, text = ImageDraw.Draw(kachel), f"{int(t) // 60}:{int(t) % 60:02d}"
            d.rectangle((0, 0, 9 * len(text) + 6, 21), fill="#111")
            d.text((5, 0), text, fill="white", font=schrift)
            bogen.paste(kachel, (6 + i % je * (breite + 6), 6 + i // je * (hoehe + 6)))
        bogen.save(ziel + ".teil", "JPEG", quality=80)
    except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError):
        return None
    os.replace(ziel + ".teil", ziel)
    return ziel


def video_je_kanal(kanaele, pc=None, baut=None, now=None):
    """{Kanal: {titel, station, text, bild, prozent}}: welches Video in dieser Bahn gerade wo ist.
    Reihenfolge: wird gerade gebaut (PC oder Server) > wartet auf Julius > nächstes geplantes > heute hochgeladen."""
    now = now or time.time()
    pc, baut, states, out = pc or {}, baut or {}, store.read(di.STATE_FILE, {}) or {}, {}
    wartet = {}
    for w in di.pending():
        wartet.setdefault(w["kanal"], w)
    heute = time.strftime("%Y%m%d", time.localtime(now))
    for k in kanaele:
        kid = k["id"]
        mine = [(n, v) for n, v in states.items() if v.get("kanal", "durchblick") == kid]
        geplant = sorted(((v["zeit"], n) for n, v in mine if v.get("status") == "geplant" and v.get("zeit")))
        oben = sorted(((v.get("hochgeladen") or 0, n) for n, v in mine if v.get("status") == "hochgeladen"), reverse=True)
        if pc.get("live") and pc.get("kanal") == kid:
            out[kid] = {"station": "upload" if pc["zustand"] == "schickt" else "blender", "titel": pc["titel"] or "Neues Video", "bild": pc["vorschau"], "live": True,
                        "text": {"schickt": "kommt gerade an", "schneidet": "wird geschnitten"}.get(pc["zustand"]) or (f"{pc['prozent']} %" if pc["von"] else "fängt an"),
                        "prozent": pc["prozent"] if pc["zustand"] == "rendert" else 100}
        elif baut.get("kanal") == kid:
            out[kid] = {"station": "bauen", "titel": _text(baut.get("titel")) or "Neues Video", "bild": "", "text": "wird gebaut", "live": True}
        elif kid in wartet and k.get("freigabe"):
            out[kid] = {"station": "freigabe", "titel": wartet[kid]["titel"], "name": wartet[kid]["name"], "text": "wartet auf dein Ja"}
        elif geplant:
            out[kid] = {"station": "upload", "name": geplant[0][1], "text": _wann(geplant[0][0], now)}
        elif oben and time.strftime("%Y%m%d", time.localtime(oben[0][0])) == heute:
            out[kid] = {"station": "kanal", "name": oben[0][1], "text": "online seit " + time.strftime("%H:%M", time.localtime(oben[0][0]))}
        v = out.get(kid)
        if v and v.get("name"):
            if not v.get("titel"):
                try:
                    v["titel"] = di.meta_of(v["name"]).get("titel") or v["name"]
                except (OSError, ValueError):
                    v["titel"] = v["name"]
            v["bild"] = "api/pc/bild?name=" + v["name"]
    return out


def _wann(t, now):
    if t <= now:
        return "gleich"
    a, b = time.localtime(t), time.localtime(now)
    tage = (int(time.mktime(a[:3] + (12, 0, 0, 0, 0, -1))) - int(time.mktime(b[:3] + (12, 0, 0, 0, 0, -1))) + 7200) // 86400
    tag = {0: "heute", 1: "morgen"}.get(tage) or ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")[a.tm_wday]
    return f"{tag} {time.strftime('%H:%M', a)}"
