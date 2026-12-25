"""YouTube: Anmeldung per Geräte-Code, Upload, Statistiken."""
import datetime as dt
import json
import time
import urllib.error
import urllib.parse
import urllib.request

SCOPE = "https://www.googleapis.com/auth/youtube"


def is_expired(error):
    """True, wenn Google den gespeicherten Zugang nicht mehr annimmt (z. B. nach 7 Tagen im Testmodus)."""
    from google.auth.exceptions import RefreshError
    return isinstance(error, RefreshError) and "invalid_grant" in str(error)


def is_limit(error):
    """True, wenn YouTube für heute keine Uploads mehr annimmt (Tageslimit des Kanals oder der API)."""
    text = str(error)
    return any(k in text for k in ("uploadLimitExceeded", "quotaExceeded", "dailyLimitExceeded"))


def _post(url, data):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode())
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


def device_start(client_id):
    code = _post("https://oauth2.googleapis.com/device/code", {"client_id": client_id, "scope": SCOPE})
    if "device_code" not in code:
        if code.get("error") in ("invalid_client", "unauthorized_client"):
            raise RuntimeError("Google kennt diese Client-ID nicht. Bitte die Client-ID aus Google Cloud → Clients "
                               "neu kopieren. Der Client muss vom Typ „Fernseher und Geräte mit begrenzter Eingabe“ sein.")
        raise RuntimeError(code.get("error_description") or code.get("error") or "Google hat keinen Code geliefert.")
    code["expires_at"] = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=code.get("expires_in", 1800))).isoformat()
    return code


def device_wait(client_id, client_secret, code):
    """Wartet, bis der Code auf google.com/device bestätigt wurde, und gibt den Refresh-Token zurück."""
    interval = code.get("interval", 5)
    deadline = time.time() + code.get("expires_in", 1800)
    while time.time() < deadline:
        time.sleep(interval)
        tok = _post("https://oauth2.googleapis.com/token", {
            "client_id": client_id, "client_secret": client_secret, "device_code": code["device_code"],
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        })
        if "refresh_token" in tok:
            return tok["refresh_token"]
        if tok.get("error") == "slow_down":
            interval += 5
        elif tok.get("error") == "access_denied":
            raise RuntimeError("Google hat die Anmeldung abgelehnt. Steht das Google-Konto deines Kanals in "
                               "Google Cloud unter Zielgruppe → Testnutzer? Dann einfach nochmal verbinden.")
        elif tok.get("error") == "invalid_client":
            raise RuntimeError("Client-ID und Clientschlüssel passen nicht zusammen. In Google Cloud → Clients → "
                               "deinen Client öffnen, „Secret hinzufügen“ klicken und Client-ID plus neuen "
                               "Schlüssel (beginnt mit GOCSPX-) hier eintragen.")
        elif tok.get("error") != "authorization_pending":
            raise RuntimeError(tok.get("error_description") or tok.get("error"))
    raise RuntimeError("Der Code ist abgelaufen. Bitte noch einmal verbinden.")


def _credentials(cfg):
    from google.oauth2.credentials import Credentials

    return Credentials(token=None, refresh_token=cfg["refresh_token"], client_id=cfg["client_id"],
                       client_secret=cfg["client_secret"], token_uri="https://oauth2.googleapis.com/token")


def check(cfg):
    """Prüft vor der Arbeit, ob der Zugang noch gilt. Wirft RefreshError, wenn nicht."""
    from google.auth.transport.requests import Request

    _credentials(cfg).refresh(Request())


def client(cfg):
    from googleapiclient.discovery import build

    return build("youtube", "v3", credentials=_credentials(cfg), cache_discovery=False)


# --- Zuschauer-Daten (YouTube Analytics) --------------------------------------
# Die Anmeldung per Geräte-Code erlaubt nur die Berechtigung "youtube". Für die Analytics-Daten
# (wann Zuschauer abschalten) braucht es darum einen zweiten Zugang über einen Client vom Typ
# "Webanwendung". Google leitet nach der Anmeldung auf eine kleine Seite auf GitHub Pages weiter
# (docs/oauth.html), die den Code an die Shorts-Zentrale im Heimnetz zurückgibt.

ANALYTICS_SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"
# Seit 18.11.2026 fragt derselbe Zugang auch das Antworten auf Kommentare an (comments.py). Das geht nur mit
# youtube.force-ssl, und die erlaubt Google bei der Geräte-Code-Anmeldung (Upload-Zugang) nicht.
REPLY_SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"


# Freigabe der Zahlen eines weiteren Kanals (dranbleiben.py, 24.12.2026): nur lesen, dazu der Name des Kanals, damit der richtige gewählt wurde.
ZAHLEN_SCOPE = ANALYTICS_SCOPE + " https://www.googleapis.com/auth/youtube.readonly"


def analytics_auth_url(client_id, redirect_uri, state, scope=None):
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code",
        "scope": scope or ANALYTICS_SCOPE + " " + REPLY_SCOPE, "access_type": "offline", "prompt": "consent select_account" if scope else "consent", "state": state,
    })


def analytics_exchange(client_id, client_secret, redirect_uri, code):
    tok = _post("https://oauth2.googleapis.com/token", {
        "client_id": client_id, "client_secret": client_secret, "code": code,
        "redirect_uri": redirect_uri, "grant_type": "authorization_code",
    })
    if "refresh_token" not in tok:
        raise RuntimeError(tok.get("error_description") or tok.get("error") or "Google hat keinen Zugang geliefert.")
    return tok["refresh_token"], tok.get("scope", "")


def _analytics(cfg):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(token=None, refresh_token=cfg["analytics_token"], client_id=cfg["analytics_client_id"],
                        client_secret=cfg["analytics_client_secret"], token_uri="https://oauth2.googleapis.com/token")
    return build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False).reports()


def analytics_summary(cfg, start, end):
    """Je Video: Aufrufe, Ø Wiedergabedauer (s), Ø angesehener Anteil (%), neue Abos durch das Video und wie viele weitergeschaut haben (%).

    „weiter_pct“ (24.12.2026, Idee aus der zweiten Meinung) = engagedViews / views. YouTube zählt bei Shorts jeden Start als Aufruf,
    engagedViews nur, wenn jemand dranbleibt. Das ist nicht genau „Angesehen oder weggewischt“ aus YouTube Studio (gibt es nicht per
    Schnittstelle), zeigt aber dasselbe: wie gut der Anfang hält."""
    grund = "views,averageViewDuration,averageViewPercentage,subscribersGained"

    def frage(metriken):
        return _analytics(cfg).query(ids="channel==MINE", startDate=start, endDate=end, dimensions="video", metrics=metriken,
                                     sort="-views", maxResults=200).execute().get("rows", [])
    try:
        rows = frage(grund + ",engagedViews")
    except Exception as e:  # noqa: BLE001
        if getattr(getattr(e, "resp", None), "status", 0) != 400:
            raise
        rows = frage(grund)      # YouTube kennt die Zahl gerade nicht: lieber der Rest als gar nichts
    return {r[0]: {"a_views": int(r[1]), "avg_dur": round(float(r[2]), 1), "avg_pct": round(float(r[3]), 1),
                   "subs_gained": int(r[4]) if len(r) > 4 else None,
                   "weiter_pct": round(min(100.0, 100 * float(r[5]) / float(r[1])), 1) if len(r) > 5 and float(r[1]) > 0 else None}
            for r in rows}


def _by_content_type(cfg, start, end, metrics):
    rows = _analytics(cfg).query(ids="channel==MINE", startDate=start, endDate=end,
                                 dimensions="creatorContentType", metrics=metrics).execute().get("rows", [])
    return {str(r[0]).upper(): [float(x) for x in r[1:]] for r in rows}


def watch_hours(cfg, start, end):
    """Wiedergabestunden ohne Shorts (für das Partnerprogramm zählen nur lange Videos und Livestreams)."""
    rows = _by_content_type(cfg, start, end, "estimatedMinutesWatched")
    return round(sum(v[0] for k, v in rows.items() if k != "SHORTS") / 60)


def shorts_views(cfg, start, end):
    """Aufrufe der Shorts im Zeitraum."""
    return int(_by_content_type(cfg, start, end, "views").get("SHORTS", [0])[0])


def retention_curve(cfg, video_id, start, end):
    """Zuschauerbindung über die Videolänge: [(anteil 0..1, zuschauer_anteil), ...]. Leer, wenn noch keine Daten."""
    rows = _analytics(cfg).query(
        ids="channel==MINE", startDate=start, endDate=end, dimensions="elapsedVideoTimeRatio",
        metrics="audienceWatchRatio", filters=f"video=={video_id}",
    ).execute().get("rows", [])
    return [(round(float(r[0]), 3), round(float(r[1]), 4)) for r in rows]


FOOTER = ("🔔 Abonnieren für täglich neue Fakten!\n"
          "Erstellt mit KI-Stimme und eigenen Animationen.")


def upload(cfg, video_path, spec):
    from googleapiclient.http import MediaFileUpload

    import linkfrei   # Julius 15.12.: keine Links, sonst geht das Video nicht online

    title = linkfrei.clean(spec["title"])
    description = spec.get("description", "").rstrip()
    footer = spec.get("footer", FOOTER)   # "" = kein Abspann (z. B. Entspannungskanal)
    if footer and footer.splitlines()[0] not in description:
        description += "\n\n" + footer
    description = linkfrei.clean(description)
    if "#shorts" not in title.lower() and len(title) <= 90 and spec.get("laenge") != "lang":
        title += " #shorts"
    body = {
        "snippet": {"title": title[:100], "description": description[:4900],
                    "tags": [t for t in (linkfrei.clean(t) for t in spec.get("tags", [])) if t],
                    "categoryId": spec.get("category", "27"), "defaultLanguage": spec.get("language", "de"),
                    "defaultAudioLanguage": spec.get("language", "de")},
        "status": {"privacyStatus": cfg.get("privacy", "public"), "selfDeclaredMadeForKids": False},
    }
    # große Dateien (Entspannungsvideos, mehrere GB) in Stücken senden, sonst liegt alles im Arbeitsspeicher
    media = MediaFileUpload(video_path, mimetype="video/mp4", chunksize=spec.get("chunksize", -1), resumable=True)
    request = client(cfg).videos().insert(part="snippet,status", body=body, media_body=media)
    _zaehlen()
    response = None
    try:
        while response is None:
            _, response = request.next_chunk()
    except Exception as e:
        if any(k in str(e) for k in ("quotaExceeded", "dailyLimitExceeded")):
            _zaehlen(voll=True)
        raise
    return response["id"]


def _zaehlen(**was):
    """Alle Kanäle teilen sich 100 Uploads am Tag (kontingent.py). Das Zählen hält nie einen Upload auf."""
    try:
        import kontingent
        kontingent.zaehlen(**was)
    except Exception as e:  # noqa: BLE001
        print("Upload-Zähler:", repr(e), flush=True)


def set_thumbnail(cfg, video_id, path):
    """Setzt ein eigenes Thumbnail (JPEG, höchstens 2 MB). Geht nur bei bestätigten Kanälen (youtube.com/verify)."""
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(path, mimetype="image/jpeg", resumable=False)
    client(cfg).thumbnails().set(videoId=video_id, media_body=media).execute()


def thumb_not_allowed(error):
    """True, wenn YouTube eigene Thumbnails ablehnt, weil der Kanal noch nicht bestätigt ist."""
    status = getattr(getattr(error, "resp", None), "status", None)
    text = str(error).lower()
    return status == 403 or "forbidden" in text or "permission" in text and "thumbnail" in text


def long_uploads_status(cfg):
    """"allowed", "eligible" oder "disallowed": Darf der Kanal Videos über 15 Minuten hochladen? ("" = unbekannt).
    Ohne Bestätigung per Telefon (youtube.com/verify) sind es höchstens 15 Minuten."""
    items = client(cfg).channels().list(part="status", mine=True).execute().get("items", [])
    return (items[0].get("status", {}).get("longUploadsStatus") or "") if items else ""


def delete_video(cfg, video_id):
    client(cfg).videos().delete(id=video_id).execute()


def channel(cfg):
    items = client(cfg).channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
    if not items:
        raise RuntimeError("Für dieses Google-Konto gibt es keinen YouTube-Kanal.")
    ch = items[0]
    thumbs = ch["snippet"].get("thumbnails", {})
    return {
        "id": ch["id"], "title": ch["snippet"]["title"], "handle": ch["snippet"].get("customUrl", ""),
        "thumbnail": (thumbs.get("medium") or thumbs.get("default") or {}).get("url", ""),
        "subscribers": int(ch["statistics"].get("subscriberCount", 0)),
        "views": int(ch["statistics"].get("viewCount", 0)),
        "videos": int(ch["statistics"].get("videoCount", 0)),
    }


def video_stats(cfg, ids):
    yt, out = client(cfg), {}
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="statistics,status", id=",".join(ids[i:i + 50])).execute().get("items", []):
            s = v.get("statistics", {})
            out[v["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                            "comments": int(s.get("commentCount", 0)),
                            "privacy": v.get("status", {}).get("privacyStatus", "")}
    return out


def upload_states(cfg, ids):
    """Wie YouTube die Uploads verarbeitet hat: {id: {"upload": uploaded|processed|rejected|failed, "reason": ...}}.

    Zu lange Videos nimmt die Schnittstelle erst an und lehnt sie danach ab (rejectionReason "length").
    """
    yt, out = client(cfg), {}
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="status", id=",".join(ids[i:i + 50])).execute().get("items", []):
            st = v.get("status", {})
            out[v["id"]] = {"upload": st.get("uploadStatus", ""), "reason": st.get("rejectionReason") or st.get("failureReason") or ""}
    return out


def set_branding(cfg, banner_path, description, keywords, language="de", country="DE"):
    """Lädt das Kanalbanner hoch und setzt Beschreibung und Stichwörter.

    Das Profilbild lässt sich über die YouTube-Schnittstelle nicht ändern, das geht nur in YouTube Studio.
    """
    from googleapiclient.http import MediaFileUpload
    import linkfrei

    description = linkfrei.clean(description)
    yt = client(cfg)
    media = MediaFileUpload(banner_path, mimetype="image/jpeg", resumable=False)
    banner_url = yt.channelBanners().insert(media_body=media).execute()["url"]
    ch = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
    # Beim Speichern ersetzt YouTube alle brandingSettings, darum die bestehenden übernehmen
    branding = ch.get("brandingSettings", {})
    channel_settings = {**branding.get("channel", {}), "description": description, "keywords": keywords}
    channel_settings["defaultLanguage"] = language   # Quiet Corner wechselt am 30.11.2026 von Englisch auf Deutsch
    channel_settings.setdefault("country", country)
    body = {"id": ch["id"], "brandingSettings": {"channel": channel_settings,
                                                 "image": {"bannerExternalUrl": banner_url}}}
    yt.channels().update(part="brandingSettings", body=body).execute()


def set_watermark(cfg, png_path):
    """Setzt das Kanal-Wasserzeichen (unten rechts, während des ganzen Videos, YouTube blendet es mit Abo-Knopf ein)."""
    from googleapiclient.http import MediaFileUpload

    body = {"timing": {"type": "offsetFromStart", "offsetMs": 0}, "position": {"type": "corner", "cornerPosition": "bottomRight"}}
    client(cfg).watermarks().set(channelId=channel(cfg)["id"], body=body,
                                 media_body=MediaFileUpload(png_path, mimetype="image/png", resumable=False)).execute()


def recent_comments(cfg, channel_id, pages=3):
    """Neueste Kommentare unter allen Videos des Kanals: Liste von {id, name, text, at} (für das Firmen-Spiel)."""
    yt, out, token = client(cfg), [], None
    for _ in range(pages):
        res = yt.commentThreads().list(part="snippet", allThreadsRelatedToChannelId=channel_id, maxResults=100,
                                       order="time", textFormat="plainText", pageToken=token).execute()
        for it in res.get("items", []):
            top = it["snippet"]["topLevelComment"]
            s = top["snippet"]
            out.append({"id": top["id"], "name": s.get("authorDisplayName", ""), "text": s.get("textDisplay", ""),
                        "at": s.get("publishedAt", ""), "channel": (s.get("authorChannelId") or {}).get("value", "")})
        token = res.get("nextPageToken")
        if not token:
            break
    return out


def public_subscribers(cfg, pages=10):
    """Namen der Abonnenten, die ihre Abos öffentlich zeigen (YouTube gibt die anderen nicht heraus)."""
    yt, out, token = client(cfg), [], None
    for _ in range(pages):
        res = yt.subscriptions().list(part="subscriberSnippet", mySubscribers=True, maxResults=50,
                                      pageToken=token).execute()
        for it in res.get("items", []):
            s = it.get("subscriberSnippet", {})
            out.append({"name": s.get("title", ""), "channel": s.get("channelId", "")})
        token = res.get("nextPageToken")
        if not token:
            break
    return out


# --- Kommentare (comments.py) ----------------------------------------------------

def reply_client(cfg):
    """YouTube mit dem zweiten Zugang (Webanwendung), der youtube.force-ssl hat und darum antworten darf."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(token=None, refresh_token=cfg["analytics_token"], client_id=cfg["analytics_client_id"],
                        client_secret=cfg["analytics_client_secret"], token_uri="https://oauth2.googleapis.com/token")
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def my_channel_id(yt):
    items = yt.channels().list(part="id", mine=True).execute().get("items", [])
    return items[0]["id"] if items else ""


def comment_threads(yt, channel_id, own_channel):
    """Neueste 100 Kommentare unter den Videos des Kanals (kostet 1 Einheit API-Quote)."""
    res = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=channel_id, maxResults=100,
                                   order="time", textFormat="plainText").execute()
    out = []
    for it in res.get("items", []):
        top = it["snippet"]["topLevelComment"]
        s = top["snippet"]
        replies = (it.get("replies") or {}).get("comments", [])
        out.append({"id": top["id"], "video_id": it["snippet"].get("videoId", s.get("videoId", "")),
                    "author": s.get("authorDisplayName", ""), "text": s.get("textDisplay", ""),
                    "author_channel": (s.get("authorChannelId") or {}).get("value", ""), "at": s.get("publishedAt", ""),
                    "own_reply": any((r["snippet"].get("authorChannelId") or {}).get("value") == own_channel
                                     for r in replies)})
    return out


def reply(yt, parent_id, text):
    """Antwortet auf einen Kommentar (kostet 50 Einheiten API-Quote)."""
    import linkfrei
    body = {"snippet": {"parentId": parent_id, "textOriginal": linkfrei.clean(text)}}
    return yt.comments().insert(part="snippet", body=body).execute()["id"]


# --- Mehr Videos am Stück (binge.py) ------------------------------------------------

def create_playlist(cfg, title, description):
    """Legt eine öffentliche Playlist an (kostet 50 Einheiten). Gibt die ID zurück."""
    import linkfrei
    body = {"snippet": {"title": linkfrei.clean(title), "description": linkfrei.clean(description), "defaultLanguage": "de"},
            "status": {"privacyStatus": "public"}}
    return client(cfg).playlists().insert(part="snippet,status", body=body).execute()["id"]


def playlist_exists(cfg, playlist_id):
    return bool(client(cfg).playlists().list(part="id", id=playlist_id).execute().get("items"))


def playlist_add(cfg, playlist_id, video_id):
    """Hängt ein Video an die Playlist (50 Einheiten). Gibt die ID des Eintrags zurück."""
    body = {"snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}
    return client(cfg).playlistItems().insert(part="snippet", body=body).execute()["id"]


def uploads_vor(cfg, bis):
    """IDs aller eigenen Videos, die vor dem Zeitpunkt bis (Unix-Zeit) hochgeladen wurden (1 Einheit je 50)."""
    import datetime
    yt, out, token = client(cfg), [], None
    liste = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    while True:
        res = yt.playlistItems().list(part="snippet", playlistId=liste, maxResults=50, pageToken=token).execute()
        for it in res.get("items", []):
            s = it["snippet"]
            if datetime.datetime.fromisoformat(s["publishedAt"].replace("Z", "+00:00")).timestamp() < bis:
                out.append(s["resourceId"]["videoId"])
        token = res.get("nextPageToken")
        if not token:
            return out


def auf_privat(cfg, ids, hoechstens=30):
    """Stellt eigene Videos auf privat, gelöscht wird nichts. Gibt (umgestellt, noch offen) zurück.
    Jede Änderung kostet 50 Einheiten vom Tagestopf, darum höchstens so viele auf einmal. Die anderen Angaben im Status
    (Einbetten, Lizenz, für Kinder …) müssen mitgeschickt werden, sonst setzt YouTube sie zurück."""
    yt, offen = client(cfg), []
    for i in range(0, len(ids), 50):
        offen += [v for v in yt.videos().list(part="status", id=",".join(ids[i:i + 50])).execute().get("items", [])
                  if v.get("status", {}).get("privacyStatus") != "private"]
    behalten = ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia")
    for v in offen[:hoechstens]:
        status = {k: v["status"][k] for k in behalten if k in v["status"]}
        yt.videos().update(part="status", body={"id": v["id"], "status": {**status, "privacyStatus": "private"}}).execute()
    return len(offen[:hoechstens]), max(0, len(offen) - hoechstens)


def playlist_items(cfg, playlist_id):
    """video_id → Eintrag-ID in der Reihenfolge der Playlist (1 Einheit je 50)."""
    yt, out, token = client(cfg), {}, None
    while True:
        res = yt.playlistItems().list(part="snippet", playlistId=playlist_id, maxResults=50, pageToken=token).execute()
        for it in res.get("items", []):
            out[it["snippet"]["resourceId"]["videoId"]] = it["id"]
        token = res.get("nextPageToken")
        if not token:
            return out


def playlist_move(cfg, playlist_id, item_id, video_id, position):
    body = {"id": item_id, "snippet": {"playlistId": playlist_id, "position": position,
                                       "resourceId": {"kind": "youtube#video", "videoId": video_id}}}
    client(cfg).playlistItems().update(part="snippet", body=body).execute()


def add_channel_section(cfg, playlist_id):
    """Zeigt die Playlist als Abschnitt auf der Kanalseite (50 Einheiten)."""
    body = {"snippet": {"type": "singlePlaylist"}, "contentDetails": {"playlists": [playlist_id]}}
    return client(cfg).channelSections().insert(part="snippet,contentDetails", body=body).execute()["id"]


def post_comment(yt, video_id, text):
    """Eigener Kommentar unter einem Video (50 Einheiten, braucht youtube.force-ssl, siehe reply_client)."""
    import linkfrei
    body = {"snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": linkfrei.clean(text)}}}}
    return yt.commentThreads().insert(part="snippet", body=body).execute()["id"]
