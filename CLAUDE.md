# Hinweise für Claude-Sitzungen in diesem Repo

## Regeln gegen Wegwischen: jedes neue Short-Skript (seit 30.12.2026, Julius' Wunsch, gilt vor allen älteren Abschnitten)

Die meisten Shorts bleiben bei rund 1.000 Aufrufen. Julius: diese Regeln fest einbauen. Lange Videos sind ausgenommen.

1. Satz 1 ist der stärkste Moment und weckt sofort eine Erwartung. Keine Begrüßung, kein Intro, kein Logo.
2. Satz 2: Die Erwartung tritt nicht ein.
3. Die Auflösung („warum?“) kommt erst ganz am Schluss.
4. Jeder Satz ist kurz und bringt etwas Neues. Kein Füllsatz.
5. Alle 2 bis 3 Sekunden ein neues Bild. Jeder Satz hat seine eigene Bildbeschreibung (Szene, Kamera oder Aktion).
6. Ende direkt nach der Auflösung. Kein „Danke“, kein „Abonniert“ (die App hängt auch keinen Abo-Aufruf mehr an, `learn.ABO_AN`).
7. Der letzte Satz führt wenn möglich zurück zum ersten (Endlosschleife).
8. Große Untertitel ab der ersten Sekunde.
9. Erfundenes nie als echtes Erlebnis ausgeben.

Länge 20 bis 35 Sekunden, Sprache des Kanals. Wo ein Format das nicht hergibt (Größenvergleiche), gelten 1, 4, 5, 8 und 9.
Ehrlich: Das garantiert keine Aufrufe. Nach etwa 10 Videos „Angesehen vs. weggewischt“ und die Zuschauerbindung aus YouTube Studio vergleichen (Julius schickt die Screenshots).

## Kunden-Service: Videos für andere schneiden und posten (seit 25.12.2026, Julius' Wunsch)

Julius 25.12.: Kunden laden Videos ganz einfach hoch, die App schneidet daraus Kurzvideos, er gibt frei, dann geht alles von selbst online. „Wirklich eine klare Unterteilung“, „das muss perfekt sein“, „die sollen keinen Zugriff auf die Zentrale haben“.

- **Getrennt von allem anderen:** eigener Speicher (`kunden.json`, Ordner `kunden/`), eigene Welt in der Zentrale (Umschalter „Meine Kanäle / Kunden“, `#kunden/<id>/<reiter>`, alles mit `kw`/`KW` in `web/index.html`).
  Kunden-Clips nie in `state.json`, `clips`, Lernmodus oder auf Julius' Kanäle. Im Dashboard steht nur die Zahl `kunden_offen`, in Push-Nachrichten nie ein Kundenname.
- **Hochladen** (`docs/hochladen.html`, `briefkasten.py`): Der Kunde öffnet seinen Link auf GitHub Pages, die Datei geht direkt aus dem Browser in Julius' Google Drive (Zugriff nur auf selbst angelegte Dateien, `drive.file`).
  Die Zentrale ist von außen nicht erreichbar, darum sprechen Seite und Zentrale verschlüsselt über ntfy.sh. Der geheime Teil steht im Link hinter `#`, nie in Logs oder ins Repo. Zweiter Weg: Julius lädt selbst unter „Videos“ hoch.
- **Schnitt** (`kundenschnitt.py`): Begrüßung, Pausen und „ähm“ raus, offene Frage nach vorn, alle 2 bis 3 s neuer Ausschnitt, Gesicht bleibt im Bild, große Untertitel, Satz des Kunden am Ende. Nie zwei Themen in einem Video (`themen`).
  Kein Wort wird dazuerfunden. Textkorrekturen bauen nur die Schrift neu (`neu_bauen`).
- **Posten:** nur freigegebene Clips, nur zu den Sendezeiten des Kunden, nur über **sein eigenes** Buffer-Konto (Buffer erst ab 18). Kommt keine Antwort von Buffer, steht der Clip auf „Unklar“ und wird nie von selbst nochmal gepostet.
- **Aufräumen:** Drive-Kopie 14 Tage nach dem Holen, Original 7 Tage nach der letzten Entscheidung, Clips 30 Tage. Ändert sich das, auch `docs/datenschutz.html` anpassen.
  Der Ordner `kunden/` (Mitschriften, Schnittpläne) kommt in keine Sicherung (`sicherung.dateien`), sonst blieben dort Kopien liegen.
- Noch nicht gebaut: Bilder statt Videos, Freigabe durch den Kunden, eigene Farben je Kunde, Musik unter der Sprache, KI-Auswahl der Stellen (die Texte gingen dann an einen fremden Dienst).
- Tests: `tests/kunden_test.py`, `briefkasten_test.py`, `hochladen_test.py`, `kundenschnitt_test.py`, `kunden_server_test.py`, `kunden_ui_test.py` (Google, Buffer und ntfy.sh nachgebaut in `tests/kunden_ersatz.py`, nie echt senden).

## Weihnachts-Paket: Anruf, Guthaben, Durchblick, Stimmen-Test, Prüfungen (seit 25.12.2026, Julius: „am besten jetzt alles bauen, was du kannst“)

- **Anruf aufs Handy** (`anruf.py`, `docs/anruf.html`, `docs/klingelton.html`, Karte „Nachrichten aufs Handy“): Muss Julius etwas entscheiden, klingelt ntfy. Julius 24./25.12.: die Nachricht zeigt nur, **wer** anruft,
  mit „Annehmen“ und „Ablehnen“, worum es geht sagt erst die Stimme danach, **stumm heißt still**, sanfter Klingelton statt Piepen. Darum Priorität 4 fürs Klingeln (nie 5, die übergeht „stumm“), 2 für stille Nachrichten.
  Nach 25 s ohne Antwort wird daraus eine stille Nachricht mit Inhalt und Ja/Nein. **Knöpfe (25.12., Julius: „kann bei der Nachricht oder der Website kein Ja oder Nein sehen“):** Android klappt Knöpfe in der Leiste ein, darum öffnet ein Tipp auf das Klingeln den Anruf mit zwei großen Knöpfen und ein Tipp auf die stille Nachricht die ntfy-App (dort sind Ja und Nein immer zu sehen, also kein `click`). Ja und Nein stehen auf der Anruf-Seite immer, unten fest. ntfy.sh nimmt von fremden Webseiten nichts an, nicht noch einmal versuchen. Höchstens 4 Anrufe am Tag, 20 Minuten Abstand, Mo bis Fr ab 14, sonst ab 10, bis 20 Uhr. Neuer Anlass: nur in `anruf.py`, nie `push.send` mit hoher Priorität.
- **Guthaben von ElevenLabs** (`guthaben.py`, Karte „Stimme von ElevenLabs“): Rest, Tempo am Tag, reicht es bis zum neuen Guthaben, Warnung über `push.alert`. Der Schlüssel braucht bei „User“ das Recht „Read“.
- **Deutsche Zeit:** `store.py` stellt die ganze App auf `Europe/Berlin` (der Container läuft in UTC, die PC-Kanäle sendeten im Winter eine Stunde zu spät), `durchblick_inbox.uhr_richten()` rückt alte Pläne gerade.
- **Durchblick rendert wie die anderen PC-Kanäle** (`pc/durchblick/`, Anleitung `pc/agenten/durchblick.md`): 2 am Tag, Stimme Kevin, live im Baukasten, jedes Video wartet auf Julius' Ja.
  **Tägliche Aufgabe:** in `pc/durchblick/skripte/` unter 14 ungesendeten bis zu 3 neue am Tag (`titel_b`, `anfang_b`, jede Zahl mit zwei Quellen, `pc/pruefen.py`).
- **Stimmen-Test auf einem PC- oder Server-Kanal** (`stimmen.PC_TEST`): Liste der Stimmen je Kanal, erst `JE_STIMME` (10) Videos je Stimme, dann die, bei der die Leute länger bleiben (`stimmen.erzaehler`, `kanal_lernen.erzaehler`).
  Neue Stimme: Zeile in `VOICES`, Name in `PC_TEST`. Heute nur Schiefstadt (Julian), die neue Stimme wählt Julius.
- **Prüfung der ersten 3 Sekunden** (`videocheck.anfang`): schwarzes oder stehendes Bild, Stille, zu später erster Satz. Ergebnis am Video in der Liste, hält nichts auf.
- **Alle Bilder eines Videos** (`pc_status.bogen_von`, `GET /api/pc/bogen`, Knopf „Alle Bilder“): zum schnellen Freigeben ohne Abspielen.
- **100 Uploads am Tag für alle Kanäle zusammen** (`kontingent.py`, neuer Tag um 9 Uhr deutscher Zeit): `yt.upload` zählt, Clipi lässt den anderen ihre Plätze (`store.clipi_room`), sagt YouTube „voll“, wartet das Video ohne Fehlversuch.
- **Sicherung zurückspielen** (`durchblick_inbox.verlorene`, beim Start): geplante Videos ohne Datei. Lag der Platz noch vor uns, kommt es neu (`fehlt`, der PC schickt es mit `bauen.nochmal` noch einmal), lag er hinter uns, bleibt es weg (vielleicht schon online, nie doppelt).
- Alter Pixel-Code wird erst geladen, wenn ein Pixel-Kanal ihn braucht (erste Seite nach dem Start: 2 statt 13 s).
- Tests: `anruf_test`, `guthaben_test`, `uhrzeit_test`, `durchblick_pc_test`, `stimmen_test`, `videocheck_test`, `kontingent_test`, `sicherung_zurueck_test` (alle in `tests/`).

## Dein PC live im Baukasten (seit 24.12.2026, Julius' Wunsch)

Julius 23.12.: „Mit meinem PC, wenn es rendert, will ich wirklich sehen, wenn es zwischen den Apps läuft, was das für ein Video ist.“

- **PC meldet sich** (`pc/melden.py`): `Melder` läuft in `bauen.rendern` nebenher und schickt alle 15 s Kanal, Titel, Bild n von m und das letzte fertige Bild an `POST /api/pc/status`
  (gleicher Schlüssel wie die Videos). `basis.bilder` legt dafür `live.json` in den Bilder-Ordner. Jeder Fehler wird geschluckt, das Rendern darf nie daran hängen. Eigene Bau-Wege: `melden.sage(...)`.
- **Zentrale** (`pc_status.py`): merkt nur den letzten Stand (`pc-status.json`) und ein kleines, neu gespeichertes Bild. Nach 3 Minuten ohne Meldung gilt er nicht mehr als „jetzt“, nach 26 Stunden als aus.
  `video_je_kanal` sagt je Bahn, welches Video wo ist: wird gebaut > wartet auf dein Ja > nächstes geplantes > heute online. `GET /api/pc/bild` (nur angemeldet) liefert die kleinen Bilder.
- **Baukasten:** Bahn „Dein PC“ ganz oben mit Bild, Titel und Fortschritt (`rechner_lane`), unter jeder Bahn mit Video eine Schiene mit Schildchen, das zur nächsten Station gleitet (`zbRails`, Daten `ablauf.videos`).
  Stecker rechts in drei festen Spalten (blau KI, grün Stimmen, violett PC), je Spalte eine senkrechte Leitung. Violett ausstecken = Kanal pausiert auf dem PC (`/api/pc/kanal`, wie der Schalter bei den PC-Videos).
- Neuer Anschluss: Eintrag in `ZB_SOCK` (web/index.html). Tests: `tests/pc_status_test.py`, `tests/pc_test.py`, `tests/ablauf_test.py`.

## Bilder, alte Namen, Mia und KI-Team in der Zentrale (seit 24.12.2026, Julius' Wunsch)

- **Profilbilder:** Kanäle mit `assets/pc-kanaele/<id>/profil.png` zeigen in Baukasten und Seitenleiste dieses Bild (`ablauf.profil_pfad`, `GET /api/pc/profil?id=…`, 160 px),
  nicht das alte von YouTube. Weicht der YouTube-Name noch von `auftritt` ab, steht im Baukasten „Heißt auf YouTube noch …“ (`yt_alt`), bis Julius ihn ändert.
- **Mia ist ausgeblendet** (Julius: „verschieben wir auf ein anderes Mal“): Config `mia_on` (Standard aus), Schalter Kanäle > Erweitert. Aus heißt: keine Bahn, kein Menüpunkt, keine Abfrage, kein Push. Nichts gelöscht.
- **KI-Team aus** (`ki_on` false seit 18.12.): der Baukasten zeigt es grau als „ausgeschaltet“, nicht den Fehler vom letzten Lauf. Tests: `tests/ablauf_test.py`, `tests/pc_status_test.py`.

## Der Selbst-Verbesserer: Wo schalten die Leute ab? (seit 24.12.2026, Julius: „welches große Projekt können wir jetzt angreifen“)

- **`dranbleiben.py`** holt alle 3 Stunden je freigegebenem Kanal die Abschalt-Kurven der Kurzvideos, nennt je Video die schwache Stelle mit dem Satz dazu (Zentrale > Was läuft, Karte `#lfDran`)
  und lernt über alle Kanäle, welche Art Satz Zuschauer kostet (lang, Zahl, Frage, Wendung). Eine Regel gibt es erst ab 10 Videos und nur, wenn der Unterschied mindestens 3-mal so groß ist wie die Streuung
  (Probe mit Zufallsdaten: ca. 4 von 100 falsch). Regeln ändern nur, welches Skript zuerst gebaut wird (`kanal_lernen.reihe`), nie Uploads oder Einstellungen.
- **Freigabe:** einmal je Kanal über „Kanäle freigeben“ (Google-Anmeldung, nur lesen, `yt.ZAHLEN_SCOPE`). Der Zugang steht in der Config unter `zahlen` und gilt nur für genau diesen YouTube-Kanal.
  Nie ins Dashboard, in die Sicherungskopie, in Logs oder ins Repo. Trennt man den Kanal, wird er gelöscht (`tests/zahlen_zugang_test.py`).
- **Zwei Anfänge (`pc/anfang.py`):** Jedes neue Skript für Schiefstadt, In this town, Size Ladder und Machine Marrow braucht neben `titel_b` auch `anfang_b` {"satz": …}: höchstens 14 Wörter, **andere Art** als der erste Satz
  (Regel der Stadt, Frage, Zahl, spricht dich an, Aussage), bei `pc/vergleich` und `pc/technik` dazu "haken" (2 Wörter bis 34 Zeichen). Bilder und zweiter Satz bleiben gleich, beide Anfänge müssen ehrlich dazu passen.
  **Nie dasselbe Video zweimal hochladen:** gebaut wird nur einer, die Zentrale wählt (`kanal_lernen.anfang`, auf dem PC `--anfang b`). Bewertet wird halb nach Aufrufen, halb danach, wie viele nach 3 Sekunden noch da sind.
- Skripte, die schon in main liegen, holen App und PC nicht noch einmal vom Zweig `claude/skripte`. `anfang_b` darum gleich beim Schreiben mitgeben.
- `docs/pc.json` kennt nur öffentliche Zahlen und nicht den gebauten Anfang, es schweigt über den ersten Satz, wenn beide Arten verschieden sind.
- Noch nicht gebaut: zwei Anfänge für den Hauptkanal, Abschalten je Kapitel bei langen Videos. Ca. 15.1. ansehen, ob es schon Regeln gibt, und Julius sagen. Tests: `tests/dranbleiben_test.py`, `tests/anfang_test.py`.

## Neue Kanäle lernen Titel und erste Sätze (seit 24.12.2026, Julius: „haben wir diese Ideen schon alle eingebaut, mit einem richtigen Lernsystem“)

- **`kanal_lernen.py`** vergleicht alle 3 Stunden (nach `gewinner.messen`) jedes Video mit den anderen Videos **desselben Kanals** aus denselben Tagen und sammelt über alle Kurzvideo-Kanäle aus `KANAELE`:
  Art des Titels (`TITEL`: Was passiert wenn, Warum, Wie, In dieser Stadt, Wahl, Frage, Zahl, Aussage) und Art des ersten Satzes (`EINSTIEG`). Deutsch und Englisch zählen zusammen. Karte „Was auf den neuen Kanälen zieht“ (Reiter PC-Videos).
- **Jedes neue Kurzvideo-Skript braucht `titel_b`** (und `anfang_b`, siehe „Der Selbst-Verbesserer“) (`ps1/skripte/schief-…`, `pc/stadt`, `pc/vergleich`, `pc/technik`): gleicher Inhalt, **andere Art** als `titel`, beide ehrlich. Beim Hochladen wählt die App (erst jede Art, dann meist die bessere),
  der gewählte Titel steht danach überall als `titel`. Lange Videos und Kugeln haben keinen zweiten Titel.
- **Reihenfolge:** Skripte mit einer Art, die ab 4 Videos besser läuft, werden zuerst gebaut (Server `serverbau.reihe`, PC über `reihe` in `/api/pc/stand`), Gewinner-Varianten bleiben davor, jedes vierte Mal kommt das älteste dran.
- **Tägliche Aufgabe:** vor dem Schreiben `docs/pc.json` → `lernen` lesen und bei den freien Themen die Art bevorzugen, die mit mindestens 5 Videos vorn liegt (`rel` ab 1,3).
- **„Weitergeschaut“** (`weiter_pct`) zählt beim Hauptkanal jetzt im Lernwert mit (`learn.video_score`, geteilt durch die Mitte des Kanals, höchstens 0,7 bis 1,4). Für die neuen Kanäle gibt es nur Aufrufe, diese Zahl liefert YouTube dort nicht. Test: `tests/kanal_lernen_test.py`.

## Fröhliche Stimmen auf allen Kanälen (seit 24.12.2026, Julius' Wunsch, gilt vor allen älteren Sätzen zu Stimmen)

Julius 24.12.: „Die Stimmen müssen viel glücklicher sein, man muss merken, dass die glücklich sind.“
- **Erzähler** (`stimmen.VOICES`, `TEST`, `PC`): Basti Boom gegen Finn (60 Sekunden Wissen), Enniah (Geschichten, Kindheit ungekürzt), Julian (Schiefstadt), Finn (Klotz und Kohle),
  Marcus und Hope (Tiny Town Tales), Marcus (Blocky Billions, 3D-Vergleiche), Hope (In this town). Marius, Leo, Alma, Alan, George, Liam und Alice sprechen nur noch Figuren.
- **Einstellungen** in `elevenlabs.LEBHAFT`, Modell Flash v2.5. v4 mit `[excited]` klingt gleich lebhaft, kostet aber doppelt und passt nicht in 131.000 Credits im Monat.
- **Hänger:** `elevenlabs.stockt` erkennt über eine halbe Sekunde Stille mitten im Satz und holt den Satz einmal neu.
- **Skripte dürfen helfen:** kurze Ausrufe, Staunen, Vorfreude, Fragen. Ernste Stellen (Tod, Unglück) nur kurz und ohne Jubel im Text.
- Hörproben vorher und nachher hat Julius am 24.12. bekommen. Ist es ihm zu viel, zuerst `style` senken (0,5 auf 0,3).

## Ein Stil je Kanal, Katze, Stimme (seit 23.12.2026, Julius: „du managst das alles“, gilt vor den Abschnitten zu Pixelkörper und Tiny Town Tales)

- **Pixelkörper heißt jetzt „Kindheit ungekürzt“** (id `kindheit`: das echte Buch hinter der Kinderserie, lang, quer, jeden zweiten Sonntag 17 Uhr, Wechsel mit Blocky Billions). Keine neuen Skripte in `pixelkoerper/` schreiben.
  Die alten Videos stellt `server.alte_videos_privat` auf privat (30 am Tag, nichts wird gelöscht). Pixel Body läuft bis 30.12. allein als Test weiter.
- **Tiny Town Tales: 1 Video am Tag** (`en_hours` 21 Uhr, `KANAELE["stadt"]` 18 Uhr, `ersatz_heute` verhindert zwei am selben Tag). Nur so viele Skripte in `seed-en/` nachlegen, dass 14 da sind.
- **Markenzeichen:** orange Katze mit blauem Eimer auf dem Kopf, `film.verstecke_katze` setzt sie in jede PS1-Geschichte, nie in ernste Szenen. Die Beschreibung fragt danach (`serverbau.katzenfrage`).
- **Stimme:** ElevenLabs Flash v2.5 (halber Preis). Alle Kanäle in `stimmen.PC` sprechen nie mit Piper: geht ElevenLabs nicht, kommt `elevenlabs.Wartet`, das Video wartet und die App meldet es einmal am Tag. Piper nur, wenn Julius den grünen Stecker zieht.
  60 Sekunden Wissen und Tiny Town Tales nehmen bei einem Ausfall weiter Piper, damit kein Sendeplatz leer bleibt. `zahlen.py` schreibt Zahlen vor dem Sprechen aus, in Skripten dürfen also Ziffern stehen.
- Auftritt je Kanal (Banner, Profilbild, Wasserzeichen, Text): `assets/pc-kanaele/<id>/`. Tests: `tests/zahlen_test.py`, `tests/elevenlabs_test.py`, `tests/ps1_test.py`, `tests/serverbau_test.py`.

## Schiefstadt und volle Automatik: Gewinner, Urteil, Skripte ohne Merge (seit 23.12.2026, Julius' Wunsch, gilt vor den Abschnitten darunter)

Julius 23.12.: „In dieser Stadt“ auf Deutsch in einem Look, den sonst keiner hat; „dass das alles automatisiert durchlaufen kann“; „wenn ein Video 10.000 Aufrufe hat, dann mach nur noch solche Videos, in mehr Variationen“;
„in den ersten 20, 30 Videos sollte man sehen, ob die Nische funktioniert“.

- **Schiefstadt** (Kanal-Kürzel `schief`, der umgebaute „Wie wird das gebaut?“, 2 am Tag um 15 und 20 Uhr): PS1-Grafik aus `ps1/` (`film.py` rechnet 270x480 und vergrößert hart, `web/` = Three.js-Welt, `stimme.py`, `ton.py`).
  Der **Server** baut (kein PC): `serverbau.py` nimmt das nächste Skript aus `ps1/skripte/`, hält 2 Tage Vorrat und legt das Video in dieselbe Annahmestelle wie die PC-Videos (`durchblick_inbox.aufnehmen`). Ein Video dauert ca. 2 Minuten.
  Regeln und Wortschatz für Skripte: `ps1/skript.md`, prüfen mit `python3 -m ps1.film check|blatt`. Banner, Kanaltext und Wasserzeichen in `assets/pc-kanaele/schief/`.
- **Gewinner** (`gewinner.py`, alle 3 Stunden, für alle Kanäle in `durchblick_inbox.KANAELE`): ab 10.000 Aufrufen kommen nur noch Varianten (`"variante_von": "<Datei des Gewinners>"` im Skript, bei den Kugeln dieselbe Mühle), bis die letzten acht Varianten schwach laufen. Gibt es keine Varianten, laufen die normalen Skripte weiter.
  **Urteil** ab 20 gezählten Videos (2 Tage alt), endgültig bei 30: läuft, mittel, läuft nicht. Steht im Reiter PC-Videos und kommt als Push. Abgeschaltet wird nichts von selbst, das entscheidet Julius.
- **Tägliche Aufgabe:** neue Skripte für alle Ordner (`seed/`, `seed-en/`, `pixelkoerper/`, `ps1/skripte/`, `pc/stadt/skripte/`, `pc/vergleich/skripte/`) auf den Zweig **`claude/skripte`** pushen (von main abzweigen, main regelmäßig hineinholen).
  Server (`nachschub.py`) und PC (`einrichten.py`) holen sie von dort, **Julius muss keinen Skript-PR mergen**. main gewinnt bei gleichem Namen. Auf diesen Zweig gehören nur geprüfte Skript-Dateien, nie Code.
  Vorher `docs/pc.json` lesen (öffentliche Aufrufe, `tools/pc_feed.py`): steht dort ein Gewinner, sind die neuen Skripte dieses Kanals Varianten davon (gleiche Art Regel und gleicher Aufbau, neue Figur, neuer Ort, neue Wendung, nie dieselbe Geschichte mit anderen Namen).
  Vorrat: Schiefstadt, In this town und 3D-Vergleiche je bis 14 ungesendete, höchstens 4 neue am Tag je Kanal.
- **Lange Videos (23.12., Julius: „auf jeden Fall Longform-Videos“, „etwas, was alle kennen“):** im selben PS1-Look, quer, 8 bis 10 Minuten, eins pro Woche und Kanal, gebaut und hochgeladen vom Server.
  `reich` = **Klotz und Kohle** (deutsch, Samstag 17 Uhr, umgebauter Natur-Pixel) und `rich` = **Blocky Billions** (englisch, Sonntag 20 Uhr, umgebauter Nature Pixel): wie bekannte Marken reich wurden. Skripte in `ps1/lang/`, Regeln in `ps1/skript-lang.md`.
  Geplant ist noch `kindheit` (das echte Buch hinter einer bekannten Serie, nur Bücher ohne Urheberrecht, Kanal entscheidet Julius). Keine Zusammenfassungen neuer Filme.
  Kapitel, Quellen-Namen und Vorschaubild macht `serverbau.beschreibung` und `film.thumb` selbst. Eigene Vorschaubilder und Videos über 15 Minuten erlaubt YouTube nur nach youtube.com/verify (macht Julius je Kanal).
  Urteil über die Nische hier schon nach 8 bis 12 Videos (`gewinner.LANG_AB`). **Tägliche Aufgabe:** höchstens ein neues langes Thema pro Woche (beide Sprachen), nur wenn je Kanal weniger als 4 ungesendete da sind, jede Tatsache mit zwei gelesenen Quellen.
- Tests: `tests/gewinner_test.py`, `tests/serverbau_test.py`, `tests/ps1_test.py`, dazu die Tests unten bei „Videos vom PC“.

## Pixel Body ist jetzt Size Ladder, TikTok ab 20.000 Aufrufen (seit 24.12.2026, Julius' Entscheidung, gilt vor allen Pixelkörper-Abschnitten)

- **Pixel Body** (Julius: „Ja, jetzt umbauen“): `KANAELE["nische"]["umbau"] = "pxen"`. Beim Start zieht die Verbindung einmal um (`umwandeln`, `EIGENER_PLATZ`), die Kanal-ID wird gemerkt (`xk.nische.alt_privat`)
  und die alten Pixel-Videos gehen auf privat (30 am Tag, nichts wird gelöscht). Pixelkörper und Pixel Body posten damit nichts mehr.
  **Tägliche Aufgabe: keine Skripte mehr nach `pixelkoerper/`**, dafür den Vorrat in `pc/vergleich/skripte/` halten (Size Ladder, 2 am Tag, eine Woche).
- **TikTok:** Hat ein Video 20.000 Aufrufe (`gewinner.TIKTOK_AB`, alle Kanäle aus `KANAELE` und der Hauptkanal), kommt einmal ein Push. Claude schreibt dann vom selben Thema eine Fassung mit 65 bis 80 Sekunden
  und weitere in der gleichen Art, für ein TikTok-Konto nur für diese Nische. TikTok bezahlt nur eigene Videos über 1 Minute auf persönlichen Konten (Inhaber ab 18, 10.000 Follower, 100.000 Aufrufe in 30 Tagen, keine Werbung).
  Vorher keine 1-Minuten-Fassungen auf Verdacht und nicht mehr als ein TikTok-Konto. Tests: `tests/gewinner_test.py`, `tests/serverbau_test.py`, `tests/durchblick_server_test.py`.

## Videos vom PC: Kugel-Mühle, In this town, 3D-Vergleiche, dazu mehrere TikTok-Konten (seit 22.12.2026, Julius' Wunsch, gilt vor allen Abschnitten zu Natur-Pixel, Nature Pixel, „Wie wird das gebaut?“ und „How Is It Built?“)

Julius 22.12.: Natur- und Bau-Kanäle nicht mehr posten, dafür ein Kugel-Kanal (Zahnrad in der Glaskugel, jedes Quetschen verdoppelt), ein Kanal „In this town“ mit Sonnet-Agent
und ein Nischen-Kanal; ein Opus-Agent schreibt nur Code und prüft die anderen. Gerendert wird nur auf seinem PC mit Blender, hochgeladen automatisch über die Zentrale.

- **PC-Teil in `pc/`** (läuft in Blenders eigenem Python, nichts zu installieren): `bauen.py` (täglicher Lauf: Vorrat bei der Zentrale erfragen, rendern, abgeben), `abgeben.py`, `stimme.py`,
  `pruefen.py` (Skript-Prüfung ohne Blender), `basis.py`/`formen.py`/`figur.py`/`untertitel.py`/`klang.py` (gemeinsame Teile), Kanäle `kugeln/` (ohne Skripte und Tokens, `--seed` = Nummer),
  `stadt/` und `vergleich/` (Skripte als JSON, Vorbilder in `skripte/`). `einrichten.py` holt `pc/`, Schrift und `audio.py` von main auf den PC, `start.bat` startet alles (für den Aufgabenplaner).
- **Agenten** (`pc/agenten/`): stadt-autor und nische-autor (Sonnet) schreiben Skripte, pruefer (Opus) prüft und ändert Code. Sie arbeiten im kleinen Ordner auf dem PC mit eigener kurzer CLAUDE.md, nie in diesem Repo
  (diese Datei würde bei jedem Lauf viele Tokens kosten). Änderungen am Code nur hier im Repo, `einrichten.py` überschreibt `pc/` auf dem PC.
- **Zentrale:** `durchblick_inbox.KANAELE` nennt Kanäle, Sendezeiten und ob Julius freigibt (nur Durchblick). Annahme `POST /api/pc/inbox`, Vorrat `/api/pc/stand`, Gratis-Stimme `/api/pc/stimme` (`pc_stimme.py`, Piper),
  alle drei nur mit dem Schlüssel aus dem Reiter PC-Videos. Fehlt „In this town“ ein eigener Kanal, geht es auf Tiny Town Tales (`ersatz`). Ein Video, das die Prüfung nicht besteht, wartet auf Freigabe.
- **Kugel-Kanal „Marble Mill“** (22.12. abends, Julius: „das Zahnrad soll sich an dem Rand entlangdrehen“, „auch welche, die sich kreuzen“, „nebeneinander vergleichen“, „5 Videos am Tag“, Takt bleibt):
  fünf verschiedene am Tag, `simulation.PLAN` = Zahnkranz am Rand, kreuzende Klingen, Duell nebeneinander, Schnitt-Video, Mahlwerk. Neue Mühle: Art in `simulation.py`, Bau in `rendern.Anlage`, Texte in `texte.SPRUECHE`, dann in `PLAN`.
  Der Kanal ist der alte „How Is It Built?“: Feld `umbau` in `KANAELE`, `durchblick_inbox.umwandeln()` nimmt die Verbindung beim Start einmal mit. Feld `auftritt`: `server.pc_auftritt` setzt Banner, Kanaltext und Wasserzeichen
  aus `assets/pc-kanaele/<kanal>/` (Name und Profilbild macht Julius in YouTube Studio). Die Physik lässt sich ohne Blender testen: `tests/kugeln_test.py`.
- **Schnitt-Video auf Marble Mill** (25.12.2026, Julius' Idee nach einem Video, das er gesehen hat): eins der fünf am Tag (`PLAN`, Art `schnitte`, Platz von `zwei`), `pc/kugeln/schnitte.py`. Dasselbe Ding bekommt 1, 10, 100 und 1.000 Schnitte
  und zerfällt zu immer feineren Haufen. Nur die Idee übernommen, eigene Dinge (`DINGE`: bonbon, planet, melone, geode, wuerfel) und Sägeblätter. Neues Ding: eine Zeile in `DINGE`, Muster der Haut in `stoff`. Probe: `rendern.py --art schnitte --ding planet --bilder 1,60,200`.
  Nach 10 Videos Aufrufe gegen die Mühlen vergleichen und Julius sagen. `zwei` läuft nur noch im Duell und als Gewinner.
- **Namen und Auftritt der drei PC-Kanäle** (22.12. abends, Julius: „die brauchen alle noch ein Banner und Namen und Profil“): Kugeln = **Marble Mill**, In this town = **One Rule Town**, 3D-Vergleiche = **Size Ladder** (Feld `auftritt` in `KANAELE`).
  Bilder und Text je Kanal in `assets/pc-kanaele/<kanal>/`, gerendert mit den eigenen Figuren und Dingen aus `pc/`. One Rule Town gilt nur für einen eigenen Kanal, Tiny Town Tales behält seinen Auftritt.
- **Stimme der PC-Videos (22.12. abends, Julius: „mit meinem ElevenLabs-Abo“):** `stimmen.PC` nennt die Stimme je Kanal (stadt Hope, nische Marcus), `pc_stimme.py` spricht damit, sobald `eleven_key` gesetzt ist und der grüne Stecker steckt. Bei Fehlern oder leerem Guthaben spricht Piper das ganze Video. Kugeln haben keine Stimme.
- **Lautstärke aller PC-Videos:** `pc/lautheit.py` misst wie YouTube und bringt jeden Ton auf -14 LUFS, Spitzen höchstens -2 dB (nur numpy, auf dem PC gibt es kein ffmpeg). `ton.py` und `klang.py` rufen es am Ende auf.
- **Machine Marrow** (`technik`, seit 24.12.2026, Julius: „ja ich mag die Videos, soll ich dafür einen neuen Kanal machen“): Maschinen von innen, Englisch, 21 Uhr an Mo, Mi, Fr, So, nach 20 Videos entscheiden.
  Das Modell kommt ganz aus dem Skript (`pc/technik/baukasten.py`: Teile, Bewegungen, Ströme, Schilder), neue Maschine = nur eine Datei in `pc/technik/skripte/`, Anleitung mit allen Feldern: `pc/agenten/technik.md`.
  Prüfen `python3 pc/pruefen.py skript.json`, dann `bauen.py --probe` und die Bilder ansehen. Große Maschinen, die jeder kennt, Titel „What happens …“; Schlösser und Toiletten laufen bei anderen schwach. Tägliche Aufgabe: unter 4 ungebauten 1 neues am Tag.
- **PC-Kanäle zeigen ihre Skripte** (24.12., Julius: „wieso ist das grau“): `durchblick_inbox.skripte_offen` zählt Skripte ohne Video, die Bahn sagt „5 Skripte bereit“, „wartet auf den PC“, „wartet auf Videos“.
  Grau heißt nur noch: PC hat sich nie gemeldet oder der Kanal ist aus. Die drei Skript-Ordner in `pc/` stehen in `nachschub.PC`, der Server holt sie wie der PC auch vom Zweig `claude/skripte`.
- **PC-Lauf ohne Fenster** (24.12.): Das schwarze Fenster der Windows-Aufgabe „Videokanaele“ wurde zugemacht und der Lauf brach ab. Die Aufgabe startet `start.bat` jetzt über `conhost.exe --headless`. Beim Neuanlegen wieder so eintragen.
- **Skripte gehen nicht mehr aus:** `nachschub.py` holt neue Skripte für `seed-en/` und `pixelkoerper/` direkt von GitHub main (vorher kamen sie erst mit einem Neubau der App an).
  **Sparsam abfragen (27.12.):** GitHub erlaubt ohne Schlüssel 60 API-Abfragen pro Stunde, Server und PC teilen sich die Grenze. Darum eine Abfrage je Zweig für alle Ordner (`nachschub.listen`, git/trees), Dateien von raw.githubusercontent.com. Nie wieder je Ordner oder Datei die API fragen. Hakt das Abholen, ist die Station gelb, solange genug Skripte da sind.
- **TikTok** (`tiktok_konten.py`, Karte unter Kanäle): je Buffer-Konto eine Quelle (beste Shorts, Clips, ein PC-Kanal), höchstens 15 Posts am Tag je Konto (Grenze von TikTok über Buffer), neue Konten starten langsam.
  Content-Rewards-Clips nie. 100 Clips am Tag bräuchten etwa 7 Konten.
- **Alte Kanäle bleiben sichtbar (23.12.2026, Julius: „die alten einfach drin lassen, da wird nichts gepostet, das sollte nur dran stehen“):** `ablauf.ALTE_KANAELE` nennt beendete Kanäle mit Grund und dem, was geblieben ist.
  Karte „Alte Kanäle“ (`#altCard`, Zentrale > Heute), Link in der Seitenleiste, graue Bahn im Ablauf. Nur Anzeige: nicht in `CHANNELS`/`PLAN_CHANNELS`/`KANAELE`, also kein Verbinden, kein Upload, keine Fehler, zählt nicht mit.
  Wird ein Kanal beendet: aus den aktiven Listen nehmen und dort mit ehrlichem Grund eintragen, nie einfach löschen.
- Tests: `tests/pc_test.py`, `tests/kugeln_test.py`, `tests/durchblick_inbox_test.py`, `tests/nachschub_test.py`, `tests/tiktok_konten_test.py`.

## Seite „Was läuft“ und Machine Marrow mit Geräuschen (seit 24.12.2026, Julius' Wunsch)

- **Zentrale > Was läuft** (`laeuft.py`, Karten `#lfHit`, `#lfTop`, `#lfKan`): Treffer ab 20.000 Aufrufen groß oben, die 5 besten Videos aller Kanäle (14 Tage), je Kanal ein Rat
  (Weitermachen, Noch offen, Ändern, Stoppen, Sammelt noch) aus `gewinner.urteil`. Rechnet nur mit vorhandenen Zahlen und schaltet nichts ab. Hauptkanal, Clipi und Englisch: nur die letzten 30 Tage.
  Lange Kanäle werden nach den langen Videos beurteilt, ihre Shorts laufen in derselben Zeile mit. „Schauen weiter“ gibt es nur, wo die Zuschauer-Daten verbunden sind (bisher Hauptkanal). Test: `tests/laeuft_test.py`.
- **Machine Marrow:** Geräusche kommen von selbst aus `tut` und `stroeme` (`pc/technik/geraeusche.py`: Wasser, Zischen, Brummen, Rumpeln, Klacken). In Szene 1 muss sich nach höchstens 0,2 s etwas bewegen (`pruefen.SOFORT`), sonst fällt das Skript durch.

## Held mit Superkraft: 2 Videos am Tag auf dem Hauptkanal (seit 28.12.2026, Julius' Wunsch, gilt vor dem Abschnitt darunter)

Julius 28.12.: „ok perfekt können wir davon 2 videos am tag auf dem haupt kanal posten“. „In dieser Stadt …“ mit einer Superkraft, immer derselbe ruhige Held (gelber Mantel, Strähne in Türkis), 28 bis 36 Sekunden, große Bilder wie im Kino.

- **Plätze** (`KANAELE["aura"]`): 16 und 19 Uhr, seit 28.12. abends ohne Freigabe (Julius: „das heute schon das erste hochgeladen wird und das das dann jeden tag funktioniert“, Schalter „Erst mich fragen“ im Reiter PC-Videos).
  `superkraft_einplanen` ordnet beim Start Folgen ein, die noch als `hauptkanal` ankamen oder warten. Größenvergleiche und Durchblick fragen weiter. `hauptkanal` (Größenvergleiche) hat dafür nur noch 12 Uhr. Jedes neue Video ersetzt am selben Tag ein altes (`store._ohne_neue`), zusammen 5 am Tag.
- **Code** in `pc/aura/`: gemeinsame Teile (`basis3d`, `figuren`, `netz`, `welt`, `reise`, `schlange`, `effekte`), `rendern.py` (Einzelbilder mit Cycles), `fertig.py` (Kino-Look, Untertitel, Ton), `bau.py` (alles nacheinander, ruft `bauen.py` auf).
  Je Folge ein Ordner `folgen/<name>/` mit `plan.py` (Zeiten, Untertitel, Einschläge), `einstellungen.py` (Szenen), `lippen.json`, `mix.ogg` (fertiger Ton) und ein Skript `skripte/aura-NNNN-name.json`.
- Neue Folgen fangen mit `from kopf import *` an (`kopf.py`: Kamera, Platz am Abend, Held, Bram, Trümmer, Weltraum). `zeit.py` hat eingefrorene Zeit, Bart, Mond mit Gesicht, Taube und die Leute auf dem Platz.
  `wetter.py` (Folge 6) hat Sturmhimmel, Wirbelsturm, Blitze, fliegende Häuser, Regenbogen, Schnee auf allen Flächen und Eiszapfen.
  Schild oben: `ZAEHLER`, `ZAEHLER_TEXT` und `AUS` (Zeiten ohne Schild) in `plan.py`.
- Eine Folge rechnet auf dem PC etwa 2 Stunden. Bricht etwas ab, macht der nächste Lauf bei den fertigen Bildern weiter. **Folgen sind Code und kommen nur über main auf den PC**, nicht über `claude/skripte`.
- Neue Folge: eigene Idee, eigene Schauplätze und eigene Wendung, nie nur ein neuer Text über alten Bildern. Keine Gewalt, kein Horror, nichts von fremden Figuren. Probebilder ansehen, bevor sie in main kommt.
- Ca. 9.1. Aufrufe gegen die Größenvergleiche und die alten Shorts ansehen und Julius sagen. Test: `tests/aura_test.py`.

## Hauptkanal in 3D und frohe Stimme (seit 26.12.2026, Julius' Wunsch, gilt vor der Zahl 5 Shorts am Tag)

- **Test auf „60 Sekunden Wissen“:** deutsche Größenvergleiche (Size Ladder hatte damit 18.449 und 13.536 Aufrufe), Technik-Warum und Erdkunde in 3D vom PC. Kanal `hauptkanal` in `durchblick_inbox.KANAELE`
  (seit 28.12. nur 12 Uhr, mit Freigabe, `auf: haupt`). Skripte in `pc/hauptkanal/skripte/`, Feld `bauart` wählt den Baukasten (`vergleich`, `durchblick`, `technik`), Anleitung `pc/agenten/hauptkanal.md`.
- Jedes geplante neue Video nimmt dem Tag einen alten Short weg (`store._ohne_neue`), 2 alte bleiben zum Vergleich. Ohne neue Videos sendet der Kanal wie immer 5.
- Tägliche Aufgabe: bis zu 1 Skript am Tag (vorher 3), solange weniger als 12 ungebaut sind. Auswertung ca. 9.1.: Ein Format gewinnt, wenn ein Video über 3.000 Aufrufe kommt (alter Schnitt ca. 900).
- **In this town** spricht mit „In This Town Froh“ (`stimmen.PC`, selbst entworfen, Julius' Wahl). Die ElevenLabs-Musik vom Test bleibt draußen, die Videos behalten unsere eigene Musik. Test: `tests/hauptkanal_test.py`.

## Weiche Gesichter (seit 27.12.2026, Julius' Vorrats-Liste)

Rundkopf-Figuren (Hauptkanal, eigene Shorts von Tiny Town Tales): jedes Gefühl ist ein Satz Zahlen in `cartoon/web/spiel.js` (`GESICHT`), `SPIEL.gesicht` mischt sie über ca. 0,2 s, darum gleiten Augen, Brauen und Mund ineinander.
Auch der Mund beim Sprechen (`LAUT`) geht weich über, das Gefühl zieht die Mundwinkel mit. Augen gehen dem Kopf voraus, `haltung` ändert Rücken und Kopf je Gefühl. Zum Szenenanfang wechselt das Gesicht vom Gefühl der Szene davor.
Nur aus der Zeit gerechnet, nichts gemerkt: gleiches Bild bei jedem Rendern. Neues Gefühl: Zeile in `GESICHT`. In Skripten `gefuehl` von Szene zu Szene wechseln, sonst sieht man es nicht. Test: `tests/gesicht_test.py`.

## Skript-Vorrat: immer genug da (seit 19.12.2026, Julius: „konstant mehr Skripte, damit der Fehler nicht nochmal auftritt“)

Julius sah im Baukasten „Nur noch wenige Skripte, morgen früh kommen neue“ (Hauptkanal, 2 warten). **Ab jetzt gilt für die tägliche Aufgabe, vor allen Zahlen weiter unten:**

- **Jeden Tag 8 Skripte statt 5** in `seed/` (die 5 Plätze der Tabelle plus 3 Reserve: 1 Körper-Erklärvideo, 1 Fakten-Short, 1 weiteres Technik-Warum oder Geschichte), alle Regeln unverändert (Fakten mit zwei Quellen, hookcheck, Scroll-Test, Loop-Ende).
- **Pausengrenze 25 statt 10:** den Tag nur auslassen, wenn mehr als 25 Skripte in `seed/` noch nicht in `docs/videos.json` stehen. Wenn die Zahl unter 15 fällt, noch einmal 5 mehr schreiben (Aufholtag).
- Jeden Tag, bevor geschrieben wird, zählen und in der Antwort nennen, wie viele Skripte noch ungesendet liegen. Ehrlich bleiben: lieber ein Skript weniger als ein falscher Fakt.
- **Alle Kanäle, eine Woche Vorrat (seit 22.12.2026, Julius: „behebe das Problem für immer“):** `seed-en/` unter 14 ungesendeten: bis zu 4 neue am Tag, `pixelkoerper/` unter 21: bis zu 5 neue am Tag.
  Die App hilft mit (`nachschub.py`): sie warnt per Push, wenn der Vorrat eines Kanals keine 3 Tage mehr reicht (`WARN_TAGE`), und lässt Tiny Town Tales und Pixelkörper bei weniger als 2 Tagen Vorrat seltener senden
  statt leer zu laufen (`strecken`, der Platz am Abend bleibt). Der Baukasten zeigt „Reicht noch ca. N Tage“. Skripte kommen erst auf den Server, wenn sie in main sind: offene Skript-PRs Julius immer nennen.
- Die Karte im Baukasten meldet „wenige Skripte“ bei weniger als ca. 5 ungesendeten (`ablauf.py`). Zeigt sie das trotzdem, Julius sagen, den Updater neu zu starten und `Skripte holen` zu drücken (Kanal > Beheben).

## Keine Links in Beschreibungen (seit 15.12.2026, Julius' Regel, gilt vor allem anderen)

Julius 15.12.: „bei keiner der Videos in die Beschreibung Links rein, sonst geht das Video nicht online.“ Gilt für alle Kanäle.
Keine Adressen (http, www., youtu.be, beispiel.de), keine E-Mails, keine @-Namen in Titel, Beschreibung, Tags, Kommentar, Playlist- oder Kanaltext.
`yt.py` schickt alles durch `linkfrei.clean` (zentraler Filter vor jedem Upload), Quellen werden mit `linkfrei.quellen` zu Namen („Nature (Laskar 1993 …)“, „Fachartikel, DOI …“).
In Skripten dürfen `quellen` weiter Adressen haben (zum Prüfen), im Text (`description`, `beschreibung`, `frage`) nie. Verweise aufs lange Video nur als „auf dem Kanal“. Test: `tests/linkfrei_test.py`.

## Pixelkörper und Pixel Body (seit 14.12.2026, Julius' Wunsch) – gilt vor allen Abschnitten zu „Wissen“ / „Bohne erklärt“

Julius 14.12.: „Bohne erklärt“ nur noch Nische Körper im Pixel-Look, ohne Stimme, Musik im Takt, **jeden Tag 3 Videos mit verschiedenen Themen**,
neuer Name **Pixelkörper** (deutsch) und ein englischer Kanal **Pixel Body** (dasselbe Video mit englischen Texten). Der dritte Kanal (`relax_token`)
läuft jetzt im Modus `pixel` (`relax_mode`, Standard): `pixelkoerper.py`, `pixel/` (Baukasten), `server.post_relax_pixel`, Sendeplätze 12, 16, 19 Uhr.
Die alten Modi wissen/doku/alt bleiben im Code, laufen aber nicht mehr.

- **Tägliche Aufgabe: 3 Skripte am Tag** nach `pixelkoerper/NNNN-kurzer-name.json` (nächste freie Nummer), nur solange höchstens 9 ungesendete da liegen (seit 22.12. gilt der Vorrat oben: bis 21, und neue Skripte mit dem Körper-Baukasten)
  (nicht in `docs`-Verzeichnissen, sondern im Ordner `pixelkoerper/`). **Verschiedene Themen:** nie zwei Skripte am Tag mit demselben `intro`, jedes Thema einmal.
  Vorbilder: `0001-aufschuerfen` (Sturz), `0002-mueckenstich` (Mücke), `0003-sonnenbrand` (Sonne). Prüfen: `python3 -m pixel.film check pixelkoerper/NNNN-….json`
  (Texte, Ereignisse, Länge 14 bis 24 s), Probebild: `python3 -m pixel.film render skript.json ordner` (beide Sprachen, ca. 1 Minute).
- **Felder:** `id` (= Dateiname), `titel` {de,en} (höchstens 60 Zeichen, 1 Emoji am Ende, kein Gedankenstrich), `haken` {de,en} (2 Zeilen, höchstens 18 Zeichen, erscheinen groß im Einstieg),
  `intro` (`sturz`, `muecke` oder `sonne`: wer die Haut verletzt, wiederholt sich nach drei Themen, siehe unten), `phasen` (3 bis 12), `ende` {zeit, text {de,en} 2 Zeilen}, `frage` {de,en}, `beschreibung` {de,en},
  `tags` {de,en}, `quellen` (mind. 2, jede Aussage mit zwei Quellen per Web-Suche geprüft).
- **Phase:** `ereignis` (Wortschatz in `pixel/haut.py` `EREIGNISSE`; jedes Ereignis nennt, was vorher schon da sein muss), `schritte` (2 bis 10, Standard 4, ein Schritt = eine Achtelnote bei 143 BPM),
  `langsam` (halbes Tempo, für Ereignisse zum Lesen), `zeit` (zeitlupe, sekunden, minuten, stunden, tage, wochen, monate, jahre), `zaehler` [von, bis] (TAG n), `text` {de,en} **2 Zeilen, je höchstens 28 Zeichen,
  nur Zeichen der Pixel-Schrift** (A bis Z, Ä Ö Ü, Ziffern, ! ? , . : - + / % ( ) '), `label` {de,en} (höchstens 20 Zeichen, zeigt auf die Stelle im Bild).
  Ereignisse: Wunde `abschuerfen, blut, plaettchen, fibrin, kruste, abwehr, fresszellen, neue_haut, kruste_ab`; Mücke `stich, speichel, mastzellen, schwellung, jucken, kratzen, abklingen`; Sonne `uv, dna, roetung, melanin, schaelen`.
- **Nur Körper:** Themen aus Haut, Wunden, Sinne, Verdauung, Kreislauf usw. Das Bild kann heute nur Haut-Querschnitt (3 Intros). **Für mehr als ca. 12 Hautthemen braucht es neue Ereignisse oder Szenen in `pixel/`**
  (Blase, Gänsehaut, Schwitzen, Blauer Fleck, Brennnessel, Splitter, Papierschnitt, Verbrennung …): nichts doppeln, lieber ein Thema weniger als ein falsches. Keine Gesundheitsratschläge, nur „vereinfacht dargestellt“.
- **Fakten:** nur belegte Abläufe, Zeiten als grobe Wörter (Minuten, Stunden, Tage), keine erfundenen Zahlen. Keine Stimme, keine fremde Musik (Musik und Geräusche erzeugt `pixel/film.py` selbst).
- Test: `tests/pixelkoerper_test.py`. Ca. 17.12. Aufrufe der ersten Tage ansehen, ca. 28.12. Pixel Body gegen Pixelkörper vergleichen und Julius sagen.

## Körper-Baukasten: neue Körper-Themen ohne neuen Code (seit 22.12.2026, gilt für alle neuen Pixelkörper-Skripte)

Die 9 Haut-Skripte waren aufgebraucht und jedes neue Thema brauchte neuen Code. Mit `"bühne": "koerper"` (`pixel/koerper.py`) kommt ein Thema ganz aus dem Skript.
Alle Felder und Längen wie oben (Titel, Haken, Phasen, `ende`, `frage`, `beschreibung`, `tags`, `quellen`), dazu:

- `intro` = Lage der Figur: bad, essen, hitze, krank, laufen, lesen, muede, musik, pollen, schlafen, schreck, winter. `innen` = Bild im Körper: ader, auge, haut, kopf, muskel, ohr, rumpf, synapse.
- Optional: `ort` (bad, kueche, nacht, park, schnee, schule, strand, strasse, zimmer), `ding` in der Hand (ball, blume, bohnen, brot, buch, chili, cola, eis, handy, kaffee, lampe, lautsprecher, milch, pfeffer, schokolade, spinne, tee, wasser, zitrone, zucker, zwiebel), `wo` die Kamera hineinfährt (arm, auge, bauch, bein, brust, kopf, mund, nase, ohr, stirn),
  `effekt` (dampf, grummeln, hitze, kaelte, klopfen, licht, noten, schmerz, schreck, schweiss, schwindel, staub, traenen, zzz). Ohne Angabe gilt, was zur Lage passt.
- Phasen wie beim Schnitt-Baukasten unten: `zeigen` {teil}, `fluss` {von, nach, teilchen}, `bewegen` {teil, bewegung}, `wandeln` {teil, farbe}, `zuenden` {teil}. Die Teile je Innenbild stehen in `koerper.INNEN[…]["teile"]`,
  eigene Teile über `teile` (zusätzliche Formen auge, band, blutzelle, bogen, darm, fresszelle, gehirn, haar, herz, knochen, leber, lunge, magen, muskel, nerv, schnecke, tropfen, virus, zahn; `"spaeter": true` = erscheint erst mit seiner ersten Phase), `teile_aus`, `leitungen`. Neue Teilchen: abwehr, bakterien, blut, botenstoff, duft, eisen, essen, gasblase, hormon, koffein, milch, saeure, salz, schaerfe, schall, schleim, schweiss, speichel, staub, traene, virus.
- Gut: 5 bis 6 Phasen, je 6 Schritte, `"langsam": true`; eine Frage, die jeder kennt („Warum …?“, „Was passiert, wenn …?“), am Ende eine Wendung („Es war nie heiß, es war ein Fehlalarm!“).
- Vorbilder `0010-kaffee` bis `0032-virus`. Vor dem Schreiben alle Titel in `pixelkoerper/` ansehen, kein Thema doppelt. Nicht schreiben: „Was passiert, wenn du die Luft anhältst“ (Fakten waren nicht belegbar).
  Freie Themen: Gähnen, blauer Fleck, Zahnweh, Niesen bei Licht, Jetlag, Durst, eingeschlafener Fuß, Rotwerden, Nasenbluten, Herzklopfen vor der Prüfung, Seitenstechen, Sodbrennen, Kitzeln, Erinnern, Farben sehen, Haarwuchs, Zähne putzen, Höhe.
- Prüfen: `python3 -m pixel.film check …` und `blatt …`, Bogen ansehen. Test: `tests/pixel_koerper_test.py`.

## Schnitt-Baukasten für neue Pixel-Welten (Stufe B, seit 18.12.2026, Julius' Plan „6 Kanäle“)

`"bühne": "schnitt"` in `pixel/schnitt.py`: das Innenleben kommt ganz aus dem Skript, ein neues Thema braucht keinen neuen Code.
`intro` wählt die Kulisse (`pflanze`, `motor`, `kuehlschrank`: Außen-Szene, Nahaufnahme, Schluss, Hintergrund und Vorlage-Teile).
`teile` ändert oder ergänzt Teile (`id`, `form` aus `schnitt.FORMEN`, `pos` [x, y], `groesse` [b, h] im Bild 360x640, `farbe` Name oder #rrggbb),
`teile_aus` blendet Vorlage-Teile aus, `leitungen` [[von, nach], [von, nach, "erst_hoch"]] zeichnet Rohre/Adern.
Ereignisse je Phase: `zeigen` {teil}, `fluss` {von, nach, teilchen}, `bewegen` {teil, bewegung}, `wandeln` {teil, farbe}, `zuenden` {teil}.
Beispiele `pixelschnitt/0001` bis `0003` (Photosynthese, Viertaktmotor, Kühlschrank). **`pixelschnitt/` wird nicht hochgeladen**, die Kanäle
für Natur und Technik kommen erst mit Stufe D (nach dem 28.12.). Prüfen wie immer mit `python3 -m pixel.film check|blatt|render`. Test: `tests/pixel_schnitt_test.py`.

## Bild-Stile für Pixel-Videos als Lern-Test (seit 18.12.2026, Julius: „besser erkennen, mehrere Stile, als Lern-Ding“)

Alle Pixel-Videos (Haut, Tier, Schnitt) gibt es in vier Stilen (`pixel/film.py` `STILE`, Skript-Feld `"stil"` optional): `klassisch` (wie bisher),
`klar` (dunkle Kontur, kräftigere Farben, Text auf Balken, doppelt große Beschriftung), `hell` (weiche Farben), `neon` (leuchtende Linien).
Gleicher Inhalt, nur andere Optik, bei jedem Rendern gleich. **Skripte schreiben sich nicht anders, `stil` nicht eintragen**: die App wählt selbst
(`pixelkoerper.choose_stil`: erst jeder Stil einmal, dann Thompson nach Aufrufen pro Tag, jedes 8. Video testet trotzdem), speichert `stil` am Upload
(`relax.json`) und zeigt „Bild-Stil“ mit „x % sicher“ im Reiter Pixelkörper. Alte Uploads ohne `stil` zählen als klassisch. Deutsch und Englisch
bekommen denselben Stil, bewertet wird das deutsche Video. Ca. 5.1. ansehen: liegt ein Stil mit mind. 4 bewerteten Videos klar vorn (80 % sicher),
Julius sagen. Test: `tests/pixel_stile_test.py`.

## Opus-5.5-Paket: Stadt- und Pixel-Videos (seit 17.12.2026, Julius' Wunsch)

Julius 17.12.: „für unsere In-this-town-Videos und Pixel-Art-Videos bitte nimm einfach alles, was dir hilft“ (Paket awesome-opus5-5-videos,
MIT, 703 Prompt-Texte zu Code-Videos, keine Videos, kein Code). Nur Ideen übernommen, eigener Code, keine fremden Figuren, Marken oder Texte.

- **Pixelkörper** (`pixel/film.py`): Figuren laufen in Sprite-Schritten (Pose 12-mal pro Sekunde, `SPRITE_FPS`, Bild weiter 30 fps),
  Funken mit Farbstufen beim Kontakt und bei jedem harten Zoom (`funken`, fest gezogen, gleiches Bild bei jedem Rendern),
  kein Standbild über 0,6 s (Nahaufnahme und Schluss fahren langsam ins Bild). **Prüfblatt:** `python3 -m pixel.film blatt skript.json bild.png`
  macht einen Kontaktbogen (alle 0,5 s) und misst längstes Standbild und gleiches Bild bei zweitem Rendern (Fehlercode, wenn etwas nicht passt).
  Für die tägliche Aufgabe: nach `check` auch `blatt` laufen lassen und den Bogen ansehen.
- **In dieser Stadt:** Ideen-Bank `docs/stadt-ideen.json` (12 neue Regeln mit Liebling und Wendung, Anstoß je aus einem Prompt).
  **Tägliche Aufgabe:** für neue Stadt-Skripte (DE und EN) zuerst eine freie Idee von dort nehmen und danach `"skript"` / `"skript_en"` eintragen.
  Neue Prüfung `hookcheck.stadt_tips` „roter Faden“: das, was die Ich-Figur liebt, taucht als Gegenstand in mind. 3 Szenen auf (Anfang, Ärger, Auszahlung).
  Neu: `seed/0469` (Töne), `seed/0470` (Papierflieger), `seed-en/0015`, `0016`. Test: `tests/stadt_ideen_test.py`, `tests/pixelkoerper_test.py`.
- **Nicht übernommen (ehrlich):** Gegenstand, der über den Schnitt an derselben Stelle bleibt, und Schnitte genau auf dem Musik-Schlag in der Blockwelt
  (Stadt-Videos schneiden nach der Stimme, das wäre ein größerer Umbau in `cartoon/web`). Erst nach den Zahlen der neuen Stadt-Skripte.

## Täglicher Shorts-Nachschub: Mix seit 14.11.2026 (Julius' Entscheidung)

Diese Regel ist neuer als der Text der täglichen Skript-Aufgabe und gilt vor ihm.
Die Zahlen auf YouTube zeigen: Erklärvideos laufen deutlich besser als Einzel-Mystery
(Erklärvideos im Schnitt ca. 560 Aufrufe, Mystery seit 11.11. ca. 210).

## Mehr Dranbleiben: Ideen aus dem Paket claude-animation-skills (seit 09.12.2026, Julius' Wunsch)

Julius 09.12.: „verbessere unsere Videos mit dem Skill, damit Leute sie wirklich anschauen, runter auf 5 Videos am Tag, und schau mehr bei anderen ab.“
Paket von Artem Novitckii (MIT), nur Ideen übernommen, kein Code (zach-d-films und stick-figure sind unsere Art Videos, die anderen Skills sind Diagramm-/Karten-Animationen und passen nicht zu Shorts).

- **Gebaut:** kurzes Abdunkeln (ca. 0,5 s) auf dem Wendepunkt der „Wahren Geschichte“, wenn das Licht auf Nachtblau kippt (`main.js`, `SHOTS[].nacht`). Nur Format „wahr“.
- **Regeln für jedes Skript (Schreiben):** erstes Bild schon in Aktion, kein Anlauf; alle 2 bis 4 s neues Bild; der Satz mit dem Mechanismus bekommt den längsten Shot;
  Schlüsselwörter kleingeschrieben und kurz (1 bis 2 Wörter pro Untertitel); Gesichter und wichtige Gegenstände nie in der unteren Untertitelzone; jede Zahl mit Quelle.
- **Noch nicht gebaut (ehrlich):** Zeitlupe auf dem Aufprall, roter Kraft-Ring bei Aufprall, Whip mit Bewegungsunschärfe in allen Formaten, Kamera-Gleitfahrt. Erst nach den ersten Zahlen der Wahren Geschichte (ca. 28.12.).
- **Von anderen lernen:** `docs/vorbilder.json` und `docs/trends.json` vor dem Schreiben lesen. Julius hat am 09.12. abends das GitHub-Secret `YT_API_KEY` angelegt, der Radar wächst damit bis 1.000 Kanäle (läuft sofort, sobald der Schlüssel neu ist: `trends.due(..., key)`).
  **Format der Top-Shorts** (seit 09.12., Julius: „die Formate und alles, was das Video macht, für unsere Videos lernen“): `trends.details` holt über videos.list Länge, Likes, Kommentare und Tags der Videos der Woche (nur Zahlen, nichts heruntergeladen), `trends.json` → `format` (Sekunden Top gegen alle, Längen-Gruppen mit Faktor, Kommentare/Likes pro 1.000 Aufrufe) und Hinweise. **Für die tägliche Aufgabe:** Wortzahl der Skripte an `format.sekunden.top` ausrichten (ca. 2,5 bis 3 Wörter pro Sekunde, Stadt/Wahr ca. 4), wenn eine Längen-Gruppe mit Faktor ≥ 1,2 vorn liegt, diese Länge bevorzugen. Schnitt- und Bildstil fremder Videos lernen wir nur, indem Julius ein Video nennt und Claude es beschreibt (keine fremden Videos laden). Bisheriger Befund: Vorbild-Titel im Schnitt 6 Wörter (wir 8), Top-Videos enden öfter mit Emoji (100 % gegen 48 %), „Aussage/Fakt“ läuft schwach (0,6×).

## Englischer Kanal „Tiny Town Tales“ (seit 13.12.2026, Julius' Wunsch)

Julius 13.12.: Der englische Kanal soll den „In this town“-Look bekommen, dazu Banner, Wasserzeichen und Beschreibung. Name: **Tiny Town Tales** (Config `en_name`).

- `en_brand.py` zeichnet Banner (2560x1440), Profilbild, Wasserzeichen und Kanaltext selbst (Pillow, bunte Stadt, Rundkopf-Figur in blauer Jacke). `server.en_apply_branding` setzt Banner, Wasserzeichen,
  Beschreibung und Stichwörter einmal von selbst, sobald der EN-Kanal verbunden ist (`en_worker`, Marker `branded` in `en.json`); Knopf/Endpunkt `POST /api/en/branding` (optional `name`) baut neu.
  **Name und Profilbild nur von Hand in YouTube Studio** (Profilbild aus `en-brand/en-profil.png` bzw. `/mnt/project-files/auto-youtube/en-kanal/`).
- `en.next_script` und `en.waiting` nehmen **nur noch** `"format": "stadt"` (Julius 13.12.: „nur In this town“); andere Skripte in `seed-en/` bleiben liegen. Block-Look mit Rundkopf kommt von `en.block_look`.
- **Tägliche Aufgabe:** für den EN-Kanal bevorzugt „In this town“-Skripte nach `seed-en/` (Vorlage: noch nicht benutzte deutsche Stadt-Skripte in `seed/`, `"quelle"` setzen, neu auf Englisch schreiben). Höchstens 2 am Tag, solange weniger als 6 ungesendete da sind.
- Test: `tests/en_brand_test.py`.
- **Lernsystem (seit 13.12.2026, Julius: „auch das neue Lernsystem beim englischen Kanal und den anderen Kanälen“):** `en.choose_look` lernt jetzt auch Schnitt-Rhythmus
  und Thumbnail-Variante (A/B, `server.upload_en` setzt die gewählte, nur angenommene zählt, `en.record`), `en.learn_rows` zeigt beides plus Video-Stil und Dopamin-Loop.
  Clipi (`clips.learn_choice`) nimmt wie alle anderen das Thompson-Verfahren (`learn.choose`) statt „3 von 4“. Wissen und Quiet Corner nutzten es schon. Test: `tests/en_lernen_test.py`.

## Scroll-Test: zehn Zuschauer vor dem Posten (seit 12.12.2026, Julius' Wunsch)

Julius 12.12.: „kannst du das mit einbauen und die Videos besser machen“ (Skill „scroll-test“: Skript Sekunde für Sekunde an zehn
gedachten Zuschauern testen, jeder sagt, wann er wegwischt und warum). Nur das Vorgehen übernommen. **Gilt für jedes neue Short-Skript
in `seed/`, `seed-en/` und `wissen/`** (lange Videos nicht).

- `scrolltest.py` spielt das Panel mit festen Faustregeln: 3 ideale, 3 aus der Nähe, 2 zufällige Wischer, 1 Skeptiker, 1 Fan,
  Zeitleiste ca. 2,7 Wörter pro Sekunde (Stadt/Wahr 4). Ausgabe: weg bis 3 s, bis 10 s, bis zum Ende, Median, Gründe (3+ Zuschauer = Befund) mit Fix.
  `hookcheck.py` zeigt die Kopfzeile und die Befunde mit „· Scroll-Test: …“ (zählt nicht zur Note).
- **Ziel je Skript: höchstens 2 von 10 weg bis 3 s, mindestens 6 von 10 bis zum Ende.** Sonst umschreiben und neu prüfen.
- **Dazu spielt Claude die zehn selbst** (wie im Skill): `python3 scrolltest.py --rollen seed/X.json` gibt Zeitleiste und Rollen.
  Jede Rolle allein und nicht nett (wer bei Sekunde 2 gehen würde, sagt 2), dann als Moderator zählen und die Top 3 Fixes einbauen.
  Die Faustregeln sehen nur Muster, die Rollen sehen den Inhalt (langweiliges Thema, unklares Bild, Witz zündet nicht).
- **Ehrlich:** Probe mit gedachten Zuschauern, keine Vorhersage der Aufrufe. Gegenprobe am 12.12. mit 127 gesendeten Shorts:
  Panel „7 bis 10 bleiben“ Median 890 Aufrufe, „4 bis 6“ 758, „0 bis 3“ 698 (schwacher, aber gleich gerichteter Zusammenhang, r ≈ 0,18).
  Am deutlichsten trafen die Haken-Gründe: schwache erste Wörter 518 gegen 847, Einstieg als bloße Feststellung 604 gegen 843.
- **Nach dem Posten** (Schritt aus dem Skill): Lernmerkmal „Scroll-Test (Panel)“ unter „Was am besten funktioniert“ vergleicht
  die Gruppen mit echten Aufrufen. Ca. 28.12. ansehen: Passt das Panel nicht (schwach läuft besser), die Regeln in `scrolltest.PANEL`
  nachstellen und Julius sagen. Test: `tests/scrolltest_test.py`.
- 12.12. damit schon verbessert: die 14 schwächsten ungesendeten Blockwelt-Skripte und `wissen/0001`, `0004`
  (vorher im Schnitt 1,6 weg bis 3 s und 2,1 bis zum Ende, nachher 0 und 6,3; gleiche Fakten, nur Haken, Schleifen, Schlüsselwörter, Loop, `frage`).

## Offene Schleifen: niemand soll wegwischen (seit 11.12.2026, Julius' Wunsch)

Julius 11.12.: „kannst du beim Skript schreiben das mit rein packen, dass die Leute nicht wegdrücken können“ (Paket claude-open-loops:
das ist ein Aufgaben-Merker für Claude, kein Video-Skill; übernommen ist nur das Prinzip „offene Schleife“). **Gilt für jedes neue Skript
in `seed/`, `seed-en/` und `wissen/`.**

- **Satz 1 oder 2 öffnet eine Schleife:** eine Frage oder Lage, deren Antwort erst hinten kommt (Frage, Paradox, Regel, „Bis heute …“).
- **Stapeln:** Bevor die erste Schleife zu ist, öffnet sich in der Mitte (bis ca. 65 %) die zweite („Aber dann …“, „Doch das Seltsamste …“,
  „Das Schlimmste kommt erst …“). So gibt es keinen Satz, nach dem man „fertig“ ist.
- **Antwort spät:** In den ersten ca. 40 % kein „weil“, „denn“, „deshalb“, „der Grund“: vorn zeigen, was passiert, warum erst ab ca. 60 %.
- **Nur ehrliche Schleifen:** Alles, was versprochen wird, kommt im selben Short. Kein „Teil 2“, kein „im nächsten Video“, kein Clickbait.
- **Letzte Schleife bleibt offen:** Loop-Ende (siehe Dopamin-Loop), der letzte Satz führt in den ersten zurück.
- `hookcheck.py` meldet das mit „· Offene Schleife: …“ (`viral.schleifen_tips`, zählt nicht zur Note). Vor dem Commit beheben. Test: `tests/schleifen_test.py`.

## Stadt-Woche: 07. bis 13.12.2026 nur „In dieser Stadt …“ (Julius' Entscheidung vom 06.12.2026)

Julius 06.12.: „Können wir bitte für eine Woche komplett auf In-this-town-Videos umsteigen und schauen, ob es funktioniert.“
**Gilt in dieser Woche vor der 5-Plätze-Tabelle weiter unten.** Ab 14.12. wieder der normale Mix.

- **Seit 09.12. wieder 5 Videos am Tag (Julius: „wir sollten wieder runter auf 5 Videos am Tag“), Sendezeiten und Grenze aus der Config; 5 Stadt-Skripte am Tag statt 10. Der Rest dieses Punkts ist der alte Stand (06.12.).**
- **10 Videos am Tag (Julius 06.12. 23 Uhr: „die ganze Woche 10 Videos am Tag bis Sonntag 20 Uhr, dann schauen wir, wie es läuft“):**
  vom 07. bis 13.12. jeden Tag 10 Sendeplätze um 11 bis 20 Uhr (`learn.STADT_HOURS`, `store.hours_for`, Grenze `store.shorts_cap`),
  alle Blockwelt. Danach gelten wieder die Zeiten aus der Config (5 am Tag). Ein langer Stadt-Short rendert auf dem Server ca. 2 Stunden,
  die App rendert rund um die Uhr vor; fehlt ein fertiges Video, rendert sie zum Sendeplatz direkt.
- **Tägliche Aufgabe 07. bis 13.12.:** **10** Skripte (nicht 5), alle im Format „In dieser Stadt …“ (siehe Abschnitt dazu weiter unten: `"format": "stadt"`,
  `"niche": "Witz"`, Blockwelt, „Ich?“, „Huss. Huss. Huss.“, Zwischen-Haken, Loop-Ende).
  **Seit 06.12. spät (Julius: „die Videos müssen richtig gut werden, dass sie viral gehen können, benutze diese Skills“, Pakete
  viral-hooks-skill, create-viral-content, in-this-town, in-this-town-3d, in-this-town-story-skill, roblox-in-this-town; nur Ideen, kein Text,
  keine Beispiel-Regeln und keine Marken daraus): kleine ausgedachte Geschichten mit Regel, KEIN Fakt und keine Erklärung, ca. 40 bis 55 s.**
  Elf Takte (Wort-Anteil in Klammern, `hookcheck.py` prüft sie mit „·“ über `stadt_tips`):
  1. Regel: „In dieser Stadt [Regel].“ (höchstens 12 Wörter, Satz danach abwechseln: niemand / jeder / alle / nur …)
  2. Alltag unter der Regel (1 bis 2 Sätze, Bild-Gag) 3. „Ich? Ich …“: die Ich-Figur hat etwas Kleines, das sie liebt
  (ein Mensch oder Tier, das ihr wichtig ist, und gern Pflanzen/Garten), „Huss. Huss. Huss.“ darf als eigener Satz bleiben
  4. Ärger bei ca. 35 % mit „Bis …“ / „Eines Tages …“ 5. Es wird schlimmer, gern laut gezählt („Eins. Zwei. Drei.“)
  6. Satz einer anderen Figur (`"sagt": "zweite"`) 7. Idee bei ca. 64 % mit „Da wurde mir klar …“ 8. Wendung bei ca. 74 %
  (die Regel wird anders benutzt, nie Gewalt, niemand wird ausgelacht) 9. Auszahlung 10. „Jetzt …“ / „Heute …“: neue Normalität
  11. Loop: die Regel noch einmal, mit genau einer Änderung, offen ohne Schlusspunkt.
  160 bis 220 Wörter, 20 bis 24 Segmente (`cartoon.validate`: 6 bis 26, höchstens 240), 2 bis 4 `*Schlüsselwörter*`, `"ende": "loop"`,
  `"stimmung": "neugierig"`, Feld `frage`, Beschreibung endet mit „Eine ausgedachte Geschichte aus der Blockwelt.“, keine `quellen`.
  **Erkennungsfigur:** Die Ich-Figur ist immer blau (`"figur": {"farbe": "blau"}`), die erste Szene zeigt sie groß (`"kamera": "nah"`, Aktion, kein `steht`).
  Die App spricht Stadt-Shorts schneller (`cartoon.STADT_SPEED`, kurze Pausen) und lässt die Kran-Fahrt weg (Figur sofort im Bild).
  Vorbilder `seed/0451` bis `0457` (Schritte zählen, Lachhaus, Wolke, Psst, Pizza, Mütze, Rosenkohl) und `seed-en/0005` bis `0011`.
  Nicht nehmen: Regeln aus den Paket-Beispielen (Lüge macht kleiner, Feuer, Schneemann, Einfrieren, Leuchten, Akku, Gans …), „Roblox“,
  Spielfiguren, Marken, Tod, Horror, Augenfarbe. Ehrlich: ein Short rendert länger als bisher (ca. doppelt so lang wie 20 s).
  Keine anderen Typen. Jedes Thema und jede Regel nur einmal (vorher `seed/` nach „In dieser Stadt“ durchsuchen),
  Themen breit streuen (Sport, Tiere, Garten, Schule, Musik, Essen, Wetter, Familie). Die Ladung meldet „5 von 5 Regel/Countdown“:
  das ist diese Woche so gewollt.
- **App** (`learn.STADT_WOCHE`, `learn.stadt_woche`, `learn.is_stadt`): In der Woche gehen fertige Stadt-Shorts im Vorrat zuerst raus
  (`store.ready_items`), Stadt-Skripte werden zuerst gerendert (`store.planned_queue`), der Vorrat gilt erst als voll, wenn 6 Stadt-Shorts
  bereitliegen (`store.ready_full`). Fehlt ein Stadt-Skript, läuft der normale Mix weiter (kein leerer Sendeplatz). Horror-Stadt-Skripte bleiben pausiert.
- **Auch auf Englisch (Julius 06.12., Entscheidung „Beides“):** Hauptkanal bleibt deutsch, dieselben Witze laufen als „In this town …“
  auf dem EN-Kanal (`seed-en/0005` bis `0011`, `"quelle"` = deutscher Stadt-Short). Tägliche Aufgabe in der Woche: zu jedem deutschen
  Stadt-Skript höchstens 2 englische Fassungen am Tag nach `seed-en/` (Regeln aus „Englischer Kanal“ unten, Satz „In this town, nobody …“,
  „Me?“, „Until …“, „That's when I realized …“, „Now …“). `en.next_script` nimmt in der Woche Stadt-Skripte zuerst, `en.block_look` gibt Blockwelt
  auch auf Englisch Comic-Look und Dopamin-Loop. Untertitel: Apostroph bleibt, „i“ wird „I“ (`main.js` capText).
- **Comic-Stadt schöner (06.12. abends, Julius: „genau so schön, nicht so schlecht wie andere“):** bunte Häuser dicht an der Straße mit
  Fenstern, Türen und Bäumchen, helle Straße mit Gehweg, halb so viele Laternen; Gruppen und Zwei-Figuren-Szenen immer von vorn und so weit
  weg, dass alle ins Bild passen (drinnen als Schlange, Kamera nie durch die Wand); bei Tag kein Blick über die Schulter (Figur zeigte
  sonst den Rücken); „nah“ etwas weiter weg, Kopf ganz im Bild.
- **Auswertung ca. 14.12.:** Ø Aufrufe der Stadt-Woche gegen die Woche davor (gleiche 5 Plätze am Tag) und „Trend-Witz“ unter Video-Typ.
  Liegt die Stadt-Woche klar vorn, Julius vorschlagen, mehr davon im Mix zu behalten. Test: `tests/stadt_woche_test.py`.

## Test „neuer Look“: 10 Shorts am Tag bis Mittwoch (seit 13.12.2026, Julius' Wunsch)

Julius 13.12.: „einen Test machen bis Mittwoch, 10 dieser Videos jeden Tag in dem neuen Stil.“ Vom 13. bis 16.12. gelten `learn.TEST_LOOK`:
10 Sendeplätze am Tag (12 bis 21 Uhr), `store.shorts_cap` 10, alle Blockwelt im Rundkopf-Look (gemalte Welt). Danach wieder die Config (5 am Tag).
Dafür liegen genug Blockwelt-Skripte in `seed/`, die tägliche Aufgabe muss nichts Zusätzliches schreiben. Ca. 17.12. Ø Aufrufe der 3 Testtage gegen die Woche davor ansehen und Julius sagen.
Test: `tests/test_look_test.py`.

## Rezept „Wahre Geschichte“ im Stil von Rick's Clips (ab 14.12.2026, Julius' Entscheidung vom 08.12.2026)

Julius 08.12.: Beim Schreiben und Bauen immer dieses Rezept beachten (wahre Geschichte, jemand tut etwas, das dumm aussieht, Physik oder
Geschichte geben ihm recht, wie der Golfball mit Dellen) und „richtig gut aussehen wie @RicksClips3000“, gelernt aus zwei Anleitungs-Videos
(Mr omi „How to Make Viral Animated Shorts Using Claude“, Mr Quad „How I Cracked the Viral Rick's Clips Shorts“). Nur Art und Regeln
übernommen, keine Themen, Texte, Figuren oder Bilder von Rick's Clips, kein Google Flow, keine Bezahl-Videomodelle.
**Gilt ab 14.12. (nach der Stadt-Woche) vor der 5-Plätze-Tabelle unten: Platz 5 (Fakten-Short) wird jeden Tag eine Wahre Geschichte.**
Vor dem 14.12. sendet die App solche Skripte nicht (`learn.WAHR_START`, `store.paused`).

- **Skript-Felder:** `"format": "wahr"`, `"niche": "Erklären"`, `"welt": "block"`, `"stimmung": "neugierig"`, `"dauer"` (30, 45 oder 60,
  reihum nach der Zahl der schon geschriebenen Wahre-Geschichte-Skripte, `learn.wahr_dauer_next`; Lernmerkmal „Wahre Geschichte: Länge“),
  `"wahr": {"fakten": [...], "erfunden": [...]}` (intern trennen: was belegt ist und was nachgespielt/ausgedacht ist), `quellen` (mind. 2,
  jede Zahl, jedes Jahr und jeder Name per Web-Suche mit zwei Quellen geprüft, sonst weglassen), `frage`, `thumb_text`, 2 bis 4 `*Schlüsselwörter*`,
  Beschreibung mit „Wahre Geschichte in der Blockwelt“ und „Szene nachgespielt, Figuren und Sätze ausgedacht, die Fakten sind echt.“
  `"figur"` immer mit fester Beschreibung (Farbe, Mütze …) und `"figur_text"` (ein Satz, gleich im ganzen Video).
- **Ablauf (Formel der Vorbilder, 14 von 20 Hits so):** 1. Erster Satz = konkrete, seltsame Handlung als Paradox, keine Frage, kein Intro
  („Vor 150 Jahren hämmert ein Golfer absichtlich Dellen in seinen neuen Ball.“). 2. Steigern (andere lachen, eine Figur sagt den Einwand mit
  `"sagt": "zweite"`, es wird noch verrückter). 3. Zwischen-Haken („Aber dann …“). 4. **Wendepunkt bei ca. 60 % mit „Siehst du, …“**
  (dort kommt der echte Grund, Physik oder Geschichte, mit echter Zahl). 5. Auszahlung. 6. **Letzter Satz = Pointe**, die nachwirkt
  (kein Loop nötig, das Rezept geht hier vor dem Dopamin-Loop).
- **Shots:** ein Segment = ein Shot, 4 bis 6 s, **eine klare Aktion** (Figur mit `aktion`, nie nur `steht`; sonst `objekt`/`modell`),
  1 bis 3 kurze Sätze, höchstens 24 Wörter. Wörter: 30 s = 95 bis 120, 45 s = 140 bis 170, 60 s = 185 bis 225 (gesprochen schnell
  wie die Vorbilder, ca. 4 Wörter pro Sekunde, `cartoon.STADT_SPEED`, kurze Pausen). Shots: 30 s = 5 bis 8, 45 s = 8 bis 11, 60 s = 10 bis 15.
- **Licht folgt der Geschichte:** warm und hell beim Aufbau, ab dem Wendepunkt alle Szenen mit `"licht": "nacht"` (tiefes Nachtblau).
- **Look (App, nichts im Skript nötig):** Figuren mit großem weißem Rundkopf, dünnen Armen und Beinen, ca. 3,5 Köpfe hoch, runde Hände
  (`cartoon.head_style` → `PLAN.kopf`, `block3d.js` ROUND), dicke schwarze Comic-Kontur auf der 3D-Welt, Hintergrund oben und unten weich
  (Blick geht zur Figur). Gelernt aus den Videos, aber noch nicht eingebaut (größere Umbauten, erst nach den ersten Zahlen): Kamera gleitet
  statt zu schneiden, sprechende Münder, gemalte Holz-/Stein-Texturen, mehr Häuser und Dinge im Hintergrund.
- **Gemalte Welt im Stil der 3D-Technik-Shorts (seit 12.12.2026, Julius: „kannst du diese Videos selbst nachbauen“, Vorbild Segment Zero,
  Kauf des Pakets abgeraten):** Für Figuren mit Rundkopf (`ROUND` in `block3d.js`) draußen gemalter Boden aus Erde und Gras (`paintTex`),
  viele kleine Dinge im Bild (Steine, Grasbüschel, Blumen, alter Holzzaun, runde Bäume, `szProps`), schlanke Figuren mit Jacke, Gürtel und Schuhen,
  Hüte `helm` und `zylinder`, Baumstumpf statt Pixel-Sockel, Kamera gleitet seitlich. Nur die Art übernommen, alles selbst gebaut.
  Für Kriegs- und Arbeitsgeschichten passt `"figur": {"hut": "helm"}`. Noch offen: sprechende Münder, Gräben und Häuser als eigene Orte.
  **Figuren und Bilder im selben Stil (12.12.2026, Julius: „die Figuren an den Stil anpassen, die Sticker und Bilder sollten auch alle den Stil haben“):**
  Kleidung aus gemaltem Stoff (`cloth` in `block3d.js`: gedämpfte Farbe, Pinselstriche, Falten), Jacke mit Kragen, Knopfleiste, drei Knöpfen und Gürtelschnalle,
  Mütze mit Krempe, runde Haufenwolken statt Block-Wolken. Alle Emoji im Video (Gegenstände, Sticker, 2D-Szenen) zeichnet `scenes.js` `paintedEmoji`
  gemalt: weniger grelle Farben, Pinselstriche, Licht von oben links, dicke dunkle Kontur. Gilt nur für Rundkopf-Videos (`PLAN.kopf === 'rund'`), im Skript ist nichts nötig.
- **Mehr Szenarien, verschiedene Figuren, Tiere (seit 12.12.2026, Julius: „Figuren unterschiedlich, auch Typen, Flugzeug mit einem Sitzen drin, Tiere, ein bisschen voller“):**
  Nur Rundkopf-Videos. **Bitte in jedem Wahre-Geschichte-Skript nutzen**, damit nicht jede Szene gleich aussieht:
  - `"figur"` (oben oder im Segment, auch `zweite`): `"beruf"` (pilot, arzt, koch, bauer, soldat, matrose, kapitaen, forscher, arbeiter, lehrer,
    sportler, koenig, erfinder: setzt Kleidung und Hut), `"haare"` (keine, kurz, lang, locken, zopf, dutt), `"haarfarbe"` (braun, schwarz, blond,
    rot, grau, weiss), `"bart"` (schnurrbart, vollbart), `"brille": true`, `"statur"` (schlank, kraeftig, gross, klein, kind), `"kleid": true`.
    Neue Hüte: pilot, koch, stroh, bauhelm, tropenhelm (dazu matrose, kapitaen, krone). Farbe/Hut im Segment gehen vor dem Beruf.
    Die Hauptfigur bleibt im ganzen Video gleich (`figur_text`); Nebenfiguren in `zwei`/`gruppe` sehen von selbst alle anders aus.
  - **Sitzen im Fahrzeug:** Szene `modell` mit `"sitzt": true`, Modelle `doppeldecker` (offenes Cockpit, Propeller dreht), `auto` (wird zum Cabrio),
    `traktor`, `kutsche` (mit Pferd), `fahrrad` (tritt), `ruderboot` (rudert, `"ort": "meer"`), `schiff` (steht an Deck). Mit `"bewegung": "faehrt"`
    oder `"hebt_ab"` fährt/fliegt die Figur mit. Das große Passagierflugzeug `flugzeug` hat keinen Sitzplatz.
  - **Tiere:** `"tiere": ["hund", {"art": "kuh", "aktion": "grast"}]` (höchstens 5: hund, katze, kuh, schaf, pferd, schwein, ziege, huhn, ente, vogel;
    Aktion steht, laeuft, grast, pickt, fliegt) stellt sie neben die Figuren. Draußen (feld, dorf, wiese, wald …) stellt die App von selbst Schafe,
    eine Kuh, Hühner, Vögel, 2 Leute und einen Hof in den Hintergrund; `"tiere": []` bzw. `"leute": 0` schaltet das für die Szene ab.
  - Gut: je Video 2 bis 3 verschiedene Orte und mindestens eine Szene mit Fahrzeug, Tier oder Beruf, die zur Geschichte gehört (Pilot im Doppeldecker,
    Bauer mit Kuh, Koch in der Küche). Nichts Erfundenes als Fakt ausgeben. Test: `tests/szenarien_test.py`.
- **Schauspiel der Figuren (seit 12.12.2026, Julius: „GitHub nach Repos durchsuchen, die die Videos besser machen“):** Ideen (kein Code) aus den
  MIT-Repos `fahniazz/claude-shorts-skills` (cartoon-3d-short) und `luispablovillasenor-afk/shorts-animados-claude`. Nur Rundkopf-Videos, im Skript nichts nötig:
  jede Figur blinzelt für sich (alle ca. 3 s), der Mund bewegt sich, wenn die Figur selbst spricht (`"sagt"`), alle atmen (nie ganz still),
  Posen kommen mit kurzem Ausholen und ca. 28 % Überschwingen (`popK`), Nebenfiguren reagieren etwas später, Staubwolken beim Rennen und nach dem
  Sturz (`puffs`, nur draußen), Kamera bei `faellt` folgt dem Sturz, die seitliche Kamerafahrt bremst nach ca. 0,9 s ab und steht dann fast still
  (Vorbilder: ca. 80 % der Bilder ruhig). Darum in Wahre-Geschichte-Skripten gern `"sagt"` für Figurensätze und `rennt`/`faellt` nutzen, wo es passt.
  Noch nicht gebaut (größer): Blick führt (Augen zuerst), Gesichtsausdrücke wechseln weich.
- **Ideen aus der Repo-Suche (seit 12.12.2026, Julius: „füge die Repos zu den Videos hinzu, die was bringen“):** Liste aller 155 geprüften Repos
  in `/mnt/project-files/auto-youtube/repo-suche/alle-repos-musik-stimme-zusammen.md`. Nur Ideen, eigener Code, nur Rundkopf-Videos, im Skript nichts nötig:
  **Mundformen nach den Lauten** (Idee Rhubarb Lip Sync / lipsync-engine): wenn eine Figur selbst spricht (`"sagt"`), formt der Mund die Laute aus dem Text
  (M/B/P zu, F/W mit Zähnen, E/I breit, A weit, O/U rund, zwischen den Wörtern Ruhe; `visemeAt`, `mouthShape` in `block3d.js`).
  **Warme Lichtstrahlen** von der Sonne draußen am Tag (`kinoPost`, aus bei `"licht": "nacht"` und drinnen).
  **Keine Sticker mehr (12.12.2026 abends, Julius: „diese Sticker … mag ich nicht ganz, wir brauchen da eine Alternative“):** Gegenstände (`objekt`) sind in Rundkopf-Videos
  eine gemalte 3D-Figur aus dicken Holzschichten (`cutout` in `block3d.js`), kein 2D-Bild mit Strahlenkranz mehr. Szene `objekt`/`raetsel`: der Gegenstand fällt im Bogen auf den Baumstumpf
  (drinnen auf einen Holztisch), federt, Staub, dreht sich langsam, die Hauptfigur steht daneben und zeigt darauf (`aktion` im Segment geht vor), bei `raetsel` ein gemaltes Fragezeichen darüber.
  In allen anderen Szenen hält die Hauptfigur den Gegenstand in der rechten Hand (gut mit `zeigt` oder `schlaegt`). Im Skript nichts nötig.
  Darum in Wahre-Geschichte-Skripten Figurensätze mit `"sagt"` schreiben, wo es passt. Test: `tests/repo_ideen_test.py`.
  Musik und Stimme aus der Liste: bisher nichts übernommen (eigene Musik in `audio.py`, Stimme Piper); Musik nur mit Lizenz je Titel.
- **Gemessene Werte aus `mromidev/claude-animated-shorts` (MIT, seit 12.12.2026, Julius: Repo-Nachschlag „einbauen“):** Repo von Mr omi zum Vorbild-Stil.
  Nur Zahlen übernommen, eigener Code, nur Rundkopf-Videos: blinzeln alle 0,9 bis 2,3 s, je ca. 4 Bilder (`BLINK_*`), kein Handkamera-Wackeln,
  Aufprall-Stoß (Kamera springt jedes Bild zur anderen Seite, ca. 7 Bilder, `kick`) beim Sturz (`faellt`) und wenn der Gegenstand auf dem Stumpf landet,
  Bild kippt beim Sturz um ca. 4,5 Grad (`ROLL`). Noch offen aus dem Repo: Tiefenunschärfe je Einstellung (nah stärker, weit scharf), Vordergrund-Dinge in ca. 1/3 der Shots.
- **Alle Blockwelt-Videos im Rundkopf-Look (seit 12.12.2026, Julius: „jedes unserer Videos, die wir posten, soll so aussehen“):** Die App setzt
  vor dem Rendern `look["kopf"] = "rund"` für jedes Skript mit `"welt": "block"` (Hauptkanal `server.py`, Englisch `en.block_look`), solange
  `rundkopf_alle` an ist (Standard, Schalter in Kanäle > Erweitert > „Look der 3D-Videos“, `store.rundkopf_on`). Damit gilt alles oben (gemalte Welt,
  Schauspiel, Holzfiguren statt Sticker, Mundformen) auch für Stadt-Shorts und alle anderen 3D-Videos; in der Stadt bleibt der Boden ungemalt (`PAINT`).
  Im Skript nichts nötig, `"figur": {"kopf": "wuerfel"}` behält den alten Würfelkopf. 2D-Strichmännchen und der Wissen-Kanal (flach) bleiben, wie sie sind.
  Darum gelten die Figuren-Felder (`beruf`, `haare`, `tiere`, `sitzt` …) jetzt für alle Blockwelt-Skripte. Test: `tests/rundkopf_alle_test.py`.
- **Themen:** wahre, belegte Geschichten aus Physik, Technik, Sport, Handel, Militär- und Alltagsgeschichte (nie Gewalt im Bild, kein Horror,
  keine echten lebenden Personen beim Namen), am besten eine, über die es noch keinen Short gibt (vorher per Web-Suche prüfen). Jedes Thema
  nur einmal (vorher `seed/` nach `"format": "wahr"` durchsuchen). Vorbild `seed/0468` (Golfball, 30 s).
- `hookcheck.py` prüft das Rezept mit „·“ (`hookcheck.wahr_tips`), `cartoon.validate` die Pflichtfelder. Test: `tests/wahr_test.py`.
- Ca. 28.12. „Wahre Geschichte (wirkt dumm, ist richtig)“ unter Video-Typ gegen den Fakten-Short davor ansehen und Julius sagen.

## Dopamin-Loop, lange Videos pausiert, Geschichten nach „Zwei Brote“ (seit 05.12.2026, Julius' Entscheidung)

Julius 05.12.: „Mache unsere Shorts so süchtig machend wie es geht, wir brauchen einen Dopamin-Loop, pausiere die langen Videos
und mache Geschichten nach dem Video von Zwei Brote.“ Grundlage ist die Auswertung vom 05.12. (lange Videos und Götter-Ausschnitte
1 bis 310 Aufrufe, Geschichten-Nachbau 854 gegen 553 eigene, Loop bei Erklärvideos 934 gegen 843). **Gilt vor allem darunter.**
„Süchtig machend“ heißt hier nur ehrliche Mittel: Neugier, Tempo, kleine Belohnungen, Loop. Keine falschen Versprechen,
kein „Teil 2“, keine Clickbait-Lügen, nichts, was die Zuschauer täuscht.

- **Lange Videos pausiert** (`lang_on`, Standard aus, Kanäle > Erweitert > Zeitplan, `store.long_on`/`store.long_per_week`):
  kein langes Video um 19 Uhr, kein Sonntags-Zusammenschnitt, keine „ganze Geschichte“ und keine Ausschnitte daraus.
  Skripte, Code und Daten bleiben. Quiet Corner, Sleep History, Einschlafgeschichten und der englische Kanal laufen weiter.
  **Tägliche Aufgabe: keine langen Cartoon-Skripte (`"laenge": "lang"`) und nichts nach `seed-long/` schreiben**, solange `lang_on` aus ist.
- **Dopamin-Takt in jedem Skript** (alle 5):
  - Erster Satz öffnet eine Frage oder Lage, die man aufgelöst sehen will (Erwartung).
  - Alle 2 bis 3 Sätze wird etwas eingelöst: eine geprüfte Zahl, ein *Schlüsselwort*, eine Wendung oder ein Satz einer Figur.
    `hookcheck.py` meldet mit „Dopamin-Takt“, wenn mehr als 3 Sätze am Stück nichts bringen (`viral.dopamin_tips`).
  - **Zwischen-Haken in allen 5** (nach ca. einem Drittel, „Aber dann …“, echte neue Wendung).
  - Auflösung im vorletzten Satz, **Loop-Ende in allen 5** (`"ende": "loop"`, letzter Satz offen, der erste vollendet ihn),
    auch bei Geschichten (z. B. letzter Satz „Und genau deshalb frage ich mich heute noch:“ vor dem Titel-Satz).
  - Kurze Sätze (5 bis 10 Wörter, Ø höchstens 11), 2 bis 4 `*Schlüsselwörter*` über das Video verteilt (sie füllen den Aha-Zähler).
- **Dopamin-Loop im Bild** (App, gelernt ab 06.12., `learn.DOPAMIN`, `look.dopamin`, Merkmal „Dopamin-Loop (Aha-Zähler, Loop-Naht)“):
  „an“ = oben rechts füllt sich bei jedem *Schlüsselwort* ein Punkt mit kurzem Ton (`make_short.aha_hits`, `main.js` ahaUI),
  bei Loop-Shorts zoomen die letzten 0,3 s ins Bild und die ersten 0,3 s kommen aus demselben Zoom (Neustart fällt kaum auf).
  „aus“ als Gegentest. Nichts im Skript nötig, zum Ausprobieren `"dopamin": "an"`. Ca. 20.12. ansehen, klar vorn: Julius sagen.
- **Neuer Übergang „durch“** (Push-through, Idee aus Julius' Paket „awesome-seedance-2.5-prompts-skills“, CC BY 4.0, nur die Idee):
  Kamera fährt tief ins Bild, die neue Szene zieht sich aus der Nähe auf. Wird wie die anderen Übergänge gelernt.
- **Geschichten nur noch als Nachbau von „Zwei Brote“** (`seed/0234-geschichte-zwei-brote.json`, 2.800 Aufrufe):
  Der Geschichten-Platz hat immer `"nachbau": "geschichte-zwei-brote"`. Aufbau: kleines Rätsel im Alltag, das sich jeden Tag
  wiederholt („Warum packt Mama mir jeden Tag zwei Brote ein?“), ein unauffälliges Detail in der Mitte, Wendung im vorletzten Satz,
  die alles in warmes Licht rückt. **Jedes Mal neue Figur, neuer Ort, neues Rätsel, neue Wendung** (nie dieselbe Geschichte mit anderen
  Namen, YouTubes Regel gegen Massenware). Vorher `seed/` nach `geschichte-zwei-brote` durchsuchen und keine Wendung doppeln.
- Aus den Paketen „anima“ (MIT, Bio-Grafiken) und „Dopamine“ (MIT, Coding-Skill) nur Ideen: jede Zahl mit Quelle, Vereinfachungen
  ehrlich benennen (anima), Erwartung gegen Ergebnis als Belohnung (Dopamine). Kein Code übernommen, keine Bezahl-Videomodelle (Seedance).
- Test: `tests/dopamin_test.py`.

## Shorts wie kleine Filme (seit 05.12.2026, Julius' Wunsch)

Julius 05.12.: „Unsere Videos sollen wie kleine Filme werden, mit schönem Licht, schönen Animationen, guter Musik, allem drum und dran.“
Vorbild war ein Reel über einen 3D-Erklärkanal (flache Figuren in 3D-Welt, Kamera steht nie still, schnelle Stimme, Untertitel Wort für Wort).
Aus Julius' Paketen (alle MIT: motion-graphics-skills, claude-3d-animated-shorts, claude-animation-skill, cinematic-3d-video,
claude-animation-skills) nur Ideen übernommen, kein Code, keine fremden Figuren, Welten oder Farben des Vorbilds.

- **Film-Licht im Kino-Look** (`cartoon/web/block3d.js` `filmFX`): weiches Leuchten der hellen Stellen (Bloom), Tiefenschärfe oben und unten
  (scharf ist, wer spricht), warmes Randlicht von hinten, Kran-Fahrt von oben in der ersten Szene, leichtes Handkamera-Schweben.
- **Kino-Look ab 06.12. für 4 von 5 Blockwelt-Shorts** (`learn.choose_kino`, jedes 5. „normal“ als Gegentest). Liegt „normal“ unter
  „Kino-Look (3D)“ nach mind. 5 Videos je Seite klar vorn, Julius sagen.
- **Filmmusik „film“** (`audio.film_music`, selbst erzeugt): Streicher-Fläche, Klavier, Pauke auf jedem Schnitt, Becken-Anstieg und
  Aufschwung auf der Auflösung. Läuft als dritte Variante bei Erklärvideos (neben Beat, Phonk) und Geschichten (neben warm), gelernt.
- **Story-Formel für Technik-Warum** (aus claude-3d-animated-shorts): 1. seltsame Tatsache als Frage, 2. kurzer Zusammenhang,
  3. eine Figur zweifelt mit einem lustigen Satz („Schief? Dann fliegt der Zug doch raus!“), 4. die andere antwortet stur,
  5. Zwischen-Haken („Aber in der Kurve …“), 6. die Physik mit echter Zahl, 7. der Zweifler merkt es selbst, 8. Loop-Ende.
  Vorbild `seed/0449` (Zugräder, Quellen drin). In den Technik-Skripten bevorzugt so bauen, Zahlen weiter mit zwei Quellen.
- **Bildregel:** In Blockwelt-Skripten keine flachen 2D-Szenen (`vergleich`, `zahl`, `liste`) mehr, wenn es eine 3D-Szene auch tut:
  sie reißen aus dem Film-Look. Lieber `objekt` mit kurzem `text` oder `modell`.
- **50 Runden Feinschliff (05.12. abends, Julius: „verbessere das Video für 50 Runden“):** Boden aus Pixel-Blöcken mit Grasbüscheln
  und Blumen (`pixTex`, `kinoTufts`), blauer Himmel mit goldenem Horizont, keine Bäume direkt vor der Kamera, Szenen `objekt`/`raetsel`
  stellen das Bild auf einen Steinsockel, beim Ankommen schwingt die Kamera kurz aus, in jeder Einstellung langsamer Zoom,
  große Ein-Wort-Untertitel mit gelben Schlüsselwörtern („1 zu 20“ bleibt zusammen), Ton in 44,1 kHz (`make_short.upsample`, vorher fehlte alles über 11 kHz).
- Test: `tests/film_test.py`.

## Comic-Stil für alle Blockwelt-Shorts (seit 05.12.2026 abends, Julius' Entscheidung)

Julius 05.12. nach den 6 Testvideos: „Benutze einfach den Comic-Stil und lass ihn 200 Runden durchlaufen.“
**Gilt vor dem Stil-Test und dem Kino-Look darunter.** `learn.choose_kino` gibt ab 06.12. immer `learn.STIL_FEST` („comic“) zurück,
die anderen Stile bleiben im Code (zum Ausprobieren `"kino": "neon"` usw.). Kein Gegentest mehr, das hat Julius so entschieden.

- Comic-Look in `cartoon/web/block3d.js`: Zellschattierung (`toon`, 3 harte Helligkeitsstufen), schwarze Kontur um alle Blöcke
  (`inkLines`, Rückseiten-Hülle plus Kanten, weit entfernte Dinge dicker, Grashalme, Lichtkegel, Glas und Himmel ohne),
  klarer blauer Comic-Himmel mit Block-Wolken, ruhiger Boden, keine Tiefenunschärfe, kein Sonnenglanz, kaum Vignette, kein Filmkorn.
- Neue Ideen für den Comic-Look an Standbildern prüfen (Draußen und drinnen), nie ganze Lichtkegel oder Glas mit Kontur.
- **Feinschliff 05.12. spät (Julius: „und jetzt noch die 200 Runden verbessern“, ehrlich ca. 18 Standbild-Runden):** flache Comic-Hügel in klaren
  Farben mit schwarzer Kammlinie statt Dunst-Bergen, Haufenwolken aus Blöcken, satteres Gras (helles Licht, kein Dunstband), kein Bloom und
  keine Staubpunkte, hinter Gegenständen ein gelber Strahlenkranz mit Kreis statt weichem Leuchten, leichte Rasterpunkte oben am Himmel.

## Stil-Test: 6 Video-Stile gegeneinander (seit 06.12.2026, Julius' Wunsch; am 05.12. abends durch „nur Comic“ ersetzt)

Julius 05.12.: „Mache zu jedem Stil ein Testvideo und lasse sie eine Woche auf dem Kanal laufen, dann sehen wir, welcher Stil am besten ist.“
Aus seinen Paketen nur Ideen (alle MIT): cinematic-3d-video (Looks „Neon night“, „Bright minimal“, „Golden hour“), claude-3d-animated-shorts
(Tinten-Umrisse auf 3D), claude-animation-skills („low-poly“ wie alte Konsolen). Kein Code, keine fremden Figuren oder Welten.
**Gilt vor „Kino-Look ab 06.12. für 4 von 5“ weiter unten.**

- Feld `kino` im Look trägt jetzt den **Video-Stil** (`learn.KINO_LOOKS`, Namen in `learn.STIL_NAMES`, Merkmal „Video-Stil (3D)“):
  `normal` (bisherige Blockwelt), `kino` (goldene Stunde, Film-Licht), `neon` (Nacht mit Cyan/Magenta-Licht, starkes Leuchten),
  `comic` (dicke schwarze Kontur um alle Blöcke, überall scharf), `retro` (grobe Pixel, wenige Farben mit Raster), `hell` (helle, ruhige Studio-Welt).
  Umsetzung in `cartoon/web/block3d.js` (`STIL`, `inkLines`, `retroFX`), nur Blockwelt, nie lange Videos.
- **Bis 13.12.2026 (`learn.STIL_TEST_END`) laufen alle 6 reihum** (gleiche Tage, gleiche Themen, fairer als ein Stil pro Woche),
  danach lernt die App (Thompson) und nimmt meist den besten. Ca. 14.12. unter „Was am besten funktioniert“ > „Video-Stil (3D)“
  mit Julius ansehen (je Stil nur ca. 5 bis 6 Videos, also nur klare Abstände ernst nehmen).
- Nichts im Skript nötig. Zum Ausprobieren `"kino": "neon"` usw. Test-Videos: `/mnt/project-files/auto-youtube/stil-test/`. Test: `tests/film_test.py`.

## 5 Shorts am Tag, dafür richtig gut (seit 04.12.2026, Julius' Entscheidung)

Julius 03.12.: „Lieber posten wir nur 5 oder weniger Videos, aber sie sollen gut sein.“ Dazu: immer Trends und Memes einbauen,
mehr 3D-Szenarien statt nur Zug, kleine Gespräche zwischen Figuren, nachbauen, was bei anderen läuft (Vorbild: 3D-Technik-Shorts
von „Segment Zero“), richtig gute Hooks (Paket „viral-hooks“) und alles täglich an die Trends anpassen.
**Diese Regel ist neuer als „8 Shorts am Tag“ und alles darunter. Wo unten „von 8“ oder „von 15“ steht, gilt die Zahl hier.**

- **App:** `max_shorts_day` 5, `block_per_day` 5, werktags 12, 15, 16, 17, 18 Uhr, Sa/So 11, 13, 15, 17, 18 Uhr (`hours_v13`).
  Dazu weiter das lange Video. Ca. 15.12. mit Julius vergleichen: Ø Aufrufe je Short vorher (8 am Tag) gegen nachher (5 am Tag).
- **Jeden Tag genau 5 Skripte** in `seed/`, bis ca. 12.12. alle Blockwelt (`"welt": "block"`, Beschreibung mit „Blockwelt“):

| Platz | Typ | Pflicht |
|---|---|---|
| 1 | Körper/Alltag-Erklärvideo („Was passiert, wenn du …?“ / „Warum …?“) | Gewinner-Nachbau (`"nachbau"`), Loop-Ende |
| 2 | **Technik-Warum** im Stil der 3D-Technik-Shorts (`"format": "technik"`, siehe unten) | Szene `modell`, kleines Gespräch, Loop-Ende |
| 3 | Erzählte Geschichte (`"niche": "Erzählung"`, warm) | Nachbau von „Zwei Brote“ (`"nachbau": "geschichte-zwei-brote"`), Loop-Ende |
| 4 | Trend-Witz („In dieser Stadt …“ oder ein Meme-Format aus dem Radar, `"niche": "Witz"`) | eigener Text, nie Horror, Loop-Ende |
| 5 | Fakten-Short oder Aktuell-Skript (`"niche": "Fakten"`, Zahl/Rekord/Irrtum) | Loop-Ende |

- **Trend-Ideen (ab 06.12.):** 3 der 5 mit `"trend"` (aus `docs/trends.json`), 2 ohne als Gegentest. Höchstens 1 Meme-Format am Tag.
- **Kleine Gespräche:** in ca. 3 der 5 Skripte 2 bis 4 Sätze, die eine Figur selbst sagt (siehe „Szene modell und Gespräche“).
- **Hooks (Paket „viral-hooks“, `hooks.py`):** Für jedes Skript `python3 hookcheck.py --formeln seed/X.json` ausführen, 3 erste Sätze
  schreiben (einer stoppt den Daumen, einer hält, einer frei), mit `python3 hookcheck.py --hooks seed/X.json "…" "…" "…"` vergleichen
  und den besten nehmen (`--nimm` trägt ihn gleich ein). Höchstens **2 von 5 mit derselben Hook-Art**, jedes Skript Viral-Note ≥ 8.
- Liegen in `seed/` schon mehr als **10** Skripte, die noch nicht in `docs/videos.json` stehen, den Tag auslassen.
- Lieber ein Skript weniger als ein schwaches. Alle Regeln weiter unten (Fakten prüfen, `frage`, `thumb_text`, 2 bis 4 `*Schlüsselwörter*`,
  Auflösung im vorletzten Satz, keine Doppelungen, kein Horror) gelten weiter.

### Szene `modell` und Gespräche (seit 04.12.2026, Vorbild 3D-Technik-Shorts „Segment Zero“)

Das Vorbild baut Maschinen in 3D und fragt „Warum kann X nicht …?“ / „Warum ist X so?“, oft mit einer Figur, die etwas Falsches
behauptet, und einer echten Zahl. Übernommen ist nur die **Art**, kein Thema, Bild oder Text.

- **Szene `modell`** (nur Blockwelt): `"modell": "zug" | "auto" | "flugzeug" | "rakete" | "schiff" | "kran" | "windrad" | "ampel" | "bruecke" | "ballon"`
  oder eigene Teile `{"teile": [{"form": "kiste|rolle|rad|kugel|kegel", "pos": [x, y, z], "groesse": [b, h, t], "farbe": "rot|…|#hex",
  "leuchtet": true}]}` (höchstens 60 Teile, Boden y = 0, Figur ist ca. 5 hoch, Nase nach +x).
  `"bewegung"`: steht, faehrt, dreht, hebt_ab, kippt, wackelt, schwebt. `"blick"`: schraeg, seite, vorne, hinten. `"kamera"`: weit, nah.
  Optional `"zweite"` (zweite Figur neben dem Modell). Die erste Szene bewegt sich (nicht `steht`). Vorbilder `seed/0439`, `seed/0440`.
- **Gespräche:** Segment mit `"sagt": "held"` oder `"sagt": "zweite"` (zweite nur in Szene `zwei` oder `modell` mit `zweite`).
  Die Figur spricht mit eigener Stimme, in der Blockwelt mit Sprechblase statt Untertitel. Höchstens 70 Zeichen, 2 bis 4 solche Sätze
  je Skript. Gut: Figur sagt den Irrtum („Eckige Fenster sehen doch moderner aus.“), der Erzähler widerlegt ihn; oder die Figur
  stellt die Frage, die der Zuschauer hat. Nie echte Personen, Marken oder fremde Figuren, nichts Gemeines.
- **Technik-Warum:** Titel als Frage, `"format": "technik"`, `"niche": "Erklären"`, 55 bis 70 Wörter, mindestens eine echte, geprüfte Zahl
  (zwei Quellen in `quellen`), die Beschreibung sagt „Szene nachgespielt, die Fakten sind echt.“ Themen aus Technik, Verkehr, Bauen,
  Raumfahrt und Alltag (Fenster, Kran, Brücke, Rakete, Schiff, Windrad …), je Thema nur einmal.
- **Kino-Look (ab 06.12.):** Die App gibt der Hälfte der Blockwelt-Shorts den Kino-Look (goldener Himmel, Dunst, Filmfarben) und lernt
  „Kino-Look (3D)“. Nichts im Skript nötig. Lernmerkmale dazu: „Figuren sprechen“ und „3D-Modell (Technik)“.
- Test: `tests/modell_test.py`.

## 8 Shorts am Tag (seit 28.11.2026, Julius' Entscheidung; seit 04.12. gilt „5 Shorts am Tag“ oben)

Julius hat am 28.11. zugestimmt: **8 Shorts am Tag plus das lange Video** auf dem Hauptkanal, **5 Strichmännchen und 3 Blockwelt**
(`block_per_day` 3, `max_shorts_day` 8, werktags 12, 14 bis 20 Uhr, Sa/So 10, 11, 13, 15 bis 19 Uhr, `hours_v11`).
Grund: Die Shorts hängen bei ca. 3.000 Aufrufen, und Uploads ab dem 11. am Tag bekamen kaum Testpublikum (Auswertung 20. bis 22.11.).
Weniger, dafür stärkere Videos. Das ersetzt die 15-Skripte-Regel vom 25.11. **Wo weiter unten „von 15“ steht, gilt die Zahl hier.**
Ca. 10.12. mit Julius vergleichen: Ø Aufrufe je Short vorher (15 am Tag) gegen nachher (8 am Tag).

### Kein Horror mehr (seit 03.12.2026, Julius: „bringt nichts, einfach Erklärvideos oder Fakten, aber kein Horror“)

Julius will außerdem Abwechslung und lustige Trends („nicht immer das Gleiche, auch mal Trends wie Huss Huss Huss“).
**Gilt vor allem, was weiter unten über Horror, Blockwelt-Horror, Gruseliges oder Mystery-Plätze steht.**

- **Keine Horror-Skripte mehr schreiben:** kein `"niche": "Horror"`, keine `"stimmung": "gruselig"`, keine Szenen `horror` oder `monster`,
  keine Augen im Dunkeln, keine Leute, die verschwinden. Der Horror-Platz der Tabelle wird ein **Trend-Witz**, der Mystery-Platz ein **Fakten-Short**.
- **Die App lässt alte Horror-Skripte liegen** (`store.paused`, Schalter `horror_on`, Standard aus, Kanäle > Erweitert > Zeitplan):
  `planned_queue` und der Vorrat (`ready_items`) überspringen `"niche": "Horror"`, gerenderte Videos bleiben liegen. Test: `tests/horror_pause_test.py`.
- **Fakten-Short** (`"niche": "Fakten"`, `"stimmung": "neugierig"`): eine Zahl, ein Rekord oder ein Irrtum, den jeder kennt,
  erster Satz die krasse Zahl oder Behauptung (nicht als Frage, die haben die Erklärvideos), 2 bis 3 überraschende, **geprüfte** Fakten
  zum selben Thema, Aha im vorletzten Satz. Zahlen nur mit Quelle (Web-Suche), sonst weglassen. Vorbild `seed/0438`.
- **Trend-Witz** (`"niche": "Witz"`): lustige Formate aus Trends, eigene Witze mit unseren Figuren, siehe „In dieser Stadt …“ unten.
  Der Trend-Radar (`docs/trends.json`, PR #126) liefert neue Formate; daraus nur das Format, nie Ton, Figuren oder Text übernehmen.

### Test „nur 3D“ (seit 28.11.2026 abends, Julius: „nur 3D-Blockvideos, nur zum Ausprobieren“)

**Bis ca. 12.12.2026 sind alle Skripte am Tag Blockwelt (seit 04.12. 5 statt 8)** (`"welt": "block"`, Beschreibung mit „Blockwelt“; `block_per_day` 8, `hours_v12`).
Die Tabelle unten gilt weiter für die Themen-Verteilung, nur die Spalte „Strichmännchen“ wird auch Blockwelt. Alte 2D-Skripte in `seed/`
bleiben liegen und laufen nur, wenn keine Blockwelt-Skripte mehr da sind. Nur Szenen schreiben, die in 3D gehen
(`figur`, `zwei`, `gruppe`, `horror`, `monster`, `objekt`, `raetsel`; höchstens eine 2D-Szene wie `vergleich` oder `akte` je Skript),
`tanzt` und `schlaegt` gehen nur hier. Kein Spiel-Chat bei „In dieser Stadt“-Skripten. Ein Short rendert ca. 1 Stunde, die App
rendert vor (`ready/`), also genug Skripte liegen lassen. Ca. 12.12. Ø Aufrufe 3D-Woche gegen die Wochen davor (2D + 3D gemischt, „Look 2D/3D“
unter „Was am besten funktioniert“) ansehen und Julius sagen, ob wir bei 3D bleiben.

Jeden Tag genau **8 Cartoon-Skripte** in `seed/`:

| Typ | Strichmännchen | Blockwelt | zusammen |
|---|---|---|---|
| Körper/Alltag-Erklärvideos („Was passiert, wenn du …?“ / „Warum …?“, Du-Perspektive, inkl. Aktuell-Skript) | 2 | 1 | 3 |
| Erzählte Geschichten (`"niche": "Erzählung"`, warm, siehe unten) | 1 | 1 | 2 |
| Fakten-Short (`"niche": "Fakten"`, seit 03.12. statt Mystery) | 1 | 0 | 1 |
| Trend-Witz „In dieser Stadt …“ (`"niche": "Witz"`, seit 03.12. statt Horror) | 0 | 1 | 1 |
| Vielfalt (Technik, Natur, Geschichte) | 1 | 0 | 1 |
| **Summe** | **5** | **3** | **8** |

Umrechnung der Regeln weiter unten auf 8 am Tag:
- Loop-Ende: **3 der 8** (1 Erklärvideo 2D, 1 Erklärvideo 3D, 1 Fakten-Short 2D).
- Gewinner-Nachbau: **2** (1 der beiden Geschichten, 1 Erklärvideo). Vorbild-Ideen: **1**. Aktuell-Skript: 1 (zählt zu den Erklärvideos).
- Nachbarthemen der Gewinner: 2 der 3 Erklärvideos. Hook-Art: **höchstens 3 von 8** gleich. Zwischen-Haken: ca. 4 der 8.
- Erklärvideos dürfen mit einer Frage anfangen, Fakten, Trend-Witz und Vielfalt fangen anders an (Zahl, „In dieser Stadt …“, mitten in der Handlung).
- Liegen in `seed/` schon mehr als 16 Skripte, die noch nicht in `docs/videos.json` stehen, den Tag auslassen (sonst staut es sich).

Seit 26.11.2026 laufen erzählte Geschichten täglich (der meistgesehene Short ist die Geschichte „Warum Mama mir zwei Brote einpackt“, 2.800 Aufrufe).

### Format „In dieser Stadt …“: seit 03.12.2026 lustig wie das Original (Trend „Huss Huss Huss“)

Vorbild ist das Trend-Meme „In this town …“ (Animation mit Blockfiguren vom 13.11.2026, daraus die Remixe „Huss Huss Huss“):
eine Figur erzählt, was alle in der Stadt machen, und dass sie selbst etwas Alltägliches übertrieben ernst nimmt, mit lautem Schnaufen.
Vom 28.11. bis 03.12. lief es bei uns als Gruselgeschichte (Vorbilder `seed/0389` bis `0391`, jetzt als Horror pausiert).
Nur das **Format** übernommen: keine fremden Töne oder Remixe (Content ID), keine fremden Figuren (auch kein Patrick aus SpongeBob),
keine Marken oder Spielnamen (kein „Roblox“ in Titel, Tags oder Text). `tanzt` und `schlaegt` gibt es nur mit `"welt": "block"`.

- **Jeden Tag 1 Skript** auf dem Trend-Witz-Platz: `"welt": "block"`, `"format": "stadt"`, `"niche": "Witz"`, `"stimmung": "neugierig"`.
  Kein `"chat"`, kein „Server“, „Spieler“, „Level“. Nichts Gruseliges, niemand verschwindet, keine echten Personen, niemand wird ausgelacht.
- Erster Satz beginnt mit **„In dieser Stadt …“** und sagt, was alle machen (höchstens 12 Wörter). Dann „Ich?“ und die übertriebene
  Hingabe an etwas Kleines, dazu als eigener Satz **„Huss. Huss. Huss.“** (unsere Stimme, Szene mit `tanzt`, `rennt` oder `jubelt`).
  Zwischen-Haken („Aber dann …“), im vorletzten Satz ein **echter, geprüfter Fakt** zum Thema als Pointe (so ist es auch ein Erklärvideo),
  letzter Satz kurz und trocken. 45 bis 75 Wörter, 2 bis 4 `*Schlüsselwörter*`, Feld `frage`, Tag `husshusshuss` in `tags`.
- Jedes Thema nur einmal (vorher `seed/` nach „In dieser Stadt“ durchsuchen), nie dieselbe Pointe. Vorbild `seed/0437`.
- Lernmerkmal **„Format „In dieser Stadt““** (`learn.features` → `stadt`) und Video-Typ **„Trend-Witz“** (`learn.video_type`).
  Liegt der Trend-Witz ca. 17.12. bei mind. 5 Videos klar vorn, Julius vorschlagen, mehr davon zu machen.

### Aktuell-Skript (seit 23.11.2026, Julius' Wunsch nach dem Video „20 NEW Faceless YouTube Niches“)

Das Video (One Person Business, Verkaufsvideo für eine Community, Einkommenszahlen nicht überprüfbar) nennt als wiederkehrende Muster:
Kanäle explodieren, wenn sie **auf aktuelle Nachrichten aufspringen**, **Was-wäre-wenn-/Survival-/Geschichts-Erklärer**
mit Animation machen, und **den deutschsprachigen Markt** bedienen (weniger Konkurrenz). Nicht kopieren, nur Muster nehmen. Darum:

- 1 von 15 Skripten pro Tag greift ein **aktuelles Ereignis dieser Woche** auf (Wissenschaft, Natur, Raumfahrt, Technik, Gesundheit, Wetter,
  Rekorde; keine Politik, keine Vorwürfe gegen echte Personen, keine Tragödien mit Toten). Vor dem Schreiben mit der Web-Suche
  **zwei unabhängige Quellen** prüfen, nur belegte Fakten verwenden, keine erfundenen Zahlen.
- Aufbau: Frage in Du-Perspektive zum Ereignis, Auflösung im vorletzten Satz.
  Im Skript `"aktuell": true` setzen (Lernmerkmal „Aktuelles Thema“ in der Zentrale vergleicht mit „zeitlos“).
- Titel mit dem Ereignis im Kern, aber ohne Clickbait-Lüge. Nach 10 Videos je Seite schauen, ob „aktuell“ klar vorn liegt, dann mehr davon.

Bei 15 Themen am Tag besonders auf Doppelungen achten (nie dasselbe Skript zweimal: am 21.11. lief „Der Schulbus …“ doppelt, das zweite bekam 1 Aufruf) (vorher `seed/` und `docs/videos.json` prüfen).
Lieber ein schwächeres Thema weglassen als eins doppeln oder Fakten erfinden; dann mindestens die 5 Blockwelt-Videos schreiben.

Die App hält den Mix selbst (seit 18.11.2026): Seit 25.11. sind wieder von 15 Shorts am Tag 5 Blockwelt (`block_per_day` in der Config,
Lernmodus wählt nur das Thema innerhalb des Looks). Weil ein Short auf dem Server ca. 1 Stunde rendert, rendert sie
in freien Minuten (auch nachts) bis zu 6 Shorts vor (`ready/`, Vorrat) und lädt zum Sendeplatz nur noch hoch.

`"vorrang": true` im Skript schiebt es in der Warteschlange ganz nach vorn (nur für „heute noch rausbringen“,
nicht in der täglichen Aufgabe benutzen).

- **Blockwelt-Horror (seit 03.12.2026 pausiert, siehe „Kein Horror mehr“):** ausgedachte Gruselgeschichten aus einer Spielwelt (leerer Server, Spieler ohne
  Namen, Chat-Nachrichten, Etage, die es nicht gibt …), `"chat"` in 2 bis 3 Szenen, Wendung am Ende.
  Vorbilder `seed/0199` bis `0201`.
- **Blockwelt-Mystery:** das echte Rätsel mit Blockfiguren nachgespielt (Fakten bleiben echt, nichts
  dazuerfinden), am Ende die offene Frage oder der überraschende Fund.
- **Blockwelt-Erklärvideo:** „du“ ist die Blockfigur. Meist Szenen `figur`, `zwei`, `gruppe`, `objekt`,
  `raetsel` (die werden 3D); höchstens eine 2D-Szene wie `vergleich` oder `akte`. Helle Orte
  (`feld`, `haus`, `buero`, `stadt`, `schule`, `labor`), `"stimmung": "neugierig"`, höchstens 1 bis 2
  kurze `"chat"`-Zeilen als Spiel-Gefühl. Aha-Moment am Schluss. Vorbild `seed/0205`.
- Gute Geschichte mit Wendung bzw. Aha-Moment ist bei allen Pflicht, egal welcher Look.
- Der erste Satz der Beschreibung enthält das Wort „Blockwelt“ (so erkennt man sie in `docs/videos.json`).
- Die Zentrale vergleicht unter „Was am besten funktioniert“ **„Look 2D/3D“** (`learn.world`) und,
  fairer, **„Look je Video-Typ“** (`learn.world_by_type`, z. B. „Horror · 3D“ gegen „Horror · 2D“),
  denn Erklärvideos heben sonst den Schnitt des Looks, in dem sie öfter laufen.
- Die Aufteilung 10 + 5 bleibt fest bis 30.11.2026. Danach je Video-Typ: Liegt ein Look in „Look je Video-Typ“
  bei mindestens 5 bewerteten Videos je Seite mehr als 30 % vorne, bekommt dieser Typ mehr von dem Look
  (der andere bleibt mit mindestens 1 pro Tag zum Gegentest). Bis Julius etwas anderes sagt.
- Keine Serien. Themen nicht doppeln (vorher `seed/` prüfen).
- Erster Satz = die krasse Situation oder Frage. Kein Intro, keine Begrüßung, ca. 22 s.

### Mehr Gewinner-Themen (seit 20.11.2026, Julius' Wunsch)

Stand 19.11. (öffentliche Aufrufe): Der Kanal hängt fast überall bei ca. 1.000. Vorne liegen **Themen über den eigenen Körper
und Alltag in der Du-Perspektive**: „Was passiert, wenn du tagelang nicht schläfst?“ (2.600, mit Abstand vorn), Gänsehaut (1.500),
Luft anhalten (1.300), die eigene Stimme auf Aufnahmen (1.300), Schlüssel/Rätsel (1.100), Aufzug (1.000), Cent vom Wolkenkratzer (1.000).
Darum von den 15 Skripten am Tag **4 bis 5 Nachbarthemen der Gewinner** (zählen zu den Erklärvideo-Plätzen oben, kein Extra-Skript):

- Körper, Sinne, Gehirn und Schlaf, jeder kennt das Gefühl: Müdigkeit, Koffein, Hunger, Durst, Kälte, Hitze, Stille, Dunkelheit, Träume,
  Gähnen, Schluckauf, Gänsehaut, Schwindel, Zeitgefühl, Gedächtnis. Beispiele: „Was passiert, wenn du eine Woche nichts trinkst?“,
  „Warum bekommst du Schluckauf?“, „Was passiert, wenn du nie wieder träumst?“.
- Aus dem Titel der Top 10 jeweils ein **neues** Nachbarthema bauen (nicht dasselbe Thema nochmal): gleiche Art von Frage, anderer Körperteil,
  Sinn oder Extremfall.
- Die übrigen 10 bis 11 bleiben Vielfalt (Mystery, Horror, Technik, Natur, Geschichte), damit der Lernmodus weiter testen kann.
- Alle Regeln oben gelten weiter (Doppelungen prüfen, Fakten nicht erfinden, 2 bis 4 `*Schlüsselwörter*`, Auflösung im vorletzten Satz).
- Nach ca. 5 Tagen unter „Was am besten funktioniert“ prüfen, ob die Körper-Themen vorne liegen. Wenn nicht, wieder auf 2 am Tag zurück.

### Test: erzählte Geschichten mit warmer Stimme (seit 16.11.2026, Julius' Wunsch)

Julius mag ruhige „Storytime“-Videos mit freundlicher Stimme. Seit 26.11.2026 nicht mehr nur Montag, Mittwoch und Freitag,
sondern **jeden Tag 3** (siehe Tabelle oben): **2 Strichmännchen und 1 Blockwelt** (`"welt": "block"`).
Die Zentrale vergleicht das unter „Look je Video-Typ“ („Erzählte Geschichte · 2D“ gegen „· 3D“).

- Oben im Skript `"niche": "Erzählung"` (nicht „Geschichte“, so heißt die alte History-Nische) und `"stimmung": "warm"`.
  Dann wählt die App eine der warmen Stimmen (`freundlich`, `erzaehlerin`, `erzaehler`), ruhige Spieluhr-Musik
  und das helle Bild. Video-Typ in der Zentrale: „Erzählte Geschichte“.
- Ausgedachte Alltagsgeschichte in der Ich-Form (Familie, Nachbarn, Schule, Freunde), warm, mit Wendung am Schluss,
  die das Vorherige in neues Licht rückt. Keine echten Personen, nichts als „wahre Geschichte“ ausgeben;
  die Beschreibung beginnt mit „Eine ausgedachte Geschichte, ruhig erzählt:“. Keine Serien.
- „Ich“ am Anfang ist hier erlaubt (Hook-Prüfung kennt das). Erster Satz trotzdem die krasse Lage, höchstens 12 Wörter.
- Helle Orte (`haus`, `stadt`, `schule`, `dorf`, `feld`, `krankenhaus`), Szenen `figur`, `zwei`, `objekt`. 70 bis 85 Wörter.
- Blockwelt-Geschichte: „ich“ ist die Blockfigur, helle Orte (`haus`, `stadt`, `feld`, `dorf`, `schule`; `krankenhaus`
  und `strasse` sind in 3D nachts), gern 1 bis 2 kurze `"chat"`-Zeilen; erster Satz der Beschreibung mit „Blockwelt“.
- Vorbilder `seed/0208` bis `0210` (2D) und `seed/0259` (Blockwelt). Läuft „Erzählte Geschichte“ ca. 10.12. unter Video-Typ besser als Mystery,
  Julius vorschlagen, noch 1 Mystery dafür zu tauschen; läuft sie klar schlechter, zurück auf 2 am Tag.
- Bei 3 Geschichten am Tag besonders auf Abwechslung achten (Ort, Figur, Wendung), nie dieselbe Schablone
  (immer „Plötzlich liegt jeden Morgen …“ wäre Massenware). `hookcheck.py` meldet gleiche Einstiege mit „·“.

### Test: Loop-Ende (seit 19.11.2026)

Stand 19.11.: Fast jeder Short bleibt bei ca. 800 bis 1.500 Aufrufen stehen (bester: Schlaf 2.600), egal ob
Erklärvideo, Mystery, Horror, 2D oder 3D. Das Thema ist also nicht die Grenze. YouTube zeigt jeden Short erst
einer kleinen Testgruppe und schiebt ihn nur weiter, wenn die Leute bis zum Ende schauen und nochmal schauen.
Darum als Test: Jeden Tag bekommen **5 der 15 Skripte** (seit 25.11. wieder, am 23.11. waren es 3 der 8) `"ende": "loop"`:
2 Erklärvideos (1× 2D, 1× 3D), 1 Warum (2D), 1 Mystery (2D), 1 Horror (3D).

- Der letzte Satz endet offen, ohne Schlusspunkt, und der erste Satz vollendet ihn. Wer nicht aufpasst,
  merkt den Neustart nicht und schaut ein zweites Mal. Beispiele:
  - erster Satz „Was passiert, wenn du die Luft zu lange anhältst?“, letzter „Also frag dich beim nächsten Tauchen noch mal:“
  - erster Satz „Ein Schiff treibt im Atlantik, und niemand ist an Bord.“, letzter „Und bis heute weiß niemand, warum“
- Die Auflösung bzw. der Aha-Moment kommt im vorletzten Satz. Kein Abschiedssatz, kein „Abonnier“.
- Loop-Skripte eher kurz: 45 bis 65 Wörter (ca. 16 bis 20 s).
- `hookcheck.py` gibt einen Tipp mit „·“, wenn der letzte Satz mit Punkt endet.
- Die Zentrale vergleicht unter „Was am besten funktioniert“ **„Ende (Loop)“** (`learn.ending`).
  Liegt „Loop“ nach mindestens 10 bewerteten Videos je Seite klar vorne, Julius vorschlagen, alle Shorts so zu bauen.

### Test: Soundeffekte und Bild-Effekte (seit 19.11.2026)

Die App entscheidet selbst, welche von drei Stufen ein Cartoon-Short bekommt (`look.effekte`, Lernmerkmal „Soundeffekte“,
`learn.choose_effects`, danach 3 von 4 die beste Stufe):

- **dezent:** wie bisher, Whoosh bei Schnitten, Klick bei Zahlen.
- **stark:** vor dem **vorletzten Satz** steigt ein Riser an, dann harter Schnitt, Schlag, kurze Musikpause, Bild-Stoß mit Aufblitzen.
- **voll:** wie stark, dazu steigender Ton und kurzer Zoom auf jedem `*Schlüsselwort*`, langsamer Kamera-Zug in jeder Szene
  und ein Reaktions-Sticker (🤯 neugierig, 😱 gruselig, 🤔 mysteriös, 🥹 warm) mit Glockenton auf der Auflösung.
  Im Skript optional `"sticker": "🤯"` für ein eigenes Emoji.

Darum in **jedem** Skript: der vorletzte Satz ist die Auflösung bzw. der Aha-Moment, und **2 bis 4 Wörter** stehen
in `*Sternchen*` (die wichtigsten, nicht mehr als eins pro Satz). Alles wird selbst erzeugt (`audio.py`, Emoji-Schrift im Repo),
keine fremden Sounds, Memes oder Bilder.

Die Stimme `aufgeregt` (seit 19.11.2026, Julius: „die Stimme ist so trocken“) ist bei Erklärvideos die erste Wahl: Thorsten-emotional (Sprecher „amused“), etwas flotter, aber **gleichmäßig und gut verständlich**. Julius hat sie am 19.11. mehrfach korrigiert (zu extrem, zu hoch wie Stimmbruch, nicht so hoch und runter, kein Absenken am Satzende), deshalb: tiefere Grundlage (`BASE`), niedriges Rauschen (`VOICE_NOISE`), Satz am Stück, keine Melodie-Tricks mehr (`make_short.speak_lively`), ohne Hall. Lange Videos bekommen immer die Stimme `klar` (Julius mag sie zum Erklären). Darum die Schlüsselwörter in jedem Skript setzen. Die Stimme `freundlich` testet die App auch bei Erklärvideos mit (Stimme lernt unter „Was am besten funktioniert“).

Das lange Video (täglich 1, stärkstes Thema) bleibt wie bisher.

Die Zentrale vergleicht unter „Was am besten funktioniert“ den **Video-Typ**
(`learn.video_type`). Wenn Mystery dort wieder klar vorne liegt, den Mix zurückdrehen.

### Test: Spannung und lange Entspannungsvideos (seit 20.11.2026)

Julius fragte nach Feuer-/Regen-, Spannungs- und Lern-Videos. **Kein Split-Screen in Shorts** (Julius, 20.11.2026) und
keine reinen Feuer-/Regen-Shorts (YouTube wertet sie leicht als wiederholte Inhalte). Stattdessen:

- **Spannung (Shorts):** 1 von 15 Cartoon-Shorts bekommt einen leisen Herzschlag, der bis zur Auflösung schneller wird
  (`audio.tension_beats`), roten Puls am Rand und einen Countdown oben links (`learn.choose_layout`, `look.aufbau`).
  Die App wählt selbst, die tägliche Skript-Aufgabe ändert sich nicht (zum Ausprobieren im Skript `"aufbau": "spannung"`).
  Läuft sie nach mind. 5 Videos je Seite mehr als 30 % vor „normal“ („Spannung (Herzschlag)“ unter „Was am besten funktioniert“),
  bekommt sie 2 Plätze mehr.
- **Lange Entspannungsvideos:** `entspannung.py` baut Lagerfeuer, Regen am Fenster oder Pendel-Welle als nahtlose Schleife,
  z. B. 1 Stunde (`python entspannung.py feuer 60 ordner`), komplett selbst gezeichnet und vertont (`cartoon/web/ambient.js`,
  `audio.ambience`). Gehört auf einen **eigenen Kanal**, nicht auf „60 Sekunden Wissen“. Keine fremden Clips oder Musik.

- **Entspannungskanal (seit 20.11.2026, Julius' Wunsch):** dritter YouTube-Kanal, in der Zentrale unter Kanäle verbinden
  (`relax_token`, wie Clipi). `server.relax_worker` baut täglich ab `relax_hour` (Standard 17 Uhr) ein Video von `relax_minutes`
  (Standard 120) und lädt es hoch, Art reihum Feuer, Regen, Pendel. Keine Skripte dafür schreiben, die tägliche Aufgabe bleibt gleich.

- **Quiet Corner (seit 21.11.2026, Julius: „übernimm du alles“):** Der Entspannungskanal heißt „Quiet Corner“ und läuft
  komplett von selbst (`entspannung.py`, Szenen in `cartoon/web/quiet.js`, Klang `audio.soundscape`, Reiter „Quiet Corner“ `#ruhe`).
  15 Ideen in 5 Szenen (Regen-Zimmer, Kamin-Ecke, Café bei Nacht, Fantasy-Bibliothek, Lagerfeuer im Wald), immer mit Pflanzen,
  3 bis 10 Stunden, 2 am Tag (ab 6 und 17 Uhr, Julius 21.11.: „mehr und länger“), Titel nach dem Muster der großen Ambience-Kanäle
  (Bild + Emoji + Suchbegriff + Zweck | Dauer), Tags mit Suchbegriffen je Szene (`KEYWORDS`), Englisch, ruhig, ohne Kitsch, Thumbnail höchstens 3 Wörter, nach jedem langen Video ein
  30-s-Teaser-Short. Lernmodus wählt Szene und Länge nach Aufrufen pro Tag. Neue Ideen nur als Eintrag in `IDEAS` (eigene Zeichnung,
  eigener Klang), keine fremden Clips, Musik oder Marken. Banner/Profilbild: `python entspannung.py branding ordner` (Varianten A/B/C).

### Test: Tempo „schnell“ (seit 21.11.2026, Julius' Wunsch nach zwei Instagram-Reels)

Julius mag schnelle Reels (3D-Sketch und Tipp-Liste, je ca. 22 bis 25 s). Darum als Test, **ohne den Plan oben zu ändern**:
Die App wählt selbst **2 von 15 Cartoon-Shorts** (`learn.choose_tempo`, `look.tempo`, Lernmerkmal „Tempo (schnell)“):
Schnitt alle ca. 1,3 s (`make_short.fast_cuts`) mit wechselnder Einstellung (weit, nah, schräg), Stoß-Zoom und kurzem Blitz,
selbst erzeugter Snap-Ton (`audio.snap`), immer die klare Stimme in normalem Tempo mit kurzen Pausen (Julius 21.11.: „die Stimme muss klarer sein“), Musik leiser, große Wort-für-Wort-Untertitel
(Schlüsselwörter gelb) und gelber Fortschrittsbalken oben. Nicht zusammen mit „Spannung“, nie bei langen Videos.
Zum Ausprobieren im Skript `"tempo": "schnell"`.

- Die tägliche Skript-Aufgabe ändert sich nicht. Weil jeder Short dran kommen kann: kurze Sätze (5 bis 10 Wörter) helfen allen Shorts.
- Liegt „schnell“ nach mind. 5 bewerteten Videos je Seite mehr als 30 % vorn, bekommt es 4 Plätze mehr (6 von 15).
  Dann Julius vorschlagen, ob alle Shorts so laufen sollen.
- Nur Stil gelernt (Tempo, Schnitt, Untertitel), nichts aus den Reels übernommen.

### Test: Abo-Aufruf am Ende (seit 22.11.2026, Julius will mehr Abos)

Die App hängt selbst einen kurzen Abo-Aufruf an die Cartoon-Shorts (nicht lange Videos, nicht Firmen-Spiel, Clipi oder Quiet Corner).
Drei Varianten reihum (`learn.choose_abo`, `store.next_abo`, `look.abo`, Lernmerkmal „Abo-Aufruf“):

- **gesprochen:** nach dem letzten Satz sagt die Stimme einen Satz wie „Folge für das nächste Rätsel.“ (ca. 2 s), dazu ein Abo-Knopf
  mit Glocke im Bild, leiser Klick und Glockenton.
- **eingeblendet:** nur der Knopf, ca. 2,6 s vor Schluss während des letzten Satzes. Loop-Shorts bekommen nie „gesprochen“
  (der Satz würde den Loop zerstören), dort blendet der Knopf kurz vor dem Ende aus.
- **ohne:** Gegentest.

Die Sätze stehen in `learn.ABO_LINES` je Video-Typ und wechseln reihum (Merkmal „Abo-Aufruf (Satz)“). Neue Sätze nur dort eintragen:
höchstens 6 Wörter, ehrlich (keine „Teil 2“-Versprechen, es gibt keine Serien), keine Floskeln, keine Gedankenstriche.
Gelernt wird nach **neuen Abos pro 1.000 Aufrufe** (YouTube Analytics `subscribersGained`): Haben alle Varianten mind. 5 Videos
mit Abo-Zahlen, bekommt die beste 3 von 4 Shorts. Die Zentrale zeigt die Zahl unter „Was am besten funktioniert“.

- Die tägliche Skript-Aufgabe ändert sich **nicht**: Skripte enthalten weiterhin **keinen** Abo-Satz und kein „Abonnier“
  (das macht die App). Zum Ausprobieren im Skript `"abo": "gesprochen"` / `"eingeblendet"` / `"ohne"`.
- Ca. 1.12. prüfen: Bringt „gesprochen“ oder „eingeblendet“ klar mehr Abos pro 1.000 Aufrufe, ohne dass „Ø angesehen“ fällt,
  Julius vorschlagen, „ohne“ wegzulassen.

### Vorbilder (seit 20.11.2026, Julius' Wunsch)

`vorbilder.py` hat 14 erfolgreiche Kanäle in unseren Nischen (Zack D. Films, What If, Unlucky Guy, SONNENSEITE …).
Die Zentrale (Karte „Vorbilder“ im Reiter Zuschauer) und GitHub Actions (`docs/vorbilder.json`, alle 12 Stunden)
lesen selbst Titel und Aufrufe ihrer neuesten Videos. Für die tägliche Skript-Aufgabe:

- Vor dem Schreiben `docs/vorbilder.json` lesen: `trend` (was gerade schnell Aufrufe sammelt), `muster` gegen `unsere`
  (Titelbau) und `tips`. Die Tipps zum Titel gelten für die neuen Skripte.
- Von den 15 Skripten **2 „Vorbild-Ideen“**: die **Art** einer Trend-Frage nehmen und ein **eigenes** Thema daraus machen
  (z. B. Trend „How Stitches Work“ → eigenes Körper-Thema wie „Warum juckt eine Wunde beim Heilen?“). Zählen zu den Plätzen oben.
- Nie ein Thema, einen Titel, Text oder ein Bild 1:1 übernehmen, keine Marken oder fremden Figuren, keine fremden Videos clippen.
  Fakten wie immer selbst prüfen.
- Muster aus der Recherche (20.11.2026): Titel 3 bis 6 Wörter plus höchstens 1 Emoji am Ende, eine Frage zu etwas,
  das jeder kennt (Körper, Gegenstand zu Hause); Blockwelt-Horror als Regel oder Countdown
  („Geh nachts nie zum Eiswagen“, „Du hast 60 Sekunden, um …“) an vertrauten Orten (Schule, Bus, Supermarkt);
  ab und zu ein Mitmach-Hook („Teste dich: …“) oder eine Wahl-Frage („Welche Tür würdest du nehmen?“).

### Trend-Radar: jede Woche bis zu 1.000 Kanäle (seit 03.12.2026, Julius' Wunsch, wirkt ab 06.12.2026)

Julius: „Schau dir jede Woche 1.000 Kanäle an und pass unseren Content an das an, was gerade im Trend ist.“
`trends.py` + `tools/trends_feed.py`, GitHub Action `.github/workflows/trends.yml` (sonntags nachts, höchstens 1× pro Woche):

- **Kanäle finden:** offizielle YouTube-Suche (Data API v3) mit dem GitHub-Secret `YT_API_KEY`, 24 Suchbegriffe aus unseren Nischen
  (`trends.QUERIES`, DE und EN, **kein Horror**, Julius 03.12.: lieber Erklärvideos und Fakten), Shorts der letzten 14 Tage nach Aufrufen, Kanäle ab 1.000 Abos. Pool `docs/kanalpool.json`,
  höchstens 1.000, wächst pro Woche um einige hundert. Inaktiv (60 Tage kein Video) oder 3× Feed kaputt fliegt raus, bei vollem Pool
  der schwächste. Die 14 Vorbilder bleiben immer. Ohne Schlüssel liest es nur die bekannten Kanäle.
- **Lesen:** RSS jedes Kanals (kein Schlüssel, nichts heruntergeladen). **Auswerten:** Videos der letzten 7 Tage nach Aufrufen pro Tag
  → `docs/trends.json`: `hinweise` (fertige Sätze), `muster` (Titel-Muster mit Faktor zum Schnitt), `woerter` und `steigend`
  (Wörter in Titeln aus mind. 3 Kanälen, steigend gegen die Wochen davor), `titelbau` (Top 10 % gegen alle), `je_nische`, `top_videos`.
- **Tägliche Skript-Aufgabe ab 06.12.2026** (`aktiv_ab`, davor nur Daten sammeln, Julius will bis zur Auswertung am 05.12. nichts Neues).
  Julius 03.12.: „Pass die Skripte an die 1.000 Kanäle an.“ Darum steuert der Radar die Skripte stark:
  - Vor dem Schreiben `docs/trends.json` lesen. **`hinweise` und `titelbau` gelten für alle 5 Skripte** (Titellänge, Frage, Emoji, Muster).
  - **3 der 5 Skripte sind Trend-Ideen** (seit 04.12., vorher 5 der 8; kein Extra, sie füllen die Plätze des Mixes oben): Titel-Muster aus `muster` mit Faktor ≥ 1,3,
    ein Wort aus `steigend` oder die Art eines Videos aus `je_nische`/`top_videos` als Anstoß für ein **eigenes** Thema in unseren Nischen.
    Im Skript `"trend": "<Muster oder Wort>"` setzen (Lernmerkmal „Trend-Idee (Radar)“).
    **Abwechslung (Julius 03.12.: „nicht immer das Gleiche, auch mal Trends wie huss huss huss oder Patrick Patrick“):**
    Die 5 Trend-Ideen nie alle nach demselben Muster. Steht in `memes` ein Meme-/Sound-Trend (Wiederholung oder Phrase aus mind. 3 Kanälen),
    wird **höchstens 1 Trend-Idee am Tag** daraus: vorher per Web-Suche klären, was das Meme bedeutet und ob es harmlos ist, dann
    das **Format** mit eigenem Text, eigener Stimme und eigenem Witz umsetzen (z. B. ein Erklärvideo oder Fakten-Short, das den Ruf
    als Gag im Einstieg oder Loop nutzt). Nie den fremden Ton, Clip, Song oder eine echte Person übernehmen (Content ID, Rechte).
    Trend-Ideen sind **nie Horror oder gruselig** (Julius 03.12.: kein Horror), auch wenn so ein Muster im Radar vorn liegt.
  - **2 der 5 bleiben ohne Trend** (Gewinner-Nachbau, eigene Ideen) als Gegentest, sonst kann der Lernmodus nicht vergleichen.
  - Ca. 20.12. „Trend-Idee (Radar)“ unter „Was am besten funktioniert“ ansehen: klar vorn (mind. 5 Videos je Seite), Julius vorschlagen,
    auf 4 von 5 zu gehen; klar hinten, zurück auf 1 von 5.
  - Hat `trends.json` noch keine Muster mit genug Videos (z. B. ohne `YT_API_KEY`), wie bisher schreiben und nur `titelbau` beachten.
- **Ausreißer (seit 12.12.2026, Julius fragte nach dem Paket youtube-agent-skill, MIT, nur die Idee aus „yt-viral“):** `trends.json` → `ausreisser`
  listet Videos der Woche, die mind. 3× über dem Median ihres **eigenen** Kanals liegen (Kanal mit mind. 4 Videos, Feld `faktor_kanal`, 1 je Kanal).
  So fallen Themen auf, die auch bei kleinen Kanälen zünden, statt nur der Riesenkanäle. Für die tägliche Aufgabe: bei Trend-Ideen gern die Art
  eines Ausreißers als Anstoß nehmen (eigenes Thema). Nichts heruntergeladen, kein yt-dlp.
- Wie bei den Vorbildern: nur Art und Muster lernen, nie Thema, Titel, Text, Bild oder Video 1:1 übernehmen, keine Marken, keine fremden Figuren,
  Fakten selbst prüfen. Neue Suchbegriffe nur in `trends.QUERIES`. Test: `tests/trends_test.py`.

### Vorbild-Taktiken und besseres Lernsystem (seit 25.11.2026, Julius' Wunsch)

Julius: „Taktiken der anderen Kanäle übernehmen, Musik und Stimme anpassen, coolere Übergänge, mehr was die Leute dranhält,
Lernsystem verbessern, auch bei Quiet Corner.“ Was bei mehreren Vorbildern gleich ist, steht in `vorbilder.TAKTIKEN`
(Karte „Vorbilder“ zeigt dazu den Stand bei uns). Nichts wird fest eingebaut: die App testet jede Taktik als Variante
und der Lernmodus nimmt nur, was bei unseren Zuschauern besser läuft. Alles selbst erzeugt, keine fremde Musik.

- **Musik** (`look.musik`, `learn.MUSIC_FOR_MOOD`, `audio.tension_music`/`light_music`/`drop_music`): Erklärvideos
  „beat“ (bisher), „spannung“ (pulsierend mit Ticken), „leicht“ (verspieltes Zupfen), „drop“ (Beat setzt erst auf dem Aha-Moment ein);
  Mystery „dunkel“ oder „spannung“; Horror bleibt dunkel, Geschichten warm.
- **Übergang (Cartoon)** (`look.uebergang`, `learn.CARTOON_TRANSITIONS`, `cartoon/web/main.js` trOverlay): „whip“ (bisher), „zoom“,
  „wisch“ (flüssiger Farb-Wisch), „kreis“, „blitz“. Bei Tempo „schnell“ gibt es nur harte Schnitte.
- **Dranbleiben** (`look.halten`, `learn.HOLDS`): „frage“ (Titel-Frage oben bis zur Auflösung, dann grüner Haken), „balken“
  (Fortschrittsbalken), „beides“, „ohne“. Darum: **Titel als echte Frage** formulieren, wo es passt, höchstens ca. 50 Zeichen.
- Zum Ausprobieren im Skript `"musik"`, `"uebergang"`, `"halten"` (nicht in der täglichen Aufgabe benutzen).
- **Lernsystem** (`learn.relative`, `learn.thompson`, `learn.chances`): Jedes Video wird mit den Videos aus ±4 Tagen verglichen
  (Faktor „1,3× Schnitt“), gerechnet im Logarithmus (Ausreißer ziehen nicht allein), Videos von vor 3 Wochen zählen halb.
  Statt fest 3 von 4 wählt das Thompson-Verfahren: sicherer Gewinner fast immer, knappe Rennen werden weiter getestet.
  Die Zentrale zeigt „% sicher“. Nur zum Ansehen: „Upload des Tages“ (1. bis 5. / 6. bis 10. / 11. bis 15.) und „Uhrzeit“.
- **Quiet Corner** (`entspannung.belief`, `_pick`, `learn_rows`, `use_story`): Szene und Länge mit derselben Methode
  (jedes 8. Video testet trotzdem), dazu Vergleich „Geschichte oder nur Szene“ und „Uhrzeit“. Laufen reine Szenen nach
  mindestens 4 Videos je Seite zu 80 % sicher besser, kommt die Geschichte nur noch in jedem 2. Video (die tägliche Geschichte
  trotzdem schreiben, sie wird dann eben später gesendet).
- Ca. 10.12. unter „Was am besten funktioniert“ ansehen und Julius sagen, welche Taktiken bei uns gewinnen.

### Nischen-Kompass, Titel-Muster und Zwischen-Haken (seit 25.11.2026, Julius' zweites „claude-content-skills“-Paket)

Das Paket (Ootto, MIT, jetzt ca. 60 Skills, fast alles für Instagram) wurde nochmal ausgewertet. Übernommen nur, was zu
unserem Kanal passt (`nische.py`): **hook-mining** (Titel nach Muster sortieren und an echten Aufrufen messen, nie kopieren),
**going-viral** (Zwischen-Haken in der Mitte, Einstieg nicht immer gleich) und **content-audit** (stärkstes Themenfeld finden).
Nicht übernommen: agent-reach/reel-analyzer (laden fremde Videos), alles zu DMs, Leads, Werbung, Karussells, LinkedIn/X, UGC.

- Die Zentrale lernt drei neue Merkmale, aus dem Skript berechnet, also sofort auch für alle alten Shorts:
  **„Themenfeld“** (`learn.features` → `nische.topic_field`: Körper & Sinne, Weltall, Natur & Erde, Tiere, Technik & Alltag,
  Echte Rätsel & Geschichte, Grusel, Alltagsgeschichte …), **„Titel-Muster“** (`nische.title_pattern`: Was passiert, wenn …? /
  Warum …? / Das X, das niemand … / Regel/Countdown / Mitmachen/Wahl / Zahl/Liste / Mythos/Irrtum / Ich-Geschichte …) und
  **„Zwischen-Haken (Mitte)“** (`nische.rehook`: mit/ohne). Karte **„Nischen-Kompass“** im Reiter Zuschauer zeigt Bestes und
  Schwächstes je Gruppe mit ehrlichen Hinweisen (auch, wenn Upload 11 bis 15 klar schwächer läuft).
- GitHub Actions schreibt alle 3 Stunden `docs/nische.json` (`tools/nische_feed.py`, öffentliche Aufrufe nach ca. 1 Tag,
  gesammelt in `docs/statistik.json`). **Vor dem Schreiben der täglichen Skripte `docs/nische.json` lesen:** Liegt ein
  Themenfeld oder Titel-Muster mit mindestens 5 Videos klar vorn (Faktor ≥ 1,3), bei den freien Plätzen (Vielfalt,
  Vorbild-Ideen, Mystery-Themen) dieses Feld/Muster bevorzugen; das schwächste seltener. Der feste Mix oben bleibt.
- **Zwischen-Haken (Test):** In ungefähr **der Hälfte** der Shorts nach ca. einem Drittel ein Satz, der neu anzieht
  („Aber dann …“, „Doch das Seltsamste …“, „Und genau da …“), die andere Hälfte ohne, damit die Zentrale vergleichen kann.
  Kein leerer Füllsatz, er muss eine echte neue Wendung bringen. `hookcheck.py` gibt dazu einen Tipp mit „·“.
- **Vielfalt beim Einstieg:** `hookcheck.py` vergleicht neue Skripte mit den letzten 40 in `seed/` und meldet mit „·“,
  wenn zu viele gleich anfangen (Stand 25.11.: „Plötzlich …“ in 10 der letzten 60) oder zu viele Titel „Das X, das niemand …“
  bzw. „niemand“ enthalten. Dann umschreiben (Regel, Zahl, Frage, mitten in der Handlung). Fragen-Einstiege bei Erklärvideos
  („Was passiert, wenn du …?“) sind das Format und zählen nicht. Grund: YouTubes Regel gegen Massenware (07.2026).
- Neue Muster oder Felder nur in `nische.PATTERNS` / `nische.FIELDS` eintragen. Test: `tests/nische_test.py`.

### Viral-Note, Hook-Arten und Video-Prüfung (seit 28.11.2026, Julius' Paket „contentskills“)

Aus dem Paket (blotato, AGPL-3.0) nur Wissen übernommen, kein Code (`viral.py`, `videocheck.py`):
**viral-hooks** (Hook-Arten, 3-Wörter-Test, Abwechslung in der Ladung), **post-grader** (Note bis 10, Einstieg 50 %),
**make-video** (Bildplan: Abwechslung der Szenen) und **quality-check** (fertiges Video prüfen).
Nicht übernommen: Bezahl-Videos (`generate`, Seedance/Kling), Blotato-Posten, Gesicht-Schnitt, Instagram-DM-Aufrufe
(„Kommentiere X“), LinkedIn/X, fremde Effekt-Clips und Themes (Lizenz, Marken wie „gta6“) und Hook-Arten, für die wir
Erlebnisse erfinden müssten („Ich habe 47 getestet“, Geständnis, „von Promi geklaut“).

- **Hook-Art des ersten Satzes** (`viral.hook_type`): Frage an dich, Zahl/Rekord, Regel/Countdown, Mythos/Irrtum,
  Warnung/Fehler, Mitmachen/Wahl, Neugier-Lücke, Mitten in der Handlung, Ich-Moment, Aussage.
  In der Tagesladung **höchstens 3 von 8 mit derselben Hook-Art** (`hookcheck.py` meldet „Ladung · …“). Stand 28.11.: 8 von 15
  fingen mit „Warum …?“ an. Erklärvideos dürfen Fragen bleiben, aber Mystery, Horror und Vielfalt bewusst anders anfangen.
- **3-Wörter-Test:** Schon die ersten 3 Wörter müssen ziehen (Zahl, Frage, du/ich, Verbot, Spannungswort).
  Kein Anlauf wie „Es gibt …“, „Das ist …“, „Am Lagerfeuer sitzt …“. Das stärkste Wort zuerst.
- **Viral-Note** (`viral.grade`, bis 10, eine Stelle): Einstieg 50 % (8 Hook-Punkte, 3-Wörter-Test), Neugier & Genauigkeit 10 %
  (echte Zahl/Größe, offene Frage, 2 bis 4 Schlüsselwörter), Gefühl 10 %, Kommentieren & Teilen 10 % (Feld `frage`, Loop),
  Bezug 10 % (du / Ich-Geschichte), Reibung 5 %, Passung 5 %. Je Regelverstoß 0,5 Abzug (Füllwörter wie „wirklich, einfach,
  eigentlich, sehr“, Gedankenstrich, KI-Floskeln, gleichförmige Szenen). **Jedes Skript soll mindestens 7 haben**, unter 6,5 umschreiben.
  Die Zentrale zeigt Note und die 3 wichtigsten Verbesserungen unter Zuschauer > Hook-Prüfung.
- **Feld `frage` nie vergessen:** am 28.11. fehlte es in allen 15 Skripten (kostet Kommentare und Viral-Note).
- **Szenen:** nie dreimal dieselbe Szene hintereinander, mindestens 3 Arten. Nicht jedes Erklärvideo mit
  figur → objekt → raetsel → zwei → gruppe beginnen (`hookcheck.py` meldet gleiche Anfänge mit „·“), Abwechslung mit
  `vergleich`, `karte`, `zahl`, `liste`, `akte`. Neue Szenen nur aus dem Wortschatz in `cartoon.py`.
- Lern-Merkmale unter „Was am besten funktioniert“: **„Hook-Art (erster Satz)“**, **„Viral-Note“**, **„3-Wörter-Test“**,
  **„Szenen-Abwechslung“**. Aus dem Skript berechnet, gelten also sofort für alle alten Shorts. Nischen-Kompass und
  `docs/nische.json` nennen auch Hook-Art und Viral-Note. Liegt eine Hook-Art mit mindestens 5 Videos klar vorn (Faktor ≥ 1,3),
  bei den freien Plätzen öfter so anfangen. Trifft die Viral-Note nicht (schwach läuft besser als stark), nur als Hinweis nehmen.
- **Video-Prüfung** (`videocheck.py`, nach jedem Rendern eines Shorts): Format 1080x1920, Ton da, Lautheit nahe -14 LUFS,
  keine Stille vor dem ersten Wort, keine Pause über 1,5 s, kein schwarzes oder 2 s stehendes Bild. Hochgeladen wird trotzdem
  (sonst fällt ein Platz aus), Ergebnis am Upload (`look.pruefung`), im Log, Push bei Fehlern, Zeile in der Karte Hook-Prüfung.
- **Untertitel im sicheren Bereich:** Cartoon-Untertitel höchstens 800 px breit und über den unteren 450 px, damit YouTubes
  Titelzeile und die Knöpfe rechts nichts verdecken. Test: `tests/viral_test.py`, `tests/videocheck_test.py`.

### Gewinner nachbauen, Frage-Kommentar, Geschichten-Playlist (seit 26.11.2026, Julius' Wunsch)

Der meistgesehene Short ist die erzählte Geschichte „Warum Mama mir zwei Brote einpackt“ (`seed/0234`, 2.800 Aufrufe),
danach „Was passiert, wenn du tagelang nicht schläfst?“ (2.600). Darum baut die tägliche Aufgabe Gewinner nach:

- **Vor dem Schreiben** `docs/nische.json` → `gewinner` lesen (meistgesehene Shorts je Video-Typ mit Skript-Datei,
  öffentliche Aufrufe nach ca. 1 Tag). Die Zentrale zeigt dieselbe Liste genauer (Reiter Zuschauer > „Mehr Videos am Stück“).
  Steht dort noch nichts Besseres, gelten die beiden oben.
- **Jeden Tag 3 Nachbauten**, die zu den Plätzen der Tabelle oben zählen (kein Extra-Skript, der Mix bleibt):
  **2 der 3 erzählten Geschichten** nach dem Aufbau der besten Geschichte und **1 Erklärvideo** nach dem Aufbau des besten Erklärvideos.
- „Gleicher Aufbau“ heißt: dieselbe Art von Titel (z. B. „Warum Mama mir …“ → „Warum Opa jeden Abend …“), derselbe Rhythmus
  (kleines Rätsel im Alltag, das sich jeden Tag wiederholt, ein unauffälliges Detail in der Mitte, Wendung im vorletzten Satz, die alles
  in warmes Licht rückt), ähnliche Länge und Szenenfolge. **Neue** Figuren, neuer Ort, neues Rätsel und neue Wendung. Nie dieselbe
  Geschichte mit anderen Namen (YouTubes Regel gegen Massenware), nicht beide Nachbauten des Tages mit derselben Wendung.
- Im Skript `"nachbau": "<slug des Gewinners>"` setzen (z. B. `"geschichte-zwei-brote"`). Lernmerkmal „Gewinner-Nachbau“ unter
  „Was am besten funktioniert“. Liegt „Gewinner nachgebaut“ ca. 10.12. bei mind. 5 Videos je Seite klar vorn, Julius vorschlagen, mehr davon.
- **Frage-Kommentar:** Die App schreibt kurz nach jedem Upload selbst einen Kommentar mit einer Frage (`binge.py`, reihum je Video-Typ).
  Besser ist eine Frage, die genau zum Video passt: in **jedem** Skript `"frage"` setzen, eine Zeile, höchstens ca. 80 Zeichen,
  echte Frage an die Zuschauer, die man in einem Satz beantworten kann (Geschichte: „Wem hättest du das zweite Brot gegeben?“,
  Horror: „Hättest du dich umgedreht?“, Mystery: „Was glaubst du, war es?“, Erklärvideo: „Wie lange warst du schon mal wach?“).
  Kein Link, kein „Abonnier“, kein Gedankenstrich, höchstens 1 Emoji, nichts, was die Auflösung verrät. Anpinnen geht per API nicht.
- **Geschichten-Playlist:** Jede erzählte Geschichte kommt von selbst in die Playlist „Ruhige Geschichten zum Zuhören“, die
  meistgesehenen oben, Playlist auch als Abschnitt auf der Kanalseite. Ehrlich bleiben: kein „Teil 2“, keine Serien (siehe oben).
  Die Skripte ändern sich dafür nicht.

### Schnitt-Rhythmus und Bildwechsel (seit 02.12.2026, Julius' Pakete „Editkin“, „awesome-claude-video-skills“, „codingshorts“)

Aus **Editkin** (GPL-3.0, Video-Editor) nur zwei Schnitt-Ideen übernommen, kein Code: „rhythmic_crescendo“ (Einstellungen werden bis zum
Höhepunkt kürzer, kurze Atempause, Höhepunkt stehen lassen) und „reveal_ladder“ (erst nah und Ausschnitt, auf der Auflösung weit).
Aus **awesome-claude-video-skills** (nur eine Linkliste) die Regel aus „tiktok-video-skills/short-form-video“: alle 3 bis 5 s ein neuer Reiz.
**codingshorts** sind .NET-Programmier-Beispiele, nichts für uns.

- **Schnitt-Rhythmus** (`look.rhythmus`, `learn.RHYTHMS`, `learn.choose_rhythm`, `make_short.crescendo_cuts`, `cartoon/web/main.js` riseCam):
  „steigernd“ setzt bei Cartoon-Shorts mit Tempo „normal“ Zwischenschnitte, erst ca. alle 3 s, zuletzt ca. alle 1 s, immer näher dran,
  0,7 s Atempause vor der Auflösung, ab der Auflösung weit und ruhig. Szenen mit Schrift (`text`, vergleich, liste …) zoomen kaum.
  „gleich“ = wie bisher. Nicht bei Tempo „schnell“, nie bei langen Videos, Ton bleibt gleich.
- **Startet erst am 06.12.2026** (`learn.RHYTHM_START`), damit die Auswertung am 05.12. (Beat gegen Phonk, Gewinner-Nachbau) sauber bleibt.
  Davor ist `look.rhythmus` leer. Lernmerkmal „Schnitt-Rhythmus“ unter „Was am besten funktioniert“, nur neue Shorts zählen.
  Zum Ausprobieren im Skript `"rhythmus": "steigernd"`. Ca. 20.12. ansehen: Liegt eine Seite nach mind. 5 Videos klar vorn, Julius sagen.
- **Bildwechsel-Tipp** (`viral.still_tips`, in `hookcheck.py` mit „·“): Ein Satz mit mehr als 18 Wörtern steht ca. 6 s auf derselben Szene.
  Für die tägliche Aufgabe: solche Sätze teilen, jeder Teil mit eigener Szene. Zählt nicht zur Viral-Note.
- Nicht übernommen: Editkin als Programm (Desktop-Editor für echtes Filmmaterial, braucht Whisper/GPU, wir erzeugen Bilder selbst),
  Stile anderer Kanäle (z. B. stickman-video-director, nur Werbung für Bezahl-Videomodelle), alles mit Bezahl-API, Laden fremder Videos.
  Test: `tests/rhythmus_test.py`.

## Hook-Prüfliste und Humanizer (seit 14.11.2026)

Aus dem Skill-Paket „claude-content-skills“ (virality + humanizer) übernommen.
Für jedes neue Skript in `seed/` gilt vor dem Commit:

1. `python3 hookcheck.py seed/NEUE-DATEIEN.json --fix` ausführen.
   `--fix` entfernt Gedankenstriche, Begrüßungen und leere Ankündigungen.
2. Jeder Short soll **8/8** schaffen, mindestens 7/8. Was fehlt, steht als Tipp darunter.
   Die acht Punkte für die ersten 3 Sekunden:
   - startet sofort (kein „Hallo“, „Heute“, „In diesem Video“, „Wusstest du“),
   - erster Satz höchstens 12 Wörter (lange Videos 25),
   - Erklärvideo: „du“ oder die Frage im ersten Satz; sonst kein „Ich/Wir“ am Anfang,
   - Spannung im ersten Satz (plötzlich, niemand, verschwunden, eine Frage …),
   - erste Szene bewegt sich (`aktion` rennt/zittert/zeigt/schockiert, nicht „steht“),
   - erste Szene hat ein erkennbares Bild (`objekt`-Emoji oder `text`),
   - keine KI-Floskeln (siehe unten),
   - 40 bis 85 Wörter (ca. 22 s).
3. Humanizer beim Schreiben: Dinge direkt sagen. Nicht „nicht nur … sondern auch“,
   kein „faszinierend“, „spannend“, „unglaublich“, „atemberaubend“, „eintauchen“,
   „Reise durch“, „in der Welt der“, „es ist wichtig zu“, „letztendlich“,
   keine Gedankenstriche, keine Schlusszeile, die nur wiederholt. Keine erfundenen Zahlen.

Die App bereinigt neue Skripte beim Einlesen selbst noch einmal und zeigt die Note
in der Zentrale (Sendeplan und Zuschauer > „Hook-Prüfung“). Unter „Was am besten
funktioniert“ vergleicht sie „Hook-Prüfung“ stark / gut / schwach mit echten Aufrufen.

### Unslop-Regeln für Titel, Beschreibung und Thumbnail-Text (seit 15.11.2026)

Aus „unslop“ (Damir Sokolovsky, CC BY 4.0) die Text-Regeln übernommen und auf Deutsch umgebaut.
`hookcheck.py --fix` bereinigt jetzt auch `title`, `description` und `thumb_text`; Tipps dazu
stehen mit „·“ unter der Note (sie zählen nicht zur 8er-Note).

- Keine Hype-Wörter: „revolutionär“, „bahnbrechend“, „ultimativ“, „Game-Changer“, „unfassbar“,
  „du wirst nicht glauben“, „absoluter Wahnsinn“, „Gänsehaut garantiert“. Lieber sagen, was passiert.
- Kein KI-Deutsch: „heutzutage“, „spielt eine wichtige Rolle“, „von entscheidender Bedeutung“,
  „darüber hinaus“, „nicht zuletzt“, „zweifellos“, „Tatsächlich …“ am Satzanfang, „mehr als nur“, „Fakt ist:“.
- Keine unbelegten Behauptungen („99 % der Menschen …“, „die meisten wissen das nicht“,
  „wissenschaftlich bewiesen“ ohne Quelle).
- Titel: höchstens 1 Emoji, kein „!!“, nicht mehrere GROSSBUCHSTABEN-Wörter, kein Schlusspunkt,
  besser unter 60 Zeichen. Beschreibung ohne Begrüßung. Thumbnail-Text wiederholt nicht den Titel.

Nicht übernommen: `agent-reach` und `reel-analyzer` (laden fremde Videos), alles zu
Instagram-DMs, Leads und Werbung.

## Thumbnails (seit 15.11.2026)

Die App baut für jedes Video zwei eigene Thumbnails (`thumbnail.py`) und setzt eins beim Upload per API
(lange Videos 1280x720, Shorts 1080x1920). Welche Variante besser läuft, lernt sie unter „Was am besten funktioniert“
(„Thumbnail (lange Videos)“ / „Thumbnail (Shorts)“).

Jedes neue Skript in `seed/` (vor allem das lange Video) bekommt dafür das Feld
`"thumb_text": ["THEMA | Neugier-Zeile", "Satz für Variante B"]`:

- je Variante höchstens 4 Wörter, kurz und knallig, keine Wiederholung des Titels,
- A: links vom `|` das Thema in 1 bis 2 Wörtern (wird riesig), rechts die Neugier-Lücke
  (z. B. `"Kühlschrank | macht keine Kälte"`, `"Djatlow-Pass | bis heute ungelöst"`),
- B: eine Behauptung oder Frage, die man klären will (z. B. `"Er lügt dich an"`),
- keine Marken- oder Firmennamen, keine erfundenen Zahlen.

Fehlt das Feld, baut die App den Text aus dem Titel (Thema + Neugier-Zeile je Video-Typ).

## Quiet Corner neu: „Wissen“, animierte Erklärvideos (seit 09.12.2026, Julius: „umbauen zu einem Zack-D-Films- oder Kurzgesagt-Kanal“)

**Gilt vor allen älteren Quiet-Corner-Abschnitten darunter (auch vor „Doku zum Einschlafen“).** Julius war mit Quiet Corner weiter
unzufrieden (PR #118 Doku war nicht gemergt, Kanal nicht bestätigt). Neu: kurze, bunte **Wissens-Animationen auf Deutsch** im
Genre von Kurzgesagt und Zack D. Films, aber mit **eigenem Look** (`cartoon/web/flach.js`, `"welt": "flach"`): tiefe Farbverläufe,
leuchtende flache Planeten mit Nachtseite, eigene Bohnen-Figur mit großen Augen, runde Farb-Schilder, schwebende Teilchen.
Nie Figuren, Vögel, Logos, Namen, Musik oder Bilder dieser Kanäle, nie „Kurzgesagt“ oder „Zack“ in Titel, Tags oder Text.
Idee und Farbwerte aus Julius' Paket claude-animation-skills (MIT). Die App (`wissen.py`, `relax_mode` „wissen“, Standard,
`server.post_relax_wissen`) lädt **2 am Tag um 13 und 19 Uhr** (`relax_wissen_hours`) das nächste Skript aus `wissen/` hoch.
Shorts und lange Videos bis ca. 13 Minuten gehen auch **ohne Telefon-Bestätigung** (15-Minuten-Grenze); ohne Bestätigung
überspringt sie nur lange Skripte über 2.200 Wörter. Doku und alte Mischung bleiben im Code (`relax_mode` „doku“/„alt“).

Für die tägliche Skript-Aufgabe: **2 Skripte am Tag** nach `wissen/NNNN-kurzer-name.json` (nächste freie Nummer), nur solange
höchstens 8 ungesendete in `wissen/` liegen. Davon **1 pro Woche (Samstag) ein langes** (`"laenge": "lang"`, 1.200 bis 2.200 Wörter,
40 bis 140 Segmente, Kapitel-artig, gleiches Muster im Großen). Keine `doku/`-Skripte mehr schreiben (pausiert).
Vorbilder `wissen/0001` (Erde hört auf, sich zu drehen) und `wissen/0002` (Zellen pro Sekunde). Prüfen: `python3 tests/wissen_test.py`.

- **Pflichtfelder:** `"stil": "cartoon"`, `"welt": "flach"`, `"format": "wissen"` (Shorts) oder `"laenge": "lang"`, `"niche": "Wissen"`,
  `"stimmung": "neugierig"`, `title` (Frage, höchstens ca. 55 Zeichen, 1 Emoji am Ende, kein Gedankenstrich), `frage`, `thumb_text`,
  `quellen` (mind. 2 echte, per Web-Suche geprüft, jede Zahl belegt), `description` (ohne Quellen, die hängt die App an), `tags`.
- **Shorts:** 70 bis 160 Wörter (ca. 30 bis 60 s), 8 bis 12 Segmente, ein Satz je Segment, Zahlen im Text als Wörter.
- **Aufbau (Erklär-Muster):** 1. Frage oder krasse Lage als Haken („Was passiert, wenn …?“, „Wie viele … pro Sekunde?“),
  2. was die meisten denken, 3. „Aber …“-Wendung mit echter Zahl, 4. Beispiele, die sich steigern, 5. der Mechanismus,
  6. „Das Seltsamste: …“, 7. Auflösung im vorletzten Satz, 8. letzter Satz bezieht es auf „dich“. 2 bis 4 `*Schlüsselwörter*`.
- **Themen:** Weltall, dein Körper, Erde und Natur, Physik im Alltag, „Was wäre, wenn …?“. Breit streuen, jedes Thema einmal
  (vorher `wissen/` und `seed/` durchsuchen), keine Gesundheits-, Geld- oder Rechtsratschläge, nichts Brutales.
- **Szenen der flachen Welt** (Wortschatz in `cartoon.py`, `FLAT_*`): `planet` (`koerper`: 1 bis 4 aus erde, mond, sonne, mars, venus,
  merkur, jupiter, saturn, uranus, neptun, stern, schwarzes_loch, zelle, atom, je `{"name", "groesse", "text"}`), `koerper` (`organ`:
  gehirn, herz, lunge, magen, darm, haut, muskeln, knochen, augen, blut), `teilchen` (`art`: zellen, viren, blut, wasser, atome, sterne),
  `welle` (Aufprall, `objekt`), `skala` (2 bis 5 `punkte` „Emoji Wort“, Kamera zoomt heraus), dazu `zahl`, `jahr`, `liste`,
  `vergleich` (`wert` = Größe), `karte` (Erdkugel mit Nadel), `raetsel`, `objekt` (Emoji oder Körper-Name), `figur`/`zwei`/`gruppe`
  (eigene Bohnen-Figur, `ort` färbt den Hintergrund: weltall, koerper, meer, natur, labor, stadt, wueste, erde). `text` höchstens 28 Zeichen.
  Mindestens 4 verschiedene Szenen je Short, nie zweimal dieselbe hintereinander.
- Ca. 23.12. mit Julius Aufrufe pro Video (Shorts gegen lange) ansehen.

### Wissen: 4 Formate, Lernsystem, Gewinner nachbauen, neuer Name (seit 09.12.2026, Julius' Wunsch)

Julius 09.12.: „mach ein Lernsystem daraus, probiere What if oder Geschichte oder Erklärung, und wenn eins richtig gut performt,
bau es nach und verbessere es mit einem neuen Thema; dazu neuer Name, Banner und Wasserzeichen.“ **Gilt vor dem Abschnitt darüber.**

- **Feld `"art"` in jedem Wissen-Skript** (`wissen.ARTEN`, Pflicht für neue Skripte):
  - `erklaerung`: „Wie viele …?“, „Warum …?“ (Vorbild `wissen/0002`).
  - `whatif`: „Was wäre, wenn …?“, ein Gedankenexperiment, das Schritt für Schritt eskaliert, jeder Schritt mit echter Physik (Vorbild `wissen/0001`).
  - `geschichte`: eine **wahre**, belegte Geschichte aus Geschichte, Technik oder Wissenschaft, erklärt warum es so kam (Vorbild `wissen/0003`, Römer-Beton).
  - `serie`: **Wissenschaft hinter Filmen und Serien** (Vorbild `wissen/0004`, Bunker wie in Silo). Die Frage aus der Serie mit echten Versuchen
    und Zahlen beantworten. **Nie Ausschnitte, Bilder, Figuren, Logos, Musik oder Zitate aus Film oder Serie**, alles selbst gezeichnet.
    Der Name der Serie steht nur in Beschreibung („Inspiriert von Serien wie …, keine Ausschnitte“) und Tags, nicht im Titel. Nichts verraten, was Spoiler wäre.
- **Tägliche Aufgabe:** die 2 Skripte am Tag auf zwei **verschiedene** Formate verteilen, über die Woche alle 4. Die App wählt selbst, welches
  Format als Nächstes gesendet wird (`wissen.choose_art`: erst jedes einmal, dann Thompson nach Aufrufen pro Tag, jedes 8. Video testet trotzdem),
  darum immer von jedem Format mindestens 1 ungesendetes Skript in `wissen/` liegen lassen. Lange Videos (Samstag) kommen vor, wenn das letzte über 6 Tage her ist.
- **Gewinner nachbauen:** Vor dem Schreiben `docs/wissen.json` → `gewinner` lesen (GitHub Actions, `tools/wissen_feed.py`, öffentliche Aufrufe;
  die Zentrale rechnet dasselbe in `wissen.gewinner`: ab 4 bewerteten Shorts 1,5× Median der Aufrufe pro Tag, oder ab 10.000 Aufrufen).
  Steht dort ein Gewinner, ist **1 der 2 Skripte des Tages ein Nachbau**: gleiches Format, gleicher Aufbau und Rhythmus (Haken, Wendung, Szenenfolge,
  Länge), aber **neues Thema** und besser gemacht (stärkerer erster Satz, eine überraschende Zahl mehr, Viral-Note höher als das Original).
  Im Skript `"nachbau": "<slug des Gewinners>"`. Die App sendet Nachbauten eines aktuellen Gewinners zuerst und vergleicht unter
  „Gewinner nachbauen“ (Nachbau gegen eigene Idee). Nie dieselbe Geschichte mit anderen Namen (YouTubes Regel gegen Massenware), je Gewinner höchstens 3 Nachbauten.
  Fehlt die Kanal-ID in `docs/wissen-kanal.json`, ist die Liste leer: dann normal schreiben.
- **Neuer Auftritt:** Name aus Config `relax_name` (Vorschlag „Bohne erklärt“, nach unserer Bohnen-Figur; „Neugier Planet“, „Wissensfunke“, „Staunwerk“,
  „Planet Warum“, „Kopfkino Wissen“ gibt es schon). `wissen.branding` baut Banner A/B/C (Weltall, Körper, Meer), Profilbilder und das Wasserzeichen
  (Bohnen-Kopf im weißen Ring) im Flat-Look; die App setzt Banner, Wasserzeichen und deutsche Beschreibung selbst (`server.relax_apply_branding`),
  Name und Profilbild ändert Julius von Hand in YouTube Studio. Zentrale: Reiter Quiet Corner, Karte Banner (Feld Kanalname).
- **Zentrale zeigt den neuen Namen** (Julius 09.12.: „alles in der Zentrale passend anpassen“): Reiter, Überschrift, Kanäle-Karte, Kennzahlen,
  Meldungen und Texte nehmen `relax_name` (`qcName` in web/index.html, `server._qn`), Videos zeigen Format und Short/lang statt Stunden,
  Teaser-Knopf und Länge/Uhrzeit sind im Wissen-Modus aus. Adresse bleibt `#ruhe`. Im Code heißt der Kanal weiter „relax“/„Quiet Corner“.
- Test: `tests/wissen_test.py`.

## Quiet Corner neu: „Doku zum Einschlafen“ auf Deutsch (seit 30.11.2026, Julius: „komplett umbauen“)

**Gilt vor den älteren Quiet-Corner-Abschnitten weiter unten.** Auf Quiet Corner kam kaum etwas an: reine Klang-Videos
treten gegen tausende fast gleiche Kanäle an, und weil der Kanal nicht per Telefon bestätigt ist (nur 15 Minuten erlaubt),
lehnte YouTube die 1-Stunden-Geschichten ab. Neu gibt es nur noch **ein Format: eine ruhig erzählte Wissens-Doku auf Deutsch**
(`doku.py`, `relax_mode` „doku“, Standard), 1 am Tag ab 18 Uhr, Stimme Thorsten, darunter leise die Szene, nach dem letzten
Kapitel läuft der Klang bis zur vollen Stunde weiter, dazu ein Teaser-Short mit Stimme. Ohne bestätigten Kanal baut die App
**gar nichts** (Hinweis im Reiter Quiet Corner, Push), damit keine abgelehnten Videos entstehen. Die englischen
Einschlaf-Geschichten (`sleep/`) und Sleep History (`sleep-history/`) sind **pausiert**: dafür keine neuen Skripte mehr schreiben.
Alter Modus bleibt im Code (`relax_mode` „alt“ über `/api/relax/settings`).

Für die tägliche Skript-Aufgabe: **1 Doku pro Tag** nach `doku/NNNN-kurzer-name.json` (nächste freie Nummer).
Solange in der Projekt-Memory nicht steht, dass Quiet Corner auf youtube.com/verify bestätigt ist, höchstens 5 Skripte in `doku/` insgesamt
(sonst stauen sie sich). Felder (Prüfung `doku.validate`, Test `tests/doku_test.py`):

- `id` (= Dateiname ohne .json), `title`: **Frage auf Deutsch**, höchstens ca. 60 Zeichen, ohne „zum Einschlafen“ (hängt die App an:
  „… | Doku zum Einschlafen 🌙“), kein Gedankenstrich. Muster der großen deutschen Kanäle: „Wie überlebten Wikinger den Winter?“,
  „Wie lebten Menschen im Mittelalter wirklich?“, „Warum können wir den Ozean nicht erforschen?“. Gewinner-Muster von
  60 Sekunden Wissen nutzen: „Was passiert in deinem Körper, wenn …?“, Du-Perspektive.
- `topic` (1 bis 2 Wörter), `thumb` (höchstens 3 Wörter, nicht der Titel), `scene` (regenzimmer, kamin, cafe, bibliothek, lagerfeuer),
  `about` (ein Satz), `teaser` (8 bis 30 Wörter, die Stimme liest ihn im Short), `tags` (optional, 3 bis 6), `sources` (mind. 2, echte
  Quellen aus der Web-Suche), `chapters`: mind. 3 (besser 6 bis 10) mit `title`, `icon` (1 Emoji), `text` (300 bis 900 Wörter).
- Insgesamt mindestens 2.500 Wörter, besser 4.000 bis 8.000 (ca. 40 bis 75 Minuten Stimme). Erstes Kapitel: kurzes Willkommen und
  2 Atemsätze, letztes endet mit „Gute Nacht.“
- Ton: ruhig, langsam, Du-Perspektive, kurze klare Sätze, **Zahlen als Wörter** („neunzig Minuten“, „zweitausenddreizehn“), keine
  Gedankenstriche, keine Spannungsspitzen, nichts Brutales, Kriege und Unglücke nur kurz und ruhig. Sagen als Sagen kennzeichnen.
- Fakten mit **zwei unabhängigen Quellen** prüfen, nichts erfinden, keine Gesundheits-, Geld- oder Rechtsratschläge.
- Themen abwechseln (Geschichte, Körper und Schlaf, Natur und Meer, Weltall, Alltag früher), jedes Thema nur einmal, vorher `doku/` ansehen.
  Themenideen: Wie überlebten Menschen im Mittelalter den Winter? Was passiert in deinem Körper, wenn du frierst? Wie lebten die Römer
  in Germanien? Warum ist das Meer salzig? Wie entstehen Wolken? Wie lebte man in einer Burg? Was passiert, wenn du träumst?
  Wie bauten die Ägypter die Pyramiden? Wie entsteht ein Gewitter? Wie sah ein Tag im alten Pompeji aus?
- Nach ca. 3 Wochen mit Julius Aufrufe, Wiedergabezeit und Abos ansehen.

## Quiet Corner: Einschlaf-Geschichten (seit 24.11.2026, Julius' Entscheidung)

Nach der Nischen-Recherche (Einschlaf-Geschichten: wenig Konkurrenz, 5 bis 12 $ pro 1.000 Aufrufe, ruhiges Hören über lange Zeit)
liest Quiet Corner jetzt eine **ausgedachte englische Geschichte** vor (`sleepstory.py`, Stimme `en_GB-northern_english_male-medium`,
Julius hat sie am 24.11. aus 4 Hörproben gewählt). Darunter läuft leise die Szene, danach weiter bis zur vollen Stunde.
Gibt es keine neue Geschichte, läuft wie bisher nur die Szene (`relax_stories` in der Config, Standard an).

- **Pausiert seit 30.11.2026** (ersetzt durch „Doku zum Einschlafen“, siehe oben). Früher: **eine neue Geschichte pro Tag** als `sleep/NNNN-kurzer-name.json` (nächste freie Nummer), Felder
  `id` (= Dateiname ohne .json), `title` (Englisch, 2 bis 6 Wörter), `thumb` (höchstens 3 Wörter), `scene` (eine aus `entspannung.SCENES`:
  regenzimmer, kamin, cafe, bibliothek, lagerfeuer), `about` (ein Satz, „An invented story about …. Not a true story.“), `text`.
- Text: Englisch, 2.500 bis 4.000 Wörter (ca. 25 bis 40 Minuten Sprache), Absätze mit Leerzeile, ruhig und gleichmäßig.
  Anfang: kurzes Willkommen und 2 Atemsätze. Mitte: langsame Bilder, keine Handlung mit Spannung, keine Cliffhanger, kein Streit.
  Ende: die Figur schlafen legen, dann direkt zu den Hörern („You can rest now.“) und „Goodnight.“
- **Jede Geschichte anders** (Ort, Figur, Jahreszeit, Rhythmus), nie dieselbe Schablone mit anderem Namen, sonst greift YouTubes Regel gegen
  Massenware (Stand 07.2026, „inauthentic content“). Vorher `sleep/` ansehen.
- Keine Ratschläge zu Gesundheit, Geld oder Recht, keine echten Personen, nichts als „wahre Geschichte“ ausgeben.
  Fakten (z. B. Geschichte eines Ortes) müssen stimmen, sonst nichts behaupten.
- Die Beschreibung weist selbst darauf hin, dass die Stimme synthetisch und die Geschichte ausgedacht ist (`sleepstory.DISCLOSURE`).
- Nach ca. 2 Wochen Zahlen ansehen (Aufrufe pro Tag, Wiedergabezeit). Wenn nicht besser als die reinen Szenen, wieder mehr Szenen.

### Quiet Corner: Lernmodus (seit 25.11.2026)

Die Zentrale lernt bei Quiet Corner jetzt aus den Aufrufen pro Tag (nur Aufrufe, keine Wiedergabezeit): Szene, Länge, **Titel-Stil**
(`klassisch`, `dauer`, `suche`), **Vorschaubild-Stil** (`links`, `mitte`), **Klang** (`klar`, `weich`) (Uhrzeit und Geschichte-oder-Szene lernt `learn_rows` ebenfalls).
Jede Option wird erst probiert, danach bekommt die beste 3 von 4 Videos (`entspannung.choose_style`). Anzeige im Reiter Quiet Corner unter „Was am besten läuft“.
Neue Stile nur in `entspannung.TITLE_STYLES` / `THUMB_STYLES` / `SOUND_STYLES` eintragen. Test: `tests/style_test.py`.

Teaser (Julius 25.11.2026: „immer Teaser“): Zu jedem langen Quiet-Corner-Video wird immer ein Teaser-Short gebaut (unabhängig von `relax_shorts`).
Klappt der Upload nicht, gibt es 3 Versuche, danach liegt er in `relax-teasers/` und `relax_retry_teasers` holt ihn bei der nächsten Prüfung nach. Test: `tests/teaser_test.py`.

## Zentrale: Aufbau und Einreich-Station (seit 26.11.2026, Julius' Wunsch)

- **Seitenleiste in 5 Gruppen** (Start, Kanäle, Geld, Auswertung, Einstellungen), große Reiter mit **Unterreitern** als Segment-Schalter,
  oben in jedem Reiter 3 bis 4 Kennzahlen. Adresse `#reiter/unterreiter` (alte Links wie `#kampagnen`, `#plan` gehen weiter, `ALIAS`).
  Neue Karten in `PAGES` (web/index.html) einem Unterreiter zuordnen, sonst stehen sie in allen. Unterreiter blenden mit Klasse `sub-off` aus,
  nie mit `hidden` (das setzen viele Karten selbst). Nur der sichtbare Reiter rendert (`render()` fragt `NAV.page`).
  Design: Hintergrund #0B0B0C, Glas-Karten mit Haarlinie, eine Akzentfarbe (Blau), Animationen nur transform/opacity, `prefers-reduced-motion` beachten.
  Nach Änderungen alle Reiter und Unterreiter am PC (1366 px) und Handy (390 px) laden: keine Konsolenfehler, kein seitliches Scrollen.
- **Einreich-Station** (`einreichen.py`): Gepostete Clips von Whop-Kampagnen stehen unter Kampagnen > Einreichen. Ein Klick kopiert den Link
  und öffnet die Kampagne, **absenden macht Julius selbst** (Content Rewards erlaubt keine Bots, keine Clipper-API). Nie automatisch einreichen,
  keine Browser-Automatisierung, keine inoffizielle API. Stand je Clip in `einreichen.json` (`eingereicht_at`, `skip`), Clips von vor dem
  26.11. ohne Eintrag zählen nicht als offen. Test: `tests/einreichen_test.py`.

## Ablauf-Übersicht wie n8n (seit 12.12.2026, Julius' Wunsch)

Julius 12.12.: „eine schöne Übersicht wie bei n8n, auch mit Mia, dass man sieht, wie jedes Video zur nächsten Station geht und wo es hakt.“
Zentrale > **Ablauf** (`#zentrale/ablauf`, Karten `#flowCard`, `#flowTrackCard`). `ablauf.py` baut aus den Dashboard-Daten (`/api/dashboard` → `ablauf`)
je Kanal eine Bahn mit Stationen: Hauptkanal (Skripte → Rendern → Prüfung → Upload → Kanal → Lernen), Clipi, Wissen, Englisch, Mia (PC → Figur → Gehirn → Show → Twitch).
Status je Station: ok (grün), work (blau, arbeitet), warn (orange), err (rot, hakt), off (grau). Oben „Hier hakt es“ mit Link zur Stelle, unten „Jedes Video auf seinem Weg“.
Liest nur, was das Dashboard schon hat (keine Dateien, kein Netz). **Board (Julius 12.12.: „großes Board, Module ein- und ausstecken, verschieben, aber nichts verändern“):** Umschalter Board/Liste (`flowMode`, Handy-Standard Liste), Module ziehen, Kabel antippen = ausstecken, vom rechten Punkt zum Modul ziehen = einstecken. Nur Anzeige, gespeichert im Browser (`localStorage` `flowBoard`), ändert nichts an der App. „Zurücksetzen“ stellt den Standard her. Seit 12.12. abends (Julius: „jedes Abteil eigene Größe, richtige Stecker, angenehm ineinander klicken“): Module je Art eigene Größe/Form/Farbe (`FB_SIZE`, `FB_TINT`), jede Bahn ein Abteil-Rahmen, der mit den Modulen wächst, Kabel mit Steckern und Buchsen, Stecker rastet nahe einem Eingang ein (Magnet `FB.SNAP`, Klick-Ton per WebAudio, kurzes Vibrieren), Stecker herausziehen zum Umstecken; Speicher `flowBoard2`. Neue Kanäle oder Stationen: eine `*_lane`-Funktion in `ablauf.py`, Symbol in `FLOW_ICON` (web/index.html). Test: `tests/ablauf_test.py`.
**Baukasten (18.12.2026, Julius: „richtiges Baukastensystem, Leitungen, man soll sehen, was durchläuft, raus zoomen, mehrere Tools“):** Board liegt in einem Fenster `.fl-vp` mit Zoom (Knöpfe, Strg + Mausrad, zwei Finger, 25 bis 220 %) und Verschieben, Ansicht in `localStorage` `flowView`. Werkzeugleiste: Auswählen, Verschieben, Stecken, Zoom, „Alles zeigen“. Leuchtpunkte auf den Kabeln kommen aus `fluss` je Station (`ablauf._node(..., fluss=, was=)`, 0 bis 4, z. B. wartende Skripte, fertige Videos); bei Rot bleiben sie rot vor dem Stecker stehen. Neue Bahn „Mehr in der Zentrale“ (`ablauf.mehr_lane`: Vorschaubilder, Kommentare, Community, Geld). Bahnen stehen in zwei Spalten. Stecken ändert weiter nichts an der App.

## Startseite „Alle Kanäle“ mit Baukasten (seit 17.12.2026, Julius' Plan)

Julius 17.12.: Zentrale ruhig, klar, wenig Text, keine Agenten und kein „Was als Nächstes kommt“ auf der Startseite, für beliebig viele Kanäle.
Zentrale > **Heute** (`#zentrale/heute`): `#zbHead` (Zeitraum 7 Tage / 30 Tage / Gesamt, `localStorage` `zbRange`), `#zbKpis` (Aufrufe und Abos aller Kanäle zusammen mit Veränderung und Kurve, Ampel je Kanal),
`#zbCard` Baukasten (je Kanal eine Reihe: Kanal-Modul → Stationen aus `ablauf.py` → Ergebnis, SVG-Kabel grün ruhig, gelb pulsiert, rot nur die betroffene Linie; Filter Kanal und „Nur Fehler“, Antippen öffnet die Seitenleiste rechts `#zbOv`, Details eingeklappt).
Der alte Inhalt von Heute (Gruß, Plan, beste Shorts, Laufband) steht unter **Mehr**. Fehlerleiste `#errBar` oben nur bei Rot. Seitenleiste: „Kanäle“ klappt auf (`navCh`), Ampel je Kanal (`data-ch`), „Kanal hinzufügen“, Icon-Leiste (`#railT`, `navRail`).
**Daten:** `ablauf.channels` baut aus `ablauf.CHANNELS` die Liste `ablauf.kanaele` (Name, Bild, Aufrufe, Abos, Ampel = schlechteste Station). **Neuer Kanal:** eine `*_lane`-Funktion plus ein Eintrag in `CHANNELS`, die Startseite und die Seitenleiste nehmen ihn von selbst.
`store.record_history(..., chans=)` speichert Aufrufe/Abos der anderen Kanäle je Stunde unter `ch`, daraus rechnet die Startseite die Summe. Test: `tests/ablauf_test.py`.

## KI-Team: Schlüssel, Agenten, Fragen per ntfy (seit 17./18.12.2026, Julius' Wunsch)

Julius 17.12.: mehrere API-Schlüssel eintragen, ein Team aus KI-Agenten soll dauerhaft alle Kanäle analysieren und besser machen, im Baukasten
ansteckbar. 18.12.: „dass die KI mich fragen kann, wenn sie was beheben will, und es dann direkt umsetzt“, „über ntfy nach Erlaubnis fragen“.

- `ki.py`: Schlüssel nur in der Config (`ki_keys`), Oberfläche sieht nur die letzten 4 Zeichen, Fehlertexte über `ki._clean`. Team: Analyst, Titel-Coach,
  Scout, Wächter, Kanal-Betreuer (Bericht je angestecktem Kanal, JSON), Chef (3 Schritte als JSON, `parse_steps`). Lauf morgens ab `ki_hour` (7)
  und abends ab `ki_hour2` (18, nur Analyst + Chef), Tageslimit `ki_max_calls` (12), bei Fehler springt der nächste Schlüssel ein.
- **Vorschläge** (`ki.json` → `vorschlaege`): `art` „aktion“ nur für `SAFE_ACTIONS` (autor = Skripte holen, analyst = Zahlen laden, clipper = Eingang prüfen),
  alles andere „aufgabe“ für Claude. Ja (`/api/ki/vorschlag`, `server.ki_vorschlag`): aktion macht `server.safe_run` sofort, aufgabe geht per ntfy `#ki`
  an Claude plus Prompt zum Kopieren. Nein wird gemerkt (`gelernt`), der Chef bekommt das im nächsten Lauf. Offene Vorschläge verfallen nach 3 Tagen.
  `ki_auto_sicher` (Standard aus): sichere Schritte ohne Frage tun. **Nie hochladen, posten oder Einstellungen ändern.**
- **Fragen per ntfy** (`server.ki_ask`): je neuem Vorschlag eine Nachricht mit Knöpfen „Ja, umsetzen“ / „Nein“ (HTTP-Aktion vom Handy an `base_url/ki/antwort`)
  und „Ansehen“. Der Knopf trägt nur einen Einmal-Code (`token`, nie in `/api/dashboard`), `/ki/antwort` läuft ohne Passwort, nimmt nur offene Vorschläge.
  Geht nur, wenn das Handy die Zentrale erreicht (WLAN zu Hause), sonst in der Zentrale antworten.
- Zentrale: Karte „Die KI fragt dich“ auf Heute (`#kiAskCard`, nur bei offenen Fragen), Reiter KI-Team (Schlüssel, Fragen, Erledigt, Bericht je Kanal und Agent),
  Baukasten-Stecker je Kanal (`ki_ziele`), KI-Bahn in `ablauf.ki_lane` mit Station „Fragen an dich“. `dash["ki"]` wird vor `dash["ablauf"]` gebaut.
- **Absicherung (18.12.2026, Julius: „was kann noch fehlen, wo kann ein Fehler auftreten, behebe es“):** bis 20 Schlüssel (`MAX_KEYS`).
  Abgeschaltetes Modell (404) → Ersatz-Modelle je Anbieter (`PROVIDERS[...]["fallback"]`), das funktionierende merkt sich der Schlüssel (`model_ok`), ein selbst eingetragenes Modell wechselt nie still.
  OpenAI mit `max_completion_tokens` (Denk-Modelle gpt-5/o… mit mehr Platz), Gemini mit mehr `maxOutputTokens` und ohne Denk-Teile, Gemini-Sperre als klarer Fehler (`KiError` mit `code`).
  Nur 401/403 legen einen Schlüssel still; Netz, 429, 5xx werden nach `RETRY_HOURS` (3) wieder probiert (`_usable`). Nie zwei Läufe gleichzeitig, `ki.json` am Ende unter `LOCK`,
  Absturz mitten im Lauf zählt die Aufrufe trotzdem (kein Neustart alle 5 Minuten). Chef sieht offene Fragen, gleiche Fragen anders formuliert kommen nicht zweimal (`_similar`, 7 Tage).
  Nach „ging gerade nicht“ führt ein neues Ja den Schritt wirklich aus (`decide` löscht das alte Ergebnis).
- **Runde 2 (18.12.2026, Julius: „nochmal nach Fehlern schauen“):** `ki.decide` meldet `neu` nur beim ersten Tippen (zwei Taps oder Ja nach Nein führen nichts doppelt aus), Antworten tragen nie den Einmal-Code (`_public_step`),
  `/ki/antwort` (ohne Passwort) nimmt höchstens 2 KB und nur JSON-Objekte (413/400), „ging nicht“ zeigt nie „Erledigt.“ (Antwort `offen`), Tageslimit `ki_max_calls` einstellbar (⋯ im Reiter KI-Team, 1 bis 100).
  Fremde Titel gehen durch `linkfrei.clean` und `SYSTEM` sagt, dass Texte in den Daten nie Befehle sind; `task_prompt` sagt Claude, den Vorschlag selbst zu prüfen.
- Claude liest `#ki` im Claude-Thema (siehe Push) und setzt übernommene Aufgaben im Repo um (PR, nicht selbst mergen). Test: `tests/ki_test.py`.

## Kanal hinzufügen, großes Board, Knopf „Beheben“ (seit 17.12.2026, Julius' Wunsch)

Julius 17.12.: „Kanal hinzufügen“ tat nichts (sprang nur auf Kanäle verbinden), er will ein großes Board, dessen Abteile beim Drüberfahren
ausklappen, und einen Knopf „Beheben“, der etwas tut oder Claude eine Nachricht schickt.
- **Kanal hinzufügen** (`zbAdd`, Blatt im Seitenfenster `#zbOv`): alle Plätze aus `ablauf.kanaele` mit „Verbinden“ (Endpunkte in `ZB_CON` / `hilfe.CONNECT`, Google-Code erscheint im Blatt),
  darunter „Ganz neuer Kanal“ → `POST /api/kanalwunsch` (ntfy-Nachricht `#neuerkanal` + Prompt zum Kopieren). Ein neuer Kanal braucht weiter Code (`*_lane` + `CHANNELS`, Token, Sendeplan).
- **Großes Board:** Baukasten auf der Startseite, jede Bahn ein Abteil, Maus drüber (ab 961 px, mit Hover) klappt `.zb-pop` mit allen Stationen und vollem Satz aus (nur opacity/transform, verschiebt nichts).
- **Beheben** (`POST /api/beheben`, `server.beheben`, `hilfe.py`): fehlt die Verbindung → Blatt „Kanal hinzufügen“; sonst ein sicherer Schritt (`hilfe.SAFE`: Skripte holen, Zahlen laden, Clip-Eingang prüfen, **nie Upload oder Posten**),
  dann `push.send(..., force=True)` mit `#beheben` (vom Nutzer ausgelöst, darum direkt und nicht über `push.alert`) und ein Prompt zum Kopieren. Zugangsdaten werden aus Texten entfernt (`hilfe._clean`). Verlauf in `hilfe.json`.
- **Claude liest mit:** Trägt Julius bei Push sein Claude-Thema als „Eigenes Thema“ ein, landen `#beheben` und `#neuerkanal` dort, wo Claude nachsieht. Test: `tests/hilfe_test.py`.

## Oberfläche: wenige Knöpfe, jeder Teil erklärt sich in einem Satz (seit 26.11.2026, Julius' Wunsch)

Liste aller Knöpfe mit Gruppe: `docs/ui-knoepfe.md` (bei neuen Knöpfen dort nachtragen). Sichtbar waren 268, jetzt 121.

- Jeder neue Knopf bekommt eine Gruppe. **A (oft)** bleibt sichtbar, höchstens 1 bis 2 Hauptknöpfe je Karte, als klarer Apple-Knopf.
  **B (selten)** kommt in `uiDots(key, [knöpfe], label)` („⋯“) oder `uiFold(key, "Einstellungen", [...], hinweis)` unten in der Karte.
  **C (macht die App selbst)** wird nur als Satz angezeigt („Läuft automatisch · nächster Upload 18:00“); der Regler gehört
  unter Kanäle > Erweitert (`#advBox`, aufgebaut in `uiBuild`) oder in den Agenten hinter „Mehr anzeigen“.
- Jede neue Karte bekommt einen Eintrag in `UI_CARDS` (web/index.html): `what` (ein Satz „Was macht das?“), `st` (Status in einem Wort:
  ok/warn/err/todo/off/done plus höchstens 2 Kennzahlen), optional `set`/`fold`/`dots`. Jeder neue Reiter oder Unterreiter einen Satz
  „Hier siehst du …“ in `INTRO` (sonst schlägt `tests/ui_test.py` fehl). Neue Agenten einen Satz in `AGENT_WHAT`.
- Fachbegriffe in `TERMS` mit einem Satz Erklärung eintragen (zeigt die App einmal je Karte als Tooltip).
- Nichts löschen, nur umziehen. Alte `#reiter`-Links müssen weiter gehen (`ALIAS`). Offen/zu von „⋯“ und „Einstellungen“ merkt sich `S.open`.
- Nach Änderungen alle Reiter am PC (1366 px) und Handy (390 px) laden: keine Konsolenfehler, kein seitliches Scrollen, Knöpfe zählen
  (sichtbare button, a.btn, input, select, summary außerhalb geschlossener `details`), die Zahl darf nicht wieder steigen.

## Späte Plätze an Clipi für Content-Rewards-Clips (seit 26.11.2026, Julius' Phase D)

Publisher-Einstellung `abgabe_ab` (Standard 11, 0 = aus): Ab diesem Sendeplatz des Tages lädt **Clipi** statt eines KI-Shorts den wertvollsten
freigegebenen Content-Rewards-Clip hoch (`abgabe.py`, `server.post_abgabe`, läuft im Scheduler vor dem normalen Upload).

- **Reihenfolge:** Wert = YouTube-Rate × Restbudget. Kampagnen ohne Budget-Angabe kommen nach denen mit Budget.
- **Kampagnen raus:**
  - Status nicht „läuft“.
  - Keine YouTube-Rate.
  - Unter 10 % Budget übrig.
  - Keine Vorgaben eingetragen (`rules` fehlt).
- **Clips raus:**
  - Kürzer als `min_len`.
  - Pflicht-Text fehlt in der Beschreibung.
  - Verbotenes Wort in Titel, Beschreibung oder Text.
- **Ohne passenden Clip oder Clip-Kanal bleibt der Platz beim Hauptkanal.** Fehler beim Upload ebenso: Der Hauptkanal lädt dann wie immer.
- **Eintrag in `uploads`:** `abgabe: true`, `slot_nr`, `channel: "clips"`. Danach steht der Clip in der Einreich-Station.
  Einreichen macht weiterhin **nur Julius** (keine Bots bei Content Rewards).
- Das ist die einzige Stelle, an der Content-Rewards-Clips von selbst gepostet werden. `clips.auto_allowed` bleibt für alle anderen Wege bei Nein.
- **Karte „Späte Plätze für Kampagnen-Clips“** (Hauptkanal > Sendeplan): heute abgegeben, nächster Clip, Gründe fürs Überspringen.
  Nach 14 Tagen kommt der Vergleich `abgabe.compare`: Clips gegen dieselben Plätze auf dem Hauptkanal in den 14 Tagen davor.
  Liegt der Hauptkanal dort gleichauf oder vorn, Julius vorschlagen, die Zahl höher zu setzen.

## Push-Nachrichten über ntfy.sh (seit 26.11.2026, Julius' Phase E)

`push.py` schickt kostenlos über ntfy.sh. `server.push_worker` ruft jede Minute `push.tick()` auf.

- **Thema** (`ntfy_topic`): entsteht in `store.init` als langer Zufallsname. Nie ins Repo, in Logs oder in Nachrichten an andere schreiben.
- **Inhalt:** nur Zahlen und Titel, keine Zugangsdaten. Links gehen auf `base_url`; die merkt sich der Server beim Öffnen der Zentrale.
- **Sofort-Meldungen** laufen über `push.alert(key, text)`. Jede Sache wird nur einmal gemeldet (`key`), gesammelt und höchstens 1 pro Stunde gesendet (`flush`).
  Neue Anlässe nur so einbauen, nie `send` direkt für Warnungen nutzen.
- **Berichte:**
  - Tagesbericht ab `ntfy_hour` (Standard 19).
  - Wochenbericht sonntags 18 Uhr mit den Schwellen des Partnerprogramms aus `push.YPP`. Ab 01.02.2027 gelten die doppelten Werte laut blog.youtube.
- **`ntfy_on: false` oder kein Thema:** Es wird nichts gesendet. Der Test-Knopf ist die Ausnahme.
- **Eigenes Thema** (seit 17.12.2026, Julius: Claude soll ihm wirklich schreiben können): Einstellungen > Feld „Eigenes Thema“ (`POST /api/push/settings` mit `topic`, `push.valid_topic`).
  So landen Zentrale und Claude-Nachrichten im selben Thema. Das Thema steht nur in der Projekt-Memory, nie im Repo.
- **Test:** `tests/push_test.py` ersetzt HTTP über `push._send_impl`. Nie echte Nachrichten aus Tests senden.

## Kampagnen-Vorschläge aus der öffentlichen Übersicht (seit 26.11.2026, Julius' Phase F)

`vorschlaege.py`, alle 6 Stunden aus dem Scheduler (`server.py`, erster Lauf ca. 6 Minuten nach dem Start). Karte `#vsCard` unter Kampagnen > Kampagnen.

- **Gelesen wird nur Öffentliches:** die Übersicht `contentrewards.com/c/discover/clipping` (Liste aus dem JSON-LD der Seite) und höchstens
  `MAX_DETAILS` (8) Kampagnenseiten pro Lauf, 2 s Pause dazwischen. Vor jedem Lauf `robots.txt` prüfen (`allowed`); verbietet sie es, nichts lesen.
  Keine Anmeldung, keine Browser-Automatisierung, keine API von Content Rewards.
- **Filter:** YouTube-Rate ≥ 1 $/1k, Budget unter 50 % verbraucht, „Accepting clips“, Material gestellt („Reference materials N files“),
  kein Pflicht-Anteil an US-Publikum (`US_ONLY`). Sortierung: Deutsch, dann Nische, dann Rate.
- **„Verknüpfen“** ruft nur `whop.add` auf. **Nie beitreten, nie einreichen**, das macht Julius selbst.
- Push über `push.alert("camp:<id>", …)`, nur ab 2 $/1k (`PUSH_RATE`) und nur einmal je Kampagne (`notified`).
- Baut Content Rewards die Seite um (kein JSON-LD mehr), zeigt die Karte den Fehler und die alten Vorschläge bleiben. Dann `parse_overview` anpassen.
- Test: `tests/vorschlaege_test.py` (nachgebaute Seiten, kein Netz).

## Sonntags-Zusammenschnitt (seit 26.11.2026, Julius' Phase G)

`zusammenschnitt.py`, aus dem Scheduler (`server.run_wochenschnitt`). Sonntag ab 14 Uhr bauen, ab 17 Uhr hochladen; danach steht der Tag
in `long_slots`, das normale lange Video (19 Uhr) entfällt. Ohne Erfolg (zu wenig Shorts, Fehler) läuft das lange Video wie immer.

- **Auswahl** (`pick`): `learn.relative` der letzten 7 Tage, nur eigene KI-Shorts des Hauptkanals (`eligible`: kein `kind: clip`,
  kein `channel: clips`, kein `abgabe`, kein `lang`, kein Firmen-Spiel). Mindestens 8 (`MIN_CLIPS`), aufgefüllt bis ca. 8 Minuten, höchstens 10.
- **Bild:** Neu rendern im Querformat würde den Server viele Stunden blockieren, darum 9:16 in der Mitte, dahinter dieselbe Szene
  groß + weich + dunkler (ffmpeg, `clip_video`). Intro, Karten „Platz N“ und Schluss-Frage mit der Stimme „klar“ (`server.speak_klar`).
  Platz 1 zum Schluss. Kapitel in der Beschreibung (ab 0:00), Thumbnail mit Figur des besten Shorts.
- **Aufbewahren:** `publish` legt jeden KI-Short in `data/woche/` ab (`keep`), `prune` löscht nach 8 Tagen und behält von den
  bewerteten nur die besten `KEEP_TOP` (30).
- Upload-Eintrag: `lang: true`, `zusammenschnitt: true`, `sources`. Lern-Merkmal „Zusammenschnitt (lange Videos)“ (`store.posted_items`).
- Keine neuen Skripte nötig, die tägliche Aufgabe ändert sich nicht. Test: `tests/zusammenschnitt_test.py` (echtes ffmpeg, kein Netz).


## Englischer Kanal „EN“ (seit 26.11.2026, Julius' Phase H)

`en.py`, eigener Token `en_token` (Reiter Kanäle > Englisch), `server.en_worker`. Uploads stehen in `en.json`, **nicht** in `state.json`
(sonst verfälschen sie Lernmodus und 15-am-Tag-Grenze des Hauptkanals). 2 am Tag um 21 und 1 Uhr (`en_hours`), Stimme `english`
(Piper `en_GB-northern_english_male-medium`), englische Untertitel (`cartoon.word_times(..., "en")`), kein Abo-Aufruf, eigener Lernmodus.

Für die tägliche Skript-Aufgabe (zusätzlich zu den 15 deutschen, zählt nicht zum Mix):

- **Höchstens 2 Skripte am Tag** nach `seed-en/NNNN-kurzer-name.json` (nächste freie Nummer). Nur solange weniger als 6 Skripte
  in `seed-en/` noch nicht hochgeladen sind (sonst stauen sie sich, solange der Kanal nicht verbunden ist), sonst den Tag auslassen.
- **Vorlage:** aus `docs/nische.json` → `en_quellen` (deutsche Shorts mit mind. 1.500 Aufrufen oder beste 10 %). Nie eine Vorlage zweimal:
  `"quelle"` = slug des deutschen Shorts, vorher in `seed-en/` prüfen. Keine erzählten Ich-Geschichten, keine Firmen-Folgen, keine Clips.
- **Neu auf Englisch schreiben, nicht Wort für Wort übersetzen:** gleicher Aufbau und gleiche Fakten, aber natürliches Englisch,
  kurze Sätze, erster Satz höchstens 12 Wörter, 40 bis 85 Wörter, Auflösung im vorletzten Satz, 2 bis 4 `*keywords*`.
  Deutsche Beispiele (Euro, deutsche Orte, deutsche Schulfächer) auf englische umstellen, wenn die Fakten das erlauben.
- Felder wie im deutschen Skript (`segments`, `title`, `description`, `tags`, `thumb_text` auf Englisch, `frage` auf Englisch), dazu
  `"slug": "en-…"` (eindeutig) und `"quelle"`. `"ende": "loop"` übernehmen, wenn die Vorlage es hat. `welt`/`stil` wie die Vorlage.
- Titel höchstens 60 Zeichen, kein Gedankenstrich, kein „subscribe“ im Text (die App setzt die Fußzeile), keine erfundenen Zahlen.
- Test: `tests/en_test.py` prüft jedes Skript in `seed-en/` (gültig, englisch, Quelle, Thumbnail-Text).

## Die ganze Geschichte (seit 27.11.2026, Julius' Phase I)

Format für lange Videos: eine große Geschichte komplett und mit Kapiteln. **Nur Stoffe ohne Urheberrecht:** Mythologie (griechisch,
nordisch, ägyptisch), echte Geschichte (Römisches Reich, Wikinger, Titanic, Pyramiden), Märchen und Sagen (Grimm, Nibelungen) und echte Rätsel.
Keine Filme, Serien, Spiele oder Bücher mit Urheberrecht, keine fremden Clips, Bilder oder Musik, nur das Format ist übernommen.
Fakten mit **zwei unabhängigen Quellen** prüfen (Web-Suche), Quellen ins Skript schreiben, **Sagen als Sagen kennzeichnen**
(„Die Sage erzählt …“, „Laut der Legende …“), nichts erfinden.

### Teil 1: Quiet Corner „Sleep History“ (`sleephistory.py`)

- **Pausiert seit 30.11.2026** (ersetzt durch „Doku zum Einschlafen“, siehe oben). Früher: **2 Mal pro Woche** (Montag und Donnerstag) ein Skript nach `sleep-history/NNNN-kurzer-name.json`
  (nächste freie Nummer). Nur solange höchstens 3 Skripte noch nicht gesendet sind (stehen nicht in `relax_uploads` mit `history`), sonst auslassen.
- Felder: `id` (= Dateiname ohne .json), `title` (**„The Entire Story of <Topic>“**, die App hängt „to Fall Asleep To 🌙 | N Hours“ an),
  `topic`, `thumb` (höchstens 3 Wörter), `scene` (eine aus `entspannung.SCENES`: regenzimmer, kamin, cafe, bibliothek, lagerfeuer),
  `about` (ein Satz), `sources` (mind. 2), `chapters` (mind. 3, besser 8 bis 12) mit je `title`, `icon` (1 Emoji) und `text`
  (**400 bis 900 Wörter** je Kapitel, Englisch, Absätze mit Leerzeile).
- Ton: ruhig, langsam, gleichmäßig. Erstes Kapitel mit kurzem Willkommen und 2 Atemsätzen, letztes endet mit „You can rest now.“ und „Goodnight.“
  **Keine Spannungsspitzen, keine brutalen Details**, Schlachten, Tode und Katastrophen nur kurz und ruhig zusammenfassen. Keine Cliffhanger.
- Themenliste (je Thema nur einmal, vorher `sleep-history/` prüfen): Ancient Rome (erledigt), Ancient Egypt, the Pyramids of Giza,
  the Vikings, Norse Mythology, Greek Mythology, Ancient Greece, the Byzantine Empire, the Silk Road, the Titanic (ruhig, ohne Todesszenen),
  Medieval Castles, the Hanseatic League, the Library of Alexandria, the Brothers Grimm and their tales, the Nibelungenlied,
  the Celts, Ancient Mesopotamia, the Maya, the Great Wall of China, the Age of Sail.
- Die App: Szene als Endlosbild, Kapitel-Karten blenden ein, Kapitel beginnen auf vollen Minuten, Länge auf volle Stunde (1 bis 3 h).
  Lernmodus vergleicht „Sleep History“ mit „Geschichte“ und „Szene“ (`learn_rows`, `sleephistory.gap_days`): Start alle 3 Tage,
  bei 4 Videos je Seite und 80 % sicher vorn alle 2 Tage, hinten alle 7. Test: `tests/sleephistory_test.py`.

### Teil 2: Hauptkanal „Die ganze Geschichte“ (`ganze.py`)

- Für die tägliche Aufgabe: **1 pro Woche** (Mittwoch, damit es bis Samstag auf dem Server ist) nach `seed-long/NNNN-kurzer-name.json`.
  Nur wenn kein ungesendetes Skript mehr in `seed-long/` liegt.
- Felder wie ein langes Cartoon-Skript (`stil` cartoon, `laenge` lang, `welt` optional block), dazu `"format": "ganze"`, `thema` (1 bis 3 Wörter,
  wird riesig im Thumbnail), `title` mit Platzhalter **„Die GANZE Geschichte von/der … in {min} Minuten“** (die App setzt die echte Minutenzahl),
  `quellen` (mind. 2), `frage`, und `kapitel`: Liste mit `titel` (höchstens ca. 30 Zeichen) und `segments` (wie sonst, Szenen-Wortschatz aus `cartoon.py`).
- Länge: 2.700 bis 7.500 Wörter (ca. 15 bis 40 Minuten), 8 bis 14 Kapitel. Stimme setzt die App auf „klar“. Spannend erzählt, aber ehrlich.
- In jedem Kapitel 1 bis 2 Sätze mit `"kurz": true` markieren: der stärkste Einstieg für einen Short (krasse Lage oder Frage, höchstens 12 Wörter).
  Daraus schneidet die App 5 Shorts (`ganze.moments`, Hook-Prüfung), 1 am Tag ab dem Sonntag.
- Themen (je einmal, vorher `seed-long/` prüfen): Griechische Götter (erledigt), Römisches Reich, Wikinger, Nordische Götter, Ägyptische Götter,
  Pyramiden, Titanic, Nibelungen, Grimms Märchen und woher sie kommen, Troja, Kolumbus' Fahrt, Pompeji, Atlantis (als Sage), Djatlow-Pass (echtes Rätsel).
- Merkmal „Ganze Geschichte (lange Videos)“ vergleicht mit normalen langen Videos (Aufrufe, Wiedergabezeit). Ca. nach 4 Wochen Julius die Zahlen zeigen.
- Test: `tests/ganze_test.py`.

Lange Videos (Julius 28.11.2026: alle 1- und 3-Stunden-Videos „Verarbeitung abgebrochen, Video ist zu lang“): Ein Kanal ohne Telefon-Bestätigung (youtube.com/verify)
darf nur 15 Minuten hochladen. `server.relax_long_cap` fragt vor jedem Bau `yt.long_uploads_status` (channels.list `longUploadsStatus`) und begrenzt auf 15 Minuten,
solange der Kanal nicht „allowed“ ist (Hinweis mit Link im Reiter Quiet Corner, `verify`). Danach hebt es die Grenze selbst auf.
`relax_check_uploads` prüft alle Uploads ohne Haken (nicht nur 3 Tage), löscht abgelehnte Videos samt Teaser vom Kanal und gibt den Platz zurück. Test: `tests/verify_test.py`.

## Musik unter Clipi-Clips (seit 30.11.2026, Julius' Wunsch)

`musik.py`: Clipi legt unter Schnellschnitt-Clips und unter Videos mit Modus „Ganz posten, mit Musik darunter“ **nur Julius'
hochgeladene Musik** (Zentrale > Clipi > „Deine Musik für Clipi“: Videos oder Musik-Dateien, nur der Ton wird genommen,
Ordner `<DATA>/musik/`, Liste `musik.json` mit `source` und `license`). Ohne Uploads laufen die Clips ohne Musik.
Die Musik duckt sich unter die Sprache (Sidechain, Sprache ca. 17 dB über der Musik, Test `tests/musik_test.py`).
Erlaubte Lizenzen: YouTube Audio Library, CC0, CC BY/BY-SA (Namensnennung schreibt die App in die Beschreibung), selbst gemacht.
Nie NC, ND oder Charts-Songs ohne Lizenz (Content ID). Clipi lernt, welcher Track am besten läuft (Merkmal „Musik“, `clips.pick_music`).
**Schon Musik im Video (seit 09.12.2026, Julius' Wunsch):** Vor dem Drunterlegen prüft `musik.has_music` den Ton (50-ms-Fenster: Sprache allein hat viele leise Stellen, mit Musikteppich fast keine, Grenze `QUIET_SHARE`). Hat das Video schon Musik, legt Clipi keine zweite darunter (`clip.music_skip`, beim Schnellschnitt zählt der Clip nicht fürs Musik-Lernen, bei „ganz, mit Musik“ Hinweis im Log). Lauter Dauerlärm (Wind, Menge) kann auch als Musik gelten, dann eben ohne Zusatz-Musik. Test: `tests/musik_erkennen_test.py`.
Die selbst erzeugten Stile (`musik.STYLES`, `audio.phonk_music`/`lofi_music`) laufen **nicht** auf Clipi; Julius: „wenn dann für
60 Sekunden Wissen“. Der Hauptkanal hat schon eigene Musik-Stile (`learn.MUSIC_FOR_MOOD`); Phonk/Lo-Fi dort erst nach der
Auswertung am 5.12. als Test vorschlagen.
**Update 30.11.2026 abends (Julius: „als Test bis 5. Dezember“):** Erklärvideos auf dem Hauptkanal vergleichen bis 5.12.
nur **Beat gegen Phonk** (`learn.MUSIC_FOR_MOOD["neugierig"]`; Spannung, Leicht, Drop und Lo-Fi pausieren dort, Julius' Wahl). Am 5.12. unter „Was am besten funktioniert“ > Musik ansehen und Julius sagen,
ob sie bleiben oder wieder raus. „Ganz posten, wie es ist“ bleibt unverändert, Kampagnen-Clips bekommen keine Clipi-Musik.

## Firmen-Spiel pausiert (seit 29.11.2026, Julius' Entscheidung)

Die Firmen-Folgen (Abo Motors, Burger, Rakete, Games, täglich 20 Uhr) bekamen in der zweiten Woche fast alle 0 bis 8 Aufrufe.
Darum `firma_on` (Standard `false`): `store.firma_hour(cfg)` gibt dann `None`, nichts wird geplant, gerendert oder hochgeladen,
und der Vorrat der normalen Shorts rendert auch um 20 Uhr weiter. Code, Spielstand (`firma.json`) und alte Videos bleiben.
Wieder an: Kanäle > Erweitert > Sendezeiten und Sichtbarkeit > „Firmen-Spiel“ auf „An“. Die 8 Shorts + langes Video bleiben gleich.

## Mia auf Twitch (seit 08.12.2026, Julius' Wunsch)

Julius' KI-VTuberin „Mia“ (Open-LLM-VTuber + Mia-Show, Dateien in `/mnt/project-files/vtuber-mia/`) läuft **nicht** in diesem Repo,
sondern auf seinem eigenen Windows-PC (GTX 1050 Ti). Die Zentrale zeigt nur den Stand: Reiter Kanäle > „Mia (Twitch)“ (`#mia`, `mia.py`).

- `mia_worker` fragt jede Minute `http://<mia_url>:12400/status` (Mia-Show) und öffentlich DecAPI (Live, Zuschauer, Follower, ohne Schlüssel).
  Config `mia_url`, `mia_twitch` (Karte „Einrichten“). Live-Minuten und Zuschauer pro Tag in `mia.json` (35 Tage) für den Affiliate-Fortschritt.
- Ampel: grün alles ok, gelb Mia läuft aber nicht live, rot ein Teil fehlt in der Sendezeit, grau außerhalb der Sendezeit oder nicht eingerichtet.
  Push nur über `push.alert`, wenn Mia in der Sendezeit über 10 Minuten nicht antwortet.
- Nichts auf Twitch schreiben, nichts automatisch posten. Test: `tests/mia_test.py`.

## Stimme von ElevenLabs (seit 08.12.2026, Julius' Wunsch)

`elevenlabs.py` (Modell `eleven_multilingual_v2`, Ton `pcm_24000`), Karte „Stimme von ElevenLabs“ unter Kanäle > Erweitert > Mehr Einstellungen,
Config `eleven_key`, `eleven_voice`, `eleven_voice_warm`. Geht vor Fish Audio (`server.video_voice`), fällt bei Fehlern auf Piper zurück
(`make_short`, `tts.say`). **Den Schlüssel nie ins Repo, in Tests, Logs oder Notizen schreiben**, nur Julius trägt ihn in der Zentrale ein.
Gratis-Tarif erlaubt keine kommerzielle Nutzung, für den monetarisierten Kanal braucht es einen bezahlten Tarif. Test: `tests/elevenlabs_test.py`.

## Leeres Guthaben: die eingebaute Stimme spricht (seit 01.01.2027, Julius, gilt vor „nie die Ersatz-Stimme“)

Meldet ElevenLabs „Guthaben leer“, sprechen auch die neuen Kanäle (`stimmen.PC`) mit Piper (`stimmen.leer`, alle 6 Stunden wird ElevenLabs neu probiert).
Bei Netz- oder Schlüsselfehlern warten sie weiter. Test: `tests/stimme_leer_test.py`.

## Stimme mit Gefühl (seit 01.01.2027, Julius hat die Hörprobe „Enniah mit Gefühl“ ausgesucht)

Deutsche Sätze von Enniah spricht `eleven_v3` (`elevenlabs.GEFUEHL_STIMMEN`): Frage = neugierig, Ausruf = begeistert, Pausen höchstens 0,35 s. v3 kostet doppelt so viel wie Flash,
darum nur, wenn das Guthaben reicht (`guthaben.gefuehl_drin`), sonst und bei jedem Fehler spricht Flash. In Skripte **keine** Wörter in Klammern schreiben (andere Stimmen lesen sie vor).
Test: `tests/stimme_gefuehl_test.py`.

## Piper-Stimme verbessert (seit 08.12.2026, Julius: „1 und 3 verbinden“)

Julius mochte von 5 Hörproben die heutige Stimme (1) und „Pausen und Wärme“ (3) am besten. Die App verbindet beides:
`make_short.speak_piper` setzt an Komma, Doppelpunkt und Semikolon eine Atempause von 0,09 s (`CLAUSE_PAUSE`, Teile unter 3 Wörtern bleiben zusammen,
Tempo unverändert) und `AUDIO_FILTER` hat etwas mehr Tiefe (110 Hz) und weniger scharfe Höhen (5,5 kHz). Test: `tests/piper_pausen_test.py`.
Hörproben: `/mnt/project-files/auto-youtube/stimmen-test/`. Weitere Wünsche (zu hoch, zu hektisch, zu dumpf) dort nachstellen.

**Klarer seit 12.12.2026 (Julius: „die Sachen einbauen, dass sich die Stimme besser anhört“, nach der Repo-Suche zur Stimme):**
`make_short._resample` rechnet Tonhöhe, Abtastrate und das Hochrechnen auf 44,1 kHz bandbegrenzt um (Fourier, nur numpy).
Vorher lineare Zwischenwerte: bei 8 kHz ca. 3,5 dB leiser und Klirren nur ca. 10 dB unter dem Ton, die Stimme klang dumpf.
`make_short.spoken` lässt Piper Jahreszahlen 1100 bis 1999 richtig lesen („neunzehnhundertneunundneunzig“ statt „eintausend neunhundert …“),
außer vor einem großgeschriebenen Wort („1600 Meter“). Kein fremder Code, keine neue Stimme, nur unsere Piper-Kette.
Hörproben vorher/nachher: `/mnt/project-files/auto-youtube/stimmen-test/klang-12-12/`. Klingt es zu scharf, zuerst den 5,5-kHz-Wert in `AUDIO_FILTER` senken.
Test: `tests/stimme_klang_test.py`.

**Energie und Betonung seit 12.12.2026 (Julius: „energie und betonung finde ich gut“, Hörtest C, Ordner `stimmen-test/motiviert-12-12/`):**
`SPEED` 0,82 (ca. 7 % flotter), `CLAUSE_PAUSE` 0,06, `AUDIO_FILTER` mit Präsenz bei 2,8 kHz statt Senke bei 3,2 kHz und dichterem Kompressor.
`make_short.emphasize` hebt `*Schlüsselwörter*` um 2,5 dB an, `arc_factor` spricht den ersten Satz 4 % zügiger und den vorletzten (Auflösung) 4 % ruhiger.
Nur Piper-Stimmen. Ideen aus Podcast-Mastering (master_me) und ausdrucksstarker TTS, eigener Code. Klingt es zu hektisch, zuerst `SPEED` zurück Richtung 0,88. Test: `tests/stimme_energie_test.py`.

## Stufe C: Themen-Skripte für Natur und Technik (seit 19.12.2026, am 22.12. gestrichen)

`pixelschnitt/0004` bis `0010` (Wasser im Baum, Herbstlaub, Bestäubung, Lichtwendung, Motorkühlung, Katalysator, Turbolader) nutzen die Kulissen `pflanze` und `motor` mit eigenen Teilen. Kein neuer Code nötig.
Weitere Themen nur als Skript. Vor dem Start der Kanäle (Stufe D, nach 28.12.) Quellen noch einmal mit Web-Suche gegenprüfen. Prüfen: `python3 -m pixel.film check|blatt`.

## Stimmen-Reihe im Baukasten (seit 19.12.2026, Julius' Wunsch)

`stimmen.py` führt jede ElevenLabs-Stimme mit Namen, Kanal, Rolle und Stimmen-ID (Marius, Alma Geschichten, Leo, Alan, George, Liam als Gegenstimme). `ablauf.stimmen_lane` zeigt sie als Bahn „Stimmen“ im Baukasten (nur Anzeige, Status je nach ElevenLabs-Schlüssel). Julius: eine Woche messen, dann die besten behalten. Neue Stimme: Zeile in `stimmen.VOICES`. Test: `tests/ablauf_test.py`.

## Neue Pixel-Kanäle im Baukasten (seit 19.12.2026, am 22.12. gestrichen, siehe „Videos vom PC“ ganz oben)

`ablauf.PLAN_CHANNELS` führt die vier noch nicht angelegten Kanäle (Natur-Pixel, Nature Pixel, Wie wird das gebaut?, How Is It Built?) mit Stimme und Thema.
Sie erscheinen grau als Bahn „Neue Kanäle“ (`plan_lane`) und als Zeilen auf der Startseite (`kanaele[].geplant`, zählen nicht in „x Kanäle“). Plan: `/mnt/project-files/auto-youtube/sechs-kanaele/plan-19-12.md`.
**Sobald Julius einen Kanal verbindet:** eigene `*_lane` plus Zeile in `CHANNELS` schreiben und den Eintrag aus `PLAN_CHANNELS` löschen. Test: `tests/ablauf_test.py`.

## Plan-Kanäle verbinden (seit 19.12.2026, Julius: „ich kann die Kanäle nicht verbinden“)

Die vier geplanten Kanäle (`ablauf.PLAN_CHANNELS`) haben einen eigenen Verbinden-Weg: „Kanal hinzufügen“ im Baukasten → „Verbinden“ → Code bei Google eingeben (Gerätecode wie bei Pixel Body, Hauptkanal muss verbunden sein).
`server.connect_xk_channel`, `POST /api/xk/connect` und `/api/xk/disconnect` (Body `{id}`), Status `connect_xk[id]`, Daten in `config["xk"][id]` (`store.xk_set`, `store.xk_state`), Kanaldaten in `xkchannel_<id>.json`.
Verbunden zeigt die Bahn grün mit Kanalname und Zahlen. **Hochladen auf diese Kanäle ist noch nicht gebaut** (kommt mit Stufe D, nach 28.12.). Test: `tests/ablauf_test.py`.

## Stecker für Stimmen und neue Kanäle (seit 19.12.2026, Julius: „wie beim KI-Team auch mit solchen Steckern“)

Im Baukasten hat jeder YouTube-Kanal zwei Stecker: blau = KI-Team (`ki_ziele`, `ki.PLUGGABLE` kennt jetzt auch natur, nature, gebaut, built), grün = Stimmen-Reihe (`stimmen_ziele`, `POST /api/stimmen/settings`, `server.stimmen_targets`, nur Anzeige und Merker).
Das Kabel der Stimmen läuft im Rand rechts zum „Stimmen“-Modul (`zbDraw`, `L[4] === "stimmen"`). Test: `tests/ablauf_test.py`.

## Stimmen je Kanal und Lernen (seit 19.12.2026, Julius: „weise die Stimmen jedem Kanal zu, dann trage ich nur den Schlüssel ein“)

Mit `eleven_key` in der Config spricht die Stimme aus `stimmen.TEST` (Kanal haupt oder en, Rolle Erklärung oder Geschichten nach `niche == "Erzählung"`), eine feste `eleven_voice` ist nicht mehr nötig.
Haupt: Erklärung Marius gegen Leo, Geschichten Alma gegen Marius. EN: Erklärung Alan, Liam, George; Geschichten George, Alan, Liam. Erst jede Stimme einmal, dann Thompson nach Aufrufen (`stimmen.choose`, Merkmal „Stimme (ElevenLabs)“, `look["stimme_el"]`).
Der grüne Stecker im Baukasten gilt jetzt wirklich: abgesteckter Kanal (`stimmen_ziele`) nutzt wieder die alte Stimme. Lange Videos, Wissen und Pixel (ohne Stimme) bleiben unverändert. Englisch spricht mit `language="en"`.
Neue Stimme oder anderer Kanal: Zeile in `stimmen.VOICES` und Eintrag in `TEST`. Ca. 26.12. unter „Was am besten funktioniert“ ansehen, die schwächsten Stimmen streichen. Test: `tests/stimmen_test.py`.

## Kanal „Durchblick“ im Baukasten (seit 20.12.2026, Julius' Wunsch)

Julius 20.12.: Nach dem Blender-Testvideo „Wie viel Wasser steckt in dir?“ (Glas-Figur, Wasser, Marius-Stimme) soll ein eigener Kanal mit 3 solchen Videos am Tag entstehen, schneller geschnitten (Bildwechsel alle 1,5 bis 2 s, 20 bis 25 s lang).
Name **Durchblick**, Banner, Profilbild und Kanaltext liegen in `/mnt/project-files/auto-youtube/durchblick/`. Im Baukasten hat er eine eigene Bahn (`ablauf.durchblick_lane`, Eintrag in `CHANNELS`, nur Anzeige: Haiku-Agent, Blender, Stimme Marius, Upload, Kanal), KI- und Stimmen-Stecker via `ki.PLUGGABLE`;
verbunden wird er wie die vier Pixel-Kanäle über `PLAN_CHANNELS`/`xk` (`LANE_KANAELE` blendet ihn in „Neue Kanäle“ aus). Videos baut eine Claude-Sitzung auf Julius' Windows-PC mit Blender 5.3 (nicht in diesem Repo), **Hochladen ist noch nicht gebaut**. Der Haiku-Agent-Block ist nur eine Anzeige ohne Livestatus (die App sieht den PC nicht). Test: `tests/ablauf_test.py`.

## Durchblick: Videos vom PC, Freigabe, Upload (seit 21.12.2026, Julius' Wunsch)

Julius 21.12.: Fertige Blender-Videos kommen vom PC in die Zentrale, er gibt sie frei, erst dann lädt die App sie zu den Sendezeiten (Standard 10 und 16 Uhr, `durchblick_slots`) auf den Kanal Durchblick hoch. Ohne Freigabe kein Upload.
- `durchblick_inbox.py`: Annahme `POST /api/durchblick/inbox` (ohne Passwort, nur mit `Authorization: Bearer <Schlüssel>`, multipart `daten` = JSON und `video` = mp4, bis 100 MB; 201 neu, 409 schon da, 401 Schlüssel falsch). Neue Videos stehen als „wartet auf Freigabe“ in `data/durchblick/inbox/`.
- Schlüssel `durchblick_key` nur in der Konfiguration (`ensure_key`), sichtbar nur für angemeldete Zentrale-Nutzer (Reiter Durchblick, Karte „Schlüssel für den PC“). Nie ins Repo, in Logs oder in den Chat schreiben.
- Reiter Kanäle > Durchblick (`#durchblick`): Vorschau, Freigeben, Ablehnen, Verlauf (`/api/durchblick/liste`, `/durchblick/video/<name>.mp4`). `server.durchblick_worker` lädt jede Minute fällige Videos über die YouTube-Verbindung `xk.durchblick` hoch (`yt.upload`, kein Abspann, Link-Filter wie überall). Videos „für Kinder“ lädt die App nie selbst hoch.
- Tests: `tests/durchblick_inbox_test.py`, `tests/durchblick_server_test.py`.

## Schutz, Sicherungskopie und „schauen weiter“ (seit 24.12.2026, Julius fand die Ideen aus der zweiten Meinung gut)

- **Zugänge:** `store.GEHEIM` (config.json, social.json, buffer.json) schreibt `store.write` immer nur für die App lesbar. Neue Datei mit Zugängen dort eintragen.
- **Adresse:** Ohne PASSWORD nimmt die Zentrale nur Anfragen an ihre eigene Adresse an (`Handler.adresse_ok`: IP, Namen aus dem Heimnetz, die gemerkte `base_url`, `ERLAUBTE_HOSTS`). Schützt vor fremden Webseiten, die ihren Namen ins Heimnetz umbiegen.
- **Sicherung** (`sicherung.py`): jede Nacht ab 3 Uhr `<DATA>/sicherung/sicherung-JJJJ-MM-TT.zip` (alle .json, 7 Tage). `pc/sichern.py` holt einmal am Tag eine Fassung **ohne Zugänge** auf den PC (`/api/pc/sicherung`, 14 Tage).
  Neue Config-Felder mit Zugängen brauchen token, key, secret, topic oder passw im Namen, sonst kämen sie in die PC-Fassung. Karte „Sicherungskopie“ unter Kanäle.
- **„Schauen weiter“** (`weiter_pct` = engagedViews / views, `yt.analytics_summary`): nur Shorts, im Reiter Zuschauer, an jedem Video und je Gruppe unter „Was am besten funktioniert“. Es ist nicht genau „Angesehen oder weggewischt“ aus YouTube Studio.
  Bei neuen Skripten zuerst auf diese Zahl schauen (sie misst den Anfang), dann auf die Aufrufe. Das Lernsystem rechnet weiter mit Aufrufen und Ø angesehen.
- **Neue Nischen** (Julius 24.12.): Läuft eine Nische bei anderen richtig gut, Julius Bescheid sagen oder Testvideos bauen. Jede neue Nische bekommt einen eigenen Kanal, höchstens eine neue gleichzeitig, Entscheidung nach 20 bis 30 Videos.
- Test: `tests/schutz_test.py`.
