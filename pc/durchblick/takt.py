"""Wann was passiert: ganze Sätze für die Stimme, Anfang jeder Einstellung, Untertitel und die Zahl oben im Bild. Läuft ohne Blender."""
from untertitel import bloecke, worte

VOR, NACH = 0.06, 0.35        # Schnitt kurz vor dem ersten Wort, Ende kurz nach dem letzten
KLEIN = {"null": 0, "eins": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12, "dreizehn": 13,
         "vierzehn": 14, "fünfzehn": 15, "sechzehn": 16, "siebzehn": 17, "achtzehn": 18, "neunzehn": 19}
ZEHNER = {"zwanzig": 20, "dreißig": 30, "vierzig": 40, "fünfzig": 50, "sechzig": 60, "siebzig": 70, "achtzig": 80, "neunzig": 90}


def zahl(w):
    """zweiundvierzig -> 42, fünfhunderttausend -> 500000, sonst None."""
    if w in KLEIN:
        return KLEIN[w]
    if w in ZEHNER:
        return ZEHNER[w]
    for k, f in (("tausend", 1000), ("hundert", 100)):
        if k in w:
            a, b = w.split(k, 1)
            x, y = zahl(a) if a and a != "ein" else 1, zahl(b.removeprefix("und")) if b else 0
            return None if x is None or y is None else x * f + y
    if "und" in w:
        a, b = w.split("und", 1)
        a = {"ein": 1}.get(a, KLEIN.get(a))
        if a and b in ZEHNER:
            return ZEHNER[b] + a
    return None


def ziffern(w):
    """Große Zahlwörter (ab 13) als Ziffern zeigen, Satzzeichen behalten. Gesprochen wird weiter das Wort."""
    kern = w.rstrip(".,!?:")
    z = zahl(kern.lower())
    return w if z is None or z < 13 else f"{z:,}".replace(",", ".") + w[len(kern):]


def saetze(texte):
    """Einstellungen zu ganzen Sätzen verbinden, sonst liest die Stimme Bruchstücke wie „Siebzig Mal pro Minute,“ mit Punkt am Ende.
    Gibt (Sätze, je Satz für jedes Wort die Nummer der Einstellung)."""
    aus, lage, neu = [], [], True
    for i, t in enumerate(texte):
        if neu:
            aus.append([])
            lage.append([])
        aus[-1] += t.split()
        lage[-1] += [i] * len(t.split())
        neu = t.rstrip("* ").endswith((".", "!", "?"))
    return [" ".join(w) for w in aus], lage


def planen(texte, zeiten, fps):
    """zeiten: [von, bis] je Satz aus saetze(). Gibt Bildnummern der Einstellungen (mit Ende), Blöcke für die Untertitel und die Dauer in Sekunden."""
    s, lage = saetze(texte)
    flach = [i for x in lage for i in x]
    w = [(ziffern(x), a, b, hell, flach[k]) for k, (x, a, b, hell, _) in enumerate(worte(s, zeiten))]
    ab = [0]
    for i in range(1, len(texte)):
        ab.append(max(ab[-1] + fps // 3, round((next(x[1] for x in w if x[4] == i) - VOR) * fps)))
    ab.append(max(ab[-1] + fps // 3, round((w[-1][2] + NACH) * fps)))
    return {"ab": ab, "bloecke": bloecke(w), "dauer": ab[-1] / fps}


def geschaetzt(texte):
    """Satzzeiten ohne Stimme (für Proben)."""
    zeiten, t = [], 0.1
    for s in saetze(texte)[0]:
        d = 0.36 * len(s.split()) + 0.2
        zeiten.append([t, t + d])
        t += d + 0.16
    return zeiten


def hochzaehlen(z, von, bis):
    """Die Zahl oben: [(Text, erstes Bild, Bild danach)]. z ist das Feld „zahl“ einer Einstellung, die von Bild von bis bis geht."""
    if "text" in z:
        return [(str(z["text"]), von + 2, bis)]
    a, b, n = z.get("von", 0), z["bis"], max(2, int((bis - von) * 0.6))
    ganz, aus, davor, seit = all(float(q).is_integer() for q in (a, b)), [], None, von
    for f in range(n + 1):
        q = f / n
        x = a + (b - a) * q * q * (3 - 2 * q)
        x = (f"{round(x):,}".replace(",", ".") if ganz else f"{x:.1f}".replace(".", ",")) + str(z.get("einheit", ""))
        if x != davor and davor is not None:
            aus.append((davor, seit, von + f))
            seit = von + f
        davor = x
    return aus + [(davor, seit, bis)]
