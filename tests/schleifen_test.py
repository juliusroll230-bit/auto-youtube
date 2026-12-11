"""Offene Schleifen (viral.schleifen_tips): Frage vorn, zweite in der Mitte, Antwort erst hinten, kein Teil 2."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import viral

def spec(*texts, **kw):
    d = {"segments": [{"text": t} for t in texts]}
    d.update(kw)
    return d

gut = spec("Warum fällt ein Toast immer auf die Butterseite?", "Du lässt ihn fallen.", "Er dreht sich in der Luft.",
           "Aber dann passiert das Seltsamste.", "Er schafft nur eine halbe Drehung.", "Der Tisch ist zu niedrig.",
           "Deshalb landet er fast immer unten.", "Und genau deshalb frag dich beim nächsten Frühstück:")
assert viral.schleifen_tips(gut) == [], viral.schleifen_tips(gut)

ohne = spec("Ein Toast fällt.", "Er dreht sich.", "Er landet.", "Der Tisch ist niedrig.", "Er dreht sich halb.", "Fertig.")
t = viral.schleifen_tips(ohne)
assert any("ersten 2 Sätze" in x for x in t) and any("Mitte" in x for x in t), t

frueh = spec("Warum fällt der Toast falsch?", "Weil der Tisch zu niedrig ist.", "Er dreht sich.", "Aber dann?", "Ja.", "Ende.")
assert any("Satz 2" in x for x in viral.schleifen_tips(frueh)), viral.schleifen_tips(frueh)

teil2 = spec("Warum?", "Das.", "Aber dann?", "Ja.", "Nein.", "Mehr in Teil 2.")
assert any("außerhalb" in x for x in viral.schleifen_tips(teil2))

assert viral.schleifen_tips(dict(gut, laenge="lang")) == []
# echte Skripte laufen ohne Fehler durch
for f in sorted(glob.glob("seed/*.json"))[-40:] + sorted(glob.glob("wissen/*.json")):
    viral.schleifen_tips(json.load(open(f)))
print("schleifen ok")
