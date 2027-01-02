"""Stimme von ElevenLabs (elevenlabs.io) statt der eingebauten Piper-Stimme (seit 08.12.2026, Julius' Wunsch).

Julius trägt in der Zentrale (Kanal > „Stimme von ElevenLabs“) den API-Schlüssel und die ID einer Stimme ein
(aus der Voice Library, „Copy voice ID“, oder dem Link elevenlabs.io/app/voice-lab/…/<ID>). Optional eine
zweite Stimme für Geschichten. Klappt etwas nicht (Schlüssel falsch, Guthaben leer, kein Netz), spricht auf dem Hauptkanal und
auf Tiny Town Tales wieder Piper. Die neuen Kanäle (stimmen.PC) warten stattdessen: Julius 23.12.2026, nie die Ersatz-Stimme.
Seit 24.12.2026 spricht Flash v2.5: halber Preis, damit das Monats-Guthaben für alle Kanäle reicht. Jeder Satz wird MERKEN_TAGE gemerkt,
ein abgebrochenes Video kostet beim nächsten Versuch also nichts doppelt.
Alle Stimmen klingen fröhlich und lebhaft (Julius 24.12.2026: „die Zuschauer müssen merken, dass die glücklich sind“): LEBHAFT, dazu die Auswahl
in stimmen.py. Gemessen an einem Testsatz: die Tonhöhe bewegt sich 1,5 bis fast 2 Mal so stark wie vorher, so viel wie bei v4 mit [excited], das doppelt
kostet. Über einen ganzen Short sind es etwa 30 % mehr und deutlich weniger Pausen.
Der Schlüssel steht nur in der Config auf dem Server, nie im Repo.
ElevenLabs geht vor Fish Audio, wenn beide eingerichtet sind.
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request

import numpy as np

import fishtts
import zahlen

URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_{rate}"
MODEL = "eleven_flash_v2_5"        # 0,5 Credits je Zeichen (Multilingual v2 kostet 1)
MIT_SPRACHE = ("eleven_flash_v2_5", "eleven_turbo_v2_5", "eleven_v3")   # nur diese nehmen language_code an, andere melden damit einen Fehler
MERKEN, MERKEN_TAGE = None, 21     # Ordner für schon gesprochene Sätze (setzt der Server); die Shorts aus langen Geschichten sprechen sie noch einmal
LEBHAFT = {"stability": 0.3, "similarity_boost": 0.8, "style": 0.5, "use_speaker_boost": True}      # bis 23.12.2026: stability 0.45, style 0.15 (ruhig)
TEMPO = {"WHaUUVTDq47Yqc9aDbkH": 1.12}      # Enniah spricht von sich aus langsam
# Stimme mit Gefühl (1.1.2027, Julius hat die Hörprobe „Enniah mit Gefühl“ ausgesucht): Diese Stimmen sprechen mit v3 und einem Gefühls-Wort,
# solange das Guthaben reicht (DARF_GEFUEHL setzt der Server, guthaben.gefuehl_drin). Geht v3 nicht, spricht Flash wie bisher.
GEFUEHL_MODELL = "eleven_v3"       # 1 Credit je Zeichen
GEFUEHL_STIMMEN = {"WHaUUVTDq47Yqc9aDbkH"}      # Enniah
DARF_GEFUEHL = None
LUECKE = 0.35                      # v3 macht Pausen bis fast 1 s, länger als das bleibt keine
SRC_RATE = 24000                   # pcm_24000 gibt es in allen Tarifen
SPEED_RANGE = (0.7, 1.2)           # mehr erlaubt die API nicht
PAUSE = 3                          # Sekunden bis zum zweiten Versuch


class Wartet(RuntimeError):
    """ElevenLabs kann gerade nicht (Guthaben leer, Schlüssel fehlt oder falsch, Netz weg). Später noch einmal, am Text liegt es nicht."""


def voice_id(text):
    """Holt die ID aus einem ElevenLabs-Link oder nimmt die eingegebene ID, sonst ""."""
    text = (text or "").strip()
    m = re.search(r"elevenlabs\.io/\S*?([A-Za-z0-9]{20})(?:[/?#]|$)", text)
    if m:
        return m.group(1)
    return text if re.fullmatch(r"[A-Za-z0-9]{16,32}", text) else ""


def body(text, speed=1.0, language="de"):
    lo, hi = SPEED_RANGE
    return {"text": zahlen.ausgeschrieben(text, language), "model_id": MODEL, **({"language_code": language} if MODEL in MIT_SPRACHE else {}),
            "voice_settings": {**LEBHAFT, "speed": round(min(hi, max(lo, speed)), 2)}}


def body_gefuehl(text, language="de"):
    """Für v3: Frage klingt neugierig, Ausruf begeistert. v3 nimmt nur stability 0, 0.5 oder 1 und kein Tempo."""
    t = zahlen.ausgeschrieben(text, language)
    ende = t.rstrip(" \"'“”»«*")[-1:]
    wort = {"?": "[curious] ", "!": "[excited] "}.get(ende, "")
    return {"text": wort + t, "model_id": GEFUEHL_MODELL, "language_code": language, "voice_settings": {"stability": 0.5}}


def kuerzen(x, rate, hoechstens=LUECKE):
    """Stille mitten im Satz auf höchstens `hoechstens` Sekunden kürzen."""
    laut = np.flatnonzero(np.abs(x) > 0.01)
    n = int(hoechstens * rate)
    weg = np.ones(len(x), bool)
    for i in np.flatnonzero(np.diff(laut) > n):
        weg[laut[i] + n // 2 + 1:laut[i + 1] - (n - n // 2) + 1] = False
    return x[weg]


def decode(data, rate):
    """Roher 16-bit-Ton (24 kHz, mono) -> float32 in der Abtastrate rate, Stille vorn/hinten gekürzt."""
    x = np.frombuffer(data[:len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768
    if SRC_RATE != rate and len(x):
        n = int(len(x) * rate / SRC_RATE)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    loud = np.flatnonzero(np.abs(x) > 0.01)
    if len(loud):
        x = x[max(0, loud[0] - int(0.03 * rate)):loud[-1] + int(0.08 * rate)]
    return x


def _grund(code, text):
    """Was ElevenLabs meldet, in einfachen Worten. Leeres Guthaben kommt als 401 mit „quota_exceeded“."""
    if "quota_exceeded" in text:
        return "Guthaben leer"
    return {401: "Schlüssel ungültig", 402: "Tarif reicht nicht", 403: "Schlüssel darf das nicht", 404: "Stimme nicht gefunden",
            429: "zu viele Anfragen oder Guthaben leer"}.get(code, f"Fehler {code}")


def _holen(b, key, voice, timeout):
    """Der rohe Ton von ElevenLabs. Bei Gedränge oder wackligem Netz genau ein zweiter Versuch."""
    req = urllib.request.Request(URL.format(voice=voice, rate=SRC_RATE), data=json.dumps(b).encode(), method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    for versuch in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            text = e.read(2000).decode("utf-8", "replace") if e.fp else ""
            if versuch == 1 and (e.code == 429 or e.code >= 500):
                time.sleep(PAUSE)
                continue
            raise (RuntimeError if e.code in (400, 422) else Wartet)(f"ElevenLabs: {_grund(e.code, text)}") from None
        except OSError:        # kein Netz, Zeit abgelaufen
            if versuch == 2:
                raise Wartet("ElevenLabs: nicht erreichbar") from None
            time.sleep(PAUSE)


def _gemerkt(b, voice):
    return MERKEN and os.path.join(MERKEN, hashlib.sha1(json.dumps([voice, b], sort_keys=True).encode()).hexdigest() + ".pcm")


def _merken(datei, data):
    if datei:
        os.makedirs(MERKEN, exist_ok=True)
        with open(datei + ".neu", "wb") as f:
            f.write(data)
        os.replace(datei + ".neu", datei)


def _lesen(datei):
    if datei and os.path.exists(datei):
        with open(datei, "rb") as f:
            return f.read()
    return None


def _mit_gefuehl(text, key, voice, timeout, language):
    """Der Ton von v3, oder None: dann spricht Flash."""
    b = body_gefuehl(text, language)
    datei = _gemerkt(b, voice)
    data = _lesen(datei)        # schon bezahlt: auch bei knappem Guthaben nehmen
    if data is None and DARF_GEFUEHL and DARF_GEFUEHL():
        try:
            data = _holen(b, key, voice, timeout)
        except RuntimeError:
            return None
        if len(data) < 200:
            return None
        _merken(datei, data)
    return data


def speak(text, key, voice, rate, speed=1.0, timeout=60, language="de"):
    """Spricht einen Satz und gibt float32-Samples mit der Abtastrate rate zurück."""
    if voice in GEFUEHL_STIMMEN and language == "de":
        data = _mit_gefuehl(text, key, voice, timeout, language)
        if data:
            return kuerzen(decode(data, rate), rate)
    b = body(text, speed * TEMPO.get(voice, 1), language)
    datei = _gemerkt(b, voice)
    data = _lesen(datei)
    if data is not None:
        return decode(data, rate)
    data = _holen(b, key, voice, timeout)
    if len(data) < 200:
        raise Wartet("ElevenLabs: kein Ton bekommen")
    if stockt(data, b["text"]):        # einmal neu und etwas ruhiger, das klingt dann sauber
        try:
            neu = _holen({**b, "voice_settings": {**b["voice_settings"], "stability": 0.5}}, key, voice, timeout)
            data = neu if len(neu) >= 200 and not stockt(neu, b["text"]) else data
        except RuntimeError:
            pass
    _merken(datei, data)
    return decode(data, rate)


def stockt(data, text):
    """Lebhafte Stimmen hängen selten mitten im Satz fest („Sie hängen ihn … ihn an“). Ohne Satzzeichen dazwischen ist über eine halbe Sekunde Stille so ein Hänger."""
    if re.search(r"[.!?,;:–…-]\s", text.strip()):
        return False
    x = np.abs(np.frombuffer(data[:len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768)
    laut = np.flatnonzero(x > 0.02)
    return len(laut) > 1 and float(np.diff(laut).max()) > 0.5 * SRC_RATE


def aufraeumen(jetzt=None):
    """Gemerkte Sätze nach MERKEN_TAGE löschen."""
    jetzt = jetzt or time.time()
    for n in os.listdir(MERKEN) if MERKEN and os.path.isdir(MERKEN) else []:
        p = os.path.join(MERKEN, n)
        if n.endswith((".pcm", ".neu")) and jetzt - os.path.getmtime(p) > MERKEN_TAGE * 86400:
            os.remove(p)


class Voice(fishtts.Voice):
    """Piper mit ElevenLabs-Stimme davor (gleiche Schnittstelle wie die Fish-Stimme)."""

    name = "ElevenLabs"
    language = "de"   # Englischer Kanal: nach dem Anlegen auf "en" setzen
    figuren = {}      # {"held": Stimmen-ID, "zweite": …} für Sätze, die eine Figur selbst sagt (stimmen.figuren)

    def als(self, wer):
        """Dieselbe Verbindung mit der Stimme einer Figur. Erzähler: unverändert."""
        if wer not in self.figuren:
            return self
        v = object.__new__(type(self))
        v.__dict__.update(self.__dict__)
        v.voice = v.dark_voice = v.warm_voice = self.figuren[wer]
        return v

    def say(self, text, mood, voice, rate, speed=1.0):
        return speak(text, self.key, self.pick(mood, voice), rate, speed=speed, language=self.language)
