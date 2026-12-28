"""FOLGE=<ordner in folgen/> python rendern.py <einstellung[,einstellung]> <ziel> [breite] [proben] [faeden] [nur-zeiten]"""
import os, sys, time
ORT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ORT)
if os.environ.get("FOLGE"):                                                 # Ordner in folgen/ mit plan.py, einstellungen.py, lippen.json
    ORT = os.path.join(ORT, "folgen", os.environ["FOLGE"])
    sys.path.insert(0, ORT)
start = os.getcwd()
os.chdir(ORT)
import basis3d as B
import einstellungen as E
from plan import EINSTELLUNGEN, FPS

if "--" in sys.argv:                                                      # blender -b --python rendern.py -- <einstellung> <ziel> ...
    sys.argv = [sys.argv[0]] + sys.argv[sys.argv.index("--") + 1:]
namen, ziel = sys.argv[1].split(","), os.path.join(start, sys.argv[2])      # Blender nimmt relative Pfade sonst vom Laufwerk
br = int(sys.argv[3]) if len(sys.argv) > 3 else 720
pr = int(sys.argv[4]) if len(sys.argv) > 4 else 10
fa = int(sys.argv[5]) if len(sys.argv) > 5 else 4
nur = [float(x) for x in sys.argv[6].split(",")] if len(sys.argv) > 6 else None
os.makedirs(ziel, exist_ok=True)
for n in namen:
    a, b = next((a, b) for m, a, b in EINSTELLUNGEN if m == n)
    i0, i1 = round(a * FPS), round(b * FPS)
    if nur:
        z = [(f"{n}_{k}.jpg", (b - a) * x) for k, x in enumerate(nur)]
    else:
        z = [(f"{i:05d}.jpg", (i - i0) / FPS) for i in range(i0, i1, int(os.environ.get("SCHRITT", "1")))]
    z = [(p, t) for p, t in z if not os.path.exists(f"{ziel}/{p}")]
    if not z:
        continue
    t0 = time.time()
    s = B.neu(br, br * 16 // 9, pr, fa)
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 96
    f = getattr(E, n)()
    d = []
    for p, t in z:
        f(t)
        d.append(B.bild(f"{ziel}/teil_{p}"))
        os.replace(f"{ziel}/teil_{p}", f"{ziel}/{p}")
    print(n, "fertig", len(z), "Bilder, je", round(sum(d) / len(d), 1), "s, gesamt", round(time.time() - t0), flush=True)
