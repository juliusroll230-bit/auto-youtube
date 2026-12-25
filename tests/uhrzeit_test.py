"""Der Server läuft in einem Container ohne Zeitzone (Weltzeit). Sendezeiten, Wochentage und Uhrzeiten in Texten müssen trotzdem deutsche Zeit sein."""
import datetime as dt
import os
import sys
import tempfile
import time

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["TZ"] = "UTC"
time.tzset()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import store  # noqa: E402
import durchblick_inbox as di  # noqa: E402

store.init()
zeit = lambda t: dt.datetime.fromtimestamp(t, store.TZ)  # noqa: E731
t = lambda *a: dt.datetime(*a, tzinfo=store.TZ).timestamp()  # noqa: E731

# 1. Sendeplätze in deutscher Zeit, im Winter und im Sommer, auch rund um Mitternacht
assert zeit(di.next_slot(t(2026, 12, 25, 9, 0), (10, 16))) == dt.datetime(2026, 12, 25, 10, tzinfo=store.TZ)
assert zeit(di.next_slot(t(2027, 7, 1, 9, 0), (10, 16))) == dt.datetime(2027, 7, 1, 10, tzinfo=store.TZ)
assert zeit(di.next_slot(t(2026, 12, 26, 0, 30), (17,), (5,))) == dt.datetime(2026, 12, 26, 17, tzinfo=store.TZ), "Samstag 0:30 Uhr ist Samstag, nicht Freitag"
import pc_status  # noqa: E402
assert "17:00" in pc_status._wann(t(2026, 12, 26, 17, 0), t(2026, 12, 26, 9, 0))

# 2. Was noch in Weltzeit geplant war, rückt auf die richtige Stunde. Richtige Zeiten und Hochgeladenes bleiben
store.write(di.STATE_FILE, {
    "reich-0001": {"status": "geplant", "zeit": t(2026, 12, 26, 18, 0), "kanal": "reich"},
    "kugeln-0009": {"status": "geplant", "zeit": t(2026, 12, 25, 17, 0), "kanal": "kugeln"},
    "kugeln-0010": {"status": "geplant", "zeit": t(2026, 12, 25, 19, 0), "kanal": "kugeln"},
    "nische-sommer": {"status": "geplant", "zeit": t(2027, 7, 1, 16, 0), "kanal": "nische"},
    "kugeln-0001": {"status": "hochgeladen", "zeit": t(2026, 12, 24, 17, 0), "kanal": "kugeln"},
    "alt": {"status": "geplant", "zeit": None, "kanal": "stadt"}, "fremd": {"status": "geplant", "zeit": 5.0, "kanal": "gibtsnicht"}})
assert di.uhr_richten() == 3
d = store.read(di.STATE_FILE, {})
assert [zeit(d[n]["zeit"]).hour for n in ("reich-0001", "kugeln-0009", "kugeln-0010", "nische-sommer", "kugeln-0001")] == [17, 16, 19, 14, 17]
assert di.uhr_richten() == 0, "ein zweiter Start ändert nichts"
print("uhrzeit_test: ok")
