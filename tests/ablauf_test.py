"""Ablauf-Übersicht wie n8n (ablauf.py): Bahnen, Status je Station, „Hier hakt es“, Video-Spur. Ohne Netz."""
import datetime as dt
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import ablauf  # noqa: E402
import store  # noqa: E402

now = dt.datetime(2026, 12, 12, 14, 0)

# 1. Leeres Dashboard: nichts stürzt ab, alle Bahnen da, fehlende Skripte und Verbindung haken
empty = ablauf.build({}, now)
names = [l["id"] for l in empty["lanes"]]
assert names[:2] == ["haupt", "clipi"] and "mia" in names, names
assert any(h["station"] == "Skripte" and h["status"] == "err" for h in empty["haken"]), empty["haken"]
assert empty["haken"][0]["status"] == "err", "Fehler stehen vor Warnungen"

# 2. Gesunder Hauptkanal
agents = [{"id": "autor", "state": "aktiv"}, {"id": "studio", "state": "arbeitet", "task": "Rendert Video #12"},
          {"id": "publisher", "state": "aktiv", "next_run": "2026-12-12T15:00:00"}, {"id": "analyst", "state": "aktiv"}]
posted = [{"title": "A", "posted_at": "2026-12-12T12:00:00", "video_id": "a", "look": {"pruefung": {"status": "ok", "issues": []}}},
          {"title": "B", "posted_at": "2026-12-12T13:00:00", "video_id": "b", "look": {"pruefung": {"status": "fehler", "issues": ["Ton fehlt"]}}}]
d = {"agents": agents, "queue": [{"title": "Q%d" % i, "ready": i < 2} for i in range(8)], "slots": [12, 15, 16, 17, 18],
     "connected": True, "channel": {"title": "60 Sekunden Wissen", "subscribers": 250}, "posted": posted,
     "stats_updated_at": "2026-12-12T13:40:00",
     "mia": {"configured": True, "in_sendezeit": True, "checks": [{"name": "Mia-PC erreichbar", "ok": False, "info": "keine Antwort"}]},
     "relax_channel": {"connected": True, "on": True, "doku_open": 5, "slots": [13, 19], "uploads": [], "name": "Bohne erklärt"},
     "en": {"connected": False, "on": True, "waiting": 3}}
a = ablauf.build(d, now)
main = {n["id"]: n for n in a["lanes"][0]["nodes"]}
assert main["skript"]["status"] == "ok", main["skript"]
assert main["render"]["status"] == "work" and "Rendert" in main["render"]["info"], main["render"]
assert main["pruefung"]["status"] == "err" and "Ton fehlt" in main["pruefung"]["info"], main["pruefung"]
assert main["upload"]["status"] == "ok" and main["upload"]["value"] == "2 von 5 heute", main["upload"]
assert "15:00" in main["upload"]["info"], main["upload"]
assert main["kanal"]["value"] == "250 Abos", main["kanal"]
assert main["lernen"]["status"] == "ok", main["lernen"]
mia = {n["id"]: n for n in next(l for l in a["lanes"] if l["id"] == "mia")["nodes"]}
assert mia["pc"]["status"] == "err", mia["pc"]
assert any(h["lane"] == "Mia" for h in a["haken"]), a["haken"]
wissen = next(l for l in a["lanes"] if l["id"] == "wissen")
assert wissen["name"] == "Bohne erklärt" and wissen["status"] in ("ok", "work"), wissen

# 3. Video-Spur: letzte Uploads oben, dann die nächsten; das erste nicht fertige wird gerade gerendert
tr = a["track"]
assert tr[0]["title"] == "B" and tr[0]["steps"][2] == "err", tr[0]
first_q = next(r for r in tr if not r["done"])
assert first_q["steps"][1] == "ok", first_q   # Q0 ist schon fertig
assert a["total"] == sum(len(l["nodes"]) for l in a["lanes"])

# 4. Eine kaputte Bahn macht die Übersicht nicht leer
bad = ablauf.build({"clipi": "kaputt"}, now)
assert len(bad["lanes"]) == 8 and bad["lanes"][1]["nodes"][0]["status"] == "warn", bad["lanes"]

# 5. Echtes store.dashboard mit leerem Datenordner
store.init()
dash = store.dashboard({"mia": {}})
out = ablauf.build(dash, store.now())
assert out["lanes"] and out["total"] > 10, out

# 6. Kanal-Liste für Startseite und Seitenleiste (17.12.2026): jeder Kanal mit Ampel und Zahlen, Pixel Body eigene Bahn
d6 = {"connected": True, "channel": {"title": "60 Sekunden Wissen", "subscribers": 250, "views": 99, "thumbnail": "x.jpg"},
      "history": [{"at": "2026-12-17T10:00", "views": 5000, "subs": 250}],
      "clip_channel": {"connected": True, "channel": {"title": "Clipi", "subscribers": 40, "views": 1200}},
      "relax_channel": {"connected": True, "name": "Pixelkörper", "channel": {"title": "Pixelkörper", "subscribers": 3, "views": 80},
                        "pxen": {"connected": False, "expired": True, "name": "Pixel Body", "uploads": 2}},
      "mia": {"configured": True, "follower": 12, "checks": [], "in_sendezeit": False}}
k6 = ablauf.build(d6, now)
ch6 = {c["id"]: c for c in k6["kanaele"]}
assert ch6["haupt"]["views"] == 5000 and ch6["haupt"]["subs"] == 250 and ch6["haupt"]["avatar"] == "x.jpg", ch6["haupt"]
assert ch6["clipi"]["views"] == 1200 and ch6["wissen"]["name"] == "Pixelkörper", ch6
assert ch6["pxen"]["status"] == "err" and ch6["pxen"]["expired"] and ch6["pxen"]["info"], ch6["pxen"]
assert ch6["mia"]["youtube"] is False and ch6["mia"]["subs"] == 12, ch6["mia"]
assert [c["id"] for c in k6["kanaele"] if not c.get("geplant")] == ["haupt", "clipi", "wissen", "pxen", "durchblick", "mia", "ki", "stimmen"], k6["kanaele"]
# Die vier geplanten Pixel-Kanäle stehen grau dabei (Plan 19.12.2026), ohne Zahlen und ohne Fehler
geplant = [c for c in k6["kanaele"] if c.get("geplant")]
assert [c["id"] for c in geplant] == ["natur", "nature", "gebaut", "built"], geplant
assert all(c["status"] == "off" and c["views"] is None and not c["connected"] for c in geplant), geplant
# Ein verbundener Plan-Kanal (xk) ist kein „geplant“ mehr, zeigt Name und Zahlen und die Bahn „Neue Kanäle“ wird grün
d7 = dict(d6, xk={"natur": {"connected": True, "expired": False, "channel": {"title": "Natur-Pixel", "subscribers": "5", "views": "40"}}})
k7 = ablauf.build(d7, now)
if True:
    nat = next(c for c in k7["kanaele"] if c["id"] == "natur")
    assert nat["connected"] and not nat.get("geplant") and nat["status"] == "ok" and nat["subs"] == 5, nat
    assert [c["id"] for c in k7["kanaele"] if c.get("geplant")] == ["nature", "gebaut", "built"], k7["kanaele"]
assert any(l["id"] == "plan" and len(l["nodes"]) == 4 for l in k6["lanes"]), k6["lanes"]

# 7. Verlauf merkt sich alle Kanäle (Summe auf der Startseite)
store.record_history(10, 2, clip={"views": 5, "subscribers": 1}, chans={"wissen": {"views": 7, "subscribers": 3}, "en": None})
pt = store.read("history.json", [])[-1]
assert pt["ch"] == {"wissen": [7, 3]} and pt["clip_views"] == 5, pt
print("ablauf_test ok")

# 5. Baukasten (18.12.2026): Fluss je Station und die Bahn „Mehr in der Zentrale“
fl = {n["id"]: n for n in a["lanes"][0]["nodes"]}
assert fl["skript"]["fluss"] == 4 and fl["skript"]["was"] == "Skripte", fl["skript"]   # 6 Skripte ohne Video, gedeckelt auf 4
assert fl["render"]["fluss"] == 2 and fl["upload"]["fluss"] == 2, (fl["render"], fl["upload"])
assert all(0 <= n["fluss"] <= 4 for l in a["lanes"] for n in l["nodes"]), "Fluss immer 0 bis 4"
mehr = next(l for l in a["lanes"] if l["id"] == "mehr")
assert [n["id"] for n in mehr["nodes"]] == ["thumbs", "kommentare", "community", "geld"], mehr
d2 = dict(d, thumbs={"status": {"ok": False, "reason": "verify"}, "missing": 3}, community={"posts": [{"done": None}, {"done": "x"}]},
          money={"payouts": [{}, {}]}, comments={"access": "zugang", "today": 0})
mehr2 = {n["id"]: n for n in next(l for l in ablauf.build(d2, now)["lanes"] if l["id"] == "mehr")["nodes"]}
assert mehr2["thumbs"]["status"] == "err" and mehr2["community"]["value"] == "1 offen" and mehr2["geld"]["value"] == "2 Zahlungen", mehr2
assert mehr2["kommentare"]["status"] == "warn", mehr2["kommentare"]
assert "Keine Wissen-Skripte" not in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ablauf.py"), encoding="utf-8").read()
print("ablauf baukasten ok")

# 8. Durchblick (20.12.2026): eigene Bahn mit Haiku-Agent, Blender, Stimme, Upload, Kanal; steht nicht mehr in „Neue Kanäle“
dl = next(l for l in k6["lanes"] if l["id"] == "durchblick")
assert [n["id"] for n in dl["nodes"]] == ["agent", "blender", "stimme", "upload", "kanal"], dl
assert dl["nodes"][3]["status"] == "off" and dl["nodes"][4]["status"] == "off", dl
d8 = dict(d6, xk={"durchblick": {"connected": True, "expired": False, "channel": {"title": "Durchblick", "subscribers": "3", "views": "10"}}})
k8 = ablauf.build(d8, now)
dk = next(c for c in k8["kanaele"] if c["id"] == "durchblick")
assert dk["connected"] and dk["subs"] == 3 and not dk.get("geplant"), dk
assert next(l for l in k8["lanes"] if l["id"] == "durchblick")["nodes"][4]["status"] == "ok"
print("ablauf durchblick ok")
