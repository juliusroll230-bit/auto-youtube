# 3D-Vergleiche: so ist ein Skript gebaut

**Zuerst `pc/agenten/anfang-regeln.md` lesen.**

Englisch, 7 bis 12 Dinge von klein nach groß, ca. 18 bis 35 Sekunden. Die Kamera fliegt immer weiter hinaus, alles steht im echten Größenverhältnis nebeneinander.

**Themen:** Höhen, Tiere aus Urzeit und heute, Schiffe, Flugzeuge, Raketen, Planeten, Monde, Sterne, Kleines (Sandkorn bis Wal), Rekorde. Je Video ein Thema, das man in 5 Wörtern sagen kann. Keine Waffen, keine Unglücke, keine Marken-Logos.

**Felder:** `datei` (nische-NNNN-name), `titel` (höchstens 60 Zeichen, 1 Emoji am Ende), `titel_b` (Pflicht: zweiter Titel zum selben Inhalt, aber anders gebaut, z. B. einmal „What happens if …“, einmal eine Aussage oder „How …“; die Zentrale nimmt den, der gerade besser läuft; beide müssen halten, was das Video zeigt), `anfang_b` (Pflicht: zweiter Anfang für dasselbe Video, `{"haken": "…", "satz": "…"}`; `satz` ersetzt nur `haken_satz`, höchstens 14 Wörter, **andere Art** als der erste: Frage, Zahl, spricht dich an (you) oder Aussage; die Bilder und der zweite Satz bleiben, beide Anfänge müssen dazu passen; `haken` 2 Wörter bis 34 Zeichen; die Zentrale baut den, bei dem die Leute länger dranbleiben), `haken` (Frage oder Behauptung, höchstens 34 Zeichen, steht im ersten Bild), `haken_satz` (den spricht die Stimme, 4 bis 8 Wörter), `beschreibung` (Englisch, eine Frage an die Zuschauer, Namen der Quellen ohne Links, „Shapes simplified. Animated by us in Blender, voice is synthetic.“), `tags` (8 bis 12), `quellen` (mindestens 2 Adressen, nur zum Prüfen), `farbwelt` (wiese, sand, nacht), `musik` (tension, light, warm), `kategorie` „27“, `dinge`.

**dinge:** `name` (höchstens 22 Zeichen), `meter` (Höhe in Metern, genau so hoch wird es gebaut), `groesse_text` (z. B. „93 m“, „22 km“), `satz` (höchstens 14 Wörter, gern ein Vergleich mit dem Ding davor, die Rechnung muss stimmen), `was` (Name aus DINGE in `pc/formen.py` oder „mensch“) oder `teile`.
- `teile`: 5 bis 60 Grundformen (kiste, kugel, zylinder, kegel, ring) mit `pos` [x, y, z], `groesse` [breit, tief, hoch], `farbe`, `dreh` in Grad, `leuchtet`. In echten Metern oder beliebigem Maß bauen, die Höhe wird von selbst auf `meter` gebracht. Vorn ist -y. Man soll das Ding an der Form sofort erkennen. Eine Schneekappe muss etwas höher enden als der Fels darunter, sonst sticht die Spitze durch.
- Zweites Ding ist meistens „You“ (`"was": "mensch"`, 1.7 m), damit man sich selbst im Bild hat.
- Sprünge: jedes Ding mindestens 1,3-mal so groß wie das davor, der letzte Sprung am größten. Das letzte Ding ist die Überraschung und steht auch im allerersten Bild.

**Zahlen:** jede Höhe mit zwei unabhängigen Quellen (WebSearch), bei Streit die vorsichtigere Zahl und „about“ im Satz. Ist die Größe eine Länge und keine Höhe (Schiff, Wal), das im `groesse_text` sagen („30 m long“) und das Ding hochkant nur zeigen, wenn es Sinn ergibt.

**Variante eines Gewinners:** Feld `variante_von` mit dem Namen des Videos, das über 10.000 Aufrufe hat (steht in `stand.json`). Regeln dazu in `CLAUDE.md`.
