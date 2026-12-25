"""Was Julius' PC gerade macht: Meldung, Anzeige, Vorschaubild, welches Video in welcher Bahn (kein Netz, kein YouTube)."""
import base64, datetime, io, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server, store, ablauf, pc_status as ps, durchblick_inbox as di
from http.server import ThreadingHTTPServer
from PIL import Image

store.init()
server.PASSWORD = "pw"


def foto(farbe="red", art="JPEG", groesse=(1080, 1920)):
    b = io.BytesIO()
    Image.new("RGB", groesse, farbe).save(b, art)
    return base64.b64encode(b.getvalue()).decode()


def melde(now=None, **d):
    return ps.melden(json.dumps(d).encode(), now)


# noch nie gemeldet
assert ps.zeigen() == {"da": False} and ps.bild_von() is None

# rendert: Prozent, Rest, kleines Vorschaubild
T = time.time()
melde(T, zustand="rendert", kanal="stadt", datei="stadt-0001", titel="In this town\n🌞", bild=50, von=200, sekunden_je_bild=2, vorschau=foto())
z = ps.zeigen(T + 10)
assert z["live"] and z["prozent"] == 25 and z["rest"] == 300 and z["titel"] == "In this town 🌞" and z["kanalname"], z
assert z["vorschau"] == f"api/pc/bild?v={int(T)}"
assert Image.open(ps.bild_von()).size == (270, 480)
assert ps.zeigen(T + ps.LIVE + 1)["live"] is False and ps.zeigen(T + 60)["still"] is False and ps.zeigen(T + ps.STILL + 1)["still"] is True

# gleiches Video ohne neues Bild und ohne Titel: beides bleibt; anderes Video: nie das alte Bild
melde(T + 15, zustand="schneidet", kanal="stadt", datei="stadt-0001", bild=200, von=200)
z = ps.zeigen(T + 16)
assert z["vorschau"] and z["titel"] == "In this town 🌞" and z["prozent"] == 100 and z["rest"] == 0
melde(T + 30, zustand="rendert", kanal="kugeln", datei="kugeln-0007", titel="Mill")
assert ps.zeigen(T + 31)["vorschau"] == "" and ps.zeigen(T + 31)["prozent"] == 0

# kaputte oder fremde Bilder zählen nicht, Unsinn wird abgelehnt oder gekappt
for v in ("kein base64!", base64.b64encode(b"<svg/>").decode(), 7, foto(art="GIF", groesse=(8, 8))):
    melde(T + 31, zustand="rendert", kanal="kugeln", datei="kugeln-0007", vorschau=v)
    assert ps.zeigen(T + 32)["vorschau"] == "", v
for k in (b"", b"[]", b"{}", b"\xff", b'{"zustand": "tanzt"}'):
    try:
        ps.melden(k)
        raise SystemExit(f"angenommen: {k}")
    except ValueError:
        pass
melde(T, zustand="rendert", kanal="../x", datei="../../etc/passwd", bild="viele", von=float("inf"), sekunden_je_bild=-3, titel="x" * 999)
z = ps.zeigen(T + 1)
assert z["kanal"] == "" and z["datei"] == "" and z["von"] == 0 and len(z["titel"]) == 120 and z["prozent"] == 0
assert ps.bild_von("../../etc/passwd") is None and ps.bild_von("gibts-nicht") is None

# fertig: nicht mehr live, das letzte Video bleibt stehen; gesehen() hält den PC wach
melde(T, zustand="rendert", kanal="kugeln", datei="kugeln-0007", titel="Mill", vorschau=foto("blue", "PNG"))
melde(T + 5, zustand="fertig")
z = ps.zeigen(T + 6)
assert not z["live"] and z["titel"] == "Mill" and z["vorschau"] and z["kanal"] == "kugeln"
ps.gesehen(T + ps.STILL + 50)
assert ps.zeigen(T + ps.STILL + 60)["still"] is False and ps.zeigen(T + ps.STILL + 60)["titel"] == "Mill"

# welches Video in welcher Bahn
kan = [{"id": "stadt"}, {"id": "kugeln"}, {"id": "schief"}, {"id": "nische"}, {"id": "durchblick", "freigabe": True}]
jetzt = time.mktime((2026, 12, 24, 12, 0, 0, 0, 0, -1))
for name in ("durchblick-0009", "kugeln-0001", "nische-0001"):
    with open(os.path.join(di.inbox_dir(), name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"name": name, "titel": "Titel " + name, "kanal": name.split("-")[0]}, f)
store.write(di.STATE_FILE, {"kugeln-0001": {"status": "geplant", "kanal": "kugeln", "zeit": jetzt + 7200}, "nische-0001": {"status": "hochgeladen", "kanal": "nische", "hochgeladen": jetzt - 3600}})
v = ps.video_je_kanal(kan, {"live": True, "kanal": "stadt", "zustand": "rendert", "titel": "Town", "prozent": 58, "von": 555, "vorschau": "api/pc/bild?v=1"}, {"kanal": "schief", "titel": "Oben"}, jetzt)
assert v["stadt"]["station"] == "blender" and v["stadt"]["text"] == "58 %" and v["stadt"]["live"]
assert v["schief"] == {"station": "bauen", "titel": "Oben", "bild": "", "text": "wird gebaut", "live": True}
assert v["kugeln"]["station"] == "upload" and v["kugeln"]["text"] == "heute 14:00" and v["kugeln"]["titel"] == "Titel kugeln-0001" and v["kugeln"]["bild"].endswith("name=kugeln-0001")
assert v["nische"]["station"] == "kanal" and v["nische"]["text"] == "online seit 11:00"
assert ps.video_je_kanal(kan, {"live": True, "kanal": "stadt", "zustand": "schickt", "titel": "Town", "prozent": 100, "von": 5, "vorschau": ""}, None, jetzt)["stadt"]["station"] == "upload"
assert ps._wann(jetzt + 86400, jetzt) == "morgen 12:00" and ps._wann(jetzt - 5, jetzt) == "gleich" and ps._wann(jetzt + 3 * 86400, jetzt).startswith("So ")
assert set(x["station"] for x in v.values()) <= {"blender", "bauen", "upload", "kanal", "freigabe"}

# Bild aus einem Video in der Annahmestelle: einmal gebaut, beim Aufräumen mit weg
if shutil.which("ffmpeg"):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=green:s=108x192:d=2", di.video_path("kugeln-0001")], check=True)
    p = ps.bild_von("kugeln-0001")
    assert p and p.endswith(".klein.jpg") and ps.bild_von("kugeln-0001") == p
    # Bilder-Übersicht: hoch 12 Bilder in 2 Reihen, quer 20 in 4, einmal gebaut, beim Aufräumen mit weg
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:d=12:r=10", di.video_path("reich-0001-quer")], check=True)
    b, q = ps.bogen_von("kugeln-0001"), ps.bogen_von("reich-0001-quer")
    assert Image.open(b).size == (1122, 658) and Image.open(q).size == (1236, 570), (Image.open(b).size, Image.open(q).size)
    px = Image.open(b).convert("RGB")
    assert all(px.getpixel((6 + i * 186 + 90, 6 + j * 326 + 200))[1] > 90 for i in range(6) for j in range(2)), "alle zwölf Felder sind gefüllt"
    vorher = os.path.getmtime(b)
    assert ps.bogen_von("kugeln-0001") == b and os.path.getmtime(b) == vorher
    assert ps.bogen_von("../../etc/passwd") is None and ps.bogen_von("gibts-nicht") is None
    open(di.video_path("kaputt-0001-x"), "wb").write(b"kein Video")
    assert ps.bogen_von("kaputt-0001-x") is None and not [n for n in os.listdir(di.inbox_dir()) if n.endswith(".teil")]

# HTTP: Meldung nur mit Schlüssel, Bild nur für Angemeldete
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base, basic = f"http://127.0.0.1:{srv.server_address[1]}", "Basic " + base64.b64encode(b"admin:pw").decode()


def call(path, data=None, **h):
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=h)) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


gut, key = json.dumps({"zustand": "rendert", "kanal": "stadt", "datei": "stadt-0002", "titel": "Zwei", "bild": 1, "von": 4, "vorschau": foto()}).encode(), "Bearer " + di.ensure_key()
assert call("/api/pc/status", gut)[0] == 401 and call("/api/pc/status", gut, Authorization="Bearer falsch")[0] == 401
assert call("/api/pc/status", b"{}", Authorization=key)[0] == 400 and call("/api/pc/status", b"", Authorization=key)[0] == 413
assert call("/api/pc/status", gut, Authorization=key)[0] == 200
assert call("/api/pc/bild")[0] == 401
s, b = call("/api/pc/bild", Authorization=basic)
assert s == 200 and b[:2] == b"\xff\xd8"
assert call("/api/pc/bild?name=..%2f..%2fconfig", Authorization=basic)[0] == 404
assert call("/api/pc/bogen?name=kugeln-0001")[0] == 401 and call("/api/pc/bogen?name=..%2f..%2fconfig", Authorization=basic)[0] == 404
if shutil.which("ffmpeg"):
    s, b = call("/api/pc/bogen?name=kugeln-0001", Authorization=basic)
    assert s == 200 and b[:3] == b"\xff\xd8\xff"
s, b = call("/api/pc/profil?id=technik", Authorization=basic)   # unser Profilbild, klein
assert s == 200 and b[:4] == b"\x89PNG" and len(b) < 80_000, (s, len(b))
assert call("/api/pc/profil?id=technik")[0] == 401
assert call("/api/pc/profil?id=..%2f..%2fweb", Authorization=basic)[0] == 404 and call("/api/pc/profil?id=haupt", Authorization=basic)[0] == 404
s, b = call("/api/dashboard", Authorization=basic)
d = json.loads(b)
assert d["pc_status"]["titel"] == "Zwei" and d["pc_videos"]["stadt"]["live"] and d["ablauf"]["videos"]["stadt"]["text"] == "25 %", d.get("pc_videos")
assert di.ensure_key() not in json.dumps([d["pc_status"], d["pc_videos"], d["ablauf"]])

# Bahn „Dein PC“
bahn = ablauf.rechner_lane({"pc_status": d["pc_status"], "pc": d.get("pc")}, datetime.datetime.now().astimezone())
assert bahn["id"] == "rechner" and [n["id"] for n in bahn["nodes"]][-3:] == ["rendert", "schneidet", "schickt"]
assert next(n for n in bahn["nodes"] if n["id"] == "rendert")["status"] == "work"
assert ablauf.rechner_lane({"pc_status": {"da": False}}, datetime.datetime.now().astimezone())["nodes"][0]["status"] == "off"
print("ok pc_status")
