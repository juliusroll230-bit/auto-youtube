"""Viral-Note, Hook-Art, 3-Wörter-Test, Szenen-Abwechslung (contentskills, seit 28.11.2026)."""
import glob, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
import viral, learn, nische, hookcheck

S = lambda t, **kw: {"segments": [{"text": t}], **kw}  # noqa: E731
K = viral.hook_type
assert K(S("Warum bekommst du Schluckauf?")) == "Frage an dich"
assert K(S("Zähl nachts nie deine Schritte im Wald.")) == "Regel/Countdown"
assert K(S("Wenn die Bücherei schließt, geh sofort nach Hause.")) == "Regel/Countdown"
assert K(S("Fast alle glauben, Goldfische vergessen alles nach drei Sekunden.")) == "Mythos/Irrtum"
assert K(S("Welche Tür würdest du nehmen?")) == "Mitmachen/Wahl"
assert K(S("Ein Loch, zwölf Kilometer tief, mitten in Russland.")) == "Zahl/Rekord"
assert K(S("Bis heute kann niemand dieses Buch lesen.")) == "Neugier-Lücke"
assert K(S("Du bist traurig, und plötzlich sitzt ein Kloß im Hals.")) == "Mitten in der Handlung"
assert K(S("Ich finde einen Brief unter der Tür.", niche="Erzählung")) == "Ich-Moment"
assert K(S("Taucher stehen vor Stufen unter Wasser.")) == "Aussage"
assert K(S("x", laenge="lang")) is None

assert viral.first_three(S("Zwölf Kinder singen im Chor.")) is True
assert viral.first_three(S("Es gibt ein Buch, das niemand lesen kann.")) is False
assert viral.first_three(S("Taucher stehen vor Stufen unter Wasser.")) is False
assert viral.three_label(S("Warum frierst du?")) == "besteht"

same = {"segments": [{"text": "a", "szene": {"typ": "figur"}}] * 6}
assert viral.variety(same) == "gleichförmig" and viral.variety_issues(same)
mixed = {"segments": [{"text": "a", "szene": {"typ": t}} for t in ("figur", "objekt", "raetsel", "zwei", "gruppe", "figur")]}
assert viral.variety(mixed) == "abwechslungsreich"
assert viral.template_tips(mixed, [mixed] * 10) and not viral.template_tips(mixed, [same] * 10)

good = {"niche": "Erklären", "stil": "cartoon", "stimmung": "neugierig", "ende": "loop", "title": "Was passiert, wenn du nicht schläfst?",
        "frage": "Wie lange warst du schon mal wach?",
        "segments": [{"text": "Was passiert, wenn du drei Tage nicht schläfst?", "szene": {"typ": "figur", "aktion": "zittert", "objekt": "😵"}},
                     {"text": "Nach einem Tag wirst du *müde* und gereizt.", "szene": {"typ": "objekt"}},
                     {"text": "Aber dann fängt dein Gehirn an, kurz abzuschalten.", "szene": {"typ": "raetsel"}},
                     {"text": "Du siehst Dinge, die gar nicht da sind, und bekommst Angst.", "szene": {"typ": "zwei"}},
                     {"text": "Forscher nennen das *Sekundenschlaf*, er dauert ein paar Sekunden.", "szene": {"typ": "vergleich"}},
                     {"text": "Also frag dich heute Nacht noch mal:", "szene": {"typ": "figur"}}]}
g = viral.grade(good)
assert g["note"] >= 8, g
assert sum(p["weight"] for p in g["parts"]) == 100
weak = {"niche": "Erklären", "title": "Schlaf", "segments": [{"text": "Es gibt eigentlich sehr viele Dinge, die man über den Schlaf wirklich wissen sollte, heute.",
                                                             "szene": {"typ": "figur", "aktion": "steht"}}] * 3}
w = viral.grade(weak)
assert w["note"] < 6.5 and len(w["fixes"]) == 3 and any("Füllwörter" in r for r in w["rules"]), w
assert viral.bucket(g["note"]).startswith("stark") and viral.bucket(w["note"]).startswith("schwach")
assert viral.grade({**good, "laenge": "lang"}) is None

f = learn.features(good, {})
assert f["hook_art"] == "Frage an dich" and f["viral_note"].startswith("stark") and f["drei_woerter"] == "besteht"
assert f["abwechslung"] == "abwechslungsreich"
for k in ("hook_art", "viral_note", "drei_woerter", "abwechslung"):
    assert k in learn.FEATURE_NAMES

# Ladung: 8 von 10 mit derselben Hook-Art -> Tipp
batch = [S("Warum frierst du?", title=f"T{i}") for i in range(8)] + [S("Zähl nie die Schritte.", title="A"), S("Ein Loch, zwölf Kilometer tief.", title="B")]
assert any("Hook-Art" in t for t in viral.batch_tips(batch))

# Kompass nennt Hook-Art, öffentliche Zahlen gruppieren nach Hook-Art
rows = [{"key": "hook_art", "values": [{"value": "Frage an dich", "videos": 6, "rel": 1.5}, {"value": "Aussage", "videos": 6, "rel": 0.7}]}]
assert any("Hook-Art" in a for a in nische.compass(rows)["advice"])
stats = nische.public_stats([{"title": f"T{i}", "views": 100 + i} for i in range(3)],
                            {f"t{i}": S("Warum frierst du?", title=f"T{i}") for i in range(3)})
assert stats["hook_art"] and stats["hook_art"][0]["value"] == "Frage an dich"

# alle echten Skripte lassen sich benoten, ohne Fehler
n = 0
for path in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "seed", "*.json")):
    s = json.load(open(path, encoding="utf-8"))
    r = viral.grade(s)
    if r:
        assert 0 <= r["note"] <= 10 and len(r["fixes"]) <= 3, path
        n += 1
assert n > 50
print("viral ok", n, "Skripte benotet")
