"""Schiefstadt baut der Server selbst (serverbau.py): Reihenfolge, Vorrat, Varianten der Gewinner, Fehler, Weg bis zum Upload (kein Rendern, kein Netz)."""
import json, os, sys, tempfile, time
os.environ["DATA_DIR"] = tempfile.mkdtemp()
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import store
store.init()
import durchblick_inbox as di, serverbau as sb
from ps1 import film

SK, LG = tempfile.mkdtemp(), tempfile.mkdtemp()
sb.DIR, sb.DIR_LANG = SK, LG


def skript(n, **extra):
    name = f"schief-{n:04d}-test"
    d = {"datei": name, "titel": f"Titel {n} 🎈", "beschreibung": "Was denkst du?", "tags": ["a"], "frage": "Und du?", "szenen": [{"text": "x"}], **extra}
    json.dump(d, open(os.path.join(SK, name + ".json"), "w", encoding="utf-8"))
    return name


for n in range(1, 9):
    skript(n)
open(os.path.join(SK, "schief-0099-kaputt.json"), "w").write("{kein json")
json.dump([1], open(os.path.join(SK, "schief-0098-liste.json"), "w"))
json.dump({"titel": "x"}, open(os.path.join(SK, "schief-0097-leer.json"), "w"))
json.dump({"titel": "x", "szenen": [1]}, open(os.path.join(SK, "andere-0001.json"), "w"))
assert sb.kanaele() == ["schief", "reich", "rich", "kindheit", "reichkurz", "richkurz", "kindheitkurz"] and [s["datei"][7:11] for s in sb.offen("schief")] == [f"{n:04d}" for n in range(1, 9)], "nur lesbare Skripte dieses Kanals"

gebaut = []


def attrappe(sk, ordner, tts=None, cfg=None):
    if sk["datei"] in kaputt:
        raise RuntimeError("Stimme weg, Schlüssel GEHEIM123")
    os.makedirs(ordner, exist_ok=True)
    p = os.path.join(ordner, sk["datei"] + ".mp4")
    open(p, "wb").write(b"MP4")
    gebaut.append(sk["datei"])
    return p


kaputt, film.baue, di.pruefen = set(), attrappe, lambda p, lang=False: ""


def runde(now=None):
    dran = sb.naechstes(now)
    return dran and sb.baue(*dran, None, {"eleven_key": "GEHEIM123"})


# baut der Reihe nach bis 2 Tage Vorrat da sind (2 Sendezeiten am Tag, also 4 Videos), jedes auf seinem Platz
antw = [runde() for _ in range(4)]
assert all(a["ok"] and a["status"] == "geplant" for a in antw) and [g[7:11] for g in gebaut] == ["0001", "0002", "0003", "0004"], (antw, gebaut)
assert runde() is None and len({a["zeit"] for a in antw}) == 4 and {time.localtime(a["zeit"]).tm_hour for a in antw} == {15, 20}
meta = di.meta_of("schief-0001-test")
assert meta["kanal"] == "schief" and meta["frage"] == "Und du?" and meta["fuer_kinder"] is False and not os.path.exists(store.path("serverbau")), meta
assert sb.stand() == {"Schiefstadt": (False, 8, 2), "Klotz und Kohle": (False, 0, 1 / 7), "Blocky Billions": (False, 0, 1 / 14), "Kindheit ungekürzt": (False, 0, 1 / 14)}, "ohne verbundenen Kanal sendet er nicht, 4 Videos und 4 Skripte liegen bereit"
print("vorrat ok")

# Upload über denselben Weg wie die Videos vom PC, ohne verbundenen Kanal bleibt alles geplant
hoch = []
z = antw[0]["zeit"]
assert di.upload_due(lambda *a: hoch.append(a) or "v1", now=z + 60) == []
assert di.upload_due(lambda *a: hoch.append(a) or "v1", now=z + 60, zugang_da=lambda k: True) == ["schief-0001-test"] and hoch[0][0] == "schief"
spec = hoch[0][1]
assert spec["title"].startswith("Titel 1") and "http" not in spec["description"]
assert runde()["ok"] and gebaut[-1] == "schief-0005-test", "nach dem Upload wird nachgebaut"

# Gewinner: Varianten kommen zuerst, ohne Variante geht es normal weiter
di.mark("schief-0001-test", "hochgeladen", aufrufe=20_000, reif=9_000)
skript(20, variante_von="schief-0001-test")
assert [s["datei"][7:11] for s in sb.reihe("schief")] == ["0020", "0006", "0007", "0008"]
di.mark("schief-0002-test", "hochgeladen", video_id="v2", hochgeladen=z)
assert runde()["ok"] and gebaut[-1] == "schief-0020-test" and di.meta_of("schief-0020-test")["variante_von"] == "schief-0001-test"
print("gewinner zuerst ok")

# Fehler: Schlüssel nie im Text, das nächste Skript kommt dran, nach 3 Stunden noch ein Versuch, dann ist Schluss
kaputt.add("schief-0006-test")
di.mark("schief-0003-test", "hochgeladen", video_id="v3", hochgeladen=z)
r = runde()
assert r["ok"] is False and "GEHEIM" not in json.dumps(r) and "GEHEIM" not in json.dumps(store.read(sb.STATE_FILE, {}))
assert sb.naechstes()[1]["datei"] == "schief-0007-test" and sb.naechstes(time.time() + sb.PAUSE + 60)[1]["datei"] == "schief-0006-test"
assert sb.baue("schief", {"datei": "schief-0006-test", "titel": "x"}, None, {})["ok"] is False
assert "schief-0006-test" not in [s["datei"] for s in sb.offen("schief")]
# Pause: nichts bauen. Prüfung nicht bestanden: wartet auf Julius statt von selbst online zu gehen
di.set_einstellungen("schief", pause=True)
assert sb.naechstes() is None
di.set_einstellungen("schief", pause=False)
di.pruefen = lambda p, lang=False: "Kein Ton im Video."
r = runde()
assert r["status"] == "wartet auf Freigabe" and r["hinweis"] == "Kein Ton im Video." and sb.vorrat("schief") == 4 and sb.naechstes() is None
# doppelt geht nie, und der PC darf diesen Kanal nicht beliefern
assert sb.baue("schief", {"datei": "schief-0001-test", "titel": "x"}, None, {})["ok"] is False
print("fehler ok")

# Umbau: „Wie wird das gebaut?“ wird Schiefstadt
store.save_config(xk={"gebaut": {"token": {"t": 7}}})
store.write("xkchannel_gebaut.json", {"id": "UC9", "title": "Wie wird das gebaut?"})
assert ("Schiefstadt", "Wie wird das gebaut?") in di.umwandeln() and store.config()["xk"]["schief"]["token"] == {"t": 7} and "gebaut" not in store.config()["xk"]
assert sb.stand()["Schiefstadt"][0] is True
# Pixelkörper wird Kindheit ungekürzt, Pixel Body wird Size Ladder: die Verbindungen ziehen einmal um, danach nie wieder
store.save_config(relax_token={"t": 8}, pxen_token={"t": 9})
store.write("relaxchannel.json", {"id": "UC8", "title": "Pixelkörper"})
store.write("pxenchannel.json", {"id": "UC10", "title": "Pixel Body"})
assert di.umwandeln() == [("3D-Vergleiche", "Pixel Body"), ("Kindheit ungekürzt", "Pixelkörper")] and di.umwandeln() == []
cfg = store.config()
assert cfg["xk"]["kindheit"]["token"] == {"t": 8} and not cfg["relax_token"] and cfg["relax_umgebaut"] == "Kindheit ungekürzt" and "alt_privat" not in cfg["xk"]["kindheit"]
assert cfg["xk"]["nische"] == {"token": {"t": 9}, "expired": False, "alt_privat": "UC10"} and not cfg["pxen_token"] and cfg["pxen_umgebaut"] == "3D-Vergleiche"
assert store.read("xkchannel_kindheit.json", {})["id"] == "UC8" and store.read("xkchannel_nische.json", {})["id"] == "UC10" and di.zugang("nische")["refresh_token"] == {"t": 9}
# War die Verbindung von Pixel Body abgelaufen, endet er trotzdem; der neue Kanal wartet aufs Verbinden und weiß noch, wessen alte Videos privat werden
store.save_config(xk={}, pxen_token="", pxen_expired=True, pxen_umgebaut="")
assert di.umwandeln() == [("3D-Vergleiche", "Pixel Body")] and di.umwandeln() == []
cfg = store.config()
assert cfg["xk"]["nische"] == {"token": None, "expired": True, "alt_privat": "UC10"} and not cfg["pxen_expired"] and cfg["pxen_umgebaut"] and di.zugang("nische") is None
assert store.xk_state()["nische"] == {"connected": False, "expired": True, "channel": None}
store.save_config(xk={}, pxen_umgebaut="", relax_umgebaut="")
assert di.umwandeln() == [], "nie verbunden: nichts zu tun"
print("umbau ok")

# Jeder zweite Sonntag: Blocky Billions und Kindheit ungekürzt wechseln sich ab, nie am selben Tag
sonntage = {}
for k in ("rich", "kindheit"):
    e, z, sonntage[k] = di.einstellungen(k), time.mktime((2026, 12, 24, 12, 0, 0, 0, 0, -1)), []
    for _ in range(4):
        z = di.next_slot(z, e["slots"], e["tage"], e["woche"])
        sonntage[k].append(time.strftime("%d.%m. %H", time.localtime(z)))
assert sonntage == {"rich": ["27.12. 20", "10.01. 20", "24.01. 20", "07.02. 20"], "kindheit": ["03.01. 17", "17.01. 17", "31.01. 17", "14.02. 17"]}, sonntage

# Lange Videos: eigener Ordner, ein Video pro Woche an seinem Tag, Kapitel und Quellennamen in der Beschreibung, eigenes Vorschaubild
for k, s in (("reich", "de"), ("rich", "en")):
    for n in (1, 2):
        d = {"datei": f"{k}-{n:04d}-x", "titel": "Adidas 👟", "beschreibung": "Zwei Brüder.", "tags": ["a"], "laenge": "lang", "sprache": s, "szenen": [{"text": "x"}],
             "quellen": ["Time: Sole Survivor https://time.com/archive/1/", "https://www.erih.net/x"]}
        json.dump(d, open(os.path.join(LG, d["datei"] + ".json"), "w", encoding="utf-8"))


def lang_attrappe(sk, ordner, tts=None, cfg=None):
    p = attrappe(sk, ordner)
    json.dump({"kapitel": [[0, "Anfang"], [65, "Die Waschküche"]], "dauer": 500}, open(p[:-4] + ".json", "w", encoding="utf-8"))
    open(p[:-4] + ".jpg", "wb").write(b"JPG")
    return p


film.baue, laengen = lang_attrappe, []
di.pruefen = lambda p, lang=False: laengen.append(lang) or ""
di.set_einstellungen("schief", pause=True)
r = {k: sb.baue(k, sb.reihe(k)[0], None, {}) for k in ("reich", "rich")}
assert all(x["status"] == "geplant" for x in r.values()) and laengen == [True, True], r
t = {k: time.localtime(x["zeit"]) for k, x in r.items()}
assert (t["reich"].tm_wday, t["reich"].tm_hour, t["rich"].tm_wday, t["rich"].tm_hour) == (5, 17, 6, 20), "Samstag 17 Uhr und Sonntag 20 Uhr"
assert sb.naechstes() is None, "ein fertiges langes Video auf Vorrat reicht"
de, en = di.meta_of("reich-0001-x"), di.meta_of("rich-0001-x")
assert "Kapitel:\n0:00 Anfang\n1:05 Die Waschküche" in de["beschreibung"] and "Quellen:\n• Time: Sole Survivor\n• Erih" in de["beschreibung"] and "http" not in de["beschreibung"], de["beschreibung"]
assert "Chapters:\n0:00" in en["beschreibung"] and "Sources:" in en["beschreibung"] and en["sprache"] == "en" and de["laenge"] == "lang" and str(de["kategorie"]) == "27"
assert di.thumb_path("reich-0001-x") and open(di.thumb_path("reich-0001-x"), "rb").read() == b"JPG"
hoch.clear()
assert di.upload_due(lambda *a: hoch.append(a) or "v9", now=r["reich"]["zeit"] + 60, zugang_da=lambda k: k == "reich") == ["reich-0001-x"]
assert hoch[0][1]["laenge"] == "lang" and "http" not in hoch[0][1]["description"] and "0:00 Anfang" in hoch[0][1]["description"], hoch[0][1]
n = sb.naechstes(r["reich"]["zeit"] + 120)
assert n[0] == "reich" and n[1]["datei"] == "reich-0002-x"
z2 = di.next_slot(r["reich"]["zeit"] + 120, di.einstellungen("reich")["slots"], di.einstellungen("reich")["tage"])
assert z2 - r["reich"]["zeit"] == 7 * 86400, "das nächste kommt genau eine Woche später"
print("lange videos ok")
print("serverbau_test ok")

# ElevenLabs geht nicht: das Video wartet eine Stunde, der Versuch zählt nicht
import elevenlabs, stimmen
di.pruefen, tage = (lambda p, lang=False: ""), sb.TAGE
sb.TAGE = 9
kanal, sk = sb.naechstes()
def weg(*a, **k):
    raise elevenlabs.Wartet("ElevenLabs: nicht erreichbar")
film.baue = weg
r = sb.baue(kanal, sk, None, {"eleven_key": "k"})
assert r == {"ok": False, "wartet": True, "fehler": "ElevenLabs: nicht erreichbar"} and sk["datei"] not in json.dumps(store.read(sb.STATE_FILE, {}))
assert sb.naechstes() is None and stimmen.ausgefallen() == "ElevenLabs: nicht erreichbar"
echt_zeit = time.time
stimmen.time.time = lambda: echt_zeit() + 3700
assert sb.naechstes()[1]["datei"] == sk["datei"] and stimmen.ausgefallen() == "" and stimmen.ausgefallen(86400)
stimmen.time.time = echt_zeit
# Guthaben leer: kein Warten, die eingebaute Stimme spricht (Julius 01.01.2027), die Marke bleibt stehen
stimmen.ausfall("ElevenLabs: Guthaben leer")
assert sb.naechstes()[1]["datei"] == sk["datei"] and not stimmen.nur_eleven({"eleven_key": "k"}, kanal)
stimmen.ausfall("")
film.baue = attrappe
assert sb.baue(kanal, sk, None, {"eleven_key": "k"})["ok"] and stimmen.ausgefallen(86400) == ""
stimmen.PC_TEST, bau = {"schief": ["julian", "finn"]}, film.baue
film.baue, wer = (lambda sk, *a, **k: wer.append(sk.get("erzaehler")) or bau(sk, *a, **k)), []
for n in (801, 802, 803):
    skript(n)
for sk in [s for s in sb.offen("schief") if s["datei"][7:10] == "080"][:3]:
    assert sb.baue("schief", sk, None, {"eleven_key": "k"})["ok"] and di.meta_of(sk["datei"])["erzaehler"] == wer[-1]
assert wer == ["julian", "finn", "julian"], wer      # zwei Stimmen im Wechsel, die App merkt sich je Video, wer erzählt hat
stimmen.PC_TEST, film.baue = {}, bau
sb.TAGE = tage
print("warten auf die stimme ok")

# Shorts aus einer langen Geschichte: erst wenn sie online ist, auf demselben YouTube-Kanal, eigene Sendezeiten, kein Fehlalarm beim Skript-Vorrat
lg = json.load(open(os.path.join(LG, "reich-0001-x.json"), encoding="utf-8"))
lg["figuren"], lg["szenen"] = {"adi": {}, "rudi": {}}, [{"text": "Satz", "ort": "strasse", "kapitel": "Eins", "figuren": [{"wer": "adi"}]}]
lg["shorts"] = [{"datei": "reichkurz-0001-a", "titel": "Kurz A", "beschreibung": "Kurz erzählt.", "tags": ["a"], "szenen": [0, {"szene": 0, "text": "Eigener Haken"}]},
                {"datei": "falsch-0002-b", "titel": "B", "szenen": [0]}]
json.dump(lg, open(os.path.join(LG, "reich-0001-x.json"), "w", encoding="utf-8"))
echt = store.read(di.STATE_FILE, {})
store.write(di.STATE_FILE, {k: v for k, v in echt.items() if k != "reich-0001-x"})
assert sb.skripte("reichkurz") == [], "die lange Geschichte ist noch nicht online"
store.write(di.STATE_FILE, {**echt, "reich-0001-x": {"status": "hochgeladen", "kanal": "reich", "zeit": 1}})
k = sb.skripte("reichkurz")
assert [x["datei"] for x in k] == ["reichkurz-0001-a"] and k[0]["szenen"][1]["text"] == "Eigener Haken" and k[0]["ausschnitt"] == "reich-0001-x", k
assert list(k[0]["figuren"]) == ["adi"] and "kapitel" not in k[0]["szenen"][0] and k[0]["szenen"][0]["text"] == "Satz"
store.xk_set("reich", token="t-reich")
assert di.zugang("reichkurz")["refresh_token"] == "t-reich" and di.zugang("richkurz") is None
assert not next(x for x in di.overview()["kanaele"] if x["id"] == "reichkurz")["ersatz"]
di.set_einstellungen("reich", pause=True)
assert di.einstellungen("reichkurz")["pause"], "ist der Kanal angehalten, warten auch seine Shorts"
di.set_einstellungen("reich", pause=False)
assert not any("Shorts" in n for n in sb.stand())
for a in ("reich", "rich", "kindheit"):
    b, c = di.KANAELE[a], di.KANAELE[a + "kurz"]
    assert c["zu"] == a and stimmen.PC[a + "kurz"] == stimmen.PC[a] and not set(b["tage"]) & set(c["tage"]) and b["slots"] == c["slots"]
assert not stimmen.plugged({"stimmen_ziele": [], "stimmen_bekannt": ["reich"]}, "reichkurz")
film.baue = attrappe
assert [len(di.KANAELE[a]["tage"]) for a in ("reichkurz", "richkurz", "kindheitkurz")] == [6, 3, 3], "sechs Shorts je Geschichte: reich jede Woche, die anderen jede zweite"
r = sb.baue("reichkurz", k[0], None, {})
m = di.meta_of("reichkurz-0001-a")
assert r["ok"] and "Die ganze Geschichte gibt es auf dem Kanal." in m["beschreibung"] and m["kategorie"] == "27", (r, m)
# „Ähnliches Video“ geht nur von Hand in YouTube Studio: die Zentrale nennt Short und langes Video, bis Julius „Erledigt“ tippt
with open(os.path.join(di.inbox_dir(), "reich-0001-x.json"), "w", encoding="utf-8") as fh:
    json.dump({"datei": "reich-0001-x", "titel": "Die lange Geschichte", "kanal": "reich"}, fh)
assert di.overview()["verlinken"] == [], "der Short ist noch nicht online"
di.mark("reichkurz-0001-a", "hochgeladen", video_id="abc", kanal="reichkurz", hochgeladen=5)
v = di.overview()["verlinken"]
assert [(x["titel"], x["lang"]) for x in v] == [("Kurz A", "Die lange Geschichte")] and v[0]["url"].endswith("/abc/edit"), v
assert di.verlinkt("reichkurz-0001-a")["ok"] and di.overview()["verlinken"] == [] and not di.verlinkt("gibt-es-nicht")["ok"]
print("shorts aus langen geschichten ok")
