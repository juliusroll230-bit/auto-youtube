"""Stimme der Schiefstadt-Videos: spricht die Szenen und merkt sich, wann jedes Wort kommt.

Erzähler ist die Figur „ich“. In der App spricht die ElevenLabs-Stimme aus stimmen.PC, geht sie gerade nicht, wartet das Video.
Piper (Thorsten, fröhlich, leicht höher) spricht nur Proben von Hand.
"""
import re

import numpy as np

SR = 44100
PAUSE, SATZPAUSE = 0.10, 0.09
LANG_PAUSE, LANG_SATZ, KAPITELPAUSE = 0.18, 0.15, 0.8   # lange Videos: etwas mehr Luft, vor jedem Kapitel eine Pause
HOCH, LANG = 1.10, 0.80            # Piper: etwas höher und zügig (Julius' Testvideo vom 23.12.)
EL_TEMPO = 1.05                     # etwas flotter klingt fröhlicher (Julius 24.12.)
WEIBLICH = ("lang", "zopf", "dutt")


def saetze(text):
    """[(gesprochener Satz, [(Wort im Bild, Schlüsselwort?)])]"""
    r, akt, stark = [], [], False
    for w in text.split():
        an = stark or w.startswith("*")
        stark = an and not re.search(r"\*[^\w*]*$", w[1:] if w.startswith("*") else w)
        akt.append((w.replace("*", ""), an))
        if re.search(r"[.!?][“”\"]?$", akt[-1][0]):
            r.append(akt)
            akt = []
    if akt:
        r.append(akt)
    return [(" ".join(w for w, _ in s), s) for s in r]


def weiblich(aussehen):
    return bool(aussehen.get("frau", aussehen.get("haare") in WEIBLICH or aussehen.get("rock")))


def _rand(x, sr):
    """Stille vorn und hinten weg."""
    n = max(1, int(.01 * sr))
    e = np.where(np.convolve(np.abs(x), np.ones(n) / n, "same") > .012)[0]
    return x[max(0, e[0] - int(.02 * sr)):e[-1] + int(.05 * sr)] if len(e) else x


def piper(tts, sprache="de"):
    import make_short
    if sprache == "en" and not make_short.voice_model("english"):
        raise RuntimeError("Die englische Stimme fehlt")      # nie Englisch mit der deutschen Stimme

    def sag(text, wer, aussehen):
        h = float(aussehen.get("stimme", 1))
        if sprache == "en":        # eine englische Stimme für alle: Figuren unterscheiden sich in der Tonhöhe
            art, hoch, lang = "english", 1.0 if wer in ("erzaehler", "ich") else (1.2 if weiblich(aussehen) else .93) * h, 1.26 if wer == "erzaehler" else .92
        elif wer == "erzaehler":
            art, hoch, lang = "klar", 1.0, .90
        elif wer == "ich":
            art, hoch, lang = "aufgeregt", HOCH, LANG
        elif weiblich(aussehen):
            art, hoch, lang = "zweite", 1.04 * h, .86
        else:
            art, hoch, lang = "ruhig", .97 * h, .84
        x = make_short.speak_piper(tts, text, art, length_scale=lang * hoch)
        return make_short._repitch(_rand(np.asarray(x, np.float32), tts.config.sample_rate), hoch), tts.config.sample_rate
    return sag


def eleven(key, kanal="schief", sprache="de", erzaehler=None):
    """erzaehler: Kürzel aus stimmen.VOICES, wenn der Kanal gerade zwei Stimmen testet, sonst die feste Stimme des Kanals."""
    import elevenlabs
    import make_short
    import stimmen
    eins, zwei, w = ("finn", "basti", "alma") if sprache == "de" else ("alan", "liam", "alice")      # Nebenrollen in der Sprache des Videos
    wer_ = erzaehler or stimmen.PC[kanal]
    haupt, frau, mann = (stimmen.by_id(i)["voice_id"] for i in (wer_, w, zwei if wer_ == eins else eins))

    def sag(text, wer, aussehen):
        haupt_ = wer in ("ich", "erzaehler")
        h = 1.0 if haupt_ else float(aussehen.get("stimme", 1))
        x = elevenlabs.speak(text, key, haupt if haupt_ else frau if weiblich(aussehen) else mann, 24000,
                             speed=min(1.2, max(.7, EL_TEMPO / h)), language=sprache)
        return make_short._repitch(_rand(np.asarray(x, np.float32), 24000), h), 24000
    return sag


def sprich(d, sag):
    """Gibt (Ton mit SR, Zeilen [{a, b, worte: [[Wort, von, bis, stark]]}], Dauer)."""
    import make_short
    out, t, zeilen = [np.zeros(int(.04 * SR), np.float32)], .04, []
    leute, lang = d.get("figuren") or {}, d.get("laenge") == "lang"
    ruhe, satz = (LANG_PAUSE, LANG_SATZ) if lang else (PAUSE, SATZPAUSE)
    for i_, s in enumerate(d["szenen"]):
        wer = s.get("sagt") or ("erzaehler" if lang or d.get("ausschnitt") else "ich")
        a, worte = t, []
        ding = next((x for x in s.get("dinge", []) if x.get("gesicht") and wer in (x.get("name"), x.get("was"))), None)
        aus = leute.get(wer) or {"stimme": (ding or {}).get("stimme", 1.18)}
        for i, (text, ww) in enumerate(saetze(s["text"])):
            if i:
                out.append(np.zeros(int(satz * SR), np.float32))
                t += len(out[-1]) / SR
            sprech = re.sub(r"[„“”\"]", "", text)
            x, sr = sag(sprech if re.search(r"[.!?,:]$", sprech) else sprech + ",", wer, aus)
            x = make_short._resample(x, int(len(x) * SR / sr))
            x = x / max(1e-4, float(np.abs(x).max())) * .8
            g = np.array([len(re.sub(r"\W", "", w)) + 1.6 + (1.5 if w[-1] in ",:" else 0) for w, _ in ww], float)
            e = t + np.concatenate([[0], np.cumsum(g)]) / g.sum() * len(x) / SR
            worte += [[w, round(float(e[k]), 3), round(float(e[k + 1]), 3), int(st)] for k, (w, st) in enumerate(ww)]
            out.append(x.astype(np.float32))
            t += len(x) / SR
        zeilen.append({"a": round(a, 3), "b": round(t, 3), "worte": worte})
        neu = lang and (d["szenen"][i_ + 1:i_ + 2] or [{"kapitel": 1}])[0].get("kapitel")
        p = np.zeros(int(float(s.get("pause", KAPITELPAUSE if neu else ruhe)) * SR), np.float32)
        out.append(p)
        t += len(p) / SR
    x = np.concatenate(out)
    return x, zeilen, len(x) / SR


def laut(x, dauer, fps=30):
    """Lautstärke je Bild (0 bis 1) für den Mund."""
    n, k = int(dauer * fps) + 2, SR // fps
    e = [float(np.sqrt(np.mean(q ** 2))) if len(q := x[max(0, int((i - .6) * k)):int((i + .6) * k) + 1]) else 0.0 for i in range(n)]
    m = max(1e-6, float(np.percentile(e, 95)))
    return [round(min(1.0, v / m), 2) for v in e]
