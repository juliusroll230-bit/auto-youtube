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
for menge, soll in ((8, "warn"), (2, "err")):   # Abholen hakt: gelb, solange genug Skripte da sind, sonst rot
    hakt = {**d, "queue": d["queue"][:menge], "agents": [{"id": "autor", "state": "fehler", "error": "HTTP Error 403: rate limit exceeded"}] + agents[1:]}
    assert ablauf.build(hakt, now)["lanes"][0]["nodes"][0]["status"] == soll, menge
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
assert a["total"] == sum(len(l["nodes"]) for l in a["lanes"]) - len(ablauf.ALTE_KANAELE)

# 4. Eine kaputte Bahn macht die Übersicht nicht leer
bad = ablauf.build({"clipi": "kaputt"}, now)
assert len(bad["lanes"]) == 17 and bad["lanes"][1]["nodes"][0]["status"] == "warn", bad["lanes"]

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
assert [c["id"] for c in k6["kanaele"] if not c.get("geplant")] == ["rechner", "haupt", "clipi", "wissen", "pxen", "durchblick", "kugeln", "stadt", "nische", "technik", "schief", "reich", "rich", "kindheit", "mia", "ki", "stimmen"], k6["kanaele"]
# 22.12.2026: Nature- und Bau-Kanäle sind raus, keine leere Bahn „Neue Kanäle“ mehr
assert not [c for c in k6["kanaele"] if c.get("geplant")] and not any(l["id"] == "plan" for l in k6["lanes"]), k6["kanaele"]
assert not {"natur", "nature", "gebaut", "built"} & ({c["id"] for c in k6["kanaele"]} | {p[0] for p in ablauf.PLAN_CHANNELS} | set(__import__("ki").PLUGGABLE))
# 23.12.2026: Die alten bleiben zum Nachsehen da, mit Grund, zählen aber nicht mit und lassen sich weder verbinden noch bespielen
alt = {a["id"]: a for a in k6["alte"]}
assert list(alt) == ["natur", "nature", "gebaut", "built"] and all("nicht funktioniert" in a["grund"] and a["views"] is None for a in alt.values()), alt
altl = next(l for l in k6["lanes"] if l["id"] == "alt")
assert altl["status"] == "off" and k6["total"] == sum(len(l["nodes"]) for l in k6["lanes"]) - 4 and not [h for h in k6["haken"] if h["lane"] == "Alte Kanäle"], altl
assert not set(alt) & set(__import__("durchblick_inbox").KANAELE)
ka = ablauf.build(dict(d6, xk={"natur": {"connected": True, "expired": True, "channel": {"title": "Natur", "subscribers": "2", "views": "31", "videos": "4"}}}), now)
assert ka["alte"][0]["subs"] == 2 and ka["alte"][0]["views"] == 31 and [h for h in ka["haken"]] == [h for h in k6["haken"]], ka["alte"][0]
# 24.12.2026: Mia ausgeblendet (config mia_on aus): keine Bahn, kein Kanal, auch kein Fehler
ohne = ablauf.build(dict(d6, mia={"aus": True}), now)
assert not [l for l in ohne["lanes"] if l["id"] == "mia"] and not [c for c in ohne["kanaele"] if c["id"] == "mia"], ohne["kanaele"]
assert store.DEFAULT_CONFIG["mia_on"] is False and dash["mia_on"] is False
# Neue Kanäle zeigen unser Profilbild statt des alten von YouTube, fremde Namen führen nie zu einer Datei
neu = {c["id"]: c for c in ablauf.build(dict(d6, xk={"reich": {"connected": True, "channel": {"title": "Alt", "thumbnail": "alt.jpg"}}}), now)["kanaele"]}
assert all(neu[i]["avatar"] == f"api/pc/profil?id={i}" for i in ("durchblick", "kugeln", "stadt", "nische", "technik", "schief", "reich", "rich", "kindheit")), neu["reich"]
assert neu["reich"]["yt_alt"] == "Alt" and not neu["rich"]["yt_alt"] and not neu["haupt"]["yt_alt"], neu["reich"]   # Hinweis, bis der Name auf YouTube stimmt
assert neu["haupt"]["avatar"] == "x.jpg" and ablauf.profil_pfad("../../ki") is None and ablauf.profil_pfad("haupt") is None
# KI-Team ausgeschaltet: grau statt des Fehlers vom letzten Lauf
kid = {"keys": [{"id": "k"}], "active": 1, "settings": {"on": False}, "team": [{"id": "analyst", "name": "A"}, {"id": "chef", "name": "Chef"}],
       "last": {"at": "2026-12-12T07:00:00", "results": [{"agent": "analyst", "ok": False, "text": "Leere Antwort."}]}}
kil = next(l for l in ablauf.build(dict(d6, ki=kid), now)["lanes"] if l["id"] == "ki")
assert kil["status"] == "off" and all(n["status"] == "off" and "ausgeschaltet" in n["info"] for n in kil["nodes"]), kil
assert next(l for l in ablauf.build(dict(d6, ki=dict(kid, settings={"on": True})), now)["lanes"] if l["id"] == "ki")["status"] == "warn"
# Ein verbundener PC-Kanal zeigt Name und Zahlen
k7 = ablauf.build(dict(d6, xk={"kugeln": {"connected": True, "expired": False, "channel": {"title": "Kugel-Mühle", "subscribers": "5", "views": "40"}}},
                       pc=[{"id": "kugeln", "geplant": 2, "slots": [12, 17]}]), now)
ku = next(c for c in k7["kanaele"] if c["id"] == "kugeln")
assert ku["connected"] and ku["status"] == "ok" and ku["subs"] == 5, ku
# In this town läuft ohne eigenen Kanal auf Tiny Town Tales; pausiert ist grau, Fehler rot
sl = {l["id"]: {n["id"]: n for n in l["nodes"]} for l in ablauf.build(dict(d6, en={"connected": True, "channel": {"title": "Tiny Town Tales"}},
      pc=[{"id": "stadt", "ersatz": True, "geplant": 1, "slots": [18]}, {"id": "nische", "pause": True, "hochgeladen": 1}, {"id": "kugeln", "fehler": 1}]), now)["lanes"]}
assert sl["stadt"]["kanal"]["status"] == "ok" and "Tiny Town Tales" in sl["stadt"]["kanal"]["info"], sl["stadt"]
assert sl["nische"]["upload"]["status"] == "off" and sl["kugeln"]["upload"]["status"] == "err", sl
assert sl["stadt"]["kanal"]["value"] == "Ersatz-Kanal", "kein „nicht verbunden“, solange Tiny Town Tales einspringt"
# 24.12.2026 (Julius: „warum ist das grau“): Skripte liegen bereit, der PC baut gerade etwas anderes -> kein Grau, sondern „wartet auf den PC“
def pcbahn(live, **k):
    d7 = dict(d6, en={"connected": True, "channel": {"title": "Tiny Town Tales"}}, xk={"nische": {"connected": True, "channel": {"title": "Size Ladder"}}}, pc=[dict({"id": "nische", "slots": [14, 19]}, **k), {"id": "stadt", "ersatz": True, "skripte": 5}],
              pc_status={"da": live, "live": live, "kanal": "kugeln", "titel": "How many balls?", "kanalname": "Marble Mill"} if live else {})
    e = ablauf.build(d7, now)
    return {n["id"]: n for n in next(l for l in e["lanes"] if l["id"] == "nische")["nodes"]}, e
b, e = pcbahn(True, skripte=5)
assert b["agent"]["value"] == "5 Skripte bereit" and b["agent"]["status"] == "ok" and b["blender"]["value"] == "wartet auf den PC" and b["blender"]["status"] == "ok" and b["upload"]["value"] == "wartet auf Videos", b
assert "Marble Mill" in b["blender"]["info"], b["blender"]
assert next(c for c in e["kanaele"] if c["id"] == "stadt")["ueber"] == "Tiny Town Tales" and not next(c for c in e["kanaele"] if c["id"] == "nische")["ueber"]
b, e = pcbahn(True, skripte=1, geplant=2)
assert b["agent"]["value"] == "1 Skript bereit" and b["blender"]["value"] == "dein PC" and b["upload"]["value"] == "2 geplant", b
b, e = pcbahn(True, skripte=0)
assert b["agent"]["status"] == "warn" and b["agent"]["value"] == "keine Skripte" and b["blender"]["value"] == "dein PC", b
b, e = pcbahn(False, skripte=5)
assert b["agent"]["status"] == "ok" and b["blender"]["status"] == "off" and b["upload"]["status"] == "off", b
# 23.12.2026: Schiefstadt baut der Server, ohne PC und ohne Freigabe; Gewinner und Urteil stehen in der Station „Lernen“
gw = {"familie": "schief-0002-x", "titel": "Haus auf dem Rücken", "aufrufe": 12000, "varianten": 0}
bahn = lambda **k: {n["id"]: n for n in next(l for l in ablauf.build(dict(d6, xk={"schief": {"connected": True, "channel": {"title": "Schiefstadt"}}},
      pc=[{"id": "schief", "server": "ps1", "slots": [15, 20], **k}]), now)["lanes"] if l["id"] == "schief")["nodes"]}
sf = bahn(geplant=1, hochgeladen=3, gewinner=[gw], urteil={"stand": "sammelt", "n": 2, "bis": 20, "text": "2 von 20 Videos gezählt."})
assert list(sf) == ["agent", "bauen", "upload", "lernen", "kanal"] and sf["bauen"]["status"] == "ok" and "PC muss dafür nicht" in sf["bauen"]["info"], sf
assert sf["lernen"]["value"] == "1 Gewinner" and "Haus auf dem Rücken" in sf["lernen"]["info"] and sf["lernen"]["status"] == "ok", sf["lernen"]
assert bahn(hochgeladen=22, urteil={"stand": "laeuft_nicht", "n": 21, "bis": 20, "text": "Läuft nicht."})["lernen"]["status"] == "warn"
# Pixelkörper ist umgebaut (23.12.2026): die alte Bahn ist weg und steht bei den alten Kanälen, Pixel Body bleibt, Kindheit ungekürzt ist da
um = ablauf.build(dict(d6, relax_channel=dict(d6["relax_channel"], umgebaut="Kindheit ungekürzt"), xk={"kindheit": {"connected": True, "channel": {"title": "Kindheit ungekürzt"}}},
                       eleven={"has_key": True}, pc=[{"id": "kindheit", "server": "ps1", "lang": True, "woche": 1, "tage": [6], "slots": [17], "geplant": 1}]), now)
ids = [c["id"] for c in um["kanaele"]]
assert "wissen" not in ids and {"pxen", "kindheit"} <= set(ids) and um["alte"][-1]["name"] == "Pixelkörper" and "wissen" not in [l["id"] for l in um["lanes"]], ids
# 24.12.2026: auch Pixel Body ist umgebaut (Size Ladder): keine eigene Bahn mehr, steht bei den alten Kanälen
r6 = d6["relax_channel"]
ub = ablauf.build(dict(d6, relax_channel=dict(r6, umgebaut="Kindheit ungekürzt", pxen=dict(r6["pxen"], umgebaut="3D-Vergleiche"))), now)
assert "pxen" not in [c["id"] for c in ub["kanaele"]] + [l["id"] for l in ub["lanes"]] and [a["name"] for a in ub["alte"][-2:]] == ["Pixelkörper", "Pixel Body"], ub["alte"]
assert "Pixel Body" in {n["id"]: n for n in next(l for l in ub["lanes"] if l["id"] == "nische")["nodes"]}["kanal"]["info"]
kn = {n["id"]: n for n in next(l for l in um["lanes"] if l["id"] == "kindheit")["nodes"]}
assert list(kn) == ["agent", "bauen", "stimme", "upload", "kanal"] and kn["stimme"]["name"] == "Enniah" and kn["agent"]["value"] == "alle 2 Wo.", kn
assert "jeder zweite Sonntag, 17 Uhr" in kn["upload"]["info"], kn["upload"]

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

# 8. Durchblick (20.12.2026): eigene Bahn mit Agent, Blender, Stimme, Freigabe, Upload, Kanal
d6["pc"] = [{"id": "durchblick", "freigabe": True, "slots": [10, 16]}]
dl = {n["id"]: n for n in next(l for l in ablauf.build(d6, now)["lanes"] if l["id"] == "durchblick")["nodes"]}
assert list(dl) == ["agent", "blender", "stimme", "freigabe", "upload", "kanal"], dl
assert dl["upload"]["status"] == "off" and dl["kanal"]["status"] == "off", dl
d8 = dict(d6, xk={"durchblick": {"connected": True, "expired": False, "channel": {"title": "Durchblick", "subscribers": "3", "views": "10"}}},
          pc=[{"id": "durchblick", "freigabe": True, "wartet": 1, "slots": [10, 16]}])
k8 = ablauf.build(d8, now)
dk = next(c for c in k8["kanaele"] if c["id"] == "durchblick")
assert dk["connected"] and dk["subs"] == 3 and not dk.get("geplant"), dk
dl = {n["id"]: n for n in next(l for l in k8["lanes"] if l["id"] == "durchblick")["nodes"]}
assert dl["kanal"]["status"] == "ok" and dl["freigabe"]["status"] == "warn", dl
print("ablauf durchblick ok")
