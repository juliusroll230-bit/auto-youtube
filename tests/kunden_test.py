"""Kunden-Service (kunden.py): eigener Speicher, Freigabe, Sendeplätze, Posten je Plattform. Ohne Netz."""
import datetime as dt
import io
import json
import os
import stat
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import store  # noqa: E402

store.init()

import kunden  # noqa: E402
import sicherung  # noqa: E402


def fehler(fn, *teile):
    """Ruft fn auf und prüft, dass eine verständliche Meldung kommt."""
    try:
        fn()
    except (ValueError, KeyError) as e:
        for t in teile:
            assert t in str(e), (t, str(e))
        return
    raise AssertionError("Es hätte eine Meldung kommen müssen: " + str(teile))


# --- 1. Anlegen: eigener Speicher, nur für die App lesbar, Zugänge nie in der Übersicht -----------
k = kunden.neu("  Friseur Müller ", aufruf="Jetzt Termin sichern", text="Haarschnitt ohne Termin in Kassel. #friseur")
assert k["name"] == "Friseur Müller" and k["id"].startswith("k-"), k
assert len(k["code"]) >= 32, "Der geheime Teil des Links muss lang genug sein"
assert stat.S_IMODE(os.stat(store.path("kunden.json")).st_mode) == 0o600, "kunden.json enthält Zugänge"
assert "kunden.json" in sicherung.OHNE_PC, "Zugänge der Kunden gehen nie in die PC-Kopie"
fehler(lambda: kunden.neu("   "), "Name")
fehler(lambda: kunden.neu("Friseur Müller"), "gibt es schon")
fehler(lambda: kunden.kunde("k-gibtsnicht"), "Kunde")

# Texte: keine Links (Julius' Regel), begrenzte Länge
kunden.aendern(k["id"], {"text": "Mehr auf www.friseur-mueller.de und @friseur.mueller", "aufruf": "x" * 200})
k = kunden.kunde(k["id"])
assert "www." not in k["text"] and "@" not in k["text"], k["text"]
assert len(k["aufruf"]) <= kunden.MAX_AUFRUF
kunden.aendern(k["id"], {"text": "Haarschnitt in Kassel. #friseur", "aufruf": "Jetzt Termin sichern"})

# Einstellungen werden geprüft, Unbekanntes wird nicht gespeichert
fehler(lambda: kunden.aendern(k["id"], {"zeiten": []}), "Uhrzeit")
fehler(lambda: kunden.aendern(k["id"], {"zeiten": [25]}), "Uhrzeit")
fehler(lambda: kunden.aendern(k["id"], {"tage": []}), "Tag")
fehler(lambda: kunden.aendern(k["id"], {"laenge": 500}), "Länge")
fehler(lambda: kunden.aendern(k["id"], {"sprache": "xx"}), "Sprache")
kunden.aendern(k["id"], {"zeiten": [18, 9, 9], "tage": [4, 0], "laenge": 45, "clips": 2, "sprache": "de", "code": "geklaut", "id": "x"})
k = kunden.kunde(k["id"])
assert k["zeiten"] == [9, 18] and k["tage"] == [0, 4] and k["laenge"] == 45 and k["clips"] == 2, k
assert k["code"] != "geklaut", "Der geheime Teil lässt sich nicht von außen setzen"

# --- 2. Neuer Link: der alte gilt nicht mehr ------------------------------------------------------
alt = k["code"]
neu = kunden.neuer_code(k["id"])
assert neu != alt and kunden.nach_code(neu)["id"] == k["id"] and kunden.nach_code(alt) is None

# --- 3. Video annehmen (Upload aus der Zentrale) --------------------------------------------------
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"x" * 5000
v = kunden.annehmen(k["id"], io.BytesIO(MP4), len(MP4), "../../böse datei.MP4", "Warum hält ein Haarschnitt nur 2 Wochen?")
assert v["status"] == "wartet" and v["name"] == "böse datei" and v["weg"] == "selbst", v
p = kunden.pfad(v)
assert os.path.dirname(p) == store.path("kunden", k["id"]) and open(p, "rb").read() == MP4, p
fehler(lambda: kunden.annehmen(k["id"], io.BytesIO(b"x"), 1, "virus.exe"), "Video")
fehler(lambda: kunden.annehmen(k["id"], io.BytesIO(b""), 0, "leer.mp4"), "leer")
fehler(lambda: kunden.annehmen(k["id"], io.BytesIO(MP4[:100]), len(MP4), "halb.mp4"), "abgebrochen")
# Eine Abspielliste, die sich als Video ausgibt, könnte ffmpeg fremde Dateien lesen lassen
fehler(lambda: kunden.annehmen(k["id"], io.BytesIO(b"#EXTM3U\n#EXTINF:1,\nfile:///data/config.json\n"), 45, "trick.mp4"), "kein Video")
assert [x["id"] for x in kunden.laden()["videos"]] == [v["id"]], "Abgelehntes bleibt nicht liegen"
assert len(os.listdir(store.path("kunden", k["id"]))) == 1

# --- 4. Schneiden: Ergebnis wartet auf Julius ------------------------------------------------------
def schnitt(quelle, ziel, kd, video, melde):
    """Ersatz für kundenschnitt.schneiden: zwei fertige Kurzvideos."""
    out = []
    for n in (1, 2):
        datei = f"{video['id']}-{n}.mp4"
        open(os.path.join(ziel, datei), "wb").write(b"video%d" % n)
        out.append({"datei": datei, "bild": "", "titel": f"Titel {n}", "haken": f"Haken {n}", "sekunden": 30, "worte": "Hallo Welt", "check": []})
    return out


assert kunden.naechstes()["id"] == v["id"]
clips = kunden.schneiden(v["id"], schnitt=schnitt)
assert len(clips) == 2 and all(c["status"] == "pruefen" for c in clips), clips
assert kunden.naechstes() is None and kunden.video(v["id"])["status"] == "fertig"
c1, c2 = clips
assert c1["text"].startswith("Haarschnitt in Kassel"), "Der Text des Kunden steht unter jedem Video"

# Ein Fehler beim Schneiden bleibt sichtbar, „Nochmal“ stellt das Video wieder an
v2 = kunden.annehmen(k["id"], io.BytesIO(MP4), len(MP4), "zwei.mp4")


def kaputt(*a, **kw):
    raise RuntimeError("Datei defekt")


try:
    kunden.schneiden(v2["id"], schnitt=kaputt)
    raise AssertionError("Fehler muss durchkommen")
except RuntimeError:
    pass
assert kunden.video(v2["id"])["status"] == "fehler" and "defekt" in kunden.video(v2["id"])["fehler"]
kunden.video_nochmal(v2["id"])
assert kunden.naechstes()["id"] == v2["id"]
# Neustart mitten im Schnitt: das Video wartet wieder
kunden.video_setzen(v2["id"], status="schneidet")
kunden.nach_neustart()
assert kunden.video(v2["id"])["status"] == "wartet"
# Während des Schnitts lässt sich nichts wegziehen
kunden.video_setzen(v2["id"], status="schneidet")
fehler(lambda: kunden.video_loeschen(v2["id"]), "gerade geschnitten")
fehler(lambda: kunden.loeschen(k["id"]), "gerade geschnitten")
kunden.video_setzen(v2["id"], status="wartet")

# „Weitere Kurzvideos“: die alten Vorschläge bleiben, der Schnitt weiß, welche Stellen schon benutzt sind
gesehen, ordner = [], store.path("kunden", k["id"])


def stellen(quelle, ziel, kd, video, melde):
    gesehen.append(video.get("genutzt"))
    n = len(gesehen)
    if n == 3:
        raise ValueError("In diesem Video ist keine weitere gute Stelle mehr frei.")
    namen = {f: f"{video['id']}-{n}.{f}" for f in ("datei", "bild", "plan", "roh")}
    for datei in namen.values():
        open(os.path.join(ziel, datei), "w").write("x")
    open(os.path.join(ziel, video["id"] + ".worte.json"), "w").write("[]")
    return [{**namen, "titel": "T", "haken": "Warum?", "sekunden": 20, "worte": "Der Kaffe war kalt.", "check": [], "von": n * 10, "bis": n * 10 + 8}]


a = kunden.schneiden(v2["id"], schnitt=stellen)[0]
kunden.video_nochmal(v2["id"])
b = kunden.schneiden(v2["id"], schnitt=stellen)[0]
assert gesehen == [[], [(10, 18)]] and kunden.clip(a["id"])["status"] == "pruefen" and b["n"] == 2, (gesehen, b)
kunden.video_nochmal(v2["id"])
fehler(lambda: kunden.schneiden(v2["id"], schnitt=stellen), "keine weitere")
assert kunden.video(v2["id"])["status"] == "fertig" and "keine weitere" in kunden.video(v2["id"])["fehler"], "Die Vorschläge von vorher bleiben stehen"

# Text im Bild oder Untertitel korrigiert: neu bauen, alte Dateien weg, danach wartet es wieder auf Julius
kunden.freigeben(a["id"])
kunden.umbauen(a["id"], haken="Warum kalt?", worte="Der Kaffee war kalt.")
assert kunden.naechster_umbau()["id"] == a["id"]
fehler(lambda: kunden.freigeben(a["id"]), "nicht freigeben")


def bauen(ziel, clip, kd):
    assert clip["haken"] == "Warum kalt?" and clip["worte"] == "Der Kaffee war kalt." and kd["id"] == k["id"] and ziel == ordner
    for f in ("neu.mp4", "neu.jpg", "neu.json"):
        open(os.path.join(ziel, f), "w").write("neu")
    return {"datei": "neu.mp4", "bild": "neu.jpg", "plan": "neu.json", "haken": clip["haken"], "worte": clip["worte"], "sekunden": 20}


c = kunden.umbau_fertig(a["id"], bauen)
assert c["status"] == "pruefen" and c["datei"] == "neu.mp4" and c["roh"] == a["roh"] and kunden.naechster_umbau() is None, c
assert not any(os.path.exists(os.path.join(ordner, a[f])) for f in ("datei", "bild", "plan")) and os.path.exists(os.path.join(ordner, a["roh"]))
kunden.umbauen(a["id"], haken="Klappt nicht")
fehler(lambda: kunden.umbau_fertig(a["id"], lambda *x: (_ for _ in ()).throw(ValueError("Platte voll"))), "Platte voll")
c = kunden.clip(a["id"])
assert c["status"] == "pruefen" and "Platte voll" in c["hinweis"] and c["datei"] == "neu.mp4", c
kunden.umbauen(a["id"], haken="Eins")


def dazwischen(ziel, clip, kd):       # Julius ändert den Text noch einmal, während gebaut wird
    kunden.umbauen(a["id"], haken="Zwei")
    open(os.path.join(ziel, "eins.mp4"), "w").write("eins")
    return {"datei": "eins.mp4", "haken": clip["haken"]}


kunden.umbau_fertig(a["id"], dazwischen)
c = kunden.clip(a["id"])
assert c["status"] == "umbau" and c["haken"] == "Zwei" and c["datei"] == "eins.mp4" and "hinweis" not in c, c
kunden.umbau_fertig(a["id"], lambda ziel, clip, kd: kunden.ablehnen(a["id"]) and {"haken": clip["haken"]})
assert kunden.clip(a["id"])["status"] == "abgelehnt", "Abgelehnt bleibt abgelehnt"
kunden.video_loeschen(v2["id"])
assert kunden.naechstes() is None and not [f for f in os.listdir(ordner) if f.startswith(v2["id"]) or f.startswith(("neu", "eins"))], os.listdir(ordner)

# --- 5. Ohne Freigabe geht nichts online -----------------------------------------------------------
TZ = store.TZ
gesendet = []


def senden(kd, clip, plattform):
    gesendet.append((clip["id"], plattform))
    return "post-" + plattform


def buffer(kid, *plattformen):
    kunden.aendere(lambda d: kunden.kunde(kid, d).__setitem__("buffer", {
        "key": "GEHEIMER-SCHLUESSEL", "channels": {p: "ch-" + p for p in plattformen}, "names": {p: "Friseur" for p in plattformen}}))


buffer(k["id"], "youtube", "tiktok", "instagram")
mo = dt.datetime(2026, 12, 28, 9, 5, tzinfo=TZ)      # Montag, 9:05, Sendeplatz 9 Uhr
assert mo.weekday() == 0
kunden.senden(mo, senden)
assert gesendet == [], "Ohne dein Ja geht nichts online"

# --- 6. Freigabe: nächster Sendeplatz, nie rückwirkend, je Platz nur ein Video ----------------------
kunden.clip_aendern(c1["id"], {"titel": "Warum dein Schnitt nur 2 Wochen hält https://x.de", "haken": "Nur 2 Wochen?"})
kunden.freigeben(c1["id"], jetzt=mo)
kunden.freigeben(c2["id"], jetzt=mo)
assert "http" not in kunden.clip(c1["id"])["titel"]
kunden.senden(mo, senden)
assert gesendet == [], "Freigabe nach 9 Uhr: der Platz um 9 Uhr ist vorbei"
plan = kunden.plan(kunden.kunde(k["id"]), mo)
assert [(c, z.strftime("%d.%m. %H")) for c, z in plan] == [(c1["id"], "28.12. 18"), (c2["id"], "01.01. 09")], plan
abend = mo.replace(hour=18, minute=1)
kunden.senden(abend, senden)
kunden.senden(abend + dt.timedelta(minutes=5), senden)
assert gesendet == [(c1["id"], "youtube"), (c1["id"], "tiktok"), (c1["id"], "instagram")], gesendet
assert kunden.clip(c1["id"])["status"] == "online" and kunden.clip(c2["id"])["status"] == "frei"

# Zurücknehmen geht bis zum Sendeplatz
kunden.zuruecknehmen(c2["id"])
assert kunden.clip(c2["id"])["status"] == "pruefen"
kunden.senden(dt.datetime(2027, 1, 1, 9, 1, tzinfo=TZ), senden)
assert len(gesendet) == 3
fehler(lambda: kunden.zuruecknehmen(c1["id"]), "online")

# --- 7. Fehler einer Plattform: nur die fehlende wird nachgeholt, höchstens 3 Versuche --------------
gesendet.clear()
kaputte = {"tiktok"}


def wackelig(kd, clip, plattform):
    if plattform in kaputte:
        raise RuntimeError("Konto getrennt")
    return senden(kd, clip, plattform)


fr = dt.datetime(2027, 1, 1, 9, 5, tzinfo=TZ)        # Freitag
kunden.freigeben(c2["id"], jetzt=fr)
t = fr.replace(hour=18)
kunden.senden(t, wackelig)
assert gesendet == [(c2["id"], "youtube"), (c2["id"], "instagram")] and kunden.clip(c2["id"])["status"] == "frei", gesendet
kunden.senden(t + dt.timedelta(minutes=10), wackelig)
assert len(gesendet) == 2, "Nicht sofort nochmal, erst nach einer Stunde"
kaputte.clear()
kunden.senden(t + dt.timedelta(minutes=61), wackelig)
assert gesendet[2:] == [(c2["id"], "tiktok")] and kunden.clip(c2["id"])["status"] == "online", gesendet

v3 = kunden.annehmen(k["id"], io.BytesIO(MP4), len(MP4), "drei.mp4")
c3 = kunden.schneiden(v3["id"], schnitt=schnitt)[0]
kaputte.update({"youtube", "tiktok", "instagram"})
kunden.freigeben(c3["id"], jetzt=t)
s = dt.datetime(2027, 1, 4, 9, 0, tzinfo=TZ)
for h in range(4):
    kunden.senden(s + dt.timedelta(hours=1.1 * h), wackelig)
c = kunden.clip(c3["id"])
assert c["status"] == "fehler" and c["fehler"]["youtube"]["n"] == 3 and "getrennt" in c["fehler"]["youtube"]["text"], c
kaputte.clear()
kunden.freigeben(c3["id"], jetzt=s, sofort=True)     # „Jetzt posten“: sofort, unabhängig vom Sendeplatz
kunden.senden(s.replace(hour=14), wackelig)
assert kunden.clip(c3["id"])["status"] == "online"

# Antwort unklar (Verbindung riss beim Anlegen des Posts ab): nie blind nochmal posten, Julius entscheidet
v4 = kunden.annehmen(k["id"], io.BytesIO(MP4), len(MP4), "vier.mp4")
c4 = kunden.schneiden(v4["id"], schnitt=schnitt)[0]
rufe = []


def unklar(kd, clip, plattform):
    rufe.append(plattform)
    raise kunden.Unklar("Keine Antwort von Buffer")


kunden.freigeben(c4["id"], jetzt=s, sofort=True)
kunden.senden(s, unklar)
kunden.senden(s + dt.timedelta(hours=5), unklar)
assert rufe == ["youtube", "tiktok", "instagram"] and kunden.clip(c4["id"])["status"] == "fehler", (rufe, kunden.clip(c4["id"]))

# Ohne verbundene Konten passiert nichts, der Clip bleibt freigegeben
kunden.aendere(lambda d: kunden.kunde(k["id"], d).__setitem__("buffer", {}))
v5 = kunden.annehmen(k["id"], io.BytesIO(MP4), len(MP4), "fuenf.mp4")
c5 = kunden.schneiden(v5["id"], schnitt=schnitt)[0]
kunden.freigeben(c5["id"], jetzt=s, sofort=True)
gesendet.clear()
kunden.senden(s, senden)
assert gesendet == [] and kunden.clip(c5["id"])["status"] == "frei"

# --- 8. Übersicht für die Zentrale: alles da, nichts Geheimes --------------------------------------
buffer(k["id"], "youtube", "instagram")
ov = kunden.uebersicht(s, seite="https://beispiel.github.io/x/hochladen.html")
roh = json.dumps(ov, ensure_ascii=False)
assert "GEHEIMER-SCHLUESSEL" not in roh and '"key"' not in roh, "Der Schlüssel geht nie an die Website"
eins = ov["kunden"][0]
assert eins["link"] == "https://beispiel.github.io/x/hochladen.html#" + kunden.kunde(k["id"])["code"]
assert eins["zahlen"]["pruefen"] >= 1 and eins["zahlen"]["online"] == 3 and eins["zahlen"]["frei"] == 1, eins["zahlen"]
assert eins["konten"] == {"youtube": "Friseur", "tiktok": "", "instagram": "Friseur"}, eins["konten"]
assert next(c for c in ov["clips"] if c["id"] == c5["id"])["geplant"], "Die Zentrale zeigt, wann es online geht"

# --- 9. Trennung: die eigenen Kanäle sehen nichts davon --------------------------------------------
import clips as clipper  # noqa: E402
assert list(clipper.all_campaigns()) == [] and not store.state().get("uploads"), "Kundenvideos tauchen nie bei den eigenen Kanälen auf"

# --- 10. Aufräumen: Original erst löschen, wenn alles entschieden und eine Woche her ist ------------
kunden.aufraeumen(store.now() + dt.timedelta(days=2))
assert os.path.exists(kunden.pfad(kunden.video(v["id"]))), "Eine Woche lang bleibt das Original"
spaeter = store.now() + dt.timedelta(days=60)
kunden.aufraeumen(spaeter)
assert kunden.video(v["id"])["status"] == "archiv" and not os.path.exists(kunden.pfad(kunden.video(v["id"]))), "Danach wird Platz frei"
assert not os.path.exists(kunden.pfad(kunden.clip(c1["id"]), c1["datei"])) and kunden.clip(c1["id"])["datei"] == "", "Fertige Clips bleiben 30 Tage"
assert os.path.exists(kunden.pfad(kunden.video(v5["id"]))) and os.path.exists(kunden.pfad(kunden.clip(c5["id"]))), "Offenes bleibt immer"

# --- 11. Eigenes Buffer-Konto des Kunden: nie das von Julius, nie das eines anderen Kunden ----------
import social  # noqa: E402

KANAELE = {"schluessel-des-kunden-1234": [{"id": "yt1", "service": "youtube", "name": "friseur", "displayName": "Friseur Müller"},
                                          {"id": "ig1", "service": "instagram", "name": "friseur_ig"},
                                          {"id": "li1", "service": "linkedin", "name": "egal"}],
           "schluessel-von-julius-12345": [{"id": "tt-julius", "service": "tiktok", "name": "60sek"}],
           "schluessel-ohne-kanaele-123": []}
gepostet = []


def gql(key, query, variables=None):
    if key not in KANAELE:
        raise social.ApiError("Buffer kennt diesen Schlüssel nicht.")
    if "organizations" in query:
        return {"account": {"organizations": [{"id": "o1", "name": "X"}]}}
    if "channels(" in query:
        return {"channels": KANAELE[key]}
    gepostet.append((key, variables["i"]))
    return {"createPost": {"post": {"id": "p%d" % len(gepostet)}}}


social._gql = gql
social.buffer_save({"key": "schluessel-von-julius-12345", "channels": {"tiktok": "tt-julius"}, "names": {}})
fehler(lambda: kunden.buffer_verbinden(k["id"], "kurz"), "Schlüssel")
fehler(lambda: kunden.buffer_verbinden(k["id"], "schluessel-ohne-kanaele-123"), "noch kein")
fehler(lambda: kunden.buffer_verbinden(k["id"], "schluessel-von-julius-12345"), "dein eigenes")
namen = kunden.buffer_verbinden(k["id"], " schluessel-des-kunden-1234 ")
assert namen == {"youtube": "Friseur Müller", "instagram": "friseur_ig"}, namen
assert social.buffer_load()["key"] == "schluessel-von-julius-12345", "Dein eigenes Buffer bleibt unberührt"
k2 = kunden.neu("Gärtner Schmidt")
fehler(lambda: kunden.buffer_verbinden(k2["id"], "schluessel-des-kunden-1234"), "Friseur Müller")

# Posten: Video nur einmal ablegen, YouTube mit Titel, nirgends ein Link, keine KI-Kennzeichnung bei echten Aufnahmen
abgelegt = []
social.host_video = lambda datei: abgelegt.append(datei) or "https://ablage/x.mp4"
c = kunden._clip_setzen(c5["id"], titel="Warum hält ein Schnitt nur 2 Wochen?", text="Mehr auf www.x.de. #friseur")
kd = kunden.kunde(k["id"])
assert kunden.buffer_post(kd, c, "youtube") == "p1" and kunden.buffer_post(kd, c, "instagram") == "p2"
assert abgelegt == [kunden.pfad(c)], abgelegt
open(kunden.pfad(c, "korrigiert.mp4"), "w").write("neu")
kunden.buffer_post(kd, {**c, "datei": "korrigiert.mp4"}, "youtube")
assert abgelegt[1:] == [kunden.pfad(c, "korrigiert.mp4")], "Nach einer Korrektur geht nie die alte Fassung raus"
gepostet.pop()
(sk, yt), (_, ig) = gepostet
assert sk == "schluessel-des-kunden-1234" and yt["channelId"] == "yt1" and yt["assets"] == [{"video": {"url": "https://ablage/x.mp4"}}]
assert yt["metadata"]["youtube"] == {"title": "Warum hält ein Schnitt nur 2 Wochen?", "categoryId": "22", "type": "short", "privacy": "public",
                                     "madeForKids": False}, yt["metadata"]
assert ig["metadata"]["instagram"]["type"] == "reel" and ig["text"].startswith("Warum hält ein Schnitt nur 2 Wochen?")
assert "www." not in yt["text"] + ig["text"] and "#friseur" in yt["text"]
kunden.buffer_post({**kd, "buffer": {**kd["buffer"], "channels": {"tiktok": "tt9"}}}, c, "tiktok")
assert gepostet[-1][1]["metadata"] == {"tiktok": {"isAiGenerated": False}}


def abgerissen(*a, **kw):
    raise social.ApiError("Keine Verbindung ins Internet (timed out).")


def kaputte_antwort(*a, **kw):
    raise social.ApiError("502: Bad Gateway")


def abgelehnt(*a, **kw):
    raise social.ApiError("Buffer: Kanal getrennt")


for fn, art in ((abgerissen, kunden.Unklar), (kaputte_antwort, kunden.Unklar), (abgelehnt, social.ApiError)):
    social._gql = fn
    try:
        kunden.buffer_post(kd, c, "youtube")
        raise AssertionError("Fehler muss durchkommen")
    except art as e:
        assert isinstance(e, kunden.Unklar) == (art is kunden.Unklar), e
social.host_video = lambda datei: (_ for _ in ()).throw(social.ApiError("Video konnte nicht kurz abgelegt werden (x). Nächster Versuch in 3 Stunden."))
try:
    kunden.buffer_post(kd, {**c, "datei": "andere.mp4"}, "youtube")
    raise AssertionError("Fehler muss durchkommen")
except social.ApiError as e:
    assert "3 Stunden" not in str(e) and not isinstance(e, kunden.Unklar), e
kunden.buffer_trennen(k["id"])
assert kunden.kunde(k["id"])["buffer"] == {} and kunden.uebersicht(s)["kunden"][0]["konten"]["youtube"] == ""
kunden.loeschen(k2["id"])

# --- 12. Kunde löschen: alles weg -----------------------------------------------------------------
kunden.loeschen(k["id"])
d = kunden.laden()
assert d == {"kunden": [], "videos": [], "clips": []} and not os.path.exists(store.path("kunden", k["id"])), d

print("kunden_test ok")
