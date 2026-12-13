"""EN-Kanal lernt Schnitt-Rhythmus und Thumbnail-Variante wie der Hauptkanal; Clipi nimmt das Thompson-Verfahren."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["DATA_DIR"] = tempfile.mkdtemp()

import clips  # noqa: E402
import en  # noqa: E402
import learn  # noqa: E402
import store  # noqa: E402

store.init()
_, spec = next((n, s) for n, s in en.scripts() if learn.is_stadt(s))
look = en.choose_look(spec)
assert look["thumbnail"] in learn.THUMBS, look
assert "rhythmus" in look

# nur eine angenommene Thumbnail-Variante zählt
en.record("x", spec, "vid1", None, dict(look), 30.0, thumb=None)
en.record("y", spec, "vid2", None, dict(look), 30.0, thumb="B")
ups = en.load()["uploads"]
assert "thumbnail" not in ups[0]["look"]
assert ups[1]["look"]["thumbnail"] == learn.THUMBS[1]
assert {"thumbnail", "rhythmus"} <= set(en.LEARN_SHOWN)

# Clipi: Thompson statt 3 von 4, bleibt innerhalb der erlaubten Werte
opts = list(clips.LEARN_OPTIONS["laenge"])
assert clips.learn_choice("laenge", 3, scores={}) in opts
print("en lernen ok")
