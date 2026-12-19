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
]


def register():
    return [{"id": i, "name": n, "lang": l, "channel": k, "role": r, "voice_id": v, "test": t}
            for i, n, l, k, r, v, t in VOICES]
