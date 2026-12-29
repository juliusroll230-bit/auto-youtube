"""Fertiges Video aus den Einzelbildern, nur mit Blender (am PC gibt es weder ffmpeg noch PIL):
Leuchten, Farbe, Korn, Blitz und Stoss bei Einschlaegen, Reiss-Zoom ueber die Schnitte, Untertitel, Ton dazu.

blender -b --factory-startup --python fertig.py -- <bilder> <arbeitsordner> <aus.mp4> [teil/teile]     Teile rechnen nebeneinander, der letzte Aufruf ohne Teil setzt zusammen
blender -b --factory-startup --python fertig.py -- <bilder> <aus.jpg> <sekunde>                        ein Bild zum Ansehen"""
import math, os, sys, time
import bpy, blf, imbuf
import numpy as np
ORT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ORT)
FOLGE = os.path.join(ORT, "folgen", os.environ["FOLGE"]) if os.environ.get("FOLGE") else ORT
sys.path.insert(0, FOLGE)
import plan
from plan import ENDE, FPS, REISS, SCHLAG, U
ZAEHLER = getattr(plan, "ZAEHLER", [])
ZAEHLER_TEXT, AUS = getattr(plan, "ZAEHLER_TEXT", "MILCH *{}*/1"), getattr(plan, "AUS", [])      # Text im Schild, Zeiten ohne Schild

W, H = 1080, 1920
SCHRIFT = next(p for p in (os.path.join(ORT, *x, "DMSerifDisplay-Regular.ttf") for x in ((), ("..", "..", "fonts"), ("..", "fonts"))) if os.path.exists(p))
FARBE = {"creme": (255, 244, 222), "tuerkis": (92, 245, 228), "gold": (255, 206, 84), "koralle": (255, 138, 92)}
MITTE = 1396                                                              # Hoehe der Untertitel (Pixel von oben), ueber YouTubes Knoepfen


# ---------- Bilder laden und speichern (Zeilen von oben nach unten, Werte 0 bis 1) ----------
def laden(p):
    b = bpy.data.images.load(p)
    w, h = b.size
    x = np.empty(w * h * b.channels, np.float32)
    b.pixels.foreach_get(x)
    x = x.reshape(h, w, b.channels)[::-1, :, :3].copy()
    bpy.data.images.remove(b)
    return x if (w, h) == (W, H) else np.clip(groesse(x, H, W), 0, 1)


def speichern(x, p, guete=97):
    h, w = x.shape[:2]
    b = bpy.data.images.new("aus", w, h, alpha=False)
    y = np.ones((h, w, 4), np.float32)
    y[..., :3] = np.clip(x, 0, 1)[::-1]
    b.pixels.foreach_set(y.ravel())
    b.file_format = "JPEG"
    b.filepath_raw = p
    b.save(quality=guete)
    bpy.data.images.remove(b)


# ---------- Rechnen: alles getrennt nach Hoehe und Breite, darum schnell ----------
def _linear(n, m, a=0.0, b=None):
    """Matrix m x n: liest den Bereich a bis b (Pixel) mit m Werten, weich zwischen den Nachbarn."""
    b = n if b is None else b
    p = np.clip(a + (np.arange(m) + .5) * (b - a) / m - .5, 0, n - 1)
    i = np.minimum(p.astype(int), n - 2)
    x = np.zeros((m, n), np.float32)
    x[np.arange(m), i], x[np.arange(m), i + 1] = 1 - (p - i), p - i
    return x


def groesse(x, h, w):
    return np.einsum("ab,bcd->acd", _linear(x.shape[0], h), np.einsum("ab,cbd->cad", _linear(x.shape[1], w), x, optimize=True), optimize=True)


def _gauss(n, r):
    d = np.arange(n)[:, None] - np.arange(n)[None]
    g = np.exp(-d * d / (2.0 * r * r)).astype(np.float32)
    return g / g.sum(1, keepdims=True)


def _weich(x, r):
    """Weichzeichnen in beide Richtungen, nur nahe Nachbarn (fuer kleine Radien)."""
    k = int(math.ceil(3 * r))
    g = np.exp(-np.arange(-k, k + 1) ** 2 / (2 * r * r))
    g = (g / g.sum()).astype(np.float32)
    for achse in (0, 1):
        y = np.pad(x, [(k, k) if a == achse else (0, 0) for a in range(x.ndim)], "edge")
        n = x.shape[achse]
        x = sum(v * (y[j:j + n] if achse == 0 else y[:, j:j + n]) for j, v in enumerate(g))
    return x


def zoom(x, z, dx=0.0, dy=0.0):
    """Bild um z groesser, die Mitte bleibt (oder wandert um dx, dy Pixel)."""
    if abs(z) < 1e-3:
        return x
    for achse, n in ((0, H), (1, W)):
        b = n / (1 + z)
        p = np.clip((n - b) / 2 + (dy if achse == 0 else dx) + (np.arange(n) + .5) * b / n - .5, 0, n - 1)
        i = np.minimum(p.astype(int), n - 2)
        f = (p - i).astype(np.float32).reshape((-1, 1, 1) if achse == 0 else (1, -1, 1))[..., :1]
        f = f if x.ndim == 3 else f[..., 0]
        x = (x[i] * (1 - f) + x[i + 1] * f) if achse == 0 else (x[:, i] * (1 - f) + x[:, i + 1] * f)
    return x


_kh, _kw = H // 6, W // 6                                                 # kleines Bild fuer alles Weiche
_hoch, _breit = _linear(_kh, H), _linear(_kw, W).T
_g = {r: (_gauss(_kh, r), _gauss(_kw, r).T) for r in (3, 11, 28)}
_streif = _gauss(_kh, .9), _gauss(_kw, 30).T                              # Lichtstreifen wie bei einer Kinolinse: breit und ganz flach
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_rand = (1 - .46 * np.clip(((_xx / W - .5) / .5) ** 2 * .50 + ((_yy / H - .47) / .5) ** 2 * .72 - .22, 0, 1))[..., None]
_ky, _kx = np.mgrid[0:_kh, 0:_kw].astype(np.float32)

_mitte = (.16 + .84 * np.exp(-(((_xx / W - .5) / .42) ** 2 + ((_yy / H - .44) / .30) ** 2)))[..., None]      # Blitz: in der Mitte hell, der Rand behaelt seine Farbe

def _strahlen(hell):
    """Weiche Lichtstrahlen: die hellen Stellen laufen vom hellsten Punkt nach aussen."""
    l = hell.sum(2)
    m = l.sum()
    if m < 40:
        return np.zeros_like(hell)
    cy, cx = (l * _ky).sum() / m, (l * _kx).sum() / m
    aus, n = np.zeros_like(hell), 18
    for j in range(n):
        k = 1 - .62 * j / n
        a = np.clip(cy + (np.arange(_kh) - cy) * k, 0, _kh - 1).astype(int)
        b = np.clip(cx + (np.arange(_kw) - cx) * k, 0, _kw - 1).astype(int)
        aus += hell[a][:, b] * (1 - j / n)
    return aus * 2 / n


def stil(x, i):
    """Kino: tiefe Schatten, warmes Licht gegen kuehle Schatten, Glanz um Lichter, Lichtstrahlen, dunkler Rand, feines Korn."""
    x = np.clip(x + .35 * (x - _weich(x, 1.4)), 0, 1)                      # Schaerfe
    kl = x.reshape(_kh, 6, _kw, 6, 3).mean((1, 3))
    gross = lambda y: np.stack([_hoch @ y[..., c] @ _breit for c in range(3)], 2)
    weit = np.stack([_g[28][0] @ kl[..., c] @ _g[28][1] for c in range(3)], 2)
    x = x + .20 * (x - gross(weit))                                        # Figuren loesen sich vom Hintergrund
    hell = np.clip((kl.max(2, keepdims=True) - .68) / .32, 0, 1) ** 1.3 * kl
    gl = sum(np.stack([a @ hell[..., c] @ b for c in range(3)], 2) * np.array(f, np.float32) for (a, b), f in ((_g[3], (.20, .18, .17)), (_g[11], (.26, .17, .12)), (_g[28], (.24, .15, .11))))
    spitze = np.clip((kl.min(2, keepdims=True) - .62) / .30, 0, 1) * kl
    gl = gl + np.stack([_streif[0] @ spitze[..., c] @ _streif[1] for c in range(3)], 2) * np.array((.30, .46, .55), np.float32)
    gl = gl + _strahlen(hell) * np.array((.20, .16, .125), np.float32)
    x = 1 - (1 - np.clip(x, 0, 1)) * (1 - gross(np.clip(gl, 0, .9)))
    l = (x @ np.array((.30, .59, .11), np.float32))[..., None]
    k = l + .30 * (l * l * (3 - 2 * l) - l) - .035 * (1 - l) ** 3 * (l > 0)  # Kontrast wie Film
    x = k + (x - l) * (.94 + .16 * l)                                      # Schatten etwas ruhiger, Lichter satt
    x = x + (1 - l) ** 2 * np.array((-.030, .008, .030), np.float32) * np.clip(l * 6, 0, 1) + l * l * np.clip((1 - l) * 4, 0, 1) * np.array((.050, .016, -.034), np.float32)
    x = np.clip(x, 0, 1) * _rand + .008
    r = np.random.default_rng(i).normal(0, .157, (H // 2, W // 2)).astype(np.float32)
    return x + (np.repeat(np.repeat(r, 2, 0), 2, 1) * .026)[..., None]     # Korn


def schweben(x, t):
    """Kamera wie auf der Schulter: faehrt in jeder Einstellung langsam naeher und schwebt leicht."""
    a, b = next(((a, b) for _, a, b in plan.EINSTELLUNGEN if a <= t < b), (0, ENDE))
    u = (t - a) / max(.1, b - a)
    return zoom(x, .018 + .030 * u, 5 * math.sin(t * 1.9) + 2.5 * math.sin(t * 4.3 + 1), 6 * math.sin(t * 1.4 + 2) + 2.5 * math.sin(t * 3.7))


def reissen(x, k, n=9):
    """Bewegungs-Unschaerfe aus der Mitte heraus."""
    return sum(zoom(x, k * j / (n - 1)) for j in range(n)) / n


def wirkung(x, t):
    blitz = rand = zo = 0.0
    for a, b, r, z in SCHLAG:
        y = t - a + .5 / FPS
        if 0 <= y < .8:
            blitz += b * math.exp(-y / .075)
            rand += r * math.exp(-y / .16)
            zo += z * math.exp(-y / .13)
    for a, vor, nach, k in REISS:
        j = round((t - a) * FPS)
        if -vor <= j < 0:
            x = reissen(x, k * (vor + 1 + j) / vor)
        elif 0 <= j < nach:
            x = reissen(x, k * (nach - j) / (nach + 1))
    if zo > .002:
        x = zoom(x, zo)
    if rand > .03:                                                         # Rot nach aussen, Blau etwas weniger
        x = np.stack([zoom(x[..., 0], .014 * rand), x[..., 1], zoom(x[..., 2], .007 * rand)], 2)
    if blitz > .01:
        x = 1 - (1 - np.clip(x, 0, 1)) * (1 - np.array((.78, 1.0, .95), np.float32) * min(.95, 1.25 * blitz) * _mitte)
    return x


# ---------- Untertitel ----------
_f = blf.load(SCHRIFT)
_t = {}


def _maske(teile, gross, w, h, x0, y0):
    """Je Teil eine Maske 0 bis 1 (Schrift weiss auf leer)."""
    aus = []
    x = x0
    blf.size(_f, gross)
    blf.color(_f, 1, 1, 1, 1)
    for s, _ in teile:
        ib = imbuf.new((w, h))
        with blf.bind_imbuf(_f, ib):
            blf.position(_f, x, y0, 0)
            blf.draw_buffer(_f, s)
        p = os.path.join(TMP, f"schrift-{os.getpid()}.png")
        imbuf.write(ib, filepath=p)
        ib.free()
        b = bpy.data.images.load(p)
        y = np.empty(w * h * b.channels, np.float32)
        b.pixels.foreach_get(y)
        y = y.reshape(h, w, b.channels)[::-1]
        bpy.data.images.remove(b)
        aus.append(np.clip(y[..., 3] if y.shape[2] == 4 and y[..., 3].min() < .5 else y[..., 0], 0, 1))
        x += _breite(s)
    return aus


def _breite(s):
    return blf.dimensions(_f, s + "i")[0] - blf.dimensions(_f, "i")[0]


def text_bild(text, farbe, gross=104, breit=880):
    teile = [(s, FARBE[farbe] if i % 2 else FARBE["creme"]) for i, s in enumerate(text.split("*")) if s]
    while True:
        blf.size(_f, gross)
        b = sum(_breite(s) for s, _ in teile)
        if b <= breit:
            break
        gross -= 4
    R = 60
    w, h = int(b) + 2 * R, int(gross * 1.35) + 2 * R
    m = _maske(teile, gross, w, h, R, R + int(gross * .33))
    alle = np.clip(sum(m), 0, 1)
    dick = np.clip(_weich(alle, 3.2) * 3.2, 0, 1)
    a = np.clip(np.maximum(_weich(dick, 20) * 1.25, _weich(dick, 4) * .85), 0, .88)[..., None]
    rgb = np.ones((h, w, 3), np.float32) * (np.array((22, 6, 28), np.float32) / 255)
    vor = sum(x[..., None] * (np.array(c, np.float32) / 255) for x, (_, c) in zip(m, teile))
    al = alle[..., None]
    aus = al + a * (1 - al)
    return np.concatenate([(vor + rgb * a * (1 - al)), aus], 2)            # Farbe schon mit Deckkraft malgenommen


def untertitel(x, t):
    for a, b, text, farbe in U:
        if a <= t < b:
            if text not in _t:
                _t[text] = text_bild(text, farbe)
            y = _t[text]
            q = min(1, (t - a) / .11)
            s = .86 + .14 * (1 - (1 - q) ** 3) + .035 * math.sin(math.pi * min(1, (t - a) / .2))
            y = groesse(y, max(2, int(y.shape[0] * s)), max(2, int(y.shape[1] * s))) * (.35 + .65 * q)
            h, w = y.shape[:2]
            o, l = MITTE - h // 2, (W - w) // 2
            x[o:o + h, l:l + w] = x[o:o + h, l:l + w] * (1 - y[..., 3:]) + y[..., :3]
    return x


def zaehler(x, t):
    """Kleines Schild oben: wie viel Milch er schon hat, wie viele Sekunden schon vorbei sind. Beim Schaffen springt es kurz."""
    jetzt = [z for z in ZAEHLER if t >= z[0]]
    if not jetzt or t > ENDE - .25 or any(a <= t < b for a, b in AUS):
        return x
    ab, zahl, ja = jetzt[-1]
    s_ = ZAEHLER_TEXT.format(zahl)
    if s_ not in _t:
        y = text_bild(s_, "gold" if ja else "tuerkis", 62, 500)
        h, w = y.shape[0] - 64, y.shape[1] - 50
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = h / 2
        d = np.hypot(np.maximum(0, np.abs(xx - w / 2 + .5) - (w / 2 - r)), yy - h / 2 + .5)
        voll, rand = np.clip(r - d, 0, 1), np.clip(r - d, 0, 1) * np.clip(d - r + 6, 0, 1)
        c = np.array(FARBE["gold" if ja else "tuerkis"], np.float32) / 255
        g = np.concatenate([np.array((20, 14, 52), np.float32) / 255 * .72 * np.ones((h, w, 1), np.float32), np.full((h, w, 1), .72, np.float32)], 2) * voll[..., None]
        g = g * (1 - rand[..., None]) + np.concatenate([np.broadcast_to(c, (h, w, 3)), np.ones((h, w, 1), np.float32)], 2) * rand[..., None]
        k = y[32:32 + h, 25:25 + w]
        _t[s_] = g * (1 - k[..., 3:]) + k
    y = _t[s_]
    q = t - ab
    s = 1 + (.55 if ja else -.4) * math.exp(-q / .10) * math.cos(q * 22)
    s = min(1.6, max(.3, s))
    y = groesse(y, int(y.shape[0] * s), int(y.shape[1] * s)) * min(1, .2 + q / .10)
    h, w = y.shape[:2]
    o, l = 250 - h // 2, (W - w) // 2
    x[o:o + h, l:l + w] = x[o:o + h, l:l + w] * (1 - y[..., 3:]) + y[..., :3]
    return x


def bild(quelle, i):
    t = i / FPS
    return zaehler(untertitel(np.clip(wirkung(stil(schweben(laden(f"{quelle}/{i:05d}.jpg"), t), i), t), 0, 1), t), t)


def film(ordner, ton, aus, n):
    """Fertige Bilder und Ton mit Blenders Videoschnitt zu einem MP4 machen."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage, s.render.fps = W, H, 100, FPS
    s.view_settings.view_transform = "Standard"
    s.frame_start, s.frame_end = 1, n
    v = s.sequence_editor_create()
    v = v.strips if hasattr(v, "strips") else v.sequences
    st = v.new_image("bild", f"{ordner}/00000.jpg", 1, 1)
    for i in range(1, n):
        st.elements.append(f"{i:05d}.jpg")
    v.new_sound("ton", ton, 2, 1)
    i = s.render.image_settings
    if hasattr(i, "media_type"):
        i.media_type = "VIDEO"
    i.file_format = "FFMPEG"
    f = s.render.ffmpeg
    f.format, f.codec, f.constant_rate_factor, f.ffmpeg_preset, f.gopsize = "MPEG4", "H264", "HIGH", "GOOD", 24
    f.audio_codec, f.audio_bitrate, f.audio_mixrate = "AAC", 256, 44100
    s.render.use_file_extension = False
    s.render.filepath = aus
    bpy.ops.render.render(animation=True)
    print("Video", aus, round(os.path.getsize(aus) / 1e6, 1), "MB", flush=True)


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    quelle, zwei = os.path.abspath(A[0]), os.path.abspath(A[1])
    n = round(ENDE * FPS)
    if zwei.endswith(".jpg"):
        TMP = os.path.dirname(zwei)
        t0 = time.time()
        x = bild(quelle, round(float(A[2]) * FPS))
        speichern(x, zwei, 92)
        print("Bild", round(time.time() - t0, 1), "s")
    else:
        os.makedirs(zwei, exist_ok=True)
        TMP = zwei
        k, m = (int(x) for x in A[3].split("/")) if len(A) > 3 else (0, 1)
        t0, z = time.time(), 0
        for i in range(k, n, m):
            p = f"{zwei}/{i:05d}.jpg"
            if not os.path.exists(p):
                speichern(bild(quelle, i), p + ".teil")
                os.replace(p + ".teil", p)
                z += 1
        print("Teil", k, z, "Bilder in", round(time.time() - t0), "s", flush=True)
        if len(A) <= 3:
            film(zwei, os.path.join(FOLGE, "mix.ogg"), os.path.abspath(A[2]), n)
