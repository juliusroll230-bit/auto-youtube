"""Stimme von ElevenLabs (elevenlabs.io) statt der eingebauten Piper-Stimme (seit 08.12.2026, Julius' Wunsch).

Julius trägt in der Zentrale (Kanal > „Stimme von ElevenLabs“) den API-Schlüssel und die ID einer Stimme ein
(aus der Voice Library, „Copy voice ID“, oder dem Link elevenlabs.io/app/voice-lab/…/<ID>). Optional eine
zweite Stimme für Geschichten. Klappt etwas nicht (Schlüssel falsch, Guthaben leer, kein Netz), spricht wieder
Piper. Der Schlüssel steht nur in der Config auf dem Server, nie im Repo.
ElevenLabs geht vor Fish Audio, wenn beide eingerichtet sind.
"""
import json
import re
import urllib.error
import urllib.request

import numpy as np

import fishtts

URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_{rate}"
MODEL = "eleven_multilingual_v2"   # spricht sauberes Deutsch
SRC_RATE = 24000                   # pcm_24000 gibt es in allen Tarifen
SPEED_RANGE = (0.7, 1.2)           # mehr erlaubt die API nicht


def voice_id(text):
    """Holt die ID aus einem ElevenLabs-Link oder nimmt die eingegebene ID, sonst ""."""
    text = (text or "").strip()
    m = re.search(r"elevenlabs\.io/\S*?([A-Za-z0-9]{20})(?:[/?#]|$)", text)
    if m:
        return m.group(1)
    return text if re.fullmatch(r"[A-Za-z0-9]{16,32}", text) else ""


def body(text, speed=1.0):
    lo, hi = SPEED_RANGE
    return {"text": text, "model_id": MODEL, "language_code": "de",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.15,
                               "use_speaker_boost": True, "speed": round(min(hi, max(lo, speed)), 2)}}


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


def speak(text, key, voice, rate, speed=1.0, timeout=60, language="de"):
    """Spricht einen Satz und gibt float32-Samples mit der Abtastrate rate zurück."""
    b = body(text, speed)
    b["language_code"] = language
    req = urllib.request.Request(URL.format(voice=voice, rate=SRC_RATE), data=json.dumps(b).encode(), method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        msg = {401: "Schlüssel ungültig", 402: "Tarif reicht nicht", 404: "Stimme nicht gefunden",
               429: "zu viele Anfragen oder Guthaben leer"}.get(e.code, f"Fehler {e.code}")
        raise RuntimeError(f"ElevenLabs: {msg}") from None
    if len(data) < 200:
        raise RuntimeError("ElevenLabs: kein Ton bekommen")
    return decode(data, rate)


class Voice(fishtts.Voice):
    """Piper mit ElevenLabs-Stimme davor (gleiche Schnittstelle wie die Fish-Stimme)."""

    name = "ElevenLabs"
    language = "de"   # Englischer Kanal: nach dem Anlegen auf "en" setzen

    def say(self, text, mood, voice, rate, speed=1.0):
        return speak(text, self.key, self.pick(mood, voice), rate, speed=speed, language=self.language)
