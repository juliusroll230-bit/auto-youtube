"""Schnitt „Spannung“ für Kundenvideos: aus einer langen Aufnahme werden hochkante Kurzvideos, bei denen man dranbleibt.

Das Prinzip von Julius (25.12.2026): sofort los ohne Begrüßung, vorn eine offene Frage, alle 2 bis 3 Sekunden ein neues Bild,
große Untertitel, die Auflösung erst am Ende. Hören, Sätze bewerten und Untertitel kommen aus clips.py, hier steckt nur der Ablauf:

    Wörter > Sätze ohne Anlauf > beste Stellen > Pausen und Ähms raus > Takte mit wechselndem Zoom > Rohfilm > Text im Bild

Der Rohfilm (ohne Schrift) bleibt liegen: Korrigiert Julius den Text, wird nur die Schrift neu gemacht (neu_bauen), auch ohne Original.
"""
import difflib
import json
import os
import re
import secrets
import shutil
import subprocess

import numpy as np

import audio
import clips
import facecrop
import hookcheck
import linkfrei
from pc import lautheit

W, H, FPS, RATE = clips.W, clips.H, 30, 48000
PAUSE = 0.45                 # längere Pausen fliegen raus
VOR, NACH = 0.08, 0.16       # so viel Luft bleibt vor und nach einem Wort
TAKT, TAKT_MIN = 3.0, 1.0    # Sekunden, die ein Bild höchstens und mindestens steht
ZOOMS, ZOOM_ENDE = (1.0, 1.1, 1.04, 1.15), 1.22
OHNE_WORTE = 20              # Kurzvideo ohne Sprache: höchstens so lang
AEHM = {"äh", "ähh", "ähm", "ähem", "öh", "öhm", "ehm", "hm", "hmm", "mhm", "uh", "uhm"}
KARTE_Y = 230                # Text im Bild sitzt unter der Kopfzeile von TikTok und YouTube

GRUSS = re.compile(r"^(?:(?:hallo|hallöchen|hey|hi|servus|moin|grüß\s+(?:gott|euch|dich)|guten\s+(?:tag|morgen|abend)|(?:herzlich\s+)?willkommen)\b[^.!?,:]*[.!?,:]+\s*)+", re.I)
NAME = re.compile(r"^(?:und\s+)?(?:[Ii]ch\s+bin|[Mm]ein\s+Name\s+ist|[Ii]ch\s+heiße|[Ww]ir\s+sind)\s+(?:der\s+|die\s+|das\s+)?[A-ZÄÖÜ][\w-]+(?:\s+[A-ZÄÖÜ][\w-]+)*"
                  r"(?:,?\s+(?:von|vom|aus|bei|der|die|Inhaber\w*|Chef\w*)\b.{0,60})?[.!]$")
ANSAGE = re.compile(r"^(?:.{0,80}?\b)?(?:heute|jetzt|in\s+diesem\s+video|in\s+dem\s+video)\s+(?:zeig|erklär|verrat|erzähl)\w*\s+(?:ich|wir)\s+(?:(?:euch|dir|ihnen|mal|kurz)\s*)*,?\s*", re.I)

INHALTSLOS = re.compile(r"^(?:et)?was\s+(?:aus|über|von|zu|zum|zur|neues|anderes|ganz)\b", re.I)       # „heute erzähle ich euch was aus der Backstube“
WECHSEL = re.compile(r"^(?:(?:so|okay|ok|gut|ja|also|und|jetzt|nun|dann|aber|kommen\s+wir|weiter|now|next|moving\s+on)\b[\s,.!]*)+"
                     r"(?:(?:noch|mal|geht\s+es|geht's|mit|kurz|ganz|zu|zum|zur|to|an|der|die|das|dem|einem|einer|eine|ein)\s+)*"
                     r"(?:(?:et)?was\s+(?:ganz\s+)?(?:anderes|neues)|(?:nächste|zweite|dritte|vierte|andere)[nmrs]?\s+(?:thema|frage|punkt|tipp|sache|geschichte)|"
                     r"something\s+else|(?:next|other|another)\s+(?:topic|question|tip|story))\b.{0,30}$", re.I)

OFFEN = re.compile(r"\b(?:plötzlich|nicht\s+mehr|kein\w*\s+mehr|verschw(?:and|unden|inde\w*)|keiner|trotzdem|rätsel\w*|seltsam\w*|falsch\w*|suddenly|disappeared|wrong)\b", re.I)


# --- Sätze --------------------------------------------------------------------------------------

def _satz(woerter):
    return {"s": woerter[0]["s"], "e": woerter[-1]["e"], "words": woerter, "text": " ".join(w["w"] for w in woerter)}


def ohne_anlauf(saetze):
    """Begrüßung, Vorstellung und „Heute zeige ich euch“ am Anfang weg. Es bleibt immer mindestens ein Satz."""
    rest = list(saetze)
    while rest:
        text = rest[0]["text"]
        ende = max([m.end() for m in (GRUSS.match(text), ANSAGE.match(text)) if m], default=0)
        if not ende and not NAME.match(text):
            break
        woerter = rest[0]["words"][len(text[:ende].split()):] if ende else []
        if not woerter or INHALTSLOS.match(" ".join(w["w"] for w in woerter)):
            rest = rest[1:]
            continue
        erstes = {**woerter[0], "w": woerter[0]["w"][:1].upper() + woerter[0]["w"][1:]}
        rest[0] = _satz([erstes] + woerter[1:])
    return rest or list(saetze[-1:])


def _luft(woerter):
    """Merkt sich je Wort, wo davor und danach geschnitten werden darf, ohne ein Nachbarwort anzuschneiden."""
    out = []
    for i, w in enumerate(woerter):
        vor = max(0.0, w["s"] - woerter[i - 1]["e"]) if i else w["s"]
        nach = max(0.0, woerter[i + 1]["s"] - w["e"]) if i + 1 < len(woerter) else NACH * 2
        out.append({**w, "i": i, "a": w["s"] - min(VOR, vor / 2), "b": w["e"] + min(NACH, nach / 2)})
    return out


def stuecke(woerter):
    """Zusammenhängende Stücke ohne lange Pausen und ohne „ähm“."""
    if woerter and "a" not in woerter[0]:
        woerter = _luft(woerter)
    out = []
    for w in woerter:
        if clips._plain(w["w"]) in AEHM:
            continue
        letztes = out[-1]["worte"][-1] if out else None
        if letztes and w["i"] == letztes["i"] + 1 and w["s"] - letztes["e"] <= PAUSE:
            out[-1]["worte"].append(w)
            out[-1]["e"] = w["b"]
        else:
            out.append({"s": w["a"], "e": w["b"], "worte": [w]})
    return out


def _teilen(st):
    """Teilt ein Stück an Wortgrenzen, bis kein Bild länger als TAKT steht. Am liebsten nach einem Satzzeichen."""
    if st["e"] - st["s"] <= TAKT:
        return [st]
    mitte, best = (st["s"] + st["e"]) / 2, None
    for i, (a, b) in enumerate(zip(st["worte"], st["worte"][1:]), 1):
        t = (a["e"] + b["s"]) / 2
        if st["s"] + TAKT_MIN <= t <= st["e"] - TAKT_MIN:
            wert = abs(t - mitte) - (0.4 if re.search(r"[.,!?:;…]$", a["w"]) else 0)
            if best is None or wert < best[0]:
                best = (wert, t, i)
    if not best:
        return [st]
    _, t, i = best
    return _teilen({"s": st["s"], "e": t, "worte": st["worte"][:i]}) + _teilen({"s": t, "e": st["e"], "worte": st["worte"][i:]})


def staerkster(saetze):
    """Der Satz, der am neugierigsten macht. Nie aus dem letzten Drittel, dort steckt die Auflösung."""
    ende = saetze[0]["s"] + (saetze[-1]["e"] - saetze[0]["s"]) * 0.67
    vorn = [s for s in saetze[:-1] if s["s"] < ende] or saetze[:1]
    return max(vorn, key=clips.hook_points)


def haken_text(satz):
    """Text oben im Bild: bis zu zwölf Wörter ganz, erst längere Sätze enden mit „…“."""
    return linkfrei.clean(re.sub(r"(?<!\.)\.$", "", clips.hook_text(satz, 12))) if satz else ""


def ablauf(saetze):
    """Schnittliste: [{s, e, worte, zoom, vorgezogen}]. Fängt die Stelle schwach an, rückt der stärkste Satz nach vorn."""
    zahl, gruppen, woerter = 0, [], _luft([w for s in saetze for w in s["words"]])
    for s in saetze:
        gruppen.append(woerter[zahl:zahl + len(s["words"])])
        zahl += len(s["words"])
    kopf, k = staerkster(saetze), 0
    if kopf is not saetze[0] and kopf["e"] - kopf["s"] <= 4 and clips.hook_points(kopf) >= max(3, clips.hook_points(saetze[0]) + 1.5):
        k = next(i for i, s in enumerate(saetze) if s is kopf)
    teile = ([stuecke(gruppen[k])] if k else []) + [stuecke([w for i, g in enumerate(gruppen) if not k or i != k for w in g])]
    out = [{**t, "vorgezogen": bool(k) and n == 0} for n, teil in enumerate(teile) for st in teil for t in _teilen(st)]
    return _zoomen(out)


def _zoomen(takte):
    z, seit = 0, 0.0
    for n, t in enumerate(takte):
        if n and seit >= 0.8:     # sehr kurze Takte behalten den Zoom, sonst flackert es
            z, seit = z + 1, 0.0
        t["zoom"] = ZOOMS[z % len(ZOOMS)]
        seit += t["e"] - t["s"]
    if len(takte) > 1:
        takte[-1]["zoom"] = ZOOM_ENDE
    return takte


def zeiten(takte):
    """Die Wörter mit ihren Zeiten im fertigen Kurzvideo."""
    out, t0 = [], 0.0
    for t in takte:
        dauer = t["e"] - t["s"]
        for w in t["worte"]:
            out.append({"w": w["w"], "s": round(t0 + max(0.0, w["s"] - t["s"]), 3), "e": round(t0 + min(dauer, w["e"] - t["s"]), 3)})
        t0 += dauer
    return out


def als_text(woerter):
    """Untertitel zum Bearbeiten: ein Satz je Zeile."""
    return re.sub(r"(?<=[.!?…]) ", "\n", " ".join(w["w"] for w in woerter))


def worte_neu(alt, text):
    """Korrigierter Untertitel-Text auf die alten Zeiten gelegt."""
    neu = text.split()
    if not neu or not alt:
        return []
    out = []
    for art, a1, a2, n1, n2 in difflib.SequenceMatcher(None, [w["w"] for w in alt], neu, autojunk=False).get_opcodes():
        if art == "delete":
            continue
        if art == "insert":      # neue Wörter teilen sich die Zeit mit dem Wort davor (oder danach, ganz am Anfang)
            if out:
                letztes = out.pop()
                von, bis, woerter = letztes["s"], letztes["e"], [letztes["w"]] + neu[n1:n2]
            else:
                von, bis, woerter = max(0.0, alt[0]["s"] - 0.3), alt[0]["s"], neu[n1:n2]
        elif a2 - a1 == n2 - n1:
            out += [{**w, "w": x} for w, x in zip(alt[a1:a2], neu[n1:n2])]
            continue
        else:
            von, bis, woerter = alt[a1]["s"], alt[a2 - 1]["e"], neu[n1:n2]
        schritt = (bis - von) / len(woerter)
        out += [{"w": x, "s": round(von + i * schritt, 3), "e": round(von + (i + 1) * schritt, 3)} for i, x in enumerate(woerter)]
    return out


def pruefung(haken, takte, saetze):
    """Spannungs-Check. Nur, was sich messen lässt: Ob sich die Auflösung lohnt, sieht nur ein Mensch."""
    vorn = f"{haken} {' '.join(w['w'] for t in takte[:2] for w in t['worte'])}"
    erstes = next((w for t in takte for w in t["worte"]), None)
    sofort = bool(takte) and (not erstes or (erstes["s"] - takte[0]["s"] < 0.35 and not GRUSS.match(" ".join(w["w"] for w in takte[0]["worte"]) + ",")))
    laengster = max([t["e"] - t["s"] for t in takte], default=0)
    ende = saetze[-1]["text"] if saetze else ""
    return [
        {"name": "Startet sofort", "ok": sofort, "text": "Kein Hallo, kein Intro." if sofort else "Am Anfang ist noch Leerlauf oder eine Begrüßung."},
        {"name": "Offene Frage", "ok": "?" in vorn or bool(OFFEN.search(vorn)) or any(clips._plain(w) in clips.HOOK_WORDS for w in vorn.split()),
         "text": "Der Text im Bild oder die ersten Sätze sollen neugierig machen, ohne die Antwort zu verraten."},
        {"name": "Alle 2 bis 3 s neues Bild", "ok": 0 < laengster <= TAKT + 0.05, "text": f"Längstes Bild: {laengster:.1f} Sekunden.".replace(".", ",", 1)},
        {"name": "Sauberes Ende", "ok": bool(re.search(r"[.!…]$", ende)),
         "text": "Endet mit einem ganzen Satz. Ob sich die Auflösung lohnt, bitte selbst ansehen." if saetze else "Ohne Sprache: bitte selbst ansehen, ob das Ende etwas auflöst."},
    ]


# --- Stellen aussuchen ------------------------------------------------------------------------------

def _frei(a, b, genutzt):
    return all(b <= x or a >= y for x, y in genutzt)


def themen(saetze):
    """Teilt bei „So, und jetzt noch was anderes“. Die Überleitung selbst fliegt raus."""
    out = [[]]
    for s in saetze:
        if WECHSEL.match(s["text"]):
            out.append([])
        else:
            out[-1].append(s)
    return [t for t in out if t] or [saetze]


def stellen(saetze, laenge, anzahl, genutzt=()):
    """Die besten Stellen als Listen von Sätzen, nie über einen Themenwechsel hinweg.
    Gerechnet wird ohne Pausen, also mit der echten Länge im fertigen Video."""
    kurz, lang = max(6, laenge * 0.6), laenge * 1.15
    alle, kandidaten, uhr = [], [], 0.0
    for thema in themen(saetze):
        dicht, t = [], uhr
        for s in thema:
            d = sum(x["e"] - x["s"] for x in stuecke(s["words"]))
            dicht.append({**s, "s": t, "e": t + d})
            t += d
        alle.append((t - uhr, thema, dicht))
        uhr = t
    lange = [x for x in alle if x[0] >= 6] or [max(alle, key=lambda x: x[0])]      # ein Rest von zwei Sekunden ist kein eigenes Video
    for dauer, thema, dicht in lange:
        mindestens = dauer - 0.01 if dauer <= lang and not genutzt else min(kurz, dauer)
        for c in clips.candidates(dicht, [], "", mindestens, lang):
            if _frei(thema[c["i"]]["s"], thema[c["j"]]["e"], genutzt):
                kandidaten.append({**c, "saetze": thema[c["i"]:c["j"] + 1]})
    if not kandidaten and not genutzt:   # lauter Riesensätze: ab dem stärksten so viele, wie hineinpassen
        _, thema, dicht = max(lange, key=lambda x: x[0])
        i = thema.index(staerkster(thema))
        j = next((j for j in range(len(thema) - 1, i, -1) if dicht[j]["e"] - dicht[i]["s"] <= lang), i)
        return [thema[i:j + 1]]
    return [c["saetze"] for c in clips.pick(kandidaten, anzahl, gap=0)]


def fenster(quelle, info, laenge, anzahl, genutzt=()):
    """Ohne Sprache: die lebhaftesten Abschnitte, in gleich lange Takte geteilt."""
    dauer = info["duration"]
    laenge = min(laenge, OHNE_WORTE, dauer)
    if dauer <= laenge * 1.3 and not genutzt:
        wahl = [{"start": 0.0, "end": dauer}]
    else:
        wahl = clips.pick([f for f in clips.energy_windows(clips.loudness(quelle) if info["audio"] else [], dauer, laenge, max(2, anzahl))
                           if f["end"] - f["start"] >= min(6, laenge) and _frei(f["start"], f["end"], genutzt)], anzahl, gap=0)
    out = []
    for f in wahl:
        n = max(1, round((f["end"] - f["start"]) / 2.4))
        schritt = (f["end"] - f["start"]) / n
        out.append(_zoomen([{"s": f["start"] + i * schritt, "e": f["start"] + (i + 1) * schritt, "worte": [], "vorgezogen": False} for i in range(n)]))
    return out


# --- Bild ------------------------------------------------------------------------------------------

def ist_hdr(pfad):
    """iPhones filmen in HDR (HLG). Ohne Umrechnung sähe das Bild überall sonst grau und flau aus."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer", "-of", "csv=p=0", pfad],
                         capture_output=True, text=True, timeout=60).stdout
    return "arib-std-b67" in out or "smpte2084" in out


def _farben():
    filter_ = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, timeout=60).stdout
    if " zscale " not in filter_:
        return ""
    return ",zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv"


def _gerade(x):
    return int(round(x / 2)) * 2


def ausschnitt(info, zoom, mitte):
    """ffmpeg-Filter für einen Takt. mitte = Gesicht als Anteil der Breite; None bei Querformat = ganzes Bild vor weichem Hintergrund."""
    b, h = info["width"], info["height"]
    if mitte is None and b > h * 1.05:
        fb = _gerade(W * 1.2 * zoom)
        fh = _gerade(fb * h / b)
        return (f"split[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=sigma=8,scale={W}:{H}:flags=bicubic,"
                f"eq=brightness=-0.12:saturation=1.15[bg];[b]scale={fb}:{fh}:flags=lanczos,crop={W}:min(ih\\,{H})[fg];[bg][fg]overlay=0:(H-h)/2")
    f = max(W / b, H / h) * zoom
    sb, sh = max(W, _gerade(b * f)), max(H, _gerade(h * f))
    x = min(max(0, int((0.5 if mitte is None else mitte) * sb - W / 2)), sb - W)
    return f"scale={sb}:{sh}:flags=lanczos,crop={W}:{H}:{x}:{int((sh - H) * 0.38)}"


def _gesichter(quelle, info, takte):
    """Je Takt die Mitte des Gesichts, None = keins gefunden. Bei Querformat nur, wenn meistens jemand zu sehen ist."""
    von, bis = min(t["s"] for t in takte), max(t["e"] for t in takte)
    try:
        messung = [(von + t, x) for t, x in facecrop.detect(quelle, von, bis - von, info["width"], info["height"]) or []]
    except Exception:       # ohne OpenCV oder bei einem Fehler bleibt es bei der Bildmitte
        messung = []
    alle = [x for _, x in messung if x is not None]
    if not alle or (info["width"] > info["height"] * 1.05 and len(alle) < len(messung) / 2):
        return [None] * len(takte)
    out = []
    for t in takte:
        hier = [x for z, x in messung if x is not None and t["s"] - 0.5 <= z <= t["e"] + 0.5]
        out.append(float(np.median(hier or alle)))
    return out


# --- Ton ------------------------------------------------------------------------------------------

def _hoeren(pfad, von=0.0, dauer=None):
    args = ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{von:.3f}"] + (["-t", f"{dauer:.3f}"] if dauer else []) + \
        ["-i", pfad, "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", "2", "-ar", str(RATE), "-f", "s16le", "-"]
    roh = subprocess.run(args, capture_output=True, timeout=1800, check=True).stdout
    return np.frombuffer(roh, np.int16).reshape(-1, 2).astype(np.float32) / 32768


def ton(quelle, info, takte, ordner, mit_sprache):
    """Der Ton zum Schnitt, auf YouTube-Lautstärke. Ohne (hörbaren) Ton läuft selbst erzeugte Musik."""
    laenge = int(round(sum(t["e"] - t["s"] for t in takte) * RATE))
    out = np.zeros((laenge, 2), np.float32)
    if info["audio"]:
        von = min(t["s"] for t in takte)
        alles = _hoeren(quelle, von, max(t["e"] for t in takte) - von + 0.1)
        cum, blende = 0.0, int(0.006 * RATE)
        for n, t in enumerate(takte):
            a, b = int(round(cum * RATE)), int(round((cum + t["e"] - t["s"]) * RATE))
            anfang = int(round((t["s"] - von) * RATE))
            teil = alles[anfang:anfang + b - a].copy()
            if len(teil) > 2 * blende:     # an Sprüngen kurz blenden, sonst knackt es
                if not n or abs(takte[n - 1]["e"] - t["s"]) > 1e-6:
                    teil[:blende] *= np.linspace(0, 1, blende)[:, None]
                if n + 1 == len(takte) or abs(takte[n + 1]["s"] - t["e"]) > 1e-6:
                    teil[-blende:] *= np.linspace(1, 0, blende)[:, None]
            out[a:a + len(teil)] += teil[:max(0, laenge - a)]
            cum += t["e"] - t["s"]
    if not mit_sprache and (not info["audio"] or lautheit.lufs(out, RATE) < -45):
        musik = _hoeren(clips.write_music(os.path.join(ordner, "musik.wav"), laenge / RATE, seed=quelle))
        out = np.pad(musik, ((0, max(0, laenge - len(musik))), (0, 0)))[:laenge]
    if not np.abs(out).max() > 0:
        return out
    out = lautheit.angleichen(out, RATE)
    vorn = sum(t["e"] - t["s"] for t in takte if t["vorgezogen"])
    if vorn:     # leises Wusch auf dem Schnitt nach dem vorgezogenen Satz
        w = np.asarray(audio.whoosh(RATE), np.float32)
        a = max(0, int(vorn * RATE) - len(w) // 2)
        w = w[:laenge - a]
        out[a:a + len(w)] += (w / max(1e-6, np.abs(w).max()) * 0.16)[:, None]
        out = lautheit.begrenzen(out, RATE, 10 ** (lautheit.SPITZE / 20))
    return out


# --- Bauen ----------------------------------------------------------------------------------------

def _rohfilm(quelle, info, takte, ziel, arbeit, mit_sprache, melde):
    farben = _farben() if ist_hdr(quelle) else ""
    mitten = _gesichter(quelle, info, takte)
    cum, liste = 0.0, []
    for n, (t, mitte) in enumerate(zip(takte, mitten)):
        melde(n / len(takte))
        bilder = round((cum + t["e"] - t["s"]) * FPS) - round(cum * FPS)
        cum += t["e"] - t["s"]
        if bilder < 1:
            continue
        name = f"takt{n:03d}.mp4"
        clips._ffmpeg(["-ss", f"{t['s']:.3f}", "-i", quelle, "-filter_complex",
                       f"[0:v]fps={FPS}:start_time=0,tpad=stop_mode=clone:stop_duration=2,{ausschnitt(info, t['zoom'], mitte)}{farben},setsar=1,format=yuv420p[v]",
                       "-map", "[v]", "-an", "-frames:v", str(bilder), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-bf", "0", name], cwd=arbeit)
        liste.append(f"file '{name}'\n")
    with open(os.path.join(arbeit, "liste.txt"), "w", encoding="utf-8") as f:
        f.writelines(liste)
    pcm = (np.clip(ton(quelle, info, takte, arbeit, mit_sprache), -1, 1) * 32767).astype("<i2")
    with open(os.path.join(arbeit, "ton.raw"), "wb") as f:
        f.write(pcm.tobytes())
    clips._ffmpeg(["-f", "concat", "-safe", "0", "-i", "liste.txt", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "ton.raw", "-map", "0:v", "-map", "1:a",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", ziel], cwd=arbeit)
    return round(cum, 2)


def _schreibbar(text):
    """Nur Zeichen, die unsere Schrift kennt. Ein Emoji käme sonst als leeres Kästchen ins Bild."""
    from PIL import ImageFont
    f = ImageFont.truetype(os.path.join(clips.FONTS, "InterDisplay-Black.otf"), 40)
    leer = bytes(f.getmask("\uffff"))
    return " ".join("".join(c for c in text if c.isspace() or bytes(f.getmask(c)) != leer).split())


def karte(text, pfad, dunkel=False):
    """Text im Bild als abgerundete Karte mit weichem Schatten, Zeilen möglichst gleich lang."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    breite, woerter = 780, text.split()

    def umbrechen(f, grenze):
        zeilen = [""]
        for w in woerter:
            neu = f"{zeilen[-1]} {w}".strip()
            if zeilen[-1] and f.getlength(neu) > grenze:
                zeilen.append(w)
            else:
                zeilen[-1] = neu
        return zeilen
    for px in range(76, 38, -4):
        schrift = ImageFont.truetype(os.path.join(clips.FONTS, "InterDisplay-Black.otf"), px)
        zeilen = umbrechen(schrift, breite)
        if len(zeilen) <= 3 and max(schrift.getlength(z) for z in zeilen) <= breite:
            break
    schmal = next((umbrechen(schrift, g) for g in range(200, breite, 20)
                   if len(umbrechen(schrift, g)) == len(zeilen) and max(schrift.getlength(z) for z in umbrechen(schrift, g)) <= g), zeilen)
    hoch, px_, rand = int(px * 1.18), 40, 40
    b, h = int(max(schrift.getlength(z) for z in schmal)) + 2 * px_, hoch * len(schmal) + 48
    bild = Image.new("RGBA", (b + 2 * rand, h + 2 * rand), (0, 0, 0, 0))
    schatten = Image.new("L", bild.size, 0)
    ImageDraw.Draw(schatten).rounded_rectangle((rand, rand + 8, rand + b, rand + h + 8), 34, fill=130)
    bild.putalpha(schatten.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(bild)
    d.rounded_rectangle((rand, rand, rand + b, rand + h), 34, fill=(11, 11, 12, 255) if dunkel else (255, 255, 255, 255))
    for i, z in enumerate(schmal):
        d.text((rand + b / 2, rand + 24 + hoch * (i + 0.5)), z, font=schrift, fill=(255, 255, 255, 255) if dunkel else (11, 11, 12, 255), anchor="mm")
    bild.save(pfad)


def _beschriften(ordner, arbeit, roh, name, plan, aufruf):
    """Rohfilm + Untertitel + Text im Bild + Aufruf am Ende = fertiges Kurzvideo mit Vorschaubild."""
    dauer = plan["sekunden"]
    with open(os.path.join(arbeit, "text.ass"), "w", encoding="utf-8") as f:
        f.write(clips.ass([{**w, "w": _schreibbar(w["w"]) or w["w"]} for w in plan["worte"]], 0, dauer))
    args, graph, letzte = ["-i", os.path.join(ordner, roh)], f"[0:v]subtitles=text.ass:fontsdir='{clips.FONTS}'[v0]", "v0"
    karten = []
    if _schreibbar(plan["haken"]):
        karten.append((_schreibbar(plan["haken"]), 0.0, min(3.2, dauer), False))
    if _schreibbar(aufruf) and dauer >= 8:
        karten.append((_schreibbar(aufruf), dauer - 3.0, 3.0, True))
    for n, (text, von, lang, dunkel) in enumerate(karten, 1):
        karte(text, os.path.join(arbeit, f"karte{n}.png"), dunkel)
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{lang:.2f}", "-i", f"karte{n}.png"]
        blende = f"fade=t=in:d=0.25:alpha=1,setpts=PTS+{von:.3f}/TB" if von else f"fade=t=out:st={lang - 0.3:.2f}:d=0.3:alpha=1"
        hoch = f"{KARTE_Y - 40}+36*pow(max(0\\,1-(t-{von:.3f})/0.3)\\,3)" if von else str(KARTE_Y - 40)
        graph += f";[{n}:v]format=rgba,{blende}[k{n}];[{letzte}][k{n}]overlay=(W-w)/2:'{hoch}':eof_action=pass[v{n}]"
        letzte = f"v{n}"
    # Ab ffmpeg 7 gilt das Farb-Etikett am Bild, nicht mehr -color_primaries und -color_trc
    clips._ffmpeg(args + ["-filter_complex", graph + f";[{letzte}]format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709[aus]", "-map", "[aus]", "-map", "0:a", "-c:a", "copy", "-c:v", "libx264", "-preset", "fast",
                          "-crf", "20", "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                          "-map_metadata", "-1", "-movflags", "+faststart", "fertig.mp4"], cwd=arbeit)
    clips._ffmpeg(["-ss", "0.5", "-i", "fertig.mp4", "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", "fertig.jpg"], cwd=arbeit, timeout=120)
    with open(os.path.join(arbeit, "fertig.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False)
    for endung in ("mp4", "jpg", "json"):
        os.replace(os.path.join(arbeit, "fertig." + endung), os.path.join(ordner, f"{name}.{endung}"))
    return {"datei": name + ".mp4", "bild": name + ".jpg", "plan": name + ".json", "haken": plan["haken"], "worte": als_text(plan["worte"]), "sekunden": dauer}


class _Arbeit:
    """Ein leerer Arbeitsordner neben den Kundendateien (gleiche Festplatte), danach wieder weg. Es läuft immer nur ein Schnitt."""

    def __init__(self, ordner):
        self.pfad = os.path.join(ordner, "arbeit")

    def __enter__(self):
        shutil.rmtree(self.pfad, ignore_errors=True)
        os.makedirs(self.pfad)
        return self.pfad

    def __exit__(self, *_):
        shutil.rmtree(self.pfad, ignore_errors=True)


def _verstehen(quelle, merken, sprache, melde):
    """Wörter mit Zeiten. Einmal gehört, wird gemerkt: Nochmal schneiden geht dann sofort los."""
    if os.path.exists(merken):
        with open(merken, encoding="utf-8") as f:
            return json.load(f)
    hoeren = clips.TRANSCRIBE or clips.whisper_words

    def fortschritt(p):
        melde(f"Hört zu, {int(p * 100)} %")
    try:
        worte = hoeren(quelle, sprache, "small", fortschritt)["words"]     # „small“ versteht Deutsch deutlich besser als „base“
    except Exception:
        worte = hoeren(quelle, sprache, "base", fortschritt)["words"]      # steckt im Paket, falls der Download nicht klappt
    with open(merken + ".neu", "w", encoding="utf-8") as f:
        json.dump(worte, f, ensure_ascii=False)
    os.replace(merken + ".neu", merken)
    return worte


def schneiden(quelle, ordner, kunde, video, melde):
    """Schneidet aus einem Kundenvideo die Kurzvideos. Gibt je Kurzvideo ein dict für kunden.py zurück."""
    info = clips.probe(quelle)
    if info["duration"] < 4:
        raise ValueError("Das Video ist zu kurz, es sollte mindestens 4 Sekunden haben.")
    genutzt, notiz, anzahl = [tuple(x) for x in video.get("genutzt") or []], video.get("notiz") or "", kunde["clips"]
    melde("Hört zu")
    worte = _verstehen(quelle, os.path.join(ordner, video["id"] + ".worte.json"), kunde["sprache"], melde) if info["audio"] else []
    worte = [w for w in worte if w["s"] < info["duration"] - 0.05]
    if len(worte) >= 8:
        teile = [(ablauf(s), s) for s in stellen(ohne_anlauf(clips.sentences(worte)), kunde["laenge"], anzahl, genutzt)]
    else:
        teile = [(t, []) for t in fenster(quelle, info, kunde["laenge"], anzahl, genutzt)]
    if not teile:
        raise ValueError("In diesem Video ist keine weitere gute Stelle mehr frei.")
    out = []
    for nr, (takte, saetze) in enumerate(teile, 1):
        def stand(p, nr=nr):
            melde(f"Schneidet Kurzvideo {nr} von {len(teile)}, {int(p * 100)} %")
        kopf = staerkster(saetze) if saetze else None
        if kopf and clips.hook_points(kopf) < 2 and notiz:
            kopf = None         # nichts Spannendes gesagt: dann lieber die Notiz des Kunden
        haken = haken_text(kopf["text"] if kopf else notiz)
        titel = linkfrei.clean(clips.title_text(kopf["text"] if kopf else notiz or kunde["name"]))
        name = f"{video['id']}-{secrets.token_hex(3)}"
        with _Arbeit(ordner) as arbeit:
            stand(0)
            sekunden = _rohfilm(quelle, info, takte, os.path.join(arbeit, "roh.mp4"), arbeit, bool(saetze), lambda p: stand(p * 0.7))
            os.replace(os.path.join(arbeit, "roh.mp4"), os.path.join(ordner, name + ".roh.mp4"))
            stand(0.75)
            plan = {"haken": haken, "worte": zeiten(takte), "sekunden": sekunden}
            fertig = _beschriften(ordner, arbeit, name + ".roh.mp4", name, plan, kunde["aufruf"])
        out.append({**fertig, "roh": name + ".roh.mp4", "titel": titel, "check": pruefung(haken, takte, saetze),
                    "von": round(min(t["s"] for t in takte), 2), "bis": round(max(t["e"] for t in takte), 2)})
    return out


def neu_bauen(ordner, clip, kunde):
    """Neuer Text im Bild oder korrigierte Untertitel: nur die Schrift neu, der Schnitt bleibt. Gibt die geänderten Felder zurück."""
    with open(os.path.join(ordner, clip["plan"]), encoding="utf-8") as f:
        plan = json.load(f)
    plan["haken"] = clip["haken"]
    plan["worte"] = worte_neu(plan["worte"], clip["worte"])
    name = f"{clip['roh'].removesuffix('.roh.mp4')}-{secrets.token_hex(2)}"
    with _Arbeit(ordner) as arbeit:
        neu = _beschriften(ordner, arbeit, clip["roh"], name, plan, kunde["aufruf"])
    check = [dict(c) for c in clip.get("check") or []]
    for c in check:
        if c["name"] == "Offene Frage":
            c["ok"] = pruefung(clip["haken"], [{"s": 0, "e": 1, "worte": plan["worte"][:12]}], [])[1]["ok"]
    return {**neu, "check": check}
