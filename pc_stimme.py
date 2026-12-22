"""Stimme für die Blender-Videos vom PC (seit 22.12.2026): der PC schickt Sätze, der Server spricht sie mit seiner Piper-Stimme.

So muss auf dem PC nichts installiert werden, und die Stimme kostet nichts. POST /api/pc/stimme mit demselben Schlüssel wie /api/pc/inbox.
Anfrage: {"stimme": "english" | "klar", "tempo": 1.0, "saetze": [{"text": "…", "hoehe": 1.0}]}
Antwort: {"rate": 22050, "wav": base64, "zeiten": [[von, bis], …]} (Sekunden je Satz)
"""
import base64
import io
import threading
import wave

import numpy as np

STIMMEN = ("english", "klar")
MAX_SAETZE, MAX_ZEICHEN, MAX_KOERPER = 80, 5000, 60_000
PAUSE = 0.16
_eine = threading.Lock()   # Piper nacheinander, sonst bremst es das Rendern


def lesen(anfrage):
    """Prüft die Anfrage. Gibt (stimme, tempo, [(text, hoehe)]) oder ValueError."""
    if not isinstance(anfrage, dict) or anfrage.get("stimme", "english") not in STIMMEN:
        raise ValueError("Stimme unbekannt, erlaubt: " + ", ".join(STIMMEN))
    roh = anfrage.get("saetze")
    if not isinstance(roh, list) or not 1 <= len(roh) <= MAX_SAETZE or not all(isinstance(s, dict) for s in roh):
        raise ValueError(f"1 bis {MAX_SAETZE} Sätze nötig")
    saetze = [(str(s.get("text") or "").replace("*", "").strip(), min(1.35, max(0.75, float(s.get("hoehe") or 1)))) for s in roh]
    if not all(any(z.isalnum() for z in t) for t, _ in saetze) or sum(len(t) for t, _ in saetze) > MAX_ZEICHEN:
        raise ValueError(f"Leerer Satz oder zusammen über {MAX_ZEICHEN} Zeichen")
    return anfrage.get("stimme", "english"), min(1.4, max(0.7, float(anfrage.get("tempo") or 1))), saetze


def sprechen(anfrage, tts):
    import make_short
    stimme, tempo, saetze = lesen(anfrage)
    grund, laenge, _ = make_short.VOICES[stimme]
    rate, teile, zeiten, t = tts.config.sample_rate, [], [], 0.0
    still = np.zeros(int(PAUSE * rate), np.float32)
    with _eine:
        for text, hoehe in saetze:
            h = grund * hoehe
            x = make_short._repitch(make_short.speak_piper(tts, text, stimme, length_scale=laenge * tempo * h), h).astype(np.float32)
            zeiten.append([round(t, 3), round(t + len(x) / rate, 3)])
            teile += [x, still]
            t += (len(x) + len(still)) / rate
    x = np.concatenate(teile)
    x *= 0.89 / max(0.05, float(np.abs(x).max()))
    puffer = io.BytesIO()
    with wave.open(puffer, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    return {"rate": rate, "wav": base64.b64encode(puffer.getvalue()).decode(), "zeiten": zeiten}
