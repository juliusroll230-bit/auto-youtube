// ---------- Blockwelt: Horror-Shorts im Look eines Bauklotz-Spiels (three.js, MIT, siehe vendor/LICENSE-three.txt) ----------
// Eigene Blockfiguren (Würfelkopf, Kastenkörper) in einer Spielwelt aus Klötzen, Nachtlicht, Taschenlampe, Nebel.
// Keine Marken, Logos oder Figuren anderer Spiele: alles hier ist aus einfachen Kästen selbst gebaut.
// Aktiv, wenn das Skript oben "welt": "block" hat. Szenen figur, zwei, gruppe, horror, monster, objekt, raetsel
// werden dann in 3D gezeichnet, alle anderen Typen bleiben 2D. Zusatzfeld je Szene: "chat" (Spiel-Chat oben links).
// Seit 04.12.2026: Szene "modell" (3D-Modell aus modelle.js oder eigenen Teilen, mit Bewegung) und Sprechblasen ("rede"),
// wenn eine Figur selbst spricht (Segment mit "sagt": "held" oder "zweite", eigene Stimme im Ton).
// Ohne WebGL bleibt B3 = null und alles läuft wie bisher als Strichmännchen.
const B3 = (() => {
  if (!window.THREE || PLAN.welt !== 'block') return null;
  if (THREE.ColorManagement) THREE.ColorManagement.legacyMode = false;
  const RW = W, RH = H;
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); } catch (e) { return null; }
  renderer.setPixelRatio(1); renderer.setSize(RW, RH, false);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputEncoding = THREE.sRGBEncoding; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.35;

  const TYPES3 = new Set(['figur', 'zwei', 'gruppe', 'horror', 'monster', 'objekt', 'raetsel', 'modell']);
  const MATS = {};
  const mat = (c, o = {}) => { const k = c + JSON.stringify(o); return MATS[k] || (MATS[k] = new THREE.MeshStandardMaterial({ color: c, roughness: .75, metalness: 0, ...o })); };
  const box = (w, h, d, c, o) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), typeof c === 'string' ? mat(c, o) : c); m.castShadow = m.receiveShadow = true; return m; };
  const at = (m, x, y, z) => { m.position.set(x, y, z); return m; };
  const R = seed => () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; t.magFilter = THREE.NearestFilter; return t; }
  // Klötzchen-Muster für Böden und Wände (leichte Fugen, wie gebaute Platten)
  function tileTex(col, line, n = 8) { const t = canvasTex(256, 256, (g, w, h) => { g.fillStyle = col; g.fillRect(0, 0, w, h); g.strokeStyle = line; g.lineWidth = 6; for (let k = 0; k <= 4; k++) { g.beginPath(); g.moveTo(k * 64, 0); g.lineTo(k * 64, h); g.stroke(); g.beginPath(); g.moveTo(0, k * 64); g.lineTo(w, k * 64); g.stroke(); } }); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(n, n); t.magFilter = THREE.LinearFilter; return t; }


  // Pixel-Boden für den Kino-Look (Idee aus Julius' Paket claude-animation-skills, MIT: Klötzchen-Texturen selbst erzeugt):
  // 16x16 Felder in leicht wechselnden Tönen statt Fugen-Raster, wirkt wie echter Boden aus Blöcken statt wie ein Spielbrett.
  function pixTex(col, n) { const base = new THREE.Color(col), rr = R(77); const t = canvasTex(64, 64, (g) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const v = (rr() - .5) * (COMIC ? .07 : .16), c = base.clone().offsetHSL((rr() - .5) * .025, (rr() - .5) * .08, v); g.fillStyle = '#' + c.getHexString(); g.fillRect(x * 4, y * 4, 4, 4); } }); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(n, n); t.anisotropy = 8; return t; }
  // Grasbüschel und kleine Blumen um die Figur (nur Kino-Look, Tag, Wiese): der Boden bekommt Tiefe und fängt das Gegenlicht
  function kinoTufts(scene, col) { const rr = R(91), c = new THREE.Color(col), geo = new THREE.BoxGeometry(1, 1, 1);
    const grass = new THREE.MeshStandardMaterial({ color: c.clone().offsetHSL(0, .05, .06), roughness: .9 }), dark = new THREE.MeshStandardMaterial({ color: c.clone().offsetHSL(0, 0, -.08), roughness: 1 });
    const flowers = ['#ffe14d', '#ffffff', '#ff7aa8', '#9fd0ff'].map(f => new THREE.MeshStandardMaterial({ color: f, roughness: .6 }));
    for (let k = 0; k < 150; k++) { const x = (rr() - .5) * 50, z = -34 + rr() * 32; if (Math.abs(x) < 4 && z > -6) continue;
      const mat = rr() > .5 ? grass : dark;   // Büschel aus 3 kurzen Halmen, flach und breit statt Stäbchen
      for (let j = 0; j < 3; j++) { const h = .15 + rr() * .3, m = new THREE.Mesh(geo, mat); m.scale.set(.2, h, .2); m.position.set(x + (rr() - .5) * .5, h / 2, z + (rr() - .5) * .5); m.rotation.y = rr() * 3; scene.add(m); }
      if (rr() > .7) { const fl = new THREE.Mesh(geo, flowers[Math.floor(rr() * 4)]); fl.scale.set(.24, .18, .24); fl.position.set(x, .42, z); scene.add(fl); } } }

  // ---------- Gemalte Welt für die „Wahre Geschichte“ (seit 12.12.2026, Julius: 3D-Technik-Shorts nachbauen, Vorbild Segment Zero) ----------
  // Nur die Art übernommen (gemalter Boden mit Erde und Gras, viele kleine Dinge im Bild, runde Bäume, schlanke Figuren mit Kleidung),
  // alles selbst mit three.js gezeichnet, keine fremden Bilder, Figuren oder Texturen.
  function paintTex(base, dirt, seed = 7) {
    const rr = R(seed), b = new THREE.Color(base), dt = new THREE.Color(dirt);
    const t = canvasTex(1024, 1024, (g, w, h) => {
      g.fillStyle = '#' + b.getHexString(); g.fillRect(0, 0, w, h);
      for (let i = 0; i < 70; i++) {   // große Flecken: Erde und hellere Wiese, weich gemalt
        const x = rr() * w, y = rr() * h, r = 40 + rr() * 150, c = (rr() > .55 ? dt : b).clone().offsetHSL((rr() - .5) * .03, (rr() - .5) * .12, (rr() - .5) * .16);
        const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},.55)`); q.addColorStop(1, `rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},0)`);
        g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2);
      }
      for (let i = 0; i < 2600; i++) {   // Pinselstriche: kurze Halme und Erdkrumen in drei Tönen
        const x = rr() * w, y = rr() * h, a = (rr() - .5) * 1.2 - Math.PI / 2, l = 5 + rr() * 10, c = (rr() > .85 ? dt : b).clone().offsetHSL((rr() - .5) * .03, -.05, (rr() - .5) * .14);
        g.strokeStyle = '#' + c.getHexString(); g.lineWidth = 1.5 + rr() * 2; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
      }
      for (let i = 0; i < 260; i++) { const x = rr() * w, y = rr() * h, r = 2 + rr() * 6, c = new THREE.Color('#9a8f80').offsetHSL(0, 0, (rr() - .5) * .3); g.fillStyle = '#' + c.getHexString(); g.beginPath(); g.ellipse(x, y, r, r * .7, rr() * 3, 0, 7); g.fill(); }
    });
    t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(40, 40); t.anisotropy = 8; return t;
  }
  // Stoff wie gemalt (Wahre Geschichte, 12.12.2026, Julius: „die Figuren an den Stil anpassen“): Grundfarbe etwas gedämpft,
  // darauf weiche Pinselstriche in helleren und dunkleren Tönen und ein paar Falten, damit Jacke und Hose zur gemalten Welt passen
  const CLOTH = {};
  function cloth(col, o = {}) {
    const k = col + (o.fold ? 'f' : ''); if (CLOTH[k]) return CLOTH[k];
    const hsl = new THREE.Color(col).getHSL({}), b = new THREE.Color(col).offsetHSL(0, -.16, hsl.l < .3 ? .07 : -.03), rr = R(col.length * 13 + 3);   // dunkle Hosen etwas heller, sonst wirken sie im Comic-Licht schwarz
    const t = canvasTex(256, 256, (g, w, h) => {
      g.fillStyle = '#' + b.getHexString(); g.fillRect(0, 0, w, h);
      for (let i = 0; i < 26; i++) { const x = rr() * w, y = rr() * h, r = 30 + rr() * 60, c = b.clone().offsetHSL(0, (rr() - .5) * .08, (rr() - .5) * .1);
        const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},.5)`); q.addColorStop(1, `rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},0)`); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); }
      for (let i = 0; i < 420; i++) { const x = rr() * w, y = rr() * h, a = Math.PI / 2 + (rr() - .5) * .5, l = 6 + rr() * 16, c = b.clone().offsetHSL(0, -.03, (rr() - .5) * .11);
        g.strokeStyle = '#' + c.getHexString(); g.globalAlpha = .55; g.lineWidth = 2 + rr() * 3; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
      g.globalAlpha = .28; g.strokeStyle = '#' + b.clone().offsetHSL(0, 0, -.2).getHexString(); g.lineWidth = 4;   // Falten
      for (let i = 0; i < (o.fold ? 9 : 4); i++) { const x = rr() * w, y = rr() * h * .8; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + (rr() - .5) * 30, y + 30, x + (rr() - .5) * 20, y + 50 + rr() * 30); g.stroke(); }
      g.globalAlpha = 1;
    });
    t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
    return (CLOTH[k] = new THREE.MeshStandardMaterial({ color: '#ffffff', map: t, roughness: .95 }));
  }
  function szProps(scene, ort, night) {
    const rr = R(ort.length * 31 + 5), keep = (x, z) => Math.abs(x) < 3.2 && z > -4 && z < 9;   // Platz für die Figuren lassen
    const rockM = ['#8d8a84', '#a39d92', '#7a746c', '#b3a58e'].map(c => mat(c, { flatShading: true, roughness: 1 }));
    for (let k = 0; k < 46; k++) {   // Steine in allen Größen
      const x = (rr() - .5) * 34, z = 10 - rr() * 46; if (keep(x, z)) continue;
      const r = .18 + rr() * rr() * 1.1, m = new THREE.Mesh(new THREE.DodecahedronGeometry(r, 0), rockM[k % 4]); m.scale.y = .55 + rr() * .3; m.rotation.set(rr(), rr() * 6, rr()); at(m, x, r * .3, z); m.castShadow = m.receiveShadow = true; scene.add(m);
    }
    const grassM = ['#4f8f2f', '#6aa83a', '#3f7a2a'].map(c => mat(night ? '#2c4a2a' : c, { roughness: 1 }));
    const blade = new THREE.ConeGeometry(.07, 1, 4);
    for (let k = 0; k < 90; k++) {   // Grasbüschel aus schmalen Spitzen
      const x = (rr() - .5) * 30, z = 9 - rr() * 40; if (keep(x, z)) continue;
      const tuft = new THREE.Group(); for (let j = 0; j < 6; j++) { const b = new THREE.Mesh(blade, grassM[j % 3]); const hh = .45 + rr() * .7; b.scale.set(1, hh, 1); b.rotation.set((rr() - .5) * .7, 0, (rr() - .5) * .7); at(b, (rr() - .5) * .35, hh / 2, (rr() - .5) * .35); tuft.add(b); }
      at(tuft, x, 0, z); scene.add(tuft);
    }
    if (!night) { const petal = ['#e8443a', '#f2c230', '#ffffff', '#e86aa0'];   // Blumen
      for (let k = 0; k < 40; k++) { const x = (rr() - .5) * 30, z = 8 - rr() * 36; if (keep(x, z)) continue; const st = new THREE.Mesh(new THREE.CylinderGeometry(.025, .025, .5, 4), grassM[0]); at(st, x, .25, z); scene.add(st); const fl = new THREE.Mesh(new THREE.SphereGeometry(.12, 8, 6), mat(petal[k % 4])); at(fl, x, .52, z); scene.add(fl); } }
    const wood = mat('#7a5634', { roughness: 1 });
    for (let k = 0; k < 7; k++) {   // alter Holzzaun im Hintergrund
      const x = -14 + k * 3.2 + (rr() - .5), z = -16 - rr() * 1.5, post = new THREE.Mesh(new THREE.CylinderGeometry(.16, .2, 2.2, 6), wood); post.rotation.z = (rr() - .5) * .25; at(post, x, 1.1, z); post.castShadow = true; scene.add(post);
      if (k < 6) { const rail = new THREE.Mesh(new THREE.BoxGeometry(3.3, .18, .14), wood); rail.rotation.z = (rr() - .5) * .12; at(rail, x + 1.6, 1.5 - rr() * .3, z); rail.castShadow = true; scene.add(rail); }
    }
    const crownC = night ? ['#1f3d22', '#24452a'] : ['#3f8f3a', '#56a843', '#2f7a34'];
    for (let k = 0; k < 16; k++) {   // runde, gemalte Bäume statt Klötze
      const x = (rr() - .5) * 70, z = -20 - rr() * 45; if (Math.abs(x) < 4 && z > -26) continue;
      const h = 3 + rr() * 3, tr = new THREE.Mesh(new THREE.CylinderGeometry(.25, .4, h, 7), wood); at(tr, x, h / 2, z); tr.castShadow = true; scene.add(tr);
      for (let j = 0; j < 3; j++) { const cr = new THREE.Mesh(new THREE.IcosahedronGeometry(1.6 + rr() * 1.2, 1), mat(crownC[(k + j) % crownC.length], { flatShading: true, roughness: 1 })); at(cr, x + (rr() - .5) * 1.6, h + .8 + j * .9, z + (rr() - .5) * 1.2); cr.castShadow = true; scene.add(cr); }
    }
  }
  // ---------- Kino-Look (Test ab 06.12.2026, Julius: „so müssen unsere Videos immer aussehen“) ----------
  // Goldener Himmel mit Sonne (nachts Mond und Sterne), Berge im Dunst, warmes Gegenlicht mit langen Schatten,
  // Staub im Licht, Lichtstrahl durchs Fenster, Filmfarben, Vignette, Körnung und ruhige Kamerabögen.
  // Alles selbst gebaut mit three.js (keine fremden Bilder). Aktiv, wenn der Plan "kino": "kino" hat (nie bei langen Videos).
  // Stil-Test (seit 06.12.2026, Julius: „zu jedem Stil ein Testvideo, dann sehen wir, welcher am besten läuft“). Ideen aus seinen Paketen
  // (cinematic-3d-video: Looks „Neon night“ und „Bright minimal“, claude-3d-animated-shorts: Tinten-Umrisse auf 3D, claude-animation-skills:
  // „low-poly“ im Stil alter Konsolen), alle MIT, nur die Idee, alles selbst gebaut. Feld "kino" im Plan trägt den Stil.
  const STILE = ['normal', 'kino', 'neon', 'comic', 'retro', 'hell'];
  const STIL = !WIDE && STILE.includes(PLAN.kino) ? PLAN.kino : 'normal';
  const KINO = STIL === 'kino' || STIL === 'neon' || STIL === 'comic';
  const ROUND = PLAN.kopf === 'rund';   // Figuren mit großem weißem Rundkopf (Format „Wahre Geschichte“)
  const NEON = STIL === 'neon', COMIC = STIL === 'comic', RETRO = STIL === 'retro', HELL = STIL === 'hell';
  const ASKS = !WIDE && (PLAN.halten === 'frage' || PLAN.halten === 'beides') && !!PLAN.frage;   // main.js zeigt dann oben die Titel-Frage
  const khash = (x, z) => { const h = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return h - Math.floor(h); };
  const knoise = (x, z) => { const xi = Math.floor(x), zi = Math.floor(z), xf = x - xi, zf = z - zi, u = xf * xf * (3 - 2 * xf), v = zf * zf * (3 - 2 * zf);
    const a = khash(xi, zi), b = khash(xi + 1, zi), c = khash(xi, zi + 1), d = khash(xi + 1, zi + 1); return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; };
  const kridge = (x, z) => { let s = 0, a = .55, f = 1; for (let i = 0; i < 5; i++) { const n = 1 - Math.abs(knoise(x * f, z * f) * 2 - 1); s += a * n * n; f *= 2.1; a *= .5; } return s; };
  const ksmooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  const SUN_DAY = new THREE.Vector3(-.26, .14, -.955).normalize(), MOON = new THREE.Vector3(.16, .2, -.97).normalize();
  const GLOW = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.3, 'rgba(255,255,255,.35)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const MIST = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'), rr = R(5); for (let i = 0; i < 12; i++) { const x = 128 + (rr() - .5) * 120, y = 128 + (rr() - .5) * 60, r = 40 + rr() * 60, q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, 'rgba(255,255,255,.25)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, 256, 256); } return new THREE.CanvasTexture(c); })();
  const GRAIN = KINO ? [0, 1, 2].map(i => { const c = document.createElement('canvas'); c.width = 270; c.height = 480; const g = c.getContext('2d'), d = g.createImageData(270, 480), rr = R(31 + i * 7); for (let j = 0; j < d.data.length; j += 4) { const v = 128 + (rr() - .5) * 255; d.data[j] = d.data[j + 1] = d.data[j + 2] = v; d.data[j + 3] = 255; } g.putImageData(d, 0, 0); return c; }) : [];
  function kinoSky(scene, world, night, ort) {
    const dir = night ? MOON : SUN_DAY;
    const hor = NEON ? new THREE.Color().setRGB(.26, .05, .24) : COMIC && !night ? new THREE.Color().setRGB(.86, .86, .8) : night ? new THREE.Color().setRGB(.05, .07, .16) : new THREE.Color().setRGB(1.0, .64, .38);
    const sky = new THREE.Mesh(new THREE.SphereGeometry(700, 40, 20), new THREE.ShaderMaterial({
      uniforms: { dir: { value: dir }, night: { value: night ? 1 : 0 }, neon: { value: NEON ? 1 : 0 }, comic: { value: COMIC && !night ? 1 : 0 } }, side: THREE.BackSide, depthWrite: false, fog: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `uniform vec3 dir; uniform float night; uniform float neon; uniform float comic; varying vec3 vD;
        float h3(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
        void main(){ vec3 d=normalize(vD); float h=d.y;
          vec3 zen=mix(vec3(.025,.11,.42), vec3(.006,.01,.04), night), mid=mix(vec3(.36,.50,.90), vec3(.02,.035,.10), night), hor=mix(vec3(1.25,.74,.40), vec3(.06,.08,.18), night);
          hor=mix(hor, vec3(.62,.10,.48), neon); mid=mix(mid, vec3(.10,.03,.22), neon); zen=mix(zen, vec3(.01,.02,.08), neon);
          hor=mix(hor, vec3(1.05,.93,.72), comic); mid=mix(mid, vec3(.30,.66,1.), comic); zen=mix(zen, vec3(.05,.38,.86), comic);
          vec3 col=mix(hor, mid, smoothstep(.0,.07,h)); col=mix(col, zen, smoothstep(.05,.28,h));
          float s=max(dot(d,dir),0.);
          col += (1.-night)*(vec3(1.,.5,.22)*pow(s,6.)*.45 + vec3(1.,.8,.5)*pow(s,90.)*2. + vec3(1.,.95,.85)*smoothstep(.9986,.9991,s)*12.);
          col += night*(vec3(.35,.45,.8)*pow(s,40.)*.5 + vec3(.95,.97,1.)*smoothstep(.9990,.9993,s)*3.);
          vec3 p=d*160.; vec3 c=floor(p); float st=step(.9965,h3(c))*smoothstep(.45,.0,length(fract(p)-.5))*smoothstep(.02,.2,h);
          col += night*st*vec3(1.3);
          if(h<0.) col=mix(col, hor*.6, smoothstep(0.,-.12,h));
          gl_FragColor=vec4(col,1.);
          #include <tonemapping_fragment>
          #include <encodings_fragment>
        }`
    }));
    sky.renderOrder = -10; scene.add(sky);
    scene.background = null;
    scene.fog = new THREE.Fog(hor, night ? 22 : COMIC ? 140 : 40, night ? 260 : COMIC ? 900 : 420);   // Comic: Boden bleibt bis hinten satt grün
    // Boden bis zum Horizont, dann Bergketten (Stadt: Häuser-Silhouette) in Schichten, je weiter weg, desto heller im Dunst
    const gnd = new THREE.Mesh(new THREE.CircleGeometry(700, 48), new THREE.MeshStandardMaterial({ color: night ? '#141a22' : ({ stadt: '#6a6258', strasse: '#5a5450', wueste: '#d9b46a', strand: '#e4cc8a', meer: '#2d6e96' }[ort] || (COMIC ? '#2c7a1e' : '#6f9a45')), roughness: 1 }));
    gnd.rotation.x = -Math.PI / 2; gnd.position.y = -.06; gnd.receiveShadow = true; scene.add(gnd);
    const urban = ['stadt', 'strasse', 'nacht', 'spukhaus', 'schule', 'buero'].includes(ort);
    const tint = (c, k) => new THREE.Color().setRGB(c[0], c[1], c[2]).lerp(hor, k);
    const layers = night
      ? [[560, 30, 90, [.035, .045, .11], .35], [430, 18, 55, [.02, .028, .07], .2], [320, 6, 30, [.012, .016, .04], .1]]
      : COMIC ? [[560, 26, 70, [.16, .34, .72], .12], [430, 16, 44, [.05, .24, .36], .06], [320, 6, 24, [.07, .26, .05], .02]]   // Comic: flache Hügel in klaren Farben
      : [[560, 26, 75, [.42, .46, .66], .55], [430, 16, 48, [.26, .32, .48], .35], [320, 6, 30, [.14, .20, .26], .18]];
    layers.forEach(([rad, h0, h1, c, mist], li) => {
      const N = 720, pos = new Float32Array((N + 1) * 6), col = new Float32Array((N + 1) * 6), idx = [];
      const top = tint(c, 0), base = COMIC && !night ? tint(c, 0).multiplyScalar(.8) : tint(c, .2 + mist * 1.2), seed = li * 13.7 + ort.length;
      let step = 0, stepH = 0;
      for (let k = 0; k <= N; k++) {
        const a = k / N * Math.PI * 2, x = Math.cos(a), z = Math.sin(a);
        let h;
        if (urban && li === 2) { if (k >= step) { step = k + 3 + Math.floor(khash(k, seed) * 9); stepH = h0 + Math.pow(khash(seed, k), 2.2) * (h1 - h0); } h = stepH; }
        else { const u = a * 9 + seed; h = h0 + (h1 - h0) * clamp(Math.pow(kridge(u, seed * .7), 1.6) * 1.15); }
        pos.set([x * rad, -4, z * rad, x * rad, h, z * rad], k * 6);
        col.set([base.r, base.g, base.b, top.r, top.g, top.b], k * 6);
        if (k < N) { const b = k * 2; idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); }
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setIndex(idx);
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, side: THREE.DoubleSide, depthWrite: true })); m.renderOrder = -5 + li; scene.add(m);
      if (COMIC && !night) {   // schwarze Kammlinie: gleiche Kette etwas höher und dahinter, schaut oben als Tintenstrich raus
        const ip = pos.slice(), th = rad / 260; for (let k = 0; k <= N; k++) { const f = (rad + 3) / rad; ip[k * 6] *= f; ip[k * 6 + 2] *= f; ip[k * 6 + 3] *= f; ip[k * 6 + 5] *= f; ip[k * 6 + 4] += th; }
        const ig = new THREE.BufferGeometry(); ig.setAttribute('position', new THREE.BufferAttribute(ip, 3)); ig.setIndex(idx);
        const im = new THREE.Mesh(ig, new THREE.MeshBasicMaterial({ color: '#15161c', fog: false, side: THREE.DoubleSide })); im.renderOrder = -5 + li; scene.add(im);
      }
    });
    // Dunst direkt über dem Horizont (verbindet Boden und Berge)
    const haze = new THREE.Mesh(new THREE.CylinderGeometry(300, 300, 40, 64, 1, true), new THREE.ShaderMaterial({ uniforms: { c: { value: hor }, k: { value: COMIC ? 0 : .85 } }, transparent: true, depthWrite: false, side: THREE.BackSide, fog: false,
      vertexShader: 'varying float vY; void main(){ vY = position.y; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'uniform vec3 c; uniform float k; varying float vY; void main(){ gl_FragColor = vec4(c, (1. - smoothstep(-20., 6., vY)) * k); \n#include <tonemapping_fragment>\n#include <encodings_fragment>\n}' }));
    haze.position.y = 0; haze.renderOrder = -2; scene.add(haze);
    if (COMIC && !night) {   // Comic: dicke Block-Wolken am Himmel (bekommen wie alles eine schwarze Kontur)
      const cw = new THREE.MeshToonMaterial({ color: '#ffffff', gradientMap: TOON_GRAD, emissive: '#c8dcff', emissiveIntensity: .55, fog: false }), cr = R(ort.length * 7 + 3);
      for (let k = 0; k < 11; k++) { const g = new THREE.Group(), a = -Math.PI / 2 + (k / 10 - .5) * 2.6 + (cr() - .5) * .2, r = 200 + cr() * 80, n = 3 + Math.floor(cr() * 3);
        // Haufenwolke aus Blöcken: breite Basis, darauf 1 bis 2 kleinere Blöcke (liest sich als Wolke, nicht als Brett)
        if (ROUND) {   // gemalte Welt: weiche, runde Haufenwolken statt Blöcke (passt zu Bäumen und Steinen)
          for (let j = 0; j < n + 2; j++) { const r0 = 6 + cr() * 5, b = new THREE.Mesh(new THREE.SphereGeometry(r0, 16, 12), cw); b.scale.y = .7; b.position.set((j - (n + 1) / 2) * 8, (j % 2) * 3 + cr() * 2, cr() * 3); g.add(b); }
          const top = new THREE.Mesh(new THREE.SphereGeometry(9 + cr() * 3, 16, 12), cw); top.position.set((cr() - .5) * 8, 6, 1); g.add(top);
        } else {
        for (let j = 0; j < n; j++) { const w = 16 + cr() * 14, b = new THREE.Mesh(new THREE.BoxGeometry(w, 7 + cr() * 3, 10), cw); b.position.set((j - (n - 1) / 2) * 13, 0, cr() * 3); g.add(b); }
        for (let j = 0; j < n - 1; j++) { const w = 12 + cr() * 8, b = new THREE.Mesh(new THREE.BoxGeometry(w, 6 + cr() * 4, 9), cw); b.position.set((j - (n - 2) / 2) * 13 + (cr() - .5) * 5, 6 + cr() * 2, 1); g.add(b); }
        }
        g.position.set(Math.cos(a) * r, 16 + cr() * 16, Math.sin(a) * r); g.lookAt(0, g.position.y, 0); scene.add(g); }
    }
    // Licht: Sonne tief von hinten (Gegenlicht, lange Schatten), Himmel, Aufhelllicht von vorn
    const key = new THREE.DirectionalLight(night ? '#9fb6ff' : COMIC ? '#fff0d2' : '#ffb27a', night ? 1.15 : COMIC ? 1.7 : 2.7);   // Comic: helles, fast weißes Sonnenlicht, damit Farben satt bleiben key.position.copy(dir).multiplyScalar(60); key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -30, right: 30, top: 30, bottom: -30, far: 200 }); key.shadow.bias = -.0005; key.shadow.normalBias = .04; scene.add(key, key.target);
    scene.add(new THREE.HemisphereLight(night ? '#5a6fb8' : '#9db5ea', night ? '#1a1626' : '#6b5038', night ? .75 : .65));
    const fill = new THREE.DirectionalLight(night ? '#8090c8' : '#ffe2c8', night ? .3 : .6); fill.position.set(6, 10, 30); scene.add(fill);
    world.sunDir = dir; world.kinoNight = night;
    // Luft: Staub im Gegenlicht (Tag) oder Bodennebel (Nacht)
    world.motes = []; const rr = R(ort.length * 31 + 7);
    if (!night && !COMIC) for (let k = 0; k < 70; k++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: '#ffd9a0', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: .5 })); const sz = .06 + rr() * .12; sp.scale.set(sz, sz, 1); scene.add(sp); world.motes.push({ sp, x: (rr() - .5) * 18, y: .5 + rr() * 8, z: -10 + rr() * 18, ph: rr() * 6, sp2: .3 + rr() * .6 }); }
    else for (let k = 0; k < 16; k++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: MIST, color: '#8ea0d8', transparent: true, depthWrite: false, opacity: .35 })); const sz = 14 + rr() * 16; sp.scale.set(sz * 1.8, sz * .5, 1); scene.add(sp); world.motes.push({ sp, mist: true, x: (rr() - .5) * 50, y: .8 + rr() * 2, z: -45 + rr() * 45, ph: rr() * 6, sp2: .2 + rr() * .3 }); }
  }
  function kinoIndoor(scene, world, night) {
    // Lichtstrahl durchs Fenster (Fenster in der Rückwand bei x 4, y 6.5) und Staub darin
    const beam = new THREE.SpotLight(night ? '#9fb2ff' : '#ffcf96', night ? 1.4 : 2.4, 40, .45, .6, 1.2); at(beam, 4, 7, -12); beam.target.position.set(.5, 0, 2); beam.castShadow = true; beam.shadow.mapSize.set(1024, 1024); scene.add(beam, beam.target);
    const len = 15, cone = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 4.2, len, 24, 1, true), new THREE.MeshBasicMaterial({ color: night ? '#7f95ff' : '#ffd29a', transparent: true, opacity: night ? .05 : .07, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false }));
    const from = new THREE.Vector3(4, 6.5, -9.6), to = new THREE.Vector3(.5, 0, 3), mid = from.clone().add(to).multiplyScalar(.5);
    cone.position.copy(mid); cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), to.clone().sub(from).normalize()); cone.scale.y = from.distanceTo(to) / len; scene.add(cone);
    world.motes = []; const rr = R(17);
    if (!COMIC) for (let k = 0; k < 50; k++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: night ? '#b8c6ff' : '#ffe0b0', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: .45 })); const sz = .05 + rr() * .1; sp.scale.set(sz, sz, 1); scene.add(sp); const t = rr(); const p = from.clone().lerp(to, t); world.motes.push({ sp, x: p.x + (rr() - .5) * 3 * t, y: p.y + (rr() - .5) * 1.5, z: p.z + (rr() - .5) * 2, ph: rr() * 6, sp2: .2 + rr() * .4 }); }
    world.kinoNight = night;
  }
  function kinoMotes(world, lt) {
    for (const m of world.motes || []) {
      if (m.mist) { m.sp.position.set(m.x + Math.sin(lt * .15 * m.sp2 + m.ph) * 4, m.y + Math.sin(lt * .3 + m.ph) * .3, m.z); continue; }
      m.sp.position.set(m.x + Math.sin(lt * .5 * m.sp2 + m.ph) * .6, m.y + Math.sin(lt * .35 * m.sp2 + m.ph * 2) * .5 + lt * .05, m.z + Math.cos(lt * .4 * m.sp2 + m.ph) * .4);
      m.sp.material.opacity = .25 + .3 * (.5 + .5 * Math.sin(lt * 2 * m.sp2 + m.ph));
    }
  }
  function kinoGlows(scene) {
    const add = [], wp = new THREE.Vector3();
    scene.updateMatrixWorld(true);
    scene.traverse(o => { const m = o.material; if (!o.isMesh || !m || Array.isArray(m) || !m.emissive || (m.emissiveIntensity || 0) < 1.2 || m.emissive.getHex() === 0) return;
      o.getWorldPosition(wp); const sz = Math.min(7, 2.4 + (o.geometry.parameters ? Math.max(o.geometry.parameters.width || 0, o.geometry.parameters.height || 0) * 1.6 : 0));
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: m.emissive.clone(), transparent: true, opacity: .55, depthWrite: false, blending: THREE.AdditiveBlending })); sp.position.copy(wp); sp.scale.set(sz, sz, 1); add.push(sp); });
    add.slice(0, 60).forEach(sp => scene.add(sp));
  }
  const sunScr = new THREE.Vector3();
  // Film-Look (seit 05.12.2026, Ideen aus Julius' Paketen claude-3d-animated-shorts und cinematic-3d-video, beide MIT, nur die Idee):
  // Leuchten (Bloom) auf hellen Stellen und geringe Schärfentiefe wie bei einer Filmkamera (oben und unten weich, die Figur scharf).
  const FX = KINO ? (() => { const sm = document.createElement('canvas'); sm.width = Math.round(RW / 4); sm.height = Math.round(RH / 4);
    const big = document.createElement('canvas'); big.width = RW; big.height = RH; return { sm, sx: sm.getContext('2d'), big, bx: big.getContext('2d') }; })() : null;
  function filmFX(ctx, world, src) {
    const { sm, sx, big, bx } = FX, night = world.kinoNight;
    if (COMIC && !ROUND) return;   // Comic: kein weiches Leuchten und keine Unschärfe, alles bleibt klar gezeichnet
    if (!COMIC) {
    // Bloom: nur die hellsten Stellen bleiben (Helligkeit runter, Kontrast hoch), weich gezeichnet, mit "screen" darüber
    sx.globalCompositeOperation = 'copy'; sx.filter = 'brightness(.6) contrast(4.2) saturate(1.4) blur(6px)';
    sx.drawImage(src, 0, 0, sm.width, sm.height); sx.filter = 'none';
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = NEON ? .45 : night ? .3 : .16;
    ctx.imageSmoothingQuality = 'high'; ctx.drawImage(sm, 0, 0, RW, RH); ctx.restore();
    }
    // Schärfentiefe (Comic mit Rundköpfen: nur sie, wie bei den Vorbildern ist der Hintergrund weich und das Auge geht zur Figur): unscharfe Kopie, oben und unten sichtbar, im Schärfebereich um das Motiv durchsichtig
    const fy = clamp(world.focusY != null ? world.focusY : RH * .5, RH * .25, RH * .75);
    sx.globalCompositeOperation = 'copy'; sx.filter = 'blur(2.2px)'; sx.drawImage(ctx.canvas, 0, 0, sm.width, sm.height); sx.filter = 'none';
    bx.globalCompositeOperation = 'copy'; bx.drawImage(sm, 0, 0, RW, RH);
    const g = bx.createLinearGradient(0, 0, 0, RH), band = .17, f = fy / RH;
    g.addColorStop(0, 'rgba(0,0,0,.95)'); g.addColorStop(clamp(f - band - .2), 'rgba(0,0,0,.6)');
    g.addColorStop(clamp(f - band), 'rgba(0,0,0,0)'); g.addColorStop(clamp(f + band), 'rgba(0,0,0,0)');
    g.addColorStop(clamp(f + band + .2), 'rgba(0,0,0,.6)'); g.addColorStop(1, 'rgba(0,0,0,.95)');
    bx.globalCompositeOperation = 'destination-in'; bx.fillStyle = g; bx.fillRect(0, 0, RW, RH); bx.globalCompositeOperation = 'source-over';
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(big, 0, 0); ctx.restore();
  }
  // Comic: Rasterpunkte oben am Himmel (wie gedruckte Comics), nur draußen am Tag, ganz leicht
  const DOTS = COMIC ? (() => { const c = document.createElement('canvas'); c.width = RW; c.height = Math.round(RH * .34); const g = c.getContext('2d'), s = Math.round(RW / 54);
    for (let y = 0; y < c.height; y += s) for (let x = (y / s) % 2 ? s / 2 : 0; x < RW; x += s) { const r = s * .36 * (1 - y / c.height); if (r < .6) continue; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fillStyle = '#0b3f9a'; g.fill(); }
    return c; })() : null;
  function kinoPost(ctx, world, lt) {
    const night = world.kinoNight;
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (world.sunDir && !night && !COMIC) { // Sonnenglanz, wenn die Sonne im Bild ist
      sunScr.copy(world.camera.position).addScaledVector(world.sunDir, 500).project(world.camera);
      if (sunScr.z < 1 && Math.abs(sunScr.x) < 1.5 && Math.abs(sunScr.y) < 1.3) {
        const x = (sunScr.x + 1) / 2 * RW, y = (1 - sunScr.y) / 2 * RH, f = 1 - ksmooth(.6, 1.5, Math.max(Math.abs(sunScr.x), Math.abs(sunScr.y)));
        ctx.globalCompositeOperation = 'screen'; const g = ctx.createRadialGradient(x, y, 0, x, y, 560); g.addColorStop(0, `rgba(255,214,150,${.34 * f})`); g.addColorStop(.3, `rgba(255,150,80,${.12 * f})`); g.addColorStop(1, 'rgba(255,120,60,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, RW, RH);
      }
    }
    if (ROUND && world.sunDir && !world.indoor && !night) {   // warme Lichtstrahlen von der Sonne (Idee aus God-Rays-Repos, z. B. ck42bb/procedural-clouds-threejs, MIT; eigener Code)
      sunScr.copy(world.camera.position).addScaledVector(world.sunDir, 500).project(world.camera);
      const sx0 = sunScr.z < 1 ? clamp((sunScr.x + 1) / 2, -.25, 1.25) * RW : RW * .15, sy0 = -RH * .12, n = 6;
      ctx.globalCompositeOperation = 'screen';
      for (let j = 0; j < n; j++) {
        const a = Math.PI / 2 + (sx0 < RW / 2 ? -1 : 1) * (.18 + j * .13) + Math.sin(lt * .35 + j * 1.9) * .025, w = .035 + (j % 3) * .018, len = RH * (.78 + (j % 2) * .16);
        const g = ctx.createLinearGradient(sx0, sy0, sx0 + Math.cos(a) * len, sy0 + Math.sin(a) * len);
        const al = (.2 + (j % 3) * .05) * (.85 + .15 * Math.sin(lt * .8 + j));
        g.addColorStop(0, `rgba(255,236,190,${al})`); g.addColorStop(.55, `rgba(255,214,150,${al * .5})`); g.addColorStop(1, 'rgba(255,200,140,0)');
        ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(sx0, sy0);
        ctx.lineTo(sx0 + Math.cos(a - w) * len, sy0 + Math.sin(a - w) * len); ctx.lineTo(sx0 + Math.cos(a + w) * len, sy0 + Math.sin(a + w) * len); ctx.closePath(); ctx.fill();
      }
      ctx.globalCompositeOperation = 'source-over';
    }
    if (DOTS && !world.indoor && !night) { ctx.globalAlpha = .16; ctx.drawImage(DOTS, 0, 0); ctx.globalAlpha = 1; }
    ctx.globalCompositeOperation = 'soft-light'; ctx.fillStyle = NEON ? 'rgba(200,40,170,.2)' : COMIC ? 'rgba(255,190,120,.08)' : night ? 'rgba(70,110,200,.22)' : 'rgba(255,150,70,.11)'; ctx.fillRect(0, 0, RW, RH);
    ctx.globalCompositeOperation = 'source-over';
    const vg = ctx.createRadialGradient(RW / 2, RH * .46, RW * .36, RW / 2, RH / 2, RH * .66); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, `rgba(0,0,0,${night ? .62 : COMIC ? .22 : .5})`); ctx.fillStyle = vg; ctx.fillRect(0, 0, RW, RH);
    if (!COMIC) ctx.globalAlpha = .06, ctx.globalCompositeOperation = 'overlay', ctx.drawImage(GRAIN[Math.floor(lt * 30) % 3], 0, 0, RW, RH);
    ctx.restore();
  }

  // ---------- Gesichter: auf die Vorderseite des Würfelkopfs gemalt ----------
  const FACES = {};
  function faceTex(skin, mood, glow) {
    const k = skin + mood + (glow || ''); if (FACES[k]) return FACES[k];
    return FACES[k] = canvasTex(128, 128, (g, w, h) => drawFace(g, w, h, skin, mood, glow, 0, 0));
  }
  // blink 1 = Augen zu (Strich), open 0..1 = Mund offen beim Sprechen (nur Rundkopf-Figuren, siehe faceLive)
  // Worauf der Gegenstand draußen steht: Baumstumpf mit Wurzeln, Holzkiste oder flacher Stein. Gibt die Höhe der Oberseite zurück.
  function sockel(scene, art, dark) {
    const put = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); at(o, x, y, z); o.castShadow = o.receiveShadow = true; scene.add(o); return o; };
    if (art === 1) {
      const holz = cloth(dark ? '#5a4630' : '#a9793f'), leiste = cloth(dark ? '#43331f' : '#7d5527');
      put(new THREE.BoxGeometry(2.3, 1.7, 2.1), holz, 0, .87, 0);
      [.14, 1.6].forEach(y => put(new THREE.BoxGeometry(2.46, .26, 2.26), leiste, 0, y, 0)); [-1.1, 1.1].forEach(x => put(new THREE.BoxGeometry(.26, 1.3, .12), leiste, x * .96, .87, 1.08));
      put(new THREE.BoxGeometry(.22, 2.2, .1), leiste, 0, .87, 1.07).rotation.z = 1.05; return 1.74;
    }
    if (art === 2) {
      const s = put(new THREE.DodecahedronGeometry(1.5, 0), mat(dark ? '#5b5f66' : '#a7a49c', { roughness: 1, flatShading: true }), 0, .75, 0); s.scale.set(1.12, .68, 1); s.rotation.set(0, .5, 0);
      const k = put(new THREE.DodecahedronGeometry(.6, 0), s.material, 1.65, .25, .5); k.scale.y = .7; s.updateMatrixWorld(); return new THREE.Box3().setFromObject(s).max.y - .1;
    }
    const rinde = cloth(dark ? '#4a3a2c' : '#7a5534'), H = 1.75;
    put(new THREE.LatheGeometry([[0, 0], [1.75, 0], [1.42, .28], [1.22, .8], [1.16, H], [0, H]].map(q => new THREE.Vector2(q[0], q[1])), 14), rinde, 0, 0, 0);
    [.4, 1.7, 2.9, 4.3, 5.4].forEach((w, i) => { const r = put(new THREE.ConeGeometry(.3, 1.3, 7), rinde, Math.cos(w) * 1.6, .12, Math.sin(w) * 1.6); r.rotation.set(0, -w, -Math.PI / 2); r.scale.x = .7; });
    [[1.08, '#e2c494'], [.78, '#c99f68'], [.68, '#e2c494'], [.38, '#c99f68'], [.28, '#e2c494']].forEach(([r, c], i) => put(new THREE.CylinderGeometry(r, r, .03, 18), mat(dark ? '#8a7458' : c, { roughness: 1 }), 0, H + .015 + i * .012, 0));
    return H + .07;
  }
  function drawFace(g, w, h, skin, mood, glow, blink, open, blick) {
    {
      g.clearRect(0, 0, w, h); g.fillStyle = skin; g.fillRect(0, 0, w, h);
      const ink = glow || '#141018';
      g.fillStyle = ink; g.strokeStyle = ink; g.lineWidth = 7; g.lineCap = 'round';
      const eye = (x, y, rw, rh) => { g.beginPath(); g.ellipse(x, y, rw, rh, 0, 0, Math.PI * 2); g.fill(); };
      const wide = mood === 'angst' || mood === 'staunen' || mood === 'ruft';
      const gx = blick ? blick[0] * 6 : 0, gy = blick ? blick[1] * 5 : 0;   // Blickrichtung: Augen wandern, Brauen und Mund ein Stück mit
      if (blick && !glow) g.setTransform(w / 128, 0, 0, h / 128, gx * .45, gy * .4);
      if (glow) { eye(42, 56, 11, 9); eye(86, 56, 11, 9); return; }
      if (blink && mood !== 'k_o' || mood === 'schlaf' || mood === 'gaehn') { g.lineWidth = 6; [42, 86].forEach(x => { g.beginPath(); g.arc(x, 50, 10, .2 * Math.PI, .8 * Math.PI); g.stroke(); }); g.lineWidth = 7; }
      else if (mood === 'k_o') { [[42, 54], [86, 54]].forEach(([x, y]) => { g.beginPath(); g.moveTo(x - 9, y - 9); g.lineTo(x + 9, y + 9); g.moveTo(x + 9, y - 9); g.lineTo(x - 9, y + 9); g.stroke(); }); }
      else if (wide) { g.fillStyle = '#fff'; eye(42, 54, 14, 17); eye(86, 54, 14, 17); g.fillStyle = ink; eye(42 + gx * .8, 56 + gy * .8, 6, 7); eye(86 + gx * .8, 56 + gy * .8, 6, 7); }
      else if (mood === 'lachen' || mood === 'geruehrt') [42, 86].forEach(x => { g.beginPath(); g.arc(x, 60, 11, 1.12 * Math.PI, 1.88 * Math.PI); g.stroke(); });   // Augen lachen mit
      else if (mood === 'muede') [42, 86].forEach(x => { g.beginPath(); g.ellipse(x + gx, 55 + gy, 8, 9, 0, 0, Math.PI); g.fill(); g.lineWidth = 5; g.beginPath(); g.moveTo(x - 12, 54); g.lineTo(x + 12, 54); g.stroke(); g.lineWidth = 7; });
      else eye(42 + gx, 54 + gy, 7, mood === 'skeptisch' ? 9 : 11), eye(86 + gx, 54 + gy, 7, 11);
      if (mood === 'eile') { g.lineWidth = 6; g.beginPath(); g.moveTo(32, 37); g.lineTo(54, 41); g.moveTo(96, 37); g.lineTo(74, 41); g.stroke(); g.lineWidth = 7; }
      if (mood === 'skeptisch') { g.lineWidth = 6; g.beginPath(); g.moveTo(30, 41); g.lineTo(54, 41); g.moveTo(74, 34); g.quadraticCurveTo(86, 24, 98, 32); g.stroke(); g.lineWidth = 7; }
      if (mood === 'staunen') { g.lineWidth = 6; g.beginPath(); g.arc(42, 44, 16, 1.25 * Math.PI, 1.75 * Math.PI); g.moveTo(97, 33); g.arc(86, 44, 16, 1.75 * Math.PI, 1.25 * Math.PI, true); g.stroke(); g.lineWidth = 7; }
      if (mood === 'wut') { g.beginPath(); g.moveTo(30, 34); g.lineTo(54, 42); g.moveTo(98, 34); g.lineTo(74, 42); g.stroke(); }
      if (mood === 'traurig' || mood === 'angst') { g.beginPath(); g.moveTo(30, 40); g.lineTo(52, 34); g.moveTo(98, 40); g.lineTo(76, 34); g.stroke(); }
      g.beginPath();
      if (typeof open === 'string') { if (open !== 'X') { mouthShape(g, open); return; } open = 0; }
      if (open > .05) { g.fillStyle = '#5a1a22'; g.ellipse(64, 90, 10 + open * 5, 3 + open * 13, 0, 0, Math.PI * 2); g.fill(); g.fillStyle = '#d9675f'; g.beginPath(); g.ellipse(64, 93 + open * 8, 6 + open * 3, 1.5 + open * 4, 0, 0, Math.PI * 2); g.fill(); return; }
      if (mood === 'lachen' || mood === 'ruft' || mood === 'gaehn') {   // Mund weit offen
        const [ry, y] = mood === 'gaehn' ? [17, 94] : mood === 'ruft' ? [14, 93] : [13, 86];
        g.fillStyle = '#5a1a22'; g.beginPath(); if (mood === 'lachen') g.arc(64, y, 20, 0, Math.PI); else g.ellipse(64, y, 12, ry, 0, 0, Math.PI * 2); g.fill();
        g.fillStyle = '#d9675f'; g.beginPath(); g.ellipse(64, y + ry * .62, 8, 4.5, 0, 0, Math.PI * 2); g.fill(); return; }
      if (mood === 'biss') { g.fillStyle = '#5a1a22'; g.ellipse(64, 91, 13, 11, 0, 0, Math.PI * 2); g.fill(); g.fillStyle = '#f6f1e6'; g.fillRect(55, 81, 18, 4); return; }
      if (mood === 'kaut') { const k = open ? 4 : 0; g.moveTo(54, 91); g.quadraticCurveTo(64, 97 - k, 76, 89 + k); g.stroke(); return; }
      if (mood === 'schlaf') { g.fillStyle = '#5a1a22'; g.ellipse(66, 92, 6, 5, 0, 0, Math.PI * 2); g.fill(); return; }
      if (mood === 'skeptisch') { g.moveTo(52, 93); g.quadraticCurveTo(66, 92, 78, 86); g.stroke(); return; }
      if (mood === 'eile') { g.fillStyle = '#5a1a22'; g.ellipse(64, 91, 9, 6, 0, 0, Math.PI * 2); g.fill(); return; }
      if (mood === 'geruehrt') { g.arc(64, 82, 16, .15 * Math.PI, .85 * Math.PI); g.stroke(); return; }
      if (mood === 'freude' || mood === 'cool' || mood === 'neutral') { g.arc(64, 80, 22, .15 * Math.PI, .85 * Math.PI); g.stroke(); }
      else if (mood === 'traurig') { g.arc(64, 104, 18, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke(); }
      else if (mood === 'staunen' || mood === 'k_o') { g.ellipse(64, 92, 9, 12, 0, 0, Math.PI * 2); g.fill(); }
      else if (mood === 'angst') { g.ellipse(64, 94, 15, 11, 0, 0, Math.PI * 2); g.fill(); }
      else { g.moveTo(48, 92); g.lineTo(80, 92); g.stroke(); }
    }
  }
  // ---------- Mundformen beim Sprechen (seit 12.12.2026, Julius: „füge die Repos zu den Videos hinzu, die was bringen“) ----------
  // Idee (kein Code) aus Rhubarb Lip Sync (Mundformen A bis F) und lipsync-engine (MIT): der Mund folgt den Lauten des Satzes.
  // Wir haben keine Lautanalyse, darum kommen die Laute aus dem Text: jedes Wort hat seine Zeit (PLAN.words), die Buchstaben teilen sie.
  //   M = Lippen zu (m, b, p) · F = Oberzähne auf der Unterlippe (f, w, v) · C = leicht offen (Konsonanten)
  //   E = breit (e, i) · A = weit offen (a) · O = rund (o, u) · X = Ruhe zwischen den Wörtern
  function mouthShape(g, s) {
    const dark = '#5a1a22', ink = '#141018', teeth = '#f6f1e6', tongue = '#d9675f';
    const ell = (x, y, rx, ry, c) => { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2); g.fill(); };
    g.lineCap = 'round'; g.strokeStyle = ink;
    if (s === 'M') { g.lineWidth = 8; g.beginPath(); g.moveTo(51, 91); g.lineTo(77, 91); g.stroke(); return; }
    if (s === 'C') { ell(64, 91, 9, 5, dark); return; }
    if (s === 'F') { ell(64, 92, 12, 5, dark); g.fillStyle = teeth; g.fillRect(55, 87, 18, 4); return; }
    if (s === 'E') { ell(64, 91, 15, 6.5, dark); g.fillStyle = teeth; g.fillRect(52, 85.5, 24, 3.5); return; }
    if (s === 'O') { ell(64, 92, 8.5, 10.5, dark); g.lineWidth = 3.5; g.beginPath(); g.ellipse(64, 92, 9.5, 11.5, 0, 0, Math.PI * 2); g.stroke(); return; }
    ell(64, 93, 13, 15, dark); ell(64, 102, 8, 5, tongue); g.fillStyle = teeth; g.fillRect(55, 79, 18, 3.5);   // A
  }
  const VIS_OF = c => /[aä]/.test(c) ? 'A' : /[oöuüy]/.test(c) ? 'O' : /[ei]/.test(c) ? 'E' : /[mbp]/.test(c) ? 'M' : /[fwv]/.test(c) ? 'F' : 'C';
  function visemeAt(t, line) {   // Mundform zur Zeit t (Sekunden im Video) für den Satz line
    const w = PLAN.words.find(x => x.line === line && t >= x.s && t < x.e);
    if (!w) return 'X';
    const L = w.w.toLowerCase().replace(/ß/g, 's').replace(/sch|ch/g, 'c').replace(/[^a-zäöüy]/g, '');
    if (!L) return 'X';
    const len = Math.min(w.e - w.s, .09 * L.length + .12), q = (t - w.s) / len;   // die Wörter sind gleichmäßig verteilt, gesprochen wird zügig
    if (q >= 1) return 'X';
    return VIS_OF(L[Math.min(L.length - 1, Math.floor(q * L.length))]);
  }
  function faceLive(mood) {   // eigenes Gesicht je Rundkopf-Figur, damit jede für sich blinzelt und spricht
    const c = document.createElement('canvas'); c.width = c.height = 128; const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding;
    drawFace(c.getContext('2d'), 128, 128, 'rgba(0,0,0,0)', mood, null, 0, 0); return { c, t, mood, key: '00' };
  }
  function setFace(fig, blink, open, mood, blick) {
    const F = fig.userData.faceL; if (!F) return;
    const m = typeof open === 'string' ? open : Math.round(open * 4) / 4, md = mood || F.mood, b = blick ? blick.map(v => Math.round(clamp(v, -1, 1) * 4) / 4) : null;
    const key = (blink ? 1 : 0) + '' + m + md + (b || ''); if (key === F.key) return;
    F.key = key; const g = F.c.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0);
    drawFace(g, 128, 128, 'rgba(0,0,0,0)', md, null, blink, m, b); g.setTransform(1, 0, 0, 1, 0, 0); F.t.needsUpdate = true;
  }


  // ---------- Verschiedene Figuren (seit 12.12.2026, Julius: „Figuren unterschiedlich, auch Typen“) ----------
  // Nur für Rundkopf-Figuren (Wahre Geschichte): Haare, Bart, Brille, Statur, Kleid und Berufe mit eigener Kleidung und Kopfbedeckung.
  const HAIR_COL = { braun: '#5a3a24', schwarz: '#231c1c', blond: '#d6b25e', rot: '#b0532a', grau: '#9c9a94', weiss: '#e6e4dc' };
  const BERUFE = {   // Kleidung (gedämpft, gemalt) und Kopfbedeckung je Beruf
    pilot: { shirt: '#6b4a30', pants: '#4a3a2c', hut: 'pilot' }, arzt: { shirt: '#eceae2', pants: '#55607a', brille: true },
    koch: { shirt: '#f1eee4', pants: '#3a3a40', hut: 'koch' }, bauer: { shirt: '#4f6f9a', pants: '#4f6f9a', hut: 'stroh' },
    soldat: { shirt: '#5f6a42', pants: '#4f5838', hut: 'helm' }, matrose: { shirt: '#eef0f2', pants: '#2a3f6f', hut: 'matrose' },
    kapitaen: { shirt: '#24365e', pants: '#24365e', hut: 'kapitaen' }, forscher: { shirt: '#b8a274', pants: '#7a6a4a', hut: 'tropenhelm' },
    arbeiter: { shirt: '#d9772e', pants: '#3f4f6a', hut: 'bauhelm' }, lehrer: { shirt: '#7a5a6a', pants: '#3f3f48', brille: true },
    sportler: { shirt: '#c9402f', pants: '#2c2c34' }, koenig: { shirt: '#6a2a5a', pants: '#3a2a3a', hut: 'krone' },
    erfinder: { shirt: '#eceae2', pants: '#4a4440', brille: true, haare: 'locken', haarfarbe: 'weiss' },
  };
  const MUTED = ['#8a5a44', '#5a6f8a', '#7a8a4f', '#a07a4a', '#6a5a7a', '#9a4a3f', '#4f7a6f', '#8a7a5a', '#b0785a', '#5a7a9a'];
  function randLook(seed) {   // Leute im Bild sehen alle anders aus (fest je Szene, damit nichts flackert)
    const r = R(seed * 7919 + 31), pick = a => a[Math.floor(r() * a.length)];
    const haare = pick(['kurz', 'kurz', 'lang', 'dutt', 'locken', 'zopf', 'keine']);
    return { haare, haarfarbe: pick(Object.keys(HAIR_COL)), bart: haare !== 'lang' && haare !== 'zopf' && r() < .3 ? pick(['schnurrbart', 'vollbart']) : null,
      brille: r() < .22, statur: pick(['schlank', 'schlank', 'kraeftig', 'gross', 'klein']), kleid: ['lang', 'zopf', 'dutt'].includes(haare) && r() < .45,
      shirt: pick(MUTED), pants: pick(['#3a3a44', '#4a3a2c', '#2f3f5a', '#5a4a3a']), hat: r() < .22 ? pick(['muetze', 'stroh', 'zylinder']) : null };
  }
  function roundLook(g, head, torso, o, shirt) {
    const add = (geo, m, x, y, z, par = head) => { const me = new THREE.Mesh(geo, m); at(me, x, y, z); me.castShadow = true; par.add(me); return me; };
    const hc = HAIR_COL[o.haarfarbe] || o.haarfarbe || '#5a3a24', hm = cloth(hc), hat = o.hat;
    // Haare (unter der Kopfbedeckung): Kappe nach hinten gekippt, Stirn und Gesicht bleiben frei
    if (o.haare && o.haare !== 'keine') {
      if (o.haare === 'locken') for (let k = 0; k < 14; k++) { const a = k / 14 * Math.PI * 2, up = k % 2 ? .55 : .25; add(new THREE.SphereGeometry(.3, 10, 8), hm, Math.sin(a) * .7 * Math.cos(up), .35 + up * .6, Math.cos(a) * .7 * Math.cos(up) - .15).scale.set(1, .85, 1); }
      else { const cap = add(new THREE.SphereGeometry(.875, 24, 12, 0, Math.PI * 2, 0, 1.18), hm, 0, 0, 0); cap.rotation.x = -.48; }
      if (o.haare === 'lang') { const bk = add(new THREE.CylinderGeometry(.8, .9, 1.3, 18, 1, false, Math.PI / 2, Math.PI), hm, 0, -.5, -.08); bk.scale.z = .9; }
      if (o.haare === 'dutt') add(new THREE.SphereGeometry(.36, 14, 10), hm, 0, .62, -.6);
      if (o.haare === 'zopf') { add(new THREE.SphereGeometry(.22, 10, 8), hm, 0, .1, -.86); const br = add(new THREE.CylinderGeometry(.14, .09, 1.1, 8), hm, 0, -.45, -.92); br.rotation.x = .15; }
    }
    // Bart und Brille vorn auf dem Gesicht (Augen ca. y +0,1, Mund ca. y -0,25)
    const dark = mat('#2b2420');
    if (o.bart === 'vollbart') { const b = add(new THREE.SphereGeometry(.86, 20, 10, Math.PI / 2 - 1, 2, Math.PI / 2 + .42, .9), hm, 0, 0, 0); b.scale.set(1, 1.05, 1); }
    if (o.bart) [-1, 1].forEach(sx => { const m = add(new THREE.SphereGeometry(.16, 10, 8), hm, sx * .16, -.16, .8); m.scale.set(1.5, .55, .6); m.rotation.z = sx * .25; });
    if (o.brille) { [-1, 1].forEach(sx => add(new THREE.TorusGeometry(.17, .035, 6, 18), dark, sx * .27, .1, .82)); add(new THREE.BoxGeometry(.2, .04, .04), dark, 0, .12, .86); }
    // Statur und Kleid
    if (o.statur === 'kraeftig') { torso.scale.x = 1.3; torso.scale.z = .86; }
    if (o.statur === 'gross') g.scale.setScalar(1.1);
    if (o.statur === 'klein') { g.scale.setScalar(.8); head.scale.setScalar(1.06); }
    if (o.statur === 'kind') { g.scale.setScalar(.68); head.scale.setScalar(1.14); }
    if (o.kleid) { const sk = add(new THREE.CylinderGeometry(.6, 1.05, 1.45, 18), cloth(shirt, { fold: true }), 0, 1.5, 0, g); sk.scale.z = .8; }
    // Kopfbedeckungen
    const cap = (col, h = 1.05) => add(new THREE.SphereGeometry(.88, 24, 12, 0, Math.PI * 2, 0, h), cloth(col), 0, 0, 0);
    const brim = (r, y, col, z = 0) => add(new THREE.CylinderGeometry(r, r, .07, 24), mat(col), 0, y, z);
    if (hat === 'muetze') { cap(shirt); const rim = add(new THREE.TorusGeometry(.8, .07, 8, 28), cloth(shirt), 0, .42, 0); rim.rotation.x = Math.PI / 2; }
    if (hat === 'helm') { add(new THREE.SphereGeometry(.9, 24, 12, 0, Math.PI * 2, 0, 1.2), mat('#6b6a4a'), 0, .05, 0); brim(1.25, .38, '#5d5c40'); }
    if (hat === 'zylinder') { brim(1.15, .6, '#3d2f24'); add(new THREE.CylinderGeometry(.62, .7, .6, 20), mat('#3d2f24'), 0, .92, 0); }
    if (hat === 'pilot') { cap('#6b4a30', 1.25); [-1, 1].forEach(sx => add(new THREE.TorusGeometry(.17, .06, 8, 16), mat('#c9a45a', { metalness: .4 }), sx * .27, .42, .72)); add(new THREE.BoxGeometry(.24, .08, .06), mat('#c9a45a'), 0, .43, .8); }
    if (hat === 'koch') { add(new THREE.CylinderGeometry(.7, .66, .14, 20), mat('#c9c2b0'), 0, .6, 0); add(new THREE.CylinderGeometry(.62, .66, .7, 18), cloth('#fbfaf4'), 0, .98, 0); for (let k = 0; k < 5; k++) { const a = k / 5 * Math.PI * 2; add(new THREE.SphereGeometry(.42, 14, 10), cloth('#fbfaf4'), Math.sin(a) * .38, 1.42, Math.cos(a) * .38); } }
    if (hat === 'stroh') { brim(1.35, .5, '#d9bb6a'); add(new THREE.CylinderGeometry(.55, .66, .45, 18), mat('#d9bb6a'), 0, .74, 0); add(new THREE.CylinderGeometry(.665, .665, .1, 18), mat('#8a3a2a'), 0, .58, 0); }
    if (hat === 'bauhelm' || hat === 'tropenhelm') { const col = hat === 'bauhelm' ? '#f2b52a' : '#d9cba4'; add(new THREE.SphereGeometry(.93, 24, 12, 0, Math.PI * 2, 0, 1.25), mat(col), 0, .08, 0); brim(hat === 'bauhelm' ? 1.02 : 1.22, .42, col, hat === 'bauhelm' ? .12 : 0); }
    if (hat === 'matrose') { add(new THREE.CylinderGeometry(.8, .72, .32, 22), mat('#f2f2f5'), 0, .66, 0); add(new THREE.CylinderGeometry(.735, .735, .1, 22), mat('#2a3f6f'), 0, .55, 0); }
    if (hat === 'kapitaen') { add(new THREE.CylinderGeometry(.92, .74, .4, 22), mat('#f2f2f5'), 0, .72, 0); add(new THREE.CylinderGeometry(.76, .76, .16, 22), mat('#24365e'), 0, .5, 0); add(new THREE.BoxGeometry(.9, .06, .45), mat('#1a1a20'), 0, .46, .7).rotation.x = .25; }
    if (hat === 'krone') { add(new THREE.CylinderGeometry(.6, .6, .3, 16, 1, true), mat('#d9b13b', { metalness: .5, side: THREE.DoubleSide }), 0, .78, 0); for (let k = 0; k < 6; k++) { const a = k / 6 * Math.PI * 2; add(new THREE.ConeGeometry(.12, .3, 6), mat('#d9b13b', { metalness: .5 }), Math.sin(a) * .58, 1.06, Math.cos(a) * .58); } }
  }
  // ---------- Blockfigur ----------
  const SHIRTS = { rot: '#d63a2f', blau: '#2f6fd6', gelb: '#f2b52a', gruen: '#3c9e57', lila: '#7a4bc4', navy: '#2a3f8f' };
  const SKIN = '#f1c7a1';
  // Teile: Beine 0..2, Körper 2..4, Kopf 4..5.2 (Einheiten), Arme hängen an der Schulter (y 3.8)
  function blocky(o = {}) {
    const g = new THREE.Group();
    const shirt = o.shirt || '#d63a2f', pants = o.pants || '#2b3550', skin = o.skin || SKIN;
    const thin = ROUND && !o.glow && !o.matOpts, lw = thin ? .32 : .95;   // „Wahre Geschichte“: dünne Arme und Beine
    const rod = (h, col) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(.15, .13, h, 10), cloth(col)); m.castShadow = m.receiveShadow = true; return m; };
    const gelenk = (x, y, L, col) => {   // Arm oder Bein aus zwei Stücken mit Ellbogen/Knie dazwischen (bewegt von stelle(), Posen in spiel.js)
      const p = new THREE.Group(), q = new THREE.Group(), a = rod(L[0], col), b = rod(L[1], col); at(p, x, y, 0); at(a, 0, -L[0] / 2, 0); p.add(a);
      b.scale.set(.93, 1, .93); at(b, 0, -L[1] / 2, 0); const k = new THREE.Mesh(new THREE.SphereGeometry(.152, 12, 10), a.material); k.castShadow = true;
      at(q, 0, -L[0], 0); q.add(k, b); p.add(q); if (y > 3) { const s = new THREE.Mesh(new THREE.SphereGeometry(.17, 12, 10), a.material); s.castShadow = true; p.add(s); }   // runde Schulter
      p.userData.unten = q; g.add(p); return p;
    };
    const limb = (x, y, h, col) => { if (thin) return gelenk(x, y, y > 3 ? SPIEL.ARM : SPIEL.BEIN, col); const p = new THREE.Group(); at(p, x, y, 0); const m = thin ? rod(h, col) : box(lw, h, lw, col, o.matOpts); at(m, 0, -h / 2, 0); p.add(m); g.add(p); return p; };
    const legL = limb(thin ? -.3 : -.5, 2, 2, pants), legR = limb(thin ? .3 : .5, 2, 2, pants);
    let torso;
    if (thin) {   // schlanker Oberkörper wie eine Jacke (oben schmaler), Gürtel, Schuhe
      torso = new THREE.Mesh(new THREE.LatheGeometry([[0, -1.03], [.6, -1.03], [.62, -.9], [.58, -.2], [.55, .4], [.52, .72], [.43, .93], [.27, 1.04], [0, 1.07]].map(q => new THREE.Vector2(q[0], q[1])), 20), cloth(shirt, { fold: true })); torso.scale.z = .72; torso.castShadow = torso.receiveShadow = true; at(torso, 0, 3, 0); g.add(torso);
      const belt = new THREE.Mesh(new THREE.CylinderGeometry(.63, .63, .2, 18), mat('#4a3424')); belt.scale.z = .74; at(belt, 0, 2.12, 0); g.add(belt);
      const buckle = new THREE.Mesh(new THREE.BoxGeometry(.2, .16, .06), mat('#c9a45a', { metalness: .4 })); at(buckle, 0, 2.12, .47); g.add(buckle);
      // Kragen und Knopfleiste: helle Linie vorn, drei Knöpfe, Kragen in dunklerem Ton (liest sich als Jacke, nicht als Röhre)
      const dk = '#' + new THREE.Color(shirt).offsetHSL(0, -.1, -.08).getHexString();
      const collar = new THREE.Mesh(new THREE.TorusGeometry(.4, .1, 8, 20), cloth(dk)); collar.rotation.x = Math.PI / 2; collar.scale.y = .78; at(collar, 0, 4.02, 0); g.add(collar);
      const placket = new THREE.Mesh(new THREE.BoxGeometry(.07, 1.7, .02), mat(dk)); at(placket, 0, 3.05, .425); placket.rotation.x = -.06; g.add(placket);
      [3.6, 3.1, 2.6].forEach(y => { const bt = new THREE.Mesh(new THREE.SphereGeometry(.055, 8, 6), mat('#efe6d2')); at(bt, .1, y, .43 + (3.6 - y) * .05); g.add(bt); });
      [legL, legR].forEach(l => { const shoe = new THREE.Mesh(new THREE.SphereGeometry(.24, 12, 8), mat('#2b2420')); shoe.scale.set(1, .55, 1.6); at(shoe, 0, 0, .12); shoe.castShadow = true; const f = new THREE.Group(); at(f, 0, -SPIEL.BEIN[1], 0); f.add(shoe); l.userData.unten.add(f); l.userData.fuss = f; });
    } else { torso = box(2, 2, 1, shirt, o.matOpts); at(torso, 0, 3, 0); g.add(torso); }
    const SX = thin ? SPIEL.SCHULTER[0] : 1.5, SY = thin ? SPIEL.SCHULTER[1] : 3.9, armL = limb(-SX, SY, 1.9, o.arms || shirt), armR = limb(SX, SY, 1.9, o.arms || shirt);
    [armL, armR].forEach(a => { const hand = thin ? new THREE.Mesh(new THREE.SphereGeometry(.3, 16, 12), mat(skin)) : box(.96, .45, .96, skin, o.matOpts); at(hand, 0, thin ? -SPIEL.ARM[1] : -1.75, 0); (thin ? a.userData.unten : a).add(hand); if (thin) a.userData.hand = hand; });
    if (thin) {   // „Wahre Geschichte“ (seit 08.12.2026): großer weißer runder Kopf, Gesicht als Kappe vorn, dicke Comic-Kontur
      const W = '#f7f6f1';
      [armL, armR].forEach(a => { a.userData.hand.material = mat(W); });
      const finger = new THREE.Mesh(new THREE.CylinderGeometry(.075, .085, .5, 8), mat(W)); at(finger, 0, -SPIEL.ARM[1] - .4, .04); finger.visible = false; armR.userData.unten.add(finger);   // Zeigefinger
      const head = new THREE.Mesh(new THREE.SphereGeometry(.82, 32, 24), mat(W)); head.castShadow = true; at(head, 0, 4.78, 0); g.add(head);
      const faceL = faceLive(o.mood || 'neutral');
      const face = new THREE.Mesh(new THREE.SphereGeometry(.84, 24, 16, Math.PI / 2 - .62, 1.24, Math.PI / 2 - .62, 1.24),
        new THREE.MeshBasicMaterial({ map: faceL.t, transparent: true, depthWrite: false }));
      head.add(face);
      roundLook(g, head, torso, o, shirt);
      // Alles über der Hüfte hängt an einem Drehpunkt: so lehnt, dreht und beugt sich der ganze Oberkörper
      const ober = new THREE.Group(), q = new THREE.Group(); at(ober, 0, 2, 0); at(q, 0, -2, 0); ober.add(q);
      g.children.slice().forEach(c => { if (c !== legL && c !== legR) q.add(c); }); g.add(ober);
      g.userData = { legL, legR, armL, armR, head, torso, faceL, headY: head.position.y, torsoSY: torso.scale.y, ober, finger,
        foreL: armL.userData.unten, foreR: armR.userData.unten, shinL: legL.userData.unten, shinR: legR.userData.unten, footL: legL.userData.fuss, footR: legR.userData.fuss };
      return g;
    }
    const headMats = Array.from({ length: 6 }, (_, k) => k === 4 ? new THREE.MeshStandardMaterial({ map: faceTex(skin, o.mood || 'neutral', o.glow), roughness: .8, ...(o.glow ? { emissive: '#ffffff', emissiveMap: faceTex(skin, o.mood || 'neutral', o.glow), emissiveIntensity: .9 } : {}), ...(o.matOpts || {}) }) : mat(skin, o.matOpts));
    const head = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.2, 1.2), headMats); head.castShadow = true; at(head, 0, 4.65, 0); g.add(head);
    if (o.hair) { const hair = box(1.3, .35, 1.3, o.hair); at(hair, 0, 5.3, -.03); g.add(hair); const back = box(1.3, .9, .3, o.hair); at(back, 0, 4.85, -.55); g.add(back); }
    if (o.hat === 'muetze') { const cap = box(1.32, .5, 1.32, shirt); at(cap, 0, 5.4, 0); g.add(cap); }
    if (o.lamp) { const fl = box(.3, .3, .8, '#2b2b33'); at(fl, 0, -1.8, .45); armR.add(fl); const lens = box(.26, .26, .05, '#fff6c8', { emissive: '#fff6c8', emissiveIntensity: 2 }); at(lens, 0, -1.8, .87); armR.add(lens); }
    g.userData = { legL, legR, armL, armR, head, torso };
    return g;
  }
  function hero(sc, extra = {}) {
    const f = { ...(PLAN.figur || {}), ...(sc.figur || {}), ...extra };
    const art = f.art || sc.art, B = BERUFE[f.beruf] || {}, own = sc.figur || {};   // Beruf bestimmt Kleidung und Hut, Farbe/Hut im Segment gehen vor
    return blocky({ shirt: SHIRTS[own.farbe] || B.shirt || SHIRTS[f.farbe] || SHIRTS.rot, pants: B.pants, mood: extra.mood || sc.gefuehl || 'neutral', hair: f.haare === 'keine' ? null : (['#3b2a20', '#1b1b22', '#c9873b', '#7a3b1f'][(f.farbe || 'rot').length % 4]),
      skin: art === 'zombie' ? '#8fbf6a' : art === 'blass' ? '#e2e8ee' : SKIN, hat: own.hut || B.hut || f.hut, lamp: extra.lamp,
      haare: f.haare || B.haare, haarfarbe: f.haarfarbe || B.haarfarbe, bart: f.bart, brille: f.brille ?? B.brille, statur: f.statur, kleid: f.kleid });
  }
  // Nebenfiguren: im Rundkopf-Stil jede anders (Haare, Bart, Brille, Statur), sonst wie bisher; Skript-Angaben (zweite) gehen vor
  function other(spec, seed, mood, fallbackShirt) {
    spec = spec || {};
    if (!ROUND) return blocky({ shirt: SHIRTS[spec.farbe] || fallbackShirt, mood, hair: ['#3b2a20', '#1b1b22', '#c9873b'][seed % 3] });
    const L = randLook(seed + (PLAN.slug || '').length), B = BERUFE[spec.beruf] || {};
    return blocky({ ...L, shirt: SHIRTS[spec.farbe] || B.shirt || L.shirt, pants: B.pants || L.pants, mood, hat: spec.hut || B.hut || L.hat,
      haare: spec.haare || B.haare || L.haare, haarfarbe: spec.haarfarbe || B.haarfarbe || L.haarfarbe, bart: spec.bart ?? L.bart,
      brille: spec.brille ?? B.brille ?? L.brille, statur: spec.statur || L.statur, kleid: spec.kleid ?? L.kleid });
  }
  // Pose je Aktion (Winkel in Bogenmaß um die Schulter/Hüfte)
  // Pose aus spiel.js auf die Figur legen: Ellbogen und Knie rechnet SPIEL.glied aus, die Hand trifft genau ihr Ziel
  const RUNTER = new THREE.Vector3(0, -1, 0), _v = new THREE.Vector3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _x = new THREE.Vector3(1, 0, 0), _y = new THREE.Vector3(0, 1, 0);
  function stelle(fig, p) {
    const u = fig.userData, k = 1 / Math.sqrt(p.sq), dreh = (o, r) => o.quaternion.setFromUnitVectors(RUNTER, _v.set(r[0], r[1], r[2]).normalize());
    const knochen = (a, b, s, z, pol, L) => { const r = SPIEL.glied(s, z, pol, L); a.position.set(...s); dreh(a, r.oben); dreh(b, r.unten); _q2.copy(b.quaternion); _q.copy(a.quaternion).invert(); b.quaternion.premultiply(_q); };
    u.pose = p; u.ober.position.set(p.hip[0], 2 + p.hip[1], p.hip[2]); u.ober.rotation.set(p.body[0], p.body[1], p.body[2], 'YXZ'); u.ober.scale.set(k, p.sq, k);
    knochen(u.armL, u.foreL, [-SPIEL.SCHULTER[0], SPIEL.SCHULTER[1], 0], p.hL, p.eL, SPIEL.ARM); knochen(u.armR, u.foreR, [SPIEL.SCHULTER[0], SPIEL.SCHULTER[1], 0], p.hR, p.eR, SPIEL.ARM);
    [[-1, 'legL', 'shinL', 'footL', p.fL, p.kL, p.tL], [1, 'legR', 'shinR', 'footR', p.fR, p.kR, p.tR]].forEach(([sx, a, b, f, z, pol, t]) => {
      knochen(u[a], u[b], [sx * SPIEL.HUEFTE[0] + p.hip[0], 2 + p.hip[1], p.hip[2]], z, pol, SPIEL.BEIN);
      u[f].quaternion.copy(_q2).invert().multiply(_q.setFromAxisAngle(_y, sx * .2)).multiply(_q2.setFromAxisAngle(_x, t));   // Schuh bleibt flach am Boden, egal wie das Bein steht
    });
    u.head.rotation.set(p.head[0], p.head[1], p.head[2], 'YXZ'); u.head.position.x = -Math.sin(p.head[2]) * .4; u.head.position.z = Math.sin(p.head[0]) * .4;   // nickt um den Hals, nicht um die Nase
    u.finger.visible = !!p.finger; fig.rotation.z = p.roll;
    return p.y;
  }
  function animate(fig, act, lt, seed = 0) {
    if (fig.userData.foreL) return stelle(fig, SPIEL.pose([{ t: 0, akt: act }], lt, seed));
    const u = fig.userData, s = Math.sin(lt * 10 + seed);
    const set = (aL, aR, lL, lR, zL = 0, zR = 0) => { u.armL.rotation.set(aL, 0, zL); u.armR.rotation.set(aR, 0, zR); u.legL.rotation.x = lL; u.legR.rotation.x = lR; };
    fig.rotation.z = 0; u.head.rotation.set(0, 0, 0); u.torso.position.y = 3; let y = 0;
    switch (act) {
      case 'rennt': set(s * 1.1, -s * 1.1, -s * .9, s * .9); y = Math.abs(Math.cos(lt * 10 + seed)) * .25; fig.userData.lean = .12; break;
      case 'schlurft': set(-1.5 + Math.sin(lt * 2) * .1, -1.5 - Math.sin(lt * 2) * .1, Math.sin(lt * 3) * .3, -Math.sin(lt * 3) * .3); u.head.rotation.z = .25; break;
      case 'zittert': set(-2.2, -2.2, 0, 0, -.5, .5); fig.position.x += Math.sin(lt * 70) * .05; break;
      case 'schockiert': set(-2.9, -2.9, 0, 0, -.25, .25); y = lt < .25 ? Math.sin(lt / .25 * Math.PI) * .5 : 0; break;
      case 'jubelt': set(-3, -3, 0, 0, -.3, .3); y = Math.abs(Math.sin(lt * 6)) * .5; break;
      case 'zeigt': set(0, -1.5, 0, 0); break;
      case 'winkt': set(0, -2.8, 0, 0, 0, .4 + Math.sin(lt * 11) * .35); break;
      case 'denkt': set(0, -2.3, 0, 0, 0, -.6); u.head.rotation.z = .12; break;
      case 'haende': set(-2.3, -2.3, 0, 0, .5, -.5); break;
      case 'redet': set(-.75 + Math.sin(lt * 5 + seed) * .18, -.95 - Math.sin(lt * 5 + seed + 1) * .18, 0, 0, .3, -.3); break;   // nur beim Sprechen (Sprechblase)
      case 'versteckt': set(-2.4, -2.4, -1.3, -1.3, .4, -.4); y = -1.1; break;
      // Neue Bewegungen (28.11.2026), Zeiten nach den gemessenen Pose-Rezepten aus Julius' Paket roblox-ai-skills (Wissen, kein Code):
      // Schlag ca. 0,5 s: Deckung, Ausholen bei ca. 16 %, Treffer bei ca. 56 %, Nachschwingen, zurück in die Deckung.
      case 'schlaegt': {
        const q = (lt % .6) / .6, k = q < .16 ? q / .16 : q < .56 ? 1 - (q - .16) / .4 : q < .72 ? 0 : (q - .72) / .28;
        const hit = q >= .16 && q < .72 ? Math.sin(Math.min(1, (q - .16) / .4) * Math.PI / 2) * (q < .56 ? 1 : 1 - (q - .56) / .16 * .3) : 0;
        set(-1.25, -1.1 + .35 * (q < .16 ? k : 0) - .5 * hit, .25, -.2, -.2, .2); u.head.rotation.y = -.1 * hit;
        break;
      }
      // Tanz wie ein Emote: Arme wechseln oben/unten im Takt, Hüfte schwingt, kleiner Hüpfer auf jedem Schlag.
      case 'tanzt': {
        const b = Math.sin(lt * Math.PI * 4 + seed), b2 = Math.sin(lt * Math.PI * 2 + seed);
        set(-2.6 + 1.2 * (b > 0 ? b : 0), -2.6 + 1.2 * (b < 0 ? -b : 0), .35 * b2, -.35 * b2, -.4, .4);
        y = Math.abs(b) * .25; fig.rotation.z = .08 * b2; u.head.rotation.z = -.12 * b2; break;
      }
      case 'faellt': set(-2.6, -2.2, .4, -.3); fig.rotation.z = -Math.min(1.45, lt * 2.2); break;
      default: set(Math.sin(lt * 2 + seed) * .05, -Math.sin(lt * 2 + seed) * .05, 0, 0); u.head.rotation.y = Math.sin(lt * .9 + seed) * .25;
    }
    return y;
  }


  // ---------- Schauspiel der Rundkopf-Figuren (seit 12.12.2026, Julius: „GitHub nach Repos durchsuchen, die die Videos besser machen“) ----------
  // Ideen (kein Code) aus den MIT-Repos fahniazz/claude-shorts-skills (cartoon-3d-short: „nobody is ever frozen“, Ausholen 3 bis 6 Bilder,
  // ca. 28 % Überschwingen, dann halten) und luispablovillasenor-afk/shorts-animados-claude (Kamera: kurze Bewegung, die schnell abbremst, dann ruhig).
  function popK(t) {   // Ausholen (kurz in die Gegenrichtung), schnell in die Pose, 28 % darüber hinaus, ausschwingen
    if (t <= 0) return 0;
    if (t < .1) return -.12 * Math.sin(t / .1 * Math.PI / 2);
    if (t < .32) { const q = (t - .1) / .22; return -.12 + 1.4 * (1 - Math.pow(1 - q, 3)); }
    return 1 + .28 * Math.exp(-(t - .32) * 7) * Math.cos((t - .32) * 14);
  }
  const ROLL = 4.5 * Math.PI / 180;   // Kipp-Winkel bei Stürzen (Vorbilder: 4 bis 5 Grad)
  const BLINK_MIN = .9, BLINK_STEP = .35, BLINK_LEN = 4 / 30;
  // Aufprall-Stoß (Idee aus mromidev/claude-animated-shorts, MIT): Kamera springt jedes Bild auf die andere Seite und beruhigt sich in ca. 7 Bildern
  function kick(lt, at, amp) {
    const t = lt - at; if (t < 0 || t > 7 / 30) return 0;
    return amp * (Math.floor(t * 30) % 2 ? -1 : 1) * (1 - t * 30 / 7);
  }
  function acting(fig, act, lt, d, seed, idx, talks, vis) {
    const u = fig.userData; if (!u.faceL) return;
    const ps = u.pose;
    if (!ps && !['faellt', 'rennt', 'schlurft', 'versteckt'].includes(act)) {   // Pose mit Schwung einnehmen, wer später im Bild steht, reagiert etwas später
      const k = popK(lt - idx * .06);
      [u.armL, u.armR].forEach(a => { a.rotation.x *= k; a.rotation.z *= k; });
    }
    const b = Math.sin(lt * 2.3 + seed * 1.7);   // atmen: nie ganz still
    u.torso.scale.y = u.torsoSY * (1 + .022 * b); u.head.position.y = u.headY + .04 * b;
    // blinzeln alle 0,9 bis 2,3 s, je Figur anders, ca. 4 Bilder lang (gemessene Werte aus mromidev/claude-animated-shorts, MIT; eigener Code)
    const p = BLINK_MIN + (seed % 5) * BLINK_STEP, ph = (lt + seed * 1.31 + .4) % p;
    const open = talks && vis ? vis : talks && lt < d * .92 ? clamp(Math.sin(lt * 17 + seed) * .5 + .5) * (.5 + .5 * Math.abs(Math.sin(lt * 4.3 + seed))) : 0;
    if (!ps) { setFace(fig, ph < BLINK_LEN, open); return; }
    // Mimik gehört zur Geste. Was im Skript steht (gefuehl), gilt, bis die Figur etwas anderes macht; beim Wechsel blinzelt sie
    const grund = u.faceL.mood, stark = ['biss', 'kaut', 'gaehn', 'schlaf', 'k_o', 'ruft', 'lachen'].includes(ps.miene), miene = ps.miene && (grund === 'neutral' || ps.schlag > 0 || stark) ? ps.miene : grund;
    setFace(fig, ph < BLINK_LEN || (ps.schlag > 0 && ps.seit < BLINK_LEN), open, miene, ps.blick);   // blinzelt auch, wenn die Geste wechselt
  }
  // Staubwolken: unter den Füßen beim Rennen und beim Aufprall nach dem Fallen (nur draußen)
  const PUFF = canvasTex(96, 96, (g, w, h) => {   // gemalte Staubwolke: feste runde Ballen, unten etwas dunkler, weicher Rand
    const B = [[48, 58, 22], [28, 62, 15], [68, 62, 16], [40, 40, 15], [60, 42, 13]];
    B.forEach(([x, y, r]) => { const gr = g.createRadialGradient(x - r * .3, y - r * .4, 1, x, y, r); gr.addColorStop(0, 'rgba(250,244,232,1)'); gr.addColorStop(.75, 'rgba(226,212,188,1)'); gr.addColorStop(1, 'rgba(206,190,164,0)'); g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); });
  });
  PUFF.magFilter = THREE.LinearFilter;
  // ---------- Gegenstände als gemalte 3D-Figur statt Sticker (seit 12.12.2026, Julius: „diese Sticker … wir brauchen da eine Alternative“) ----------
  // Nur Rundkopf-Videos: das gemalte Emoji wird eine dicke Holzfigur aus 9 Schichten (Seiten dunkler wie Holzkante). Sie steht im Licht der Szene,
  // wirft Schatten, dreht sich leicht (man sieht die Dicke) und liegt auf dem Baumstumpf oder in der Hand der Figur. Kein Strahlenkranz, nichts schwebt über dem Bild.
  const CUT_TEX = {};
  function qCanvas() {   // Fragezeichen für Rätsel-Szenen, gemalt wie die Gegenstände
    const S = 512, c = document.createElement('canvas'); c.width = c.height = S; const g = c.getContext('2d');
    g.font = '900 380px Poppins, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    g.lineWidth = 34; g.strokeStyle = '#15111a'; g.strokeText('?', S / 2, S / 2 + 20); g.fillStyle = '#f2c94c'; g.fillText('?', S / 2, S / 2 + 20);
    g.globalCompositeOperation = 'source-atop'; g.fillStyle = 'rgba(255,248,220,.35)'; g.fillRect(0, 0, S * .45, S); return c;
  }
  function cutout(ch, size) {
    const t = CUT_TEX[ch] || (CUT_TEX[ch] = (() => { const tx = new THREE.CanvasTexture(ch === '?' ? qCanvas() : paintedEmoji(ch).c); tx.encoding = THREE.sRGBEncoding; tx.anisotropy = 4; return tx; })());
    const g = new THREE.Group(), P = size / .7, geo = new THREE.PlaneGeometry(P, P), N = 9, th = size * .11;
    const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: t, alphaTest: .5 });
    const face = new THREE.MeshStandardMaterial({ map: t, alphaTest: .5, side: THREE.DoubleSide, roughness: .85 }), edge = new THREE.MeshStandardMaterial({ map: t, alphaTest: .5, side: THREE.DoubleSide, roughness: 1, color: '#5e4a3c' });
    for (let i = 0; i < N; i++) { const p = new THREE.Mesh(geo, i === 0 || i === N - 1 ? face : edge); p.position.z = th / 2 - i * th / (N - 1); p.castShadow = i === 0; p.customDepthMaterial = depth; g.add(p); }
    g.userData.lift = size * .48;   // Mitte über der Unterkante (das Emoji füllt ca. 70 % des Bildes)
    return g;
  }

  function puffs(world, lt) {
    if (!world.puffs) { world.puffs = Array.from({ length: 12 }, () => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: PUFF, transparent: true, depthWrite: false })); sp.visible = false; world.scene.add(sp); return sp; }); }
    let n = 0; const put = (x, y, z, age, life, sz) => { if (n >= world.puffs.length || age < 0 || age > life) return; const sp = world.puffs[n++]; const q = age / life; sp.visible = true; sp.position.set(x, y + .35 + q * .6, z); sp.scale.setScalar(sz * (.6 + q * 1.2)); sp.material.opacity = .95 * (1 - q * q); };
    world.puffs.forEach(sp => { sp.visible = false; });
    if (world.cut && world.pedTop) [-1, -.35, .35, 1].forEach((dx, j) => put(world.pedTop.x + dx * 1.1, world.pedTop.y - .2, world.pedTop.z + (j % 2 ? .5 : -.4), lt - .55 - j * .03, .9, 1.4));   // Staub, wenn der Gegenstand landet
    world.figs.forEach(f => {
      if (f.seat || f.extra) return;
      if (f.act === 'rennt') { const T = Math.PI / 10; for (let j = 0; j < 4; j++) { const s = Math.floor(lt / T) - j; if (s < 0) continue; put(f.x + (s % 2 ? .35 : -.35), .2, f.z + s * T * 7 - .4, lt - s * T, .9, 1.5); } }
      if (f.act === 'faellt') { const t0 = 1.45 / 2.2; [-1.6, -.6, .5, 1.4].forEach((dx, j) => put(f.x + 2.6 + dx * .9, .15, f.z + (j % 2 ? .5 : -.4), lt - t0 - j * .03, 1.1, 2.2)); }
    });
  }

  // ---------- Tiere (seit 12.12.2026, Julius: „Tiere dann auch, ein bisschen voller“) ----------
  // Aus einfachen Formen mit gemaltem Fell (cloth), Nase nach +x wie die Modelle. Etwa so groß wie neben einer 5,6 hohen Figur.
  const TIERE = {
    hund: { col: '#a8743e', len: 2, dick: .9, bein: .9, kopf: .46, ohr: 'haengend', schwanz: 'hoch' },
    katze: { col: '#d98a3d', len: 1.5, dick: .62, bein: .62, kopf: .36, ohr: 'spitz', schwanz: 'lang' },
    kuh: { col: '#f2efe8', fleck: '#2b2622', len: 3.6, dick: 1.75, bein: 1.4, kopf: .62, ohr: 'seite', horn: 1, schnauze: '#e8b8a8', schwanz: 'haengt' },
    schaf: { col: '#f4f1e8', haut: '#3a302a', len: 2.2, dick: 1.4, bein: .85, kopf: .42, ohr: 'seite', wolle: 1, schwanz: 'kurz' },
    pferd: { col: '#7a4a2a', maehne: '#2b1e16', len: 3.6, dick: 1.45, bein: 2.1, kopf: .52, hals: 1, ohr: 'spitz', schwanz: 'haengt', schnauze: '#5a3420' },
    schwein: { col: '#eea6a0', len: 2.2, dick: 1.3, bein: .55, kopf: .55, ohr: 'spitz', schnauze: '#e0868a', ruessel: 1, schwanz: 'kurz' },
    ziege: { col: '#e8e2d4', len: 2, dick: 1, bein: 1.1, kopf: .42, ohr: 'seite', horn: 1, bart: 1, schwanz: 'kurz' },
    huhn: { vogel: 1, col: '#f4f1e8', kamm: '#c8382e', schnabel: '#e8a838', gr: .5 },
    ente: { vogel: 1, col: '#f2e6a0', schnabel: '#e8902e', gr: .55, flach: 1 },
    vogel: { flieger: 1, col: '#5b6b86' },
  };
  function animal(kind, seed = 1) {
    const T = TIERE[kind] || TIERE.hund, g = new THREE.Group(), u = { kind, legs: [], wings: [] };
    const add = (geo, m, x, y, z, par = g) => { const me = new THREE.Mesh(geo, m); at(me, x, y, z); me.castShadow = true; par.add(me); return me; };
    const fur = cloth(T.col), ink = mat('#1a1416');
    if (T.flieger) {   // Vogel am Himmel: Körper und zwei Flügel, die schlagen
      add(new THREE.SphereGeometry(.35, 12, 8), mat(T.col), 0, 0, 0).scale.set(1.7, .62, .62);
      add(new THREE.SphereGeometry(.2, 10, 8), mat(T.col), .56, .1, 0); const sn = add(new THREE.ConeGeometry(.07, .26, 6), mat('#e0a030'), .82, .08, 0); sn.rotation.z = -Math.PI / 2;
      const st = add(new THREE.ConeGeometry(.2, .6, 4), mat(T.col), -.72, .02, 0); st.rotation.z = -Math.PI / 2; st.scale.z = .5;
      const fl = new THREE.Shape(); fl.moveTo(-.28, 0); fl.lineTo(.3, 0); fl.quadraticCurveTo(.26, .8, -.32, 1.5); fl.quadraticCurveTo(-.34, .7, -.28, 0);
      [-1, 1].forEach(sz => { const w = new THREE.Group(); at(w, 0, 0, sz * .2); g.add(w); const fm = add(new THREE.ExtrudeGeometry(fl, { depth: .05, bevelEnabled: false }), mat(T.col), 0, 0, 0, w); fm.rotation.x = sz * Math.PI / 2; w.userData.s = sz; u.wings.push(w); });
      g.userData = u; return g;
    }
    if (T.vogel) {   // Huhn, Ente: runder Körper auf zwei dünnen Beinen
      const k = T.gr, body = add(new THREE.SphereGeometry(k, 16, 12), fur, 0, k * 1.5, 0); body.scale.set(1.25, 1, .95);
      const head = new THREE.Group(); at(head, k * .95, k * 2.3, 0); g.add(head); u.head = head;
      add(new THREE.SphereGeometry(k * .48, 14, 10), fur, 0, 0, 0, head);
      add(new THREE.ConeGeometry(k * .16, k * .5, 8), mat(T.schnabel), k * .55, -.04, 0, head).rotation.z = -Math.PI / 2;
      if (T.flach) head.children[1].scale.set(1.4, 1, 1.8);
      if (T.kamm) add(new THREE.SphereGeometry(k * .2, 8, 6), mat(T.kamm), 0, k * .45, 0, head).scale.set(1.3, 1, .5);
      [-1, 1].forEach(sz => add(new THREE.SphereGeometry(.05, 6, 4), ink, k * .3, k * .12, sz * k * .36, head));
      add(new THREE.SphereGeometry(k * .4, 10, 8), fur, -k * 1.15, k * 1.8, 0).scale.set(1, 1.2, .6);
      if (!T.flach) [-1, 1].forEach(sz => { const p = new THREE.Group(); at(p, 0, k * .9, sz * k * .35); g.add(p); add(new THREE.CylinderGeometry(.04, .04, k * .9, 6), mat(T.schnabel), 0, -k * .45, 0, p); u.legs.push(p); });
      g.userData = u; return g;
    }
    // Vierbeiner: Körper, vier Beine (Drehpunkt an der Hüfte), Hals und Kopf, Ohren, Schwanz
    const L = T.len, D = T.dick, H = T.bein, by = H + D * .38;
    const body = add(new THREE.SphereGeometry(.5, 20, 14), fur, 0, by, 0); body.scale.set(L, D, D * .85);
    if (T.wolle) for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2; add(new THREE.SphereGeometry(D * .28, 10, 8), fur, Math.cos(a) * L * .32, by + D * .22 + (k % 2) * .1, Math.sin(a) * D * .3); }
    if (T.fleck) for (let k = 0; k < 4; k++) { const r = R(seed * 13 + k + 3); add(new THREE.SphereGeometry(D * .22, 10, 8), cloth(T.fleck), (r() - .5) * L * .6, by + D * .25, (k % 2 ? 1 : -1) * D * .3).scale.set(1.4, 1, .55); }
    const legM = T.haut ? mat(T.haut) : fur;
    [[1, 1], [1, -1], [-1, 1], [-1, -1]].forEach(([sx, sz]) => {
      const p = new THREE.Group(); at(p, sx * L * .3, H + .1, sz * D * .26); g.add(p);
      add(new THREE.CylinderGeometry(D * .13, D * .11, H + .1, 8), legM, 0, -(H + .1) / 2, 0, p);
      add(new THREE.SphereGeometry(D * .13, 8, 6), mat('#2b2420'), 0, -H, .02, p).scale.y = .6; u.legs.push(p);
    });
    const neck = new THREE.Group(); at(neck, L * .42, by + D * .15, 0); g.add(neck); u.head = neck;
    let hx = T.kopf * .9, hy = D * .3;
    if (T.hals) { const n = add(new THREE.CylinderGeometry(D * .22, D * .3, D * 1.1, 12), fur, D * .25, D * .45, 0, neck); n.rotation.z = -.55; hx = D * .55; hy = D * 1; if (T.maehne) { const m = add(new THREE.BoxGeometry(D * .16, D * 1.1, D * .12), mat(T.maehne), D * .1, D * .55, 0, neck); m.rotation.z = -.55; } }
    const hd = add(new THREE.SphereGeometry(T.kopf, 16, 12), T.haut ? mat(T.haut) : fur, hx, hy, 0, neck); hd.scale.set(T.hals ? 1.7 : 1.15, 1, .9);
    if (T.schnauze) { const sn = add(new THREE.SphereGeometry(T.kopf * .5, 12, 10), mat(T.schnauze), hx + T.kopf * (T.hals ? 1.35 : .95), hy - T.kopf * .2, 0, neck); sn.scale.set(T.ruessel ? .5 : .9, .8, 1); }
    else add(new THREE.SphereGeometry(T.kopf * .22, 8, 6), ink, hx + T.kopf * 1.12, hy, 0, neck);
    [-1, 1].forEach(sz => add(new THREE.SphereGeometry(T.kopf * .13, 8, 6), ink, hx + T.kopf * (T.hals ? .95 : .7), hy + T.kopf * .3, sz * T.kopf * .55, neck));
    [-1, 1].forEach(sz => {
      if (T.ohr === 'spitz') add(new THREE.ConeGeometry(T.kopf * .28, T.kopf * .6, 6), T.haut ? mat(T.haut) : fur, hx - T.kopf * .1, hy + T.kopf * .95, sz * T.kopf * .45, neck);
      else { const e = add(new THREE.SphereGeometry(T.kopf * .3, 10, 8), T.haut ? mat(T.haut) : fur, hx - T.kopf * .15, hy + (T.ohr === 'haengend' ? -.05 : T.kopf * .4), sz * T.kopf * (T.ohr === 'haengend' ? .85 : 1.05), neck); e.scale.set(.6, T.ohr === 'haengend' ? 1.5 : .6, 1); }
      if (T.horn) add(new THREE.ConeGeometry(T.kopf * .13, T.kopf * .55, 6), mat('#e8dcc0'), hx - T.kopf * .05, hy + T.kopf * 1.05, sz * T.kopf * .4, neck).rotation.x = sz * .5;
    });
    if (T.bart) add(new THREE.ConeGeometry(T.kopf * .15, T.kopf * .5, 6), fur, hx + T.kopf * .8, hy - T.kopf * .8, 0, neck).rotation.z = Math.PI;
    const tail = new THREE.Group(); at(tail, -L * .48, by + D * .2, 0); g.add(tail); u.tail = tail;
    const tl = T.schwanz === 'lang' ? D * 1.3 : T.schwanz === 'kurz' ? D * .3 : D * .9, tm = T.maehne ? mat(T.maehne) : fur;
    const tt = add(new THREE.CylinderGeometry(D * .06, D * .1, tl, 8), tm, 0, T.schwanz === 'haengt' ? -tl / 2 : tl / 2, 0, tail);
    tail.rotation.z = T.schwanz === 'haengt' ? -.25 : T.schwanz === 'kurz' ? .9 : .6;
    if (T.schwanz === 'haengt' && T.fleck) add(new THREE.SphereGeometry(D * .09, 8, 6), cloth(T.fleck), 0, -tl, 0, tail);
    tt.userData.keep = 1;
    g.userData = u; return g;
  }
  // Bewegung je Tier: läuft (Beine im Kreuzgang), grast (Kopf runter), sonst ruhig mit Schwanzwedeln; Vögel flattern
  function animTier(a, lt) {
    const o = a.obj, u = o.userData, s = lt * (a.act === 'laeuft' ? 9 : 2) + a.seed;
    if (u.wings.length) { u.wings.forEach(w => { w.rotation.x = w.userData.s * Math.sin(lt * 14 + a.seed) * .7; }); return; }
    u.legs.forEach((p, k) => { p.rotation.z = a.act === 'laeuft' ? Math.sin(s + (k === 0 || k === 3 ? 0 : Math.PI)) * .5 : 0; });
    if (u.head) u.head.rotation.z = a.act === 'grast' ? -.7 - Math.max(0, Math.sin(lt * 1.3 + a.seed)) * .25 : a.act === 'pickt' ? -Math.max(0, Math.sin(lt * 5 + a.seed)) * .9 : Math.sin(lt * .8 + a.seed) * .08;
    if (u.tail) u.tail.rotation.x = Math.sin(lt * (u.kind === 'hund' ? 14 : 3) + a.seed) * (u.kind === 'hund' ? .5 : .2);
  }
  // ---------- Monster ----------
  function monster(kind, sc) {
    if (kind === 'zombie') return blocky({ shirt: '#4d6b8a', pants: '#3a3a2e', skin: '#7fae5c', mood: 'wut', arms: '#7fae5c' });
    if (kind === 'geist') { const g = blocky({ shirt: '#eef2ff', pants: '#eef2ff', skin: '#f4f6ff', glow: '#1b1430', matOpts: { transparent: true, opacity: .55, emissive: '#b8c6ff', emissiveIntensity: .5 } }); g.userData.legL.visible = g.userData.legR.visible = false; return g; }
    // Schatten: viel zu groß, ganz schwarz, leuchtende Augen
    const g = blocky({ shirt: '#050407', pants: '#050407', skin: '#050407', arms: '#050407', glow: sc.augen || '#ff2a1f', matOpts: { roughness: 1 } });
    g.userData.armL.scale.y = g.userData.armR.scale.y = 1.6; g.scale.set(1, 1.45, 1);
    const eyeLight = new THREE.PointLight(sc.augen || '#ff2a1f', 1.2, 6); at(eyeLight, 0, 4.7, 1.2); g.add(eyeLight);
    return g;
  }

  // ---------- Orte aus Klötzen ----------
  const NIGHT = new Set(['nacht', 'strasse', 'friedhof', 'spukhaus', 'dunkelwald', 'keller', 'kinderzimmer', 'krankenhaus']);
  const INDOOR = { haus: ['#cdb48f', '#8a5a34'], kinderzimmer: ['#7c93b8', '#9a7350'], keller: ['#4a4450', '#2e2a30'], schule: ['#a9c4a0', '#8f6a48'],
    buero: ['#c7cfd8', '#6c7480'], labor: ['#d4e4ea', '#8a9ca8'], krankenhaus: ['#a8c8bc', '#7f9a90'] };
  function place(scene, ort, dark, world) {
    const rnd = R(ort.length * 97 + 13);
    if (INDOOR[ort]) {
      const [wall, floor] = INDOOR[ort];
      const fl = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ map: tileTex(floor, 'rgba(0,0,0,.25)', 10), roughness: .9 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; scene.add(fl);
      const wm = new THREE.MeshStandardMaterial({ map: tileTex(wall, 'rgba(0,0,0,.12)', 6), roughness: .95 });
      const back = new THREE.Mesh(new THREE.BoxGeometry(24, 12, .6), wm); at(back, 0, 6, -10); back.receiveShadow = true; scene.add(back);
      [-1, 1].forEach(s => { const side = new THREE.Mesh(new THREE.BoxGeometry(.6, 12, 30), wm); at(side, s * 9, 6, 2); side.receiveShadow = true; scene.add(side); });
      const ceil = box(24, .6, 30, '#2a2630'); at(ceil, 0, 11, 2); scene.add(ceil);
      // Tür und Fenster in der Rückwand
      const door = box(3, 6, .3, '#5a3a22'); at(door, -4, 3, -9.6); scene.add(door); world.door = door;
      const knob = box(.3, .3, .3, '#d9b13b', { metalness: .6 }); at(knob, -2.9, 3, -9.4); scene.add(knob);
      const win = box(4, 3, .2, dark ? '#1a2550' : '#a8dcff', { emissive: dark ? '#1a2550' : '#a8dcff', emissiveIntensity: dark ? .6 : .5 }); at(win, 4, 6.5, -9.6); scene.add(win);
      [[4, 6.5, 4.4, .4], [4, 6.5, .4, 3.4]].forEach(([x, y, w, h]) => { const fr = box(w, h, .4, '#e8e2d6'); at(fr, x, y, -9.5); scene.add(fr); });
      if (ort === 'kinderzimmer') { const bed = box(4, 1.2, 6, '#e8e2d6'); at(bed, 5.5, .6, -5); scene.add(bed); const blanket = box(4.1, .5, 4, '#c94f6d'); at(blanket, 5.5, 1.35, -4); scene.add(blanket); const wardrobe = box(3.5, 8, 2, '#6b4428'); at(wardrobe, -6.8, 4, -7.5); scene.add(wardrobe); world.closet = wardrobe; }
      else if (ort === 'keller') { for (let k = 0; k < 6; k++) { const c = box(1.6, 1.6, 1.6, '#8a6a44'); at(c, -7 + rnd() * 3, .8 + (k % 3 === 2 ? 1.6 : 0), -8 + k * 1.3); c.rotation.y = rnd() * .5; scene.add(c); } const pipe = box(24, .4, .4, '#6c6f78', { metalness: .5 }); at(pipe, 0, 10, -9); scene.add(pipe); }
      else if (ort === 'schule' || ort === 'krankenhaus') { for (let k = 0; k < 7; k++) { const l = box(1.4, 5, 1, ort === 'schule' ? '#3a6fb0' : '#e8efe9'); at(l, -8.2, 2.5, -8 + k * 1.6); scene.add(l); } }
      else { const table = box(4, .4, 2.5, '#7a5230'); at(table, 5, 2.4, -6); scene.add(table); [[-1.7, -1], [1.7, -1], [-1.7, 1], [1.7, 1]].forEach(([x, z]) => { const leg = box(.3, 2.2, .3, '#5a3a22'); at(leg, 5 + x, 1.1, -6 + z * .9); scene.add(leg); }); const sofa = box(5, 2, 2, '#4f6a9a'); at(sofa, -5, 1, -7.5); scene.add(sofa); }
      // Deckenlampe (flackert im Dunkeln)
      const bulb = box(.6, .6, .6, '#fff2c0', { emissive: '#fff2c0', emissiveIntensity: 2 }); at(bulb, 0, 9.6, -2); scene.add(bulb);
      const cord = box(.08, 1.2, .08, '#111'); at(cord, 0, 10.3, -2); scene.add(cord);
      const lamp = new THREE.PointLight('#ffd89a', dark ? 1.1 : 1.6, 28, 1.6); at(lamp, 0, 9, -2); lamp.castShadow = true; lamp.shadow.mapSize.set(512, 512); scene.add(lamp);
      world.flicker = { lamp, bulb, base: lamp.intensity };
      world.indoor = true;
      return { sky: dark ? '#05040a' : '#2a2630', far: 34 };
    }
    // draußen
    const night = dark || NIGHT.has(ort);
    const grassCol = NEON ? '#1d2f3a' : HELL && !night ? '#e6e1d8' : { friedhof: '#2f3a2c', dunkelwald: '#1d2a1c', strasse: '#3a3a40', stadt: '#555a60', wueste: '#d9b46a', strand: '#e4cc8a', meer: '#2d6e96' }[ort] || (night ? '#2f4a2c' : COMIC ? '#2c7a1e' : '#5fae4f');
    const PAINT = ROUND && !['stadt', 'strasse', 'meer'].includes(ort);   // Wahre Geschichte: gemalter Boden mit Erde und Gras
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(COMIC ? 640 : 200, COMIC ? 640 : 200), new THREE.MeshStandardMaterial(PAINT ? { map: paintTex(night ? '#3a5a34' : ort === 'wueste' || ort === 'strand' ? '#d9b46a' : '#7fa94a', night ? '#3e3428' : '#9a7a52'), roughness: 1 } : COMIC ? { color: grassCol, roughness: 1 } : { map: KINO ? pixTex(grassCol, 70) : tileTex(grassCol, 'rgba(0,0,0,.18)', 50), roughness: 1 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; scene.add(fl);
    if (PAINT) szProps(scene, ort, night);
    else if (KINO && !night && !NEON && !['stadt', 'strasse', 'wueste', 'strand', 'meer'].includes(ort)) kinoTufts(scene, grassCol);
    const houses = ort === 'strasse' || ort === 'stadt' || ort === 'dorf' || ort === 'nacht' || ort === 'spukhaus';
    if (ort === 'strasse' || ort === 'stadt' || ort === 'nacht') {
      const sunny = COMIC && !night;   // Comic-Stadt am Tag: hellere Straße mit Gehweg statt schwarzem Band (Stadt-Woche 12/2026)
      const road = box(7, .1, 200, sunny ? '#5a6070' : '#26262c'); at(road, 0, .05, 0); scene.add(road);
      if (sunny) [-1, 1].forEach(s => { const walk = box(3.2, .3, 200, '#d8d2c4'); at(walk, s * 5.1, .15, 0); scene.add(walk); const kerb = box(.3, .34, 200, '#f2eee4'); at(kerb, s * 3.55, .17, 0); scene.add(kerb); });
      for (let z = -90; z < 90; z += 6) { const stripe = box(.4, .12, 2.5, '#d9d2a6'); at(stripe, 0, .06, z); scene.add(stripe); }
      for (let z = -60; z < 30; z += (COMIC && !night ? 28 : 14)) [-1, 1].forEach(s => { const pole = box(.35, 9, .35, '#3a3c44'); at(pole, s * 5, 4.5, z); scene.add(pole); const arm = box(1.6, .3, .3, '#3a3c44'); at(arm, s * 4.3, 8.9, z); scene.add(arm); const head = box(.8, .3, .8, '#fff2c0', { emissive: '#ffe6a0', emissiveIntensity: night ? 2.2 : .2 }); at(head, s * 3.6, 8.7, z); scene.add(head); if (night && z > -40 && (z / 14 + s) % 2 === 0) { const l = new THREE.PointLight('#ffcf7a', 1.3, 18, 1.5); at(l, s * 3.6, 8, z); scene.add(l); } });
    }
    if (houses && COMIC && !night && ort !== 'spukhaus') {   // Comic-Stadt: bunte Häuser dicht an der Straße, Fenster mit Rahmen, Türen, Bäumchen
      const COLS = ['#7ec8f2', '#ffd45c', '#ff9aa8', '#8fe0b0', '#ffb062', '#c7a6ff'], ROOFS = ['#e0533f', '#3f6fd8', '#2f9e5a', '#8a4fd0'];
      const off = ort === 'dorf' ? 11 : 7.4;
      for (let z = -78; z < 14; z += 9.5) [-1, 1].forEach(s => {
        const w = 6 + rnd() * 2.5, h = 7 + rnd() * 6, col = COLS[Math.floor(rnd() * COLS.length)], cx = s * (off + w / 2);
        const hs = box(w, h, 8.4, col); at(hs, cx, h / 2, z); scene.add(hs);
        const roof = box(w + .9, 1.1, 9.2, ROOFS[Math.floor(rnd() * ROOFS.length)]); at(roof, cx, h + .55, z); scene.add(roof);
        const front = s * off - s * .12;   // Fassade zur Straße
        for (let fy = 3.2; fy < h - 1.5; fy += 3.1) for (const fz of [-2.2, 2.2]) {
          const fr = box(.22, 1.9, 1.9, '#ffffff'); at(fr, front, fy, z + fz); scene.add(fr);
          const gl = box(.26, 1.4, 1.4, '#3d7fd6', { emissive: '#1d4f9a', emissiveIntensity: .25 }); at(gl, front - s * .04, fy, z + fz); scene.add(gl);
        }
        const dr = box(.24, 2.6, 1.5, '#7a4a2a'); at(dr, front, 1.3, z); scene.add(dr);
        if (rnd() > .45 && z < -4) { const tz = z + 4.75, tr = box(.6, 3, .6, '#7a4a2a'); at(tr, s * 5.6, 1.8, tz); scene.add(tr); const cr = box(2.4, 2.4, 2.4, '#4fbf5a'); at(cr, s * 5.6, 4.2, tz); scene.add(cr); }
      });
    } else if (houses) for (let z = -70; z < 20; z += 12) [-1, 1].forEach((s, k) => {
      const w = 7 + rnd() * 3, h = 6 + rnd() * 5, col = night ? ['#3b3446', '#2e3646', '#463a34'][Math.floor(rnd() * 3)] : ['#d9c3a0', '#c7d2e0', '#e0b8a0'][Math.floor(rnd() * 3)];
      const hs = box(w, h, 8, col); at(hs, s * (11 + w / 2), h / 2, z); scene.add(hs);
      const roof = box(w + .8, 1.2, 8.8, night ? '#2a1e22' : '#b3473a'); at(roof, s * (11 + w / 2), h + .6, z); scene.add(roof);
      for (let k2 = 0; k2 < 2; k2++) { const lit = night && rnd() > .7; const wn = box(.2, 1.6, 1.6, lit ? '#ffcf7a' : '#151821', { emissive: lit ? '#ffb347' : '#000000', emissiveIntensity: lit ? 1.4 : 0 }); at(wn, s * 10.95, h * .6, z - 2 + k2 * 4); scene.add(wn); }
    });
    if (ort === 'spukhaus') { const hs = box(14, 12, 10, '#2a2533'); at(hs, 0, 6, -26); scene.add(hs); const roof = box(15, 1.5, 11, '#17121c'); at(roof, 0, 12.75, -26); scene.add(roof); const top = box(6, 4, 6, '#2a2533'); at(top, 3, 15, -26); scene.add(top); [[-4, 8], [4, 8], [-4, 3.5]].forEach(([x, y], k) => { const wn = box(2.2, 2.6, .3, k === 1 ? '#ffcf7a' : '#0c0a10', { emissive: k === 1 ? '#ffb347' : '#000000', emissiveIntensity: k === 1 ? 1.6 : 0 }); at(wn, x, y, -20.9); scene.add(wn); }); const door = box(2.6, 4.4, .3, '#120c10'); at(door, 3.5, 2.2, -20.9); scene.add(door); world.door = door; }
    if (!PAINT && (ort === 'wald' || ort === 'dunkelwald' || ort === 'feld' || ort === 'friedhof' || ort === 'dorf')) {
      const n = ort === 'feld' ? 10 : 40;
      for (let k = 0; k < n; k++) { const x = (rnd() - .5) * 70, z = -rnd() * 70 + 8; if ((Math.abs(x) < 5 && z > -30) || (KINO && z > -4)) continue; const h = 6 + rnd() * 6, trunk = box(1, h, 1, ort === 'dunkelwald' || ort === 'friedhof' ? '#1c1418' : '#6b4428'); at(trunk, x, h / 2, z); scene.add(trunk);
        if (ort !== 'friedhof' && ort !== 'dunkelwald') { const lv = box(4, 3.5, 4, night ? '#1f3d22' : '#3f9a48'); at(lv, x, h + 1, z); scene.add(lv); const lv2 = box(2.6, 2, 2.6, night ? '#1f3d22' : '#4fb558'); at(lv2, x, h + 3.5, z); scene.add(lv2); }
        else { const br = box(3, .5, .5, '#1c1418'); at(br, x + .8, h * .8, z); br.rotation.z = .5; scene.add(br); } }
    }
    if (ort === 'friedhof') for (let k = 0; k < 18; k++) { const x = (rnd() - .5) * 26, z = -rnd() * 40 + 2; if (Math.abs(x) < 2.5) continue; const g = box(1.8, 2.4 + rnd(), .5, '#7d7a88'); at(g, x, 1.2, z); g.rotation.z = (rnd() - .5) * .25; scene.add(g); }
    return { sky: night ? '#0b0d1e' : '#8fcff5', far: night ? 62 : 120, night };
  }

  // ---------- 3D-Modell (Szene "modell", seit 04.12.2026) ----------
  // Fertige Modelle aus modelle.js ("modell": "zug") oder eigene Teile aus dem Skript ("modell": {"teile": [...]}).
  const COLS = { rot: '#d63a2f', blau: '#2f6fd6', gelb: '#f2b52a', gruen: '#3c9e57', lila: '#7a4bc4', navy: '#2a3f8f', weiss: '#f2f2f5',
    schwarz: '#1b1b20', grau: '#7d7a88', braun: '#6b4428', orange: '#f08a24', silber: '#c7ccd4', holz: '#8a6a44', glas: '#9fd3ff' };
  const FORM = { kiste: 'kiste', rolle: 'rolle', rad: 'rad', kugel: 'kugel', kegel: 'kegel' };
  const partOf = t => ({ f: FORM[t.f || t.form] || 'kiste', p: t.p || t.pos || [0, 1, 0], g: t.g || t.groesse || [1, 1, 1],
    c: COLS[t.c || t.farbe] || t.c || t.farbe || '#c7ccd4', d: t.d || t.dreh, l: t.l || t.leuchtet, m: t.m || t.metall, gl: t.gl || t.glas || (t.farbe === 'glas'),
    n: t.n || t.name, gr: t.gr || t.gruppe });
  function meshOf(t) {
    const [w, h, d] = t.g; let geo;
    if (t.f === 'rolle') geo = new THREE.CylinderGeometry(w / 2, w / 2, h, 28);
    else if (t.f === 'rad') { geo = new THREE.CylinderGeometry(w / 2, w / 2, h, 28); geo.rotateX(Math.PI / 2); }   // Achse nach vorn: von der Seite rund
    else if (t.f === 'kugel') { geo = new THREE.SphereGeometry(.5, 28, 18); geo.scale(w, h, d); }
    else if (t.f === 'kegel') geo = new THREE.ConeGeometry(w / 2, h, 28);
    else geo = new THREE.BoxGeometry(w, h, d);
    const o = t.l ? { emissive: t.c, emissiveIntensity: 1.6 } : t.m ? { metalness: .55, roughness: .38 } : t.gl ? { metalness: .25, roughness: .12 } : {};
    const m = new THREE.Mesh(geo, mat(t.c, o)); m.castShadow = !t.l; m.receiveShadow = true;
    m.position.set(t.p[0], t.p[1], t.p[2]);
    if (t.d) m.rotation.set(t.d[0] * Math.PI / 180, t.d[1] * Math.PI / 180, t.d[2] * Math.PI / 180);
    m.userData.part = t; return m;
  }
  function buildModel(spec) {
    const lib = window.MODELLE || {};
    const def = typeof spec === 'string' ? lib[spec] : Array.isArray(spec) ? { teile: spec } : spec;
    if (!def || !(def.teile || []).length) return null;
    const grp = new THREE.Group(), body = new THREE.Group(), ground = new THREE.Group(); grp.add(body);
    const pivots = {}, wheels = [], flames = [];
    Object.entries(def.gruppen || {}).forEach(([k, g]) => { const pv = new THREE.Group(), c = g.mitte || [0, 0, 0]; pv.position.set(c[0], c[1], c[2]); body.add(pv); pivots[k] = { obj: pv, spin: g.spin || 'z', tempo: g.tempo == null ? 1 : g.tempo }; });
    def.teile.slice(0, 120).map(partOf).forEach(t => {
      const m = meshOf(t);
      if (t.gr && pivots[t.gr]) { m.position.sub(pivots[t.gr].obj.position); pivots[t.gr].obj.add(m); } else body.add(m);
      if (t.f === 'rad') wheels.push(m);
      if (t.n === 'flamme') flames.push(m);
    });
    (def.boden || []).slice(0, 80).map(partOf).forEach(t => ground.add(meshOf(t)));
    const animals = (def.tiere || []).map((t, k) => { const a = animal(t.art, k + 2); a.position.set(...t.p); body.add(a); return { obj: a, act: 'steht', seed: k + 2, inModel: true }; });
    return { grp, body, ground, pivots: Object.values(pivots), wheels, flames, hoch: !!def.hoch, blick: def.blick, platz: def.platz, animals };
  }

  // Stil "comic": dünne schwarze Tinten-Kanten auf allen Blöcken (wie gezeichnet), Boden, Himmel und Licht-Sprites bleiben ohne
  const INK_MAT = new THREE.LineBasicMaterial({ color: '#120e16' }), INK_HULL = new THREE.MeshBasicMaterial({ color: '#120e16', side: THREE.BackSide });
  const TOON_GRAD = (() => { const d = new Uint8Array([90, 90, 90, 255, 170, 170, 170, 255, 255, 255, 255, 255]); const t = new THREE.DataTexture(d, 3, 1); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();
  const TOONS = new Map();
  function toon(m) {
    if (TOONS.has(m)) return TOONS.get(m);
    const t = new THREE.MeshToonMaterial({ color: m.color, map: m.map, gradientMap: TOON_GRAD, emissive: m.emissive, emissiveIntensity: m.emissiveIntensity, emissiveMap: m.emissiveMap, side: m.side, vertexColors: m.vertexColors, alphaTest: m.alphaTest });
    TOONS.set(m, t); return t;
  }
  function inkLines(scene) {
    const add = [];
    scene.updateMatrixWorld(true);
    scene.traverse(o => { if (!o.isMesh || !o.geometry || o.renderOrder < 0) return; const p = o.geometry.parameters || {}, m = o.material;
      if (!m || Array.isArray(m) || m.transparent || m.blending !== THREE.NormalBlending || m.side === THREE.BackSide || p.openEnded) return;   // Lichtkegel, Glas, Himmel: keine Kontur
      if (m.isMeshStandardMaterial) o.material = toon(m);   // Zellschattierung: 3 harte Helligkeitsstufen statt weicher Verläufe (wie gemalt)
      if (o.geometry.type === 'PlaneGeometry' || o.geometry.type === 'CircleGeometry' || o.geometry.type === 'SphereGeometry' && (p.radius || 0) > 50) return;
      if (Math.max(p.width || 0, p.height || 0, p.depth || 0) > 60) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      const sz = o.geometry.boundingBox.getSize(new THREE.Vector3()), ws0 = o.getWorldScale(new THREE.Vector3()); if (Math.max(sz.x * ws0.x, sz.y * ws0.y, sz.z * ws0.z) < .45) return;   // Grashalme und Krümel ohne Linie
      // Kontur: schwarze Rückseiten-Hülle, an jeder Seite ca. 0,05 Einheiten größer (dicke Linie wie im Comic) plus feine Kanten
      // weit entfernte Dinge (Wolken, Berge der Stadt) bekommen eine dickere Linie, damit sie wie gezeichnet bleiben
      const wp = o.getWorldPosition(new THREE.Vector3()), ws = o.getWorldScale(new THREE.Vector3()), th = .1 * Math.max(1, Math.hypot(wp.x, wp.z) / 22);
      const hull = new THREE.Mesh(o.geometry, INK_HULL); hull.scale.set(1 + th / Math.max(sz.x * ws.x, .05), 1 + th / Math.max(sz.y * ws.y, .05), 1 + th / Math.max(sz.z * ws.z, .05));
      const ct = o.geometry.boundingBox.getCenter(new THREE.Vector3()); hull.position.set(-ct.x * (hull.scale.x - 1), -ct.y * (hull.scale.y - 1), -ct.z * (hull.scale.z - 1));
      const l = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 28), INK_MAT); l.raycast = hull.raycast = () => {}; add.push([o, ['CylinderGeometry', 'SphereGeometry', 'ConeGeometry'].includes(o.geometry.type) ? null : l, hull]); });   // runde Formen: nur die Hülle, sonst Streifen
    add.slice(0, 1500).forEach(([o, l, hull]) => l ? o.add(l, hull) : o.add(hull));
  }
  // Stil "retro": Bild in grobe Pixel, wenige Farben mit Raster-Dithering (wie alte Konsolen-Spiele)
  const RET = RETRO ? (() => { const c = document.createElement('canvas'); c.width = Math.round(RW / 5); c.height = Math.round(RH / 5); return { c, x: c.getContext('2d', { willReadFrequently: true }) }; })() : null;
  const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  function retroFX(ctx) {
    const { c, x } = RET; x.imageSmoothingEnabled = true; x.drawImage(ctx.canvas, 0, 0, c.width, c.height);
    const im = x.getImageData(0, 0, c.width, c.height), d = im.data, L = 6, st = 255 / (L - 1);
    for (let y = 0; y < c.height; y++) for (let xx = 0; xx < c.width; xx++) { const i = (y * c.width + xx) * 4, b = (BAYER[(y & 3) * 4 + (xx & 3)] / 16 - .5) * st;
      for (let k = 0; k < 3; k++) d[i + k] = Math.round(clamp((d[i + k] * 1.08 + b) / 255) * (L - 1)) * st; }
    x.putImageData(im, 0, 0);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.imageSmoothingEnabled = false; ctx.drawImage(c, 0, 0, RW, RH); ctx.imageSmoothingEnabled = true; ctx.restore();
  }

  // ---------- Welt je Einstellung ----------
  const cache = {};
  function build(sc) {
    const scene = new THREE.Scene(), world = { scene, figs: [] };
    const gruselig = PLAN.stimmung === 'gruselig' || PLAN.stimmung === 'mysterioes';
    const ort = sc.ort || (sc.typ === 'horror' ? 'keller' : 'strasse');
    const dark = gruselig || NIGHT.has(ort) || sc.typ === 'horror' || sc.licht === 'nacht';   // licht nacht: Erklärung in tiefem Nachtblau (Wahre Geschichte)
    const env = place(scene, ort, dark, world);
    if (sc.typ === 'modell') {
      const md = buildModel(sc.modell || 'auto');
      if (md) {   // Fahrzeuge schräg zur Kamera (im Hochformat passt so die Länge ins Bild und es wirkt tiefer), hohe Modelle fast gerade
        const blick = sc.blick || md.blick || (md.hoch ? 'vorne' : 'schraeg');
        md.ry = blick === 'seite' ? 0 : blick === 'vorne' ? -.3 : blick === 'hinten' ? 2.2 : -.95;
        md.grp.rotation.y = md.ry; md.ground.rotation.y = md.ry; scene.add(md.grp, md.ground);
        md.grp.updateMatrixWorld(true); md.wbb = new THREE.Box3().setFromObject(md.body); md.size = md.wbb.getSize(new THREE.Vector3());
        world.model = md;
      }
    }
    if (KINO && !world.indoor) kinoSky(scene, world, env.night || dark || NEON, ort);
    else {
      const skyC = HELL && !dark ? '#e9eef5' : env.sky;   // Stil "hell": helle, ruhige Studio-Welt (Bright minimal)
      scene.background = new THREE.Color(skyC);
      scene.fog = new THREE.Fog(skyC, dark ? 14 : HELL ? 30 : 24, HELL ? env.far * 1.4 : env.far);
      scene.add(new THREE.HemisphereLight(dark ? '#6a7ab0' : HELL ? '#ffffff' : '#cfe8ff', dark ? '#1c1626' : HELL ? '#c9c2b8' : '#5a4a3a', dark ? .75 : HELL ? 1.25 : .9));
      const moon = new THREE.DirectionalLight(dark ? '#9fb4ff' : '#fff4dc', dark ? .8 : 1.3); at(moon, 12, 25, 14); moon.castShadow = true;
      moon.shadow.mapSize.set(1024, 1024); Object.assign(moon.shadow.camera, { left: -25, right: 25, top: 25, bottom: -25, far: 80 }); scene.add(moon);
      if (KINO) kinoIndoor(scene, world, dark);
    }
    if (KINO) kinoGlows(scene);
    if (KINO) {   // Gegenlicht von hinten: warme Kante um Köpfe und Modelle, trennt sie vom Hintergrund (Film-Look)
      const rim = new THREE.DirectionalLight(env.night || dark ? '#9fb4ff' : '#ffd9a8', env.night || dark ? .7 : 1.25); rim.position.set(-9, 11, -28); scene.add(rim);
      if (NEON) { const c1 = new THREE.DirectionalLight('#2de2ff', 1.5), c2 = new THREE.DirectionalLight('#ff2d95', 1.7); c1.position.set(-20, 6, -6); c2.position.set(20, 6, -6); scene.add(c1, c2); }
    }
    const typ = sc.typ, act = ROUND && sc.tat ? sc.tat : sc.aktion || (typ === 'horror' ? 'zittert' : typ === 'monster' ? 'rennt' : 'steht');
    world.dark = dark; world.act = act;
    if (ROUND && (typ === 'objekt' || typ === 'raetsel') && sc.objekt && world.indoor) {   // drinnen: kleiner Holztisch statt Baumstumpf
      const top = new THREE.Mesh(new THREE.BoxGeometry(3.2, .3, 2.4), cloth('#8a5a36')); at(top, 0, 2.6, 0); top.castShadow = top.receiveShadow = true; scene.add(top);
      [[-1.3, -.9], [1.3, -.9], [-1.3, .9], [1.3, .9]].forEach(([x, z]) => { const l = new THREE.Mesh(new THREE.BoxGeometry(.25, 2.45, .25), cloth('#6a4428')); at(l, x, 1.25, z); l.castShadow = true; scene.add(l); });
      world.pedTop = new THREE.Vector3(0, 2.75, 0);
    }
    if (KINO && (typ === 'objekt' || typ === 'raetsel') && sc.objekt && !world.indoor) {   // Sockel aus Blöcken: das Bild steht im Raum statt zu schweben
      if (ROUND) {   // Wahre Geschichte: alter Baumstumpf statt Pixel-Sockel (passt zur gemalten Welt)
        world.pedTop = new THREE.Vector3(0, sockel(scene, sc.i % 3, dark), 0);
      } else {
      const stone = box(2.6, 3, 2.6, new THREE.MeshStandardMaterial({ map: pixTex(dark ? '#3a3846' : '#8c8a86', 1), roughness: .95 })); at(stone, 0, 1.5, 0); stone.castShadow = stone.receiveShadow = true; scene.add(stone);
      const top = box(3, .35, 3, new THREE.MeshStandardMaterial({ map: pixTex(dark ? '#4a4858' : '#aeaaa2', 1), roughness: .9 })); at(top, 0, 3.17, 0); top.castShadow = top.receiveShadow = true; scene.add(top);
      world.pedTop = new THREE.Vector3(0, 3.35, 0);
      }
    }
    if (ROUND && (typ === 'objekt' || typ === 'raetsel') && sc.objekt) {   // Gegenstand als gemalte 3D-Figur auf Stumpf/Tisch, die Hauptfigur steht daneben und zeigt darauf
      if (!world.pedTop) world.pedTop = new THREE.Vector3(0, 0, 0);
      const c = cutout(sc.objekt, 2.7); c.position.copy(world.pedTop); scene.add(c); world.cut = c;
      if (typ === 'raetsel') { const q = cutout('?', 1.5); scene.add(q); world.qcut = q; }
      const h = hero(sc, {}); scene.add(h); world.figs.push({ obj: h, act: ROUND && sc.tat ? sc.tat : sc.aktion || (ROUND ? ['zeigt', 'beugt', 'kratzt', 'huefte', 'klatscht', 'zaehlt'][(sc.i || 0) % 6] : 'zeigt'), x: -3.4, z: 1.2, seed: 0, ry: .7 }); world.midX = -.9; if (!world.indoor) world.groupW = 5.6;
    }
    if (typ !== 'objekt' && typ !== 'raetsel') {
      const h = hero(sc, { lamp: dark }); scene.add(h); world.figs.push({ obj: h, act, x: 0, z: 0, seed: 0 });
      if (dark) { const spot = new THREE.SpotLight('#fff1cc', 3.2, 34, .42, .55, 1.2); spot.castShadow = true; spot.shadow.mapSize.set(1024, 1024); at(spot, 1.5, 3, .6); scene.add(spot); scene.add(spot.target); world.spot = spot; }
      if (typ === 'zwei') { const z2 = sc.zweite || {}; const b = other(z2, 1, z2.gefuehl || 'staunen', SHIRTS.blau); scene.add(b); world.figs.push({ obj: b, act: z2.aktion || 'zeigt', x: 3.4, z: 0, seed: 2, ry: -.5 }); world.figs[0].x = -2.2; world.figs[0].ry = .5; if (COMIC && !world.model) { world.figs[0].x = -1.7; world.figs[1].x = 2.5; world.midX = .4; world.groupW = 3.9; } }
      if (world.model) {   // Held vorn links neben dem Modell (näher an der Kamera), zweite Figur daneben, beide schauen zum Modell
        const b = world.model.wbb, f0 = world.figs[0]; f0.x = clamp(b.min.x - .6, -12, -3); f0.z = clamp(b.max.z - .5, 1.5, 8); f0.ry = .55;
        const pl = world.model.platz;
        if (sc.sitzt && pl) {   // Held sitzt im Fahrzeug (seit 12.12.2026): hängt am Modell und fährt/fliegt mit
          scene.remove(f0.obj); world.model.body.add(f0.obj); f0.seat = pl;
          if (pl.dach) world.model.body.traverse(m => { if (m.userData.part && m.userData.part.n === 'dach') m.visible = false; });
          f0.obj.position.set(...pl.p); f0.obj.rotation.y = Math.PI / 2 * (pl.ry || 1); world.model.grp.updateMatrixWorld(true);
          world.model.wbb = new THREE.Box3().setFromObject(world.model.body); world.model.size = world.model.wbb.getSize(new THREE.Vector3());   // Kamera fasst Fahrzeug und Fahrer (Fahrrad ist sonst zu klein)
        }
        if (sc.zweite) { const z2 = sc.zweite; const o = other(z2, 2, z2.gefuehl || 'staunen', SHIRTS.blau); scene.add(o); world.figs.push({ obj: o, act: z2.aktion || 'zeigt', x: f0.seat ? b.min.x - .6 : f0.x - 3, z: f0.seat ? clamp(b.max.z + 1, 2, 9) : f0.z - 1.2, seed: 2, ry: .8 }); }
        if (sc.rede) {   // Figur spricht: vor das Modell, zur Kamera gedreht; das Modell steht groß dahinter
          const tk = world.figs[sc.rede.wer === 'zweite' ? 1 : 0] || f0, other = world.figs.find(f => f !== tk);
          if (!tk.seat) { tk.x = clamp((b.min.x + b.max.x) / 2 - 2.5, -12, 6); tk.z = clamp(b.max.z + 2.5, 3, 14); tk.ry = .25; }
          if (other && !other.seat && !tk.seat) { other.x = tk.x + 3.2; other.z = tk.z - 1.4; other.ry = -.45; }
        }
      }
      if (typ === 'gruppe') { const n = clamp(sc.anzahl || 4, 3, 7); world.figs[0].x = 0; for (let k = 1; k < n; k++) { const b = other({}, k + 3, sc.gefuehl || 'staunen', Object.values(SHIRTS)[k % 6]); scene.add(b); const side = k % 2 ? 1 : -1; const row = Math.ceil(k / 2), inQ = COMIC && world.indoor; world.figs.push({ obj: b, act, x: side * row * (inQ ? 1.5 : COMIC ? 2.3 : 2.8), z: -row * (inQ ? 2.4 : COMIC ? 2 : 1.6), seed: k, ry: -side * .25 }); } world.groupW = Math.max(...world.figs.map(f => Math.abs(f.x))) + 1.4; }
    }
    // Tiere und Leute (seit 12.12.2026): "tiere": ["hund", {"art": "kuh", "aktion": "grast"}] stellt sie neben die Figuren.
    // Rundkopf-Welt draußen bekommt von selbst Tiere hinter dem Zaun, Vögel, ein paar Leute und einen Hof im Hintergrund ("tiere": [] / "leute": 0 schaltet ab).
    world.animals = world.model ? world.model.animals.map(a => ({ ...a, act: sc.bewegung === 'faehrt' ? 'laeuft' : 'steht' })) : [];
    const putAnimal = (kind, x, z, ry, act, y = 0) => { const o = animal(kind, world.animals.length + sc.i * 7 + 1); o.position.set(x, y, z); o.rotation.y = ry; scene.add(o); world.animals.push({ obj: o, act, seed: world.animals.length * 1.7 + sc.i, x, y, z, ry }); };
    const f0 = world.figs[0], fx = f0 && !f0.seat ? f0.x : world.model ? world.model.wbb.min.x - 1 : 0, fz = f0 && !f0.seat ? f0.z : world.model ? world.model.wbb.max.z + 1 : 0;
    const SLOTS = [[3.1, -.6], [-3.3, -1.2], [5.6, -3.4], [-5.8, -3.8], [.8, -6]];   // neben und hinter die Figuren, nie vor die Kamera
    (Array.isArray(sc.tiere) ? sc.tiere : []).slice(0, 5).forEach((t, k) => {
      const kind = typeof t === 'string' ? t : t.art, [dx, dz] = SLOTS[k], big = ['kuh', 'pferd'].includes(kind); let x = fx + dx * (big ? 1.5 : 1), z = fz + dz - (big ? 3 : 0);
      if (world.figs.some(f => !f.seat && Math.abs(f.x - x) < 1.8 && Math.abs(f.z - z) < 1.8)) z -= 2.6;
      const fly = TIERE[kind] && TIERE[kind].flieger;
      putAnimal(kind, x, z, dx > 0 ? -2.4 : -.7, (typeof t === 'object' && t.aktion) || (fly ? 'fliegt' : 'steht'), fly ? 7 + k : 0);
    });
    const OUT = ROUND && !world.indoor && !['stadt', 'strasse', 'meer', 'wueste', 'strand'].includes(ort) && !world.model;
    if (OUT && sc.tiere === undefined) {
      const rr = R(sc.i * 53 + 11), farm = ['feld', 'dorf', 'wiese'].includes(ort) || !['wald', 'dunkelwald', 'friedhof'].includes(ort);
      if (farm) { putAnimal('schaf', 7 + rr() * 3, -21 - rr() * 3, rr() * 3, 'grast'); putAnimal('schaf', 11 + rr() * 3, -24 - rr() * 3, rr() * 3, 'grast'); putAnimal('kuh', -9 - rr() * 3, -23 - rr() * 3, .4 + rr(), 'grast'); }
      putAnimal(rr() < .5 ? 'huhn' : 'ente', 4.3 + rr(), 1.5 - rr() * 2, -1.2, 'pickt'); if (farm) putAnimal('huhn', -4.6 - rr(), -1 - rr() * 2, .8, 'pickt');
      if (!dark) [0, 1].forEach(k => putAnimal('vogel', -14 + k * 5, -30 - k * 4, 0, 'fliegt', 17 + k * 3));
    }
    if (OUT && sc.leute !== 0 && typ !== 'gruppe') {   // ein paar Leute weiter hinten, jeder sieht anders aus
      const rr = R(sc.i * 29 + 5), n = sc.leute || 2;
      for (let k = 0; k < Math.min(4, n); k++) { const side = k % 2 ? 1 : -1, o = other({}, 40 + sc.i * 5 + k, 'neutral', '#7a6a5a'); scene.add(o);
        world.figs.push({ obj: o, act: ['steht', 'zeigt', 'denkt', 'winkt'][Math.floor(rr() * 4)], x: side * (8 + rr() * 4), z: -10 - rr() * 4 - k, seed: 5 + k, ry: -side * (.3 + rr() * .4), extra: true }); }
    }
    if (OUT && ['feld', 'dorf', 'wiese'].includes(ort) && !(COMIC && ort === 'dorf')) {   // Hof im Hintergrund: rote Scheune und kleines Haus
      const barn = new THREE.Mesh(new THREE.BoxGeometry(9, 6, 7), cloth('#a8483a')); at(barn, -19, 3, -46); scene.add(barn);
      const roof = new THREE.Mesh(new THREE.CylinderGeometry(5.4, 5.4, 7.4, 3), cloth('#5a3a2a')); roof.rotation.set(-Math.PI / 2, 0, 0); roof.scale.set(1, 1, .5); at(roof, -19, 7.35, -46); scene.add(roof);
      const door = new THREE.Mesh(new THREE.BoxGeometry(3, 3.6, .2), cloth('#efe6d2')); at(door, -19, 1.8, -42.45); scene.add(door);
      const hs = new THREE.Mesh(new THREE.BoxGeometry(6, 4.4, 5), cloth('#e6d6b4')); at(hs, 21, 2.2, -50); scene.add(hs);
      const hr = new THREE.Mesh(new THREE.CylinderGeometry(3.8, 3.8, 5.4, 3), cloth('#8a3a2a')); hr.rotation.set(-Math.PI / 2, 0, 0); hr.scale.set(1, 1, .5); at(hr, 21, 5.35, -50); scene.add(hr);
      [-1.4, 1.4].forEach(x => { const w = new THREE.Mesh(new THREE.BoxGeometry(1, 1, .1), mat('#3d6fa6')); at(w, 21 + x, 2.6, -47.45); scene.add(w); });
    }
    const mk = sc.monster || (typ === 'monster' ? 'schatten' : null);
    if (mk && ['zombie', 'geist', 'schatten'].includes(mk)) {
      const n = mk === 'zombie' ? clamp(sc.anzahl || 1, 1, 4) : 1;
      world.monsters = Array.from({ length: n }, (_, k) => { const m = monster(mk, sc); scene.add(m); return { obj: m, kind: mk, k }; });
    } else if (mk) world.emojiMonster = mk;
    if (typ === 'horror' || (dark && !mk && typ !== 'objekt')) { // nur Augen im Dunkeln
      const eyes = new THREE.Group(); [-.5, .5].forEach(x => { const e = box(.45, .3, .1, sc.augen || '#ff2a1f', { emissive: sc.augen || '#ff2a1f', emissiveIntensity: 3 }); e.castShadow = false; at(e, x, 0, 0); eyes.add(e); });
      at(eyes, 4.5, 4.6, -8.5); eyes.visible = typ === 'horror'; scene.add(eyes); world.eyes = eyes;
    }
    if (ROUND && sc.objekt && typ !== 'objekt' && typ !== 'raetsel' && world.figs[0] && !world.figs[0].seat) {   // die Figur hält den Gegenstand in der rechten Hand
      const hu = world.figs[0].obj.userData, hold = new THREE.Group(); at(hold, 0, hu.foreR ? -SPIEL.ARM[1] : -1.75, 0); (hu.foreR || hu.armR).add(hold); world.figs[0].ding = true;
      const c = cutout(sc.objekt, 1.35); at(c, 0, .35, .45); hold.add(c); world.held = hold;
    }
    if (COMIC) inkLines(scene);
    const cam = new THREE.PerspectiveCamera(WIDE ? 42 : 50, RW / RH, .3, KINO ? 1100 : 300); world.camera = cam;
    // Kamera-Art je Einstellung: vorne (Gesicht), über die Schulter (Blick auf die Gefahr), weit (Ort)
    const kinds = sc.rede ? ['vorne'] : world.model ? ['weit', 'nah', 'vorne'] : typ === 'monster' ? ['schulter', 'vorne'] : typ === 'horror' ? ['vorne', 'nah'] : typ === 'objekt' || typ === 'raetsel' ? ['weit'] : act === 'rennt' ? ['vorne'] : ['vorne', 'weit', 'nah', 'schulter'];
    if (world.model && scene.fog) { scene.fog.near = Math.max(scene.fog.near, 45); scene.fog.far = Math.max(scene.fog.far, 170); }
    world.camKind = sc.kamera || kinds[sc.i % kinds.length];
    // Comic (Stadt-Woche 12/2026): bei Tag kein Blick über die Schulter (die Figur dreht sonst dem Zuschauer den Rücken zu), Gruppen von vorn
    if (COMIC && !sc.kamera && !dark && !mk && typ !== 'horror' && world.camKind === 'schulter') world.camKind = act === 'rennt' ? 'vorne' : 'weit';
    if (COMIC && !sc.kamera && (typ === 'gruppe' || (typ === 'zwei' && !sc.rede))) world.camKind = 'vorne';
    return world;
  }

  function draw(ctx, sc, lt, d) {
    const world = cache[sc.i] || (cache[sc.i] = build(sc));
    const { scene, camera } = world;
    const prog = clamp(lt / Math.max(.5, d));
    if (world.model) {   // Bewegung des Modells (vor den Figuren: wer drin sitzt, fährt mit)
      const md = world.model, mv = sc.bewegung || 'steht';
      const fx = Math.cos(md.ry), fz = -Math.sin(md.ry);   // Modell-Nase (+x) in der Welt
      let off = 0;
      if (mv === 'faehrt') off = (ease(prog) - .55) * Math.max(8, md.size.x * .8);
      md.grp.position.set(fx * off, 0, fz * off); md.grp.rotation.set(0, md.ry, 0);
      if (mv === 'faehrt') md.wheels.forEach(w => { w.rotation.z = -off / Math.max(.2, w.userData.part.g[0] / 2); });
      if (mv === 'dreht') md.grp.rotation.y = md.ry + lt * .45;
      if (mv === 'hebt_ab') { const k = clamp((lt - d * .25) / (d * .75)); md.grp.position.y = k * k * 16; }
      if (mv === 'kippt') { const a = ease(clamp((lt - d * .3) / (d * .5))) * 1.3; md.grp.rotation.z = -a; md.grp.position.y = Math.sin(a) * md.size.x * .25; }
      if (mv === 'wackelt') md.grp.rotation.z = Math.sin(lt * 23) * .035 * (1 - prog * .5);
      if (mv === 'schwebt') md.grp.position.y = 1 + Math.sin(lt * 1.8) * .35;
      md.flames.forEach(f => { f.visible = mv === 'hebt_ab' && lt > d * .2; f.scale.set(1, 1 + Math.sin(lt * 31) * .12, 1); });
      md.pivots.forEach(p => { p.obj.rotation[p.spin] = -lt * p.tempo; });
    }
    // Figuren
    let runZ = 0;
    const tIdx = sc.rede ? (sc.rede.wer === 'zweite' && world.figs[1] ? 1 : 0) : -1;
    const vis = sc.rede && PLAN.words ? visemeAt((sc.start || 0) + lt, sc.i) : null;   // Mundform nach den Lauten des Satzes
    world.figs.forEach((f, k) => {
      const o = f.obj;
      if (f.seat) {   // sitzt im Fahrzeug: fester Platz im Modell, Beine nach vorn (radelt: treten, rudert: Arme ziehen)
        const pl = f.seat, pose = pl.pose || 'sitzt', u = o.userData;
        if (u.foreL) {
          const frei = k === tIdx || ['winkt', 'zeigt', 'jubelt', 'denkt', 'schockiert', 'ruft', 'lacht', 'aha'].includes(f.act);
          f.plan = f.plan || SPIEL.ablauf(k === tIdx ? 'redet' : frei || pose === 'steht' ? f.act : 'steht', d, k + (sc.i || 0), null, null);
          const p = SPIEL.pose(f.plan, lt, f.seed, k * .06); stelle(o, pose === 'steht' ? p : Object.assign(SPIEL.sitz(p, pose, lt, frei), { schlag: p.schlag, akt: p.akt }));
          o.position.set(...pl.p); o.rotation.y = Math.PI / 2 * (pl.ry || 1); o.rotation.z = 0; acting(o, 'sitzt', lt, d, f.seed + k, k, k === tIdx, vis); return;
        }
        o.position.set(...pl.p); animate(o, k === tIdx ? 'redet' : pose === 'steht' ? f.act : ['winkt', 'zeigt', 'jubelt', 'denkt', 'schockiert'].includes(f.act) ? f.act : 'steht', lt, f.seed);
        o.position.set(...pl.p); o.rotation.y = Math.PI / 2 * (pl.ry || 1); o.rotation.z = 0;
        if (pose === 'sitzt') { u.legL.rotation.x = u.legR.rotation.x = -1.45; if (k !== tIdx && !['winkt', 'zeigt', 'jubelt', 'denkt', 'schockiert'].includes(f.act)) u.armL.rotation.x = u.armR.rotation.x = -1.05; }
        if (pose === 'radelt') { const c = lt * 7; u.legL.rotation.x = -1 + Math.sin(c) * .45; u.legR.rotation.x = -1 - Math.sin(c) * .45; if (k !== tIdx) u.armL.rotation.x = u.armR.rotation.x = -1.15; o.rotation.x = 0; }
        acting(o, 'sitzt', lt, d, f.seed + k, k, k === tIdx, vis);
        if (pose === 'rudert') { const c = Math.sin(lt * 3.2); u.legL.rotation.x = u.legR.rotation.x = -1.45; u.armL.rotation.x = u.armR.rotation.x = -1.2 + c * .55; u.torso.rotation.x = c * .12; }
        return;
      }
      o.position.set(f.x, 0, f.z);
      if (o.userData.foreL) {   // Rundkopf: Ablauf mit mehreren Gesten je Szene, wer zuhört, hört wirklich zu
        const egal = ['steht', 'zeigt', 'redet', 'winkt'].includes(f.act), spricht = k === tIdx;
        const a = spricht && (egal || ['denkt', 'versteckt', 'haende'].includes(f.act)) ? 'redet' : tIdx >= 0 && !spricht && !f.extra && egal ? 'hoert' : f.act;
        const auf = PLAN.aufloesung != null && !f.extra && !sc.rede && k === 0 ? PLAN.aufloesung - (sc.start || 0) : null;
        if (!f.plan) { f.plan = SPIEL.ablauf(a, d, k + (sc.i || 0), auf, PLAN.sticker); o.updateMatrixWorld(true); f.oben = clamp(new THREE.Box3().setFromObject(o.userData.head).max.y - o.position.y + .15, 5.2, 7.6); if (sc.typ === 'figur' && k === 0 && f.act === 'geht') world.geht = true; }
        const p = SPIEL.pose(f.plan, lt, f.seed, (f.extra ? 2 : k) * .09, f.ding);
        if (tIdx >= 0 && !f.extra && world.figs[1]) p.blick = [clamp((world.figs[k ? 0 : tIdx || 1].x - f.x) * .3, -.8, .8) || p.blick[0], p.blick[1]];   // sehen sich an
        if (f.act === 'rennt') { runZ = lt * 7; o.position.z = f.z + runZ; }
        if (f.act === 'geht' && world.geht) { runZ = lt * 2.7; o.position.z = f.z + runZ; }
        o.position.y = stelle(o, p); acting(o, a, lt, d, f.seed + k, f.extra ? 2 : k, spricht, vis);
        o.rotation.y = (f.ry || 0) + (world.camKind === 'schulter' && k === 0 && f.act !== 'rennt' ? Math.PI : 0);
        return;
      }
      if (f.act === 'rennt') { runZ = lt * 7; o.position.z = f.z + runZ; }
      // wer spricht, hält die Hände nicht vors Gesicht: denkt/versteckt/haende wird beim Sprechen zur erklärenden Geste
      const act = k === tIdx && ['denkt', 'versteckt', 'haende'].concat(COMIC ? ['zeigt'] : []).includes(f.act) ? 'redet' : f.act;
      const y = animate(o, act, lt, f.seed); o.position.y = y; acting(o, act, lt, d, f.seed + k, f.extra ? 2 : k, k === tIdx, vis);
      o.rotation.y = (f.ry || 0) + (world.camKind === 'schulter' && k === 0 ? Math.PI : 0);
      if (f.act === 'rennt' && world.camKind === 'schulter') o.rotation.y = 0;
    });
    const talker = sc.rede ? world.figs[sc.rede.wer === 'zweite' ? 1 : 0] || world.figs[0] : null;
    if (talker && lt < d * .92) talker.obj.userData.head.rotation.x = (talker.obj.userData.pose ? talker.obj.userData.pose.head[0] : 0) + Math.sin(lt * 13) * .05;   // nickt beim Sprechen
    const anchor = talker || world.figs[0];
    const kasten = P => { const b = { x0: 9, x1: -9, y0: 9, y1: -9 }; P.forEach(p => { const v = p.clone().project(camera), x = (v.x + 1) / 2, y = (1 - v.y) / 2; b.x0 = Math.min(b.x0, x); b.x1 = Math.max(b.x1, x); b.y0 = Math.min(b.y0, y); b.y1 = Math.max(b.y1, y); }); return b; };
    const teileImBild = () => {   // Köpfe (mit Hut) und der Gegenstand als Punkte im Raum, je Teil eine Liste
      const kopf = (f, r) => { const q = wp(f), s = f.obj.scale.x || 1, o = f.oben || 5.7; return [[-r, o], [r, o], [-r, 3.4 * s], [r, 3.4 * s]].map(([x, y]) => new THREE.Vector3(q.x + x * s, q.y + y, q.z)); };
      const F = world.figs.slice(0, sc.typ === 'gruppe' ? 9 : ['zwei', 'modell'].includes(sc.typ) ? 2 : 1), L = F.map(f => kopf(f, world.held && f === world.figs[0] ? 1.5 : 1.15));
      if (world.cut) { const p = world.pedTop, h = world.cut.userData.lift; L.push([[-h, .2], [h, .2], [-h, h * 2], [h, h * 2]].map(([x, y]) => new THREE.Vector3(p.x + x * .95, p.y + y, p.z))); }
      return L; };
    const wp = f => f.obj.getWorldPosition(new THREE.Vector3());   // auch für Figuren, die im Fahrzeug sitzen
    const ap = anchor ? wp(anchor) : null;
    const hx = world.midX != null && (!talker || COMIC) ? (talker ? world.midX + (ap.x - world.midX) * .35 : world.midX) : ap ? ap.x : 0, hz = ap ? ap.z : 0;
    (world.animals || []).forEach(a => { animTier(a, lt); if (a.act === 'fliegt') { a.obj.position.x = a.x + ((lt * 3.2 + a.seed * 4) % 40) - 20; a.obj.position.y = a.y + Math.sin(lt * 1.4 + a.seed) * .6; }
      else if (a.act === 'laeuft' && !a.inModel) { a.obj.position.x = a.x + Math.cos(a.ry) * lt * 1.6; a.obj.position.z = a.z - Math.sin(a.ry) * lt * 1.6; } });
    if (world.monsters) world.monsters.forEach(m => {
      const o = m.obj, near = ease(prog), off = (m.k - (world.monsters.length - 1) / 2) * 3.2;
      const startZ = world.indoor ? -8.5 + m.k * .4 : hz - 18 - m.k * 2, endZ = hz - (world.act === 'rennt' ? 7 : 5) - m.k * 1.5; // drinnen steht die Rückwand bei z -10
      o.position.set(hx + off + (m.kind === 'schatten' ? 2.5 * (1 - near) : 0), m.kind === 'geist' ? 1.2 + Math.sin(lt * 2 + m.k) * .3 : 0, lerp(startZ, endZ, near));
      if (world.act === 'rennt') o.position.z = hz - (world.indoor ? 6 : 9) + Math.sin(lt * 1.5) * .6 - m.k * (world.indoor ? .8 : 2);
      animate(o, m.kind === 'zombie' ? 'schlurft' : m.kind === 'geist' ? 'haende' : (lt % 3 < .1 ? 'zeigt' : 'steht'), lt, m.k + 3);
      if (m.kind === 'schatten') { o.userData.armL.rotation.x = o.userData.armR.rotation.x = -.15; o.userData.head.rotation.z = Math.sin(lt * .7) * .25; }
      o.rotation.y = 0;
      o.visible = m.kind !== 'schatten' || (lt % 2.2) > .08; // kurzes Flackern
    });
    if (world.eyes) { world.eyes.visible = sc.typ === 'horror' ? lt > d * .3 && (lt % 3.1) > .12 : false; world.eyes.position.x = 4.5 + Math.sin(lt * .5) * .4; }
    // Licht: Lampe flackert, Taschenlampe sucht den Raum ab
    if (world.flicker) { const off = world.dark && (Math.sin(lt * 37) > .9 || (lt % 2.3) < .06); world.flicker.lamp.intensity = off ? .05 : world.flicker.base; world.flicker.bulb.material.emissiveIntensity = off ? .1 : 2; }
    if (world.spot) { const f = world.figs[0].obj; const back = world.camKind === 'schulter' ? -1 : 1; world.spot.position.set(f.position.x + 1.5, 3.1, f.position.z + .6 * back); world.spot.target.position.set(f.position.x + Math.sin(lt * .9) * 5, 1.5, f.position.z + (world.camKind === 'schulter' || world.act === 'rennt' ? -14 : 9)); if (world.act === 'rennt' && world.camKind !== 'schulter') world.spot.target.position.z = f.position.z + 14; world.spot.intensity = world.flicker && world.flicker.lamp.intensity < .1 ? 1.2 : 3.2; }
    if (world.door) world.door.rotation.y = sc.tuer ? -ease(clamp((lt - d * .3) / (d * .5))) * 1.2 : 0;
    if (world.cut) {   // Gegenstand fällt im Bogen auf den Stumpf, federt nach und dreht sich langsam (man sieht die Holzkante)
      const T = .55, q = clamp(lt / T), e = q * q, side = sc.i % 2 ? 1 : -1, t2 = lt - T, p = world.pedTop;
      const bounce = q < 1 ? 0 : Math.abs(Math.sin(t2 * 9)) * .55 * Math.exp(-t2 * 5);
      world.cut.position.set(p.x + (1 - e) * side * 3, p.y + world.cut.userData.lift + (1 - e) * 9 + bounce, p.z);
      world.cut.rotation.set(0, Math.sin(lt * .9) * .38 + (1 - e) * side * 3, (1 - e) * side * .6);
      const sq = q < 1 ? 1 : 1 - .12 * Math.exp(-t2 * 8) * Math.cos(t2 * 18); world.cut.scale.set(2 - sq, sq, 1);
      if (world.qcut) { const k = clamp((lt - .7) / .3), pk = k * (1 + .25 * Math.sin(k * Math.PI)); world.qcut.scale.setScalar(Math.max(.001, pk));
        world.qcut.position.set(p.x + 1.1, p.y + world.cut.userData.lift * 2 + .9 + Math.sin(lt * 2.2) * .18, p.z + .3); world.qcut.rotation.y = Math.sin(lt * 1.3) * .3 - .25; }
    }
    if (world.held && world.held.parent.parent.isGroup && world.figs[0].obj.userData.foreR) {   // bleibt aufrecht, egal wie Ober- und Unterarm stehen; beim Essen kleiner, damit das Gesicht frei bleibt
      const u = world.figs[0].obj.userData, mund = u.pose && ['isst', 'trinkt'].includes(u.pose.akt);
      world.held.quaternion.copy(u.armR.quaternion).multiply(u.foreR.quaternion).invert().multiply(_q.setFromAxisAngle(_y, Math.sin(lt * 1.2) * .2)); world.held.scale.setScalar(mund ? .55 : .8);
    } else if (world.held) { const a = world.held.parent; world.held.rotation.set(-a.rotation.x, Math.sin(lt * 1.2) * .25, -a.rotation.z, 'ZYX'); }   // bleibt aufrecht, egal wie der Arm steht
    if (ROUND && !world.indoor) puffs(world, lt);
    // Kamera
    const sh = world.dark ? shake(lt, .06, 1, sc.i) : [0, 0];
    const push = ease(prog);
    const ck = world.camKind;
    let cp, lk;
    if (ck === 'schulter') { cp = [hx + 4.2, 7.6, hz + 15 - push * 3]; lk = [hx - 1.2, 3, hz - 10]; }
    else if (ck === 'nah') { cp = [hx + (COMIC ? 0 : 1), 4.6, hz + (COMIC ? 9 : 7.5) - push * 1.5]; lk = [hx - (COMIC ? .5 : 0), 3.6, hz]; }
    else if (ck === 'weit') { cp = [hx - 6 + push * 2, 8.5, hz + 15 - push * 3]; lk = [hx, 2.5, hz - 4]; }
    else { cp = [hx + 2, 4.4, hz + 12.5 - push * 2.5]; lk = [hx, 2.9, hz - 2]; }
    const runs = world.act === 'rennt' && ck !== 'schulter';
    if (runs) { cp = [hx + 1.5, 4.6, hz + 12]; lk = [hx, 3, hz - 3]; }
    const orbit = !!world.model;
    if (orbit) {
      const mb = world.model.wbb.clone(); mb.min.y += world.model.grp.position.y; mb.max.y += world.model.grp.position.y;
      if (world.figs[0] && world.figs[0].seat) mb.translate(new THREE.Vector3(world.model.grp.position.x, 0, world.model.grp.position.z));   // mit Fahrer: Kamera fährt mit
      const mc = mb.getCenter(new THREE.Vector3()), tv = Math.tan(camera.fov * Math.PI / 360), th = tv * camera.aspect;
      if (talker) {   // Figur spricht: vorn links im Bild, das Modell dahinter (Aufstellung in build)
        const t = wp(talker), up = Math.max(0, world.model.size.y - 8) * .15;
        cp = [t.x - 1.2 + push * .6, 5.2, t.z + 17 - push * 2]; lk = [t.x + 3, 6.2 + up, t.z - 6];
      } else if (ck === 'vorne') {   // hinter der Figur auf das Modell: Figur groß vorn links, Modell dahinter (Blick leicht nach oben)
        const f = wp(world.figs[0]);
        const back = 9.5 + Math.max(0, world.model.size.y - 8) * .6;   // hohe Modelle (Kran, Windrad): weiter zurück
        cp = [f.x - 2.6 + push * .8, KINO ? 3.1 : 3.8, f.z + back - push * 1.5]; lk = [(f.x + mc.x) / 2 + 1, Math.min(Math.max(3.2, mc.y * .8), 9), mc.z];
      } else {   // weit: ruhiger Bogen um Modell und Figur; nah: nur das Modell, von der anderen Seite
        const b = ck === 'nah' ? mb : mb.clone().expandByPoint(new THREE.Vector3(hx, 5.3, hz)), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3());
        const fit = Math.max(s.y * .6 / tv, (Math.max(s.x, s.z * .6) * .55 + 1) / th) * (ck === 'nah' ? .72 : 1.02);
        const a = ck === 'nah' ? .5 - push * .25 : (sc.i % 2 ? -1 : 1) * (.3 - push * .35), ty = ck === 'nah' ? Math.max(2.8, c.y) : Math.max(2.6, c.y * .75);
        lk = [ck === 'nah' ? c.x : c.x * .85, ty, c.z]; cp = [lk[0] + Math.sin(a) * fit, ty + fit * (KINO ? .1 : .2), lk[2] + Math.cos(a) * fit];
      }
    }
    if (ROUND && anchor && anchor.act === 'faellt' && !orbit) { const fo = 2.4 * clamp(lt * 2.2 / 1.45); cp = [cp[0] + fo, cp[1], cp[2]]; lk = [lk[0] + fo, lk[1], lk[2]]; }   // Kamera folgt dem Sturz, die Figur bleibt im Bild
    if (ROUND && !runs && !orbit) { const burst = 1 - Math.pow(1 - clamp(lt / .9), 3), g = (burst * .7 + prog * .3 - .5) * 2.6 * (sc.i % 2 ? 1 : -1);   // kurze Fahrt, die schnell abbremst, dann fast still (gemessen bei den Vorbildern: ca. 80 % der Bilder ruhig)
      cp = [cp[0] + g, cp[1], cp[2]]; lk = [lk[0] + g * .4, lk[1], lk[2]]; }   // Wahre Geschichte: Kamera gleitet seitlich (Dolly) statt still zu stehen
    if (KINO && !runs && !orbit) { // Kino-Look: ruhiger Kamerabogen um das Ziel und etwas tiefer (Untersicht wirkt filmischer)
      const a = (push - .5) * .1 * (sc.i % 2 ? 1 : -1), dx = cp[0] - lk[0], dz = cp[2] - lk[2];
      const low = ck === 'schulter' ? cp[1] - .8 : ck === 'weit' ? 4.6 : ck === 'nah' ? 3.4 : sc.rede ? 4.2 : 2.5;   // beim Sprechen auf Augenhöhe (Hand verdeckt sonst das Gesicht)
      cp = [lk[0] + dx * Math.cos(a) - dz * Math.sin(a), low, lk[2] + dx * Math.sin(a) + dz * Math.cos(a)];
      if (ck !== 'schulter') lk[1] += ck === 'nah' ? (COMIC ? .8 : .2) : .7;   // Comic nah: Kopf ganz im Bild   // leicht von unten: Himmel und Berge stehen hinter den Köpfen
    }
    if (world.groupW && !orbit) {   // Gruppe: so weit zurück, dass alle ins Hochformat passen (bei der engsten Brennweite)
      const need = world.groupW / (Math.tan(23 * Math.PI / 180) * camera.aspect), dx = cp[0] - lk[0], dy = cp[1] - lk[1], dz = cp[2] - lk[2], dist = Math.hypot(dx, dz);
      if (dist < need) { const f = need / dist; cp = [lk[0] + dx * f, cp[1] + .5, lk[2] + dz * f]; }
      if (world.indoor) cp[2] = Math.min(cp[2], 15.5);   // drinnen nie durch die Wand nach draußen
    }
    if (KINO) {
      if (sc.i === 0 && !sc.rede && !PLAN.stadt) { const c = 1 - ease(clamp(lt / 1.8)); cp = [cp[0], cp[1] + c * 7, cp[2] + c * 4]; }   // Einstieg: Kran fährt von oben herunter
      if (!ROUND) lk = [lk[0] + Math.sin(lt * .7 + sc.i) * .09, lk[1] + Math.sin(lt * .93 + sc.i * 2) * .06, lk[2]];   // ruhige Handkamera, nie ganz still (Rundkopf: ohne, die Vorbilder haben kein Wackeln)
      // Ankommen wie nach einem Schwenk (Shot-Plan aus claude-3d-animated-shorts, nur die Idee): die ersten 0,4 s schwingt der Blick aus und setzt sich
      if (sc.i > 0) { const k = 1 - ease(clamp(lt / .4)); lk = [lk[0] + k * (sc.i % 2 ? 1.6 : -1.6), lk[1] + k * .4, lk[2]]; }
      // Langsamer Zoom in jeder Einstellung (Brennweite wird länger): zusammen mit der Fahrt wirkt das wie eine Filmkamera
      const fov = 54 - 8 * ease(prog); if (Math.abs(camera.fov - fov) > .01) { camera.fov = fov; camera.updateProjectionMatrix(); }
    }
    let kk = 0, roll = 0;
    if (ROUND && anchor && anchor.act === 'faellt' && !orbit) { kk = kick(lt, 1.45 / 2.2, .28); roll = ROLL * ease(clamp(lt * 2.2 / 1.45)); }   // Sturz: Stoß beim Aufprall, Bild kippt leicht
    if (ROUND && world.cut) kk += kick(lt, .55, .2);   // Gegenstand landet auf dem Stumpf
    camera.position.set(cp[0] + sh[0], cp[1] + sh[1] + kk, cp[2]); camera.lookAt(lk[0], lk[1] + kk * .5, lk[2]);
    window.BOX3 = null;
    if (ROUND && ck !== 'schulter' && !runs && anchor && anchor.act !== 'faellt') {
      const teile = teileImBild(world, sc, talker), P = [].concat(...teile), tv = Math.tan(camera.fov * Math.PI / 360), th = tv * camera.aspect, ndc = () => { camera.updateMatrixWorld(); return kasten(P); };
      if (!orbit) for (let n = 0; n < 3; n++) {
        const b = ndc(), w = (b.x1 - b.x0) / .9, d3 = [camera.position.x - lk[0], camera.position.y - lk[1], camera.position.z - lk[2]];
        if (w > 1.005) { camera.position.set(lk[0] + d3[0] * w, lk[1] + d3[1] * w, world.indoor ? Math.min(lk[2] + d3[2] * w, 15.5) : lk[2] + d3[2] * w); camera.lookAt(lk[0], lk[1], lk[2]); continue; }
        const sx = b.x0 < .05 ? b.x0 - .05 : b.x1 > .95 ? b.x1 - .95 : 0, oben = sc.text ? .2 : .1, sy = b.y0 < oben ? oben - b.y0 : 0; if (!sx && !sy) break;
        const tief = camera.position.distanceTo(P[0]), r = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion).multiplyScalar(sx * 2 * th * tief); r.y += sy * 2 * tv * tief;
        camera.position.add(r); lk = [lk[0] + r.x, lk[1] + r.y, lk[2] + r.z]; camera.lookAt(lk[0], lk[1], lk[2]);
      }
      camera.updateMatrixWorld(); window.BOX3 = { i: sc.i, alle: kasten(P), teile: teile.map(kasten) };
    }
    if (roll) camera.rotateZ(roll * (sc.i % 2 ? 1 : -1));
    if (KINO) { kinoMotes(world, lt); renderer.toneMappingExposure = world.indoor ? 1.15 : world.kinoNight ? 1.3 : COMIC ? .78 : .95; }
    renderer.render(scene, camera);
    world.talkAt = null;
    if (talker) { const v = talker.obj.userData.head.getWorldPosition(new THREE.Vector3()); v.y += .9; v.project(camera); world.talkAt = [(v.x + 1) / 2 * RW, (1 - v.y) / 2 * RH]; }
    world.objAt = null;
    if (world.pedTop) { const v = world.pedTop.clone().project(camera); world.objAt = [(v.x + 1) / 2 * RW, (1 - v.y) / 2 * RH]; }
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (KINO) ctx.filter = NEON ? 'saturate(1.45) contrast(1.16)' : COMIC ? 'saturate(1.4) contrast(1.06)' : world.kinoNight ? 'saturate(1.05) contrast(1.1)' : 'saturate(1.2) contrast(1.13)';
    else if (HELL) ctx.filter = 'saturate(.92) brightness(1.04)';
    else if (RETRO) ctx.filter = 'saturate(1.25) contrast(1.1)';
    ctx.drawImage(renderer.domElement, 0, 0); ctx.filter = 'none'; ctx.restore();
    if (KINO) {
      const fv = (talker || anchor) ? (talker || anchor).obj.userData.head.getWorldPosition(new THREE.Vector3()) : null;
      if (world.model && !talker) { const c = world.model.wbb.getCenter(new THREE.Vector3()); c.y += world.model.grp.position.y; fv && fv.lerp(c, .6); }
      world.focusY = fv ? (1 - fv.project(camera).y) / 2 * RH : null;
      filmFX(ctx, world, renderer.domElement);
      kinoPost(ctx, world, lt);
    }
    if (RETRO) retroFX(ctx);
    overlay(ctx, sc, lt, d, world);
  }

  // ---------- 2D darüber: Schild, Emoji, Spiel-Chat ----------
  function overlay(ctx, sc, lt, d, world) {
    base(ctx);
    if (world.emojiMonster) emoji(ctx, world.emojiMonster, lerp(900, 700, ease(clamp(lt / d))), 820, 360, Math.sin(lt * 3) * .1, .95);
    if (ROUND) { /* Rundkopf-Videos: Gegenstände stehen als gemalte 3D-Figur in der Szene (cutout), keine Sticker darüber */ }
    else if (sc.objekt && (sc.typ === 'objekt' || sc.typ === 'raetsel')) {
      const k = popIn(lt, .05, .4); const oa = world.objAt, sz = oa ? 330 : 380, ox = oa ? clamp(oa[0] * 1080 / RW, 300, 780) : 540, y = (oa ? clamp(oa[1] * 1920 / RH - sz * .5, 560, 1050) : 760) + Math.sin(lt * 2) * 14;
      const fx = ox, fy = y, rot = Math.sin(lt * 1.6) * .06;
      if (oa) { ctx.save(); ctx.fillStyle = 'rgba(0,0,0,.28)'; ctx.beginPath(); ctx.ellipse(ox, y + sz * .5, sz * .36 * (1 - .06 * Math.sin(lt * 2)), 22, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }   // Schatten auf dem Sockel
      if (COMIC) {   // Comic: Strahlenkranz hinter dem Gegenstand statt weichem Leuchten (wie ein Aha-Bild im Heft)
        ctx.save(); ctx.translate(ox, y); ctx.rotate(lt * .25); ctx.globalAlpha = .5 * k; const n = 14, r = sz * 1.05;
        for (let j = 0; j < n; j++) { const a = j / n * Math.PI * 2; ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, r, a, a + Math.PI / n); ctx.closePath(); ctx.fillStyle = world.dark ? 'rgba(255,90,60,.55)' : 'rgba(255,236,120,.75)'; ctx.fill(); }
        ctx.globalAlpha = k; ctx.lineWidth = 9; ctx.strokeStyle = '#15161c'; ctx.fillStyle = '#fff6c8'; ctx.beginPath(); ctx.arc(0, 0, sz * .42, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.restore();
      } else { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createRadialGradient(ox, y, 40, ox, y, 420); g.addColorStop(0, world.dark ? 'rgba(255,60,40,.35)' : 'rgba(255,240,170,.45)'); g.addColorStop(1, 'rgba(0,0,0,0)'); ctx.fillStyle = g; ctx.fillRect(0, y - 450, 1080, 900); ctx.restore(); }
      emoji(ctx, sc.objekt, fx, fy, sz * k, rot);
      if (sc.typ === 'raetsel') text(ctx, '?', ox + 230, y - 250, 200 * popIn(lt, .4, .3), '#ffe14d', INK, 18);
    } else if (sc.objekt) emoji(ctx, sc.objekt, 820, 1040, 190 * clamp((lt - d * .4) / .3), 0, .95);
    weather(ctx, sc, lt);
    if (sc.chat) chat(ctx, sc.chat, lt);
    if (sc.rede && sc.rede.text) bubble(ctx, sc.rede.text, lt, d, world.talkAt);
    if (sc.text) { base(ctx); const k = popIn(lt, .05, .3); ctx.save(); ctx.translate(540, ASKS ? 400 : 300);   // unter der Frage oben (Dranbleiben)
      ctx.scale(k, k); fitText(ctx, sc.text.toUpperCase(), 0, 0, 86, 900, world.dark ? '#f2ecff' : '#ffe14d', '#000', 14); ctx.restore(); }
  }
  // Sprechblase über der Figur, die gerade spricht (Segment mit "sagt"): Text tippt sich mit der Stimme ein, Spitze zeigt zum Kopf
  function bubble(ctx, said, lt, d, at) {
    base(ctx);
    ctx.save(); ctx.font = '700 58px Poppins'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const words = said.split(/\s+/), lines = []; let cur = '';
    words.forEach(w => { const t = cur ? cur + ' ' + w : w; if (ctx.measureText(t).width > 680 && cur) { lines.push(cur); cur = w; } else cur = t; });
    if (cur) lines.push(cur);
    const lh = 70, bw = Math.min(860, Math.max(...lines.map(l => ctx.measureText(l).width)) + 96), bh = lines.length * lh + 58;
    const hx = at ? at[0] : 540, hy = at ? at[1] : 900;
    const cx = clamp(hx, bw / 2 + 90, RW - bw / 2 - 90), top = clamp(hy - 70 - bh, 300, 1160 - bh), bot = top + bh;
    const k = popIn(lt, 0, .28); ctx.translate(cx, bot); ctx.scale(k, k); ctx.translate(-cx, -bot);
    const tx = clamp(hx, cx - bw / 2 + 70, cx + bw / 2 - 70), tipY = Math.min(Math.max(hy - 18, bot + 40), bot + 120);
    ctx.shadowColor = 'rgba(0,0,0,.35)'; ctx.shadowBlur = 24; ctx.shadowOffsetY = 8;
    ctx.fillStyle = '#ffffff'; ctx.strokeStyle = '#141018'; ctx.lineWidth = 7; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.moveTo(tx - 34, bot - 4); ctx.lineTo(clamp(hx, tx - 70, tx + 70), tipY); ctx.lineTo(tx + 30, bot - 4); ctx.closePath(); ctx.fill(); ctx.stroke();
    rrect(ctx, cx - bw / 2, top, bw, bh, 40); ctx.fill(); ctx.shadowColor = 'transparent'; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(tx - 30, bot - 3.5); ctx.lineTo(tx + 26, bot - 3.5); ctx.lineWidth = 9; ctx.strokeStyle = '#ffffff'; ctx.stroke();
    const total = said.length, shown = Math.max(1, Math.ceil(clamp((lt - .05) / Math.max(.5, d * .72)) * total));
    let used = 0; ctx.fillStyle = '#141018';
    lines.forEach((l, i) => { const n = clamp(shown - used, 0, l.length); used += l.length + 1; if (n <= 0) return;
      const full = ctx.measureText(l).width, x0 = cx - full / 2; ctx.textAlign = 'left'; ctx.fillText(l.slice(0, n), x0, top + 29 + lh / 2 + i * lh); });
    ctx.restore();
  }
  // Spiel-Chat wie in einem Online-Spiel: Nachricht tippt sich Buchstabe für Buchstabe
  function chat(ctx, msg, lt) {
    base(ctx);
    const i = msg.indexOf(':'), who = i > 0 ? msg.slice(0, i).trim() : '???', said = i > 0 ? msg.slice(i + 1).trim() : msg;
    const n = Math.floor(clamp((lt - .15) / Math.max(.4, said.length * .045)) * said.length);
    const x = 50, y = 430, w = 900, h = 180;
    ctx.save(); ctx.globalAlpha = clamp(lt / .15) * .9; rrect(ctx, x, y, w, h, 18); ctx.fillStyle = 'rgba(8,8,14,.72)'; ctx.fill();
    ctx.globalAlpha = 1; ctx.font = '700 46px Poppins'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillStyle = '#9aa3b5'; ctx.fillText('Chat', x + 30, y + 44);
    ctx.fillStyle = '#ff5a4f'; ctx.fillText(who + ':', x + 30, y + 122); const ww = ctx.measureText(who + ': ').width;
    ctx.fillStyle = '#ffffff'; ctx.font = '700 54px Poppins'; ctx.fillText(said.slice(0, n) + ((lt * 2) % 1 < .5 && n < said.length ? '|' : ''), x + 30 + ww, y + 122, w - 60 - ww);
    ctx.restore();
  }
  return { draw, types: TYPES3 };
})();
window.B3 = B3;
