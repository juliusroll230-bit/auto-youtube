"""Zugriff auf die Zentrale: fremde Webseiten dürfen nichts befehlen (CSRF), falsche Schlüssel und Passwörter werden abgewiesen."""
import base64, http.client, json, os, sys, tempfile, threading, time
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server, store, durchblick_inbox as di
from http.server import ThreadingHTTPServer

store.init()
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()


def post(path, body=b"{}", **kopf):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    c.request("POST", path, body, {k.replace("_", "-"): v for k, v in kopf.items()})
    r = c.getresponse()
    return r.status, r.read()


eigen = f"http://127.0.0.1:{port}"
for pw in ("", "pw"):      # die Prüfung gilt mit und ohne Passwort
    server.PASSWORD = pw
    auth = {"Authorization": "Basic " + base64.b64encode(f"admin:{pw}".encode()).decode()} if pw else {}
    assert post("/api/durchblick/key", **auth)[0] == 200, "Programme ohne Origin"
    assert post("/api/durchblick/key", Origin=eigen, **auth)[0] == 200, "eigene Seite"
    assert post("/api/durchblick/key", Origin="https://zentrale.example", X_Forwarded_Host="zentrale.example", **auth)[0] == 200, "hinter einem Proxy"
    for boese in ("https://boese.example", "null", f"http://127.0.0.1:{port + 1}", eigen + ".boese.example"):
        code, body = post("/api/durchblick/key", Origin=boese, Content_Type="text/plain", **auth)
        assert code == 403 and b'"key"' not in body, (boese, code)
    for weg in ("/api/campaign/upload", "/api/musik/upload", "/api/whop/logo"):
        assert post(weg, Origin="https://boese.example", **auth)[0] == 403, weg
print("fremde Seiten ok")

server.PASSWORD = "pw"
t = time.time()
assert post("/api/durchblick/key", Authorization="Basic " + base64.b64encode(b"admin:falsch").decode())[0] == 401
assert time.time() - t >= 0.9, "falsches Passwort wird gebremst"
t = time.time()
assert post("/api/durchblick/key")[0] == 401 and time.time() - t < 0.8, "ohne Passwort kommt sofort die Anmeldung"
print("passwort ok")

# Videos vom PC: erst der Schlüssel, dann wird die große Datei behalten. Die Antwort kommt trotzdem sauber an.
gerufen = []
echt = di.receive
di.receive = lambda *a: gerufen.append(1) or echt(*a)
code, body = post("/api/pc/inbox", b"x" * 3_000_000, Authorization="Bearer falsch", Content_Type="multipart/form-data; boundary=B")
assert code == 401 and json.loads(body)["fehler"] == "Schlüssel falsch" and not gerufen
code, _ = post("/api/pc/inbox", b"kaputt", Authorization="Bearer " + di.ensure_key(), Content_Type="multipart/form-data; boundary=B")
assert code == 400 and gerufen
print("annahme ok")
