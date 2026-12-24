"""Sagt der Zentrale, was der PC gerade macht: welches Video, wie weit es ist und das letzte fertige Bild (Zentrale > Baukasten > „Dein PC“).

Darf den Bau nie stören: läuft nebenher, wartet höchstens ein paar Sekunden auf die Zentrale und schluckt jeden Fehler.
"""
import base64
import json
import os
import re
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stimme  # noqa: E402

TAKT = 15                   # Sekunden zwischen zwei Meldungen
BILD_HOECHSTENS = 3_000_000
LIVE = "live.json"          # legt basis.bilder in den Bilder-Ordner: {"von": Anzahl, "titel": …}


def sage(zustand, kanal="", datei="", titel="", **mehr):
    """Eine Meldung schicken. Gibt True, wenn sie ankam, und wirft nie."""
    try:
        koerper = json.dumps({"zustand": zustand, "kanal": kanal, "datei": datei, "titel": titel, **mehr}, ensure_ascii=False).encode()
        return stimme.fragen("/api/pc/status", koerper, zeit=8)[0] == 200
    except (Exception, SystemExit):  # noqa: BLE001  Zentrale aus, kein Schlüssel …: dann eben ohne Anzeige
        return False


def lage(ordner):
    """(fertige Bilder, alle Bilder, Titel, Pfad zum neuesten Bild) aus dem Bilder-Ordner."""
    try:
        bilder = sorted(n for n in os.listdir(ordner) if re.fullmatch(r"\d{4,5}\.jpg", n))
    except OSError:
        return 0, 0, "", None
    try:
        with open(os.path.join(ordner, LIVE), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return len(bilder), int(d.get("von") or 0), str(d.get("titel") or ""), os.path.join(ordner, bilder[-1]) if bilder else None


class Melder:
    """with Melder("kugeln", "kugeln-0012", ordner): … meldet alle paar Sekunden, bis der Block zu Ende ist."""

    def __init__(self, kanal, datei, ordner, titel=""):
        self.kanal, self.datei, self.ordner, self.titel = kanal, datei, ordner, titel
        self.ende, self.start, self.zuletzt = threading.Event(), None, None
        self.faden = threading.Thread(target=self.laufen, daemon=True)

    def __enter__(self):
        self.faden.start()
        return self

    def __exit__(self, *_):
        self.ende.set()
        self.faden.join(10)

    def laufen(self):
        while True:
            try:
                self.einmal()
            except Exception:  # noqa: BLE001
                pass
            if self.ende.wait(TAKT):
                return

    def einmal(self):
        n, von, titel, bild = lage(self.ordner)
        jetzt, mehr = time.time(), {}
        if n and not self.start:
            self.start = (jetzt, n)              # ab hier messen, wie lange ein Bild dauert
        if self.start and n > self.start[1]:
            mehr["sekunden_je_bild"] = round((jetzt - self.start[0]) / (n - self.start[1]), 2)
        if bild and bild != self.zuletzt and os.path.getsize(bild) <= BILD_HOECHSTENS:
            with open(bild, "rb") as f:
                mehr["vorschau"] = base64.b64encode(f.read()).decode()
        if sage("schneidet" if von and n >= von else "rendert", self.kanal, self.datei, titel or self.titel, bild=n, von=von, **mehr):
            self.zuletzt = bild
