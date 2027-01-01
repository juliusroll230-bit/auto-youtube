"""Stimme für die Blender-Videos vom PC (seit 22.12.2026): der PC schickt Sätze, der Server spricht sie mit seiner Piper-Stimme.

So muss auf dem PC nichts installiert werden, und die Stimme kostet nichts. POST /api/pc/stimme mit demselben Schlüssel wie /api/pc/inbox.
Anfrage: {"stimme": "english" | "klar", "tempo": 1.0, "saetze": [{"text": "…", "hoehe": 1.0}]}
Mit "kanal": "stadt" | "nische" spricht ElevenLabs (Julius 22.12.), wenn der Schlüssel in der Zentrale steht und der grüne Stecker steckt.
Ist das Guthaben leer, spricht Piper (Julius 01.01.2027). Bei anderen Fehlern (kein Netz, Schlüssel) wartet das Video (elevenlabs.Wartet,
der PC versucht es beim nächsten Lauf wieder). Sonst spricht Piper nur ohne Kanal oder wenn der Stecker gezogen ist.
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
ELEVEN_RATE = 24000
ELEVEN_TEMPO = 0.94       # tempo 0.84 im Skript ergibt ca. 1,12-faches Sprechtempo bei ElevenLabs (erlaubt sind 0,7 bis 1,2)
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


def eleven_stimme(anfrage, cfg):
    """(Schlüssel, Stimmen-ID) von ElevenLabs für diese Anfrage oder None (dann spricht Piper)."""
    import elevenlabs
    import stimmen
    kanal = anfrage.get("kanal")
    wahl = stimmen.by_id(stimmen.PC.get(kanal)) if isinstance(kanal, str) else None
    if not wahl or not stimmen.nur_eleven(cfg, kanal):
        return None
    if not cfg.get("eleven_key"):
        raise elevenlabs.Wartet("Kein ElevenLabs-Schlüssel eingetragen")
    return cfg["eleven_key"], wahl["voice_id"]


def sprechen(anfrage, tts, cfg=None):
    lesen(anfrage)
    el = eleven_stimme(anfrage, cfg or {})
    if not el:
        return _piper(anfrage, tts)
    import elevenlabs
    import stimmen
    try:
        return _eleven(anfrage, *el)
    except elevenlabs.Wartet as e:
        if str(e) != stimmen.LEER:
            raise
        stimmen.ausfall(str(e))      # Guthaben leer: das ganze Video spricht Piper
        return _piper(anfrage, tts)


def _eleven(anfrage, key, vid):
    import elevenlabs
    import make_short
    _, tempo, saetze = lesen(anfrage)
    teile = []
    for text, hoehe in saetze:   # tiefer/höher durch Strecken, die Dauer ist im Sprechtempo schon eingerechnet
        x = elevenlabs.speak(text, key, vid, ELEVEN_RATE, speed=ELEVEN_TEMPO / (tempo * hoehe), language="de" if anfrage.get("stimme") == "klar" else "en")
        teile.append(make_short._repitch(x, hoehe).astype(np.float32))
    return _packen(teile, ELEVEN_RATE)


def _piper(anfrage, tts):
    import make_short
    stimme, tempo, saetze = lesen(anfrage)
    grund, laenge, _ = make_short.VOICES[stimme]
    teile = []
    with _eine:
        for text, hoehe in saetze:
            h = grund * hoehe
            teile.append(make_short._repitch(make_short.speak_piper(tts, text, stimme, length_scale=laenge * tempo * h), h).astype(np.float32))
    return _packen(teile, tts.config.sample_rate)


def _packen(saetze, rate):
    """Sätze mit kurzer Pause aneinander, dazu die Zeiten je Satz."""
    still, teile, zeiten, t = np.zeros(int(PAUSE * rate), np.float32), [], [], 0.0
    for x in saetze:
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
