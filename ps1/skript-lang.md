# Lange Videos im PS1-Look: so ist ein Skript gebaut

Querformat, **1350 bis 1600 Wörter, 125 bis 160 Szenen, 8 bis 10 Minuten** (ab 8 Minuten erlaubt YouTube Werbung in der Mitte). Eine Szene = ein bis zwei kurze Sätze = ein Bild. Wahre Geschichten.
Datei `ps1/lang/<kanal>-NNNN-kurzer-name.json`. Vorbilder: `reich-0001-adidas-gegen-puma` und `rich-0001-adidas-vs-puma`. Figuren, Orte, Dinge und Kamera wie in `ps1/skript.md`, hier steht nur, was anders ist.

**Kanäle**
- `reich` („Klotz und Kohle“, deutsch, Samstag 17 Uhr) und `rich` („Blocky Billions“, englisch, Sonntag 20 Uhr): wie bekannte Marken und die Menschen dahinter reich wurden. **Nur Marken, die jedes Kind kennt.** Das englische Video ist dasselbe Thema mit denselben Szenen,
  aber neu erzählt in natürlichem Englisch: Text je Szene, Titel, Beschreibung, Kapitel, Schilder und Zahlen.
- `kindheit` („Kindheit ungekürzt“, deutsch, jeden zweiten Sonntag 17 Uhr): „Du kennst die Serie. Das echte Buch ist ganz anders.“ Nur Bücher, deren Urheberrecht abgelaufen ist (Autor über 70 Jahre tot), eigene Figuren, nie Aussehen, Namen, Lieder oder Bilder aus einer Serie. Für Jugendliche und Erwachsene, nicht „für Kinder“.
  Vorbild `kindheit-0001-pinocchio`. Nächste Bücher, je eins alle zwei Wochen: Heidi, In 80 Tagen um die Welt, Biene Maja, Nils Holgersson, Peter Pan, Das Dschungelbuch, Alice im Wunderland. Das Buch im Original oder in einer freien Fassung wirklich lesen, alles mit eigenen Worten.

**Jedes Video braucht eine eigene Geschichte.** YouTube zahlt nichts für Massenware: nie denselben Aufbau mit anderen Namen. Vorher alle Titel und die Kapitel in `ps1/lang/` lesen und eine andere Frage, eine andere Reihenfolge und ein anderes Ende wählen.

**Fakten (Pflicht)**
1. Zuerst suchen, dann schreiben. Jede Zahl, jedes Jahr, jeder Name und jede Behauptung steht in **zwei unabhängigen Quellen**, die du wirklich gelesen hast. Sonst weglassen.
2. Gerüchte klar als Gerücht erzählen („Manche sagen …“, „Es soll …“). Streiten die Quellen, nimm es nicht oder sage, dass es keiner genau weiß.
3. Menschen, die noch leben: nur nüchterne, gut belegte Tatsachen. Keine Vorwürfe. Nationalsozialismus, Krieg und Tod: ehrlich, kurz, ohne Witz und ohne Zeichen oder Uniformen im Bild.
4. `quellen`: mindestens 4, als Liste „Name: Titel https://…“. Im Video und in der Beschreibung stehen nur die Namen, nie die Adressen.
5. Keine Logos, keine Werbemusik, keine Fotos. Der Name der Marke darf als Wort auf einem Schild stehen.

**Aufbau**
1. **Vorspann, 6 bis 8 Szenen:** das verrückteste Bild zuerst (eine Stadt, in der alle auf Schuhe schauen), die Lage in zwei Sätzen, dann die Frage, die erst am Ende beantwortet wird. Keine Begrüßung.
2. **6 bis 10 Kapitel** (`"kapitel"` an der ersten Szene, höchstens 32 Zeichen, nie die Auflösung verraten), jedes mindestens 6 Szenen lang. Jedes Kapitel hat ein eigenes kleines Problem und endet mit einem Satz, der neugierig macht.
3. Alle 60 bis 90 Sekunden eine Überraschung. Der stärkste Moment kommt bei ca. zwei Dritteln.
4. Der Schluss beantwortet die Frage vom Anfang und hat ein ruhiges Bild. Kein „Abonniert“, kein „im nächsten Video“.

**Sprache:** wie einem Freund erzählt. Sätze mit 5 bis 12 Wörtern, höchstens 20 je Szene (26 ist die Grenze). Jahre als Zahl, kleine Zahlen als Wort. Ein bis zwei `*Wörter*` je drei Szenen. Wörter mit mehr als 14 Buchstaben meiden. Kein Gedankenstrich.
5 bis 12 Sätze sagt eine Figur selbst (`"sagt": "adi"`, höchstens 12 Wörter). Erfundene Sätze nur, wo klar ist, dass die Szene nachgespielt ist.

**Zusätzliche Felder oben:** `laenge` „lang“, `sprache`, `quellen`, `thumb`, bis zu 45 `figuren` (dieselbe Person als Kind und als Erwachsene sind zwei Figuren). Die Hauptfiguren behalten im ganzen Video dieselbe Farbe.
`beschreibung`: 2 bis 3 Sätze und „Die Szenen sind nachgespielt, die Fakten sind belegt. Die Stimme ist synthetisch.“ Kapitel mit Zeiten und die Namen der Quellen hängt der Server selbst an.
`thumb`: {`text`: „ZWEI BRÜDER|EIN KRIEG“ (zwei Zeilen, je höchstens 12 Zeichen, nicht der Titel), `wo`: oben oder unten, `zeit`, `szene`: ein eigenes Bild mit zwei großen Gesichtern}. Ansehen: `python3 -m ps1.film thumb skript.json bild.jpg`.

**Zusätzliche Felder je Szene**
- `karte`: {`von`, `nach` oder `blick`: welt, europa, deutschland, amerika, asien, afrika oder [Länge, Breite, Bildbreite in Grad], `laender`: {"Germany": "gelb"} (englische Namen), `orte`: [{name, pos: [Länge, Breite], ab, farbe, ding}], `wege`: [{von, nach, ding, ab}]}.
  Mindestens 3 Karten je Video, immer wenn die Geschichte den Ort wechselt. Vorsicht: Die Karte zeigt heutige Grenzen.
- `balken`: 2 bis 5 mal {name, wert, text, farbe, ding}, um Größen zu vergleichen. `zahl` (höchstens 12 Zeichen) mit `zahl_text` und `zahl_wo` für ein Jahr oder eine wichtige Zahl.
- `schild` an Figur oder Ding: Namensschild, beim ersten Auftritt jeder wichtigen Person. `tafel`: Spielstand im Stadion. `pause`: Sekunden Stille danach (0.3 bis 1). `musik` am ersten Bild eines Kapitels: light, warm, tension.
- Zusätzliche Orte: stadion, laufbahn, fluss, friedhof, bahnhof, werkstatt, fabrik, buero, kabine, zelle, bunker, wohnzimmer, buehne, meer (wer schwimmt: `"hoch": -0.6`, ein Boot steht auf dem Wasser), haibauch (im Bauch eines Riesenfischs). Mindestens 8 verschiedene Orte je Video.
- Märchenfiguren: `"holz": true` macht eine Holzpuppe (`haut` ist dann die Holzfarbe), `"nase": 1` bis 12 die Länge ihrer Nase, `"hut": "teig"` eine Mütze aus Teig, `"ohren": "spitz"` Fuchs- oder Katzenohren in der Hautfarbe. In einer Szene an der Figur: `"nase": [1, 6]` lässt die Nase wachsen, `"ohren": "esel"` gibt Eselsohren, mit `"waechst": true` wachsen sie.
- Dazu diese Dinge: helm, holzscheit, esel, grille, hai (riesig), trommel, eiche (großer Laubbaum), kraehe, eule, kutsche (offener Wagen, Pferd oder Esel davor stellen), feuerbild (gemalter Kamin), loch (Erdloch mit Erdhaufen), reifen (Zirkus).

**Bilder:** Jeder Satz bekommt genau sein Bild. Wer „Bäcker“ hört, sieht einen Bäcker. Nie zwei gleiche Bilder hintereinander. Bei zwei Figuren `kamera` „ganz“, sonst sind Köpfe abgeschnitten.

**Katze mit blauem Eimer** (unser Markenzeichen): versteckt die App selbst, etwa alle 25 Szenen einmal, nie in ernsten Szenen. Passt sie gar nicht: `"katze": false`.

**Shorts aus der Geschichte (Pflicht, genau 6 je langes Video, jeder aus einem anderen Teil der Geschichte):** Feld `shorts`, eine Liste. Der Server baut sie selbst im Hochformat und postet sie auf demselben Kanal, sobald das lange Video online ist.
Je Short: `datei` („reichkurz-0005-kurzer-name“, bei `rich` „richkurz-…“, bei `kindheit` „kindheitkurz-…“, Nummern laufen über alle Geschichten weiter), `titel`, `beschreibung`, `tags`, `frage`, `musik` und `szenen` (12 bis 17, 40 bis 58 Sekunden).
`szenen` mischt Nummern aus der Geschichte (die erste Szene ist 0), `{"szene": 116, "text": "…"}` (dasselbe Bild, anderer Satz) und ganz eigene Szenen. Nimm möglichst viele Sätze unverändert: Die sind schon gesprochen und kosten nichts mehr.
Jeder Short ist eine eigene kleine Geschichte, die man ohne das lange Video versteht: erster Satz = das seltsamste Bild (höchstens 14 Wörter), dann wer und wo, dann das Problem, die Auflösung kurz vor Schluss. Der letzte Satz endet mit Doppelpunkt und läuft in den ersten zurück.
Ansehen: `python3 -m ps1.film blatt <datei>.json bild.png reichkurz-0001-peles-schuhe`.

**Prüfen:** `python3 -m ps1.film check ps1/lang/<datei>.json` (ok und ohne Hinweise), dann `python3 -m ps1.film blatt <datei>.json bild.png`, jedes Bild ansehen und gegen den Satz halten.
**Varianten:** Hat ein langes Video 10.000 Aufrufe, sind die nächsten Skripte Varianten davon (`"variante_von"`): gleiche Art Geschichte (z. B. zwei Familien im Streit), neue Marke, neuer Aufbau.
**Vorrat:** je Kanal 2 bis 4 fertige Skripte, höchstens ein neues Thema pro Woche. Lieber eine Woche später als ein falscher Fakt.
