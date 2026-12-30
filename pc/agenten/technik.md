# Machine Marrow: so ist ein Skript gebaut

**Zuerst `pc/agenten/anfang-regeln.md` lesen.**

Englisch, eine Maschine von innen, 8 bis 12 Szenen, 100 bis 140 Wörter, ca. 40 bis 48 Sekunden. Das Modell kommt ganz aus dem Skript (`pc/technik/baukasten.py`), neuer Code ist nicht nötig.
Vorbilder: `technik-0001-washing-machine` (Trommel, Wasser, Wäsche), `technik-0002-engine` (Kurbelwelle, Kolben, Nocken, Feuer), `technik-0003-dishwasher` (Klappe, Pumpe, Sprüharme).

**Themen:** große Maschinen, die jeder zu Hause oder auf der Straße kennt (Kühlschrank, Fahrstuhl, Rolltreppe, Getriebe, Klimaanlage, Toaster, Mikrowelle, Aufzugsbremse, Zugbremse, Bagger). Kleine Dinge wie Schlösser und Toiletten laufen bei anderen schwach.
Keine Waffen, keine Anleitung zum Nachbauen oder Umgehen, keine Marken.

**Aufbau:** Satz 1 = etwas Verrücktes, das man sofort sieht (Beton in der Waschmaschine, 25 Explosionen pro Sekunde). Dann ein Teil nach dem anderen, immer erst zeigen, dann erklären. Bei ca. 55 % die Wendung (`"wendung": true`, dort kommt ein Schlag im Ton).
Der letzte Satz bleibt offen und läuft in den ersten zurück. Kurze Sätze, höchstens 18 Wörter, 2 bis 14 `*Schlüsselwörter*`. Titel: „What happens …“ läuft 2,5-mal so gut wie der Schnitt, „Why …“ schwach.

**Erste Sekunde:** in Szene 1 bewegt sich sofort etwas Großes (`tut` mit `ab` höchstens 0.2, z. B. die Vorderseite fliegt weg), sonst lehnt die Prüfung das Skript ab. Geräusche (Wasser, Brummen, Rumpeln, Klacken) kommen von selbst aus `tut` und `stroeme`.

**Kopf:** `datei` (technik-NNNN-name), `titel` (höchstens 60 Zeichen, 1 Emoji am Ende), `titel_b` (Pflicht: zweiter Titel zum selben Inhalt, aber anders gebaut, z. B. einmal „What happens if …“, einmal eine Aussage oder „How …“; die Zentrale nimmt den, der gerade besser läuft; beide müssen halten, was das Video zeigt), `anfang_b` (Pflicht: zweiter Anfang für dasselbe Video, `{"haken": "…", "satz": "…"}`; `satz` ersetzt nur den ersten gesprochenen Satz, höchstens 14 Wörter, **andere Art** als der erste: Frage, Zahl, spricht dich an (you) oder Aussage; die Bilder und der zweite Satz bleiben, beide Anfänge müssen dazu passen; `haken` 2 Wörter bis 34 Zeichen; die Zentrale baut den, bei dem die Leute länger dranbleiben), `haken` (höchstens 34 Zeichen, steht im ersten Bild), `beschreibung` (Englisch, Frage an die Zuschauer, Namen der Quellen ohne Links, „Simplified model, animated by us in Blender, voice is synthetic.“),
`tags` (8 bis 12), `quellen` (mindestens 2 Adressen, nur zum Prüfen, jede Zahl belegt), `farbwelt` (petrol, sand, himmel, beere, nacht, glut), `musik` (tension, light, warm), `kategorie` „27“, `teile`, `szenen`. `szenen` und `teile` je ein Eintrag pro Zeile.

## Raum
x = rechts, y = nach hinten, z = nach oben, die Kamera steht vorn (-y). Eine Maschine ist ca. 6 bis 8 Einheiten hoch, Mitte bei [0, 0, 0]. Vorn aufschneiden (`offen` oder `schnitt`), sonst sieht man nichts.

## teile
Jedes Teil: `id`, `form`, dazu nach Bedarf `pos` [x, y, z], `dreh` [x, y, z] in Grad, `farbe` (Name oder #rrggbb), `art` (matt, metall, lack, glas, gummi, stein, tuch, wasser, leuchtet), `achse` (x, y, z, um sie dreht das Teil, Standard y), `an` (Teil, an dem es hängt, bewegt sich dann mit),
`versteckt` (kommt erst mit „da“), `mal` ({anzahl, achse} rundum oder {anzahl, schritt} in einer Reihe), `schnitt` (wegschneiden: [{von, bis}] oder [{r, laenge, achse, pos}]), `phase` (Startwinkel).

| form | Maße |
|---|---|
| kiste | groesse [breit, tief, hoch] |
| rolle | r, laenge, r2 (Kegel) |
| rohr | r, innen, laenge, boden (Rückwand), offen [von, bis] in Grad, loecher |
| kugel, ring | r, bei ring dazu dick |
| drehteil | punkte [[Radius, Höhe], …] (Umriss, wird rundgedreht), offen |
| profil | punkte [[x, z], …] und dicke (flache Form), ausschnitte |
| zahnrad | r, zaehne, dicke, tiefe, loch |
| riemen | scheiben [[x, z, r], …], dicke, staerke |
| spirale | r, hoehe, windungen, draht (Feder, Heizdraht) |
| schlauch | punkte [[x, y, z], …], r |
| klumpen | r, nummer, flach (Feuer, Brocken) |
| wasser | r und laenge (liegt rund) oder groesse (Wanne), stand 0 bis 1, wellen |
| waesche | trommel (id), r, laenge, farben, anzahl, stueck, bogen (unter 360 = Unwucht) |
| gruppe | leer, nur zum gemeinsamen Bewegen |

**folgt** (bewegt sich von selbst mit): `{"art": "getriebe", "teil": "kurbel", "faktor": -0.5}`, `kolben` und `pleuel` (hub, pleuel), `nocken` (von, bis in Grad von 720, nach [x, y, z]), `blitz` (von, bis: das Teil blitzt kurz auf, z. B. Feuer).

## szenen
`text` (ein bis zwei kurze Sätze), `kamera` {auf: Punkt oder Teil, weit: sichtbare Breite, dreh, hoch in Grad, hart: true = Schnitt statt Fahrt}, dazu:
- `tut`: [{teil, art, …}] mit `ab` (Sekunden nach Satzbeginn) und `dauer` (oder „szene“): `dreht` (tempo in Umdrehungen pro Sekunde, 0 hält an), `kippt` (grad, immer der Zielwinkel ab Start), `faehrt` (nach [x, y, z], ab Ruhelage), `da`, `weg`, `groesse` (auf), `wackelt` (weite, tempo, bis), `glueht` (farbe, bis), `fuellt` (auf 0 bis 1). `feder: true` schwingt nach.
- `stroeme`: [{was, weg [[x, y, z], …], an, menge, dick, tempo, breit, ab, bis, mal}] mit was = wasser, luft, benzin, abgas, strom, waerme, kaelte, oel. Wasserstrahlen brauchen menge ab 14 und dick ab 0.12, sonst sieht man sie nicht.
- `schilder`: [{text (höchstens 16 Zeichen), teil, punkt (Abstand zum Teil), wo [-0.3 bis 0.3, -0.2 bis 0.65], farbe (weiss, gelb, rot, blau, gruen), ab, bis}]. Nie tiefer als -0.2, dort stehen die Untertitel. Höchstens 2 je Szene.
- `gross`: {text (höchstens 14 Zeichen), ab}, die eine große Zahl der Szene.
- `farbwelt` nur für diese Szene.

Bei echtem Tempo sieht man nichts: langsamer drehen und im Text die echte Zahl sagen.

## Prüfen
`python pc/pruefen.py skripte/technik-….json`, danach `python pc/bauen.py --probe skripte/technik-….json` und die 8 Bilder ansehen: Erkennt man die Maschine im ersten Bild? Steckt nichts ineinander? Ist das Teil, über das gesprochen wird, groß im Bild?
