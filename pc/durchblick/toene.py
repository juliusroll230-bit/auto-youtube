"""Geräusche, alle selbst berechnet (keine fremden Dateien). spur() legt sie passend zu den Bildern."""
import math

import numpy as np

from basis import SR

rng = np.random.default_rng(1)


def band(x, lo, hi):
    f = np.fft.rfft(x)
    k = np.fft.rfftfreq(len(x), 1 / SR)
    f *= np.exp(-np.maximum(0, (lo - k) / (lo * 0.4 + 1)) ** 2) * np.exp(-np.maximum(0, (k - hi) / (hi * 0.4)) ** 2)
    y = np.fft.irfft(f, len(x))
    return y / (np.abs(y).max() + 1e-9)


def tt(d):
    return np.arange(int(d * SR)) / SR


def fx_whoosh(d=0.45):
    t = tt(d)
    return band(rng.normal(size=len(t)), 300, 2600) * np.sin(math.pi * t / d) ** 2


def fx_pop(f=520):
    t = tt(0.14)
    return np.sin(2 * math.pi * (f * t + f * 2.2 * t * t)) * np.exp(-t * 30)


def fx_thud():
    t = tt(0.35)
    return np.sin(2 * math.pi * (130 * t - 120 * t * t)) * np.exp(-t * 13) + 0.25 * band(rng.normal(size=len(t)), 200, 1500) * np.exp(-t * 45)


def fx_bubbles(d):
    """Wasser füllt sich: viele kleine Blasen und leises Rauschen."""
    y = np.zeros(int(d * SR))
    for _ in range(int(d * 26)):
        f, L = rng.uniform(380, 1300), rng.uniform(0.03, 0.08)
        t = tt(L)
        b = np.sin(2 * math.pi * (f * t + f * 3.5 * t * t)) * np.sin(math.pi * t / L) * rng.uniform(0.2, 0.9)
        i = rng.integers(0, max(1, len(y) - len(b)))
        y[i:i + len(b)] += b
    y += 0.35 * band(rng.normal(size=len(y)), 500, 3000)
    t = np.linspace(0, 1, len(y))
    return y / np.abs(y).max() * np.minimum(1, np.minimum(t, 1 - t) * 8)


def fx_shimmer(d=1.2):
    t = tt(d)
    return sum(np.sin(2 * math.pi * f * t + i) * np.exp(-t * 3) * np.minimum(1, t * 12) for i, f in enumerate((1320, 1760, 2217, 2640))) / 4


def spur(schnitte, ab):
    """Eine Tonspur (einkanalig): Dinge ploppen, fallen und platzen, Wasser blubbert, Glas schimmert. ab: Anfang jeder Einstellung in Sekunden, dazu das Ende."""
    y = np.zeros(int(ab[-1] * SR) + 1)

    def dazu(t, w, laut):
        i = max(0, int(t * SR))
        w = w[:max(0, len(y) - i)]
        y[i:i + len(w)] += w * laut
    for s, t, ende in zip(schnitte, ab, ab[1:]):
        d = ende - t
        for k, e in enumerate((s.get("dinge") or [])[:5]):
            t0 = t + e.get("start", 0) * d
            if e.get("muster") == "explosion":
                dazu(t0, fx_thud(), 0.36)
            elif e.get("effekt") == "fallen":
                dazu(t0 + 0.40, fx_thud(), 0.30)
            elif e["name"] == "kreuz":
                dazu(t0 + 0.05, fx_thud(), 0.34)
            else:
                for q in range(min(e.get("anzahl", 1), 6)):
                    dazu(t0 + q * 0.09, fx_pop(430 + 70 * k + 40 * q), 0.13)
        f = s.get("figur") or {}
        if f.get("verwandeln"):
            dazu(t + 0.1, fx_shimmer(1.2), 0.09)
        if f.get("fuellen"):
            dazu(t + min(1.0, d * 0.5) * bool(f.get("verwandeln")), fx_bubbles(min(1.3, d)), 0.11)
        if f.get("aktion") == "umfallen":
            dazu(t + 0.72, fx_thud(), 0.40)
        if f.get("aktion") == "erschrecken":
            dazu(t, fx_pop(300), 0.2)
    return y
