"""Schreibt docs/trends.json und docs/kanalpool.json: Trend-Radar über bis zu 1.000 Kanäle (siehe trends.py).

Läuft in GitHub Actions (.github/workflows/trends.yml), gerechnet wird höchstens einmal pro Woche.
Mit dem Secret YT_API_KEY findet es jede Woche neue Kanäle, ohne liest es nur die bekannten.
Die tägliche Skript-Aufgabe liest docs/trends.json (Regel in CLAUDE.md).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import trends  # noqa: E402

DOCS = os.path.join(HERE, "..", "docs")
OUT = os.path.join(DOCS, "trends.json")
POOL = os.path.join(DOCS, "kanalpool.json")


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def main():
    old = load(OUT, {})
    key = os.environ.get("YT_API_KEY", "").strip() or None
    if not trends.due(old, key=key) and "--force" not in sys.argv:
        print("Trend-Radar ist noch frisch (einmal pro Woche), nichts zu tun.")
        return
    pool = {c["id"]: c for c in load(POOL, {}).get("kanaele", [])}
    if not key:
        print("Kein YT_API_KEY: keine neuen Kanäle, nur die bekannten lesen.")
    pool, data = trends.run(pool, old, key)
    if not data["kanaele"]["gelesen"]:
        sys.exit("Kein Kanal-Feed erreichbar, alte Dateien bleiben.")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(POOL, "w", encoding="utf-8") as f:
        json.dump({"updated": data["updated"], "anzahl": len(pool),
                   "kanaele": sorted(pool.values(), key=lambda c: -(c.get("score") or -1))}, f, ensure_ascii=False, indent=0)
    k = data["kanaele"]
    print(f"{k['gelesen']} von {k['pool']} Kanälen gelesen, {k['neu_gefunden']} neu, {k['entfernt']} entfernt,",
          data.get("videos", 0), "Videos dieser Woche")


if __name__ == "__main__":
    main()
