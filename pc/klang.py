"""Tonspur mit Stimme: Musik und Geräusche kommen selbst erzeugt aus audio.py, die Musik wird unter der Stimme leiser."""
import os
import sys

import numpy as np

from basis import HIER, SR

sys.path.append(os.path.dirname(HIER))
import audio  # noqa: E402
import lautheit  # noqa: E402


def _hoch(x, rate):
    n = int(len(x) * SR / rate)
    return np.interp(np.arange(n) * rate / SR, np.arange(len(x)), x)


def _huelle(x, sek):
    n = max(1, int(sek * SR))
    c = np.cumsum(np.concatenate([np.zeros(n), np.abs(x), np.zeros(n)]))
    return (c[n:] - c[:-n])[n // 2:n // 2 + len(x)] / n


def lautstaerke(stimme, rate, bilder, fps):
    """Mundöffnung je Bild (0 bis 1) aus der Lautstärke der Stimme."""
    h = _huelle(_hoch(stimme, rate), 0.06)
    h = h / max(1e-6, np.percentile(h[h > 0.004], 92) if (h > 0.004).any() else 1)
    return np.clip(h[np.minimum((np.arange(bilder) * SR / fps).astype(int), len(h) - 1)], 0, 1)


def mischen(stimme, rate, dauer, schnitte, seed, musik="light", worte=(), schlag=None, geraeusche=None):
    """schnitte: Zeiten der Szenenwechsel, worte: Zeiten der Schlüsselwörter, schlag: Zeit der Wendung,
    geraeusche: fertige Spur mit Geräuschen zum Bild (technik/geraeusche.py), unter der Stimme leiser. Gibt Stereo (-1 bis 1)."""
    n = int(dauer * SR) + 1
    v = np.zeros(n)
    s = _hoch(stimme, rate)
    v[:min(n, len(s))] = s[:n]
    m = {"light": audio.light_music, "warm": audio.warm_music, "tension": audio.tension_music}[musik](dauer + 0.1, SR, seed)[:n].astype(float)
    m = np.pad(m, (0, n - len(m)))
    leise = np.clip(_huelle(v, 0.35) / 0.05, 0, 1)
    m *= 0.30 - 0.17 * leise
    g = np.zeros(n)

    def dazu(t, klang, laut):
        a = max(0, int(t * SR))
        b = min(n, a + len(klang))
        if a < b:
            g[a:b] += laut * np.asarray(klang[:b - a], float)
    for i, t in enumerate(schnitte):
        if t > 0.2:
            w = audio.whoosh(SR, seed + i, 0.26)
            dazu(t - 0.13, w, 0.14)
    for t in worte:
        dazu(t, audio.pop(SR), 0.20)
    if schlag:
        dazu(schlag - 0.9, audio.riser(SR, seed), 0.16)
        dazu(schlag, audio.hit(SR), 0.40)
    if geraeusche is not None:
        g += np.resize(geraeusche, n) * (1.0 - 0.45 * leise)
    x = 0.95 * v + m + g
    x = np.tanh(1.25 * x)
    return lautheit.angleichen(np.stack([x, x], 1), SR)
