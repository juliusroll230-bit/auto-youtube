"""Stimme klarer (seit 12.12.2026): bandbegrenztes Umrechnen statt linearer Zwischenwerte, Jahreszahlen richtig vorlesen. Kein Netz, kein Modell."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import make_short  # noqa: E402


def rms_db(y):
    y = y[1000:-1000]
    return 20 * np.log10(np.sqrt(np.mean(y ** 2)) / np.sqrt(0.5))


def test_resample_keeps_highs():
    r = 22050
    t = np.arange(r) / r
    x = np.sin(2 * np.pi * 8000 * t).astype(np.float32)
    y = make_short._resample(x, int(len(x) / 1.02))
    assert len(y) == int(len(x) / 1.02) and y.dtype == np.float32
    assert rms_db(y) > -0.3, rms_db(y)                       # lineare Zwischenwerte verloren hier ca. 3,5 dB
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y))))
    freq = np.fft.rfftfreq(len(y), 1 / r)
    assert 20 * np.log10(spec.max() / spec[np.abs(freq - 8160) > 300].max()) > 50   # kein Klirren


def test_resample_lengths_and_edges():
    x = np.ones(5000, np.float32)
    for n in (4000, 5000, 6123, 10000):
        y = make_short._resample(x, n)
        assert len(y) == n and abs(float(y[0]) - 1) < 0.05 and abs(float(y[-1]) - 1) < 0.05
    assert len(make_short.upsample(x, 22050, 44100)) == 10000
    assert len(make_short._repitch(x, 0.94)) == int(5000 / 0.94)


def test_years_spoken():
    s = make_short.spoken
    assert s("Erst 1999 findet ein Team die Leiche.") == "Erst neunzehnhundertneunundneunzig findet ein Team die Leiche."
    assert s("Um 1850, als") == "Um achtzehnhundertfünfzig, als"
    assert s("im Jahr 1900.") == "im Jahr neunzehnhundert."
    assert s("1600 Meter hoch") == "1600 Meter hoch"          # Menge mit Einheit bleibt
    assert s("1.600 Leute") == "1.600 Leute"
    assert s("2024 war") == "2024 war"                        # Piper liest 2024 schon richtig
    assert s("Nummer 12345") == "Nummer 12345"
    assert s("ohne Zahl") == "ohne Zahl"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("stimme_klang ok")
