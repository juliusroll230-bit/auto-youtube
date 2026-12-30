# 60 Sekunden Wissen in 3D: so ist ein Skript gebaut

**Zuerst `pc/agenten/anfang-regeln.md` lesen.**

Test seit 26.12.2026 auf dem Hauptkanal, zwei Wochen, seit 28.12. ein Video am Tag (die anderen zwei Plätze hat der Held mit Superkraft, `pc/aura/`). Deutsch, 18 bis 30 Sekunden, Julius gibt jedes Video frei. Drei Formate, bunt gemischt:

| Format | `bauart` | Anleitung | Beispiel |
|---|---|---|---|
| Größenvergleich (etwa die Hälfte) | `vergleich` | `nische.md` | `hauptkanal-0004` |
| Technik-Warum | `durchblick`, mit Maschine von innen `technik` | `durchblick.md`, `technik.md` | `hauptkanal-0001` |
| Erdkunde | `durchblick` | `durchblick.md` | `hauptkanal-0002` |

**Immer dazu:** `datei` = `hauptkanal-NNNN-name`, `bauart`, `"sprache": "de"`, `titel` und `titel_b`, `anfang_b`, `kategorie` „27“, `quellen` (mindestens 2 Adressen).

- Alle Regeln der jeweiligen Anleitung gelten, nur auf Deutsch. Größen mit Komma („5,50 m“, „1,39 Mio. km“).
- **Eigene Themen**, nie ein Video von Size Ladder oder Durchblick übersetzen. Gern etwas, das man in Deutschland kennt (Kölner Dom, Zugspitze). Vorher die Titel in allen drei `skripte/`-Ordnern ansehen.
- Der erste Satz ist eine Behauptung, die komisch klingt und stimmt („Pluto ist kleiner als unser Mond“). Das letzte Ding ist die Überraschung.
- Jede Zahl mit zwei Quellen, bei Streit die vorsichtigere und „etwa“. Keine Links in der Beschreibung, auch keine Quellennamen mit Punkt wie „Web.de“.
- Prüfen: `python3 pc/pruefen.py pc/hauptkanal/skripte/hauptkanal-NNNN-….json`
