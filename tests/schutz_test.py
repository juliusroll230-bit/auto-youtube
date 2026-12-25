"""Schutz und Messen (24.12.2026): Zugänge bleiben geschützt, fremde Adressen, Sicherungskopie, „schauen weiter“. Kein Netz, kein YouTube."""
import base64
import datetime as dt
import io
import json
import os
import stat
import sys
import tempfile
import threading
import types
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer

os.environ["DATA_DIR"] = tempfile.mkdtemp()
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import durchblick_inbox as di  # noqa: E402
import learn  # noqa: E402
import server  # noqa: E402
import sicherung  # noqa: E402
import store  # noqa: E402
import yt  # noqa: E402

store.init()
rechte = lambda n: stat.S_IMODE(os.stat(store.path(n)).st_mode)  # noqa: E731

# 1. Die Datei mit den Zugängen bleibt geschützt, auch nach dem Speichern und nach einem Rest von einem Absturz
with open(store.path("config.json.tmp"), "w") as f:
    f.write("Rest")
os.chmod(store.path("config.json.tmp"), 0o644)
GEHEIM = {"refresh_token": "geheim-haupt-123456", "eleven_key": "geheim-stimme-123456", "xk": {"natur": {"refresh_token": "geheim-xk-1234567"}},
          "ki_keys": [{"id": "a", "key": "geheim-ki-12345678"}], "ntfy_topic": "geheim-thema-1234567"}
store.save_config(**GEHEIM)
store.write("social.json", {"instagram": {"token": "geheim-insta-123456"}})
store.write("buffer.json", {"key": "geheim-buffer-12345"})
for n in ("config.json", "social.json", "buffer.json"):
    assert rechte(n) == 0o600, (n, oct(rechte(n)))
assert store.config()["refresh_token"] == "geheim-haupt-123456"

# 2. Sicherungskopie: einmal am Tag ab 3 Uhr, lesbar, nur für die App, höchstens 7
store.write("state.json", {**store.read("state.json", {}), "uploads": [{"video_id": "abc", "title": "Ein Video", "posted_at": "2026-12-01T12:00:00+01:00"}]})
store.write("ki.json", {"vorschlaege": [{"titel": "Bleibt da", "token": "einmal-code-12345", "text": "Fehler mit geheim-buffer-12345 im Text"}]})
os.makedirs(os.path.join(store.DATA, "queue"), exist_ok=True)
with open(os.path.join(store.DATA, "queue", "x.json"), "w") as f:
    json.dump({"title": "Skript"}, f)
with open(os.path.join(store.DATA, "video.mp4"), "wb") as f:
    f.write(b"0" * 100)
tag = lambda t, h=4: dt.datetime(2026, 12, t, h, 0, tzinfo=store.now().tzinfo)  # noqa: E731
assert sicherung.stand(tag(10))["ok"] is False
assert sicherung.tick(tag(10, 2)) is None, "vor 3 Uhr nichts"
p = sicherung.tick(tag(10))
assert p and sicherung.tick(tag(10, 5)) is None, "nur einmal am Tag"
assert stat.S_IMODE(os.stat(p).st_mode) == 0o600
with zipfile.ZipFile(p) as z:
    namen = z.namelist()
    assert {"config.json", "state.json", "queue/x.json"} <= set(namen) and not any(n.endswith((".mp4", ".zip")) for n in namen), namen
    assert json.loads(z.read("config.json"))["refresh_token"] == "geheim-haupt-123456", "am Server vollständig, sonst hilft sie nicht"
for t in range(11, 20):
    sicherung.tick(tag(t))
assert len(sicherung.alle()) == 7 and sicherung.alle()[-1] == "sicherung-2026-12-19.zip"
s = sicherung.stand(tag(20))
assert s["ok"] and s["anzahl"] == 7 and not s["pc_ok"]
assert sicherung.stand(tag(25))["ok"] is False, "alte Sicherung fällt auf"

# 3. Die Fassung für den PC enthält keinen einzigen Zugang, der Verlauf ist drin
with zipfile.ZipFile(io.BytesIO(sicherung.fuer_pc())) as z:
    alles = "".join(z.read(n).decode() for n in z.namelist())
    assert not ({"social.json", "buffer.json"} & set(z.namelist()))
    assert json.loads(z.read("state.json"))["uploads"][0]["title"] == "Ein Video"
    assert json.loads(z.read("config.json"))["xk"]["natur"]["refresh_token"] == ""
    assert json.loads(z.read("ki.json"))["vorschlaege"][0]["titel"] == "Bleibt da"
assert "geheim-" not in alles and "einmal-code" not in alles

# 3b. Was aus Kundenvideos stammt (Mitschrift, Schnittplan) kommt in keine Sicherung: sonst blieben Kopien liegen, nachdem die App gelöscht hat
os.makedirs(store.path("kunden", "k-test"), exist_ok=True)
with open(store.path("kunden", "k-test", "v-1.worte.json"), "w") as f:
    f.write('[{"w": "vertraulich", "s": 0, "e": 1}]')
store.write("kunden.json", {"kunden": []})
with zipfile.ZipFile(sicherung.bauen(tag(20))) as z:
    assert "kunden.json" in z.namelist() and not any(n.startswith("kunden/") for n in z.namelist()), z.namelist()
with zipfile.ZipFile(io.BytesIO(sicherung.fuer_pc())) as z:
    assert not any(n.startswith("kunden") for n in z.namelist()), z.namelist()

# 4. Fehler beim Sichern: Meldung, dann Pause statt jede Minute
rufe = []
echt = sicherung.tick
sicherung.tick = lambda: rufe.append(1) or (_ for _ in ()).throw(OSError(28, "voll"))
server.sicherung_tick()
server.sicherung_tick()
sicherung.tick = echt
assert len(rufe) == 1

# 5. Über HTTP: eigene Adresse ja, fremder Name nein, PC-Sicherung nur mit Schlüssel
server.PASSWORD = ""
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"


def ruf(pfad, host=None, daten=None, kopf=None):
    r = urllib.request.Request(base + pfad, data=daten, headers={**(kopf or {}), **({"Host": host} if host else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as a:
            return a.status, a.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


for gut in ("192.168.178.98:8090", "localhost:8090", "zimaos:8090", "zimaos.local:8090", "zima.fritz.box", "[fe80::1]:8090", "10.0.0.5"):
    assert ruf("/icon.png", gut)[0] == 200, gut
for boese in ("boese.example:8090", "192.168.178.98.boese.example", "local.boese.example", "boese.example."):
    code, text = ruf("/api/dashboard", boese)
    assert code == 403 and b"boese" not in text, (boese, code)
    assert ruf("/api/ki/settings", boese, b"{}", {"Origin": "http://" + boese})[0] == 403
assert "boese" not in (store.config().get("base_url") or ""), "eine fremde Adresse wird nie gemerkt"
store.save_config(base_url="http://zentrale.meine-seite.example")
assert ruf("/icon.png", "zentrale.meine-seite.example")[0] == 200, "die bisher benutzte Adresse geht weiter"
os.environ["ERLAUBTE_HOSTS"] = "Extra.example, x.example"
assert ruf("/icon.png", "extra.example:8090")[0] == 200
assert ruf("/webhook/video", "boese.example")[0] == 200, "Webhook hat einen eigenen Schlüssel"

schluessel = di.ensure_key()
assert ruf("/api/pc/sicherung", None, b"{}", {"Authorization": "Bearer falsch"})[0] == 401
assert ruf("/api/pc/sicherung", None, b"{}")[0] == 401
code, text = ruf("/api/pc/sicherung", None, b"{}", {"Authorization": "Bearer " + schluessel})
roh = base64.b64decode(json.loads(text)["zip"])
assert code == 200 and "state.json" in zipfile.ZipFile(io.BytesIO(roh)).namelist() and schluessel.encode() not in b"".join(
    zipfile.ZipFile(io.BytesIO(roh)).read(n) for n in zipfile.ZipFile(io.BytesIO(roh)).namelist())
assert sicherung.stand()["pc_ok"]

# 6. Der PC legt die Kopie einmal am Tag ab, behält 14 und bricht bei Fehlern nie ab
os.environ["ZENTRALE"], os.environ["DURCHBLICK_SCHLUESSEL"] = base, schluessel
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "pc"))
import sichern  # noqa: E402
import stimme  # noqa: E402
stimme.ZENTRALE = base
ordner = tempfile.mkdtemp()
for t in range(1, 17):
    assert sichern.holen(ordner, f"2026-12-{t:02d}")
da = sorted(os.listdir(ordner))
assert len(da) == 14 and da[0] == "zentrale-2026-12-03.zip"
stimme.fragen = lambda *a, **k: (500, {})
assert sichern.holen(ordner, "2026-12-16") is True and sichern.holen(ordner, "2026-12-17") is False
def weg(*a, **k):
    raise SystemExit("Zentrale aus")


stimme.fragen = weg
assert sichern.holen(ordner, "2026-12-17") is False
stimme.fragen = lambda *a, **k: (200, {"zip": "kaputt"})
assert sichern.holen(ordner, "2026-12-17") is False and len(os.listdir(ordner)) == 14

# 7. „Schauen weiter“: Anteil je Video, und ohne die Zahl kommt der Rest trotzdem
class Kaputt(Exception):
    resp = types.SimpleNamespace(status=400)


def falsches_yt(kann):
    def query(**k):
        m = k["metrics"].split(",")
        if "engagedViews" in m and not kann:
            def execute():
                raise Kaputt()
        else:
            def execute():
                return {"rows": [["a", 1000, 14.2, 71.4, 3, 620][:len(m) + 1], ["b", 0, 0, 0, 0, 0][:len(m) + 1]]}
        return types.SimpleNamespace(execute=execute)
    return types.SimpleNamespace(query=query)


yt._analytics = lambda cfg: falsches_yt(True)
r = yt.analytics_summary({}, "2026-12-01", "2026-12-24")
assert r["a"]["weiter_pct"] == 62.0 and r["a"]["subs_gained"] == 3 and r["b"]["weiter_pct"] is None
yt._analytics = lambda cfg: falsches_yt(False)
r = yt.analytics_summary({}, "2026-12-01", "2026-12-24")
assert r["a"]["weiter_pct"] is None and r["a"]["avg_pct"] == 71.4
e = learn._acc()
for v in ({"weiter_pct": 60}, {"weiter_pct": 70}, {"weiter_pct": 99, "lang": True}, {}):
    learn._add_video(e, v, 100, 0.0, 1.0)
assert learn._finish(e)["weiter"] == 65
srv.shutdown()
print("Schutz und Messen: alles ok")
