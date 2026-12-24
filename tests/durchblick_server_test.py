"""Durchblick: Annahme per HTTP, Freigabe in der Zentrale (echter Server auf freiem Port, kein YouTube)."""
import base64, json, os, sys, tempfile, threading, urllib.error, urllib.request
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server, store, durchblick_inbox as di
from http.server import ThreadingHTTPServer

store.init()
server.PASSWORD = "pw"
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"
basic = "Basic " + base64.b64encode(b"admin:pw").decode()


def call(path, data=None, headers=None, method=None):
    req = urllib.request.Request(base + path, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def post_json(path, obj):
    return call(path, json.dumps(obj).encode(), {"Authorization": basic, "Content-Type": "application/json"}, "POST")


# Schlüssel nur für Angemeldete
assert call("/api/durchblick/key", b"{}", {"Content-Type": "application/json"}, "POST")[0] == 401
code, body = post_json("/api/durchblick/key", {})
key = json.loads(body)["key"]
assert code == 200 and len(key) >= 30
assert json.loads(post_json("/api/durchblick/key", {})[1])["key"] == key   # bleibt gleich

boundary = "B"
daten = json.dumps({"kanal": "durchblick", "titel": "Testvideo", "beschreibung": "x", "datei": "test-eins"})
mp = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"daten\"\r\n\r\n{daten}\r\n"
      f"--{boundary}\r\nContent-Disposition: form-data; name=\"video\"; filename=\"v.mp4\"\r\n\r\n").encode() + b"MP4DATA" + f"\r\n--{boundary}--\r\n".encode()
mph = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
assert call("/api/durchblick/inbox", mp, {**mph, "Authorization": "Bearer falsch"}, "POST")[0] == 401
assert call("/api/durchblick/inbox", mp, mph, "POST")[0] == 401
assert call("/api/durchblick/inbox", mp, {**mph, "Authorization": f"Bearer {key}"}, "POST")[0] == 201
assert call("/api/durchblick/inbox", mp, {**mph, "Authorization": f"Bearer {key}"}, "POST")[0] == 409
print("annahme per http ok")

# Liste, Vorschau und Freigabe brauchen das Passwort
assert call("/api/durchblick/liste")[0] == 401
code, body = call("/api/durchblick/liste", headers={"Authorization": basic})
assert code == 200 and json.loads(body)["wartet"][0]["name"] == "test-eins"
assert call("/durchblick/video/test-eins.mp4")[0] == 401
code, body = call("/durchblick/video/test-eins.mp4", headers={"Authorization": basic})
assert code == 200 and body == b"MP4DATA"
assert call("/durchblick/video/..%2Fx.mp4", headers={"Authorization": basic})[0] in (400, 404)
assert post_json("/api/durchblick/freigeben", {"name": "../x"})[0] == 400
assert post_json("/api/durchblick/freigeben", {"name": "test-eins"})[0] == 200
assert di.state_of("test-eins")["status"] == "geplant"
assert json.loads(call("/api/durchblick/liste", headers={"Authorization": basic})[1])["wartet"] == []
print("durchblick server ok")

# Auftritt vom Kugel-Kanal (22.12.2026): Banner, Kanaltext und Wasserzeichen einmal je verbundenem Kanal, bei Fehler höchstens einmal am Tag neu
from PIL import Image
gesetzt = []
server.yt.set_branding = lambda cfg, bild, text, worte, **kw: gesetzt.append((bild, text, worte, kw))
server.yt.set_watermark = lambda cfg, bild: gesetzt.append((bild,))
server.pc_auftritt()
assert gesetzt == [], "ohne verbundenen Kanal passiert nichts"
store.xk_set("kugeln", token={"t": 1})
server.pc_auftritt(); server.pc_auftritt()
assert len(gesetzt) == 2 and gesetzt[0][3] == {"language": "en", "country": "US"}, gesetzt
assert Image.open(gesetzt[0][0]).size == (2560, 1440) and Image.open(gesetzt[1][0]).size == (150, 150)
assert os.path.getsize(gesetzt[0][0]) < 6e6 and os.path.getsize(gesetzt[1][0]) < 1e6, "Grenzen von YouTube"
assert "http" not in gesetzt[0][1] and "@" not in gesetzt[0][1] and "\u2014" not in gesetzt[0][1] and len(gesetzt[0][1]) <= 1000
assert store.config()["xk"]["kugeln"]["auftritt"] == "Marble Mill"
# dieselben Grenzen für One Rule Town und Size Ladder; Tiny Town Tales (Ersatz-Zugang) bekommt den Auftritt nie
gesetzt.clear(); store.save_config(en_token={"t": 2})
server.pc_auftritt()
assert gesetzt == [], "ohne eigenen Kanal bleibt Tiny Town Tales, wie es ist"
for kanal, name in (("stadt", "One Rule Town"), ("nische", "Size Ladder"), ("technik", "Machine Marrow")):
    gesetzt.clear(); store.xk_set(kanal, token={"t": 1})
    server.pc_auftritt()
    assert len(gesetzt) == 2 and store.config()["xk"][kanal]["auftritt"] == name, (kanal, gesetzt)
    (bild, text, worte, _), (zeichen,) = gesetzt
    assert Image.open(bild).size == (2560, 1440) and Image.open(zeichen).size == (150, 150) and Image.open(zeichen).mode == "RGBA"
    assert os.path.getsize(bild) < 6e6 and os.path.getsize(zeichen) < 1e6, "Grenzen von YouTube"
    assert text.startswith(name) and len(text) <= 1000 and len(worte) <= 500 and not any(z in text + worte for z in ("http", "www.", "@", "\u2014", ".com"))
# Schiefstadt ist deutsch
gesetzt.clear(); store.xk_set("schief", token={"t": 1})
server.pc_auftritt()
assert len(gesetzt) == 2 and gesetzt[0][3] == {"language": "de", "country": "DE"} and gesetzt[0][1].startswith("Schiefstadt") and len(gesetzt[0][1]) <= 1000, gesetzt
assert Image.open(gesetzt[0][0]).size == (2560, 1440) and Image.open(gesetzt[1][0]).size == (150, 150) and not any(z in gesetzt[0][1] + gesetzt[0][2] for z in ("http", "www.", "@", "\u2014", ".com"))
def kaputt(*a, **k): raise RuntimeError("quota")
server.yt.set_branding = kaputt
store.xk_set("kugeln", auftritt="", auftritt_versuch=0)
server.pc_auftritt()
assert not store.config()["xk"]["kugeln"]["auftritt"] and store.config()["xk"]["kugeln"]["auftritt_versuch"] > 0
print("auftritt ok")

# Aufrufe je Kanal: mit Zugang von YouTube, ohne Zugang leer
server.yt.video_stats = lambda cfg, ids: {i: {"views": 5} for i in ids}
assert server.pc_aufrufe("schief", ["a", "b"]) == {"a": 5, "b": 5}
store.save_config(xk={}, en_token="")
assert server.pc_aufrufe("schief", ["a"]) == {}
print("aufrufe ok")

# Ein Durchgang der beiden Dauerläufer: Schiefstadt bauen, hochladen, Frage darunter schreiben, Gewinner melden
import types, serverbau
import time as echte_zeit


class Ende(BaseException):
    pass


def schlaf(s, runden=[0]):
    if s != 180:
        raise Ende


server.time = types.SimpleNamespace(**{k: getattr(echte_zeit, k) for k in ("time", "strftime", "localtime", "mktime")}, sleep=schlaf)
gemacht = []
serverbau.naechstes = lambda now=None: ("schief", {"datei": "schief-0777-x", "titel": "Testhaus"})
serverbau.baue = lambda kanal, sk, tts, cfg: gemacht.append((kanal, sk["datei"], tts, server.status["busy"])) or {"ok": True, "status": "geplant"}
server.tts = lambda: "STIMME"
try:
    server.serverbau_worker()
except Ende:
    pass
assert gemacht == [("schief", "schief-0777-x", "STIMME", "Baut Schiefstadt: Testhaus")] and not server.status["busy"] and server.work_lock.acquire(blocking=False), gemacht
server.work_lock.release()
store.save_config(xk={"schief": {"token": {"t": 1}, "auftritt": "Schiefstadt"}})
di.store_file("schief-0778-y", "json", json.dumps({"titel": "Haus", "kanal": "schief", "frage": "Und du?", "beschreibung": "x"}).encode()); di.store_file("schief-0778-y", "mp4", b"x")
di.mark("schief-0778-y", "geplant", kanal="schief", zeit=echte_zeit.time() - 60)
fragen, gemeldet = [], []
server.yt.upload = lambda cfg, path, spec, **k: "vid9"
server._pixel_comment = lambda cfg, vid, text: fragen.append((vid, text))
server.yt.video_stats = lambda cfg, ids: {i: {"views": 11_000} for i in ids}
server.push.alert = lambda key, text, **k: gemeldet.append((key, text))
try:
    server.durchblick_worker()
except Ende:
    pass
assert di.state_of("schief-0778-y")["video_id"] == "vid9" and fragen == [("vid9", "Und du?")]
assert di.state_of("schief-0778-y")["aufrufe"] == 11_000 and [k for k, _ in gemeldet] == ["gewinner:schief:schief-0778-y"], gemeldet
print("dauerläufer ok")

# Lange Videos: das Vorschaubild kommt nach dem Upload dazu, ein Fehler dabei löst nie einen zweiten Upload aus
store.save_config(xk={"reich": {"token": {"t": 1}}})
di.store_file("reich-0777-x", "mp4", b"x")
film_datei, bild_datei = di.video_path("reich-0777-x"), di.thumb_path("reich-0777-x")
hoch, bilder = [], []
server.yt.upload = lambda cfg, path, spec, **k: hoch.append(path) or "lang1"
server.yt.set_thumbnail = lambda cfg, vid, bild: bilder.append((vid, bild))
assert server.pc_upload("reich", {}, film_datei) == "lang1" and not bilder, "ohne Bild kein Vorschaubild"
open(bild_datei, "wb").write(b"jpg")
assert server.pc_upload("reich", {}, film_datei) == "lang1" and bilder == [("lang1", bild_datei)], bilder
server.yt.set_thumbnail = kaputt
assert server.pc_upload("reich", {}, film_datei) == "lang1" and len(hoch) == 3, "der Upload zählt trotzdem"
print("vorschaubild ok")

# Auftritt der zwei Kanäle mit langen Videos
for kanal, name, land in (("reich", "Klotz und Kohle", "DE"), ("rich", "Blocky Billions", "US"), ("kindheit", "Kindheit ungekürzt", "DE"), ("durchblick", "Durchblick", "DE")):
    gesetzt.clear(); store.xk_set(kanal, token={"t": 1})
    server.yt.set_branding = lambda cfg, bild, text, worte, **kw: gesetzt.append((bild, text, worte, kw))
    server.pc_auftritt()
    assert len(gesetzt) == 2 and store.config()["xk"][kanal]["auftritt"] == name and gesetzt[0][3]["country"] == land, (kanal, gesetzt)
    (bild, text, worte, _), (zeichen,) = gesetzt
    assert Image.open(bild).size == (2560, 1440) and Image.open(zeichen).size == (150, 150) and os.path.getsize(bild) < 6e6 and os.path.getsize(zeichen) < 1e6
    assert (kanal == "durchblick" or text.startswith(name)) and len(text) <= 1000 and len(worte) <= 500 and not any(z in text + worte for z in ("http", "www.", "@", "\u2014", ".com"))
print("auftritt lange videos ok")

# Alte Videos auf privat (Julius 23.12.2026): nur auf dem richtigen Kanal, höchstens 30 am Tag, neue Videos bleiben öffentlich, gelöscht wird nie
class Ruf:
    def __init__(self, r): self.r = r
    def execute(self): return self.r


class YT:
    """Nachbau der YouTube-Schnittstelle. Kennt absichtlich kein delete()."""
    def __init__(self): self.v = {f"v{i:02d}": {"privacyStatus": "public", "embeddable": True, "license": "youtube", "uploadStatus": "processed"} for i in range(70)}
    def channels(self): return self
    def playlistItems(self): return types.SimpleNamespace(list=self._liste)
    def videos(self): return types.SimpleNamespace(list=self._status, update=self._update)
    def list(self, **k): return Ruf({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]})
    def _liste(self, pageToken=None, **k):
        a = int(pageToken or 0)
        ids = sorted(self.v) + ["neu"]
        return Ruf({"items": [{"snippet": {"publishedAt": "2099-01-01T00:00:00Z" if i == "neu" else "2026-12-20T10:00:00Z", "resourceId": {"videoId": i}}} for i in ids[a:a + 50]],
                    **({"nextPageToken": str(a + 50)} if a + 50 < len(ids) else {})})
    def _status(self, id, **k): return Ruf({"items": [{"id": i, "status": dict(self.v[i])} for i in id.split(",")]})
    def _update(self, body, **k):
        assert body["status"]["embeddable"] is True and "uploadStatus" not in body["status"], body
        self.v[body["id"]] = {**self.v[body["id"]], **body["status"]}
        return Ruf({})


import time
import types
import yt as ytm
fake = YT()
server.yt.client = lambda cfg: fake
privat = lambda: sum(v["privacyStatus"] == "private" for v in fake.v.values())
server.yt.channel = lambda cfg: {"id": "UCfalsch"}
store.save_config(xk={"kindheit": {"token": {"t": 1}}, "reich": {"token": {"t": 2}}})
server.alte_videos_privat()
assert privat() == 0 and store.config()["xk"]["kindheit"]["privat_fertig"], "auf einem anderen Kanal bleibt alles öffentlich"
server.yt.channel = lambda cfg: {"id": di.KANAELE["kindheit"]["alt_privat"]}
store.save_config(xk={"kindheit": {"token": {"t": 1}}, "reich": {"token": {"t": 2}}})
stand = []
for _ in range(4):
    server.alte_videos_privat(); server.alte_videos_privat()      # zweimal am selben Tag: nur einmal
    stand.append(privat())
    store.xk_set("kindheit", privat_versuch=0)
assert stand == [30, 60, 70, 70] and store.config()["xk"]["kindheit"]["privat_fertig"], stand
# Pixel Body wird Size Ladder: die Kanal-ID kommt vom Umbau, nicht aus KANAELE; ohne gemerkte ID bleibt alles öffentlich
fake.v = {i: {**v, "privacyStatus": "public"} for i, v in fake.v.items()}
server.yt.channel = lambda cfg: {"id": "UCbody"}
store.save_config(xk={"nische": {"token": {"t": 1}}})
server.alte_videos_privat()
assert privat() == 0
store.save_config(xk={"nische": {"token": {"t": 1}, "alt_privat": "UCanders"}})
server.alte_videos_privat()
assert privat() == 0 and store.config()["xk"]["nische"]["privat_fertig"]
store.save_config(xk={"nische": {"token": {"t": 1}, "alt_privat": "UCbody"}})
server.alte_videos_privat()
assert privat() == 30 and not store.config()["xk"]["nische"].get("privat_fertig")
print("alte videos privat ok")

# Tiny Town Tales 1 am Tag: kommt heute schon ein Video vom PC dorthin, lässt der Kanal sein eigenes aus
store.save_config(xk={}, en_token={"t": 3})
jetzt = time.time()
assert store.config()["en_hours"] == [21] and not di.ersatz_heute("stadt", jetzt)
di.mark("stadt-0777-x", "hochgeladen", kanal="stadt", hochgeladen=jetzt - 86400 * 2)
assert not di.ersatz_heute("stadt", jetzt)
di.mark("stadt-0777-x", "hochgeladen", kanal="stadt", hochgeladen=jetzt)
assert di.ersatz_heute("stadt", jetzt)
store.xk_set("stadt", token={"t": 4})
assert not di.ersatz_heute("stadt", jetzt), "eigener Kanal: Tiny Town Tales sendet normal"
print("tiny town tales ok")
