"""Musik und Geräusche im PS1-Klang (22 kHz, 10 Bit), alles selbst erzeugt. Takt und Tonart kommen aus der Nummer des Skripts."""
import os
import sys

import numpy as np

import audio

PC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pc")
if PC not in sys.path:
    sys.path.append(PC)
import lautheit  # noqa: E402

SR, TAU = 44100, 2 * np.pi
_r = np.random.default_rng(3)


def T(d):
    return np.arange(int(d * SR)) / SR


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def env(x, a=.004, r=.05):
    n, e = len(x), np.ones(len(x))
    k = min(n // 2, int(a * SR) + 1)
    e[:k] = np.linspace(0, 1, k)
    k = min(n // 2, int(r * SR) + 1)
    e[-k:] *= np.linspace(1, 0, k)
    return x * e


def zupf(n, d):
    t, f = T(d), hz(n)
    return env((np.sin(TAU * f * t + 2.2 * np.exp(-t * 9) * np.sin(TAU * f * 2 * t)) + .25 * np.sin(TAU * f * 3 * t) * np.exp(-t * 14)) * np.exp(-t * 5.5))


def glocke(n, d):
    t, f = T(d), hz(n)
    return env(np.sin(TAU * f * t + 1.6 * np.exp(-t * 5) * np.sin(TAU * f * 3.5 * t)) * np.exp(-t * 4))


def bass(n, d):
    t, f = T(d), hz(n)
    return env((np.sin(TAU * f * t) + .35 * np.sin(TAU * 2 * f * t) + .18 * np.sign(np.sin(TAU * f * t))) * np.exp(-t * 3))


def kick():
    t = T(.18)
    return env(np.sin(TAU * (48 * t + 9 * (1 - np.exp(-t * 30)))) * np.exp(-t * 16))


def snare():
    t = T(.14)
    return env(_r.standard_normal(len(t)) * .7 * np.exp(-t * 26) + np.sin(TAU * 190 * t) * np.exp(-t * 30) * .6)


def hat():
    t = T(.045)
    return env(np.diff(_r.standard_normal(len(t)), prepend=0) * np.exp(-t * 80))


# ---------- Geräusche
def turmglocke(d=1.4):
    t = T(d)
    return env(sum(a * np.sin(TAU * f * t) * np.exp(-t * q) for f, a, q in ((262, 1, 2.2), (523, .6, 3), (622, .5, 3.4), (1046, .3, 6), (1398, .2, 9))), .002, .3)


def bellen(h=1.0):
    t = T(.14)
    f = (420 + 260 * np.sin(np.pi * t / .14)) * h
    x = env(np.tanh(3 * np.sin(TAU * np.cumsum(f) / SR)) * np.sin(np.pi * t / .14) + _r.standard_normal(len(t)) * .12, .005, .04)
    return np.concatenate([x, np.zeros(int(.07 * SR)), x])


def dumpf():
    t = T(.4)
    return env(np.sin(TAU * (38 * t + 7 * (1 - np.exp(-t * 22)))) * np.exp(-t * 9) + _r.standard_normal(len(t)) * .35 * np.exp(-t * 30))


def klopf():
    t = T(.09)
    return env(np.sin(TAU * 1250 * t) * np.exp(-t * 60) * .5 + np.sin(TAU * 310 * t) * np.exp(-t * 45) + _r.standard_normal(len(t)) * .2 * np.exp(-t * 90), .001, .02)


def rausch(d, mitte, breite, a=.2, r=.25):
    x = _r.standard_normal(int(d * SR))
    f = np.fft.rfftfreq(len(x), 1 / SR)
    y = np.fft.irfft(np.fft.rfft(x) * np.exp(-((f - mitte) / breite) ** 2), len(x))
    return env(y / np.abs(y).max(), a, r)


def pfiff(a, b, d):
    t = T(d)
    p = np.cumsum(a * (b / a) ** (t / d)) / SR
    return env(np.sin(TAU * p) + .2 * np.sin(2 * TAU * p), .02, .06)


def blop(f=500):
    t = T(.09)
    return env(np.sin(TAU * np.cumsum(f * (1 + t * 9)) / SR) * np.exp(-t * 18), .002, .02)


def folge(*teile):
    """[(Zeit, Ton, Lautstärke)] zu einem Geräusch."""
    n = max(int(t * SR) + len(x) for t, x, _ in teile)
    y = np.zeros(n)
    for t, x, v in teile:
        a = int(t * SR)
        y[a:a + len(x)] += x * v
    return y


def _vogel():
    t = T(.12)
    x = env(np.sin(TAU * np.cumsum(1500 + 700 * np.sin(TAU * 9 * t)) / SR), .01, .04)
    return folge((0, x, 1), (.2, x, .8))


KLANG = {
    "glocke": (turmglocke, .15), "klingel": (lambda: folge((0, glocke(88, .5), 1), (.13, glocke(92, .7), .9)), .13), "bellen": (bellen, .13), "dumpf": (dumpf, .42),
    "klopf": (lambda: folge((0, klopf(), 1), (.16, klopf(), .9), (.32, klopf(), 1)), .26), "wind": (lambda: rausch(1.6, 650, 420), .10),
    "pfiff_hoch": (lambda: pfiff(380, 1500, .55), .06), "pfiff_runter": (lambda: pfiff(1300, 340, .6), .06), "blop": (lambda: blop(430), .22),
    "puff": (lambda: rausch(.35, 900, 700, .005, .3), .14), "niesen": (lambda: folge((0, rausch(.45, 1500, 500, .4, .03) * .3, 1), (.48, rausch(.28, 2600, 1500, .003, .22), 1)), .22),
    "muenze": (lambda: folge((0, glocke(95, .2), .8), (.07, glocke(100, .6), 1)), .12), "donner": (lambda: rausch(1.5, 70, 90, .01, 1.2), .55),
    "tuer": (lambda: folge((0, klopf(), .6), (.06, pfiff(240, 420, .35) * .3, 1), (.4, dumpf(), .5)), .26), "vogel": (_vogel, .08),
    "trommel": (lambda: folge(*[(i * .07, snare(), .4 + i * .08) for i in range(7)]), .16), "zauber": (lambda: folge(*[(i * .07, glocke(84 + q, .6), 1) for i, q in enumerate((0, 4, 7, 12, 16))]), .09),
    "knarz": (lambda: np.tanh(3 * rausch(.5, 210, 60, .05, .15) * np.sin(TAU * 11 * T(.5)[:int(.5 * SR)])), .12),
}
ZU_BEWEGT = {"steigt": "pfiff_hoch", "huepft": "blop", "waechst": "pfiff_hoch", "schrumpft": "pfiff_runter", "platzt": "puff", "oeffnet": "tuer", "kommt": "blop", "kreist": "zauber", "schwebt": "zauber", "kippt": "dumpf"}
ZU_TUT = {"niest": ("niesen", .1), "faellt": ("dumpf", .55), "erschrickt": ("pfiff_hoch", 0), "jubelt": ("klingel", .05), "schwebt": ("zauber", 0), "springt": ("blop", 0), "klatscht": ("trommel", 0)}


def ereignisse(szenen):
    """[(Zeit, Klang, Faktor)] aus dem, was im Bild passiert, dazu die Wünsche aus "klang". Höchstens 3 je Szene, nie zweimal dasselbe direkt hintereinander."""
    aus, davor = [], set()
    for s in szenen:
        l, a, d = [], s["a"], s["e"] - s["a"]
        k = s.get("klang") or []
        for i, n in enumerate([k] if isinstance(k, str) else k):
            l.append((a + .05 + i * .3, n, 1.0))
        for x in s.get("figuren", []):
            if x.get("tut") in ZU_TUT:
                n, t = ZU_TUT[x["tut"]]
                l.append((a + t, n, .8))
        menge = s.get("menge") or []
        for x in s.get("figuren", []) + s.get("dinge", []) + (menge if isinstance(menge, list) else [menge]):
            b = x.get("bewegt")
            if b == "faellt":
                l += [(a + .85 + i * .16, "dumpf", .6) for i in range(min(3, x.get("n", 1)))]
            elif b in ZU_BEWEGT:
                l.append((a + (d * .55 if b == "platzt" else .3 if b == "oeffnet" else .04), ZU_BEWEGT[b], .7))
            if x.get("spaeter"):
                l.append((a + float(x["spaeter"]), "blop", .8))
            if x.get("was") == "hund":
                l.append((a + .3, "bellen", .7))
        gesehen, jetzt = {}, []
        for t, n, v in l:
            if n in KLANG and gesehen.get(n, 0) < (3 if n == "dumpf" else 1) and (v == 1.0 or n not in davor or n == "dumpf") and len(jetzt) < 4:
                gesehen[n] = gesehen.get(n, 0) + 1
                jetzt.append((round(t, 3), n, v))
        davor = {n for _, n, _ in jetzt}
        aus += jetzt
    return aus


AK = {"light": [(48, (0, 4, 7, 9)), (45, (0, 3, 7, 10)), (41, (0, 4, 7, 9)), (43, (0, 4, 7, 10))],
      "warm": [(48, (0, 4, 7, 11)), (52, (0, 3, 7, 10)), (41, (0, 4, 7, 11)), (43, (0, 5, 7, 9))],
      "tension": [(45, (0, 3, 7, 10)), (41, (0, 4, 7, 9)), (38, (0, 3, 7, 10)), (40, (0, 4, 7, 10))]}
MEL = {"dur": [[7, None, 9, 7, 4, None, 2, 4], [0, None, 4, 7, 9, 7, None, 4], [5, None, 9, 12, 9, None, 7, 5], [7, 4, 2, None, 4, None, 2, None], [7, None, 9, 7, 12, None, 9, 7],
               [4, None, 0, 4, 7, None, 9, None], [12, 9, 7, 5, 9, None, 5, None], [7, None, 11, None, 14, None, 11, None], [4, 4, None, 7, None, 9, 7, None], [12, None, 11, 9, None, 7, None, 9]],
       "moll": [[9, None, 12, 9, 4, None, 9, None], [5, None, 9, None, 12, 9, None, 5], [2, None, 5, 9, None, 5, 2, None], [4, None, 8, None, 11, None, 8, 4], [9, 9, None, 12, None, 16, None, 12], [5, None, 4, 5, None, 9, None, 7]]}
TAKT = {"light": 130, "warm": 104, "tension": 122}


def _legen(b, t, x, v, pan=0.0, rund=False):
    a, n = int(t * SR), len(b)
    if a < 0:
        x, a = x[-a:], 0
    k = min(len(x), n - a)
    if k > 0:
        b[a:a + k] += np.stack([x[:k] * v * (1 - max(0, pan)), x[:k] * v * (1 + min(0, pan))], 1)
    if rund and k < len(x):   # Nachklang läuft in den Anfang, damit die Schleife sauber ist
        _legen(b, 0, x[max(k, 0):], v, pan)


def musik(n, dauer, art="light", nummer=1, wende=None):
    m = np.zeros((n, 2))
    r = np.random.default_rng(nummer * 11 + 5)
    takte = max(4, round(dauer * TAKT[art] / 240))
    beat, ton = dauer / (takte * 4), int(r.integers(-3, 4))
    mel = MEL["moll" if art == "tension" else "dur"]
    folge_ = [mel[i] for i in r.permutation(len(mel))]
    gruppe = [tuple(sorted(r.choice(8, 3, replace=False))) for _ in range(2)]
    for b in range(takte * 8):
        t, ba, s = b * beat / 2, b // 8, b % 8
        root, c = AK[art][ba % 4]
        neu = wende is not None and t > wende - .1
        tr = ton + (3 if neu else 0)
        ruhig = wende is not None and wende - 1.3 < t < wende
        if s in (0, 3, 6) and not ruhig:
            _legen(m, t, bass(root - 12 + tr + (7 if s == 6 else 0), beat * .8), .34, 0, True)
        if s % 2:
            _legen(m, t, zupf(root + 12 + tr + c[(b // 2) % 4], .4), .10, .35, True)
        q = folge_[ba % len(folge_)][s]
        if q is not None and not (ruhig and s % 2):
            _legen(m, t, (glocke if neu or art == "warm" else zupf)(72 + q + tr, .6), .15, -.25, True)
        if not ruhig and art != "warm":
            if s == 0 or s in gruppe[0][:1]:
                _legen(m, t, kick(), .40)
            if s in (2, 6):
                _legen(m, t, snare(), .12)
            _legen(m, t, hat(), .05 if s % 2 else .03, .2)
        elif art == "warm" and s in (0, 4) and not ruhig:
            _legen(m, t, kick(), .22)
    k = m[::2]
    m = np.repeat(np.round(k * 512) / 512, 2, 0)[:n]
    return np.apply_along_axis(lambda x: np.convolve(x, [.25, .5, .25], "same"), 0, m)


def mische(stimme, dauer, szenen, art="light", nummer=1):
    """Stimme, Musik und Geräusche zu einem Stereo-Ton mit -14 LUFS. Dasselbe Skript klingt immer gleich."""
    global _r
    _r = np.random.default_rng(3)
    return lautheit.angleichen(_bett(stimme, dauer, szenen, art, nummer), SR)


def mische_lang(stimme, dauer, szenen, art="warm", nummer=1):
    """Lange Videos: jedes Kapitel hat eigene Musik (Feld „musik“ an seiner ersten Szene, sonst reihum), Übergänge zischen nur beim Ortswechsel."""
    global _r
    _r = np.random.default_rng(3)
    ab = [0] + [i for i, s in enumerate(szenen) if s.get("kapitel") and i]
    teile, stimme = [], np.asarray(stimme, np.float32)
    for k, (i, j) in enumerate(zip(ab, ab[1:] + [len(szenen)])):
        a, e = szenen[i]["a"], szenen[j]["a"] if j < len(szenen) else dauer
        von, bis = int(round(a * SR)), int(round(e * SR))
        sz = [{**s, "a": s["a"] - a, "e": s["e"] - a} for s in szenen[i:j]]
        teile.append(_bett(stimme[von:bis], (bis - von) / SR, sz, szenen[i].get("musik") or (art, "light", "warm")[k % 3], nummer * 20 + k, True)[:bis - von].astype(np.float32))
    return lautheit.angleichen(np.concatenate(teile), SR).astype(np.float32)


def _bett(stimme, dauer, szenen, art, nummer, lang=False):
    """Alles gemischt, noch ohne die Ziel-Lautstärke."""
    n = int(round(dauer * SR)) if lang else int(dauer * SR)
    wende = next((s["a"] for s in szenen if s.get("wendung")), None)
    m, g = musik(n, dauer, art, nummer, wende), np.zeros((n, 2))
    _legen(g, 0, audio.riser(SR, 2), .04)
    for i, s in enumerate(szenen[1:], 1):
        if lang and bool(s.get("karte")) == bool(szenen[i - 1].get("karte")) and s.get("ort") == szenen[i - 1].get("ort"):
            continue
        _legen(g, s["a"] - .10, audio.whoosh(SR, i, .24), .075)
    for i, (t, k, v) in enumerate(ereignisse(szenen)):
        _legen(g, t, KLANG[k][0](), KLANG[k][1] * v, (i % 3 - 1) * .3)
    if wende is not None:
        x = audio.riser(SR, nummer)
        _legen(g, wende - len(x) / SR, x, .12)
        _legen(g, wende, dumpf(), .5)
        _legen(g, wende, glocke(84, 1.2), .10)
    _legen(g, dauer - .55, audio.riser(SR, 4)[:int(.5 * SR)], .05)
    v = np.pad(np.asarray(stimme, float), (0, max(0, n - len(stimme))))[:n]
    k = int(.12 * SR)
    duck = 1 - .55 * np.clip(np.convolve(np.abs(v), np.ones(k) / k, "same") / .05, 0, 1)
    q, f = np.fft.rfft(v), np.fft.rfftfreq(n, 1 / SR)
    v = np.fft.irfft(q * (1 + .45 * np.exp(-((f - 3000) / 1500) ** 2) - .9 * np.exp(-(f / 70) ** 2)), n)
    v = np.tanh(v * 1.5) / 1.25
    if lang:   # Musik nur als leiser Teppich, am Kapitelrand weich
        k = min(n // 2, int(.6 * SR))
        m[:k] *= np.linspace(0, 1, k)[:, None]
        m[-k:] *= np.linspace(1, 0, k)[:, None]
        m, g = m * .62, g * .8
    return np.tanh((v[:, None] * .95 + m * .6 * duck[:, None] + g * (.55 + .45 * duck[:, None])) * 1.05)
