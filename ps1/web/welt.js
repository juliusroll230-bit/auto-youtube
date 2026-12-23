// Farben, Dinge, Leute und Orte im PS1-Look. Teile kommen im selben Format wie in pc/formen.py:
// {form, pos [x, y, z], groesse [b, t, h], farbe, dreh [Grad]}: x rechts, y nach hinten, z oben, Boden z = 0, Figur ca. 1,8 hoch, Blick nach vorn (-y).
const PAL={weiss:'#fff6ea',creme:'#f6dfb4',schwarz:'#2b2430',grau:'#7d8796',hellgrau:'#b9c0cc',rot:'#d9483b',orange:'#ee8434',gelb:'#f2b52f',gruen:'#5f9a3f',hellgruen:'#9cc44a',tuerkis:'#2f9f98',blau:'#3c63b8',hellblau:'#7cc0e8',lila:'#7a4f9a',rosa:'#ee8fb0',braun:'#7a4a32',holz:'#b5713d',sand:'#dcb67c',haut:'#f0b893',gold:'#e8b23a',wasser:'#3f8fc0'};
const F=(c,sonst='#b9c0cc')=>PAL[c]||(/^#[0-9a-f]{6}$/i.test(c||'')?c:sonst);
const stoffF=c=>{const h=F(c);return c==='holz'||c==='braun'?T.holz(h):c==='gruen'||c==='hellgruen'?T.gras(h):plain(h,.1)};
const RAD=Math.PI/180;
function schriftfeld(text,farbe){return tex('txt'+text+farbe,(g)=>{g.canvas.width=128;g.canvas.height=64;g.clearRect(0,0,128,64);let gr=54;do{g.font=`${gr}px Pop`;gr-=2}while(g.measureText(text).width>122&&gr>12);g.textAlign='center';g.textBaseline='middle';g.fillStyle=F(farbe);g.fillText(text,64,36);const d=g.getImageData(0,0,128,64);for(let i=3;i<d.data.length;i+=4)d.data[i]=d.data[i]>110?255:0;g.putImageData(d,0,0)})}
function teil(t){const q=t.groesse??1,[b,d,h]=Array.isArray(q)?q:[q,q,q];let k;
 if(t.form==='text'){k=new THREE.Mesh(flach(new THREE.PlaneGeometry(h*3.4,h*1.7)),mat(schriftfeld(String(t.text||''),t.farbe||'schwarz'),{beid:1}));k.geometry.rotateX(Math.PI/2)}
 else{const m=mat(stoffF(t.farbe||'grau'),{voll:t.leuchtet?.85:0});
  if(t.form==='kugel'){k=kugel(.5,7,5,m);k.geometry.rotateX(Math.PI/2);k.geometry.scale(b,d,h)}
  else if(t.form==='zylinder'||t.form==='kegel'){k=rohr(t.form==='kegel'?0:.5,.5,1,7,m);k.geometry.rotateX(Math.PI/2);k.geometry.scale(b,d,h)}
  else if(t.form==='ring'){k=new THREE.Mesh(flach(new THREE.TorusGeometry(Math.max(.01,b/2-h/2),h/2,4,9)),m);k.geometry.scale(1,d/b,1)}
  else k=kiste(b,d,h,m);k.geometry.computeVertexNormals()}
 const w=t.dreh||[0,0,0];k.rotation.order='ZYX';k.rotation.set(w[0]*RAD,w[1]*RAD,w[2]*RAD);k.position.set(...(t.pos||[0,0,0]));return k}
const ausTeilen=l=>{const g=new THREE.Group();g.rotation.x=-Math.PI/2;l.forEach(t=>g.add(teil(t)));return G(g)};
const K=(form,pos,groesse,farbe,dreh,mehr)=>({form,pos,groesse,farbe,dreh,...mehr});
// Neue Dinge nur für diesen Kanal (Format wie formen.DINGE)
const MEHR={
 stein:[K('kugel',[0,0,.3],[.8,.7,.62],'grau',[0,10,20]),K('kugel',[.3,-.1,.16],[.4,.36,.34],'hellgrau')],
 gewicht:[K('zylinder',[0,0,.26],[.62,.62,.5],'schwarz'),K('zylinder',[0,0,.55],[.34,.34,.1],'grau'),K('ring',[0,0,.68],[.34,.34,.08],'grau',[90,0,0]),K('text',[0,-.33,.27],[0,0,.24],'weiss',null,{text:'1 KG'})],
 rucksack:[K('kiste',[0,0,.36],[.56,.32,.68],'tuerkis'),K('kiste',[0,-.19,.24],[.4,.1,.3],'orange'),K('kiste',[0,-.02,.72],[.5,.3,.1],'orange')],
 mond:[K('kugel',[0,0,.6],[1.2,1.2,1.2],'creme',null,{leuchtet:true}),K('kugel',[-.25,-.48,.75],[.28,.14,.28],'sand'),K('kugel',[.22,-.52,.45],[.2,.1,.2],'sand')],
 sonne:[K('kugel',[0,0,.7],[1.0,1.0,1.0],'gelb',null,{leuchtet:true}),...[0,1,2,3,4,5,6,7].map(i=>K('kegel',[Math.cos(i*Math.PI/4)*.72,0,.7+Math.sin(i*Math.PI/4)*.72],[.26,.2,.36],'orange',[0,90-i*45,0],{leuchtet:true}))],
 treppe:[0,1,2,3,4].map(i=>K('kiste',[0,i*.32,.12+i*.22],[1.2,.34,.24+i*.44],'holz')),
 fenster:[K('kiste',[0,0,.9],[1.3,.1,1.6],'braun'),K('kiste',[0,-.03,.9],[1.1,.1,1.4],'hellblau',null,{leuchtet:true}),K('kiste',[0,-.08,.9],[.07,.06,1.4],'braun'),K('kiste',[0,-.08,.9],[1.1,.06,.07],'braun')],
 spiegel:[K('zylinder',[0,0,.95],[1.0,1.7,.1],'gold',[90,0,0]),K('zylinder',[0,-.05,.95],[.82,1.5,.08],'hellblau',[90,0,0],{leuchtet:true}),K('kiste',[-.14,-.1,1.15],[.07,.02,.7],'weiss',[0,30,0]),K('kiste',[0,.02,.06],[.7,.4,.12],'gold')],
 blase:[K('kugel',[0,0,.5],[.95,.95,.95],'hellblau',null,{leuchtet:true}),K('kiste',[-.2,-.42,.72],[.16,.06,.16],'weiss',[0,20,0],{leuchtet:true})],
 herz:[K('kugel',[-.15,0,.42],[.36,.26,.36],'rot'),K('kugel',[.15,0,.42],[.36,.26,.36],'rot'),K('kegel',[0,0,.2],[.6,.26,.44],'rot',[180,0,0])],
 schluessel:[K('ring',[0,0,.62],[.36,.36,.09],'gold',[90,0,0]),K('kiste',[0,0,.26],[.09,.09,.5],'gold'),K('kiste',[.1,0,.1],[.16,.08,.08],'gold'),K('kiste',[.09,0,.24],[.13,.08,.07],'gold')],
 wolle:[K('kugel',[0,0,.24],[.5,.5,.48],'rot'),K('ring',[0,0,.24],[.53,.53,.06],'rosa',[25,0,0]),K('ring',[0,0,.24],[.53,.53,.06],'rosa',[80,20,0])],
 boot:[K('kiste',[0,0,.26],[2.2,.9,.44],'rot'),K('kegel',[1.35,0,.26],[.44,.86,.6],'rot',[0,90,0]),K('zylinder',[0,0,1.2],[.08,.08,1.7],'holz'),K('kiste',[.42,0,1.35],[.8,.04,1.1],'weiss')],
 rakete:[K('zylinder',[0,0,1.0],[.7,.7,1.5],'weiss'),K('kegel',[0,0,2.05],[.7,.7,.7],'rot'),K('zylinder',[0,-.33,1.25],[.34,.34,.08],'hellblau',[90,0,0],{leuchtet:true}),...[0,120,240].map(a=>K('kiste',[Math.sin(a*RAD)*.42,Math.cos(a*RAD)*.42,.38],[.1,.5,.6],'rot',[0,0,-a])),K('kegel',[0,0,.08],[.46,.46,.4],'orange',[180,0,0],{leuchtet:true})],
 kerze:[K('zylinder',[0,0,.24],[.2,.2,.48],'creme'),K('kugel',[0,0,.6],[.12,.12,.22],'gelb',null,{leuchtet:true}),K('zylinder',[0,0,.03],[.42,.42,.06],'gold')],
 feder:[K('kiste',[0,0,.5],[.05,.04,1.0],'creme',[0,14,0]),K('kugel',[.06,0,.62],[.3,.06,.8],'weiss',[0,14,0])],
 waage:[K('kiste',[0,0,.05],[.7,.4,.1],'gold'),K('zylinder',[0,0,.6],[.08,.08,1.1],'gold'),K('kiste',[0,0,1.12],[1.5,.07,.07],'gold',[0,8,0]),K('zylinder',[-.7,0,.82],[.5,.5,.06],'gold'),K('zylinder',[.7,0,.62],[.5,.5,.06],'gold')],
 klavier:[K('kiste',[0,.12,.72],[1.7,.6,1.4],'schwarz'),K('kiste',[0,-.3,.72],[1.7,.36,.1],'weiss'),...[-6,-5,-3,-2,-1,1,2,4,5,6].map(i=>K('kiste',[i*.125,-.24,.79],[.06,.22,.06],'schwarz')),K('kiste',[-.78,-.34,.33],[.1,.1,.66],'schwarz'),K('kiste',[.78,-.34,.33],[.1,.1,.66],'schwarz')],
 brunnen:[K('zylinder',[0,0,.3],[2.6,2.6,.6],'hellgrau'),K('zylinder',[0,0,.58],[2.2,2.2,.1],'wasser'),K('zylinder',[0,0,.95],[.34,.34,1.1],'hellgrau'),K('zylinder',[0,0,1.5],[1.1,1.1,.16],'hellgrau'),K('kugel',[0,0,1.72],[.4,.4,.44],'hellblau',null,{leuchtet:true})],
 kuehlschrank:[K('kiste',[0,0,.95],[.95,.8,1.9],'weiss'),K('kiste',[0,-.41,1.28],[.9,.04,.05],'grau'),K('kiste',[-.34,-.44,1.55],[.06,.08,.4],'grau'),K('kiste',[-.34,-.44,.95],[.06,.08,.4],'grau')],
 herd:[K('kiste',[0,0,.45],[1,.8,.9],'weiss'),K('kiste',[0,-.41,.4],[.76,.04,.5],'schwarz'),K('zylinder',[-.22,-.05,.92],[.34,.34,.05],'schwarz'),K('zylinder',[.24,.05,.92],[.34,.34,.05],'schwarz')],
 tafel:[K('kiste',[0,0,1.3],[2.6,.08,1.5],'holz'),K('kiste',[0,-.03,1.3],[2.4,.08,1.3],'#2f6b52'),K('kiste',[0,-.12,.55],[1.6,.14,.05],'holz')],
 muelltonne:[K('zylinder',[0,0,.5],[.66,.66,1.0],'gruen'),K('zylinder',[0,0,1.04],[.74,.74,.1],'schwarz')],
 paket:[K('kiste',[0,0,.28],[.7,.55,.55],'sand'),K('kiste',[0,0,.28],[.12,.57,.57],'creme')],
 besen:[K('zylinder',[0,0,.95],[.05,.05,1.5],'holz'),K('kegel',[0,0,.18],[.42,.22,.4],'gelb')],
 briefkasten:[K('kiste',[0,0,.55],[.12,.12,1.1],'schwarz'),K('kiste',[0,0,1.25],[.6,.5,.5],'gelb'),K('kiste',[0,-.26,1.38],[.4,.03,.06],'schwarz')],
};
function tuer(c='#a8433b'){const h=mat(T.holz(c)),r=mat(plain('#fff0d0')),g=new THREE.Group();g.add(at(kiste(.16,2.35,.24,r),-.62,1.17,0),at(kiste(.16,2.35,.24,r),.62,1.17,0),at(kiste(1.4,.18,.26,r),0,2.36,0),at(kiste(1.1,2.2,.03,mat(plain('#ffe7a0',.03),{voll:1})),0,1.12,-.1));
 const b=new THREE.Group();b.position.set(-.54,0,.05);b.add(at(kiste(1.06,2.2,.09,h),.53,1.12,0),at(kiste(.12,.12,.14,mat(plain('#ffd34d'))),.92,1.05,.08),at(kiste(.7,.7,.04,mat(plain(shade2(c,.75)))),.53,1.62,.05),at(kiste(.7,.7,.04,mat(plain(shade2(c,.75)))),.53,.62,.05));g.add(b);g.userData.blatt=b;return g}
const shade2=(hex,f)=>{const n=parseInt(hex.slice(1),16),k=v=>Math.max(0,Math.min(255,Math.round(v*f))).toString(16).padStart(2,'0');return '#'+k(n>>16)+k(n>>8&255)+k(n&255)};
const bett=(c='#d9483b')=>{const h=mat(T.holz('#8a4a32'));return G(at(kiste(1.7,.35,2.9,h),0,.32,0),at(kiste(1.55,.25,2.75,mat(plain('#fff3e2'))),0,.6,0),at(kiste(1.8,1.3,.14,h),0,.75,-1.45),at(kiste(1.8,.8,.14,h),0,.5,1.45),at(kiste(1.1,.2,.5,mat(plain('#ffffff',.03)),{oben:.85}),0,.8,-1.0),at(kiste(1.68,.42,1.75,mat(T.streif(c,'#f2b52f'),{rep:[2,2]}),{oben:.9}),0,.84,.45))};
const marktstand=(c='#d9483b')=>{const h=mat(T.holz('#b5713d')),g=G(at(kiste(3.2,.12,1.1,h),0,1.0,0),at(kiste(3.2,.9,.1,mat(T.streif(c,'#fff0d0'))),0,.5,.5),at(kiste(.12,2.7,.12,h),-1.55,1.35,-.5),at(kiste(.12,2.7,.12,h),1.55,1.35,-.5));const d=kiste(3.7,.08,1.7,mat(T.streif('#fff0d0',c)));d.position.set(0,2.75,0);d.rotation.x=.22;g.add(d);return g};
// Eigene Bauten: Name -> (Farbe) => Gruppe. Maß so, dass eine Figur 1,8 hoch ist.
const EIGEN={auto:c=>auto(c||'#d9483b'),bank:()=>bank(),baum:c=>baum(c||'#6d9a3c'),laterne:()=>laterne(),stuhl:c=>stuhl(c||'#c98544'),hund:c=>dackel(c||'#a5602f'),eimerkatze:()=>katze(),hut:c=>hut(c||'#7a4f9a'),wolke:()=>{const w=wolke(5);w.scale.setScalar(.3);return G(w)},regenschirm:c=>schirm(c||'#d9483b','#fff0d0'),
 haus:c=>{const h=haus(5.6,4.6,5.2,c||'#f4d9a4','#b5482f','#3f7d86',{st:1,dh:2});h.scale.setScalar(.46);return G(h)},fahrrad:()=>rad(),sessel:c=>sessel(c||'#7a4f9a'),lampe:()=>lampe(),broetchen:()=>{const b=broetchen();b.position.y=.14;return G(b)},vogel:()=>vogel(),tuer:c=>tuer(c||'#a8433b'),bett:c=>bett(c||'#d9483b'),marktstand:c=>marktstand(c||'#d9483b')};
function ding(d,TEILE){const c=d.farbe?F(d.farbe):null;let g;
 if(d.teile)g=ausTeilen(d.teile);
 else if(EIGEN[d.was]){const o=EIGEN[d.was](c);g=G(o);g.userData.kern=o;g.scale.setScalar(.92);g=G(g);g.userData.kern=o}
 else{let l=MEHR[d.was]||TEILE[d.was]||MEHR.paket;if(c){const haupt=l[0].farbe;l=l.map(t=>t.farbe===haupt?{...t,farbe:d.farbe}:t)}if(d.text&&d.was==='tafel')l=[...l,K('text',[0,-.085,1.3],[0,0,.62],'weiss',null,{text:d.text})];else if(d.text)l=l.map(t=>t.form==='text'?{...t,text:d.text}:t);g=ausTeilen(l)}
 if(d.was==='fernseher'&&d.bild){const p=new THREE.Mesh(flach(new THREE.PlaneGeometry(.84,.66)),mat(TVBILD(d.bild),{voll:.9}));p.position.set(-.14,.74,.385);g.add(p)}
 if(d.gesicht){g.updateMatrixWorld(true);const b=new THREE.Box3().setFromObject(g),v=b.getSize(new THREE.Vector3()),m=b.getCenter(new THREE.Vector3());const s=Math.min(v.x*.78,v.y*.62,1.5);const p=new THREE.Mesh(flach(new THREE.PlaneGeometry(s,s)),mat(dinggesicht('auf',0)));p.position.set(m.x,b.min.y+v.y*.56,b.max.z+.025);g.add(p);g.userData.gesicht=p}
 return g}
function person(n,s){const hell=F(s.haarfarbe||'braun'),gr={kind:.68,klein:.8,gross:1.02}[s.groesse]||.9;
 const o={name:n,haut:F(s.haut||'haut'),jacke:F(s.jacke||'blau'),hose:F(s.hose||'grau'),schuh:F(s.schuhe||'braun'),haar:s.haare==='keine'?null:hell,frisur:s.haare==='keine'?null:(s.haare||'kurz'),hut:{muetze:'bommel',koch:'koch',zylinder:'zylinder',polizei:'polizei',krone:'krone',stroh:'krempe'}[s.hut],hutf:s.hutfarbe?F(s.hutfarbe):{muetze:'#6a4fb0',stroh:'#e8c36a'}[s.hut],brille:s.brille?'#33302f':null,bart:s.bart?hell:null,braue:hell,rock:s.rock?1:0,dick:s.dick?1.25:1,muster:s.muster?T.streif(F(s.jacke||'blau'),F(s.muster)):null};
 const f=figur(o),g=G(f);f.scale.setScalar(gr);if(s.groesse==='kind')f.userData.j.kopf.scale.setScalar(1.2);g.userData.f=f;g.userData.gr=gr;return g}
const LEUTE=[{jacke:'#c86a9a',hose:'#8a4a7a',haarfarbe:'#d9d4de',haare:'dutt',brille:1,rock:1,haut:'#f3c6a5'},{jacke:'#4a6fb0',hose:'#4d3a4a',haarfarbe:'#2b1b1a',haut:'#c98a5e',bart:1},{jacke:'#3aa08c',hose:'#e2744a',haarfarbe:'#2d1a24',haare:'lang',rock:1,haut:'#8d5a3c'},{jacke:'#fff3e2',hose:'#6b5a78',hut:'koch',haarfarbe:'#6b3a24',bart:1,dick:1},{jacke:'#5f9a5a',hose:'#a8433b',haare:'lang',haarfarbe:'#c9642f',rock:1,haut:'#f3c09a'},{jacke:'#8c5b3a',hose:'#55606e',hut:'stroh',haarfarbe:'#e6e0da',bart:1},{jacke:'#d9783b',hose:'#2c6e7f',haare:'locken',haarfarbe:'#2d1a24',haut:'#8d5a3c',groesse:'kind'},{jacke:'#7a4f9a',hose:'#33414f',haare:'zopf',haarfarbe:'#e0b03a',haut:'#f3c6a5'},{jacke:'#c8d0dc',hose:'#2b2430',hut:'zylinder',haarfarbe:'#2b1b1a',haut:'#edb58e'}];
// ---------- Orte. Ursprung (0,0,0) = wo die Figuren stehen, die Kamera kommt von +z.
const PALETTEN={warm:UNTEN,mint:{seed:12,gras:'#6fa85a',baum:'#4f8f5a',pflaster:'#d8c3a0',turm:'#c98a5e',wand:['#bfe0cf','#f4e6b8','#a8d0c8','#f0c4a0','#dfe8c0'],dach:['#c2632f','#a8433b','#7a4f3a'],laden:['#a8433b','#2f7f7a','#d9783b']},
 beere:{seed:21,gras:'#7f9a58',baum:'#b86a9a',pflaster:'#c4a8b8',turm:'#a8506a',wand:['#f0c0c8','#e8d0e8','#f4d8b8','#d0b8e0','#f0a8a0'],dach:['#6a4fa0','#8d3b5f','#4a5a9a'],laden:['#5a4fa0','#2f8f8a','#c84f6a']},himmel:OBEN,
 sand:{seed:33,gras:'#c8b05a',baum:'#8a9a3c',pflaster:'#dcc090',turm:'#c89a5a',wand:['#f4e0b0','#e8b880','#f8ecc8','#d8a070','#f0d0a0'],dach:['#2f7f8a','#b5482f','#3a6a8a'],laden:['#2f7f8a','#a8433b','#6a8a3c']}};
const boden=(b,t,m,n=6)=>{const p=new THREE.Mesh(flach(new THREE.PlaneGeometry(b,t,n,n)),m);p.rotation.x=-Math.PI/2;return p};
const fensterF={tag:'#a8dcf0',morgen:'#ffd9a0',abend:'#ffb36b',nacht:'#2c3270',regen:'#8a9ab0'};
const ORT={
 strasse:P=>{const g=stadt(P);g.position.z=-2.2;return{g:G(g),stadt:g}},
 platz:P=>{const g=stadt(P);g.position.set(0,0,26);const b=ausTeilen(MEHR.brunnen);const q=boden(16,16,mat(T.pflaster(P.pflaster),{rep:[7,7]}));q.position.set(0,.02,-1);return{g:G(g,q,at(b,-2.9,0,-4.2),at(marktstand(),4.2,0,-3.6,0,-.5),at(marktstand('#2f8f9e'),-5.2,0,-1.2,0,1)),stadt:g}},
 park:(P,leer)=>{const r=rnd(P.seed),g=new THREE.Group();g.add(at(boden(300,300,mat(T.gras(P.gras),{rep:[92,92]}),24),0,0,0,-Math.PI/2));const w=boden(3,60,mat(T.pflaster('#dcc49a'),{rep:[1.4,26]}),10);w.position.set(-1.2,.02,-20);w.rotation.z=.12;g.add(w);
  const te=new THREE.Mesh(flach(new THREE.CircleGeometry(3,10)),mat(plain('#5fb0d8',.12)));te.rotation.x=-Math.PI/2;te.scale.set(1.5,1,1);te.position.set(5.6,.03,-7.5);g.add(te);
  for(const [x,z,s] of[[-3.6,-3.2,1],[3.9,-3.6,1.1],[-5.5,-8,1.3],[1.4,-12,1.2],[8,-12,1.4],[-9,-14,1.5],[-3,-18,1.4],[12,-6,1.3],[-11,-5,1.2],[5,-20,1.6]]){const b=at(baum(r()>.6?P.laden[2]:P.baum),x,0,z,0,r()*3,0);b.scale.setScalar(s);g.add(b)}
  g.add(at(bank(),2.4,0,-2.6,0,-.35),at(laterne(),-2.6,0,-5));if(!leer){for(let i=0;i<6;i++){const h=haus(6,5+r()*2,5,P.wand[i%5],P.dach[i%3],P.laden[i%3],{st:1,dh:2.3});g.add(at(h,-24+i*9.5,0,-36))}const tu=turm(P.turm,P.dach[1]);g.add(at(tu,6,0,-52))}else for(const [x,z,q] of[[-26,-50,9],[14,-62,13],[44,-55,10],[-60,-66,15]])g.add(at(rohr(0,q*2.2,q,7,mat(T.gras(P.gras),{rep:[4,2]})),x,q/2-.3,z));
  for(let i=0;i<14;i++){const c=['#e2574c','#f2b52f','#ffffff','#ee8fb0'][i%4];g.add(at(kiste(.16,.16,.16,mat(plain(c))),-4+r()*8,.14,-1.2-r()*5))}return{g}},
 wiese:P=>ORT.park(P,1),
 strand:P=>{const g=new THREE.Group();g.add(at(boden(200,24,mat(plain('#e8cf94',.1),{rep:[60,8]}),12),0,0,4,-Math.PI/2));const w=boden(300,150,mat(plain('#3f9fc8',.14),{rep:[50,26]}),20);w.position.set(0,.03,-79);g.add(w);const s=boden(200,1.2,mat(plain('#fff6ea',.03)),1);s.position.set(0,.05,-4.2);g.add(s);g.userData.schaum=s;
  const sc=schirm('#d9483b','#fff0d0');sc.scale.setScalar(1.7);g.add(at(sc,2.6,0,-2.2,0,0,.14));const b=ausTeilen(MEHR.boot);g.add(at(b,-6,-.1,-14,0,.6));b.scale.setScalar(1.3);const st=boden(1.1,2.2,mat(T.streif('#3c63b8','#fff0d0')),1);st.position.set(3.2,.04,-1.1);st.rotation.z=.3;g.add(st);
  for(const x of[-14,16])g.add(at(rohr(0,7,5,6,mat(T.gras('#7f9a58'))),x*2,2.4,-60));return{g}},
 dach:P=>{const c=stadt(P);c.position.set(0,-9.5,3);const m=mat(T.ziegel(P.dach[0]),{rep:[4,3]}),r=mat(plain('#fff0d0'));const g=G(c,at(kiste(8,.5,5.4,m,{haeng:1}),0,0,-.6),at(kiste(8.2,.5,.18,r),0,.25,-3.3),at(kiste(.18,.5,5.4,r),-4.1,.25,-.6),at(kiste(.18,.5,5.4,r),4.1,.25,-.6),at(kiste(.9,1.7,.9,mat(T.ziegel('#9a4a3a'))),-2.9,.85,-2.4),at(kiste(1.1,.16,1.1,r),-2.9,1.75,-2.4));return{g,stadt:c}},
 wolken:P=>{const g=new THREE.Group();const w=mat(T.wolke(),{voll:.45});for(const [x,y,z,b,t] of[[0,-.5,-.4,7,5],[-3,-.8,-2,4,3.4],[3.2,-.7,-1.6,3.8,3.6],[0,-1.2,1.6,5,2.6]])g.add(at(kiste(b,1,t,w,{oben:.86}),x,y,z));for(let i=0;i<9;i++){const k=wolke(i+2);k.scale.setScalar(1.2);g.add(at(k,-26+i*6.5+(i%2)*3,-7+(i*5)%13,-18-(i*7)%26,0,i))}return{g}},
};
const wandM=(c,d)=>mat(T.streif(c,d||shade2(c,.92)),{beid:1,rep:[3,1]});
function raum(o,li){const g=new THREE.Group(),fl=(b,h,m)=>new THREE.Mesh(flach(new THREE.PlaneGeometry(b,h,4,4)),m),w=o.fliesen?mat(T.pflaster(o.wand),{beid:1,rep:[3,2]}):wandM(o.wand);
 g.add(at(fl(8,4.6,w),0,2.3,-3),at(fl(8,4.6,w),-4,2.3,1,0,Math.PI/2),at(fl(8,4.6,w),4,2.3,1,0,-Math.PI/2),at(fl(8,8,mat(o.boden,{rep:[2,2]})),0,0,1,-Math.PI/2),at(fl(8,8,mat(plain('#f0dcc0'))),0,4.6,1,Math.PI/2));
 if(o.fenster){const [x,y]=o.fenster;g.add(at(kiste(1.6,1.6,.08,mat(plain('#4a2f2a'))),x,y,-2.96),at(kiste(1.35,1.35,.1,mat(plain(fensterF[li]||'#ffb36b'),{voll:1})),x,y,-2.93),at(kiste(.08,1.35,.12,mat(plain('#4a2f2a'))),x,y,-2.92),at(kiste(1.35,.08,.12,mat(plain('#4a2f2a'))),x,y,-2.92))}
 (o.bau||(()=>{}))(g);return{g,drin:1}}
const brett=(g,x,y,b,n,s)=>{const r=rnd(s),h=mat(T.holz('#8a4a32'));g.add(at(kiste(b,.08,.42,h),x,y,-2.75));let q=x-b/2+.12;while(q<x+b/2-.2){const w=.1+r()*.22,hh=.24+r()*.3;g.add(at(kiste(w,hh,.28,mat(plain(['#d9483b','#f2b52f','#2f9f98','#3c63b8','#ee8fb0','#5f9a3f'][r()*6|0]))),q+w/2,y+.04+hh/2,-2.72));q+=w+.03+r()*.08}};
const INNEN={
 zimmer:li=>raum({wand:'#8fb7a8',boden:T.holz('#a9653c'),fenster:[-1.5,2.5],bau:g=>{g.add(at(bett('#3c63b8'),2.5,0,-1.4),at(lampe(),-3.2,0,-2.2));brett(g,1.9,2.5,1.9,0,3);const t=boden(3.4,2.2,mat(T.streif('#c84f56','#f0dcc0'),{rep:[2,1]}),2);t.position.set(0,.02,.3);g.add(t,at(kiste(.9,1.1,.08,mat(plain('#d9a03b'))),0,2.7,-2.95),at(kiste(.7,.9,.1,mat(T.wand('#7fb7d9'))),0,2.7,-2.93))}},li),
 kueche:li=>raum({wand:'#f0d8a8',fliesen:1,boden:T.pflaster('#c9826a'),fenster:[.4,2.6],bau:g=>{const h=mat(T.holz('#c98544'));g.add(at(kiste(3.6,.92,.8,h),-.2,.46,-2.55),at(kiste(3.7,.08,.86,mat(plain('#fff0d0'))),-.2,.96,-2.55),at(ausTeilen(MEHR.kuehlschrank),2.75,0,-2.5),at(ausTeilen(MEHR.herd),-2.9,0,-2.5),at(rohr(.24,.24,.3,7,mat(plain('#7d8796'))),-3.1,1.1,-2.5));brett(g,-2.6,2.5,1.9,0,8)}},li),
 schule:li=>raum({wand:'#e8c890',boden:T.holz('#b5713d'),fenster:[-3,2.5],bau:g=>{g.add(at(ausTeilen(MEHR.tafel),.5,.55,-2.9));for(const x of[-2.7,2.7])for(const z of[-1.5,.3]){const h=mat(T.holz('#c98544'));g.add(at(kiste(1.1,.08,.7,h),x,.8,z),at(kiste(.9,.76,.08,mat(plain('#33414f'))),x,.4,z));const s=stuhl('#d9783b');g.add(at(s,x,0,z+.75,0,Math.PI))}g.add(at(new THREE.Mesh(flach(new THREE.PlaneGeometry(.8,.8)),mat(T.uhr(8),{voll:.4})),2.7,3.5,-2.93))}},li),
 laden:li=>raum({wand:'#e9a07c',boden:T.pflaster('#e0c8a0'),bau:g=>{for(const y of[.5,1.25,2.0,2.75,3.5])brett(g,0,y,6.6,0,y*10|0);const h=mat(T.holz('#b5713d'));g.add(at(kiste(1.0,1.05,2.6,h),-3.1,.52,-.9),at(kiste(.5,.36,.4,mat(plain('#33414f'))),-3.1,1.22,-.6),at(kiste(.34,.2,.06,mat(plain('#bfe6ee'),{voll:.8})),-3.1,1.5,-.42));}},li),
 amt:li=>raum({wand:'#b9c8b0',boden:T.pflaster('#a8a8b0'),bau:g=>{const h=mat(T.holz('#8a6a4a'));g.add(at(kiste(4.4,1.05,.8,h),0,.52,-2.3),at(kiste(4.6,.08,.95,mat(plain('#d8c8a8'))),0,1.08,-2.3));for(const x of[-3.4,3.4])for(const y of[.45,1.35,2.25])g.add(at(kiste(1,.86,.9,mat(plain('#8a94a0'))),x,y,-2.5),at(kiste(.3,.08,.06,mat(plain('#e0e6ee'))),x,y+.1,-2.03));g.add(at(new THREE.Mesh(flach(new THREE.PlaneGeometry(1.1,1.1)),mat(T.uhr(9),{voll:.4})),0,3.6,-2.95),at(kiste(1.5,.7,.1,mat(plain('#2b2430'))),0,2.6,-2.95));const n=new THREE.Mesh(flach(new THREE.PlaneGeometry(1.2,.6)),mat(schriftfeld('247','rot'),{voll:1}));g.add(at(n,0,2.6,-2.88));for(const x of[-1.5,-1.35,1.3])g.add(at(kiste(.4,.3+Math.abs(x)*.12,.34,mat(plain('#fff6ea'))),x,1.3,-2.3,0,x))}},li),
};
const LICHT={tag:{h:['#2f7fd0','#7fc8ee','#fff2cc'],l:'#fff0cf',s:'#7f8fc8',n:'#c4e4ec'},morgen:{h:['#7a8fd8','#ffc0a8','#fff0b8'],l:'#ffe6b8',s:'#9a80b8',n:'#ffd8b8'},abend:{h:['#5b4a8f','#ff8f6b','#ffd08a'],l:'#ffd9a8',s:'#8b6aa0',n:'#ff9f74'},nacht:{h:['#141640','#34367e','#7a5aa6'],l:'#8f9cf0',s:'#40408a',n:'#3b3b7c'},regen:{h:['#5a6a80','#8a9aae','#b8c2cc'],l:'#c8d4e0',s:'#6a7494',n:'#94a2b2'}};
