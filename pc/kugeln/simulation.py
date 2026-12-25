"""Kugel-Mühle: die Physik (nur numpy, ohne Blender), damit man sie überall testen kann.

Julius 22.12.2026: „eine Kugel in einer anderen Kugel, in der großen Kugel dreht sich ein Zahnrad, und immer wenn die Kugel
zerquetscht wird, verdoppelt sie sich. Wenn die große Kugel voll ist, explodiert sie.“ Danach: „das Zahnrad soll sich an dem Rand
entlangdrehen, Zähne auch an der Seite, die ganz kleinen Kugeln fallen in die Schlitze“, „auch Sicheln, die sich kreuzen“,
„die beiden nebeneinander vergleichen“ (Duell, siehe rendern.py).

Arten (ARTEN):
  kranz     der Rand ist ein Zahnkranz, ein Zahnrad rollt darin im Kreis, ohne zu rutschen, und quetscht die Kugeln in den Schlitzen
  zwei      dasselbe mit zwei Zahnrädern gegenüber
  sicheln   zwei gebogene Doppelklingen drehen sich gegeneinander und schneiden die Kugeln dazwischen in zwei
  mahlwerk  glatter Rand, ein großes Zahnrad unten in der Mitte
Einheit: Radius der großen Kugel = 1. Gerechnet wird in der Ebene (x, z), gezeichnet in 3D (rendern.py).
Alles hängt nur am Startwert (seed): gleicher Startwert = gleiches Video.
"""
import functools
import math

import numpy as np

ARTEN = ("kranz", "sicheln", "zwei", "mahlwerk")
FPS_SIM = 240              # Rechenschritte pro Sekunde
G = -2.6                   # Schwerkraft (große Kugeln pro Sekunde²)
PACK = 0.80                # so dicht liegen Kreise in der vollen Kugel (das Werkzeug muss noch durchkommen)
QUETSCH = 0.70             # unter dieser Höhe (Anteil vom Durchmesser) gilt eine Kugel als zerquetscht
MAX_SEK = 45               # Notbremse
RAFFER = 1.25              # Zeitraffer: die Mühle läuft so viel schneller als gerechnet
SPALT = 0.044              # so wenig Platz lässt der Zahn unten im Schlitz
PAARE = ((26, 8), (26, 9), (22, 7), (26, 10))   # Zähne am Rand, Zähne am Zahnrad (Rand 2 mehr als ein Vielfaches von 4: Schlitz genau unten)
TEILKREIS = 0.93
KREIS = 2 * math.pi


def zahnform(u, spitze, fuss):
    """Ein Zahn je Teilung: u von -0.5 bis 0.5, 1 auf der Spitze, 0 im Schlitz. spitze/fuss: halbe Breiten."""
    u = np.abs((u + 0.5) % 1.0 - 0.5)
    x = np.clip((fuss - u) / (fuss - spitze), 0, 1)
    return x * x * (3 - 2 * x)


# --- Umrisse (Punkte in der Ebene, gegen den Uhrzeigersinn) -------------------------------------------------
def rad_umriss(zaehne, ra, rf, n=1200, spitze=0.10, fuss=0.25):
    w = np.linspace(0, KREIS, n, endpoint=False)
    g = rf + (ra - rf) * zahnform(w * zaehne / KREIS, spitze, fuss)
    return np.stack([g * np.cos(w), g * np.sin(w)], 1)


def kranz_umriss(zaehne, spitze_r, n=1600):
    w = np.linspace(0, KREIS, n, endpoint=False)
    g = 1 - (1 - spitze_r) * zahnform(w * zaehne / KREIS, 0.08, 0.19)
    return np.stack([g * np.cos(w), g * np.sin(w)], 1)


def sichel(richtung, lang=0.955, nabe=0.10, bogen=0.95, n=150):
    """Doppelklinge: zwei Arme, die Spitzen eilen voraus (richtung 1 = gegen den Uhrzeigersinn). Gibt (Umriss, Arme als [Rücken, Schneide])."""
    rho = np.linspace(nabe, lang, n)
    x = (rho - nabe) / (lang - nabe)
    mitte = bogen * x ** 1.6                                      # Biegung nach vorn
    halb = 0.062 * np.sin(math.pi * np.clip(0.16 + 0.84 * x, 0, 1)) ** 0.7 + 0.006
    vorn, hinten = mitte + halb * 0.75 / rho, mitte - halb * 1.25 / rho
    teile, arme, spiegel = [], [], np.array([1, richtung])
    for arm in (0.0, math.pi):
        arme.append([np.stack([rho * np.cos(w + arm), rho * np.sin(w + arm)], 1) * spiegel for w in (hinten, vorn)])
        for w, r in ((hinten, rho), (vorn[::-1], rho[::-1])):
            teile.append(np.stack([r * np.cos(w + arm), r * np.sin(w + arm)], 1))
        a, b = arm + vorn[0], arm + math.pi + hinten[0]
        w = np.linspace(a, b, 24)[1:-1]
        teile.append(np.stack([nabe * np.cos(w), nabe * np.sin(w)], 1))
    p = np.vstack(teile)
    return (p if richtung > 0 else (p * spiegel)[::-1]), arme


def _innen(q, poly):
    """Liegt q im Vieleck? (Strahl nach rechts)"""
    a, b = poly, np.roll(poly, -1, 0)
    drin = np.zeros(len(q), bool)
    for k in range(0, len(q), 4000):
        x, y = q[k:k + 4000, 0:1], q[k:k + 4000, 1:2]
        quer = (a[:, 1] > y) != (b[:, 1] > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            s = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
        drin[k:k + 4000] = (quer & (x < s)).sum(1) % 2 == 1
    return drin


class Feld:
    """Abstand zu einem Umriss als Tabelle (positiv = freier Raum), dazu die Richtung weg vom Umriss."""

    def __init__(self, umriss, weite, frei_innen, n=240):
        self.weite, self.n = weite, n
        x = np.linspace(-weite, weite, n)
        gx, gy = np.meshgrid(x, x, indexing="ij")
        q = np.stack([gx.ravel(), gy.ravel()], 1)
        u = umriss.astype("f4")
        ab = np.empty(len(q))
        for a in range(0, len(q), 4000):
            d = q[a:a + 4000].astype("f4")
            ab[a:a + 4000] = np.sqrt(np.maximum(0, (d ** 2).sum(1)[:, None] + (u ** 2).sum(1)[None] - 2 * d @ u.T).min(1))
        drin = _innen(q, umriss)
        f = np.where(drin == frei_innen, ab, -ab).reshape(n, n)
        dx, dy = np.gradient(f, 2 * weite / (n - 1))
        self.t = np.stack([f, dx, dy], -1)

    def __call__(self, p):
        q = np.clip((p + self.weite) / (2 * self.weite) * (self.n - 1), 0, self.n - 1.001)
        i = q.astype(int)
        f = q - i
        a, b, x, y = i[:, 0], i[:, 1], f[:, 0:1], f[:, 1:2]
        w = (self.t[a, b] * (1 - x) + self.t[a + 1, b] * x) * (1 - y) + (self.t[a, b + 1] * (1 - x) + self.t[a + 1, b + 1] * x) * y
        return w[:, 0], w[:, 1:] / (np.hypot(w[:, 1], w[:, 2])[:, None] + 1e-9)


@functools.lru_cache(maxsize=None)
def _feld(art, *werte):
    if art == "kranz":
        return Feld(kranz_umriss(*werte), 1.08, True)
    if art == "rad":
        return Feld(rad_umriss(*werte), werte[1] + 0.16, False)
    return Feld(sichel(*werte)[0], 1.08, False)


class Teil:
    """Ein bewegtes Werkzeug (Zahnrad oder Sichel): Umriss, wo seine Mitte ist und wie weit es gedreht ist."""

    def __init__(self, umriss, feld, reich, zaehne=0, arme=()):
        self.umriss, self.feld, self.reich, self.zaehne, self.arme = umriss, feld, reich, zaehne, arme
        self.mitte, self.winkel = np.zeros(2), 0.0

    def abstand(self, p):
        c, s = math.cos(self.winkel), math.sin(self.winkel)
        d = p - self.mitte
        ab, n = self.feld(np.stack([d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c], 1))
        weit = np.hypot(d[:, 0], d[:, 1])
        ab = np.where(weit > self.feld.weite - 0.01, weit - self.reich, ab)
        return ab, np.stack([n[:, 0] * c - n[:, 1] * s, n[:, 0] * s + n[:, 1] * c], 1)


class Muehle:
    """Eine Mühle: Rand, Werkzeuge, kleine Kugeln. step() rechnet einen Schritt."""

    def __init__(self, seed=1, art="kranz", paar=None, tempo=None, voll=None):
        self.rng = rng = np.random.default_rng(seed)
        self.seed, self.art = seed, art
        self.richtung = int(rng.choice([-1, 1]))
        self.aussen = 0                           # Zähne am Rand (0 = glatt)
        self.rand_spitze = 1.0
        platz = 0.0                               # Fläche, die das Werkzeug wegnimmt
        if art in ("kranz", "zwei"):
            self.aussen, z = paar or (PAARE[int(rng.integers(len(PAARE)))] if art == "kranz" else PAARE[int(rng.integers(3))])
            m = 26 / self.aussen                  # weniger Zähne am Rand = größere Schlitze und Kugeln
            self.bahn = TEILKREIS * (1 - z / self.aussen)      # so weit ist die Mitte des Zahnrads von der Mitte weg
            self.rand_spitze = 1 - 0.128 * m
            ra, rf = 1 - SPALT * m - self.bahn, self.rand_spitze - self.bahn - 0.022
            self.r_start, self.r_ende = 0.070 * m, 0.058 * m
            self.teile = [Teil(rad_umriss(z, ra, rf), _feld("rad", z, ra, rf), ra, z) for _ in range(2 if art == "zwei" else 1)]
            platz = len(self.teile) * math.pi * ((ra + rf) / 2 + 0.012) ** 2
            self.tempo = float(tempo or rng.uniform(1.9, 2.2) * (0.62 if art == "zwei" else 1))
            self.phi = -math.pi / 2 - self.richtung * float(rng.uniform(1.2, 1.4))   # von hier rollt es nach unten
            self.feld_rand = _feld("kranz", self.aussen, self.rand_spitze)
        elif art == "mahlwerk":
            z = int(paar or rng.integers(8, 12))
            ra, rf = 0.44, 0.355
            self.bahn = 1 - ra - 0.040
            self.r_start, self.r_ende = 0.085, 0.060
            self.teile = [Teil(rad_umriss(z, ra, rf), _feld("rad", z, ra, rf), ra, z)]
            platz = math.pi * (rf + 0.02) ** 2
            self.tempo = float(tempo or rng.uniform(1.5, 1.8))
            self.phi = float(rng.uniform(0, KREIS))
        else:
            self.r_start, self.r_ende = 0.100, 0.060
            self.teile = [Teil(sichel(s)[0], _feld("sichel", s), 0.955, arme=sichel(s)[1]) for s in (1, -1)]
            platz = 0.14
            self.tempo = float(tempo or rng.uniform(0.80, 0.95))
            self.phi = -0.9                        # nach kurzer Zeit schließen sie sich zum ersten Mal unten
        frei = math.pi * ((1 + 2 * self.rand_spitze) / 3) ** 2 - platz
        if voll:                                   # Duell: beide bis zur selben Zahl, die Kugeln werden passend groß
            je = math.sqrt(PACK * frei / (math.pi * voll)) / self.r_ende
            self.r_start, self.r_ende = self.r_start * je, self.r_ende * je
        self.voll = int(voll or PACK * frei / (math.pi * self.r_ende ** 2))
        self.t = 0.0
        self.p = np.array([[0.0, -0.45 if self.aussen else -0.80 if art == "sicheln" else -0.05]])
        if art == "mahlwerk":
            self.p[0] = -0.70 * self.richtung, -0.56   # rutscht gleich am Rand unter das Zahnrad
        self.v = np.zeros((1, 2))
        self.r = np.array([self.r_start])         # Ziel-Radius
        self.alter = np.array([9.0])              # Sekunden seit der Teilung (für das Aufploppen)
        self.sperre = np.array([0.0])             # so lange darf sie noch nicht wieder geteilt werden
        self.durch = np.array([0.0])              # so lange gehen die Werkzeuge durch sie hindurch (gerade zerschnitten)
        self.platt = np.zeros(1, bool)            # wurde gerade zerquetscht, teilt sich beim Loslassen
        self.farbe = np.array([0.0])
        self.stauch = np.ones(1)                  # 1 = rund, 0.5 = halb so hoch
        self.achse = np.zeros(1)                  # Richtung der Stauchung (Winkel in der Ebene)
        self.teilungen = []                       # (Zeit, x, Anzahl danach)
        self._stellen()

    # --- Werkzeuge ---------------------------------------------------------------------------------
    def _stellen(self):
        """Setzt die Werkzeuge auf die Stellung phi."""
        if self.aussen:
            for k, w in enumerate(self.teile):
                phi = self.phi + k * KREIS / len(self.teile)
                w.mitte = self.bahn * np.array([math.cos(phi), math.sin(phi)])
                w.winkel = math.pi / w.zaehne - phi * (self.aussen - w.zaehne) / w.zaehne   # rollt, ohne zu rutschen
        elif self.art == "mahlwerk":
            self.teile[0].mitte = np.array([0.0, -self.bahn])
            self.teile[0].winkel = self.phi
        else:
            self.teile[0].winkel = -math.pi / 2 + self.phi        # beide treffen sich bei phi = 0 genau unten
            self.teile[1].winkel = -math.pi / 2 - self.phi

    def takt(self):
        """Zählt die Rastungen (Zahn in Schlitz, Klingen kreuzen sich) für das Klicken im Ton."""
        je = {"mahlwerk": self.teile[0].zaehne, "sicheln": 4}.get(self.art, self.aussen)
        return math.floor(self.phi * je / KREIS)

    def drehzahl(self):
        return (1 if self.art == "sicheln" else self.richtung) * self.tempo * (1 + 0.75 * min(1.0, len(self.p) / self.voll))

    def am_rand(self, p):
        if self.aussen:
            return self.feld_rand(p)
        weit = np.hypot(p[:, 0], p[:, 1])
        return 1 - weit, -p / (weit[:, None] + 1e-9)

    # --- Ein Schritt -----------------------------------------------------------------------------
    def radius(self):
        """Aufploppen nach der Teilung: von 55 % auf 100 % mit kleinem Überschwingen."""
        x = np.clip(self.alter / 0.28, 0, 1)
        return self.r * (0.55 + 0.45 * (1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2))

    def step(self, dt=RAFFER / FPS_SIM):
        self.t += dt / RAFFER
        self.phi += self.drehzahl() * dt
        self._stellen()
        self.alter += dt
        self.sperre -= dt
        self.durch -= dt
        r = self.radius()
        self.v[:, 1] += G * dt
        self.v *= 0.9990
        alt = self.p.copy()
        p = self.p + self.v * dt
        n = len(p)
        paare = None
        if n > 1:
            d2 = ((p[:, None] - p[None]) ** 2).sum(-1)
            i, j = np.where(np.triu(d2 < (r[:, None] + r[None] + 0.02) ** 2, 1))
            paare = (i, j) if len(i) else None
        gewicht = 0.9 if n < 60 else 0.7
        eng, zwischen = r, np.zeros(n, bool)
        weg = self.durch > 0
        for _ in range(6):
            if paare:
                i, j = paare
                d = p[i] - p[j]
                l = np.hypot(d[:, 0], d[:, 1]) + 1e-9
                tief = eng[i] + eng[j] - l
                m = tief > 0
                if m.any():
                    k = (d[m] / l[m][:, None]) * (tief[m] * 0.5 * gewicht)[:, None]
                    np.add.at(p, i[m], k)
                    np.add.at(p, j[m], -k)
            flaechen = [w.abstand(p) for w in self.teile]
            for ab, _ in flaechen:
                ab[weg] = 9.0
            dw, nw = self.am_rand(p)
            alle = [(dw, nw)] + flaechen
            eng, zwischen = r, np.zeros(n, bool)
            for a in range(len(alle)):             # zwischen zwei Flächen, die aufeinander zeigen, wird es eng
                for b in range(a + 1, len(alle)):
                    (da, na), (db, nb) = alle[a], alle[b]
                    z = (da < r) & (db < r) & ((na * nb).sum(1) < -0.2)
                    eng = np.where(z, np.minimum(eng, np.clip((da + db) / 2, 0.3 * r, r)), eng)
                    zwischen |= z
            for ab, nr in flaechen:
                m = ab < eng
                p[m] += nr[m] * np.minimum(eng[m] - ab[m], 0.5 * r[m])[:, None] * 0.6
            dw, nw = self.am_rand(p)
            m = dw < eng
            p[m] += nw[m] * (eng[m] - dw[m])[:, None]
        v = (p - alt) / dt
        tempo = np.hypot(v[:, 0], v[:, 1])
        zu = tempo > 3.4
        v[zu] *= (3.4 / tempo[zu])[:, None]
        v[zwischen] *= 0.5
        self.p, self.v = p, v
        ziel = np.clip(eng / r, 0.34, 1.0)
        self.stauch += (ziel - self.stauch) * np.where(ziel < self.stauch, 0.6, 0.06)
        quer = flaechen[0][1] if self.art == "sicheln" else nw
        self.achse = np.where(ziel < 0.999, np.arctan2(quer[:, 1], quer[:, 0]), self.achse)
        self.platt |= (ziel < QUETSCH) & (self.sperre <= 0)
        if self.art == "sicheln":
            self.durch[ziel < 0.40] = 0.22         # zerschnitten: die Klingen gehen hindurch
        return self._teilen(np.where(self.platt & (ziel > 0.82))[0])

    def _teilen(self, reif):
        n = len(self.p)
        reif = reif[: max(0, self.voll - n)]
        self.platt[reif] = False
        if not len(reif):
            return 0
        neu_p, neu_v = [], []
        for k in reif:
            er = self.p[k] / (np.hypot(*self.p[k]) + 1e-9)
            et = np.array([-er[1], er[0]]) * self.richtung
            rr = max(self.r_ende, self.r[k] * 0.955)
            self.r[k] = rr
            if self.art == "sicheln":              # die Hälften springen links und rechts auseinander
                seite = et * self.rng.choice([-1, 1])
                weg, eigen = seite * 0.8 - er * 0.5, -seite * 0.8 - er * 0.5
            else:                                  # die neue springt hinter dem Zahnrad nach innen
                weg, eigen = -er * 0.85 - et * 0.55, -er * 0.4
            neu_p.append(self.p[k] + weg * rr * 1.5)
            neu_v.append(weg * self.rng.uniform(1.3, 2.3))
            self.v[k] = eigen * self.rng.uniform(0.8, 1.9)
            self.alter[k], self.sperre[k] = 0.0, 0.25
            self.farbe[k] += 1
        k, je = reif, len(reif)
        self.p, self.v = np.vstack([self.p, neu_p]), np.vstack([self.v, neu_v])
        self.r, self.stauch, self.achse = (np.append(x, x[k]) for x in (self.r, self.stauch, self.achse))
        self.alter, self.sperre = np.append(self.alter, np.zeros(je)), np.append(self.sperre, np.full(je, 0.25))
        self.durch = np.append(self.durch, np.maximum(self.durch[k], 0))
        self.platt = np.append(self.platt, np.zeros(je, bool))
        self.farbe = np.append(self.farbe, self.farbe[k] + self.rng.uniform(-0.25, 0.25, je))
        for m, q in enumerate(k):
            self.teilungen.append((self.t, float(self.p[q, 0]), n + m + 1))
        return je


SPANNUNG = 1.0             # Sekunden Zittern, bevor es knallt
KNALL = 1.9                # Sekunden nach dem Knall bis zum Schluss


def lauf(seed=1, fps=30, **kw):
    """Rechnet ein ganzes Video. Gibt (Muehle, Bilder, Ereignisse) zurück.
    Bild: p (n, 3) mit x, Tiefe, z, r, stauch, achse, farbe, teile [(x, z, Winkel)], phase (0 mahlen, 1 Spannung, 2 Knall), seit (s in der Phase)."""
    m = Muehle(seed, **kw)
    sub = FPS_SIM // fps
    bilder, zahn = [], []
    letzter = m.takt()

    def ablegen(phase, seit, p3=None, zittern=0.0):
        p = np.stack([m.p[:, 0], np.zeros(len(m.p)), m.p[:, 1]], 1) if p3 is None else p3
        bilder.append({"t": len(bilder) / fps, "p": p.astype("f4"), "r": m.radius().astype("f4"), "stauch": m.stauch.astype("f4").copy(),
                       "achse": m.achse.astype("f4").copy(), "farbe": m.farbe.astype("f4").copy(),
                       "teile": [(float(w.mitte[0]), float(w.mitte[1]), w.winkel) for w in m.teile],
                       "phase": phase, "seit": seit, "zittern": zittern, "n": len(m.p)})

    while len(m.p) < m.voll and m.t < MAX_SEK:
        ablegen(0, m.t)
        for _ in range(sub):
            m.step()
            if m.takt() != letzter:
                zahn.append(m.t)
                letzter = m.takt()
    t_voll = len(bilder) / fps
    for k in range(int(SPANNUNG * fps)):
        ablegen(1, k / fps, zittern=(k / fps / SPANNUNG) ** 2)
        for _ in range(sub):
            m.step()
    t_knall = len(bilder) / fps
    rng = m.rng
    n = len(m.p)
    p3 = np.stack([m.p[:, 0], rng.uniform(-0.05, 0.05, n), m.p[:, 1]], 1)
    raus = p3 / (np.linalg.norm(p3, axis=1)[:, None] + 1e-6)
    raus[:, 1] = -np.abs(rng.normal(0.55, 0.5, n))               # ein Teil fliegt auf die Kamera zu
    v3 = raus * rng.uniform(1.6, 4.6, n)[:, None]
    m.stauch[:] = 1
    for k in range(int(KNALL * fps)):
        s = k / fps
        ablegen(2, s, p3.copy())
        lang = 0.30 + 0.70 * min(1.0, s / 0.75) ** 2             # kurze Zeitlupe direkt nach dem Knall
        for _ in range(4):
            dt = lang / fps / 4
            v3[:, 2] += 2.2 * G * dt
            p3 += v3 * dt
        m.alter += 1 / fps
    return m, bilder, {"voll": t_voll, "knall": t_knall, "ende": len(bilder) / fps, "teilungen": m.teilungen, "zahn": zahn, "n": n, "schnitt": m.art == "sicheln"}


# --- Welches Video kommt zu welcher Nummer ----------------------------------------------------------------
PLAN = ("kranz", "sicheln", "duell", "schnitte", "mahlwerk")        # jeden Tag fünf verschiedene („schnitte“ baut schnitte.py, „zwei“ läuft weiter im Duell)
DUELL_BIS = 130            # beide laufen, bis eine große Kugel mit so vielen kleinen voll ist
# (Name in texte.DUELL, links, rechts)
DUELLE = (("zahl", dict(art="kranz", paar=(26, 9)), dict(art="zwei", paar=(26, 9))),
          ("klingen", dict(art="kranz", paar=(22, 7)), dict(art="sicheln", tempo=0.70)),
          ("groesse", dict(art="kranz", paar=(26, 6)), dict(art="kranz", paar=(26, 12))),
          ("ort", dict(art="mahlwerk"), dict(art="kranz", paar=(26, 8))),
          ("ecken", dict(art="sicheln"), dict(art="mahlwerk")))


def video(seed, fps=30, art=None, duell=None):
    """Die Mühlen für Video Nummer seed: (art, [(Muehle, Bilder, Ereignisse), ...], Name des Duells oder None, Sieger 0/1 oder None).
    Läuft eine Mühle zu lang, startet sie zu langsam oder ist ein Duell zu eindeutig, kommt der nächste Unter-Startwert."""
    runde = seed - 1 if art else (seed - 1) // len(PLAN)      # feste Art (Gewinner): jede Nummer ein anderes Duell
    art = art or PLAN[(seed - 1) % len(PLAN)]
    if art != "duell":
        for versuch in range(8):
            m, bilder, e = lauf(seed * 100 + versuch, fps, art=art)
            if e["n"] >= m.voll and e["teilungen"][0][0] < 1.5 and e["ende"] < 36:
                break
        return art, [(m, bilder, e)], None, None
    nr = [d[0] for d in DUELLE].index(duell) if duell else runde % len(DUELLE)
    name, *seiten = DUELLE[nr]
    beste = None
    for versuch in range(6):
        paar = [lauf(seed * 100 + versuch * 2 + k, fps, voll=DUELL_BIS, **kw) for k, kw in enumerate(seiten)]
        zeit = [x[2]["voll"] for x in paar]
        sieger = int(zeit[1] < zeit[0])
        # spannend heißt: der Verlierer hat beim Sieg schon viele Kugeln, ist aber noch klar dahinter
        stand = sum(1 for t, _, _ in paar[1 - sieger][2]["teilungen"] if t <= zeit[sieger]) / DUELL_BIS
        note = abs(stand - 0.72)
        if beste is None or note < beste[0]:
            beste = (note, paar, sieger)
        if note < 0.20:
            break
    return art, beste[1], name, beste[2]


if __name__ == "__main__":
    import sys
    import time
    art = sys.argv[1] if len(sys.argv) > 1 else "kranz"
    for s in [int(x) for x in sys.argv[2:] or [1]]:
        t0 = time.time()
        m, b, e = lauf(s, art=art)
        zeiten = {}
        for t, _, k in e["teilungen"]:
            for z in (2, 4, 8, 16, 32, 64, 128):
                if k >= z and z not in zeiten:
                    zeiten[z] = round(t, 1)
        raus = max(float(np.hypot(x["p"][:, 0], x["p"][:, 2]).max()) for x in b if x["phase"] < 2)
        print(f"{art} {s}: {m.aussen}/{m.teile[0].zaehne} Zähne, voll bei {m.voll}, erreicht {e['n']} nach {e['voll']:.1f} s, Ende {e['ende']:.1f} s, "
              f"Zeiten {zeiten}, weiteste Kugel {raus:.2f}, gerechnet in {time.time() - t0:.1f} s", flush=True)
