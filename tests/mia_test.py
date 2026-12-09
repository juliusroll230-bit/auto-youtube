"""Mia-Bereich: Status vom Mia-PC, Ampel, Affiliate-Zählung, Einstellungen. Ohne Netz (Abrufe ersetzt)."""
import datetime as dt
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import mia  # noqa: E402
import store  # noqa: E402

store.init()
now = dt.datetime(2026, 12, 8, 17, 0, tzinfo=store.now().tzinfo)

# 1. Nicht eingerichtet: grau, kein Abruf
d = mia.summary()
assert d["ampel"] == "off" and not d["configured"], d

# 2. Einstellungen säubern
ms = mia.save("http://192.168.178.50/", "https://www.twitch.tv/MiaTest")
assert ms == {"host": "192.168.178.50:12400", "twitch": "miatest"}, ms
try:
    mia.save("rm -rf /", None)
    raise AssertionError("kaputte Adresse angenommen")
except ValueError:
    pass

SHOW = {"ok": True, "mia_verbunden": True, "gehirn": True, "modell": "gemma3:1b", "name": "Mia-Quiz", "naechstes_in": 300,
        "top": [["Lea", 7], ["Max", 3]], "sendezeit": [16, 22]}
mia.fetch_show = lambda host: dict(SHOW)
mia.fetch_twitch = lambda ch: {"live": True, "uptime": "1 hour", "zuschauer": 4, "follower": 12}

# 3. Alles läuft
d = mia.refresh(now)
assert d["ampel"] == "ok" and d["live"] and d["zuschauer"] == 4 and d["spiel"] == "Mia-Quiz", d
assert [c["ok"] for c in d["checks"]] == [True, True, True, True], d["checks"]
aff = {a["key"]: a for a in d["affiliate"]}
assert aff["follower"]["ist"] == 12 and not aff["follower"]["ok"]
assert aff["tage"]["ist"] == 1, aff

# 4. Gehirn aus in der Sendezeit: rot mit Grund
mia.fetch_show = lambda host: dict(SHOW, gehirn=False)
d = mia.refresh(now)
assert d["ampel"] == "err" and "Gehirn" in d["satz"], d["satz"]

# 5. Mia läuft, Stream nicht live: gelb
mia.fetch_show = lambda host: dict(SHOW)
mia.fetch_twitch = lambda ch: {"live": False, "zuschauer": 0, "follower": 12}
d = mia.refresh(now)
assert d["ampel"] == "warn", d

# 6. Mia-PC aus außerhalb der Sendezeit: grau („schläft“), nicht rot
mia.fetch_show = lambda host: None
d = mia.refresh(now.replace(hour=3))
assert d["ampel"] == "off" and "schläft" in d["satz"], d

# 7. Sendezeit über Mitternacht
assert mia.in_sendezeit({"sendezeit": [20, 2]}, now.replace(hour=1))
assert not mia.in_sendezeit({"sendezeit": [20, 2]}, now.replace(hour=12))

# 8. Affiliate: 7 Tage mit je 75 Min und 3 Zuschauern = alles außer Follower erfüllt
saved = {}
for i in range(7):
    t = now - dt.timedelta(days=i)
    for _ in range(15):
        mia.record(saved, {"live": True, "zuschauer": 3}, t, 5)
aff = {a["key"]: a for a in mia.affiliate(saved, 50, now)}
assert all(a["ok"] for a in aff.values()), aff
# alte Tage fallen raus
mia.record(saved, {"live": False}, now + dt.timedelta(days=40), 0)
assert not saved["tage"], saved
print("mia_test ok")
