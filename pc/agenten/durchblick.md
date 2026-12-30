# Durchblick: so ist ein Skript gebaut

**Zuerst `pc/agenten/anfang-regeln.md` lesen.**

Deutsch, 3D, eine verrückte Tatsache über Körper, Natur, Weltall oder Alltag, die man sofort sieht. 12 bis 15 Einstellungen, 55 bis 78 Wörter, 26 bis 33 Sekunden.
Ein Skript ist eine Datei `durchblick-NNNN-kurzer-name.json` (nächste freie Nummer). Figuren, Zeiten, Untertitel, Geräusche und Stimme macht der Baukasten in `pc/durchblick/`, neuer Code ist nicht nötig.
Vorbilder: `durchblick-0002-herz-badewannen`, `durchblick-0009-abends-kleiner` (Körper), `durchblick-0004-wolke-tonnen` (Natur), `durchblick-0010-mond-weg` (Weltall). Machart übernehmen, nie Thema und Zahlen.

**Themen:** was jeder kennt, mit einer Zahl, die man nicht glaubt. Vorher alle `titel` in `pc/durchblick/skripte/` ansehen, nichts doppelt (auch nicht: Lunge und Tennisplatz, Wasser im Körper). Keine Anleitungen zu gefährlichen Dingen,
keine Diäten, keine Heilversprechen, keine echten Personen, keine Marken.

**Fakten:** jede Zahl mit zwei unabhängigen Quellen, die man wirklich gelesen hat und die sich einig sind. Vorsicht: englisch „billion“ heißt Milliarde. Sind sie uneinig, Zahl weglassen. Schwankt sie, „rund“ oder „bis zu“ sagen. Adressen nur in `quellen`.

**Aufbau:** 1. Hook, höchstens 8 Wörter, verrückte Behauptung, im Bild passiert sofort etwas. 2. zwei bis drei Bilder, die das Verrückte zeigen. 3. Wendung mit „Aber“. 4. der Grund in einfachen Bildern (4 bis 5). 5. Auflösung, die überrascht.
6. Der letzte Satz endet mit Doppelpunkt oder offen und läuft in den ersten zurück. Kein „Abonniere“, keine Füllsätze („Ganz schön viel“), keine Sätze über Quellen. Jeder Satz bringt etwas Neues.

**Text:** kurze Sätze, per du, höchstens 10 Wörter je Einstellung. Ein Satz darf über zwei Einstellungen gehen. Zahlen als Wort schreiben („siebzig“), die Untertitel machen daraus Ziffern. In mindestens 4 Einstellungen ein `*Schlüsselwort*` (wird gelb).

## Felder
`datei`, `sprache` „de“, `kategorie` „27“, `titel` und `titel_b` (je höchstens 60 Zeichen, zwei verschiedene Arten: Aussage und Frage), `beschreibung` (2 Sätze, dann „Am Computer animiert, die Stimme ist mit KI erzeugt.“),
`tags` (ca. 10), `frage` (für den Kommentar, in einem Satz zu beantworten), `tempo` 1.15 (bis 1.25), `musik` „light“, `anfang_b` {"satz": anderer erster Satz, andere Art}, `quellen`, `schnitte`.
Muss es einen Hinweis geben („Bitte nie direkt in die Sonne schauen.“), gehört er in die Beschreibung.

```json
{"text": "Dein Herz schlägt ohne *Pause*.", "hintergrund": "lila", "kamera": {"blick": "objekt", "bewegung": "ran"},
 "dinge": [{"name": "herz", "ort": [0, 1.0], "groesse": 1.2, "effekt": "puls"}]}
{"text": "Rund *hunderttausend* Mal am Tag!", "hintergrund": "blau", "kamera": {"blick": "oberkoerper", "bewegung": "kreis"},
 "figur": {"typ": "mann", "aktion": "staunen", "aussehen": "glas", "innen": ["herz", "lunge"]}, "zahl": {"von": 0, "bis": 100000}}
{"text": "Viren greifen dich an.", "vorlage": "kampf", "ding": "virus", "ding2": "blutzelle"}
```

- **hintergrund:** blau, rot, gruen, orange, lila, dunkel, tuerkis, gelb, koerper (rosa, ohne Boden, für Zellen und Organe), weltraum (Sterne, ohne Boden). Mindestens 4 verschiedene, bei jedem Schnitt ein anderer.
- **kamera.blick** mit Figur: ganz, oberkoerper, gesicht, bauch, beine, weit. Ohne Figur: objekt (2 m hoch), nah (1,3 m), weit (4 m). **kamera.bewegung:** ran, weg, links, rechts, kreis, hoch, runter, wackeln (Schreck, Aufprall).
- **figur** (höchstens eine, im ganzen Video dieselbe): `typ` mann, frau, kind, baby · `shirt` Farbe · `x` -0.35 bis 0.35, wenn daneben etwas steht ·
  `aktion` stehen, fragen, staunen, erschrecken, winken, jubeln, zeigen (nach rechts), denken, gehen, rennen, huepfen, tanzen, zittern, schwanken, umfallen, schlafen, schweben, traurig, bauchhalten, kopfhalten ·
  `aussehen` „glas“ oder `verwandeln` „glas“ (braucht über 1,5 Sekunden) · nur bei Glas: `innen` [gehirn, herz, lunge, magen, darm, skelett] oder `fuellen` {"bis": 60, "stoff": wasser, blut, gelb, gruen, lava, lila}.
  Die Glasfigur ist das Erkennungszeichen des Kanals: mindestens zweimal.
- **dinge** (höchstens 4): `name`, `ort` [x, Höhe], `groesse` in Metern, `farbe`, `effekt`, `start` (0 bis 1), `anzahl` (bis 40) mit `muster`, `nach` [x, Höhe], `dreh` (Grad).
  Körper: gehirn, knochen, herz, lunge, magen, darm, auge, zahn, zelle, virus, bakterie, blutzelle, dna, muskel, nerv, schaedel. Natur: tropfen, flamme, eiswuerfel, erde, mond, sonne, stern, wolke, blitz, baum, berg, vulkan, fisch, spinne.
  Alltag: wasserglas, flasche, eimer, apfel, burger, pizza, uhr, thermometer, muenze, handy, gewicht, rakete, auto, haus, bett, magnet, batterie, pille. Zeichen: kreuz, haken, pfeil (nach rechts, `dreh` 90 = runter, -90 = hoch), fragezeichen, ausrufezeichen, text (höchstens 8 Zeichen), kugel, wuerfel.
  `effekt`: still, drehen, huepfen, puls, schweben, fallen (knallt von oben rein), wachsen, schrumpfen, zittern, kreisen, wirbeln. `muster`: reihe, kreis, regen, haufen, schwarm.
  Fehlt etwas: `"name": "eigen"` mit `teile` [{"art": "kugel", "masse": 0.3, "ort": [0,0,0.2], "farbe": "rot"}, kasten [Breite, Tiefe, Höhe], zylinder [Radius, Höhe, Radius oben], stab [Radius, Radius] mit `bis`], zusammen etwa 1 m groß, vorne ist minus y.
- **zahl** steht groß oben: {"text": "3 Tage"} oder hochzählend {"von": 0, "bis": 60, "einheit": " %"}.

## Fertige Szenen (`vorlage`): mindestens 6 je Skript, nie zweimal dieselbe hintereinander, höchstens zweimal im Video
ueberschuettet (Dinge prasseln auf die Figur: ding) · aufprall (ding knallt auf die Figur, sie fällt) · riese (ding wächst riesig neben ihr) · winzig (winzige Figur vor gewaltigem ding) · verfolgung (Dinge hüpfen hinterher) ·
explosion (Teile fliegen weg) · kampf (ding gegen ding2) · vergleich (klein ding, groß ding2) · verwandlung (wird zu Glas: organ) · reise (Kamera fliegt bis zum organ) · fuellen (prozent, stoff) · umkreist (Dinge um die schwindelige Figur) ·
turm (Dinge stapeln sich) · verschmelzen (zwei ding werden ding2) · maschine (Fließband: ding, ding2 oben) · tanz (Glasfigur tanzt, gut am Ende: organ). Dazu gehen `farbe`, `farbe2`, `typ`, `shirt`, `hintergrund`, `zahl` und weitere `dinge`.
Die Vorlage muss den Satz zeigen: wird etwas mehr, ueberschuettet oder turm; geht etwas kaputt, explosion; geht es in den Körper, reise.

## Platz im Bild
- Schmal: bei `ganz` sieht man x von -0.8 bis 0.8, `objekt` -0.58 bis 0.58, `nah` -0.37 bis 0.37, `oberkoerper` -0.42 bis 0.42.
- Eine Figur ist 1,8 m hoch (Augen 1.6, Brust 1.2, Bauch 1.0), ein Kind 1,3 m. Ohne Figur liegt die Mitte bei Höhe 0.95, ein einzelnes Ding darf bei `objekt` 0.9 bis 1.2 groß sein.
- Neben einer Figur: Figur x -0.25, Ding x 0.4, Höhe 0.9 bis 1.5, Größe 0.3 bis 0.5. Nie das Gesicht verdecken. Unten stehen die Untertitel (ein Viertel über dem Rand), oben die Zahl: dort nichts Wichtiges.

**Prüfen:** `python3 pc/pruefen.py pc/durchblick/skripte/durchblick-….json`. Jedes fertige Video wartet in der Zentrale auf Julius' Freigabe, dann geht es um 10 oder 16 Uhr raus.
