'use strict';
// Schauspiel der Rundkopf-Figuren (seit 23.12.2026, Julius: „dass wir beim Hauptkanal den Animationstyp besser machen“, gleicher Look, nicht so nach KI).
// Reine Rechnung ohne THREE (darum in node prüfbar): jede Aktion sagt, wo Hände, Füße, Hüfte, Oberkörper, Kopf und Blick sind,
// Ellbogen und Knie kommen von selbst dazu (Zwei-Knochen-Rechnung). Alles hängt nur an der Zeit, gleiches Bild bei jedem Rendern.
// Maße der Figur (block3d.js blocky): Boden 0, Hüfte 2, Schulter 3,9, Kopf 4,78 (Radius 0,82), Gesicht nach +z, rechte Hand auf der Seite +x.
const SPIEL = (() => {
  const PI = Math.PI, sin = Math.sin, cos = Math.cos, abs = Math.abs, max = Math.max, min = Math.min;
  const c01 = x => max(0, min(1, x)), sm = x => { x = c01(x); return x * x * (3 - 2 * x); };
  const mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
  const ARM = [.95, .8], BEIN = [1, 1], SCHULTER = [.6, 3.8, 0], HUEFTE = [.3, 2, 0];

  const ruhe = () => ({
    hL: [-.98, 2.32, .14], hR: [.98, 2.32, .14], eL: [-.75, -.35, -.6], eR: [.75, -.35, -.6],
    hip: [0, -.05, 0], body: [0, 0, 0], head: [0, 0, 0],
    fL: [-.36, 0, 0], fR: [.36, 0, 0], kL: [-.2, 0, 1], kR: [.2, 0, 1], tL: 0, tR: 0,
    y: 0, roll: 0, sq: 1, blick: [0, 0], miene: null,
  });
  const P = o => Object.assign(ruhe(), o);
  const spiegel = p => ({ ...p, hL: [-p.hR[0], p.hR[1], p.hR[2]], hR: [-p.hL[0], p.hL[1], p.hL[2]], eL: [-p.eR[0], p.eR[1], p.eR[2]], eR: [-p.eL[0], p.eL[1], p.eL[2]],
    hip: [-p.hip[0], p.hip[1], p.hip[2]], body: [p.body[0], -p.body[1], -p.body[2]], head: [p.head[0], -p.head[1], -p.head[2]],
    fL: [-p.fR[0], p.fR[1], p.fR[2]], fR: [-p.fL[0], p.fL[1], p.fL[2]], tL: p.tR, tR: p.tL, blick: [-p.blick[0], p.blick[1]] });

  // Ausholen, zügig in die Pose, leicht darüber hinaus, ausschwingen (Zeiten wie popK in block3d.js, etwas weicher)
  function schwung(t) {
    if (t <= 0) return 0;
    if (t < .09) return -.1 * sin(t / .09 * PI / 2);
    if (t < .34) return -.1 + 1.24 * sm(1 - Math.pow(1 - (t - .09) / .25, 1.35));   // weich anlaufen: keine Hand springt von einem Bild zum nächsten
    return 1 + .14 * Math.exp(-(t - .34) * 7) * cos((t - .34) * 13);
  }
  // Ein Schritt beim Gehen/Rennen: Fuß am Boden zieht nach hinten, dann hebt er ab und schwingt nach vorn
  const fuss = (c, x, weit, hoch) => [x, max(0, -sin(c)) * hoch, cos(c) * weit];
  // Klopfen, Winken, Kauen: kurzer Schlag mit Pause, wirkt weniger wie eine Maschine als ein reiner Sinus
  const schlag = (t, p, an = .5) => { const q = (t % p) / p; return q < an ? sin(q / an * PI) : 0; };

  const HUEFT_L = { hL: [-.7, 2.5, .2], eL: [-1, .1, -.45] }, HUEFT_R = { hR: [.7, 2.5, .2], eR: [1, .1, -.45] };

  const AKT = {
    steht(t, s) {
      const w = sin(t * 1.1 + s), v = abs(Math.floor(s)) % 4, n = sin(t * 1.1 + s - .7);
      const p = P({ hip: [.09 * w, -.06, 0], body: [0, .05 * w, -.03 * w], head: [0, .16 * sin(t * .6 + s), .035 * n] });
      p.hL[0] += .05 * n; p.hR[0] += .05 * n;
      if (v === 1) Object.assign(p, HUEFT_R);
      if (v === 2) { p.hL = [-.3, 2.55, -.52]; p.hR = [.3, 2.55, -.52]; p.eL = [-1, 0, -.2]; p.eR = [1, 0, -.2]; }
      if (v === 3) Object.assign(p, HUEFT_L);
      return p;
    },
    geht(t, s) {
      const c = t * 7 + s, p = P({ fL: fuss(c + PI, -.26, .62, .34), fR: fuss(c, .26, .62, .34), hip: [.06 * cos(c), -.12 + .07 * abs(sin(c)), 0], body: [.05, .16 * cos(c), .03 * cos(c)], head: [0, -.08 * cos(c), 0] });
      p.hR = [.9, 2.5 + .12 * abs(cos(c)), -.55 * cos(c) + .1]; p.hL = [-.9, 2.5 + .12 * abs(cos(c)), .55 * cos(c) + .1];
      p.tR = -.5 * max(0, cos(c)) * max(0, -sin(c)) + .5 * max(0, -cos(c)); p.tL = .5 * max(0, cos(c)) - .5 * max(0, -cos(c)) * max(0, sin(c));
      return p;
    },
    rennt(t, s) {
      const c = t * 11.5 + s, k = cos(c), p = P({ fL: fuss(c + PI, -.22, 1.02, .95), fR: fuss(c, .22, 1.02, .95) });
      p.hip = [0, -.26 + .2 * abs(sin(c + .4)), .1]; p.body = [.26, .24 * k, .04 * k]; p.head = [-.16, -.18 * k, 0]; p.y = .2 * abs(sin(c + .4));
      p.hR = [.72, 3.05 - .42 * k, .15 - .85 * k]; p.hL = [-.72, 3.05 + .42 * k, .15 + .85 * k];
      p.eR = [.5, -.4, -1]; p.eL = [-.5, -.4, -1]; p.tR = .75 * max(0, -k); p.tL = .75 * max(0, k); p.miene = 'eile';
      return p;
    },
    schlurft(t, s) {
      const c = t * 3 + s;
      return P({ fL: fuss(c + PI, -.34, .4, .12), fR: fuss(c, .34, .4, .12), hip: [.12 * cos(c), -.18, 0], body: [.16, 0, .06 * cos(c)], head: [.1, 0, .25],
        hL: [-.6, 3.7 + .1 * sin(t * 2), 1.5], hR: [.6, 3.6 - .1 * sin(t * 2), 1.5] });
    },
    zittert(t, s) {   // Arme eng um den Körper, Knie zusammen, der ganze Körper bebt in Schüben
      const b = .6 + .4 * sin(t * 3.1 + s), z = sin(t * 71) * .035 * b;
      return P({ hL: [.34, 3.3 + z, .62], hR: [-.3, 3.05 - z, .72], eL: [-.8, -.7, .2], eR: [.8, -.7, .2], hip: [z, -.24, 0], body: [.14, 0, z * .8], head: [.1, .1 * sin(t * 2.3), z * 1.6],
        fL: [-.2, 0, .05], fR: [.2, 0, .05], kL: [.35, 0, 1], kR: [-.35, 0, 1], blick: [.5 * sin(t * 2.3), -.1], miene: 'angst' });
    },
    schockiert(t) {   // springt vor Schreck zurück, Arme fliegen auf, dann Hände an die Wangen
      const a = sm((t - .42) / .22), h = t < .4 ? sin(c01(t / .4) * PI) : 0, z = sin(t * 60) * .012 * a;
      const auf = P({ hL: [-1.55, 4.75, .55], hR: [1.55, 4.75, .55], fL: [-.62, 0, .1], fR: [.62, 0, .1] }), wange = P({ hL: [-.72 + z, 4.42, .66], hR: [.72 + z, 4.42, .66], eL: [-1, -.7, .1], eR: [1, -.7, .1] });
      return P({ hL: mix(auf.hL, wange.hL, a), hR: mix(auf.hR, wange.hR, a), eL: mix(auf.eL, wange.eL, a), eR: mix(auf.eR, wange.eR, a), y: .55 * h, hip: [0, -.12 - .16 * (1 - a) * (1 - h), -.1], body: [-.16 + .04 * a, 0, 0], head: [-.06, 0, z * 2],
        fL: [-.5, .3 * h, .1 + .25 * h], fR: [.5, .3 * h, .1 + .25 * h], tL: .4 * h, tR: .4 * h, miene: 'staunen' });
    },
    jubelt(t, s) {   // in die Knie, Absprung mit beiden Armen, Landung federt, jeder zweite Sprung mit einer Faust
      const q = t / .68 + .12, n = Math.floor(q), u = q - n, air = u > .26 && u < .78 ? (u - .26) / .52 : -1, h = air >= 0 ? 4 * air * (1 - air) : 0;
      const tief = u <= .26 ? sin(u / .26 * PI) : u >= .78 ? sin((u - .78) / .22 * PI) * .7 : 0, hoch = sm((u - .2) / .26) * (1 - sm((u - .62) / .34)), ein = n % 2 === 1;
      const p = P({ y: 1.05 * h, hip: [0, -.08 - .5 * tief, 0], body: [.18 * tief - .1 * h, ein ? .18 * h : 0, 0], head: [-.14 * h + .08 * tief, 0, ein ? -.08 : 0], sq: 1 - .05 * tief + .05 * h });
      p.hR = mix([.82, 3.2, .75], [1.12, 5.45, .25], hoch); p.hL = mix([-.82, 3.2, .75], ein ? [-.75, 2.9, .5] : [-1.12, 5.45, .25], hoch);
      p.eR = [1, -.5, .1]; p.eL = [-1, -.5, .1];
      p.fL = [-.42, .42 * h, -.35 * h]; p.fR = [.42, .55 * h, -.55 * h]; p.tL = p.tR = .7 * h; p.miene = 'lachen';
      return p;
    },
    zeigt(t, s) {   // Arm schnellt vor und tippt nach, andere Hand in der Hüfte; erst aufs Ding schauen, dann zum Zuschauer
      const tip = schlag(max(0, t - .5), 1.15, .3), zu = sm((t - 1) / .16) * (1 - sm((t - 2.3) / .16));
      return P({ ...HUEFT_L, hR: [1.12 + .06 * tip, 3.98 + .1 * tip, 1.22 + .1 * tip], eR: [.6, -.9, 0], hip: [-.12, -.08, .05], body: [.07 + .03 * tip, -.14, .04], head: [.02, .3 - .75 * zu, -.05 + .1 * zu],
        fR: [.42, 0, .22], blick: [.8 - .8 * zu, 0], finger: 1 });
    },
    winkt(t, s) {
      const w = sin(t * 12 + s) * (.65 + .35 * sin(t * 2.2));
      return P({ ...HUEFT_L, hR: [1.42 + .34 * w, 4.95 - .1 * abs(w), .32], eR: [1, -.8, -.2], hip: [-.1, -.06, 0], body: [0, 0, .05], head: [0, .05, -.12 + .03 * w], miene: 'freude' });
    },
    denkt(t, s) {   // Hand am Kinn, Finger tippt, anderer Arm stützt den Ellbogen, Augen wandern nach oben
      const tip = schlag(t, .9, .35) * .07, g = sin(t * .9 + s);
      return P({ hR: [.3, 3.98 - tip, .98], eR: [.55, -1, .25], hL: [.28, 3.06, .72], eL: [-.7, -.8, .3], hip: [.14, -.1, 0], body: [-.02, .1, -.05], head: [-.06, .12 + .05 * g, .13], fL: [-.42, 0, .15],
        blick: [.75 * (g > -.2 ? 1 : -1), -.75], miene: 'skeptisch' });
    },
    haende(t, s) {   // hält sich den Kopf und schüttelt ihn
      const w = sin(t * 5.5 + s) * Math.exp(-(t % 2.6) * .9);
      return P({ hL: [-.86, 5.0, .3], hR: [.86, 5.0, .3], eL: [-1, -.2, .5], eR: [1, -.2, .5], hip: [0, -.14, 0], body: [.08, .1 * w, 0], head: [.1, .32 * w, 0], miene: 'angst' });
    },
    redet(t, s) {   // erklärt mit den Händen: eine führt, die andere antwortet, dazwischen kurze Ruhe
      const a = schlag(t + s * .3, 1.3, .55), b = schlag(t + s * .3 + .62, 1.7, .5);
      return P({ hR: [.98 + .28 * a, 3.05 + .62 * a, .85 + .2 * a], hL: [-.95 - .3 * b, 3.0 + .55 * b, .8 + .2 * b], eR: [.8, -.9, -.2], eL: [-.8, -.9, -.2], hip: [.07 * (a - b), -.07, 0], body: [.05 * a, .1 * (b - a), 0], head: [.05 * a, .08 * (a - b), .05 * (b - a)] });
    },
    versteckt(t, s) {   // kauert, Hände über dem Kopf, lugt zur Seite
      const l = sin(t * 1.7 + s), g = l > .2 ? 1 : l < -.2 ? -1 : 0;
      return P({ hip: [0, -1.05, -.25], body: [.42, 0, .02 * sin(t * 9)], head: [-.12, .22 * g, 0], hL: [-.5, 5.35, .25], hR: [.5, 5.35, .25], eL: [-1, .3, .6], eR: [1, .3, .6], fL: [-.42, 0, .1], fR: [.42, 0, .1], blick: [.9 * g, 0], miene: 'angst' });
    },
    schlaegt(t) {   // holt weit aus, schlägt zu, federt nach
      const q = (t % .82) / .82, auf = q < .42 ? sm(q / .42) : q < .54 ? 1 - Math.pow((q - .42) / .12, 2) : 0, hit = q >= .54 ? Math.exp(-(q - .54) * 9) : 0;
      return P({ hR: mix([.42, 3.05 - .12 * hit, 1.42], [1.15, 5.1, -.35], auf), eR: [1, -.2, -.3], hL: mix([-.55, 2.95, 1.0], [-1.0, 3.3, .7], auf), hip: [0, -.2 - .1 * hit, .05], body: [.26 - .36 * auf + .05 * hit, .1 - .45 * auf, 0], head: [.12 - .1 * auf, .1 * auf, 0],
        fL: [-.5, 0, .4], fR: [.5, 0, -.3], blick: [.2, .5], miene: 'wut' });
    },
    tanzt(t, s) {
      const b = t * PI * 2 + s, w = sin(b), h = abs(sin(b)), arm = sin(b * .5), n = Math.floor(t / 2.1), v = n ? mix([1 - n % 2], [n % 2], sm((t / 2.1 - n) * 7))[0] : 0;
      const p = P({ hip: [.3 * w, -.1 - .16 * (1 - h), 0], body: [0, .22 * w, .12 * w], head: [.06 * h, -.14 * w, -.14 * w], miene: 'lachen' });
      p.hR = mix([1.15, 4.1 + 1.15 * arm, .5], [.95 + .3 * w, 3.35, .9], v); p.hL = mix([-1.15, 4.1 - 1.15 * arm, .5], [-.95 + .3 * w, 3.35, .9], v);   // zwei Tanzfiguren, weich gewechselt
      p.eR = [1, -.6, .1]; p.eL = [-1, -.6, .1]; p.fL = [-.46, w > .25 ? .3 * (w - .25) : 0, .05]; p.fR = [.46, w < -.25 ? .3 * (-w - .25) : 0, .05]; p.tL = p.tR = 0;
      return p;
    },
    faellt(t) {   // rudert mit den Armen, kippt immer schneller, liegt und zappelt kurz nach
      const q = c01(t * 2.2 / 1.45), r = q * q * (1.6 - .6 * q), l = q >= 1 ? Math.exp(-(t - .66) * 3.2) : 0, w = sin(t * 19);
      return P({ roll: -1.5 * r + .1 * l * sin((t - .66) * 16), y: .5 * r + .25 * l * abs(sin((t - .66) * 9)), hL: [-1.3, 4.6 + .7 * w * (1 - r), .4], hR: [1.2, 4.7 - .7 * w * (1 - r), .5], fL: [-.5, .35 * r + .2 * l * w, .5 * r], fR: [.5, .1 * r, .3 - .5 * r],
        hip: [0, -.1, 0], body: [0, 0, .12 * r], head: [-.1, 0, .2 * r], miene: q >= 1 && t > .75 ? 'k_o' : 'staunen' });
    },
    // ---------- Alltag: aus dem Satz gelesen (cartoon.py tat) oder als zweite Geste in derselben Szene ----------
    huefte: (t, s) => P({ ...HUEFT_L, ...HUEFT_R, hip: [.08 * sin(t * 1.3 + s), -.06, 0], body: [-.05, 0, 0], head: [.02, .12 * sin(t * .8), 0], fL: [-.48, 0, 0], fR: [.48, 0, 0] }),
    zuckt(t) {   // Schultern hoch, Handflächen nach außen
      const k = sm(t / .14) * (1 - .55 * sm((t - .75) / .3));
      return P({ hL: [-1.32, 3.1 + .45 * k, .75], hR: [1.32, 3.1 + .45 * k, .75], eL: [-.4, -1, -.2], eR: [.4, -1, -.2], hip: [0, -.06, 0], body: [-.03, 0, 0], head: [.03, 0, .2 * k], miene: 'skeptisch' });
    },
    verschraenkt: (t, s) => P({ hL: [.42, 3.28, .66], hR: [-.42, 3.12, .74], eL: [-1, -.6, .35], eR: [1, -.6, .35], hip: [.12, -.08, 0], body: [-.05, .03 * sin(t + s), 0], head: [.04, .1, .06], fR: [.44, .1 * schlag(t, .7, .4), .12], tR: -.35 * schlag(t, .7, .4), miene: 'skeptisch' }),
    klatscht(t) {
      const k = .5 + .5 * cos(t * 15);
      return P({ hL: [-.16 - .42 * k, 3.62, .98], hR: [.16 + .42 * k, 3.62, .98], eL: [-1, -.6, .1], eR: [1, -.6, .1], hip: [0, -.1 - .04 * k, 0], body: [-.03, 0, 0], head: [-.04, 0, .06 * sin(t * 3.7)], miene: 'lachen' });
    },
    kratzt(t) {
      const w = sin(t * 17) * (t % 1.6 < 1 ? 1 : 0);
      return P({ hR: [.72 + .07 * w, 5.42, .1], eR: [1, .2, .1], hL: [-.98, 2.35, .16], hip: [-.1, -.08, 0], body: [0, .05, 0], head: [.06, -.1, -.2], blick: [-.7, -.6], miene: 'skeptisch' });
    },
    sucht(t, s) {   // Hand über den Augen, Oberkörper dreht mit
      const g = sin(t * 1.9 + s), k = Math.sign(g) * sm(abs(g) * 1.8);
      return P({ ...HUEFT_L, hR: [.5, 5.32, .82], eR: [1, .1, .1], hip: [.12 * k, -.1, .1], body: [.16, .5 * k, 0], head: [.02, .4 * k, 0], fR: [.46, 0, .28], blick: [.7 * k, 0] });
    },
    lauscht(t) {
      return P({ hR: [1.0, 4.82, .28], eR: [1, -.4, .1], hL: [-.95, 2.45, .3], hip: [.22, -.12, .1], body: [.12, -.2, -.2], head: [.05, -.35, -.2 + .02 * sin(t * 3)], fR: [.52, 0, .2], blick: [.85, -.1], miene: 'skeptisch' });
    },
    wischt(t) {   // Schweiß von der Stirn
      const q = (t % 1.5) / 1.5, k = sm(q / .45) * (1 - sm((q - .75) / .2));
      return P({ hR: [-.35 + 1.05 * k, 5.25, .86 - .2 * k], eR: [1, .1, .3], hL: [-.9, 2.5, .3], hip: [0, -.18, 0], body: [.14, 0, .03], head: [.06, .1 - .2 * k, .06], miene: 'muede' });
    },
    gaehnt(t) {
      const k = sm(t / .5) * (1 - sm((t - 2) / .4));
      return P({ hR: [.22, 4.32, 1.02], eR: [.8, -.9, .2], hL: mix([-.98, 2.35, .14], [-1.35, 5.3, -.1], k), eL: [-1, 0, -.1], hip: [0, -.05, 0], body: [-.16 * k, 0, .05 * k], head: [-.22 * k, 0, .06], miene: 'gaehn' });
    },
    schlaeft(t) {
      const a = sin(t * 1.7);
      return P({ hL: [-.12, 3.98, .82], hR: [.32, 3.92, .84], eL: [-.8, -.9, .1], eR: [.8, -.9, .1], hip: [0, -.12 - .02 * a, 0], body: [.1 + .02 * a, 0, .1], head: [.14 + .03 * a, 0, .42], miene: 'schlaf' });
    },
    isst(t) {   // zum Mund führen, abbeißen, kauen
      const q = (t % 1.7) / 1.7, k = sm(q / .22) * (1 - sm((q - .36) / .16)), kau = q > .4 ? sin(t * 21) : 0;
      return P({ hR: mix([.72, 3.35, 1.02], [.42, 4.05, 1.06], k), eR: [.8, -1, .1], hL: [-.55, 3.05, .8], eL: [-.8, -.8, .1], hip: [0, -.07, 0], body: [.05 + .06 * k, 0, 0], head: [.1 * k + .02 * kau, .03 * kau, .03 * sin(t * 3)], blick: [.25 * k, .4 * k], miene: k > .5 ? 'biss' : 'kaut' });
    },
    trinkt(t) {
      const k = sm((t - .15) / .3) * (1 - sm((t - 2.2) / .3));
      return P({ ...HUEFT_L, hR: mix([.8, 3.3, 1.0], [.34, 4.28, 1.08], k), eR: [1, -.5, .1], hip: [0, -.05, 0], body: [-.12 * k, 0, 0], head: [-.3 * k + .02 * sin(t * 12) * k, 0, 0], miene: k > .5 ? 'schlaf' : 'freude' });
    },
    liest(t, s) {
      const l = (t * .9 + s) % 1;
      return P({ hL: [-.4, 3.3, 1.12], hR: [.4, 3.3, 1.12], eL: [-.8, -1, 0], eR: [.8, -1, 0], hip: [.08, -.08, 0], body: [.08, 0, 0], head: [.24, -.08 + .16 * l, 0], blick: [-.6 + 1.2 * l, .8] });
    },
    traegt(t, s) {   // hält etwas mit beiden Händen vor den Bauch und zeigt es her
      const z = sm((t - .55) / .25) * (1 - sm((t - 2.4) / .3)), w = sin(t * 2.4 + s);
      return P({ hL: [-.62, 3.0 + .3 * z, 1.05 + .2 * z], hR: [.62, 3.0 + .3 * z, 1.05 + .2 * z], eL: [-1, -.8, -.1], eR: [1, -.8, -.1], hip: [.05 * w, -.1, -.05], body: [-.08, .06 * w, 0], head: [.14 * (1 - z), .05 * w, .05 * w], blick: [0, .8 * (1 - z)] });
    },
    stemmt(t) {   // aus der Hocke hochheben, über dem Kopf halten, wackelt vor Anstrengung
      const k = sm((t - .25) / .55), z = sin(t * 23) * .03 * k;
      return P({ hL: mix([-.6, 2.2, 1.0], [-.8 + z, 5.45, .35], k), hR: mix([.6, 2.2, 1.0], [.8 + z, 5.45, .35], k), eL: [-1, 0, .3], eR: [1, 0, .3], hip: [z, -.85 + .75 * k, -.2 * (1 - k)], body: [.4 * (1 - k) - .04, 0, z], head: [.05, 0, 0], fL: [-.55, 0, 0], fR: [.55, 0, 0], blick: [0, -.5 * k], miene: 'eile' });
    },
    wirft(t) {
      const q = (t % 1.5) / 1.5, auf = q < .4 ? sm(q / .4) : q < .52 ? 1 - Math.pow((q - .4) / .12, 2) : 0, n = q >= .52 ? 1 - sm((q - .7) / .3) : 0;
      return P({ hR: mix(mix([.9, 3.0, .6], [.35, 3.5, 1.5], n), [1.25, 4.9, -.75], auf), eR: [1, -.1, -.4], hL: mix([-.95, 2.6, .3], [-.7, 4.1, 1.35], auf), hip: [0, -.12 - .08 * auf, .2 * n - .15 * auf], body: [.26 * n - .16 * auf, .4 * n - .55 * auf, 0], head: [0, .35 * auf - .2 * n, 0], fL: [-.4, 0, .5], fR: [.42, 0, -.45], tR: .5 * n, miene: 'eile' });
    },
    schiebt(t) {
      const c = t * 5, k = cos(c);
      return P({ hL: [-.6, 3.55, 1.5], hR: [.6, 3.55, 1.5], fL: fuss(c + PI, -.34, .5, .2).map((v, i) => i === 2 ? v - .6 : v), fR: fuss(c, .34, .5, .2).map((v, i) => i === 2 ? v - .6 : v), hip: [.05 * k, -.38, -.1], body: [.52, .06 * k, 0], head: [-.3, 0, .05 * k], miene: 'eile' });
    },
    graebt(t) {
      const q = (t % 1.3) / 1.3, k = q < .45 ? sm(q / .45) : 1 - sm((q - .45) / .4);
      return P({ hR: mix([.35, 2.35, 1.35], [.95, 3.5, .9], k), hL: mix([-.25, 2.9, 1.2], [-.1, 3.9, 1.0], k), hip: [0, -.5 + .2 * k, -.25], body: [.62 - .4 * k, .3 * k, 0], head: [-.05, .1 * k, 0], fL: [-.5, 0, .25], fR: [.5, 0, -.2], blick: [0, .7], miene: 'eile' });
    },
    tippt(t) {
      const a = abs(sin(t * 13)), b = abs(sin(t * 13 + 1.3));
      return P({ hL: [-.42, 3.02 + .13 * a, 1.12], hR: [.42, 3.02 + .13 * b, 1.12], eL: [-.8, -1, -.1], eR: [.8, -1, -.1], hip: [0, -.08, 0], body: [.13, 0, 0], head: [.16, .06 * sin(t * 2.1), 0], blick: [.3 * sin(t * 2.1), .7] });
    },
    ruft(t) {   // Hände als Trichter
      const k = schlag(t, 1.1, .6);
      return P({ hL: [-.42, 4.22, 1.0], hR: [.42, 4.22, 1.0], eL: [-1, -.6, 0], eR: [1, -.6, 0], hip: [0, -.12, .05 * k], body: [.04 + .14 * k, 0, 0], head: [-.12 * k, 0, 0], fL: [-.42, 0, .25], miene: k > .15 ? 'ruft' : 'neutral' });
    },
    lacht(t) {   // hält sich den Bauch
      const k = abs(sin(t * 9)) * (.6 + .4 * sin(t * 1.9));
      return P({ hL: [-.2, 2.85, .72], hR: [.3, 2.72, .74], eL: [-1, -.3, -.1], eR: [1, -.3, -.1], hip: [0, -.16 - .06 * k, -.1], body: [.24 - .3 * sm(sin(t * 1.3) * .8), 0, .04 * sin(t * 4)], head: [-.12 - .1 * k, 0, .07 * sin(t * 4)], miene: 'lachen' });
    },
    weint(t) {
      const z = sin(t * 13) * .03;
      return P({ hL: [-.42, 4.62 + z, .9], hR: [.42, 4.62 - z, .9], eL: [-1, -.7, .2], eR: [1, -.7, .2], hip: [0, -.2, 0], body: [.2, 0, z], head: [.2, 0, z], miene: 'traurig' });
    },
    herz: t => P({ hL: [-.02, 3.5, .66], hR: [.2, 3.36, .74], eL: [-1, -.5, .1], eR: [1, -.5, .1], hip: [0, -.06, 0], body: [-.04, 0, .03 * sin(t * 1.3)], head: [.04, 0, .15 + .03 * sin(t * 1.3)], miene: 'geruehrt' }),
    aha(t) {   // die Auflösung: kleiner Satz nach oben, Zeigefinger hoch
      const h = t < .42 ? sin(c01(t / .42) * PI) : 0, k = sm(t / .16);
      return P({ ...HUEFT_L, hR: mix([.8, 3.2, .7], [1.02, 5.3, .5], k), eR: [1, -.7, .2], y: .42 * h, hip: [0, -.1 - .1 * (1 - h) * (1 - sm(t / .6)), 0], body: [-.07, 0, .03], head: [-.07, .05, -.07], fL: [-.4, .2 * h, -.1 * h], fR: [.4, .2 * h, -.1 * h], tL: .5 * h, tR: .5 * h, finger: 1, miene: t < .9 ? 'staunen' : 'freude' });
    },
    beugt(t, s) {   // beugt sich vor und sieht sich etwas genau an
      const g = sin(t * 1.4 + s);
      return P({ hL: [-.42, 2.05, .62], hR: [.55, 2.1, .62], eL: [-1, .2, -.2], eR: [1, .2, -.2], hip: [0, -.4, -.35], body: [.55, .12 * g, 0], head: [-.38, .22 * g, .12 * g], fL: [-.46, 0, 0], fR: [.46, 0, 0], blick: [.3 * g, .2], miene: 'skeptisch' });
    },
    zaehlt(t) {
      const k = schlag(t, .72, .5);
      return P({ hL: [-.5, 3.55, .98], hR: [.42 - .3 * k, 3.7 - .1 * k, 1.05], eL: [-.9, -.8, 0], eR: [.9, -.8, 0], hip: [.05, -.07, 0], body: [.04, 0, 0], head: [.12 + .04 * k, 0, 0], blick: [-.2, .7], finger: 1 });
    },
  };

  AKT.hoert = (t, s) => {   // hört dem anderen zu: ruhiger Stand, Kopf leicht schief, ab und zu ein Nicken
    const n = schlag(t + s * .7, 2.1, .3), v = abs(Math.floor(s)) % 2, p = P({ hip: [.1, -.07, 0], body: [.03, 0, -.05], head: [.02 + .16 * n, .06 * sin(t * .8 + s), .09] });
    if (v) { p.hL = [-.18, 3.02, .72]; p.eL = [-1, -.35, 0]; p.hR = [.2, 2.86, .76]; p.eR = [1, -.35, 0]; } else Object.assign(p, HUEFT_R);
    return p;
  };

  // Zweite Geste in derselben Szene: niemand hält 5 Sekunden dieselbe Pose
  const DANACH = { schockiert: ['haende', 'zuckt'], jubelt: ['klatscht', 'jubelt'], zeigt: ['huefte', 'redet', 'zuckt', 'beugt'], denkt: ['kratzt', 'zaehlt', 'verschraenkt'], haende: ['zuckt', 'kratzt'], winkt: ['huefte', 'redet'], steht: ['verschraenkt', 'kratzt', 'huefte'],
    zittert: ['zittert'], isst: ['isst', 'huefte'], trinkt: ['huefte'], traegt: ['traegt'], stemmt: ['stemmt'], beugt: ['kratzt', 'zeigt'], sucht: ['kratzt'], lauscht: ['zuckt'], zaehlt: ['denkt'], wischt: ['huefte'], lacht: ['klatscht'], ruft: ['sucht'], gaehnt: ['wischt'], liest: ['kratzt'] };
  const LAUF = new Set(['rennt', 'geht', 'schlurft', 'faellt', 'versteckt', 'schiebt', 'schlaegt', 'tanzt', 'graebt', 'schlaeft', 'redet', 'hoert', 'wirft', 'stemmt', 'traegt', 'liest']);   // laufen durch, keine zweite Geste
  const DANN_AUFLOESUNG = { '🤯': 'aha', '🥹': 'herz', '😱': 'schockiert', '🤔': 'denkt' };
  // Ablauf einer Figur in einer Szene: [{t, akt}], aufl = Sekunde der Auflösung in dieser Szene (oder null)
  function ablauf(akt, d, seed, aufl, sticker) {
    const l = [{ t: 0, akt }];
    if (aufl != null && aufl > -.2 && aufl < d - .4 && !LAUF.has(akt)) {
      const r = DANN_AUFLOESUNG[sticker] || 'aha';
      if (aufl > 1.6) { const w = DANACH[akt]; if (w && aufl > 3.2) l.push({ t: aufl * .5, akt: w[seed % w.length] }); }
      l.push({ t: max(.05, aufl), akt: r }); if (d - aufl > 3) l.push({ t: aufl + 2, akt: 'huefte' });
      return l;
    }
    if (LAUF.has(akt) || d < 2.6) return l;
    const w = DANACH[akt] || ['huefte']; let t = d < 4 ? d * .56 : 1.9 + (seed % 3) * .2, k = seed;
    while (t < d - .9 && l.length < 5) { l.push({ t, akt: w[k++ % w.length] }); if (t + 2.1 < d - .9) l.push({ t: t + 1.9, akt }); t += 3.9; }
    return l.sort((a, b) => a.t - b.t);
  }

  const mischen = (a, b, k, kf, kk, kb) => {   // k Hände und Körper (mit Schwung), kf Füße, kk Kopf, kb Blick
    const o = {};
    for (const n of ['hL', 'hR', 'eL', 'eR', 'body', 'hip']) o[n] = mix(a[n], b[n], n === 'eL' || n === 'eR' ? c01(k) : k);
    for (const n of ['fL', 'fR', 'kL', 'kR']) { o[n] = mix(a[n], b[n], kf); if (n[0] === 'f' && kf > 0 && kf < 1 && Math.hypot(b[n][0] - a[n][0], b[n][2] - a[n][2]) > .12) o[n][1] += .22 * sin(kf * PI); }   // Fuß umsetzen statt rutschen
    o.head = mix(a.head, b.head, kk); o.blick = mix(a.blick, b.blick, kb);
    for (const n of ['tL', 'tR', 'y', 'roll', 'sq']) o[n] = a[n] + (b[n] - a[n]) * kf;
    o.finger = (kf > .5 ? b.finger : a.finger) || 0; o.miene = kb > .5 ? b.miene : a.miene;
    return o;
  };
  // Pose zur Zeit t: erst die Augen, dann der Kopf, dann der Körper. warte = Reaktionszeit (wer weiter hinten steht, reagiert später)
  function pose(liste, t, seed = 0, warte = 0, ding = false) {
    let i = 0; while (i + 1 < liste.length && t >= liste[i + 1].t - .1) i++;
    const mit = (a, x) => { const p = (AKT[a] || AKT.steht)(x, seed); return ding ? haelt(p, a, x) : p; };
    const st = (j, x) => mit(liste[j].akt, max(0, x - liste[j].t - (j ? 0 : warte))), fertig = o => { o.schlag = i; o.akt = liste[i].akt; o.seit = max(0, t - liste[i].t); return o; };
    const q = t - liste[i].t - (i ? 0 : warte), ziel = st(i, t), sofort = ['rennt', 'schlurft', 'geht', 'faellt'].includes(liste[i].akt) && !i;
    if (sofort) return fertig(ziel);
    const von = i ? st(i - 1, t) : mit('steht', t);
    if (q > 1.3) return fertig(ziel);
    return fertig(mischen(von, ziel, i ? schwung(q) : .45 + .55 * schwung(q + .06), i ? sm(q / .24) : sm((q + .12) / .24), sm((q + .06) / .26), sm((q + .1) / .1)));
  }

  // Hält die Figur etwas in der rechten Hand, macht die linke die Geste und das Ding bleibt neben dem Gesicht im Bild
  const MIT_DING = { isst: 1, trinkt: 1, wirft: 1, schlaegt: 1, graebt: 1 };
  function haelt(p, akt, t) {
    if (MIT_DING[akt]) return p;
    const hoch = akt === 'jubelt' ? c01(p.y) : 0, o = akt === 'zeigt' || akt === 'zittert' || akt === 'rennt' ? { ...p, hL: p.hL } : spiegel(p);
    o.hR = [1.02 + .04 * sin(t * 1.9), 3.12 + .9 * hoch + .05 * sin(t * 2.3), 1.12 - .4 * hoch]; o.eR = [.9, -.9, -.1]; o.finger = 0;
    return o;
  }
  // Sitzt im Fahrzeug, radelt, rudert (Hüfte bleibt auf dem Sitz)
  function sitz(p, art, t, frei) {
    const o = { ...p, hip: [0, 0, 0], y: 0, roll: 0, sq: 1, tL: 0, tR: 0, kL: [-.1, 1, .4], kR: [.1, 1, .4], body: [p.body[0] * .4, p.body[1] * .6, p.body[2] * .6] };
    o.fL = [-.32, 1.02, 1.28]; o.fR = [.32, 1.02, 1.28];
    if (!frei) { o.hL = [-.5, 3.1 + .04 * sin(t * 13), 1.25]; o.hR = [.5, 3.1 + .04 * sin(t * 13 + 1), 1.25]; o.eL = [-.9, -.8, 0]; o.eR = [.9, -.8, 0]; }
    if (art === 'radelt') { const c = t * 7; o.fL = [-.3, .55 + .36 * cos(c), .55 + .36 * sin(c)]; o.fR = [.3, .55 - .36 * cos(c), .55 - .36 * sin(c)]; o.kL = [-.1, .2, 1]; o.kR = [.1, .2, 1]; if (!frei) { o.body = [.2, 0, .03 * sin(c)]; o.hL = [-.6, 2.95, 1.35]; o.hR = [.6, 2.95, 1.35]; } }
    if (art === 'rudert') { const c = sin(t * 3.2); o.body = [.18 - .3 * c, 0, 0]; o.hL = [-.55, 3.05 + .12 * cos(t * 3.2), 1.12 - .35 * c]; o.hR = [.55, 3.05 + .12 * cos(t * 3.2), 1.12 - .35 * c]; }
    return o;
  }

  // Zwei Knochen: Gelenkpunkt s, Ziel z, Richtung für Ellbogen/Knie. Gibt die Richtungen der beiden Knochen zurück.
  function glied(s, z, pol, L) {
    let D = [z[0] - s[0], z[1] - s[1], z[2] - s[2]], d = Math.hypot(...D); if (d < 1e-4) { D = [0, -1, 0]; d = 1; }
    const n = D.map(v => v / d), l = max(abs(L[0] - L[1]) + .28, min(L[0] + L[1] - .012, d));
    const a = (L[0] * L[0] - L[1] * L[1] + l * l) / (2 * l), h = Math.sqrt(max(0, L[0] * L[0] - a * a)), pp = pol[0] * n[0] + pol[1] * n[1] + pol[2] * n[2];
    let q = pol.map((v, i) => v - pp * n[i]), ql = Math.hypot(...q); if (ql < 1e-4) { q = [n[1], -n[0], 0]; ql = Math.hypot(...q) || 1; }
    const e = n.map((v, i) => v * a + q[i] / ql * h), w = n.map((v, i) => v * l - e[i]);
    return { oben: e.map(v => v / L[0]), unten: w.map(v => v / L[1]), knick: e.map((v, i) => v + s[i]), ende: w.map((v, i) => v + e[i] + s[i]) };
  }
  // ---------- Weiche Gesichter (seit 27.12.2026): jedes Gefühl ist ein Satz Zahlen, darum geht eins ins andere über statt zu springen ----------
  // Maße im Gesichtsbild 128x128. Augen: pw/ph Pupille, sk Augenweiß 0..1, zu Lid 0..1, bog Bogen des geschlossenen Auges (1 lacht, -1 schläft), lo Oberlid 0..1, kx Kreuz (k. o.).
  // Brauen: bl/br = [außen, Mitte, innen] als Höhe, bw Dicke (0 = keine). Mund: x, y Mundwinkel, w halbe Breite, k schief, u/l Mitte der Ober-/Unterlippe, c eckig 0..1, z Zähne, t Zunge.
  const G0 = { pw: 7, ph: 11, sk: 0, zu: 0, bog: 0, lo: 0, kx: 0, bw: 0, bl: [38, 35, 38], br: [38, 35, 38], x: 64, y: 90, w: 18, k: 0, u: 10, l: 10, c: .5, z: 0, t: 0 };
  const GESICHT = {
    neutral: {}, freude: { bw: 4.5, bl: [35, 27, 32], br: [35, 27, 32], w: 21, y: 88, u: 9, l: 15, z: 1 }, denken: { bw: 5, bl: [39, 36, 38], br: [35, 26, 33], w: 11, k: -4, u: 1, l: 1 },
    cool: { lo: .4, bw: 5, bl: [39, 37, 40], br: [35, 28, 35], w: 16, k: -6, u: 6, l: 6 }, wut: { lo: .22, bw: 7, bl: [32, 36, 43], br: [32, 36, 43], y: 96, w: 17, u: -9, l: 1, z: 1, c: .85 },
    traurig: { lo: .25, bw: 6, bl: [41, 36, 32], br: [41, 36, 32], y: 95, w: 14, u: -7, l: -7 }, angst: { pw: 5, ph: 6, sk: 1, bw: 6, bl: [36, 30, 26], br: [36, 30, 26], y: 97, w: 16, u: -9, l: 3, z: 1, c: .8 },
    staunen: { pw: 5.5, ph: 7, sk: 1, bw: 6, bl: [31, 22, 28], br: [31, 22, 28], y: 93, w: 9, u: -12, l: 12, c: 1, t: 1 }, k_o: { zu: 1, kx: 1, y: 92, w: 9, u: -8, l: 9, c: 1, t: 1 },
    lachen: { zu: 1, bog: 1, bw: 4.5, bl: [36, 28, 33], br: [36, 28, 33], y: 85, w: 20, u: 1, l: 21, c: 1, z: 1, t: 1 }, geruehrt: { zu: 1, bog: 1, bw: 5, bl: [38, 33, 31], br: [38, 33, 31], w: 14, u: 8, l: 8 },
    muede: { lo: .55, bw: 5, bl: [40, 38, 37], br: [40, 38, 37], y: 93, w: 12, u: -2, l: -2 }, schlaf: { zu: 1, bog: -1, x: 66, y: 92, w: 6, u: -4, l: 5, c: 1 }, gaehn: { zu: 1, bog: -1, bw: 5, bl: [36, 28, 34], br: [36, 28, 34], y: 93, w: 12, u: -16, l: 17, c: 1, t: 1 },
    skeptisch: { ph: 9, lo: .2, bw: 6, bl: [41, 40, 42], br: [33, 23, 33], x: 65, w: 13, k: -6, u: 2, l: 2 }, eile: { bw: 6, bl: [36, 38, 42], br: [36, 38, 42], y: 91, w: 11, u: -5, l: 6, c: 1, z: 1 },
    ruft: { pw: 6, ph: 8, sk: .8, bw: 5, bl: [33, 27, 31], br: [33, 27, 31], y: 93, w: 12, u: -13, l: 14, c: 1, z: 1, t: 1 }, biss: { y: 91, w: 13, u: -10, l: 11, c: 1, z: 1 }, kaut: { x: 65, y: 91, w: 11, k: -2, u: 4, l: 4 },
  };
  const LAUT = { M: { w: 12, u: 0, l: 0 }, C: { w: 9, u: -4, l: 5 }, F: { w: 12, u: -3, l: 4, z: 1 }, E: { w: 15, u: -5, l: 7, z: 1 }, O: { w: 8, u: -9, l: 10 }, A: { w: 13, u: -11, l: 15, z: 1, t: 1 } };
  const laut = (v, m) => {   // Mund für einen Laut, das Gefühl zieht die Mundwinkel mit (m = Gesicht des Gefühls). Zahl = nur Öffnung 0..1
    const o = typeof v === 'number' ? { w: 10 + v * 4, u: -1 - v * 10, l: 1 + v * 13, z: 0, t: v } : LAUT[v], h = max(-4, min(4, (m.u + m.l) * .2));
    return { x: 64, k: m.k * .5, z: 0, t: 0, c: .9, ...o, y: 92 - h, u: o.u + h, l: o.l + h };
  };
  // Mittel aus mehreren Gesichtern mit Gewicht: [[gewicht, gesicht], ...]
  function misch(l) {
    const n = l.reduce((a, q) => a + q[0], 0), o = {};
    for (const k in G0) o[k] = Array.isArray(G0[k]) ? G0[k].map((_, i) => l.reduce((a, q) => a + q[0] * q[1][k][i], 0) / n) : l.reduce((a, q) => a + q[0] * q[1][k], 0) / n;
    return o;
  }
  const FENSTER = [[0, 1], [.035, 2], [.07, 3], [.105, 3], [.14, 2], [.175, 1]], MUND = [[-.03, 1], [0, 2], [.03, 2], [.06, 1]];
  // Gesicht zur Zeit t. miene(t) nennt das Gefühl, vis(t) den Laut (X oder null = Ruhe). Rechnet nur mit der Zeit und merkt sich nichts: gleiches Bild bei jedem Rendern.
  function gesicht(t, miene, vis) {
    const g = m => ({ ...G0, ...GESICHT[m] }), o = misch(FENSTER.map(([v, w]) => [w, g(miene(t - v))]));
    if (!vis) return o;
    const m = misch(MUND.map(([v, w]) => { const a = vis(t - v), stumm = a == null || a === 'X'; return [a === 'M' ? w * 2.5 : w, stumm ? o : { ...o, ...laut(a, o) }]; }));
    return m;
  }
  const lid = q => q < 0 || q >= 1 ? 0 : min(1, 1.35 * sin((q * .8 + .1) * PI));   // Blinzeln: Lid geht zu und wieder auf (q 0..1)

  // Körperhaltung nach Gefühl, nur wenn die Figur ruhig steht, redet oder zuhört (eine große Geste hat ihre eigene Haltung)
  const HALTUNG = { traurig: { body: .13, head: .2, hip: -.07 }, angst: { body: -.09, head: .04, hip: -.12, bebt: 1 }, wut: { body: .11, head: .06, hip: -.04 }, freude: { body: -.05, head: -.05, hip: .02, wippt: 1 }, staunen: { body: -.09, head: -.07, hip: 0 }, cool: { body: -.08, head: -.04, hip: -.03 }, muede: { body: .1, head: .15, hip: -.08 } };
  const RUHIG = new Set(['steht', 'redet', 'hoert', 'huefte', 'verschraenkt', 'zeigt']);
  function haltung(p, gefuehl, t) {
    const H = HALTUNG[gefuehl]; if (!H || !RUHIG.has(p.akt)) return p;
    const b = H.bebt ? sin(t * 47) * .008 : 0, w = H.wippt ? .035 * abs(sin(t * 3.4)) : 0;
    return { ...p, body: [p.body[0] + H.body, p.body[1], p.body[2] + b], head: [p.head[0] + H.head, p.head[1], p.head[2] + b], hip: [p.hip[0] + b, p.hip[1] + H.hip + w * (H.hip > 0 ? -1 : 1), p.hip[2]] };
  }
  return { GESICHT, gesicht, lid, haltung, AKT, DANACH, LAUF, ablauf, pose, haelt, sitz, glied, spiegel, schwung, ruhe, ARM, BEIN, SCHULTER, HUEFTE };
})();
if (typeof module !== 'undefined') module.exports = SPIEL;
