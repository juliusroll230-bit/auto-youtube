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
