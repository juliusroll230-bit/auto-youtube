"""Kunden in der Zentrale: alles nur mit Passwort, klar getrennt, nichts ohne Freigabe (echter Server auf freiem Port, kein Google, kein Buffer)."""
import base64, json, os, sys, tempfile, threading, urllib.error, urllib.parse, urllib.request
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["SCRIPTS_REPO"] = "jemand/videos"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import briefkasten as bk, kunden, kundenschnitt, push, server, store
from http.server import ThreadingHTTPServer

store.init()
store.save_config(ntfy_topic="test-thema", ntfy_on=True, base_url="http://zentrale.local", analytics_client_id="cid", analytics_client_secret="geheim-client")
server.PASSWORD = "pw"
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
basic = {"Authorization": "Basic " + base64.b64encode(b"admin:pw").decode()}


class Bleib(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


auf = urllib.request.build_opener(Bleib)


def call(weg, daten=None, kopf=basic, methode=None):
    try:
        with auf.open(urllib.request.Request(base + weg, data=daten, headers=kopf, method=methode)) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def post(weg, **daten):
    code, body, _ = call("/api/kunden/" + weg, json.dumps(daten).encode(), {**basic, "Content-Type": "application/json"}, "POST")
    return code, json.loads(body)


def liste():
    code, body, _ = call("/api/kunden")
    assert code == 200, body
    return json.loads(body)


# Ohne Passwort geht gar nichts
for weg, methode in (("/api/kunden", "GET"), ("/api/kunden/neu", "POST"), ("/api/kunden/upload?kunde=x&filename=a.mp4", "POST"), ("/kunden/clip/x.mp4", "GET"),
                     ("/kunden/bild/x.jpg", "GET"), ("/api/kunden/qr.svg?id=x", "GET")):
    assert call(weg, b"{}" if methode == "POST" else None, {}, methode)[0] == 401, weg
print("nur mit Passwort ok")

# Kunde anlegen, ändern, Link
assert liste()["kunden"] == [] and liste()["drive"]["verbunden"] is False
geweckt = []
bk.wecken = lambda: geweckt.append(1)
assert post("neu", name="")[0] == 400
code, r = post("neu", name="Bäckerei Krümelglück", aufruf="Jetzt Brot bestellen")
kid = r["id"]
assert code == 200 and len(geweckt) == 1, "Der Briefkasten muss sofort auf den neuen Link hören"
assert post("neu", name="Bäckerei Krümelglück")[0] == 400
k = liste()["kunden"][0]
assert k["link"].startswith("https://jemand.github.io/videos/hochladen.html#") and k["aufruf"] == "Jetzt Brot bestellen"
assert post("aendern", id=kid, felder={"zeiten": [9, 18], "clips": 2})[0] == 200
assert liste()["kunden"][0]["zeiten"] == [9, 18]
assert post("aendern", id=kid, felder={"zeiten": []})[0] == 400
assert post("aendern", id="gibtesnicht", felder={})[0] == 404
assert post("aendern", id=kid, felder="quatsch")[0] == 400
assert post("link", id=kid)[0] == 200 and liste()["kunden"][0]["link"] != k["link"] and len(geweckt) == 2
code, body, kopf = call(f"/api/kunden/qr.svg?id={kid}")
assert code == 200 and b"<svg" in body and kopf["Content-Type"].startswith("image/svg")
assert call("/api/kunden/qr.svg?id=x")[0] == 404
assert post("quatsch")[0] == 404
print("kunde anlegen ok")

# Eigener Upload in der Zentrale
mp4 = b"\x00\x00\x00\x18ftypmp42" + b"v" * 5000
hoch = lambda name, daten, kunde=kid: call(f"/api/kunden/upload?" + urllib.parse.urlencode({"kunde": kunde, "filename": name, "notiz": "Neues Brot"}), daten, basic, "POST")  # noqa: E731
assert hoch("a.exe", mp4)[0] == 400 and hoch("a.mp4", b"kein Video, nur Text" * 20)[0] == 400 and hoch("a.mp4", mp4, "x")[0] == 404
gross = hoch("a.mp4", b"kein Video, nur Text" * 1500000)
assert gross[0] == 400 and "Video" in json.loads(gross[1])["error"], "Auch bei großen Dateien muss die Meldung im Browser ankommen"
assert liste()["videos"] == []
code, body, _ = hoch("Backstube.mp4", mp4)
vid = json.loads(body)["id"]
v = liste()["videos"][0]
assert code == 200 and (v["status"], v["name"], v["notiz"], v["weg"]) == ("wartet", "Backstube", "Neues Brot", "selbst"), v
print("eigener upload ok")

# Schneiden im Hintergrund, danach wartet alles auf Julius
schritte = []


def schnitt(quelle, ordner, k_, v_, melde):
    melde("Hört zu, 40 %")
    schritte.append(liste()["videos"][0]["schritt"])
    out = []
    for i in (1, 2):
        for endung, daten in ((".mp4", b"FILM%d" % i), (".jpg", b"BILD"), (".json", b"{}"), (".roh.mp4", b"ROH")):
            open(os.path.join(ordner, f"c{i}{endung}"), "wb").write(daten)
        out.append({"datei": f"c{i}.mp4", "bild": f"c{i}.jpg", "plan": f"c{i}.json", "roh": f"c{i}.roh.mp4", "haken": "Warum ist es noch warm?", "worte": "Warum ist es noch warm?",
                    "sekunden": 30, "titel": f"Warum ist es noch warm? {i}", "check": [], "von": i * 30, "bis": i * 30 + 30})
    return out


gebaut = []
kundenschnitt.schneiden = schnitt
kundenschnitt.neu_bauen = lambda ordner, c, k_: gebaut.append(c["haken"]) or {"sekunden": 29}
assert server.kunden_schnitt() is True and server.kunden_schnitt() is False
d = liste()
assert schritte == ["Hört zu, 40 %"] and d["videos"][0]["status"] == "fertig" and not d["videos"][0]["schritt"]
eins, zwei = [c["id"] for c in d["clips"]]
assert {c["status"] for c in d["clips"]} == {"pruefen"} and all(c["film"] and c["bild"] for c in d["clips"])
offen = store.state()["push"]["pending"]
assert len(offen) == 1 and "2 neue Kurzvideos" in offen[0]["text"] and "Krümelglück" not in offen[0]["text"], "Kundennamen gehören nicht in Push-Nachrichten"
gesendet = []
push._send_impl = gesendet.append
assert push.flush() and gesendet[0]["click"] == "http://zentrale.local/#kunden", gesendet
assert call(f"/kunden/clip/{eins}.mp4")[1] == b"FILM1" and call(f"/kunden/bild/{eins}.jpg")[1] == b"BILD"
teil = call(f"/kunden/clip/{eins}.mp4", kopf={**basic, "Range": "bytes=0-1"})
assert teil[0] == 206 and teil[1] == b"FI"
assert "attachment" in call(f"/kunden/clip/{eins}.mp4?download=1")[2]["Content-Disposition"]
assert call("/kunden/clip/..%2F..%2Fconfig.mp4")[0] == 404 and call("/kunden/clip/x.mp4")[0] == 404
print("schneiden ok")

# Freigabe: ohne sie wird nie etwas gepostet
gepostet = []
kunden.buffer_post = lambda k_, c, p: gepostet.append((c["id"], p)) or "post-1"
kunden.aendere(lambda d_: kunden.kunde(kid, d_).update(buffer={"key": "buffer-geheim", "channels": {"tiktok": "c1"}, "names": {"tiktok": "kruemelglueck"}}))
server.kunden_minute()
assert gepostet == []
assert post("clip", id=eins, was="aendern", titel="Noch warm um 5 Uhr?", text="Frisch jeden Morgen")[0] == 200
assert post("clip", id=eins, was="neubauen", haken="Um 5 Uhr passiert es", worte="Warum ist es noch warm?")[0] == 200
assert liste()["clips"][0]["status"] == "umbau" and post("clip", id=eins, was="freigeben")[0] == 400
assert server.kunden_schnitt() is True and gebaut == ["Um 5 Uhr passiert es"]
assert liste()["clips"][0]["status"] == "pruefen" and liste()["clips"][0]["titel"] == "Noch warm um 5 Uhr?"
assert post("clip", id=zwei, was="ablehnen")[0] == 200 and post("clip", id=zwei, was="zurueck")[0] == 200 and post("clip", id=zwei, was="ablehnen")[0] == 200
assert post("clip", id=eins, was="freigeben")[0] == 200 and liste()["clips"][0]["geplant"]
assert post("clip", id=eins, was="jetzt")[0] == 200
server.kunden_minute()
assert gepostet == [(eins, "tiktok")] and liste()["clips"][0]["status"] == "online"
assert post("clip", id=eins, was="aendern", titel="zu spät")[0] == 400 and post("clip", id=eins, was="quatsch")[0] == 400 and post("clip", id="x", was="freigeben")[0] == 404
print("freigabe ok")

# Zugänge kommen nie zur Oberfläche und nie ins Dashboard
store.save_config(drive_token="drive-geheim")
assert not any(x in call("/api/kunden")[1].decode() + call("/api/dashboard")[1].decode() for x in ("buffer-geheim", "drive-geheim", "geheim-client"))
assert "Krümelglück" not in call("/api/dashboard")[1].decode(), "Kunden sind von den eigenen Kanälen getrennt"
assert json.loads(call("/api/dashboard")[1])["kunden_offen"] == {"pruefen": 0, "fehler": 0}
kunden.buffer_verbinden = lambda k_, key: (_ for _ in ()).throw(ValueError("Der Schlüssel stimmt nicht."))
assert post("buffer", id=kid, key="falsch") == (400, {"error": "Der Schlüssel stimmt nicht."})
assert post("buffer", id=kid, key="")[0] == 200 and liste()["kunden"][0]["konten"]["tiktok"] == ""
print("getrennt ok")

# Google Drive verbinden: gleiche Anmeldung wie die Zuschauer-Daten, eigener Rückweg
assert post("drive", was="start", origin="javascript:alert(1)")[0] == 400
code, r = post("drive", was="start", origin=base)
frage = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r["url"]).query))
assert code == 200 and frage["scope"] == bk.SCOPE and frage["client_id"] == "cid" and frage["access_type"] == "offline", frage
verbunden = []
server.yt.analytics_exchange = lambda cid, sec, seite, c: ("neu-" + c, bk.SCOPE)
bk.verbinden = lambda token, rechte: verbunden.append((token, rechte)) or True
code, _, kopf = call(f"/api/analytics/callback?code=abc&state={urllib.parse.quote(frage['state'])}")
assert code == 303 and verbunden == [("neu-abc", bk.SCOPE)] and kopf["Location"] == "/?drive=ok#kunden", kopf["Location"]
assert not store.config().get("analytics_token"), "Der Zugang für die Zuschauer-Daten bleibt, wie er ist"
code, _, kopf = call(f"/api/analytics/callback?code=abc&state={urllib.parse.quote(frage['state'])}")
assert len(verbunden) == 1 and "ungueltig" in kopf["Location"], "Jeder Rückweg gilt nur einmal"
code, r = post("drive", was="start", origin=base)
state = urllib.parse.quote(dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r["url"]).query))["state"])
bk.verbinden = lambda token, rechte: (_ for _ in ()).throw(ValueError("Bei Google fehlte das Häkchen"))
assert call(f"/api/analytics/callback?code=abc&state={state}")[2]["Location"] == "/?drive=haken#kunden"
bk.selbsttest = lambda: False
assert post("drive", was="test") == (200, {"ok": False})
getrennt = []
bk.trennen = lambda: getrennt.append(1)
assert post("drive", was="trennen")[0] == 200 and getrennt
print("drive ok")

# Löschen räumt auch in Google Drive auf, und klappt das nicht, sagt die Zentrale es
weg = []
bk.kunde_weg = lambda k_: weg.append(k_["name"]) or (_ for _ in ()).throw(bk.Fehler("Google Drive ist gerade nicht erreichbar."))
assert post("video", id=vid, was="quatsch")[0] == 400 and post("video", id="x", was="loeschen")[0] == 404
assert post("video", id=vid, was="nochmal")[0] == 200 and liste()["videos"][0]["status"] == "wartet"
code, r = post("loeschen", id=kid)
assert code == 200 and weg == ["Bäckerei Krümelglück"] and "Google Drive" in r["hinweis"], r
assert liste()["kunden"] == [] and liste()["videos"] == [] and liste()["clips"] == []
assert not os.path.exists(store.path(kunden.ORDNER, kid))
print("löschen ok")

# Ein Fehler beim Schneiden legt den Arbeiter nicht lahm und steht in der Zentrale
kid = post("neu", name="Zwei")[1]["id"]
hoch("b.mp4", mp4, kid)


def kaputt(*a):
    raise RuntimeError("In dem Video ist kein Bild.")


kundenschnitt.schneiden = kaputt
assert server.kunden_schnitt() is True
assert (liste()["videos"][0]["status"], liste()["videos"][0]["fehler"]) == ("fehler", "In dem Video ist kein Bild.")
assert any("Kunden" in p["text"] and "geklappt" in p["text"] for p in store.state()["push"]["pending"])
print("kunden_server_test ok")
