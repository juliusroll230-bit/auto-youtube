"""Figuren im Held-Look. Vorn ist -Y, oben Z. Arme und Beine finden ihr Ziel selbst (zwei Gelenke)."""
import math

import bpy
from mathutils import Matrix, Vector

import netz as N
from netz import V, ding, klotz, kugel, leer, stoff, straehne

R = math.radians


def _dreh(d, ref=V((1, 0, 0))):
    """Drehung, die -Z auf d legt und X möglichst bei ref lässt."""
    z = (-V(d)).normalized()
    x = ref - z * ref.dot(z)
    x = x.normalized() if x.length > 1e-3 else V((0, 0, 1)).cross(z).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_quaternion()


def _knick(S, T, a, b, pol):
    """Gelenkpunkt zwischen S und T."""
    d = T - S
    l = max(abs(a - b) + 1e-3, min(a + b - 1e-3, d.length))
    n = d.normalized()
    x = (a * a - b * b + l * l) / (2 * l)
    h = math.sqrt(max(0, a * a - x * x))
    p = pol - n * pol.dot(n)
    p = p.normalized() if p.length > 1e-4 else V((0, 1, 0))
    return S + n * x + p * h, S + n * l


class Gesicht:
    """Augen mit Lidern, Brauen, Mund auf der flachen Vorderseite."""

    def __init__(self, kopf, y, a):
        self.y, self.a = y, a
        self.augen = []
        haut = a["_haut"]
        r = a.get("auge", 0.092)
        self.r = r
        weiss = stoff("#f4f1ea", rau=0.25, fleck=0.02, glanz=0.6)
        iris = N.licht_stoff(a["iris"], 0.35, "iris") if a.get("irisglut") else stoff(a.get("iris", "#4a2f1c"), rau=0.2, fleck=0.2, glanz=1.0)
        self.irisstoff = stoff(a.get("iris", "#4a2f1c"), rau=0.2, fleck=0.15, glanz=1.0, leucht=0.001, name="iris-" + a["name"])
        for v in (-1, 1):
            e = leer("auge", kopf, (v * a.get("augenab", 0.155), y + 0.012, a.get("augenh", 0.02)))
            e.scale = (a.get("augenb", 1.12), 0.34, 1.0)
            ding(kugel(r, 28), weiss, e)
            blick = leer("blick", e)
            ding(N.kappe(r * 1.012, a.get("irisw", 33)), self.irisstoff, blick)
            ding(N.kappe(r * 1.022, a.get("irisw", 33) * 0.52, ringe=5), stoff("#08080c", rau=0.1, glanz=1.0), blick)
            gl = ding(N.kappe(r * 1.034, 7.5, ringe=3), N.licht_stoff("#ffffff", 2.2, "glanzpunkt"), e, dreh=(-19, 0, 16))
            oben = leer("lid", e)
            ding(N.kappe(r * 1.075, 90), haut, oben, dreh=(-90, 0, 0))
            rand = ding(N.straehne([V((math.cos(w) * r * 1.09, -math.sin(w) * r * 1.09, 0.0)) for w in [math.pi * i / 8 for i in range(9)]], 0.020, 0.024, rillen=0, tief=0, spitz=.5, anfang=.5),
                        stoff(a.get("wimper", "#1a1216"), rau=0.6), oben)
            unten = leer("lid2", e)
            ding(N.kappe(r * 1.06, 90), haut, unten, dreh=(90, 0, 0))
            self.augen.append((blick, oben, unten, e))
        bs = stoff(a.get("braue", a.get("haarfarbe", "#2b1a12")), "haar", rau=0.6)
        self.brauen = []
        for v in (-1, 1):
            d = a.get("brauendick", 0.036)
            b = ding(straehne([(-0.105 * v, 0, -0.012), (-0.03 * v, -0.012, 0.012), (0.06 * v, -0.008, 0.014), (0.125 * v, 0.012, -0.014)], d * 1.5, d, rillen=3, tief=.1, spitz=.35, anfang=.8), bs, kopf)
            self.brauen.append((b, v))
        self.mund_o = {}
        for n, st in (("dunkel", stoff("#2a0a10", rau=0.7, fleck=0)), ("zunge", stoff("#d8505c", rau=0.35, fleck=0.05, glanz=0.4)), ("zahn", stoff("#fbf8ef", rau=0.2, fleck=0.01, glanz=0.7)),
                      ("lippe", stoff(a.get("lippe", "#7c3b34"), rau=0.5, fleck=0.03))):
            m = bpy.data.meshes.new(n)
            self.mund_o[n] = ding(m, st, kopf, (0, y, a.get("mundh", -0.17)))
        self.stand = None

    def setzen(self, lid=(0, 0), unterlid=-60, blick=(0, 0), braue=(0, 0), brauez=(0, 0), mund=(0.13, 0.02, 0.0), schief=0.0, zaehne=0.0, glut=0.0):
        """lid: Grad je Auge (0 = halb zu, 45 = offen, -70 = zu). mund: (halbe Breite, Lächeln, Öffnung)."""
        for i, (b, o, u, e) in enumerate(self.augen):
            b.rotation_euler = (R(blick[1]), 0, R(blick[0]))
            o.rotation_euler = (R(-lid[i]), 0, 0)
            u.rotation_euler = (R(-unterlid if not isinstance(unterlid, tuple) else -unterlid[i]), 0, 0)
        for i, (b, v) in enumerate(self.brauen):
            b.location = (v * self.a.get("augenab", 0.155) * 1.03, self.y - 0.012, self.a.get("augenh", 0.02) + self.r * 1.28 + brauez[i])
            b.rotation_euler = (0, R(-v * braue[i]), 0)
        bs = next(n for n in self.irisstoff.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Emission Strength"].default_value = glut
        key = (tuple(mund), schief, zaehne)
        if key != self.stand:
            self.stand = key
            self._mund(*mund, schief, zaehne)

    def _mund(self, w, s, o, schief, zaehne):
        n = 28
        xs = [-1 + 2 * i / n for i in range(n + 1)]
        rund = lambda x: math.sqrt(max(0, 1 - abs(x) ** 2.6))
        ob = [s * x * x + schief * x + 0.10 * o * rund(x) for x in xs]
        un = [ob_ - (0.016 + o) * rund(x) - 0.002 for ob_, x in zip(ob, xs)]
        dick = max(0.011, 0.014)

        def band(a, b, y):
            ps = [(w * x, y, p) for x, p in zip(xs, a)] + [(w * x, y, p) for x, p in zip(xs, b)]
            m = n + 1
            return ps, [(i, i + m, i + m + 1, i + 1) for i in range(n)]
        self._neu("lippe", *band([p + dick * (0.4 + .6 * rund(x)) for p, x in zip(ob, xs)], [p - dick * (0.4 + .6 * rund(x)) for p, x in zip(un, xs)], -0.004))
        self._neu("dunkel", *band(ob, un, -0.008))
        if o > 0.03:
            z = [min(ob_ - 0.05 * o, max(u + 0.25 * o * rund(x), -9)) for ob_, u, x in zip(ob, un, xs)]
            zz = [u + 0.40 * o * max(0, 1 - (x / 0.72) ** 2) ** 0.5 if abs(x) < 0.72 else u for u, x in zip(un, xs)]
            self._neu("zunge", *band(zz, un, -0.012))
        else:
            self._neu("zunge", [], [])
        if zaehne and o > 0.03:
            ps, fs = [], []
            zahl = 6
            for hoch in (0, 1):
                for i in range(zahl):
                    x0, x1 = -0.9 + 1.8 * i / zahl + 0.012, -0.9 + 1.8 * (i + 1) / zahl - 0.012
                    if hoch and zaehne < 2:
                        continue
                    xr = [x0 + (x1 - x0) * j / 4 for j in range(5)]
                    k = len(ps)
                    for x in xr:
                        a = s * x * x + schief * x + 0.10 * o * rund(x)
                        u = a - (0.016 + o) * rund(x)
                        la = (0.30 if i in (2, 3) else 0.24) * o
                        if hoch:
                            ps += [(w * x, -0.016, u + 0.16 * o), (w * x, -0.016, u + 0.004)]
                        else:
                            ps += [(w * x, -0.016, a - 0.004), (w * x, -0.016, max(u + .004, a - la))]
                    fs += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(4)]
            self._neu("zahn", ps, fs)
        else:
            self._neu("zahn", [], [])

    def _neu(self, n, ps, fs):
        m = self.mund_o[n].data
        m.clear_geometry()
        m.from_pydata(ps, [], fs)
        m.update()


HAND = {"locker": ((18, 22), (22, 26), (26, 30), (30, 34), 12), "faust": ((82, 92), (84, 94), (86, 94), (88, 94), 46), "halten": ((50, 55), (52, 55), (54, 56), (56, 58), 20),
        "zeig": ((0, 2), (84, 94), (86, 94), (88, 94), 50), "flach": ((4, 4), (4, 4), (4, 4), (4, 4), 5), "krall": ((26, 48), (24, 48), (26, 48), (30, 48), 10)}


class Hand:
    """Handfläche zeigt nach innen (bei v=1 nach -X), Finger nach unten."""

    def __init__(self, eltern, v, haut, mass=1.0):
        self.w = leer("hand", eltern)
        self.w.scale = (mass,) * 3
        self.v = v
        ding(klotz(0.115, 0.205, 0.19, 0.42), haut, self.w, (0, 0, -0.075))
        self.f = []
        for i, (y, l) in enumerate(((-0.078, 0.098), (-0.026, 0.108), (0.026, 0.102), (0.076, 0.086))):
            a = leer("f", self.w, (0, y, -0.150))
            ding(klotz(0.060, 0.052, l, 0.48, arc=3, flach=2), haut, a, (0, 0, -l / 2 + 0.012))
            b = leer("g", a, (0, 0, -l + 0.022))
            ding(klotz(0.055, 0.049, l * 0.92, 0.48, arc=3, flach=2), haut, b, (0, 0, -l * 0.46 + 0.012))
            self.f.append((a, b))
        self.d = leer("daumen", self.w, (-v * 0.02, -0.095, -0.045), (0, 0, 0))
        ding(klotz(0.062, 0.062, 0.15, 0.48, arc=3, flach=2), haut, self.d, (0, 0, -0.06))
        self.setzen("locker")

    def setzen(self, art):
        h = HAND[art] if isinstance(art, str) else art
        for (a, b), (x, y) in zip(self.f, h[:4]):
            a.rotation_euler, b.rotation_euler = (0, R(self.v * x), 0), (0, R(self.v * y), 0)
        self.d.rotation_euler = (R(-38 + h[4] * .5), R(self.v * h[4]), 0)


class Puppe:
    def __init__(self, name, **a):
        self.a = a
        a["name"] = name
        g = a.get("mass", 1.0)
        self.b = a.get("breit", 1.0)
        haut = a["_haut"] = stoff(a.get("haut", "#e2a67c"), rau=0.42, fleck=0.05, haut=0.12, glanz=0.12)
        self.wurzel = leer(name)
        self.wurzel.scale = (g,) * 3
        B = self.b
        self.bein, self.arm = a.get("bein", 0.94), a.get("arm", 0.37)
        self.huefte = leer("huefte", self.wurzel, (0, 0, self.bein))
        self.rumpf = leer("rumpf", self.huefte)
        ob = a["oben"]
        self.tb, self.tt, self.th = 0.80 * B, a.get("tief", 0.46), a.get("rumpfh", 0.80)
        bauch = a.get("bauch", 0.0)
        form = lambda p: V((p.x * (1.0 - 0.10 * (0.4 - p.z / self.th) + 0.0), p.y - bauch * max(0, math.cos((p.z + .12) * 3.2)) * (1 if p.y < 0 else 0), p.z))
        ding(klotz(self.tb, self.tt, self.th, 0.36, form, arc=5, flach=8), ob, self.rumpf, (0, 0, self.th / 2))
        ho = a["hose"]
        ding(klotz(self.tb * 0.90, self.tt * 0.95, 0.26, 0.40), ho, self.rumpf, (0, 0, 0.02))
        # Beine
        self.beine = {}
        bd = a.get("beind", 0.31)
        for s, v in (("l", -1), ("r", 1)):
            o1 = ding(klotz(bd, bd, self.bein * 0.5 + 0.12, 0.36), ho, self.huefte)
            o2 = ding(klotz(bd * 0.94, bd * 0.94, self.bein * 0.5 + 0.02, 0.36), a.get("socke") or ho, self.huefte)
            for o, l in ((o1, self.bein * 0.5), (o2, self.bein * 0.5)):
                o.data.transform(Matrix.Translation((0, 0, -l / 2)))
            fuss = leer("fuss", self.wurzel)
            sch = a.get("schuh", "#f1ede4")
            fs = lambda p: V((p.x * (1.06 if p.y < 0 else 0.94), p.y, p.z * (0.72 if p.y < -0.05 else 1.0) - (0.018 if p.y < -0.05 else 0)))
            ding(klotz(bd * 1.02, bd * 1.62, 0.20, 0.42, fs), stoff(sch, "leder", rau=0.45, fleck=0.04), fuss, (0, -0.075, 0.115))
            ding(klotz(bd * 1.10, bd * 1.70, 0.07, 0.45), stoff(a.get("sohle", "#ffffff"), rau=0.6, fleck=0.03), fuss, (0, -0.078, 0.035))
            self.beine[s] = (o1, o2, fuss, v)
        # Arme
        self.arme, self.haende = {}, {}
        ad = a.get("armd", 0.255)
        self.schulter = {}
        for s, v in (("l", -1), ("r", 1)):
            u = ding(klotz(ad, ad, self.arm + 0.14, 0.42), a.get("aermel", ob), self.rumpf)
            u.data.transform(Matrix.Translation((0, 0, -self.arm / 2)))
            w = ding(klotz(ad * 0.93, ad * 0.93, self.arm + 0.08, 0.40), a.get("unterarm") or a.get("aermel", ob), self.rumpf)
            w.data.transform(Matrix.Translation((0, 0, -self.arm / 2 + 0.01)))
            if a.get("buendchen"):
                ding(klotz(ad * 1.02, ad * 1.02, 0.09, 0.4), a["buendchen"], w, (0, 0, -self.arm + 0.02))
            h = Hand(w, v, haut, ad / 0.255 * 0.98)
            h.w.location = (0, 0, -self.arm - 0.015)
            self.haende[s] = h
            self.arme[s] = (u, w, v)
            self.schulter[s] = V((v * (self.tb / 2 + ad * 0.40), 0, self.th - ad * 0.52))
        # Kopf
        kb, kt, kh = a.get("kopf", (0.72, 0.64, 0.66))
        self.kb, self.kt, self.kh = kb, kt, kh
        self.hals = leer("hals", self.rumpf, (0, a.get("halsv", 0), self.th))
        ding(N.rohr(0.15, 0.14, 0.22), a.get("halsstoff", haut), self.hals, (0, 0, -0.08))
        self.kopf = leer("kopf", self.hals, (0, 0, a.get("halsl", 0.05) + kh / 2))
        kf = a.get("kopfform") or (lambda p: V((p.x * (1 - 0.07 * max(0, -p.z / kh * 2 - .2)), p.y, p.z)))
        ding(klotz(kb, kt, kh, 0.40, kf, arc=6, flach=8), haut, self.kopf)
        for v in (-1, 1):
            if a.get("ohren", True):
                ding(klotz(0.07, 0.15, 0.19, 0.48), haut, self.kopf, (v * (kb / 2 + 0.005), 0.02, 0.0))
        if a.get("nase"):
            ding(klotz(*a["nase"], 0.48), haut, self.kopf, (0, -kt / 2 - 0.01, a.get("nasez", -0.055)))
        self.g = Gesicht(self.kopf, -kt / 2 - 0.002, a)
        self.pose()

    def pose(self, ort=(0, 0, 0), dreh=0.0, hoch=0.0, neig=(0, 0, 0), kopf=(0, 0, 0), l=None, r=None, polr=None, poll=None, fl=None, fr=None, handl="locker", handr="locker", hdl=(0, 0, 0), hdr=(0, 0, 0), fussdreh=(0, 0), kniepol=None):
        """l/r: Ziel der Handgelenke im Rumpf-Raum, fl/fr: Ziel der Füße im Wurzel-Raum."""
        self.wurzel.location, self.wurzel.rotation_euler = ort, (0, 0, R(dreh))
        self.huefte.location = (0, 0, self.bein + hoch)
        self.rumpf.rotation_euler = [R(w) for w in neig]
        self.kopf.rotation_euler = [R(w) for w in kopf]
        for s, z, pol, h, hd in (("l", l, poll, handl, hdl), ("r", r, polr, handr, hdr)):
            u, w, v = self.arme[s]
            S = self.schulter[s]
            z = V(z) if z else S + V((v * 0.10, -0.06, -self.arm * 1.93))
            E, T = _knick(S, z, self.arm, self.arm, V(pol) if pol else V((v * 0.35, 1.0, -0.1)))
            u.location, w.location = S, E
            for o, d in ((u, E - S), (w, T - E)):
                o.rotation_mode = "QUATERNION"
                o.rotation_quaternion = _dreh(d)
            self.haende[s].setzen(h)
            self.haende[s].w.rotation_euler = [R(x) for x in hd]
        for i, (s, z) in enumerate((("l", fl), ("r", fr))):
            o1, o2, fuss, v = self.beine[s]
            S = V((v * self.tb * 0.24, 0, 0))
            z = V(z) if z else V((v * self.tb * 0.29, 0.0, 0.0))
            fuss.location = z
            fuss.rotation_euler = (R(fussdreh[0]), 0, R(v * 9 + fussdreh[1]))
            T = z + V((0, 0, 0.13)) - V(self.huefte.location)
            E, T = _knick(S, T, self.bein * 0.5, self.bein * 0.5, V(kniepol) if kniepol else V((v * 0.12, -1, 0)))
            o1.location, o2.location = S, E
            for o, d in ((o1, E - S), (o2, T - E)):
                o.rotation_mode = "QUATERNION"
                o.rotation_quaternion = _dreh(d)

    def lauf(self, t, tempo=1.0, weit=0.42, hoch=0.24, **w):
        """Schrittziele für die Füße, t in Sekunden."""
        def fuss(ph, v):
            c = (t * tempo + ph) % 1.0
            if c < 0.5:
                y, z = -weit + 2 * weit * c * 2, 0.0
            else:
                u = (c - 0.5) * 2
                y, z = weit - 2 * weit * u, hoch * math.sin(math.pi * u)
            return (v * self.tb * 0.2, y, z)
        return dict(fl=fuss(0, -1), fr=fuss(0.5, 1), hoch=-0.05 + 0.035 * math.cos(4 * math.pi * (t * tempo + .12)), **w)


# ---------- Haare ----------
def haar_held(kopf, kb, kt, kh, farbe="#1d2447", streif="#22d3c5"):
    st, bl = stoff(farbe, "haar", rau=0.36, fleck=0.10, glanz=0.25), stoff(streif, "haar", rau=0.34, fleck=0.10, glanz=0.25, leucht=0.12)
    t = [ding(klotz(kb * 1.07, kt * 0.98, kh * 0.74, 0.42), st, kopf, (0, 0.045, kh * 0.20))]
    x0, z0 = kb / 2, kh / 2
    rnd = N.zufall(5)
    # Hinterkopf und Seiten
    for ring, (za, zb, br) in enumerate(((0.24, -0.20, 0.23), (0.34, 0.02, 0.24))):
        for i in range(9):
            w = R(-22 + i * 224 / 8 + 7 * ring)
            c, s = math.cos(w), math.sin(w)
            r1 = V((c * x0 * 0.86, s * kt / 2 * 0.86 + 0.03, za))
            r2 = V((c * x0 * 1.17, s * kt / 2 * 1.20 + 0.03, (za + zb) / 2 + .02))
            r3 = V((c * x0 * (1.10 + .10 * rnd.random()), s * kt / 2 * (1.16 + .12 * rnd.random()) + 0.05, zb - 0.05 * rnd.random() + (.06 if i in (0, 8) else 0)))
            t.append(ding(straehne([r1, r2, r3], br, 0.12, oben=(c, s, 0.2), rillen=3), st, kopf))
    # Oben: große Welle von links nach rechts und nach oben
    for i, (y, hoch, lang, br) in enumerate(((0.26, 0.17, 0.42, .26), (0.15, 0.23, 0.48, .26), (0.04, 0.27, 0.50, .25), (-0.08, 0.28, 0.50, .24), (-0.19, 0.25, 0.47, .22))):
        t.append(ding(straehne([(-0.30, y + .03, z0 - 0.02), (-0.20, y, z0 + hoch * 0.80), (0.04, y - 0.015, z0 + hoch * 1.02), (0.26, y - 0.01, z0 + hoch * 0.72), (lang, y + 0.01, z0 + hoch * 0.35 + .04 * (i % 2))], br, 0.19, oben=(-0.3, 0, 1), rillen=4, voll=.4), st, kopf))
    # Vorn: Strähnen in die Stirn
    y = -kt / 2
    for (a, b, c, d, br, m) in (
            ((-0.26, y + .10, z0 - .02), (-0.20, y - .07, z0 + .14), (0.02, y - .13, z0 + .19), (0.30, y - .07, z0 + .06), .20, st),
            ((-0.16, y + .10, z0 + .02), (-0.02, y - .10, z0 + .16), (0.18, y - .13, z0 + .08), (0.33, y - .06, z0 - .13), .17, bl),
            ((-0.24, y + .08, z0 - .02), (-0.13, y - .09, z0 + .08), (0.03, y - .12, z0 + .03), (0.15, y - .07, z0 - .14), .14, st),
            ((-0.24, y + .08, z0 - .03), (-0.29, y - .06, z0 + .04), (-0.33, y - .05, z0 - .08), (-0.35, y - .02, z0 - .24), .13, st)):
        t.append(ding(straehne([a, b, c, d], br, 0.11, oben=(0, -0.7, 0.7), rillen=3), m, kopf))
    return N.zusammen(t, "haare")


def haar_kurz(kopf, kb, kt, kh, farbe, saat=1, lang=False):
    st = stoff(farbe, "haar", rau=0.4, fleck=0.1, glanz=0.2)
    t = [ding(klotz(kb * 1.07, kt * 1.0, kh * 0.72, 0.42), st, kopf, (0, 0.045, kh * 0.22))]
    rnd = N.zufall(saat)
    for i in range(11):
        w = R(-20 + i * 22)
        c, s = math.cos(w), math.sin(w)
        z = -0.34 if lang else -0.10
        t.append(ding(straehne([(c * kb * .40, s * kt * .40 + .03, .28), (c * kb * .58, s * kt * .60 + .03, .08), (c * kb * .55, s * kt * .60 + .04, z - .06 * rnd.random())], .22, .12, oben=(c, s, .2), rillen=3), st, kopf))
    for i in range(6):
        x = -0.28 + i * 0.112
        t.append(ding(straehne([(x * .6, 0.05, kh / 2 + .05), (x, -kt * .36, kh / 2 + .10), (x * 1.08, -kt * .56, kh / 2 - .02), (x * 1.05 + .03, -kt * .55, kh / 2 - .12 - .05 * rnd.random())], .17, .10, oben=(0, -.6, .8), rillen=3), st, kopf))
    return N.zusammen(t, "haare")


class Mantel:
    """Offener Mantel als ein Netz, das jedes Bild neu im Wind liegt. Dazu hoher Kragen."""

    def __init__(self, p, farbe="#f2b01e", innen="#7a4a12"):
        self.p = p
        self.nu, self.nv = 46, 26
        st = stoff(farbe, "tuch", rau=0.62, fleck=0.09, stark=1.2)
        n = self.nu * self.nv
        fs = [(j * self.nu + i, j * self.nu + i + 1, (j + 1) * self.nu + i + 1, (j + 1) * self.nu + i) for j in range(self.nv - 1) for i in range(self.nu - 1)]
        self.m = N.netz([(0, 0, 0)] * n, fs)
        self.o = ding(self.m, st, p.rumpf)
        self._dick(self.o, 0.04)
        mk, u2, v2 = [], 40, 8
        for j in range(v2):
            v = j / (v2 - 1)
            for i in range(u2):
                w = (i / (u2 - 1) * 2 - 1) * R(149)
                rx, ry = 0.235 + 0.185 * v ** 0.8, 0.215 + 0.17 * v ** 0.8
                vorn = abs(i / (u2 - 1) * 2 - 1) ** 6
                h = (0.25 + 0.05 * vorn) * v
                mk.append(V((math.sin(w) * (rx + 0.05 * vorn * v), math.cos(w) * ry, h - 0.05 * vorn)))
        fk = [(j * u2 + i, j * u2 + i + 1, (j + 1) * u2 + i + 1, (j + 1) * u2 + i) for j in range(v2 - 1) for i in range(u2 - 1)]
        self.kragen = ding(N.netz(mk, fk), st, p.rumpf, (0, 0.0, p.th - 0.055))
        self._dick(self.kragen, 0.045)
        gold = stoff("#ffd77a", rau=0.25, metall=1.0, fleck=0.05)
        for z in (0.62, 0.44, 0.26):
            ding(kugel(0.030, 16, lambda q: V((q.x, q.y * .5, q.z))), gold, p.rumpf, (0.235, -p.tt / 2 - 0.052, z))
        self.wind(0, 0.3)

    def _dick(self, o, d):
        s = o.modifiers.new("dick", "SOLIDIFY")
        s.thickness, s.offset = d, 1.0
        b = o.modifiers.new("rund", "BEVEL")
        b.width, b.segments, b.limit_method = d * 0.35, 2, "ANGLE"

    def wind(self, t, kraft=0.4, richtung=(0.6, 0.5), tempo=6.0):
        p, k = self.p, []
        H = p.th - 0.015
        L = H + 0.62
        for j in range(self.nv):
            v = j / (self.nv - 1)
            z = H - L * v
            unten = max(0, -z + 0.02) / 0.66                             # 0 an der Hüfte, 1 am Saum
            a = p.tb / 2 + 0.030 - 0.02 * math.sin(math.pi * min(1, v / .55)) + 0.13 * unten
            b = p.tt / 2 + 0.030 + 0.16 * unten
            auf = R(24 + 16 * unten - 8 * (1 - v))
            schu = 0.10 * max(0, 1 - v / 0.07)                           # Schultern laufen nach innen
            for i in range(self.nu):
                u = i / (self.nu - 1) * 2 - 1
                w = u * (math.pi - auf)
                sx, cy = math.sin(w), math.cos(w)
                e = 0.42
                x, y = math.copysign(abs(sx) ** e, sx) * (a - schu), math.copysign(abs(cy) ** e, cy) * (b - schu * .5)
                q = max(0, unten) ** 1.4
                welle = math.sin(7.5 * u + tempo * t + 2.5 * unten) * 0.075 + math.sin(13 * u - tempo * 1.6 * t + 4 * unten) * 0.03
                nx, ny = V((x, y)).normalized() if abs(x) + abs(y) > 1e-6 else (0, 1)
                f = q * (0.5 + kraft)
                hub = q * kraft * (0.30 + 0.12 * math.sin(tempo * .8 * t + 3 * u))
                k += [x + nx * welle * f + richtung[0] * kraft * q * 0.55, y + ny * welle * f + richtung[1] * kraft * q * 0.75, z + hub * .55]
        self.m.vertices.foreach_set("co", k)
        self.m.update()


def saft(eltern=None):
    """Trinkpäckchen mit Strohhalm, Mitte bei 0."""
    e = leer("saft", eltern)
    gr = stoff("#17b3a6", rau=0.3, fleck=0.04, glanz=0.5)
    ding(klotz(0.17, 0.12, 0.26, 0.14, arc=2), gr, e)
    ding(klotz(0.174, 0.124, 0.085, 0.10, arc=2), stoff("#fff6e0", rau=0.35, fleck=0.02), e, (0, 0, -0.045))
    ding(kugel(0.040, 20, lambda p: V((p.x, p.y * .18, p.z))), stoff("#ff8a1e", rau=0.3, fleck=0.06, glanz=.5), e, (0, -0.063, -0.045))
    ding(klotz(0.045, 0.012, 0.03, 0.4, arc=2), stoff("#3f9b3a", rau=0.4), e, (0.015, -0.064, 0.0), (0, 35, 0))
    ding(straehne([(0.03, 0, 0.12), (0.03, 0, 0.19), (0.02, 0.0, 0.245), (0.0, 0.06, 0.285)], 0.022, 0.022, oben=(1, 0, 0), rillen=0, tief=0, spitz=1, anfang=1), stoff("#ff5a6e", "streifen", rau=0.3, zweite="#ffffff", stark=4.0), e)
    return e


# ---------- Besetzung ----------
def held():
    p = Puppe("Enzo", haut="#d9996c", oben=stoff("#17171f", "strick", rau=0.75, fleck=0.05), hose=stoff("#262a3d", "tuch", rau=0.7, fleck=0.08), aermel=stoff("#f2b01e", "tuch", rau=0.62, fleck=0.09, stark=1.2),
              halsstoff=stoff("#17171f", "strick", rau=0.75, fleck=0.05), buendchen=stoff("#c98410", "tuch", rau=0.6), iris="#2ce0d0", haarfarbe="#1d2447", braue="#171b36", wimper="#14121c", schuh="#f4f1ea", sohle="#ff7a3c",
              nase=(0.085, 0.07, 0.075), nasez=-0.065, lippe="#8a4a3a", halsl=0.075, augenh=0.015, mundh=-0.185)
    p.haare = haar_held(p.kopf, p.kb, p.kt, p.kh)
    p.mantel = Mantel(p)
    return p


def bram():
    p = Puppe("Bram", mass=1.32, breit=1.36, tief=0.62, rumpfh=0.92, bauch=0.10, bein=0.74, beind=0.34, armd=0.34, arm=0.40, haut="#eeb08c", kopf=(0.70, 0.62, 0.68), halsl=-0.02,
              oben=stoff("#d6263b", "streifen", rau=0.7, fleck=0.06, zweite="#f6efe2", stark=0.9), hose=stoff("#2c3f8f", "tuch", rau=0.65), aermel=stoff("#eeb08c", rau=0.42, fleck=0.05, haut=0.12, glanz=0.12),
              buendchen=stoff("#6b3a1c", "leder", rau=0.5), socke=stoff("#eeb08c", rau=0.42, fleck=0.05, haut=0.12, glanz=0.12), schuh="#5b3019", sohle="#2a1a12", iris="#3a77c9", haarfarbe="#d9621f", braue="#c9531a", brauendick=0.055,
              auge=0.108, augenab=0.158, irisw=24, nase=(0.17, 0.15, 0.13), nasez=-0.055, mundh=-0.20, augenh=0.075, wimper="#c98a68",
              kopfform=lambda q: V((q.x * (1 + 0.13 * max(0, -q.z / .34)), q.y, q.z)))
    st = stoff("#d9621f", "haar", rau=0.45, fleck=0.12, glanz=0.2)
    y = -p.kt / 2
    t = []
    for v in (-1, 1):                                                   # Zwirbelbart
        t.append(ding(straehne([(v * 0.0, y - .05, -0.125), (v * .12, y - .085, -0.150), (v * .27, y - .06, -0.165), (v * .40, y - .02, -0.10), (v * .425, y - .03, 0.0), (v * .35, y - .05, 0.025)], .115, .10, oben=(0, -1, 0.2), rillen=3, voll=.25, anfang=.75), st, p.kopf))
        t.append(ding(straehne([(v * .36, .02, .16), (v * .39, -.03, .0), (v * .385, -.06, -.14)], .13, .07, oben=(v, 0, 0), rillen=3, spitz=.4), st, p.kopf))
    t.append(ding(straehne([(0, -.10, .33), (.02, -.16, .43), (-.05, -.24, .47), (-.13, -.22, .42)], .10, .09, oben=(0, -1, .5), rillen=3), st, p.kopf))
    p.haare = N.zusammen(t, "bart")
    ding(klotz(p.tb * 0.99, p.tt * 1.04, 0.13, 0.3), stoff("#4a2714", "leder", rau=0.45), p.rumpf, (0, -0.01, 0.10))
    ding(klotz(0.24, 0.06, 0.17, 0.3), stoff("#ffcf5a", rau=0.2, metall=1.0, fleck=0.05), p.rumpf, (0, -p.tt / 2 - 0.045, 0.10))
    return p


def lola():
    p = Puppe("Lola", mass=0.92, breit=0.86, haut="#8d5a3c", oben=stoff("#ff5f8f", "tuch", rau=0.6), aermel=stoff("#ff5f8f", "tuch", rau=0.6), hose=stoff("#4b3a8f", "tuch", rau=0.65), buendchen=stoff("#ffe3c0", "strick", rau=0.8),
              iris="#6b3a18", haarfarbe="#2a1510", schuh="#ffd23c", sohle="#ffffff", nase=(0.075, 0.06, 0.07), auge=0.10, lippe="#6a2a2a", mundh=-0.18, arm=0.34)
    st = stoff("#3a1c12", "haar", rau=0.42, fleck=0.12, glanz=0.2)
    haar_kurz(p.kopf, p.kb, p.kt, p.kh, "#3a1c12", 4)
    p.zoepfe = []
    for v in (-1, 1):
        z = leer("zopf", p.kopf, (v * .36, .16, -.02))
        ding(kugel(.075, 18), stoff("#ffd23c", rau=.4), z)
        ding(straehne([(0, 0, 0), (v * .10, .10, -.10), (v * .12, .26, -.22), (v * .08, .46, -.26), (v * .02, .60, -.20)], .19, .17, oben=(0, 0, 1), rillen=4, tief=.22), st, z)
        p.zoepfe.append((z, v))
    glas, gold = stoff("#7fe6ff", rau=.08, fleck=.02, glanz=1.0, leucht=.25), stoff("#e0a63a", rau=.3, metall=1.0, fleck=.05)
    for v in (-1, 1):                                                   # Fliegerbrille auf der Stirn
        ding(kugel(.115, 24, lambda q: V((q.x * 1.1, q.y * .45, q.z * .85))), gold, p.kopf, (v * .145, -p.kt / 2 - .05, .30), (-24, 0, 0))
        ding(kugel(.092, 24, lambda q: V((q.x * 1.1, q.y * .5, q.z * .85))), glas, p.kopf, (v * .145, -p.kt / 2 - .075, .305), (-24, 0, 0))
    band = [(math.sin(w) * p.kb * .60, .04 - math.cos(w) * p.kt * .63, .29 - .05 * (1 - math.cos(w)) / 2) for w in [R(a) for a in range(-180, 181, 20)]]
    ding(straehne(band, .085, .04, oben=(0, 1, 0), rillen=0, tief=0, spitz=1, anfang=1, n=54, s=10), stoff("#5a3018", "leder"), p.kopf)
    ding(klotz(.05, .03, p.th * .9, .4, arc=2), stoff("#ffe3c0", rau=.4), p.rumpf, (0, -p.tt / 2 - .008, p.th * .5))
    ding(N.rohr(.23, .27, .13, form=lambda q, u, c: V((q.x, q.y * .86, q.z))), stoff("#ffe3c0", "strick", rau=.8), p.rumpf, (0, 0, p.th - .05))
    return p


LEUTE = [("#3f8fd6", "#e7b48c", "#5a3418", "#3a3f55"), ("#e8743b", "#c98a5e", "#1c1412", "#35527a"), ("#58b368", "#f0c4a0", "#d8a13a", "#5a4632"), ("#9a5fd0", "#7a4a30", "#120d0c", "#2c2c3c"),
         ("#f2d14b", "#e2a67c", "#8a3a1c", "#38507a"), ("#e04f6a", "#f2c9a8", "#2b1a12", "#4a4458"), ("#3cc0b0", "#a86a44", "#3a2416", "#5b3a2a"), ("#f0ece0", "#d79a70", "#6b6f7a", "#304a3a")]


def leute(i, **w):
    jacke, haut, haar, hose = LEUTE[i % len(LEUTE)]
    p = Puppe(f"L{i}", mass=(0.92, 1.0, 0.86, 1.04)[i % 4], breit=(0.95, 1.05, 0.9)[i % 3], haut=haut, oben=stoff(jacke, "tuch" if i % 2 else "strick", rau=.65), hose=stoff(hose, "tuch", rau=.7), haarfarbe=haar, iris="#3a2416",
              schuh="#5a3a2a", sohle="#e8e0d0", nase=(0.08, 0.065, 0.075), auge=0.098, **w)
    haar_kurz(p.kopf, p.kb, p.kt, p.kh, haar, i + 3, lang=i % 3 == 1)
    return p
