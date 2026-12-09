# Cartoon-Shorts (Strichmännchen-Baukasten)

Ein Skript in `seed/` wird zum Cartoon, wenn es `"stil": "cartoon"` hat. Stimme, Musik und Upload laufen wie bei
allen Shorts. Das Bild baut `cartoon.py` aus fertigen Szenen in `cartoon/web/scenes.js` und rendert es mit Chromium.
Figuren, Gesichter und Hilfsfunktionen stammen aus
[claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) (MIT, siehe `LICENSE-stick-figure.txt`).

Prüfen: `python cartoon.py seed/0109-geschichte-tanzwut-1518.json --check` (gibt `ok` oder die Fehler aus).
Test-Video: `python cartoon.py skript.json ausgabe/`.

## Aufbau

```json
{
  "slug": "geschichte-tanzwut-1518", "stil": "cartoon", "niche": "Geschichte",
  "colors": ["#2a1f3d", "#7a4bc4"], "accent": "#ffe14d",
  "title": "Die Stadt, die nicht aufhören konnte zu tanzen 💃",
  "description": "…\n\n#geschichte #wissen #shorts", "tags": ["geschichte", "wissen", "shorts"],
  "figur": {"farbe": "lila", "hut": "keiner"},
  "segments": [
    {"text": "Ein Satz, höchstens 14 Wörter.", "szene": {"typ": "figur", "ort": "dorf", "gefuehl": "staunen", "aktion": "jubelt"}}
  ]
}
```

- 7 bis 9 Segmente (erlaubt 6 bis 12), **ein Satz pro Segment** (jedes Segment ist eine Einstellung mit Wisch-Übergang), zusammen 60 bis 85 Wörter (höchstens 95). Kurz und schnell: der erste Satz wirft die Zuschauer mitten ins Geschehen, keine Einleitung.
- `figur` oben ist die Hauptfigur des ganzen Videos; eine Szene kann mit eigenem `figur` eine andere zeigen.
- Zahlen im Text als Wörter ("fünfzehnhundertachtzehn"), die Untertitel zeigen Ziffern.

## Szenen (`szene`)

| typ | zeigt | Felder |
|---|---|---|
| `figur` | Hauptfigur an einem Ort | `ort`, `gefuehl`, `aktion`, optional `objekt` (Emoji schwebt daneben), `text` (Schild oben) |
| `zwei` | zwei Figuren, die zweite reagiert | `ort`, `gefuehl`, `aktion`, `zweite: {farbe, hut, gefuehl, aktion}`, optional `text` |
| `gruppe` | Menschenmenge (3 bis 7) | `ort`, `anzahl`, `gefuehl`, `aktion`, optional `text` |
| `objekt` | großes Emoji mit Strahlen | `objekt`, optional `ort` (abgedunkelt), `text` |
| `zahl` | großer Zähler | `zahl` (Zahl), `einheit`, optional `objekt`, `farbcode` (#rrggbb) |
| `jahr` | Notizzettel mit Jahreszahl | `jahr`, optional `text`, `objekt`, `stempel` (z. B. "wahr", "geheim") |
| `liste` | Checkliste auf Papier | `text` (Überschrift), `punkte` (2 bis 4) |
| `vergleich` | rot gegen blau | `links: {objekt, text}`, `rechts: {objekt, text}` |
| `horror` | dunkler Raum, Taschenlampe, leuchtende Augen | `ort` (keller, nacht, haus, kinderzimmer …), `gefuehl`, `aktion`, optional `objekt`, `text`, `augen` (#farbe) |
| `monster` | Hauptfigur und ein Monster, das näher kommt | `monster` (zombie, geist, schatten oder ein Emoji), `anzahl` (Zombies 1 bis 4), `ort`, `gefuehl`, `aktion` (zittert, rennt …), optional `text` |
| `titel` | Titelkarte einer Serie | `serie`, `teil`, `ort`, optional Figur mit `name` |
| `akte` | Ermittler-Wand mit roten Fäden und Lupe | `text` (Mitte), `punkte` (2 bis 4, Emoji oder kurzer Text) |
| `raetsel` | leuchtendes Fragezeichen, Lichtkegel, Nebel | `objekt`, optional `ort`, `text` |
| `karte` | alte Karte, Route bis zum X, Kompass | optional `objekt` (am X), `text` |

Zusätzlich für jede Szene: `wetter` (regen, nebel, blitz, schnee) und bei figur/zwei/gruppe/horror ein `monster` im Hintergrund.
Figuren können `name` (Namensschild) und `art` ("zombie", "blass") haben.

**Stimmung und Stimme:** Oben im Skript `"stimmung"`: `gruselig` (Horror), `mysterioes` (Rätsel, Mystery),
`neugierig` (lockere Erklärung) oder `warm` (ruhig erzählte Geschichte, Spieluhr-Musik, Stimmen `freundlich`,
`erzaehlerin`, `erzaehler`; Nische `Erzählung`, Vorbild `seed/0208`). Gruselig und mysteriös bekommen unheimliche Musik (Brummen, Herzschlag, Spieluhr),
dunkleres Bild mit Nebel. Fehlt das Feld, ist Horror gruselig und alles andere mysteriös. Die Stimme (`froehlich`, `klar`,
`erzaehler`, `unheimlich`, `freundlich`, `erzaehlerin`) wählt die Zentrale passend zur Stimmung und lernt, welche am besten ankommt;
mit `"stimme"` im Skript ist sie fest.

**Serien:** Oben im Skript `"serie": "Station 13"` und `"teil": 1`, die Hauptfigur mit festem Namen und fester Farbe in `figur`. Erste Szene ist schon Action, die `titel`-Szene kommt als zweite, letzte Szene endet mit offener Frage ("Teil 2 kommt bald"). Vorbild: `seed/0110-horror-station-13-teil-1.json`.
Eine Serie hat höchstens 3 Teile (Stand 10.11.: Teil 1 und 2 liefen gut, ab Teil 3 kaum noch Aufrufe). Jeder Teil muss auch allein verständlich sein: Satz 1 zeigt die Lage, der Titel ist eine eigene Rätselfrage.

- `ort`: strand, meer, stadt, wald, feld, nacht, haus, kinderzimmer, keller, schule (mit `tafel`: Text an der Tafel), buero, labor, weltall, wueste, burg, dorf, farbe, friedhof, spukhaus, krankenhaus, strasse (nachts), dunkelwald
- `gefuehl`: freude, angst, staunen, wut, traurig, denken, cool, neutral, k_o
- `aktion`: steht, zeigt, winkt, jubelt, rennt, zittert, denkt, faellt, schockiert, haende, schlurft, versteckt
- `farbe`: rot, blau, gelb, gruen, lila, navy · `hut`: keiner, bandana, matrose, kapitaen, krone, zylinder, helm, muetze, hexe, ritter
- `text` und `tafel` höchstens 22 Zeichen.

## Blockwelt (3D-Blockfiguren, `"welt": "block"`)

Mit `"welt": "block"` oben im Skript spielen `figur`, `zwei`, `gruppe`, `horror`, `monster`, `objekt` und `raetsel`
in einer 3D-Spielwelt aus Klötzen (`block3d.js`, three.js): eigene Blockfiguren mit Würfelkopf (Farbe aus `figur.farbe`,
Gesicht nach `gefuehl`), Nacht, Taschenlampe, Nebel, flackernde Lampe. Monster: `schatten` (groß, schwarz, rote Augen),
`zombie` (bis 4), `geist`. Alle anderen Szenentypen bleiben 2D. Keine Marken, Logos oder Figuren anderer Spiele.
Zusatzfelder je Szene: `chat` (Spiel-Chat oben links, „Name: Nachricht“, höchstens 40 Zeichen, tippt sich Buchstabe
für Buchstabe), `kamera` (`vorne`, `nah`, `weit`, `schulter` = über die Schulter auf die Gefahr), `tuer` (true: Tür
geht langsam auf). Gut wirkende Orte: strasse, haus, keller, kinderzimmer, krankenhaus, dunkelwald, friedhof, spukhaus.
Rendern dauert etwa 6 bis 7 Minuten für 22 Sekunden (WebGL mit SwiftShader). Vorbilder: `seed/0199` bis `0201`.
Auch Erklärvideos gehen in der Blockwelt (helle Orte wie `feld`, `haus`, `buero`, `stadt`, `schule`, `labor`,
`"stimmung": "neugierig"`); Vorbild `seed/0205`. Der Lernmodus vergleicht „Look 2D/3D“ (`learn.world`) und
„Look je Video-Typ“ (`learn.world_by_type`, z. B. „Horror · 3D“ gegen „Horror · 2D“).

## Lange Videos (Querformat, 7 bis 12 Minuten)

Mit `"laenge": "lang"` oben im Skript wird aus dem Cartoon ein langes Erklärvideo statt eines Shorts. Vorbild:
`seed/0112-erklaert-kuehlschrank-lang.json`.

- 40 bis 140 Segmente, zusammen 1200 bis 2600 Wörter (ca. 3,7 Wörter pro Sekunde: 1300 Wörter ≈ 6 Minuten, 1800 Wörter ≈ 8 Minuten; für Mid-Roll-Werbung über 8 Minuten zielen). Ein Satz pro Segment, darf bis etwa 25 Wörter haben.
- Bild: echtes Querformat 1920x1080 (16:9). Dieselben Szenen, `lib.js` zeigt im Querformat (`PLAN.wide`) einen Ausschnitt des Hochformat-Entwurfsraums (Faktor 0,85), die Hintergründe reichen weit über den Rand. Neue Szenen: Hintergründe breit zeichnen (x von -740 bis 1820) und Vollflächen-Effekte mit `fillRect(-1500, -1500, 4080, 4500)`, Transform mit `base(ctx)` statt `setTransform(1, 0, 0, 1, 0, 0)`. Rendern dauert etwa so lang wie das Video. Stimme etwas langsamer als bei Shorts.
- Eigene Warteschlange und eigener Sendeplan: `long_per_week` im Publisher (Standard 4 = Mo, Mi, Fr, Sa um 19 Uhr). Titel ohne `#shorts`. Kein Einfluss auf den Lernmodus der Shorts.
- Aufbau: Hook in Satz 1, Frage stellen, in Kapiteln erklären, alle paar Sätze ein neuer Fakt oder eine neue Wendung, am Ende Frage an die Zuschauer.
- Thumbnail: `"thumb_text": ["THEMA | Neugier-Zeile", "Satz für B"]` (je höchstens 4 Wörter), siehe `thumbnail.py` und CLAUDE.md. Die App baut zwei Varianten und setzt eine beim Upload.

## Firmen-Spiel: vier Firmen (`firma.py`, Szene `firma`)

„Für jeden Abonnenten stelle ich einen Mitarbeiter in meiner Firma ein.“ Einmal am Tag zusätzlich zu den normalen
Shorts (ab `firma_hour`, Standard 20 Uhr, `null` = aus; Stand in state `firma_slots`) baut die Zentrale die Folge selbst, die tägliche Aufgabe muss dafür nichts schreiben:

- Vier ganz verschiedene Firmen wechseln sich jeden Abend ab (`firma.THEME_ORDER`): Autofirma „Abo Motors“,
  Burgerladen „Abo Burger“, Raketenfirma „Abo Space“, Spielestudio „Abo Games“. Jede hat eigene Ausbaustufen, Jobs,
  Ereignisse und einen eigenen Spielstand (`firma.json` → `themen`); das Team (Namen) gilt für alle. Der Slug
  `firma-<thema>-tag-N` zeigt später, welche Firma die meisten Aufrufe holt.
- Mitarbeiter = echte Abozahl (`channel.json`), 100 € Spielgeld pro Mitarbeiter und Tag, Spielstand in `firma.json`
  (wird erst nach dem Upload weitergezählt).
- Namen über den Köpfen: Abonnenten mit öffentlichen Abos (`yt.public_subscribers`) und Kommentare mit Wunschjob
  („Ich will Testfahrer sein“, `yt.recent_comments`). Nur Jobs aus der Jobliste der Firma (`THEMES[...]["jobs"]`), Namen ohne Zahlen und Schimpfwörter.
- Ausbaustufen ab 0, 10, 40, 200 und 1000 Abos (Level 0 bis 4).
- Jede Folge ein Ereignis aus der Liste der Firma (Auto verkauft, Fritteuse qualmt, Bug lässt alle fliegen …).

Szene `firma` ist ein 3D-Diorama (three.js r149 in `cartoon/web/vendor`, MIT; `firma3d.js`), Chromium rendert WebGL
mit SwiftShader (ca. 8 Minuten für 30 Sekunden). Ohne WebGL zeichnet `firma.js` die 2D-Fabrik.
Felder: `thema`, `level`, `stufe_label`, `icon`, `mitarbeiter`, `neu`, `geld`, `geld_neu`, `pro_tag`, `stufe`, `name`, `namen` (neueste zuerst), `text`, `chef`.
Test: `python firma.py 41 ausgabe/ '{}' burger` (Beispielvideo) und `python tests/firma_test.py`.

## Flache Welt (Flat-Vektor-Wissen, `"welt": "flach"`, seit 09.12.2026)

Für Quiet Corner „Wissen“ (`wissen/`, `wissen.py`). Alle Szenen zeichnet `flach.js` im eigenen Flat-Look (Farbverläufe,
leuchtende Planeten mit Nachtseite, Bohnen-Figur, Farb-Schilder). Eigene Typen: `planet`, `koerper`, `teilchen`, `welle`, `skala`;
dazu die üblichen (`zahl`, `jahr`, `liste`, `vergleich`, `karte`, `raetsel`, `objekt`, `figur`, `zwei`, `gruppe`). Felder siehe CLAUDE.md.
Rendert schnell (ca. 1,5 Minuten für 40 s). Test: `tests/wissen_test.py`.
