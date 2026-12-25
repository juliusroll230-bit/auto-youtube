"""Uploads am Tag: ein Topf für alle Kanäle, Tagesgrenze in Kalifornien, Vorrang vor Clipi, leerer Topf ist kein Fehler am Video (kein Netz)."""
import datetime as dt, json, os, sys, tempfile, time, types
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import store, kontingent as k, durchblick_inbox as di, yt

um = lambda *a: dt.datetime(*a, tzinfo=store.TZ).timestamp()
store.init()

# Der Tag wechselt um Mitternacht in Kalifornien: bei uns um 9 Uhr, in den Wochen zwischen den Uhrumstellungen um 8
abend, frueh = um(2026, 12, 25, 21), um(2026, 12, 26, 8, 59)
for _ in range(3):
    k.zaehlen(abend)
assert k.heute(abend) == 3 and k.heute(frueh) == 3 and k.heute(frueh + 120) == 0
assert k.neu_um(abend) == um(2026, 12, 26, 9) == k.neu_um(frueh) and k.neu_um(frueh + 120) == um(2026, 12, 27, 9)
assert k.neu_um(um(2027, 3, 20, 12)) == um(2027, 3, 21, 8) and k.neu_um(um(2027, 7, 1, 12)) == um(2027, 7, 2, 9)
assert k.stand(abend) == {"heute": 3, "von": 100, "voll": False, "neu": "09:00"}
k.zaehlen(abend, voll=True)
assert k.stand(abend)["voll"] and k.heute(abend) == 3 and not k.stand(frueh + 120)["voll"], "voll zählt nicht als Upload und gilt nur für diesen Tag"
print("topf ok")

# Clipi lässt allen anderen ihre Plätze: geplante Videos bis 9 Uhr und der englische Kanal
store.write(k.DATEI, {})
cfg = {"post_hours": [12, 15, 16, 17, 18], "firma_on": False}
jetzt = dt.datetime(2026, 12, 25, 11, 0, tzinfo=store.TZ)
frei = store.clipi_room(cfg, {"uploads": []}, jetzt)
plan = {f"kugeln-{i}": {"status": "geplant", "kanal": "kugeln", "zeit": um(2026, 12, 25, 13 + i)} for i in range(5)}
plan["spaeter"] = {"status": "geplant", "kanal": "kugeln", "zeit": um(2026, 12, 26, 13)}
plan["schon"] = {"status": "hochgeladen", "kanal": "kugeln", "zeit": um(2026, 12, 25, 10)}
store.write(di.STATE_FILE, plan)
assert store.clipi_room(cfg, {"uploads": []}, jetzt) == frei - 5
assert store.clipi_room({**cfg, "en_token": "x", "en_hours": [9, 21]}, {"uploads": []}, jetzt) == frei - 6
for _ in range(80):
    k.zaehlen(jetzt.timestamp())
assert store.clipi_room(cfg, {"uploads": []}, jetzt) == frei - 5 - 80, "auch Uploads, die nicht im Verlauf des Hauptkanals stehen"
k.zaehlen(jetzt.timestamp(), voll=True)
assert store.clipi_room(cfg, {"uploads": []}, jetzt) == 0
print("vorrang ok")

# yt.upload zählt jeden Versuch. Sagt YouTube „voll“, ist der Topf für heute zu, ein Limit nur dieses Kanals macht ihn nicht zu
store.write(k.DATEI, {})
fehler = [None]
class Anfrage:
    def next_chunk(self):
        if fehler[0]:
            raise RuntimeError(fehler[0])
        return None, {"id": "abc"}
echt = yt.client
yt.client = lambda cfg: types.SimpleNamespace(videos=lambda: types.SimpleNamespace(insert=lambda **kw: Anfrage()))
sys.modules.setdefault("googleapiclient", types.ModuleType("googleapiclient"))
sys.modules["googleapiclient.http"] = types.SimpleNamespace(MediaFileUpload=lambda *a, **kw: None)
spec = {"title": "Test", "description": "Text", "tags": []}
assert yt.upload({}, "v.mp4", spec) == "abc" and k.heute() == 1
def geht_nicht(text):
    fehler[0] = text
    try:
        yt.upload({}, "v.mp4", spec)
    except RuntimeError:
        return
    raise AssertionError("der Fehler muss weitergehen")
geht_nicht("uploadLimitExceeded")
assert k.heute() == 2 and not k.stand()["voll"]
geht_nicht("quotaExceeded")
assert k.heute() == 3 and k.stand()["voll"]
schreiben, store.write = store.write, lambda *a, **kw: 1 / 0      # Zähler kaputt: hochgeladen wird trotzdem
fehler[0] = None
assert yt.upload({}, "v.mp4", spec) == "abc"
store.write = schreiben
print("zaehlen ok")

# Leerer Topf: das Video bleibt geplant, kommt nach 9 Uhr dran und verliert keinen seiner drei Versuche
store.write(di.STATE_FILE, {})
for n in ("kugeln-1", "schief-1"):
    di.store_file(n, "mp4", b"x"), di.store_file(n, "json", json.dumps({"datei": n, "kanal": n.split("-")[0], "titel": n}).encode())
def dran(zeit):
    store.write(di.STATE_FILE, {n: {"status": "geplant", "zeit": zeit, "kanal": n.split("-")[0]} for n in ("kugeln-1", "schief-1")})
nacht = um(2026, 12, 25, 21, 1)
dran(nacht - 60)
def nimmt_nichts(kanal, spec, path):
    raise RuntimeError("HttpError 403 … quotaExceeded")
for _ in range(5):
    assert di.upload_due(nimmt_nichts, now=nacht, zugang_da=lambda kanal: True) == []
for n in ("kugeln-1", "schief-1"):
    v = di.state_of(n)
    assert v["status"] == "geplant" and v["zeit"] >= k.neu_um(nacht) and not v.get("versuche") and "heute nichts mehr" in v["fehler"], v
for stunde, name in ((10, "kugeln-1"), (15, "schief-1")):      # am nächsten Tag auf dem ersten freien Platz ihres Kanals
    assert di.upload_due(lambda *a: "id", now=um(2026, 12, 26, stunde, 1), zugang_da=lambda kanal: True) == [name]
    assert di.state_of(name)["fehler"] is None
def kaputt(kanal, spec, path):
    raise RuntimeError("Datei kaputt")
dran(nacht - 60)
di.upload_due(kaputt, now=nacht, zugang_da=lambda kanal: True)
assert di.state_of("kugeln-1")["versuche"] == 1, "ein echter Fehler zählt weiter"
yt.client = echt
print("ok")
