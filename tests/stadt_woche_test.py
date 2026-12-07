"""Stadt-Woche (Julius 06.12.2026): vom 07. bis 13.12. kommen "In dieser Stadt"-Shorts zuerst, sonst läuft der Mix weiter."""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="stadtwoche-test-")

import learn  # noqa: E402
import store  # noqa: E402

store.DATA = os.environ["DATA_DIR"]
for d in ("queue", "ready"):
    os.makedirs(store.path(d), exist_ok=True)
specs = {"0001-erklaer.json": {"niche": "Erklären"}, "0002-horror.json": {"niche": "Horror", "format": "stadt"},
         "0003-witz.json": {"niche": "Witz", "format": "stadt"}, "0004-fakten.json": {"niche": "Fakten"},
         "0005-witz.json": {"niche": "Witz", "format": "stadt"}}
for name, extra in specs.items():
    with open(store.path("queue", name), "w", encoding="utf-8") as f:
        json.dump({"slug": name[5:-5], "title": name, "segments": [{"text": "a"}], **extra}, f)
for name in ("0001-erklaer.json", "0005-witz.json"):   # Vorrat: erst ein normaler, dann ein Stadt-Short
    video = store.path("ready", name[:-5] + ".mp4"); open(video, "wb").write(b"x")
    with open(store.path("ready", "2026-" + name), "w", encoding="utf-8") as f:
        json.dump({"file": name, "video": video, "spec": json.load(open(store.path("queue", name)))}, f)

assert learn.stadt_woche(dt.date(2026, 12, 7)) and learn.stadt_woche(dt.date(2026, 12, 13))
assert not learn.stadt_woche(dt.date(2026, 12, 6)) and not learn.stadt_woche(dt.date(2026, 12, 14))
assert learn.is_stadt({"format": "stadt", "niche": "Witz"}) and not learn.is_stadt({"format": "stadt", "niche": "Horror"})

real_now = store.now
names = lambda: [os.path.basename(f) for f, _ in store.planned_queue(posted=[])]  # noqa: E731
store.now = lambda: dt.datetime(2026, 12, 8, 10)
q = names()
assert q[0] == "0005-witz.json" and "0002-horror.json" not in q, q   # fertiger Stadt-Short zuerst, Horror bleibt pausiert
todo = [os.path.basename(f) for f, _ in store.planned_queue(posted=[], with_ready=False)]   # was als Nächstes gerendert wird
assert todo == ["0003-witz.json", "0004-fakten.json"], todo   # Stadt zuerst, der Rest läuft weiter
assert [i["file"] for i in store.ready_items()][0] == "0005-witz.json"
for k in range(5):   # Vorrat voll mit normalen Shorts: Stadt wartet noch, also nicht voll
    v = store.path("ready", f"x{k}.mp4"); open(v, "wb").write(b"x")
    with open(store.path("ready", f"2026-x{k}-0001-erklaer.json"), "w", encoding="utf-8") as f:
        json.dump({"file": "0001-erklaer.json", "video": v, "spec": {"niche": "Erklären"}}, f)
assert len(store.ready_items()) >= store.READY_MAX and not store.ready_full()
os.remove(store.path("queue", "0003-witz.json"))   # kein Stadt-Skript mehr übrig: wieder normale Grenze
assert store.ready_full()

store.now = lambda: dt.datetime(2026, 12, 14, 10)   # nach der Woche: normale Reihenfolge
assert [i["file"] for i in store.ready_items()][0] == "0001-erklaer.json"
# Englischer Kanal: in der Woche die „In this town“-Skripte zuerst, Blockwelt im Comic-Look mit Dopamin-Loop
import en  # noqa: E402
store.now = lambda: dt.datetime(2026, 12, 8, 10, tzinfo=real_now().tzinfo)
empty = {"uploads": [], "done": [], "ready": None, "failed": []}
name, spec = en.next_script(empty)
assert learn.is_stadt(spec) and spec["welt"] == "block", name
look = en.choose_look(spec, empty)
assert look["kino"] == learn.STIL_FEST and look["stimme"] == "english", look
assert "kino" not in en.choose_look({"welt": "flach"}, empty)
store.now = lambda: dt.datetime(2026, 12, 20, 10, tzinfo=real_now().tzinfo)
assert not learn.is_stadt(en.next_script(empty)[1])   # danach wieder der Reihe nach
cfg = store.config()   # 10 Sendeplätze am Tag in der Woche, bis Sonntag 20 Uhr, danach wieder die Config
assert store.hours_for(cfg, dt.datetime(2026, 12, 13, 9)) == list(range(11, 21))
assert store.hours_for(cfg, dt.date(2026, 12, 14)) == cfg["post_hours"]
assert store.shorts_cap(cfg, dt.datetime(2026, 12, 9, 12)) == 10 and store.shorts_cap(cfg, dt.datetime(2026, 12, 15, 12)) == 5
store.now = lambda: dt.datetime(2026, 12, 9, 12)
assert store.block_share(cfg) == 1.0
store.now = real_now
# Lange Stadt-Geschichten (06.12. spät): eigene Grenzen, schnellere Stimme, Takt-Prüfung
import glob  # noqa: E402
import cartoon  # noqa: E402
import hookcheck  # noqa: E402
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
stadt = [f for f in sorted(glob.glob(os.path.join(root, "seed", "045[1-7]-*.json")) + glob.glob(os.path.join(root, "seed-en", "00*.json")))
         if json.load(open(f, encoding="utf-8")).get("format") == "stadt"]
assert len(stadt) >= 14, stadt
for f in stadt:
    sp = json.load(open(f, encoding="utf-8"))
    assert not cartoon.validate(sp), (f, cartoon.validate(sp))
    assert cartoon.stadt_story(sp) and sp.get("ende") == "loop", f
    assert (sp.get("figur") or {}).get("farbe") == "blau", f
    assert not hookcheck.stadt_tips(sp), (f, hookcheck.stadt_tips(sp))
long_bad = {"format": "stadt", "segments": [{"text": "wort " * 30, "szene": {"typ": "figur"}}] * 9}
assert any("240" in e for e in cartoon.validate(long_bad))
assert not cartoon.stadt_story({"format": "stadt", "laenge": "lang"})
assert hookcheck.stadt_tips({"format": "stadt", "segments": [{"text": "In dieser Stadt lacht niemand."}]})
print("stadt woche ok")
