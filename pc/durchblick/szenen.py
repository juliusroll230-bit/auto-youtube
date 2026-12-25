"""Baut eine Einstellung eines Durchblick-Videos: Figur, Dinge, Kamera, Bewegung. Aufruf: scene(einstellung, nummer, dauer) -> (Buehne, update(u)).

Aus dem Baukasten vom PC uebernommen (24.12.2026). Was es gibt und was erlaubt ist, steht in regeln.py, das geht auch ohne Blender.
"""
import random

import dinge as D
from engine import *
from regeln import BLICK, HG

sin, pi = math.sin, math.pi


# ---------- Figur-Aktionen: Haltung zur Zeit u (Sekunden) ----------
def aktion(h, name, u, d, S, home):
    """Setzt Haltung, Ort und Gesicht. S = Koerpergroesse, home = Standort."""
    x, y = home
    P, loc, rot = dict(arm=(0, 22, 0), fore=(0, -10, 0)), [x, y, 0], [0, 0, 0]
    F = dict(look=(0.08 * sin(u * 2), 0), mouth=0.35 + 0.08 * sin(u * 11), width=0.9, brow=0.2, blink=blink(u, off=1.6))
    k = smooth(u, 0, 0.25)
    P["head"] = (0, 4 * sin(u * 2.2), 0)
    P["spine"] = (0, 1.5 * sin(u * 2), 0)
    if name == "fragen":
        P.update(arm=(0, mix(24, 14, k), 0), fore=(-25 * k, -78 * k, 0), hand=(0, -25 * k, 0), head=(0, 10 * sin(u * 2.4), 0))
        F.update(brow=1, mouth=0.4, width=0.75)
    elif name == "staunen":
        P.update(arm=(0, 8, 0), fore=(0, -25, 0), head=(-8 * k, 3 * sin(u * 3), 0))
        F.update(look=(0, 0.35), mouth=1.0, width=0.75, brow=1.2)
    elif name == "erschrecken":
        j = max(0, sin(min(pi, u * 9))) * 0.12
        loc[2] = j
        P.update(arm=(0, -28 * k, 0), fore=(-10, -55 * k, 0), hand=(0, -20, 0), head=(-6, 0, 2 * sin(u * 45)))
        F.update(mouth=1.4, width=0.8, brow=1.6, blink=0, look=(0, 0))
    elif name == "winken":
        P.update(armR=(0, 36 * k, 0), foreR=(0, (74 + 14 * sin(u * 13)) * k, 0))
        F.update(mouth=0.8, width=1.1, brow=0.6)
    elif name == "jubeln":
        loc[2] = 0.09 * abs(sin(u * 7))
        P.update(arm=(0, -62 * k, 0), fore=(0, -24 + 8 * sin(u * 14), 0), leg=(0, -4, 0))
        F.update(mouth=1.2, width=1.15, brow=0.9)
    elif name == "zeigen":
        P.update(armL=(0, -34 * k, 0), foreL=(0, 4, 0), head=(0, 0, 18 * k))
        F.update(look=(0.35, 0), mouth=0.6)
    elif name == "denken":
        P.update(armR=(-14 * k, 44 * k, 0), foreR=(-34 * k, 116 * k + 5 * sin(u * 12), 0), head=(4, 8 * k, 0))
        F.update(look=(0.3, 0.35), mouth=0.2, width=0.6, brow=0.8)
    elif name in ("gehen", "rennen"):
        run = name == "rennen"
        w, A, K = u * (13 if run else 8.2), (42 if run else 27), (80 if run else 42)
        la, ra = -A * sin(w), A * sin(w)
        lk, rk = K * max(0, math.cos(w)), K * max(0, -math.cos(w))
        drop = min(0.39 * (1 - math.cos(math.radians(a))) + 0.375 * (1 - math.cos(math.radians(a + q))) for a, q in ((la, lk), (ra, rk)))
        loc[2] = -drop * S + (0.05 * abs(math.cos(w)) if run else 0)
        P.update(legL=(la, 0, 0), shinL=(lk, 0, 0), legR=(ra, 0, 0), shinR=(rk, 0, 0), armL=(ra * 1.1, 26, 0), armR=(la * 1.1, -26, 0),
                 foreL=(-70 if run else -25, 0, 0), foreR=(-70 if run else -25, 0, 0), chest=(8 if run else 3, 0, 6 * sin(w)))
        rot[2] = 38 if run else 15
        F.update(mouth=0.8 if run else 0.5, brow=0.6)
    elif name == "huepfen":
        q = abs(sin(u * 6.5))
        loc[2] = 0.20 * q * S
        P.update(arm=(0, 22 - 50 * q, 0), leg=(-12 * (1 - q), 0, 0), shin=(24 * (1 - q), 0, 0))
        F.update(mouth=0.9, brow=0.8)
    elif name == "tanzen":
        q = sin(u * 9)
        loc[0] += 0.05 * q
        P.update(armL=(0, -30 * q - 10, 0), armR=(0, -30 * q + 10, 0), foreL=(0, -50, 0), foreR=(0, 50, 0), spine=(0, 8 * q, 0), legL=(0, -6 * q, 0), legR=(0, -6 * q, 0), head=(0, -8 * q, 0))
        F.update(mouth=0.9, width=1.1, brow=0.7)
    elif name == "zittern":
        q = sin(u * 48)
        loc[0] += 0.007 * q
        P.update(arm=(-25, 30, 0), fore=(-75, 40, 0), head=(8, 2 * q, 3 * q), spine=(6, 0, 2 * q))
        F.update(mouth=0.5, width=1.0, brow=1.4)
    elif name == "schwanken":
        q = 9 * sin(u * 5)
        rot[1] = q
        P.update(arm=(0, -2 + 8 * sin(u * 5 - 1), 0), fore=(0, -22, 0), head=(0, -q, 0))
        F.update(look=(0.45 * sin(u * 12), 0.35 * math.cos(u * 12)), mouth=0.7, width=0.75, brow=0.8, blink=0)
    elif name == "umfallen":
        q = min(1, max(0, (u - 0.25) / 0.5)) ** 2
        rot[0] = -86 * q + (3 * sin((u - 0.75) * 25) * math.exp(-(u - 0.75) * 8) if u > 0.75 else 0)
        loc[1] += 0.2
        loc[2] = 0.14 * q * S
        P.update(arm=(0, -20 * k, 0), fore=(0, -20, 0), head=(0, 0, 0))
        F.update(mouth=1.1, width=0.8, brow=1.2, blink=1 if u > 0.8 else 0)
    elif name == "schlafen":
        rot[:] = [0, 0, 0]
        P.update(head=(14 + 3 * sin(u * 2.5), 10, 0), chest=(4 + 2 * sin(u * 2.5), 0, 0))
        F.update(mouth=0.3 + 0.3 * max(0, sin(u * 2.5)), width=0.6, brow=0, blink=1)
    elif name == "schweben":
        loc[2] = 0.18 + 0.05 * sin(u * 2)
        rot[:] = [8 * sin(u * 1.3), 10 * sin(u * 1.1), 12 * sin(u * 0.9)]
        P.update(arm=(0, -12 + 6 * sin(u * 2), 0), fore=(-10, -20, 0), leg=(-12, -8, 0), shin=(22, 0, 0))
        F.update(mouth=0.7, brow=0.9)
    elif name == "traurig":
        P.update(arm=(0, 30, 0), head=(20 * k, 0, 4 * sin(u * 2)), spine=(5, 0, 0), chest=(8 * k, 0, 0))
        F.update(look=(0, -0.4), mouth=0.15, width=0.7, brow=2.0)
    elif name == "bauchhalten":
        P.update(arm=(-18, 28, 0), fore=(-92 * k, 52 * k, 0), spine=(8 * k, 0, 2 * sin(u * 9)), head=(10 * k, 0, 0))
        F.update(look=(0, -0.4), mouth=0.6, width=1.0, brow=1.6)
    elif name == "kopfhalten":
        P.update(arm=(-12, -48 * k, 0), fore=(-30 * k, -118 * k, 0), head=(6, 5 * sin(u * 10), 0))
        F.update(mouth=0.7, width=0.9, brow=1.8)
    return P, loc, rot, F


def scene(s, n, dur):
    """Baut Einstellung s. Rueckgabe: Stage und update(u)."""
    hg = s.get("hintergrund", "blau")
    top, low, fl = HG[hg]
    st = Stage(top, low, fl or (0, 0, 0), has_floor=fl is not None)
    ups = []
    if hg == "weltraum":
        sm, rng = D.mat((1, 1, 1), 0.5, 2.5), random.Random(n)
        for _ in range(70):
            ball("Stern", (rng.uniform(-2.2, 2.2), 3, rng.uniform(-2, 4)), rng.uniform(0.004, 0.014), sm, 8)
    fig, kam = s.get("figur"), s.get("kamera", {})
    blick, bew = kam.get("blick", "ganz" if fig else "objekt"), kam.get("bewegung", "ran")
    zc, hc = BLICK[blick]
    xc, floor = 0.0, fl is not None
    if fig:
        typ = fig.get("typ", "mann")
        baby = typ == "baby"
        S = {"mann": 1.0, "frau": 0.96, "kind": 0.72, "baby": 1.3}[typ]
        glas = "glas" in (fig.get("aussehen"), fig.get("verwandeln"))
        shirt = D.col(fig.get("shirt"), {"mann": "orange", "frau": "tuerkis", "kind": "gelb"}.get(typ, "weiss"))
        fu = fig.get("fuellen")
        h = Human(BABY if baby else ADULT, shirt=shirt, with_glass=glas, clothed=fig.get("aussehen") != "glas", face=True,
                  hair="lang" if typ == "frau" else "kurz", hair_col=(0.30, 0.12, 0.03) if typ == "frau" else (0.45, 0.24, 0.06) if typ == "kind" else (0.10, 0.045, 0.02),
                  kind=(fu or {}).get("stoff", "wasser"))
        home = (fig.get("x", 0.0), 0.0)
        act = fig.get("aktion", "stehen")
        gr = fig.get("groesse", 1.0)
        tall = 0.78 * S if baby else 1.8 * S
        f = tall / 1.8 if gr == 1.0 else 1.0
        S, tall = S * gr, tall * gr
        zc, hc, xc = zc * f, hc * max(f, 0.80), home[0] * (0 if blick in ("ganz", "weit") and s.get("dinge") else 1)
        sit = dict(leg=(-82, 0, 26), shin=(22, 0, 0), foot=(-20, 0, 0)) if baby else {}

        def setp(u):
            P, loc, rot, F = aktion(h, act, u, dur, S, home)
            if sit:
                P = {k: v for k, v in P.items() if not k.startswith(("leg", "shin", "foot"))}
                P.update(sit)
            if baby:
                loc[2] -= 0.135 * S
            h.pose(**P)
            h.place(loc, rot, S)
            h.face(**F)
        setp(dur * 0.8)
        L, base = None, -0.03
        if fu:
            L = level_for(h.body, min(0.995, fu["bis"] / 100), 2500)
        if "skelett" in fig.get("innen", []):
            D.skelett(h)
        for o in [q for q in fig.get("innen", []) if q != "skelett"]:
            loc, size, bone = D.IM_KOERPER[o]
            e = D.make(o)
            e.scale, e.location = (size,) * 3, loc
            h.pose()
            h.place()
            bpy.context.view_layer.update()
            pb = h.rig.pose.bones[bone]
            e.parent, e.parent_type, e.parent_bone = h.rig, "BONE", bone
            e.matrix_parent_inverse = (h.rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))).inverted()
            if o == "herz":
                ups.append(lambda u, e=e, size=size: setattr(e, "scale", (size * (1 + 0.10 * max(0, sin(u * 9)) ** 3),) * 3))
        if fig.get("innen"):
            h.show(water=False)
        morph = fig.get("verwandeln") == "glas"
        if glas and not morph:
            h.set(ghi=-9)

        def fig_up(u):
            setp(u)
            if not glas:
                return
            if morph:
                scan = mix(tall + 0.35, -0.1, smooth(u, 0.1, min(1.0, dur * 0.5)))
                h.set(hi=scan, ghi=scan)
                h.show(clothes=scan > -0.05)
            if fu:
                a = min(1.0, dur * 0.5) if morph else 0.1
                k = smooth(u, a, min(dur - 0.15, a + 1.2))
                q = math.exp(-max(0, u - a - 1) * 2) * k
                h.set(lvl=mix(base, L, k) if k > 0 else -9, ph=u * 10, amp=0.004 + 0.009 * q, tilt=0.09 * sin(u * 8) * q + (0.25 * sin(u * 5 - 1.2) if act == "schwanken" else 0),
                      rise=-u * 0.35, freq=24, foam=0.012)
            elif not fig.get("innen"):
                h.set(lvl=-9)
        ups.append(fig_up)
        h.home_x = home[0]

    for di, d in enumerate(s.get("dinge", [])):
        e = D.make(d["name"], d.get("farbe"), d.get("text"), d.get("teile"))
        size, (x, z) = d.get("groesse", 0.4 if fig else 0.9), d.get("ort", [0, 0.95])
        y = -0.55 if fig and d.get("davor", True) else (0.6 if fig else 0.0)
        cnt, mus = d.get("anzahl", 1), d.get("muster", "reihe")
        rng = random.Random(di * 7 + n)
        items = [e] + [D.clone(e) for _ in range(cnt - 1)]
        if not floor and d["name"] in ("erde", "mond", "sonne"):
            pass
        for i, o in enumerate(items):
            c = (i - (cnt - 1) / 2)
            if cnt == 1:
                p = Vector((x, y, z))
            elif mus == "reihe":
                p = Vector((x + c * min(size * 1.12, 1.25 / cnt), y, z))
            elif mus == "turm":
                p = Vector((x + rng.uniform(-0.03, 0.03), y, z + size * (0.5 + i * 0.82)))
            elif mus == "explosion":
                p = Vector((x, y, z))
            elif mus == "karussell":
                p = Vector((x, 0, z))
            elif mus in ("trupp", "rudel"):
                p = Vector((x + rng.uniform(-0.16, 0.16), y + rng.uniform(-0.1, 0.3), z + (c * 0.22 if mus == "trupp" else rng.uniform(-0.35, 0.45))))
            elif mus == "fliessband":
                p = Vector((x + c * 0.42, y, z))
            elif mus == "kreis":
                a = 2 * pi * i / cnt
                p = Vector((x + 0.45 * math.cos(a), y, z + 0.45 * sin(a)))
            elif mus == "haufen":
                r = int((-1 + math.sqrt(1 + 8 * i)) / 2)
                q = i - r * (r + 1) // 2
                rows = int((-1 + math.sqrt(1 + 8 * (cnt - 1))) / 2)
                p = Vector((x + (q - r / 2) * size * 0.95, y + 0.02 * q, size / 2 + (rows - r) * size * 0.85))
            else:
                p = Vector((x + rng.uniform(-0.62, 0.62), y + rng.uniform(-0.2, 0.7), rng.uniform(0.15, 1.75)))
            t0 = d.get("start", 0.0) * dur + (0 if cnt == 1 or mus in ("explosion", "karussell", "trupp", "rudel", "fliessband") else i * min(0.12, dur * 0.4 / cnt))
            ph = 2 * pi * i / cnt if mus == "karussell" else rng.uniform(0, 6.28)
            rx, rz = rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4)
            ups.append(ding_up(o, d, p, size, t0, dur, ph, rx, rz, mus if cnt > 1 else None, floor))

    def cam(u):
        f = smooth(u, 0, dur)
        h0 = hc * (1 + 0.14 * math.exp(-u * 11))
        pos, at, h1, roll = Vector((0.25, -5.2, zc + 0.75)), Vector((xc, 0, zc)), h0, 0
        if bew == "ran":
            h1 = h0 * mix(1.06, 0.86, f)
        elif bew == "weg":
            h1 = h0 * mix(0.82, 1.06, f)
        elif bew in ("links", "rechts"):
            pos.x = mix(1.3, -1.3, f) * (1 if bew == "links" else -1)
        elif bew == "kreis":
            a = mix(-0.75, 0.75, f)
            pos.x, pos.y = 5.2 * sin(a), -5.2 * math.cos(a)
        elif bew == "hoch":
            at.z += mix(-0.20, 0.06, f) * hc
        elif bew == "runter":
            at.z += mix(0.20, -0.04, f) * hc
        elif bew == "rein":
            inn = (fig or {}).get("innen") or ["herz"]
            q = min(1, max(0, (u - 0.15) / max(0.5, dur * 0.8))) ** 1.6
            zt, wide = (1.15, 0.8) if inn[0] == "skelett" else (D.IM_KOERPER[inn[0]][0][2], D.IM_KOERPER[inn[0]][1] * 2.1)
            at.z, h1 = mix(zc, zt, smooth(u, 0.1, dur * 0.7)), h0 * (wide / hc) ** q
            pos.z = at.z + 0.75
            pos.x = mix(1.6, -0.4, f)
        elif bew == "wackeln":
            q = 0.022 * hc * math.exp(-u * 1.5)
            at += Vector((q * sin(u * 55), 0, q * sin(u * 47)))
            roll = 1.5 * sin(u * 40) * math.exp(-u * 1.5)
        # leichte Handkamera, damit kein Bild ganz still steht
        at += Vector((sin(u * 1.9 + n) + 0.5 * sin(u * 4.3), 0, math.cos(u * 2.3 + n) + 0.5 * sin(u * 5.1))) * 0.0035 * h1
        # Platz fuer Untertitel: Motiv etwas nach oben
        at.z += 0.01 * h1
        pos.x += at.x
        st.look(pos, at, h1, roll)

    def up(u):
        for q in ups:
            q(u)
        cam(u)
    return st, up


# Flache Dinge: ganz herumgedreht wären sie von der Seite nur ein Strich, darum pendeln sie.
FLACH = ("text", "fragezeichen", "ausrufezeichen", "pfeil", "haken", "kreuz", "handy", "uhr", "muenze", "stern", "blitz")


def ding_up(o, d, p, size, t0, dur, ph, rx, rz, mus, floor):
    eff = d.get("effekt", "still")
    ziel = Vector((d["nach"][0], p.y, d["nach"][1])) if d.get("nach") else None
    dreh = math.radians(d.get("dreh", 0))
    an = not d.get("sofort", False)

    def up(u):
        w, sq = u - t0, 0.0
        s = size * (pop(w, 0, 0.28) if an and eff not in ("fallen", "wachsen") else 1)
        q, r = p.copy(), [0, dreh, 0]
        if d.get("bis") and u > d["bis"] * dur:
            s = 0
        if ziel is not None and mus in ("trupp", "rudel"):
            q = p + (ziel - Vector((d["ort"][0], p.y, d["ort"][1]))) * min(1, max(0, u / max(0.4, dur * 0.45))) ** 2
            if u > dur * 0.45:
                q += Vector((0.05 * sin(u * 21 + ph), 0, 0.04 * sin(u * 26 + ph * 2)))
        elif ziel is not None:
            q = p.lerp(ziel, smooth(u, t0 + 0.15, max(t0 + 0.4, dur * 0.85)))
        if eff == "drehen":
            if d["name"] == "sonne":  # die Strahlen liegen flach: wie ein Rad drehen, von der Seite sieht man sie nicht
                r[1] += w * 0.8
            else:
                r[2] = 0.6 * sin(w * 4) if d["name"] in FLACH else w * 2.6
        elif eff == "huepfen":
            q.z += 0.16 * abs(sin(w * 6.5))
            sq = 0.16 * (1 - abs(sin(w * 6.5))) ** 3 - 0.05
        elif eff == "puls":
            s *= 1 + 0.12 * max(0, sin(w * 9)) ** 3
        elif eff == "schweben":
            q.z += 0.035 * sin(w * 3 + ph)
            r[1] += 0.10 * sin(w * 2.1 + ph)
            r[2] = 0.3 * sin(w * 1.4 + ph)
        elif eff == "fallen" and mus != "regen":
            T = 0.42
            k = w / T
            if k < 1:
                q.z += 2.4 * (1 - max(0, k) ** 2)
            else:
                q.z += 0.14 * abs(sin((k - 1) * 4)) * math.exp(-(k - 1) * 2.4)
                # Zeichentrick: beim Aufprall platt, dann nachfedern
                sq = 0.34 * math.exp(-(w - T) * 8) * math.cos((w - T) * 20)
            r[0] += (1 - min(1, max(0, k))) * rx * 4
        elif eff == "wachsen":
            s = size * mix(0.12, 1.0, smooth(u, t0, t0 + max(0.5, (dur - t0) * 0.8)))
        elif eff == "schrumpfen":
            s *= mix(1.0, 0.18, smooth(u, t0 + 0.2, dur))
        elif eff == "zittern":
            q.x += 0.012 * sin(w * 50)
            r[1] += 0.05 * sin(w * 43)
        elif eff == "kreisen":
            a = w * 2.4 + ph * (mus is not None)
            q.x, q.y, q.z = p.x * math.cos(a) + 0.5 * sin(a) * (abs(p.x) < 0.1), 0.6 * sin(a) * (1 if abs(p.x) > 0.1 else 0) + p.y * 0.2, p.z
        elif eff == "wirbeln":
            r = [w * 3 * rx * 5, w * 3, w * 3 * rz * 5]
        if mus == "explosion":
            el = 2.4 * rz
            k = max(0, w)
            sp = 1.1 * (1 - math.exp(-k * 3.2)) * (0.45 + abs(rx) * 1.5)
            q = p + Vector((math.cos(ph) * math.cos(el), -0.5 * sin(el) * (1 if rx > 0 else -0.6), sin(ph) * math.cos(el))) * sp - Vector((0, 0, 0.16 * k * k))
            s = size * min(1, k * 14) * (0.6 + abs(rz) * 1.4)
        elif mus == "karussell":
            a = ph + u * 2.6
            q = Vector((p.x + 0.56 * sin(a), 0.56 * math.cos(a), p.z + 0.10 * sin(2 * a + 1)))
        elif mus == "fliessband":
            q.x = (p.x + u * 0.9 + 1.26) % 2.52 - 1.26
        if mus == "regen":
            sp = 1.5 + abs(rx) * 2
            q.z = (p.z - u * sp) % 2.5 - 0.3
            s = size
        elif mus == "schwarm":
            q += Vector((0.05 * sin(u * 2 + ph), 0.05 * math.cos(u * 1.7 + ph), 0.05 * sin(u * 2.3 + ph * 2)))
        s = max(s, 0.0001)
        o.location, o.rotation_euler, o.scale = q, r, (s * (1 + sq * 0.6), s * (1 + sq * 0.6), s * (1 - sq))
    return up


def kinder(o):
    for c in o.children:
        yield c
        yield from kinder(c)
