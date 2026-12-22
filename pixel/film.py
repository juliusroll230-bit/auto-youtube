"""Film-Motor: macht aus einem Themen-Skript (pixelkoerper/NNNN-name.json) ein Pixel-Short in Deutsch und Englisch.

Ablauf in Geschichts-Schritten (ein Schritt = eine Achtelnote bei 143 BPM):
  0 bis 10.2   Szene mit Person (Ereignis bei 8)
  10.2 bis 16  Nahaufnahme (Kontakt bei 12, Sprung in die Haut bei 15.6)
  ab 16        Phasen im Haut-Querschnitt, je `schritte` lang, `langsam` = halbes Tempo (Ereignisse auf Vierteln)
  danach       8 Schritte geheilt (Schluss-Text)
Keine Stimme: beide Sprachen haben dasselbe Bild und denselben Ton, nur die Texte sind anders.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

if __package__ in (None, ''):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pixel import basis as B  # noqa: E402
from pixel import haut, koerper, leute, schnitt, tier  # noqa: E402
from pixel.basis import W, H, S, FPS, BEAT, U, SR  # noqa: E402

INTRO = 16          # Schritte bis zum Sprung in die Haut
ENDE = 8            # Schritte geheilt
ARTEN = tuple(leute.SZENEN)
BUEHNEN = ('haut', 'tier', 'schnitt', 'koerper')
BAUKASTEN = ('schnitt', 'koerper')      # Innenleben kommt ganz aus dem Skript
# Bild-Stile (Julius 18.12.2026: „dass man es besser erkennen kann, mehrere Stile als Lern-Ding“). Gleicher Inhalt, andere Optik:
#   klassisch  wie bisher
#   klar       dunkle Kontur um alle Formen, kräftigere Farben, Text auf dunklem Balken, größere Beschriftung
#   hell       helle, weiche Farben, feine blaue Kontur, Text auf Balken
#   neon       dunkles Bild, leuchtende Konturen in Cyan und Magenta, Text auf Balken
STILE = ('klassisch', 'klar', 'hell', 'neon')


def _buehne_mod(buehne):
    if buehne == 'tier':
        return tier, tier
    if buehne == 'schnitt':
        return schnitt, schnitt
    if buehne == 'koerper':
        return koerper, koerper
    return leute, haut
ZEITEN = {
    'zeitlupe': ('ZEITLUPE', 'SLOW MOTION', 1), 'sekunden': ('SEKUNDEN', 'SECONDS', 2),
    'minuten': ('MINUTEN', 'MINUTES', 2), 'stunden': ('STUNDEN', 'HOURS', 2), 'tage': ('TAGE', 'DAYS', 2),
    'wochen': ('WOCHEN', 'WEEKS', 2), 'monate': ('MONATE SPÄTER', 'MONTHS LATER', 2),
    'jahre': ('JAHRE', 'YEARS', 2),
}
GELB = (255, 226, 90)
WEISS = (245, 245, 240)
# Ideen aus Julius' Paket awesome-opus5-5-videos (MIT, nur Prompt-Texte gelesen, eigener Code):
# Figuren laufen in Sprite-Schritten (Pose 12-mal pro Sekunde, Bild weiter 30) wie echte 16-Bit-Animation,
# jeder Treffer zeigt eine sichtbare Folge (Funken mit Farbstufen weiß > gelb > orange > dunkel, auf das Raster gesetzt).
SPRITE_FPS = 12
FUNKEN_DAUER = 0.45
FUNKEN_FARBEN = ((255, 255, 250), (255, 232, 120), (255, 170, 60), (200, 70, 40), (90, 30, 30))
_FUNKEN = np.random.default_rng(1435).uniform(0, 1, (22, 3))   # einmal gezogen: Winkel, Tempo, Größe (gleiches Bild bei jedem Rendern)


# ---------------- Skript prüfen ----------------
def _zeilen_ok(lines, n, maxlen, wo, fehler):
    if not isinstance(lines, list) or len(lines) != n:
        fehler.append(f'{wo}: genau {n} Zeilen nötig')
        return
    for z in lines:
        if not isinstance(z, str) or not z.strip():
            fehler.append(f'{wo}: leere Zeile')
        elif len(z) > maxlen:
            fehler.append(f'{wo}: "{z}" ist länger als {maxlen} Zeichen')
        else:
            bad = sorted({c for c in z.upper() if c not in B.FONT_OK})
            if bad:
                fehler.append(f'{wo}: Zeichen {"".join(bad)!r} gibt es in der Pixel-Schrift nicht')


def pruefen(sk):
    """Liste mit Fehlern (leer = gut)."""
    f = []
    for k in ('id', 'titel', 'haken', 'intro', 'phasen', 'ende', 'frage', 'beschreibung', 'tags', 'quellen'):
        if k not in sk:
            f.append(f'Feld "{k}" fehlt')
    if f:
        return f
    buehne = sk.get('bühne', 'haut')
    if buehne not in BUEHNEN:
        f.append(f'bühne muss eins von {BUEHNEN} sein')
        return f
    if sk.get('stil', 'klassisch') not in STILE:
        f.append(f'stil muss eins von {STILE} sein')
    szenen_mod, schnitt_mod = _buehne_mod(buehne)
    arten = tuple(szenen_mod.SZENEN)
    if sk['intro'] not in arten:
        f.append(f'intro muss eins von {arten} sein')
    for lang in ('de', 'en'):
        for k in ('titel', 'frage', 'beschreibung'):
            if not str(sk[k].get(lang, '')).strip():
                f.append(f'{k}.{lang} fehlt')
        if len(sk['titel'].get(lang, '')) > 60:
            f.append(f'titel.{lang} länger als 60 Zeichen')
        if '—' in sk['titel'].get(lang, '') + sk['beschreibung'].get(lang, ''):
            f.append(f'kein Gedankenstrich in titel/beschreibung.{lang}')
        _zeilen_ok(sk['haken'].get(lang), 2, 18, f'haken.{lang}', f)
        _zeilen_ok(sk['ende'].get('text', {}).get(lang), 2, 28, f'ende.text.{lang}', f)
        if not isinstance(sk['tags'].get(lang), list) or not sk['tags'][lang]:
            f.append(f'tags.{lang} fehlt')
    if len(sk['quellen']) < 2:
        f.append('mindestens 2 Quellen')
    if not 3 <= len(sk['phasen']) <= 12:
        f.append('3 bis 12 Phasen')
    da = set()
    ereignisse = schnitt_mod.EREIGNISSE
    for i, p in enumerate(sk['phasen']):
        e = p.get('ereignis')
        if e not in ereignisse:
            f.append(f'Phase {i + 1}: Ereignis "{e}" gibt es nicht ({", ".join(ereignisse)})')
            continue
        if buehne == 'tier' and ereignisse[e].get('tier') != sk['intro']:
            f.append(f'Phase {i + 1}: Ereignis "{e}" passt nicht zu Tier "{sk["intro"]}"')
        for need in ereignisse[e]['braucht']:
            if need not in da:
                f.append(f'Phase {i + 1}: "{e}" braucht vorher "{need}"')
        da.add(e)
        if not 2 <= int(p.get('schritte', 4)) <= 10:
            f.append(f'Phase {i + 1}: schritte 2 bis 10')
        if p.get('zeit') and p['zeit'] not in ZEITEN:
            f.append(f'Phase {i + 1}: zeit eins von {", ".join(ZEITEN)}')
        for lang in ('de', 'en'):
            _zeilen_ok(p.get('text', {}).get(lang), 2, 28, f'Phase {i + 1} text.{lang}', f)
            lab = p.get('label', {}).get(lang, '')
            if lab:
                _zeilen_ok([lab], 1, 20, f'Phase {i + 1} label.{lang}', f)
    if sk['ende'].get('zeit') and sk['ende']['zeit'] not in ZEITEN:
        f.append('ende.zeit unbekannt')
    if hasattr(schnitt_mod, 'pruefen_extra'):
        f += schnitt_mod.pruefen_extra(sk)
    if not f:
        sek = Film(sk).dur
        if not 14 <= sek <= 24:
            f.append(f'Länge {sek:.1f} s, erlaubt 14 bis 24 s (Schritte der Phasen anpassen)')
    return f


# ---------------- Bild-Stile ----------------
def _kanten(a, schwelle):
    """Maske: wo sich Farbe zu einem Nachbarpixel stark ändert (rechts und unten)."""
    m = np.zeros(a.shape[:2], bool)
    m[:, :-1] |= np.abs(a[:, 1:] - a[:, :-1]).sum(2) > schwelle
    m[:-1, :] |= np.abs(a[1:, :] - a[:-1, :]).sum(2) > schwelle
    return m


def _sat(a, k):
    g = a.mean(2, keepdims=True)
    return g + (a - g) * k


def stil_bild(im, stil):
    """Bild im gewählten Stil (gleicher Inhalt, andere Optik, bei jedem Rendern gleich)."""
    a = np.asarray(im, np.float32)
    if stil == 'klar':
        out = np.clip((_sat(a, 1.3) - 128) * 1.12 + 128, 0, 255)
        out[_kanten(a, 70)] = (10, 12, 18)
    elif stil == 'hell':
        out = np.clip(_sat(a, 0.8) * 0.7 + 255 * 0.3, 0, 255)
        out[_kanten(a, 90)] = (52, 78, 128)
    else:   # neon
        out = np.clip(_sat(a, 1.7) * 0.42, 0, 255)
        m = _kanten(a, 70)
        yy, xx = np.mgrid[0:H, 0:W]
        farbe = np.where(((xx // 24 + yy // 24) % 2)[..., None] == 0, np.array([70, 250, 240], np.float32), np.array([255, 80, 220], np.float32))
        glow = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)), np.float32)[..., None] / 255
        out = np.clip(out + farbe * glow * 0.85, 0, 255)
        out[m] = farbe[m]
    return Image.fromarray(out.astype(np.uint8))


def balken(im, y0, y1, k=0.5):
    """Streifen abdunkeln (Text liegt darauf)."""
    a = np.asarray(im, np.float32).copy()
    a[y0:y1] *= k
    im.paste(Image.fromarray(a.astype(np.uint8)))


# ---------------- Zeitachse ----------------
class Film:
    def __init__(self, sk):
        self.sk = sk
        self.buehne = sk.get('bühne', 'haut')
        self._sz, self._sc = _buehne_mod(self.buehne)
        self.art = sk['intro']
        self.stil = sk.get('stil') or 'klassisch'
        self.teile = schnitt.teile_von(sk) if self.buehne in BAUKASTEN else {}
        # Abschnitte: (Geschichte von, Video von, Faktor Video/Geschichte, Länge Geschichte)
        seg = [(0.0, 0.0, 1, INTRO)]
        s = v = float(INTRO)
        self.phasen = []
        for p in sk['phasen']:
            n = int(p.get('schritte', 4))
            fac = 2 if p.get('langsam') else 1
            seg.append((s, v, fac, n))
            self.phasen.append(dict(p, s0=s, s1=s + n, v0=v, v1=v + n * fac, n=n))
            s += n
            v += n * fac
        self.s_end = s
        seg.append((s, v, 1, ENDE))
        self.seg = seg
        self.nv = v + ENDE
        self.dur = self.nv * U
        self.st = {p['ereignis']: p['s0'] for p in self.phasen}
        self.punch = [p['v0'] + max(1, round((p['v1'] - p['v0']) / 2)) for p in self.phasen]

    def ev(self, p):
        """Ereignis-Daten (zc, label, sfx) einer Phase: fest aus EREIGNISSE oder beim Schnitt-Baukasten aus den Skript-Teilen."""
        if self.buehne in BAUKASTEN:
            return schnitt.ereignis_info(p, self.teile)
        return self._sc.EREIGNISSE[p['ereignis']]

    def s_of(self, v):
        for s0, v0, fac, n in reversed(self.seg):
            if v >= v0:
                return s0 + (v - v0) / fac
        return v

    def v_of(self, s):
        for s0, v0, fac, n in reversed(self.seg):
            if s >= s0:
                return v0 + (s - s0) * fac
        return s

    def T(self, s):
        """Geschichts-Schritt -> Sekunden im Video."""
        return self.v_of(s) * U

    def phase_at(self, s):
        for p in self.phasen:
            if p['s0'] <= s < p['s1']:
                return p
        return None

    # ---------------- Bild ----------------
    def zoom_at(self, v, p):
        k = (v - p['v0']) / (p['v1'] - p['v0'])
        z = 1 + 0.25 * k * k * (3 - 2 * k)
        i = self.phasen.index(p)
        if v >= self.punch[i]:
            z *= 1.45
        return z

    @staticmethod
    def crop(im, cx, cy, z):
        cw, ch = int(W / z), int(H / z)
        x0 = int(min(W - cw, max(0, cx - cw / 2)))
        y0 = int(min(H - ch, max(0, cy - ch / 2)))
        return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.NEAREST), (x0, y0, cw, ch)

    def sprite_s(self, t):
        """Geschichts-Schritt für Figuren: Pose nur 12-mal pro Sekunde neu (Sprite-Gefühl), Zooms und Texte bleiben flüssig."""
        return self.s_of(math.floor(t * SPRITE_FPS + 1e-6) / SPRITE_FPS / U)

    def funken_orte(self, v, s, cx=None, cy=None, view=None, zc=None):
        """Treffer mit Funken: Kontakt (Bildmitte der Nahaufnahme) und jeder harte Zoom in der Haut. Gibt [(x, y, alter)]."""
        out = []
        kv = self.v_of(12)
        if cx is not None and 0 <= (v - kv) * U < FUNKEN_DAUER:
            out.append((cx, cy, (v - kv) * U))
        if zc is not None:
            for pv in self.punch:
                if 0 <= (v - pv) * U < FUNKEN_DAUER:
                    x, y = zc
                    if view:
                        x0, y0, cw, ch = view
                        x, y = (x - x0) * W / cw, (y - y0) * H / ch
                    out.append((x, y, (v - pv) * U))
        return out

    @staticmethod
    def funken(im, x, y, age):
        """Funken-Stoß: jedes Teilchen fliegt aus der Mitte, fällt leicht und wechselt seine Farbstufe mit dem Alter."""
        d = ImageDraw.Draw(im)
        k = age / FUNKEN_DAUER
        stufe = FUNKEN_FARBEN[min(len(FUNKEN_FARBEN) - 1, int(k * len(FUNKEN_FARBEN)))]
        for a, v, g in _FUNKEN:
            ang = a * 2 * math.pi
            r = (40 + 110 * v) * (1 - (1 - k) ** 2)       # schnell raus, dann langsamer
            px = int(round(x + math.cos(ang) * r))
            py = int(round(y + math.sin(ang) * r * 0.8 + 60 * k * k))
            n = 4 if g > 0.6 and k < 0.5 else 2
            d.rectangle([px - n // 2, py - n // 2, px + n // 2 - 1, py + n // 2 - 1], fill=stufe)

    def _aussen(self, tafel, name, s, lang):
        """Vorspann, Nahaufnahme oder Schluss: je Bühne aus einer Tafel (nach intro) oder, beim Körper-Baukasten, aus dem ganzen Skript."""
        if self.buehne == 'koerper':
            return getattr(koerper, name)(self.sk, s, lang)
        return getattr(self._sz, tafel)[self.art](s, lang)

    def frame(self, t, lang):
        v = t / U
        s = self.s_of(v)
        view = None
        hits = []
        if s < 10.2:
            im = self._aussen('SZENEN', 'szene', self.sprite_s(t), lang)
            if self.buehne == 'koerper':            # stehende Figuren: Kamera fährt langsam auf sie zu, das Bild steht nie
                im, _ = self.crop(im, 160, 400, 1 + 0.2 * s / 10.2)
        elif s < INTRO:
            im, (cx, cy) = self._aussen('NAH', 'nah', s, lang)
            hits = self.funken_orte(v, s, cx, cy)
            z = 1 + 0.06 * min(1.0, max(0.0, (s - 12) / 3.6))   # nach dem Kontakt langsam näher, steht nie
            if s >= 15.6:   # in die Haut hineinfahren
                z += (s - 15.6) / 0.4 * 5
            if z > 1.001:
                im, _ = self.crop(im, cx, cy, z)
        elif s < self.s_end:
            p = self.phase_at(s)
            if self.buehne in BAUKASTEN:
                im = self._sc.section(s, t, self, lang)
            elif self.buehne == 'tier':
                im = self._sc.section(s, t, self.st, lang, art=self.art)
            else:
                im = self._sc.section(s, t, self.st, lang)
            z = self.zoom_at(v, p)
            zc = self.ev(p)['zc']
            if z > 1.01:
                im, view = self.crop(im, zc[0], zc[1], z)
            hits = self.funken_orte(v, s, view=view, zc=zc)
        else:
            o = max(0.0, self.sprite_s(t) - self.s_end)
            im, (hx, hy) = self._aussen('HEIL', 'heil', o, lang)
            k = min(1.0, (s - self.s_end) / ENDE)    # Schluss steht nie still: langsamer Zug ins Bild (Paket-Regel „kein Halt über 0,5 s“)
            im, _ = self.crop(im, (W / 2 + hx) / 2, (H / 2 + hy) / 2, 1 + 0.12 * k * k * (3 - 2 * k))
        if self.stil != 'klassisch':
            im = stil_bild(im, self.stil)
        for x, y, age in hits:
            self.funken(im, x, y, age)
        self.overlay(im, s, v, lang, view)
        return self.fx(im, s, v, t)

    def overlay(self, im, s, v, lang, view):
        L = 0 if lang == 'de' else 1
        sk = self.sk
        if self.stil != 'klassisch':     # Text auf dunklem Balken: besser lesbar auf jedem Bild
            if s < 8:
                balken(im, 30, 88)
            elif self.phase_at(s):
                balken(im, 24, 62)
            elif s >= self.s_end:
                balken(im, 64, 106)
        d = ImageDraw.Draw(im)
        gross = self.stil != 'klassisch'
        if s < 8:   # Einstiegsfrage
            up = 3 if s < 0.25 else 0
            B.text_c(d, sk['haken'][lang][0], 40 - up, 3)
            B.text_c(d, sk['haken'][lang][1], 70 - up, 3, GELB)
        zeit = None
        p = self.phase_at(s)
        if p:
            zeit = p.get('zeit')
            a = p['s0']
            up = 3 if (v - p['v0']) < 0.25 else 0
            l1, l2 = p['text'][lang]
            B.text_c(d, l1, 30 - up, 2, WEISS)
            B.text_c(d, l2, 48 - up, 2, GELB)
            lab = p.get('label', {}).get(lang)
            if lab:
                tx, ty, lx, ly = self.ev(p)['label']
                if view:
                    x0, y0, cw, ch = view
                    tx, ty = (tx - x0) * W / cw, (ty - y0) * H / ch
                    tx, ty = min(W - 4, max(4, tx)), min(H - 4, max(80, ty))
                k = min(1, (s - a) / 0.3)
                sc = 2 if gross else 1
                if gross:     # größere Beschriftung mit dunklem Kasten, bleibt im Bild
                    lx = int(min(W - B.text_w(lab, sc) - 6, max(6, lx)))
                    ly = int(min(H - 24, max(76, ly)))
                    d.rectangle([lx - 4, ly - 3, lx + B.text_w(lab, sc) + 4, ly + 7 * sc + 3], fill=(14, 16, 22), outline=GELB)
                ex, ey = lx + (tx - lx) * k, ly + (7 * sc + 3) + (ty - ly - (7 * sc + 3)) * k
                d.line([lx + 10, ly + 7 * sc + 3, ex, ey], fill=WEISS, width=2 if gross else 1)
                B.text(d, lab, lx, ly, sc, (255, 236, 120) if (s - a) < 0.15 else WEISS)
        elif s >= self.s_end:
            zeit = sk['ende'].get('zeit')
            l1, l2 = sk['ende']['text'][lang]
            B.text_c(d, l1, 70, 2, GELB)
            B.text_c(d, l2, 88, 2, GELB)
        elif 8 <= s < INTRO:
            zeit = 'zeitlupe' if s >= 10.2 else None
        if zeit:
            name, n = ZEITEN[zeit][L], ZEITEN[zeit][2]
            x = 10
            for i in range(n):
                B.tri(d, x, 13, WEISS)
                x += 6
            if p and p.get('zaehler'):   # TAG 3 ... TAG 9
                z0, z1 = p['zaehler']
                k = (s - p['s0']) / p['n']
                name = ('TAG ' if lang == 'de' else 'DAY ') + str(int(z0 + (z1 - z0) * k))
            B.text(d, name, x + 4, 12, 1)

    def fx(self, im, s, v, t):
        dx = dy = 0
        hits = [(self.v_of(12), 7), (INTRO, 5)] + [(pv, 3) for pv in self.punch] + [(p['v0'], 2) for p in self.phasen]
        for hv, amp in hits:
            if 0 <= v - hv < 0.35:
                k = 1 - (v - hv) / 0.35
                dx, dy = int(math.sin(t * 95) * amp * k), int(math.cos(t * 81) * amp * k)
        if s >= INTRO and (v % 1) < 0.07:
            dy += 1
        if dx or dy:
            im = Image.fromarray(np.roll(np.array(im), (dy, dx), (0, 1)))
        flash = (0 <= s - 8 < 0.12 or abs(s - 10.2) < 0.06 or abs(v - INTRO) < 0.035 or abs(s - self.s_end) < 0.04
                 or any(0 <= v - pv < 0.06 for pv in self.punch) or any(0 <= v - p['v0'] < 0.05 for p in self.phasen))
        if flash:
            a = np.array(im).astype(np.int16)
            im = Image.fromarray(np.clip(a + 80, 0, 255).astype(np.uint8))
        return im if self.stil in ('klar', 'neon') else self.rand_dither(im)

    @staticmethod
    def rand_dither(im):
        """Dunkler Rand mit Bayer-Raster (Idee: Dithering-Shader aus Pixel-Repos): lenkt den Blick in die Mitte."""
        a = np.array(im).astype(np.int16)
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        stufe = np.clip((d - 0.78) / 0.5, 0, 1) * 4          # 0 bis 4 Stufen
        bayer = np.array([[0, 2], [3, 1]])[yy % 2, xx % 2]    # 2x2-Raster
        dunkel = (stufe > bayer).astype(np.int16)
        return Image.fromarray(np.clip(a - dunkel[..., None] * 38, 0, 255).astype(np.uint8))

    # ---------------- Ton ----------------
    def music(self):
        m = np.zeros(int((self.dur + 1) * SR))
        for mb in range(int(self.nv // 2)):
            t = mb * BEAT
            sb = self.s_of(mb * 2)
            ch = B.CH[B.PROG[(mb // 2) % len(B.PROG)]]
            intro = sb < 8
            p = self.phase_at(sb)
            schnell = bool(p and p.get('zeit') in ('tage', 'wochen', 'monate', 'jahre'))
            outro = sb >= self.s_end
            still = 10 <= sb < 12          # Stille direkt vor dem Kontakt
            root = ch[0] - 12
            for h in ((0,) if still else (0, 1)):
                nn = int(BEAT / 2 * SR)
                B.add(m, t + h * BEAT / 2, B.pulse(B.note(root), nn, 0.25) * B.env(nn, 0.003, 0.11), 0.12)
            if not still:
                B.add(m, t, B.kick(), 0.45 if outro else 0.6)
                if mb % 2 == 1 and not intro:
                    B.add(m, t, B.noise(int(0.17 * SR), 18, mb), 0.22)
                for h in range(4 if schnell else 2):
                    B.add(m, t + h * BEAT / (4 if schnell else 2), B.noise(int(0.035 * SR), 130, h), 0.05)
                for h in range(4):
                    mm = ch[[0, 1, 2, 1][h]] + 12 + (12 if outro else 0)
                    nn = int(BEAT / 4 * SR)
                    B.add(m, t + h * BEAT / 4, B.pulse(B.note(mm), nn, 0.25 if schnell else 0.5) * B.env(nn, 0.002, 0.05), 0.04)
            if INTRO <= sb < self.s_end:
                mm = ch[0] + B.MEL[mb % len(B.MEL)]
                nn = int(BEAT * SR)
                B.add(m, t, B.trin(B.note(mm), nn) * B.env(nn, 0.01, 0.2), 0.09)
            if mb % 2 == 0 and sb >= INTRO:
                nn = int(2 * BEAT * SR)
                B.add(m, t, sum(B.trin(B.note(x), nn) for x in ch) / 3 * B.env(nn, 0.04, 0.8), 0.07)
        # Anstieg in der letzten Phase bis zur Heilung
        last = self.phasen[-1]
        a, e = last['v0'] * U, last['v1'] * U
        nn = int((e - a) * SR)
        tt = np.arange(nn) / SR
        B.add(m, a, np.sin(2 * np.pi * np.cumsum(180 + 1500 * (tt / (e - a)) ** 2) / SR) * (tt / (e - a)) ** 1.6, 0.07)
        return m

    def sfx(self):
        s = np.zeros(int((self.dur + 1) * SR))
        T = self.T
        art = self.art
        if self.buehne in ('tier',) + BAUKASTEN:
            self._sc.intro_sfx(s, T, art)
        elif art == 'sturz':
            for k in range(8):
                B.thud(s, T(k), 0.35)
            B.pop(s, T(8), 500, 0.35)
            B.whoosh(s, T(8.3), 0.5)
            nn = int((T(12) - T(8)) * SR)
            x = np.random.default_rng(3).uniform(-1, 1, nn)
            add_noise = np.convolve(x, np.ones(14) / 14, 'same') * np.linspace(0, 1, nn) ** 3
            B.add(s, T(8), add_noise, 0.35)
            B.boom(s, T(12), 1.0)
            for k in range(8):
                B.grind(s, T(12 + k / 4), 0.25 * (1 - k / 8))
        elif art == 'muecke':
            B.buzz(s, T(0), T(8) - T(0), 0.1, 300)
            B.pop(s, T(8), 600, 0.3)
            B.buzz(s, T(10.2), T(12) - T(10.2), 0.14, 330)
            B.boom(s, T(12), 0.7)
            B.zip_(s, T(12.4), 0.2)
        else:   # sonne
            B.sizzle(s, T(0), T(12) - T(0), 0.12)
            B.chime(s, T(8), 0.12, 88)
            B.boom(s, T(12), 0.7)
            B.sizzle(s, T(12), T(15.6) - T(12), 0.2)
        B.whoosh(s, T(10.2), 0.4)
        for k in (14.5, 15, 15.5):
            B.pop(s, T(k), 1400, 0.12)
        B.whoosh(s, T(15.6), 0.45)
        for p in self.phasen:
            self.ev(p)['sfx'](s, T, p['s0'], p['n'])
            B.pop(s, p['v0'] * U, 1800, 0.07)    # Tick bei neuem Text
        for pv in self.punch:
            B.whoosh(s, pv * U, 0.3)
            B.boom(s, pv * U, 0.18)
        B.whoosh(s, T(self.s_end), 0.5)
        B.pop(s, T(self.s_end + 4), 1600, 0.3)
        return s

    # ---------------- Rendern ----------------
    def render(self, outs, frames=None):
        """outs: {'de': pfad, 'en': pfad}. Bild je Sprache, Ton gleich."""
        base = next(iter(outs.values()))
        wav = base + '.wav'
        B.write_wav(wav, self.music() * 0.75 + self.sfx())
        procs = {}
        for lang, out in outs.items():
            procs[lang] = subprocess.Popen(
                ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                 '-i', '-', '-i', wav, '-vf', f'scale={W * S}:{H * S}:flags=neighbor', '-c:v', 'libx264', '-crf', '15',
                 '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-14:TP=-1.5', '-shortest', out],
                stdin=subprocess.PIPE)
        n = int(self.dur * FPS) if frames is None else frames
        for i in range(n):
            for lang, p in procs.items():
                p.stdin.write(self.frame(i / FPS, lang).tobytes())
        ok = True
        for p in procs.values():
            p.stdin.close()
            ok = p.wait() == 0 and ok
        try:
            os.remove(wav)
        except OSError:
            pass
        return ok


# ---------------- Prüfblatt (Idee „Kritiker-Runde“ aus dem Opus-5.5-Paket: erst messen, dann ansehen) ----------------
STILL_MAX = 0.6     # so lange darf das Bild höchstens stehen (Sekunden)


def pruefblatt(film, out, lang='de', step=0.5):
    """Kontaktbogen (ein Bild je `step` Sekunden) plus Messung: längstes stehendes Stück, gleiches Bild bei zweitem Rendern.
    Gibt ein Dict mit 'still' (Sekunden), 'still_bei', 'gleich' (bool), 'bilder' zurück."""
    n = int(film.dur * FPS)
    prev, run, best, best_at = None, 0, 0, 0.0
    shots = []
    for i in range(n):
        t = i / FPS
        a = np.asarray(film.frame(t, lang), np.int16)
        if prev is not None and np.abs(a - prev).mean() < 0.4:
            run += 1
            if run > best:
                best, best_at = run, t - run / FPS
        else:
            run = 0
        prev = a
        if i % max(1, int(round(step * FPS))) == 0:
            shots.append((t, Image.fromarray(a.astype(np.uint8))))
    probe = [film.dur * k for k in (0.13, 0.5, 0.87)]
    gleich = all(np.array_equal(np.asarray(film.frame(t, lang)), np.asarray(film.frame(t, lang))) for t in probe)
    cols, tw = 8, W // 3
    th = H // 3
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * (th + 12)), (11, 11, 12))
    d = ImageDraw.Draw(sheet)
    for k, (t, im) in enumerate(shots):
        x, y = (k % cols) * tw, (k // cols) * (th + 12)
        sheet.paste(im.resize((tw, th), Image.NEAREST), (x, y))
        B.text(d, f'{t:.1f}', x + 2, y + th + 2, 1)
    sheet.save(out)
    return {'still': best / FPS, 'still_bei': round(best_at, 2), 'gleich': gleich, 'bilder': len(shots)}


def laden(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def main(argv):
    if len(argv) < 2 or argv[0] not in ('check', 'render', 'blatt'):
        print('python -m pixel.film check skript.json | render skript.json ordner | blatt skript.json bild.png')
        return 2
    sk = laden(argv[1])
    f = pruefen(sk)
    if f:
        print('\n'.join('FEHLER: ' + x for x in f))
        return 1
    film = Film(sk)
    print(f'ok: {sk["id"]}, {film.dur:.1f} s, {len(film.phasen)} Phasen')
    if argv[0] == 'blatt':
        out = argv[2] if len(argv) > 2 else f'{sk["id"]}-blatt.png'
        r = pruefblatt(film, out)
        print(f'Prüfblatt {out}: {r["bilder"]} Bilder, längstes Standbild {r["still"]:.2f} s (bei {r["still_bei"]} s), '
              f'gleiches Bild bei zweitem Rendern: {"ja" if r["gleich"] else "NEIN"}')
        return 0 if r['gleich'] and r['still'] <= STILL_MAX else 1
    if argv[0] == 'render':
        out = argv[2] if len(argv) > 2 else '.'
        os.makedirs(out, exist_ok=True)
        ok = film.render({l: os.path.join(out, f'{sk["id"]}-{l}.mp4') for l in ('de', 'en')})
        return 0 if ok else 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
