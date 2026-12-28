"""Die Einstellungen der Folge "In dieser Stadt kann ich die Zeit anhalten". Jede Funktion baut ihre Szene und gibt eine Funktion bild(t) zurück (t = Sekunden seit Schnitt)."""
from kopf import *
import zeit as T
from zeit import Frost, Menge, Mond, bart, leiter, schnipp

TF = 1.70                                                                 # hier steht die Zeit das erste Mal
MOND_ORT = V((-10, 96, 50))
DU = ("#d9708f", 150, .75)


def eis_hand(p, s="r"):
    """Eis in der Hand des Helden (statt Saft)."""
    e = X.eis(p.rumpf)
    e.scale = (.82,) * 3
    return e


def eis_stell(e, bx, dr=(8, 0, 0)):
    e.location, e.rotation_euler = bx, [R(w) for w in dr]
    return dict(r=V(bx) + V((.115, .10, .0)), handr="halten")


def c01():
    hi, so, H = stadt(dunst=DU)
    fr = Frost(hi, so, DU)
    h, m, mo = Held(), Menge(), Mond(8.5)
    lampen((0, 0, 1.7), 330, 120)
    rg = ringe(4, "#8ffff2", 9, .03)

    def f(t):
        G = START["c01"] + t
        x = raus((t - TF) / .22)
        fr.stell(x, t)
        m.stell(t, min(t, TF))
        mo.stell(t, MOND_ORT, neig=(14, 0, 0), brennt=0, gesicht=T.MOND_SCHLAF)
        steht(h, t, G, trink=0, kopf=(0, 0, K(t, (0, 12), (1.0, 0), (1.5, 0), (1.72, -4))), gesicht=dict(braue=(-4, K(t, (1.4, 3), (1.7, 14))), brauez=(-.02, K(t, (1.4, 0), (1.7, .03)))), wind=(.35, (.6, .5), 6), **schnipp(t, TF))
        ring_stell(rg, t, (0, -.1, .12), (0, 0, 1), 11, .75, TF, .07)
        u = raus(t / 2.4, 2)
        cam(lerp((-1.5, -5.6, 1.35), (.25, -4.5, 1.85), u) + hand(t) + zitter(t, 1.6 * math.exp(-8 * abs(t - TF)) * (t > TF)), lerp((.1, 0, 1.95), (.0, 0, 2.05), u), K(t, (0, 25), (1.6, 27), (1.75, 25.5), (2.5, 25)), K(t, (0, -6), (2.3, 1)))
    return f


def c02():
    hi, so, H = stadt(dunst=DU)
    fr = Frost(hi, so, DU, box=((-2.5, -.9, 1), (2.5, 3, 3.6)))
    h, m = Held(), Menge()
    lampen((0, 0, 1.9), 330, 150)

    def f(t):
        G = START["c02"] + t
        fr.stell(1, t + 3)
        m.stell(t, TF)
        m.ta.stell((-.62, -.42, 2.12), 60, TF * 26, -20, (0, -20))
        steht(h, t, G, trink=K(t, (1.05, 0), (1.35, 1)), kopf=(K(t, (0, 0), (1.1, 0), (1.4, 5)), 0, K(t, (0, -16), (.2, -16), (.55, 2))), gesicht=dict(blick=(K(t, (0, -16), (.45, 0)), 0)))
        cam(lerp((.55, -3.0, 2.0), (.20, -2.7, 2.05), weich(t / 1.6)) + hand(t), V((-.10, 0, 2.05)), 36, K(t, (0, 4), (1.6, 0)), (0, -.35, 2.0), 1.4)
    return f


def c03():
    hi, so, H = stadt(dunst=DU)
    fr = Frost(hi, so, DU, box=((-2.5, -1.4, .3), (4.5, 5, 4)))
    h, m = Held(False), Menge()
    lampen((.7, .3, 1.9), 360, 170, d=1.2)
    e = eis_hand(h.p)
    G_ = V((1.20, .28, 0))

    def f(t):
        G = START["c03"] + t
        fr.stell(1, t + 5)
        nimmt = .98
        m.stell(t, TF, eis=t < nimmt)
        g = weich(t / .75)
        o = lerp((-1.05, -.55, 0), (.62, -.25, 0), g)
        dr = K(t, (0, 78), (.55, 78), (.8, 62), (1.15, 62), (1.5, 8))
        w = h.p.lauf(t, 1.7, .38 * (t < .72), .20) if t < .75 else {}
        if t < nimmt:                                                     # greift nach dem Eis in Brams Hand
            zi = K(t, (.45, (.50, -.12, .05)), (.80, (.40, -.70, 1.02)), (.98, (.36, -.74, 1.04)))
            a = dict(r=zi, handr="locker" if t < .75 else "halten")
            for k in e.children:
                k.hide_render = True
        else:
            for k in e.children:
                k.hide_render = False
            a = eis_stell(e, K(t, (.98, (.25, -.84, 1.04)), (1.5, (.12, -.60, .74)), (1.75, (.02, -.50, .86))))
        h.stell(t, ort=o, dreh=dr, links=(-.48, -.08, .02), handl="locker", kopf=(0, 0, K(t, (0, 0), (.6, -6), (1.2, -2), (1.5, 0))), gesicht=dict(h.rede(G), lid=(2, 2)), wind=(.4, (.3, .6), 6), **a, **w)
        cam(lerp((-.35, -4.5, 1.85), (.55, -3.9, 2.0), weich(t / 1.9)) + hand(t), lerp((.45, .2, 1.80), (.95, .3, 1.95), weich(t / 1.6)), 29, K(t, (0, -4), (1.9, 2)))
    return f


def c04():
    hi, so, H = stadt(dunst=DU)
    fr = Frost(hi, so, DU)
    h, m = Held(False), Menge()
    lampen((.9, .3, 2.1), 380, 170, d=1.2)
    e = eis_hand(h.p)

    def f(t):
        G = START["c04"] + t
        fr.stell(1 - raus(t / .18), t)
        o, z = lippen("bram", G)
        lk = t < .62
        g = dict(lid=(-20, -20), unterlid=(-30, -30), braue=(-12, -12), brauez=(.03, .03), mund=(.13, .02, .16 + .05 * math.sin(t * 22)), zaehne=0) if t < .42 else dict(bram_rede(G), lid=(66, 66), unterlid=(-74, -74), braue=K(t, (.42, (10, 10)), (1.1, (-18, -18))), brauez=(.04, .04), blick=(0, K(t, (.4, -30), (.7, -30), (.95, 0))))
        m.stell(t, TF + t * .9, eis=False, bram=dict(g=g, pose=dict(kopf=(K(t, (0, 6 + 0), (.12, 10), (.25, 3), (.38, 10), (.5, 16), (.8, 14), (1.0, 0)), 4 * o * math.sin(t * 30), K(t, (.9, 0), (1.15, -38))), l=K(t, (.9, (-.70, -.20, .10)), (1.2, (-.72, -.62, .95))), handl="flach", dreh=K(t, (.9, -24), (1.2, -30)), hoch=.06 * o)))
        a = eis_stell(e, K(t, (0, (.03, -.50, .84)), (.8, (.015, -.44, .82)), (1.1, (.03, -.50, .84)), (1.6, (.015, -.44, .82))))
        h.stell(t, ort=(.30, -.35, 0), dreh=4, links=(-.48, -.08, .02), handl="locker", kopf=(K(t, (.6, 0), (.85, 7), (1.1, 0), (1.6, 7)), 0, 0), gesicht=dict(lid=(K(t, (.6, 2), (.85, -50), (1.15, 2), (1.6, -50)),) * 2, mund=(.09, .02, .07 * max(0, math.sin((t - .6) * 5)))), wind=(.35, (.6, .5), 6), **a)
        cam(lerp((.75, -4.1, 2.25), (.95, -3.5, 2.3), weich(t / 2.2)) + hand(t), V((.80, 0, 2.12)), 31, K(t, (0, 3), (2.2, -2)), (.6, -.3, 2.1), 2.4)
    return f


def fallmond(t, u):
    """Mond auf dem Weg nach unten: u 0..1"""
    return lerp((-16, 150, 118), (-2, 62, 40), u)


SCHREI = T.MOND_SCHREI


def c05():
    hi, so, H = stadt(glut=True, stark=2.0, loch=(-.10, 1, .60))
    h, m = Held(False), Menge(taube=False)
    mo = Mond(17, True, licht=.7)
    e = eis_hand(h.p)
    lampen((0, 0, 1.7), 260, 130)
    gl = N.sonne((-.2, 1, .75), "#ff7a2e", .3, 8)
    fu = Z.funkenregen(170, 5, (14, 20, 12))

    def f(t):
        G = START["c05"] + t
        u = t / 1.65
        mo.stell(t, fallmond(t, .30 * weich(u) + .42 * u), (.72, -.45, -.60), 1, (20, 0, 6 * math.sin(t * 5)), SCHREI)
        gl.data.energy = .6 + 5 * u
        m.stell(t, TF + .8 + t, eis=False, weg=(-2.1 - .7 * t, 2.2 + 1.2 * t, 0), bram=dict(g=dict(ANGST), pose=dict(kopf=(-30, 0, 10), dreh=160)), lola=dict(g=ANGST, pose=dict(ort=(.25, 3.9, 0), dreh=175, kopf=(-26, 0, 0))))
        a = eis_stell(e, (.03, -.50, .82))
        h.stell(t, links=(-.48, -.08, .02), handl="locker", dreh=8, kopf=(K(t, (.2, 0), (.6, 0)), 0, 0), gesicht=dict(h.rede(G), lid=(2, 2)), wind=(.3 + .7 * u, (.5, -.7), 9), **a)
        fu(t, (0, 5, 4))
        cam(lerp((.9, -5.4, 1.05), (.5, -4.8, .95), u) + zitter(t, .5 + 1.6 * u), lerp((.0, 0, 3.0), (.0, 0, 3.35), u), 21, K(t, (0, 5), (1.6, -2)))
    return f


def c06():
    hi, so, H = stadt(glut=True, stark=1.8, loch=(-.10, 1, .60))
    m = Menge(lola=False, eis=False, taube=False)
    mo = Mond(17, True, licht=.7)
    lampen((1.4, .6, 2.6), 400, 170, d=1.2)
    orange((1.4, .9, 2.6), 1.3, .8)
    fu = Z.funkenregen(150, 7, (10, 14, 10))

    def f(t):
        G = START["c06"] + t
        o, z = lippen("bram", G)
        mo.stell(t, fallmond(t, .74 + .12 * t / 2), (.72, -.45, -.60), 1, (20, 0, 6 * math.sin(t * 5)), SCHREI)
        s = 1 if math.sin(t * 9) > 0 else -1
        m.stell(t, 2.6 + t, eis=False, weg=(-3.2 + 1.2 * t, 5.0, 0), bram=dict(g=dict(bram_rede(G, 1.2), lid=(76, 76), unterlid=(-84, -84), braue=(18, 18), brauez=(.06, .06), blick=(6 * s, 0)), pose=dict(ort=(1.0 + zitter(t, 1.2).x, .6, .05 * abs(math.sin(t * 14))), dreh=-12, neig=(-4 + 8 * o, 0, 3 * math.sin(t * 13)), kopf=(-6 - 8 * o, 3 * math.sin(t * 23) * o, 0),
                      l=(-.64 + .03 * math.sin(t * 31), -.42, 1.42), r=(.52, .10, 1.52), handl="flach", handr="zeig", poll=(-1, .2, 0), polr=(1, .2, 0))))
        fu(t, (0, 5, 4))
        cam(lerp((.55, -3.9, 1.75), (.75, -3.1, 1.9), raus(t / 2, 2)) + zitter(t, 1.2 + 2.2 * o), lerp((.95, 0, 3.05), (.98, 0, 3.0), t / 2) + zitter(t + 2, 1.2 * o), 27, K(t, (0, 9), (1.0, -7), (2.0, 4)))
    return f


def c07():
    hi, so, H = stadt(glut=True, stark=1.8, loch=(-.10, 1, .60))
    fr = Frost(hi, so, ("#c85a50", 255, .75), sonne2="#6fb4ff", box=((-2.4, -.8, .8), (2.4, 4, 4)))
    h = Held(False)
    m = Menge(lola=False, eis=False, taube=False)
    mo = Mond(17, True, licht=.75)
    e = eis_hand(h.p)
    lampen((0, 0, 1.9), 320, 130)
    orange((0, 0, 2), 1, .9)
    fu = Z.funkenregen(130, 9, (8, 12, 8))
    rg = ringe(3, "#8ffff2", 9, .02)
    TS = 1.55

    def f(t):
        G = START["c07"] + t
        v = min(t, TS)
        fr.stell(raus((t - TS) / .2), t)
        mo.stell(v, fallmond(t, .88 + .06 * v / 1.6), (.72, -.45, -.60), 1, (24, 0, 4 * math.sin(v * 5)), SCHREI)
        m.stell(t, 3.4 + v * 1.3, eis=False, weg=(-1.7 - .5 * v, 2.4, 0), bram=dict(g=ANGST, pose=dict(ort=(3.0 - 1.6 * v, 2.4, 0), dreh=-90, neig=(10, 0, 0), l=(-.62, -.42, 1.42), r=(.62, -.35, 1.42), handl="flach", handr="flach", **m.bram.lauf(v, 2.6, .5, .4))))
        seufz = weich((t - .15) / .2) * (1 - weich((t - .50) / .2))
        a = eis_stell(e, K(t, (.0, (.015, -.44, .82)), (.25, (.06, -.56, .72)), (.9, (.16, -.56, .60))))
        h.stell(t, hoch=.03 * seufz - .02, kopf=(K(t, (0, 5), (.2, -10), (.6, 8), (.9, 2)), K(t, (.2, 0), (.6, 5), (1.3, 0)), 0), gesicht=dict(h.rede(G), lid=(K(t, (0, 2), (.2, -30), (.55, -62), (.85, 0), (1.55, 0), (1.62, 14)),) * 2, blick=(0, K(t, (.7, 0), (.8, 0)))), wind=(.9 * (1 - .8 * (t > TS)), (.6, -.6), 10), **a, **schnipp(t, TS))
        bpy.context.view_layer.update()
        p = h.p.haende["l"].w.matrix_world @ V((0, -.05, -.25))
        ring_stell(rg, t, p, (0, -1, 0), 3.2, .5, TS, .06)
        fu(v, (0, 4, 3))
        cam(lerp((.30, -3.5, 1.80), (.06, -2.95, 1.90), weich(t / 1.8)) + zitter(v, 1.1 * (t < TS)) + hand(t), V((-.05, 0, 2.05)), 32, K(t, (0, -4), (1.8, 1)), (0, -.35, 2.0), 2.4)
    return f


def truemmer(n=26, saat=3, box=((-7, 3, 1.2), (7, 22, 12)), g=(.18, .75), glut=2.2):
    z = N.zufall(saat)
    aus = []
    for i in range(n):
        o = W.brocken(z.uniform(*g), glut if i % 3 else .8, 3, saat=i)
        o.location = [z.uniform(a, b) for a, b in zip(*box)]
        o.rotation_euler = [z.uniform(0, 6) for _ in range(3)]
        aus.append((o, V(o.location), z.random()))
    ziegel = stoff("#c8553c", "dach", rau=.7)
    for i in range(34):
        o = ding(klotz(.30, .20, .05, .3, arc=2), ziegel, None, [z.uniform(a, b) for a, b in zip((-7.5, 5, 2.4), (7.5, 16, 7.5))], [z.uniform(0, 360) for _ in range(3)])
        aus.append((o, V(o.location), z.random()))

    def f(t, tempo=.05):
        for o, p, a in aus:
            o.location = p + V((0, 0, tempo * math.sin(t * .8 + a * 6)))
    return f


def c08():
    hi, so, H = stadt(glut=True, stark=1.8, loch=(-.10, 1, .60))
    fr = Frost(hi, so, ("#c85a50", 260, .75), n=420, box=((-7, -2.2, .2), (7, 14, 9)), gross=(.005, .018))
    fr.stell(1)
    h, m = Held(False), Menge(taube=False)
    mo = Mond(17, True, licht=.55)
    e = eis_hand(h.p)
    lampen((0, 0, 1.8), 330, 150)
    N.flaeche((0, 16, 9), (0, 0, 2), "#ff7a30", 2600, 6)
    N.flaeche((-5, 20, 12), (0, 40, 30), "#ff8a40", 9000, 10)
    tr = truemmer()

    def f(t):
        G = START["c08"] + t
        fr.stell(1, t)
        tr(t)
        mo.stell(3.1, V((-1, 47, 30)), (.72, -.45, -.60), 1, (24, 0, 0), SCHREI)
        m.stell(t, 2.35, eis=False, weg=(-2.7, 1.5, .1), bram=dict(g=ANGST, pose=dict(ort=(2.35, 1.5, .16), dreh=-70, neig=(14, 0, 0), kopf=(-22, 0, 30), l=(-.62, -.42, 1.42), r=(.62, -.35, 1.42), handl="flach", handr="flach", fl=(-.2, -.45, .28), fr=(.2, .42, .10), fussdreh=(20, 0))), lola=dict(g=ANGST, pose=dict(ort=(-2.4, 3.4, .0), dreh=150, kopf=(-26, 0, 0))))
        a = eis_stell(e, K(t, (0, (.16, -.56, .60)), (1.0, (.16, -.56, .60)), (1.5, (.02, -.48, .82))))
        steht(h, t, G, kopf=(K(t, (.3, 0), (.7, -4), (1.3, 0)), 0, K(t, (.2, 0), (.6, 22), (.95, 22), (1.3, -6))), wind=(.12, (.5, .2), 2), **a, **schnipp(t, -.35, zurueck=.75))
        w = R(K(t, (0, -52), (2.65, 40), art=lambda x: x + .07 * math.sin(6.283 * x)))
        d = K(t, (0, 5.0), (2.6, 4.3))
        cam(V((d * math.sin(w), -d * math.cos(w), K(t, (0, .75), (2.6, 1.25)))) + hand(t), V((0, .3, K(t, (0, 2.9), (2.6, 2.8)))), 22, K(t, (0, -7), (2.6, 5)))
    return f


STEIN = [V((.6, 2.5, 3.0)), V((-1.1, 6.0, 5.6)), V((1.0, 9.8, 8.4)), V((-.6, 13.6, 11.4)), V((.8, 17, 14.2))]


def c09():
    hi, so, H = stadt(glut=True, stark=1.8, loch=(-.10, 1, .60))
    fr = Frost(hi, so, ("#c85a50", 260, .75), n=380, box=((-7, -2, 2), (7, 16, 18)), gross=(.010, .035))
    h = Held(False)
    bart(h.p, 1)
    mo = Mond(17, True, licht=.55)
    N.flaeche((0, 22, 13), (0, 40, 30), "#ff8a40", 9000, 10)
    tr = truemmer(20, 8, ((-8, 3, 2.5), (8, 24, 17)), (.18, .6))
    st = []
    for i, p in enumerate(STEIN):
        o = W.brocken(1.05, 1.6, 4, saat=20 + i)
        o.location = p - V((0, 0, .95))
        o.scale = (1.15, 1.0, .85)
        st.append(o)
    la = [N.flaeche((0, 0, 0), (0, 1, 0), c, k, 3) for c, k in (("#ffd2a8", 700), ("#ff7a30", 900))]
    TS = (.0, .55, 1.10, 1.65)

    def f(t):
        G = START["c09"] + t
        fr.stell(1, t)
        tr(t)
        mo.stell(3.1, V((0, 47, 31)), (.72, -.45, -.60), 1, (24, 0, 0), SCHREI)
        k = min(2, int(t / .6))
        u = min(1, (t - .6 * k) / .6)
        s = weich((u - .18) / .70)
        a, b = STEIN[k], STEIN[k + 1]
        p = a.lerp(b, s) + V((0, 0, 1.15 * math.sin(math.pi * s) + .10))
        hock = math.exp(-((u - .10) / .09) ** 2) + math.exp(-((u - .95) / .07) ** 2)
        d = b - a
        dr = math.degrees(math.atan2(d.x, -d.y)) + (360 * weich((u - .10) / .85) if k == 1 else 0)      # Drehsprung
        l_ = math.sin(math.pi * s)
        h.stell(t, ort=p, dreh=dr, neig=(12 * l_ + 14 * hock, 0, 0), hoch=-.20 * hock, links=lerp((-.50, -.10, .10), (-.72, -.20, 1.0), l_), r=lerp((.50, -.10, .10), (.66, -.40, .85), l_), handr="locker", kopf=(-8, 0, 0), fl=(-.2, -.35 * l_, .25 * l_), fr=(.2, .45 * l_, .15 * l_), fussdreh=(16 * l_, 0),
                gesicht=dict(h.rede(G), lid=(2, 2)), wind=(.25 + 1.1 * l_, (.1, .9), 7))
        c = STEIN[0].lerp(STEIN[3], weich(t / 1.8) * .5 + t / 3.6)
        la[0].location, la[1].location = c + V((-4, -5, 2)), c + V((3, 5, 3))
        for l, z in ((la[0], c + V((0, 0, 1.5))), (la[1], c + V((0, 0, 1.5)))):
            l.rotation_euler = (V(l.location) - z).to_track_quat("Z", "Y").to_euler()
        cam(c + V((3.9, -5.4, 1.0)) + hand(t, 2), c + V((-.2, 1.4, 2.7)), 24, K(t, (0, -9), (1.8, 4)))
    return f


def c10():
    hi, so, H = stadt(glut=True, stark=1.6, loch=(0, 1, .6))
    fr = Frost(hi, so, ("#7a5a90", 200, .7), n=420, box=((-6, 8, 6), (6, 24, 34)), gross=(.012, .040))
    h = Held(False)
    bart(h.p, 2)
    mo = Mond(17, False, licht=.22)
    fels = W.brocken(1.2, 1.4, 4, saat=31)
    fels.scale = (1.3, 1.1, .8)
    la = [N.flaeche((0, 0, 0), (0, 1, 0), c, k, 3) for c, k in (("#ffd2a8", 420), ("#5fb8ff", 700))]
    wo = [ding(kugel(1, 24, lambda p, i=i: p * (1 + .25 * N.rausch(p + V((i, 0, 0)), 1.3))), W.rauch("#a8d8ff", .5, 1.2, .3), None, (x, y, z)) for i, (x, y, z) in enumerate(((-4, 20, 15), (-5, 19, 16), (4.5, 22, 19), (5.5, 21, 18.4), (-4.5, 21, 24), (3.6, 20, 26)))]
    for i, o in enumerate(wo):
        o.scale = (2.0 + .4 * (i % 3), 1.2, .8)
    TS = (.18, .68, 1.18, 1.62)
    tr = truemmer(16, 12, ((-7, 12, 6), (7, 26, 26)), (.15, .5))

    def f(t):
        fr.stell(1, t)
        tr(t)
        n = sum(raus((t - s) / .32, 3) for s in TS)
        druck = sum(math.exp(-((t - s - .05) / .12) ** 2) for s in TS)
        z = 7.5 + 4.2 * n
        ort = V((0, 14, z))
        be = .10 + .10 * (1 - druck)
        fels.location = ort - V((0, 0, .98))
        mo.stell(t, V((0, 14.6, z + 2.60 - be * .9 + 17.1)), (0, -1, -1), 0, (-8, 0, 3 * math.sin(t * 9)), dict(lid=(50, 50), unterlid=(-70, -70), braue=(14, 14), brauez=(.04, .04), mund=(.10, .0, .05), blick=(0, -30)))
        h.stell(t, ort=ort, dreh=20, hoch=-.16 + .15 * druck, neig=(6 - 4 * druck, 0, 0), links=(-.46, -.16, 1.42), r=(.46, -.16, 1.42), handl="flach", handr="flach", poll=(-1, -.1, 0), polr=(1, -.1, 0), kopf=(-10 + 14 * druck, 6 * math.sin(t * 9), 0), fl=(-.34, .16, 0), fr=(.34, -.22, 0),
                gesicht=dict(lid=(-20 - 40 * druck,) * 2, braue=(-14, -14), mund=(.13, -.01, .02 + .05 * druck), zaehne=2), wind=(.25 + .5 * druck, (.2, .4), 8))
        la[0].location, la[1].location = ort + V((3.5, -5, 1.5)), ort + V((-4, 3, 0))
        for l in la:
            l.rotation_euler = (V(l.location) - ort - V((0, 0, 1.6))).to_track_quat("Z", "Y").to_euler()
        zk = 7.5 + 4.2 * sum(raus((t - s - .05) / .42, 2) for s in TS)
        cam(V((2.6, 8.2, zk + .35)) + zitter(t, 1.6 * druck), V((-.15, 14, zk + 2.0)), 24, K(t, (0, 6), (2.0, -4)))
    return f


def nacht(**w):
    hi = N.himmel(sonne=(-.3, 1, -.12), zenit="#050822", mitte="#101a4e", rand="#2a3f86", glut="#4a5fae", wolken=0, sterne=8.0, umgebung=1.0, **w)
    N.dunst_setzen(400, "#1c2a66", .5)
    return hi, N.sonne((-.5, -.6, .6), "#a8c4ff", 1.6, 4)


def wolkenmeer(z=0, n=34, saat=2, farbe="#7f92d8", weit=(26, 46)):
    r = N.zufall(saat)
    st = stoff(farbe, rau=1.0, fleck=.05, leucht=.10)
    f = lambda p, i: p * (1 + .28 * N.rausch(p + V((i * 1.7, 0, 0)), 1.5))
    for i in range(n):
        g = r.uniform(2.2, 5.0)
        ding(kugel(1, 36, lambda p, i=i: f(p, i)), st, None, (r.uniform(-weit[0], weit[0]), r.uniform(4, weit[1]), z - r.uniform(.6, 1.8))).scale = (g * 1.4, g, g * .55)


def c11():
    nacht()
    wolkenmeer(-3.4)
    wolkenmeer(-3.8, 14, 7, weit=(12, 9))
    h = Held(False)
    bart(h.p, 3)
    mo = Mond(5.2, False, licht=.40)
    l = leiter(14)
    l.location = (0, .1, -14.0)
    N.flaeche((-3, -4.6, 3.4), (0, 0, 1.6), "#ffd8b0", 420, 2.4), N.flaeche((4, -1.5, 2), (0, 0, 1.6), "#6f8cff", 420, 2.4)
    st = Z.Schwarm(90, licht_stoff("#bdf8ff", 6, "staub"), kugel(1, 6))
    r = np.random.default_rng(4)
    P, g = r.uniform((-4, -2, -1), (4, 5, 6), (90, 3)), r.uniform(.006, .022, 90)

    def f(t):
        G = START["c11"] + t
        z = .035 * math.sin(t * 38) * weich(t / .3) * .4
        hub = K(t, (0, 0), (.35, .10), (.8, .02), (1.3, .14), (2.0, .10))
        o, _ = lippen("held", G)
        mo.stell(t, V((0, 4.35, 6.35 + hub + z * .3)), (0, 0, -1), 0, (0, 0, 2 * math.sin(t * 3)), dict(lid=(20, 20), unterlid=(-60, -60), braue=(16, 16), brauez=(.03, .03), blick=(0, -34), mund=(.08, -.02, 0)))
        h.stell(t, ort=(z * .3, 0, 0), hoch=-.22 + hub, neig=(26 - 60 * hub, 0, 2 * math.sin(t * 5)), kopf=(-6 + K(t, (.5, 6), (.9, -4), (1.6, 8)), 5 * math.sin(t * 2.2), 0), links=(-.52, .16, 1.24), r=(.52, .16, 1.24), handl="flach", handr="flach", poll=(-1, 0, -.2), polr=(1, 0, -.2), fl=(-.22, .02, 0), fr=(.22, -.02, 0),
                gesicht=dict(h.rede(G), lid=(-26 + 14 * math.sin(t * 2.5), -34 + 10 * math.sin(t * 2.5)), unterlid=(-44, -44), braue=(12, 12), brauez=(.02, .02)), wind=(.4, (.7, .3), 5))
        st.stell(P + np.array((0, 0, .03 * math.sin(t))), g)
        cam(lerp((-1.6, -7.6, 1.5), (.7, -6.8, 1.9), weich(t / 2)) + hand(t), lerp((0, 0, 3.05), (0, 0, 3.15), t / 2), 24, K(t, (0, -5), (2, 3)))
    return f


def c12():
    nacht()
    wolkenmeer(-4.5)
    h = Held(False)
    bart(h.p, 3)
    mo = Mond(4.6, False, True, licht=.55)
    l = leiter(9)
    l.location = (2.40, -3.85, -8.0)
    N.flaeche((-3, -10, 4), (0, -3, 1.6), "#ffd8b0", 1500, 3.4), N.flaeche((7, -3, 3), (1, -3, 1.6), "#6f8cff", 1300, 3.4)
    st = X.Kruemel(22, 6, (.02, .06), ("#e8e0f0", "#b8aec8"))
    TP = (.38, .72)

    def f(t):
        G = START["c12"] + t
        e = glocken(t, TP)
        mo.stell(t, V((0, 0, .3 - .05 * e)), (0, 0, -1), 0, (0, 0, 0), dict(lid=(K(t, (.3, 30), (.45, -60), (.9, -60), (1.15, 24)),) * 2, unterlid=(-46, -46), braue=(-10, -10), brauez=(.03, .03), blick=(18, 16), mund=(.12, K(t, (.3, 0), (.9, .045)), 0)))
        s = K(t, (0, .2), (.26, .30), (.38, 0), (.55, .28), (.72, 0), (1.0, .05), (1.25, .30))
        ziel = V((-1.10 + .40 * s, .26 - .5 * s, .98 + .3 * s))
        h.stell(t, ort=(2.40, -4.02, 1.02), dreh=6, links=ziel, handl="flach", poll=(-.2, -.6, -1), r=(.50, -.10, .04), handr="locker", kopf=(0, 0, K(t, (.0, -40), (.85, -40), (1.1, 4))), gesicht=dict(h.rede(G), lid=(K(t, (.9, 0), (1.1, -6)),) * 2), wind=(.4, (.7, .3), 5))
        st.stell(t, (1.3, -3.9, 2.8), .6, 1.4, (.3, .1, .3), ab=TP[1])
        cam(lerp((1.0, -12.6, 2.1), (1.3, -11.2, 2.3), weich(t / 1.6)) + hand(t) + zitter(t, 1.4 * e), V((1.15, 0, 1.9)), 26, K(t, (0, 4), (1.6, -1)))
    return f


def hoher_mond(m, t, loesen=0.0, sack=0.0, gesicht=None):
    m.stell(t, V((-7.5, 92, 48 - 9 * sack)), (0, 0, -1), 0, (16, 0, 14 * sack), gesicht or T.MOND_RUHE)


def c13():
    hi, so, H = stadt(dunst=DU)
    fr = Frost(hi, so, DU)
    h, m = Held(False), Menge(eis=False)
    bart(h.p, 3)
    e = eis_hand(h.p)
    lampen((.4, .4, 1.8), 360, 160, d=1.2)
    TS = .30

    def f(t):
        G = START["c13"] + t
        fr.stell(1 - raus((t - TS) / .2), t)
        o, z = lippen("lola", G)
        q = max(0, t - TS)
        g = dict(lid=(56, 56), unterlid=(-70, -70), braue=(12, -4), brauez=(.05, .01), blick=(K(t, (.7, 0), (1.0, -22), (1.5, 22), (2.0, 0)), 18), mund=(.10 + .06 * z, 0, .03 + .16 * o), zaehne=1 if o > .3 else 0)
        m.stell(t, 2.35 + q * .8, eis=False, weg=(-2.9 - .9 * q, 2.6, 0), bram=dict(g=dict(lid=(50, 50), unterlid=(-60, -60), braue=(10, 10), brauez=(.04, .04), blick=(0, 20), mund=(.09, -.01, .03)), pose=dict(ort=(1.9, 1.9, 0), dreh=-20, kopf=(-18, 0, 16 * math.sin(t * 2.2)), l=(-.62, -.42, 1.35), r=(.62, -.35, 1.35), handl="flach", handr="flach")),
                lola=dict(g=g, pose=dict(ort=(.62, .15, 0), dreh=-10, kopf=(-16 - 4 * o, K(t, (.5, 0), (.8, 10), (1.6, -8)), K(t, (.6, 0), (1.0, -20), (1.5, 22), (2.1, 30))), l=(-.42, -.12, .10), r=K(t, (.7, (.42, -.12, .10)), (1.05, (.34, -.36, 1.30))), handr="flach", fl=(-.18, 0, 0), fr=(.18, 0, 0), fussdreh=(0, 0))))
        a = eis_stell(e, K(t, (0, (.03, -.50, .80)), (1.4, (.03, -.50, .80)), (1.7, (.015, -.46, .86))))
        h.stell(t, ort=(-.55, -.35, 0), dreh=10, kopf=(0, 0, 0), gesicht=dict(lid=(-8, -8), unterlid=(-48, -48)), wind=(.35, (.6, .5), 6), **a, **schnipp(t, TS, ab=(-.55, -.2, .4), zurueck=.55))
        cam(lerp((.15, -4.5, 1.55), (.20, -3.9, 1.75), weich(t / 2.5)) + hand(t), lerp((.05, 0, 1.85), (.12, 0, 1.85), t / 2.5), 27, K(t, (0, -4), (2.5, 1)))
    return f


def c14():
    stadt(dunst=DU)
    h, m = Held(False), Menge(eis=False)
    bart(h.p, 3)
    e = eis_hand(h.p)
    lampen((0, 0, 1.9), 330, 150)

    def f(t):
        G = START["c14"] + t
        m.stell(t, 3.2 + t, eis=False, weg=(-3.6 - .5 * t, 5.2, 0), bram=dict(g=ANGST, pose=dict(ort=(2.6, 3.2, 0), kopf=(-20, 0, 0))), lola=dict(pose=dict(ort=(-3, 5, 0))))
        a = eis_stell(e, K(t, (0, (.30, -.56, .66)), (.75, (.30, -.56, .66)), (1.0, (.10, -.50, .84))))
        steht(h, t, G, kopf=(0, 0, K(t, (0, 26), (.15, 26), (.4, 10))), gesicht=dict(blick=(K(t, (0, 14), (.3, 6)), -4), braue=(-4, K(t, (.05, 4), (.3, 18))), brauez=(-.02, K(t, (.05, 0), (.3, .04)))), wind=(.35, (.6, .5), 6), **a)
        cam(lerp((.55, -3.05, 1.80), (.40, -2.8, 1.85), t) + hand(t), V((.0, 0, 1.82)), 34, 3, (0, -.4, 1.9), 1.6)
    return f


def c15():
    stadt(dunst=DU)
    h, m = Held(False), Menge(eis=False)
    bart(h.p, 3)
    e = eis_hand(h.p)
    lampen((.2, 0, 1.7), 340, 160)

    def f(t):
        G = START["c15"] + t
        o, z = lippen("lola", G)
        zu = weich((t - .95) / .35)
        g = dict(lid=(40, 26), unterlid=(-60, -60), braue=(4, 20), brauez=(-.01, .05), blick=(-20, 6 - 22 * zu), mund=(.11 + .07 * z, 0, .03 + .18 * o), zaehne=1 if o > .3 else 0)
        zp = .012 * math.sin(t * 24) * zu
        m.stell(t, 4.2 + t, eis=False, weg=(-3.6 - .5 * t, 5.2, 0), bram=dict(g=dict(lid=(60, 60), unterlid=(-70, -70), braue=(10, 10), brauez=(.05, .05), blick=(-16, 0), mund=(.08, -.01, .06)), pose=dict(ort=(1.85, 1.55, 0), dreh=-26, l=(-.70, -.20, .10), r=(.70, -.2, .10), handr="locker")),
                lola=dict(g=g, pose=dict(ort=(.66, -.25, .0), dreh=-62, neig=(4 + 6 * zu, 0, 0), kopf=(-4 - 3 * o, 0, 0), r=K(t, (.7, (.42, -.12, .12)), (1.1, (.10, -.66, .88))), l=K(t, (.7, (-.42, -.2, .12)), (1.2, (-.40, -.34, .30))), handr="halten" if t > .9 else "locker", handl="faust", fl=(-.18, 0, 0), fr=(.18, 0, 0), fussdreh=(0, 0))))
        a = eis_stell(e, (-.16, -.56, .62))
        a = dict(r=(.48, -.08, .04), handr="locker")
        e.location = (-.46, -.40, .42)
        h.stell(t, ort=(-.35, -.25, 0), dreh=14, links=(-.56, -.30, .42), handl="halten", kopf=(K(t, (.9, 0), (1.3, 4)), 0, K(t, (.0, 18), (1.0, 26))), gesicht=dict(lid=(0 - 60 * zwinker(t, [1.5]),) * 2, blick=(14, K(t, (.9, -4), (1.2, -16)))), wind=(.3, (.6, .5), 6), **a)
        cam(lerp((.55, -3.9, 1.65), (.30, -3.2, 1.70), weich(t / 2.1)) + hand(t), lerp((.10, -.2, 1.78), (.08, -.2, 1.72), t / 2.2), 31, K(t, (0, 3), (2.2, -2)))
    return f


def c16():
    hi, so, H = stadt(dunst=DU)
    fr = Frost(hi, so, DU)
    h, m = Held(False), Menge(lola=False, eis=False)
    bart(h.p, 3)
    e = eis_hand(h.p)
    lampen((0, 0, 1.8), 330, 150)
    mo = Mond(9.5, False, True, licht=.7)
    l = leiter(60, 3.0, 1.6)
    for k in l.children:
        k.scale = (1, 1, 1)
    l.location, l.rotation_euler = (3.0, 84, -4), (R(4), R(-6), 0)
    st = X.Kruemel(14, 6, (.25, .6), ("#e8e0f0", "#b8aec8"))
    TR, TS = 2.70, 4.05

    def f(t):
        G = START["c16"] + t
        x = raus((t - TS) / .15)
        fr.stell(x, t)
        sack = .35 * feder((t - TR) * 1.0, 9, 4) + .25 * weich((t - 3.3) / .7)
        m.stell(t, 5.2 + t, eis=False, weg=(-3.6 - .5 * t, 5.2, 0), bram=dict(g=ANGST if t > 2.9 else LACH, pose=dict(ort=(3.1, 4.2, 0), kopf=(-22, 0, 0))))
        hoher_mond(mo, t, sack=sack, gesicht=dict(T.MOND_RUHE) if t < TR else SCHREI)
        st.stell(t, (-5, 84, 52 - 6 * sack), 5, 7, (4, 1, 3), ab=TR)
        a = eis_stell(e, K(t, (1.6, (.28, -.56, .66)), (2.0, (.03, -.48, .84)), (2.6, (.03, -.48, .84)), (2.9, (.28, -.56, .60))))
        hoch = weich((t - 1.5) / .8) * (1 - weich((t - 2.95) / .35))
        steht(h, t, G, kopf=(K(t, (2.75, 0), (2.95, -8), (3.1, -10), (3.45, 9), (3.8, 2)), 0, K(t, (0, 12), (.4, 0))), gesicht=dict(lid=(K(t, (2.7, 0), (2.85, 10), (3.1, -25), (3.45, -60), (3.8, 0)),) * 2), wind=(.35, (.6, .5), 6), **a, **schnipp(t, TS))
        cam(lerp((.45, -3.9, 1.75), (.25, -5.0, 1.15), hoch) + hand(t) + zitter(t, 1.5 * glocken(t, (TR,)) + 2 * glocken(t, (TS,))), lerp((0, 0, 1.95), (-.25, 0, 3.25), hoch), lerp((30, 0, 0), (25, 0, 0), hoch).x, K(t, (0, 3), (1.6, 0), (4.3, -1)))
    return f
