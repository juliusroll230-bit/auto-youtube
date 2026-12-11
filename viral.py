"""Viral-Note, Hook-Art, 3-Wörter-Test und Szenen-Abwechslung für unsere Shorts.

Ideen aus Julius' Paket „contentskills“ (blotato, AGPL-3.0). Übernommen ist nur das Wissen, kein Code:
- viral-hooks: 100 Hook-Vorlagen in 13 Arten. Für einen gesichtslosen Wissens- und Grusel-Kanal passen davon
  acht Arten (siehe HOOK_TYPES). „Beweis“ („Ich habe 47 getestet“), „Geständnis“ und „von Promi geklaut“ passen
  nicht: wir würden Erlebnisse erfinden. Dazu der 3-Wörter-Test: Ziehen schon die ersten 3 Wörter?
  Und: in einer Tagesladung nicht immer dieselbe Hook-Art nehmen.
- post-grader: Note bis 10, der Einstieg zählt 50 %, dazu Neugier, Gefühl, Teilen/Kommentieren, Bezug,
  Reibung und Passung. Je Regelverstoß 0,5 Abzug. Die 3 wichtigsten Verbesserungen als Satz.
  Streng benoten: 7 ist gut, 8 stark, 10 gibt es nicht.
- make-video (Bildplan): nie dreimal hintereinander dieselbe Art Bild, mindestens 3 Arten im Video,
  Nachbarn sollen sich unterscheiden. Und: nicht jedes Video mit derselben Szenenfolge.
- post-writer: Füllwörter raus („wirklich“, „einfach“, „eigentlich“ …), das stärkste Wort zuerst.

Alles wird aus dem Skript berechnet, gilt also sofort auch für alle alten Videos. Der Lernmodus vergleicht die
Werte mit echten Aufrufen („Hook-Art“, „Viral-Note“, „3-Wörter-Test“, „Szenen-Abwechslung“), nichts wird erzwungen.
Ohne Abhängigkeiten außer hookcheck/nische, damit es auch in GitHub Actions läuft.
"""
import re

import nische

# --- Hook-Art des ersten Satzes (viral-hooks, deutsch) -----------------------------------------
# Reihenfolge zählt: die erste passende Art gewinnt.
HOOK_TYPES = [
    # seit 04.12.2026 aus Julius' Paket „viral-hooks“ (Roman Knox, MIT): Verneinung („Nicht die Kälte.“) und POV
    ("Verneinung", r"^nicht\b|^vergiss\b|^es ist nicht\b|\bist (eine )?lüge\b"),
    ("POV", r"^pov\b|^stell dir vor\b"),
    ("Regel/Countdown", r"^in dieser (stadt|welt)\b|^in this (town|world)\b|^(geh|schwimm|steig|öffne|schau|dreh|antworte|bleib|lauf|fahr|nimm|iss|trink|sag|zähl|"
                        r"setz|leg|mach|hör|wenn)\w*\b.*\b(nie(mals)?|sofort|auf keinen fall)\b|\b\d+\s*sekunden\b"
                        r"|\bdu hast\b.*\bum\b|\b(sechzig|dreißig|zehn|fünf)\s+sekunden\b"),
    ("Warnung/Fehler", r"^(hör auf|stopp|tu das nicht|mach das nicht|vorsicht|achtung)\b|\bfalsch\b.*\bmachst\b"
                       r"|\bfehler\b.*\b(du|dein)\b|\b(du|dein)\b.*\bfehler\b"),
    ("Mythos/Irrtum", r"\b(glauben|denken|sagen)\s+(fast\s+)?(alle|viele|die meisten)\b"
                      r"|\b(alle|viele|die meisten)\s+(glauben|denken|sagen)\b|\bstimmt (gar )?nicht\b"
                      r"|\bmythos\b|\birrtum\b|\bin wahrheit\b|\bin wirklichkeit\b|\bist falsch\b"),
    ("Mitmachen/Wahl", r"^teste dich|^rate mal\b|^was würdest du\b|\bwürdest du\b|\bwelche[rsnm]?\b.*\?$|\bhättest du\b|\bschaffst du\b"),
    ("Frage an dich", r"\?$"),
    ("Zahl/Rekord", r"^(\d|ein(e)?\s+(loch|mann|frau|stadt|schiff|buch|insel)\b.*\d)|^\w+\s+\d|"
                    r"\b\d[\d.,]*\s*(meter|kilometer|jahre|jahren|tage|tagen|grad|prozent|%|tonnen|menschen|stunden)\b"
                    r"|^(zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|hundert|tausend)\w*\s"
                    r"|\b(hundert|tausend|million|milliard)\w*\b"
                    r"|\b(zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|zwanzig|dreißig|vierzig|fünfzig)\w*"
                    r"\s+(meter|kilometer|jahre\w*|tage\w*|grad|prozent|tonnen|menschen|stunden|minuten|kinder|stimmen)\b"),
    ("Neugier-Lücke", r"\b(niemand|keiner|bis heute|spurlos|verschw\w+|rätsel\w*|geheim\w*|unerklär\w*|seltsam\w*"
                      r"|unmöglich)\b"),
    ("Mitten in der Handlung", r"\b(plötzlich|auf einmal|gerade|in diesem moment|mitten in)\b|^(jeden|jede|jedes)\s"),
]
HOOK_TYPES = [(name, re.compile(rx, re.I)) for name, rx in HOOK_TYPES]


def first_sentence(spec):
    segs = spec.get("segments") or [{}]
    return str(segs[0].get("text", "")).replace("*", "").strip()


def hook_type(spec):
    """Art des Einstiegs (erster gesprochener Satz). Ich-Geschichten zählen extra, sie haben ihre eigene Dramaturgie."""
    if str(spec.get("laenge", "")).lower() == "lang":
        return None
    first = first_sentence(spec)
    if not first:
        return None
    if ((spec.get("segments") or [{}])[0] or {}).get("sagt"):
        return "Figur spricht"   # eine Figur sagt den ersten Satz selbst (Gespräch, seit 04.12.2026)
    for name, rx in HOOK_TYPES:
        if rx.search(first):
            return name
    if str(spec.get("niche", "")).lower() == "erzählung" or re.match(r"^\s*(ich|mein\w*|mir|mich)\b", first, re.I):
        return "Ich-Moment"
    return "Aussage"


# --- 3-Wörter-Test (viral-hooks, post-writer) ---------------------------------------------------
WEAK_START = re.compile(r"^\s*(es\s+(gibt|ist|war)|das\s+ist|hier\b|so\b|also\b|okay\b|ok\b|heute\b|in\s+diesem|"
                        r"lass\s+uns|wir\b|man\b|eigentlich\b|wusstest\s+du|kennst\s+du)", re.I)
PULL = re.compile(r"\d|\?|\b(du|dich|dir|dein\w*|ihr|euch|ich|mein\w*|nie\w*|niemand\w*|kein\w*|nicht|rate|pov|falsch|plötzlich|mitten|warum|wieso"
                  r"|was|wie|wer|wo|wozu|jeden|jede|jedes|nachts|heimlich|verboten\w*|tot\w*|tief\w*|leer\w*|allein\w*"
                  r"|geh|zähl|bleib|öffne|schau|hör|stopp|vorsicht|achtung|teste|zwei|drei|vier|fünf|sechs|sieben|acht"
                  r"|neun|zehn|elf|zwölf|hundert\w*|tausend\w*|you|your|me|my|nobody|never|why|what|how)\b", re.I)


def first_three(spec):
    """True, wenn schon die ersten 3 Wörter ziehen (Zahl, Frage, du/ich, Verbot, Spannungswort) und nicht mit
    Anlauf („Es gibt …“, „Das ist …“, „Heute …“) beginnen. None bei langen Videos."""
    if str(spec.get("laenge", "")).lower() == "lang":
        return None
    first = first_sentence(spec)
    words = re.findall(r"[\wäöüßÄÖÜ]+[?]?", first)
    if not words:
        return None
    head = " ".join(words[:3])
    if re.match(r"^(in dieser (stadt|welt)|in this (town|world))\b", first, re.I):   # Format „In dieser Stadt …“ (Trend, seit 28.11.2026): die Regel ist der Haken
        return True
    return not WEAK_START.match(first) and bool(PULL.search(head))


def three_label(spec):
    ok = first_three(spec)
    return None if ok is None else ("besteht" if ok else "fällt durch")


# --- Füllwörter (post-writer: really, very, just, actually, basically) ---------------------------
FILLER = re.compile(r"\b(wirklich|sehr|einfach|eigentlich|halt|quasi|irgendwie|ziemlich|grundsätzlich|sozusagen"
                    r"|im grunde|total|echt|eben|nunmal|nun mal)\b", re.I)


def fillers(spec):
    text = " ".join(str(s.get("text", "")) for s in spec.get("segments") or []).replace("*", "")
    return [m.group(0).lower() for m in FILLER.finditer(text)]


# --- Szenen-Abwechslung (make-video: Bildplan) ----------------------------------------------------
def scene_kinds(spec):
    kinds = []
    for s in spec.get("segments") or []:
        sc = s.get("szene") or s.get("visual") or {}
        kinds.append(str(sc.get("typ") or sc.get("type") or "").lower())
    return [k for k in kinds if k]


def variety_issues(spec):
    """Liste der Verstöße gegen den Bildplan: dreimal dieselbe Szene, weniger als 3 Arten."""
    kinds = scene_kinds(spec)
    out = []
    if len(kinds) < 4:
        return out
    for i in range(len(kinds) - 2):
        if kinds[i] == kinds[i + 1] == kinds[i + 2]:
            out.append(f"Dreimal hintereinander „{kinds[i]}“ (Szene {i + 1} bis {i + 3}). Eine andere Szene dazwischen.")
            break
    if len(kinds) >= 6 and len(set(kinds)) < 3:
        out.append(f"Nur {len(set(kinds))} Arten von Szenen. Mindestens 3 (z. B. figur, objekt, vergleich, karte, zahl).")
    return out


def variety(spec):
    """„abwechslungsreich“ oder „gleichförmig“ (nur Cartoon-Shorts mit Szenen)."""
    if str(spec.get("laenge", "")).lower() == "lang" or len(scene_kinds(spec)) < 4:
        return None
    return "gleichförmig" if variety_issues(spec) else "abwechslungsreich"


TEMPLATE_LEN = 5   # die ersten 5 Szenen bestimmen, wie ein Short in den entscheidenden Sekunden aussieht


def template(spec):
    """Die ersten Szenen als Text, z. B. „figur-objekt-raetsel-zwei-gruppe“, um gleiche Schablonen zu erkennen."""
    return "-".join(scene_kinds(spec)[:TEMPLATE_LEN])


def template_tips(spec, recent):
    """Tipp, wenn viele der letzten Skripte genau dieselbe Szenenfolge haben (Massenware-Gefahr)."""
    me = template(spec)
    if not me or len(scene_kinds(spec)) < 5 or not recent:
        return []
    n = sum(1 for r in recent if template(r) == me)
    if n >= max(4, len(recent) // 7):
        return [f"Die ersten Szenen {me.replace('-', ' → ')} hatten schon {n} der letzten {len(recent)} Skripte. "
                "Szenen umstellen oder eine andere Art einbauen (vergleich, karte, zahl, liste, akte), damit nicht jedes Video gleich aussieht."]
    return []


# Bildwechsel (seit 02.12.2026, aus Julius' Paket „awesome-claude-video-skills“ → tiktok-video-skills „short-form-video“:
# alle 3 bis 5 s ein neuer Reiz, sonst wischen Leute weiter). Ein Satz mit mehr als STILL_WORDS Wörtern steht ca. 6 s
# auf derselben Szene. Nur ein Tipp, zählt nicht zur Viral-Note (sonst verschieben sich die gelernten Noten alter Videos).
STILL_WORDS = 18


def still_tips(spec):
    """Tipp, wenn ein Satz so lang ist, dass das Bild zu lange gleich bleibt (nur Shorts)."""
    if str(spec.get("laenge", "")).lower() == "lang":
        return []
    limit = 24 if spec.get("format") == "wahr" else STILL_WORDS   # Wahre Geschichte: ein Shot ist 4 bis 6 s lang (Rezept)
    long_ones = [(i + 1, len(t.split())) for i, t in enumerate(_texts(spec)) if len(t.split()) > limit]
    if not long_ones:
        return []
    i, n = long_ones[0]
    return [f"Satz {i} hat {n} Wörter (ca. {round(n / 3)} s dieselbe Szene). In zwei Sätze mit eigener Szene teilen, "
            "damit alle 3 bis 5 s etwas Neues kommt."]


# --- Dopamin-Takt (seit 05.12.2026, Julius: „Dopamin-Loop“) -----------------------------------------
# Belohnungs-Schleife im Skript, nur ehrliche Mittel: Erwartung aufbauen (offene Frage), alle 2 bis 3 Sätze eine kleine
# Überraschung einlösen (Zahl, *Schlüsselwort*, Wendung), Zwischen-Haken in der Mitte, Auflösung im vorletzten Satz und
# ein Ende, das in den Anfang zurückläuft (Loop). Idee „Reward Prediction Error“ (Erwartung gegen Ergebnis) aus Julius'
# Paket „Dopamine“ (MIT, ein Coding-Skill), auf Shorts übertragen; kein Code übernommen.
SURPRISE = re.compile(r"\b(aber|doch|plötzlich|eigentlich nicht|stimmt nicht|falsch|in wahrheit|der trick|das seltsame"
                      r"|niemand|nie\b|erst|nur|sogar|genau|warum|statt)\b", re.I)
DRY_RUN = 3   # so viele Sätze am Stück ohne Überraschung sind erlaubt


def dopamin_tips(spec):
    """Tipps für den Dopamin-Takt eines Shorts (zählen nicht zur Viral-Note)."""
    if str(spec.get("laenge", "")).lower() == "lang":
        return []
    segs = spec.get("segments") or []
    texts = _texts(spec)
    if len(texts) < 4:
        return []
    tips = []   # Zwischen-Haken und Schlüsselwörter meldet hookcheck schon an anderer Stelle
    if str(spec.get("ende", "")).lower() != "loop" and spec.get("format") != "wahr":   # Wahre Geschichte endet mit der Pointe (Vorbild)
        tips.append("Dopamin-Takt: Loop-Ende fehlt. Letzten Satz offen enden lassen, der erste Satz vollendet ihn.")
    run, worst, at = 0, 0, 0
    for i, (seg, t) in enumerate(zip(segs, texts)):
        reward = "*" in str(seg.get("text", "")) or SPECIFIC.search(t) or SURPRISE.search(t) or t.endswith("?") or seg.get("sagt")
        run = 0 if reward else run + 1
        if run > worst:
            worst, at = run, i + 1
    if worst > DRY_RUN:
        tips.append(f"Dopamin-Takt: {worst} Sätze am Stück ohne Überraschung (bis Satz {at}). Eine Zahl, ein *Schlüsselwort* "
                    "oder eine Wendung einbauen, damit alle 2 bis 3 Sätze etwas eingelöst wird.")
    avg = sum(len(t.split()) for t in texts) / len(texts)
    if avg > 11 and spec.get("format") != "wahr":   # Wahre Geschichte: Shots mit 2 bis 3 kurzen Sätzen
        tips.append(f"Dopamin-Takt: Sätze im Schnitt {avg:.0f} Wörter. Kürzer (5 bis 10), dann wechselt das Bild öfter.")
    return tips



# --- Offene Schleifen (Idee „open loops“, 11.12.2026, Julius: „dass die Leute nicht wegdrücken können“) ----------
# Eine offene Schleife ist eine Frage oder ein Versprechen, das erst später eingelöst wird. Solange eine offen ist,
# will man bleiben. Darum: vorn eine öffnen, vor ihrer Auflösung schon die nächste öffnen, Antwort erst hinten.
# Nur ehrliche Schleifen: was versprochen wird, kommt im selben Video (kein „Teil 2“, kein Clickbait).
LOOP_OPEN = re.compile(r"\?|\b(aber warum|aber wie|aber was|doch warum|doch was|das seltsamste|das beste|der trick"
                       r"|das schlimmste|das verrückteste|das komische\w*|absichtlich|in dieser stadt|in this town|niemand|keiner|verboten|plötzlich|seltsam\w*"
                       r"|gleich|am ende|zum schluss|erst später|bis heute|niemand weiß|keiner weiß|und dann|bis \w+"
                       r"|eines tages|aber dann|doch dann|da wurde mir klar|siehst du)\b", re.I)
EARLY_ANSWER = re.compile(r"\b(weil|denn|deshalb|deswegen|darum|der grund|die antwort|die lösung)\b", re.I)
FALSE_PROMISE = re.compile(r"\b(teil ?(2|zwei)|im nächsten video|folge \d|link in der bio|kommentier\w* .{0,20}für)\b", re.I)


def loop_marks(spec):
    """Sätze (ab 1), die eine Schleife öffnen."""
    return [i + 1 for i, t in enumerate(_texts(spec)) if LOOP_OPEN.search(t)]


def schleifen_tips(spec):
    """Tipps, damit niemand wegwischt: offene Schleifen öffnen, stapeln und spät schließen (zählen nicht zur Note)."""
    if str(spec.get("laenge", "")).lower() == "lang":
        return []
    texts = _texts(spec)
    n = len(texts)
    if n < 5:
        return []
    tips = []
    marks = loop_marks(spec)
    if not marks or marks[0] > 2:
        tips.append("Offene Schleife: Die ersten 2 Sätze öffnen keine Frage. Satz 1 oder 2 muss etwas offenlassen, "
                    "das erst hinten aufgelöst wird (Frage, „Aber warum …?“, „Bis heute …“).")
    mid = [m for m in marks if 2 < m <= max(3, round(n * 0.65))]
    if not mid:
        tips.append("Offene Schleife: In der Mitte öffnet sich keine zweite Frage. Bevor die erste aufgelöst ist, "
                    "eine neue öffnen („Aber dann …“, „Doch das Seltsamste …“), dann gibt es keinen Moment zum Wegwischen.")
    cut = max(2, round(n * 0.4))
    for i, t in enumerate(texts[1:cut], start=2):
        if EARLY_ANSWER.search(t):
            tips.append(f"Offene Schleife: Satz {i} verrät mit „{EARLY_ANSWER.search(t).group(0)}“ schon den Grund. "
                        "Die Auflösung gehört nach hinten (ab ca. 60 %), vorn nur zeigen, was passiert.")
            break
    for t in texts + [str(spec.get("title", ""))]:
        m = FALSE_PROMISE.search(t)
        if m:
            tips.append(f"Offene Schleife: „{m.group(0)}“ verspricht etwas außerhalb des Videos. Jede Schleife wird im selben Short geschlossen.")
            break
    return tips

# --- Viral-Note (post-grader, auf Shorts umgebaut) -----------------------------------------------
EMOTION = re.compile(r"\b(angst|gruse\w*|gänsehaut|schreck\w*|schreit|weint|tränen|lacht|lächel\w*|herz\w*|stolz|wütend"
                     r"|staun\w*|ekel\w*|schmerz\w*|weh\b|tut weh|panik|zitter\w*|allein\w*|einsam\w*|vermiss\w*|liebe\w*"
                     r"|warm\w*|kalt\w*|stirbt|tot\w*|tödlich\w*|verschw\w+|plötzlich|niemand\w*|nie\b|unheimlich\w*"
                     r"|überrasch\w*|erleichter\w*|freu\w*|traurig\w*|müde\w*|hunger\w*|durst\w*|friert|frierst)\b", re.I)
SPECIFIC = re.compile(r"\d|\b(zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|zwanzig|dreißig|hundert|tausend"
                      r"|million\w*|milliard\w*|meter|kilometer|grad|jahr\w*|sekunden|minuten|stunden|tage\w*)\b", re.I)
YOU = re.compile(r"\b(du|dich|dir|dein\w*)\b", re.I)
WEIGHTS = (("hook", "Einstieg", 0.5), ("neugier", "Neugier & Genauigkeit", 0.1), ("gefuehl", "Gefühl", 0.1),
           ("teilen", "Kommentieren & Teilen", 0.1), ("bezug", "Bezug zum Zuschauer", 0.1),
           ("reibung", "Reibung (Meinung, Wahl)", 0.05), ("passung", "Passt zu Shorts", 0.05))


def _texts(spec):
    return [str(s.get("text", "")).replace("*", "").strip() for s in spec.get("segments") or []]


def grade(spec):
    """Viral-Note bis 10 (eine Stelle), Teilnoten und die 3 Verbesserungen mit dem größten Effekt.

    None für lange Videos (die haben andere Regeln)."""
    if str(spec.get("laenge", "")).lower() == "lang":
        return None
    import hookcheck
    texts = _texts(spec)
    if not texts:
        return None
    full = " ".join(texts)
    first = texts[0]
    niche = str(spec.get("niche", "")).lower()
    hc = hookcheck.check(spec)
    fixes = []   # (Gewinn, Text)

    # Einstieg (50 %): die 8 Hook-Punkte, der 3-Wörter-Test zieht 2 Punkte ab
    hook = hc["score"] / hc["max"] * 10
    three = first_three(spec)
    if three is False:
        hook = max(0, hook - 2)
        fixes.append((1.0, f"Die ersten 3 Wörter („{' '.join(first.split()[:3])}“) ziehen nicht. Mit Zahl, Frage, „du“ oder "
                           "dem stärksten Wort anfangen, Anlauf wie „Es gibt“ oder „Das ist“ streichen."))
    for tip in hc["tips"]:
        fixes.append((0.6, tip))

    # Neugier & Genauigkeit: konkrete Zahl/Maß, offene Frage oder Zwischen-Haken, 2 bis 4 Schlüsselwörter
    stars = sum(str(s.get("text", "")).count("*") // 2 for s in spec.get("segments") or [])
    neugier = (4 if SPECIFIC.search(full) else 0) + (3 if ("?" in full or nische.rehook(spec) == "mit") else 0) \
        + (3 if 2 <= stars <= 4 else 1 if stars else 0)
    if not SPECIFIC.search(full):
        fixes.append((0.3, "Keine einzige echte Zahl oder Größe. Ein belegtes Detail (Zahl, Ort, Jahr) macht es glaubwürdig."))
    if not (2 <= stars <= 4):
        fixes.append((0.2, f"{stars} Schlüsselwörter in *Sternchen*, besser 2 bis 4."))

    # Gefühl: wie viele Gefühlswörter, eine Stimmung im Skript
    emo = len(EMOTION.findall(full))
    gefuehl = min(10, 3 + 2 * emo + (1 if spec.get("stimmung") else 0))
    if emo == 0:
        fixes.append((0.4, "Kein Gefühl im Text. Zeig, was die Figur spürt (Angst, Staunen, Schmerz, Erleichterung)."))

    # Kommentieren & Teilen: passende Frage unter dem Video, Loop-Ende (nochmal schauen), Du-Perspektive
    frage = str(spec.get("frage") or "").strip()
    teilen = (5 if frage.endswith("?") and len(frage) <= 90 else 0) + (2 if str(spec.get("ende", "")).lower() == "loop" else 0) \
        + (3 if YOU.search(full) or niche == "erzählung" else 1)
    if not frage:
        fixes.append((0.5, "Feld „frage“ fehlt: eine Frage an die Zuschauer, die man in einem Satz beantwortet (für Kommentare)."))

    # Bezug zum Zuschauer: Du-Perspektive bzw. Ich-Geschichte, Alltag
    you = len(YOU.findall(full))
    bezug = 8 if niche == "erzählung" else 9 if you >= 3 else 6 if you else 4
    if niche.startswith("erkl") and you < 2:
        fixes.append((0.3, "Erklärvideo ohne „du“: den Zuschauer in die Lage versetzen („Du hältst die Luft an …“)."))

    # Reibung: Mythos, Wahl-Frage oder Regel geben eine Haltung
    kind = hook_type(spec)
    reibung = 9 if kind in ("Mythos/Irrtum", "Mitmachen/Wahl", "Warnung/Fehler", "Regel/Countdown") else \
        7 if kind in ("Frage an dich", "Neugier-Lücke") else 5

    # Passt zu Shorts: Länge, kurzer erster Satz, Titel unter 60 Zeichen
    words = len(full.split())
    lo, hi = (120, 240) if spec.get("format") == "stadt" else (70, 175) if spec.get("format") == "wahr" else (45, 65) if str(spec.get("ende", "")).lower() == "loop" else (40, 85)
    title = nische.plain_title(spec.get("title"))
    passung = (4 if lo <= words <= hi else 1) + (3 if len(first.split()) <= 12 else 0) + (3 if len(title) <= 60 else 1)
    if not lo <= words <= hi:
        fixes.append((0.3, f"{words} Wörter, für diesen Short {lo} bis {hi}."))

    parts = {"hook": hook, "neugier": neugier, "gefuehl": gefuehl, "teilen": teilen, "bezug": bezug,
             "reibung": reibung, "passung": passung}
    note = sum(min(10, parts[k]) * w for k, _, w in WEIGHTS)

    # Regel-Prüfung: je Verstoß 0,5 Abzug, höchstens 3
    rules = []
    fl = fillers(spec)
    if len(fl) >= 2:
        rules.append("Füllwörter: " + ", ".join(sorted(set(fl))))
    if hookcheck.DASH.search(full):
        rules.append("Gedankenstrich")
    if hookcheck.tells(spec):
        rules.append("KI-Floskeln")
    rules += variety_issues(spec)
    note = max(0.0, note - min(3.0, 0.5 * len(rules)))
    for r in rules:
        fixes.append((0.5, r if r.endswith(".") else r + " streichen."))

    fixes.sort(key=lambda f: -f[0])
    seen, top = set(), []
    for _, t in fixes:
        if t not in seen:
            seen.add(t)
            top.append(t)
    return {"note": round(min(note, 9.8), 1), "hook_art": kind,
            "parts": [{"key": k, "label": label, "weight": int(w * 100), "score": round(min(10, parts[k]), 1)}
                      for k, label, w in WEIGHTS],
            "rules": rules, "fixes": top[:3]}


def bucket(note):
    """Gruppe für den Lernmodus."""
    if note is None:
        return None
    return "stark (ab 8)" if note >= 8 else "gut (6,5 bis 7,9)" if note >= 6.5 else "schwach (unter 6,5)"


def note_label(spec):
    g = grade(spec)
    return bucket(g["note"]) if g else None


# --- Tagesladung prüfen (viral-hooks: „vary the patterns across the batch“) ----------------------
MAX_SAME_HOOK = 0.4   # höchstens 40 % einer Ladung mit derselben Hook-Art


def batch_tips(specs):
    """Tipps für eine Ladung neuer Skripte (z. B. die 15 des Tages)."""
    shorts = [s for s in specs if hook_type(s)]
    if len(shorts) < 5:
        return []
    counts = {}
    for s in shorts:
        counts[hook_type(s)] = counts.get(hook_type(s), 0) + 1
    kind, n = max(counts.items(), key=lambda kv: kv[1])
    tips = []
    if n > len(shorts) * MAX_SAME_HOOK:
        tips.append(f"{n} von {len(shorts)} Skripten fangen mit der Hook-Art „{kind}“ an. Ein paar umbauen "
                    "(Zahl/Rekord, Regel/Countdown, Mythos/Irrtum, Mitmachen/Wahl, mitten in der Handlung), "
                    "sonst wirkt der Kanal wie vom Fließband.")
    weak = [s for s in shorts if (grade(s) or {}).get("note", 10) < 6.5]
    if weak:
        tips.append(f"{len(weak)} Skripte unter Viral-Note 6,5: " + ", ".join(nische.plain_title(s.get("title"))[:40] for s in weak[:4]))
    return tips
