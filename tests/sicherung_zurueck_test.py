"""Spielt eine Sicherung wirklich zurück: Datenordner füllen, sichern, in einen leeren Ordner entpacken, die App darauf starten und vergleichen.
Einmal mit der Sicherung vom Server (mit Zugängen), einmal mit der Fassung für den PC (ohne). Kein Netz, der Proxy zeigt ins Leere."""
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["SCRIPTS_REPO"] = ""

import durchblick_inbox as di  # noqa: E402
import kontingent  # noqa: E402
import sicherung  # noqa: E402
import store  # noqa: E402

store.init()
jetzt = time.time()
store.save_config(refresh_token="geheim-haupt-123456", en_token="geheim-en-1234567", eleven_key="geheim-eleven-123456", ntfy_topic="geheim-thema-123456",
                  relax_umgebaut="Kindheit ungekürzt", pxen_umgebaut="Size Ladder", max_shorts_day=4, durchblick_key="geheim-pc-1234567890",
                  xk={k: {"token": f"geheim-xk-{k}-123456"} for k in ("schief", "kugeln", "durchblick")})
st = store.state()
st["uploads"] = [{"video_id": f"v{i}", "title": f"Video {i}", "slug": f"s{i}", "at": store.now().isoformat(timespec="seconds"), "look": {"voice": "klar"}} for i in range(12)]
store.write("state.json", st)
store.write("history.json", [{"at": store.now().isoformat(timespec="seconds"), "views": 5000 + i, "subs": 300} for i in range(30)])
store.write("dranbleiben.json", {"halten": {"v1": 0.7}})
for _ in range(7):
    kontingent.zaehlen()
VIDEOS = {"schief-0001-a": "schief", "kugeln-0005": "kugeln", "durchblick-0002-b": "durchblick", "schief-0002-alt": "schief", "schief-0003-online": "schief"}
for n, k in VIDEOS.items():
    di.store_file(n, "mp4", b"film")
    di.store_file(n, "json", json.dumps({"datei": n, "kanal": k, "titel": "Titel " + n, "beschreibung": "x"}).encode())
di.mark("schief-0001-a", "geplant", kanal="schief", zeit=jetzt + 90000)
di.mark("kugeln-0005", "geplant", kanal="kugeln", zeit=jetzt + 80000)
di.mark("schief-0002-alt", "geplant", kanal="schief", zeit=jetzt - 5000)
di.mark("schief-0003-online", "hochgeladen", kanal="schief", video_id="yt3", hochgeladen=jetzt - 90000)      # durchblick-0002-b wartet auf Freigabe
assert di.verlorene() == ([], []), "solange die Dateien da sind, passiert nichts"
vorher = store.dashboard()


def starten(roh):
    """Entpackt die Sicherung in einen leeren Ordner und startet die App darauf. Gibt (Ordner, Adresse, Prozess)."""
    ziel = tempfile.mkdtemp()
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        z.extractall(ziel)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    log = open(os.path.join(ziel, "start.log"), "w")
    env = {**os.environ, "DATA_DIR": ziel, "PORT": str(port), "SCRIPTS_REPO": "", "PASSWORD": "", **{k: "http://127.0.0.1:9" for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY")}, "no_proxy": "127.0.0.1"}
    return ziel, f"http://127.0.0.1:{port}", subprocess.Popen([sys.executable, "server.py"], cwd=WURZEL, env=env, stdout=log, stderr=log)


def holen(basis, pfad):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(80):
        try:
            return json.loads(opener.open(basis + pfad, timeout=30).read())
        except OSError:
            time.sleep(.5)
    raise AssertionError("Die App startet nicht")


voll = open(sicherung.bauen(), "rb").read()
laeufe = [starten(voll), starten(sicherung.fuer_pc())]
try:
    for (ziel, basis, prozess), zugaenge in zip(laeufe, (True, False)):
        nachher = holen(basis, "/api/dashboard")
        assert prozess.poll() is None, open(os.path.join(ziel, "start.log")).read()[-2000:]
        # Verlauf, Zahlen, Lernstand und Einstellungen sind da
        assert [u["title"] for u in nachher["posted"]] == [u["title"] for u in vorher["posted"]] and len(nachher["posted"]) == 12
        assert len(nachher["history"]) >= 30 and nachher["uploads_tag"]["heute"] == 7
        cfg = json.load(open(os.path.join(ziel, "config.json"), encoding="utf-8"))
        assert cfg["max_shorts_day"] == 4 and cfg["relax_umgebaut"] == "Kindheit ungekürzt"
        assert json.load(open(os.path.join(ziel, "dranbleiben.json")))["halten"] == {"v1": 0.7}
        assert bool(cfg["refresh_token"]) == bool(cfg["xk"]["schief"]["token"]) == bool(cfg["eleven_key"]) == zugaenge
        assert cfg["ntfy_topic"], "ein Thema gibt es immer, notfalls ein neues"
        # Geplante Videos: Die Datei ist weg. Was noch nicht dran war, kommt neu, was dran war, geht nie doppelt raus
        frei = json.load(open(os.path.join(ziel, "durchblick_freigaben.json"), encoding="utf-8"))
        assert frei["schief-0003-online"]["status"] == "hochgeladen" and frei["schief-0002-alt"]["status"] == "abgelehnt"
        assert not {"schief-0001-a", "kugeln-0005", "durchblick-0002-b"} & set(frei)
        assert json.load(open(os.path.join(ziel, "fehlt.json"))) == {"kugeln-0005": "kugeln", "durchblick-0002-b": "durchblick"}, "schief baut der Server selbst"
        assert sorted(os.listdir(os.path.join(ziel, "durchblick", "inbox"))) == ["schief-0002-alt.json", "schief-0003-online.json"]
        log = open(os.path.join(ziel, "start.log"), encoding="utf-8").read()
        assert "Traceback" not in log or "No module named 'google" in log, log[-2000:]     # ohne YouTube-Pakete (nur hier im Test) meckern die Upload-Fäden
        # Der PC erfährt, was fehlt. Der alte Schlüssel gilt nur mit der vollen Sicherung weiter
        assert cfg["durchblick_key"] == "geheim-pc-1234567890" if zugaenge else cfg.get("durchblick_key") != "geheim-pc-1234567890"
finally:
    for _, _, prozess in laeufe:
        prozess.terminate()
        prozess.wait(20)

# Der PC legt die vermissten Videos aus „abgegeben“ zurück, statt sie neu zu rechnen
sys.path.insert(0, os.path.join(WURZEL, "pc"))
import bauen  # noqa: E402

bauen.AUSGABE = tempfile.mkdtemp()
os.makedirs(os.path.join(bauen.AUSGABE, "abgegeben"))
for n in ("kugeln-0005.mp4", "kugeln-0005.json", "durchblick-0002-b.json", "kugeln-0004.mp4", "kugeln-0004.json"):
    open(os.path.join(bauen.AUSGABE, "abgegeben", n), "w").close()
assert bauen.nochmal({"kugeln": {"fehlt": ["kugeln-0005", "../böse"]}, "durchblick": {"fehlt": ["durchblick-0002-b"]}, "stadt": {}}) == 1
assert sorted(n for n in os.listdir(bauen.AUSGABE) if n != "abgegeben") == ["kugeln-0005.json", "kugeln-0005.mp4"]
assert sorted(os.listdir(os.path.join(bauen.AUSGABE, "abgegeben"))) == ["kugeln-0004.json", "kugeln-0004.mp4"], "ohne Video wird neu gebaut"

# Kommt es an, wird es nicht mehr vermisst
store.write(di.FEHLT_FILE, {"kugeln-0005": "kugeln", "kugeln-0099": "kugeln"})
assert di.stand()["kugeln"]["fehlt"] == ["kugeln-0099"]
print("sicherung_zurueck_test: ok")
