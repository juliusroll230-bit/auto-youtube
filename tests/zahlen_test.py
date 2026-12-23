"""Zahlen als Wörter für ElevenLabs (zahlen.py)."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from zahlen import ausgeschrieben as a  # noqa: E402

DE = {
    "Im Jahr 1948 fing es an.": "Im Jahr neunzehnhundertachtundvierzig fing es an.",
    "Das war 1936. Olympische Spiele in Berlin.": "Das war neunzehnhundertsechsunddreißig. Olympische Spiele in Berlin.",
    "Bei 1420 Megahertz.": "Bei eintausendvierhundertzwanzig Megahertz.",
    "Seit 2024 gilt das.": "Seit zweitausendvierundzwanzig gilt das.",
    "Dafür gab es 120.000 Dollar.": "Dafür gab es einhundertzwanzigtausend Dollar.",
    "Adidas 23,7 Milliarden.": "Adidas dreiundzwanzig Komma sieben Milliarden.",
    "Am 14. Dezember 1833 stirbt er.": "Am vierzehnten Dezember achtzehnhundertdreiunddreißig stirbt er.",
    "Der 3. Mai war kalt.": "Der dritte Mai war kalt.",
    "Am 26. Mai und am 7. Juni.": "Am sechsundzwanzigsten Mai und am siebten Juni.",
    "Um 22:16 Uhr piept es, um 1 Uhr nicht.": "Um zweiundzwanzig Uhr sechzehn piept es, um ein Uhr nicht.",
    "Nur 50 % schaffen 1 Meter in 1 Sekunde.": "Nur fünfzig Prozent schaffen ein Meter in eine Sekunde.",
    "Die Zeichen: 6, E, Q, U, J, 5. Das Signal 6EQUJ5 aus M55.": "Die Zeichen: sechs, E, Q, U, J, fünf. Das Signal 6EQUJ5 aus M55.",
    "Es sind 101 und 1.001 und 21 Leute.": "Es sind einhunderteins und eintausendeins und einundzwanzig Leute.",
    "8.000.000.000 Menschen": "acht Milliarden Menschen",
    "Keine Zahl.": "Keine Zahl.",
}
EN = {
    "In 1948 it began.": "In nineteen forty-eight it began.",
    "Around 1900, two boys.": "Around nineteen hundred, two boys.",
    "On July 4, 1954, it rained.": "On July fourth, nineteen fifty-four, it rained.",
    "By 2005 and 2024.": "By two thousand five and twenty twenty-four.",
    "It cost $120,000.": "It cost one hundred twenty thousand dollars.",
    "Adidas made $23.7 billion.": "Adidas made twenty-three point seven billion dollars.",
    "The 21st try in the 1950s.": "The twenty-first try in the nineteen fifties.",
    "She's 92 and 8.8% taller.": "She's ninety-two and eight point eight percent taller.",
    "In 1905 he ran 1,001 steps.": "In nineteen oh five he ran one thousand one steps.",
}
for sprache, faelle in (("de", DE), ("en", EN)):
    for roh, soll in faelle.items():
        assert a(roh, sprache) == soll, (roh, a(roh, sprache))

# In keinem Skript bleibt eine frei stehende Zahl übrig (Namen wie M55 dürfen)
n = 0
for muster, feld in (("seed/*.json", "segments"), ("seed-en/*.json", "segments"), ("ps1/skripte/*.json", "szenen"), ("ps1/lang/*.json", "szenen")):
    for f in glob.glob(os.path.join(ROOT, muster)):
        d = json.load(open(f, encoding="utf-8"))
        en = "seed-en" in f or d.get("sprache") == "en"
        for s in d.get(feld) or []:
            t = a((s.get("text") or "").replace("*", ""), "en" if en else "de")
            n += 1
            assert not re.search(r"(?<![\w-])\d+(?![\w-])", t), (os.path.basename(f), t)
assert n > 2000, n
print("zahlen_test ok", n)
