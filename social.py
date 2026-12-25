"""Die besten Shorts automatisch auf Instagram (Reels) und als Entwurf zu TikTok schicken.

Nur offizielle Schnittstellen, nur eigene Videos (die KI-Shorts der App):

Instagram (Meta, „Instagram API with Facebook Login“): Reels auf das eigene Creator- oder
Business-Konto, das mit einer Facebook-Seite verbunden ist. Eine Meta-App im Entwicklungsmodus
reicht, wenn nur Julius (als Admin oder Tester der App) sie benutzt. Einrichtung: App-ID,
App-Geheimnis und ein kurzer Nutzer-Token aus dem Graph-API-Explorer einfügen. Die App tauscht
ihn gegen einen Seiten-Token, der nicht abläuft. Das Video geht per „resumable upload“ direkt
vom Server zu Meta (rupload.facebook.com), braucht also keine öffentliche Adresse.

TikTok (Content Posting API, „Upload to inbox“, Berechtigung video.upload): Das Video landet als
Entwurf in der TikTok-App, Julius tippt dort auf Posten. Direktes Posten erlaubt TikTok nur
geprüften Firmen-Apps (ungeprüft geht nur privat), darum nur Entwurf. Anmeldung über die
Weiterleitungsseite docs/oauth.html (state beginnt mit "tt").

Was gesendet wurde, steht in state.json beim Upload unter "auto" (z. B. {"instagram": "…", "tiktok": "…"}).
Instagram setzt zusätzlich "shared.instagram" (der Haken in der Zentrale). TikTok nicht: der Haken
kommt erst, wenn Julius den Entwurf wirklich gepostet hat.

Einstellungen und Zugänge liegen in social.json.
"""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

import store

FILE = "social.json"
GRAPH = "https://graph.facebook.com/v21.0"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload/v21.0"
TT_AUTH = "https://www.tiktok.com/v2/auth/authorize/"
TT_API = "https://open.tiktokapis.com/v2"
TT_SCOPES = "user.info.basic,video.upload"
IG_SCOPES = "instagram_basic,instagram_content_publish,pages_show_list,pages_read_engagement,business_management"

PER_DAY = (0, 5)               # so viele Shorts je Plattform und Tag (0 = aus)
HOURS = (12, 22)               # nur in dieser Zeit senden (deutsche Zeit)
GAP_H = 3                      # Abstand zwischen zwei automatischen Posts derselben Plattform
WINDOW_H = 48                  # nur Shorts der letzten 2 Tage kommen in Frage
MIN_AGE_H = 3                  # erst ein paar Stunden YouTube-Aufrufe sammeln, dann die besten nehmen
DEFAULTS = {
    "instagram": {"on": False, "per_day": 2, "app_id": "", "app_secret": "", "token": "", "ig_id": "",
                  "username": "", "page": "", "error": None, "last": None},
    "tiktok": {"on": False, "per_day": 2, "client_key": "", "client_secret": "", "access": "", "refresh": "",
               "expires": 0, "open_id": "", "username": "", "error": None, "last": None},
}


# --- Speichern ----------------------------------------------------------------

def load():
    d = store.read(FILE, {}) or {}
    out = {k: {**v, **(d.get(k) or {})} for k, v in DEFAULTS.items()}
    out["profil_done"] = [k for k in (d.get("profil_done") or []) if isinstance(k, str)]  # Checkliste „Profil fertig?“
    return out


def save(d):
    store.write(FILE, d)


def summary():
    """Für die Zentrale: ohne Geheimnisse."""
    d = load()
    ig, tt = d["instagram"], d["tiktok"]
    b = buffer_load()
    return {
        "instagram": {"on": ig["on"], "per_day": ig["per_day"],
                      "connected": bool(ig["token"] and ig["ig_id"]) or via_buffer("instagram", b), "buffer": via_buffer("instagram", b),
                      "username": b["names"].get("instagram") if via_buffer("instagram", b) else ig["username"],
                      "page": ig["page"], "app_id": ig["app_id"],
                      "has_secret": bool(ig["app_secret"]), "error": ig["error"], "last": ig["last"]},
        "tiktok": {"on": tt["on"], "per_day": tt["per_day"], "connected": bool(tt["refresh"]) or via_buffer("tiktok", b),
                   "buffer": via_buffer("tiktok", b),
                   "username": b["names"].get("tiktok") if via_buffer("tiktok", b) else tt["username"],
                   "client_key": tt["client_key"], "has_secret": bool(tt["client_secret"]),
                   "error": tt["error"], "last": tt["last"]},
        "buffer": {"connected": bool(b.get("key")), "found": sorted((b.get("channels") or {}).keys())},
    }


def set_settings(platform, on=None, per_day=None, **keys):
    if platform not in DEFAULTS:
        raise ValueError("Unbekannte Plattform.")
    d = load()
    p = d[platform]
    if on is not None:
        p["on"] = bool(on)
    if per_day is not None:
        n = int(per_day)
        if not PER_DAY[0] <= n <= PER_DAY[1]:
            raise ValueError(f"Bitte {PER_DAY[0]} bis {PER_DAY[1]} pro Tag.")
        p["per_day"] = n
    for k, v in keys.items():
        if k in ("app_id", "app_secret", "client_key", "client_secret") and isinstance(v, str) and v.strip():
            v = v.strip()
            if any(c in v for c in "*• "):
                raise ValueError("Bitte den echten Schlüssel einfügen, nicht die verdeckte Anzeige.")
            p[k] = v
    save(d)
    return summary()[platform]


# --- HTTP ---------------------------------------------------------------------

class ApiError(Exception):
    pass


def _req(method, url, data=None, headers=None, body=None, timeout=60):
    headers = dict(headers or {})
    if data is not None:
        if headers.get("Content-Type", "").startswith("application/json"):
            body = json.dumps(data).encode()
        else:
            body = urllib.parse.urlencode(data).encode()
            headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            j = json.loads(raw or b"{}")
        except ValueError:
            j = {}
        err = j.get("error") or {}
        msg = (err.get("message") if isinstance(err, dict) else None) or j.get("error_description") or raw[:200].decode(errors="ignore")
        raise ApiError(friendly(f"{e.code}: {msg}")) from None
    except urllib.error.URLError as e:
        raise ApiError(f"Keine Verbindung ins Internet ({e.reason}). Läuft der Server und hat er Internet?") from None
    return json.loads(raw or b"{}") if raw else {}


# Meta und TikTok antworten auf Englisch mit Fachbegriffen. Hier die häufigsten Fehler in einfachem Deutsch.
FRIENDLY = [
    (("error validating client secret", "invalid client_id", "invalid client secret", "client_secret"),
     "App-ID oder App-Geheimnis passen nicht zusammen. Beide nochmal aus App-Einstellungen → Allgemeines kopieren."),
    (("session has expired", "error validating access token", "invalid oauth", "malformed access token",
      "cannot parse access token", "access token has expired"),
     "Der Token ist abgelaufen oder falsch kopiert. Im Graph-API-Explorer neu auf „Generate Access Token“ klicken "
     "und sofort hier einfügen (er gilt nur ca. 1 Stunde)."),
    (("(#10)", "(#200)", "permission", "not authorized", "scope_not_authorized", "missing permission"),
     "Es fehlt eine Erlaubnis. Beim Erzeugen des Tokens alle angezeigten Berechtigungen anhaken und im "
     "Facebook-Fenster bei Seite und Instagram-Konto überall „Alle auswählen“ bzw. Häkchen setzen."),
    (("application request limit", "rate limit", "rate_limit_exceeded", "too many"),
     "Zu viele Anfragen in kurzer Zeit. In einer Stunde klappt es wieder."),
    (("spam_risk_too_many_pending_share",),
     "In deiner TikTok-App liegen zu viele offene Entwürfe. Erst ein paar posten oder löschen, dann geht es weiter."),
    (("unaudited_client", "app_not_approved", "not approved"),
     "TikTok hat die App noch nicht freigegeben. Bis dahin klappt es nur mit deinem Konto unter Sandbox → Target users."),
    (("access_token_invalid", "invalid_grant", "refresh_token"),
     "Die TikTok-Anmeldung ist abgelaufen. Unten auf „Mit TikTok verbinden“ klicken."),
    (("redirect_uri",),
     "Die Weiterleitungs-Adresse in der TikTok-App stimmt nicht. Genau die Adresse aus Schritt 2 eintragen."),
]


def friendly(msg):
    m = (msg or "").lower()
    for keys, text in FRIENDLY:
        if any(k in m for k in keys):
            return f"{text} (Meldung: {msg[:120]})"
    return msg


# --- Instagram ----------------------------------------------------------------

def ig_connect(app_id, app_secret, short_token):
    """Kurzen Nutzer-Token gegen einen Seiten-Token tauschen, der nicht abläuft, und das Instagram-Konto finden."""
    d = load()
    ig = d["instagram"]
    ig["app_id"] = (app_id or ig["app_id"]).strip()
    ig["app_secret"] = (app_secret or ig["app_secret"]).strip()
    if not (ig["app_id"] and ig["app_secret"] and short_token.strip()):
        raise ValueError("Bitte App-ID, App-Geheimnis und Token einfügen.")
    if any(c in short_token for c in "*•") or len(short_token.strip()) < 40:
        raise ValueError("Das sieht nicht nach einem Token aus. Er beginnt mit EAA und ist sehr lang. "
                         "Im Graph-API-Explorer auf das Kopier-Symbol neben dem Token klicken.")
    long = _req("GET", GRAPH + "/oauth/access_token?" + urllib.parse.urlencode({
        "grant_type": "fb_exchange_token", "client_id": ig["app_id"], "client_secret": ig["app_secret"],
        "fb_exchange_token": short_token.strip()}))["access_token"]
    pages = _req("GET", GRAPH + "/me/accounts?" + urllib.parse.urlencode({
        "fields": "name,access_token,instagram_business_account{id,username}", "access_token": long})).get("data", [])
    page = next((p for p in pages if p.get("instagram_business_account")), None)
    if not page:
        raise ValueError("Keine Facebook-Seite mit verbundenem Instagram-Creator-Konto gefunden. "
                         "Instagram muss ein Creator- oder Business-Konto sein und mit der Seite verknüpft.")
    acc = page["instagram_business_account"]
    ig.update(token=page["access_token"], ig_id=acc["id"], username=acc.get("username", ""),
              page=page.get("name", ""), error=None)
    save(d)
    return summary()["instagram"]


def test(platform):
    """Knopf „Verbindung testen“: fragt nur das Konto ab, postet nichts."""
    d = load()
    if via_buffer(platform):
        b = buffer_load()
        chans = _gql(b["key"], "query($i: ChannelsInput!) { channels(input: $i) { id service } }",
                     {"i": {"organizationId": b["org"]}}).get("channels") or []
        if not any(c.get("id") == b["channels"][platform] for c in chans):
            raise ValueError("Der Kanal ist in Buffer nicht mehr da. In Buffer neu verbinden und hier nochmal „Verbinden“.")
        d[platform]["error"] = None
        save(d)
        return f"Verbindung ok über Buffer ({b['names'].get(platform) or platform}). Bereit."
    if platform == "instagram":
        ig = d["instagram"]
        if not (ig["token"] and ig["ig_id"]):
            raise ValueError("Instagram ist noch nicht verbunden. Erst die Schritte unten machen.")
        j = _req("GET", f"{GRAPH}/{ig['ig_id']}?" + urllib.parse.urlencode({"fields": "username", "access_token": ig["token"]}))
        ig.update(username=j.get("username", ig["username"]), error=None)
        save(d)
        return f"Verbindung ok: @{ig['username']}. Instagram ist bereit."
    if platform == "tiktok":
        if not d["tiktok"]["refresh"]:
            raise ValueError("TikTok ist noch nicht verbunden. Erst die Schritte unten machen.")
        u = _req("GET", TT_API + "/user/info/?fields=display_name", headers={"Authorization": "Bearer " + tt_access()})
        name = ((u.get("data") or {}).get("user") or {}).get("display_name", "")
        d = load()
        d["tiktok"].update(username=name or d["tiktok"]["username"], error=None)
        save(d)
        return f"Verbindung ok{': ' + name if name else ''}. TikTok ist bereit."
    raise ValueError("Unbekannte Plattform.")


def package_items(posted, now, n=6):
    """Die besten Shorts der letzten 2 Tage, die noch als Datei bereitliegen (für das Paket ohne Entwickler-App)."""
    out = []
    for u in posted:
        if u.get("kind") == "clip" or u.get("lang") or not u.get("video_id") or u.get("laenge") == "lang":
            continue
        t = _parse(u.get("posted_at"))
        if not t or now - t > dt.timedelta(hours=WINDOW_H + 12) or not os.path.exists(store.share_path(u["video_id"])):
            continue
        out.append(u)
    out.sort(key=lambda u: (u.get("views") or 0, u.get("posted_at") or ""), reverse=True)
    return out[:n]


def build_package(dest, posted=None, now=None, n=6):
    """ZIP mit den besten Shorts und einer Textdatei (Text zum Einfügen + Uhrzeit-Vorschlag). Gibt die Anzahl zurück."""
    now = now or store.now()
    items = package_items(posted if posted is not None else store.posted_items(), now, n)
    if not items:
        raise ValueError("Gerade liegen keine fertigen Shorts bereit. Nach dem nächsten YouTube-Upload klappt es.")
    lines = ["Deine besten Videos für TikTok und Instagram.",
             "So geht's: Video hochladen, den Text darunter reinkopieren, posten.",
             "Tipp: 1 bis 2 Videos am Tag reichen.", ""]
    slots = [(1, 12), (1, 18), (2, 12), (2, 18), (3, 12), (3, 18)]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_STORED) as z:
        for i, u in enumerate(items, 1):
            slug = "".join(c if c.isalnum() else "-" for c in (u.get("title") or "short").lower())[:40].strip("-")
            name = f"{i:02d}-{slug or 'short'}.mp4"
            z.write(store.share_path(u["video_id"]), name)
            day, hour = slots[(i - 1) % len(slots)]
            when = (now + dt.timedelta(days=day)).strftime("%d.%m.")
            lines += [f"{i:02d}. {name}", f"    Am besten am {when} um {hour} Uhr", "    Text:",
                      *["    " + x for x in (u.get("share") or u.get("title", "")).splitlines()], ""]
        z.writestr("texte.txt", "\r\n".join(lines))
    return len(items)


def ig_post(video, caption, ig, wait=lambda s: time.sleep(s)):
    """Reel hochladen und veröffentlichen. Gibt die Instagram-Medien-ID zurück."""
    tok, uid = ig["token"], ig["ig_id"]
    c = _req("POST", f"{GRAPH}/{uid}/media", {"media_type": "REELS", "upload_type": "resumable",
                                               "caption": caption[:2200], "share_to_feed": "true",
                                               "access_token": tok})
    cid = c["id"]
    size = os.path.getsize(video)
    with open(video, "rb") as f:
        body = f.read()
    _req("POST", c.get("uri") or f"{RUPLOAD}/{cid}", body=body, timeout=600,
         headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size), "Content-Type": "application/octet-stream"})
    for _ in range(60):  # Meta verarbeitet das Video, meist unter 1 Minute
        st = _req("GET", f"{GRAPH}/{cid}?" + urllib.parse.urlencode({"fields": "status_code,status", "access_token": tok}))
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise ApiError("Instagram konnte das Video nicht verarbeiten: " + str(st.get("status", code)))
        wait(10)
    else:
        raise ApiError("Instagram braucht zu lange für das Video.")
    return _req("POST", f"{GRAPH}/{uid}/media_publish", {"creation_id": cid, "access_token": tok})["id"]



# --- Buffer (der einfache Weg zur Automatik) -----------------------------------
# Buffer (buffer.com) ist ein kostenloser Planer. Julius verbindet dort Instagram und TikTok mit seinem
# normalen Login und fügt in der Zentrale nur den API-Schlüssel ein. Keine Meta- oder TikTok-Entwickler-App.
# Buffer holt Videos nur über eine öffentliche Adresse; der Server steht im Heimnetz, darum liegt das Video
# kurz (24 h) bei Litterbox (litterbox.catbox.moe, kostenlos, löscht von selbst). Es sind nur eigene KI-Shorts,
# die ohnehin öffentlich auf YouTube stehen.

BUFFER_FILE = "buffer.json"
BUFFER_API = "https://api.buffer.com"
LITTERBOX = "https://litterbox.catbox.moe/resources/internals/api.php"


def buffer_load():
    return {"key": "", "org": "", "channels": {}, "names": {}, **(store.read(BUFFER_FILE, {}) or {})}


def buffer_save(b):
    store.write(BUFFER_FILE, b)
    try:
        os.chmod(store.path(BUFFER_FILE), 0o600)
    except OSError:
        pass


def _gql(key, query, variables=None):
    j = _req("POST", BUFFER_API, {"query": query, "variables": variables or {}},
             headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    if j.get("errors"):
        msg = "; ".join(str(e.get("message", e)) for e in j["errors"])[:200]
        if "auth" in msg.lower() or "unauthor" in msg.lower() or "token" in msg.lower():
            raise ApiError("Buffer kennt diesen Schlüssel nicht. Bitte in Buffer neu erzeugen und komplett einfügen.")
        raise ApiError("Buffer: " + msg)
    return j.get("data") or {}


def buffer_connect(key):
    """Schlüssel prüfen, Instagram- und TikTok-Kanal in Buffer finden, beide Plattformen einschalten."""
    key = (key or "").strip()
    if len(key) < 20 or any(c in key for c in "*• "):
        raise ValueError("Das sieht nicht nach einem Buffer-Schlüssel aus. In Buffer auf „Kopieren“ klicken und hier einfügen.")
    orgs = (_gql(key, "query { account { organizations { id name } } }").get("account") or {}).get("organizations") or []
    if not orgs:
        raise ValueError("In diesem Buffer-Konto gibt es noch nichts. Erst bei Buffer anmelden und Kanäle verbinden.")
    chans, org = [], ""
    for o in orgs:
        chans = _gql(key, "query($i: ChannelsInput!) { channels(input: $i) { id service name displayName } }",
                     {"i": {"organizationId": o["id"]}}).get("channels") or []
        org = o["id"]
        if any(c.get("service") in ("instagram", "tiktok") for c in chans):
            break
    alt = buffer_load()["channels"]   # beim neuen Verbinden bleibt das bisherige Haupt-Konto, sonst gilt das erste
    found = {}
    for c in chans:
        if c.get("service") in ("instagram", "tiktok") and (c["service"] not in found or c["id"] == alt.get(c["service"])):
            found[c["service"]] = c
    if not found:
        raise ValueError("Schlüssel passt, aber in Buffer ist noch kein Instagram oder TikTok verbunden. "
                         "In Buffer auf „Kanal verbinden“ klicken, dann hier nochmal.")
    b = {"key": key, "org": org, "channels": {k: v["id"] for k, v in found.items()},
         "names": {k: v.get("displayName") or v.get("name") or "" for k, v in found.items()}}
    buffer_save(b)
    import tiktok_konten   # hier statt oben: tiktok_konten braucht selbst social
    tiktok_konten.merken([c for c in chans if c.get("service") == "tiktok"], b["channels"].get("tiktok"))
    d = load()
    for plat in found:
        d[plat]["on"] = True
        d[plat]["error"] = None
    save(d)
    return {"found": sorted(found), "names": b["names"]}


def buffer_reload():
    """Knopf „Konten neu laden“: neue Kanäle aus Buffer holen, ohne den Schlüssel nochmal einzugeben."""
    key = buffer_load()["key"]
    if not key:
        raise ValueError("Bitte zuerst Buffer verbinden.")
    an = {p: load()[p]["on"] for p in DEFAULTS}
    r = buffer_connect(key)
    for p in r["found"]:
        set_settings(p, on=an[p])   # was Julius ausgeschaltet hat, bleibt aus
    return r


def buffer_disconnect():
    buffer_save({})


def host_video(video):
    """Video für 24 Stunden öffentlich ablegen (Litterbox) und die Adresse zurückgeben."""
    bound = "----zentrale" + str(int(time.time() * 1000))
    with open(video, "rb") as f:
        data = f.read()
    parts = []
    for k, v in (("reqtype", "fileupload"), ("time", "24h")):
        parts.append(f"--{bound}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{bound}\r\nContent-Disposition: form-data; name=\"fileToUpload\"; filename=\"short.mp4\"\r\n"
                 "Content-Type: video/mp4\r\n\r\n".encode() + data + b"\r\n")
    parts.append(f"--{bound}--\r\n".encode())
    req = urllib.request.Request(LITTERBOX, data=b"".join(parts), method="POST",
                                 headers={"Content-Type": "multipart/form-data; boundary=" + bound, "User-Agent": "Shorts-Zentrale"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            url = r.read().decode(errors="ignore").strip()
    except (urllib.error.URLError, OSError) as e:
        raise ApiError(f"Video konnte nicht kurz abgelegt werden ({e}). Nächster Versuch in 3 Stunden.") from None
    if not url.startswith("https://"):
        raise ApiError("Video konnte nicht kurz abgelegt werden: " + url[:120])
    return url


def buffer_post(platform, video, caption, b=None, host=host_video, ai=True, titel=""):
    """Über Buffer sofort posten (Instagram als Reel, TikTok als echter Post, YouTube als Short mit Titel, nur für Kunden). Gibt die Buffer-Post-ID zurück.
    ai: Kennzeichnung „mit KI erstellt“ bei TikTok (Shorts ja, Clips aus echten Videos nein)."""
    b = b or buffer_load()
    url = host(video)
    meta = {"instagram": {"instagram": {"type": "reel", "shouldShareToFeed": True}},
            "youtube": {"youtube": {"title": titel[:100], "categoryId": "22", "type": "short", "privacy": "public", "madeForKids": False}},
            }.get(platform) or {"tiktok": {"isAiGenerated": bool(ai)}}
    inp = {"text": caption[:2200], "channelId": b["channels"][platform], "schedulingType": "automatic", "mode": "shareNow",
           "needsApproval": False, "assets": [{"video": {"url": url}}], "metadata": meta}
    r = _gql(b["key"], "mutation($i: CreatePostInput!) { createPost(input: $i) { "
                       "... on PostActionSuccess { post { id } } ... on MutationError { message } } }", {"i": inp})
    res = r.get("createPost") or {}
    if res.get("message") or not (res.get("post") or {}).get("id"):
        raise ApiError("Buffer: " + str(res.get("message") or "kein Post angelegt"))
    return res["post"]["id"]


def via_buffer(platform, b=None):
    b = b or buffer_load()
    return bool(b.get("key") and (b.get("channels") or {}).get(platform))


# --- TikTok -------------------------------------------------------------------

def tt_auth_url(redirect_uri, state):
    tt = load()["tiktok"]
    if not (tt["client_key"] and tt["client_secret"]):
        raise ValueError("Bitte zuerst Client Key und Client Secret der TikTok-App speichern.")
    return TT_AUTH + "?" + urllib.parse.urlencode({"client_key": tt["client_key"], "scope": TT_SCOPES,
                                                   "response_type": "code", "redirect_uri": redirect_uri, "state": state})


def _tt_save_token(d, j):
    tt = d["tiktok"]
    tt.update(access=j["access_token"], refresh=j.get("refresh_token") or tt["refresh"],
              expires=time.time() + int(j.get("expires_in", 86400)) - 300, open_id=j.get("open_id", tt["open_id"]), error=None)


def tt_exchange(code, redirect_uri):
    d = load()
    tt = d["tiktok"]
    j = _req("POST", TT_API + "/oauth/token/", {"client_key": tt["client_key"], "client_secret": tt["client_secret"],
                                                "code": code, "grant_type": "authorization_code", "redirect_uri": redirect_uri})
    if "access_token" not in j:
        raise ApiError(j.get("error_description") or "TikTok hat keinen Zugang geschickt.")
    _tt_save_token(d, j)
    try:
        u = _req("GET", TT_API + "/user/info/?fields=display_name", headers={"Authorization": "Bearer " + tt["access"]})
        tt["username"] = ((u.get("data") or {}).get("user") or {}).get("display_name", "")
    except ApiError:
        pass
    save(d)
    return summary()["tiktok"]


def tt_access():
    d = load()
    tt = d["tiktok"]
    if tt["access"] and time.time() < tt["expires"]:
        return tt["access"]
    j = _req("POST", TT_API + "/oauth/token/", {"client_key": tt["client_key"], "client_secret": tt["client_secret"],
                                                "grant_type": "refresh_token", "refresh_token": tt["refresh"]})
    if "access_token" not in j:
        raise ApiError("TikTok-Anmeldung abgelaufen. Bitte in der Zentrale neu verbinden.")
    _tt_save_token(d, j)
    save(d)
    return d["tiktok"]["access"]


def tt_draft(video, access):
    """Video als Entwurf in die TikTok-App schicken (Julius postet es dort selbst). Gibt die publish_id zurück."""
    size = os.path.getsize(video)
    init = _req("POST", TT_API + "/post/publish/inbox/video/init/",
                {"source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}},
                headers={"Authorization": "Bearer " + access, "Content-Type": "application/json; charset=UTF-8"})
    data = init.get("data") or {}
    if not data.get("upload_url"):
        raise ApiError(((init.get("error") or {}).get("message")) or "TikTok hat keine Upload-Adresse geschickt.")
    with open(video, "rb") as f:
        body = f.read()
    _req("PUT", data["upload_url"], body=body, timeout=600,
         headers={"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}", "Content-Length": str(size)})
    return data.get("publish_id", "")


# --- Auswahl: welcher Short ist dran? ------------------------------------------

def _parse(ts):
    try:
        t = dt.datetime.fromisoformat(ts)
        return t if t.tzinfo else t.replace(tzinfo=store.TZ)
    except (TypeError, ValueError):
        return None


def sent_today(posted, platform, now):
    return sum(1 for u in posted if (_parse((u.get("auto") or {}).get(platform + "_at")) or now - dt.timedelta(days=9)).date() == now.date())


def pick(posted, platform, now, exists=os.path.exists):
    """Der beste Short der letzten 2 Tage (nach Aufrufen), der auf dieser Plattform noch fehlt."""
    best = None
    for u in posted:
        if u.get("kind") == "clip" or u.get("lang") or not u.get("video_id") or u.get("laenge") == "lang":
            continue
        t = _parse(u.get("posted_at"))
        if not t or not (dt.timedelta(hours=MIN_AGE_H) <= now - t <= dt.timedelta(hours=WINDOW_H)):
            continue
        if (u.get("shared") or {}).get(platform) or (u.get("auto") or {}).get(platform):
            continue
        if not exists(store.share_path(u["video_id"])):
            continue
        key = (u.get("views") or 0, u.get("posted_at") or "")
        if best is None or key > best[0]:
            best = (key, u)
    return best[1] if best else None


def due(platform, d, posted, now):
    """Ist jetzt ein automatischer Post für diese Plattform dran? Dann den Short, sonst None."""
    p = d[platform]
    ready = via_buffer(platform) or (p["token"] and p["ig_id"] if platform == "instagram" else p["refresh"])
    if not (p["on"] and ready and p["per_day"] > 0):
        return None
    if platform == "tiktok" and via_buffer("tiktok"):
        import tiktok_konten
        if tiktok_konten.uebernimmt(buffer_load()["channels"]["tiktok"]):
            return None   # dieses Konto bekommt Clips oder Kugel-Videos (tiktok_konten.py)
    if not HOURS[0] <= now.hour < HOURS[1]:
        return None
    last = _parse((p.get("last") or {}).get("at") if isinstance(p.get("last"), dict) else None)
    if last and now - last < dt.timedelta(hours=GAP_H):
        return None
    if sent_today(posted, platform, now) >= p["per_day"]:
        return None
    return pick(posted, platform, now)


def mark(video_id, platform, ref, shared):
    """Merkt sich den automatischen Post beim Upload in state.json."""
    with store.LOCK:
        st = store.state()
        u = next((x for x in st["uploads"] if x.get("video_id") == video_id), None)
        if not u:
            return
        at = store.now().isoformat(timespec="seconds")
        u["auto"] = {**(u.get("auto") or {}), platform: ref, platform + "_at": at}
        if shared:
            u["shared"] = {**(u.get("shared") or {}), platform: at}
        store.write("state.json", st)


def send(platform, u, now=None):
    """Einen Short an Instagram (Reel) oder TikTok (Entwurf) schicken und das Ergebnis merken. Gibt True bei Erfolg."""
    now = now or store.now()
    d = load()
    video = store.share_path(u["video_id"])
    caption = u.get("share") or u.get("title", "")
    name = "Instagram" if platform == "instagram" else "TikTok"
    try:
        if via_buffer(platform):
            ref = buffer_post(platform, video, caption)
            mark(u["video_id"], platform, ref, shared=True)
            store.log("ok", f"{name}: „{u.get('title', '')}“ über Buffer gepostet.")
        elif platform == "instagram":
            ref = ig_post(video, caption, d["instagram"])
            mark(u["video_id"], "instagram", ref, shared=True)
            store.log("ok", f"Instagram: „{u.get('title', '')}“ als Reel gepostet.")
        else:
            ref = tt_draft(video, tt_access())
            mark(u["video_id"], "tiktok", ref or "entwurf", shared=False)
            store.log("ok", f"TikTok: „{u.get('title', '')}“ liegt als Entwurf in deiner TikTok-App. "
                            "Dort öffnen, Text einfügen und posten.")
        ok, err = True, None
    except Exception as e:  # nicht abstürzen, nächster Versuch nach GAP_H
        ok, err = False, str(e)[:300]
        store.log("error", f"{name}: Senden fehlgeschlagen: {e}")
    d = load()
    d[platform]["last"] = {"at": now.isoformat(timespec="seconds"), "title": u.get("title", ""), "failed": not ok}
    d[platform]["error"] = err
    save(d)
    return ok


def post_now(platform):
    """Knopf „Jetzt einen senden“: der beste passende Short sofort, ohne Uhrzeit und Abstand."""
    u = pick(store.posted_items(), platform, store.now())
    return send(platform, u) if u else False


def run_once(posted=None, now=None):
    """Einmal nachsehen und höchstens je Plattform einen Short senden. Läuft alle 5 Minuten (server.scheduler)."""
    now = now or store.now()
    posted = posted if posted is not None else store.posted_items()
    for platform in ("instagram", "tiktok"):
        u = due(platform, load(), posted, now)
        if u:
            send(platform, u, now)


# --- Übersicht für den Reiter „Insta & TikTok“ ---------------------------------
# Zahlen holt die Zentrale, so weit die Schnittstellen es erlauben:
# - über Buffer: je Post Aufrufe, Likes, Kommentare … (Buffer aktualisiert einmal am Tag, also bis ca. 24 h alt).
#   Follower gibt die Buffer-Schnittstelle nicht heraus.
# - Instagram direkt (eigene Meta-App): Follower, Beiträge, Likes, Kommentare, Aufrufe je Reel.
# - TikTok direkt (Entwurf-Weg): keine Zahlen, die Berechtigung dafür (video.list, user.info.stats) fehlt.
# Gespeichert in social_stats.json, neu geholt alle 30 Minuten (server.scheduler) oder per Knopf.

STATS_FILE = "social_stats.json"
STATS_EVERY = 6 * 60 * 60   # 6 h: sonst zu viele Abfragen bei Meta und TikTok (429, 20.12.2026)
METRIC_KEYS = ("views", "likes", "comments", "shares", "saves", "reach", "impressions", "follows")
POST_FIELDS = ("id channelId channelService status text sentAt dueAt createdAt externalLink "
               "error { message } metrics { type value } metricsUpdatedAt")


def _metrics(lst):
    out = {}
    for m in lst or []:
        t, v = m.get("type"), m.get("value")
        if t == "favorites":
            t = "likes"
        if t in METRIC_KEYS and isinstance(v, (int, float)):
            out[t] = out.get(t, 0) + int(v)
    return out


def _buffer_stats(b):
    import tiktok_konten
    haupt = {c for c in (b.get("channels") or {}).values()}
    chans = sorted(haupt | set(tiktok_konten.load()["konten"]))
    q = ("query($i: PostsInput!) { posts(first: 60, input: $i) { edges { node { " + POST_FIELDS + " } } } }")
    j = _gql(b["key"], q, {"i": {"organizationId": b["org"], "filter": {"channelIds": chans,
                                                                         "status": ["sent", "error", "scheduled", "sending"]}}})
    posts, konten = [], {}
    for e in ((j.get("posts") or {}).get("edges") or []):
        n = e.get("node") or {}
        plat = n.get("channelService")
        if plat not in ("instagram", "tiktok"):
            continue
        if plat == "tiktok" and n.get("status") == "sent" and n.get("channelId"):   # Summe je TikTok-Konto für die Karte „TikTok-Konten“
            z = konten.setdefault(n["channelId"], {"posts": 0, "views": 0})
            z["posts"] += 1
            z["views"] += _metrics(n.get("metrics")).get("views", 0)
        if n.get("channelId") and n["channelId"] not in haupt:
            continue
        posts.append({"id": n.get("id"), "platform": plat, "status": n.get("status"), "text": (n.get("text") or "")[:300],
                      "at": n.get("sentAt") or n.get("dueAt") or n.get("createdAt"), "due": n.get("dueAt"),
                      "link": n.get("externalLink"), "error": (n.get("error") or {}).get("message"),
                      "metrics": _metrics(n.get("metrics")), "metrics_at": n.get("metricsUpdatedAt")})
    info = {}
    try:
        cs = _gql(b["key"], "query($i: ChannelsInput!) { channels(input: $i) { id service avatar isDisconnected externalLink } }",
                  {"i": {"organizationId": b["org"]}}).get("channels") or []
        info = {c["service"]: {"avatar": c.get("avatar"), "disconnected": bool(c.get("isDisconnected")), "link": c.get("externalLink")}
                for c in cs if c.get("service") in ("instagram", "tiktok") and c.get("id") in haupt}
    except (ApiError, KeyError, TypeError):
        pass
    return posts, info, konten


def _ig_stats(ig):
    tok, uid = ig["token"], ig["ig_id"]
    acc = _req("GET", f"{GRAPH}/{uid}?" + urllib.parse.urlencode({"fields": "username,followers_count,media_count", "access_token": tok}))
    media = _req("GET", f"{GRAPH}/{uid}/media?" + urllib.parse.urlencode({
        "fields": "id,caption,timestamp,permalink,like_count,comments_count,media_product_type", "limit": 25,
        "access_token": tok})).get("data") or []
    posts = []
    for i, m in enumerate(media):
        met = {"likes": int(m.get("like_count") or 0), "comments": int(m.get("comments_count") or 0)}
        if i < 12 and m.get("media_product_type") == "REELS":  # Aufrufe je Reel (eine Anfrage pro Reel, darum nur die neuesten)
            try:
                ins = _req("GET", f"{GRAPH}/{m['id']}/insights?" + urllib.parse.urlencode({"metric": "views", "access_token": tok}))
                for x in ins.get("data") or []:
                    if x.get("name") == "views" and x.get("values"):
                        met["views"] = int(x["values"][0].get("value") or 0)
            except ApiError:
                pass
        posts.append({"id": m.get("id"), "platform": "instagram", "status": "sent", "text": (m.get("caption") or "")[:300],
                      "at": m.get("timestamp"), "link": m.get("permalink"), "metrics": met})
    return {"followers": acc.get("followers_count"), "media_count": acc.get("media_count"),
            "username": acc.get("username")}, posts


def refresh_stats(force=False):
    """Zahlen bei Buffer bzw. Instagram holen und in social_stats.json merken. Fehler landen dort als Text."""
    old = store.read(STATS_FILE, {}) or {}
    if not force and time.time() - (old.get("ts") or 0) < STATS_EVERY:
        return old
    d, b = load(), buffer_load()
    out = {"ts": time.time(), "at": store.now().isoformat(timespec="seconds"), "posts": [], "accounts": {}, "errors": {}}
    if b.get("key"):
        try:
            posts, info, out["konten"] = _buffer_stats(b)
            out["posts"] += posts
            for k, v in info.items():
                out["accounts"].setdefault(k, {}).update(v)
        except (ApiError, ValueError, KeyError, TypeError, OSError) as e:
            out["errors"]["buffer"] = str(e)[:200]
    ig = d["instagram"]
    if ig["token"] and ig["ig_id"]:
        try:
            acc, posts = _ig_stats(ig)
            out["accounts"].setdefault("instagram", {}).update(acc)
            if not via_buffer("instagram", b):  # sonst liefert Buffer die Posts, Instagram direkt nur die Follower
                out["posts"] += posts
        except (ApiError, ValueError, KeyError, TypeError, OSError) as e:
            out["errors"]["instagram"] = str(e)[:200]
    store.write(STATS_FILE, out)
    return out


def _next_time(platform, d, posted, now):
    """Ungefähr wann der nächste automatische Post kommt (der Planer schaut alle 5 Minuten)."""
    p = d[platform]
    t = now
    last = _parse((p.get("last") or {}).get("at") if isinstance(p.get("last"), dict) else None)
    if last and t < last + dt.timedelta(hours=GAP_H):
        t = last + dt.timedelta(hours=GAP_H)
    if sent_today(posted, platform, now) >= p["per_day"] and t.date() == now.date():
        t = (now + dt.timedelta(days=1)).replace(hour=HOURS[0], minute=0, second=0, microsecond=0)
    if t.hour < HOURS[0]:
        t = t.replace(hour=HOURS[0], minute=0, second=0, microsecond=0)
    elif t.hour >= HOURS[1]:
        t = (t + dt.timedelta(days=1)).replace(hour=HOURS[0], minute=0, second=0, microsecond=0)
    return t


PROFILE = {
    "name": "60 Sekunden Wissen",
    "usernames": ["60sekundenwissen", "60sek.wissen", "60sekundenwissen.de"],
    "bio": {
        "instagram": "Was passiert, wenn …? 🤔\nKurze Cartoons über Fragen, die du dir schon immer gestellt hast.\nTäglich neu · Ganze Videos auf YouTube 👇",
        "tiktok": "Was passiert, wenn …? 🤔 Täglich neue Cartoons",
    },
    "bio_max": {"instagram": 150, "tiktok": 80},
    "link": "https://www.youtube.com/@60SekundenWissen-s4i",
    "pictures": [{"file": "static/profil/profilbild-gelb.png", "name": "Gelb (empfohlen)", "tip": "Fällt im Feed am meisten auf, gleiche Figur wie in den Videos."},
                 {"file": "static/profil/profilbild-ring.png", "name": "Roter Ring", "tip": "Wie das YouTube-Logo."}],
    "hashtags": [
        {"name": "Erklärvideo", "tags": "#wissen #wasPassiertWenn #lernenmitspass #fakten #körper #shorts"},
        {"name": "Warum …?", "tags": "#warum #wissen #alltag #fakten #lernen #fyp"},
        {"name": "Mystery", "tags": "#mystery #rätsel #ungelöst #geheimnis #wissen #fyp"},
        {"name": "Horror", "tags": "#horror #gruselig #gruselgeschichte #creepy #animation #fyp"},
        {"name": "Erzählte Geschichte", "tags": "#storytime #geschichte #animation #cartoon #fyp"},
    ],
    "checklist": [
        ["konto", "Profi-Konto an (Instagram: Creator-Konto)", "Einstellungen → Kontoart und Tools → Zu professionellem Konto wechseln → Creator. Nur so gibt es Zahlen."],
        ["name", "Name: 60 Sekunden Wissen", "Bei beiden Apps unter „Profil bearbeiten“ → Name."],
        ["user", "Benutzername gesichert", "Der erste freie Name aus der Liste oben."],
        ["bild", "Profilbild hochgeladen", "Überall dasselbe Bild, dann erkennt man dich wieder."],
        ["bio", "Bio eingefügt", "Text oben kopieren und einfügen."],
        ["link", "Link in der Bio (Instagram)", "Bei TikTok erst ab 1.000 Followern möglich."],
        ["buffer", "In Buffer verbunden", "Reiter Kanäle → „Einmal verbinden“. Dann postet die Zentrale selbst."],
    ],
}


def overview(posted=None, now=None):
    """Alles für den Reiter „Insta & TikTok“: Status, Zahlen, letzte Posts, Nächstes, Fehler, Profil-Paket."""
    now = now or store.now()
    posted = posted if posted is not None else store.posted_items()
    d, b = load(), buffer_load()
    sm = summary()
    st = store.read(STATS_FILE, {}) or {}
    by_ref = {}
    for u in posted:
        for plat in ("instagram", "tiktok"):
            ref = (u.get("auto") or {}).get(plat)
            if ref:
                by_ref[(plat, str(ref))] = u
    out = {"stats_at": st.get("at"), "errors": st.get("errors") or {}, "profile": PROFILE,
           "done": d["profil_done"] + (["buffer"] if b.get("key") and "buffer" not in d["profil_done"] else [])}
    for plat in ("instagram", "tiktok"):
        s, acc = sm[plat], (st.get("accounts") or {}).get(plat) or {}
        posts = []
        for p in st.get("posts") or []:
            if p.get("platform") != plat:
                continue
            u = by_ref.get((plat, str(p.get("id"))))
            posts.append({**p, "title": (u or {}).get("title") or (p.get("text") or "").split("\n")[0][:90],
                          "video_id": (u or {}).get("video_id"), "slug": (u or {}).get("slug")})
        seen = {p.get("video_id") for p in posts if p.get("video_id")}
        for u in posted:  # was die Zentrale geschickt hat, auch ohne Zahlen (z. B. TikTok-Entwurf)
            a = u.get("auto") or {}
            if a.get(plat) and u.get("video_id") not in seen:
                posts.append({"id": str(a[plat]), "platform": plat, "title": u.get("title"), "video_id": u.get("video_id"),
                              "slug": u.get("slug"), "at": a.get(plat + "_at"), "metrics": {},
                              "status": "sent" if s["buffer"] or plat == "instagram" else "draft"})
        posts.sort(key=lambda p: p.get("at") or "", reverse=True)
        sent = [p for p in posts if p.get("status") == "sent"]
        tot = {}
        for p in sent:
            for k, v in (p.get("metrics") or {}).items():
                tot[k] = tot.get(k, 0) + v
        nxt = None
        ready = s["connected"] and s["on"] and s["per_day"] > 0
        if ready:
            cand = pick(posted, plat, now)
            nxt = {"at": _next_time(plat, d, posted, now).isoformat(timespec="minutes"),
                   "title": cand.get("title") if cand else None, "video_id": cand.get("video_id") if cand else None}
        week = sum(1 for p in sent if (_parse(p.get("at")) or now - dt.timedelta(days=30)) > now - dt.timedelta(days=7))
        has_numbers = s["buffer"] or (plat == "instagram" and bool(d["instagram"]["token"]))
        out[plat] = {**{k: s[k] for k in ("connected", "buffer", "on", "per_day", "username", "error", "last")},
                     "followers": acc.get("followers"), "avatar": acc.get("avatar"), "profile_link": acc.get("link"),
                     "disconnected": bool(acc.get("disconnected")), "today": sent_today(posted, plat, now),
                     "week": week, "count": len(sent), "totals": tot, "has_numbers": has_numbers,
                     "posts": posts[:30], "next": nxt,
                     "scheduled": [p for p in posts if p.get("status") in ("scheduled", "sending")][:5],
                     "failed": [p for p in posts if p.get("status") == "error"][:5]}
    return out


def set_done(key, done):
    keys = {c[0] for c in PROFILE["checklist"]}
    if key not in keys:
        raise ValueError("Unbekannter Punkt.")
    d = load()
    cur = [k for k in d["profil_done"] if k in keys and k != key]
    if done:
        cur.append(key)
    d["profil_done"] = cur
    save(d)
    return cur
