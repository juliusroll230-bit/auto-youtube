"""Seite „Was läuft“: Kanäle nebeneinander, beste Videos, Treffer und Rat (kein Netz)."""
import datetime, json, os, sys, tempfile, time
os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import store, durchblick_inbox as di, laeuft

store.init()
JETZT, TAG = time.time(), 86400


def pc(kanal, n, aufrufe, start=1.0, lang=""):
    for i in range(n):
        name = f"{kanal}-{lang}{i:04d}-test"
        zeit = JETZT - (n - i + 1.9) * TAG * start
        di.store_file(name, "json", json.dumps({"datei": name, "kanal": kanal, "titel": f"Titel {kanal} {i}"}).encode())
        di.mark(name, "hochgeladen", kanal=kanal, video_id=name, hochgeladen=zeit, aufrufe=aufrufe(i), reif=aufrufe(i) if JETZT - zeit >= 2 * TAG else None)


def alt(vid, tage, views, **mehr):
    return {"video_id": vid, "title": vid, "views": views, "posted_at": datetime.datetime.fromtimestamp(JETZT - tage * TAG, datetime.timezone.utc).isoformat(), **mehr}


pc("kugeln", 25, lambda i: 21000 if i == 24 else 1500 + i * 100)      # läuft, neuestes Video ist ein Treffer
pc("schief", 22, lambda i: 100)                                      # läuft nicht
pc("nische", 31, lambda i: 700)                                      # mittelmäßig
pc("durchblick", 4, lambda i: 50)                                    # sammelt
pc("reich", 9, lambda i: 1500, start=7)                              # lange Videos: Rat schon nach 8, auch wenn das 9 Wochen dauert
pc("reichkurz", 3, lambda i: 9000)                                   # Shorts dazu, gleicher YouTube-Kanal
pc("stadt", 2, lambda i: 400)                                        # läuft ersatzweise auf dem englischen Kanal
posted = [alt(f"h{i}", 20 - i * 0.5, 800, weiter_pct=60 + i % 3) for i in range(30)] + [alt("uralt", 90, 90000), alt("lang1", 5, 3, lang=True)]
posted += [alt(f"c{i}", 6, 5, kind="clip") for i in range(3)] + [alt("k1", 5, 7, channel="clips"), alt("ohne", 0.1, 0)]
en = [alt("e1", 4, 300), alt("e_alt", 60, 9000)]
da = ("haupt", "clipi", "en", "kugeln", "schief", "nische", "durchblick", "reich")
d = laeuft.bauen(laeuft.sammeln(posted, en, JETZT, ("stadt",)), da, JETZT)
k = {x["id"]: x for x in d["kanaele"]}

assert set(k) == set(da), "nur verbundene Kanäle, Shorts und Ersatz laufen unter ihrem echten Kanal"
assert {i: k[i]["rat"] for i in da} == {"haupt": "aendern", "clipi": "sammelt", "en": "sammelt", "kugeln": "weiter", "schief": "stopp", "nische": "aendern",
                                        "durchblick": "sammelt", "reich": "weiter"}, k
assert [x["rat"] for x in d["kanaele"]] == sorted((x["rat"] for x in d["kanaele"]), key=laeuft.RANG.get) and d["kanaele"][0]["id"] == "kugeln"
assert k["reich"]["n"] == 9 and k["reich"]["mitte"] == 1500 and k["reich"]["best"]["aufrufe"] == 9000 and k["reich"]["videos"] == 12, k["reich"]
assert k["haupt"]["weiter"] == 61 and k["haupt"]["mitte"] == 800 and k["haupt"]["trend"] == 1.0 and k["haupt"]["videos"] == 32, k["haupt"]
assert k["kugeln"]["weiter"] is None and k["kugeln"]["trend"] > 1.2 and k["durchblick"]["trend"] is None
assert k["en"]["videos"] == 3 and k["clipi"]["videos"] == 4
assert k["durchblick"]["text"] == f"{k['durchblick']['n']} von 20 Videos gezählt." and all(x["text"] and "{" not in x["text"] for x in d["kanaele"])

# Treffer ab 20.000, die besten 5 nur aus den letzten 14 Tagen, alte Riesen zählen nicht
assert [t["aufrufe"] for t in d["treffer"]] == [21000] and d["treffer"][0]["kanal"] == "kugeln" and d["ziel"] == 20000
assert len(d["top"]) == 5 and d["top"][0]["aufrufe"] == 21000 and [t["aufrufe"] for t in d["top"]] == sorted((t["aufrufe"] for t in d["top"]), reverse=True)
assert {t["kanal"] for t in d["top"][1:4]} == {"reich"} and all(JETZT - t["zeit"] <= laeuft.FRISCH for t in d["top"]), d["top"]
leer = laeuft.bauen({"haupt": []}, ("haupt",), JETZT)
assert leer["treffer"] == [] and leer["naechstes"] is None and leer["top"] == [] and leer["kanaele"][0]["rat"] == "sammelt"

# Dashboard: aus der Kanalliste, höchstens alle 2 Minuten neu gerechnet
liste = [{"id": "kugeln", "youtube": True, "connected": True}, {"id": "stadt", "youtube": True, "connected": True, "ueber": "Tiny Town Tales"},
         {"id": "en", "youtube": True, "connected": True}, {"id": "technik", "youtube": True, "connected": False}, {"id": "ki", "youtube": False, "connected": True}]
z = laeuft.zeigen(liste, JETZT)
assert {x["id"] for x in z["kanaele"]} == {"kugeln", "en"} and next(x for x in z["kanaele"] if x["id"] == "en")["videos"] == 2
assert laeuft.zeigen(liste, JETZT + 60) is z and laeuft.zeigen(liste, JETZT + 200) is not z and laeuft.zeigen(liste[:1], JETZT + 201) is not z
print("laeuft ok")
