"""Kunden-Service: fremde Videos annehmen, auf Dranbleiben schneiden, von Julius freigeben lassen, dann posten (seit 25.12.2026).

Julius 25.12.: „Social Media Managing für andere Leute“, „erst approved“, „wirklich eine klare Unterteilung“,
„die sollen keinen Zugriff auf die Zentrale haben“.

- Eigener Speicher: `kunden.json` und der Ordner `kunden/<Kunde>/`. Nichts davon steht in `state.json` oder bei den Clipi-Kampagnen,
  darum können die eigenen Kanäle, der Lernmodus und Clipi Kundenvideos weder sehen noch posten (und umgekehrt).
- Weg eines Videos: Upload-Seite des Kunden (`briefkasten.py`) oder Upload in der Zentrale > `kundenschnitt.py` > Freigabe > Sendeplatz.
- Ohne Freigabe geht nichts online. Gepostet wird über das eigene Buffer-Konto des Kunden (Instagram, TikTok, YouTube).
- `kunden.json` enthält Zugänge (Buffer-Schlüssel, geheimer Teil des Upload-Links): nie ins Log, nie ins Repo, siehe `store.GEHEIM`.
"""
import datetime as dt
import os
import re
import secrets
import shutil
import time

import linkfrei
import store

DATEI = "kunden.json"
ORDNER = "kunden"
PLATTFORMEN = ("youtube", "tiktok", "instagram")
ENDUNGEN = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp")
MAX_DATEI = 4 * 1024 ** 3
PLATZ_RESERVE = 2 * 1024 ** 3        # so viel bleibt auf dem Server immer frei
MAX_AUFRUF, MAX_TEXT, MAX_TITEL, MAX_HAKEN, MAX_NOTIZ = 40, 1500, 95, 70, 300
FENSTER = dt.timedelta(hours=3)      # so lange nach dem Sendeplatz wird noch gepostet (Server war kurz aus)
PAUSE = dt.timedelta(minutes=45)     # Mindestabstand zwischen zwei Posts desselben Kunden
NOCHMAL = dt.timedelta(hours=1)
VERSUCHE = 3
CLIP_DATEIEN = ("datei", "bild", "plan", "roh")
ORIGINAL_TAGE, CLIP_TAGE = 7, 30     # so lange bleiben Dateien, nachdem alles entschieden ist
VORGABE = {"aufruf": "", "text": "", "zeiten": [17], "tage": [0, 1, 2, 3, 4, 5, 6], "laenge": 45, "clips": 3, "sprache": "de"}


class Unklar(RuntimeError):
    """Es ist nicht sicher, ob der Post angelegt wurde. Nie von selbst nochmal senden."""


class KeinVideo(ValueError):
    """Die Datei ist kein Video. Nochmal holen hilft nicht."""


# --- Speicher -------------------------------------------------------------------------------

def laden():
    return {"kunden": [], "videos": [], "clips": [], **store.read(DATEI, {})}


def aendere(fn):
    """Eine Änderung am Speicher, geschützt gegen gleichzeitige andere. Gibt zurück, was fn zurückgibt."""
    with store.LOCK:
        d = laden()
        r = fn(d)
        store.write(DATEI, d)
        return r


def _finde(liste, id_, was):
    for x in liste:
        if x["id"] == id_:
            return x
    raise KeyError(f"{was} nicht gefunden.")


def kunde(kid, d=None):
    return _finde((d or laden())["kunden"], kid, "Kunde")


def video(vid, d=None):
    return _finde((d or laden())["videos"], vid, "Video")


def clip(cid, d=None):
    return _finde((d or laden())["clips"], cid, "Clip")


def nach_code(code):
    return next((k for k in laden()["kunden"] if secrets.compare_digest(k["code"].encode(), str(code).encode())), None)


def _iso(zeit=None):
    return (zeit or store.now()).isoformat(timespec="seconds")


def _zeit(text):
    return dt.datetime.fromisoformat(text)


def _zeile(text, laenge):
    """Eine Zeile Text ohne Links, Steuerzeichen und doppelte Leerzeichen."""
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(text or ""))
    return " ".join(linkfrei.clean(text).split())[:laenge].strip()


def _absatz(text, laenge):
    text = re.sub(r"[\x00-\x09\x0b-\x1f\x7f]+", " ", str(text or "").replace("\r\n", "\n"))
    return linkfrei.clean(text)[:laenge].strip()


# --- Kunden ---------------------------------------------------------------------------------

def neu(name, aufruf="", text=""):
    name = _zeile(name, 50)
    if not name:
        raise ValueError("Bitte einen Namen für den Kunden eintragen.")

    def fn(d):
        if any(k["name"].lower() == name.lower() for k in d["kunden"]):
            raise ValueError("Einen Kunden mit diesem Namen gibt es schon.")
        k = {**VORGABE, "id": "k-" + secrets.token_hex(4), "name": name, "at": _iso(), "code": secrets.token_urlsafe(24),
             "aufruf": _zeile(aufruf, MAX_AUFRUF), "text": _absatz(text, MAX_TEXT), "buffer": {}, "plaetze": []}
        d["kunden"].append(k)
        return k
    k = aendere(fn)
    os.makedirs(store.path(ORDNER, k["id"]), exist_ok=True)
    return k


def _zahlen(werte, erlaubt, meldung):
    try:
        out = sorted({int(w) for w in werte})
    except (TypeError, ValueError):
        out = []
    if not out or any(w not in erlaubt for w in out):
        raise ValueError(meldung)
    return out


def aendern(kid, felder):
    """Einstellungen eines Kunden. Alles wird geprüft, unbekannte Felder werden ignoriert."""
    neu_ = {}
    if "name" in felder:
        neu_["name"] = _zeile(felder["name"], 50)
        if not neu_["name"]:
            raise ValueError("Bitte einen Namen für den Kunden eintragen.")
    if "aufruf" in felder:
        neu_["aufruf"] = _zeile(felder["aufruf"], MAX_AUFRUF)
    if "text" in felder:
        neu_["text"] = _absatz(felder["text"], MAX_TEXT)
    if "zeiten" in felder:
        neu_["zeiten"] = _zahlen(felder["zeiten"], range(24), "Bitte mindestens eine Uhrzeit wählen (0 bis 23 Uhr).")[:4]
    if "tage" in felder:
        neu_["tage"] = _zahlen(felder["tage"], range(7), "Bitte mindestens einen Tag wählen.")
    if "laenge" in felder:
        neu_["laenge"] = _zahlen([felder["laenge"]], range(15, 91), "Die Länge muss zwischen 15 und 90 Sekunden liegen.")[0]
    if "clips" in felder:
        neu_["clips"] = _zahlen([felder["clips"]], range(1, 7), "Je Video sind 1 bis 6 Kurzvideos möglich.")[0]
    if "sprache" in felder:
        if felder["sprache"] not in ("de", "en", "auto"):
            raise ValueError("Diese Sprache gibt es hier nicht.")
        neu_["sprache"] = felder["sprache"]

    def fn(d):
        k = kunde(kid, d)
        if any(x is not k and x["name"].lower() == neu_.get("name", "").lower() for x in d["kunden"]):
            raise ValueError("Einen Kunden mit diesem Namen gibt es schon.")
        k.update(neu_)
        return k
    return aendere(fn)


def neuer_code(kid):
    """Neuer Upload-Link. Der alte Link funktioniert ab sofort nicht mehr."""
    code = secrets.token_urlsafe(24)
    aendere(lambda d: kunde(kid, d).__setitem__("code", code))
    return code


def loeschen(kid):
    def fn(d):
        kunde(kid, d)
        _nicht_im_schnitt([v for v in d["videos"] if v["kunde"] == kid])
        d["kunden"] = [k for k in d["kunden"] if k["id"] != kid]
        d["videos"] = [v for v in d["videos"] if v["kunde"] != kid]
        d["clips"] = [c for c in d["clips"] if c["kunde"] != kid]
    aendere(fn)
    shutil.rmtree(store.path(ORDNER, kid), ignore_errors=True)


# --- Videos ---------------------------------------------------------------------------------

def pfad(eintrag, datei=None):
    """Pfad zur Datei eines Videos oder Clips. Dateinamen vergibt nur die App, nie der Kunde."""
    return store.path(ORDNER, eintrag["kunde"], datei or eintrag["datei"])


def ist_video(kopf):
    """Erkennt echte Video-Dateien an den ersten Bytes. Abspiellisten und Ähnliches fallen durch: ffmpeg könnte darüber fremde Dateien öffnen."""
    return kopf[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip") or kopf[:4] == b"\x1aE\xdf\xa3"


def pruefe_datei(name, groesse):
    """Prüft Name und Größe vor dem Hochladen. Gibt (schöner Name, Endung) zurück."""
    stamm, endung = os.path.splitext(re.split(r"[\\/]", str(name or ""))[-1])
    if endung.lower() not in ENDUNGEN:
        raise ValueError("Bitte ein Video hochladen (mp4, mov, m4v, webm oder mkv).")
    if groesse <= 0:
        raise ValueError("Die Datei ist leer.")
    if groesse > MAX_DATEI:
        raise ValueError("Das Video ist größer als 4 GB. Bitte kürzer aufnehmen oder in kleinerer Qualität speichern.")
    if shutil.disk_usage(store.DATA).free < groesse + PLATZ_RESERVE:
        raise ValueError("Auf dem Server ist gerade zu wenig Platz.")
    return _zeile(stamm, 80) or "Video", endung.lower()


def video_neu(kid, name, endung, groesse, weg, notiz="", **mehr):
    vid = "v-" + secrets.token_hex(5)
    v = {"id": vid, "kunde": kid, "name": name, "datei": vid + endung, "groesse": groesse, "weg": weg,
         "notiz": _zeile(notiz, MAX_NOTIZ), "at": _iso(), "status": "laedt", **mehr}

    def fn(d):
        kunde(kid, d)
        d["videos"].append(v)
    aendere(fn)
    os.makedirs(store.path(ORDNER, kid), exist_ok=True)
    return v


def video_setzen(vid, **felder):
    def fn(d):
        v = video(vid, d)
        v.update(felder)
        return v
    return aendere(fn)


def speichern(v, stuecke):
    """Schreibt ein Video Stück für Stück, prüft Anfang und Größe, dann wartet es auf den Schnitt."""
    ziel, da = pfad(v), 0
    try:
        with open(ziel + ".part", "wb") as f:
            for s in stuecke:
                if da == 0 and not ist_video(s[:12]):
                    raise KeinVideo("Das ist kein Video, das wir öffnen können.")
                f.write(s)
                da += len(s)
        if da != v["groesse"]:
            raise ValueError("Der Upload wurde abgebrochen.")
        os.replace(ziel + ".part", ziel)
    except BaseException:
        if os.path.exists(ziel + ".part"):
            os.remove(ziel + ".part")
        raise
    return video_setzen(v["id"], status="wartet", da_at=_iso())


def annehmen(kid, rfile, laenge, name, notiz=""):
    """Upload in der Zentrale (z. B. ein Video, das der Kunde per WhatsApp geschickt hat)."""
    schoen, endung = pruefe_datei(name, laenge)
    v = video_neu(kid, schoen, endung, laenge, "selbst", notiz)

    def stuecke(rest=laenge):
        while rest > 0:
            s = rfile.read(min(rest, 1024 * 1024))
            if not s:
                return
            rest -= len(s)
            yield s
    try:
        return speichern(v, stuecke())
    except BaseException:
        video_loeschen(v["id"])
        raise


def _nicht_im_schnitt(videos):
    if any(v["status"] == "schneidet" for v in videos):
        raise ValueError("Hier wird gerade geschnitten. Bitte kurz warten.")


def video_nochmal(vid):
    """Nach einem Fehler nochmal, sonst weitere Kurzvideos aus anderen Stellen. Die Vorschläge von vorher bleiben."""
    if not os.path.exists(pfad(video(vid))):
        raise ValueError("Das Original ist nicht mehr da. Bitte neu hochladen.")

    def fn(d):
        v = video(vid, d)
        if v["status"] in ("laedt", "schneidet"):
            raise ValueError("Das Video ist gerade in Arbeit.")
        v.update(status="wartet", fehler="")
    aendere(fn)


def video_loeschen(vid):
    """Löscht ein Video mit allen Kurzvideos, die noch nicht online sind."""
    def fn(d):
        v = video(vid, d)
        _nicht_im_schnitt([v])
        weg = [c for c in d["clips"] if c["video"] == vid and c["status"] != "online"]
        d["clips"] = [c for c in d["clips"] if c not in weg]
        if any(c["video"] == vid for c in d["clips"]):
            v["status"] = "archiv"
        else:
            d["videos"].remove(v)
        return v, weg
    v, weg = aendere(fn)
    for eintrag, datei in [(v, v["datei"]), (v, v["id"] + ".worte.json")] + [(c, c[f]) for c in weg for f in CLIP_DATEIEN if c.get(f)]:
        _weg(pfad(eintrag, datei))


def _weg(p):
    try:
        os.remove(p)
    except FileNotFoundError:
        pass


# --- Schneiden --------------------------------------------------------------------------------

def naechstes():
    """Ältestes Video, das auf den Schnitt wartet."""
    return next((v for v in laden()["videos"] if v["status"] == "wartet"), None)


def naechster_umbau():
    """Clip, den Julius geändert hat (neuer Text im Bild oder korrigierte Untertitel)."""
    return next((c for c in laden()["clips"] if c["status"] == "umbau"), None)


def nach_neustart():
    """Was beim Ausschalten gerade in Arbeit war, kommt wieder in die Reihe."""
    def fn(d):
        for v in d["videos"]:
            if v["status"] == "schneidet":
                v["status"] = "wartet"
    aendere(fn)


def schneiden(vid, melde=None, schnitt=None):
    """Schneidet ein Video in Kurzvideos. Alle warten danach auf Julius."""
    if schnitt is None:
        from kundenschnitt import schneiden as schnitt
    v = video_setzen(vid, status="schneidet", fehler="")
    k = kunde(v["kunde"])
    bisher = [c for c in laden()["clips"] if c["video"] == vid]
    try:
        fertig = schnitt(pfad(v), store.path(ORDNER, k["id"]), k, {**v, "genutzt": [(c["von"], c["bis"]) for c in bisher if "von" in c]},
                         melde or (lambda text: None))
    except Exception as e:
        video_setzen(vid, status="fertig" if bisher else "fehler", fehler=str(e)[:200])
        raise

    def fn(d):
        alt = [c for c in d["clips"] if c["video"] == vid]
        ab = max([c["n"] for c in alt], default=0)
        clips = [{"id": f"{vid}-{ab + i}", "kunde": k["id"], "video": vid, "n": ab + i, "status": "pruefen", "at": _iso(),
                  "text": kunde(k["id"], d)["text"], "post": {}, "fehler": {}, **c} for i, c in enumerate(fertig, 1)]
        d["clips"] += clips
        video(vid, d).update(status="fertig", fertig_at=_iso())
        return clips
    return aendere(fn)


def umbauen(cid, haken=None, worte=None):
    """Text im Bild oder Untertitel ändern: der Clip wird neu gebaut und braucht danach wieder eine Freigabe."""
    def fn(d):
        c = clip(cid, d)
        _nur_offen(c)
        c.update(status="umbau", sofort=False)
        if haken is not None:
            c["haken"] = _zeile(haken, MAX_HAKEN)
        if worte is not None:
            c["worte"] = _absatz(worte, 4000)
        return c
    if not clip(cid).get("roh"):
        raise ValueError("Bei diesem Video lässt sich der Text nicht mehr ändern.")
    return aendere(fn)


def umbau_fertig(cid, bauen=None):
    """Baut einen geänderten Clip neu. Danach wartet er wieder auf Julius, auch wenn es nicht geklappt hat."""
    if bauen is None:
        from kundenschnitt import neu_bauen as bauen
    c = clip(cid)
    try:
        neu_ = bauen(store.path(ORDNER, c["kunde"]), c, kunde(c["kunde"]))
    except Exception as e:
        _clip_setzen(cid, status="pruefen", hinweis=f"Der neue Text ist noch nicht im Video: {str(e)[:150]}")
        raise

    def fn(d):
        jetzt = clip(cid, d)
        if jetzt["status"] != "umbau" or (jetzt["haken"], jetzt["worte"]) != (c["haken"], c["worte"]):    # inzwischen abgelehnt oder nochmal geändert
            jetzt.update({f: neu_[f] for f in ("datei", "bild", "plan") if f in neu_})
        else:
            jetzt.update(status="pruefen", **neu_)
        jetzt.pop("hinweis", None)
        return jetzt
    try:
        fertig = aendere(fn)
    except KeyError:        # inzwischen gelöscht
        for f in ("datei", "bild", "plan"):
            if neu_.get(f):
                _weg(pfad(c, neu_[f]))
        raise
    for f in ("datei", "bild", "plan"):
        if c.get(f) and c[f] != fertig.get(f):
            _weg(pfad(c, c[f]))
    return fertig


# --- Freigabe -----------------------------------------------------------------------------------

def _nur_offen(c):
    if c["status"] == "online" or c.get("post"):
        raise ValueError("Dieses Video ist schon online.")


def _clip_setzen(cid, pruefe=None, **felder):
    def fn(d):
        c = clip(cid, d)
        if pruefe:
            pruefe(c)
        c.update(felder)
        return c
    return aendere(fn)


def clip_aendern(cid, felder):
    """Titel und Text zum Post. Der Text im Bild geht über `umbauen`."""
    neu_ = {}
    if "titel" in felder:
        neu_["titel"] = _zeile(felder["titel"], MAX_TITEL)
        if not neu_["titel"]:
            raise ValueError("Bitte einen Titel eintragen.")
    if "text" in felder:
        neu_["text"] = _absatz(felder["text"], MAX_TEXT)
    return _clip_setzen(cid, _nur_offen, **neu_)


def freigeben(cid, jetzt=None, sofort=False):
    def pruefe(c):
        if c["status"] not in ("pruefen", "fehler", "frei"):
            raise ValueError("Dieses Video lässt sich gerade nicht freigeben.")
    return _clip_setzen(cid, pruefe, status="frei", frei_at=_iso(jetzt), sofort=bool(sofort), fehler={})


def ablehnen(cid):
    return _clip_setzen(cid, _nur_offen, status="abgelehnt", entschieden_at=_iso(), sofort=False)


def zuruecknehmen(cid):
    """Freigabe oder Ablehnung zurücknehmen, solange nichts online ist."""
    return _clip_setzen(cid, _nur_offen, status="pruefen", sofort=False, fehler={})


# --- Sendeplätze und Posten -------------------------------------------------------------------------

def _plaetze(k, ab):
    tag = ab.date()
    while True:
        if tag.weekday() in k["tage"]:
            for h in k["zeiten"]:
                platz = dt.datetime.combine(tag, dt.time(h), tzinfo=store.TZ)
                if platz >= ab:
                    yield platz
        tag += dt.timedelta(days=1)


def _angefangen(c):
    return bool(c.get("post") or c.get("fehler"))


def plan(k, jetzt, d=None):
    """Welcher freigegebene Clip kommt wann? Jeder Sendeplatz nur einmal, nie rückwirkend vor der Freigabe."""
    offen = [c for c in (d or laden())["clips"] if c["kunde"] == k["id"] and c["status"] == "frei" and not _angefangen(c)]
    offen.sort(key=lambda c: (not c.get("sofort"), c["frei_at"]))
    plaetze, out = _plaetze(k, jetzt - FENSTER), []
    for c in offen:
        if c.get("sofort"):
            out.append((c["id"], jetzt))
            continue
        for p in plaetze:
            if _iso(p) not in k["plaetze"] and p >= _zeit(c["frei_at"]):
                out.append((c["id"], p))
                break
    return out


def _dran(k, jetzt, d):
    """Clip-ID, die dieser Kunde jetzt posten soll: zuerst angefangene mit fehlender Plattform, sonst der fällige Sendeplatz."""
    for c in d["clips"]:
        if c["kunde"] == k["id"] and c["status"] == "frei" and _angefangen(c) and _fehlt(k, c, jetzt):
            return c["id"]
    for cid, platz in plan(k, jetzt, d):
        if platz > jetzt:
            break
        if clip(cid, d).get("sofort"):
            return cid
        if k.get("letzter") and jetzt - _zeit(k["letzter"]) < PAUSE:
            break
        k["plaetze"] = (k["plaetze"] + [_iso(platz)])[-40:]
        return cid
    return None


def _fehlt(k, c, jetzt=None):
    """Verbundene Plattformen, auf denen der Clip noch fehlt und (mit jetzt) die wieder an der Reihe sind."""
    out = []
    for p in PLATTFORMEN:
        if p in (k.get("buffer") or {}).get("channels", {}) and p not in c["post"]:
            f = c["fehler"].get(p)
            if jetzt is None or not f or (f["n"] < VERSUCHE and jetzt - _zeit(f["at"]) >= NOCHMAL):
                out.append(p)
    return out


def senden(jetzt=None, poste=None):
    """Postet fällige, freigegebene Clips. poste(kunde, clip, plattform) gibt die Post-ID zurück. Gibt eine Liste (Kunde, Clip) zurück, bei denen sich etwas getan hat."""
    jetzt = jetzt or store.now()
    poste = poste or buffer_post
    getan = []
    for k in laden()["kunden"]:
        if not (k.get("buffer") or {}).get("channels"):
            continue
        cid = aendere(lambda d: _dran(kunde(k["id"], d), jetzt, d))
        if not cid:
            continue
        for p in _fehlt(k, clip(cid), jetzt):
            c = clip(cid)
            try:
                ergebnis = {"post": {**c["post"], p: {"id": poste(k, c, p), "at": _iso(jetzt)}}, "fehler": {x: f for x, f in c["fehler"].items() if x != p}}
            except Exception as e:  # noqa: BLE001  eine Plattform darf die anderen nicht aufhalten
                n = VERSUCHE if isinstance(e, Unklar) else (c["fehler"].get(p) or {}).get("n", 0) + 1
                ergebnis = {"fehler": {**c["fehler"], p: {"text": str(e)[:200], "at": _iso(jetzt), "n": n, "unklar": isinstance(e, Unklar)}}}
            _clip_setzen(cid, **ergebnis)

        def abschluss(d):
            c = clip(cid, d)
            fehlt = _fehlt(k, c)
            if not fehlt:
                c.update(status="online", online_at=_iso(jetzt), entschieden_at=_iso(jetzt))
            elif all(c["fehler"].get(p, {}).get("n", 0) >= VERSUCHE for p in fehlt):
                c["status"] = "fehler"
            if c["post"]:
                kunde(k["id"], d)["letzter"] = _iso(jetzt)
            return c
        getan.append((k, aendere(abschluss)))
    return getan


# --- Buffer: jeder Kunde hat sein eigenes, kostenloses Konto -------------------------------------------------

def buffer_verbinden(kid, schluessel):
    """Prüft den Schlüssel und merkt sich die Kanäle des Kunden. Gibt {Plattform: Name} zurück."""
    import social
    schluessel = str(schluessel or "").strip()
    if len(schluessel) < 20 or re.search(r"[*•\s]", schluessel):
        raise ValueError("Das sieht nicht nach einem Buffer-Schlüssel aus. In Buffer auf „Kopieren“ klicken und hier einfügen.")
    try:
        orgs = (social._gql(schluessel, "query { account { organizations { id name } } }").get("account") or {}).get("organizations") or []
        kanaele = {}
        for o in orgs:
            for ch in social._gql(schluessel, "query($i: ChannelsInput!) { channels(input: $i) { id service name displayName } }",
                                  {"i": {"organizationId": o["id"]}}).get("channels") or []:
                if ch.get("service") in PLATTFORMEN:
                    kanaele.setdefault(ch["service"], ch)
    except social.ApiError as e:
        raise ValueError(str(e)) from None
    if not kanaele:
        raise ValueError("Der Schlüssel passt, aber in diesem Buffer-Konto ist noch kein YouTube, TikTok oder Instagram verbunden.")
    ids = {ch["id"] for ch in kanaele.values()}
    eigenes = social.buffer_load()
    if schluessel == eigenes.get("key") or ids & set((eigenes.get("channels") or {}).values()):
        raise ValueError("Das ist dein eigenes Buffer-Konto. Der Kunde braucht sein eigenes, sonst landen seine Videos auf deinen Kanälen.")
    namen = {p: kanaele[p].get("displayName") or kanaele[p].get("name") or p for p in PLATTFORMEN if p in kanaele}

    def fn(d):
        for x in d["kunden"]:
            if x["id"] != kid and ids & set((x.get("buffer") or {}).get("channels", {}).values()):
                raise ValueError(f"Diese Konten gehören schon zu „{x['name']}“.")
        kunde(kid, d)["buffer"] = {"key": schluessel, "channels": {p: ch["id"] for p, ch in kanaele.items()}, "names": namen}
    aendere(fn)
    return namen


def buffer_trennen(kid):
    aendere(lambda d: kunde(kid, d).__setitem__("buffer", {}))


_abgelegt = {}      # Dateiname (nach jeder Korrektur ein neuer) -> (Adresse, wann): Buffer holt sich das Video dort ab, für alle drei Plattformen reicht einmal


def _ablage(c):
    import social
    alt = _abgelegt.get(c["datei"])
    if not alt or time.time() - alt[1] > 12 * 3600:
        try:
            alt = _abgelegt[c["datei"]] = (social.host_video(pfad(c)), time.time())
        except social.ApiError as e:
            raise social.ApiError(str(e).replace(" Nächster Versuch in 3 Stunden.", "")) from None
    return alt[0]


def buffer_post(k, c, plattform):
    """Postet einen Clip auf einer Plattform über das Konto des Kunden."""
    import http.client
    import social
    adresse = _ablage(c)
    text = linkfrei.clean(c["text"] if plattform == "youtube" else "\n\n".join(x for x in (c["titel"], c["text"]) if x))
    try:
        return social.buffer_post(plattform, None, text, b=k["buffer"], host=lambda _: adresse, ai=False, titel=linkfrei.clean(c["titel"]))
    except (OSError, http.client.HTTPException) as e:
        raise Unklar(f"Keine klare Antwort von Buffer ({type(e).__name__}).") from None
    except social.ApiError as e:
        if "Keine Verbindung" in str(e) or re.match(r"5\d\d\b", str(e)):   # ab hier kann der Post schon angelegt sein
            raise Unklar("Keine klare Antwort von Buffer. Bitte dort nachsehen, ob der Post schon da ist.") from None
        raise


# --- Aufräumen und Übersicht ----------------------------------------------------------------------------

def aufraeumen(jetzt=None):
    """Macht Platz: Original eine Woche nach der letzten Entscheidung, fertige Clips nach 30 Tagen. Offenes bleibt immer."""
    jetzt = jetzt or store.now()
    d = laden()
    for v in d["videos"]:
        clips = [c for c in d["clips"] if c["video"] == v["id"]]
        if v["status"] == "fertig" and clips and all(c.get("entschieden_at") and c["status"] in ("online", "abgelehnt") for c in clips) \
                and jetzt - max(_zeit(c["entschieden_at"]) for c in clips) > dt.timedelta(days=ORIGINAL_TAGE):
            _weg(pfad(v))
            _weg(pfad(v, v["id"] + ".worte.json"))
            video_setzen(v["id"], status="archiv")
    for c in d["clips"]:
        alt = c["status"] in ("online", "abgelehnt") and c.get("entschieden_at") and jetzt - _zeit(c["entschieden_at"]) > dt.timedelta(days=CLIP_TAGE)
        weg = [f for f in ("datei", "roh", "plan") if c.get(f) and (alt or (c["status"] == "online" and f != "datei"))]   # was online ist, wird nicht mehr geändert
        for f in weg:
            _weg(pfad(c, c[f]))
        if weg:
            _clip_setzen(c["id"], **{f: "" for f in weg})


def offen():
    """Was Julius im Bereich Kunden noch tun muss, als Zahl für den Schalter in der Seitenleiste."""
    d = laden()
    zahl = lambda liste, s: sum(x["status"] == s for x in liste)  # noqa: E731
    return {"pruefen": zahl(d["clips"], "pruefen"), "fehler": zahl(d["clips"], "fehler") + zahl(d["videos"], "fehler")}


def uebersicht(jetzt=None, seite=""):
    """Alles für die Zentrale, ohne Zugänge. Nur der Upload-Link enthält den geheimen Teil, den braucht Julius zum Verschicken."""
    jetzt, d = jetzt or store.now(), laden()
    geplant, kd = {}, []
    for k in d["kunden"]:
        termine = plan(k, jetzt, d)
        geplant.update({cid: _iso(p) for cid, p in termine})
        clips = [c for c in d["clips"] if c["kunde"] == k["id"]]
        videos = [v for v in d["videos"] if v["kunde"] == k["id"]]
        namen = (k.get("buffer") or {}).get("names") or {}
        kd.append({**{f: k[f] for f in ("id", "name", "at", *VORGABE)}, "link": f"{seite}#{k['code']}" if seite else "",
                   "konten": {p: namen.get(p, "") for p in PLATTFORMEN},
                   "naechster": geplant.get(termine[0][0]) if termine else None,
                   "zahlen": {"eingang": sum(v["status"] in ("laedt", "wartet") for v in videos), "schnitt": sum(v["status"] == "schneidet" for v in videos)
                              + sum(c["status"] == "umbau" for c in clips), "videofehler": sum(v["status"] == "fehler" for v in videos),
                              **{s: sum(c["status"] == s for c in clips) for s in ("pruefen", "frei", "online", "fehler", "abgelehnt")}}})
    return {"kunden": kd, "videos": [{f: v.get(f) for f in ("id", "kunde", "name", "groesse", "weg", "notiz", "at", "status", "fehler", "schritt")} for v in d["videos"]],
            "clips": [{**{f: c.get(f) for f in ("id", "kunde", "video", "n", "titel", "haken", "text", "worte", "sekunden", "check", "status", "at", "online_at", "post", "fehler", "hinweis")},
                       "film": bool(c.get("datei")), "bild": bool(c.get("bild")), "geplant": geplant.get(c["id"])} for c in d["clips"]]}
