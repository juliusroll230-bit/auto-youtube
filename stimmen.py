"""Stimmen-Register (seit 19.12.2026, Julius: jede Stimme mit Namen und Kanal, eine Woche messen, dann die besten behalten).
Nur Anzeige und Zuordnung. Die Stimmen-IDs sind öffentliche ElevenLabs-Kennungen, keine Schlüssel."""
import time

import store

VOICES = [
    # (id, Name, Sprache, Kanal, Rolle, ElevenLabs-Stimmen-ID, Test-Kandidat)
    # Seit 24.12.2026 (Julius: „viel glücklicher“) erzählen nur noch fröhliche Stimmen, die ruhigen sprechen Nebenfiguren.
    ("basti", "Basti Boom", "de", "Hauptkanal", "Erklärung", "VBhW9TV6mNHCxbcqSl17", False),
    ("finn", "Finn", "de", "Hauptkanal", "Gegenstimme im Test", "6n4YmXLiuP4C7cZqYOJl", True),
    ("enniah", "Enniah", "de", "Hauptkanal", "Geschichten", "WHaUUVTDq47Yqc9aDbkH", False),
    ("julian", "Julian", "de", "Schiefstadt", "Geschichten", "Eg3QT8irxkeRRCznvYga", False),      # flott; Leo braucht für denselben Text fast doppelt so lang
    ("kevin", "Kevin", "de", "Durchblick", "Erklärung", "smjqSjPUAZGM7nWgNEHZ", False),
    ("marcus", "Marcus", "en", "Tiny Town Tales", "Erklärung", "y0s2ExEMuum3muUnA6Zd", False),
    ("hope", "Hope", "en", "Tiny Town Tales", "Geschichten", "cVd39cx0VtXNC13y5Y7z", False),
    ("froh", "In This Town Froh", "en", "In this town", "Geschichten", "ftUW8TK9rpI1Npm4pJ3O", False),      # selbst entworfen, Julius hat sie am 26.12.2026 ausgesucht
    ("marius", "Marius", "de", "Nebenfiguren", "Männer in Szenen", "JDXBO1etYlVlJZRMoYzH", False),
    ("leo", "Leo", "de", "Nebenfiguren", "Männer in Szenen", "SFblooY4a0urfzDHoVuI", False),
    ("alma", "Alma Geschichten", "de", "Nebenfiguren", "Frauen in Szenen", "GU26r8Sjd5zvVOVOEBLm", False),
    ("alan", "Alan", "en", "Nebenfiguren", "Männer in Szenen", "ezK7D7tSRUv1olFgpHa0", False),
    ("george", "George", "en", "Nebenfiguren", "Männer in Szenen", "JBFqnCBsd6RMkjVDRZzb", False),
    ("liam", "Liam", "en", "Nebenfiguren", "Männer in Szenen", "TX3LPaxmHKxFdv7VOQHJ", False),
    ("alice", "Alice", "en", "Nebenfiguren", "Frauen in Szenen", "Xb7hH8MSUJpSbSDYk0k2", False),
]


def register():
    return [{"id": i, "name": n, "lang": l, "channel": k, "role": r, "voice_id": v, "test": t}
            for i, n, l, k, r, v, t in VOICES]


# Welche Stimmen an welchem Kanal gegeneinander laufen (seit 19.12.2026, Julius: „weise die Stimmen jedem Kanal zu“).
# Die erste ist die Startstimme, die anderen sind Gegentests. Das Lernsystem (Merkmal „Stimme (ElevenLabs)“) wählt danach nach Aufrufen.
TEST = {
    ("haupt", "erklaerung"): ["basti", "finn"],
    ("haupt", "geschichten"): ["enniah", "finn"],
    ("en", "erklaerung"): ["marcus", "hope"],
    ("en", "geschichten"): ["hope", "marcus"],
}
# Videos vom PC (seit 22.12.2026, Julius: „die sollen auch mit meinem ElevenLabs-Abo vertont werden“): eine feste Stimme je Kanal, pc_stimme.py
PC = {"durchblick": "kevin", "hauptkanal": "kevin", "stadt": "froh", "nische": "marcus", "technik": "marcus", "schief": "julian", "reich": "finn", "rich": "marcus", "kindheit": "enniah"}
PC.update({k + "kurz": PC[k] for k in ("reich", "rich", "kindheit")})      # die Shorts aus den langen Geschichten: dieselbe Stimme
# Stimmen-Test auf den neuen Kanälen (25.12.2026, Julius brachte drei neue deutsche Erzähler mit): Zwei Stimmen wechseln sich auf einem Kanal ab, jede
# JE_STIMME Videos. Danach spricht meistens die, bei der die Leute länger bleiben (kanal_lernen, Merkmal „stimme“). Nur Kanäle, die der Server baut.
# Neue Stimme: Zeile in VOICES, dann hier dahinter. Mit nur einer Stimme gibt es keinen Test, es gilt PC.
PC_TEST = {"schief": ["julian"]}
JE_STIMME = 10
LANG = {"haupt": "de", "en": "en"}


def by_id(i):
    return next((v for v in register() if v["id"] == i), None)


def figuren(vid, lang="de"):
    """Wer spricht, wenn eine Figur den Satz selbst sagt („sagt“ im Skript): nie dieselbe Stimme wie der Erzähler."""
    rest = [by_id(i)["voice_id"] for i in (("julian", "finn", "basti") if lang == "de" else ("liam", "hope", "marcus"))]
    rest = [v for v in rest if v != vid]
    return {"held": rest[0], "zweite": rest[1]}


def by_name(name):
    return next((v for v in register() if v["name"] == name), None)


def role(spec):
    """Geschichten (Nische Erzählung) bekommen die Geschichten-Stimme, alles andere die Erklär-Stimme."""
    return "geschichten" if (spec or {}).get("niche") == "Erzählung" else "erklaerung"


# Diese Kanäle gab es, als Julius die Stecker zum ersten Mal gesteckt hat. Ältere gespeicherte Stecker sagen über neuere Kanäle nichts aus.
ALTE_STECKER = ("haupt", "clipi", "wissen", "pxen", "en", "durchblick")


def plugged(cfg, chan):
    """Ist die Stimmen-Reihe an diesen Kanal angesteckt? Standard: ja. Ein Kanal, den es beim letzten Stecken noch nicht gab, gilt als angesteckt
    (sonst spräche dort heimlich die Ersatz-Stimme)."""
    chan, t = {"hauptkanal": "haupt"}.get(chan, chan.removesuffix("kurz")), (cfg or {}).get("stimmen_ziele")      # Shorts und 3D-Videos hängen am Stecker ihres Kanals
    return t is None or chan in t or chan not in ((cfg or {}).get("stimmen_bekannt") or ALTE_STECKER)


def nur_eleven(cfg, chan):
    """Neue Kanäle sprechen mit ElevenLabs und warten, wenn es hakt (Julius 23.12.2026). Ausnahme seit 01.01.2027 (Julius: „die Stimme soll immer
    sprechen, wenn alle Tokens aufgebraucht sind“): Ist das Guthaben leer, spricht die eingebaute Stimme. Auch beim gezogenen Stecker."""
    return chan in PC and plugged(cfg, chan) and not leer()


# --- Ausfall: ElevenLabs geht gerade nicht, die neuen Kanäle warten ------------------------------
AUSFALL = "stimme_ausfall.json"
NEU_VERSUCHEN = 3600


def ausfall(grund=""):
    """Merkt, warum ElevenLabs nicht geht; leer = geht wieder."""
    if grund or store.read(AUSFALL, None):
        store.write(AUSFALL, {"grund": grund[:200], "zeit": time.time()} if grund else {})


def ausgefallen(sekunden=NEU_VERSUCHEN):
    """Grund des letzten Ausfalls, wenn er höchstens so lange her ist, sonst ""."""
    a = store.read(AUSFALL, None) or {}
    return a.get("grund", "") if time.time() - a.get("zeit", 0) < sekunden else ""


LEER = "ElevenLabs: Guthaben leer"
LEER_MERKEN = 6 * 3600      # danach wird ElevenLabs noch einmal probiert


def leer():
    return ausgefallen(LEER_MERKEN) == LEER


def erzaehler(kanal, bisher=(), werte=None, n=0):
    """Wer das nächste Video dieses Kanals erzählt (Kürzel) oder None ohne Test. bisher: die Erzähler der Test-Videos, die es schon gibt."""
    wahl = [i for i in PC_TEST.get(kanal, ()) if by_id(i)]
    if len(wahl) < 2:
        return None
    zahl = {i: list(bisher).count(i) for i in wahl}
    if min(zahl.values()) < JE_STIMME:
        return min(wahl, key=lambda i: (zahl[i], wahl.index(i)))
    import learn
    return next(i for i in wahl if by_id(i)["name"] == learn.choose([by_id(x)["name"] for x in wahl], werte or {}, n))


def candidates(chan, spec):
    return [by_id(i) for i in TEST.get((chan, role(spec)), [])]


def choose(chan, spec, fscores, step):
    """Stimme für ein Video: erst jede einmal, dann nach Aufrufen (learn.choose, Thompson). Gibt den Eintrag aus register() oder None."""
    import learn
    cands = candidates(chan, spec)
    if not cands:
        return None
    name = learn.choose([c["name"] for c in cands], (fscores or {}).get("stimme_el", {}), step)
    return by_name(name)
