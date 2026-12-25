"""Briefkasten (briefkasten.py): Upload-Seite des Kunden > verschlüsselte Nachrichten > Google Drive > Zentrale. Mit nachgebauten Diensten, ohne Netz.

Mit NTFY_URL=http://127.0.0.1:… läuft derselbe Test gegen einen echten ntfy-Server.
"""
import hashlib
import json
import os
import re
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import store  # noqa: E402

store.init()

import briefkasten as bk  # noqa: E402
import kunden  # noqa: E402
import kunden_ersatz  # noqa: E402

g = kunden_ersatz.google()
bote = None if os.environ.get("NTFY_URL") else kunden_ersatz.ntfy()
bk.NTFY = os.environ.get("NTFY_URL") or bote.url
bk.GOOGLE, bk.TOKEN = g.url, g.url + "/token"
bk.SEITE = "https://beispiel.github.io/auto/hochladen.html"

# --- 1. Verschlüsselung: nur mit dem Code lesbar, Richtung und Inhalt lassen sich nicht vertauschen -----------
k = kunden.neu("Friseur Müller")
code = k["code"]
an, ab, key = bk.schluessel(code)
assert an != ab and code not in an + ab and re.fullmatch(r"kv-[0-9a-f]{40}", an) and len(key) == 32
brief = bk.packen(code, "an", {"art": "hallo", "id": "1"})
assert "hallo" not in brief and bk.auspacken(code, "an", brief) == {"art": "hallo", "id": "1"}
assert bk.auspacken(code, "ab", brief) is None, "Eine Frage lässt sich nicht als Antwort zurückspiegeln"
assert bk.auspacken(kunden.neu("Fremder")["code"], "an", brief) is None
assert bk.auspacken(code, "an", brief[:-4] + "AAAA") is None and bk.auspacken(code, "an", "kein brief ä") is None
# Fester Prüfwert: die Upload-Seite (JavaScript) muss auf dieselben Themen kommen
assert bk.schluessel("probe")[0] == "kv-" + hashlib.sha256(b"probe|an").hexdigest()[:40]

# --- 2. Google Drive verbinden und den ganzen Weg einmal selbst testen --------------------------------------
assert bk.stand()["verbunden"] is False
store.save_config(analytics_client_id="cid", analytics_client_secret="csec")
try:
    bk.verbinden("tok", "https://www.googleapis.com/auth/youtube")
    raise AssertionError("Ohne Häkchen bei Drive geht es nicht")
except ValueError as e:
    assert "Häkchen" in str(e)
assert not store.config().get("drive_token")
bk.verbinden("erneuern", "openid " + bk.SCOPE)
st = bk.stand()
assert st["verbunden"] and st["konto"] == "julius@beispiel.de" and st["geprueft"] and not st["fehler"], st
assert "erneuern" not in json.dumps(st), "Zugang nie in der Oberfläche"
assert [f["name"] for f in g.d.dateien.values()] == ["Kundenvideos"], "Die Testdatei ist wieder weg"

# Google lässt die Upload-Seite nicht zu: der Test merkt es und sagt es klar
g.d.cors_an = False
assert bk.selbsttest() is False and "Upload-Seite" in bk.stand()["fehler"], bk.stand()
g.d.cors_an = True
# Drive-Schnittstelle ist im Google-Projekt noch aus: genau den Link zum Einschalten zeigen
g.d.api_aus = True
assert bk.selbsttest() is False and "overview?project=123" in bk.stand()["link"], bk.stand()
g.d.api_aus = False
assert bk.selbsttest() is True and not bk.stand()["fehler"] and not bk.stand()["link"]

# --- 3. Die Zentrale hört zu --------------------------------------------------------------------------------
threading.Thread(target=bk.hoeren, daemon=True).start()


class Seite:
    """Spielt die Upload-Seite: schreibt an das eine Thema, hört auf dem anderen."""

    def __init__(self, code):
        self.code, self.da = code, {}
        self.an, self.ab, _ = bk.schluessel(code)
        self.n = 0
        offen = threading.Event()

        def hoeren():
            r = urllib.request.urlopen(f"{bk.NTFY}/{self.ab}/json?since=30s", timeout=60)
            for zeile in r:
                m = json.loads(zeile)
                if m["event"] == "open":
                    offen.set()
                if m["event"] == "message":
                    a = bk.auspacken(self.code, "ab", m["message"])
                    self.da.setdefault(a["zu"], []).append(a)
        threading.Thread(target=hoeren, daemon=True).start()
        assert offen.wait(5)

    def schreibe(self, **f):
        self.n += 1
        f.setdefault("id", f"{id(self)}-{self.n}")
        urllib.request.urlopen(urllib.request.Request(f"{bk.NTFY}/{self.an}", bk.packen(self.code, "an", f).encode(), method="POST"), timeout=10).read()
        return f["id"]

    def frage(self, warte=8, **f):
        i, ende = self.schreibe(**f), time.time() + warte
        while time.time() < ende:
            if i in self.da:
                return self.da[i][0]
            time.sleep(0.02)
        return None


def warte_auf(was, text, sek=10):
    ende = time.time() + sek
    while time.time() < ende:
        r = was()
        if r:
            return r
        time.sleep(0.03)
    raise AssertionError("Zu lange gewartet: " + text)


s = Seite(code)
a = s.frage(art="hallo")
assert a and a["name"] == "Friseur Müller" and set(a) == {"zu", "name"}, "Der Kunde erfährt nur seinen eigenen Namen"

# Ein neuer Kunde ist sofort erreichbar, ohne Neustart und ohne lange Wartezeit
t0 = time.time()
k2 = kunden.neu("Gärtner Schmidt")
bk.wecken()
a = Seite(k2["code"]).frage(art="hallo")
assert a and a["name"] == "Gärtner Schmidt" and time.time() - t0 < 6, (a, time.time() - t0)

# --- 4. Upload in Stücken direkt zu Google, dann holt die Zentrale die Datei ----------------------------------
FILM = b"\x00\x00\x00\x18ftypmp42" + os.urandom(700_000)


def hochladen(url, daten, stueck=256 * 1024, bis=None):
    """Wie die Seite: Stücke mit Content-Range, 308 heißt weiter."""
    da = 0
    while da < len(daten):
        teil = daten[da:da + stueck]
        r = urllib.request.Request(url, teil, method="PUT", headers={"Content-Range": f"bytes {da}-{da + len(teil) - 1}/{len(daten)}", "Origin": "https://beispiel.github.io"})
        try:
            with urllib.request.urlopen(r, timeout=10) as x:
                assert x.headers["Access-Control-Allow-Origin"] == "https://beispiel.github.io"
                return json.loads(x.read())
        except urllib.error.HTTPError as e:
            assert e.code == 308, e.code
            da += len(teil)
            if bis and da >= bis:
                return None


a = s.frage(art="platz", name="Mein Salon.mov", groesse=len(FILM), typ="video/quicktime", notiz="Warum hält ein Schnitt nur 2 Wochen?")
assert a and a["url"].startswith(g.url) and a["video"].startswith("v-"), a
v = kunden.video(a["video"])
assert v["status"] == "laedt" and v["weg"] == "link" and v["notiz"].startswith("Warum") and v["name"] == "Mein Salon"
hochladen(a["url"], FILM)
assert s.frage(art="fertig", video=a["video"])["ok"] is True
warte_auf(lambda: kunden.video(v["id"])["status"] == "wartet", "Video geholt")
v = kunden.video(v["id"])
assert open(kunden.pfad(v), "rb").read() == FILM and v["datei"] == v["id"] + ".mov"
ordner = {f["name"]: f for f in g.d.dateien.values()}
assert ordner["Friseur Müller"]["eltern"] == ordner["Kundenvideos"]["id"], "Drive bleibt aufgeräumt: Kundenvideos > Kunde"
assert ordner["Mein Salon.mov"]["eltern"] == ordner["Friseur Müller"]["id"]

# Dieselbe Frage noch einmal (Funkloch): gleiche Antwort, kein zweiter Eintrag
i = s.schreibe(art="platz", name="b.mp4", groesse=1000, typ="video/mp4", notiz="")
warte_auf(lambda: i in s.da, "erste Antwort")
s.schreibe(art="platz", name="b.mp4", groesse=1000, typ="video/mp4", notiz="", id=i)
warte_auf(lambda: len(s.da[i]) == 2, "zweite Antwort")
assert s.da[i][0] == s.da[i][1] and sum(x["name"] == "b" for x in kunden.laden()["videos"]) == 1

# Die Meldung „fertig“ kommt nie an (Handy aus): die Zentrale findet das Video beim nächsten Nachsehen trotzdem
a = s.frage(art="platz", name="c.mp4", groesse=len(FILM), typ="video/mp4", notiz="")
hochladen(a["url"], FILM)
assert kunden.video(a["video"])["status"] == "laedt"
bk.nachsehen()
assert kunden.video(a["video"])["status"] == "wartet"

# Halb hochgeladen: noch nichts da, nach einer guten Woche wird der Eintrag aufgeräumt
h = s.frage(art="platz", name="halb.mp4", groesse=len(FILM), typ="video/mp4", notiz="")
hochladen(h["url"], FILM, bis=256 * 1024)
assert s.frage(art="fertig", video=h["video"])["ok"] is False
bk.nachsehen()
assert kunden.video(h["video"])["status"] == "laedt"
kunden.video_setzen(h["video"], at="2026-01-01T10:00:00+01:00")
bk.nachsehen()
assert all(x["id"] != h["video"] for x in kunden.laden()["videos"])

# Unterwegs beschädigt: wird nicht genommen, nächstes Mal neuer Versuch
a = s.frage(art="platz", name="d.mp4", groesse=len(FILM), typ="video/mp4", notiz="")
hochladen(a["url"], FILM)
g.d.kaputt = True
bk.nachsehen()
assert kunden.video(a["video"])["status"] == "laedt"
g.d.kaputt = False
bk.nachsehen()
assert kunden.video(a["video"])["status"] == "wartet"

# --- 5. Grenzen und Missbrauch --------------------------------------------------------------------------------
assert "Video" in s.frage(art="platz", name="virus.exe", groesse=10, typ="", notiz="")["fehler"]
assert "4 GB" in s.frage(art="platz", name="riesig.mp4", groesse=9 * 1024 ** 3, typ="", notiz="")["fehler"]
assert "fehler" in s.frage(art="platz", name="x.mp4", groesse="viel", typ="", notiz="")
assert "fehler" in s.frage(art="gibtsnicht")
assert s.frage(art="fertig", video=kunden.video_neu(k2["id"], "fremd", ".mp4", 5, "link")["id"])["ok"] is False, "Fremde Videos gehen niemanden etwas an"
# Alte Nachrichten: niemand wartet mehr darauf
assert bk.bearbeiten(k["id"], {"time": time.time() - 900, "message": bk.packen(code, "an", {"art": "hallo", "id": "alt"})}) is None
# Zu viele Nachrichten mit einem bekannten Link: die Zentrale antwortet nicht mehr, sonst wäre ntfy für die Push-Nachrichten verbraucht
merk = dict(bk._gezaehlt)
bk._gezaehlt[k["id"]] = [time.time()] * bk.PRO_STUNDE
assert s.frage(warte=1.0, art="hallo") is None
bk._gezaehlt.clear()
bk._gezaehlt.update(merk)
# Tagesgrenze
alt = bk.PRO_TAG
bk.PRO_TAG = sum(x["kunde"] == k["id"] and x["weg"] == "link" for x in kunden.laden()["videos"])
assert "morgen" in s.frage(art="platz", name="e.mp4", groesse=1000, typ="video/mp4", notiz="")["fehler"].lower()
bk.PRO_TAG = alt

# --- 6. Neuer Link: der alte ist tot, der neue geht sofort -------------------------------------------------------
neu = kunden.neuer_code(k["id"])
bk.wecken()
assert Seite(neu).frage(art="hallo")["name"] == "Friseur Müller"
assert s.frage(warte=1.2, art="hallo") is None, "Der alte Link antwortet nicht mehr"

# --- 7. Drive ist nur der Briefkasten: geholte Kopien verschwinden nach 14 Tagen, oder früher, wenn der Platz knapp wird ---
da = lambda: sorted(f["name"] for f in g.d.dateien.values() if "daten" in f)
assert da() == ["Mein Salon.mov", "c.mp4", "d.mp4"], da()
bk.aufraeumen()
assert len(da()) == 3
s2 = Seite(neu)
g.d.platz = sum(len(f.get("daten", b"")) for f in g.d.dateien.values()) + bk.DRIVE_RESERVE + 1000
a = s2.frage(art="platz", name="passt.mp4", groesse=len(FILM), typ="video/mp4", notiz="")
assert "url" in a and da() == ["c.mp4", "d.mp4"], (a, da())
g.d.platz = 1000
assert "Platz" in s2.frage(art="platz", name="nicht.mp4", groesse=len(FILM), typ="video/mp4", notiz="")["fehler"]
g.d.platz = 15 * 1024 ** 3
assert all(os.path.exists(kunden.pfad(x)) for x in kunden.laden()["videos"] if x["status"] == "wartet"), "Gelöscht wird nur, was hier sicher liegt"
a = s2.frage(art="platz", name="alt.mp4", groesse=len(FILM), typ="video/mp4", notiz="")
hochladen(a["url"], FILM)
bk.nachsehen()
kunden.video_setzen(a["video"], da_at="2026-01-01T10:00:00+01:00")
bk.aufraeumen()
assert da() == [], da()

# --- 8. Zugang abgelaufen: klare Meldung statt Rätsel ----------------------------------------------------------------
g.d.abgelaufen, g.d.zugang = True, "zugang-2"
bk._zugang_weg()
a = s2.frage(art="platz", name="f.mp4", groesse=1000, typ="video/mp4", notiz="")
assert "ein paar Minuten" in a["fehler"] and "token" not in a["fehler"].lower(), a
assert "neu verbinden" in bk.stand()["fehler"], bk.stand()
bk.trennen()
assert not bk.stand()["verbunden"] and not store.config().get("drive_token")

# --- 9. Nichts Geheimes im Protokoll ------------------------------------------------------------------------------------
log = json.dumps(store.state()["events"], ensure_ascii=False)
assert not any(x in log for x in (code, neu, "erneuern", "zugang-1", "csec", an)), log

print("briefkasten_test ok", "(echter ntfy-Server)" if os.environ.get("NTFY_URL") else "")
