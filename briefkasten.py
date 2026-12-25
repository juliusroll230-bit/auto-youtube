"""Briefkasten für Kundenvideos: Der Kunde lädt auf einer eigenen Seite hoch, die Dateien landen in Julius' Google Drive, die Zentrale holt sie ab.

Julius 25.12.2026: „Die sollen keinen Zugriff auf die Zentrale haben“, „Google Drive oder Apple Cloud oder denkt ihr euch was aus“.

Weg: Upload-Seite (`docs/hochladen.html`, öffentlich) > kurze verschlüsselte Nachricht über ntfy > Zentrale legt bei Google einen Upload an und schickt
die Adresse zurück > die Seite lädt direkt zu Google hoch > die Zentrale holt die Datei von dort.

- Die Zentrale bleibt von außen unerreichbar, sie baut nur Verbindungen nach außen auf. Der Kunde sieht nichts außer seinem Namen und seinem eigenen Upload.
- Jeder Kunde hat einen eigenen geheimen Link. Aus dem Teil hinter dem # entstehen Thema und Schlüssel, ntfy sieht nur Unlesbares.
- Google-Zugang nur mit `drive.file`: die App sieht ausschließlich Dateien, die sie selbst angelegt hat, nie den Rest von Julius' Drive.
- Alle Adressen und Zugänge bleiben aus Protokoll und Oberfläche heraus (`stand()` zeigt nur Konto, Prüfzeit und Fehlertext).
"""
import base64
import collections
import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import kunden
import store

NTFY = "https://ntfy.sh"
GOOGLE = "https://www.googleapis.com"
TOKEN = "https://oauth2.googleapis.com/token"
SCOPE = "https://www.googleapis.com/auth/drive.file"
SEITE = ""                        # Adresse der Upload-Seite, setzt server.py
OBEN = "Kundenvideos"             # Ordner in Google Drive, darin ein Ordner je Kunde

PRO_TAG = 20                      # Videos je Kunde und Tag
PRO_STUNDE, ANTWORTEN_TAG = 60, 150   # Antworten je Kunde und Stunde, zusammen am Tag: ntfy erlaubt 250, der Rest bleibt für die Push-Nachrichten
ALT = 300                         # ältere Fragen beantwortet niemand mehr (Sekunden)
DRIVE_TAGE = 14                   # so lange bleibt die Kopie in Google Drive, nachdem die Zentrale sie geholt hat
DRIVE_RESERVE = 500 * 1024 ** 2   # so viel bleibt in Google Drive frei, sonst käme bei Julius keine E-Mail mehr an
HALB_TAGE = 8                     # Google vergisst einen halben Upload nach einer Woche
VERSUCHE = 5

SPAETER = "Das klappt gerade nicht. Bitte in ein paar Minuten nochmal versuchen."


class Fehler(RuntimeError):
    """Google Drive macht nicht mit. Der Text ist für Julius, link zeigt auf die Stelle zum Beheben."""

    def __init__(self, text, link="", code=0):
        super().__init__(text)
        self.link, self.code = link, code


# --- Nachrichten zwischen Upload-Seite und Zentrale -------------------------------------------------------

def schluessel(code):
    """(Thema Seite > Zentrale, Thema Zentrale > Seite, Schlüssel) aus dem geheimen Teil des Links. Genauso rechnet docs/hochladen.html."""
    h = lambda zweck: hashlib.sha256(f"{code}|{zweck}".encode())  # noqa: E731
    return "kv-" + h("an").hexdigest()[:40], "kv-" + h("ab").hexdigest()[:40], h("key").digest()


def packen(code, richtung, daten):
    nonce = os.urandom(12)
    return base64.urlsafe_b64encode(nonce + AESGCM(schluessel(code)[2]).encrypt(nonce, json.dumps(daten, ensure_ascii=False).encode(), richtung.encode())).decode()


def auspacken(code, richtung, text):
    """Inhalt einer Nachricht oder None, wenn sie nicht mit diesem Link geschrieben wurde."""
    try:
        roh = base64.urlsafe_b64decode(text.encode())
        daten = json.loads(AESGCM(schluessel(code)[2]).decrypt(roh[:12], roh[12:], richtung.encode()))
    except (InvalidTag, ValueError, AttributeError):
        return None
    return daten if isinstance(daten, dict) else None


# --- Google Drive ---------------------------------------------------------------------------------------------

_zugang_da = ["", 0.0]            # kurzer Zugang (1 Stunde) nur im Speicher
_stoerung = {}                    # was gerade nicht geht, verschwindet mit dem nächsten Erfolg


def _zugang_weg():
    _zugang_da[:] = ["", 0.0]


def _offen(anfrage, timeout=60):
    """Eine Anfrage an Google. Fehler werden zu klaren Sätzen, Zugänge und Adressen stehen nie darin."""
    try:
        antwort = urllib.request.urlopen(anfrage, timeout=timeout)
    except urllib.error.HTTPError as e:
        text = e.read(4000).decode("utf-8", "replace")
        link = re.search(r"https://console\.(?:developers|cloud)\.google\.com/[^\s\"\\]+", text)
        if "invalid_grant" in text:
            f = Fehler("Google Drive ist nicht mehr verbunden. Bitte einmal neu verbinden.", code=401)
        elif link:
            f = Fehler("In deinem Google-Projekt ist Google Drive noch ausgeschaltet. Einmal einschalten, eine Minute warten, dann „Nochmal prüfen“.", link[0], 403)
        elif "storageQuotaExceeded" in text:
            f = Fehler("In deinem Google Drive ist kein Platz mehr frei.", "https://drive.google.com/settings/storage", 403)
        else:
            f = Fehler(f"Google Drive hat abgelehnt (Meldung {e.code}).", code=e.code)
        if e.code != 404:
            _stoerung.update(text=str(f), link=f.link)
        raise f from None
    except (OSError, http.client.HTTPException) as e:
        f = Fehler("Google Drive ist gerade nicht erreichbar. Die Zentrale versucht es weiter.")
        _stoerung.update(text=str(f), link="")
        raise f from e
    _stoerung.clear()
    return antwort


def _zugang():
    if time.time() > _zugang_da[1]:
        cfg = store.config()
        if not cfg.get("drive_token"):
            raise Fehler("Google Drive ist noch nicht verbunden.")
        daten = {"client_id": cfg.get("analytics_client_id", ""), "client_secret": cfg.get("analytics_client_secret", ""),
                 "refresh_token": cfg["drive_token"], "grant_type": "refresh_token"}
        with _offen(urllib.request.Request(TOKEN, urllib.parse.urlencode(daten).encode())) as r:
            t = json.loads(r.read())
        _zugang_da[:] = [t["access_token"], time.time() + t.get("expires_in", 3600) - 300]
    return _zugang_da[0]


def _drive(methode, weg, frage=None, daten=None, kopf=None, timeout=60):
    """Offene Antwort von Google Drive, der Aufrufer schließt sie."""
    for nochmal in (True, False):
        r = urllib.request.Request(f"{GOOGLE}/{weg}" + ("?" + urllib.parse.urlencode(frage) if frage else ""), method=methode,
                                   data=None if daten is None else json.dumps(daten).encode(),
                                   headers={"Authorization": "Bearer " + _zugang(), **({"Content-Type": "application/json; charset=UTF-8"} if daten is not None else {}), **(kopf or {})})
        try:
            return _offen(r, timeout)
        except Fehler as e:
            if e.code != 401 or not nochmal or "neu verbinden" in str(e):
                raise
            _zugang_weg()


def _json(methode, weg, frage=None, daten=None):
    with _drive(methode, "drive/v3/" + weg, frage, daten) as r:
        return json.loads(r.read() or b"{}")


def _loeschen(fid):
    try:
        _drive("DELETE", "drive/v3/files/" + fid).close()
    except Fehler as e:
        if e.code != 404:
            raise


def _ordner(fid, name, oben="root"):
    """ID des Ordners. Fehlt er oder liegt er im Papierkorb, entsteht ein neuer."""
    if fid:
        try:
            if not _json("GET", "files/" + fid, {"fields": "id,trashed"}).get("trashed"):
                return fid
        except Fehler as e:
            if e.code != 404:
                raise
    return _json("POST", "files", {"fields": "id"}, {"name": name, "mimeType": "application/vnd.google-apps.folder", "parents": [oben]})["id"]


def _oben():
    alt = store.config().get("drive_ordner")
    fid = _ordner(alt, OBEN)
    if fid != alt:
        store.save_config(drive_ordner=fid)
    return fid


def _kundenordner(k):
    fid = _ordner(k.get("ordner"), k["name"], _oben())
    if fid != k.get("ordner"):
        kunden.aendere(lambda d: kunden.kunde(k["id"], d).__setitem__("ordner", fid))
    return fid


def _dateien(k):
    """Was in Google Drive für diesen Kunden liegt (nur von der App angelegte Dateien)."""
    out, frage = [], {"q": f"'{k['ordner']}' in parents and trashed=false", "pageSize": 1000,
                      "fields": "nextPageToken,files(id,name,size,md5Checksum,createdTime,appProperties)"} if k.get("ordner") else None
    while frage:
        r = _json("GET", "files", frage)
        out += [f for f in r.get("files", []) if (f.get("appProperties") or {}).get("video")]
        frage = {**frage, "pageToken": r["nextPageToken"]} if r.get("nextPageToken") else None
    return out


def _herkunft():
    teile = urllib.parse.urlsplit(SEITE)
    return f"{teile.scheme}://{teile.netloc}"


def _sitzung(name, typ, groesse, ordner, vid):
    """Legt bei Google einen Upload an. Nur die Adresse geht an den Kunden: sie gilt eine Woche und nur für diese eine Datei.
    „Origin“ muss die Upload-Seite sein, sonst lehnt der Browser des Kunden den Upload ab."""
    with _drive("POST", "upload/drive/v3/files", {"uploadType": "resumable", "fields": "id,size,md5Checksum"},
                {"name": name, "parents": [ordner], "appProperties": {"video": vid}},
                {"X-Upload-Content-Type": typ, "X-Upload-Content-Length": str(groesse), "Origin": _herkunft()}) as r:
        return r.headers["Location"]


def _platz_schaffen(groesse):
    """Reicht der Platz in Google Drive? Sonst gehen zuerst die ältesten Kopien, die die Zentrale schon hat."""
    q = _json("GET", "about", {"fields": "storageQuota"})["storageQuota"]
    if not q.get("limit"):
        return
    frei = int(q["limit"]) - int(q["usage"]) - DRIVE_RESERVE
    if frei < groesse:
        d = kunden.laden()
        da = {v["id"] for v in d["videos"] if v.get("da_at")}
        for f in sorted((f for k in d["kunden"] for f in _dateien(k) if f["appProperties"]["video"] in da), key=lambda f: f["createdTime"]):
            _loeschen(f["id"])
            frei += int(f["size"])
            if frei >= groesse:
                return
        store.log("warn", "Google Drive ist voll, ein Kundenvideo passte nicht mehr hinein.")
        raise ValueError("Gerade ist zu wenig Platz für dieses Video. Bitte später nochmal versuchen.")


# --- Verbinden und prüfen ----------------------------------------------------------------------------------------

def stand():
    cfg = store.config()
    s = cfg.get("drive_stand") or {}
    return {"verbunden": bool(cfg.get("drive_token")), "konto": s.get("konto", ""), "geprueft": s.get("geprueft", ""), "hoert": _hoert.is_set(),
            "fehler": _stoerung.get("text") or s.get("fehler", ""), "link": _stoerung.get("link") or s.get("link", "")}


def verbinden(token, rechte):
    if SCOPE not in (rechte or "").split():
        raise ValueError("Bei Google fehlte das Häkchen für Google Drive. Bitte nochmal verbinden und das Häkchen setzen.")
    store.save_config(drive_token=token, drive_stand={})
    _zugang_weg()
    ok = selbsttest()
    wecken()
    return ok


def trennen():
    """Vergisst den Zugang. Bei Google selbst wird nichts widerrufen, sonst verlöre die Zentrale auch die Zuschauer-Daten (gleiche Anmeldung)."""
    store.save_config(drive_token="", drive_stand={})
    _zugang_weg()
    _stoerung.clear()
    wecken()


def selbsttest():
    """Geht den ganzen Weg einmal mit einer winzigen Datei: anlegen, wie ein Browser hochladen, holen, vergleichen, löschen."""
    s = {**(store.config().get("drive_stand") or {}), "fehler": "", "link": ""}
    probe, fid = secrets.token_bytes(64), None
    herkunft = _herkunft()
    try:
        s["konto"] = _json("GET", "about", {"fields": "user(emailAddress)"})["user"]["emailAddress"]
        url = _sitzung("Test der Zentrale.bin", "application/octet-stream", len(probe), _oben(), "test")
        vorab = {"Origin": herkunft, "Access-Control-Request-Method": "PUT", "Access-Control-Request-Headers": "content-range,content-type"}
        hoch = {"Origin": herkunft, "Content-Type": "application/octet-stream", "Content-Range": f"bytes 0-{len(probe) - 1}/{len(probe)}"}
        for r in (urllib.request.Request(url, method="OPTIONS", headers=vorab), urllib.request.Request(url, probe, hoch, method="PUT")):
            with _offen(r) as a:
                if a.headers.get("Access-Control-Allow-Origin") not in (herkunft, "*"):
                    raise Fehler("Google lässt die Upload-Seite nicht hochladen. Schick Claude diese Meldung.")
                fid = json.loads(a.read() or b"{}").get("id")
        with _drive("GET", "drive/v3/files/" + fid, {"alt": "media"}) as a:
            if a.read() != probe:
                raise Fehler("Die Testdatei kam verändert zurück. Bitte nochmal prüfen.")
        s["geprueft"] = store.now().isoformat(timespec="seconds")
    except Fehler as e:
        s.update(fehler=str(e), link=e.link)
    except (KeyError, TypeError, ValueError):
        s["fehler"] = "Google Drive hat unerwartet geantwortet. Bitte nochmal prüfen."
    finally:
        if fid:
            try:
                _loeschen(fid)
            except Fehler:
                pass
    store.save_config(drive_stand=s)
    return not s["fehler"]


# --- Fragen der Upload-Seite beantworten ----------------------------------------------------------------------------

_gezaehlt = {}                                    # Kunde -> Zeitpunkte der Antworten
_gemerkt = collections.OrderedDict()              # (Kunde, Frage) -> Antwort: bei Funklöchern fragt die Seite nochmal


def _zuviel(kid):
    jetzt = time.time()
    for x, zeiten in list(_gezaehlt.items()):
        _gezaehlt[x] = [t for t in zeiten if jetzt - t < 86400]
    if sum(jetzt - t < 3600 for t in _gezaehlt.get(kid, [])) >= PRO_STUNDE or sum(map(len, _gezaehlt.values())) >= ANTWORTEN_TAG:
        return True
    _gezaehlt.setdefault(kid, []).append(jetzt)
    return False


def _heute(kid):
    tag = store.now().date().isoformat()
    return sum(v["kunde"] == kid and v["weg"] == "link" and v["at"][:10] == tag for v in kunden.laden()["videos"])


def _platz(k, f):
    groesse = f.get("groesse")
    if type(groesse) is not int:
        raise ValueError("Diese Datei lässt sich nicht hochladen.")
    name, endung = kunden.pruefe_datei(f.get("name"), groesse)
    if _heute(k["id"]) >= PRO_TAG:
        raise ValueError("Für heute sind genug Videos angekommen. Morgen geht es weiter.")
    _platz_schaffen(groesse)
    ordner = _kundenordner(k)
    typ = f.get("typ") if re.fullmatch(r"video/[\w.+-]{1,60}", str(f.get("typ"))) else "application/octet-stream"
    v = kunden.video_neu(k["id"], name, endung, groesse, "link", f.get("notiz"))
    try:
        return {"video": v["id"], "url": _sitzung(name + endung, typ, groesse, ordner, v["id"])}
    except BaseException:
        kunden.video_loeschen(v["id"])
        raise


def _fertig(k, f):
    da = any(x["appProperties"]["video"] == f.get("video") for x in _dateien(k))
    if da:
        threading.Thread(target=nachsehen, daemon=True).start()
    return {"ok": da}


def _antwort(k, f):
    try:
        if not store.config().get("drive_token"):
            return {"fehler": "Der Upload ist noch nicht eingerichtet. Bitte kurz Bescheid geben."}
        if f.get("art") == "hallo":
            return {"name": k["name"]}
        if f.get("art") == "platz":
            return _platz(k, f)
        if f.get("art") == "fertig":
            return _fertig(k, f)
        return {"fehler": "Diese Seite ist veraltet. Bitte neu laden."}
    except ValueError as e:
        return {"fehler": str(e)}
    except Exception as e:  # noqa: BLE001  der Kunde bekommt immer eine Antwort, die Ursache steht für Julius im Protokoll
        store.log("warn", f"Upload-Seite von „{k['name']}“: {e if isinstance(e, Fehler) else type(e).__name__}")
        return {"fehler": SPAETER}


def bearbeiten(kid, m):
    """Beantwortet eine Nachricht der Upload-Seite. None heißt: zu alt, nicht mit diesem Link geschrieben oder zu viele."""
    k = kunden.kunde(kid)
    f = auspacken(k["code"], "an", m.get("message"))
    if time.time() - m["time"] > ALT or not f or not f.get("id") or _zuviel(kid):
        return None
    frage = (kid, str(f["id"])[:80])
    a = _gemerkt.get(frage)
    if a is None:
        a = _gemerkt[frage] = {**_antwort(k, f), "zu": frage[1]}
        while len(_gemerkt) > 500:
            _gemerkt.popitem(last=False)
    urllib.request.urlopen(urllib.request.Request(f"{NTFY}/{schluessel(k['code'])[1]}", packen(k["code"], "ab", a).encode(), method="POST"), timeout=20).close()
    return a


# --- Zuhören -----------------------------------------------------------------------------------------------------------

_neu = threading.Event()          # Kunden oder Links haben sich geändert
_hoert = threading.Event()        # gerade verbunden
_leitung = [None]


def wecken():
    """Nach jeder Änderung an Kunden, Links oder Drive: sofort mit den neuen Themen zuhören."""
    _neu.set()
    if _leitung[0]:
        try:
            _leitung[0].shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def _lauschen(themen, seit):
    """Eine offene Verbindung für alle Kunden zusammen. Endet, wenn sie abreißt oder `wecken` sie beendet. Gibt die letzte Nachricht zurück."""
    u = urllib.parse.urlsplit(NTFY)
    c = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)(u.netloc, timeout=100)   # ntfy meldet sich alle 45 s
    try:
        c.request("GET", f"/{','.join(themen)}/json?since={seit}")
        _leitung[0] = c.sock
        antwort = c.getresponse()
        if antwort.status != 200:
            raise OSError(f"Meldung {antwort.status}")
        for zeile in antwort:
            m = json.loads(zeile)
            if m.get("event") == "open":
                _hoert.set()
            if m.get("event") == "message" and m.get("topic") in themen:
                seit = m["id"]
                try:
                    bearbeiten(themen[m["topic"]], m)
                except KeyError:
                    pass                      # Kunde wurde gerade gelöscht
                except OSError as e:
                    store.log("warn", f"Antwort an die Upload-Seite ging nicht raus ({type(e).__name__}).")
            if _neu.is_set():
                break
    finally:
        _hoert.clear()
        _leitung[0] = None
        c.close()
    return seit


def hoeren():
    """Läuft dauerhaft im Hintergrund. Ohne Kunden gibt es keine Verbindung nach außen."""
    seit, pause = f"{ALT}s", 0
    while True:
        _neu.clear()
        themen = {schluessel(k["code"])[0]: k["id"] for k in kunden.laden()["kunden"]}
        if not themen:
            _neu.wait(600)
            continue
        t0 = time.time()
        try:
            seit = _lauschen(themen, seit)
        except (OSError, ValueError, http.client.HTTPException):
            pass
        pause = 0 if _neu.is_set() or time.time() - t0 > 60 else min(300, pause * 2 + 2)
        _neu.wait(pause)


# --- Abholen und aufräumen -----------------------------------------------------------------------------------------------

_holen = threading.Lock()


def _stuecke(f):
    """Lädt eine Datei Stück für Stück. Stimmt am Ende die Prüfsumme nicht, wird sie nicht genommen."""
    summe = hashlib.md5()
    with _drive("GET", "drive/v3/files/" + f["id"], {"alt": "media"}, timeout=120) as r:
        while s := r.read(1024 * 1024):
            summe.update(s)
            yield s
    if summe.hexdigest() != f["md5Checksum"]:
        raise Fehler("Das Video kam beschädigt an.")


def _abholen(v, f):
    if int(f.get("size") or 0) != v["groesse"]:
        kunden.video_setzen(v["id"], status="fehler", fehler="Das Video kam nicht vollständig an. Bitte nochmal hochladen lassen.")
    elif shutil.disk_usage(store.DATA).free < v["groesse"] + kunden.PLATZ_RESERVE:
        kunden.video_setzen(v["id"], schritt="Wartet: auf dem Server ist zu wenig Platz")
    else:
        try:
            kunden.video_setzen(v["id"], schritt="Wird aus Google Drive geholt")
            kunden.speichern(v, _stuecke(f))
            kunden.video_setzen(v["id"], schritt="")
        except kunden.KeinVideo as e:
            kunden.video_setzen(v["id"], status="fehler", fehler=str(e))
        except (Fehler, ValueError, OSError, http.client.HTTPException) as e:
            n = v.get("versuche", 0) + 1
            store.log("warn", f"„{v['name']}“ ließ sich nicht aus Google Drive holen ({n}. Versuch): {e if isinstance(e, (Fehler, ValueError)) else type(e).__name__}")
            kunden.video_setzen(v["id"], versuche=n, **({"status": "fehler", "fehler": "Das Video ließ sich nicht aus Google Drive holen."} if n >= VERSUCHE else {}))


def nachsehen():
    """Holt alles, was in Google Drive angekommen ist, auch wenn die Upload-Seite sich nicht mehr gemeldet hat (Handy aus, Seite zu)."""
    with _holen:
        d = kunden.laden()
        for k in d["kunden"]:
            offen = [v for v in d["videos"] if v["kunde"] == k["id"] and v["weg"] == "link" and v["status"] == "laedt"]
            if not offen:
                continue
            try:
                da = {f["appProperties"]["video"]: f for f in _dateien(k)}
            except Fehler:
                return                        # steht in stand()
            for v in offen:
                if v["id"] in da:
                    _abholen(v, da[v["id"]])
                elif store.now().timestamp() - store.dt.datetime.fromisoformat(v["at"]).timestamp() > HALB_TAGE * 86400:
                    kunden.video_loeschen(v["id"])


def aufraeumen():
    """Google Drive ist nur der Briefkasten: Kopien verschwinden 14 Tage, nachdem die Zentrale sie geholt hat. Der Kunde behält sein Original."""
    grenze = store.now().timestamp() - DRIVE_TAGE * 86400
    d = kunden.laden()
    videos = {v["id"]: v for v in d["videos"]}
    for k in d["kunden"]:
        for f in _dateien(k):
            v = videos.get(f["appProperties"]["video"])
            seit = f["createdTime"].replace("Z", "+00:00") if v is None else v.get("da_at")
            if seit and store.dt.datetime.fromisoformat(seit).timestamp() < grenze:
                _loeschen(f["id"])


def kunde_weg(k):
    """Kunde wird gelöscht: seine Kopien in Google Drive auch."""
    if k.get("ordner") and store.config().get("drive_token"):
        _loeschen(k["ordner"])
