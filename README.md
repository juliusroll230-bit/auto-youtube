# Shorts-Zentrale

Erstellt und postet automatisch deutsche YouTube Shorts, schneidet aus langen Videos Clips mit Untertiteln (Kampagnen) und zeigt alles auf einer Website: eine Kommandozentrale mit den KI-Agenten, Kennzahlen mit Diagrammen, wann Zuschauer abschalten, gepostete Videos, Sendeplan und die Kanal-Verbindung. Läuft als ein Docker-Container, zum Beispiel auf einem ZimaOS-Server.

## Installation auf ZimaOS

1. ZimaOS öffnen → **App Store** → oben rechts **+** → **Benutzerdefinierte App installieren** → **Importieren**.
2. Den Inhalt von [`docker-compose.yml`](docker-compose.yml) einfügen und installieren.
3. Die App öffnen: `http://<IP-deines-Servers>:8090`
4. Im Reiter **Kanal** Client-ID und Clientschlüssel eintragen (Anleitung steht dort) und auf **Mit YouTube verbinden** tippen.

Die Daten liegen auf dem Server unter `/DATA/AppData/shorts-zentrale`.

## So funktioniert es

- **Hintergründe:** Jedes Thema hat einen eigenen bewegten Hintergrund, der sich bei jedem Satz ändert (Psychologie: Nervenzellen, Geschichte: Bauwerke im Abendlicht, Geld: Börsenkurs und Münzen, Geografie: drehende Erde mit Markierung, Business: Autofahrt mit wechselnder Tageszeit). Siehe `themes.py` und `car_scene.py`.
- **Kanal-Design:** Banner, Kanalbeschreibung und Stichwörter setzt die App automatisch (`branding.py`). Das Profilbild erlaubt YouTube nur von Hand.
- **Echte Videoclips:** Mit einem kostenlosen Pixabay- oder Pexels-Schlüssel (Reiter Kanal) läuft hinter den Untertiteln ein passender Hochkant-Clip statt der Animation (stock.py). Suchbegriff je Satz: Feld "clip" im Skript (englisch), sonst die *Sternchen*-Wörter. Der Lernmodus vergleicht Clips mit Animation.
- **Zeitplan:** Zu jeder Sendezeit (Standard Mo bis Fr 12, 15, 16, 17 und 18 Uhr, Sa und So 11, 13, 15, 17 und 18 Uhr, nach der Zuschauer-Aktivität in YouTube Studio; bis zu 10 pro Tag sind einstellbar) wird das nächste Skript aus der Warteschlange zum Video (KI-Stimme, Untertitel, Animation) und hochgeladen. Die Zeiten lassen sich im Reiter **Kanal** ändern.
- **Nachschub:** Alle 2 Stunden holt die App neue Skripte aus dem Ordner `seed/` dieses Repos (`SCRIPTS_REPO`).
- **Statistiken:** Aufrufe, Likes und Kommentare kommen alle 20 Minuten von YouTube. Daraus entsteht auch der Verlauf (`history.json`) für das Wachstums-Diagramm.
- **Zuschauer-Daten:** Optional holt die App alle 3 Stunden aus YouTube Analytics, wie viel von jedem Video angesehen wird und an welcher Stelle Zuschauer abschalten. Die Website zeigt das im Reiter **Zuschauer** als Kurve mit den Satzanfängen und als Verlust je Satz. Einrichten: siehe unten.
- **Ton und Bild:** Die Stimme läuft durch einen Kompressor und wird auf die YouTube-Lautheit (-14 LUFS) gebracht, Ton in 48 kHz. Das Video wird in hoher Qualität kodiert (H.264 High, CRF 18).
- **Kopfzeile:** Bei manchen Videos steht der Titel vom ersten Bild an oben als Kopfzeile. Ob das mehr Aufrufe bringt, testet der Lernmodus selbst.
- **Lernmodus:** Am Anfang wechseln sich die Themen ab. Sobald jedes Thema 2 Videos mit Aufrufen hat, kommen 3 von 4 Videos aus dem Thema mit den meisten Aufrufen (hochgerechnet auf die ersten 3 Tage), jedes 4. testet ein anderes. Mit Zuschauer-Daten zählen Themen mehr, bei denen die Leute länger dranbleiben. Genauso wählt die App Untertitel-Stil, Übergang und Kopfzeile. Details in `learn.py`, die Übersicht steht im Reiter **Zuschauer**.
- **Zentrale (Startseite):** Die Website zeigt jede Aufgabe der App als eigenen KI-Agenten im isometrischen "Brain Room": Das Gehirn (Lernmodus), Writers' Room (Skripte holen), Sprecher, Video-Studio, Video-Clipper (Kampagnen), Publisher (Upload), Analyst (Statistiken), Research (Zuschauer-Daten) und Designer (Kanal-Design). Wer arbeitet, tippt am Schreibtisch, zeigt in einer Sprechblase seine Aufgabe und schickt Datenströme zum Gehirn (live alle 2,5 Sekunden über `/api/live`). Antippen öffnet ein Bedienfeld mit Status, Kennzahlen, Schaltern und Reglern (z. B. Sprechtempo, wie oft der Analyst abfragt, Kopfzeile immer/nie/selbst lernen) und dem Knopf zum sofortigen Starten. Sprecher und Studio zeigen dort eine Hörprobe bzw. ein Vorschaubild. Die Einstellungen liegen in `config.json` unter `agents`, siehe `agents.py`.
- **Freigabe-Station:** Clips aus Kampagnen warten hier auf "Freigeben" oder "Ablehnen" (abschaltbar beim Video-Clipper). Bei KI-Skripten geht normalerweise jedes Video automatisch online. Mit "Ablehnen" nimmt man ein Video aus dem Plan (es landet in `rejected/` und lässt sich wiederherstellen). Mit eingeschalteter Freigabe-Pflicht postet der Publisher nur Videos, die vorher freigegeben wurden.
- **Live-Feed:** Zeigt, welcher Agent gerade arbeitet, und die letzten Ereignisse.
- **Updates:** Jede Code-Änderung baut über GitHub Actions ein neues Image `ghcr.io/<besitzer>/auto-youtube:latest`. Automatisch übernehmen: zusätzlich [`updater/docker-compose.yml`](updater/docker-compose.yml) in ZimaOS importieren. Der Updater prüft beim Start und jede Nacht um 4 Uhr und tauscht nur den Container `shorts-zentrale` aus (außerhalb der Sendezeiten).

## Kampagnen und Clips

Im Reiter **Kampagnen** einfach einen Link einfügen (Google Drive oder Dropbox mit Freigabe „Jeder mit dem Link“, oder ein direkter Link zu einer Videodatei) und „Verknüpfen“ drücken. Alternativ ein Video hochladen (oder in den Ordner `/DATA/AppData/shorts-zentrale/inbox` legen, oder per Webhook schicken). Der Video-Clipper

1. schreibt mit, was gesagt wird (Whisper "base" auf der CPU, Modell liegt im Docker-Image),
2. sucht die stärksten Stellen (Frage oder Zahl am Anfang, ganze Sätze, Länge einstellbar, Stichwörter zählen extra),
3. schneidet sie auf 9:16 mit Untertiteln Wort für Wort und dem ersten Satz als Hook-Text oben.

Fertige Clips warten in der Freigabe-Station. Der Publisher setzt freigegebene Clips statt eines KI-Shorts auf Sendeplätze ("Clips pro Tag", gleichmäßig über den Tag verteilt, abwechselnd aus den Kampagnen). TikTok und Instagram erlauben automatisches Posten nur geprüften Firmen-Apps, darum gibt es dort einen **Download**-Knopf.

Nur eigene Videos oder Videos mit Erlaubnis verwenden: Beim Hochladen und bei Ordner-Videos muss man das bestätigen. Links von YouTube, TikTok oder Instagram nimmt der Webhook nicht an.

**Webhook:** `POST http://<server>:8090/webhook/video?name=<Name>&rights=1` mit dem Header `X-Webhook-Token: <Schlüssel>` und der Videodatei als Inhalt, oder als JSON `{"url": "https://…/video.mp4", "name": "…", "rights": true}`. Ohne `rights` muss man die Rechte auf der Website bestätigen. Der Schlüssel und ein fertiges curl-Beispiel stehen im Reiter **Kampagnen**.

## Aufbau der Zentrale (seit 26.11.2026)

Die Seitenleiste hat 5 Gruppen statt 11 Reitern untereinander:

| Gruppe | Reiter |
|---|---|
| Start | Zentrale (Unterreiter Heute, Agenten, Geld & Clips) |
| Kanäle | Hauptkanal (Sendeplan, Videos), Clipi, Quiet Corner, Insta & TikTok |
| Geld | Kampagnen (Kampagnen, Freigabe, Einreichen, Statistik), Einreichen, Geld |
| Auswertung | Übersicht (Wachstum, Ziel & Plan), Zuschauer (Was am besten funktioniert, Nischen-Kompass, Vorbilder, Hook-Prüfung, Mehr Videos am Stück, Wo sie abschalten) |
| Einstellungen | Kanäle verbinden (Deine Kanäle, Insta & TikTok, Verbindung, Erweitert) |

- Jeder Reiter beginnt mit 3 bis 4 großen Kennzahlen, darunter ein Segment-Schalter für die Unterreiter.
- Die Adresse merkt sich Reiter und Unterreiter, z. B. `#zuschauer/vorbilder`. Alte Links wie `#kampagnen`, `#ruhe`, `#plan` oder `#videos` gehen weiter.
- Am Handy wird die Seitenleiste zur Leiste unten mit den 5 Gruppen. Oben stehen die Reiter der Gruppe zum Wischen.
- Es wird nur der sichtbare Reiter gezeichnet (Diagramme, Agenten-Dorf, Video-Galerie). Das hält die Seite schnell.
- Neue Karten: im HTML in den passenden `<section class="view">` legen und in `PAGES` (web/index.html) einem Unterreiter zuordnen (`"#id"`, `".klasse"` oder `"@Überschrift"`). Karten ohne Zuordnung sind in jedem Unterreiter zu sehen.

## Wenige Knöpfe (seit 26.11.2026)

Jede Karte erklärt sich in einem Satz und zeigt nur die Knöpfe, die man oft braucht. Die ganze Liste steht in [docs/ui-knoepfe.md](docs/ui-knoepfe.md). Sichtbare Knöpfe: vorher 268, jetzt 121.

- **Oft (A):** bleibt sichtbar, höchstens 1 bis 2 Hauptknöpfe je Karte (Einreichen, Freigeben/Ablehnen, Verknüpfen).
- **Selten (B):** liegt im „⋯“-Menü an der Karte oder oben rechts im Reiter, oder im Bereich „Einstellungen“ unten in der Karte.
- **Macht die App selbst (C):** wird nur angezeigt („Läuft automatisch · …“). Ändern kann man es unter **Kanäle verbinden > Erweitert** (Sendezeiten, Agenten-Einstellungen, Quiet Corner Länge und Uhrzeit, Mehr Einstellungen, Von Hand anstoßen).
- Jede Karte hat oben „Was macht das?“ und einen Status in einem Wort mit Farbpunkt (Läuft, Wartet, Fehler, Zu tun …) plus höchstens 2 Kennzahlen. Jeder Reiter beginnt mit „Hier siehst du …“.
- Ein Agent zeigt beim Antippen zuerst „Was macht er“, „Was macht er gerade“ und „Was hat er heute geschafft“. Schalter und Regler kommen erst nach „Mehr anzeigen“.
- Fachbegriffe (Thompson, 1,3× Schnitt, LUFS, Webhook, Token …) sind gepunktet unterstrichen. Antippen zeigt eine kurze Erklärung.
- Code: alles in `web/index.html`, Abschnitt „Einfach-Ebene“ (`UI_CARDS`, `UI_HEAD`, `INTRO`, `TERMS`, `uiBuild`, `uiRender`). Test: `tests/ui_test.py`.

## Späte Plätze an Clipi (seit 26.11.2026)

Uploads ab ungefähr dem 11. am Tag bekommen auf dem Hauptkanal kaum Aufrufe. Darum gibt der Publisher die späten Sendeplätze an Clipi ab.

- **Einstellung:** Agent Publisher > Mehr anzeigen > „Plätze an Clipi abgeben ab Nr.“. Standard ist 11, also bei stündlich 8 bis 22 Uhr die Plätze von 18 bis 22 Uhr. 0 schaltet es aus.
- **Was passiert:** Auf diesen Plätzen lädt Clipi statt eines KI-Shorts einen freigegebenen Content-Rewards-Clip hoch.
  - Der wertvollste kommt zuerst: Wert = YouTube-Rate × Restbudget.
  - Danach steht der Clip unter **Kampagnen > Einreichen**. Absenden machst du selbst.
- **Übersprungen werden:**
  - Kampagnen, die nicht „läuft“ sind.
  - Kampagnen ohne YouTube-Rate.
  - Kampagnen mit weniger als 10 % Budget übrig.
  - Kampagnen ohne eingetragene Vorgaben.
  - Clips, die kürzer als die Mindestlänge sind, denen der Pflicht-Text fehlt oder die ein verbotenes Wort enthalten.
- **Ohne passenden Clip oder ohne Clip-Kanal** bleibt der Platz beim Hauptkanal.
- **Karte „Späte Plätze für Kampagnen-Clips“** unter Hauptkanal > Sendeplan:
  - Sie zeigt die heute abgegebenen Plätze, den nächsten Clip und warum etwas übersprungen wurde.
  - Nach 14 Tagen vergleicht sie: Ø Aufrufe und geschätztes Geld der Clips gegen die gleichen Plätze auf dem Hauptkanal in den 14 Tagen davor.
- **Wichtig:** Content Rewards will den Link kurz nach dem Posten. Die Plätze liegen darum abends, und die Einreich-Station markiert offene Clips nach 2 Stunden orange.
- **Code:** `abgabe.py`, `server.post_abgabe`, Test: `tests/abgabe_test.py`.

## Nachrichten aufs Handy (ntfy.sh, seit 26.11.2026)

Die Zentrale schickt kostenlos Push-Nachrichten über [ntfy.sh](https://ntfy.sh). Dafür braucht es kein Konto und keine Kosten.

- **Einrichten:** unter Kanäle verbinden > Deine Kanäle > „Nachrichten aufs Handy“.
  1. App **ntfy** installieren.
  2. In der App auf „+“ tippen und das Thema eintragen, oder den QR-Code mit der Handy-Kamera scannen.
  3. „Test senden“ drücken.
- **Thema:** ein langer Zufallsname, der beim ersten Start entsteht (`ntfy_topic`). Wer das Thema kennt, kann mitlesen. Darum stehen in den Nachrichten nur Zahlen, nie Zugangsdaten. „Neues Thema erzeugen“ macht ein neues.
- **Tagesbericht** um 19 Uhr (einstellbar): Uploads, Abos, offene Clips zum Einreichen, geschätztes Kampagnen-Geld. Ein Tipp auf die Nachricht öffnet Kampagnen.
- **Sofort-Meldungen**, höchstens 1 pro Stunde (mehrere werden gesammelt):
  - Upload fehlgeschlagen.
  - Clip seit über 2 Stunden nicht eingereicht.
  - Kampagnen-Budget über 80 % verbraucht oder Kampagne beendet.
  - Gewinner: ein Short der letzten 7 Tage mit mindestens doppelt so vielen Aufrufen wie üblich und mindestens 1.500.
- **Wochenbericht** sonntags um 18 Uhr: Weg zum Partnerprogramm.
  - Bis 31.01.2027 gilt: 1.000 Abos und 4.000 Stunden in 12 Monaten oder 10 Mio. Shorts-Aufrufe in 90 Tagen.
  - Ab 01.02.2027 gilt für neue Kanäle: 8.000 Stunden oder 20 Mio. Shorts-Aufrufe.
  - Die Stunden kommen aus YouTube Analytics, wenn die Zuschauer-Daten verbunden sind.
- **„Nachrichten aus“** schaltet alles ab. Ohne Thema wird nie etwas gesendet.
- **Code:** `push.py`, `server.push_worker`. Test: `tests/push_test.py` (mit vorgetäuschtem HTTP).

## Sonntags-Zusammenschnitt (seit 26.11.2026)

Sonntags um 17 Uhr lädt die Zentrale statt des normalen langen Videos einen Zusammenschnitt deiner besten Shorts der Woche hoch.
Die Karte steht unter Hauptkanal > Sendeplan.

- **Auswahl:** fair nach „Was am besten funktioniert“ (jeder Short gegen die Shorts der Nachbartage). Nur eigene KI-Shorts vom Hauptkanal,
  keine Kampagnen-Clips, keine Clipi-Uploads, keine Firmen-Folgen.
- **Länge:** mindestens die 8 besten, aufgefüllt bis ca. 8 Minuten (höchstens 10). 8 Shorts allein wären nur ca. 3 bis 4 Minuten;
  ab 8 Minuten darf YouTube später Werbung in der Mitte zeigen.
- **Bild:** Querformat. Jeder Short läuft in der Mitte, dahinter dieselbe Szene groß und weich gezeichnet (keine schwarzen Balken).
  Intro mit der Stimme „klar“, vor jedem Short eine Karte „Platz N“, Platz 1 zum Schluss, am Ende eine Frage für die Kommentare.
- **Kapitel** in der Beschreibung, eigenes Thumbnail, Lern-Merkmal „Zusammenschnitt (lange Videos)“.
- Dafür bleiben die Shorts 8 Tage in `data/woche/` liegen (nur die besten ca. 30, ca. 0,3 bis 0,5 GB).
- Klappt etwas nicht (zu wenig Shorts, Fehler), kommt um 19 Uhr wie immer das normale lange Video.

## Englischer Kanal (seit 26.11.2026)

Ein eigener YouTube-Kanal bekommt englische Fassungen der deutschen Shorts, die schon gut liefen. Reiter Kanäle > Englisch (EN).

- **Verbinden:** englischen Kanal auf YouTube anlegen (gleiches Google-Konto, „Kanal erstellen“), dann im Reiter auf „Englischen Kanal verbinden“.
  Ohne verbundenen Kanal passiert nichts.
- **Vorlagen:** deutsche Shorts mit mindestens 1.500 Aufrufen oder unter den besten 10 %. Keine erzählten Ich-Geschichten
  (zu deutsch), keine Kampagnen-Clips, keine Firmen-Folgen. Die Liste steht im Reiter unter „Gute Vorlagen“ und in `docs/nische.json` (`en_quellen`).
- **Skripte:** die tägliche Skript-Aufgabe schreibt höchstens 2 am Tag nach `seed-en/` (Regeln in CLAUDE.md). Sie kommen mit dem nächtlichen Update auf den Server.
- **Video:** englische Piper-Stimme (wie die Einschlaf-Geschichten), englische Untertitel, kein Abo-Satz.
- **Sendezeiten:** 2 am Tag, 21 Uhr (20 Uhr London, 15 Uhr New York) und 1 Uhr (19 Uhr New York, 16 Uhr Los Angeles).
- **Lernmodus:** eigener, nur aus den EN-Uploads (Soundeffekte, Musik, Übergang, Dranbleiben). EN-Uploads zählen nicht zum Hauptkanal.
- **Beschreibung:** sagt immer, dass die Stimme synthetisch ist.
- Fehlt die englische Stimme auf dem Server, rendert die Zentrale nichts Englisches und zeigt einen Hinweis.

## Die ganze Geschichte (seit 27.11.2026)

Ein neues Format für lange Videos: eine große Geschichte komplett und mit Kapiteln erzählt. Nur Stoffe ohne Urheberrecht
(Mythologie, echte Geschichte, Märchen und Sagen, echte Rätsel). Alles selbst gezeichnet und vertont, keine fremden Clips, Bilder oder Musik.

**Hauptkanal: „Die GANZE Geschichte von … in X Minuten“** (Deutsch, spannend)

- **Wann:** samstags statt des normalen langen Videos. Rendern ab 6 Uhr (dauert Stunden), Upload um 19 Uhr.
  Gibt es kein Skript oder klappt etwas nicht, kommt das normale lange Video.
- **Video:** 15 bis 40 Minuten, Strichmännchen oder Blockwelt, Stimme „klar“, Kapitel mit Zeitmarken in der Beschreibung,
  Thumbnail mit dem Thema riesig und der Minutenzahl. Sagen sind als Sagen gekennzeichnet, Quellen stehen in der Beschreibung.
- **5 Shorts daraus:** die App sucht die 5 stärksten Kapitel-Momente (Hook-Prüfung wie bei normalen Shorts, 18 bis 42 s)
  und schneidet sie im Hochformat aus. Sie laufen ab dem Tag danach, höchstens 1 am Tag ab 12 Uhr, auf einem normalen Sendeplatz.
  Im Bild steht „Ganze Geschichte auf dem Kanal“, in der Beschreibung der Link zum langen Video.
  YouTube erlaubt das „verknüpfte Video“ bei Shorts nicht per API, darum nur der Link (verknüpfen geht in YouTube Studio von Hand).
- **Lernen:** Merkmal „Ganze Geschichte (lange Videos)“ gegen normale lange Videos (Aufrufe und Wiedergabezeit), Karte im Sendeplan.
- Skripte: `seed-long/` (1 pro Woche über die tägliche Skript-Aufgabe). Das erste: „Die GANZE Geschichte der griechischen Götter“.

**Quiet Corner: „Sleep History“** (Englisch, ruhig)

- „The Entire Story of … to Fall Asleep To“, 1 bis 3 Stunden, die ruhige englische Stimme der Einschlaf-Geschichten, langsam,
  ohne Spannungsspitzen und ohne brutale Details.
- **Bild:** eine ruhige Szene aus Quiet Corner, dazu blendet zu jedem Kapitel langsam eine selbst gezeichnete Kapitel-Karte ein
  (Kapitelname und ein einfaches Bild). Kapitel mit Zeitmarken in der Beschreibung.
- **Wie oft:** am Anfang ca. alle 3 Tage statt einer Einschlaf-Geschichte. Der Lernmodus vergleicht „Sleep History“ mit
  Geschichte und reiner Szene (Aufrufe pro Tag). Nach 4 Videos je Seite: klar vorn (80 % sicher) alle 2 Tage, klar hinten nur noch 1 pro Woche.
- Skripte: `sleep-history/` (2 pro Woche über die tägliche Skript-Aufgabe). Das erste: „The Entire Story of Ancient Rome“.
- Ausschalten: `relax_history` in der Config auf `false`.

## Kampagnen-Vorschläge (seit 26.11.2026)

Unter Kampagnen > Kampagnen zeigt die Karte „Vorschläge für neue Kampagnen“, welche Content-Rewards-Kampagnen zu dir passen.

- Alle 6 Stunden liest die Zentrale die **öffentliche** Übersicht der Clipping-Kampagnen (ohne Anmeldung) und höchstens 8 Kampagnenseiten, mit Pause dazwischen.
- Vorher prüft sie `robots.txt`. Verbietet die Seite das Lesen, holt sie nichts.
- Ein Vorschlag muss passen:
  - Shorts erlaubt, mindestens 1 $ pro 1.000 Aufrufe auf YouTube.
  - Weniger als 50 % vom Budget verbraucht, Kampagne nimmt Clips an.
  - Material wird gestellt.
  - Kein Pflicht-Anteil an US-Publikum.
- Deutsche Kampagnen und unsere Nischen (Gaming, Wissen, Mystery, Geschichten) stehen oben.
- **„Verknüpfen“** legt die Kampagne nur in der Zentrale an. **Beitreten machst du selbst** auf Content Rewards. Die Zentrale tritt nie bei und reicht nie ein.
- Zahlt eine neue Kampagne mindestens 2 $ pro 1.000 Aufrufe, kommt eine Push-Nachricht (einmal je Kampagne).

## Einreich-Station (Content Rewards)

Postet der Publisher einen Clip einer Whop-Kampagne (Clip mit `program`), steht er unter **Kampagnen > Einreichen** und im Live-Feed kommt „Clip bereit zum Einreichen“. Eine Zahl an „Einreichen“, an der Gruppe Geld und am Video-Clipper zeigt, wie viele offen sind. Clips, die länger als 2 Stunden offen sind, werden orange.

- **Einreichen** kopiert den Shorts-Link, öffnet die Kampagnenseite in einem neuen Tab und merkt sich die Zeit (`eingereicht_at` in `einreichen.json`). Dort den Link einfügen und selbst absenden.
- **Rückgängig** macht ihn wieder offen, **Nicht einreichen** nimmt ihn aus der Liste.
- **Statistik** zeigt je Kampagne eingereicht, offen und geschätztes Geld (nur eingereichte Clips).
- Absichtlich **nicht** automatisch: Bei Content Rewards darf kein Bot teilnehmen und für Clipper gibt es keinen offiziellen Zugang zum Einreichen. Keine Browser-Automatisierung, keine inoffizielle API. Content Rewards ist ab 18 (Konto der Eltern).
- Code: `einreichen.py`, Endpunkte `POST /api/einreichen/submit`, `/undo`, `/skip` mit `{"id": <Kampagne>, "n": <Clip>}`. Test: `tests/einreichen_test.py`.

## Dateien

| Datei | Zweck |
|---|---|
| `server.py` | Website, Zeitplan, Uploads |
| `store.py` | Speichert Einstellungen, Warteschlange und Statistiken in `/data` |
| `agents.py` | Die Agenten der Zentrale: Einstellungen, Status und Kennzahlen |
| `learn.py` | Lernmodus: wählt Thema und Look nach Erfolg |
| `einreichen.py` | Einreich-Station: gepostete Content-Rewards-Clips, eingereicht / offen / nicht einreichen |
| `clips.py` | Kampagnen: Mitschrift, beste Stellen finden, Clips schneiden, Clips für den Sendeplan |
| `yt.py` | YouTube: Anmeldung per Geräte-Code, Upload, Statistiken, Zuschauer-Daten (Analytics) |
| `make_short.py` | Baut aus einem Skript ein 1080x1920-Video |
| `car_scene.py` | Hintergrund "Sportwagen bei Nacht" für Skripte mit `"style": "car"` |
| `web/index.html` | Die Website |
| `docs/` | Startseite, Datenschutz und `oauth.html` (Weiterleitung für die Zuschauer-Daten) auf GitHub Pages |
| `seed/` | Skripte für die Warteschlange |

## Skript-Format

```json
{
  "slug": "eindeutiger-name",
  "niche": "Psychologie",
  "colors": ["#2b1055", "#7597de"],
  "accent": "#ffd166",
  "title": "Titel mit Emoji 🧠",
  "description": "Beschreibung mit #hashtags",
  "tags": ["psychologie", "shorts"],
  "segments": [{"emoji": "🧠", "text": "Ein Satz, der vorgelesen wird."}]
}
```

Im Text markieren Sternchen ein Schlüsselwort (`*Toyota*`), es wird im Untertitel farbig und größer gezeigt; vorgelesen wird es ohne Sternchen. Steht nach einer Zahl eine großgeschriebene Einheit („sechshundert Kilometer“), zeigt das Video einen Zähler, der bis zu dieser Zahl hochzählt.

Ein Segment kann eine Grafik bekommen: `"visual": {"type": "zeitstrahl" | "vergleich" | "liste" | "anteil" | "wort", ...}` (Beispiele oben in `visuals.py`). Jedes Video bekommt außerdem einen eigenen Untertitel-Stil und eigene Übergänge.

Für den Auto-Hintergrund statt `colors` und `emoji`: `"style": "car", "car_color": "#d0101c"`. Dateinamen sind fortlaufend nummeriert (`0016-slug.json`), die kleinste Nummer wird zuerst gepostet.

## Einstellungen (Umgebungsvariablen)

| Variable | Bedeutung |
|---|---|
| `PASSWORD` | schützt die Website (Benutzer `admin`) |
| `SCRIPTS_REPO` | Repo, aus dem neue Skripte kommen |
| `GITHUB_TOKEN` | nur nötig, wenn dieses Repo privat ist |
| `OAUTH_PAGE` | Weiterleitungsseite für die Zuschauer-Daten (Standard: `https://<besitzer>.github.io/<repo>/oauth.html`) |

## Zuschauer-Daten einrichten

Die Anmeldung per Geräte-Code erlaubt nur Upload-Rechte, nicht YouTube Analytics. Darum gibt es einen zweiten Google-Zugang vom Typ **Webanwendung**:

1. In Google Cloud die **YouTube Analytics API** aktivieren.
2. Unter Google Auth Platform → Clients einen Client vom Typ **Webanwendung** anlegen, Weiterleitungs-URI: `https://<besitzer>.github.io/<repo>/oauth.html`.
3. Client-ID und Clientschlüssel auf der Website im Reiter **Zuschauer** eintragen und **Verbinden** klicken.

Google schickt nach der Anmeldung zu `oauth.html`; die Seite leitet den Code an die Shorts-Zentrale im Heimnetz weiter (die Adresse des Servers steht im `state`, der Server prüft ihn mit einer Einmal-Nummer). Darum klappt das Verbinden nur im selben Netz wie der Server. YouTube liefert die Werte mit 1 bis 3 Tagen Verzögerung.

## Hinweise

- Google stellt Uploads aus neuen, nicht geprüften API-Projekten automatisch auf **privat**. Für automatisch öffentliche Videos muss das Projekt das kostenlose YouTube-API-Audit bestehen.
- Solange die Google-App im Status „Test“ ist, läuft die Verbindung alle 7 Tage ab. Die Website zeigt das an, dann im Reiter **Kanal** einfach neu verbinden. Zum Veröffentlichen der Google-App braucht es eine Startseite mit Datenschutzerklärung.
- Das kostenlose API-Kontingent reicht für bis zu 6 Uploads pro Tag.
- Die Website nur im Heimnetz nutzen oder mit `PASSWORD` schützen.
- Befehle von fremden Webseiten lehnt die Zentrale ab (`Handler.fremde_seite`, Test `tests/zugriff_test.py`).
- Lokal starten ohne Docker: `pip install -r requirements.txt`, Stimme nach `models/` laden (siehe `Dockerfile`), dann `python3 server.py`.
- Schriften: Inter und Noto Color Emoji (SIL Open Font License, siehe `fonts/`). Stimme: Piper "thorsten" (CC0).
