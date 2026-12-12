"""Trend-Radar: Kanäle finden (YouTube-Suche nachgebaut), per RSS lesen, Muster und Wörter auswerten, Pool pflegen. Kein Netz."""
import datetime as dt
import json
import urllib.parse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import trends  # noqa: E402
import vorbilder  # noqa: E402

NOW = dt.datetime(2026, 12, 6, 12, 0, tzinfo=dt.timezone.utc)


def vid(i, title, views, days, short=True):
    return {"id": f"v{i:010d}", "title": title, "views": views, "short": short,
            "published": (NOW - dt.timedelta(days=days)).isoformat()}


def fake_pool(n=6):
    return {f"UC{i:022d}": {"id": f"UC{i:022d}", "name": f"Kanal {i}", "lang": "en" if i % 2 else "de",
                            "nische": "Erklärvideo"} for i in range(n)}


def fake_feeds(pool):
    feeds = {}
    for k, cid in enumerate(pool):
        feeds[cid] = [vid(k * 10 + 1, "What Happens If You Stop Sleeping? 😱", 900000, 2),
                      vid(k * 10 + 2, "Warum frieren Zähne beim Eis essen?", 300000, 3),
                      vid(k * 10 + 3, "This Bridge Is Made Of Glass", 20000, 4),
                      vid(k * 10 + 4, "Der Turm, der jeden Tag wächst", 10000, 5),
                      vid(k * 10 + 5, "Brand new upload", 50, 0.2),     # zu jung, zählt nicht
                      vid(k * 10 + 6, "Old video", 9000000, 40)]        # älter als eine Woche
    return feeds


def test_title_pattern_de_en():
    assert trends.title_pattern("What Happens If You Stop Sleeping? 😱") == "Was passiert, wenn …?"
    assert trends.title_pattern("Was passiert, wenn du nie schläfst?") == "Was passiert, wenn …?"
    assert trends.title_pattern("Why Do Cats Purr?") == "Warum …?"
    assert trends.title_pattern("Never Open The Door At Night") == "Regel/Countdown"
    assert trends.title_pattern("In dieser Stadt darf niemand tanzen") == "Regel/Countdown"
    assert trends.title_pattern("Which Door Would You Pick?") == "Mitmachen/Wahl"
    assert trends.title_pattern("My Grandma Hid A Letter") == "Ich-Geschichte"
    assert trends.title_pattern("This Bridge Is Made Of Glass") == "Aussage/Fakt"


def test_words_skip_stopwords():
    assert trends.words_of("What Happens If You Stop Sleeping? #shorts") == ["sleeping", "stop"]


def test_analyze_ranks_and_filters_age():
    pool = fake_pool()
    res, scan = trends.analyze(pool, fake_feeds(pool), now=NOW)
    assert res["videos"] == 4 * 6                       # zu jung und zu alt fallen raus
    assert res["top_videos"][0]["title"].startswith("What Happens")
    assert res["muster"][0]["name"] == "Was passiert, wenn …?" and res["muster"][0]["faktor"] > 1
    assert any(w["wort"] == "sleeping" for w in res["woerter"])
    assert all(len([v for v in res["top_videos"] if v["channel"] == "Kanal 0"]) <= 2 for _ in [0])
    assert scan[next(iter(pool))]["last_video"] == 0.2


def test_rising_words_against_history():
    pool = fake_pool()
    history = [{"woerter": {"sleeping": 0}}, {"woerter": {"sleeping": 1}}]
    res, _ = trends.analyze(pool, fake_feeds(pool), history, now=NOW)
    assert "sleeping" in [w["wort"] for w in res["steigend"]]


def test_discover_uses_search_and_min_subs():
    calls = []

    def get(url):
        calls.append(url)
        if "/search?" in url:
            return json.dumps({"items": [{"snippet": {"channelId": "UCbig", "channelTitle": "Groß"}},
                                         {"snippet": {"channelId": "UCsmall", "channelTitle": "Klein"}}]}).encode()
        return json.dumps({"items": [{"id": "UCbig", "statistics": {"subscriberCount": "50000"}},
                                     {"id": "UCsmall", "statistics": {"subscriberCount": "200"}}]}).encode()
    found = trends.discover("KEY", NOW, get, queries=trends.QUERIES[:2])
    assert [c["id"] for c in found] == ["UCbig"] and found[0]["subs"] == 50000
    assert sum("/search?" in u for u in calls) == 2 and "videoDuration=short" in calls[0]


def test_run_without_key_keeps_seeds_and_writes_hints():
    seeds = trends.seed_pool()
    fetch_pool = fake_pool(len(seeds))
    feeds = dict(zip(seeds, fake_feeds(fetch_pool).values()))
    pool, data = trends.run({}, {}, None, NOW, fetch=lambda cid: feeds[cid])
    assert set(pool) == set(seeds)
    assert data["kanaele"]["pool"] == len(vorbilder.CHANNELS) and not data["kanaele"]["suche"]
    assert data["aktiv_ab"] == "2026-12-06" and data["verlauf"][-1]["woche"] == "2026-W49"
    assert any("Was passiert, wenn" in h for h in data["hinweise"])
    assert "_counts" not in data


def test_prune_inactive_broken_and_cap(monkeypatch):
    pool = fake_pool(5)
    ids = list(pool)
    pool[ids[0]]["seed"] = True
    pool[ids[1]]["fehler"] = 3
    scan = {ids[0]: {"last_video": 90, "score": 1}, ids[2]: {"last_video": 70, "score": 2},
            ids[3]: {"last_video": 1, "score": 0.5}, ids[4]: {"last_video": 1, "score": 3}}
    monkeypatch.setattr(trends, "MAX_POOL", 2)
    removed = trends.prune(pool, scan, NOW)
    assert set(pool) == {ids[0], ids[4]} and removed == 3   # Vorbild bleibt, schwächster fliegt bei vollem Pool


def test_due_weekly():
    assert trends.due({})
    assert not trends.due({"updated": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).isoformat()})
    assert trends.due({"updated": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).isoformat()})


def test_memes_repeated_and_shared():
    assert "huss huss" in trends.memes_of("Huss Huss Huss 😂")
    assert "patrick patrick" in trends.memes_of("Patrick Patrick when the teacher calls")
    pool = fake_pool(4)
    feeds = fake_feeds(pool)
    for k, cid in enumerate(pool):
        feeds[cid].append(vid(900 + k, "Huss Huss Huss in class 😂", 400000, 2))
    res, _ = trends.analyze(pool, feeds, now=NOW)
    m = res["memes"][0]
    assert m["phrase"] == "huss huss" and m["wiederholung"] and m["kanaele"] == 4
    assert any("huss huss" in h for h in trends.hints(res))


def test_formats_from_video_details():
    """Julius 09.12.2026: Formate der Top-Shorts lernen (Länge, Kommentare), nur Zahlen über videos.list."""
    pool = fake_pool(6)
    feeds = fake_feeds(pool)
    lens = {"What Happens": "PT28S", "Warum": "PT45S", "This Bridge": "PT1M10S", "Der Turm": "PT1M10S"}
    calls = []

    def get(url):
        calls.append(url)
        if "/search?" in url:
            return json.dumps({"items": []}).encode()
        if "/videos?" in url:
            ids = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["id"][0].split(",")
            items = []
            for cid, vids in feeds.items():
                for v in vids:
                    if v["id"] in ids:
                        d = next(x for k, x in lens.items() if v["title"].startswith(k)) if not v["title"].startswith(("Brand", "Old")) else "PT30S"
                        items.append({"id": v["id"], "contentDetails": {"duration": d},
                                      "statistics": {"likeCount": str(v["views"] // 20), "commentCount": str(v["views"] // 200)},
                                      "snippet": {"tags": ["a", "b"], "description": "x"}})
            return json.dumps({"items": items}).encode()
        return json.dumps({"items": []}).encode()
    _, data = trends.run(pool, {}, "KEY", NOW, fetch=lambda cid: feeds[cid], get=get)
    fm = data["format"]
    assert data["kanaele"]["details"] == 24 and sum("/videos?" in u for u in calls) == 1
    assert fm["sekunden"]["top"] < fm["sekunden"]["alle"], fm["sekunden"]
    assert {g["name"] for g in fm["laengen"]} == {"21-35 s", "36-50 s", "61-90 s"}
    fs = [g["faktor"] for g in fm["laengen"]]
    assert min(fs) <= 1 <= max(fs), fs  # gegen die Shorts selbst, nicht gegen alle Videos
    assert any("Top-Shorts dauern" in h for h in data["hinweise"])
    assert all("sek" in v for v in data["top_videos"])


def test_due_runs_at_once_when_key_is_new():
    fresh = {"updated": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).isoformat(), "kanaele": {"suche": False}}
    assert not trends.due(fresh) and trends.due(fresh, key="KEY")
    fresh["kanaele"]["suche"] = True
    assert not trends.due(fresh, key="KEY")
    assert trends.seconds("PT1M5S") == 65 and trends.seconds("") is None


def test_ausreisser_against_own_channel():
    """Kleiner Kanal mit einem Hit weit über seinem eigenen Schnitt kommt in „ausreisser“, der Riesenkanal ohne Hit nicht."""
    pool = fake_pool(4)
    ids = list(pool)
    feeds = {
        ids[0]: [vid(100 + i, f"Big channel video {i}", 2000000, 2 + i) for i in range(5)],    # groß, aber gleichmäßig
        ids[1]: [vid(200, "Why Do Bridges Sing In The Wind?", 400000, 2)]
                + [vid(201 + i, f"Small video {i}", 10000, 3 + i) for i in range(4)],           # Hit ca. 40× über Kanal
        ids[2]: [vid(300 + i, f"Tiny {i}", 500, 2 + i) for i in range(2)],                       # zu wenige Videos
        ids[3]: [vid(400, "Warum knackt Eis?", 90000, 2)] + [vid(401 + i, f"Normal {i}", 9000, 3 + i) for i in range(4)],
    }
    res, _ = trends.analyze(pool, feeds, now=NOW)
    titles = [v["title"] for v in res["ausreisser"]]
    assert titles[0] == "Why Do Bridges Sing In The Wind?", titles
    assert "Warum knackt Eis?" in titles
    assert not any(t.startswith(("Big channel", "Tiny")) for t in titles)
    assert res["ausreisser"][0]["faktor_kanal"] >= 3
    assert res["top_videos"][0]["title"].startswith("Big channel")   # die normale Liste bleibt nach Aufrufen
    res["ausreisser"] = res["ausreisser"] * 3
    assert any(h.startswith("Ausreißer der Woche") for h in trends.hints(res))
