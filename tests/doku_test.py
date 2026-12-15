"""Doku zum Einschlafen (doku.py, Quiet Corner seit 30.11.2026): Skripte gültig und deutsch, deutsche Kapitel-Ansage,
Karte „KAPITEL x VON y“, Titel/Beschreibung/Tags auf Deutsch, Sendeplan 1 am Tag, und der Server baut nichts, solange
der Kanal nicht bestätigt ist (sonst lehnt YouTube die 1-Stunden-Videos ab). Läuft ohne Netz und ohne Stimme."""
import os
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import doku  # noqa: E402
import entspannung  # noqa: E402
import sleephistory as sh  # noqa: E402

# 1. Skripte: gültig, eindeutig, Titel ohne „zum Einschlafen“ (hängt die App an)
hs = doku.scripts()
assert hs, "doku/ ist leer"
ids = set()
for h in hs:
    assert doku.validate(h, entspannung.SCENES) == [], (h["id"], doku.validate(h, entspannung.SCENES))
    assert h["id"] not in ids and os.path.exists(os.path.join(doku.DIR, h["id"] + ".json")), h["id"]
    ids.add(h["id"])
bad = {"title": "Rom zum Einschlafen", "thumb": "eins zwei drei vier", "teaser": "kurz", "sources": ["a"],
       "chapters": [{"title": "a", "icon": "x", "text": "The story of blood and war. " * 80}]}
errs = " ".join(doku.validate(bad, entspannung.SCENES))
for part in ("title ohne", "Quellen", "thumb", "teaser", "mindestens 3 Kapitel", "nicht deutsch", "Gute Nacht"):
    assert part in errs, (part, errs)
assert doku.BANNED.search(" ein blutiges ende ") and not doku.BANNED.search(" wir vergleichen den blutdruck ")
assert doku.pick(list(ids)) is None and doku.pick([])["id"] == hs[0]["id"] and doku.pending([]) == len(hs)

# 2. Deutsche Ansage und Karte
spoken = []


def fake_narrate(text, path, rate):
    spoken.append(text)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.sin(np.arange(int(rate * 50)) / 9) * 3000).astype("<i2").tobytes())


tmp = tempfile.mkdtemp()
h = {**hs[0], "chapters": hs[0]["chapters"][:2]}
chapters, story_min = sh.narrate(h, os.path.join(tmp, "n.wav"), tmp, narrate_fn=fake_narrate, lang="de")
assert spoken[0].startswith("Kapitel eins. " + h["chapters"][0]["title"].rstrip(".?!")), spoken[0][:60]
assert spoken[1].startswith("Kapitel zwei. "), spoken[1][:40]
assert sh._spoken_title(0, {"title": "Rome"}) == "Chapter one. Rome."   # Englisch bleibt wie vorher
png = sh.card_png(os.path.join(tmp, "card.png"), (640, 360), 2, 10, "Der tiefe Schlaf", "🌊", "de")
assert os.path.exists(png)

# 3. Text: deutscher Titel mit Format, Kapitel ab 0:00, Quellen, Hinweis auf künstliche Stimme, Kategorie Bildung
meta = doku.meta(hs[0], "regen-fenster", 60, [(0, "Eins", 7), (7, "Zwei", 8), (15, "Drei", 9)])
assert meta["title"] == hs[0]["title"] + " | Doku zum Einschlafen 🌙" and len(meta["title"]) <= 100, meta["title"]
d = meta["description"]
assert "\nKapitel:\n0:00 Eins\n7:00 Zwei\n15:00 Drei\n24:00 Nur noch" in d, d
assert "Quellen: " in d and doku.DISCLOSURE in d and "künstlichen Stimme" in d and "1 Stunde insgesamt" in d, d
assert meta["language"] == "de" and meta["category"] == "27" and "doku zum einschlafen" in meta["tags"]
assert sum(len(t) + 3 for t in meta["tags"]) <= 480
tm = doku.teaser_meta(hs[0], 120, "abc")
assert "youtu" not in tm["description"] and "auf dem Kanal" in tm["description"] and "2 Stunden" in tm["description"] and tm["language"] == "de"

# 4. Sendeplan: Doku-Modus genau 1 am Tag ab 18 Uhr, alter Modus wie vorher
assert entspannung.slots({"relax_mode": "doku", "relax_per_day": 3}) == [18]
assert entspannung.slots({"relax_mode": "doku", "relax_doku_hour": 20}) == [20]
assert entspannung.slots({"relax_mode": "alt", "relax_per_day": 2, "relax_hour": 17}) == [6, 17]
rows = entspannung.learn_rows([{"idea": "regen-fenster", "doku": "x", "at": "2026-11-20", "views": 50}])["inhalt"]
assert rows[0]["key"] == "Doku" and rows[0]["n"] == 1, rows

# 5. Server: Kanal nicht bestätigt -> nichts bauen, Hinweis; kein neues Skript -> Hinweis; Übersicht zeigt die Dokus
import server  # noqa: E402
import store  # noqa: E402
import yt  # noqa: E402

store.save_config(relax_token="x", relax_mode="doku")
built = []
entspannung_build = entspannung.build
entspannung.build = lambda *a, **k: built.append(k) or {}
yt.upload_states = lambda c, ids: {}
yt.long_uploads_status = lambda c: "eligible"
assert server.post_relax() is False and not built
info = store.read("relax.json", {})
assert info["verify"] and "youtube.com/verify" in info["notice"] and "Doku" in info["notice"], info
assert store.state().get("relax_tried")
yt.long_uploads_status = lambda c: "allowed"
store.write("relax.json", {"uploads": [{"video_id": f"v{k}", "title": "x", "at": "2026-11-29", "doku": i, "ok": True}
                                       for k, i in enumerate(ids)]})
assert server.post_relax() is False and not built
assert "Keine neue Doku" in store.read("relax.json", {})["notice"]
store.write("relax.json", {"uploads": []})
ov = store.relax_overview(store.config(), store.state())
assert ov["mode"] == "doku" and ov["per_day"] == 1 and ov["plan"][0]["title"] == doku.title(hs[0]) and ov["doku_open"] == len(hs), ov["plan"]
entspannung.build = entspannung_build

print("doku ok")
