"""Fertige Action-Szenen. Eine Einstellung mit "vorlage" wird hier in Figur, Dinge und Kamera uebersetzt.
Felder: ding, ding2, farbe, farbe2, organ, prozent, stoff, typ, shirt. Eigene Felder (hintergrund, kamera, zahl, figur) gehen vor."""

ORGANE = ("gehirn", "herz", "lunge", "magen", "darm", "skelett")


def _d(name, farbe=None, **kw):
    d = dict(name=name, **kw)
    if farbe:
        d["farbe"] = farbe
    return d


def ueberschuettet(v):
    return dict(hintergrund="orange", kamera=dict(blick="ganz", bewegung="wackeln"), figur=dict(aktion="erschrecken"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0, 1.0], groesse=0.30, anzahl=34, muster="regen")])


def aufprall(v):
    return dict(hintergrund="rot", kamera=dict(blick="ganz", bewegung="wackeln"), figur=dict(aktion="umfallen"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0, 0.62], groesse=0.75, effekt="fallen")])


def riese(v):
    return dict(hintergrund="lila", kamera=dict(blick="ganz", bewegung="runter"), figur=dict(aktion="staunen", x=-0.38, groesse=0.42),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0.18, 1.02], groesse=1.45, effekt="wachsen", davor=False)])


def winzig(v):
    return dict(hintergrund="tuerkis", kamera=dict(blick="objekt", bewegung="ran"), figur=dict(aktion="jubeln", x=-0.28, groesse=0.24),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0.10, 0.95], groesse=1.25, effekt="schweben", davor=False)])


def verfolgung(v):
    return dict(hintergrund="gruen", kamera=dict(blick="ganz", bewegung="links"), figur=dict(aktion="rennen", x=0.22),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[-0.42, 0.50], groesse=0.36, anzahl=5, muster="rudel", effekt="huepfen")])


def explosion(v):
    return dict(hintergrund="dunkel", kamera=dict(blick="objekt", bewegung="wackeln"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0, 0.95], groesse=0.26, anzahl=30, muster="explosion", effekt="wirbeln")])


def kampf(v):
    return dict(hintergrund="koerper", kamera=dict(blick="objekt", bewegung="wackeln"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[-0.95, 0.95], nach=[-0.20, 0.95], groesse=0.34, anzahl=7, muster="trupp", effekt="huepfen"),
                       _d(v["ding2"], v.get("farbe2"), ort=[0.95, 0.95], nach=[0.20, 0.95], groesse=0.34, anzahl=7, muster="trupp", effekt="huepfen")])


def vergleich(v):
    return dict(hintergrund="blau", kamera=dict(blick="objekt", bewegung="ran"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[-0.30, 0.55], groesse=0.34, effekt="schweben"),
                       _d(v["ding2"], v.get("farbe2"), ort=[0.22, 1.05], groesse=0.80, effekt="wachsen", start=0.3)])


def verwandlung(v):
    return dict(hintergrund="lila", kamera=dict(blick="ganz", bewegung="kreis"), figur=dict(aktion="staunen", verwandeln="glas", innen=[v.get("organ", "skelett")]))


def reise(v):
    return dict(hintergrund="blau", kamera=dict(blick="ganz", bewegung="rein"), figur=dict(aktion="stehen", aussehen="glas", innen=[v.get("organ", "herz")]))


def fuellen(v):
    return dict(hintergrund="orange", kamera=dict(blick="ganz", bewegung="ran"),
                figur=dict(aktion="staunen", aussehen="glas", fuellen=dict(bis=v.get("prozent", 60), stoff=v.get("stoff", "wasser"))))


def umkreist(v):
    return dict(hintergrund="weltraum", kamera=dict(blick="ganz", bewegung="ran"), figur=dict(aktion="schwanken"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0, 1.15], groesse=0.26, anzahl=8, muster="karussell", effekt="wirbeln")])


def turm(v):
    return dict(hintergrund="gelb", kamera=dict(blick="ganz", bewegung="hoch"), figur=dict(aktion="staunen", x=-0.30),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0.36, 0.0], groesse=0.30, anzahl=7, muster="turm", effekt="fallen")])


def verschmelzen(v):
    return dict(hintergrund="koerper", kamera=dict(blick="objekt", bewegung="ran"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[-0.45, 0.95], nach=[0, 0.95], groesse=0.55, effekt="drehen", bis=0.62),
                       _d(v["ding"], v.get("farbe"), ort=[0.45, 0.95], nach=[0, 0.95], groesse=0.55, effekt="drehen", bis=0.62),
                       _d(v.get("ding2", v["ding"]), v.get("farbe2", v.get("farbe")), ort=[0, 0.95], groesse=1.05, effekt="puls", start=0.60),
                       _d("stern", "gelb", ort=[0, 0.95], groesse=0.10, anzahl=16, muster="explosion", effekt="wirbeln", start=0.60)])


def maschine(v):
    return dict(hintergrund="tuerkis", kamera=dict(blick="objekt", bewegung="rechts"),
                dinge=[_d(v["ding"], v.get("farbe"), ort=[0, 0.55], groesse=0.34, anzahl=6, muster="fliessband", effekt="huepfen"),
                       _d(v.get("ding2", "zelle"), v.get("farbe2"), ort=[0, 1.30], groesse=0.62, effekt="puls")])


def tanz(v):
    return dict(hintergrund="rot", kamera=dict(blick="ganz", bewegung="ran"), figur=dict(aktion="tanzen", aussehen="glas", innen=[v.get("organ", "skelett")]),
                dinge=[_d("stern", "gelb", ort=[0, 1.0], groesse=0.10, anzahl=14, muster="regen")])


ALLE = {f.__name__: f for f in (ueberschuettet, aufprall, riese, winzig, verfolgung, explosion, kampf, vergleich, verwandlung, reise, fuellen, umkreist, turm, verschmelzen, maschine, tanz)}
BRAUCHT = {n: ("ding",) for n in ("ueberschuettet", "aufprall", "riese", "winzig", "verfolgung", "explosion", "umkreist", "turm", "verschmelzen", "maschine")}
BRAUCHT.update(kampf=("ding", "ding2"), vergleich=("ding", "ding2"))
FELDER = {"vorlage", "ding", "ding2", "farbe", "farbe2", "organ", "prozent", "stoff", "typ", "shirt"}


def ausbauen(s):
    """Uebersetzt eine Einstellung. Gibt (fertige Einstellung, Fehlerliste) zurueck."""
    if "vorlage" not in s:
        return s, []
    n = s["vorlage"]
    if n not in ALLE:
        return s, [f"vorlage '{n}' gibt es nicht. Erlaubt: {', '.join(ALLE)}"]
    miss = [k for k in BRAUCHT.get(n, ()) if k not in s]
    if miss:
        return s, [f"vorlage '{n}' braucht {', '.join(miss)}"]
    if s.get("organ", "herz") not in ORGANE:
        return s, [f"organ '{s['organ']}' gibt es nicht. Erlaubt: {', '.join(ORGANE)}"]
    out = ALLE[n](s)
    for k, w in s.items():
        if k in FELDER:
            continue
        if isinstance(w, dict) and isinstance(out.get(k), dict):
            out[k] = {**out[k], **w}
        elif k == "dinge" and "dinge" in out:
            out[k] = out[k] + w
        else:
            out[k] = w
    if "figur" in out:
        for k in ("typ", "shirt"):
            if k in s:
                out["figur"].setdefault(k, s[k])
    return out, []
