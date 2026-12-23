"""Zahlen als Wörter für die ElevenLabs-Stimme (seit 24.12.2026).

Das günstige Modell Flash v2.5 liest Ziffern unzuverlässig vor (ElevenLabs schaltet das Ausschreiben dort nur für Großkunden ein).
Darum schreibt die App vorher alles aus: 1948, 120.000, 23,7, 14. Dezember, 22:16 Uhr, 50 %. Deutsch und Englisch.
"""
import re

_E = "null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn".split()
_Z = "_ _ zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig".split()
_EN = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_ZN = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}
MONAT = "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
MONTH = "January|February|March|April|May|June|July|August|September|October|November|December"


def de(n):
    """Grundzahl auf Deutsch: 21 -> einundzwanzig, 120000 -> einhundertzwanzigtausend."""
    if n < 20:
        return _E[n]
    if n < 100:
        e = n % 10
        return (("ein" if e == 1 else _E[e]) + "und" if e else "") + _Z[n // 10]
    if n < 1000:
        return ("ein" if n // 100 == 1 else _E[n // 100]) + "hundert" + (de(n % 100) if n % 100 else "")
    if n < 10 ** 6:
        v = de(n // 1000)
        return (v[:-1] if v.endswith("eins") else v) + "tausend" + (de(n % 1000) if n % 1000 else "")
    for w, name in ((10 ** 9, "Milliarde"), (10 ** 6, "Million")):
        if n >= w:
            v = n // w
            return ("eine " + name if v == 1 else de(v) + " " + name + ("n" if name.endswith("e") else "en")) + (" " + de(n % w) if n % w else "")


def en(n):
    if n < 20:
        return _EN[n]
    if n < 100:
        return _ZN[n // 10] + ("-" + _EN[n % 10] if n % 10 else "")
    if n < 1000:
        return _EN[n // 100] + " hundred" + (" " + en(n % 100) if n % 100 else "")
    for w, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= w:
            return en(n // w) + " " + name + (" " + en(n % w) if n % w else "")


def _ordnung(n):
    """Ordnungszahl ohne Endung: 3 -> dritt, 14 -> vierzehnt, 26 -> sechsundzwanzigst."""
    return {1: "erst", 3: "dritt", 7: "siebt", 8: "acht"}.get(n) or de(n) + ("t" if n < 20 else "st")


def _ordinal(n):
    w = en(n)
    kopf, letzt = w.rsplit("-", 1) if "-" in w else ("", w)
    letzt = _ORD.get(letzt) or (letzt[:-1] + "ieth" if letzt.endswith("y") else letzt + "th")
    return (kopf + "-" if kopf else "") + letzt


def _jahr_de(n):
    return de(n // 100) + "hundert" + (de(n % 100) if n % 100 else "")


def _jahr_en(n):
    a, b = divmod(n, 100)
    if a == 20 and b < 10:
        return "two thousand" + (" " + en(b) if b else "")
    return en(a) + " " + ("hundred" if not b else "oh " + en(b) if b < 10 else en(b))


def _komma(m, zahl, wort, tausend):
    ganz, bruch = m.group(1).replace(tausend, ""), m.group(2)
    return zahl(int(ganz)) + f" {wort} " + " ".join(zahl(int(z)) for z in bruch)


def _deutsch(t):
    t = re.sub(r"(\d)\s*%", r"\1 Prozent", t)
    t = re.sub(r"(\d)\s*€", r"\1 Euro", t)
    t = re.sub(r"\b(\d{1,2}):(\d\d) Uhr", lambda m: ("ein" if int(m[1]) == 1 else de(int(m[1]))) + " Uhr" + (" " + de(int(m[2])) if int(m[2]) else ""), t)
    t = re.sub(r"\b1 Uhr", "ein Uhr", t)
    t = re.sub(rf"(\b[Dd]er )?\b(\d{{1,2}})\.\s+(?={MONAT})", lambda m: (m[1] or "") + _ordnung(int(m[2])) + ("e " if m[1] else "en "), t)
    t = re.sub(r"(?<![\w.,])(1[1-9]\d\d)(?![\w]|[.,]\d)(?!\s+[A-ZÄÖÜ])", lambda m: _jahr_de(int(m[1])), t)
    t = re.sub(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d+),(\d+)(?!\w)", lambda m: _komma(m, de, "Komma", "."), t)
    t = re.sub(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+)(?!\w)", lambda m: m[1].replace(".", ""), t)
    t = re.sub(r"(?<![\w.,])1 (?=(\w+))", lambda m: "eine " if m[1].endswith("e") or m[1] == "Million" else "ein " if m[1][0].isupper() else "eins ", t)
    return re.sub(r"(?<![\w.,])(\d{1,12})(?!\w)", lambda m: de(int(m[1])), t)


def _englisch(t):
    t = re.sub(r"(\d)\s*%", r"\1 percent", t)
    t = re.sub(r"([$€£])(\d[\d,.]*\d|\d)((?: (?:thousand|million|billion))?)",
               lambda m: m[2] + m[3] + {"$": " dollars", "€": " euros", "£": " pounds"}[m[1]], t)
    t = re.sub(rf"\b({MONTH}) (\d{{1,2}})(?:st|nd|rd|th)?\b(?!,?\d)", lambda m: f"{m[1]} {_ordinal(int(m[2]))}", t)
    t = re.sub(r"\b(\d{1,2})(?:st|nd|rd|th)\b", lambda m: _ordinal(int(m[1])), t)
    t = re.sub(r"(?<![\w.,])(1[1-9]\d\d|20\d\d)(s?)(?![\w]|[.,]\d)", lambda m: (lambda w: (w[:-1] + "ies" if w.endswith("y") else w + "s") if m[2] else w)(_jahr_en(int(m[1]))), t)
    t = re.sub(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)\.(\d+)(?!\w)", lambda m: _komma(m, en, "point", ","), t)
    t = re.sub(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+)(?!\w)", lambda m: m[1].replace(",", ""), t)
    return re.sub(r"(?<![\w.,])(\d{1,12})(?!\w)", lambda m: en(int(m[1])), t)


def ausgeschrieben(text, sprache="de"):
    """Text mit ausgeschriebenen Zahlen. Namen wie M55 oder 6EQUJ5 bleiben, wie sie sind."""
    if not re.search(r"\d", text):
        return text
    return _englisch(text) if sprache == "en" else _deutsch(text) if sprache == "de" else text
