"""Zwei Anfänge je Skript (24.12.2026, Julius: der Selbst-Verbesserer). Reines Python: PC und Zentrale benutzen dieselbe Datei.

Feld im Skript: "anfang_b": {"satz": "anderer erster Satz", "haken": "andere Schrift im ersten Bild (nur Vergleich und Technik)"}.
Welcher Anfang gebaut wird, entscheidet die Zentrale (kanal_lernen.anfang): erst jede Art Einstieg zweimal, dann meist die bessere.
"""


def saetze(sk):
    """Alle gesprochenen Sätze eines Skripts in Reihenfolge, je Szene einer (alle Kanäle vom PC und aus ps1/)."""
    if sk.get("haken_satz"):
        s = [sk["haken_satz"]] + [d.get("satz") for d in sk.get("dinge") or [] if isinstance(d, dict)]
    elif sk.get("saetze"):
        s = sk["saetze"]
    else:
        s = [z.get("text") for z in sk.get("szenen") or sk.get("schnitte") or [] if isinstance(z, dict)]
    return [str(x or "").replace("*", "").strip() for x in s]


def nehmen(sk, welcher):
    """Das Skript mit dem gewählten Anfang ("a" oder "b"). Ohne zweiten Anfang bleibt es, wie es ist."""
    b = sk.get("anfang_b") or {}
    if welcher != "b" or not b.get("satz"):
        return sk
    neu = {k: v for k, v in sk.items() if k != "anfang_b"} | {"anfang": "b"}
    if b.get("haken") and "haken" in sk:
        neu["haken"] = b["haken"]
    if sk.get("haken_satz"):
        neu["haken_satz"] = b["satz"]
    elif sk.get("saetze"):
        neu["saetze"] = [b["satz"], *sk["saetze"][1:]]
    else:
        feld = "szenen" if sk.get("szenen") else "schnitte"               # „schnitte“: Durchblick
        if sk.get(feld):
            neu[feld] = [{**sk[feld][0], "text": b["satz"]}, *sk[feld][1:]]
    return neu


def fehler(sk):
    """Für die Prüfung vor dem Rendern: Liste von Fehlern im Feld anfang_b."""
    b = sk.get("anfang_b")
    if b is None:
        return []
    if not isinstance(b, dict) or not isinstance(b.get("satz"), str) or not b["satz"].strip():
        return ["anfang_b braucht „satz“ (der andere erste Satz)"]
    f, a = [], (saetze(sk) or [""])[0]
    if b["satz"].replace("*", "").strip().lower() == a.lower():
        f.append("anfang_b: satz muss anders sein als der erste Satz")
    if len(b["satz"].split()) > 14:
        f.append("anfang_b: höchstens 14 Wörter")
    if b.get("haken") is not None and not (isinstance(b["haken"], str) and 2 <= len(b["haken"].split()) and len(b["haken"]) <= 40):
        f.append("anfang_b: haken braucht mindestens 2 Wörter und höchstens 40 Zeichen")
    return f
