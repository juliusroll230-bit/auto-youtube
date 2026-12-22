"""Texte zur Kugel-Mühle: Haken im Bild, Titel, Beschreibung, Tags. Keine Links, keine @-Namen, kein Gedankenstrich."""

STUECK = {"bergkoenig": {"en": "In the Hall of the Mountain King", "de": "die Halle des Bergkönigs"},
          "elise": {"en": "Für Elise", "de": "Für Elise"},
          "freude": {"en": "Ode to Joy", "de": "Ode an die Freude"},
          "jingle": {"en": "Jingle Bells", "de": "Jingle Bells"}}

HAKEN = {
    "en": ["How many fit inside?", "Every squeeze makes two", "One ball. One gear.", "Guess the last number", "Every squeeze plays a note"],
    "de": ["Wie viele passen rein?", "Jedes Quetschen macht zwei", "Eine Kugel, ein Zahnrad", "Rate die letzte Zahl", "Jedes Quetschen spielt einen Ton"],
}
TITEL = {
    "en": ["How many balls fit inside? 😮", "Every squeeze makes two 🔴🔴", "1 ball vs 1 gear ⚙️", "Guess the last number 🔢", "This gear plays {stueck} 🎵"],
    "de": ["Wie viele Kugeln passen rein? 😮", "Jedes Quetschen macht zwei 🔴🔴", "1 Kugel gegen 1 Zahnrad ⚙️", "Rate die letzte Zahl 🔢", "Dieses Zahnrad spielt {stueck} 🎵"],
}
TEXT = {
    "en": ("One small ball, one gear, one big glass ball. Every squeeze turns one ball into two and plays the next note of {stueck}. "
           "What was your guess for the last number?\n\nSimulation and sound made by us. The tune is in the public domain."),
    "de": ("Eine kleine Kugel, ein Zahnrad, eine große Glaskugel. Jedes Quetschen macht aus einer Kugel zwei und spielt den nächsten Ton "
           "({stueck}). Welche Zahl hast du am Ende geraten?\n\nSimulation und Ton selbst gemacht. Die Melodie ist gemeinfrei."),
}
TAGS = {
    "en": ["satisfying", "simulation", "balls", "gear", "physics", "oddly satisfying", "3d animation", "blender", "marble", "shorts"],
    "de": ["befriedigend", "simulation", "kugeln", "zahnrad", "physik", "satisfying", "3d animation", "blender", "murmeln", "shorts"],
}


def bauen(seed, sprache, anzahl, melodie, rng=None):
    i = seed % len(HAKEN[sprache])
    st = STUECK[melodie][sprache]
    return {"haken": HAKEN[sprache][i], "titel": TITEL[sprache][i].format(stueck=st), "beschreibung": TEXT[sprache].format(stueck=st),
            "tags": TAGS[sprache], "anzahl": anzahl}
