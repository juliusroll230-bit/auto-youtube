"""Kugel-Mühle: die Physik (nur numpy, ohne Blender), damit man sie überall testen kann.

Julius 22.12.2026: „eine Kugel in einer anderen Kugel, in der großen Kugel dreht sich ein Zahnrad, und immer wenn die Kugel
zerquetscht wird, verdoppelt sie sich. Wenn die große Kugel voll ist, explodiert sie, dann ist das Video zu Ende.“

Einheit: Radius der großen Kugel = 1. Gerechnet wird in der Ebene (x, z), gezeichnet in 3D (rendern.py).
Alles hängt nur am Startwert (seed): gleicher Startwert = gleiches Video.
"""
import math

import numpy as np

FPS_SIM = 240              # Rechenschritte pro Sekunde
G = -2.6                   # Schwerkraft (große Kugeln pro Sekunde²)
PACK = 0.86                # so dicht liegen Kreise in der vollen Kugel
QUETSCH = 0.84             # unter dieser Höhe (Anteil vom Durchmesser) gilt eine Kugel als zerquetscht
MAX_SEK = 40               # Notbremse
RAFFER = 1.25              # Zeitraffer: die Mühle läuft so viel schneller als gerechnet


class Muehle:
    """Eine Mühle: große Kugel, Zahnrad unten, kleine Kugeln. step() rechnet einen Schritt."""

    def __init__(self, seed=1, zaehne=None, r_start=0.118, r_ende=0.066, tempo=None):
        self.rng = np.random.default_rng(seed)
        rng = self.rng
        self.seed = seed
        self.zaehne = int(zaehne or rng.choice([8, 9, 10, 11]))
        self.richtung = int(rng.choice([-1, 1]))
        self.schwung, self.seit_wende = float(self.richtung), 0.0
        self.ra, self.rf = 0.44, 0.385            # Zahnrad: Spitze und Fuß der Zähne
        spalt = 0.045                             # Platz zwischen Zahnspitze und Wand
        self.gz = -(1 - self.ra - spalt)          # Mitte des Zahnrads (z)
        self.tempo = float(tempo or rng.uniform(1.9, 2.3))   # Drehung (rad/s) am Anfang
        self.r_start, self.r_ende = r_start, r_ende
        frei = math.pi * (1 - ((self.ra + self.rf) / 2 + 0.01) ** 2)
        self.voll = int(PACK * frei / (math.pi * r_ende ** 2))
        self.t = 0.0
        self.winkel = float(rng.uniform(0, 6.28))
        self.p = np.array([[-0.62 * self.richtung, 0.05]])   # Einlauf-Seite: nach ca. 1 s wird zum ersten Mal gequetscht
        self.v = np.zeros((1, 2))
        self.r = np.array([r_start])              # Ziel-Radius
        self.alter = np.array([9.0])              # Sekunden seit der Teilung (für das Aufploppen)
        self.sperre = np.array([0.4])             # so lange darf sie noch nicht wieder geteilt werden
        self.gen = np.array([0])
        self.farbe = np.array([0.0])
        self.stauch = np.ones(1)                  # 1 = rund, 0.5 = halb so hoch
        self.achse = np.zeros(1)                  # Richtung der Stauchung (Winkel in der Ebene)
        self.teilungen = []                       # (Zeit, x, Anzahl danach)

    # --- Zahnrad -------------------------------------------------------------------------------
    def profil(self, theta):
        """Abstand der Zahnrad-Oberfläche von der Mitte, je Winkel (weiche, breite Zähne)."""
        s = np.sin(theta * self.zaehne)
        w = np.tanh(3.0 * s + 0.35) * 0.5 + 0.5
        return self.rf + (self.ra - self.rf) * w

    def _rad(self, p, r):
        """Eindringtiefe und Richtung gegen das Zahnrad."""
        d = p - np.array([0.0, self.gz])
        rho = np.hypot(d[:, 0], d[:, 1]) + 1e-9
        th = np.arctan2(d[:, 1], d[:, 0])
        g = self.profil(th - self.winkel)
        e = 0.02
        dg = (self.profil(th - self.winkel + e) - self.profil(th - self.winkel - e)) / (2 * e)
        steil = np.clip(dg / rho, -1.1, 1.1)      # Flanke nicht senkrecht, sonst klemmt es
        norm = np.sqrt(1 + steil ** 2)
        tief = r - (rho - g) / norm
        er = d / rho[:, None]
        et = np.stack([-er[:, 1], er[:, 0]], 1)
        n = (er - steil[:, None] * et) / norm[:, None]
        return tief, n, et, rho

    def drehzahl(self):
        return self.schwung * self.tempo * (1 + 1.9 * min(1.0, len(self.p) / self.voll))

    def _wenden(self, dt):
        """Liegen die meisten Kugeln auf der Auslauf-Seite, dreht das Zahnrad um und holt sie zurück."""
        self.seit_wende += dt
        q = self.p[self.p[:, 1] < 0.1]
        if self.seit_wende > 0.9 and len(q) and np.mean(q[:, 0] * self.richtung > 0.08) > 0.85:
            self.richtung, self.seit_wende = -self.richtung, 0.0
        self.schwung += (self.richtung - self.schwung) * min(1.0, dt / 0.12)

    # --- Ein Schritt -----------------------------------------------------------------------------
    def radius(self):
        """Aufploppen nach der Teilung: von 55 % auf 100 % mit kleinem Überschwingen."""
        x = np.clip(self.alter / 0.28, 0, 1)
        return self.r * (0.55 + 0.45 * (1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2))

    def step(self, dt=RAFFER / FPS_SIM):
        self._wenden(dt)
        self.t += dt / RAFFER
        om = self.drehzahl()
        self.winkel += om * dt
        self.alter += dt
        self.sperre -= dt
        r = self.radius()
        self.v[:, 1] += G * dt
        self.v *= 0.9992
        alt = self.p.copy()
        p = self.p + self.v * dt
        n = len(p)
        paare = None
        if n > 1:
            d2 = ((p[:, None] - p[None]) ** 2).sum(-1)
            i, j = np.where(np.triu(d2 < (r[:, None] + r[None] + 0.02) ** 2, 1))
            paare = (i, j) if len(i) else None
        gewicht = 0.9 if n < 60 else 0.7
        for _ in range(6):
            if paare:
                i, j = paare
                d = p[i] - p[j]
                l = np.hypot(d[:, 0], d[:, 1]) + 1e-9
                tief = r[i] + r[j] - l
                m = tief > 0
                if m.any():
                    k = (d[m] / l[m][:, None]) * (tief[m] * 0.5 * gewicht)[:, None]
                    np.add.at(p, i[m], k)
                    np.add.at(p, j[m], -k)
            tief, nn, et, rho = self._rad(p, r)
            m = tief > 0
            p[m] += nn[m] * np.minimum(tief[m], 0.5 * r[m])[:, None] * 0.55
            ab = np.hypot(p[:, 0], p[:, 1])
            m = ab + r > 1
            p[m] -= p[m] / ab[m][:, None] * (ab[m] + r[m] - 1)[:, None]
        # Reibung am Zahnrad: es nimmt die Kugeln mit
        tief, nn, et, rho = self._rad(p, r)
        nah = tief > -0.004
        v = (p - alt) / dt
        tempo = np.hypot(v[:, 0], v[:, 1])
        zu = tempo > 3.2
        v[zu] *= (3.2 / tempo[zu])[:, None]
        if nah.any():
            v[nah] += (et[nah] * (om * rho[nah])[:, None] - v[nah]) * 0.05
        self.p, self.v = p, v
        # Quetschen: Platz zwischen Zahnrad und Wand in Richtung der Kugel
        platz = np.full(n, 9.0)
        ab = np.hypot(p[:, 0], p[:, 1])
        wand = 1 - (ab - r)                         # freie Höhe von der Kugel-Innenseite bis zur Wand
        m = (tief > 0) & (ab + r > 0.985) & (p[:, 1] < -0.6)
        platz[m] = np.maximum(wand[m] - tief[m], 0.0) * 0.84
        achse = np.arctan2(p[:, 1], p[:, 0])
        if paare:                                   # im Gedränge: ein Zahn drückt die Kugel gegen ihre Nachbarn
            i, j = paare
            d = p[i] - p[j]
            eng = np.hypot(d[:, 0], d[:, 1]) < (r[i] + r[j]) * 0.995
            kontakte = np.bincount(i[eng], minlength=n) + np.bincount(j[eng], minlength=n)
            m2 = (tief > 0.05 * r) & (kontakte >= 2) & (platz > 5)
            platz[m2] = 2 * r[m2] - 7 * tief[m2]
            achse[m2] = np.arctan2(nn[m2, 1], nn[m2, 0])
        ziel = np.clip(platz / (2 * r), 0.38, 1.0)
        self.stauch += (ziel - self.stauch) * np.where(ziel < self.stauch, 0.5, 0.045)
        self.achse = np.where(ziel < 0.999, achse, self.achse)
        return self._teilen(r)

    def _teilen(self, r):
        n = len(self.p)
        if n >= self.voll:
            return 0
        reif = np.where((self.stauch < QUETSCH) & (self.sperre <= 0))[0]
        if not len(reif):
            return 0
        reif = reif[np.argsort(self.stauch[reif])][: max(1, n // 24)]
        reif = reif[: self.voll - n]
        neu_p, neu_v = [], []
        for k in reif:
            er = self.p[k] / (np.hypot(*self.p[k]) + 1e-9)
            et = np.array([-er[1], er[0]]) * self.richtung
            rr = max(self.r_ende, self.r[k] * 0.925)
            self.r[k] = rr
            self.gen[k] += 1
            neu_p.append(self.p[k] - et * rr * 0.55)
            self.p[k] = self.p[k] + et * rr * 0.55
            neu_v.append(-et * self.rng.uniform(1.0, 1.9) - er * 0.2)     # eine springt zurück in den Einlauf
            self.v[k] = et * self.rng.uniform(2.2, 3.0) - er * 0.2        # eine schießt außen hoch und fällt oben wieder aufs Zahnrad
            self.alter[k] = 0.0
            self.sperre[k] = self.rng.uniform(0.35, 0.65)
            self.farbe[k] += 1
        k = reif
        self.p = np.vstack([self.p, neu_p])
        self.v = np.vstack([self.v, neu_v])
        self.r = np.append(self.r, self.r[k])
        self.alter = np.append(self.alter, np.zeros(len(k)))
        self.sperre = np.append(self.sperre, self.rng.uniform(0.35, 0.65, len(k)))
        self.gen = np.append(self.gen, self.gen[k])
        self.farbe = np.append(self.farbe, self.farbe[k] + self.rng.uniform(-0.25, 0.25, len(k)))
        self.stauch = np.append(self.stauch, self.stauch[k])
        self.achse = np.append(self.achse, self.achse[k])
        for m, q in enumerate(k):
            self.teilungen.append((self.t, float(self.p[q, 0]), n + m + 1))
        return len(k)


SPANNUNG = 1.0             # Sekunden Zittern, bevor es knallt
KNALL = 1.9                # Sekunden nach dem Knall bis zum Schluss


def lauf(seed=1, fps=30, **kw):
    """Rechnet ein ganzes Video. Gibt (Muehle, Bilder, Ereignisse) zurück.
    Bild: p (n, 3) mit x, Tiefe, z, r, stauch, achse, farbe, winkel, phase (0 mahlen, 1 Spannung, 2 Knall), seit (s in der Phase)."""
    m = Muehle(seed, **kw)
    sub = FPS_SIM // fps
    bilder, zahn = [], []
    letzter = math.floor(m.winkel * m.zaehne / (2 * math.pi))

    def ablegen(phase, seit, p3=None, zittern=0.0):
        p = np.stack([m.p[:, 0], np.zeros(len(m.p)), m.p[:, 1]], 1) if p3 is None else p3
        bilder.append({"t": len(bilder) / fps, "p": p.astype("f4"), "r": m.radius().astype("f4"), "stauch": m.stauch.astype("f4").copy(),
                       "achse": m.achse.astype("f4").copy(), "farbe": m.farbe.astype("f4").copy(), "winkel": m.winkel,
                       "phase": phase, "seit": seit, "zittern": zittern, "n": len(m.p)})

    while len(m.p) < m.voll and m.t < MAX_SEK:
        ablegen(0, m.t)
        for _ in range(sub):
            m.step()
            z = math.floor(m.winkel * m.zaehne / (2 * math.pi))
            if z != letzter:
                zahn.append(m.t)
                letzter = z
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
        m.winkel += m.drehzahl() * lang / fps
        m.alter += 1 / fps
    return m, bilder, {"voll": t_voll, "knall": t_knall, "ende": len(bilder) / fps, "teilungen": m.teilungen, "zahn": zahn, "n": n}


if __name__ == "__main__":
    import sys
    import time
    for s in [int(x) for x in sys.argv[1:] or [1]]:
        t0 = time.time()
        m, b, e = lauf(s)
        zeiten = {}
        for t, _, k in e["teilungen"]:
            for z in (2, 4, 8, 16, 32, 64, 128):
                if k >= z and z not in zeiten:
                    zeiten[z] = round(t, 1)
        print(f"seed {s}: Zähne {m.zaehne}, voll bei {m.voll}, erreicht {e['n']} nach {e['voll']:.1f} s, Ende {e['ende']:.1f} s, Zeiten {zeiten}, gerechnet in {time.time() - t0:.1f} s")
