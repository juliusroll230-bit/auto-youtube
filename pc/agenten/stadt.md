# „In this town“: so ist ein Skript gebaut

**Zuerst `pc/agenten/anfang-regeln.md` lesen.**

Englisch, 110 bis 170 Wörter, 18 bis 24 Szenen, ca. 35 bis 55 Sekunden. Eine Szene = ein kurzer Satz = ein Bild. Alles ausgedacht, freundlich, für alle Alter.

**Aufbau**
1. „In this town, …“: eine seltsame Regel, höchstens 12 Wörter. Die Figur tut im ersten Bild schon etwas.
2. Zwei bis drei Szenen, wie der Alltag mit der Regel aussieht (Bild-Witze).
3. „Me? I …“: die Hauptfigur (immer Figur `ich` mit blauer Jacke) und jemand oder etwas, das sie liebt.
4. Bei ca. 30 %: „Until one morning, …“ das Problem. Es wird schlimmer, gern laut gezählt („One. Two. Forty.“).
5. Eine andere Figur sagt einen Satz selbst (`"sagt"`).
6. Bei ca. 65 bis 75 %: „That's when I realized: …“ mit `"wendung": true`. Die Regel wird anders benutzt, nie mit Gewalt.
7. „Now …“: das neue Leben. Letzter Satz: die Regel mit einer Änderung, **ohne Schlusspunkt**, damit das Video in den Anfang läuft.

Nicht: Horror, Tod, Waffen, echte Personen, Marken, fremde Figuren, Spielnamen. Keine Regel, die es im Ordner schon gibt.

**Felder:** `datei` (stadt-NNNN-name), `titel` (Englisch, höchstens 60 Zeichen, 1 Emoji am Ende), `titel_b` (Pflicht: zweiter Titel zum selben Inhalt, aber anders gebaut, z. B. einmal „What happens if …“, einmal eine Aussage oder „How …“; die Zentrale nimmt den, der gerade besser läuft; beide müssen halten, was das Video zeigt), `anfang_b` (Pflicht: zweiter Anfang für dasselbe Video, `{"satz": "…"}`; `satz` ersetzt nur den Text der ersten Szene, höchstens 14 Wörter, **andere Art** als der erste: einmal „In this town …“, einmal eine Frage oder ein Satz an dich (you); die Bilder und der zweite Satz bleiben, beide Anfänge müssen dazu passen; die Zentrale baut den, bei dem die Leute länger dranbleiben), `beschreibung` (Englisch, eine Frage an die Zuschauer, am Ende „An invented story, animated by us in Blender. Voice is synthetic.“), `tags` (8 bis 12), `sprache` „en“, `musik` (light, warm, tension), `figuren`, `szenen`.

**figuren** (1 bis 6): `jacke`, `hose`, `schuhe`, `haut`, `haarfarbe` (Farben), `haare` (kurz, lang, zopf, dutt, locken, keine), `hut` (zylinder, muetze, koch, polizei, krone, stroh, keiner), `brille`, `bart` (true), `groesse` (kind, klein, gross), `stimme` (0.8 tief bis 1.3 hoch). Ändert sich eine Figur (neuer Hut), eine zweite Figur anlegen.

**szenen:** `text` (höchstens 16 Wörter, 5 bis 9 `*Schlüsselwörter*` im ganzen Skript), `ort` (strasse, park, platz, zimmer, kueche, schule, laden, amt, strand), `kamera` (nah, halb, ganz, weit, oben), `licht` (tag, abend, nacht, regen), `sagt` (Name der Figur, die spricht), `wendung`, `figuren`, `dinge`.
- In `figuren`: `wer`, `tut` (steht, geht, rennt, schleicht, winkt, zeigt, jubelt, tanzt, denkt, traegt, ruft, erschrickt, traurig, sitzt, schlaeft, faellt, klatscht, schaut, schuettelt, verbeugt, schiebt, psst), `gefuehl` (froh, neutral, traurig, schock, wuetend, schlau), `wo` (links, mitte, rechts, ganzlinks, ganzrechts oder [x, y]), `blick` (vorne, links, rechts, hinten oder Grad).
- In `dinge`: `was` (alle Namen stehen in `pc/formen.py` unter DINGE) oder eigene `teile`, `wo` [x, y, z] oder „hand“ oder „hand:oma“, `mass`, `dreh`, `bewegt` (schwebt, faehrt, huepft, steigt, faellt, dreht, wackelt), `spaeter` (Sekunden bis es auftaucht), `text` (nur beim schild, höchstens 8 Zeichen).
- Maße: x rechts, y nach hinten, z oben, eine Figur ist 1.75 hoch. Neben die Figur gehört x = 0.6 bis 1.2. Ein Tisch ist 0.78 hoch.

**Bilder:** Man soll jeden Satz auch ohne Ton verstehen. Nie zweimal dasselbe Bild hintereinander, Kamera wechseln (nah für Gefühle, ganz für Handlung, weit oder oben für Mengen), mindestens 3 Orte. Farben: siehe FARBEN in `pc/formen.py` oder #rrggbb.

**Variante eines Gewinners:** Feld `variante_von` mit dem Namen des Videos, das über 10.000 Aufrufe hat (steht in `stand.json`). Regeln dazu in `CLAUDE.md`.
