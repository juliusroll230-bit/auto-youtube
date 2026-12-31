"""Die Zahlen der Kanäle aus „Kanal hinzufügen“ werden bei jedem Statistik-Lauf neu geholt (30.12.: sie standen seit dem Verbinden still)."""
import os
import sys
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server
import store
import yt

store.init()
store.save_config(client_id="c", client_secret="s")
store.xk_set("kindheit", token="t1")
store.xk_set("kugeln", token="kaputt")
store.xk_set("stadt", token="")
store.write("xkchannel_kindheit.json", {"id": "K", "title": "Pixelkörper", "views": 1, "subscribers": 0})


def fake(cfg):
    if cfg["refresh_token"] == "kaputt":
        raise RuntimeError("weg")
    return {"id": "K", "title": "Kindheit ungekürzt", "views": 99, "subscribers": 3}


yt.channel = fake
server.refresh_xk_channels(store.config())
assert store.xk_state()["kindheit"]["channel"]["views"] == 99
assert store.xk_state()["kindheit"]["channel"]["title"] == "Kindheit ungekürzt"
assert store.read("xkchannel_stadt.json", None) is None
assert store.config()["xk"]["kugeln"]["token"] == "kaputt"          # ein Fehler trennt den Kanal nicht
print("kanal_zahlen ok")
