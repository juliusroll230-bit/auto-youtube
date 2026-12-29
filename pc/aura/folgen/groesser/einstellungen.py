"""Die Einstellungen der Folge "In dieser Stadt kann ich alles größer machen". Jede Funktion baut ihre Szene und gibt eine Funktion bild(t) zurück (t = Sekunden seit Schnitt)."""
from kopf import *
from zeit import LACHT, MOND_RUHE, MOND_SCHREI, Mond, schnipp

DU = ("#d9708f", 150, .75)
TK = "#5ff5e6"


def feder1(x, w=17, d=6.5):
    """wächst mit Überschwingen von 0 auf 1"""
    return feder(x, w, d)


class Leute:
    """Vier Leute auf dem Platz: "geht", "rennt" (weg von der Taube) oder "steht" (starrt)."""
    PLAN = [(0, -3.3, 3.4, 82), (4, 3.4, 5.4, -76), (5, 2.7, 8.4, -58), (2, -2.6, 8.0, 60)]

    def __init__(self, n=4):
        self.p = [(F.leute(i), x, y, d) for i, x, y, d in self.PLAN[:n]]

    def stell(self, t, art="geht", ab=0.0, blick=0):
        for j, (p, x, y, d) in enumerate(self.p):
            v = V((math.sin(R(d)), -math.cos(R(d)), 0))
            if art == "geht":
                q = t + ab
                p.pose(ort=V((x, y, 0)) + v * .62 * q, dreh=d, l=(-.55, -.35 * math.sin(6 * q + j), .25), r=(.55, .35 * math.sin(6 * q + j), .25), **p.lauf(q + j * .3, 1.5, .40, .22))
                p.g.setzen(**LACHT)
            elif art == "rennt":
                q, s = t + ab, -1 if x < 0 else 1
                d2 = s * 38
                v = V((math.sin(R(d2)), -math.cos(R(d2)), 0))
                p.pose(ort=V((x * .8, y, 0)) + v * 2.4 * q, dreh=d2, neig=(14, 0, 0), kopf=(-12, 0, 0), l=(-.64, -.36 + .1 * math.sin(20 * q), 1.38), r=(.64, -.36 - .1 * math.sin(20 * q), 1.38), handl="flach", handr="flach", **p.lauf(q + j * .2, 2.6, .52, .40))
                p.g.setzen(**ANGST)
            else:
                p.pose(ort=(x, y, 0), dreh=160 if y < 9 else 0, kopf=(blick, 0, 0))
                p.g.setzen(**ANGST)


def bram_mit_eis(b, e, t, g=1.0, ort=(1.45, .95, 0), dreh=-24, gesicht=None, kipp=0.0, eisbei=(.22, -.58, .46), **w):
    """Bram hält das Eis (Griff in der rechten Hand, ab g > 2 mit beiden Armen)."""
    bx = lerp(eisbei, (.50, -.80, .62), min(1, (g - 1) / 3))
    e.location, e.rotation_euler, e.scale = bx + V((0, -.10 * (g - 1) * .3, 0)), (R(8 - 5 * min(1, g - 1)), R(kipp), 0), (g,) * 3
    if g > 2:
        a = dict(l=(-.12, -.80, .82), r=(.80, -.34, .95), handl="halten", handr="halten")
    else:
        a = dict(r=bx + V((.13, .10, .0)), handr="halten", l=(-.70, -.20, .10), handl="locker")
    a.update(w)
    b.pose(**dict(dict(ort=ort, dreh=dreh, hoch=-.02 + .01 * math.sin(t * 3)), **a))
    b.g.setzen(**(gesicht or LACH))


def keks_hand(h):
    """Kleiner Keks in der rechten Hand des Helden"""
    e, l, r = X.keks(.13)
    e.parent = h.p.rumpf
    return e


def keks_stell(e, bx, dr=(0, 0, 0)):
    e.location, e.rotation_euler = bx, [R(w) for w in dr]
    return dict(r=V(bx) + V((.115, .09, -.05)), handr="halten")


def strahl(n=3):
    """Leuchtkugel mit Schweif, die vom Finger fliegt."""
    st = [ding(kugel(.075, 16), licht_stoff("#d8fffa", 16, "strahl")), ding(kugel(.15, 20), W.gluehen(TK, 7, .8, 1.6))]
    sw = [ding(kugel(.05 * (1 - i / 14), 10), licht_stoff(TK, 9, "schweif")) for i in range(12)]

    def f(bahn, u):
        an = 0 < u < 1
        for i, o in enumerate(st + sw):
            k = u if i < 2 else u - .035 * (i - 1)
            o.hide_render = not (an and k > 0)
            if an and k > 0:
                o.location = bahn(k)
    return f


def bogen(a, b, hoch=.4):
    return lambda u: lerp(a, b, u) + V((0, 0, hoch * 4 * u * (1 - u)))


def staub(n=10, farbe="#d8b8a8", r=1.0, saat=2):
    """Staubwolken, die am Boden nach außen rollen"""
    z = N.zufall(saat)
    wo = [(ding(kugel(1, 20, lambda p, i=i: p * (1 + .28 * N.rausch(p + V((i, 0, 0)), 1.4))), W.rauch(farbe, .55, 1.2, .15)), z.uniform(0, 6.28), z.uniform(.7, 1.3)) for i in range(n)]

    def f(t, ort, weit, ab=0.0, zeit=.9):
        u = (t - ab) / zeit
        for i, (o, w, g) in enumerate(wo):
            o.hide_render = not 0 < u < 1
            if 0 < u < 1:
                q = raus(u, 2)
                o.location = V(ort) + V((math.cos(w), math.sin(w), 0)) * weit * (.45 + .75 * q) * g + V((0, 0, .18 * weit * q * g))
                o.scale = (weit * (.12 + .24 * q) * g * r,) * 3
                o.active_material.node_tree.nodes["sicht"].outputs[0].default_value = (1 - u) ** 1.1
    return f


def kiste(ort, g=.62, dreh=14):
    e = leer("kiste", None, ort, (0, 0, dreh))
    ding(klotz(g, g, g, .08, arc=1, flach=1), stoff("#a06a3c", "holz"), e, (0, 0, g / 2))
    for z in (.07, g - .07):
        ding(klotz(g * 1.05, g * 1.05, g * .15, .2, arc=1, flach=1), stoff("#5a3522", "holz"), e, (0, 0, z))
    return e


def c01():
    stadt(dunst=DU)
    h, b, e, L = Held(False), F.bram(), None, Leute()
    e = X.eis(b.rumpf)
    lampen((.4, 0, 1.9), 350, 130, d=1.15)
    rg = ringe(4, "#8ffff2", 9, .03)
    ta = Q.Taube(1.25)
    TS = 1.80
    su = strahl()

    def f(t):
        G = START["c01"] + t
        L.stell(t)
        x = feder1((t - TS - .10) / 1.0)
        g = 1 + 5.6 * x
        ta.stell((-1.35 + .12 * t, .35, 0), 60 + 30 * math.sin(t * 2), 0, (18 * max(0, math.sin(t * 5)), 0))
        sch = dict(lid=(70, 70), unterlid=(-80, -80), braue=(-16, -16), brauez=(.05, .05), mund=(.15, .03, .24), zaehne=1)
        bram_mit_eis(b, e, t, g, (1.35, .55, 0), -20, LACH if t < TS + .15 else sch, kipp=5 * math.sin(t * 9) * (x > .3), eisbei=(.10, -.62, .72), neig=(-10 * min(1, x), 0, 3 * math.sin(t * 9) * (x > .3)), kopf=(K(t, (TS, 8), (TS + .3, -22)), 0, 0))
        steht(h, t, G, ort=(-.35, -.25, 0), dreh=4, r=(.50, -.10, .04), handr="locker", kopf=(0, 0, K(t, (0, 14), (.9, 0), (1.75, 0), (2.3, 14))), gesicht=dict(braue=(-4, K(t, (1.4, 3), (1.75, 14))), blick=(K(t, (1.95, 0), (2.25, 12)), 0)), wind=(.35 + .8 * math.exp(-3 * abs(t - TS - .15)) * (t > TS), (.6, .5), 6), **schnipp(t, TS))
        bpy.context.view_layer.update()
        su(bogen(h.p.haende["l"].w.matrix_world.translation, (1.3, -.3, 1.8), .7), (t - TS) / .14)
        ring_stell(rg, t, (1.2, -.2, 2.0), (0, -1, 0), 4.2, .6, TS + .12, .08)
        q = raus(max(0, t - TS - .05) / .6, 3)
        cam(lerp(lerp((-1.3, -5.0, 1.25), (-.10, -4.3, 1.75), raus(t / 1.8, 2)), (.20, -6.6, 1.0), q) + hand(t) + zitter(t, 1.8 * glocken(t, (TS + .1,))), lerp((.10, 0, 1.95), (.35, 0, 2.75), q), 26, K(t, (0, -7), (1.7, 1), (2.6, 3)))
    return f


def c02():
    stadt(dunst=DU)
    h, b, L = Held(False), F.bram(), Leute()
    e = X.eis(b.rumpf)
    lampen((.3, 0, 1.9), 350, 140, d=1.1)
    tr = X.Kruemel(10, 4, (.03, .07), ("#ff9ab8", "#fff0d0"))

    def f(t):
        G = START["c02"] + t
        L.stell(t, ab=3)
        w = 9 * math.sin(t * 5.2)
        bram_mit_eis(b, e, t, 6.6, (1.35 + .16 * math.sin(t * 5.2), 1.15, 0), -14, dict(lid=(-40, -34), unterlid=(-20, -20), braue=(22, 22), brauez=(.0, .0), mund=(.16, -.02, .10), zaehne=2), kipp=w, neig=(-6, w * .6, 0), kopf=(-8, 16 * math.sin(t * 5.2), 0), **b.lauf(t, 1.7, .20, .22))
        zu = K(t, (.75, 0), (1.05, 1), (1.45, 1), (1.7, .4))              # Achselzucken
        steht(h, t, G, ort=(-.30, -.55, 0), dreh=2, hoch=.035 * zu, links=lerp((-.48, -.08, .02), (-.66, -.40, .52), zu), r=lerp((.50, -.10, .04), (.66, -.40, .52), zu), handl="flach" if zu > .3 else "locker", handr="flach" if zu > .3 else "locker", poll=(-.6, .6, -.6), polr=(.6, .6, -.6), hdl=(0, -70 * zu, 0), hdr=(0, 70 * zu, 0),
              kopf=(0, 7 * zu, K(t, (0, 22), (.35, 22), (.65, 0))), gesicht=dict(blick=(K(t, (0, 16), (.3, 16), (.6, 0)), 0), braue=(-4 - 12 * zu, 3 - 12 * zu), brauez=(.01 + .02 * zu,) * 2), wind=(.3, (.6, .5), 6))
        tr.stell(t, (1.2, -.1, 3.6), .8, 2.6, (.7, .2, .3), ab=.3)
        cam(lerp((-.55, -4.5, 1.75), (-.20, -4.1, 1.85), weich(t / 1.7)) + hand(t), V((.22, 0, 2.25)), 27, K(t, (0, 4), (1.7, -1)))
    return f


def c03():
    stadt(dunst=DU)
    h, L = Held(False), Leute()
    lampen((0, 0, 1.9), 340, 150)
    ke = keks_hand(h)
    kiste((.98, .42, 0), .80, 18)
    ta = Q.Taube(1.35)

    def f(t):
        G = START["c03"] + t
        L.stell(t, ab=1)
        v = K(t, (.15, (.26, -.50, .50)), (.7, (.24, -.62, .74)), (1.6, (.24, -.62, .74)), (2.1, (.20, -.62, .78)))
        a = keks_stell(ke, V(v) + V((0, 0, .006 * math.sin(t * 5))), (-8, 0, -12))
        # Taube landet auf der Kiste und schielt auf den Keks
        u = weich((t - .5) / .5)
        ta.stell(lerp((2.6, .9, 2.6), (.98, .42, .80), u) + V((0, 0, .10 * abs(math.sin(t * 9)) * (1.6 < t < 1.95))), K(t, (.9, -70), (1.3, -28)), -10 * (1 - u), (K(t, (1.2, 0), (1.5, -6)), K(t, (1.3, 0), (1.45, -26), (1.9, -26), (2.0, -10))))
        zeig = weich((t - 1.0) / .3)
        steht(h, t, G, dreh=-2, links=lerp((-.48, -.08, .02), (-.58, -.52, 1.02), zeig), handl="zeig" if zeig > .3 else "locker", poll=(-.8, .3, -.9), hdl=(180 * zeig, 0, 0) if False else (0, 0, 0),
              kopf=(K(t, (.3, 4), (.9, 4), (1.2, 0)), K(t, (0, 0), (2, 4)), K(t, (.2, 8), (.9, 8), (1.2, 0))), gesicht=dict(blick=(K(t, (.2, 10), (.9, 10), (1.1, 0)), K(t, (.2, -14), (.9, -14), (1.1, 0))), schief=.035), wind=(.35, (.6, .5), 6), **a)
        cam(lerp((.50, -3.5, 1.85), (.22, -2.95, 1.98), weich(t / 2.4)) + hand(t), lerp((.16, 0, 1.86), (.22, 0, 1.92), t / 2.4), 33, K(t, (0, -4), (2.4, 1)), (.1, -.5, 1.9), 2.0)
    return f


def c04():
    stadt(dunst=DU)
    h, L = Held(False), Leute()
    lampen((.5, 0, 1.9), 380, 150, d=1.15)
    ke = keks_hand(h)
    kiste((1.35, -.10, 0), .80, 18)
    ta = Q.Taube(1.35)
    su, rg, fk = strahl(), ringe(3, "#8ffff2", 9, .02), funken(26)
    TS, TT = .42, .85

    def f(t):
        G = START["c04"] + t
        L.stell(t, ab=2.2)
        hu = K(t, (0, 0), (TT, 0), (TT + .01, 1), (2.5, 1))
        q = max(0, t - TT)
        ta.stell((1.35, -.10, .80 + .5 * math.sin(math.pi * min(1, q / .28)) * hu * .4), -34 + 24 * weich(q / .5), 0, (-8 * hu, K(t, (0, -26), (TT, -26), (TT + .2, 26), (1.5, 26), (1.6, -20))))
        g = 1.35 * (1 + .55 * feder1(q, 22, 7) * hu + .05 * hu * math.sin(t * 26) * math.exp(-1.2 * q))
        ta.e.scale = (g,) * 3
        a = keks_stell(ke, K(t, (0, (.32, -.62, .78)), (1.1, (.32, -.62, .78)), (1.5, (.22, -.62, .74))), (-8, 0, -14))
        s = schnipp(t, TS, ziel=(-.50, -.60, 1.06), zurueck=1.2)
        steht(h, t, G, ort=(-.45, -.20, 0), dreh=8, kopf=(K(t, (1.0, 0), (1.25, 6), (1.6, 0)), 0, K(t, (0, 14), (.75, 14), (.95, 34), (1.25, 34), (1.45, 0))), gesicht=dict(blick=(K(t, (0, 12), (.8, 12), (.95, 18), (1.3, 14), (1.5, 0)), K(t, (0, -8), (.8, -8), (.95, 0))), braue=K(t, (.85, (-4, 3)), (1.0, (-16, -16)), (1.5, (2, 2)))), wind=(.35, (.6, .5), 6), **a, **s)
        bpy.context.view_layer.update()
        o = h.p.haende["l"].w.matrix_world.translation
        su(bogen(o, (1.32, -.2, 1.10), .55), (t - TS) / (TT - TS))
        ring_stell(rg, t, (1.35, -.25, 1.15), (0, -1, 0), 1.5, .5, TT, .08)
        for i, (k, w, r1, r2) in enumerate(fk):
            u = (t - TT) / (.5 + .5 * r1)
            k.hide_render = not 0 < u < 1
            if 0 < u < 1:
                k.location = V((1.35, -.3, 1.15)) + V((math.cos(w), -.5 * r2, math.sin(w))) * (.25 + 1.1 * raus(u) * (.5 + r1)) - V((0, 0, .6 * u * u))
                k.scale = (1 - u,) * 3
        cam(lerp((.10, -4.5, 1.65), (.30, -3.9, 1.80), weich(t / 2.5)) + hand(t) + zitter(t, 1.2 * glocken(t, (TT,))), lerp((.36, 0, 1.78), (.36, 0, 1.80), t / 2.5), 29, K(t, (0, 3), (2.5, -2)))
    return f


# Taube: drei Sprünge auf Hausgröße
GR = (1.6, 5.2, 12.5, 22.0)
TY = (4.2, 5.0, 7.6, 10.5)


def riese(t, T, dt=1.0):
    """Größe und Ort der Taube nach den Sprüngen T"""
    g, y = GR[0], TY[0]
    for a, g1, y1 in zip(T, GR[1:], TY[1:]):
        x = feder1((t - a) / dt)
        g, y = g + (g1 - g) * x, y + (y1 - y) * weich((t - a) / .3)
    return g, y


def c05():
    stadt(dunst=DU, leinen=False)
    h, L = Held(False), Leute()
    ta = Q.Taube(1)
    lampen((-.9, -1.2, 1.7), 300, 160)
    N.flaeche((-9, -2, 9), (0, 12, 6), "#ffd2a8", 2600, 6), N.flaeche((9, 2, 14), (0, 13, 9), "#8a8cff", 1800, 6)
    T = (.27, .87, 1.47)
    rg, st = [ringe(2, "#8ffff2", 8, .035) for _ in T], [staub(9, saat=i) for i in range(3)]

    def f(t):
        g, y = riese(t, T)
        ta.stell((.4, y, 0), 0, 0, (10 * math.sin(t * 4), 0))
        ta.stell((.4, y, 0), K(t, (0, 20), (.3, -10), (.9, 8), (1.5, -6)), 6 * glocken(t, T), (K(t, (1.5, 0), (1.9, 26)), 16 * math.sin(t * 7)))
        ta.e.scale = (g * (1 + .10 * glocken(t, T)), g * (1 + .10 * glocken(t, T)), g * (1 - .10 * glocken(t, T)))
        for i, a in enumerate(T):
            ring_stell(rg[i], t, (.4, TY[i + 1], .15), (0, 0, 1), 1.6 + 2.3 * i, .6, a, .08)
            st[i](t, (.4, TY[i + 1], .1), 1.2 + 2.0 * i, a, .8)
        L.stell(t, "rennt", ab=-.3)
        h.stell(t, ort=(-1.15, -1.0, 0), dreh=K(t, (0, 146), (1.8, 152)), links=(-.48, -.08, .02), handl="locker", r=(.50, -.10, .04), handr="locker", kopf=(K(t, (.2, 0), (1.7, -24)), 0, -10), wind=(.35 + 1.1 * glocken(t, T), (.4, -.8), 8))
        q = K(t, (0, 0), (.27, 0), (.55, .22), (.87, .22), (1.15, .55), (1.47, .55), (1.8, 1), (2.1, 1.03))
        cam(lerp((.35, -5.6, 1.35), (.55, -6.8, .60), q) + zitter(t, 2.6 * glocken(t, T)), lerp((-.1, 0, 1.45), (-.05, 0, 3.9), q), K(t, (0, 29), (.8, 24), (1.9, 18)), K(t, (0, -3), (1.4, 4), (2.1, -3)))
    return f


def c06():
    stadt(dunst=DU, leinen=False)
    b, L = F.bram(), Leute()
    ta = Q.Taube(22)
    lampen((.75, .2, 2.4), 400, 160, d=1.2)
    N.flaeche((-9, -2, 11), (0, 12, 8), "#ffd2a8", 3000, 6), N.flaeche((10, 2, 14), (0, 13, 9), "#8a8cff", 2200, 6)

    def f(t):
        G = START["c06"] + t
        o, z = lippen("bram", G)
        L.stell(t, "rennt", ab=.6)
        ta.stell((-3.0, 14.5, 0), 14, K(t, (.2, 0), (1.5, 24)), (K(t, (.5, 0), (1.6, 20)), K(t, (0, 20), (.35, 20), (.45, -16), (1.15, -16), (1.25, 12), (1.9, 12), (2.0, -10))))
        s = 1 if math.sin(t * 9) > 0 else -1
        b.pose(ort=(.95 + zitter(t, 1.2).x, .5, .05 * abs(math.sin(t * 14))), dreh=-10, neig=(-4 + 8 * o, 0, 3 * math.sin(t * 13)), kopf=(-4 - 8 * o, 3 * math.sin(t * 23) * o, 0), l=(-.64 + .03 * math.sin(t * 31), -.10, 1.50), r=(.62, -.40, 1.36), handl="zeig", handr="flach", poll=(-1, .2, 0), polr=(1, .2, 0))
        b.g.setzen(**dict(bram_rede(G, 1.2), lid=(76, 76), unterlid=(-84, -84), braue=(18, 18), brauez=(.06, .06), blick=(6 * s, 0)))
        cam(lerp((.35, -4.6, 1.35), (.55, -3.7, 1.5), raus(t / 2.5, 2)) + zitter(t, 1.0 + 1.8 * o), lerp((.35, 0, 3.10), (.42, 0, 3.0), t / 2.5) + zitter(t + 2, 1.0 * o), 23, K(t, (0, 8), (1.2, -5), (2.5, 4)))
    return f


def c07():
    stadt(dunst=DU, leinen=False)
    h, l = Held(False), F.lola()
    ta = Q.Taube(15)
    lampen((.1, -.2, 1.8), 340, 150)
    N.flaeche((-7, -3, 6), (0, 5, 3), "#ffd2a8", 900, 4), N.flaeche((7, -1, 7), (0, 5, 3), "#8a8cff", 800, 4)
    TP = 1.17
    st = staub(12, "#e8d0c8", .8, 5)

    def f(t):
        G = START["c07"] + t
        o, z = lippen("lola", G)
        pu = math.exp(-2.6 * max(0, t - TP)) * (t > TP)
        ta.stell((.55, 6.6, -1.35 - .35 * weich(t / 1.0)), 8, 8 + 5 * weich(t / 1.0), (6 + 5 * math.sin(t * 2) - 14 * pu, K(t, (0, -34), (.5, -34), (.62, 6), (1.1, 6), (1.2, -8))))
        h.stell(t, ort=(-.45, -.35, 0), dreh=6, links=(-.48, -.08, .02), handl="locker", r=(.50, -.10, .04), handr="locker", kopf=(0, 0, K(t, (.2, 26), (.7, 26), (1.0, 0))), gesicht=dict(lid=(2 - 60 * zwinker(t, [.55]),) * 2, blick=(K(t, (.2, 12), (.8, 12), (1.0, 0)), 0), braue=(-4, 8)), wind=(.35 + 2.2 * pu, (.1, -1.0), 12))
        l.pose(ort=(.52 - .06 * pu, -.15, 0), dreh=K(t, (0, 150), (.15, 150), (.45, -36)), neig=(-4 + 12 * o, 0, 0), kopf=(-12 - 6 * o, 4 * math.sin(t * 20) * o, 0), l=(-.62, -.42, .98), r=(.50, -.36, 1.30), handl="halten", handr="flach", hoch=.03 * o)
        l.g.setzen(lid=(70, 70), unterlid=(-78, -78), braue=(18, 18), brauez=(.05, .05), mund=(.12 + .08 * z, 0, .04 + .22 * o), zaehne=1 if o > .3 else 0)
        for z_, v in l.zoepfe:
            z_.rotation_euler = (R(-12 - 60 * pu + 6 * math.sin(t * 20)), R(v * 8), 0)
        st(t, (.3, 1.6, .4), 2.2, TP, .8)
        cam(lerp((.0, -4.3, 1.55), (.10, -3.7, 1.65), weich(t / 2)) + hand(t) + zitter(t, 2.4 * pu), lerp((.12, 0, 2.45), (.12, 0, 2.35), t / 2), 24, K(t, (0, -4), (2, 3)))
    return f


def c08():
    stadt(dunst=DU, leinen=False)
    h = Held(False)
    ta = Q.Taube(15)
    lampen((0, 0, 1.9), 320, 150)
    N.flaeche((-7, -3, 6), (0, 5, 3), "#ffd2a8", 900, 4), N.flaeche((7, -1, 7), (0, 5, 3), "#8a8cff", 800, 4)

    def f(t):
        G = START["c08"] + t
        ta.stell((1.35, 6.2, -3.0), 14, 13, (8, K(t, (0, -20), (.55, -20), (.65, 14))))
        steht(h, t, G, r=(.50, -.10, .04), handr="locker", kopf=(K(t, (.1, 0), (.45, 4), (.8, 0)), 0, K(t, (.1, -7), (.3, 7), (.5, -5), (.7, 0))), gesicht=dict(lid=(K(t, (0, 2), (.25, -20), (.9, 2)),) * 2), wind=(.35, (.6, .5), 6))
        cam(lerp((.10, -2.95, 1.90), (.04, -2.65, 1.95), weich(t / 1.1)) + hand(t), V((.05, 0, 2.03)), 36, K(t, (0, 3), (1.1, 0)), (0, -.35, 2.0), 1.6)
    return f


def c09():
    stadt(dunst=DU, leinen=False)
    h, l = Held(False), F.lola()
    ta = Q.Taube(22)
    lampen((-.3, -.3, 1.7), 340, 150)
    N.flaeche((-9, -4, 11), (0, 8, 7), "#ffd2a8", 2600, 6), N.flaeche((10, 0, 14), (0, 13, 9), "#8a8cff", 2000, 6)
    TS = 1.50
    rg, st = ringe(5, "#8ffff2", 9, .035), staub(14, saat=4)
    st_ = Z.Schwarm(80, licht_stoff("#9ffff4", 8, "auf"), kugel(1, 6))
    r = np.random.default_rng(6)
    P, gg = r.uniform((-2.4, -1.4, 0), (2.4, 2, 3), (80, 3)), r.uniform(.010, .030, 80)

    def f(t):
        G = START["c09"] + t
        q = max(0, t - TS)
        x = raus(q / .28, 2)
        g = 1 + 5.5 * rein(q / .25, 1.6) + .0
        ta.stell((2.2, 15.5, 0), 6, 16, (12, K(t, (0, 14), (.6, 14), (.7, -14), (1.4, -14), (1.55, 6))))
        h.stell(t, ort=(-.25, -.2, 0), dreh=K(t, (0, 4), (1.4, -2)), r=(.50, -.10, .04), handr="locker", neig=(-3 * x, 0, 0), kopf=(K(t, (0, 0), (TS, 0), (TS + .2, -8)), 0, 0), gesicht=dict(h.rede(G), lid=(2 - 60 * zwinker(t, [.9]),) * 2, braue=(-4, K(t, (.6, 3), (1.0, 14)))), wind=(.4 + 1.4 * x, (.2, .9), 9), **schnipp(t, TS))
        h.p.wurzel.scale = (g * (1 - .16 * x), g * (1 - .16 * x), g * (1 + .22 * x))
        l.pose(ort=(1.15, .5, 0), dreh=-20, kopf=(-10 - 16 * x, 0, 0), l=(-.42, -.36, 1.0), r=(.42, -.36, 1.0), handl="flach", handr="flach", hoch=-.05 * x)
        l.g.setzen(**ANGST)
        ring_stell(rg, t, (-.25, -.2, .12), (0, 0, 1), 6, .45, TS - .02, .045)
        st(t, (-.25, -.2, .1), 2.4, TS, .7)
        st_.stell(P + np.array((0, 0, 14 * q * q + 2 * q)), gg * (q > 0) * 1.0)
        cam(lerp((.30, -4.4, 1.15), (.05, -5.6, .55), x) + hand(t) + zitter(t, 2.4 * glocken(t, (TS,))), lerp((.05, 0, 1.75), (-.10, 0, 4.2), x), K(t, (0, 27), (1.45, 28), (1.7, 20)), K(t, (0, 5), (1.4, -1), (1.75, -4)))
    return f


# ---------- ueber den Wolken: alle sind riesig, die Stadt ist winzig ----------
def himmel_oben():
    """Abendhimmel hoch oben, winziges Land bei z = 0, Wolken um die Huefte."""
    hi = N.himmel(sonne=(-.12, 1, .10), wolken=.6)
    N.dunst_setzen(70, "#d9708f", .85)
    N.sonne((-.35, 1, .30), "#ff9a62", 3.2)
    ding(N.netz([(-90, -30, 0), (90, -30, 0), (90, 200, 0), (-90, 200, 0)], [(0, 1, 2, 3)], False), stoff("#7a8a48", "gras", rau=1.0, zweite="#c98a4a"))
    z = N.zufall(5)
    vor = []
    for i in range(5):
        a = W.haus(i, b=4 + (i % 3) * .7, h=(3.7, 4.3, 3.4, 4.6, 4)[i]).parent
        a.scale, a.location = (.05,) * 3, (0, -40, 0)
        vor.append(a)
    n = 0
    while n < 260:
        x, y = z.gauss(0, 3.2), z.uniform(-4.2, 14) if n % 3 else z.uniform(-4.2, 1)
        if abs(x) > 12:
            continue
        a = vor[n % 5]
        e = leer("winzig", None, (x, y, 0), (0, 0, z.uniform(0, 360)))
        e.scale = (z.uniform(.040, .058),) * 3
        for c in a.children:
            k = c.copy()
            bpy.context.scene.collection.objects.link(k)
            k.parent = e
        n += 1
    gr = stoff("#5f7f38", rau=1.0, fleck=.2)
    ba = ding(kugel(1, 8), gr, None, (0, -40, 0))
    for _ in range(140):
        k = ba.copy()
        bpy.context.scene.collection.objects.link(k)
        g = z.uniform(.05, .13)
        k.location, k.scale = (z.gauss(0, 5), z.uniform(-2.5, 18), g * .7), (g, g, g * 1.1)
    # Wolkendecke
    w = []
    we = stoff("#ffe2dc", rau=1.0, fleck=.04, leucht=.10)
    form = lambda p, i: p * (1 + .26 * N.rausch(p + V((i * 1.7, 0, 0)), 1.5))
    for i in range(38):
        s = -1 if i % 2 else 1
        y = z.uniform(1.4, 26)
        x = s * z.uniform(1.6 + .10 * y, 5 + .8 * y)
        if i < 8:
            x, y = s * (1.9 + .55 * (i // 2)), (-1.3, .5, 2.2, 3.4)[i // 2]
        g = z.uniform(.35, .62) + .05 * max(0, y)
        if i >= 30:                                                     # kleine Wolken vorn, auf Kniehoehe
            x, y, g = (-1.5, -.75, .25, 1.0, 1.7, -2.2, 2.4, .6)[i - 30], (-1.5, -1.9, -1.6, -2.0, -1.4, -1.0, -1.1, -2.4)[i - 30], .20 + .03 * (i % 3)
        o = ding(kugel(1, 26, lambda p, i=i: form(p, i)), we, None, (x, y, (.82 if i < 30 else .42) + .10 * z.random()))
        o.scale = (g * 1.6, g, g * .50)
        w.append((o, V(o.location), z.random()))

    def f(t, stoss=()):
        for o, p, a in w:
            r = V((p.x, p.y, 0))
            o.location = p + V((.05 * t, 0, .03 * math.sin(t * 1.3 + a * 6))) + r.normalized() * .30 * sum(raus((t - s) / .3) for s in stoss if t > s)
    return f


def licht_oben(ziel=(0, 0, 1.7), k=1.0):
    lampen(ziel, 420 * k, 200 * k, d=1.3)


def c10():
    wo = himmel_oben()
    h = Held(False)
    ta = Q.Taube(4.7)
    licht_oben((.1, 0, 1.8))
    N.flaeche((2.6, -4.2, 2.6), (-.8, 0, 1.9), "#ffd8b0", 260, 1.6)
    st = staub(12, "#fff0ea", 1.0, 3)
    TA = .55

    def f(t):
        wo(t, (.35,))
        x = feder1((t - .10) / 1.0, 12, 5.5)
        g = max(.05, x)
        nah = weich((t - .75) / .5)
        ta.stell((1.05, .15, 0), -52, 4 * nah + 5 * glocken(t, (TA,)), (-4 - 10 * glocken(t, (TA,)), K(t, (0, 0), (TA, 0), (TA + .12, 18), (1.1, 18), (1.2, -8))))
        h.stell(t, ort=(-.80, -.10, 0), dreh=32, r=(.50, -.10, .04), handr="locker", links=(-.48, -.08, .02), handl="locker", kopf=(0, 0, K(t, (.7, 0), (1.0, 14))), gesicht=dict(lid=(K(t, (0, 2), (.9, 2), (1.1, -10)),) * 2, braue=(-4, K(t, (.9, 3), (1.15, 16))), blick=(8, 0), schief=.045), wind=(.5 + .8 * glocken(t, (.4,)), (.3, .7), 7))
        h.p.wurzel.scale = (g * (1 - .12 * glocken(t, (.35,))), g * (1 - .12 * glocken(t, (.35,))), g * (1 + .12 * glocken(t, (.35,))))
        st(t, (-.86, 0, .85), 1.0, .22, .8)
        cam(lerp((-.35, -5.6, 1.55), (.12, -4.6, 1.95), weich(t / 1.7)) + hand(t) + zitter(t, 1.6 * glocken(t, (.30,))), lerp((.05, 0, 1.45), (.05, 0, 1.62), t / 1.7), 27, K(t, (0, -5), (1.7, 2)))
    return f


def c11():
    wo = himmel_oben()
    h, b = Held(False), F.bram()
    e = X.eis(b.rumpf)
    ta = Q.Taube(4.0)
    licht_oben((.3, 0, 1.9))
    st, su = staub(12, "#fff0ea", 1.0, 3), strahl()
    TS = 1.00

    def f(t):
        G = START["c11"] + t
        wo(t + 2, (TS - .1,))
        q = max(0, t - TS - .08)
        x = feder1(q, 15, 6)
        steht(h, t, G, ort=(-.38, -.35, 0), dreh=6, r=(.50, -.10, .04), handr="locker", kopf=(0, 0, K(t, (0, 0), (.95, 0), (1.25, 24))), gesicht=dict(blick=(K(t, (1.0, 0), (1.2, 12)), 0), braue=(-4, 8)), wind=(.5, (.4, .6), 6), **schnipp(t, TS))
        ta.stell((-1.62, .75, 0), 24, 0, (-14 * glocken(t, (TS + .1,)), K(t, (0, -20), (.5, -20), (.6, 20), (1.1, 20), (1.2, 40))))
        sch = dict(bram_rede(G), lid=(72, 72), unterlid=(-82, -82), braue=(-18, -18), brauez=(.05, .05), blick=(0, K(t, (1.3, 0), (1.6, -26))))
        bram_mit_eis(b, e, t, 1.0, (1.02, .35, 0), -18, sch, neig=(-8 * glocken(t, (TS + .2,)), 0, 0), kopf=(K(t, (1.45, 0), (1.7, 14)), 0, 0), l=lerp((-.70, -.20, .10), (-.80, -.30, 1.10), min(1, x)), handl="flach")
        k = max(.02, x)
        b.wurzel.scale = (1.32 * k * (1 - .14 * glocken(t, (TS + .2,))),) * 2 + (1.32 * k * (1 + .14 * glocken(t, (TS + .2,))),)
        b.wurzel.hide_render = q <= 0
        for o in b.wurzel.children_recursive:
            o.hide_render = q <= 0
        bpy.context.view_layer.update()
        su(bogen(h.p.haende["l"].w.matrix_world.translation, (1.0, 0, .6), .5), (t - TS) / .12)
        st(t, (1.02, .35, .85), 1.2, TS + .1, .8)
        cam(lerp((-.15, -5.2, 1.85), (.25, -5.0, 2.0), weich(t / 1.9)) + hand(t) + zitter(t, 2 * glocken(t, (TS + .12,))), lerp((-.10, 0, 1.75), (.22, 0, 1.85), weich((t - .7) / .6)), 28, K(t, (0, 4), (1.9, -2)))
    return f


def c12():
    wo = himmel_oben()
    h, b = Held(False), F.bram()
    e = X.eis(b.rumpf)
    ta = Q.Taube(4.0)
    licht_oben((.0, 0, 1.8), 1.1)
    N.flaeche((-6, -4, 7), (0, 7, 3), "#ffd2a8", 1500, 5)
    TS = (.85, 1.17, 1.49)
    HS = []
    for i, (n, x, y, d, k) in enumerate(((0, -4.2, 6.2, 34, 0), (1, 4.4, 6.6, -30, 0), (2, -2.9, 11, 12, 1), (3, 3.2, 11.6, -14, 1), (4, -7.6, 10.4, 40, 2), (5, 7.8, 11, -38, 2), (7, .1, 16, 0, 2))):
        a = W.haus(n, b=4 + (n % 3) * .7, h=(3.7, 4.3, 3.4, 4.6)[n % 4]).parent
        a.location, a.rotation_euler = (x, y, 0), (0, 0, R(d))
        HS.append((a, TS[k] + .06 * (i % 2)))
    st = [staub(8, "#fff0ea", 1.0, i) for i in range(4)]

    def f(t):
        G = START["c12"] + t
        wo(t + 4, TS)
        for a, s in HS:
            x = feder1((t - s) / 1.0, 16, 6)
            q = glocken(t, (s + .1,))
            a.scale = (max(.02, x) * 1.05 * (1 - .15 * q), max(.02, x) * 1.05 * (1 - .15 * q), max(.02, x) * 1.05 * (1 + .18 * q))
            for o in a.children:
                o.hide_render = t < s
        for i in range(4):
            st[i](t, HS[i][0].location + V((0, -1, .9)), 2.2, HS[i][1], .8)
        s0 = max([s for s in TS if t >= s - .12], default=TS[0])
        steht(h, t, G, ort=(-.35, -.35, 0), dreh=4, r=(.50, -.10, .04), handr="locker", kopf=(0, 0, K(t, (0, 0), (.8, 0), (1.0, -8), (1.3, 8), (1.7, 0))), gesicht=dict(lid=(-4 - 50 * zwinker(t, [.6]),) * 2, braue=(-4, 10)), wind=(.5 + .8 * glocken(t, TS), (.3, -.7), 8), **schnipp(t, s0))
        w = K(t, (.8, -10), (1.0, -34), (1.25, 30), (1.55, 0))
        bram_mit_eis(b, e, t, 1.0, (1.25, .55, 0), -16, dict(ANGST, blick=(w * .4, 0)), kopf=(-6, 0, w), hoch=.05 * glocken(t, TS))
        ta.stell((-1.95, 1.5, 0), 26 - w * .4, 0, (-10 * glocken(t, TS), w))
        cam(lerp((.15, -5.3, 1.75), (-.05, -5.9, 1.85), weich(t / 1.8)) + hand(t) + zitter(t, 2.0 * glocken(t, TS)), lerp((.10, 0, 1.75), (.02, 0, 2.30), weich((t - .6) / .7)), 26, K(t, (0, -3), (1.8, 2)))
    return f


def c13():
    weltraum()
    N.sonne((-.75, -.55, .55), "#ffe8c8", 3.6, 1.5), N.sonne((.9, .5, .2), "#6f7cff", 1.4, 4)
    R0 = 2.6
    erde = ding(kugel(R0, 128), X.erdstoff(R0))
    luft = ding(kugel(R0 * 1.035, 96), X.luftstoff("#58c8ff", 1.6))
    h, b = Held(False), F.bram()
    e = X.eis(b.rumpf)
    ta = Q.Taube(2.6)
    mo = Mond(1.55, licht=.25)
    HS = []
    for i, w in enumerate((-46, 40, -66, 60)):
        a = W.haus(i, b=4, h=3.6).parent
        HS.append((a, w))
    T = (1.50, 1.85, 2.20)
    rg = ringe(3, "#8ffff2", 9, .03)
    sb = X.Kruemel(16, 5, (.03, .10), ("#e8e0f0", "#b8aec8"))
    N.flaeche((-3, -7, 4), (0, 0, 1), "#ffd8b0", 500, 3)

    def f(t):
        G = START["c13"] + t
        k = 1.0
        for a, z1 in zip(T, (1.55, 2.45, 4.3)):
            k += (z1 - k) * feder1((t - a) / 1.0, 14, 6.5)
        r = R0 * k
        erde.location = luft.location = (0, 0, -r)
        erde.scale = luft.scale = (k,) * 3
        erde.rotation_euler = (R(-30), 0, R(20 + 4 * t))
        for a, w in HS:                                                  # Haeuser stehen auf der Kugel
            q = R(w) / k ** .8
            a.location, a.rotation_euler, a.scale = (r * math.sin(q), .35, -r + r * math.cos(q)), (0, q, 0), (.24,) * 3
        s = .62
        steht(h, t, G, ort=(-.15, -.35, -.03), dreh=2, r=(.50, -.10, .04), handr="locker", kopf=(K(t, (0, 0), (1.0, -4)), 0, 0), wind=(.6 + .6 * glocken(t, T), (.4, .6), 6), **schnipp(t, T[0]))
        h.p.wurzel.scale = (s,) * 3
        bram_mit_eis(b, e, t, 1.0, (.92, -.05, -.16), -18, dict(ANGST), kopf=(0, 0, 10 * math.sin(t * 6)), neig=(0, 12, 0))
        b.wurzel.scale = (1.32 * s,) * 3
        ta.stell((-1.05, -.05, -.20), 24, 0, (0, K(t, (0, 20), (.8, 20), (.9, -16), (1.5, -16), (1.6, 30))))
        ta.e.rotation_euler = (0, R(-14), ta.e.rotation_euler.z)
        # Mond steht gemuetlich daneben und wird weggeschoben
        p = V((3.0, .4, -.75))
        c = V((0, 0, -r))
        d = p - c
        ab = max(d.length, r * 1.03 + 1.55)
        p = c + d.normalized() * ab
        dr = glocken(t, T)
        mo.stell(t, p + zitter(t, .8 * dr), (0, 0, -1), 0, (6, 0, K(t, (0, -10), (1.5, -10), (1.7, 14), (3, 26))), dict(MOND_RUHE) if t < T[0] + .05 else dict(MOND_SCHREI, blick=(-20, -10)))
        mo.e.scale = (1 - .16 * dr, 1, 1 + .12 * dr)
        ring_stell(rg, t, (0, -.3, .0), (0, 0, 1), 7, .7, T[0], .1)
        sb.stell(t, (2.2, -.6, -.6), 1.2, .1, (.4, .3, .8), ab=T[0] + .05)
        z = K(t, (0, 0), (1.45, .12), (1.75, .45), (2.1, .62), (2.6, 1), (3.1, 1.05))
        cam(lerp((-.35, -8.4, 1.15), (.55, -17.0, 3.0), z) + hand(t) + zitter(t, 3.0 * dr), lerp((.35, 0, -.75), (.45, 0, -2.3), z), 27, K(t, (0, -8), (1.5, 0), (3.1, 5)))
    return f


def c14():
    stadt(dunst=DU)
    h, b, l, L = Held(False), F.bram(), F.lola(), Leute()
    e = X.eis(b.rumpf)
    lampen((.2, 0, 1.9), 360, 140, d=1.15)
    ta = Q.Taube(1.35)
    mo = Mond(1.15, licht=.8)
    kiste((-1.55, .55, 0), .7, -12)

    def f(t):
        G = START["c14"] + t
        L.stell(t)
        mo.stell(t, (-7.5, 60, 26.5), (0, 0, -1), 0, (20, 0, 0), dict(MOND_SCHREI))
        ta.stell((-1.55, .55, .70), 26, 0, (18 * max(0, math.sin(t * 6)), 14))
        kl = [.30, .55, .80]                                             # Haende abklopfen
        x = K(t, (.05, 0), (.25, 1), (.95, 1), (1.25, 0))
        s = .05 * math.sin((t - .3) * 25)
        steht(h, t, G, ort=(-.25, -.35, 0), dreh=3, links=lerp((-.48, -.08, .02), (-.075, -.60, .52 + s), x), r=lerp((.50, -.10, .04), (.075, -.60, .52 - s), x), handl="flach" if x > .4 else "locker", handr="flach" if x > .4 else "locker", kopf=(0, 0, K(t, (.0, -10), (.6, 10), (1.0, 0))), gesicht=dict(lid=(-6 - 54 * zwinker(t, [1.55]),) * 2, braue=(-10, -10), schief=.045), wind=(.35, (.6, .5), 6))
        bram_mit_eis(b, e, t, 1.0, (1.25, .65, 0), -20, dict(lid=(50, 50), unterlid=(-60, -60), braue=(-10, 8), brauez=(.04, .02), blick=(-10, 0), mund=(.10, -.01, .03)), kopf=(0, 0, K(t, (.2, 26), (.6, -20), (1.2, -20), (1.5, 6))))
        l.pose(ort=(-1.05, 1.55, 0), dreh=16, kopf=(K(t, (0, -20), (.9, -4)), 0, 0), l=(-.45, -.2, .1), r=(.45, -.2, .1))
        l.g.setzen(lid=(50, 50), unterlid=(-60, -60), braue=(-10, -10), brauez=(.04, .04), mund=(.08, 0, .05))
        cam(lerp((-1.2, -5.4, 1.35), (.10, -4.7, 1.75), raus(t / 2.0, 2)) + hand(t), lerp((.05, 0, 1.95), (.05, 0, 1.95), t), 26, K(t, (0, -5), (2, 1)))
    return f


def c15():
    stadt(dunst=DU)
    h, b, L = Held(False), F.bram(), Leute()
    e = X.eis(b.rumpf)
    lampen((.75, 0, 2.1), 380, 160, d=1.1)
    ta = Q.Taube(1.35)

    def f(t):
        G = START["c15"] + t
        L.stell(t, ab=2.3)
        o, z = lippen("bram", G)
        zu = weich((t - .55) / .3)
        ta.stell((.15, 2.2, 0), 10, 0, (18 * max(0, math.sin(t * 5)), 0))
        g = dict(bram_rede(G, .9), lid=(30, 44), unterlid=(-56, -56), braue=(-12, 8), brauez=(.04, .01), blick=(K(t, (.2, 0), (.5, -14)), K(t, (.4, 0), (.7, -14))))
        bram_mit_eis(b, e, t, 1.0, (1.12, .25, 0), -30, g, neig=(5 * zu, 0, 0), kopf=(4 + 5 * o, 4 * math.sin(t * 9) * o, K(t, (.2, 10), (.5, -8))), l=lerp((-.70, -.20, .10), (-.42, -.92, .62), zu), handl="zeig", poll=(-1, .3, -.4))
        steht(h, t, G, ort=(-.45, -.10, 0), dreh=12, r=(.50, -.10, .04), handr="locker", kopf=(K(t, (1.9, 0), (2.2, 8)), 0, K(t, (.2, 0), (.5, 26), (1.7, 26), (2.1, 6))), gesicht=dict(blick=(K(t, (.3, 0), (.5, 14), (1.7, 14), (2.0, 4)), K(t, (1.8, 0), (2.1, -18))), braue=(-4, K(t, (1.4, 3), (1.7, -10)))), wind=(.3, (.6, .5), 6))
        cam(lerp((.60, -4.2, 1.85), (.55, -3.6, 1.95), weich(t / 2.3)) + hand(t), V((.48, 0, 2.05)), 29, K(t, (0, 3), (2.3, -1)))
    return f


def c16():
    stadt(dunst=DU)
    h = Held(False)
    lampen((0, 0, 1.9), 300, 140)
    ke, kl, kr = X.keks(.042)
    hd = h.p.haende["r"].w
    ke.parent = hd
    ke.location, ke.rotation_euler = (-.092, .0, -.15), (0, R(8), R(-90))
    N.flaeche((-.8, -3.0, 2.8), (.1, -.9, 1.85), "#fff0d8", 45, .6)

    def f(t):
        G = START["c16"] + t
        h.stell(t, links=(-.48, -.08, .02), handl="locker", r=(.42, -.60, .66 + .10 * weich(t / .4)), handr="flach", polr=(1, .3, -.6), kopf=(K(t, (0, 4), (.4, 12)), 0, -3), gesicht=dict(h.rede(G), lid=(K(t, (0, -20), (.35, -20), (.5, 34)),) * 2, blick=(8, -26), braue=K(t, (.3, (10, 10)), (.5, (-14, -14))), brauez=(.0, .0)), wind=(.25, (.6, .5), 5))
        hd.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        # Handflaeche nach oben und etwas zur Kamera, Finger nach innen
        n = V((.05, -.70, .72)).normalized()
        a = V((-1, -.10, .06))
        a = (a - n * a.dot(n)).normalized()
        x, z = -n, -a
        q = Matrix((x, z.cross(x), z)).transposed().to_quaternion()
        hd.rotation_euler = (hd.matrix_world.to_quaternion().inverted() @ q).to_euler()
        cam(lerp((.10, -2.85, 1.92), (.12, -2.35, 1.92), weich(t / 1.1)) + hand(t, .5), lerp((.05, 0, 1.86), (.10, 0, 1.84), t), 44, K(t, (0, -3), (1.1, 1)), (.2, -.70, 1.65), 2.8)
    return f


def c17():
    stadt(dunst=DU)
    h, b, L = Held(False), F.bram(), Leute()
    e = X.eis(b.rumpf)
    lampen((.3, 0, 1.9), 350, 140, d=1.1)
    ke = keks_hand(h)
    ke.scale = (.42,) * 3
    ta = Q.Taube(1.35)
    kiste((-1.45, .45, 0), .8, -12)
    rg, su = ringe(4, "#8ffff2", 9, .03), strahl()
    TS = 1.88

    def f(t):
        G = START["c17"] + t
        L.stell(t, ab=1)
        u = weich((t - 1.0) / .25)
        ta.stell((-1.45, .45, .80 - .30 * u), 26, -16 * u, (K(t, (1.0, 0), (1.2, 20)), K(t, (0, 40), (.9, 40), (1.05, 0))), -.05 * u)          # duckt sich
        seufz = weich(t / .25) * (1 - weich((t - .30) / .3))
        a = keks_stell(ke, K(t, (0, (.24, -.60, .72)), (.9, (.24, -.60, .72)), (1.4, (.22, -.66, .92))), (-8, 0, -12))
        h.stell(t, ort=(-.10, -.35, 0), dreh=3, hoch=.03 * seufz - .02, kopf=(K(t, (0, 4), (.2, -8), (.6, 5), (1.0, 0)), K(t, (0, 0), (.5, 5), (1.2, 0)), 0), gesicht=dict(h.rede(G), lid=(K(t, (0, 2), (.2, -30), (.45, -55), (.8, 0)),) * 2, blick=(K(t, (.6, 6), (1.0, 0)), K(t, (.6, -10), (1.0, 0))), braue=(-4, K(t, (1.1, 3), (1.4, 14)))), wind=(.35, (.6, .5), 6), **a, **schnipp(t, TS))
        bram_mit_eis(b, e, t, 1.0, (1.30, .85, 0), -22, dict(ANGST) if t > 1.1 else LACH, hoch=-.16 * u, kopf=(-4, 0, 0))
        bpy.context.view_layer.update()
        ring_stell(rg, t, h.p.haende["l"].w.matrix_world.translation, (0, -1, 0), 3.4, .4, TS, .04)
        cam(lerp((.30, -4.0, 1.85), (.05, -3.7, 1.80), weich(t / 1.8)) + hand(t) + zitter(t, 1.6 * glocken(t, (TS,))), V((.05, 0, 1.92)), 28, K(t, (0, 2), (1.8, -4)))
    return f
