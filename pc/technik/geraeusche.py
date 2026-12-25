"""Geräusche zum Bild (24.12.2026): Wasser rauscht, wenn Wasser fließt, eine Trommel brummt, Wackeln rumpelt, Teile klacken beim Ankommen.

Alles kommt aus den Bewegungen im Skript ("tut" und "stroeme"), im Skript ist nichts nötig. Selbst erzeugt, nur numpy, läuft ohne Blender.
"""
import numpy as np

from klang import audio

LAUT = {"wasser": 0.075, "zischen": 0.05, "brummen": 0.10, "rumpeln": 0.17, "klack": 0.22, "wusch": 0.13, "tick": 0.09}
FLIESST = {"wasser": "wasser", "luft": "zischen", "abgas": "zischen", "oel": "wasser"}
MAX_TICKS = 6                   # so viele Klicks höchstens, wenn viele Teile nacheinander erscheinen


def klack(sr):
    """Metall setzt auf: kurzer Anschlag, tiefer Körper, kleiner Nachklang."""
    t = np.arange(int(0.22 * sr)) / sr
    y = 0.9 * np.sin(2 * np.pi * 145 * t) * np.exp(-t * 30) + sum(
        a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((910, 0.30, 45), (1730, 0.20, 60), (2890, 0.10, 80)))
    y += 0.5 * np.random.default_rng(3).standard_normal(len(t)) * np.exp(-t * 220)
    return y / np.abs(y).max()


def _rausch(n, sr, seed, unten, oben, neigung=0.0):
    return audio._shaped_noise(n, sr, seed, unten, oben, neigung)


def wasser(n, sr, seed):
    """Fließen (weiches Rauschen, das schwankt) mit kleinen Blasen darüber."""
    t = np.arange(n) / sr
    y = 0.7 * _rausch(n, sr, seed, 250, 3800, -0.6) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.9 * t + seed))
    rng, k = np.random.default_rng(seed + 1), int(0.07 * sr)
    b = np.arange(k) / sr
    for _ in range(int(n / sr * 9)):
        a, f = int(rng.integers(0, max(1, n - k))), rng.uniform(380, 950)
        m = min(k, n - a)
        y[a:a + m] += (rng.uniform(0.15, 0.45) * np.sin(2 * np.pi * f * (1 + 4 * b) * b) * np.exp(-b * 45))[:m]
    return y


def zischen(n, sr, seed):
    return _rausch(n, sr, seed, 1800, 9000, -0.3)


def brummen(n, sr, seed, tempo):
    """Motor und Trommel: tiefer Ton mit Obertönen, der mit dem Tempo höher wird. tempo in Umdrehungen je Sekunde."""
    t = np.arange(n) / sr
    f = 46 + 30 * min(3.0, abs(tempo))
    y = sum(a * np.sin(2 * np.pi * f * o * t + o) for o, a in ((1, 0.5), (2, 0.45), (3, 0.30), (5, 0.18), (8, 0.08)))
    return y * (0.82 + 0.18 * np.sin(2 * np.pi * max(0.5, abs(tempo)) * 2 * t)) + 0.25 * _rausch(n, sr, seed, 120, 900, -0.5)


def rumpeln(n, sr, seed, tempo):
    """Schütteln: dumpfes Grollen mit einem Schlag je Ausschlag."""
    t = np.arange(n) / sr
    schlag = np.exp(-((t * max(1.0, tempo)) % 1.0) * 5)
    return (0.55 * np.sin(2 * np.pi * 62 * t) + 0.8 * _rausch(n, sr, seed, 45, 420, -0.4)) * (0.25 + 0.75 * schlag)


def _rand(y, sr, an=0.12, ab=0.18):
    n, h = len(y), np.ones(len(y))
    for k, seite in ((min(n // 2, int(an * sr)), 1), (min(n // 2, int(ab * sr)), -1)):
        if k:
            h[::seite][:k] *= np.linspace(0, 1, k)
    return y * h


def ereignisse(szenen, z, enden):
    """[(Art, von, bis, Tempo)] aus dem Skript, ohne Ton zu rechnen. z, enden: Anfang und Ende jeder Szene in Sekunden."""
    aus = []
    for i, s in enumerate(szenen):
        ende, je = enden[i], {}
        def dauernd(art, ab, bis, tempo=0.0):           # gleiche Geräusche einer Szene zu einem verbinden
            v, b, t = je.get(art, (ab, bis, tempo))
            je[art] = (min(v, ab), max(b, bis), max(t, tempo))
        da = []
        for x in s.get("tut", []):
            a, ab = x["art"], z[i] + x.get("ab", 0.0)
            d = ende - ab if x.get("dauer") == "szene" else x.get("dauer", 0.8)
            if a == "dreht" and abs(x["tempo"]) > 0.3:
                dauernd("brummen", ab, ende, abs(float(x["tempo"])))
            elif a == "wackelt":
                dauernd("rumpeln", ab, z[i] + x["bis"] if x.get("bis") else ende, float(x.get("tempo", 4)))
            elif a == "fuellt":
                dauernd("wasser", ab, min(ende, ab + d))
            elif a == "kippt" and abs(x["grad"]) >= 180:    # eine Welle, die sich dreht, keine Klappe
                dauernd("brummen", ab, ab + d, abs(x["grad"]) / 360 / max(0.1, d))
            elif a in ("faehrt", "kippt") and d <= 1.3:
                aus += [("wusch", ab, ab + d, 0.0), ("klack", ab + d, ab + d, 0.0)]
            elif a == "da":
                da.append(ab)
        for x in s.get("stroeme", []):
            if x["was"] in FLIESST:
                dauernd(FLIESST[x["was"]], z[i] + x.get("ab", 0.0), z[i] + x["bis"] if x.get("bis") else ende)
        da = sorted(set(da))
        aus += [("tick", t, t, 0.0) for t in da[::max(1, -(-len(da) // MAX_TICKS))]]
        aus += [(art, v, b, t) for art, (v, b, t) in je.items() if b - v > 0.15]
    knapp, letzte = [], {}
    for e in sorted(aus, key=lambda e: e[1]):           # mehrere Teile fast gleichzeitig: ein Geräusch reicht
        if e[0] in ("wusch", "klack", "tick") and e[1] - letzte.get(e[0], -9) < 0.12:
            continue
        letzte[e[0]] = e[1]
        knapp.append(e)
    return knapp


def spur(szenen, z, enden, n, sr, seed):
    """Alle Geräusche als eine Tonspur mit n Werten."""
    g = np.zeros(n)
    for i, (art, von, bis, tempo) in enumerate(ereignisse(szenen, z, enden)):
        a, k = max(0, int(von * sr)), int((bis - von) * sr)
        if art == "klack":
            y = klack(sr)
        elif art == "tick":
            y = audio.tick(sr)
        elif art == "wusch":
            y = audio.whoosh(sr, seed + i, max(0.25, bis - von))
        else:
            y = {"wasser": wasser, "zischen": zischen, "brummen": brummen, "rumpeln": rumpeln}[art](k, sr, seed + i, *([tempo] if art in ("brummen", "rumpeln") else []))
            y = _rand(y / max(1e-6, np.abs(y).max()), sr)
        y = np.asarray(y[:max(0, n - a)], float)
        g[a:a + len(y)] += LAUT[art] * y
    return g
