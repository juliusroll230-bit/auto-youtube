"""Stimmen-Register (seit 19.12.2026, Julius: jede Stimme mit Namen und Kanal, eine Woche messen, dann die besten behalten).
Nur Anzeige und Zuordnung. Die Stimmen-IDs sind öffentliche ElevenLabs-Kennungen, keine Schlüssel."""

VOICES = [
    # (id, Name, Sprache, Kanal, Rolle, ElevenLabs-Stimmen-ID, Test-Kandidat)
    ("marius", "Marius", "de", "Hauptkanal", "Erklärung", "JDXBO1etYlVlJZRMoYzH", False),
    ("alma", "Alma Geschichten", "de", "Hauptkanal", "Geschichten", "GU26r8Sjd5zvVOVOEBLm", False),
    ("leo", "Leo", "de", "Pixelkörper", "Erklärung", "SFblooY4a0urfzDHoVuI", False),
    ("alan", "Alan", "en", "Tiny Town Tales", "Erklärung", "ezK7D7tSRUv1olFgpHa0", False),
    ("george", "George", "en", "Tiny Town Tales", "Geschichten", "JBFqnCBsd6RMkjVDRZzb", False),
    ("liam", "Liam", "en", "Tiny Town Tales", "Gegenstimme im Test", "TX3LPaxmHKxFdv7VOQHJ", True),
    ("alice", "Alice", "en", "Lange Videos", "Frauen in Szenen", "Xb7hH8MSUJpSbSDYk0k2", False),
]


def register():
    return [{"id": i, "name": n, "lang": l, "channel": k, "role": r, "voice_id": v, "test": t}
            for i, n, l, k, r, v, t in VOICES]


# Welche Stimmen an welchem Kanal gegeneinander laufen (seit 19.12.2026, Julius: „weise die Stimmen jedem Kanal zu“).
# Die erste ist die Startstimme, die anderen sind Gegentests. Das Lernsystem (Merkmal „Stimme (ElevenLabs)“) wählt danach nach Aufrufen.
TEST = {
    ("haupt", "erklaerung"): ["marius", "leo"],
    ("haupt", "geschichten"): ["alma", "marius"],
    ("en", "erklaerung"): ["alan", "liam", "george"],
    ("en", "geschichten"): ["george", "alan", "liam"],
}
# Videos vom PC (seit 22.12.2026, Julius: „die sollen auch mit meinem ElevenLabs-Abo vertont werden“): eine feste Stimme je Kanal, pc_stimme.py
PC = {"stadt": "george", "nische": "alan", "schief": "leo", "reich": "marius", "rich": "george", "kindheit": "alma"}
LANG = {"haupt": "de", "en": "en"}


def by_id(i):
    return next((v for v in register() if v["id"] == i), None)


def by_name(name):
    return next((v for v in register() if v["name"] == name), None)


def role(spec):
    """Geschichten (Nische Erzählung) bekommen die Geschichten-Stimme, alles andere die Erklär-Stimme."""
    return "geschichten" if (spec or {}).get("niche") == "Erzählung" else "erklaerung"


def plugged(cfg, chan):
    """Ist die Stimmen-Reihe an diesen Kanal angesteckt? (Standard: ja, solange Julius nichts abgesteckt hat)"""
    t = (cfg or {}).get("stimmen_ziele")
    return t is None or chan in t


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
