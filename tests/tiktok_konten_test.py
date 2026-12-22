"""Mehrere TikTok-Konten: Quelle je Konto, Grenze 15 am Tag, Anlauf, kein Clip doppelt, nie Content-Rewards (22.12.2026)."""
import datetime as dt
import json
import os
import sys
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import store  # noqa: E402

store.init()
import clips  # noqa: E402
import durchblick_inbox as inbox  # noqa: E402
import social  # noqa: E402
import tiktok_konten as tk  # noqa: E402

ok = 0


def check(name, cond):
    global ok
    assert cond, name
    ok += 1
    print("ok", name)


NOW = store.now().replace(hour=12, minute=0, second=0, microsecond=0)
KANAELE = [{"id": "c-ig", "service": "instagram", "name": "ig"}, {"id": "t1", "service": "tiktok", "name": "Haupt"},
           {"id": "t2", "service": "tiktok", "name": "Clips"}, {"id": "t3", "service": "tiktok", "name": "Kugeln"}]


def gql(key, q, v=None):
    if "organizations" in q:
        return {"account": {"organizations": [{"id": "o"}]}}
    if "channels" in q:
        return {"channels": KANAELE}
    if "posts" in q:
        return {"posts": {"edges": [{"node": {"id": f"p{i}", "channelId": c, "channelService": "tiktok", "status": "sent",
                                              "metrics": [{"type": "views", "value": 100}]}} for i, c in enumerate(["t1", "t2", "t2"])]}}
    raise AssertionError(q)


social._gql = gql
social.buffer_connect("x" * 40)
check("alle drei Konten sind da, neue sind aus", list(tk.load()["konten"]) == ["t1", "t2", "t3"] and not any(k["on"] for k in tk.load()["konten"].values()))
check("erstes Konto bleibt das Haupt-Konto", tk.haupt_id() == "t1" and tk.load()["konten"]["t1"]["quelle"] == "shorts")


# Quellvideos: ein eigenes, eins von Content Rewards, eins ohne bestätigte Rechte
def quelle(cid, n, **extra):
    os.makedirs(clips.camp_dir(cid, "clips"), exist_ok=True)
    c = {"id": cid, "name": cid, "created_at": NOW.isoformat(), "finished_at": NOW.isoformat(), "rights": True, "status": "fertig", "keywords": "spass",
         "clips": [{"n": i, "status": "freigegeben", "title": f"{cid} {i} www.boese.de", "duration": 20} for i in range(1, n + 1)], **extra}
    clips.save(c)
    for i in range(1, n + 1):
        open(clips.clip_path(c, {"n": i}), "wb").write(b"mp4")


quelle("eigen-a", 12)
quelle("eigen-b", 12)
quelle("cr-video", 5, program="whop1")
quelle("ohne-rechte", 5, rights=False)
v = tk.vorrat(tk.load(), "clips", NOW)
check("nur eigene Clips, nie Content Rewards, nie ohne Rechte", len(v) == 24 and not any("cr-" in x["key"] or "ohne" in x["key"] for x in v))
check("reihum über die Quellvideos", {x["key"].split(":")[1] for x in v[:2]} == {"eigen-a", "eigen-b"})

for bad in (dict(per_day=16), dict(per_day=0), dict(quelle="shorts"), dict(quelle="gibtsnicht")):
    try:
        tk.set_konto("t2", **bad)
        check(f"abgelehnt: {bad}", False)
    except ValueError:
        check(f"abgelehnt: {bad}", True)

gesendet = []


def post(plat, video, text, b, ai=True):
    gesendet.append((b["channels"]["tiktok"], video, text, ai))
    return f"r{len(gesendet)}"


check("aus heißt aus", tk.run_once(NOW, post) == 0)
tk.set_konto("t1", quelle="clips", per_day=15, on=True)
tk.set_konto("t2", per_day=15, on=True)


def tag(start, stunden=24):
    n0 = len(gesendet)
    for i in range(stunden * 12):
        tk.run_once(start + dt.timedelta(minutes=5 * i), post)
    return gesendet[n0:]


heute = NOW.replace(hour=0)
t = tag(heute)
je = {k: sum(1 for g in t if g[0] == k) for k in ("t1", "t2")}
check("neue Konten: höchstens 5 am ersten Tag", je == {"t1": 5, "t2": 5})
check("kein Clip doppelt, auch nicht auf zwei Konten", len({g[1] for g in t}) == 10)
check("keine Adressen im Text, Clips nicht als KI gekennzeichnet", not any("boese.de" in g[2] or g[3] for g in t))
check("in der Zentrale als geteilt gemerkt", sum(1 for c in clips.all_campaigns() for x in c["clips"] if (x.get("shared") or {}).get("tiktok")) == 10)

# nach dem Anlauf: nie mehr als 15 in 24 Stunden
quelle("eigen-c", 60)
with store.LOCK:
    d = tk.load()
    for k in d["konten"].values():
        k["seit"] = (NOW - dt.timedelta(days=30)).isoformat()
    tk._save(d)
tag(heute + dt.timedelta(days=1), 72)
zeiten = sorted(tk._posts(tk.load(), "t2"))
meist = max(sum(1 for z in zeiten if a <= z < a + dt.timedelta(hours=24)) for a in zeiten)
check("nie mehr als 15 in 24 Stunden", 13 <= meist <= 15)
check("nur zwischen 8 und 23 Uhr", all(tk.VON <= z.hour < tk.BIS for z in zeiten))

check("social.py lässt ein übernommenes Konto in Ruhe", tk.uebernimmt("t1") and social.due("tiktok", {**social.load(), "tiktok": {**social.load()["tiktok"], "on": True}}, [], NOW) is None)

# Kugeln vom PC
os.makedirs(inbox.inbox_dir(), exist_ok=True)
for n, status in (("kugeln-0001", "hochgeladen"), ("kugeln-0002", None), ("kugeln-0003", "abgelehnt")):
    json.dump({"titel": n, "tags": ["satisfying", "marble run"], "kanal": "kugeln"}, open(os.path.join(inbox.inbox_dir(), n + ".json"), "w"))
    open(inbox.video_path(n), "wb").write(b"mp4")
    if status:
        inbox.mark(n, status, kanal="kugeln", freigegeben=1)
tk.set_konto("t3", quelle="kugeln", on=True)
gesendet.clear()
tk.run_once(NOW, post)
k = [g for g in gesendet if g[0] == "t3"]
check("Kugeln: nur geprüfte Videos vom PC", len(k) == 1 and "kugeln-0001" in k[0][1] and "#marblerun" in k[0][2])

# Fehler: Pause, nach 2 Versuchen der nächste Clip, Grenze zählt nicht gegen den Clip
inbox.mark("kugeln-0002", "geplant", kanal="kugeln", freigegeben=2)


def kaputt(*a, **k):
    raise RuntimeError("Buffer: Video kaputt")


def grenze(*a, **k):
    raise RuntimeError("Buffer: posting limit reached")


t0 = NOW + dt.timedelta(days=1)
tk.set_konto("t1", on=False), tk.set_konto("t2", on=False)
tk.run_once(t0, grenze)
check("Grenze erreicht: 6 Stunden Pause, Clip bleibt", tk.load()["fehler"] == {} and tk.naechster(tk.load(), "t3", t0) >= t0 + dt.timedelta(hours=6))
tk.run_once(t0 + dt.timedelta(hours=7), kaputt)
tk.run_once(t0 + dt.timedelta(hours=9), kaputt)
check("kaputter Clip fliegt nach 2 Versuchen raus", tk.load()["fehler"] == {"pc:kugeln-0002": 2} and tk.vorrat(tk.load(), "kugeln", t0) == [])

# neu laden: Einstellungen bleiben, neues Konto kommt dazu und ist aus
KANAELE.append({"id": "t4", "service": "tiktok", "name": "Neu"})
social.set_settings("tiktok", on=False)
social.buffer_reload()
d = tk.load()["konten"]
check("Konten neu laden", d["t3"]["quelle"] == "kugeln" and d["t3"]["on"] and not d["t4"]["on"] and social.load()["tiktok"]["on"] is False)

social.refresh_stats(force=True)
o = tk.overview(NOW)
check("Übersicht: Aufrufe je Konto, kein Schlüssel", o["konten"][1]["zahlen"] == {"posts": 2, "views": 200} and "x" * 40 not in json.dumps(o))
check("Haupt-Zahlen nur vom Haupt-Konto", len(store.read(social.STATS_FILE, {})["posts"]) == 1)
print(f"{ok} Prüfungen ok")
