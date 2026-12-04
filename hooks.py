"""Hook-Formeln für den ersten Satz: 3 Varianten je Skript schreiben, die beste nehmen.

Idee aus Julius' Paket „viral-hooks“ (Roman Knox, MIT, 03.12.2026): 100 Hook-Formeln in 10 Arten und der Ablauf
„3 Varianten, eine stoppt den Daumen, eine hält die Leute, die dritte frei, dann die beste nehmen“.
Übernommen ist nur das Wissen, auf Deutsch und auf unseren Kanal umgebaut. Weggelassen, weil wir sonst Erlebnisse
erfinden müssten oder es nicht zu einem Wissenskanal passt: „Beweis“ („Ich habe 100.000 Follower in 6 Monaten …“),
„Geständnis“ („Ich muss zugeben …“), „Die Industrie will nicht, dass du das weißt“ (Verschwörung, unbelegt),
„Letzte Woche passierte mir …“ und alles für LinkedIn.

Dazu kommt, was bei den 3D-Technik-Shorts von „Segment Zero“ läuft (Vorbild 04.12.2026): „Warum kann [starkes Ding]
[schwaches Ding] nicht …?“ und ein Einstieg mit einer Figur, die etwas Falsches sagt, das danach widerlegt wird.

    python3 hookcheck.py --formeln seed/X.json                      # 3 passende Formeln mit Beispiel
    python3 hookcheck.py --hooks seed/X.json "Variante 1" "…" "…"   # Varianten vergleichen (Viral-Note, Hook-Art)
    python3 hookcheck.py --hooks --nimm seed/X.json "…" "…" "…"     # die beste gleich als ersten Satz eintragen
"""
import hashlib

# rolle: "stopp" hält den Daumen an (Verneinung, Zahl, Frage), "halten" hält die Leute über 3 Sekunden (Handlung, POV, Figur).
# typen: Video-Typen (niche, klein), für die die Formel passt; leer = alle Shorts.
FORMELN = [
    {"id": "V1", "art": "Verneinung", "rolle": "stopp", "typen": {"fakten", "", "normal"},
     "vorlage": "Nicht [die übliche Erklärung].", "beispiel": "Nicht die Kälte macht dir Gänsehaut."},
    {"id": "V2", "art": "Verneinung", "rolle": "stopp", "typen": {"fakten", "", "normal"},
     "vorlage": "[Bekannte Annahme] stimmt nicht.", "beispiel": "Spinat macht nicht stark."},
    {"id": "V3", "art": "Mythos/Irrtum", "rolle": "stopp", "typen": {"fakten", "", "normal"},
     "vorlage": "Fast alle glauben [Annahme]. Falsch.", "beispiel": "Fast alle glauben, Blitze schlagen nie zweimal ein."},
    {"id": "Z1", "art": "Zahl/Rekord", "rolle": "stopp", "typen": {"fakten", "", "normal"},
     "vorlage": "[Zahl]: so [heiß/schnell/oft] ist [Ding].", "beispiel": "27.000 Grad: so heiß wird ein Blitz."},
    {"id": "Z2", "art": "Zahl/Rekord", "rolle": "stopp", "typen": {"fakten", "", "normal"},
     "vorlage": "[Uhrzeit]: der Moment, in dem dein Körper [X].", "beispiel": "4 Uhr nachts: Jetzt ist dein Körper am kältesten."},
    {"id": "Z3", "art": "Zahl/Rekord", "rolle": "stopp", "typen": {"fakten", "", "normal"},
     "vorlage": "[Zahl] [Dinge] [überraschende Handlung], jeden Tag.", "beispiel": "Zwanzigtausend Mal atmest du jeden Tag."},
    {"id": "F1", "art": "Frage an dich", "rolle": "stopp", "typen": {"", "normal"},
     "vorlage": "Was passiert, wenn du [Handlung] [Zeitraum]?", "beispiel": "Was passiert, wenn du eine Woche nicht sprichst?"},
    {"id": "F2", "art": "Frage an dich", "rolle": "stopp", "typen": {"", "normal", "technik"},
     "vorlage": "Warum [Alltagsding] [überraschende Eigenschaft]?", "beispiel": "Warum sind Flugzeugfenster rund?"},
    {"id": "F3", "art": "Frage an dich", "rolle": "stopp", "typen": {"", "normal", "technik"},
     "vorlage": "Warum kann [starkes Ding] [schwaches Ding] nicht [X]?", "beispiel": "Warum kann ein Kran sich nicht selbst umwerfen?"},
    {"id": "F4", "art": "Frage an dich", "rolle": "stopp", "typen": {"", "normal", "fakten"},
     "vorlage": "Was wäre, wenn [verrückte Annahme]?", "beispiel": "Was wäre, wenn der Mond verschwindet?"},
    {"id": "W1", "art": "Mitmachen/Wahl", "rolle": "stopp", "typen": {"", "normal", "fakten", "witz"},
     "vorlage": "Rate mal, [wie schwer/lang/alt] [Ding] ist.", "beispiel": "Rate mal, wie schwer eine Wolke ist."},
    {"id": "W2", "art": "Mitmachen/Wahl", "rolle": "halten", "typen": {"", "normal", "technik"},
     "vorlage": "Was würdest du tun, wenn [Lage]?", "beispiel": "Was würdest du tun, wenn dein Zug den Berg nicht hochkommt?"},
    {"id": "H1", "art": "POV", "rolle": "halten", "typen": {"", "normal", "technik", "witz"},
     "vorlage": "POV: Du bist [Rolle] und [Lage].", "beispiel": "POV: Du baust Flugzeuge, und die Fenster haben Ecken."},
    {"id": "H2", "art": "Mitten in der Handlung", "rolle": "halten", "typen": {"", "normal", "technik", "erzählung"},
     "vorlage": "[Figur] [tut etwas], und plötzlich [Problem].", "beispiel": "Der Zug bremst, und plötzlich drehen die Räder durch."},
    {"id": "H3", "art": "Figur spricht", "rolle": "halten", "typen": {"technik", "", "normal", "witz"},
     "vorlage": "Figur sagt den Irrtum (Segment mit \"sagt\"), danach widerlegt ihn der Erzähler.",
     "beispiel": "„Eckige Fenster sehen doch besser aus.“ (sagt: zweite)"},
    {"id": "H4", "art": "Regel/Countdown", "rolle": "halten", "typen": {"witz", "", "normal"},
     "vorlage": "In dieser Stadt [machen alle X].", "beispiel": "In dieser Stadt gähnt jeder, ohne Ausnahme."},
    {"id": "H5", "art": "Regel/Countdown", "rolle": "halten", "typen": {"", "normal", "fakten"},
     "vorlage": "Du hast [Zahl] Sekunden, um [X].", "beispiel": "Du hast zehn Sekunden, um diesen Fehler zu finden."},
    {"id": "E1", "art": "Ich-Moment", "rolle": "halten", "typen": {"erzählung"},
     "vorlage": "[Kleines Rätsel im Alltag, das sich jeden Tag wiederholt.]", "beispiel": "Opa stellt jeden Abend einen zweiten Teller hin."},
    {"id": "E2", "art": "Ich-Moment", "rolle": "halten", "typen": {"erzählung"},
     "vorlage": "Ich [mache etwas Normales], und dann [kleine Überraschung].", "beispiel": "Ich öffne meine Brotdose, und da liegen zwei Brote."},
]


def kind_of(spec):
    """Video-Typ für die Formeln: niche klein, Technik-Warum zählt als "technik"."""
    if str(spec.get("format", "")).lower() == "technik":
        return "technik"
    n = str(spec.get("niche", "")).lower()
    return n if n in {"fakten", "witz", "erzählung", "technik"} else ""


def suggest(spec, n=3):
    """n Formeln für ein Skript: eine, die den Daumen stoppt, eine, die hält, eine freie, aus verschiedenen Arten.
    Für dasselbe Skript immer dieselbe Auswahl (gleicher Titel), für verschiedene Skripte abwechselnd."""
    k = kind_of(spec)
    ok = [f for f in FORMELN if k in f["typen"]] or FORMELN
    seed = int(hashlib.sha1(str(spec.get("title", "")).encode("utf-8")).hexdigest(), 16)
    turn = lambda lst: lst[seed % len(lst):] + lst[:seed % len(lst)] if lst else []
    picks, arts = [], set()
    for rolle in ("stopp", "halten", None):
        for f in turn([f for f in ok if rolle is None or f["rolle"] == rolle]):
            if f["art"] not in arts and f not in picks:
                picks.append(f)
                arts.add(f["art"])
                break
    for f in turn(ok):   # zu wenige Arten für diesen Typ: auffüllen
        if len(picks) >= n:
            break
        if f not in picks:
            picks.append(f)
    return picks[:n]
