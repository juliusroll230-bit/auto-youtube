"""Gewinner und Urteil der neuen Kanäle für die tägliche Skript-Aufgabe (seit 23.12.2026): docs/pc.json.

Die Aufgabe läuft in der Cloud und sieht die Zentrale nicht. Darum liest GitHub Actions alle 3 Stunden die öffentlichen Aufrufe,
ordnet sie den Skripten im Repo zu (gleicher Titel) und rechnet wie die Zentrale (gewinner.py). Kugeln fehlen hier, sie brauchen keine Skripte.
Den Kanal findet es selbst: Suche nach dem genauen Titel eines Skripts (Secret YT_API_KEY, höchstens einmal am Tag je Kanal).
Ohne Schlüssel bleibt die Liste, wie sie ist.
"""
import datetime as dt
import glob
import html
import json
import os
import sys
import time
import urllib.parse

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gewinner  # noqa: E402
import kanal_lernen  # noqa: E402

DATEI = os.path.join(ROOT, "docs", "pc.json")
API = "https://www.googleapis.com/youtube/v3/"
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id="
KANAELE = {"schief": ("Schiefstadt", "ps1/skripte"), "stadt": ("In this town", "pc/stadt/skripte"), "nische": ("3D-Vergleiche", "pc/vergleich/skripte"),
           "technik": ("Maschinen von innen", "pc/technik/skripte"), "durchblick": ("Durchblick", "pc/durchblick/skripte"), "hauptkanal": ("60 Sekunden Wissen in 3D", "pc/hauptkanal/skripte"), "aura": ("Held mit Superkraft", "pc/aura/skripte"),
           "reich": ("Klotz und Kohle", "ps1/lang"), "rich": ("Blocky Billions", "ps1/lang")}
SUCHE_PAUSE, STILL = 20 * 3600, 5 * 86400      # Suche höchstens einmal am Tag, neu suchen nach 5 Tagen ohne neues Video (Kanal gewechselt)


def norm(t):
    """Titel zum Vergleichen: ohne #shorts, Groß- und Kleinschreibung egal, die Suche liefert &quot; und &#39; statt der Zeichen."""
    return " ".join(html.unescape(str(t or "")).lower().replace("#shorts", "").split())


def skripte(ordner):
    """Skripte aus main und aus dem Zweig claude/skripte (der Workflow legt ihn nach SKRIPTE_EXTRA)."""
    out, extra = {}, os.environ.get("SKRIPTE_EXTRA")
    for p in sorted(q for w in (ROOT, extra) if w for q in glob.glob(os.path.join(w, ordner, "*.json"))):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            a, b = kanal_lernen.einstieg_art(d), kanal_lernen.einstieg_art(kanal_lernen.zwei.nehmen(d, "b"))      # welcher Anfang gebaut wurde, weiß nur die Zentrale
            for t in filter(None, (d.get("titel_b"), d["titel"])):      # hochgeladen wird einer der beiden (kanal_lernen.titel)
                out[norm(t)] = {"name": os.path.basename(p)[:-5], "titel": t, "familie": d.get("variante_von") or os.path.basename(p)[:-5], "einstieg": a if a == b else None}
        except (OSError, ValueError, KeyError):
            continue
    return out


def zeit(iso):
    return dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()


def suche(get, key, titel):
    """Kanal, auf dem ein Video mit genau diesem Titel liegt, oder None."""
    q = urllib.parse.urlencode({"part": "snippet", "type": "video", "maxResults": 10, "q": f'"{titel}"', "publishedAfter": "2026-12-22T00:00:00Z", "key": key})
    for x in json.loads(get(API + "search?" + q)).get("items", []):
        if norm(x["snippet"].get("title")) == norm(titel):
            return x["snippet"]["channelId"]
    return None


def aufrufe(get, key, ids):
    out = {}
    for i in range(0, len(ids), 50):
        q = urllib.parse.urlencode({"part": "statistics", "id": ",".join(ids[i:i + 50]), "key": key})
        for x in json.loads(get(API + "videos?" + q)).get("items", []):
            out[x["id"]] = int(x["statistics"].get("viewCount") or 0)
    return out


def kanal(alt, sk, get, parse, key, now, grenzen=(gewinner.AB_VIDEOS, gewinner.BIS_VIDEOS)):
    """Stand eines Kanals fortschreiben."""
    liste, cid = dict(alt.get("liste") or {}), alt.get("channel_id")
    neueste = max((v["zeit"] for v in liste.values()), default=0)
    gesucht = alt.get("gesucht") or 0
    if key and sk and now - gesucht > SUCHE_PAUSE and (not cid or now - neueste > STILL):
        gesucht = now
        offen = [s for s in sk.values() if s["name"] not in {v["name"] for v in liste.values()}]
        for s in offen[:2]:
            neu = suche(get, key, s["titel"])
            if neu:
                cid = neu
                break
    if cid:
        for v in parse(get(FEED + cid)):
            s = sk.get(norm(v["title"]))
            if s and v.get("id"):
                liste[v["id"]] = {**s, "zeit": zeit(v["published"]), "aufrufe": v["views"], "reif": (liste.get(v["id"]) or {}).get("reif")}
    if key and liste:
        for i, n in aufrufe(get, key, list(liste)).items():
            liste[i]["aufrufe"] = n
    for v in liste.values():
        if v["reif"] is None and now - v["zeit"] >= gewinner.REIF:
            v["reif"] = v["aufrufe"]
    vids = sorted(liste.values(), key=lambda v: v["zeit"])
    return {"channel_id": cid, "gesucht": gesucht, "gewinner": gewinner.aktiv(vids), "urteil": gewinner.urteil(vids, *grenzen), "liste": liste}


def main():
    import channel_feed
    key = os.environ.get("YT_API_KEY", "").strip() or None
    try:
        with open(DATEI, encoding="utf-8") as f:
            alt = json.load(f).get("kanaele") or {}
    except (OSError, ValueError):
        alt = {}
    out, now = {}, time.time()
    for k, (name, ordner) in KANAELE.items():
        try:
            out[k] = {"name": name, **kanal(alt.get(k) or {}, {t: s for t, s in skripte(ordner).items() if ordner != "ps1/lang" or s["name"].startswith(k + "-")},
                                             channel_feed.get, channel_feed.parse, key, now, gewinner.grenzen(k))}
        except Exception as e:  # noqa: BLE001  ein Kanal hält die anderen nicht auf; nie die Adresse ausgeben, sie enthält den Schlüssel
            print(name, "diesmal nicht gelesen:", type(e).__name__, getattr(e, "code", ""))
            out[k] = alt.get(k) or {"name": name, "gewinner": [], "urteil": gewinner.urteil([]), "liste": {}}
        print(name, len(out[k]["liste"]), "Videos,", len(out[k]["gewinner"]), "Gewinner,", out[k]["urteil"]["text"])
    with open(DATEI, "w", encoding="utf-8") as f:
        lernen = kanal_lernen.tabelle(kanal_lernen.auswerten({k: list(v["liste"].values()) for k, v in out.items() if k not in ("reich", "rich")}, now))
        json.dump({"stand": dt.date.today().isoformat(), "lernen": lernen, "kanaele": out}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
