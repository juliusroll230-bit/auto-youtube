"""Texte zur Kugel-Mühle: Haken im Bild, Titel, Beschreibung, Tags. Keine Links, keine @-Namen, kein Gedankenstrich."""
from schnitte import DINGE

STUECK = {"bergkoenig": {"en": "In the Hall of the Mountain King", "de": "die Halle des Bergkönigs"},
          "elise": {"en": "Für Elise", "de": "Für Elise"},
          "freude": {"en": "Ode to Joy", "de": "Ode an die Freude"},
          "jingle": {"en": "Jingle Bells", "de": "Jingle Bells"}}

# art: Sprache: [(Haken im Bild, Titel), ...]
SPRUECHE = {
    "kranz": {
        "en": [("How many fit inside?", "How many balls fit inside? 😮"), ("Every squeeze makes two", "Every squeeze makes two 🔴🔴"),
               ("One ball. One gear.", "1 ball vs 1 gear ⚙️"), ("Every squeeze plays a note", "This gear plays {stueck} 🎵"),
               ("Guess the last number", "Guess the last number 🔢")],
        "de": [("Wie viele passen rein?", "Wie viele Kugeln passen rein? 😮"), ("Jedes Quetschen macht zwei", "Jedes Quetschen macht zwei 🔴🔴"),
               ("Eine Kugel, ein Zahnrad", "1 Kugel gegen 1 Zahnrad ⚙️"), ("Jedes Quetschen spielt einen Ton", "Dieses Zahnrad spielt {stueck} 🎵"),
               ("Rate die letzte Zahl", "Rate die letzte Zahl 🔢")]},
    "sicheln": {
        "en": [("Every cut makes two", "Every cut makes two ✂️"), ("Do not get cut", "How long until it bursts? ⚔️"),
               ("One ball. Two blades.", "1 ball vs 2 blades ⚔️"), ("Every cut plays a note", "These blades play {stueck} 🎵"),
               ("Watch the blades cross", "What happens when the blades cross? 😮")],
        "de": [("Jeder Schnitt macht zwei", "Jeder Schnitt macht zwei ✂️"), ("Wann platzt sie?", "Wann platzt die große Kugel? ⚔️"),
               ("Eine Kugel, zwei Klingen", "1 Kugel gegen 2 Klingen ⚔️"), ("Jeder Schnitt spielt einen Ton", "Diese Klingen spielen {stueck} 🎵"),
               ("Achte auf die Klingen", "Was passiert, wenn sich die Klingen kreuzen? 😮")]},
    "zwei": {
        "en": [("Two gears. One ball.", "1 ball vs 2 gears ⚙️⚙️"), ("Twice the squeeze", "Two gears, twice the squeeze 😮"),
               ("Can it hold them all?", "Can the glass hold them all? 🔮"), ("Two gears play a song", "Two gears play {stueck} 🎵"),
               ("Wait for the end", "How full can it get? 💥")],
        "de": [("Zwei Zahnräder, eine Kugel", "1 Kugel gegen 2 Zahnräder ⚙️⚙️"), ("Doppelt gequetscht", "Zwei Zahnräder quetschen doppelt 😮"),
               ("Hält das Glas das aus?", "Hält das Glas das aus? 🔮"), ("Zwei Zahnräder spielen ein Lied", "Zwei Zahnräder spielen {stueck} 🎵"),
               ("Wie voll wird es?", "Wie voll kann es werden? 💥")]},
    "mahlwerk": {
        "en": [("It never stops doubling", "It never stops doubling 😮"), ("One gear vs one ball", "Big gear vs tiny ball ⚙️"),
               ("How long until it bursts?", "How long until it bursts? 💥"), ("The mill plays a song", "This mill plays {stueck} 🎵"),
               ("Pick a number now", "Pick a number before it bursts 🔢")],
        "de": [("Es hört nicht auf", "Sie verdoppeln sich immer weiter 😮"), ("Ein Zahnrad, eine Kugel", "Großes Zahnrad gegen kleine Kugel ⚙️"),
               ("Wann platzt sie?", "Wann platzt sie? 💥"), ("Die Mühle spielt ein Lied", "Diese Mühle spielt {stueck} 🎵"),
               ("Such dir eine Zahl aus", "Welche Zahl steht am Ende da? 🔢")]},
}

# Läuft eine Mühle so gut, dass nur noch sie kommt (gewinner.py), reichen fünf Sprüche nicht: diese kommen dazu.
WEITER = {
    "en": [("From 1 to {anzahl}", "1 ball turned into {anzahl} 😮"), ("Will it pass 200?", "Will it get past 200 balls? 👀"), ("Do not blink", "Watch the number, not the balls 🔢"),
           ("Will the glass survive?", "Can the glass survive this? 🔮"), ("Listen to the tune", "Do you know this song? 🎵"), ("Before it bursts", "{anzahl} balls before it bursts 💥"),
           ("Where is the first ball?", "Can you follow the first ball? 👀"), ("It starts slow", "It starts slow, then this happens 😮")],
    "de": [("Von 1 auf {anzahl}", "Aus 1 Kugel wurden {anzahl} 😮"), ("Schafft sie 200?", "Werden es mehr als 200 Kugeln? 👀"), ("Nicht blinzeln", "Schau auf die Zahl, nicht auf die Kugeln 🔢"),
           ("Hält das Glas?", "Wann platzt das Glas? 🔮"), ("Hör auf das Lied", "Kennst du dieses Lied? 🎵"), ("Bevor sie platzt", "{anzahl} Kugeln, dann platzt sie 💥"),
           ("Wo ist die erste Kugel?", "Findest du die erste Kugel wieder? 👀"), ("Es fängt langsam an", "Erst langsam, dann passiert das 😮")],
}

# Duell: Name links, Name rechts, Titel
DUELL = {
    "zahl": {"en": ("1 GEAR", "2 GEARS", "1 gear vs 2 gears: which bursts first? ⚙️"),
             "de": ("1 ZAHNRAD", "2 ZAHNRÄDER", "1 gegen 2 Zahnräder: Wer platzt zuerst? ⚙️")},
    "klingen": {"en": ("GEAR", "BLADES", "Gear vs blades: which bursts first? ⚔️"),
                "de": ("ZAHNRAD", "KLINGEN", "Zahnrad gegen Klingen: Wer platzt zuerst? ⚔️")},
    "groesse": {"en": ("SMALL GEAR", "BIG GEAR", "Small gear vs big gear: who wins? 😮"),
                "de": ("KLEINES RAD", "GROSSES RAD", "Kleines gegen großes Zahnrad: Wer gewinnt? 😮")},
    "ort": {"en": ("STANDING", "ROLLING", "Standing gear vs rolling gear 😮"),
            "de": ("STEHT", "ROLLT", "Stehendes gegen rollendes Zahnrad 😮")},
    "ecken": {"en": ("BLADES", "MILL", "Blades vs mill: pick a side 👀"),
              "de": ("KLINGEN", "MÜHLE", "Klingen gegen Mühle: Für wen bist du? 👀")},
}
DUELL_WEITER = {"en": ["{l} vs {r}: what is your pick? 👀", "{l} or {r}: which one fills up first? 💥", "Would you bet on {l} or {r}? 🤔", "Left or right? {l} vs {r} ⚔️"],
                "de": ["{l} gegen {r}: Auf wen setzt du? 👀", "{l} oder {r}: Was ist zuerst voll? 💥", "Auf wen tippst du: {l} oder {r}? 🤔", "Links oder rechts? {l} gegen {r} ⚔️"]}
# So heißen die beiden im Titel, wenn der kurze Name aus dem Bild dort holpert
IM_TITEL = {"Steht": "stehendes Rad", "Rollt": "rollendes Rad", "Kleines Rad": "kleines Rad", "Grosses Rad": "großes Rad", "standing": "standing gear", "rolling": "rolling gear"}
DUELL_HAKEN = {"en": ["Which one bursts first?", "Pick a side", "Left or right?"], "de": ["Welche platzt zuerst?", "Für wen bist du?", "Links oder rechts?"]}
SIEG = {"en": "WINNER", "de": "SIEGER"}

TEXT = {
    "en": ("One small ball inside one big glass ball. Every {was} turns one ball into two and plays the next note of {stueck}. "
           "What was your guess for the last number?\n\nSimulation and sound made by us. The tune is in the public domain."),
    "de": ("Eine kleine Kugel in einer großen Glaskugel. Jedes {was} macht aus einer Kugel zwei und spielt den nächsten Ton "
           "({stueck}). Welche Zahl hast du am Ende geraten?\n\nSimulation und Ton selbst gemacht. Die Melodie ist gemeinfrei."),
}
WAS = {"en": ("squeeze", "cut"), "de": ("Quetschen", "Schneiden")}
TEXT_DUELL = {
    "en": ("Two glass balls, one small ball in each. Every hit turns one ball into two. The first glass ball that is full bursts and wins. "
           "Which side did you pick?\n\nSimulation and sound made by us. The tune is {stueck} and it is in the public domain."),
    "de": ("Zwei Glaskugeln, in jeder eine kleine Kugel. Jeder Treffer macht aus einer Kugel zwei. Die erste volle Glaskugel platzt und gewinnt. "
           "Welche Seite hattest du?\n\nSimulation und Ton selbst gemacht. Die Melodie ({stueck}) ist gemeinfrei."),
}
TAGS = {
    "en": ["satisfying", "simulation", "balls", "gear", "physics", "oddly satisfying", "3d animation", "blender", "marble", "shorts"],
    "de": ["befriedigend", "simulation", "kugeln", "zahnrad", "physik", "satisfying", "3d animation", "blender", "murmeln", "shorts"],
}
EXTRA = {"sicheln": {"en": "blades", "de": "klingen"}, "duell": {"en": "versus", "de": "duell"}}


# Schnitt-Video: die ersten fünf wechseln jeden Tag, alle dreizehn, wenn nur noch diese Art läuft. {Ding} am Satzanfang groß
SCHNITTE = {
    "en": [("What is inside?", "1 cut vs 1,000 cuts: {ding} 🔪"), ("Wait for 1,000", "What happens to a {ding} after 1,000 cuts? 😮"), ("How small can it get?", "Cutting a {ding} 1,000 times ✨"),
           ("1, 10, 100, 1,000", "1, 10, 100, 1,000 cuts: {ding} 😮"), ("Guess the color of the pile", "Guess the color: {ding} after 1,000 cuts 🎨"),
           ("Which pile is best?", "Which {ding} pile looks best? 👀"), ("From one piece to dust", "From {ding} to dust in 20 seconds 💨"), ("Every cut plays a note", "This {ding} plays {stueck} 🎵"),
           ("Do not blink", "10 cuts are easy, 1,000 are not: {ding} 😮"), ("Look at the last pile", "The last {ding} pile is so satisfying ✨"), ("100 or 1,000 cuts?", "{Ding}: 100 or 1,000 cuts? 🤔"),
           ("Can you count them?", "Can you count the pieces of this {ding}? 🔢"), ("One saw after another", "{Ding} vs 1,000 saw blades ⚙️")],
    "de": [("Was ist da drin?", "1 Schnitt gegen 1.000 Schnitte: {ding} 🔪"), ("Warte auf die 1.000", "{ding} nach 1.000 Schnitten 😮"), ("Wie klein geht es?", "Wie klein geht es? {ding}, 1.000 Schnitte ✨"),
           ("1, 10, 100, 1.000", "1, 10, 100, 1.000 Schnitte: {ding} 😮"), ("Rate die Farbe vom Haufen", "Welche Farbe hat der Haufen? {ding} 🎨"),
           ("Welcher Haufen ist am besten?", "Welcher Haufen gefällt dir? {ding} 👀"), ("Von einem Stück zu Staub", "{ding}: in 20 Sekunden zu Staub 💨"), ("Jeder Schnitt spielt einen Ton", "Diese Schnitte spielen {stueck} 🎵"),
           ("Nicht blinzeln", "10 Schnitte sind leicht, 1.000 nicht: {ding} 😮"), ("Achte auf den letzten Haufen", "Der letzte Haufen ist der beste: {ding} ✨"), ("100 oder 1.000?", "{ding}: 100 oder 1.000 Schnitte? 🤔"),
           ("Kannst du sie zählen?", "Kannst du die Stücke zählen? {ding} 🔢"), ("Ein Sägeblatt nach dem anderen", "{ding} gegen 1.000 Sägeblätter ⚙️")],
}
STUFEN = {"en": ["1 CUT", "10 CUTS", "100 CUTS", "1,000 CUTS"], "de": ["1 SCHNITT", "10 SCHNITTE", "100 SCHNITTE", "1.000 SCHNITTE"]}
TEXT_SCHNITTE = {
    "en": ("The same {ding} gets 1, 10, 100 and 1,000 cuts, and every pile is finer than the last one. Which pile do you like best?\n\n"
           "Animation and sound made by us. The pieces after 1,000 cuts are shown bigger than they would be. The tune is {stueck} and it is in the public domain."),
    "de": ("Das gleiche Ding ({ding}) bekommt 1, 10, 100 und 1.000 Schnitte, und jeder Haufen wird feiner. Welcher Haufen gefällt dir am besten?\n\n"
           "Animation und Ton selbst gemacht. Die Stücke nach 1.000 Schnitten sind größer gezeigt, als sie wären. Die Melodie ({stueck}) ist gemeinfrei."),
}
TAGS_SCHNITTE = {"en": ["satisfying", "cutting", "1000 cuts", "what is inside", "oddly satisfying", "asmr", "3d animation", "blender", "simulation", "shorts"],
                 "de": ["befriedigend", "schneiden", "1000 schnitte", "was ist drin", "satisfying", "asmr", "3d animation", "blender", "simulation", "shorts"]}


def ding(seed, nur_diese=False):
    """Welches Ding dran ist. Nach fünf Videos rückt es eins weiter, damit Ding und Titel nicht immer dieselben Paare bilden."""
    runde = seed - 1 if nur_diese else (seed - 1) // 5
    return list(DINGE)[(runde + runde // 5) % len(DINGE)]


def _schnitte(seed, sprache, melodie, was, nur_diese):
    runde = seed - 1 if nur_diese else (seed - 1) // 5
    name = DINGE[was][2 if sprache == "en" else 3]
    worte = dict(ding=name, Ding=name[0].upper() + name[1:], stueck=STUECK[melodie][sprache])
    alle = SCHNITTE[sprache] if nur_diese else SCHNITTE[sprache][:5]
    haken, titel = (x.format(**worte) for x in alle[runde % len(alle)])
    return {"haken": haken, "titel": titel, "beschreibung": TEXT_SCHNITTE[sprache].format(**worte), "tags": [*TAGS_SCHNITTE[sprache][:-1], name.lower(), "shorts"],
            "anzahl": 1000, "stufen": STUFEN[sprache], "tausend": "," if sprache == "en" else "."}


def bauen(seed, sprache, anzahl, melodie, art="kranz", duell=None, nur_diese=False):
    if art == "schnitte":                                          # duell nennt hier das Ding
        return _schnitte(seed, sprache, melodie, duell or ding(seed, nur_diese), nur_diese)
    st = STUECK[melodie][sprache]
    runde = seed - 1 if nur_diese else (seed - 1) // 5         # jeden Tag ein anderer Spruch je Art, bei nur einer Art jedes Video
    tags = TAGS[sprache][:-1] + ([EXTRA[art][sprache]] if art in EXTRA else []) + ["shorts"]
    if art == "duell":
        links, rechts, titel = DUELL[duell][sprache]
        if nur_diese and runde // len(DUELL) % 5:
            def k(x):
                x = x.lower() if sprache == "en" else x.title()
                return IM_TITEL.get(x, x)
            titel = DUELL_WEITER[sprache][runde // len(DUELL) % 5 - 1].format(l=k(links), r=k(rechts))
            titel = titel[0].upper() + titel[1:]
        return {"haken": DUELL_HAKEN[sprache][runde % 3], "titel": titel, "beschreibung": TEXT_DUELL[sprache].format(stueck=st), "tags": tags,
                "anzahl": anzahl, "namen": (links, rechts), "sieg": SIEG[sprache]}
    alle = SPRUECHE[art][sprache] + (WEITER[sprache] if nur_diese else [])
    haken, titel = (x.format(stueck=st, anzahl=anzahl) for x in alle[runde % len(alle)])
    return {"haken": haken, "titel": titel, "tags": tags, "anzahl": anzahl,
            "beschreibung": TEXT[sprache].format(stueck=st, was=WAS[sprache][art == "sicheln"])}
