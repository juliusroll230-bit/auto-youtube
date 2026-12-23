// PS1-Baukasten für „In dieser Stadt“ (eigener Code, 23.12.2026): Texturen 64x64, Einrasten der Ecken, verzerrte Texturen, Punktmuster
// Größe kommt aus der Adresse (?w=640&h=360 für lange Videos im Querformat), ohne Angabe Hochformat für Shorts
const GR_=new URLSearchParams(location.search),W=+GR_.get('w')||270,H=+GR_.get('h')||480,QUER=W>H,SV=W/H,TAU=Math.PI*2;
function rnd(s){return ()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const TEX={};
function tex(name,draw){
  if(TEX[name])return TEX[name];
  const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d');g.imageSmoothingEnabled=false;
  let h=7;for(const ch of name)h=h*31+ch.charCodeAt(0)|0;
  draw(g,rnd(h));
  const t=new THREE.CanvasTexture(c);t.magFilter=t.minFilter=THREE.NearestFilter;t.generateMipmaps=false;t.wrapS=t.wrapT=THREE.RepeatWrapping;
  return TEX[name]=t;
}
function shade(hex,f){const n=parseInt(hex.slice(1),16);const k=v=>Math.max(0,Math.min(255,Math.round(v*f)));return `rgb(${k(n>>16)},${k(n>>8&255)},${k(n&255)})`}
function noise(g,r,col,amt=.12,px=2){for(let y=0;y<64;y+=px)for(let x=0;x<64;x+=px){g.fillStyle=shade(col,1-amt+r()*amt*2);g.fillRect(x,y,px,px)}}
const plain=(c,a=.07)=>tex('p'+c+a,(g,r)=>noise(g,r,c,a,4));
const T={
 stoff:c=>tex('st'+c,(g,r)=>{noise(g,r,c,.08,2);g.fillStyle=shade(c,.72);for(let i=0;i<64;i+=16)g.fillRect(0,i,64,1)}),
 streif:(c,d)=>tex('sr'+c+d,(g,r)=>{noise(g,r,c,.06,2);g.fillStyle=d;for(let i=4;i<64;i+=16)g.fillRect(0,i,64,7)}),
 pflaster:c=>tex('pf'+c,(g,r)=>{g.fillStyle=shade(c,.62);g.fillRect(0,0,64,64);for(let y=0;y<4;y++)for(let x=0;x<4;x++){const o=y%2*8;g.fillStyle=shade(c,.88+r()*.26);for(const q of[0,-64])g.fillRect(x*16+o+q+1,y*16+1,14,14);g.fillStyle=shade(c,1.18);g.fillRect(x*16+o+2,y*16+2,8,1)}}),
 ziegel:c=>tex('zi'+c,(g,r)=>{for(let y=0;y<8;y++)for(let x=-1;x<8;x++){g.fillStyle=shade(c,.82+r()*.32);g.fillRect(x*8+(y%2)*4,y*8,8,8);g.fillStyle=shade(c,.55);g.fillRect(x*8+(y%2)*4,y*8+7,8,1);g.fillRect(x*8+(y%2)*4,y*8,1,8)}}),
 holz:c=>tex('ho'+c,(g,r)=>{for(let x=0;x<64;x+=16){const f=.85+r()*.3;for(let y=0;y<64;y+=2){g.fillStyle=shade(c,f*(.93+r()*.14));g.fillRect(x,y,16,2)}g.fillStyle=shade(c,.5);g.fillRect(x,0,1,64)}}),
 gras:c=>tex('gr'+c,(g,r)=>{noise(g,r,c,.16,2);for(let i=0;i<60;i++){g.fillStyle=shade(c,1.3);g.fillRect(r()*64|0,r()*64|0,1,3)}}),
 wand:(c,f='#ffd873',laden='#3f6d7a')=>tex('wa'+c+f+laden,(g,r)=>{noise(g,r,c,.05,2);
   g.fillStyle=shade(c,.72);g.fillRect(0,61,64,3);
   for(const x of[8,38]){g.fillStyle='#4a2f2a';g.fillRect(x-1,13,20,30);g.fillStyle=f;g.fillRect(x+1,15,16,26);g.fillStyle='#fff3c0';g.fillRect(x+2,16,5,8);g.fillStyle='#4a2f2a';g.fillRect(x+8,15,2,26);g.fillRect(x+1,27,16,2);g.fillStyle=laden;g.fillRect(x-5,13,4,30);g.fillRect(x+19,13,4,30);g.fillStyle='#7d4a32';g.fillRect(x-3,43,24,4);for(let i=0;i<6;i++){g.fillStyle=['#e2574c','#f2a33c','#5c9e4a'][r()*3|0];g.fillRect(x-2+i*4,40,3,3)}}}),
 tuer:(c,d)=>tex('tu'+c+d,(g,r)=>{noise(g,r,c,.05,2);g.fillStyle='#4a2f2a';g.fillRect(6,12,22,52);g.fillStyle=d;g.fillRect(8,14,18,50);g.fillStyle=shade(d,.7);g.fillRect(11,18,12,16);g.fillRect(11,40,12,18);g.fillStyle='#ffd34d';g.fillRect(22,38,3,3);
   g.fillStyle='#4a2f2a';g.fillRect(34,18,26,26);g.fillStyle='#ffd873';g.fillRect(36,20,22,22);g.fillStyle='#fff3c0';g.fillRect(37,21,7,9);g.fillStyle='#4a2f2a';g.fillRect(46,20,2,22)}),
 uhr:h=>tex('uhr'+h,(g,r)=>{noise(g,r,'#8d5a3f',.08,2);g.fillStyle='#3a2320';g.beginPath();g.arc(32,32,30,0,TAU);g.fill();g.fillStyle='#fff1cf';g.beginPath();g.arc(32,32,26,0,TAU);g.fill();g.fillStyle='#3a2320';for(let i=0;i<12;i++){const a=i/12*TAU;g.fillRect(31+Math.sin(a)*22|0,31-Math.cos(a)*22|0,i%3?2:4,i%3?2:4)}
   const z=(a,l,w)=>{for(let i=0;i<l;i++)g.fillRect(32+Math.sin(a)*i-w/2|0,32-Math.cos(a)*i-w/2|0,w,w)};z((h%12)/12*TAU,13,4);g.fillStyle='#c2372f';z((h%1)*TAU,20,3)}),
 fell:c=>tex('fe'+c,(g,r)=>{noise(g,r,c,.16,2)}),
 wolke:()=>tex('wolke',(g,r)=>noise(g,r,'#ffe3cf',.07,8)),
 brot:()=>tex('brot',(g,r)=>{noise(g,r,'#d98a3a',.12,4);g.fillStyle='#f3c27a';for(let i=0;i<4;i++)g.fillRect(8+i*14,14,6,30)}),
 eisen:()=>tex('eisen',(g,r)=>{noise(g,r,'#7d8796',.12,4);g.fillStyle='#4b5361';g.fillRect(0,46,64,18);g.fillStyle='#c8d0dc';for(const x of[6,26,46])g.fillRect(x,10,6,6)}),
};
// Gesicht: Haut, Augen (auf/zu/gross/froh/wuetend), Mund (0..3), Bart, Brille
function gesicht(o,au,mu){const k=[o.haut,o.bart||'',o.brille||'',o.wange||'',au,mu].join('|');
 return tex('ge'+k,(g,r)=>{noise(g,r,o.haut,.045,4);const y=26;
  for(const [i,x] of [[0,17],[1,38]]){
   if(au==='zu'){g.fillStyle='#2b1b22';g.fillRect(x,y+6,10,2);g.fillRect(x-1,y+5,2,2);g.fillRect(x+9,y+5,2,2)}
   else if(au==='froh'){g.fillStyle='#2b1b22';g.fillRect(x+2,y,6,3);g.fillRect(x,y+2,3,5);g.fillRect(x+7,y+2,3,5)}
   else{const b=au==='gross'?14:11,q=au==='gross'?-3:0;g.fillStyle='#2b1b22';g.fillRect(x-1,y-1+q,12,b+2);g.fillStyle='#fffaf0';g.fillRect(x,y+q,10,b);g.fillStyle='#2b1b22';g.fillRect(x+(i?2:4),y+3+q/2,4,au==='gross'?5:7);g.fillStyle='#fff';g.fillRect(x+(i?2:4),y+3+q/2,2,2);
     if(au==='sauer'){g.fillStyle=o.haut;g.fillRect(x-1,y-2,12,4);g.fillStyle='#2b1b22';g.fillRect(x-1,y+2,12,2)}}
     if(au==='schlau'){g.fillStyle=o.haut;g.fillRect(x-1,y-2,12,6);g.fillStyle='#2b1b22';g.fillRect(x-1,y+3,12,2)}
   g.fillStyle=o.braue||'#4a2b22';if(au==='traurig'){for(let j=0;j<10;j++)g.fillRect(x+j,y-7+(i?1:-1)*(j-5)*.45|0,2,3)}else if(au==='sauer'){for(let j=0;j<10;j++)g.fillRect(x+j,y-6+(i?-1:1)*(j-5)*.4|0,2,3)}else g.fillRect(x,y-(au==='gross'?11:7),10,3);
   g.fillStyle=o.wange||'#f08a78';g.fillRect(i?46:11,y+15,7,4)}
  g.fillStyle='#5a1f28';
  if(mu===0){g.fillRect(26,50,13,2);g.fillRect(24,48,2,2);g.fillRect(39,48,2,2)}
  if(mu===1){g.fillRect(27,47,11,6);g.fillStyle='#ef7f7a';g.fillRect(29,51,7,2)}
  if(mu===2){g.fillRect(25,46,15,11);g.fillStyle='#fff';g.fillRect(27,46,11,3);g.fillStyle='#ef7f7a';g.fillRect(28,53,9,3)}
  if(mu===3){g.fillRect(26,51,13,2);g.fillRect(24,53,2,2);g.fillRect(39,53,2,2)}
  if(o.bart){g.fillStyle=o.bart;g.fillRect(18,42,29,6);g.fillRect(15,40,6,5);g.fillRect(44,40,6,5)}
  if(o.brille){g.fillStyle=o.brille;for(const x of[14,35]){g.fillRect(x,22,16,2);g.fillRect(x,40,16,2);g.fillRect(x,22,2,20);g.fillRect(x+14,22,2,20)}g.fillRect(30,30,5,2)}
 })}
function dinggesicht(au,mu){return tex('dg'+au+mu,(g,r)=>{g.clearRect(0,0,64,64);const S='#2b1b22';
 for(const [i,x] of [[0,8],[1,38]]){
  if(au==='zu'){g.fillStyle=S;g.fillRect(x,24,18,4)}
  else if(au==='froh'){g.fillStyle=S;g.fillRect(x+3,14,12,5);g.fillRect(x,18,5,9);g.fillRect(x+13,18,5,9)}
  else{const b=au==='gross'?26:20;g.fillStyle=S;g.fillRect(x-1,7,20,b+4);g.fillStyle='#fffaf0';g.fillRect(x+1,9,16,b);g.fillStyle=S;g.fillRect(x+(i?3:7),14,7,au==='gross'?9:12);g.fillStyle='#fff';g.fillRect(x+(i?3:7),14,3,3);
   if(au==='schlau'){g.fillStyle=S;g.fillRect(x-1,7,20,9)}
   if(au==='sauer'||au==='traurig'){g.fillStyle=S;for(let j=0;j<20;j++){const h=(au==='sauer')===(i===0)?j:19-j;g.fillRect(x-1+j,5,1,3+h*.55|0)}}}}
 g.fillStyle='#5a1f28';if(mu===0){g.fillRect(20,50,24,3);g.fillRect(17,46,4,4);g.fillRect(43,46,4,4)}
 if(mu===1){g.fillRect(23,44,18,9);g.fillStyle='#ef7f7a';g.fillRect(27,50,10,3)}
 if(mu===2){g.fillRect(19,42,26,18);g.fillStyle='#fff';g.fillRect(22,42,20,4);g.fillStyle='#ef7f7a';g.fillRect(25,54,14,5)}
 if(mu===3){g.fillRect(20,48,24,3);g.fillRect(17,51,4,4);g.fillRect(43,51,4,4)}})}
const U={grau:{value:0},res:{value:new THREE.Vector2(W,H)},sonne:{value:new THREE.Vector3(-.45,.55,.65).normalize()},licht:{value:new THREE.Color('#ffd9a8')},schatt:{value:new THREE.Color('#8b6aa0')},nebel:{value:new THREE.Color('#ff9a6b')},nah:{value:30},fern:{value:110}};
const VS=`
varying vec3 vUW; varying vec3 vL; varying float vF; uniform vec2 res; uniform vec3 sonne,licht,schatt; uniform float nah,fern,voll; uniform vec2 rep;
void main(){ vec4 p=modelViewMatrix*vec4(position,1.); vec4 c=projectionMatrix*p;
 vec2 g=res*.5; if(c.w>0.){ c.xy=floor(c.xy/c.w*g+.5)/g*c.w; }
 gl_Position=c; float w=max(c.w,.05); vUW=vec3(uv*rep*w,w);
 vec3 n=normalize(mat3(modelMatrix)*normal); float d=max(dot(n,sonne),0.); float h=n.y*.5+.5;
 vL=mix(mix(schatt*(.62+.3*h),vec3(1.),.12)+licht*d*.85,vec3(1.),voll); vF=smoothstep(nah,fern,-p.z);}`;
const FS=`varying vec3 vUW; varying vec3 vL; varying float vF; uniform sampler2D map; uniform vec3 nebel,farbe; uniform float nebelAn,grau,bunt;
void main(){ vec4 t=texture2D(map,vUW.xy/vUW.z); if(t.a<.5)discard; vec3 c=mix(t.rgb*farbe*vL,nebel,vF*nebelAn); float h=dot(c,vec3(.3,.59,.11)); gl_FragColor=vec4(mix(c,vec3(h)*vec3(1.02,1.,.97),grau*(1.-bunt)),1.);}`;
function mat(map,o={}){return new THREE.ShaderMaterial({vertexShader:VS,fragmentShader:FS,side:o.beid?THREE.DoubleSide:THREE.FrontSide,uniforms:{...U,map:{value:map},rep:{value:new THREE.Vector2(...(o.rep||[1,1]))},farbe:{value:new THREE.Color(o.farbe||'#ffffff')},voll:{value:o.voll||0},nebelAn:{value:o.nebel??1},bunt:{value:0}}})}
const flach=g=>{const n=g.index?g.toNonIndexed():g;n.computeVertexNormals();return n};
function kiste(b,h,t,m,o={}){const g=new THREE.BoxGeometry(b,h,t);if(o.oben!==undefined||o.obenT!==undefined){const p=g.attributes.position;for(let i=0;i<p.count;i++)if(p.getY(i)>0){p.setX(i,p.getX(i)*(o.oben??1));p.setZ(i,p.getZ(i)*(o.obenT??o.oben??1))}}
 const k=new THREE.Mesh(flach(g),Array.isArray(m)?m:m);if(o.unten)k.geometry.translate(0,h/2,0);if(o.haeng)k.geometry.translate(0,-h/2,0);return k}
function rohr(ro,ru,h,s,m,o={}){const g=new THREE.CylinderGeometry(ro,ru,h,s,o.ringe||1,!!o.offen);if(o.dreh)g.rotateY(o.dreh);if(o.haeng)g.translate(0,-h/2,0);if(o.unten)g.translate(0,h/2,0);return new THREE.Mesh(flach(g),m)}
function kugel(r,a,b,m){return new THREE.Mesh(flach(new THREE.SphereGeometry(r,a,b)),m)}
const G=(...k)=>{const g=new THREE.Group();k.flat().forEach(x=>x&&g.add(x));return g};
const at=(m,x,y,z,rx=0,ry=0,rz=0)=>{m.position.set(x,y,z);m.rotation.set(rx,ry,rz);return m};
const OBJ=[];const obj=(name,g)=>{let n=0;g.traverse(q=>{if(q.isMesh&&!q.userData.eigen)n+=q.geometry.attributes.position.count/3});g.userData.name=name;g.userData.tri=n;OBJ.push([name,n]);return g};
// ---------- Figur (ca. 1,8 hoch, eigener Bau: grosser kantiger Birnen-Kopf, Faeustlinge)
function figur(o){
 const haut=mat(o.holz?T.holz(o.haut):plain(o.haut)),jacke=mat(o.muster||T.stoff(o.jacke)),hose=mat(T.stoff(o.hose)),schuh=mat(o.eisen?T.eisen():plain(o.schuh||'#5b3a2e'));
 const f=new THREE.Group(),h=new THREE.Group();f.add(h);h.position.y=.78;
 const rumpf=new THREE.Group();h.add(rumpf);
 const bauch=rohr(.24*(o.dick||1),.33*(o.dick||1),.62,6,jacke,{unten:1});bauch.scale.z=.78;rumpf.add(bauch);
 if(o.rock){const r=rohr(.3,.46,.5,6,hose,{haeng:1});r.scale.z=.85;r.position.y=.08;h.add(r)}else{const b=rohr(.33*(o.dick||1),.29*(o.dick||1),.2,6,hose,{haeng:1});b.scale.z=.78;b.position.y=.03;h.add(b)}
 const kopf=new THREE.Group();kopf.position.y=.64;rumpf.add(kopf);
 // Kopf: 8 Ecken, unten schmal, oben breit; vorn ein eigenes Gesichtsfeld
 const kg=new THREE.CylinderGeometry(.36,.25,.62,8,1);kg.rotateY(Math.PI/8);kg.translate(0,.33,0);const km=new THREE.Mesh(flach(kg),haut);km.scale.z=.9;kopf.add(km);
 const gm=mat(gesicht(o,'auf',0));const gg=new THREE.PlaneGeometry(1,1,2,2);{const p=gg.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i);const r=(.25+(.11)*(y+.5));p.setXYZ(i,x*2*r*.80,.02+(y+.5)*.62,(r*.9)*(Math.abs(x)>.4?.80:.98)+.012)}}
 const gesichtM=new THREE.Mesh(flach(gg),gm);kopf.add(gesichtM);
 let nase=null;if(o.holz||o.nase){nase=new THREE.Group();nase.position.set(0,.29,.3);nase.rotation.x=1.45;const n=rohr(.026,.05,1,6,haut,{unten:1});nase.add(n);nase.userData.n=n;kopf.add(nase);naseLang(nase,o.nase||1)}
 else{const n=rohr(.0,.055,.13,4,haut);n.rotation.x=1.5;n.position.set(0,.27,.36);kopf.add(n)}
 // Eselsohren: innen rosa, stehen oben am Kopf und wackeln mit ihm
 let ohren=null;if(o.ohren==='esel'){ohren=new THREE.Group();ohren.position.y=.6;const a=mat(plain('#8f8791',.1)),b=mat(plain('#e6a0a0'));for(const s of[-1,1]){const l=new THREE.Group();l.add(rohr(.03,.1,.3,6,a,{unten:1}));const c=rohr(.1,.07,.3,6,a,{unten:1});l.children[0].position.y=.28;l.add(c);const i=kiste(.09,.34,.03,b,{unten:1});i.position.set(0,.08,.085);l.add(i);l.position.set(s*.2,0,0);l.rotation.z=-s*.22;l.scale.set(1.15,1.25,1.15);ohren.add(l)}kopf.add(ohren)}
 if(o.ohren==='spitz')for(const s of[-1,1]){const q=rohr(0,.15,.32,4,haut);q.position.set(s*.23,.78,-.02);q.rotation.z=-s*.16;kopf.add(q)}
 const haar=o.haar&&mat(plain(o.haar,.14));
 if(o.frisur==='kurz'){if(!o.hut){const q=rohr(.3,.385,.2,8,haar,{dreh:Math.PI/8});q.scale.z=.92;q.position.set(0,.74,-.02);kopf.add(q)}const n=kiste(.6,.34,.16,haar);n.position.set(0,.46,-.27);kopf.add(n)}
 if(o.frisur==='dutt'){const q=rohr(.26,.385,.22,8,haar,{dreh:Math.PI/8});q.scale.z=.95;q.position.set(0,.75,-.03);kopf.add(q);const n=kiste(.62,.4,.16,haar);n.position.set(0,.44,-.27);kopf.add(n);const d=rohr(.1,.15,.2,6,haar);d.position.set(0,.86,-.06);kopf.add(d)}
 if(o.frisur==='lang'){const q=rohr(.28,.39,.22,8,haar,{dreh:Math.PI/8});q.scale.z=.95;q.position.set(0,.75,-.02);kopf.add(q);const n=kiste(.74,.8,.2,haar,{oben:.86});n.position.set(0,.26,-.27);kopf.add(n)}
 if(o.hut==='bommel'){const m1=mat(T.streif(o.hutf,'#9fe0c0'));const q=rohr(.2,.4,.34,8,m1,{dreh:Math.PI/8});q.scale.z=.95;q.position.set(0,.81,0);kopf.add(q);const b=kiste(.17,.17,.17,mat(plain('#fff0d0')));b.position.set(0,1.05,0);b.rotation.y=.6;kopf.add(b)}
 if(o.hut==='teig'){const w=mat(plain('#f0d8a8',.07));const q=rohr(.3,.4,.13,8,w,{dreh:.39});q.position.y=.7;kopf.add(q);const b=rohr(.02,.27,.36,7,w);b.position.set(.07,.92,-.02);b.rotation.z=-.42;kopf.add(b)}
 if(o.hut==='koch'){const w=mat(plain('#fff6ea',.04));const q=rohr(.33,.33,.22,8,w,{dreh:.39});q.position.y=.76;kopf.add(q);const b=rohr(.36,.46,.3,8,w,{dreh:.39});b.position.y=.98;b.rotation.z=.06;kopf.add(b)}
 if(o.hut==='krempe'){const w=mat(plain(o.hutf));const q=rohr(.6,.6,.05,8,w);q.position.y=.63;kopf.add(q);const b=rohr(.26,.34,.3,8,w);b.position.y=.8;kopf.add(b)}
 if(o.frisur==='zopf'){const q=rohr(.28,.39,.22,8,haar,{dreh:Math.PI/8});q.position.set(0,.75,-.02);kopf.add(q);const n=kiste(.62,.36,.16,haar);n.position.set(0,.46,-.27);kopf.add(n);const z=kiste(.16,.62,.16,haar,{haeng:1,oben:.7});z.position.set(0,.62,-.4);z.rotation.x=.35;kopf.add(z)}
 if(o.frisur==='locken')for(const [x,y,z,g] of[[0,.8,0,.46],[-.3,.66,-.04,.3],[.3,.66,-.04,.3],[-.2,.5,-.28,.32],[.2,.5,-.28,.32],[0,.72,-.26,.36]]){const q=kiste(g,g*.8,g,haar,{oben:.75});q.position.set(x,y,z);q.rotation.y=x*3;kopf.add(q)}
 if(o.hut==='zylinder'){const w=mat(plain(o.hutf||'#2b2430'));const q=rohr(.52,.52,.05,8,w);q.position.y=.64;kopf.add(q);const b=rohr(.34,.31,.5,8,w);b.position.y=.9;kopf.add(b);const c=rohr(.33,.33,.09,8,mat(plain('#d9483b')));c.position.y=.72;kopf.add(c)}
 if(o.hut==='polizei'){const w=mat(plain(o.hutf||'#33508f'));const q=rohr(.44,.34,.2,8,w,{dreh:.39});q.position.y=.78;kopf.add(q);const s=kiste(.56,.05,.26,mat(plain('#2b2430')));s.position.set(0,.67,.34);s.rotation.x=.15;kopf.add(s);const b=kiste(.14,.12,.04,mat(plain('#ffd34d')));b.position.set(0,.8,.38);kopf.add(b)}
 if(o.hut==='krone'){const w=mat(plain('#ffcf45'));const q=rohr(.36,.33,.16,8,w,{dreh:.39});q.position.y=.74;kopf.add(q);for(let i=0;i<6;i++){const a=i/6*TAU,z=rohr(0,.09,.2,4,w);z.position.set(Math.sin(a)*.3,.9,Math.cos(a)*.28);kopf.add(z)}}
 const arm=s=>{const a=new THREE.Group();a.position.set(s*.27*(o.dick||1),.55,0);rumpf.add(a);a.add(rohr(.1,.085,.32,5,jacke,{haeng:1,offen:1}));const e=new THREE.Group();e.position.y=-.31;a.add(e);e.add(rohr(.095,.1,.28,5,o.holz?haut:jacke,{haeng:1,offen:1}));if(o.holz)e.add(kugel(.1,6,4,mat(plain('#7a4a2c'))));const f=kiste(.17,.19,.15,haut,{haeng:1,oben:.8});f.position.y=-.26;e.add(f);return[a,e,f]};
 const bein=s=>{const a=new THREE.Group();a.position.set(s*.15*(o.dick||1),-.08,0);h.add(a);a.add(rohr(.125,.1,.34,5,hose,{haeng:1,offen:1}));const e=new THREE.Group();e.position.y=-.32;a.add(e);e.add(rohr(.105,.1,.32,5,o.holz?haut:hose,{haeng:1,offen:1}));if(o.holz)e.add(kugel(.11,6,4,mat(plain('#7a4a2c'))));const f=new THREE.Group();f.position.set(0,-.3,0);const E=o.eisen?1.55:1;const sh=kiste(.2*E,.15*E,.36*E,schuh,{oben:.85});sh.position.set(0,-.005-(E-1)*.05,.07);f.add(sh);if(o.eisen){const socke=kiste(.17,.12,.3,mat(T.streif('#fff0d0','#e2574c')),{oben:.85});socke.position.set(0,0,.06);socke.visible=false;socke.userData.eigen=1;f.add(socke);f.userData={schuh:sh,socke}}e.add(f);return[a,e,f]};
 const [aL,eL,hL]=arm(-1),[aR,eR,hR]=arm(1),[bL,kL,fL]=bein(-1),[bR,kR,fR]=bein(1);
 Object.assign(f.userData,{j:{h,rumpf,kopf,aL,aR,eL,eR,bL,bR,kL,kR},hL,hR,fL,fR,o,gm,nase,ohren});
 return obj(o.name,f)}
const naseLang=(g,k)=>{g.userData.n.scale.set(1+k*.02,.13*k,1+k*.02)};   // 1 = kurze Holznase, 8 = länger als der Arm
const mimik=(f,au,mu)=>{f.userData.gm.uniforms.map.value=gesicht(f.userData.o,au,mu)};
// Posen: Winkel [x,z] je Gelenk
const POSEN={
 steh:{aL:[0,-.12],aR:[0,.12],eL:[-.15],eR:[-.15]},
 stolz:{aL:[.2,-.85],aR:[.2,.85],eL:[-.2,1.5],eR:[-.2,-1.5],kopf:[-.12,0],bL:[0,-.18],bR:[0,.18]},
 hoch:{aL:[-2.9,-.25],aR:[-2.9,.25],eL:[-.1],eR:[-.1],kopf:[-.5,0],rumpf:[-.12,0]},
 zappel:{aL:[-2.2,-.9],aR:[-1.6,1.2],eL:[-.5],eR:[-.8],bL:[-.7,-.3],bR:[.5,.3],kL:[.9],kR:[.7],kopf:[-.3,.2]},
 flug:{aL:[-1.3,-1.1],aR:[-1.3,1.1],eL:[-.3],eR:[-.3],bL:[.3,-.25],bR:[-.3,.25],kL:[.6],kR:[.9],kopf:[-.4,0]},
 flug2:{aL:[-2.7,-.5],aR:[-2.7,.5],eL:[-.2],eR:[-.2],bL:[.15,-.1],bR:[.3,.1],kL:[.3],kR:[.2],kopf:[-.7,0]},
 hammer:{aR:[-2.2,.15],eR:[-.7],aL:[-1.1,.1],eL:[-.4],rumpf:[.2,0],kopf:[.25,0]},
 schlaf:{aL:[-.5,.15],aR:[-.5,-.15],eL:[-1.4],eR:[-1.4],kopf:[0,.25]},
 leine:{aR:[-2.6,.1],eR:[-.15],aL:[.35,-.12],eL:[-.4]},
 nein:{aL:[-.4,-.4],aR:[-.4,.4],eL:[-1.7],eR:[-1.7],kopf:[.1,0]},
 zeig:{aR:[-2.75,.2],eR:[-.05],aL:[.1,-.5],eL:[-.6,1.1],kopf:[-.4,0]},
 denk:{aR:[-1.0,-.35],eR:[-1.9],aL:[-.5,.35],eL:[-1.5,.4],kopf:[.12,.18],rumpf:[.05,0]},
 zieh:{rumpf:[.95,0],aL:[-1.0,.05],aR:[-1.0,-.05],eL:[-.2],eR:[-.2],bR:[-1.0,0],kR:[.7],kopf:[-.3,0]},
 land:{h:[0,0],bL:[-1.2,-.35],bR:[-1.2,.35],kL:[1.9],kR:[1.9],rumpf:[.5,0],aL:[-.5,-.9],aR:[-.5,.9],kopf:[-.3,0]},
 staun:{aL:[-.6,-.9],aR:[-.6,.9],eL:[-1.0],eR:[-1.0],kopf:[-.75,0],rumpf:[-.18,0]},
 freu:{aL:[-2.5,-.6],aR:[-2.5,.6],eL:[-.5],eR:[-.5],kopf:[-.15,0],bL:[-.3,-.15],kL:[.6]},
 halt:{aL:[-1.35,.42],aR:[-1.35,-.42],eL:[-.65],eR:[-.65],kopf:[-.1,.05]},
 haltflug:{aL:[-1.35,.42],aR:[-1.35,-.42],eL:[-.65],eR:[-.65],kopf:[-.35,.05],bL:[-.7,-.25],bR:[-.2,.25],kL:[1.1],kR:[.8]},
 schirm:{aR:[-1.9,.25],eR:[-.9],aL:[-.1,-.9],eL:[-.3,1.6],kopf:[0,-.08]},
 angel:{aL:[-1.2,.2],aR:[-1.35,-.25],eL:[-.5],eR:[-.35],kopf:[-.2,0]},
 wink:{aR:[-2.8,.5],eR:[-.3],aL:[.1,-.8],eL:[-.2,1.4],kopf:[-.4,.1]},
 sitz:{bL:[-1.5,-.12],bR:[-1.5,.12],kL:[1.5],kR:[1.5],aL:[-.6,.1],aR:[-.6,-.1],eL:[-.5],eR:[-.5]},
 traurig:{kopf:[.42,0],rumpf:[.16,0],aL:[.05,.04],aR:[.05,-.04],eL:[-.1],eR:[-.1]},
 ruf:{aL:[-1.75,.12],aR:[-1.75,-.12],eL:[-1.55],eR:[-1.55],kopf:[-.25,0],rumpf:[-.1,0]},
 klatsch:{aL:[-1.25,.35],aR:[-1.25,-.35],eL:[-.5],eR:[-.5]},
 ausschau:{aR:[-1.9,.45],eR:[-1.9,-.3],aL:[.1,-.3],eL:[-.3],kopf:[-.1,0]},
 schieb:{rumpf:[.45,0],aL:[-1.75,.05],aR:[-1.75,-.05],eL:[-.1],eR:[-.1],kopf:[-.3,0]},
 psst:{aR:[-1.35,-.5],eR:[-1.75],aL:[.1,-.12],eL:[-.2],kopf:[.08,.1]},
 nies:{rumpf:[.7,0],kopf:[.35,0],aL:[-.9,.4],aR:[-.9,-.4],eL:[-1.7],eR:[-1.7]},
 luft:{rumpf:[-.25,0],kopf:[-.45,0],aL:[-.5,-.6],aR:[-.5,.6],eL:[-1.2],eR:[-1.2]},
 zeigseit:{aR:[-1.5,.95],eR:[-.05],aL:[.1,-.45],eL:[-.5,1.0],kopf:[0,0]},
 binde:{bL:[-1.3,-.12],bR:[-.1,.14],kL:[1.45],kR:[1.75],rumpf:[.62,0],aL:[-1.0,.12],aR:[-1.0,-.12],eL:[-.55],eR:[-.55],kopf:[-.12,0]},
 heb:{aL:[-2.95,-.12],aR:[-2.95,.12],eL:[-.15],eR:[-.15],kopf:[-.1,0]},
 zaehl:{aR:[-1.5,-.1],eR:[-1.0],aL:[-.1,-.9],eL:[-.2,1.6],kopf:[-.45,-.1]},
};
function pose(f,p,p2,k,extra){const A=POSEN[p]||{},B=p2?POSEN[p2]:A;for(const [n,g] of Object.entries(f.userData.j)){const a=A[n]||[0,0],b=B[n]||[0,0];const e=(extra&&extra[n])||[0,0];const z=(q,i)=>(q[i]||0);const kk=p2?k:0;g.rotation.x=z(a,0)*(1-kk)+z(b,0)*kk+z(e,0);g.rotation.z=z(a,1)*(1-kk)+z(b,1)*kk+z(e,1);if(n==='kopf')g.rotation.y=e[2]||0}}
function gang(f,t,v=9,k=1){const s=Math.sin(t*v),j=f.userData.j;j.bL.rotation.x+=s*.75*k;j.bR.rotation.x-=s*.75*k;j.kL.rotation.x+=Math.max(0,-Math.cos(t*v))*.9*k;j.kR.rotation.x+=Math.max(0,Math.cos(t*v))*.9*k;j.h.position.y=.78+Math.abs(Math.cos(t*v))*.05*k}
// ---------- Dackel Keks
function dackel(c='#a5602f',ohr='#5b3020',band='#2f8f9e'){
 const m=mat(T.fell(c)),d=mat(T.fell(ohr)),s=mat(plain('#2b1b22')),w=mat(plain('#fffaf0',.02)),b=mat(plain(band));
 const g=new THREE.Group();const r=rohr(.2,.18,1.05,6,m);r.rotation.x=Math.PI/2;r.position.y=.42;g.add(r);
 const k=new THREE.Group();k.position.set(0,.62,.55);g.add(k);k.add(at(kiste(.34,.32,.34,m,{oben:.8}),0,.1,.05));const sn=at(kiste(.19,.16,.3,m,{oben:.8}),0,.04,.33);k.add(sn);k.add(at(kiste(.11,.09,.07,s),0,.1,.49));
 for(const q of[-1,1]){k.add(at(kiste(.085,.11,.03,w),q*.09,.2,.215));k.add(at(kiste(.05,.07,.03,s),q*.085,.19,.235))}
 const o=[-1,1].map(q=>{const p=new THREE.Group();p.position.set(q*.17,.24,0);p.add(kiste(.05,.36,.2,d,{haeng:1,oben:.7}));k.add(p);return p});
 g.add(at(rohr(.2,.21,.08,6,b),0,.5,.43,.9));
 const bein=[[-1,.36],[1,.36],[-1,-.36],[1,-.36]].map(([q,z])=>{const p=new THREE.Group();p.position.set(q*.12,.34,z);p.add(kiste(.1,.34,.12,m,{haeng:1}));g.add(p);return p});
 const sw=new THREE.Group();sw.position.set(0,.5,-.52);sw.add(rohr(.02,.05,.4,4,m,{unten:1}));sw.rotation.x=-.8;g.add(sw);
 const zu=at(kiste(.1,.03,.16,mat(plain('#ef7f7a'))),0,-.06,.4,.3);k.add(zu);
 g.userData={k,o,bein,sw,zu};return obj('Dackel',g)}
function dackelAnim(g,t,art='zappel'){const u=g.userData;u.sw.rotation.z=Math.sin(t*22)*.7;u.o.forEach((p,i)=>p.rotation.z=(i?1:-1)*(art==='zappel'?1.3+Math.sin(t*14)*.35:.15+Math.abs(Math.sin(t*9))*.25));u.bein.forEach((p,i)=>p.rotation.x=art==='zappel'?Math.sin(t*16+i*1.6)*.9:0);u.k.rotation.x=art==='zappel'?-.25+Math.sin(t*7)*.12:Math.sin(t*5)*.08}
// Unser Markenzeichen: orange Katze mit blauem Eimer auf dem Kopf (sitzt, Blick nach +z, ca. 1,15 hoch)
function katze(){
 const O='#f0862a',W='#fff3df';
 const fell=mat(tex('katze',(g,r)=>{noise(g,r,O,.1,2);g.fillStyle='#b4511a';for(let y=5;y<64;y+=16)for(let x=0;x<64;x+=2){const h=x%16<8?6:3;g.fillRect(x,y+(x%32<16?0:2),2,h)}})),glatt=mat(tex('katzeg',(g,r)=>noise(g,r,O,.1,2)));
 const hell=mat(plain(W,.04)),s=mat(plain('#1f1720')),gruen=mat(plain('#c8f04a',.03)),rosa=mat(plain('#ef7f8a')),blau=mat(plain('#2f74e0',.05)),dunkel=mat(plain('#1b4794',.05)),metall=mat(plain('#e3e8ef',.03));
 const g=new THREE.Group(),rumpf=new THREE.Group();g.add(rumpf);
 rumpf.add(at(rohr(.17,.29,.58,7,fell,{unten:1}),0,.02,-.05,.12));rumpf.add(at(kiste(.2,.34,.06,hell,{oben:.75}),0,.3,.2,.12));
 for(const q of[-1,1]){rumpf.add(at(kiste(.12,.4,.13,glatt,{unten:1,oben:.9}),q*.1,.02,.2));rumpf.add(at(kiste(.14,.08,.2,hell,{unten:1}),q*.1,0,.25));rumpf.add(at(kiste(.17,.2,.34,fell,{unten:1,oben:.7}),q*.24,.01,-.02))}
 const k=new THREE.Group();k.position.set(0,.62,.06);g.add(k);
 k.add(at(kiste(.5,.36,.4,glatt,{oben:.88}),0,.16,.02));k.add(at(kiste(.24,.14,.1,hell,{oben:.8}),0,.05,.24));k.add(at(kiste(.07,.05,.04,rosa),0,.11,.3));k.add(at(kiste(.03,.05,.02,s),0,.06,.3));
 const au=[-1,1].map(q=>{const a=G(at(kiste(.15,.17,.03,gruen,{oben:.9}),0,0,0),at(kiste(.05,.13,.03,s),0,0,.015),at(kiste(.03,.03,.02,hell),.03,.045,.03));a.position.set(q*.135,.2,.22);k.add(a);return a});
 for(const q of[-1,1])for(const d of[-.12,.14]){const b=kiste(.22,.014,.014,hell);k.add(at(b,q*.27,.07+d*.12,.24,0,q*.3,q*d))}
 const e=new THREE.Group();e.position.set(0,.3,0);e.rotation.set(-.1,0,-.13);k.add(e);
 e.add(rohr(.25,.33,.46,9,blau,{unten:1}));e.add(at(rohr(.35,.35,.055,9,dunkel,{unten:1}),0,-.01,0));e.add(at(rohr(.262,.268,.035,9,dunkel,{unten:1}),0,.43,0));e.add(at(rohr(.3,.305,.03,9,dunkel,{unten:1}),0,.22,0));
 const bg=new THREE.Mesh(flach(new THREE.TorusGeometry(.35,.02,3,10,Math.PI)),metall);bg.rotation.set(0,0,Math.PI);bg.scale.y=1.3;const h=G(bg);h.position.y=.04;h.rotation.x=-.52;e.add(h);for(const q of[-1,1])e.add(at(kiste(.05,.09,.09,metall),q*.35,.04,0));
 const sw=[];let v=g,py=.08,pz=-.3;for(let i=0;i<4;i++){const p=new THREE.Group();p.position.set(0,py,pz);p.add(rohr(.05-i*.004,.055-i*.004,.21,5,i===3?hell:fell,{unten:1}));v.add(p);sw.push(p);v=p;py=.19;pz=0}
 g.userData={k,e,au,sw,rumpf};return obj('Katze',g)}
function katzeAnim(g,t,art='sitzt'){const u=g.userData,f=t%3.1,zu=f<.12?.12:1;u.au.forEach(a=>a.scale.y=zu);
 const wild=art==='schwebt';u.sw.forEach((p,i)=>{p.rotation.x=i?.12+i*.1:-1.05;p.rotation.z=Math.sin(t*(wild?9:2.6)-i*.7)*(.16+i*.09)});
 u.k.rotation.set(Math.sin(t*1.9)*.03,Math.sin(t*.9)*.22,Math.sin(t*1.3)*.05);u.e.rotation.z=-.13+Math.sin(t*1.9+.6)*(wild?.14:.035);u.rumpf.scale.y=1+Math.sin(t*2.6)*.012;u.k.position.y=.62+Math.sin(t*2.6)*.008}
// ---------- Stadt
function haus(b,h,t,wand,dach,laden,o={}){const g=new THREE.Group();const wm=mat(T.wand(wand,o.licht,laden),{rep:[o.wx||1,Math.max(1,o.st||1)]}),sm=mat(T.wand(wand,o.licht,laden),{rep:[1,Math.max(1,o.st||1)]});
 const k=kiste(b,h,t,wm,{unten:1});g.add(k);const eg=new THREE.Mesh(flach(new THREE.PlaneGeometry(b*.98,Math.min(2.7,h*.6))),mat(T.tuer(wand,laden)));eg.position.set(0,Math.min(2.7,h*.6)/2,t/2+.03);g.add(eg);
 const dm=mat(T.ziegel(dach),{rep:[2,1]});const s=new THREE.Shape();const v=[-b/2-.35,b/2+.35];const dh=o.dh||1.9;
 const p=new Float32Array([v[0],0,t/2+.35,v[1],0,t/2+.35,v[1],dh,0,v[0],0,t/2+.35,v[1],dh,0,v[0],dh,0, v[1],0,-t/2-.35,v[0],0,-t/2-.35,v[0],dh,0,v[1],0,-t/2-.35,v[0],dh,0,v[1],dh,0, v[0],0,-t/2-.35,v[0],0,t/2+.35,v[0],dh,0, v[1],0,t/2+.35,v[1],0,-t/2-.35,v[1],dh,0]);
 const uv=new Float32Array([0,0,1,0,1,1,0,0,1,1,0,1,0,0,1,0,1,1,0,0,1,1,0,1,0,0,1,0,.5,1,0,0,1,0,.5,1]);const dg=new THREE.BufferGeometry();dg.setAttribute('position',new THREE.BufferAttribute(p,3));dg.setAttribute('uv',new THREE.BufferAttribute(uv,2));dg.computeVertexNormals();
 const dd=new THREE.Mesh(dg,dm);dd.position.y=h;g.add(dd);g.add(at(kiste(.5,1.1,.5,mat(T.ziegel('#9a4a3a'))),b*.27,h+dh*.75,-.4));return obj('Haus',g)}
function turm(wand,dach){const g=new THREE.Group();const m=mat(T.ziegel(wand),{rep:[2,5]});g.add(kiste(4,13,4,m,{unten:1}));g.add(at(kiste(4.5,.5,4.5,mat(plain('#fff0d0'))),0,13,0));g.add(at(kiste(3.6,3.6,3.6,m,{unten:1}),0,13.2,0));
 const u=[];for(let i=0;i<4;i++){const p=new THREE.Mesh(flach(new THREE.PlaneGeometry(3.2,3.2)),mat(T.uhr(6),{voll:.55}));p.position.set(Math.sin(i*Math.PI/2)*1.84,15,Math.cos(i*Math.PI/2)*1.84);p.rotation.y=i*Math.PI/2;g.add(p);u.push(p)}
 g.add(at(rohr(0,3.1,5,4,mat(T.ziegel(dach),{rep:[4,2]}),{dreh:Math.PI/4}),0,19.3,0));g.add(at(kiste(.12,1.4,.12,mat(plain('#ffd34d'))),0,22.3,0));g.userData.uhr=h=>u.forEach(p=>p.material.uniforms.map.value=T.uhr(h));const uf=g.userData.uhr;obj('Uhrturm',g);g.userData.uhr=uf;return g}
const laterne=()=>{const e=mat(plain('#33414f'));return obj('Laterne',G(at(rohr(.07,.11,3.1,5,e,{unten:1}),0,0,0),at(kiste(.5,.55,.5,mat(plain('#ffe9a0',.03),{voll:1}),{oben:1.25}),0,3.35,0),at(rohr(.05,.5,.35,4,e),0,3.8,0)))};
const baum=(c='#5f9a3f')=>{const l=mat(T.gras(c));return obj('Baum',G(at(rohr(.16,.24,1.5,5,mat(T.holz('#7a4c31')),{unten:1}),0,0,0),at(rohr(.55,1.25,1.3,6,l),0,2.0,0),at(rohr(.0,.95,1.5,6,l),0,3.2,0)))};
const bank=()=>{const h=mat(T.holz('#b5713d')),e=mat(plain('#33414f'));return obj('Bank',G(at(kiste(1.8,.1,.5,h),0,.5,0),at(kiste(1.8,.5,.1,h),0,.9,-.25,-.15),at(kiste(.1,.5,.5,e),-.75,.25,0),at(kiste(.1,.5,.5,e),.75,.25,0)))};
const auto=(c='#d9483b')=>{const m=mat(plain(c)),gl=mat(plain('#bfe6ee',.05)),s=mat(plain('#2b2430')),w=mat(plain('#fff0d0'));const g=G(at(kiste(1.5,.55,2.9,m,{oben:.94}),0,.6,0),at(kiste(1.36,.55,1.5,gl,{oben:.72}),0,1.12,-.15),at(kiste(1.1,.1,1.15,m),0,1.42,-.15),at(kiste(.3,.2,.06,w),-.48,.68,1.44),at(kiste(.3,.2,.06,w),.48,.68,1.44));for(const x of[-.75,.75])for(const z of[-.9,.9]){const r=rohr(.33,.33,.24,7,s);r.rotation.z=Math.PI/2;r.position.set(x,.33,z);g.add(r)}return obj('Auto',g)};
const rad=()=>{const e=mat(plain('#2f8f9e')),s=mat(plain('#2b2430'));const g=new THREE.Group();for(const x of[-.55,.55]){for(let i=0;i<8;i++){const a=i/8*TAU;const k=kiste(.07,.29,.07,s);k.position.set(x+Math.cos(a)*.36,.4+Math.sin(a)*.36,0);k.rotation.z=a;g.add(k)}}const st=(x1,y1,x2,y2)=>{const l=Math.hypot(x2-x1,y2-y1),k=kiste(.07,l,.07,e);k.position.set((x1+x2)/2,(y1+y2)/2,0);k.rotation.z=Math.atan2(x1-x2,y2-y1);g.add(k)};st(-.55,.4,-.2,.95);st(-.2,.85,.4,.9);st(-.05,.4,.4,.9);st(-.55,.4,-.05,.4);st(-.05,.4,-.2,.95);st(.55,.4,.38,1.15);g.add(at(kiste(.32,.08,.16,s),-.2,1.0,0));g.add(at(kiste(.08,.08,.6,s),.38,1.15,0));return obj('Fahrrad',g)};
const hut=(c)=>obj('Hut',G(at(rohr(.5,.5,.05,8,mat(plain(c))),0,0,0),at(rohr(.24,.3,.36,8,mat(plain(c))),0,.2,0),at(rohr(.305,.31,.08,8,mat(plain('#2b2430'))),0,.07,0)));
const stuhl=(c='#c98544')=>{const h=mat(T.holz(c));return obj('Stuhl',G(at(kiste(.6,.08,.6,h),0,.5,0),at(kiste(.6,.7,.08,h),0,.88,-.27),...[[-.25,-.25],[.25,-.25],[-.25,.25],[.25,.25]].map(([x,z])=>at(kiste(.08,.5,.08,h),x,.25,z))))};
const lampe=()=>obj('Stehlampe',G(at(rohr(.28,.3,.08,6,mat(plain('#33414f'))),0,.04,0),at(rohr(.04,.04,1.4,4,mat(plain('#33414f'))),0,.75,0),at(rohr(.22,.42,.45,8,mat(plain('#ffb84d'),{voll:.8})),0,1.6,0)));
const sessel=(c='#7a4f9a')=>{const m=mat(T.stoff(c));return obj('Sessel',G(at(kiste(1.2,.45,1,m),0,.35,0),at(kiste(1.2,.95,.3,m),0,.95,-.4),at(kiste(.25,.4,1,m),-.6,.75,0),at(kiste(.25,.4,1,m),.6,.75,0)))};
const broetchen=()=>obj('Broetchen',G((()=>{const k=kugel(.2,6,4,mat(T.brot()));k.scale.set(1.25,.75,.95);return k})()));
const wolke=(s)=>{const r=rnd(s),m=mat(T.wolke(),{voll:.45});const g=new THREE.Group();for(let i=0;i<5;i++)g.add(at(kiste(2.4+r()*2.4,1+r()*1.2,1.8+r()*1.6,m,{oben:.7}),(i-2)*1.7,r()*.9,(r()-.5)*1.4));return obj('Wolke',g)};
const vogel=()=>{const m=mat(plain('#fff0e0')),d=mat(plain('#3b4a6b')),o=mat(plain('#f2a33c'));const l=[-1,1].map(s=>{const p=new THREE.Group();p.position.x=s*.12;p.add(at(kiste(.75,.05,.34,d),s*.37,0,0));return p});const g=G(at(kiste(.28,.26,.62,m,{oben:.7}),0,0,0),at(kiste(.24,.24,.24,m),0,.14,.36),at(kiste(.09,.08,.2,o),0,.12,.56),at(kiste(.2,.05,.3,d),0,.03,-.42),l);g.userData.l=l;obj('Vogel',g);g.userData.l=l;return g};
const schirm=(c,d)=>{const g=new THREE.Group();const k=rohr(0,1.0,.42,8,mat(T.streif(c,d),{beid:1,rep:[4,1]}),{offen:1});k.position.y=1.35;g.add(k);g.add(at(rohr(.03,.03,1.5,4,mat(plain('#4a2f2a'))),0,.65,0));return obj('Schirm',g)};
const FIG={
 held:()=>figur({name:'Held',haut:'#e7a878',jacke:'#f2b52f',hose:'#2c6e7f',haar:'#5a2f22',frisur:'kurz',hut:'bommel',hutf:'#6a4fb0',eisen:1}),
 baecker:()=>figur({name:'Baecker',haut:'#f0b893',jacke:'#fff3e2',hose:'#6b5a78',bart:'#6b3a24',hut:'koch',dick:1.25}),
 oma:()=>figur({name:'Oma',haut:'#f3c6a5',jacke:'#c86a9a',hose:'#8a4a7a',haar:'#d9d4de',frisur:'dutt',brille:'#7a3550',rock:1,braue:'#b9b2c0'}),
 frau:()=>figur({name:'Frau',haut:'#8d5a3c',jacke:'#3aa08c',hose:'#e2744a',haar:'#2d1a24',frisur:'lang',rock:1,braue:'#2d1a24',wange:'#b5653f'}),
 mann:()=>figur({name:'Mann',haut:'#c98a5e',jacke:'#4a6fb0',hose:'#4d3a4a',haar:'#2b1b1a',frisur:'kurz',bart:'#2b1b1a'}),
 dame:()=>figur({name:'Dame',haut:'#f3c09a',jacke:'#5f9a5a',hose:'#a8433b',haar:'#c9642f',frisur:'lang',rock:1}),
 opa:()=>figur({name:'Opa',haut:'#edb58e',jacke:'#8c5b3a',hose:'#55606e',hut:'krempe',hutf:'#55606e',brille:'#33302f',bart:'#e6e0da',braue:'#e6e0da'}),
};
function stadt(P){const g=new THREE.Group();const r=rnd(P.seed);
 const boden=new THREE.Mesh(flach(new THREE.PlaneGeometry(320,320,24,24)),mat(T.gras(P.gras),{rep:[98,98]}));boden.rotation.x=-Math.PI/2;boden.position.y=-.06;boden.userData.eigen=1;g.add(boden);g.userData.boden=boden;
 const bod=(b,t,x,z,y=0)=>{const m=new THREE.Mesh(flach(new THREE.PlaneGeometry(b,t,Math.ceil(b/2.5),Math.ceil(t/2.5))),mat(T.pflaster(P.pflaster),{rep:[b/2.4,t/2.4]}));m.rotation.x=-Math.PI/2;m.position.set(x,y,z);m.userData.eigen=1;g.add(m)};
 bod(10,75,0,-10);bod(70,9,0,2,.012);
 let i=0;for(const s of[-1,1])for(const z of[14,-5.5,-12.5,-19.5,-26.5]){const st=1+(i*7+P.seed)%2,h=3.4+st*1.6+r()*.8;const q=haus(5.6,h,5.4,P.wand[i%P.wand.length],P.dach[i%P.dach.length],P.laden[i%P.laden.length],{st,dh:1.7+r()*1.1});q.position.set(s*(8.2+r()*.4),0,z);q.rotation.y=-s*Math.PI/2;g.add(q);i++}
 for(const x of[-28,-20,20,28]){const q=haus(6,4.6+r()*2,5,P.wand[i%P.wand.length],P.dach[i%P.dach.length],P.laden[i++%P.laden.length],{st:1,dh:2.2});q.position.set(x,0,-6.5);g.add(q)}
 const tu=turm(P.turm,P.dach[1]);tu.position.set(0,0,-38);g.add(tu);g.userData.turm=tu;
 for(const [x,z] of[[-4.4,-2.6],[4.4,-9],[-4.4,-16],[4.4,-23],[4.4,7]])g.add(at(laterne(),x,0,z));
 for(const [x,z] of[[4.9,-2.8],[-4.9,-9],[-13,6],[13,7],[-16,-13],[16,-14],[-5,8]])g.add(at(baum(P.baum),x,0,z,0,r()*3,0));
 return g}
const UNTEN={seed:4,gras:'#7fa348',baum:'#6d9a3c',pflaster:'#c9a27e',turm:'#b8674a',wand:['#f4d9a4','#e9a07c','#f0c4b0','#c9d3a8','#f3e3c4'],dach:['#b5482f','#8d3b3f','#c2632f'],laden:['#3f7d86','#a8433b','#5b7a45']};
const OBEN={seed:9,gras:'#4f9a8c',baum:'#d98ab5',pflaster:'#a9a3cf',turm:'#6a63a8',wand:['#cfe3ee','#d9c4ee','#a8d9cf','#f0d9e8','#b9c6ee'],dach:['#2f8f9e','#5a4fa0','#2c6e7f'],laden:['#d9783b','#c84f86','#e0b03a']};
// ---------- Himmel (Farbbaender), Nachbearbeitung mit Punktmuster
function himmel(o,m,u){const g=new THREE.SphereGeometry(150,12,14);const mt=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,uniforms:{a:{value:new THREE.Color(o)},b:{value:new THREE.Color(m)},c:{value:new THREE.Color(u)},dreh:{value:1}},vertexShader:'varying vec3 p;void main(){p=(modelMatrix*vec4(position,0.)).xyz/150.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 p;uniform vec3 a,b,c;uniform float dreh;void main(){float h=normalize(p).y*dreh;gl_FragColor=vec4(h>.28?mix(b,a,clamp((h-.28)/.6,0.,1.)):mix(c,b,clamp((h+.02)/.3,0.,1.)),1.);}'});const s=new THREE.Mesh(g,mt);s.renderOrder=-10;return s}
class Bild{constructor(cv){this.r=new THREE.WebGLRenderer({canvas:cv,antialias:false,preserveDrawingBuffer:true});this.r.setPixelRatio(1);this.r.setSize(W,H,false);this.r.outputColorSpace=THREE.LinearSRGBColorSpace;if('outputEncoding'in this.r)this.r.outputEncoding=THREE.LinearEncoding;
  this.rt=new THREE.WebGLRenderTarget(W,H,{minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter});
  this.q=new THREE.Scene();this.k=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
  this.p=new THREE.ShaderMaterial({uniforms:{t:{value:this.rt.texture},blitz:{value:0},st:{value:17}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 v;uniform sampler2D t;uniform float blitz,st;
  float b2(vec2 a){a=floor(a);return fract(a.x/2.+a.y*a.y*.75);} float b4(vec2 a){return b2(.5*a)*.25+b2(a);}
  void main(){vec3 c=texture2D(t,v).rgb;c=mix(c,vec3(1.,.95,.8),blitz);c=pow(c,vec3(.94));float d=b4(gl_FragCoord.xy)-.46;c=floor(c*st+.5+d*.95)/st;gl_FragColor=vec4(clamp(c,0.,1.),1.);}`});
  this.q.add(new THREE.Mesh(new THREE.PlaneGeometry(2,2),this.p))}
 zeichne(s,c){this.r.setRenderTarget(this.rt);this.r.render(s,c);this.r.setRenderTarget(null);this.r.render(this.q,this.k)}}

// ---------- Helfer, Untertitel (kleine Gruppen, Wort für Wort, *Schlüsselwörter* gelb)
const FPS=30;const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,k)=>a+(b-a)*k,sm=k=>{k=cl(k);return k*k*(3-2*k)},raus=k=>1-Math.pow(1-cl(k),3),rein=k=>Math.pow(cl(k),2),feder=k=>k>=1?1:1-Math.exp(-6*k)*Math.cos(9*k);
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
// Untertitel: im Hochformat groß in der Mitte, im Querformat kleiner unten
const UT=QUER?{y:H-101,gr:25,breit:W*.88,len:38,n:7}:{y:262,gr:46,breit:236,len:15,n:2};
function gruppen(zeilen){const R=[];for(const l of zeilen){let g=[];const zu=()=>{if(g.length)R.push({w:g,a:g[0][1],e:g[g.length-1][2]+.06});g=[]};for(const q of l.worte){const len=g.map(x=>x[0]).concat(q[0]).join(' ').length;if(g.length&&(len>UT.len||g.length>UT.n))zu();g.push(q);if(/[.,:!?]$/.test(q[0]))zu()}zu()}R.forEach((g,i)=>{if(i+1<R.length)g.e=Math.min(R[i+1].a,g.e+.12)});return R}
let TC={},TN=0;
function schrift(alle,n,gelb=[]){const key=alle.join(' ')+n+gelb;if(TC[key])return TC[key];if(++TN>400){TC={};TN=0}const c=document.createElement('canvas');c.width=W;c.height=130;const g=c.getContext('2d',{willReadFrequently:true});g.textBaseline='alphabetic';g.textAlign='left';
 let gr=UT.gr;const f=()=>g.font=`${gr}px Pop`;f();let zeilen;for(;;){zeilen=[[]];let br=0;for(const w of alle){const b=g.measureText(w+' ').width;if(br+g.measureText(w).width>UT.breit&&zeilen[zeilen.length-1].length){zeilen.push([]);br=0}zeilen[zeilen.length-1].push(w);br+=b}if(zeilen.length<=2&&zeilen.every(z=>g.measureText(z.join(' ')).width<=UT.breit+4))break;gr-=2;f()}
 const lh=gr*.98,y0=65+gr*.35-(zeilen.length-1)*lh/2;const mal=(st,nur)=>{let i=0;zeilen.forEach((z,q)=>{let x=(W-g.measureText(z.join(' ')).width)/2;for(const w of z){if(i++<n&&(!nur||gelb[i-1])){if(st){g.lineJoin='round';g.lineWidth=st;g.strokeText(w,x,y0+q*lh)}else g.fillText(w,x,y0+q*lh)}x+=g.measureText(w+' ').width}})};
 g.fillStyle=g.strokeStyle='#000';mal(9);const a=g.getImageData(0,0,W,130);g.clearRect(0,0,W,130);mal(0);const b=g.getImageData(0,0,W,130);g.clearRect(0,0,W,130);mal(0,1);const c2=g.getImageData(0,0,W,130);for(let i=3;i<a.data.length;i+=4){const w=b.data[i]>120,r=a.data[i]>110;const y=c2.data[i]>120;a.data[i-3]=w?255:12;a.data[i-2]=w?(y?214:255):12;a.data[i-1]=w?(y?46:255):12;a.data[i]=w||r?255:0}g.putImageData(a,0,0);return TC[key]=c}
function untertitel(og,GR,t){for(const g of GR)if(t>=g.a-.02&&t<g.e-.02){const k=g.w.filter(q=>t>=q[1]-.02).length;if(k)og.drawImage(schrift(g.w.map(q=>q[0]),k,g.w.map(q=>q[3]?1:0)),0,UT.y)}}
