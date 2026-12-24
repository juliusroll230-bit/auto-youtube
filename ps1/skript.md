# Schiefstadt: so ist ein Skript gebaut

Deutsch, 105 bis 150 Wörter, 17 bis 20 Szenen, ca. 32 bis 45 Sekunden. Eine Szene = ein kurzer Satz = ein Bild. Alles ausgedacht, freundlich, für alle Alter.
Datei `ps1/skripte/schief-NNNN-kurzer-name.json` (nächste freie Nummer, vorher alle Titel im Ordner lesen). Vorbilder: `0002` bis `0010`.

**Aufbau**
1. „In dieser Stadt …“: eine unmögliche Regel, höchstens 12 Wörter. Man muss sie sofort **sehen** können (alles fällt nach oben, jeder trägt sein Haus). Im ersten Bild passiert schon etwas.
2. Zwei bis drei Szenen Alltag mit der Regel (Bild-Witze).
3. „Ich? Ich …“: die Hauptfigur `ich` (immer gelbe Jacke, gestreifte Mütze) und etwas Kleines, das ihr wichtig ist.
4. Bei ca. 30 %: „Bis …“ das Problem. Es wird schlimmer, gern laut gezählt („Eins. Zwei. Vierzig.“).
5. Eine andere Figur sagt einen Satz selbst (`"sagt"`).
6. Bei 65 bis 75 %: „Da wurde mir klar: …“ mit `"wendung": true`. Die Regel wird anders benutzt, nie mit Gewalt, niemand wird ausgelacht.
7. „Heute …“: das neue Leben. Letzter Satz: die Regel mit genau einer Änderung, **ohne Schlusspunkt**, damit das Video in den Anfang läuft.

Nicht: Horror, Tod, Waffen, echte Personen, Marken, fremde Figuren, Spielnamen („Roblox“, „Minecraft“, „PlayStation“). Keine Regel, die es im Ordner oder in `seed/` schon gibt.
Wörter mit mehr als 12 Buchstaben meiden (der Untertitel wird sonst winzig). Kein Gedankenstrich.

**Felder:** `datei` (wie die Datei), `titel` (höchstens 60 Zeichen, 1 Emoji am Ende), `titel_b` (Pflicht: zweiter Titel zum selben Inhalt, aber anders gebaut, z. B. einmal „Hier …“, einmal „Was wäre, wenn …?“; die Zentrale nimmt den, der gerade besser läuft; beide müssen halten, was das Video zeigt), `anfang_b` (Pflicht: zweiter Anfang für dasselbe Video, `{"satz": "…"}`; `satz` ersetzt nur den Text der ersten Szene, höchstens 14 Wörter, **andere Art** als der erste: einmal „In dieser Stadt …“, einmal eine Frage oder ein Satz an dich (du); die Bilder und der zweite Satz bleiben, beide Anfänge müssen dazu passen; die Zentrale baut den, bei dem die Leute länger dranbleiben), `beschreibung` (eine Frage an die Zuschauer, dann „Eine ausgedachte Geschichte aus Schiefstadt. Die Stimme ist synthetisch.“), `tags` (8 bis 12), `sprache` „de“,
`frage` (eine Zeile, höchstens 80 Zeichen, wird der erste Kommentar), `musik` (light, warm, tension), `farben` (warm, mint, beere, sand, himmel), `figuren`, `szenen`, dazu bei Varianten `variante_von`.
`leute` {tut, traegt, gefuehl, bewegt}: was die Passanten im Hintergrund im ganzen Video tun (z. B. alle tragen etwas).

**figuren** (1 bis 7, die Hauptfigur heißt `ich`): `jacke`, `hose`, `schuhe`, `haut`, `haarfarbe`, `muster`, `hutfarbe` (Farben), `haare`, `hut`, `brille`, `bart`, `rock`, `dick` (true), `groesse` (kind, klein, mittel, gross), `stimme` (0.75 tief bis 1.35 hoch), `traegt`. Sieht jemand später anders aus: zweite Figur anlegen und in der Szene `"als": "ich_alt"`.

**szenen:** `text` (1 bis 18 Wörter, 5 bis 9 `*Schlüsselwörter*` im ganzen Skript), `ort`, `licht` (tag, morgen, abend, nacht, regen), `kamera` (nah, halb, ganz, weit, oben, unten, schraeg), `kamera2` (zweite Einstellung bei Szenen über 2,3 s), `sagt`, `fokus` (wen oder was die Kamera meint), `wendung`, `uhr` (0 bis 12, Uhr am Turm), `leute` (Passanten im Hintergrund, 0 = keine), `effekt`, `klang`, `figuren`, `dinge`, `menge`, `faden`.
- Orte: strasse, platz, park, wiese, strand, dach, wolken (draußen), zimmer, kueche, schule, laden, amt (drinnen). Mindestens 3 verschiedene.
- `figuren`: `wer`, `tut`, `gefuehl`, `wo` (links, mitte, rechts, ganzlinks, ganzrechts oder [x, y, hoch]), `blick` (vorne, links, rechts, hinten oder Grad), `traegt` („haus“ oder {was, wo: ruecken|kopf|arm|hand, mass, farbe}), `bewegt`, `mass`, `spaeter` (Sekunden).
- `dinge`: `was`, `wo` [x, y, z] oder „hand:oma“, `mass`, `dreh`, `farbe`, `bewegt`, `spaeter`, `name`, `gesicht` (true: das Ding hat ein Gesicht und kann sprechen, dann `sagt` = sein Name), `bunt` (bleibt bei `effekt` „grau“ farbig), `text` (schild, gewicht). Fehlt etwas: eigene `teile` [{form: kiste|kugel|zylinder|kegel|ring|text, pos, mass, farbe}].
- `menge`: {n (bis 18), was („leute“ oder Dinge), form (strasse, reihe, kreis, haufen, himmel), tut, traegt, bewegt} für Bilder mit vielen Leuten oder Dingen. Damit sieht man die Regel am besten.
- `faden`: [["ich", "oma"]] spannt eine Schnur zwischen zwei Namen im Bild.
- `effekt`: grau, kopfueber, blitz, wackeln, traum, staub, konfetti, regen, schnee. `klang`: glocke, klingel, bellen, dumpf, klopf, wind, pfiff_hoch, pfiff_runter, blop, puff, niesen, muenze, donner, tuer, vogel, trommel, zauber, knarz.
- Maße: x rechts (sichtbar ca. -2 bis 2), y nach hinten, z oben, eine Figur ist 1.8 hoch.
- Alle erlaubten Wörter für `tut`, `gefuehl`, `was` und so weiter nennt `check`, wenn eins nicht stimmt (Liste in `ps1/pruefen.py`).
- Katze mit blauem Eimer (unser Markenzeichen): versteckt die App selbst in einer Szene, nie ins Skript schreiben. Passt sie gar nicht: `"katze": false`.

**Bilder:** Man soll jeden Satz auch ohne Ton verstehen. Nie zweimal dasselbe Bild hintereinander. Kamera wechseln: nah für Gefühle, weit und oben für die Regel, unten für Riesiges.

**Varianten eines Gewinners** (steht in `docs/pc.json` unter `gewinner`, ab 10.000 Aufrufen): `"variante_von": "<familie>"`. Gleich bleibt, was gezogen hat: die Art der Regel, der Aufbau, das Tempo. Neu sind Regel, Orte, Figuren, Problem, Wendung und Titel. Nie dieselbe Geschichte mit anderen Namen. Solange ein Gewinner da ist, sind alle neuen Skripte des Kanals Varianten.

**Prüfen:** `python3 -m ps1.film check ps1/skripte/schief-NNNN-….json` (ok, möglichst ohne Hinweise), dann `python3 -m ps1.film blatt skript.json bild.png` und den Bogen ansehen: Passt jedes Bild zum Satz, ist niemand abgeschnitten?
