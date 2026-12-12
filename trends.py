"""Trend-Radar: jede Woche bis zu 1.000 Kanäle in unseren Nischen ansehen und lernen, was gerade läuft.

Julius 03.12.2026: „schau dir 1.000 Kanäle an jede Woche und pass unseren Content an das an, was gerade im Trend ist.“

So läuft es (alles kostenlos, nichts wird heruntergeladen, nichts kopiert):
1. **Kanäle finden** (`discover`): Mit der offiziellen YouTube-Suche (Data API v3, API-Schlüssel als GitHub-Secret
   `YT_API_KEY`) sucht die Woche ca. 24 Suchbegriffe aus unseren Nischen (DE und EN) nach Shorts der letzten 14 Tage,
   die am meisten Aufrufe haben. Jeder Kanal dahinter mit mindestens 1.000 Abos kommt in den Kanal-Pool
   (`docs/kanalpool.json`, höchstens `MAX_POOL` = 1.000). Kostet ca. 2.500 von 10.000 Einheiten Tagesquote, einmal pro Woche.
   Ohne Schlüssel bleibt der Pool bei den 14 Vorbildern (`vorbilder.CHANNELS`) und den bisher gefundenen Kanälen.
2. **Kanäle lesen** (`scan`): von jedem Kanal im Pool der öffentliche RSS-Feed (neueste 15 Videos mit Titel und Aufrufen,
   kein Schlüssel, keine Quote).
3. **Auswerten** (`analyze`): Videos der letzten 7 Tage nach Aufrufen pro Tag. Daraus: Titel-Muster, Wörter/Themen,
   die gerade ziehen (und neu steigen), Titelbau (Länge, Frage, Du, Emoji) der Top-Videos gegen alle, beste Videos je Nische.
4. **Pool pflegen** (`prune`): Kanäle ohne Video seit 60 Tagen fliegen raus, ist der Pool voll, die schwächsten.

Ergebnis `docs/trends.json`: Die tägliche Skript-Aufgabe liest es (Regel in CLAUDE.md, wirkt ab `AKTIV_AB`).
Regel wie bei den Vorbildern: nur Art und Muster lernen, nie Thema, Titel, Text oder Bild 1:1 übernehmen.
"""
import datetime as dt
import json
import math
import re
import statistics
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import vorbilder

MAX_POOL = 1000
MIN_SUBS = 1000
INACTIVE_DAYS = 60
WEEK_DAYS = 7
AUSREISSER_MIN = 4          # Kanal braucht mind. 4 Videos, sonst ist sein Median nichts wert
AUSREISSER_FAKTOR = 3.0     # ab 3× über dem eigenen Kanal-Median zählt ein Video als Ausreißer
MIN_AGE_DAYS = 1.0          # jüngere Videos haben ihre Aufrufe noch nicht gesammelt (der erste Tag bläst „pro Tag“ auf)
REFRESH_DAYS = 6.5          # GitHub Actions läuft öfter, gerechnet wird höchstens einmal pro Woche
AKTIV_AB = "2026-12-06"     # Julius: bis zur Auswertung am 05.12. nichts Neues im Sendeplan, bis dahin nur sammeln
HISTORY_WEEKS = 8
API = "https://www.googleapis.com/youtube/v3/"

# Suchbegriffe je Nische. Nur zum Finden der Kanäle, wir übernehmen keine Themen.
QUERIES = [
    ("Erklärvideo", "de", "was passiert wenn du"), ("Erklärvideo", "de", "warum passiert das"),
    ("Erklärvideo", "de", "wusstest du körper"), ("Erklärvideo", "de", "fakten animation"),
    ("Erklärvideo", "de", "wie funktioniert das eigentlich"), ("Erklärvideo", "de", "erklärt in 60 sekunden"),
    ("Erklärvideo", "en", "what happens if you"), ("Erklärvideo", "en", "how it works 3d animation"),
    ("Erklärvideo", "en", "why does your body"), ("Erklärvideo", "en", "what if science"),
    ("Erklärvideo", "en", "facts you didn't know animated"), ("Erklärvideo", "en", "stickman explained"),
    ("Mystery", "de", "ungelöstes rätsel"), ("Mystery", "de", "mysteriöser fall"),
    ("Mystery", "en", "unsolved mystery explained"), ("Fakten", "de", "krasse fakten"),
    # Kein Horror (Julius 03.12.2026: „kein Horror, lieber Erklärvideos oder Fakten“)
    ("Fakten", "de", "fakten über deinen körper"), ("Fakten", "de", "wissen in 30 sekunden"),
    ("Fakten", "en", "fun facts animated"), ("Fakten", "en", "science facts shorts"),
    ("Erzählung", "de", "storytime animiert"), ("Erzählung", "en", "storytime animation"),
    ("Meme", "de", "trend meme erklärt"), ("Meme", "en", "meme trend animated"),
    ("Geschichte", "de", "geschichte erklärt"), ("Geschichte", "en", "history explained animated"),
]

# Titel-Muster in DE und EN (das erste passende gewinnt). Deutsch passt zu nische.PATTERNS.
PATTERNS = [
    ("Was passiert, wenn …?", r"^(was passiert|what happens)\b"),
    ("Was wäre, wenn …?", r"^(was wäre|what if)\b"),
    ("Warum …?", r"^(warum|wieso|weshalb|why)\b"),
    ("Wie …? / So funktioniert …", r"^(wie\b|how\b|so funktioniert|so geht)"),
    ("Regel/Countdown", r"\b(nie(mals)?|never|don'?t ever)\b.*\b(nachts|at night|alone|allein)|^(never|niemals)\b"
                        r"|\b\d+\s*(sekunden|seconds)\b|\b(rules?|regeln?)\b|^in (this|dieser) (town|stadt)"),
    ("Mitmachen/Wahl", r"^(teste dich|test yourself|can you|kannst du|schaffst du)\b|\b(welche[rsn]?|which)\b.*\?$"
                       r"|\b(würdest du|would you)\b"),
    ("Zahl/Liste", r"^\d+\s+\w+"),
    ("Mythos/Irrtum", r"\b(mythos|irrtum|myth|lie|lüge|stimmt nicht|wrong|falsch)\b"),
    ("Ich-Geschichte", r"^(ich|mein|meine|i|my)\b"),
    ("Frage", r"\?\s*$"),
]
PATTERNS = [(name, re.compile(rx, re.I)) for name, rx in PATTERNS]

STOP = set("""
der die das den dem des ein eine einer eines einem einen und oder aber wenn dann als wie was warum wieso weshalb wer wo
ist sind war waren wird werden hat haben hatte kann können muss müssen soll sollte nicht kein keine keinen noch nur auch
schon sehr mehr mit von vom zum zur für auf aus bei nach über unter vor hinter durch gegen ohne bis seit sich mich dich
dir mir uns euch ihr ihm ihn sie ihre ihren sein seine seinen diese dieser dieses diesen jeder jede jedes alle alles
hier dort heute immer niemals nie passiert passieren wirklich einfach mal dass weil damit doch denn man
the and or but if then than how what why who where when which is are was were will would can could should must not no
nor only also very more with from for on in at by of to into over under after before about out off up down this that
these those your you yours my mine our his her their its it they them we he she be been being have has had do does did
just ever never every all any some most much many what's it's don't can't you're i'm here there now
happens happen happened passiert passieren wäre would
shorts short facts fakten video videos viral animation animated animiert story stories geschichte geschichten
""".split())
WORD = re.compile(r"[a-zäöüß][a-zäöüß'-]{3,}", re.I)


def title_pattern(title):
    t = vorbilder.clean_title(title)
    t = re.sub(r"[^\w\s?!.,:;'\"„“()/&%€$-]", "", t).strip()
    for name, rx in PATTERNS:
        if rx.search(t):
            return name
    return "Aussage/Fakt"


TOKEN = re.compile(r"[a-zäöüß0-9']+", re.I)


def memes_of(title):
    """Meme-Kandidaten: ein Wort, das im Titel mehrfach direkt hintereinander steht („huss huss huss“, „Patrick Patrick“),
    und Zweier-Phrasen. Fremde Sounds nutzen wir nie, nur das Format mit eigener Stimme und eigenem Witz."""
    toks = [t.lower().strip("'") for t in TOKEN.findall(vorbilder.clean_title(title).replace("’", "'"))]
    out = set()
    for i in range(1, len(toks)):
        if toks[i] == toks[i - 1] and len(toks[i]) >= 2:
            out.add(f"{toks[i]} {toks[i]}")
        elif toks[i] not in STOP or toks[i - 1] not in STOP:
            if len(toks[i]) >= 3 and len(toks[i - 1]) >= 3:
                out.add(f"{toks[i - 1]} {toks[i]}")
    return sorted(out)


def words_of(title):
    t = vorbilder.clean_title(title).lower().replace("’", "'")
    out = []
    for w in WORD.findall(t):
        w = w.strip("'-")
        if len(w) >= 4 and w not in STOP and not w.isdigit():
            out.append(w)
    return sorted(set(out))


def _age(published, now):
    try:
        t = dt.datetime.fromisoformat(str(published).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (now - t).total_seconds() / 86400


def _log(x):
    return math.log10(1 + max(x, 0))


def _ratio(values, base):
    """Faktor zum Schnitt, im Logarithmus gerechnet (ein Ausreißer zieht nicht allein): 1,0 = wie alle."""
    if not values:
        return None
    return round(10 ** (statistics.mean(values) - base), 2)


# --- Pool ---------------------------------------------------------------------------------------

def seed_pool():
    return {c["id"]: {"id": c["id"], "name": c["name"], "lang": c["lang"], "nische": c["nische"],
                      "handle": c["handle"], "seed": True, "found": "2026-11-20"} for c in vorbilder.CHANNELS}


def merge_pool(pool, found, today):
    """Neue Kanäle aus der Suche in den Pool, vorhandene nur auffrischen. Gibt die Zahl der neuen zurück."""
    new = 0
    for c in found:
        if c["id"] in pool:
            pool[c["id"]].update({k: c[k] for k in ("name", "subs") if c.get(k)})
            continue
        pool[c["id"]] = {"id": c["id"], "name": c.get("name", ""), "lang": c.get("lang", ""),
                         "nische": c.get("nische", ""), "subs": c.get("subs"), "found": today}
        new += 1
    return new


def prune(pool, last_scan, now):
    """Inaktive Kanäle raus, dann auf MAX_POOL kürzen (Vorbilder bleiben immer). Gibt die Zahl der entfernten zurück."""
    removed = 0
    for cid, c in list(pool.items()):
        info = last_scan.get(cid) or {}
        if c.get("seed"):
            continue
        last = info.get("last_video")
        if (last is not None and last > INACTIVE_DAYS) or c.get("fehler", 0) >= 3:
            del pool[cid]
            removed += 1
    if len(pool) > MAX_POOL:
        rest = sorted((c for c in pool.values() if not c.get("seed")),
                      key=lambda c: (last_scan.get(c["id"]) or {}).get("score", -1))
        for c in rest[:len(pool) - MAX_POOL]:
            del pool[c["id"]]
            removed += 1
    return removed


# --- Kanäle finden (YouTube Data API, nur mit Schlüssel) ---------------------------------------

def _api(path, params, key, get=None):
    get = get or vorbilder.get
    url = API + path + "?" + urllib.parse.urlencode({**params, "key": key})
    return json.loads(get(url))


def discover(key, now=None, get=None, queries=QUERIES):
    """Sucht Shorts der letzten 14 Tage je Suchbegriff (nach Aufrufen) und gibt die Kanäle dahinter zurück."""
    now = now or dt.datetime.now(dt.timezone.utc)
    after = (now - dt.timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen = {}
    for nische, lang, q in queries:
        params = {"part": "snippet", "type": "video", "videoDuration": "short", "order": "viewCount",
                  "publishedAfter": after, "q": q, "maxResults": 50, "relevanceLanguage": lang,
                  "regionCode": "DE" if lang == "de" else "US", "safeSearch": "moderate"}
        try:
            res = _api("search", params, key, get)
        except Exception as e:  # ein Suchbegriff darf die anderen nicht stoppen
            print("Suche", q, "fehlgeschlagen:", e)
            continue
        for it in res.get("items", []):
            cid = (it.get("snippet") or {}).get("channelId")
            if cid and cid not in seen:
                seen[cid] = {"id": cid, "name": it["snippet"].get("channelTitle", ""), "lang": lang, "nische": nische}
    ids = list(seen)
    for i in range(0, len(ids), 50):
        try:
            res = _api("channels", {"part": "statistics", "id": ",".join(ids[i:i + 50]), "maxResults": 50}, key, get)
        except Exception as e:
            print("Abozahlen fehlgeschlagen:", e)
            continue
        for it in res.get("items", []):
            st = it.get("statistics") or {}
            if it.get("id") in seen and not st.get("hiddenSubscriberCount"):
                seen[it["id"]]["subs"] = int(st.get("subscriberCount", 0))
    return [c for c in seen.values() if (c.get("subs") or 0) >= MIN_SUBS]


DUR = re.compile(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
# Längen-Gruppen für Shorts (seit 10/2024 bis 3 Minuten erlaubt)
LAENGEN = [("bis 20 s", 0, 20), ("21-35 s", 21, 35), ("36-50 s", 36, 50), ("51-60 s", 51, 60), ("61-90 s", 61, 90), ("über 90 s", 91, 10 ** 6)]


def seconds(iso):
    m = DUR.fullmatch(iso or "")
    if not m or not any(m.groups()):
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def details(ids, key, get=None, limit=1000):
    """Format-Daten der Videos (Länge, Likes, Kommentare, Tags) über videos.list, 1 Einheit je 50 Videos.
    Julius 09.12.2026: „die Formate und alles, was das Video macht, für unsere Videos lernen“. Nur Zahlen, kein Video wird geladen."""
    out, ids = {}, list(dict.fromkeys(ids))[:limit]
    for i in range(0, len(ids), 50):
        try:
            res = _api("videos", {"part": "contentDetails,statistics,snippet", "id": ",".join(ids[i:i + 50]), "maxResults": 50}, key, get)
        except Exception as e:  # ein Block darf die anderen nicht stoppen
            print("Video-Details fehlgeschlagen:", e)
            continue
        for it in res.get("items", []):
            st, sn = it.get("statistics") or {}, it.get("snippet") or {}
            out[it["id"]] = {"sek": seconds((it.get("contentDetails") or {}).get("duration")),
                             "likes": int(st["likeCount"]) if "likeCount" in st else None,
                             "kommentare": int(st["commentCount"]) if "commentCount" in st else None,
                             "tags": len(sn.get("tags") or []), "beschreibung": len(sn.get("description") or "")}
    return out


def laenge_gruppe(sek):
    for name, lo, hi in LAENGEN:
        if lo <= sek <= hi:
            return name
    return None


def formate(week, det, base):
    """Was die Top-Shorts der Woche anders machen als alle: Länge, Kommentare und Likes pro 1.000 Aufrufe, Tags."""
    shorts = [(v, det[v["id"]]) for v in week if v["short"] and v["id"] in det and det[v["id"]]["sek"]]
    if len(shorts) < 10:
        return {}
    top = shorts[:max(10, len(shorts) // 10)]

    def med(rows, f):
        vs = [x for x in (f(v, d) for v, d in rows) if x is not None]
        return round(statistics.median(vs), 1) if vs else None
    per_k = lambda key: (lambda v, d: d[key] * 1000 / v["views"] if d.get(key) is not None and v["views"] else None)  # noqa: E731
    # Vergleich nur unter den Shorts mit Details (das sind die meistgesehenen der Woche); gegen den Schnitt aller
    # Videos lägen sonst alle Längen-Gruppen weit vorn (09.12.: jede Gruppe 12× bis 22×).
    base = statistics.mean(_log(v["per_day"]) for v, _ in shorts)
    groups = {}
    for v, d in shorts:
        groups.setdefault(laenge_gruppe(d["sek"]), []).append(v)
    laengen = sorted(({"name": k, "n": len(vs), "kanaele": len({v["cid"] for v in vs}),
                       "faktor": _ratio([_log(v["per_day"]) for v in vs], base)} for k, vs in groups.items() if k),
                     key=lambda g: [n for n, _, _ in LAENGEN].index(g["name"]))
    return {"shorts": len(shorts),
            "sekunden": {"top": med(top, lambda v, d: d["sek"]), "alle": med(shorts, lambda v, d: d["sek"])},
            "kommentare_pro_1000": {"top": med(top, per_k("kommentare")), "alle": med(shorts, per_k("kommentare"))},
            "likes_pro_1000": {"top": med(top, per_k("likes")), "alle": med(shorts, per_k("likes"))},
            "tags": {"top": med(top, lambda v, d: d["tags"]), "alle": med(shorts, lambda v, d: d["tags"])},
            "laengen": laengen}


# --- Kanäle lesen (RSS, ohne Schlüssel) ----------------------------------------------------------

def scan(pool, fetch=None, workers=8):
    """{channel_id: [videos] oder None}. RSS-Feed jedes Kanals, parallel."""
    fetch = fetch or (lambda cid: vorbilder.parse(vorbilder.get(vorbilder.FEED.format(cid), timeout=15)))

    def one(cid):
        try:
            return cid, fetch(cid)
        except Exception:
            return cid, None
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(one, list(pool)))


# --- Auswerten -----------------------------------------------------------------------------------

def analyze(pool, feeds, history=(), now=None, det=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    week, last_scan = [], {}
    for cid, vids in feeds.items():
        c = pool.get(cid) or {}
        if not vids:
            continue
        ages = [a for a in (_age(v.get("published"), now) for v in vids) if a is not None]
        rates, start = [], len(week)
        for v in vids:
            age = _age(v.get("published"), now)
            if age is None or age < MIN_AGE_DAYS:
                continue
            per_day = v["views"] / age
            rates.append(per_day)
            if age <= WEEK_DAYS:
                week.append({"id": v["id"], "title": v["title"], "views": v["views"], "per_day": round(per_day),
                             "short": v.get("short"), "channel": c.get("name", ""), "cid": cid,
                             "lang": c.get("lang", ""), "nische": c.get("nische", "")})
        # Ausreißer (Idee aus youtube-agent-skill, MIT): wie weit liegt ein Video über dem eigenen Kanal?
        # So zählt ein kleiner Kanal mit einem 8×-Hit mehr als ein Riesenkanal, der immer viel hat.
        if len(rates) >= AUSREISSER_MIN:
            kmed = statistics.median(rates)
            for w in week[start:]:
                if kmed > 0:
                    w["faktor_kanal"] = round(w["per_day"] / kmed, 1)
        last_scan[cid] = {"last_video": round(min(ages), 1) if ages else None,
                          "score": round(_log(statistics.median(rates)), 3) if rates else -1}
    week.sort(key=lambda v: v["per_day"], reverse=True)
    if not week:
        return {"videos": 0}, last_scan
    logs = [_log(v["per_day"]) for v in week]
    base = statistics.mean(logs)
    for v in week:
        v["muster"] = title_pattern(v["title"])
        v["woerter"] = words_of(v["title"])

    groups = {}
    for v in week:
        groups.setdefault(v["muster"], []).append(v)
    muster = sorted(({"name": k, "n": len(vs), "kanaele": len({v["cid"] for v in vs}),
                      "faktor": _ratio([_log(v["per_day"]) for v in vs], base)} for k, vs in groups.items()
                     if len({v["cid"] for v in vs}) >= 3), key=lambda m: m["faktor"], reverse=True)

    # Wörter: in mindestens 3 Kanälen (sonst zieht eine Serie alles), Faktor zum Schnitt, steigend gegen die Wochen davor
    by_word = {}
    for v in week:
        for w in v["woerter"]:
            by_word.setdefault(w, []).append(v)
    past = [h.get("woerter", {}) for h in history][-4:]
    woerter = []
    for w, vs in by_word.items():
        kan = len({v["cid"] for v in vs})
        if kan < 3:
            continue
        before = statistics.mean([p.get(w, 0) for p in past]) if past else None
        woerter.append({"wort": w, "n": len(vs), "kanaele": kan,
                        "faktor": _ratio([_log(v["per_day"]) for v in vs], base),
                        "steigt": before is not None and len(vs) >= 2 * max(before, 1.5),
                        "beispiel": vs[0]["title"]})
    woerter.sort(key=lambda x: (x["faktor"] or 0) * math.log(1 + x["kanaele"]), reverse=True)

    # Meme-/Sound-Trends: Wiederholungen und Phrasen, die diese Woche in mind. 3 Kanälen auftauchen
    by_phrase = {}
    for v in week:
        for ph in memes_of(v["title"]):
            by_phrase.setdefault(ph, []).append(v)
    past_ph = [h.get("phrasen", {}) for h in history][-4:]
    memes = []
    for ph, vs in by_phrase.items():
        kan = len({v["cid"] for v in vs})
        a, b = ph.split(" ", 1)
        if kan < 3 and not (a == b and kan >= 2):
            continue
        before = statistics.mean([p.get(ph, 0) for p in past_ph]) if past_ph else 0
        memes.append({"phrase": ph, "n": len(vs), "kanaele": kan, "wiederholung": a == b,
                      "neu": len(vs) >= 2 * max(before, 1), "faktor": _ratio([_log(v["per_day"]) for v in vs], base),
                      "beispiele": [v["title"] for v in _spread(vs, 3, 1)]})
    memes.sort(key=lambda m: (m["wiederholung"], m["neu"], m["kanaele"], m["faktor"] or 0), reverse=True)

    top = week[:max(10, len(week) // 10)]
    titelbau = {"top": vorbilder.pattern([v["title"] for v in top]), "alle": vorbilder.pattern([v["title"] for v in week])}

    def med(vs):
        return round(statistics.median([v["per_day"] for v in vs])) if vs else None
    vergleich = {"shorts": med([v for v in week if v["short"]]), "lang": med([v for v in week if not v["short"]]),
                 "de": med([v for v in week if v["lang"] == "de"]), "en": med([v for v in week if v["lang"] == "en"])}

    aus = sorted((v for v in week if (v.get("faktor_kanal") or 0) >= AUSREISSER_FAKTOR),
                 key=lambda v: v["faktor_kanal"], reverse=True)
    ausreisser = [_slim(v) for v in _spread(aus, 15, 1)]

    je_nische = {}
    for v in week:
        je_nische.setdefault(v["nische"] or "Sonstiges", []).append(v)
    je_nische = {k: [_slim(v) for v in _spread(vs, 5)] for k, vs in je_nische.items()}
    for v in week:   # Länge je Video in den Listen (nur mit Schlüssel)
        if det and v["id"] in det and det[v["id"]]["sek"]:
            v["sek"] = det[v["id"]]["sek"]
    return {"videos": len(week), "kanaele_mit_videos": len({v["cid"] for v in week}), "format": formate(week, det or {}, base),
            "top_videos": [_slim(v) for v in _spread(week, 25)], "je_nische": je_nische, "ausreisser": ausreisser,
            "muster": muster, "woerter": woerter[:30], "steigend": [w for w in woerter if w["steigt"]][:12], "memes": memes[:12],
            "titelbau": titelbau, "vergleich": vergleich,
            "_counts": {w: len(vs) for w, vs in by_word.items() if len(vs) >= 2},
            "_phrasen": {p: len(vs) for p, vs in by_phrase.items() if len(vs) >= 2}}, last_scan


def _spread(vids, n, per_channel=2):
    """Beste Videos, aber höchstens 2 je Kanal (sonst füllt ein Riesenkanal die Liste)."""
    out, count = [], {}
    for v in vids:
        if count.get(v["cid"], 0) < per_channel:
            out.append(v)
            count[v["cid"]] = count.get(v["cid"], 0) + 1
        if len(out) >= n:
            break
    return out


def _slim(v):
    return {k: v[k] for k in ("title", "channel", "lang", "nische", "per_day", "views", "short", "muster", "sek", "faktor_kanal") if k in v} | {
        "url": ("https://www.youtube.com/shorts/" if v["short"] else "https://www.youtube.com/watch?v=") + v["id"]}


def hints(res):
    """Kurze Sätze für die tägliche Skript-Aufgabe: was diese Woche zieht."""
    out = []
    best = [m for m in res.get("muster", []) if m["n"] >= 10 and (m["faktor"] or 0) >= 1.3]
    for m in best[:2]:
        out.append(f"Titel-Muster „{m['name']}“ läuft diese Woche {m['faktor']:.1f}× über dem Schnitt "
                   f"({m['n']} Videos, {m['kanaele']} Kanäle). Bei freien Plätzen öfter so bauen, eigenes Thema.")
    weak = [m for m in res.get("muster", []) if m["n"] >= 10 and (m["faktor"] or 9) <= 0.75]
    for m in weak[:1]:
        out.append(f"„{m['name']}“ läuft diese Woche schwach ({m['faktor']:.1f}×), seltener nehmen.")
    aus = res.get("ausreisser") or []
    if len(aus) >= 3:
        out.append("Ausreißer der Woche (weit über dem eigenen Kanal): "
                   + "; ".join(f"„{v['title'][:50]}“ {v['faktor_kanal']:.0f}×" for v in aus[:3])
                   + ". Diese Art Thema zieht auch ohne großen Kanal: daraus ein eigenes Thema bauen, nie kopieren.")
    memes = [m["phrase"] for m in res.get("memes", []) if m["neu"] or m["wiederholung"]][:4]
    if memes:
        out.append("Meme-/Sound-Trends dieser Woche: " + ", ".join(f"„{m}“" for m in memes)
                   + ". Vorher nachschlagen, was es bedeutet; nur mit eigenem Text, eigener Stimme und eigenem Witz umsetzen.")
    rising = [w["wort"] for w in res.get("steigend", [])[:6]]
    if rising:
        out.append("Neu im Kommen (Wörter in Titeln): " + ", ".join(rising) + ". Nur als Anstoß für ein eigenes Thema.")
    tb = res.get("titelbau") or {}
    top, alle = tb.get("top"), tb.get("alle")
    if top and alle:
        if top["question"] - alle["question"] >= 15:
            out.append(f"Top-Videos haben öfter eine Frage im Titel ({top['question']} % gegen {alle['question']} %).")
        if alle["words"] - top["words"] >= 1.5:
            out.append(f"Top-Videos haben kürzere Titel ({top['words']:.0f} gegen {alle['words']:.0f} Wörter).")
        if top["emoji"] - alle["emoji"] >= 20:
            out.append(f"Top-Videos enden öfter mit Emoji ({top['emoji']} % gegen {alle['emoji']} %).")
    fm = res.get("format") or {}
    sek = fm.get("sekunden") or {}
    if sek.get("top") and sek.get("alle"):
        out.append(f"Top-Shorts dauern im Mittel {sek['top']:.0f} s (alle {sek['alle']:.0f} s). Skripte auf diese Länge bauen.")
    best = [g for g in fm.get("laengen", []) if g["n"] >= 10 and g["kanaele"] >= 3 and (g["faktor"] or 0) >= 1.2]
    if best:
        g = max(best, key=lambda g: g["faktor"])
        out.append(f"Länge {g['name']} läuft diese Woche {g['faktor']:.1f}× über dem Schnitt ({g['n']} Shorts, {g['kanaele']} Kanäle).")
    km = fm.get("kommentare_pro_1000") or {}
    if km.get("top") and km.get("alle") and km["top"] >= 1.5 * km["alle"]:
        out.append(f"Top-Shorts bekommen {km['top']:.1f} Kommentare pro 1.000 Aufrufe (alle {km['alle']:.1f}): "
                   "eine echte Frage zum Mitreden im Video oder im Feld frage hilft.")
    return out[:9]


def due(old, now=None, key=None):
    """Höchstens einmal pro Woche. Ausnahme: Der Schlüssel ist neu da (letzter Lauf ohne Suche), dann sofort."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if key and not (old.get("kanaele") or {}).get("suche"):
        return True
    try:
        t = dt.datetime.fromisoformat(old["updated"])
    except (KeyError, TypeError, ValueError):
        return True
    return (now - t).total_seconds() > REFRESH_DAYS * 86400


def run(pool, old=None, key=None, now=None, fetch=None, get=None):
    """Ein Wochenlauf. pool: {id: kanal}. Gibt (neuer Pool, trends) zurück."""
    now = now or dt.datetime.now(dt.timezone.utc)
    old = old or {}
    pool = dict(pool or {}) or seed_pool()
    for cid, c in seed_pool().items():
        pool.setdefault(cid, c)
    today = now.date().isoformat()
    new = merge_pool(pool, discover(key, now, get), today) if key else 0
    feeds = scan(pool, fetch)
    det = {}
    if key:   # Länge, Kommentare, Likes der Videos dieser Woche (die besten zuerst, höchstens 1.000 = 20 Einheiten)
        week = [v for vids in feeds.values() if vids for v in vids
                if (a := _age(v.get("published"), now)) is not None and MIN_AGE_DAYS <= a <= WEEK_DAYS]
        week.sort(key=lambda v: v["views"] / max(_age(v.get("published"), now), 1), reverse=True)
        det = details([v["id"] for v in week], key, get)
    res, last_scan = analyze(pool, feeds, old.get("verlauf", []), now, det)
    for cid, info in last_scan.items():
        pool[cid].update(info)
    for cid, vids in feeds.items():   # Feed 3 Wochen hintereinander kaputt (Kanal gelöscht) -> raus
        pool[cid]["fehler"] = 0 if vids is not None else pool[cid].get("fehler", 0) + 1
    removed = prune(pool, last_scan, now)
    counts = res.pop("_counts", {})
    phrasen = res.pop("_phrasen", {})
    verlauf = (old.get("verlauf", []) + [{"woche": now.strftime("%G-W%V"), "videos": res.get("videos", 0),
                                          "woerter": dict(sorted(counts.items(), key=lambda kv: -kv[1])[:300]),
                                          "phrasen": dict(sorted(phrasen.items(), key=lambda kv: -kv[1])[:200])}])
    trends = {"updated": now.isoformat(timespec="minutes"), "woche": now.strftime("%G-W%V"), "aktiv_ab": AKTIV_AB,
              "kanaele": {"pool": len(pool), "gelesen": sum(1 for v in feeds.values() if v is not None),
                          "neu_gefunden": new, "entfernt": removed, "suche": bool(key), "ziel": MAX_POOL,
                          "details": len(det)},
              **res, "hinweise": hints(res), "verlauf": verlauf[-HISTORY_WEEKS:],
              "regel": "Nur Art und Muster lernen (Titelbau, Art der Frage, Themenfeld). Keine Themen, Titel, Texte, "
                       "Bilder oder Videos 1:1 übernehmen, keine fremden Videos clippen, keine Marken oder Figuren."}
    return pool, trends
