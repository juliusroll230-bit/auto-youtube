"""Gewinner ab 10.000 Aufrufen und Urteil nach 20 bis 30 Videos (gewinner.py), dazu der öffentliche Stand docs/pc.json (kein Netz)."""
import json, os, sys, tempfile
os.environ["DATA_DIR"] = tempfile.mkdtemp()
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import store
store.init()
import durchblick_inbox as di
import gewinner as g

TAG = 86400


def v(name, aufrufe, zeit=0, reif="gleich", fam=None):
    return {"name": name, "titel": name, "familie": fam or name, "zeit": zeit, "aufrufe": aufrufe, "reif": aufrufe if reif == "gleich" else reif}


# Familie: Mühle bei den Kugeln (auch bei den ersten Videos ohne „art“), „variante_von“ bei Skripten
assert [g.familie(f"kugeln-{n:04d}", {}) for n in (1, 2, 3, 6)] == ["kranz", "sicheln", "duell", "kranz"]
assert g.familie("kugeln-0002", {"art": "duell"}) == "duell" and g.familie("schief-0009-x", {"variante_von": "schief-0002-y"}) == "schief-0002-y"
assert g.familie("stadt-0001-x", None) == "stadt-0001-x"
sys.path.insert(0, os.path.join(ROOT, "pc", "kugeln"))
import simulation
assert g.MUEHLEN == tuple(simulation.PLAN), "dieselbe Reihenfolge wie beim Bauen"
print("familie ok")

# Gewinner: ab 10.000, beste zuerst, höchstens drei
assert g.aktiv([]) == [] and g.aktiv([v("a", 9_999)]) == []
a = g.aktiv([v("a", 12_000), v("b", 50_000), v("b2", 800, 1, fam="b"), v("c", 300)])
assert [(x["familie"], x["aufrufe"], x["varianten"]) for x in a] == [("b", 50_000, 1), ("a", 12_000, 0)], a
assert len(g.aktiv([v(str(i), 20_000 + i) for i in range(6)])) == 3
# ausgelaufen erst, wenn acht Varianten nach dem Gewinner alle schwach laufen; gute oder wenige Varianten halten sie am Leben
rest = [v(f"r{i}", 400, i) for i in range(5)]
schwach = [v(f"s{i}", 200, 10 + i, fam="top") for i in range(8)]
top = v("top", 30_000, 5)
assert g.aktiv([top, *rest, *schwach]) == []
assert g.aktiv([top, *rest, *schwach[:7]]) and g.aktiv([top, *rest, *[{**x, "reif": 2_500} for x in schwach]])
assert g.aktiv([top, *rest, *schwach[:7], {**schwach[7], "reif": None}]), "zu junge Videos zählen noch nicht"
neu = v("neu", 45_000, 99, fam="top")
assert g.aktiv([top, *rest, *schwach, neu])[0]["name"] == "neu", "eine Variante, die selbst durchstartet, startet die Familie neu"
print("gewinner ok")

# Urteil: vor 20 Videos keins, bei 30 das letzte; ein Gewinner heißt sofort „läuft“
u = lambda n, auf, **k: g.urteil([v(str(i), auf, i) for i in range(n)], **k)["stand"]
assert [u(0, 0), u(19, 50), u(20, 50), u(20, 500), u(29, 500), u(30, 500), u(20, 1_500)] == ["sammelt", "sammelt", "laeuft_nicht", "mittel", "mittel", "mittel", "laeuft"]
assert "Noch offen" in g.urteil([v(str(i), 500) for i in range(25)])["text"] and "Mittelmäßig" in g.urteil([v(str(i), 500) for i in range(30)])["text"]
assert g.urteil([v("a", 11_000)])["stand"] == "laeuft" and g.urteil([v(str(i), 50, reif=None) for i in range(40)])["stand"] == "sammelt"
assert "5.000 Aufrufe" in g.urteil([v("a", 5_000)] * 20)["text"]
print("urteil ok")

# Messen: Aufrufe landen beim Video, die Zahl nach 2 Tagen bleibt fest, jede Neuigkeit kommt einmal, ein Fehler hält die anderen nicht auf
jetzt = 1_800_000_000
for n, kanal, extra in (("schief-0001-a", "schief", {}), ("schief-0002-b", "schief", {"variante_von": "schief-0001-a"}), ("stadt-0001-c", "stadt", {})):
    di.store_file(n, "json", json.dumps({"titel": "Titel " + n[-1], "kanal": kanal, **extra}).encode())
    di.mark(n, "hochgeladen", kanal=kanal, video_id="id-" + n[-1], hochgeladen=jetzt - 3 * TAG if n[-1] != "b" else jetzt - 3600)
di.mark("schief-0003-d", "geplant", kanal="schief", zeit=jetzt)
zahlen = {"id-a": 700, "id-b": 40}


def stats(kanal, ids):
    if kanal == "stadt":
        raise RuntimeError("kein Zugang")
    assert ids == ["id-a", "id-b"], ids
    return {i: zahlen[i] for i in ids}


assert g.messen(stats, jetzt) == []
a, b = di.state_of("schief-0001-a"), di.state_of("schief-0002-b")
assert (a["aufrufe"], a["reif"]) == (700, 700) and b["aufrufe"] == 40 and b.get("reif") is None and "aufrufe" not in di.state_of("stadt-0001-c")
zahlen["id-a"] = 12_345
neu = g.messen(stats, jetzt + 3600)
assert len(neu) == 1 and "Schiefstadt" in neu[0][1] and "Titel a" in neu[0][1] and "12.345" in neu[0][1], neu
assert di.state_of("schief-0001-a")["reif"] == 700 and g.messen(stats, jetzt + 7200) == []
o = {k["id"]: k for k in di.overview()["kanaele"]}
assert o["schief"]["gewinner"][0]["familie"] == "schief-0001-a" and o["schief"]["gewinner"][0]["varianten"] == 1 and o["schief"]["urteil"]["stand"] == "laeuft"
assert o["stadt"]["gewinner"] == [] and "schief" not in di.stand(), "der PC baut Schiefstadt nicht"
# Ab 20.000 Aufrufen: einmal melden, dass die Nische auf TikTok weitergeht (Julius 24.12.2026)
zahlen["id-a"] = 20_000
neu = g.messen(stats, jetzt + 10_800)
assert [k for k, _ in neu] == ["tiktok:id-a"] and "20.000" in neu[0][1] and "über 1 Minute" in neu[0][1] and g.messen(stats, jetzt + 14_400) == [], neu
assert g.tiktok("x", [{"id": "1", "titel": "t", "aufrufe": 19_999}]) == []
print("messen ok")

# docs/pc.json: findet den Kanal über den genauen Titel, zählt nur Videos mit Skript, rechnet wie die Zentrale, sucht höchstens einmal am Tag
import pc_feed as pf
assert pf.norm("Wer hat „Omas“ Tür? &quot;Ja&quot; &#39;s #Shorts") == pf.norm("wer hat „Omas“ tür? \"ja\" 's")
sk = {pf.norm("Hier fällt alles 🎈"): {"name": "schief-0001-a", "titel": "Hier fällt alles 🎈", "familie": "schief-0001-a"}}
rufe = []


def netz(url):
    rufe.append(url.split("?")[0].rsplit("/", 1)[-1])
    if "search?" in url:
        return json.dumps({"items": [{"snippet": {"title": "Hier fällt alles anders", "channelId": "UCfalsch"}}, {"snippet": {"title": "Hier fällt  alles 🎈 #Shorts", "channelId": "UCrichtig"}}]})
    if "videos?" in url:
        return json.dumps({"items": [{"id": "v1", "statistics": {"viewCount": "15000"}}]})
    assert url.endswith("UCrichtig"), url
    return "feed"


lies = lambda _: [{"id": "v1", "title": "Hier fällt alles 🎈", "published": "2027-01-10T10:00:00+00:00", "views": 10}, {"id": "v2", "title": "Fremd", "published": "2027-01-10T10:00:00Z", "views": 99}]
t0 = pf.zeit("2027-01-13T10:00:00Z")
s = pf.kanal({}, sk, netz, lies, "KEY", t0)
assert s["channel_id"] == "UCrichtig" and list(s["liste"]) == ["v1"] and s["liste"]["v1"]["aufrufe"] == 15000 and s["gewinner"][0]["familie"] == "schief-0001-a", s
rufe.clear()
s2 = pf.kanal(s, sk, netz, lies, "KEY", t0 + 3 * 3600)
assert "search" not in rufe and s2["liste"]["v1"]["reif"] == 15000 and "KEY" not in json.dumps(s2)
rufe.clear()
assert pf.kanal({}, sk, netz, lies, None, t0)["liste"] == {} and rufe == [], "ohne Schlüssel keine Abfrage"
rufe.clear(); pf.kanal({"gesucht": t0 - 3600}, sk, netz, lies, "KEY", t0)
assert rufe == [], "nach einer erfolglosen Suche erst am nächsten Tag wieder"
assert len(pf.skripte("ps1/skripte")) >= 10
json.load(open(pf.DATEI, encoding="utf-8"))
# Lange Videos kommen nur einmal pro Woche: Urteil schon nach 8, endgültig nach 12
import gewinner as g
assert g.grenzen("reich") == g.grenzen("rich") == (8, 12) and g.grenzen("schief") == (g.AB_VIDEOS, g.BIS_VIDEOS) == (20, 30)
print("gewinner_test ok")
