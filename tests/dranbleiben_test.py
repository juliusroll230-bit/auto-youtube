"""Der Selbst-Verbesserer: Wo schalten die Leute ab, was lernt die App daraus, wer darf die Zahlen sehen (kein Netz)."""
import datetime, json, os, sys, tempfile, time
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import store, durchblick_inbox as di, dranbleiben as dr, kanal_lernen, laeuft
from pc import anfang

store.init()
JETZT, TAG = time.time(), 86400


def kurve(punkte, n=50):
    """Aus Stützpunkten [(Anteil, Wert)] eine Kurve wie von YouTube."""
    return [[round((i + 1) / n, 3), dr._bei(punkte, (i + 1) / n)] for i in range(n)]


# --- Eine Stelle finden: 20 Sekunden, 5 Sätze, beim dritten (8 bis 12 s) gehen viele
SAETZE = [(0.0, "Was passiert hier?"), (0.2, "Es wird warm."), (0.4, "Das wiegt mehr als 40 Autos."), (0.6, "Dann geht es auf."), (0.8, "Und wieder von vorn.")]
k = kurve([(0, 1.2), (0.15, 0.9), (0.4, 0.84), (0.6, 0.62), (0.8, 0.58), (1, 0.3)])
x = dr.stelle(k, 20, SAETZE)
assert x["satz"] == "Das wiegt mehr als 40 Autos." and (x["sek"], x["bis"]) == (8, 12) and 24 <= x["verlust"] <= 28, x
assert 74 <= x["anfang"] <= 79, x                       # 0,9 von ca. 1,17 am Anfang
# gleichmäßig: keine Stelle hervorheben, der Schluss zählt nie
gleich = dr.stelle(kurve([(0, 1), (0.8, 0.8), (1, 0.2)]), 20, SAETZE)
assert "satz" not in gleich and 85 <= gleich["anfang"] <= 100, gleich
# ohne Sätze (Kugeln): alle 2 Sekunden ein Abschnitt
o = dr.stelle(k, 20, [])
assert o["satz"] == "" and 8 <= o["sek"] <= 11 and o["bis"] - o["sek"] == 2, o
# unbrauchbar: zu wenig Punkte, keine Länge, leere Kurve
assert dr.stelle(k[:5], 20, SAETZE) is None and dr.stelle(k, None, SAETZE) is None and dr.stelle([], 20, SAETZE) is None and dr.stelle([[0.1 * i, 0] for i in range(12)], 20, SAETZE) is None

# --- Lernen: Sätze mit Zahl kosten Zuschauer, erst ab 10 Videos
viele = [(k, 20, SAETZE)] * 10
r = dr.lernen(viele)
assert [y["key"] for y in r] == ["zahl"] and r[0]["faktor"] > 1.25 and r[0]["videos"] == 10 and "kosten" in r[0]["text"] and "," in r[0]["text"], r
assert dr.lernen(viele[:9]) == [] and dr.lernen([(k, 20, [])] * 20) == []
gut = kurve([(0, 1), (0.15, 0.9), (0.4, 0.6), (0.6, 0.595), (0.8, 0.4), (1, 0.3)])                 # hier hält der Satz mit der Zahl
g = dr.lernen([(gut, 20, SAETZE)] * 12)
assert next(y for y in g if y["key"] == "zahl")["faktor"] < 0.8 and "Öfter" in next(y for y in g if y["key"] == "zahl")["text"], g
assert not [y for y in dr.lernen(viele[:6] + [(gut, 20, SAETZE)] * 6) if y["key"] == "zahl"], "halb so, halb so ist keine Regel"
mit, ohne = ["a", "Es sind 7.", "Es sind 9.", "z"], ["a", "Es ist warm.", "Es ist kalt.", "z"]
assert dr.punkte(mit, r) < 0 == dr.punkte(ohne, r) and dr.punkte(mit, []) == 0 and dr.punkte(["a"], r) == 0

# --- Zugang: nur für den YouTube-Kanal, der damals freigegeben wurde
store.write("xkchannel_nische.json", {"id": "UC_nische", "title": "Size Ladder"})
store.write("xkchannel_kugeln.json", {"id": "UC_kugeln", "title": "Marble Mill"})
store.write("enchannel.json", {"id": "UC_en"})
store.save_config(analytics_client_id="cid", analytics_client_secret="geheim", analytics_token="haupt-token")
assert dr.zugang("nische") is None
dr.merken("nische", "token-nische-123456", "UC_nische")
dr.merken("kugeln", "token-kugeln-123456", "UC_kugeln")
assert dr.zugang("nische")["analytics_token"] == "token-nische-123456" and store.config()["analytics_token"] == "haupt-token"
store.write("xkchannel_kugeln.json", {"id": "UC_anderer"})
assert dr.zugang("kugeln") is None, "anderer YouTube-Kanal verbunden: alte Freigabe gilt nicht"
store.write("xkchannel_kugeln.json", {"id": "UC_kugeln"})


# --- Holen: 11 Videos vom PC, echte Satzzeiten aus der Übergabe
def pc(kanal, n, **mehr):
    for i in range(n):
        name = f"{kanal}-{i:04d}-test"
        di.store_file(name, "json", json.dumps({"datei": name, "kanal": kanal, "titel": f"Titel {kanal} {i}", **mehr}).encode())
        di.mark(name, "hochgeladen", kanal=kanal, video_id=name, hochgeladen=JETZT - (n - i) * TAG, aufrufe=1000, reif=1000)


pc("nische", 11, dauer=20.0, saetze=[[a * 20, s] for a, s in SAETZE])
pc("kugeln", 3)


class YT:
    """Attrappe: zählt Kurven, kann Fehler werfen."""
    fehler, kurven, tokens = {}, 0, set()

    @classmethod
    def analytics_summary(cls, cfg, start, end):
        cls.tokens.add(cfg["analytics_token"])
        if cfg["analytics_token"] in cls.fehler:
            raise RuntimeError(cls.fehler[cfg["analytics_token"]])
        vor = "nische" if "nische" in cfg["analytics_token"] else "kugeln"
        return {f"{vor}-{i:04d}-test": {"a_views": 100, "avg_dur": 15.0, "avg_pct": 75.0, "weiter_pct": 60.0 + i} for i in range(11)}

    @classmethod
    def retention_curve(cls, cfg, vid, start, end):
        cls.kurven += 1
        return [tuple(p) for p in k] if vid != "nische-0010-test" else []

    @staticmethod
    def is_expired(e):
        return "invalid_grant" in str(e)


je = laeuft.videos((), JETZT)
neu = dr.holen(je, YT, "2026-12-24", JETZT)
d = dr.laden()
assert YT.tokens == {"token-nische-123456", "token-kugeln-123456"} and len(d["kanaele"]["nische"]["videos"]) == 11 and d["kanaele"]["nische"]["fehler"] is None
assert [n[0] for n in neu] == ["regel:zahl:weniger"] and neu[0][1].startswith("Gelernt aus 10 Videos"), neu
vorher = YT.kurven
assert dr.holen(laeuft.videos((), JETZT), YT, "2026-12-24", JETZT + 3 * 3600) == [] and YT.kurven == vorher, "Kurven nur alle 12 Stunden, jede Regel nur einmal melden"
# Sätze und Zahlen landen auf der Seite
je = laeuft.videos((), JETZT)
assert {v["weiter"] for v in je["nische"]} >= {60.0, 70.0}
z = dr.zeigen(je, ["nische", "kugeln", "en", "haupt"])
assert len(z["stellen"]) == 6 and z["videos"] == 13 and z["bereit"] is True and z["regeln"][0]["key"] == "zahl", z["videos"]
s0 = next(s for s in z["stellen"] if s["kanal"] == "nische")
assert s0["satz"] == "Das wiegt mehr als 40 Autos." and s0["dauer"] == 20 and len(s0["kurve"]) == 30 and s0["kurve"][0] == 100 and min(s0["kurve"]) >= 0, s0
assert next(s for s in z["stellen"] if s["kanal"] == "kugeln")["satz"] == ""          # ohne Stimme: nur die Sekunde
assert {a["id"]: a["da"] for a in z["zugang"]} == {"nische": True, "kugeln": True, "en": False, "haupt": True}
assert "token" not in json.dumps(z) and "geheim" not in json.dumps(z)
b = laeuft.bauen(je, ("nische", "kugeln"), JETZT)
assert b["dran"]["videos"] == 13 and next(x for x in b["kanaele"] if x["id"] == "nische")["weiter"] == 65 and "saetze" not in json.dumps(b["top"])

# Halt nach 3 Sekunden zählt beim ersten Satz mit
h = dr.halten()
assert len(h) == 13 and all(70 <= v <= 80 for v in h.values()), h

# --- Fehler: einer hält die anderen nicht auf, abgelaufen löscht nur diese Freigabe
YT.fehler = {"token-nische-123456": "invalid_grant: Token has been expired"}
dr.holen(laeuft.videos((), JETZT), YT, "2026-12-24", JETZT + 13 * 3600)
d = dr.laden()
assert d["kanaele"]["nische"]["fehler"] == "abgelaufen" and dr.zugang("nische") is None and dr.zugang("kugeln") and len(d["kanaele"]["nische"]["videos"]) == 11
assert d["kanaele"]["kugeln"]["fehler"] is None and YT.kurven > vorher
YT.fehler = {"token-kugeln-123456": "YouTube Analytics API has not been used in project 1 before or it is disabled."}
dr.holen(laeuft.videos((), JETZT), YT, "2026-12-24", JETZT + 26 * 3600)
assert dr.laden()["kanaele"]["kugeln"]["fehler"] == "API aus" and dr.zugang("kugeln")
assert next(a for a in dr.zeigen(je, ["nische"])["zugang"] if a["id"] == "nische") == {"id": "nische", "da": False, "fehler": "abgelaufen"}

# --- Satzanfänge: echte Zeiten, Schätzung aus dem Skript, Hauptkanal mit eigenen Marken
e = dr.schaetzen(["eins zwei drei", "vier", "fünf sechs sieben acht"])
assert e[0][0] == 0 and 0 < e[1][0] < e[2][0] < 1 and dr.schaetzen([]) == []
name, sk = next((n, s) for n, s in kanal_lernen.skripte("stadt").items() if len(s.get("szenen") or []) > 4)
di.store_file(name, "json", json.dumps({"datei": name, "kanal": "stadt", "titel": sk["titel"], "laenge": 30.0}).encode())
dauer, sz = dr.plan({"name": name}, {})
assert dauer == 30.0 and len(sz) == len(anfang.saetze(sk)) and sz[0][1] == anfang.saetze(sk)[0]
assert dr.plan({"marks": [0, 0.5], "saetze": ["A.", "B."], "dauer": 12}, {}) == (12, [(0, "A."), (0.5, "B.")]) and dr.plan({"name": "gibt-es-nicht"}, {}) == (None, [])
assert dr.laenge(None, {"avg_dur": 15.0, "avg_pct": 75.0}) == 20.0 and dr.laenge(12, {}) == 12 and dr.laenge(None, {}) is None
en = [u for u in laeuft._englisch()]
assert en == [] or all("video_id" in u for u in en)
print("dranbleiben ok")
