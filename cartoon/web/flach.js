// ---------- Flache Welt: Wissens-Erklärvideos im Flat-Vektor-Look (seit 09.12.2026, Quiet Corner neu) ----------
// Eigener Look im Genre der großen Wissens-Animationskanäle: tiefe Farbverläufe, leuchtende flache Körper mit dunkler
// Nachtseite, runde Farb-Schilder, Teilchen, die schweben. Alles hier ist selbst gezeichnet: keine Figuren, Vögel, Logos
// oder Bilder anderer Kanäle. Idee und Farbwerte des Weltall-Looks aus Julius' Paket claude-animation-skills
// (Skill "kurzgesagt", MIT, Artem Novitckii), Szenen, Figuren und Code neu.
// Aktiv, wenn das Skript oben "welt": "flach" hat. Dann zeichnet FL alle Szenentypen in TYPES_FL.
const FL = (() => {
  if (PLAN.welt !== 'flach') return null;
  const CX = 540, CY = 820;   // Bildmitte für Inhalte (über den Untertiteln, im Querformat im Ausschnitt)
  const THEMES = {
    weltall: ['#1c1252', '#0a0726', '#6b4cff'], nacht: ['#1c1252', '#0a0726', '#6b4cff'],
    koerper: ['#3d0f45', '#150520', '#ff4f8b'], krankenhaus: ['#3d0f45', '#150520', '#ff4f8b'],
    meer: ['#0b3c70', '#04122c', '#2fd2ff'], strand: ['#0b3c70', '#04122c', '#2fd2ff'],
    natur: ['#0f4d4a', '#06222a', '#4fe3a0'], feld: ['#0f4d4a', '#06222a', '#4fe3a0'], wald: ['#0f4d4a', '#06222a', '#4fe3a0'],
    dorf: ['#0f4d4a', '#06222a', '#4fe3a0'], dunkelwald: ['#0f4d4a', '#06222a', '#4fe3a0'],
    labor: ['#10335f', '#071733', '#4fb3ff'], buero: ['#10335f', '#071733', '#4fb3ff'], schule: ['#10335f', '#071733', '#4fb3ff'],
    haus: ['#2b1b5c', '#110a2b', '#ff9a4f'], stadt: ['#2b1b5c', '#110a2b', '#ff9a4f'], strasse: ['#2b1b5c', '#110a2b', '#ff9a4f'],
    wueste: ['#5c2338', '#24091a', '#ffb35a'], burg: ['#3a2450', '#160c26', '#ffcf3f'], erde: ['#13245e', '#070d2c', '#3fa8ff'],
  };
  const ACC = ['#ffcf3f', '#ff5a7a', '#3fd0ff', '#7cf08a', '#b58cff', '#ff9a3f'];
  const FIG = { rot: '#ff5a5f', blau: '#3f9bff', gelb: '#ffc93f', gruen: '#4fd88a', lila: '#a77bff', navy: '#5b6cff' };
  const theme = sc => THEMES[sc.ort] || THEMES.weltall;
  const acc = (i) => ACC[((i % ACC.length) + ACC.length) % ACC.length];
  const shade = (hex, k) => {   // k < 0 dunkler, k > 0 heller
    const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = n >> 8 & 255, b = n & 255;
    const f = v => Math.round(k < 0 ? v * (1 + k) : v + (255 - v) * k);
    return `rgb(${f(r)},${f(g)},${f(b)})`;
  };
  const pop = (lt, at = 0, dur = .45) => backOut(clamp((lt - at) / dur));
  const camIn = (ctx, lt, d, z = .06) => { const k = 1 + z * clamp(lt / Math.max(1, d)); ctx.translate(CX, CY); ctx.scale(k, k); ctx.translate(-CX, -CY); };

  // ---------- Hintergrund: Verlauf, Dunst, Sterne und Funkeln (oder Blasen/Staub je Ort) ----------
  function bg(ctx, sc, lt) {
    const [top, bot, haze] = theme(sc);
    const g = ctx.createLinearGradient(0, -400, 0, 2300); g.addColorStop(0, top); g.addColorStop(1, bot);
    ctx.fillStyle = g; ctx.fillRect(-1500, -1500, 4080, 4500);
    const hx = CX + Math.sin(lt * .25 + sc.i) * 120, hy = CY - 200 + Math.cos(lt * .2) * 80;
    const hg = ctx.createRadialGradient(hx, hy, 0, hx, hy, 900); hg.addColorStop(0, haze + '44'); hg.addColorStop(1, haze + '00');
    ctx.fillStyle = hg; ctx.fillRect(-1500, -1500, 4080, 4500);
    const R = rng(91 + sc.i * 7), space = !['meer', 'strand', 'koerper', 'krankenhaus'].includes(sc.ort);
    for (let k = 0; k < 140; k++) {
      const x = -700 + R() * 2480, y = -500 + R() * 2700, s = .6 + R() * 2.6, ph = R() * TAU;
      const drift = space ? 0 : (lt * (14 + 30 * R())) % 2700;
      const yy = space ? y : ((y - drift + 3200) % 2700) - 500;
      ctx.globalAlpha = space ? .35 + .65 * (.5 + .5 * Math.sin(lt * (1 + R() * 2) + ph)) : .18 + .2 * R();
      ctx.fillStyle = k % 5 === 0 ? haze : '#ffffff';
      circle(ctx, x, yy, space ? s : s * 3); ctx.fill();
    }
    ctx.globalAlpha = 1;
    if (space) for (let k = 0; k < 6; k++) {   // vierzackige Funkel-Sterne
      const x = -100 + R() * 1280, y = 120 + R() * 1500, s = 14 + R() * 18, tw = .5 + .5 * Math.sin(lt * 2.2 + k * 1.7);
      sparkle(ctx, x, y, s * (.6 + .6 * tw), .45 + .55 * tw);
    }
  }
  function sparkle(ctx, x, y, s, a = 1, col = '#fff') {
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = col; ctx.beginPath();
    ctx.moveTo(x, y - s); ctx.quadraticCurveTo(x, y, x + s, y); ctx.quadraticCurveTo(x, y, x, y + s); ctx.quadraticCurveTo(x, y, x - s, y); ctx.quadraticCurveTo(x, y, x, y - s);
    ctx.fill(); ctx.restore();
  }
  function glow(ctx, x, y, r, col, a = .55) {
    const g = ctx.createRadialGradient(x, y, r * .6, x, y, r * 1.9); g.addColorStop(0, col + Math.round(a * 255).toString(16).padStart(2, '0')); g.addColorStop(1, col + '00');
    ctx.fillStyle = g; ctx.fillRect(x - r * 2, y - r * 2, r * 4, r * 4);
  }

  // ---------- Schild (Pille) mit weißer Schrift ----------
  function pill(ctx, str, x, y, col = '#ff5a7a', size = 44, a = 1, maxW = 860) {
    if (!str) return;
    ctx.save(); ctx.globalAlpha *= a; ctx.font = `700 ${size}px Poppins`;
    let fs = size, w = ctx.measureText(str).width; if (w > maxW) { fs = size * maxW / w; w = maxW; }
    const ph = fs * 1.7, pw = w + fs * 1.4;
    ctx.shadowColor = 'rgba(0,0,0,.35)'; ctx.shadowBlur = 24; ctx.shadowOffsetY = 8;
    rrect(ctx, x - pw / 2, y - ph / 2, pw, ph, ph / 2); ctx.fillStyle = col; ctx.fill(); ctx.shadowColor = 'transparent';
    text(ctx, str, x, y + 2, fs, '#fff', '#000', 0, 'Poppins', 700);
    ctx.restore();
  }
  function popPill(ctx, str, x, y, lt, at, col, size) {
    if (!str || lt < at) return; const k = pop(lt, at, .4);
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k); pill(ctx, str, 0, 0, col, size, clamp((lt - at) / .15)); ctx.restore();
  }

  // ---------- Himmelskörper: flache Grundfarbe, Flecken oder Bänder, dunkle Nachtseite links, Leucht-Hof ----------
  const BODIES = {
    erde: { c: '#3f8cff', f: '#4fd88a', typ: 'flecken' }, mond: { c: '#b9b4c9', f: '#8f89a3', typ: 'krater' },
    sonne: { c: '#ffc23f', f: '#ff9a3f', typ: 'sonne' }, mars: { c: '#e2643c', f: '#b8432a', typ: 'flecken' },
    venus: { c: '#f2c27a', f: '#d99a56', typ: 'baender' }, merkur: { c: '#a49a8e', f: '#7d7469', typ: 'krater' },
    jupiter: { c: '#e8b37a', f: '#b9774a', typ: 'baender' }, saturn: { c: '#f0d08a', f: '#c9a35a', typ: 'baender', ring: true },
    uranus: { c: '#86e6ea', f: '#5cc4cc', typ: 'baender' }, neptun: { c: '#4a6dff', f: '#3248c9', typ: 'baender' },
    stern: { c: '#dfe8ff', f: '#9fb6ff', typ: 'sonne' }, schwarzes_loch: { c: '#05030c', f: '#ff9a3f', typ: 'loch' },
    zelle: { c: '#ff7aa8', f: '#c9407a', typ: 'zelle' }, atom: { c: '#3fd0ff', f: '#1f8fc9', typ: 'atom' },
  };
  function body(ctx, x, y, r, name, lt = 0, seed = 1) {
    const B = BODIES[name] || { c: name && name[0] === '#' ? name : '#7a6bff', f: '#4b3cc9', typ: 'flecken' };
    if (B.typ === 'loch') {
      glow(ctx, x, y, r * 1.2, '#ff9a3f', .5);
      ctx.save(); ctx.translate(x, y); ctx.scale(1, .32);
      for (let k = 0; k < 3; k++) { ctx.lineWidth = r * (.22 - k * .05); ctx.strokeStyle = ['#ff9a3f', '#ffd27a', '#fff3c9'][k]; circle(ctx, 0, 0, r * (1.7 - k * .18)); ctx.stroke(); }
      ctx.restore(); circle(ctx, x, y, r); ctx.fillStyle = '#05030c'; ctx.fill();
      ctx.lineWidth = r * .06; ctx.strokeStyle = '#ffd27a'; circle(ctx, x, y, r * 1.03); ctx.stroke(); return;
    }
    glow(ctx, x, y, r, B.typ === 'sonne' ? '#ffb43f' : B.c, B.typ === 'sonne' ? .75 : .35);
    if (B.ring) ring(ctx, x, y, r, B, true);
    ctx.save(); circle(ctx, x, y, r); ctx.clip();
    ctx.fillStyle = B.c; ctx.fillRect(x - r, y - r, r * 2, r * 2);
    const R = rng(seed * 13 + 5); ctx.fillStyle = B.f;
    if (B.typ === 'baender') for (let k = 0; k < 6; k++) { const yy = y - r + (k + .5) * r / 3 + Math.sin(k * 2.1) * r * .05; ctx.fillRect(x - r, yy, r * 2, r * (.08 + R() * .12)); }
    else if (B.typ === 'flecken') for (let k = 0; k < 4; k++) { const a = R() * TAU, d = R() * r * .7, cx0 = x + Math.cos(a) * d + ((lt * 12) % (r * 2)) * .2, cy0 = y + Math.sin(a) * d; for (let q = 0; q < 6; q++) { ellipse(ctx, cx0 + (R() - .5) * r * .35, cy0 + (R() - .5) * r * .3, r * (.06 + R() * .1), r * (.05 + R() * .08), R() * 3); ctx.fill(); } }
    else if (B.typ === 'krater') for (let k = 0; k < 8; k++) { circle(ctx, x - r + R() * r * 2, y - r + R() * r * 2, r * (.05 + R() * .12)); ctx.fill(); }
    else if (B.typ === 'zelle') { ctx.fillStyle = shade(B.c, .25); circle(ctx, x + r * .12, y - r * .08, r * .38); ctx.fill(); ctx.fillStyle = B.f; circle(ctx, x + r * .12, y - r * .08, r * .2); ctx.fill(); }
    else if (B.typ === 'sonne') for (let k = 0; k < 9; k++) { ctx.globalAlpha = .35; circle(ctx, x - r + R() * r * 2, y - r + R() * r * 2, r * (.08 + R() * .16)); ctx.fill(); }
    ctx.globalAlpha = 1;
    if (B.typ !== 'sonne') {   // Nachtseite: alles links von einem nach rechts verschobenen Kreis wird dunkel
      ctx.beginPath(); ctx.rect(x - r * 1.1, y - r * 1.1, r * 2.2, r * 2.2); ctx.arc(x + r * .38, y - r * .1, r * 1.08, 0, TAU, true);
      ctx.fillStyle = 'rgba(10,6,40,.62)'; ctx.fill('evenodd');
      ctx.fillStyle = 'rgba(255,255,255,.07)'; circle(ctx, x + r * .5, y - r * .45, r * .22); ctx.fill();
    }
    ctx.restore();
    if (B.ring) ring(ctx, x, y, r, B, false);
    if (B.typ === 'atom') for (let k = 0; k < 3; k++) {
      ctx.save(); ctx.translate(x, y); ctx.rotate(k * Math.PI / 3); ctx.scale(1, .35); ctx.lineWidth = r * .05; ctx.strokeStyle = 'rgba(255,255,255,.7)'; circle(ctx, 0, 0, r * 1.7); ctx.stroke();
      const a = lt * (1.6 + k * .4) + k * 2; ctx.fillStyle = '#ffcf3f'; circle(ctx, Math.cos(a) * r * 1.7, Math.sin(a) * r * 1.7, r * .16 / .35 * .35); ctx.fill(); ctx.restore();
    }
  }
  function ring(ctx, x, y, r, B, back) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(-.25); ctx.scale(1, .28);
    ctx.beginPath(); ctx.arc(0, 0, r * 1.75, back ? Math.PI : 0, back ? TAU : Math.PI); ctx.lineWidth = r * .32; ctx.strokeStyle = B.f; ctx.stroke();
    ctx.beginPath(); ctx.arc(0, 0, r * 1.75, back ? Math.PI : 0, back ? TAU : Math.PI); ctx.lineWidth = r * .1; ctx.strokeStyle = shade(B.c, .3); ctx.stroke();
    ctx.restore();
  }

  // ---------- Runde Plakette mit Emoji (Gegenstände) ----------
  function medal(ctx, x, y, r, ch, col, lt) {
    glow(ctx, x, y, r, col, .5);
    circle(ctx, x, y, r); ctx.fillStyle = shade(col, -.45); ctx.fill();
    circle(ctx, x, y, r * .86); ctx.fillStyle = col; ctx.fill();
    ctx.save(); circle(ctx, x, y, r * .86); ctx.clip(); ctx.beginPath(); ctx.rect(x - r, y - r, r * 2, r * 2); ctx.arc(x + r * .3, y - r * .1, r * .95, 0, TAU, true); ctx.fillStyle = 'rgba(10,4,40,.22)'; ctx.fill('evenodd'); ctx.restore();
    ctx.save(); ctx.translate(x, y); ctx.rotate(lt * .4); ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.lineWidth = 5; ctx.setLineDash([4, 22]); circle(ctx, 0, 0, r * 1.18); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = '#fff'; circle(ctx, r * 1.18, 0, 9); ctx.fill(); ctx.restore();
    if (ch) emoji(ctx, ch, x, y + r * .04, r * 1.05, Math.sin(lt * 1.3) * .06, 1);
  }

  // ---------- Eigene flache Figur: runde Bohne mit großen Augen (keine Figur eines anderen Kanals) ----------
  function figure(ctx, x, y, s, f = {}, lt = 0, seed = 0) {
    const col = FIG[f.farbe] || f.farbe || '#ffc93f', mood = f.gefuehl || 'neutral', act = f.aktion || 'steht';
    let bob = Math.sin(lt * 3 + seed) * s * .015, dx = 0, lean = 0;
    if (act === 'zittert' || mood === 'angst') dx = Math.sin(lt * 50 + seed) * s * .012;
    if (act === 'jubelt') bob = -Math.abs(Math.sin(lt * 6 + seed)) * s * .08;
    if (act === 'schockiert') bob = -s * .06 * Math.exp(-((lt % 2.2) * 4));
    if (act === 'rennt') { bob = -Math.abs(Math.sin(lt * 10)) * s * .05; lean = .12; }
    ctx.save(); ctx.translate(x + dx, y + bob); ctx.rotate(lean);
    ctx.fillStyle = 'rgba(0,0,0,.25)'; ellipse(ctx, 0, -bob, s * .32, s * .05); ctx.fill();
    // Beine
    const step = act === 'rennt' ? Math.sin(lt * 10) * .5 : 0;
    ctx.lineCap = 'round'; ctx.lineWidth = s * .075; ctx.strokeStyle = '#1a1440';
    [[-1, step], [1, -step]].forEach(([sd, a]) => { ctx.beginPath(); ctx.moveTo(sd * s * .1, -s * .2); ctx.lineTo(sd * s * .1 + Math.sin(a) * s * .14, -s * .02); ctx.stroke(); });
    // Körper (Bohne) mit Schatten links
    const bodyPath = () => { ctx.beginPath(); ctx.ellipse(0, -s * .38, s * .24, s * .26, 0, 0, TAU); };
    bodyPath(); ctx.fillStyle = col; ctx.fill();
    ctx.save(); bodyPath(); ctx.clip(); ctx.fillStyle = 'rgba(10,4,40,.22)'; ctx.fillRect(-s * .3, -s * .7, s * .16, s * .7); ctx.restore();
    // Arme
    const arm = (sd, ang, len = .22) => { ctx.strokeStyle = shade(col, -.25); ctx.lineWidth = s * .07; ctx.beginPath(); ctx.moveTo(sd * s * .2, -s * .44); ctx.lineTo(sd * s * .2 + Math.sin(ang) * s * len, -s * .44 + Math.cos(ang) * s * len); ctx.stroke(); };
    const wave = Math.sin(lt * 8) * .35;
    const A = { steht: [.5, .5], zeigt: [.5, 2.1], winkt: [.5, 2.6 + wave], jubelt: [2.6 + wave * .5, 2.6 - wave * .5], rennt: [1 + step, 1 - step],
      denkt: [.5, 2.7], zittert: [.3, .3], schockiert: [2.4, 2.4], haende: [2.2, 2.2], faellt: [2.8, 2.8], versteckt: [2.9, 2.9] }[act] || [.5, .5];
    arm(-1, -A[0]); arm(1, A[1]);
    // Kopf
    const hy = -s * .78;
    circle(ctx, 0, hy, s * .22); ctx.fillStyle = shade(col, .12); ctx.fill();
    ctx.save(); circle(ctx, 0, hy, s * .22); ctx.clip(); ctx.fillStyle = 'rgba(10,4,40,.16)'; ctx.fillRect(-s * .25, hy - s * .25, s * .13, s * .5); ctx.restore();
    const blink = (Math.sin(lt * 1.7 + seed * 3) > .985) ? .15 : 1, big = mood === 'staunen' || mood === 'angst' || act === 'schockiert' ? 1.3 : 1;
    [-1, 1].forEach(sd => {
      ctx.fillStyle = '#fff'; ellipse(ctx, sd * s * .075, hy - s * .02, s * .055 * big, s * .07 * big * blink); ctx.fill();
      ctx.fillStyle = '#1a1440'; circle(ctx, sd * s * .075 + s * .012, hy - s * .01, s * .03 * big * blink); ctx.fill();
    });
    ctx.fillStyle = 'rgba(255,110,140,.45)'; [-1, 1].forEach(sd => { circle(ctx, sd * s * .14, hy + s * .07, s * .03); ctx.fill(); });
    ctx.strokeStyle = '#1a1440'; ctx.lineWidth = s * .022; ctx.lineCap = 'round'; ctx.beginPath();
    if (mood === 'staunen' || mood === 'angst' || act === 'schockiert') { ctx.fillStyle = '#1a1440'; ellipse(ctx, 0, hy + s * .1, s * .035, s * .045); ctx.fill(); }
    else if (mood === 'traurig') { ctx.arc(0, hy + s * .15, s * .06, 1.15 * Math.PI, 1.85 * Math.PI); ctx.stroke(); }
    else if (mood === 'denken' || mood === 'neutral' || act === 'denkt') { ctx.moveTo(-s * .04, hy + s * .1); ctx.lineTo(s * .04, hy + s * .1); ctx.stroke(); }
    else { ctx.arc(0, hy + s * .05, s * .07, .2 * Math.PI, .8 * Math.PI); ctx.stroke(); }
    if (act === 'denkt' || mood === 'denken') for (let k = 0; k < 3; k++) { ctx.globalAlpha = clamp(Math.sin(lt * 2 - k * .6) + .3); ctx.fillStyle = '#fff'; circle(ctx, s * (.3 + k * .1), hy - s * (.2 + k * .1), s * (.02 + k * .012)); ctx.fill(); }
    ctx.globalAlpha = 1;
    if (f.name) pill(ctx, f.name, 0, -s * 1.12, '#1a1440cc', s * .09);
    ctx.restore();
  }
  function ground(ctx, sc) {   // runder Planeten-Boden unten (Horizont gebogen)
    const [, , haze] = theme(sc);
    ctx.fillStyle = shade(haze, -.55); circle(ctx, CX, 1150 + 2600, 2620); ctx.fill();
    ctx.fillStyle = shade(haze, -.35); circle(ctx, CX, 1150 + 2600, 2600); ctx.fill();
    ctx.strokeStyle = haze + '88'; ctx.lineWidth = 6; circle(ctx, CX, 1150 + 2600, 2620); ctx.stroke();
  }

  // ---------- Körper von innen: Umriss mit leuchtendem Organ ----------
  const ORGANS = { gehirn: [0, -455, 'Gehirn'], herz: [-30, -240, 'Herz'], lunge: [0, -235, 'Lunge'], magen: [25, -140, 'Magen'],
    darm: [0, -60, 'Darm'], haut: [0, -200, 'Haut'], muskeln: [0, -200, 'Muskeln'], knochen: [0, -200, 'Knochen'], augen: [0, -470, 'Augen'], blut: [0, -200, 'Blut'] };
  function bodyMap(ctx, x, y, s, organ, lt, col) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    const sil = () => { ctx.beginPath(); ctx.arc(0, -455, 95, 0, TAU); ctx.moveTo(-150, -320); ctx.roundRect ? ctx.roundRect(-150, -330, 300, 420, 90) : ctx.rect(-150, -330, 300, 420);
      ctx.roundRect ? ctx.roundRect(-220, -310, 60, 330, 30) : 0; ctx.roundRect ? ctx.roundRect(160, -310, 60, 330, 30) : 0;
      ctx.roundRect ? ctx.roundRect(-120, 60, 95, 330, 45) : 0; ctx.roundRect ? ctx.roundRect(25, 60, 95, 330, 45) : 0; };
    glow(ctx, 0, -150, 330, col, .25);
    sil(); ctx.fillStyle = 'rgba(255,255,255,.08)'; ctx.fill(); ctx.lineWidth = 6; ctx.strokeStyle = 'rgba(255,255,255,.45)'; ctx.stroke();
    const beat = 1 + .08 * Math.max(0, Math.sin(lt * 7.5)) ** 4;
    const O = ORGANS[organ] || ORGANS.herz;
    ctx.save(); ctx.translate(O[0], O[1]);
    ctx.fillStyle = col;
    if (organ === 'gehirn') { ctx.scale(beat, beat); for (let k = 0; k < 7; k++) { circle(ctx, -45 + (k % 4) * 30, -20 + Math.floor(k / 4) * 40, 34); ctx.fill(); } ctx.strokeStyle = shade(col, -.35); ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(0, -50); ctx.lineTo(0, 45); ctx.stroke(); }
    else if (organ === 'herz') { ctx.scale(beat * 1.1, beat * 1.1); ctx.beginPath(); ctx.moveTo(0, 50); ctx.bezierCurveTo(-90, -10, -50, -80, 0, -35); ctx.bezierCurveTo(50, -80, 90, -10, 0, 50); ctx.fill(); }
    else if (organ === 'lunge') { const b = 1 + .06 * Math.sin(lt * 2); ctx.scale(b, b); [-1, 1].forEach(sd => { ellipse(ctx, sd * 62, 10, 52, 95); ctx.fill(); }); ctx.fillRect(-8, -110, 16, 70); }
    else if (organ === 'magen') { ctx.beginPath(); ctx.ellipse(0, 0, 80, 55, -.4, 0, TAU); ctx.fill(); }
    else if (organ === 'darm') { ctx.strokeStyle = col; ctx.lineWidth = 26; ctx.lineCap = 'round'; ctx.beginPath(); for (let k = 0; k < 5; k++) { ctx.lineTo(-80 + (k % 2) * 160, -50 + k * 25); } ctx.stroke(); }
    else if (organ === 'augen') { [-1, 1].forEach(sd => { ctx.fillStyle = '#fff'; ellipse(ctx, sd * 36, 0, 26, 18); ctx.fill(); ctx.fillStyle = col; circle(ctx, sd * 36 + Math.sin(lt) * 6, 0, 12); ctx.fill(); }); }
    else if (organ === 'knochen') { ctx.strokeStyle = '#f4ecd8'; ctx.lineWidth = 16; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(0, -200); ctx.lineTo(0, 200); for (let k = 0; k < 5; k++) { ctx.moveTo(-90, -150 + k * 40); ctx.quadraticCurveTo(0, -120 + k * 40, 90, -150 + k * 40); } ctx.stroke(); }
    else { ctx.globalAlpha = .55 + .25 * Math.sin(lt * 3); sil.call(null); ctx.restore(); ctx.save(); sil(); ctx.fillStyle = col; ctx.globalAlpha = .35 + .15 * Math.sin(lt * 3); ctx.fill(); }
    ctx.restore();
    if (organ === 'blut' || organ === 'herz') {   // Blutkörperchen fließen durch Arme und Beine
      ctx.fillStyle = '#ff4f6a';
      [[-190, -300, -190, 0], [190, -300, 190, 0], [-72, 80, -72, 380], [72, 80, 72, 380]].forEach(([x1, y1, x2, y2], j) => { for (let k = 0; k < 4; k++) { const p = ((lt * .5 + k / 4 + j * .13) % 1); circle(ctx, lerp(x1, x2, p), lerp(y1, y2, p), 10); ctx.fill(); } });
    }
    ctx.restore();
    return O[2];
  }

  // ---------- Teilchen-Gewimmel ----------
  function particle(ctx, art, x, y, r, lt, k, col) {
    if (art === 'viren') { ctx.strokeStyle = col; ctx.lineWidth = r * .14; for (let j = 0; j < 10; j++) { const a = j / 10 * TAU + lt * .3; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * r, y + Math.sin(a) * r); ctx.lineTo(x + Math.cos(a) * r * 1.4, y + Math.sin(a) * r * 1.4); ctx.stroke(); circle(ctx, x + Math.cos(a) * r * 1.45, y + Math.sin(a) * r * 1.45, r * .14); ctx.fillStyle = col; ctx.fill(); } circle(ctx, x, y, r); ctx.fillStyle = col; ctx.fill(); ctx.fillStyle = 'rgba(10,4,40,.25)'; circle(ctx, x - r * .25, y, r * .75); ctx.fill(); }
    else if (art === 'blut') { ctx.fillStyle = '#e8344f'; ellipse(ctx, x, y, r, r * .8, k + lt * .2); ctx.fill(); ctx.fillStyle = '#b81f3a'; ellipse(ctx, x, y, r * .5, r * .35, k + lt * .2); ctx.fill(); }
    else if (art === 'wasser') {   // Wassermolekül: blaues O, zwei kleine weiße H im Winkel nach unten
      const rot = Math.sin(lt * .8 + k) * .5; ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
      ctx.fillStyle = '#e9f4ff'; [-1, 1].forEach(sd => { const a = Math.PI / 2 + sd * .91; circle(ctx, Math.cos(a) * r * .78, Math.sin(a) * r * .78, r * .34); ctx.fill(); });
      ctx.fillStyle = '#3f9bff'; circle(ctx, 0, 0, r * .62); ctx.fill(); ctx.fillStyle = 'rgba(255,255,255,.25)'; circle(ctx, r * .18, -r * .2, r * .2); ctx.fill(); ctx.restore(); }
    else if (art === 'atome') body(ctx, x, y, r * .6, 'atom', lt, k);
    else if (art === 'sterne') { sparkle(ctx, x, y, r * 1.2, .9, k % 3 ? '#fff' : '#ffcf3f'); }
    else body(ctx, x, y, r, 'zelle', lt, k);
  }

  // ---------- Szenen ----------
  const T = {};
  T.planet = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d);
    const list = (sc.koerper && sc.koerper.length ? sc.koerper : [sc.objekt && BODIES[sc.objekt] ? sc.objekt : 'erde']).slice(0, 4).map(b => typeof b === 'string' ? { name: b } : b);
    const n = list.length, maxG = Math.max(...list.map(b => b.groesse || 1));
    const span = n === 1 ? 0 : n === 2 ? 520 : 720, maxR = n === 1 ? 300 : n === 2 ? 200 : 140;
    list.forEach((b, j) => {
      const x = n === 1 ? CX : CX - span / 2 + span * j / (n - 1), r = Math.max(26, maxR * Math.sqrt((b.groesse || 1) / maxG));
      const at = .15 + j * Math.min(.5, d * .5 / n), k = pop(lt, at, .55), y = CY + (1 - k) * -500;
      if (lt < at) return;
      body(ctx, x, y + Math.sin(lt * .8 + j) * 8, r * (.6 + .4 * k), b.name, lt, j + 1);
      popPill(ctx, b.text || b.label, x, CY + Math.max(r, 60) + 70, lt, at + .25, acc(j + 1), 38);
    });
    if (sc.text) popPill(ctx, sc.text, CX, 330, lt, Math.min(d * .55, 1.6), acc(0), 50);
  };
  T.objekt = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d);
    const k = pop(lt, .05, .5);
    ctx.save(); ctx.translate(CX, CY); ctx.scale(k, k); ctx.translate(-CX, -CY);
    if (BODIES[sc.objekt]) body(ctx, CX, CY, 260, sc.objekt, lt, sc.i + 1); else medal(ctx, CX, CY, 230, sc.objekt || '💡', acc(sc.i + 2), lt);
    ctx.restore();
    for (let j = 0; j < 5; j++) { const a = lt * .5 + j * TAU / 5; sparkle(ctx, CX + Math.cos(a) * 380, CY + Math.sin(a) * 380 * .55, 12 + 6 * Math.sin(lt * 3 + j), .8); }
    if (sc.text) popPill(ctx, sc.text, CX, CY + 400, lt, .35, acc(sc.i), 50);
  };
  T.zahl = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .04);
    const target = Number(sc.zahl) || 0, p = easeOut(clamp(lt / Math.min(1.6, d * .7)));
    const v = Math.round(target * p), str = v.toLocaleString('de-DE'), col = sc.farbcode || acc(sc.i);
    glow(ctx, CX, CY, 280, col, .35);
    ctx.lineWidth = 26; ctx.strokeStyle = 'rgba(255,255,255,.12)'; circle(ctx, CX, CY, 300); ctx.stroke();
    ctx.strokeStyle = col; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(CX, CY, 300, -Math.PI / 2, -Math.PI / 2 + TAU * p); ctx.stroke();
    ctx.font = '700 190px Poppins'; const w = ctx.measureText(str).width, fs = Math.min(190, 190 * 500 / Math.max(1, w));
    text(ctx, str, CX, CY - 10, fs, '#fff', '#000', 0, 'Poppins', 700);
    if (sc.objekt) emoji(ctx, sc.objekt, CX, CY - 200, 110, 0, clamp(lt / .3));
    popPill(ctx, sc.einheit, CX, CY + 130, lt, .5, col, 46);
    if (sc.text) popPill(ctx, sc.text, CX, 330, lt, .2, acc(sc.i + 3), 48);
  };
  T.jahr = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .04);
    const y0 = CY + 120, p = easeOut(clamp(lt / Math.min(1.4, d * .6)));
    ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.lineWidth = 8; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(-200, y0); ctx.lineTo(1280, y0); ctx.stroke();
    for (let k = -6; k <= 6; k++) { const x = CX + k * 160 - p * 160 * 3 + 480; ctx.fillStyle = k === 0 ? acc(sc.i) : 'rgba(255,255,255,.5)'; circle(ctx, x, y0, k === 0 ? 22 : 10); ctx.fill(); }
    const yr = String(sc.jahr || '');
    const num = /^-?\d+$/.test(yr) ? Math.round(Number(yr) * (0.9 + .1 * p)) : yr;
    text(ctx, String(num), CX, CY - 120, 200, '#fff', '#000', 0, 'Poppins', 700);
    if (sc.objekt) medal(ctx, CX, y0 + 210, 90, sc.objekt, acc(sc.i + 1), lt);
    if (sc.text) popPill(ctx, sc.text, CX, 360, lt, .3, acc(sc.i + 2), 48);
  };
  T.liste = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .03);
    const pts = (sc.punkte || []).slice(0, 4), n = Math.max(1, pts.length), gap = 170, y0 = CY - (n - 1) * gap / 2 + 40;
    if (sc.text) popPill(ctx, sc.text, CX, y0 - 190, lt, .05, acc(sc.i), 50);
    pts.forEach((pt, j) => {
      const at = .3 + j * Math.min(.6, (d - .6) / n), k = pop(lt, at, .45); if (lt < at) return;
      const y = y0 + j * gap, x = CX + (1 - k) * 600;
      ctx.save(); ctx.globalAlpha = clamp((lt - at) / .2);
      rrect(ctx, x - 400, y - 62, 800, 124, 62); ctx.fillStyle = 'rgba(255,255,255,.1)'; ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,.25)'; ctx.lineWidth = 3; ctx.stroke();
      circle(ctx, x - 338, y, 46); ctx.fillStyle = acc(j + 1); ctx.fill();
      const em = /\p{Extended_Pictographic}/u.test(pt) ? [...pt].find(c => /\p{Extended_Pictographic}/u.test(c)) : null, label = em ? pt.replace(em, '').trim() : pt;
      if (em) emoji(ctx, em, x - 338, y + 2, 54); else text(ctx, String(j + 1), x - 338, y + 3, 50, '#fff', '#000', 0, 'Poppins', 700);
      ctx.font = '700 50px Poppins'; const w = ctx.measureText(label).width, fs = Math.min(50, 50 * 620 / Math.max(1, w));
      text(ctx, label, x - 260, y + 3, fs, '#fff', '#000', 0, 'Poppins', 700, 'left');
      ctx.restore();
    });
  };
  T.vergleich = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .03);
    const L = sc.links || {}, Rr = sc.rechts || {}, a = Math.max(1e-9, Number(L.wert) || 1), b = Math.max(1e-9, Number(Rr.wert) || 1);
    const big = 195, ra = Math.max(34, big * Math.sqrt(a / Math.max(a, b))), rb = Math.max(34, big * Math.sqrt(b / Math.max(a, b)));
    const base = CY + 230;
    [[L, 300, ra, 0], [Rr, 780, rb, .45]].forEach(([o, x, r, at], j) => {
      const k = pop(lt, .1 + at, .5); if (lt < .1 + at) return;
      const y = base - r;
      ctx.save(); ctx.translate(x, base); ctx.scale(k, k); ctx.translate(-x, -base);
      if (BODIES[o.objekt]) body(ctx, x, y, r, o.objekt, lt, j + 3); else medal(ctx, x, y, r, o.objekt || (j ? '🔵' : '🔴'), acc(j ? 2 : 1), lt);
      ctx.restore();
      popPill(ctx, o.text, x, base + 90, lt, .3 + at, acc(j ? 2 : 1), 40, 440);
    });
    ctx.strokeStyle = 'rgba(255,255,255,.3)'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(60, base + 8); ctx.lineTo(1020, base + 8); ctx.stroke();
    if (sc.text) popPill(ctx, sc.text, CX, 330, lt, Math.min(1, d * .5), acc(sc.i + 4), 48);
  };
  function figScene(ctx, sc, lt, d, figs) {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .05); ground(ctx, sc);
    if (sc.objekt) { const k = pop(lt, .3, .5); ctx.save(); ctx.translate(820, 520); ctx.scale(k, k); if (BODIES[sc.objekt]) body(ctx, 0, 0, 120, sc.objekt, lt, 4); else medal(ctx, 0, 0, 110, sc.objekt, acc(sc.i + 1), lt); ctx.restore(); }
    figs.forEach(([x, s, f, seed], j) => { const k = pop(lt, j * .12, .45); ctx.save(); ctx.translate(x, 1160); ctx.scale(k, k); figure(ctx, 0, 0, s, f, lt, seed); ctx.restore(); });
    if (sc.text) popPill(ctx, sc.text, CX, 330, lt, .25, acc(sc.i), 50);
  }
  const figOf = (sc, extra = {}) => ({ ...(sc.figur || {}), gefuehl: sc.gefuehl, aktion: sc.aktion, ...extra });
  T.figur = (ctx, sc, lt, d) => figScene(ctx, sc, lt, d, [[sc.objekt ? 420 : CX, 640, figOf(sc), 1]]);
  T.zwei = (ctx, sc, lt, d) => { const z = sc.zweite || {}; figScene(ctx, { ...sc, objekt: null }, lt, d, [[330, 560, figOf(sc), 1], [760, 520, { farbe: z.farbe || 'blau', gefuehl: z.gefuehl || 'staunen', aktion: z.aktion || 'steht', name: z.name }, 2]]); };
  T.gruppe = (ctx, sc, lt, d) => {
    const n = clamp(Math.round(sc.anzahl || 5), 3, 7), cols = ['rot', 'blau', 'gelb', 'gruen', 'lila', 'navy', 'rot'];
    figScene(ctx, { ...sc, objekt: null }, lt, d, Array.from({ length: n }, (_, j) => [CX + (j - (n - 1) / 2) * (860 / n), 380 - Math.abs(j - (n - 1) / 2) * 20, { farbe: cols[j], gefuehl: sc.gefuehl, aktion: sc.aktion }, j + 1]));
  };
  T.koerper = (ctx, sc, lt, d) => {
    bg(ctx, { ...sc, ort: sc.ort || 'koerper' }, lt); camIn(ctx, lt, d, .07);
    const k = pop(lt, .05, .5); ctx.save(); ctx.translate(CX, CY + 230); ctx.scale(k, k);
    const name = bodyMap(ctx, 0, 0, .95, sc.organ || 'herz', lt, sc.farbcode || '#ff4f8b'); ctx.restore();
    popPill(ctx, sc.text || name, CX, 300, lt, .35, acc(1), 50);
  };
  T.teilchen = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .08);
    const art = sc.art || 'zellen', R = rng(17 + sc.i), col = sc.farbcode || acc(sc.i + 1);
    for (let k = 0; k < 22; k++) {
      const x0 = -80 + R() * 1240, y0 = 180 + R() * 1250, r = 28 + R() * 44, sp = .3 + R() * .5;
      const x = x0 + Math.sin(lt * sp + k) * 40, y = y0 + Math.cos(lt * sp * .8 + k * 2) * 30;
      if (Math.hypot(x - CX, y - CY) < 280) continue;
      ctx.globalAlpha = .55; particle(ctx, art, x, y, r, lt, k, col); ctx.globalAlpha = 1;
    }
    const k = pop(lt, .15, .5); ctx.save(); ctx.translate(CX, CY); ctx.scale(k, k);
    glow(ctx, 0, 0, 170, col, .5); particle(ctx, art, 0, 0, 150, lt, 0, col); ctx.restore();
    ctx.strokeStyle = 'rgba(255,255,255,.6)'; ctx.lineWidth = 5; ctx.setLineDash([14, 14]); circle(ctx, CX, CY, 230 + 6 * Math.sin(lt * 3)); ctx.stroke(); ctx.setLineDash([]);
    popPill(ctx, sc.text, CX, CY + 330, lt, .4, acc(sc.i), 48);
  };
  T.karte = (ctx, sc, lt, d) => {   // Erdkugel mit Stecknadel
    bg(ctx, { ...sc, ort: 'erde' }, lt); camIn(ctx, lt, d, .06);
    const k = pop(lt, .05, .5); body(ctx, CX, CY, 330 * (.7 + .3 * k), 'erde', lt * 4, 2);
    const at = .45, q = clamp((lt - at) / .35), px = CX + 90, py = CY - 80 - (1 - easeOut(q)) * 400;
    if (lt > at) {
      ctx.strokeStyle = acc(1); ctx.lineWidth = 5; circle(ctx, CX + 90, CY - 80 + 8, 20 + 60 * ((lt - at) % 1.2)); ctx.globalAlpha = 1 - ((lt - at) % 1.2) / 1.2; ctx.stroke(); ctx.globalAlpha = 1;
      ctx.fillStyle = acc(1); ctx.beginPath(); ctx.moveTo(px, py + 10); ctx.arc(px, py - 60, 42, Math.PI * .8, Math.PI * .2, false); ctx.closePath(); ctx.fill();
      ctx.fillStyle = '#fff'; circle(ctx, px, py - 62, 16); ctx.fill();
      if (sc.objekt) emoji(ctx, sc.objekt, px + 110, py - 90, 90);
    }
    popPill(ctx, sc.text, CX, CY + 430, lt, .6, acc(sc.i + 2), 48);
  };
  T.raetsel = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .05);
    for (let j = 0; j < 3; j++) { const p = ((lt * .6 + j / 3) % 1); ctx.globalAlpha = 1 - p; ctx.strokeStyle = acc(sc.i); ctx.lineWidth = 8; circle(ctx, CX, CY, 200 + p * 320); ctx.stroke(); }
    ctx.globalAlpha = 1; const k = pop(lt, .05, .5);
    ctx.save(); ctx.translate(CX, CY); ctx.scale(k, k); medal(ctx, 0, 0, 200, sc.objekt || null, acc(sc.i + 3), lt); if (!sc.objekt) text(ctx, '?', 0, 12, 260, '#fff', '#000', 0, 'Poppins', 700); ctx.restore();
    popPill(ctx, sc.text, CX, CY + 360, lt, .35, acc(sc.i + 1), 48);
  };
  T.welle = (ctx, sc, lt, d) => {   // Aufprall oder Ausbreitung: Ringe laufen nach außen
    bg(ctx, sc, lt); camIn(ctx, lt, d, .04);
    const hit = Math.min(.6, d * .3), [sx, sy] = lt > hit && lt < hit + .5 ? shake(lt, 14 * (1 - (lt - hit) / .5)) : [0, 0];
    ctx.save(); ctx.translate(sx, sy);
    for (let j = 0; j < 5; j++) { const p = clamp((lt - hit - j * .18) / 1.6); if (p <= 0 || p >= 1) continue; ctx.globalAlpha = 1 - p; ctx.strokeStyle = j % 2 ? '#fff' : acc(sc.i + 1); ctx.lineWidth = 22 * (1 - p) + 4; circle(ctx, CX, CY, 120 + p * 700); ctx.stroke(); }
    ctx.globalAlpha = 1; const k = lt < hit ? .4 + .6 * easeIn(lt / hit) : 1 + .15 * Math.exp(-(lt - hit) * 6);
    ctx.translate(CX, CY); ctx.scale(k, k); if (BODIES[sc.objekt]) body(ctx, 0, 0, 170, sc.objekt, lt, 5); else medal(ctx, 0, 0, 170, sc.objekt || '💥', acc(sc.i), lt);
    ctx.restore();
    popPill(ctx, sc.text, CX, CY + 380, lt, hit + .2, acc(sc.i + 2), 48);
  };
  T.skala = (ctx, sc, lt, d) => {   // Größenordnungen: Kreise ineinander, die Kamera zoomt heraus
    bg(ctx, sc, lt);
    const pts = (sc.punkte || ['🧍', '🏙️', '🌍', '☀️']).slice(0, 5), n = pts.length, F = 3.2;
    const step = Math.max(.6, (d - .4) / n), p = clamp(lt / step - .2, 0, n - 1);
    const z = Math.pow(F, -p) * 1.0;
    pts.forEach((pt, j) => {
      const r = 110 * Math.pow(F, j) * z; if (r < 8 || r > 2600) return;
      ctx.globalAlpha = clamp((r - 8) / 30); ctx.strokeStyle = acc(j + 1); ctx.lineWidth = 6; circle(ctx, CX, CY, r); ctx.stroke();
      ctx.fillStyle = acc(j + 1) + '22'; ctx.fill();
      const em = [...pt].find(c => /\p{Extended_Pictographic}/u.test(c)), label = em ? pt.replace(em, '').trim() : pt;
      if (em && r > 40) emoji(ctx, em, CX, CY - r + Math.min(r * .5, 120), Math.min(160, r * .7));
      if (label && r > 120 && r < 1400) pill(ctx, label, CX, CY + r - 70, acc(j + 1), 38, 1, 600);
    });
    ctx.globalAlpha = 1;
    if (sc.text) popPill(ctx, sc.text, CX, 300, lt, .2, acc(sc.i), 48);
  };
  T.titel = (ctx, sc, lt, d) => {
    bg(ctx, sc, lt); camIn(ctx, lt, d, .05);
    body(ctx, CX + 250, CY - 300, 160, sc.objekt && BODIES[sc.objekt] ? sc.objekt : 'saturn', lt, 7);
    const k = pop(lt, .1, .5); ctx.save(); ctx.translate(CX, CY); ctx.scale(k, k);
    fitText(ctx, (sc.text || sc.serie || '').toUpperCase(), 0, 0, 110, 900, '#fff', '#000', 0); ctx.restore();
    ctx.save(); ctx.translate(CX - 200, 1160); figure(ctx, 0, 0, 480, figOf(sc, { aktion: 'zeigt', gefuehl: 'freude' }), lt, 3); ctx.restore();
  };
  // Szenen der anderen Welten, die es hier nicht eigens gibt
  T.akte = (ctx, sc, lt, d) => T.liste(ctx, { ...sc, punkte: sc.punkte || [] }, lt, d);
  T.horror = (ctx, sc, lt, d) => T.figur(ctx, { ...sc, gefuehl: sc.gefuehl || 'angst' }, lt, d);
  T.monster = T.horror;
  T.modell = T.objekt;
  T.firma = T.figur;

  return { draw: (ctx, sc, lt, d) => (T[sc.typ] || T.figur)(ctx, sc, lt, d), types: new Set(Object.keys(T)), bodies: Object.keys(BODIES) };
})();
window.FL = FL;
