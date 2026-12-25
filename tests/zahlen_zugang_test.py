"""Freigabe je Kanal für die Abschalt-Kurven (24.12.2026, dranbleiben.py): nur der richtige Kanal zählt, Trennen löscht sie, kein Zugang kommt nach außen.
Kein Netz, kein YouTube: Google wird ersetzt."""
import io
import json
import os
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dranbleiben  # noqa: E402
import server  # noqa: E402
import sicherung  # noqa: E402
import store  # noqa: E402
import yt  # noqa: E402

store.init()
store.save_config(client_id="c", client_secret="s", refresh_token="geheim-haupt-123456", analytics_client_id="web-kunde-123456", analytics_client_secret="web-geheimnis-123456")
store.xk_set("nische", token="geheim-upload-123456", expired=False)
store.write("xkchannel_nische.json", {"id": "UC_LADDER", "title": "Size Ladder"})
store.write("enchannel.json", {"id": "UC_TOWN", "title": "Tiny Town Tales"})
store.save_config(en_token="geheim-en-12345678")
server.OAUTH_PAGE, server.PASSWORD = "https://beispiel.example/oauth.html", ""
geholt, bei_google = [], {"id": "UC_LADDER", "title": "Size Ladder"}
server.background = lambda f, *a: geholt.append(f.__name__)
rechte = [yt.ANALYTICS_SCOPE]
yt.analytics_exchange = lambda cid, secret, seite, code: ("geheim-kurven-" + code, " ".join(rechte))
yt.channel = lambda cfg: dict(bei_google)

srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"


class Stehen(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def ruf(pfad, daten=None):
    r = urllib.request.Request(base + pfad, data=None if daten is None else json.dumps(daten).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(Stehen).open(r, timeout=30) as a:
            return a.status, a.read().decode(), a.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), e.headers


def start(kanal):
    code, text, _ = ruf("/api/analytics/start", {"origin": "http://zentrale.test:8090", "kanal": kanal})
    return code, json.loads(text)


def zurueck(kanal, code="abc123", **mehr):
    """Einmal zu Google und zurück. Gibt, was die Zentrale danach in der Adresse stehen hat."""
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(start(kanal)[1]["url"]).query)
    assert q["prompt"] == ["consent select_account"] and "force-ssl" not in q["scope"][0], "je Kanal nur lesen"
    st, _, kopf = ruf("/api/analytics/callback?" + urllib.parse.urlencode({"state": q["state"][0], **({"code": code} if code else {}), **mehr}))
    assert st == 303, st
    ziel = urllib.parse.urlsplit(kopf["Location"])
    assert ziel.netloc == "" and ziel.fragment == "zentrale/laeuft" and "geheim" not in kopf["Location"]
    return {k: v[0] for k, v in urllib.parse.parse_qs(ziel.query).items()}


# 1. Nur verbundene Kanäle lassen sich freigeben, fremde Adressen nicht
assert start("nische")[0] == 200
assert start("gibtsnicht")[0] == 400 and start("reich")[0] == 400
assert ruf("/api/analytics/start", {"origin": "javascript:alert(1)", "kanal": "nische"})[0] == 400

# 2. Der richtige Kanal wird gemerkt und gleich gelesen
assert zurueck("nische") == {"zahlen": "ok", "kanal": "nische"}
assert store.config()["zahlen"]["nische"] == {"token": "geheim-kurven-abc123", "id": "UC_LADDER"} and geholt == ["zahlen_holen"]
assert dranbleiben.zugang("nische")["analytics_token"] == "geheim-kurven-abc123"

# 3. Falscher Kanal, Abbruch, fehlender Haken: nichts wird gemerkt, das alte bleibt
assert zurueck("en") == {"zahlen": "falsch", "kanal": "en", "war": "Size Ladder"}
assert zurueck("en", None, error="access_denied")["zahlen"] == "abgebrochen"
rechte[:] = ["https://www.googleapis.com/auth/youtube.readonly"]
assert zurueck("en")["zahlen"] == "fehler"
rechte[:] = [yt.ANALYTICS_SCOPE]
assert set(store.config()["zahlen"]) == {"nische"} and dranbleiben.zugang("en") is None
bei_google.update(id="UC_TOWN", title="Tiny Town Tales")
assert zurueck("en", "town99")["zahlen"] == "ok" and set(store.config()["zahlen"]) == {"nische", "en"}

# 4. Ein Rückweg gilt nur einmal, ein erfundener nie
st, _, kopf = ruf("/api/analytics/callback?state=erfunden.x&code=abc")
assert st == 303 and "ungueltig" in kopf["Location"]

# 5. Kein Zugang in der Zentrale, im Verlauf oder in der Sicherung für den PC. Am Server ist die Sicherung vollständig.
code, text, _ = ruf("/api/dashboard")
assert code == 200 and "geheim-" not in text and "web-geheimnis" not in text, "Zugang in den Daten der Zentrale"
assert {z["id"] for z in json.loads(text)["laeuft"]["dran"]["zugang"] if z["da"]} == {"nische", "en"}
with zipfile.ZipFile(io.BytesIO(sicherung.fuer_pc())) as z:
    alles = "".join(z.read(n).decode() for n in z.namelist())
assert "geheim-" not in alles and "web-geheimnis" not in alles and "web-kunde" not in alles, "Zugang in der Sicherung für den PC"

# 6. Anderer YouTube-Kanal auf demselben Platz: der alte Zugang gilt nicht mehr
store.write("xkchannel_nische.json", {"id": "UC_ANDERS", "title": "Anderer"})
assert dranbleiben.zugang("nische") is None
store.write("xkchannel_nische.json", {"id": "UC_LADDER", "title": "Size Ladder"})

# 7. Trennen löscht die Freigabe mit, die anderen bleiben
assert ruf("/api/xk/disconnect", {"id": "nische"})[0] == 200 and set(store.config()["zahlen"]) == {"en"}
assert ruf("/api/en/disconnect", {})[0] == 200 and store.config()["zahlen"] == {}
srv.shutdown()
print("zahlen-zugang ok")
