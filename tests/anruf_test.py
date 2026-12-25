"""Anruf aufs Handy (anruf.py) gegen ein nachgebautes ntfy.sh samt Handy: klingelt nur bei echten Anlässen und zu erlaubten Zeiten, sagt beim Klingeln nur, wer anruft,
wird danach zur leisen Nachricht, und Ja und Nein gelten genau einmal und genau für die gefragten Videos. Nichts geht ins Internet."""
import base64
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["SCRIPTS_REPO"] = "wer/was"
WURZEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, WURZEL)
import server  # noqa: E402  (zuerst: liest SCRIPTS_REPO)
import anruf  # noqa: E402
import durchblick_inbox as di  # noqa: E402
import push  # noqa: E402
import store  # noqa: E402

store.init()
store.save_config(base_url="http://192.168.178.50:8090")
MO = dt.datetime(2027, 1, 4, 14, 0, tzinfo=store.now().tzinfo)          # ein Montag
assert MO.weekday() == 0
UHR = [MO]
store.now = lambda: UHR[0]
STUNDE, MINUTE = dt.timedelta(hours=1), dt.timedelta(minutes=1)

# --- ntfy.sh und das Handy, nachgebaut -------------------------------------------------------------
HANDY, TOENE, ALLES, POST, NEUES, GELESEN = {}, [], [], [], threading.Condition(), []     # HANDY: was in der Leiste steht. TOENE: was man hört


class Ntfy(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def ende(self, status=200, body=b"{}"):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        roh = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path != "/":                                    # ein Knopf auf dem Handy: Text an das Antwort-Thema
            with NEUES:
                POST.append({"event": "message", "topic": self.path[1:], "time": int(store.now().timestamp()), "message": roh.decode()})
                NEUES.notify_all()
            return self.ende()
        p = json.loads(roh)
        assert len(roh) < 3500 and p["topic"] == store.config()["ntfy_topic"], "zu lang für die Handy-Dienste oder falsches Thema"
        assert p["priority"] <= 4, "Stufe 5 klingelt auch auf einem stummen Handy"
        HANDY[p.get("sequence_id") or object()] = p
        ALLES.append(p)
        if p["priority"] >= 3:
            TOENE.append(p["title"])
        self.ende()

    def do_DELETE(self):
        HANDY.pop(self.path.split("/")[2], None)
        self.ende()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        thema, seit = url.path.split("/")[1], int(urllib.parse.parse_qs(url.query)["since"][0])
        self.send_response(200)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        stueck = lambda e: (self.wfile.write(b"%x\r\n%s\r\n" % (len(z := (json.dumps(e) if isinstance(e, dict) else e).encode() + b"\n"), z)), self.wfile.flush())
        try:
            stueck({"event": "open"})
            n = 0
            while True:
                with NEUES:
                    if n >= len(POST):
                        NEUES.wait(.2)
                    neu, n = POST[n:], len(POST)
                for e in neu:
                    if e["topic"] == thema and e["time"] >= seit:
                        GELESEN.append(e["message"])
                        stueck(e)
                stueck({"event": "keepalive"})
        except OSError:
            self.close_connection = True


ntfy = ThreadingHTTPServer(("127.0.0.1", 0), Ntfy)
ntfy.daemon_threads = True
threading.Thread(target=ntfy.serve_forever, daemon=True).start()
push.SERVER = ECHT = f"http://127.0.0.1:{ntfy.server_address[1]}"
schlaf = time.sleep
anruf.time = type("Zeit", (), {"monotonic": staticmethod(time.monotonic), "sleep": staticmethod(lambda s: schlaf(min(s, .05)))})      # Pausen des Zuhörers nicht abwarten
threading.Thread(target=anruf.zuhoeren, daemon=True).start()


def bis(wahr, was):
    ende = time.monotonic() + 8
    while not wahr():
        assert time.monotonic() < ende, was
        schlaf(.01)


def tick(now):
    """Ein Durchgang der Zentrale zu dieser Uhrzeit. Gibt zurück, was dabei zu hören war."""
    UHR[0] = now
    vorher = len(TOENE)
    tick.naechster = anruf.tick()
    return TOENE[vorher:]


def video(name, titel="Dein Herz füllt 70 Badewannen", **mehr):
    di.store_file(name, "json", json.dumps({"kanal": "durchblick", "titel": titel, "beschreibung": "x", **mehr}, ensure_ascii=False).encode())
    di.store_file(name, "mp4", b"MP4DATEN-" + name.encode())


def offen():
    return [f for f in store.read("anruf.json", {})["fragen"] if f["status"] == "offen"]


def leiste():
    return [(p["title"], [a["label"] for a in p.get("actions", [])]) for p in HANDY.values()]


def tippe(label):
    """Drückt einen Knopf auf dem Handy, wie es die ntfy-App tut. Bei Links: die Adresse."""
    seq, a = next((s, a) for s, p in HANDY.items() for a in p.get("actions", []) if a["label"] == label)
    if a["clear"] if "clear" in a else False:
        HANDY.pop(seq)
    if a["action"] == "view":
        return a["url"]
    assert a["method"] == "POST" and a["url"] == f"{ECHT}/{store.config()['anruf_topic']}"
    urllib.request.urlopen(urllib.request.Request(a["url"], data=a["body"].encode(), method="POST")).read()
    n = len(POST)
    bis(lambda: len(GELESEN) >= 1 and POST[n - 1]["message"] in GELESEN, "Antwort nicht gehört")
    return a["body"]


def inhalt(url):
    roh = url.split("#", 1)[1]
    return json.loads(base64.urlsafe_b64decode(roh + "=" * (-len(roh) % 4)))


stand_von = lambda name: (di.state_of(name) or {}).get("status")
ein_ring = [("Durchblick ruft an", ["Annehmen", "Ablehnen"])]

# 1. Nichts los oder falsche Uhrzeit: kein Ton, keine Nachricht
assert not tick(MO) and not HANDY and tick.naechster == 60
video("db-eins", "Dein Herz füllt 70 Badewannen 🛁" + " sehr lang" * 30)
for falsch in (MO.replace(hour=9), MO.replace(hour=13, minute=59), MO.replace(hour=20), MO.replace(hour=23)):
    assert not tick(falsch) and not HANDY, "Schulzeit und nachts klingelt nie"

# 2. Es klingelt: Man sieht nur, wer anruft. Worum es geht, steht erst hinter „Annehmen“
assert tick(MO) == ["Durchblick ruft an"] and leiste() == ein_ring and 1 <= tick.naechster <= anruf.NACHREICHEN
ring, = HANDY.values()
f, = offen()
code, thema = f["code"], store.config()["anruf_topic"]
assert ring["priority"] == 4 and ring["message"] == "Hier tippen und rangehen" and "Herz" not in ring["title"] + ring["message"] + json.dumps(ring["actions"]), ring
assert thema != store.config()["ntfy_topic"] and push.valid_topic(thema) and code not in ring["title"] + ring["message"]
klingelt, an = ring["click"], ring["actions"][0]["url"]
assert klingelt.startswith("https://wer.github.io/was/anruf.html#") and thema not in klingelt + base64.b64encode(json.dumps(inhalt(an)).encode()).decode()
q = inhalt(an)
assert q == {**inhalt(klingelt), "a": 1} and q["c"] == code and q["b"] == "http://192.168.178.50:8090" and (q["w"], q["p"], q["s"], q["j"], q["n"]) == ("Durchblick", "durchblick", "video", "Ja, hochladen", "Nein")
assert len(q["z"]) == 1 and q["z"][0].startswith("Dein Herz füllt 70 Badewannen") and len(q["z"][0]) <= 82 and "h" not in q

# 3. Kurz danach wird daraus eine leise Nachricht: worum es geht. Vorn steht „Anhören“, falls er gerade „Annehmen“ drücken wollte
assert not tick(MO + dt.timedelta(seconds=anruf.NACHREICHEN - 1)) and leiste() == ein_ring
assert not tick(MO + dt.timedelta(seconds=anruf.NACHREICHEN)) and leiste() == [("Ein neues Video ist fertig", ["Anhören", "Nein", "Ja, hochladen"])]
leise, = HANDY.values()
assert "click" not in leise, "ein Tipp öffnet die ntfy-App, dort sind Ja und Nein immer zu sehen"
assert leise["priority"] == 2 and leise["sequence_id"] == ring["sequence_id"] and "Dein Herz" in leise["message"] and leise["message"].endswith("Soll ich es hochladen?") and tick.naechster == 60
assert not tick(MO + 30 * MINUTE) and len(ALLES) == 2, "einmal nachreichen genügt"

# 4. Keine Antwort: nach zwei Stunden noch einmal, dieselbe Frage. Die alte Nachricht ist dann weg
assert not tick(MO + 2 * STUNDE - MINUTE) and tick(MO + 2 * STUNDE) == ["Durchblick ruft an"] and leiste() == ein_ring and offen()[0]["code"] == code

# 5. Ja aus der Nachricht (geht überall): genau dieses Video, sofort, und auf dem Handy steht leise, was passiert ist
tick(MO + 2 * STUNDE + MINUTE)
alt = HANDY[next(iter(HANDY))]
POST += [{"event": "message", "topic": thema, "time": int(UHR[0].timestamp()), "message": m} for m in ("ja falscher-code-1234567890", "nichts", None, "ablehnen " + code + " 1", "ja " + code + " und mehr")]
laut = len(TOENE)
tippe("Ja, hochladen")
bis(lambda: stand_von("db-eins") == "geplant", "Ja kam nicht an")
bis(lambda: [t for t, _ in leiste()] == ["Erledigt"], leiste())
fertig, = HANDY.values()
assert re.search(r"Das Video geht (heute|morgen) um \d+ Uhr", fertig["message"]) and fertig["priority"] == 2 and len(TOENE) == laut and not offen(), fertig
assert not tick(UHR[0] + MINUTE) and [t for t, _ in leiste()] == ["Erledigt"], "das Erledigt bleibt stehen"
assert anruf.beantworten(code, "nein") is None and stand_von("db-eins") == "geplant", "jeder Code gilt einmal"
assert anruf._seit() is None, "nichts offen: niemand hört mehr zu"
HANDY.clear()

# 6. Ablehnen: sofort leise Nachricht, vier Stunden Ruhe, danach wieder. Ein alter Druck auf „Ablehnen“ zählt nicht noch einmal
DI = MO + dt.timedelta(days=1)
video("db-ab", "Blitz")
assert tick(DI) == ["Durchblick ruft an"]
druck = tippe("Ablehnen")
bis(lambda: store.read("anruf.json", {})["ruhe"], "Ablehnen kam nicht an")
assert not HANDY and not tick(DI + dt.timedelta(seconds=5)) and leiste() == [("Ein neues Video ist fertig", ["Anhören", "Nein", "Ja, hochladen"])]
ueber = anruf.overview(store.config())
assert ueber["ruhe"] == DI.timestamp() + anruf.RUHE and ueber["offen"][0]["status"] == "abgelehnt", ueber
video("db-ab2", "Kommt in der Ruhe dazu")
assert not tick(DI + 3 * STUNDE) and not tick(DI + 4 * STUNDE - MINUTE) and tick(DI + 4 * STUNDE) == ["Durchblick ruft an"]
frage, = offen()
assert frage["ja"] == "Ja, beide" and frage["code"] != code and not anruf.ablehnen(druck.split()[1], 1) and anruf.overview(store.config())["ruhe"] == 0
assert "h" not in inhalt(tippe("Annehmen")) and not HANDY

# 7. Mehrere Videos: eine Frage für alle. Kommt eins dazu, wird neu gefragt. Wer noch auf die alte Nachricht antwortet, meint die Videos von damals
MI = MO + dt.timedelta(days=2)
for n in ("db-ab", "db-ab2"):
    di.reject(n)
video("db-zwei", "Blitz")
video("db-drei", "Wolke")
tick(MI)
erste, = offen()
assert (erste["spruch"], erste["ja"], erste["wer"], erste["bild"], sorted(erste["zeilen"])) == ("zwei", "Ja, beide", "Durchblick", "durchblick", ["Blitz", "Wolke"]), erste
video("db-vier", "Gehirn")
video("db-kind", "Für die Kleinen", fuer_kinder=True)
tick(MI + 2 * STUNDE)
zweite, = offen()
assert zweite["code"] != erste["code"] and (zweite["spruch"], zweite["ja"], len(zweite["stuecke"])) == ("mehrere", "Ja, alle", 3) and "db-kind" not in json.dumps(zweite)
assert "2 Videos sind freigegeben" in anruf.beantworten(erste["code"], "ja")["text"] and [stand_von(n) for n in ("db-zwei", "db-drei", "db-vier")] == ["geplant", "geplant", None]
video("db-spaet", "Kommt nach der Frage")
a = anruf.beantworten(zweite["code"], "ja")
assert "Das Video geht" in a["text"] and a["spruch"] == "ja" and stand_von("db-vier") == "geplant" and not stand_von("db-spaet") and not stand_von("db-kind"), "nur, wonach gefragt wurde"

# 8. Nein zu einem Video: abgelehnt. Nein zu mehreren: nichts passiert, die Zentrale fragt nur nicht mehr
DO = MO + dt.timedelta(days=3)
tick(DO), tick(DO + MINUTE)
tippe("Nein")
bis(lambda: stand_von("db-spaet") == "abgelehnt", "Nein kam nicht an")
video("db-fuenf", "Eins")
video("db-sechs", "Zwei")
tick(DO + STUNDE)
a = anruf.beantworten(offen()[0]["code"], "nein")
assert "einzeln" in a["text"] and a["spruch"] == "nein" and not stand_von("db-fuenf")
assert not tick(DO + 2 * STUNDE) and not offen()
di.reject("db-fuenf"), di.reject("db-sechs")

# 9. In der Zentrale schon entschieden: Frage zu, die Nachricht verschwindet vom Handy, kein weiteres Klingeln
HANDY.clear()
video("db-sieben", "Schon entschieden")
assert tick(DO + 3 * STUNDE) and tick(DO + 3 * STUNDE + MINUTE) == [] and HANDY
di.approve("db-sieben", UHR[0].timestamp())
assert not tick(DO + 3 * STUNDE + 2 * MINUTE) and not HANDY and not offen()
di.store_file("db-sieben2", "json", b'{"kanal": "durchblick", "titel": "Weg"}'), di.store_file("db-sieben2", "mp4", b"x")
tick(DO + 4 * STUNDE)
code = offen()[0]["code"]
di.approve("db-sieben2", UHR[0].timestamp())
assert anruf.beantworten(code, "ja") == {"art": "freigabe", "text": "Darum hast du dich schon gekümmert.", "spruch": "", "seq": anruf._lesen()["fragen"][-1]["seq"]}, "sagt nicht „wird hochgeladen“, wenn nichts mehr zu tun war"

# 10. Video mit Warnung der Prüfung: einzeln fragen und den Grund nennen
FR = MO + dt.timedelta(days=4)
HANDY.clear()
video("db-warn", "Leiser Ton", hinweis="Der Ton ist zu leise.")
tick(FR), tick(FR + MINUTE)
assert offen()[0]["spruch"] == "hinweis" and "Die Prüfung meldet: Der Ton ist zu leise. Soll ich es trotzdem hochladen?" in next(iter(HANDY.values()))["message"]
assert inhalt(tippe("Anhören"))["h"] == "Der Ton ist zu leise" and HANDY, "Anhören lässt die Nachricht stehen, dort sind Ja und Nein"
di.reject("db-warn")

# 11. Verbindung weg: „Mach ich“ und der Weg in die Zentrale, kein Nein. Einen Tag später immer noch weg: wieder fragen
SA = MO + dt.timedelta(days=5) - 4 * STUNDE             # Samstag 10 Uhr, am Wochenende geht es früher los
HANDY.clear()
store.save_config(clip_expired=True, clip_token="")
assert tick(SA) == ["Zentrale ruft an"] and not tick(SA + MINUTE)
assert leiste() == [("Eine Verbindung zu YouTube ist abgelaufen", ["Anhören", "Zentrale öffnen", "Mach ich"])] and tippe("Zentrale öffnen") == "http://192.168.178.50:8090/#kanal/kanaele"
f, = offen()
assert "Clipi" in f["text"] and f["zeilen"] == ["Clipi"] and "n" not in inhalt(tippe("Anhören")) and anruf.beantworten(f["code"], "nein") is None
assert "morgen" in anruf.beantworten(f["code"], "ja")["text"] and not tick(SA + 5 * STUNDE) and not HANDY, "von der Seite beantwortet: Nachricht weg"
assert tick(SA + 25 * STUNDE) == ["Zentrale ruft an"]
store.save_config(clip_expired=False)
assert not tick(SA + 26 * STUNDE) and not offen() and not HANDY, "wieder verbunden: Frage zu"

# 12. Höchstens 4-mal am Tag und nie zwei Anrufe direkt hintereinander, egal wie viel los ist. Nach fünfmal Klingeln ohne Antwort ist Schluss
MO2 = MO + dt.timedelta(days=7)
wann = []
for i in range(72):
    if i % 2 == 0:
        video(f"db-viel-{i}", f"Video {i}")
    wann += [i * 5] * len(tick(MO2 + 5 * i * MINUTE))
    for f in offen():
        f["status"] == "offen" and i % 6 == 5 and anruf.beantworten(f["code"], "nein")
assert len(wann) == anruf.TAG_HOECHSTENS and all(b - a >= 20 for a, b in zip(wann, wann[1:])), wann
for v in di.pending():
    di.reject(v["name"])
tick(MO2 + 6 * STUNDE)
video("db-stur", "Keiner geht ran")
n = sum(len(tick(MO2 + dt.timedelta(days=1, minutes=10 * i))) for i in range(6 * 24 * 9))
assert n == anruf.MAX_KLINGELN and not offen() and anruf.overview(store.config())["letzte"][0]["status"] == "keine Antwort", n
di.reject("db-stur")

# 13. Netz weg: keine Flut, die Frage geht nicht verloren. Kommt nur die leise Nachricht nicht durch, folgt sie eine Minute später
DI2 = MO2 + dt.timedelta(days=15)
HANDY.clear()
video("db-netz", "Ohne Netz")
push.SERVER = "http://127.0.0.1:9"
assert not tick(DI2) and not offen()
push.SERVER = ECHT
assert not tick(DI2 + MINUTE), "erst nach dem Abstand wieder"
assert tick(DI2 + 21 * MINUTE) == ["Durchblick ruft an"] and len(offen()) == 1
push.SERVER = "http://127.0.0.1:9"
tick(DI2 + 22 * MINUTE)
assert leiste() == ein_ring and offen()
push.SERVER = ECHT
tick(DI2 + 23 * MINUTE)
assert leiste() == [("Ein neues Video ist fertig", ["Anhören", "Nein", "Ja, hochladen"])]

# 14. Ausgeschaltet: offene Fragen zu, kein Klingeln, Nachricht weg. Der Probe-Anruf geht trotzdem, auch nachts
store.save_config(anruf_on=False)
assert not tick(DI2 + STUNDE) and not offen() and not HANDY
UHR[0] = DI2.replace(hour=23)
assert anruf.probe() and leiste() == [("Zentrale ruft an", ["Annehmen", "Ablehnen"])]
erste, = offen()
assert not tick(UHR[0] + MINUTE / 2) and leiste()[0][0] == "Zentrale ruft an", "bei der Probe bleibt Zeit, um den Klingelton einzustellen"
assert not tick(UHR[0] + MINUTE) and leiste() == [("Probe-Anruf", ["Anhören", "Nein", "Ja"])]
assert anruf.probe() and len(offen()) == 1 and offen()[0]["code"] != erste["code"], "nur die neueste Probe klingelt"
tippe("Ablehnen")
bis(lambda: anruf.overview(store.config())["probe"] == "abgelehnt", "Ablehnen bei der Probe")
assert not anruf.overview(store.config())["ruhe"], "eine abgelehnte Probe macht keine Ruhe"
tick(UHR[0] + MINUTE)
tippe("Ja")
bis(lambda: anruf.overview(store.config())["probe"] == "ja", "Ja bei der Probe")
bis(lambda: any(p["message"].startswith("Klappt!") for p in HANDY.values()), leiste())
store.save_config(anruf_on=True)
di.reject("db-netz")

# 15. PC lange aus und ein Kanal läuft leer: Anruf. Kurz aus, Vorrat da oder seit Tagen aus (Urlaub): keiner
import pc_status  # noqa: E402
leer = {"kugeln": {"name": "Kugel-Mühle", "verbunden": True, "pause": False, "vorrat": 2, "pro_tag": 5}}
stand, zeigen, di.stand = di.stand, pc_status.zeigen, lambda: leer
MI2 = MO2 + dt.timedelta(days=16)
for stunden, vorrat, soll in ((3, 2, 0), (30, 9, 0), (30, 2, 1), (24 * 6, 2, 0)):
    leer["kugeln"]["vorrat"] = vorrat
    pc_status.zeigen = lambda t=None, s=stunden: {"da": True, "still": s > 26, "gesehen": MI2.timestamp() - s * 3600}
    assert len(anruf.anlaesse(store.config(), {}, MI2)) == soll, (stunden, vorrat)
pc_status.zeigen = lambda t=None: {"da": True, "still": True, "gesehen": MI2.timestamp() - 30 * 3600}
a = anruf.anlaesse(store.config(), {}, MI2)["pc"]
assert "Seit Dienstag war er nicht mehr an" in a["text"] and a["zeilen"] == ["Kugel-Mühle"] and a["spruch"] == "pc", a
di.stand, pc_status.zeigen = stand, zeigen
di.pending, merk = (lambda: 1 / 0), di.pending
assert anruf.anlaesse(store.config(), {}, MI2) == {"freigabe": None}, "ein kaputter Anlass hält die anderen nicht auf"
di.pending = merk

# 16. Über HTTP: Seite und Antwort ohne Passwort, aber nur mit Code; Einstellungen nur mit Passwort; fremde Webseiten nie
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


HANDY.clear()
video("db-http", "Über das Netz")
video("db-geheim", "Darf niemand sehen", hinweis="wartet noch")
tick(MI2)
code = offen()[0]["code"]
seite = ruf("/anruf")
assert seite[0] == 200 and b"Zentrale" in seite[1] and code.encode() not in seite[1]
assert ruf("/anruf/frage", {"c": "x" * 24})[0] == 404 and ruf("/anruf/frage", {"c": None})[0] == 404 and ruf("/anruf/frage", b"[]")[0] == 400 and ruf("/anruf/frage", {"c": "x" * 3000})[0] == 413
antwort = json.loads(ruf("/anruf/frage", {"c": code})[1])
assert antwort == {"ok": True, "w": "Durchblick", "p": "durchblick", "s": "video", "k": "Neues Video", "z": ["Über das Netz"], "h": "", "j": "Ja, hochladen", "n": "Nein", "videos": 1}, antwort
assert ruf(f"/anruf/film?c={code}&n=0") == (200, b"MP4DATEN-db-http") and ruf(f"/anruf/film?c={code}&n=1")[0] == 404 and ruf(f"/anruf/film?c={code}&n=-1")[0] == 404
assert ruf("/anruf/film?c=falsch&n=0")[0] == 404 and ruf("/anruf/film")[0] == 404
assert ruf("/anruf/antwort", {"c": code, "a": "ja"}, Origin="https://boese.example")[0] == 403 and not stand_von("db-http")
assert ruf("/anruf/antwort", {"c": code, "a": "vielleicht"})[0] == 404
assert ruf("/anruf/antwort", {"c": code, "a": "ablehnen"}, Origin=BASE)[0] == 200 and ruf("/anruf/antwort", {"c": code, "a": "ablehnen"})[0] == 404 and store.read("anruf.json", {})["ruhe"]
st, body = ruf("/anruf/antwort", {"c": code, "a": "ja"}, Origin=BASE)
body = json.loads(body)
assert st == 200 and "Das Video geht" in body["text"] and body["spruch"] == "ja" and body["url"] == "/#durchblick" and stand_von("db-http") == "geplant", body
assert ruf("/anruf/antwort", {"c": code, "a": "ja"})[0] == 404 and ruf(f"/anruf/film?c={code}&n=0")[0] == 404
for pfad, art in (("/anruf/video.mp3", 200), ("/anruf/durchblick.jpg", 200), ("/anruf/zeichen-192.png", 200), ("/anruf/seite.webmanifest", 200), ("/anruf/gibtsnicht.mp3", 404), ("/anruf/..%2fanruf.html", 401), ("/anruf/../../server.py", 401)):
    assert ruf(pfad)[0] == art, pfad
assert ruf("/api/anruf/settings", {"on": False})[0] == 401 and ruf("/api/anruf/probe", {})[0] == 401
assert ruf("/api/anruf/settings", {"von": 21, "bis": 20}, **BASIC)[0] == 400 and ruf("/api/anruf/settings", {"von": "abc"}, **BASIC)[0] == 400
st, body = ruf("/api/anruf/settings", {"von": 15}, **BASIC)
assert st == 200 and json.loads(body)["anruf"]["von"] == 15 and store.config()["anruf_bis"] == 20
HANDY.clear()
assert ruf("/api/anruf/probe", {}, **BASIC)[0] == 200 and leiste() == [("Zentrale ruft an", ["Annehmen", "Ablehnen"])]
body = json.loads(ruf("/anruf/antwort", {"c": offen()[0]["code"], "a": "ja"})[1])
assert body["url"] == "https://wer.github.io/was/klingelton.html" and body["spruch"] == "danke", body
push.SERVER = "http://127.0.0.1:9"
assert ruf("/api/anruf/probe", {}, **BASIC)[0] == 502
push.SERVER = ECHT
srv.shutdown()

# 17. Ohne Adresse einer Anruf-Seite gibt es nichts anzunehmen: dann sagt schon das Klingeln, worum es geht
HANDY.clear()
os.environ["SCRIPTS_REPO"], basis = "", store.config()["base_url"]
store.save_config(base_url="")
anruf.probe()
assert leiste() == [("Probe-Anruf", ["Nein", "Ja"])] and next(iter(HANDY.values()))["priority"] == 4
os.environ["SCRIPTS_REPO"] = "wer/was"
store.save_config(base_url=basis)

# 18. Codes und Themen stehen nicht im Dashboard, nicht im Protokoll und nicht in der Kopie für den PC
import sicherung  # noqa: E402
anruf.probe()
geheim = [offen()[0]["code"], store.config()["anruf_topic"]]
dash = json.dumps(store.dashboard(), ensure_ascii=False, default=str)
assert '"anruf"' in dash and not any(g in dash for g in geheim)
assert "anruf.json" in store.GEHEIM and "anruf.json" in sicherung.OHNE_PC and sicherung.GEHEIM_CONFIG.search("anruf_topic")
assert os.stat(store.path("anruf.json")).st_mode & 0o077 == 0, "nur die App darf die Datei lesen"

# 19. Der Klingelton (Stufe 4) gehört dem Anruf allein, und nichts in der App benutzt Stufe 5
for datei in glob.glob(os.path.join(WURZEL, "*.py")):
    text = open(datei, encoding="utf-8").read()
    assert "priority=5" not in text and (datei.endswith("anruf.py") or not re.search(r"priority=4", text)), datei

# 20. Jeder Spruch ist als Ton da, die Seite kennt seinen Text, und die Zeiten passen zur Länge. Jeder Kanal hat ein Bild
html = open(os.path.join(WURZEL, "docs", "anruf.html"), encoding="utf-8").read()
SPRUECHE = {n: (t, json.loads(z)) for n, t, z in re.findall(r'^    (\w+): \["([^"]+)", (\[[\d., ]+\])\]', html, re.M)}
quelle = open(os.path.join(WURZEL, "anruf.py"), encoding="utf-8").read()
benutzt = set(re.findall(r'"spruch": "(\w+)"', quelle)) | {"hinweis", "video", "zwei", "mehrere"}
assert benutzt == set(SPRUECHE), benutzt ^ set(SPRUECHE)
for name in list(SPRUECHE) + ["ja", "nein", "danke", "klingelton-sanft", "klingelton-glocken", "klingelton-gitarre"]:
    pfad = os.path.join(WURZEL, "docs", "anruf", name + ".mp3")
    dauer = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", pfad], capture_output=True, text=True, check=True).stdout)
    if name in SPRUECHE:
        text, zeiten = SPRUECHE[name]
        assert len(re.findall(r"[^.!?]+[.!?]+", text)) == len(zeiten) - 1 and zeiten == sorted(zeiten) and dauer - .4 <= zeiten[-1] <= dauer + .1, (name, dauer, zeiten)
for kid, k in di.KANAELE.items():
    assert k.get("zu") or os.path.exists(os.path.join(WURZEL, "docs", "anruf", kid + ".jpg")), kid
print("anruf_test: ok")
