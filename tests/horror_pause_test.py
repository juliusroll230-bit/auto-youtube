"""Horror pausiert (seit 03.12.2026, Julius' Entscheidung): Horror-Skripte bleiben liegen, auch fertig gerenderte im Vorrat."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="horror-test-")

import learn  # noqa: E402
import store  # noqa: E402

store.DATA = os.environ["DATA_DIR"]
for d in ("queue", "ready"):
    os.makedirs(store.path(d), exist_ok=True)
specs = {"0001-erklaer.json": {"niche": "Erklären"}, "0002-horror.json": {"niche": "Horror", "format": "stadt"},
         "0003-witz.json": {"niche": "Witz", "format": "stadt"}, "0004-fakten.json": {"niche": "Fakten"}}
for name, extra in specs.items():
    with open(store.path("queue", name), "w", encoding="utf-8") as f:
        json.dump({"slug": name[5:-5], "title": name, "segments": [{"text": "a"}], **extra}, f)
# ein schon gerenderter Horror-Short im Vorrat
video = store.path("ready", "0002-horror.mp4")
open(video, "wb").write(b"x")
with open(store.path("ready", "0002-horror.json"), "w", encoding="utf-8") as f:
    json.dump({"file": "0002-horror.json", "video": video, "spec": {"slug": "horror", "niche": "Horror"}}, f)

assert store.DEFAULT_CONFIG["horror_on"] is False
names = lambda: sorted(os.path.basename(f) for f, _ in store.planned_queue(posted=[]))  # noqa: E731
assert names() == ["0001-erklaer.json", "0003-witz.json", "0004-fakten.json"], names()
assert store.ready_items() == []
assert os.path.exists(video), "Vorrats-Video bleibt liegen (nicht löschen)"

store.save_config(horror_on=True)   # Schalter wieder an: alles kommt zurück
assert "0002-horror.json" in names() and [i["file"] for i in store.ready_items()] == ["0002-horror.json"]
store.save_config(horror_on=False)

assert store.paused({"niche": "Horror"}, {"horror_on": False}) and not store.paused({"niche": "Mystery"}, {})
assert learn.video_type({"niche": "Witz", "title": "In dieser Stadt"}) == "Trend-Witz"
assert learn.video_type({"niche": "Fakten", "title": "5 Fakten"}) == "Normal (Fakten)"
print("horror pause ok")
