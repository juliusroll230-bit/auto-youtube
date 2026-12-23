"""Lautheit wie YouTube messen (ITU-R BS.1770, LUFS) und den Ton darauf bringen. Nur numpy, denn auf dem PC gibt es kein ffmpeg."""
import numpy as np

ZIEL, SPITZE = -14.0, -2.0   # LUFS und höchste Spitze in dB (AAC legt beim Verpacken noch etwas drauf)


def _k_filter(f, sr):
    """Betrag der K-Bewertung (Höhen etwas lauter, Bässe weg) für die Frequenzen f."""
    z = np.exp(-2j * np.pi * f / sr)

    def biquad(b, a):
        return (b[0] + b[1] * z + b[2] * z * z) / (1 + a[0] * z + a[1] * z * z)
    k, q, g = np.tan(np.pi * 1681.974450955533 / sr), 0.7071752369554196, 10 ** (3.999843853973347 / 20)
    gb, n = g ** 0.4996667741545416, 1 + k / q + k * k
    oben = biquad(((g + gb * k / q + k * k) / n, 2 * (k * k - g) / n, (g - gb * k / q + k * k) / n), (2 * (k * k - 1) / n, (1 - k / q + k * k) / n))
    k, q = np.tan(np.pi * 38.13547087602444 / sr), 0.5003270373238773
    n = 1 + k / q + k * k
    return np.abs(oben * biquad((1, -2, 1), (2 * (k * k - 1) / n, (1 - k / q + k * k) / n)))


def _stuecke(st, f, block=1 << 22, rand=1 << 15):
    """Rechnet f für lange Töne in Stücken mit Rand (ein 10-Minuten-Video am Stück bräuchte mehrere GB Speicher)."""
    if len(st) <= block + rand:
        return f(st)
    r = []
    for a in range(0, len(st), block):
        v, h = max(0, a - rand), min(len(st), a + block + rand)
        r.append(f(st[v:h])[a - v:a - v + min(block, len(st) - a)])
    return np.concatenate(r)


def lufs(st, sr):
    """Lautheit des ganzen Tons (Stereo, n x 2), mit den beiden Schwellen der Norm (leise Stellen zählen nicht)."""
    n = len(st)
    w = _stuecke(st, lambda x: np.fft.irfft(np.fft.rfft(x, axis=0) * _k_filter(np.fft.rfftfreq(len(x), 1 / sr), sr)[:, None], len(x), axis=0))
    c = np.concatenate([[0.0], np.cumsum((w ** 2).sum(1))])
    b, h = int(0.4 * sr), int(0.1 * sr)
    a = np.arange(0, max(1, n - b + 1), h)
    p = (c[np.minimum(a + b, n)] - c[a]) / b
    p = p[p > 10 ** ((-70 + 0.691) / 10)]
    if not len(p):
        return -70.0
    p = p[p > p.mean() * 0.1]
    return float(-0.691 + 10 * np.log10(p.mean()))


def spitze(st):
    """Höchste Spitze je Abtastwert, auch zwischen den Werten (4-fach feiner gerechnet)."""
    def f(s):
        n = len(s)
        x = np.fft.rfft(s, axis=0)
        fein = np.fft.irfft(np.concatenate([x, np.zeros((2 * n + 1 - len(x), s.shape[1]), complex)]), 4 * n, axis=0) * 4
        return np.abs(fein[:4 * n]).max(1).reshape(n, 4).max(1)
    return _stuecke(st, f)


def begrenzen(st, sr, grenze):
    """Zieht nur die lauten Spitzen herunter, vorausschauend und weich (kein Knacken, kein Verzerren)."""
    w = int(0.004 * sr) | 1
    r = w // 2
    e = np.pad(spitze(st), 2 * r, mode="edge")
    e = np.lib.stride_tricks.sliding_window_view(e, w).max(1)
    g = np.minimum(1.0, grenze / np.maximum(e, 1e-9))
    f = np.hanning(w + 2)[1:-1]
    return st * np.convolve(g, f / f.sum(), "valid")[:, None]


def angleichen(st, sr, ziel=ZIEL, hoechst=SPITZE):
    """Bringt den Ton auf die Ziel-Lautheit, keine Spitze über der Grenze."""
    st = np.asarray(st, float)
    grenze = 10 ** (hoechst / 20)
    for _ in range(4):
        st = begrenzen(st * 10 ** ((ziel - lufs(st, sr)) / 20), sr, grenze)
        if abs(lufs(st, sr) - ziel) < 0.1:
            break
    return st
