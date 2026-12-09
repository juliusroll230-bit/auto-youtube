"""Gewinner-Liste für den Wissen-Kanal (Quiet Corner, seit 09.12.2026) aus dem öffentlichen RSS-Feed: docs/wissen.json.

Die tägliche Skript-Aufgabe läuft auf GitHub und sieht die Zentrale nicht. Darum liest dieser Schritt in GitHub Actions
die öffentlichen Aufrufe der neuesten Videos des Kanals (ohne API-Schlüssel), ordnet sie den Skripten in wissen/ zu
(gleicher Titel) und schreibt mit derselben Rechnung wie die Zentrale (wissen.gewinner) die Gewinner hinein.
Kanal-ID steht in docs/wissen-kanal.json ({"channel_id": "UC…"}); fehlt sie, passiert nichts.
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wissen  # noqa: E402

DOCS = os.path.join(ROOT, "docs")


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def norm(t):
    return " ".join(str(t or "").replace("#shorts", "").split()).lower()


def build(videos, stats, today):
    """videos: Feed-Einträge (id, title, views, published). stats: gemerkte Videos (der Feed zeigt nur die neuesten 15)."""
    by_title = {norm(s["title"]): s for _, s in wissen.scripts()}
    for v in videos:
        spec = by_title.get(norm(v.get("title")))
        if spec and v.get("id"):
            stats[v["id"]] = {"wissen": spec["slug"], "title": spec["title"], "views": int(v.get("views") or 0),
                              "at": str(v.get("published") or "")[:10], "short": spec.get("laenge") != "lang",
                              "art": wissen.art(spec), "nachbau": spec.get("nachbau")}
    ups = [u for u in stats.values() if u.get("at")]
    return {"stand": today.isoformat(), "gewinner": wissen.gewinner(ups, today), "videos": len(ups),
            "lernen": wissen.learn_rows(ups, today)}


def main():
    ch = load(os.path.join(DOCS, "wissen-kanal.json"), {}).get("channel_id")
    path = os.path.join(DOCS, "wissen.json")
    feed = []
    if ch:
        import channel_feed
        feed = channel_feed.parse(channel_feed.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={ch}"))
    else:   # Datei trotzdem schreiben (der Workflow fügt sie zusammen mit den anderen docs-Dateien hinzu)
        print("Keine Kanal-ID in docs/wissen-kanal.json, nur leere Liste.")
    stats = load(path, {}).get("stats") or {}
    out = build(feed, stats, dt.date.today())
    out["stats"] = stats
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{out['videos']} Wissen-Videos, {len(out['gewinner'])} Gewinner")


if __name__ == "__main__":
    main()
