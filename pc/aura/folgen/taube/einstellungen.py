"""Die Einstellungen der Folge "In dieser Stadt versteht nur einer Tauben". Jede Funktion baut ihre Szene und gibt eine Funktion bild(t) zurück (t = Sekunden seit Schnitt)."""
from kopf import *

DU = ("#d9708f", 150, .75)
FERN = ("#d9a0b8", 320, .55)
MAUL = dict(lid=(74, 74), unterlid=(-84, -84), braue=(-20, -20), brauez=(.055, .055), mund=(.15, -.02, .20), zaehne=0)      # Schreck
G_ = 36                                             # so gross ist die Taube: Kopf ca. 17 hoch
RIESE = (0, 22, 0)


def platz_(dunst=FERN, **w):
    hi, so, H = stadt(sonne=(-.35, 1, .30), stark=3.6, dunst=dunst, leinen=False, zenit="#2c4aa8", mitte="#7f7fd0", rand="#f0a0a0", glut="#ffc880", wolkenlicht="#ffd8d0", wolkendunkel="#8a78a8", sterne=0, **w)
    return H


def licht_riese(k=1.0):
    N.flaeche((-22, -6, 30), (0, 16, 15), "#ffd2a8", 26000 * k, 14)
    N.flaeche((24, 4, 20), (0, 16, 14), "#8a8cff", 14000 * k, 14)


def riese(g=G_):
    return Q.Taube(g)


def gurren(t, ab, dauer=1.2):
    return math.sin(math.pi * min(1, max(0, (t - ab) / dauer))) if t > ab else 0


def ei(g=1.0, ort=(0, 0, 0), eltern=None):
    """Grosses geflecktes Ei, leuchtet ein wenig."""
    e = leer("ei", eltern, ort)
    e.scale = (g,) * 3
    ding(kugel(1, 40, lambda p: V((p.x * .17 * (1 - .14 * max(0, p.z)), p.y * .17 * (1 - .14 * max(0, p.z)), p.z * .23))), stoff("#fff2d0", rau=.35, fleck=.04, glanz=.4, leucht=.12), e)
    z = N.zufall(3)
    for i in range(14):
        w, h = z.uniform(0, 6.28), z.uniform(-.8, .8)
        r = math.sqrt(1 - h * h) * (1 - .14 * max(0, h))
        ding(kugel(z.uniform(.014, .024), 10), stoff("#5ab0c8", rau=.5), e, (math.cos(w) * r * .165, math.sin(w) * r * .165, h * .225))
    return e


def arme_ei(p):
    return dict(l=(-.22, -p.a.get("tt", .5) - .05, .55), r=(.22, -p.a.get("tt", .5) - .05, .55), handl="flach", handr="flach")


def ei_vor(l, e, hoch=.95, vor=.45, dreh=0):
    a = R(dreh)
    e.location = V(l.wurzel.location) + V((math.sin(a) * vor, -math.cos(a) * vor, hoch))


def kuecken(g=1.0):
    """Das Kueken: gelbe Taube."""
    k = Q.Taube(g)
    gelb, gelb2 = stoff("#ffd83a", rau=.8, fleck=.12), stoff("#f4b62a", rau=.8, fleck=.12)
    neu = {stoff("#9aa6bd", rau=.6, fleck=.08).name: gelb, stoff("#7d8aa6", rau=.6, fleck=.1).name: gelb, stoff("#3aa892", rau=.28, metall=.45, fleck=.25).name: gelb,
           stoff("#4c5673", rau=.6, fleck=.08).name: gelb2}                     # die Stoffe der Taube (stoff() merkt sie sich)
    for o in k.e.children_recursive:
        if o.type == "MESH":
            for i, m in enumerate(o.data.materials):
                if m and m.name in neu:
                    o.data.materials[i] = neu[m.name]
    return k


def c01():
    platz_()
    licht_riese()
    ta = riese()
    h = Held()
    lampen((0, 0, 1.8), 300, 150)

    def f(t):
        an = raus(t / 1.1, 3)
        ta.stell(lerp((-9, 30, -5), RIESE, an), K(t, (0, -28), (1.3, -6)), K(t, (0, 4), (.9, 16), (1.5, 20)), (K(t, (.6, 0), (1.3, 14)), K(t, (0, -18), (1.2, 6))), .03 * math.sin(t * 5))
        h.stell(t, ort=(1.2, -.3, 0), dreh=188, kopf=(-24, 0, 0), wind=(1.4, (.2, 1), 9))
        cam(lerp((.0, -8.6, 1.0), (.0, -7.4, 1.2), t / 1.55) + zitter(t, 2.5 * glocken(t, (.9,))), lerp((0, 14, 9.0), (0, 14, 11.5), weich(t / 1.3)), 21, K(t, (0, -5), (1.55, 2)))
    return f


def c02():
    platz_()
    licht_riese(1.2)
    ta = riese()

    def f(t):
        nick = K(t, (0, 14), (1.3, 30))
        ta.stell(RIESE, -12, nick, (10, 4), .02 * math.sin(t * 9))
        bpy.context.view_layer.update()
        auge = ta.h.matrix_world @ V((-.065, -.085, .180))
        cam(auge + lerp((-5.5, -11.5, -1.0), (-3.2, -7.2, -.4), weich(t / 1.3)), auge + V((.6, 0, -.3)), 38, K(t, (0, 4), (1.3, -3)))
    return f


def c03():
    platz_()
    licht_riese()
    h = Held()
    ta = riese()
    lampen((0, 0, 1.9), 330, 140)

    def f(t):
        G = START["c03"] + t
        ta.stell(RIESE, -18, 16 + 4 * math.sin(t * 2.2), (0, 10 * math.sin(t * 1.5)))
        h.stell(t, ort=(-.25, -.1, 0), dreh=4, trink=K(t, (1.3, 0), (1.7, 1)), gesicht=dict(h.rede(G), lid=(K(t, (.6, 2), (1.0, -20)),) * 2), wind=(1.0, (.8, .4), 8))
        cam(lerp((.35, -4.7, 1.45), (.10, -3.9, 1.55), weich(t / 2.0)) + hand(t), lerp((-.1, 0, 2.15), (-.15, 0, 2.05), t / 2.0), 28, K(t, (0, -2), (2.0, 2)))
    return f


def c04():
    platz_(dunst=DU)
    h = Held()
    lampen((0, 0, 1.9), 300, 170)

    def f(t):
        G = START["c04"] + t
        z = K(t, (.55, 0), (.75, 1))
        h.stell(t, ort=(0, -.1, 0), dreh=0, trink=0, kopf=(0, K(t, (.55, 0), (.8, -7)), 0), gesicht=dict(h.rede(G), lid=(2 - 30 * z,) * 2, braue=(-4, 3 + 14 * z), schief=.05), wind=(.6, (.9, .3), 6))
        cam(lerp((.0, -2.6, 1.95), (.0, -2.15, 1.98), raus(t / 1.2, 2)) + hand(t), V((0, 0, 2.03)), 34, K(t, (0, 3), (1.2, -1)))
    return f


def c05():
    platz_()
    licht_riese()
    b, ta = F.bram(), riese()
    lampen((0, 0, 1.8), 340, 150, d=1.15)

    def f(t):
        G = START["c05"] + t
        ta.stell(RIESE, 10, K(t, (0, 14), (1.2, 26)), (8, -12))
        zi = math.sin(t * 40)
        b.pose(ort=(.1 + .01 * zi, -.2, .04 * abs(math.sin(t * 9))), dreh=K(t, (0, 150), (.35, -6)), l=(-.75, -.25, 1.45), r=(.75, -.25, 1.45), handl="flach", handr="flach", kopf=(-6, 0, 0))
        b.g.setzen(**dict(MAUL, **{k: v for k, v in bram_rede(G, 1.2).items()}))
        cam(lerp((-.3, -5.2, 1.1), (.0, -3.9, 1.35), raus(t / .9, 2)) + zitter(t, 1.0), V((0, 0, 2.2)), 25, K(t, (0, -6), (1.25, 3)))
    return f


def c06():
    platz_()
    licht_riese(1.3)
    ta = riese()
    H = Held()

    def f(t):
        u = gurren(t, .05, 1.1)
        ta.stell(RIESE, -4 + 3 * math.sin(t * 30) * u, 22 + 8 * u, (14 * u, 0), .06 * u)
        H.stell(t, ort=(-2.4, -1.0, 0), dreh=170, kopf=(-20, 0, 0), wind=(1.8 * u + .5, (-.5, -1), 14))
        bpy.context.view_layer.update()
        k = ta.h.matrix_world @ V((0, -.12, .16))
        cam(k + lerp((2.0, -17, -6.5), (1.0, -14, -5.0), raus(t / 1.3, 2)) + zitter(t, 8 * u), k + V((0, 0, -1.2)), 30, 3 * math.sin(t * 26) * u)
    return f


def c07():
    platz_()
    licht_riese()
    h, ta = Held(), riese()
    lampen((0, 0, 1.9), 330, 140)

    def f(t):
        G = START["c07"] + t
        ta.stell(RIESE, -8, 24, (6, 8 * math.sin(t * 2)))
        h.stell(t, ort=(.6, -.3, 0), dreh=-22, kopf=(K(t, (0, -10), (.5, 0)), 0, 0), gesicht=dict(h.rede(G), lid=(-12, -12), braue=(-12, -4)), wind=(.7, (.8, .4), 6))
        cam(lerp((-.6, -5.8, .75), (-.2, -5.0, .9), weich(t / 1.5)) + hand(t), V((.15, 0, 2.45)), 24, K(t, (0, 4), (1.55, -1)))
    return f


def c08():
    platz_(dunst=DU)
    b = F.bram()
    lampen((0, 0, 1.8), 330, 150)

    def f(t):
        G = START["c08"] + t
        b.pose(ort=(0, -.1, 0), dreh=8, l=(-.55, -.15, .5), r=(.55, -.15, .5), handl="flach", handr="flach", kopf=(0, K(t, (.1, 0), (.4, 14)), 0))
        b.g.setzen(**dict(dict(lid=(20, -10), braue=(10, -18), brauez=(-.01, .05), blick=(K(t, (.5, 0), (.8, -18)), 4)), **bram_rede(G)))
        cam(lerp((.0, -3.0, 1.95), (.0, -2.6, 1.95), t / 1.15) + hand(t), V((0, 0, 1.9)), 34, K(t, (0, -3), (1.15, 2)))
    return f


def c09():
    platz_(dunst=DU)
    l = F.lola()
    lampen((0, 0, 1.6), 380, 200)
    e = ei(2.0)

    def f(t):
        G = START["c09"] + t
        o, z = lippen("lola", G)
        sch = weich((t - .2) / .5)
        l.pose(ort=(K(t, (0, -1.7), (.6, 0)), -.2, 0), dreh=K(t, (0, 50), (.7, 0)), kopf=(8, 0, K(t, (.9, 0), (1.2, 8))), **arme_ei(l))
        l.g.setzen(lid=(10, 10), braue=(14, 14), brauez=(.03, .03), blick=(K(t, (.8, 0), (1.1, 14)), K(t, (.8, -18), (1.1, 6))), mund=(.08 + .05 * z, 0, .02 + .16 * o), zaehne=1 if o > .3 else 0)
        ei_vor(l, e, .85 + .02 * math.sin(t * 6), .55)
        e.rotation_euler = (0, R(7 * math.sin(t * 4)), 0)
        cam(lerp((.3, -4.4, 1.5), (.05, -2.7, 1.25), weich((t - .7) / 1.2)) + hand(t), lerp((0, -.2, 1.35), (0, -.6, 1.05), weich((t - .7) / 1.2)), 32, K(t, (0, 2), (2.05, -3)))
    return f


def c10():
    platz_()
    licht_riese()
    h, ta = Held(), riese()
    lampen((0, 0, 1.9), 300, 150)

    def f(t):
        G = START["c10"] + t
        ta.stell(RIESE, -14, 30, (10, 0))
        h.stell(t, ort=(-.3, -.1, 0), dreh=K(t, (0, 0), (.3, 26)), kopf=(2, 0, 0), gesicht=dict(h.rede(G), lid=(-24, -24), braue=(8, 8), blick=(10, 0)), wind=(.5, (.6, .5), 5))
        cam(lerp((.45, -3.3, 1.85), (.20, -2.7, 1.9), t / 1.65) + hand(t), V((-.1, 0, 1.98)), 33, K(t, (0, 2), (1.65, -2)))
    return f


def c11():
    platz_()
    licht_riese(1.3)
    l, ta = F.lola(), riese()
    lampen((0, 0, 1.6), 380, 220)
    e = ei(2.0)

    def f(t):
        G = START["c11"] + t
        o, z = lippen("lola", G)
        weg = weich(t / 1.0)
        ta.stell(RIESE, 0, K(t, (.6, 24), (2.0, 42)), (K(t, (1.2, 0), (2.0, 18)), 0))
        y = -.3 - .8 * weg
        l.pose(ort=(.04 * math.sin(t * 22), y, 0), dreh=0, neig=(8, 0, 0), kopf=(0, 0, 14 * math.sin(t * 15) * (t < .9)), **arme_ei(l))
        l.g.setzen(lid=(26, 26), braue=(-18, -18), brauez=(.04, .04), mund=(.10 + .07 * z, -.02, .03 + .22 * o), zaehne=1 if o > .3 else 0)
        ei_vor(l, e, .85, .52)
        cam(lerp((-.3, -5.0, .95), (.2, -5.6, .8), weich(t / 2.4)) + hand(t), lerp((0, 0, 1.9), (0, 2, 3.0), weich((t - .6) / 1.6)), 25, K(t, (0, -4), (2.6, 3)))
    return f


def c12():
    platz_()
    licht_riese(1.2)
    ta = riese()
    h = Held()
    lampen((0, 0, 1.8), 300, 150)

    def f(t):
        G = START["c12"] + t
        ab = weich(t / 1.65)
        ta.stell(lerp((0, 20, 13), (0, 16, 4.5), ab), -30, K(t, (0, -6), (1.65, -16)), (-10, 24), .02 * math.sin(t * 11))
        h.stell(t, ort=(-1.1, -.2, 0), dreh=K(t, (0, -20), (.4, 24)), gesicht=dict(h.rede(G), lid=(-20, -20)), wind=(.8 + 1.4 * ab, (.3, -1), 12))
        cam(lerp((1.6, -10.5, 1.3), (1.0, -9.6, 1.0), t / 1.65) + zitter(t, 3 * ab), lerp((0, 8, 8.5), (0, 8, 6.0), ab), 22, K(t, (0, 5), (1.65, -3)))
    return f


def c13():
    platz_()
    licht_riese()
    l, ta = F.lola(), riese()
    lampen((0, -1, 1.6), 400, 220)
    e = ei(2.0)

    def f(t):
        G = START["c13"] + t
        o, z = lippen("lola", G)
        x = lerp((2.2, -1.2, 0), (-.3, -.2, 0), weich(t / 1.5))
        w = dict(hoch=.05 * abs(math.sin(t * 13)))
        if t < 1.35:
            w.update(l.lauf(t, 2.6, .34, .22))
        l.pose(ort=x, dreh=-58 * (1 - weich((t - 1.2) / .4)), l=(-.62, -.1, 2.0), r=(.62, -.1, 2.0), handl="flach", handr="flach", kopf=(4, 0, 0), **w)
        l.g.setzen(lid=(40, 40), braue=(-16, -16), brauez=(.04, .04), mund=(.10 + .07 * z, 0, .03 + .2 * o), zaehne=1 if o > .3 else 0)
        e.location = V(x) + V((0, .05, 2.85 + .04 * math.sin(t * 13)))
        ta.stell((-2, 27, 7), -20, -14, (-6, 16))
        cam(lerp((-.6, -5.4, 1.0), (-.2, -4.6, 1.25), weich(t / 1.7)) + hand(t, 2), lerp((.5, 0, 1.9), (-.2, 0, 2.0), weich(t / 1.5)), 26, K(t, (0, -4), (1.7, 3)))
    return f


def c14():
    platz_()
    licht_riese()
    h, ta = Held(), riese(14)
    lampen((0, 0, 1.6), 340, 180, d=1.2)
    e = ei(2.0)
    TA = 1.20

    def f(t):
        ru = raus(t / TA, 3)
        ta.stell(lerp((0, 9.0, 8), (0, 6.5, 0), ru), -8, 8 - 16 * glocken(t, (TA,)), (0, K(t, (1.3, 0), (1.8, -10))))
        e.location = lerp((0, 1.6, 2.6), (0, 2.6, .46), weich((t - .2) / .9))
        e.rotation_euler = (0, R(12 * math.sin(t * 5) * (t < TA)), 0)
        h.stell(t, ort=(-1.7, .2, 0), dreh=38, gesicht=dict(lid=(-14, -14), braue=(-10, -6), mund=(.14, .04, 0)), wind=(.4 + 1.8 * glocken(t, (TA,)), (-.8, .2), 9))
        cam(lerp((1.2, -7.6, 2.0), (.3, -6.6, 1.7), weich(t / 2.1)) + zitter(t, 2.6 * glocken(t, (TA,))), lerp((0, 4, 3.6), (0, 4, 2.4), ru), 24, K(t, (0, 3), (2.1, -1)))
    return f


def c15():
    platz_(dunst=DU)
    h = Held()
    lampen((0, 0, 1.9), 310, 160)

    def f(t):
        G = START["c15"] + t
        h.stell(t, ort=(.1, -.1, 0), dreh=-8, trink=K(t, (1.2, 0), (1.55, 1)), gesicht=dict(h.rede(G), lid=(K(t, (0, -10), (.8, -55)),) * 2, braue=(-8, -4)), wind=(.3, (.6, .5), 4))
        cam(lerp((-.35, -2.9, 2.05), (-.15, -3.5, 1.85), weich(t / 1.65)) + hand(t), V((0, 0, 1.9)), 32, K(t, (0, -3), (1.65, 1)))
    return f


def c16():
    platz_(dunst=DU)
    lampen((0, -.5, 1.0), 260, 160)
    e = ei(2.0, (0, 0, .46))
    kk = kuecken(1.9)
    fu = X.Kruemel(16, 4, (.02, .05))
    N.punktlicht((0, -.3, 1.0), "#ffe070", 60, .2)

    def f(t):
        auf = feder((t - .35) * 1.6, 12, 4)
        e.rotation_euler = (0, R(14 * math.sin(t * 36) * (t < .4)), 0)
        e.hide_render = t >= .38
        for o in e.children_recursive:
            o.hide_render = t >= .38
        kk.stell((0, 0, 0), 4, -4, (0, 8 * math.sin(t * 5)), .03 * math.sin(t * 12))
        kk.e.scale = (max(.001, 1.9 * auf),) * 3
        fu.stell(t, V((0, -.2, .6)), .8, 1.6, ab=.38)
        cam(lerp((.0, -3.0, .9), (.0, -2.4, .85), weich(t / 1.25)) + zitter(t, 2 * glocken(t, (.38,))), V((0, 0, .62)), 34, K(t, (0, 2), (1.25, -3)))
    return f


def c17():
    platz_()
    b = F.bram()
    lampen((0, 0, 1.6), 340, 170)
    kk = kuecken(2.3)

    def f(t):
        G = START["c17"] + t
        n = weich(t / 1.9)
        kk.stell((-.75, -.55, 0), K(t, (0, 40), (.4, 66)), -8, (0, 0), .02 * math.sin(t * 7))
        b.pose(ort=(.75 + .25 * n, -.1, 0), dreh=-42, neig=(-4 - 6 * n, 0, 0), l=(-.5, -.5, .75), r=(.5, -.2, .5), handl="flach", handr="flach", kopf=(12, 0, 0))
        b.g.setzen(**dict(dict(lid=(30, 30), braue=(-14, -14), brauez=(.04, .04), blick=(-14, -14)), **bram_rede(G, .8)))
        cam(lerp((.35, -4.6, 1.5), (.0, -3.9, 1.35), weich(t / 1.95)) + hand(t), V((0, -.2, 1.3)), 30, K(t, (0, -2), (1.95, 3)))
    return f


def c18():
    platz_(dunst=DU)
    h = Held()
    lampen((0, 0, 1.9), 320, 160)
    kk = kuecken(1.6)

    def f(t):
        G = START["c18"] + t
        kk.stell((.62, -.5, .0), -30, -14, (-16, 10), .02 * math.sin(t * 9))
        h.stell(t, ort=(-.3, -.1, 0), dreh=10, kopf=(K(t, (0, 10), (.5, 0)), 0, 0), gesicht=dict(h.rede(G), lid=(2, 2), braue=(-6, 3), blick=(K(t, (.3, 14), (.6, 0)), K(t, (.3, -20), (.6, 0)))), wind=(.3, (.6, .5), 4))
        cam(lerp((.45, -3.7, 1.35), (.25, -3.2, 1.5), t / 1.7) + hand(t), V((.1, -.2, 1.45)), 29, K(t, (0, 3), (1.7, -1)))
    return f


def c19():
    platz_(dunst=DU)
    b = F.bram()
    lampen((0, 0, 1.8), 340, 150)

    def f(t):
        G = START["c19"] + t
        st = feder(t * 1.4, 10, 5)
        b.pose(ort=(0, -.1, 0), dreh=-10, neig=(-7 * st, 0, 0), l=lerp((-.5, -.15, .5), (-.55, -.05, .75), st), r=lerp((.5, -.15, .5), (.55, -.05, .75), st), handl="faust", handr="faust", kopf=(-8 * st, 0, 0))
        b.g.setzen(**dict(dict(lid=(-30, -30), braue=(-14, -10)), **bram_rede(G)))
        cam(lerp((-.2, -2.9, 1.2), (.0, -2.5, 1.35), raus(t / 1.0, 2)) + hand(t), V((0, 0, 1.75)), 30, K(t, (0, -5), (1.45, 2)))
    return f


def c20():
    platz_()
    licht_riese(1.2)
    h = Held()
    lampen((-.4, -1, 1.8), 320, 160)
    kk = kuecken(34)
    klein = kuecken(1.4)
    WU = 1.15

    def f(t):
        G = START["c20"] + t
        u = weich((t - WU) / .7)
        klein.stell((1.0, -.6, 0), -20, 0, (0, 14 * math.sin(t * 8)))
        for o in klein.e.children_recursive:
            o.hide_render = t > WU
        kk.stell(lerp((2, 24, -22), (2, 22, 0), u), -10, 20 * u, (10 * u, -8), .03 * math.sin(t * 8))
        h.stell(t, ort=(-.55, -.3, 0), dreh=8, trink=K(t, (.5, 0), (.9, 1)), gesicht=dict(h.rede(G), lid=(K(t, (WU, -34), (WU + .2, 30)),) * 2, blick=(0, K(t, (WU, 0), (WU + .3, 20)))), wind=(.4 + 1.4 * u, (.4, -1), 10))
        cam(lerp((0, -4.4, 1.5), (0, -8.2, .85), raus((t - WU + .15) / 1.0, 2)) + hand(t) + zitter(t, 3 * glocken(t, (WU + .2,))), lerp((0, 0, 1.75), (0, 14, 8.5), u), 24, K(t, (0, 2), (2.5, -4)))
    return f
