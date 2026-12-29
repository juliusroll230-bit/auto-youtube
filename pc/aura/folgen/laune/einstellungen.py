"""Die Einstellungen der Folge "In dieser Stadt macht das Wetter, was ich fühle". Jede Funktion baut ihre Szene und gibt eine Funktion bild(t) zurück (t = Sekunden seit Schnitt)."""
from kopf import *
from wetter import Blitz, Himmel, Tornado, blitzen, einschneien, eiszapfen, regenbogen
from zeit import LACHT

DU = ("#d9708f", 150, .75)
GRAU = ("#5d6078", 120, .80)
KALT = ("#b8c8e8", 90, .80)
SONNE = dict(wolken=.35, zenit="#2c4aa8", mitte="#7f7fd0", rand="#f0a0a0", glut="#ffc880", wolkenlicht="#ffd8d0", wolkendunkel="#8a78a8", sterne=0)
MAUL = dict(lid=(74, 74), unterlid=(-84, -84), braue=(-20, -20), brauez=(.055, .055), mund=(.15, -.02, .20), zaehne=0)      # Schreck


def platz_(sturm=0, dunst=DU, **w):
    """Stadt am Tag, dazu der Himmel, der umschlagen kann."""
    hi, so, H = stadt(sonne=(-.35, 1, .30), stark=3.6, dunst=dunst, leinen=False, **dict(SONNE, **w))
    m = Himmel(hi, so)
    m.stell(sturm, 0)
    return m, H


def sturmlampen(ziel, front=300, kalt=300, d=1.0):
    lampen(ziel, front, kalt, warm="#dfe4ff", blau="#7f9cff", d=d)


def blaetter(n=90, farbe="#c07a3a", saat=3, gross=(.018, .05), weit=(9, 14, 6)):
    """Laub und Papier im Wind"""
    s = [Z.Schwarm(n // 2, stoff(f, rau=.8), kugel(1, 5, lambda p: V((p.x, p.y * .25, p.z * .7))), saat + i) for i, f in enumerate((farbe, "#8a9a4a"))]
    d = [(q.r.random((q.n, 3)), gross[0] + (gross[1] - gross[0]) * q.r.random(q.n)) for q in s]

    def f(t, wind=(9, -1, .5), mitte=(0, 3, 2.6), an=1.0):
        for q, (a, g) in zip(s, d):
            p = (a + np.array(wind) * t * (.7 + .6 * a[:, 1:2]) / np.array(weit)) % 1.0 - .5
            p[:, 2] += .05 * np.sin(t * 6 + a[:, 0] * 20)
            q.stell(p * np.array(weit) + np.array(mitte), g * an)
    return f


def teller(ort):
    ding(X.dreh([(0, 0), (.16, 0), (.27, .035), (.265, .05), (.15, .018), (0, .018)]), stoff("#e8f0ff", rau=.2, glanz=.8, fleck=.02), None, ort)


def fass(ort, g=1.15, dreh=8):
    """Holzkiste als Tisch"""
    e = leer("tisch", None, ort, (0, 0, dreh))
    b = .72
    ding(klotz(b, b, g, .06, arc=1, flach=1), stoff("#a06a3c", "holz"), e, (0, 0, g / 2))
    for z in (.08, g / 2, g - .06):
        ding(klotz(b * 1.05, b * 1.05, .12, .2, arc=1, flach=1), stoff("#5a3522", "holz"), e, (0, 0, z))


def russ(ta):
    """Die Taube ist angekokelt."""
    sch = {stoff("#ff9a2a", rau=.2, glanz=1.0), stoff("#0a0a10", rau=.1, glanz=1.0), licht_stoff("#ffffff", 3, "taubenglanz")}
    st = stoff("#17141c", "stein", rau=.95, fleck=.3)
    for o in ta.e.children_recursive:
        if o.type == "MESH":
            for i, m in enumerate(o.data.materials):
                if m not in sch:
                    o.data.materials[i] = st
    return ta


def zeige(o, an):
    for q in [o] + list(o.children_recursive):
        q.hide_render = not an


def rauchfahne(n=7, farbe="#6a6470", saat=1):
    z = N.zufall(saat)
    k = [(ding(kugel(1, 16, lambda p, i=i: p * (1 + .3 * N.rausch(p + V((i, 0, 0)), 1.5))), W.rauch(farbe, .55, 1.2, .1)), i / n, z.uniform(-1, 1)) for i in range(n)]

    def f(t, ort, ab=0.0, g=1.0):
        for o, p, s in k:
            u = ((t - ab) * .9 + p) % 1.0
            o.hide_render = not (t > ab + (1 - p) * 0 and (t - ab) * .9 > u)
            o.location = V(ort) + V((.10 * s * u + .06 * math.sin(u * 5 + s), 0, .75 * u)) * g
            o.scale = (g * (.05 + .13 * u),) * 3
            o.active_material.node_tree.nodes["sicht"].outputs[0].default_value = (1 - u) ** 1.3
    return f


def keks_in(p, g=.13):
    e, l, r = X.keks(g)
    e.parent = p.rumpf
    return e


def halte(e, bx, dr=(0, 0, 0)):
    e.location, e.rotation_euler = bx, [R(w) for w in dr]
    return dict(r=V(bx) + V((.115, .09, -.05)), handr="halten")


def rosinen(e, g=.13):
    """Aus den Schokostücken werden Rosinen: runzlige dunkelviolette Kugeln obendrauf"""
    z = N.zufall(5)
    for i in range(9):
        w, q = i * 2.4 + .7, g * .74 * math.sqrt((i + .5) / 9)
        r = g * z.uniform(.13, .18)
        ding(kugel(1, 20, lambda p, i=i: V((p.x * r * 1.25, p.y * r * .8, p.z * r)) * (1 + .30 * N.rausch(p + V((i, 0, 0)), 2.6))), stoff("#3a1838", rau=.4, fleck=.1, glanz=.3), e, (math.cos(w) * q, -g * .24, math.sin(w) * q), (0, z.uniform(0, 180), 0))


def kau(t, tempo=9.0):
    """Mund und Backen beim Kauen"""
    c = math.sin(t * tempo)
    return dict(mund=(.075 + .02 * c, .012, .012 + .012 * max(0, c)), schief=.03 * math.sin(t * tempo * .5))


def tornado_stadt(T, saat=2):
    """Häuser, Bäume, Kisten und Laternen, die um den Tornado fliegen. stell(t, menge 0..1)"""
    z = N.zufall(saat)
    k = []
    for i, (u, ph, g) in enumerate(((.24, 200, .50), (.42, 330, .62), (.58, 90, .72), (.34, 80, .46), (.70, 230, .80))):
        h = haus_oben(i + 1)
        k.append((h, u, ph, g))
    for i, (u, ph, g) in enumerate(((.16, 300, .6), (.30, 20, .7), (.50, 200, .8))):
        k.append((W.baum((0, 0, 0), 1, ("#6f8f3a", "#b0782f", "#5f8a3c")[i], i + 1).parent, u, ph, g))
    for i in range(6):
        e = leer("kiste")
        ding(klotz(.7, .7, .7, .08, arc=1, flach=1), stoff("#8a5a34", "holz"), e)
        ding(klotz(.74, .74, .1, .2, arc=1, flach=1), stoff("#5a3522", "holz"), e, (0, 0, .28))
        k.append((e, .08 + .09 * i, i * 67, .9))
    dr = [(z.uniform(-1, 1), z.uniform(-1, 1), z.uniform(-1, 1)) for _ in k]

    def f(t, weit=1.0):
        for (e, u, ph, g), d in zip(k, dr):
            p, w = T.bahn(t, u, ph, weit, 1.9 - .9 * u)
            e.location, e.scale = p, (g,) * 3
            e.rotation_euler = (d[0] * .5 + .35 * math.sin(t * 2.2 + ph), d[1] * .5 + .35 * math.cos(t * 1.9 + ph), R(w) + d[2] * t * 1.5)
    return f


def c01():
    m, H = platz_()
    h, L = Held(), None
    h.s.scale = (1, 1, 1)
    ta, tk = Q.Taube(1.15), russ(Q.Taube(1.15))
    lampen((0, 0, 1.9), 330, 130)
    TS = 1.60
    bl = Blitz((-1.6, 5.0, 13), (.02, .1, 2.85), .055, 3, licht=2600)
    ra = rauchfahne()
    la = blaetter(50, gross=(.012, .03))

    def f(t):
        G = START["c01"] + t
        st = K(t, (1.05, 0), (1.50, 1.0), (1.80, 1.0), (2.25, 0))
        z = bl.stell(t, TS)
        m.stell(st, t * .5, 1.4 * z)
        an = lerp((2.6, -.6, 3.9), (.0, .06, 2.60), raus(t / .85, 2))
        an.z += .5 * math.sin(math.pi * min(1, t / .85)) * .5
        zeige(ta.e, t < TS + .06)
        zeige(tk.e, t >= TS + .06)
        ta.stell(an, K(t, (0, -70), (.7, -70), (1.0, -16)), K(t, (0, -26), (.6, -30), (.85, 0)), (0, 16 * math.sin(t * 7) * (t > .9)))
        tk.stell((0, .06, 2.60), -16, 6 * math.exp(-4 * max(0, t - TS)) * math.sin(t * 60), (0, K(t, (2.0, -20), (2.2, 20))), .04)
        ra(t, (0, .0, 2.95), TS + .05)
        la(t, (2 + 6 * st, -1, .3), an=.4 + .6 * st)
        aerger = K(t, (.9, 0), (1.3, 1), (TS, 1), (1.95, 0))
        h.stell(t, ort=(0, -.1, 0), dreh=2, kopf=(-9 * aerger, 0, 0), gesicht=dict(h.rede(G), lid=(2 - 24 * aerger,) * 2, blick=(0, 20 * aerger), braue=(-4 + 24 * aerger, 3 + 20 * aerger), brauez=(-.02 - .02 * aerger, -.005 - .035 * aerger)), wind=(.45 + 1.0 * st, (.8, .4), 6 + 5 * st))
        cam(lerp((.25, -4.9, 1.45), (.0, -3.75, 1.95), weich(t / 1.5)) + hand(t) + zitter(t, 2.6 * glocken(t, (TS,))), lerp((0, 0, 2.02), (0, 0, 2.16), t / 1.5), 27, K(t, (0, -4), (1.5, 2), (2.7, 3)))
    return f


def c02():
    m, H = platz_()
    h, b = Held(), F.bram()
    lampen((.3, 0, 1.8), 330, 140, d=1.1)
    fass((.92, -.25, 0), 1.12)
    teller((.92, -.25, 1.12))
    e, l, r = X.keks(.17)
    tk = russ(Q.Taube(1.0))

    def f(t):
        G = START["c02"] + t
        m.stell(0)
        hin = K(t, (.55, 0), (1.15, 1), (1.30, 1), (1.75, 0))
        weg = t > 1.22
        tk.stell((-2.0, 2.2, 0), 40, 0, (0, 20 * math.sin(t * 3)))
        b.pose(ort=(2.30 - .10 * hin, .10, 0), dreh=-74, neig=(6 + 24 * hin, 0, 0), kopf=(-10 - 12 * hin, K(t, (.4, -20), (.8, 14), (1.2, -10)), 0), l=(-.52, -.30, .55), r=lerp((.34, -.34, .72), (.05, -.74, .36), hin), handl="locker", handr="krall" if not weg else "halten")
        b.g.setzen(lid=(-6, -6), unterlid=(-20, -20), braue=(-14, -14), brauez=(.03, .03), blick=(K(t, (.3, 10), (.6, -16), (1.0, 0)), -14), mund=(.13, .03, .03), zaehne=0)
        h.stell(t, ort=(-.32, -.35, 0), dreh=K(t, (0, 4), (1, -4)), kopf=(0, -6, 0), gesicht=dict(h.rede(G), lid=(K(t, (.9, 2), (1.05, -88), (1.35, -88), (1.5, 2)),) * 2, braue=(-6, K(t, (.2, 3), (.5, -8)))), wind=(.35, (.6, .5), 5))
        bpy.context.view_layer.update()
        if weg:
            e.location = b.haende["r"].w.matrix_world @ V((-.10, -.06, -.17))
            e.rotation_euler = (R(-70), R(20), 0)
        else:
            e.location, e.rotation_euler = (.92, -.27, 1.185), (R(-68), 0, R(6))
        cam(lerp((-.10, -4.0, 1.75), (.05, -3.55, 1.72), weich(t / 2.1)) + hand(t), V((.36, 0, 1.66)), 29, K(t, (0, 2), (2.1, -2)))
    return f


def c03():
    m, H = platz_()
    h, b = Held(), F.bram()
    lampen((.4, 0, 1.8), 340, 150, d=1.15)
    fass((.10, -.65, 0), 1.0)
    teller((.10, -.65, 1.0))
    z = N.zufall(3)
    for i in range(7):
        ding(kugel(z.uniform(.010, .022), 8), stoff("#d8944a", rau=.9), None, (.10 + z.uniform(-.14, .14), -.65 + z.uniform(-.14, .14), 1.03))
    kr = [X.Kruemel(12, s) for s in (2, 5, 8)]

    def f(t):
        G = START["c03"] + t
        m.stell(K(t, (1.6, 0), (2.8, .10)))
        o, z_ = lippen("bram", G)
        spr = G > 6.42
        c = math.sin(t * 13)
        ertappt = K(t, (1.45, 0), (1.62, 1))
        b.pose(ort=(1.30, .45, 0), dreh=K(t, (0, -52), (1.4, -52), (1.7, -26)), hoch=-.02 + .012 * c * (1 - ertappt), kopf=(-4 - 5 * ertappt, 0, 0), l=(-.62, .10, .12), r=lerp((.20, -.60, .98), (.52, .42, .24), ertappt), handl="locker", handr="halten", polr=(1, .3, -.3))
        if spr:
            g = dict(bram_rede(G, .8), lid=(70, 70), unterlid=(-70, -70), braue=(-16, -16), brauez=(.05, .05), blick=(K(t, (1.7, -12), (2.0, 16), (2.4, -14)), 6))
        else:
            g = dict(kau(t, 13), lid=(K(t, (1.45, -40), (1.55, 74)),) * 2, unterlid=(-34, -34), braue=(-10, -10), brauez=(.02, .02))
        b.g.setzen(**g)
        bpy.context.view_layer.update()
        mu = b.kopf.matrix_world @ V((0, -.36, -.22))
        for i, k in enumerate(kr):
            k.stell(t, mu, .34, 1.5, (.05, .05, .03), .05 + .52 * i)
        h.stell(t, ort=(-.78, -.10, 0), dreh=K(t, (0, 16), (1.4, 16), (1.7, 40)), kopf=(K(t, (0, 14), (1.35, 16), (1.6, 0)), 0, K(t, (0, 10), (1.6, 6))), gesicht=dict(h.rede(G), lid=(2, 2), blick=(K(t, (0, 14), (1.4, 14), (1.6, 6)), K(t, (0, -24), (1.35, -24), (1.55, 0))), braue=(-4, K(t, (.1, 3), (.4, 14)))), wind=(.35, (.6, .5), 5))
        cam(lerp((.05, -4.9, 1.95), (.25, -4.2, 1.85), weich(t / 2.8)) + hand(t), V((.28, 0, 1.78)), 28, K(t, (0, -2), (2.8, 3)))
    return f


def c04():
    m, H = platz_(dunst=("#a8708c", 130, .78))
    h = Held()
    lampen((0, 0, 1.9), 300, 150)
    la = blaetter(110)
    bl = [Blitz((-6, 24, 17), (-4.4, 22, 1), .14, 4, licht=30000), Blitz((7, 30, 19), (5.2, 27, 1), .16, 9, licht=30000)]
    TB = 2.02

    def f(t):
        G = START["c04"] + t
        st = K(t, (.35, .10), (1.9, 1.0))
        z = max(bl[0].stell(t, TB), .7 * bl[1].stell(t, TB + .22), .5 * blitzen(t, (1.25,)))
        m.stell(st, t * 1.1, 1.5 * z)
        la(t, (1.5 + 8 * st, -1, .4), an=st)
        zuck = max(0, math.sin((t - 1.05) * 40)) * (1.0 < t < 1.22) + max(0, math.sin((t - 2.3) * 44)) * (2.28 < t < 2.5)
        h.stell(t, ort=(0, -.1, 0), dreh=0, trink=0, kopf=(K(t, (0, 0), (2.3, 5)), 0, 0), gesicht=dict(h.rede(G), lid=(2, 2 - 26 * zuck), braue=(-2, 1), brauez=(-.02, -.02 + .012 * zuck), schief=.03), wind=(.35 + 1.3 * st, (.9, .3), 5 + 7 * st))
        cam(lerp((.12, -3.9, 1.90), (0, -2.35, 1.98), weich(t / 2.6)) + hand(t) + zitter(t, .7 * st + 2.0 * glocken(t, (TB,))), lerp((0, 0, 2.02), (0, 0, 2.04), t / 2.6), 30, K(t, (0, 0), (2.6, 3)))
    return f


def c05():
    m, H = platz_(1, GRAU)
    l, h = F.lola(), None
    sturmlampen((.4, 0, 2.2), 420, 380, d=1.1)
    P = (-.52, -.1, 0)
    W.laterne(P, 50)
    la = blaetter(130)
    bl = Blitz((5, 26, 18), (6.4, 24, 1), .16, 6, licht=30000)
    ta = russ(Q.Taube(1.1))
    k = haus_oben(2)

    def f(t):
        G = START["c05"] + t
        o, z = lippen("lola", G)
        m.stell(1, 2 + t * 1.3, 1.5 * bl.stell(t, 1.35))
        la(t, (13, -1, .6))
        d = V((-1, 0, -.10 + .06 * math.sin(t * 7))).normalized()
        fliegt(l, V((P[0], P[1] + .42, 1.95)) - d * .20, d, 96 + 5 * math.sin(t * 11), t, arme=dict(l=(-.24, -.43, .62), r=(.24, -.43, .62), h="faust"))
        l.kopf.rotation_euler = (R(-6 + 6 * math.sin(t * 9)), R(30 + 6 * math.sin(t * 13)), 0)
        l.g.setzen(lid=(66, 66), unterlid=(-78, -78), braue=(18, 18), brauez=(.05, .05), mund=(.12 + .08 * z, 0, .05 + .22 * o), zaehne=1 if o > .3 else 0, blick=(-10, 0))
        ta.stell(lerp((-3.6, -.7, 3.4), (4.2, .4, 2.9), (t - .5) / .8), -90, -120 * t * 5, (0, 0))
        k.location, k.rotation_euler, k.scale = lerp((-9, 13, 4.2), (10, 15, 6.4), t / 2.2), (.4 + t, .3, t * 2), (.75,) * 3
        cam(lerp((.35, -4.7, 1.65), (.20, -4.0, 1.85), weich(t / 2.1)) + zitter(t, 1.3 + 2 * glocken(t, (1.35,))), V((.05, 0, 2.20)), 27, K(t, (0, -7), (2.2, 4)))
    return f


def c06():
    m, H = platz_(1, GRAU)
    h = Held()
    sturmlampen((-.4, 0, 1.9), 330, 260)
    T = Tornado((2.9, 17, 0), 15, 6.0, .7)
    la = blaetter(130)
    f2 = tornado_stadt(T)

    def f(t):
        G = START["c06"] + t
        z = blitzen(t, (.80,))
        m.stell(1, 4 + t * 1.4, .9 * z)
        ti = raus((t - .12) / .68, 2) * .999 + .001
        T.stell(t + 3, 1.0 if ti > .99 else ti)
        f2(t + 3)
        la(t, (13, -1, .6))
        zuck = max(0, math.sin((t - 1.15) * 44)) * (t > 1.15)
        h.stell(t, ort=(-.62, -.1, 0), dreh=10, trink=weich((t - 1.12) / .28), gesicht=dict(h.rede(G), lid=(2, 2 - 22 * zuck), braue=(-2, 1), brauez=(-.02, -.018)), wind=(1.7, (.9, .3), 12))
        cam(lerp((-.10, -3.4, 1.55), (-.05, -3.0, 1.60), t / 1.5) + zitter(t, .9 + 1.8 * glocken(t, (.80,))), V((.02, 0, 2.12)), 25, K(t, (0, 4), (1.5, -3)))
    return f


def c07():
    m, H = platz_(1, GRAU)
    h = Held()
    T = Tornado((0, 13, 0), 17, 8.5, 1.1)
    for q in H[2:4] + H[8:10]:
        zeige(q, False)
    f2 = tornado_stadt(T)
    la = blaetter(150, weit=(14, 16, 9))
    sturmlampen((0, -1.5, 1.5), 260, 330, d=1.2)
    N.flaeche((-9, 2, 10), (0, 13, 7), "#cfd8ff", 2300, 7), N.flaeche((10, 4, 6), (0, 13, 6), "#ffb48a", 1000, 6)
    p = F.leute(1)
    bl = Blitz((-7, 22, 18), (-8.5, 20, 1), .17, 8, licht=30000)

    def f(t):
        m.stell(1, 6 + t * 1.5, .8 * bl.stell(t, .72))
        T.stell(t + 5)
        f2(t + 5)
        la(t, (14, -1, 1), mitte=(0, 3, 4))
        q, w = T.bahn(t + 5, .22, 150, .9, 2.4)
        p.pose(ort=q, dreh=w, neig=(30, 20, 0), l=(-.6, -.1, 1.4), r=(.6, -.1, 1.3), handl="flach", handr="flach", fl=(-.2, .4, .1), fr=(.2, -.3, .2))
        p.g.setzen(**ANGST)
        h.stell(t, ort=(0, -1.5, 0), dreh=0, trink=1, gesicht=dict(lid=(-20, -20)), wind=(1.8, (.9, .3), 12))
        cam(lerp((.9, -8.8, .75), (.2, -6.9, .85), raus(t / 1.35, 2)) + zitter(t, 1.0 + 2 * glocken(t, (.0, .72))), lerp((0, 4, 5.0), (0, 4, 4.5), t / 1.35), 19, K(t, (0, -7), (1.35, 2)))
    return f


def c08():
    m, H = platz_(1, GRAU)
    b, l = F.bram(), None
    T = Tornado((0, 9.5, 0), 20, 9, 3.4)
    ta = russ(Q.Taube(1.5))
    f2 = tornado_stadt(T, 5)
    ZH = 7.2
    lampen((0, 0, ZH), 330, 330, warm="#ffe8dc", blau="#7f9cff", d=1.5)
    N.flaeche((-7, 0, 12), (0, 10, ZH), "#cfd8ff", 900, 6)
    la = blaetter(90, weit=(10, 10, 8))
    ki = haus_oben(4)

    def f(t):
        G = START["c08"] + t
        m.stell(1, 8 + t * 1.5, .8 * blitzen(t, (.9,)))
        T.stell(t + 2, tempo=7)
        f2(t + 2, 1.05)
        la(t, (12, 0, 1), mitte=(0, 1, ZH))
        o, z = lippen("bram", G)
        s = math.sin(t * 5)
        b.pose(ort=(.15 + .25 * math.sin(t * 2.6), 0, ZH - 1.75 + .22 * math.sin(t * 3.4)), dreh=-8 + 14 * math.sin(t * 2.2), neig=(12 + 5 * s, 9 * math.sin(t * 3.1), 0), kopf=(-14 - 8 * o, 6 * s, 0), l=(-.98, -.12 + .1 * math.sin(t * 15), 1.02 + .16 * math.sin(t * 13)), r=(.98, -.12, 1.02 - .16 * math.sin(t * 13)), handl="flach", handr="flach", fl=(-.42, .30 + .28 * math.sin(t * 9), .12), fr=(.42, .30 - .28 * math.sin(t * 9), .16), fussdreh=(30, 0))
        b.g.setzen(**dict(bram_rede(G, 1.15), lid=(76, 76), unterlid=(-84, -84), braue=(-22, -22), brauez=(.06, .06), blick=(0, -8)))
        ta.stell((-1.65 + .2 * math.sin(t * 3), -.35, ZH + .95 + .15 * math.sin(t * 4)), 20 + 420 * t, 25, (0, 0))
        ki.location, ki.rotation_euler, ki.scale = lerp((7, 5, ZH + 2.6), (-7, 4.2, ZH + .4), t / 1.7), (.4 + t, t * .8, t), (.7,) * 3
        cam(lerp((-1.5, -4.9, ZH - 1.1), (1.2, -4.6, ZH - .5), t / 1.85) + zitter(t, 1.3), V((0, 0, ZH + .12)), 24, 10 * math.sin(t * 2.4))
    return f


def c09():
    m, H = platz_(1, ("#5d6078", 120, .55))
    h, g = Held(), F.held()
    sturmlampen((0, 0, 1.6), 330, 300)
    # Der Sturm bekommt sein Gesicht: derselbe Kopf, riesig, aus Wolke
    wo = stoff("#8f8bb0", "stein", rau=1.0, fleck=.35, leucht=.10)
    hw = stoff("#4a4670", "stein", rau=1.0, fleck=.35, leucht=.06)
    au = licht_stoff("#9ffff4", 7, "sturmauge")
    for o in g.wurzel.children_recursive:
        if o.type == "MESH":
            for i, ma in enumerate(o.data.materials):
                n = ma.name if ma else ""
                o.data.materials[i] = au if n.startswith("iris") else hw if any(s in n for s in ("haar", "strick")) else wo
    for q in g.haare if isinstance(g.haare, (list, tuple)) else [g.haare]:
        if hasattr(q, "data") and q.type == "MESH":
            for i in range(len(q.data.materials)):
                q.data.materials[i] = hw
    kopfteile = set(g.kopf.children_recursive)
    for o in g.wurzel.children_recursive:
        if o.type == "MESH" and o not in kopfteile:
            o.hide_render = True
    GR = 27.0
    wb = [ding(kugel(1, 24, lambda p, i=i: p * (1 + .34 * N.rausch(p + V((i * 2.1, 0, 0)), 1.4))), W.rauch(("#6d6890", "#9a93b8", "#55507a")[i % 3], 1.5, .55, .10)) for i in range(22)]
    z = N.zufall(4)
    wp = [(z.uniform(-1, 1), z.uniform(-1, 1), z.uniform(.7, 1.3), z.random() * 6) for _ in wb]
    N.flaeche((-26, 12, 44), (0, 44, 28), "#cfd8ff", 60000, 16), N.flaeche((28, 18, 14), (0, 44, 26), "#8f6cff", 45000, 16)
    la = blaetter(120)
    bl = [Blitz((-13, 34, 20), (-10, 30, 1), .20, 5, licht=60000), Blitz((14, 36, 20), (10.5, 30, 1), .20, 7, licht=60000)]

    def f(t):
        zz = max(bl[0].stell(t, .15), bl[1].stell(t, 1.30))
        m.stell(1, 9 + t * 1.2, 1.3 * zz)
        la(t, (12, -1, .6))
        auf = raus((t - .05) / .9, 2)
        kz = 20 + 8.5 * auf
        g.wurzel.scale = (GR,) * 3
        g.pose(ort=(0, 46, kz - 2.1 * GR), l=(-.5, .2, .1), r=(.5, .2, .1), kopf=(K(t, (0, 14), (1.2, 8)), 0, 3 * math.sin(t * 2)))
        g.mantel.wind(t, 1.2, (.6, .5), 5)
        g.g.setzen(lid=(-22, -22), unterlid=(-10, -10), braue=(30, 30), brauez=(-.045, -.045), blick=(0, -14), mund=(.16, -.05, .05 + .10 * K(t, (.9, 0), (1.25, 1))), zaehne=2)
        for o, (a, b_, s, ph) in zip(wb, wp):
            o.location = (a * 24, 42 + 6 * b_, kz - 13.5 - 4 * abs(b_) + 3.5 * abs(a) + .8 * math.sin(t * 1.6 + ph))
            o.scale = (7.5 * s, 5.0 * s, 4.6 * s)
        h.stell(t, ort=(0, -.6, 0), dreh=0, trink=1, gesicht=dict(lid=(-14, -14), braue=(-4, 6), blick=(0, 0)), wind=(1.8, (.9, .3), 12))
        cam(lerp((.35, -5.2, .95), (.1, -4.6, .80), weich(t / 1.8)) + zitter(t, 1.0 + 2 * glocken(t, (.15, 1.30))), lerp((0, 0, 2.1), (0, 0, 2.55), raus(t / .9, 2)), 22, K(t, (0, -4), (1.8, 2)))
    return f


def c10():
    m, H = platz_(1, GRAU)
    h, l = Held(), F.lola()
    sturmlampen((0, 0, 1.6), 380, 330, d=1.1)
    T = Tornado((-3.4, 18, 0), 15, 6, .7)
    f2 = tornado_stadt(T)
    la = blaetter(130)
    ke = keks_in(l, .17)
    N.punktlicht((-.10, -.75, 1.75), "#ffc070", 26, .25)

    def f(t):
        G = START["c10"] + t
        o, z = lippen("lola", G)
        m.stell(1, 11 + t * 1.2, .9 * blitzen(t, (.05, 1.75)))
        T.stell(t + 1)
        f2(t + 1)
        la(t, (-12, -1, .6))
        an = raus(t / .75, 2)
        hoch = weich((t - .22) / .35)
        bx = lerp((-.18, -.52, .62), (-.10, -.66, .98), hoch)
        ke.location, ke.rotation_euler = bx, (R(-10), 0, R(-52))
        a = dict(l=bx + V((-.06, .10, -.13)), handl="halten")
        l.pose(ort=lerp((-2.0, -.30, 0), (-.72, -.30, 0), an), dreh=58, neig=(24 - 16 * weich((t - .7) / .5), 0, 0), kopf=(-20 - 6 * o, 0, -10), r=(.55, -.20, .30), handr="faust", **a, **(l.lauf(t, 2.2, .34, .22) if an < .97 else {}))
        l.g.setzen(lid=(30, 30), unterlid=(-40, -40), braue=(-22, -22), brauez=(.04, .04), blick=(6, 8), mund=(.10 + .07 * z, .02, .02 + .20 * o), zaehne=1 if o > .3 else 0)
        for z_, v in l.zoepfe:
            z_.rotation_euler = (R(-70 + 10 * math.sin(t * 21 + v)), R(v * 12), R(-30))
        h.stell(t, ort=(.74, .0, 0), dreh=K(t, (.35, -6), (.75, -44)), kopf=(K(t, (.4, 0), (.8, 14)), 0, 0), gesicht=dict(lid=(K(t, (.7, 2), (1.0, 14)),) * 2, blick=(-8, K(t, (.4, 0), (.7, -20))), braue=(-4, 2)), wind=(1.3, (-.9, .3), 12))
        cam(lerp((-.15, -4.4, 1.35), (.0, -3.6, 1.50), weich(t / 2.1)) + zitter(t, .9), lerp((-.10, 0, 1.55), (-.02, 0, 1.72), t / 2.1), 27, K(t, (0, 5), (2.1, 0)))
    return f


def c11():
    m, H = platz_(1, GRAU)
    h, b = Held(False), F.bram()
    T = Tornado((-3.2, 18, 0), 15, 6, .7)
    f2 = tornado_stadt(T)
    la = blaetter(90)
    lampen((0, 0, 1.9), 300, 200, warm="#ffe0c0")
    N.punktlicht((.10, -1.0, 1.75), "#ffc070", 30, .25)
    ke = keks_in(h.p, .13)
    ta = russ(Q.Taube(1.1))

    def f(t):
        q = t if t < .22 else .22 + .12 * (t - .22)             # die Welt hält den Atem an
        hell = K(t, (.75, 0), (1.3, 1))
        m.stell(1 - .55 * hell, 12 + q, 0)
        T.stell(q + 3)
        f2(q + 3)
        la(q * 1.3, (10, -1, .6))
        b.pose(ort=(1.55, 5.2, 5.3), dreh=0, neig=(0, 168 + 24 * q, 0), l=(-.9, -.1, 1.0), r=(.9, -.1, 1.0), handl="flach", handr="flach", fl=(-.3, .4, .2), fr=(.3, -.2, .1))
        b.g.setzen(**MAUL)
        ta.stell((-1.5, 2.2, 2.9), 200 * q, 140, (0, 0))
        a = halte(ke, lerp((.24, -.80, .62), (.12, -.60, .92), raus((t - .1) / .5, 2)), (-6, 0, 0))
        s = weich((t - .55) / .4)
        h.stell(t, ort=(0, -.1, 0), dreh=-2, kopf=(K(t, (0, 14), (.5, 12), (1.1, 4)), 0, -4), gesicht=dict(lid=(K(t, (0, 4), (.35, 40), (.75, 40), (1.05, -14)),) * 2, unterlid=(-26 * s, -26 * s), blick=(6 * (1 - s), K(t, (0, -20), (.7, -20), (1.0, 0))), braue=(-4 - 12 * s, 3 - 14 * s), brauez=(.02 * s, .02 * s), mund=(.09 + .05 * s, .045 * s, 0), schief=.01), wind=(1.3 * math.exp(-5 * t) + .2, (.8, .4), 6), links=(-.48, -.08, .02), handl="locker", **a)
        cam(lerp((.05, -3.1, 1.80), (.0, -2.55, 1.92), weich(t / 1.3)) + hand(t), V((0, 0, 1.92)), 31, K(t, (0, 0), (1.3, -2)))
    return f


def c12():
    m, H = platz_(dunst=("#e0909c", 170, .70))
    h, l = Held(False), F.lola()
    ke = keks_in(h.p, .13)
    lampen((0, -.6, 1.6), 420, 200, d=1.3)
    T = Tornado((0, 14, 0), 17, 8, 1.0)
    rb = [regenbogen((0, 62, -3), 30, 5.2, 1.7), regenbogen((0, 63, -3), 38.5, 3.6, 1.0, True)]
    plaetze = [(q, q.location.copy(), q.rotation_euler.copy()) for q in H[2:4] + H[8:10]]
    gl = Z.Schwarm(260, licht_stoff("#fff0a8", 7, "glitzer"), kugel(1, 5), 5)
    ga = gl.r.random((260, 4))
    st = []
    z = N.zufall(8)
    for i, (q, o, r) in enumerate(plaetze):
        st.append([(ding(kugel(1, 16, lambda p, i=i: p * (1 + .3 * N.rausch(p + V((i, 0, 0)), 1.5))), W.rauch("#e8c8c0", .6, 1.2, .15)), z.uniform(-1, 1), z.uniform(.6, 1.2)) for _ in range(6)])
    rg = ringe(3, "#fff2c8", 7, .05)

    def f(t):
        st_ = 1 - weich((t - .02) / .30)
        m.stell(st_, 13 + t * 2, 2.2 * math.exp(-9 * max(0, t - .05)) * (t > .05))
        T.stell(t + 3, 1.0, 1 - weich(t / .35))
        for i, r in enumerate(rb):
            r(raus((t - .25 - .18 * i) / .9, 2) if t > .25 + .18 * i else 0)
        for i, (q, o, r) in enumerate(plaetze):
            ab = 1.30 + .10 * i
            x = t - ab
            y = max(0, 1 - max(0, x + .62) / .62) if x < 0 else .05 * abs(math.sin(x * 18)) * math.exp(-6 * x)
            q.location = o + V((0, 0, 11 * y ** .75 if x < 0 else 2.0 * y))
            q.rotation_euler = (r.x + .5 * y * (1 if i % 2 else -1), r.y + .5 * y, r.z + 1.5 * y)
            for d, s, g in st[i]:
                u = x / .75
                d.hide_render = not 0 < u < 1
                if 0 < u < 1:
                    d.location = o + V((s * 3.2 * (.5 + raus(u, 2)), -2.0, .5 + .8 * u * g))
                    d.scale = (g * (.5 + .9 * raus(u, 2)),) * 3
                    d.active_material.node_tree.nodes["sicht"].outputs[0].default_value = (1 - u) ** 1.2
        w = ga[:, 0] * 6.28 + t * 1.2
        r_ = 1.0 + 9 * raus(t / 1.2, 2) * (.3 + ga[:, 1])
        gl.stell(np.stack([np.cos(w) * r_, 9 + np.sin(w) * r_ * .7, 12 * ga[:, 2] + 1.5 - 1.6 * t * (.5 + ga[:, 3])], 1), .055 * (.4 + ga[:, 3]) * (.5 + .5 * np.sin(t * 9 + ga[:, 0] * 40)) * (t > .1) * max(0, 1 - t / 2.4))
        ring_stell(rg, t, (0, 6, 5), (0, -1, 0), 15, .7, .02, .10)
        a = halte(ke, (.16, -.60, .84), (-6, 0, 0))
        h.stell(t, ort=(.05, -.8, 0), dreh=0, links=(-.48, -.08, .02), handl="locker", gesicht=dict(lid=(-18, -18), unterlid=(-20, -20), braue=(-14, -12), mund=(.14, .04, 0)), wind=(.4 + 1.6 * math.exp(-3 * t), (.2, 1), 7), **a)
        l.pose(ort=(-.95, -.7, 0), dreh=150 - 118 * weich((t - .5) / .4), hoch=.05 * abs(math.sin(t * 9)) * (t > .8), l=(-.55, -.15, 1.40), r=(.55, -.15, 1.40), handl="flach", handr="flach")
        l.g.setzen(**LACHT)
        cam(lerp((0, -6.6, .95), (0, -7.6, 1.10), raus(t / 1.6, 2)) + hand(t) + zitter(t, 2.4 * glocken(t, (.05,)) + 1.0 * glocken(t, (1.30, 1.40, 1.50, 1.60))), lerp((0, 4, 4.0), (0, 4, 4.3), t / 2.1), 20, K(t, (0, 3), (2.1, -1)))
    return f


def c13():
    m, H = platz_()
    h, b, l = Held(False), F.bram(), F.lola()
    ke = keks_in(h.p, .13)
    lampen((0, 0, 1.8), 340, 150, d=1.15)
    rb = [regenbogen((3, 62, -3), 30, 5.2, 1.6), regenbogen((3, 63, -3), 38.5, 3.6, .9, True)]
    H[2].rotation_euler.y += .20
    H[3].rotation_euler.y -= .14
    TB = 1.75
    z = N.zufall(6)
    st = [(ding(kugel(1, 18, lambda p, i=i: p * (1 + .3 * N.rausch(p + V((i, 0, 0)), 1.5))), W.rauch("#e8c8c0", .6, 1.2, .15)), z.uniform(0, 6.28), z.uniform(.6, 1.2)) for i in range(10)]
    ta = russ(Q.Taube(1.15))

    def f(t):
        G = START["c13"] + t
        m.stell(0)
        for r in rb:
            r(1)
        a = halte(ke, (.18, -.60, .90), (-6, 0, 0))
        s = weich((t - .1) / .3)
        ho = .07 * math.exp(-7 * max(0, t - TB)) * abs(math.sin((t - TB) * 22)) * (t > TB)
        h.stell(t, ort=(-.25, -.45, ho), dreh=4, links=(-.48, -.08, .02), handl="locker", kopf=(0, 0, K(t, (0, 0), (.4, 6), (1.2, -4))), gesicht=dict(h.rede(G), lid=(K(t, (1.0, 0), (1.2, -30)),) * 2, unterlid=(-14, -14), braue=(-10, -6)), wind=(.35, (.6, .5), 5), **a)
        ta.stell(lerp((-1.8, -.4, 4.4), (-.25, -.30, 2.60 + ho), raus(t / .55, 2)), -10, 0, (0, 18 * math.sin(t * 5)))
        fa = min(1, t / TB)
        zp = 9 * (1 - fa ** 2)
        lg = t > TB
        q = .10 * math.exp(-6 * max(0, t - TB)) * math.sin((t - TB) * 26) * lg
        b.pose(ort=(1.55, .95, zp + .30 + q), dreh=-28, neig=(0, 0, 0), l=(-.95, -.15, 1.05), r=(.95, -.15, 1.05), handl="flach", handr="flach", fl=(-.35, -.62, .05), fr=(.35, -.62, .05), hoch=-.50, kopf=(-6 + 16 * q * 10, 0, 0))
        b.g.setzen(**(dict(MAUL) if not lg else dict(lid=(-8, 30), unterlid=(-20, -40), braue=(-14, -4), brauez=(.02, .05), mund=(.16, -.02, .05), zaehne=1, blick=(18 * math.cos(t * 9), 14 * math.sin(t * 9)))))
        for d, w, g in st:
            u = (t - TB) / .7
            d.hide_render = not 0 < u < 1
            if 0 < u < 1:
                d.location = V((1.55, .95, .25)) + V((math.cos(w), math.sin(w), .25)) * 1.5 * raus(u, 2) * g
                d.scale = (.20 + .35 * raus(u, 2) * g,) * 3
                d.active_material.node_tree.nodes["sicht"].outputs[0].default_value = (1 - u) ** 1.2
        l.pose(ort=(-1.60, .25, 0), dreh=24, hoch=.03 * abs(math.sin(t * 8)), l=(-.50, -.30, .30), r=(.50, -.30, .30), handl="locker", handr="locker", kopf=(0, 0, 10))
        l.g.setzen(**LACHT)
        cam(lerp((.05, -4.8, 1.55), (.10, -4.3, 1.60), weich(t / 2.3)) + hand(t) + zitter(t, 1.6 * glocken(t, (TB,))), V((.10, 0, 1.92)), 26, K(t, (0, -2), (2.3, 2)))
    return f


def c14():
    m, H = platz_(dunst=("#c890b0", 140, .75))
    h = Held(False)
    ke = keks_in(h.p, .13)
    rosinen(ke)
    lampen((0, 0, 1.9), 310, 150)
    kr = X.Kruemel(14, 3, (.004, .012))
    TE = 1.30
    fl = Z.flocken(260)
    sn = einschneien()
    rg = ringe(3, "#dff6ff", 8, .03)

    def f(t):
        e = weich((t - TE + .04) / .10)
        m.stell(.55 * e, t, 1.2 * math.exp(-8 * max(0, t - TE)) * (t > TE), e)
        sn(e * .9)
        fl(t, an_mitte(e))
        bi = weich(t / .22) * (1 - weich((t - .38) / .22))
        a = halte(ke, lerp((.16, -.62, .80), (.03, -.50, .90), bi), (-8 - 6 * bi, 0, 0))
        ka = .45 < t < 1.02
        g = kau(t) if ka else dict(mund=(.05, 0, .05 * bi * 2), schief=.0)
        kr.stell(t, h.p.wurzel.location + V((.03, -.62, 1.80)), .22, 1.2, ab=.32)
        fest = weich((t - 1.02) / .12)
        h.stell(t if t < 1.02 else 1.02, ort=(0, -.1, 0), dreh=0, links=(-.48, -.08, .02), handl="locker", kopf=(6 * bi, 0, 0), gesicht=dict(g, lid=(K(t, (.4, -20), (1.02, -30), (1.12, 44)),) * 2, blick=(4 * fest, -22 * weich((t - 1.12) / .1)), braue=(-6 + 4 * fest, 0), brauez=(.02 * fest, .02 * fest)), wind=(.3 + .8 * e, (.6, .5), 5), **a)
        ring_stell(rg, t, (0, -.3, 1.6), (0, -1, 0), 4.5, .5, TE, .05)
        cam(lerp((.10, -3.2, 1.85), (.0, -2.45, 1.94), weich(t / 1.3)) + hand(t) + zitter(t, 1.6 * glocken(t, (TE,))), V((0, 0, 1.94)), 31, K(t, (0, 2), (1.6, -2)))
    return f


def an_mitte(e):
    return (0, 3, 4) if e > .3 else (0, 3, -60)


def c15():
    m, H = platz_(dunst=KALT)
    b = F.bram()
    lampen((.1, 0, 2.0), 360, 260, warm="#fff0e4", blau="#8fc0ff", d=1.15)
    ta = russ(Q.Taube(1.5))
    sn = einschneien(("iris",))
    wuerfel = ding(klotz(.86, .90, .98, .10, arc=2, flach=2), _klar(), None, (-1.45, .25, .49), (0, 0, 16))
    eiszapfen(((-.36, -.34, -.18), (.36, -.34, -.18)), 11, (.10, .34), .065, 3, b.kopf)
    for x, y, d in ((-3.9, 6.0, 0), (4.2, 6.2, 0)):
        eiszapfen(((x - 1.4, y, 3.4), (x + 1.4, y, 3.4)), 12, (.3, .9), .13, 5)
    fl = Z.flocken(420, weit=(9, 14, 8))
    ha = rauchfahne(5, "#f2f8ff", 4)

    def f(t):
        G = START["c15"] + t
        m.stell(.55, 20 + t * .3, 0, 1)
        sn(.95)
        fl(t, (0, 3, 3.5), (.5, -.3, -1.2))
        ta.stell((-1.45, .25, .06), 20, 0, (0, 10))
        o, z = lippen("bram", G)
        zi = math.sin(t * 52)
        b.pose(ort=(.12 + .012 * zi, 0, 0), dreh=-6, hoch=-.05, neig=(6, 0, 1.2 * zi), kopf=(4 - 4 * o, 0, 2.5 * math.sin(t * 47)), l=(.10, -.50, .56 + .02 * zi), r=(-.10, -.54, .44 - .02 * zi), handl="faust", handr="faust", poll=(-1, .1, -.4), polr=(1, .1, -.4))
        kl = .5 + .5 * math.sin(t * 60)
        g = dict(bram_rede(G, .8), lid=(20, 20), unterlid=(-30, -30), braue=(-22, -22), brauez=(.03, .03), blick=(K(t, (1.1, 0), (1.4, -16), (2.2, -16), (2.5, 0)), K(t, (1.1, 0), (1.4, 12), (2.2, 12), (2.5, 0))))
        if G < 29.80:
            g.update(mund=(.17, -.01, .03 + .03 * kl), zaehne=2)
        b.g.setzen(**g)
        bpy.context.view_layer.update()
        ha(t, b.kopf.matrix_world @ V((0, -.42, -.18)), .1, .8)
        cam(lerp((.30, -5.0, 1.75), (.05, -4.0, 2.0), weich(t / 2.9)) + hand(t), lerp((-.12, 0, 1.75), (.04, 0, 2.02), t / 2.9), 27, K(t, (0, 3), (2.9, -2)))
    return f


def _klar():
    """Klares Eis: man sieht die Taube darin"""
    m = bpy.data.materials.new("klareis")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = N.Knoten(m.node_tree)
    f = k("LayerWeight", {0: .35}).outputs["Facing"]
    n = k("TexNoise", {"Vector": k("TexCoord").outputs["Object"], "Scale": 5.0, "Detail": 5.0}).outputs[0]
    a = k.rechne("ADD", .16, k.rechne("ADD", k.rechne("MULTIPLY", f, .6), k.rechne("MULTIPLY", k.rechne("SUBTRACT", n, .52, klemm=True), 1.6)), klemm=True)
    b = k("BsdfGlossy", {0: (.75, .92, 1, 1), 1: .08})
    e = k("Emission", {0: (.55, .85, 1, 1), 1: .55})
    k.l.new(k("MixShader", {0: a, 1: k("BsdfTransparent").outputs[0], 2: k("MixShader", {0: .45, 1: b.outputs[0], 2: e.outputs[0]}).outputs[0]}).outputs[0], k("OutputMaterial").inputs[0])
    return m


def c16():
    m, H = platz_(dunst=KALT)
    h = Held(False)
    ke = keks_in(h.p, .15)
    rosinen(ke, .15)
    lampen((0, 0, 1.9), 320, 240, warm="#fff0e4", blau="#8fc0ff")
    fl = Z.flocken(420, weit=(8, 12, 7))
    sn = einschneien(("iris",))

    def f(t):
        G = START["c16"] + t
        m.stell(.55, 22 + t * .3, 0, 1)
        sn(.95)
        fl(t, (0, 3, 3.0), (.5, -.3, -1.2))
        a = halte(ke, lerp((.18, -.56, .62), (.20, -.74, .80), weich(t / .35)), (-4, 0, 14 * weich(t / .35)))
        h.stell(t, ort=(-.06, -.1, 0), dreh=2, links=(-.48, -.08, .02), handl="locker", kopf=(K(t, (0, 8), (.25, 2)), K(t, (1.0, 0), (1.35, 4)), 0), gesicht=dict(h.rede(G), lid=(-22, -22), blick=(K(t, (0, 6), (.2, 0)), K(t, (0, -22), (.22, 0))), braue=(2, -2)), wind=(.4, (.6, .5), 4), **a)
        cam(lerp((.10, -3.3, 1.80), (.06, -2.75, 1.86), weich(t / 1.5)) + hand(t), V((.03, 0, 1.86)), 30, K(t, (0, -2), (1.5, 1)))
    return f


def c17():
    m, H = platz_(dunst=("#d890a8", 145, .75))
    h, b = Held(), F.bram()
    lampen((0, 0, 1.9), 330, 140)
    fl = Z.flocken(300, weit=(8, 12, 7))
    ta = Q.Taube(1.15)
    sn = einschneien(("iris",))
    TS = 1.00
    gl = Z.Schwarm(120, licht_stoff("#eaffff", 8, "tropfen"), kugel(1, 5), 5)
    ga = gl.r.random((120, 4))
    rg = ringe(3, "#fff2c8", 7, .03)

    def f(t):
        G = START["c17"] + t
        w = weich((t - TS) / .45)
        m.stell(.55 * (1 - w), 24 + t * .3, .5 * math.exp(-7 * max(0, t - TS)) * (t > TS), 1 - w)
        sn(.95 * (1 - w))
        fl(t, (0, 3, 3.0) if w < .6 else (0, 0, -50), (.5, -.3, -1.2))
        x = max(0, t - TS)
        gl.stell(np.stack([(ga[:, 0] - .5) * 7 * (1 + .3 * x), ga[:, 1] * 6 - .5, .3 + 3.2 * ga[:, 2] + 1.4 * x * ga[:, 3] - 1.6 * x * x], 1), .022 * (.4 + ga[:, 3]) * (t > TS) * max(0, 1 - x / .9))
        ring_stell(rg, t, (0, -.2, 1.7), (0, -1, 0), 5, .6, TS, .07)
        se = weich(t / .22) * (1 - weich((t - .30) / .3))
        # Bram steht daneben, schuettelt sich und taut auf
        zi = math.sin(t * 55) * (1 - w)
        b.pose(ort=(1.12 + .010 * zi, 1.0, 0), dreh=-14, neig=(0, 0, 1.1 * zi), kopf=(0, 0, 2 * zi), l=lerp((.10, -.50, .56), (-.62, -.06, .06), w), r=lerp((-.10, -.54, .44), (.62, -.06, .06), w), handl="faust", handr="faust")
        b.g.setzen(lid=(24, 24), unterlid=(-20, -20), braue=(-16, -16), brauez=(.03, .03), blick=(-14, 2), mund=lerp((.15, -.01, .04), (.10, -.03, .02), w), zaehne=2 if w < .5 else 0)
        h.stell(t, ort=(-.22, -.1, 0), dreh=2, hoch=.03 * se - .012, kopf=(K(t, (0, 2), (.2, -8), (.6, 6), (1.0, 0)), 0, 0), gesicht=dict(h.rede(G), lid=(K(t, (0, -20), (.22, -34), (.55, -80), (.9, -80), (1.1, 2)),) * 2, braue=(-4, 3)), wind=(.45, (.8, .4), 6))
        cam(lerp((.05, -3.9, 1.80), (.25, -4.9, 1.45), weich((t - .8) / 1.5)) + hand(t), lerp((0, 0, 1.95), (0, 0, 2.02), weich((t - .8) / 1.5)), 27, K(t, (0, 2), (2.3, -4)))
    return f
