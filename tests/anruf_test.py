"""Anruf aufs Handy (anruf.py): klingelt nur bei echten Anlässen und zu erlaubten Zeiten, Ja und Nein gelten genau einmal und genau für die gefragten Videos,
Codes und Themen stehen nirgends, wo sie nicht hingehören. Echter Server auf freiem Port, ntfy.sh ist vorgetäuscht (es wird nie wirklich gesendet)."""
import base64
import datetime as dt
import json
import os
import re
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["SCRIPTS_REPO"] = "wer/was"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import server  # noqa: E402  (zuerst: liest SCRIPTS_REPO)
import anruf  # noqa: E402
import durchblick_inbox as di  # noqa: E402
import push  # noqa: E402
import store  # noqa: E402

store.init()
store.save_config(base_url="http://192.168.178.50:8090")
TZ = store.now().tzinfo
MO = dt.datetime(2027, 1, 4, 14, 0, tzinfo=TZ)          # ein Montag
assert MO.weekday() == 0
gesendet, geholt, NETZ = [], [], {"weg": False}


def falsches_ntfy(payload):
    if NETZ["weg"]:
        raise OSError("kein Netz")
    assert len(json.dumps(payload, ensure_ascii=False).encode()) < 3500, "zu lang für die Handy-Dienste"
    gesendet.append(payload)
    return 200


push._send_impl = falsches_ntfy
antworten = {"text": ""}
anruf._holen_impl = lambda seit: geholt.append(seit) or antworten["text"]


def video(name, titel="Dein Herz füllt 70 Badewannen", **mehr):
    di.store_file(name, "json", json.dumps({"kanal": "durchblick", "titel": titel, "beschreibung": "x", **mehr}, ensure_ascii=False).encode())
    di.store_file(name, "mp4", b"MP4DATEN-" + name.encode())


def tick(now):
    gesendet.clear()
    geholt.clear()
    return anruf.tick(now)


def offen():
    return [f for f in store.read("anruf.json", {})["fragen"] if f["status"] == "offen"]


def inhalt(url):
    roh = url.split("#", 1)[1]
    return json.loads(base64.urlsafe_b64decode(roh + "=" * (-len(roh) % 4)))


STUNDE = dt.timedelta(hours=1)

# 1. Nichts los: kein Anruf, ntfy.sh wird nicht einmal gefragt
assert tick(MO) == 60 and not gesendet and not geholt

# 2. Video wartet: erst die leise Nachricht mit Ja und Nein, dann das Klingeln mit „Annehmen“
video("db-eins", "Dein Herz füllt 70 Badewannen 🛁" + " sehr lang" * 30)
for zu_frueh in (MO.replace(hour=9), MO.replace(hour=13, minute=59), MO.replace(hour=20), MO.replace(hour=23)):
    assert tick(zu_frueh) == 60 and not gesendet, "Schulzeit und nachts klingelt nie"
assert tick(MO) == 10 and len(gesendet) == 2
leise, laut = gesendet
thema = store.config()["anruf_topic"]
assert leise["priority"] == 2 and laut["priority"] == 5 and thema != store.config()["ntfy_topic"] and push.valid_topic(thema)
code = offen()[0]["code"]
assert [(a["action"], a["label"], a["body"], a["clear"]) for a in leise["actions"]] == [("http", "Ja, hochladen", "ja " + code, True), ("http", "Nein", "nein " + code, True)]
assert all(a["url"] == "https://ntfy.sh/" + thema for a in leise["actions"])
knopf, = laut["actions"]
assert knopf["action"] == "view" and knopf["label"] == "Annehmen" and knopf["clear"] is True and "click" not in laut
assert knopf["url"].startswith("https://wer.github.io/was/anruf.html#"), knopf["url"][:60]
q = inhalt(knopf["url"])
assert q["c"] == code and q["b"] == "http://192.168.178.50:8090" and q["j"] == "Ja, hochladen" and "Durchblick" in q["t"] and "🛁" not in q["t"] and q["t"].endswith("Soll ich es hochladen?"), q
assert code not in laut["message"] + laut["title"] + leise["message"] + leise["title"]

# 3. Keine Antwort: nach 45 Minuten klingelt es noch einmal (ohne zweite leise Nachricht), danach immer seltener
assert tick(MO + dt.timedelta(minutes=5)) == 10 and not gesendet and geholt, "gerade geklingelt: oft nach der Antwort schauen, nicht wieder klingeln"
assert tick(MO + dt.timedelta(minutes=30)) == 60 and not gesendet
assert tick(MO + dt.timedelta(minutes=46)) == 10 and [g["priority"] for g in gesendet] == [5]
tick(MO + 3 * STUNDE)
assert not gesendet
tick(MO + 5 * STUNDE)
assert len(gesendet) == 1 and offen()[0]["code"] == code, "gleiche Frage, gleicher Code"

# 4. Ja aus der ntfy-Nachricht: gibt genau dieses Video frei, bedankt sich, und der Code gilt danach nicht mehr
antworten["text"] = "\n".join(json.dumps(e) for e in ({"event": "open"}, {"event": "message", "message": "ja falscher-code-1234567890"}, {"event": "message", "message": "nichts"},
                                                       {"event": "message", "message": None}, {"event": "message", "message": "ja " + code})) + "\nkaputt{"
t = MO + 5 * STUNDE + dt.timedelta(minutes=1)
tick(t)
assert di.state_of("db-eins")["status"] == "geplant" and not offen()
assert [g["title"] for g in gesendet] == ["Erledigt"] and re.search(r"Das Video geht (heute|morgen) um \d+ Uhr", gesendet[0]["message"]), gesendet
assert anruf.beantworten(code, "nein", t) is None and di.state_of("db-eins")["status"] == "geplant", "jeder Code gilt einmal"
antworten["text"] = ""
assert tick(t + STUNDE) == 60 and not gesendet and not geholt, "nichts offen: ntfy.sh wird nicht gefragt"

# 5. Mehrere Videos: eine Frage für alle. Kommt eins dazu, wird neu gefragt, und der alte Code gibt nichts mehr frei
DI = MO + dt.timedelta(days=1)
video("db-zwei", "Blitz")
video("db-drei", "Wolke")
tick(DI)
alt = offen()[0]
assert alt["ja"] == "Ja, beide" and ("Blitz und Wolke" in alt["text"] or "Wolke und Blitz" in alt["text"]), alt
video("db-vier", "Gehirn")
video("db-kind", "Für die Kleinen", fuer_kinder=True)
tick(DI + STUNDE)
neu, = offen()
assert neu["code"] != alt["code"] and neu["ja"] == "Ja, alle" and len(neu["stuecke"]) == 3 and "db-kind" not in json.dumps(neu), neu
assert anruf.beantworten(alt["code"], "ja", DI) is None and not di.state_of("db-zwei")
video("db-spaet", "Kommt nach der Frage")
assert "3 Videos sind freigegeben" in anruf.beantworten(neu["code"], "ja", DI + STUNDE)
assert all(di.state_of(n)["status"] == "geplant" for n in ("db-zwei", "db-drei", "db-vier")) and not di.state_of("db-spaet") and not di.state_of("db-kind"), "nur, wonach gefragt wurde"

# 6. Nein zu einem Video: abgelehnt. Nein zu mehreren: nichts passiert, die Zentrale fragt nur nicht mehr
MI = MO + dt.timedelta(days=2)
tick(MI)
assert anruf.beantworten(offen()[0]["code"], "nein", MI) == "Okay, das Video wird nicht hochgeladen." and di.state_of("db-spaet")["status"] == "abgelehnt"
video("db-fuenf", "Eins")
video("db-sechs", "Zwei")
tick(MI + STUNDE)
assert "einzeln" in anruf.beantworten(offen()[0]["code"], "nein", MI) and not di.state_of("db-fuenf")
tick(MI + 2 * STUNDE)
assert not gesendet and not offen()
di.reject("db-fuenf"), di.reject("db-sechs")

# 7. In der Zentrale schon entschieden: die offene Frage ist erledigt, es klingelt nicht weiter
DO = MO + dt.timedelta(days=3)
video("db-sieben", "Schon entschieden")
tick(DO)
di.approve("db-sieben", DO.timestamp())
tick(DO + STUNDE)
assert not gesendet and not offen() and store.read("anruf.json", {})["fragen"][-1]["status"] == "erledigt"

# 8. Video mit Warnung der Prüfung: einzeln fragen und den Grund nennen
video("db-warn", "Leiser Ton", hinweis="Der Ton ist zu leise")
tick(DO + 2 * STUNDE)
assert "Die Prüfung meldet: Der Ton ist zu leise. Soll ich es trotzdem hochladen?" in offen()[0]["text"]
di.reject("db-warn")

# 9. Verbindung weg: „Mach ich“, kein Nein. Einen Tag später immer noch weg: wieder fragen
SA = MO + dt.timedelta(days=5) - 4 * STUNDE             # Samstag 10 Uhr, am Wochenende geht es früher los
store.save_config(clip_expired=True, clip_token="")
tick(SA)
f, = offen()
assert f["art"] == "verbindung" and "Clipi" in f["text"] and [a["label"] for a in gesendet[0]["actions"]] == ["Mach ich"] and inhalt(gesendet[1]["actions"][0]["url"])["n"] == ""
assert anruf.beantworten(f["code"], "nein", SA) is None and "morgen" in anruf.beantworten(f["code"], "ja", SA)
tick(SA + 5 * STUNDE)
assert not gesendet
tick(SA + 25 * STUNDE)
assert len(gesendet) == 2 and offen()[0]["art"] == "verbindung"
store.save_config(clip_expired=False)
tick(SA + 26 * STUNDE)
assert not offen(), "wieder verbunden: Frage zu"

# 10. Höchstens 4-mal am Tag und nie zwei Anrufe direkt hintereinander, egal wie viel los ist
MO2 = MO + dt.timedelta(days=7)
n = 0
for i in range(36):
    video(f"db-viel-{i}", f"Video {i}")
    tick(MO2 + dt.timedelta(minutes=10 * i))
    n += sum(1 for g in gesendet if g["priority"] == 5)
assert n == anruf.TAG_HOECHSTENS, n
for v in di.pending():
    di.reject(v["name"])
tick(MO2 + 6 * STUNDE)

# 11. Netz weg: keine Flut. Beim nächsten Versuch wird normal gefragt, die Frage geht nicht verloren
DI2 = MO2 + dt.timedelta(days=1)
video("db-netz", "Ohne Netz")
NETZ["weg"] = True
assert tick(DI2) == 60 and not offen()
NETZ["weg"] = False
tick(DI2 + dt.timedelta(minutes=1))
assert not gesendet, "erst nach dem Abstand wieder"
tick(DI2 + dt.timedelta(minutes=21))
assert len(gesendet) == 2 and len(offen()) == 1
anruf._holen_impl, merk = (lambda seit: (_ for _ in ()).throw(OSError("kein Netz"))), anruf._holen_impl
assert tick(DI2 + dt.timedelta(minutes=22)) == 10 and offen(), "Antworten gerade nicht lesbar: weiter offen"
anruf._holen_impl = merk

# 12. Ausgeschaltet: offene Fragen zu, kein Klingeln, ntfy.sh wird nicht mehr gefragt. Der Probe-Anruf geht trotzdem, auch nachts
store.save_config(anruf_on=False)
tick(DI2 + STUNDE)
assert not gesendet and not offen()
tick(DI2 + 2 * STUNDE)
assert not geholt
gesendet.clear()
assert anruf.probe(DI2.replace(hour=23)) and [g["priority"] for g in gesendet] == [2, 5] and "nur eine Probe" in offen()[0]["text"]
probe = offen()[0]
assert anruf.probe(DI2.replace(hour=23, minute=5)) and len(offen()) == 1 and offen()[0]["code"] != probe["code"], "nur die neueste Probe gilt"
store.save_config(anruf_on=True, anruf_handy="iphone")
gesendet.clear()
anruf.probe(DI2.replace(hour=23, minute=6))
assert gesendet[1]["click"] == gesendet[1]["actions"][0]["url"], "iPhone: die ganze Nachricht nimmt an"
assert anruf.beantworten(offen()[0]["code"], "ja").startswith("Klappt!") and anruf.overview(store.config())["probe"] == "ja"
store.save_config(anruf_handy="")
di.reject("db-netz")

# 13. PC lange aus und ein Kanal läuft leer: Anruf. Kurz aus, Vorrat da oder seit Tagen aus (Urlaub): keiner
import pc_status  # noqa: E402
leer = {"kugeln": {"name": "Kugel-Mühle", "verbunden": True, "pause": False, "vorrat": 2, "pro_tag": 5}}
stand, zeigen, di.stand = di.stand, pc_status.zeigen, lambda: leer
MI2 = MO2 + dt.timedelta(days=2)
for stunden, vorrat, soll in ((3, 2, 0), (30, 9, 0), (30, 2, 1), (24 * 6, 2, 0)):
    leer["kugeln"]["vorrat"] = vorrat
    pc_status.zeigen = lambda t=None, s=stunden: {"da": True, "still": s > 26, "gesehen": MI2.timestamp() - s * 3600}
    assert len(anruf.anlaesse(store.config(), {}, MI2)) == soll, (stunden, vorrat)
pc_status.zeigen = lambda t=None: {"da": True, "still": True, "gesehen": MI2.timestamp() - 30 * 3600}
text = anruf.anlaesse(store.config(), {}, MI2)["pc"]["text"]
assert "seit Dienstag nicht mehr an" in text and "Kugel-Mühle" in text, text
di.stand, pc_status.zeigen = stand, zeigen
di.pending, merk = (lambda: 1 / 0), di.pending
assert anruf.anlaesse(store.config(), {}, MI2) == {"freigabe": None}, "ein kaputter Anlass hält die anderen nicht auf"
di.pending = merk

# 14. Über HTTP: Seite und Antwort ohne Passwort, aber nur mit Code; Einstellungen nur mit Passwort; fremde Webseiten nie
server.PASSWORD = "pw"
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"
BASIC = {"Authorization": "Basic " + base64.b64encode(b"admin:pw").decode()}


def ruf(pfad, daten=None, **kopf):
    req = urllib.request.Request(BASE + pfad, data=None if daten is None else json.dumps(daten).encode() if not isinstance(daten, bytes) else daten, headers=kopf)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


video("db-http", "Über das Netz")
video("db-geheim", "Darf niemand sehen", hinweis="wartet noch")
tick(MI2)
code = offen()[0]["code"]
seite = ruf("/anruf")
assert seite[0] == 200 and b"Zentrale" in seite[1] and code.encode() not in seite[1]
assert ruf("/anruf/frage", {"c": "x" * 24})[0] == 404 and ruf("/anruf/frage", {"c": None})[0] == 404 and ruf("/anruf/frage", b"[]")[0] == 400 and ruf("/anruf/frage", {"c": "x" * 3000})[0] == 413
antwort = json.loads(ruf("/anruf/frage", {"c": code})[1])
assert antwort["videos"] == 1 and "Über das Netz" in antwort["text"] and set(antwort) == {"ok", "text", "ja", "nein", "videos"}
assert ruf(f"/anruf/video?c={code}&n=0") == (200, b"MP4DATEN-db-http") and ruf(f"/anruf/video?c={code}&n=1")[0] == 404 and ruf(f"/anruf/video?c={code}&n=-1")[0] == 404
assert ruf("/anruf/video?c=falsch&n=0")[0] == 404 and ruf("/anruf/video")[0] == 404
assert ruf("/anruf/antwort", {"c": code, "a": "ja"}, Origin="https://boese.example")[0] == 403 and not di.state_of("db-http")
assert ruf("/anruf/antwort", {"c": code, "a": "vielleicht"})[0] == 404
st, body = ruf("/anruf/antwort", {"c": code, "a": "ja"}, Origin=BASE)
assert st == 200 and "Das Video geht" in json.loads(body)["text"] and di.state_of("db-http")["status"] == "geplant"
assert ruf("/anruf/antwort", {"c": code, "a": "ja"})[0] == 404 and ruf(f"/anruf/video?c={code}&n=0")[0] == 404
assert ruf("/api/anruf/settings", {"on": False})[0] == 401 and ruf("/api/anruf/probe", {})[0] == 401
assert ruf("/api/anruf/settings", {"von": 21, "bis": 20}, **BASIC)[0] == 400 and ruf("/api/anruf/settings", {"von": "abc"}, **BASIC)[0] == 400
st, body = ruf("/api/anruf/settings", {"von": 15, "handy": "iphone"}, **BASIC)
assert st == 200 and json.loads(body)["anruf"]["von"] == 15 and store.config()["anruf_handy"] == "iphone" and store.config()["anruf_bis"] == 20
gesendet.clear()
assert ruf("/api/anruf/probe", {}, **BASIC)[0] == 200 and len(gesendet) == 2
NETZ["weg"] = True
assert ruf("/api/anruf/probe", {}, **BASIC)[0] == 502
NETZ["weg"] = False
srv.shutdown()

# 15. Codes und Themen stehen nicht im Dashboard, nicht im Protokoll und nicht in der Kopie für den PC
import sicherung  # noqa: E402
gesendet.clear()
anruf.probe()
geheim = [offen()[0]["code"], store.config()["anruf_topic"]]
dash = json.dumps(store.dashboard(), ensure_ascii=False, default=str)
assert '"anruf"' in dash and not any(g in dash for g in geheim)
assert "anruf.json" in store.GEHEIM and "anruf.json" in sicherung.OHNE_PC and sicherung.GEHEIM_CONFIG.search("anruf_topic")
assert os.stat(store.path("anruf.json")).st_mode & 0o077 == 0, "nur die App darf die Datei lesen"
print("anruf_test: ok")
