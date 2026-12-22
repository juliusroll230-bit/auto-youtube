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
for kanal, name in (("stadt", "One Rule Town"), ("nische", "Size Ladder")):
    gesetzt.clear(); store.xk_set(kanal, token={"t": 1})
    server.pc_auftritt()
    assert len(gesetzt) == 2 and store.config()["xk"][kanal]["auftritt"] == name, (kanal, gesetzt)
    (bild, text, worte, _), (zeichen,) = gesetzt
    assert Image.open(bild).size == (2560, 1440) and Image.open(zeichen).size == (150, 150) and Image.open(zeichen).mode == "RGBA"
    assert os.path.getsize(bild) < 6e6 and os.path.getsize(zeichen) < 1e6, "Grenzen von YouTube"
    assert text.startswith(name) and len(text) <= 1000 and len(worte) <= 500 and not any(z in text + worte for z in ("http", "www.", "@", "\u2014", ".com"))
def kaputt(*a, **k): raise RuntimeError("quota")
server.yt.set_branding = kaputt
store.xk_set("kugeln", auftritt="", auftritt_versuch=0)
server.pc_auftritt()
assert not store.config()["xk"]["kugeln"]["auftritt"] and store.config()["xk"]["kugeln"]["auftritt_versuch"] > 0
print("auftritt ok")
