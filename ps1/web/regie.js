// Regie: macht aus einem Skript (Szenen mit Figuren und Dingen) fertige Einstellungen. Was es gibt, steht in ps1/skript.md.
let D,GR,TEILE;const sc=new THREE.Scene(),cam=new THREE.PerspectiveCamera(60,W/H,.05,400);sc.add(cam);
const cv3=document.createElement('canvas'),bild=new Bild(cv3),out=document.getElementById('c');out.width=W;out.height=H;const og=out.getContext('2d');og.imageSmoothingEnabled=false;
const X={links:-.76,mitte:0,rechts:.76,ganzlinks:-1.6,ganzrechts:1.6},BLICK={vorne:0,links:-65,rechts:65,hinten:180};
POSEN.stutz={...POSEN.staun,kopf:[-.24,0],rumpf:[-.12,0]};
// gespiegelte Posen (Endung _l) für die andere Seite
for(const [n,p] of Object.entries({...POSEN})){const m={};for(const [g,w] of Object.entries(p)){const z=g[0]!=='k'||g==='kL'||g==='kR'?g.replace(/[LR]$/,q=>q==='L'?'R':'L'):g;m[z]=[w[0],-(w[1]||0)]}POSEN[n+'_l']=m}
const GESICHT={froh:['auf',0],neutral:['auf',1],traurig:['traurig',3],schock:['gross',2],wuetend:['sauer',3],schlau:['schlau',0]};
const zufall=(a,b)=>{const r=rnd((a*131+b*17+7)|0);r();return r()};
// ---------- Bewegungen für Dinge und Figuren: o hat die Grundstellung in o.userData.w
function bewege(o,art,t,d,i,zeit){const w=o.userData.w,ry=w.ry,P=o.position,R=o.rotation;P.set(w.x,w.y,w.z);R.set(0,ry,w.rz||0);o.scale.setScalar(w.s);const s=i*1.7;
 if(art==='schwebt'){P.y+=.3+Math.sin(t*2.6+s)*.14;R.z+=Math.sin(t*2+s)*.12;R.x=Math.sin(t*1.7+s)*.08}
 else if(art==='faehrt'){const v=(t-d*.45)*2.6;P.x+=Math.sin(ry)*v;P.z+=Math.cos(ry)*v;P.y+=Math.abs(Math.sin(t*17))*.03}
 else if(art==='fliegt'){const v=(t-d*.45)*2.2;P.x+=Math.sin(ry)*v;P.z+=Math.cos(ry)*v;P.y+=Math.sin(t*5+s)*.15;R.z+=Math.sin(t*4+s)*.15}
 else if(art==='huepft'){const q=Math.abs(Math.sin(t*6.5+s));P.y+=q*.42;o.scale.y*=.9+q*.14}
 else if(art==='steigt'){const q=Math.max(0,t-.12*(i%5));P.y+=.25*q+1.15*q*q;R.x=q*.8;R.z+=q*(i%2?-.9:.7);R.y+=q*.6}
 else if(art==='faellt'){const q=Math.max(0,t-.16*(i%6)),h=6.5-9*q*q;if(h>0){P.y+=h;R.x=q*3+s;R.z+=q*2}else{const b=q-.85;P.y+=Math.max(0,Math.abs(Math.sin(b*9))*.35*Math.exp(-b*5));R.z+=(i%3-1)*.12;R.y+=s}}
 else if(art==='dreht'){R.y+=t*2.8}
 else if(art==='wackelt'){R.z+=Math.sin(t*15+s)*.09;P.y+=Math.abs(Math.sin(t*15+s))*.03}
 else if(art==='zittert'){P.x+=Math.sin(t*61+s)*.025;P.z+=Math.cos(t*53+s)*.02}
 else if(art==='waechst'){o.scale.multiplyScalar(mix(.35,1.35,feder(cl(t/Math.max(.8,d*.6)))))}
 else if(art==='schrumpft'){o.scale.multiplyScalar(mix(1.2,.3,sm(t/Math.max(.8,d*.7))))}
 else if(art==='kreist'){const a=t*1.7+s*1.1,r=Math.max(1.1,Math.hypot(w.x,w.z));P.x=Math.cos(a)*r;P.z=Math.sin(a)*r*.7;P.y+=Math.sin(t*3+s)*.12;R.y=-a}
 else if(art==='kommt'){const k=raus(t/.8);P.x=w.x+(1-k)*(w.x<0?-5:5);P.y+=Math.abs(Math.sin(k*9))*.2*(1-k)}
 else if(art==='geht_weg'){const k=rein((t-d*.25)/(d*.8));P.x=w.x+k*(w.x<0?-6:6)}
 else if(art==='kippt'){const k=rein((t-d*.3)/.45);R.z+=(w.x<0?1:-1)*Math.min(1,k)*1.45}
 else if(art==='platzt'){const k=(t-d*.55)/.25;if(k>0)o.scale.multiplyScalar(Math.max(.001,1+.5*k-1.6*k*k))}
 if(w.spaeter!==undefined){const k=t-w.spaeter;o.visible=k>=0;if(k<.6)o.scale.multiplyScalar(Math.max(.01,feder(k/.45)))}
}
// ---------- Handlungen der Figuren
const TUT={
 steht:(f,t)=>pose(f,'steh',null,0,{rumpf:[Math.sin(t*2.6)*.02,0],kopf:[0,Math.sin(t*1.9)*.05,Math.sin(t*1.3)*.14]}),
 geht:(f,t)=>{const s=Math.sin(t*9);pose(f,'steh',null,0,{aL:[-s*.55,0],aR:[s*.55,0],eL:[-.25,0],eR:[-.25,0],rumpf:[.05,s*.03]});gang(f,t,9,.85)},
 rennt:(f,t)=>{const s=Math.sin(t*15);pose(f,'steh',null,0,{aL:[-s*1.1,0],aR:[s*1.1,0],eL:[-1.2,0],eR:[-1.2,0],rumpf:[.3,0],kopf:[-.2,0]});gang(f,t,15,1.25)},
 schleicht:(f,t)=>{pose(f,'schieb',null,0,{aL:[.7,-.2],aR:[.5,.2],eL:[-1,0],eR:[-1,0],kopf:[0,0,Math.sin(t*2.2)*.5]});gang(f,t,5,.8)},
 winkt:(f,t)=>pose(f,'steh','wink',feder(t/.3),{aR:[0,Math.sin(t*13)*.35]}),
 zeigt:(f,t,q)=>pose(f,'steh',q.zeig>0?'zeigseit':q.zeig<0?'zeigseit_l':'zeig',feder(t/.3),{kopf:[0,Math.sin(t*8)*.05,q.zeig*.5]}),
 jubelt:(f,t)=>{pose(f,'freu',null,0,{aL:[Math.sin(t*14)*.25,0],aR:[-Math.sin(t*14)*.25,0]});f.userData.hub=Math.abs(Math.sin(t*7))*.3},
 tanzt:(f,t)=>{const s=Math.sin(t*7.3);pose(f,'steh',null,0,{h:[0,s*.13],rumpf:[0,-s*.22],aL:[-1.5-s,-.7],aR:[-1.5+s,.7],eL:[-.9,0],eR:[-.9,0],bL:[Math.max(0,s)*-.8,-.1],bR:[Math.max(0,-s)*-.8,.1],kL:[Math.max(0,s)*1.1,0],kR:[Math.max(0,-s)*1.1,0],kopf:[0,s*.2]});f.userData.hub=Math.abs(s)*.1},
 denkt:(f,t)=>pose(f,'steh','denk',feder(t/.35),{kopf:[Math.sin(t*2)*.04,0]}),
 traegt:(f,t)=>pose(f,'halt',null,0,{rumpf:[Math.sin(t*3)*.03-.08,0]}),
 ruft:(f,t)=>pose(f,'steh','ruf',feder(t/.25),{kopf:[Math.sin(t*18)*.05,0]}),
 erschrickt:(f,t)=>{pose(f,'steh','stutz',feder(t/.22),{aL:[Math.sin(t*30)*.06,0],aR:[Math.cos(t*30)*.06,0]});f.userData.hub=t<.35?Math.sin(t/.35*Math.PI)*.35:0},
 traurig:(f,t)=>pose(f,'steh','traurig',sm(t/.5),{kopf:[Math.sin(t*2)*.04,Math.sin(t*1.7)*.05]}),
 sitzt:(f,t)=>{pose(f,'sitz',null,0,{kopf:[0,0,Math.sin(t*1.5)*.2]});f.userData.hub=-.22},
 schlaeft:(f,t)=>{pose(f,'schlaf',null,0,{rumpf:[Math.sin(t*2.2)*.03,0]});f.userData.liegt=1},
 faellt:(f,t)=>{const k=rein(t/.55);pose(f,'steh','zappel',sm(t/.2),t<.55?{aL:[Math.sin(t*25)*.5,0],aR:[Math.cos(t*25)*.5,0]}:null);f.userData.kipp=Math.min(1,k)*1.45},
 klatscht:(f,t)=>{const s=Math.abs(Math.sin(t*12))*.4;pose(f,'klatsch',null,0,{aL:[0,-s],aR:[0,s]})},
 schaut:(f,t)=>pose(f,'steh','ausschau',feder(t/.3),{kopf:[0,0,Math.sin(t*2.4)*.7],rumpf:[0,0]}),
 staunt:(f,t)=>pose(f,'steh','stutz',feder(t/.35),{kopf:[Math.sin(t*3)*.04,0]}),
 schuettelt:(f,t)=>pose(f,'steh','nein',feder(t/.25),{kopf:[0,0,Math.sin(t*11)*.55]}),
 nickt:(f,t)=>pose(f,'steh',null,0,{kopf:[Math.max(0,Math.sin(t*9))*.35,0]}),
 verbeugt:(f,t)=>pose(f,'steh',null,0,{rumpf:[Math.sin(cl(t/1.2)*Math.PI)*1.0,0],aL:[.3,-.2],aR:[-.9,-.6]}),
 schiebt:(f,t)=>{pose(f,'schieb');gang(f,t,5,.8)},
 zieht:(f,t)=>{pose(f,'schieb',null,0,{rumpf:[-.85,0],aL:[.45,0],aR:[.45,0],kopf:[.25,0]});gang(f,t,5,.75)},
 hebt:(f,t)=>pose(f,'steh','heb',feder(t/.35),{aL:[Math.sin(t*16)*.03,0],aR:[Math.sin(t*16)*.03,0]}),
 schleppt:(f,t)=>{pose(f,'steh',null,0,{rumpf:[.62,0],kopf:[-.45,0],aL:[.1,-.1],aR:[.1,.1],eL:[-.9,0],eR:[-.9,0]});gang(f,t,5.5,.75)},
 niest:(f,t)=>{const k=cl((t-.55)/.12);pose(f,'luft','nies',k,{kopf:[t<.55?Math.sin(t*25)*.04:0,0]});f.userData.nies=t-.6;f.userData.auge=t<.55?'gross':'zu'},
 springt:(f,t)=>{pose(f,'freu',null,0,{kL:[.5,0],kR:[.5,0]});f.userData.hub=Math.abs(Math.sin(t*5))*.65},
 schwebt:(f,t)=>{pose(f,'flug',null,0,{aL:[Math.sin(t*5)*.25,0],aR:[Math.cos(t*5)*.25,0],bL:[Math.sin(t*4)*.2,0],bR:[-Math.sin(t*4)*.2,0]});f.userData.hub=.75+Math.sin(t*2.4)*.14},
 zappelt:(f,t)=>pose(f,'zappel',null,0,{aL:[Math.sin(t*20)*.6,0],aR:[Math.cos(t*19)*.6,0],bL:[Math.sin(t*17)*.5,0],bR:[-Math.sin(t*17)*.5,0]}),
 kniet:(f,t)=>{pose(f,'land',null,0,{kopf:[.1,0]});f.userData.hub=-.36},
 bindet:(f,t)=>{const k=Math.sin(t*9)*.16;pose(f,'binde',null,0,{aL:[k,Math.abs(k)],aR:[-k,-Math.abs(k)],kopf:[Math.sin(t*1.6)*.05,0]});f.userData.hub=-.42},
 dreht:(f,t)=>{pose(f,'flug',null,0,{});f.userData.dreh=t*7},
 psst:(f,t)=>pose(f,'steh','psst',feder(t/.3),{kopf:[.05,Math.sin(t*3)*.05,0]}),
 haelt:(f,t)=>pose(f,'steh','angel',feder(t/.3),{kopf:[.15,0]}),
 redet:(f,t)=>pose(f,'steh',null,0,{aR:[-.7+Math.sin(t*7)*.3,.25],eR:[-1.1+Math.sin(t*9)*.3,0],aL:[Math.sin(t*5)*.15-.2,-.2],eL:[-.7,0],kopf:[Math.sin(t*8)*.05,0,Math.sin(t*3)*.12]}),
};
const MUNTER={jubelt:'froh',tanzt:'froh',klatscht:'froh',springt:'froh'},TEMPO={geht:1.15,rennt:2.9,schleicht:.55,schiebt:.6,zieht:.6,schleppt:.55};
function spiele(p,t,zeit,s){const f=p.f,q=p.q,u=f.userData;u.hub=0;u.kipp=0;u.liegt=0;u.dreh=0;u.auge=null;u.j.h.position.y=.78;u.j.h.rotation.set(0,0,0);const tut=q.tut||'steht';(TUT[tut]||TUT.steht)(f,t+p.i*.37*(tut==='steht'||TEMPO[tut]?1:0),p);
 u.j.h.position.y+=u.hub;f.rotation.set(0,u.dreh,0);f.position.set(0,0,0);
 if(u.liegt){f.rotation.set(-Math.PI/2,0,0);f.position.set(0,p.bett?.98:.28,p.bett?.95:.9)}
 else if(u.kipp){f.rotation.x=u.kipp*(p.i%2?1:-1);f.position.y=.22*Math.min(1,u.kipp)}
 let [au,mu]=GESICHT[q.gefuehl||'froh']||GESICHT.froh;if(MUNTER[tut]&&(q.gefuehl||'froh')==='froh'){au='froh';mu=2}if(tut==='schlaeft')au='zu',mu=Math.sin(t*3)>0?1:0;if(u.auge){au=u.auge;mu=u.auge==='zu'?2:1}
 if(au!=='froh'&&au!=='gross'&&(zeit+p.i*1.13)%2.9<.1)au='zu';
 const redet=s.sagt?s.sagt===p.n:(p.n==='ich'&&tut!=='schlaeft');if(redet)mu=laut>.55?2:laut>.2?1:(mu===3?3:0);
 mimik(f,au,mu);const {nase,ohren}=f.userData,wn=q.nase;if(nase&&Array.isArray(wn))naseLang(nase,wn[0]+(wn[1]-wn[0])*sm(cl((t-.35)/Math.min(1.8,p.d*.6))));if(ohren&&q.waechst)ohren.scale.setScalar(Math.max(.02,feder((t-.5)/1.4)));const g=p.g,v=TEMPO[tut];if(v&&!q.bewegt){const a=g.userData.w.ry,l=(t-p.d*.5)*v;g.position.x=g.userData.w.x+Math.sin(a)*l;g.position.z=g.userData.w.z+Math.cos(a)*Math.min(l,1.6)}}
let laut=0;
// ---------- Szene aufbauen
const orte={};let akt=null;
const palette=()=>PALETTEN[D.farben]||PALETTEN[['warm','mint','beere','sand'][D.seed%4]];
function ort(n,li){const k=n+(INNEN[n]?li:'');if(!orte[k]){const o=(ORT[n]||INNEN[n]||ORT.strasse)(INNEN[n]?li:palette());o.g.visible=false;sc.add(o.g);orte[k]=o}return orte[k]}
const OHNE_LEUTE=['meer','wolken','dach','stadion','laufbahn','friedhof'];
const drin=n=>!!INNEN[n];
const himmelG=himmel('#2f7fd0','#7fc8ee','#fff2cc');sc.add(himmelG);const sonneG=kugel(9,8,6,mat(plain('#fff0b0',.02),{voll:1,nebel:0}));sc.add(sonneG);const sterne=G([...Array(46)].map((_,i)=>{const r=rnd(i*13+3),a=(r()-.5)*2.6,h=.12+r()*.9;return at(kiste(.7,.7,.7,mat(plain('#fff6c8',.02),{voll:1,nebel:0})),Math.sin(a)*110*Math.cos(h),Math.sin(h)*110,-Math.cos(a)*110*Math.cos(h))}));sc.add(sterne);
const wolken=[...Array(6)].map((_,i)=>{const w=wolke(i+3);w.scale.setScalar(1.5);sc.add(w);return w});
const flocken=[...Array(90)].map((_,i)=>{const m=kiste(1,1,1,mat(plain(['#ffd34d','#e2574c','#7cc0e8','#fff6ea','#9cc44a','#ee8fb0'][i%6]),{voll:.7}));m.visible=false;m.material.uniforms.bunt.value=1;m.userData.f=m.material.uniforms.map.value;sc.add(m);return m}),WEISS=plain('#ffffff',.02);let fi=0;
const seile=[...Array(24)].map(()=>{const m=kiste(1,1,1,mat(plain('#d9483b'),{voll:.35}));m.visible=false;m.material.uniforms.bunt.value=1;sc.add(m);return m});let si=0;
function seil(a,b,d=.045){const m=seile[si++%24];m.visible=true;m.position.copy(a).add(b).multiplyScalar(.5);m.scale.set(d,a.distanceTo(b),d);m.quaternion.setFromUnitVectors(V(0,1,0),b.clone().sub(a).normalize())}
function faden(a,b){const n=5;let v=a;for(let i=1;i<=n;i++){const k=i/n,p=a.clone().lerp(b,k);p.y-=Math.sin(k*Math.PI)*.22;seil(v,p);v=p}}
const stueck=()=>flocken[fi++%90];
function puff(o,t,n=12,v=2.4,gr=.15,seed=1){if(t<0||t>.8)return;const r=rnd(seed*7+5);for(let i=0;i<n;i++){const a=r()*TAU,q=.5+r()*.7,k=t*v*q,m=stueck();m.visible=true;m.position.set(o.x+Math.cos(a)*k,o.y+(.3+r())*k*.6,o.z+Math.sin(a)*k);m.scale.setScalar(gr*(1-t/.8)*(.6+r()));m.rotation.set(i,t*5,i*2)}}
const bunt=(g,b)=>g.traverse(m=>{if(m.material&&m.material.uniforms.bunt)m.material.uniforms.bunt.value=b});
function stelle(g,x,y,z,ry,s=1,mehr={}){g.userData.w={x,y,z,ry,s,...mehr};g.position.set(x,y,z);g.rotation.y=ry;g.scale.setScalar(s);return g}
function anbauen(p,tr){const l=Array.isArray(tr)?tr:[tr];for(const t of l){const q=typeof t==='string'?{was:t}:t,g=ding(q,TEILE),s=(q.mass||1),j=p.f.userData.j,wo=q.wo||'ruecken';if(p.q.bunt||q.bunt)bunt(g,1);
  g.updateMatrixWorld(true);const b=new THREE.Box3().setFromObject(g),h=b.max.y-b.min.y,br=Math.max(b.max.x-b.min.x,.01);
  if(wo==='ruecken'){const k=s*Math.min(1.1/br,1.2/h,.75/(b.max.z-b.min.z));g.scale.multiplyScalar(k);g.position.set(0,-.15,-.36-(b.max.z-b.min.z)*k*.5);j.rumpf.add(g)}
  else if(wo==='kopf'){const k=s*Math.min(1.0/br,.95/h);g.scale.multiplyScalar(k);g.position.set(0,.74,0);j.kopf.add(g)}
  else if(wo==='arm'){const k=s*Math.min(.85/br,.8/h);g.scale.multiplyScalar(k);g.position.set(0,.12,.4+(b.max.z-b.min.z)*k*.4);j.rumpf.add(g)}
  else{const k=s*Math.min(.6/br,.75/h,.5/(b.max.z-b.min.z));g.scale.multiplyScalar(k);g.position.set(0,-.16-h*k*.25,.1);(wo==='hand_l'?p.f.userData.hL:p.f.userData.hR).add(g)}p.an.push({g,q})}}
function mache(n,q,i,d,B){const s=D.figuren[q.als||n]||q.aussehen||LEUTE[i%LEUTE.length],g=person(q.als||n,q.nase||q.ohren?{...s,nase:q.nase||s.nase,ohren:q.ohren||s.ohren}:s),p={n,q,i,d,g,s,f:g.userData.f,an:[],zeig:0,bett:0,hoehe:1.86*g.userData.gr};
 const w=q.wo??'mitte',x=Array.isArray(w)?w[0]:X[w]??0,z=Array.isArray(w)?-(w[1]||0):0;let b=q.blick;b=b===undefined?null:typeof b==='number'?b:BLICK[b]??0;p.ohne=b===null;
 if(b===null)b=TEMPO[q.tut]?(x>.3?-62:62):0;stelle(g,x,q.hoch||(Array.isArray(w)&&w[2])||0,z,b*RAD,q.mass||1,{spaeter:q.spaeter});if(q.bunt||s.bunt)bunt(g,1);const tr=q.traegt||s.traegt;if(tr)anbauen(p,tr);B.g.add(g);B.leute.push(p);return p}
function mengePlatz(form,i,n,innen,r){const ri=innen?.55:1;
 if(form==='reihe')return[(i-(n-1)/2)*Math.min(1.05,6/n)*ri,0,-1.5-(i%2)*.25];if(form==='kreis'){const a=Math.PI+(n>1?i/(n-1)-.5:0)*4.3;return[Math.sin(a)*2.3*ri,0,Math.cos(a)*1.8*ri-.5]}
 if(form==='haufen'){const e=Math.floor(Math.sqrt(i)),a=i*2.4;return[Math.sin(a)*(1.5-e*.28)*ri,Math.max(0,e-1)*.42,-1.9+Math.cos(a)*(1.1-e*.2)]}
 if(form==='himmel')return[(r()-.5)*11*ri,2.3+r()*4.6*ri,-2-r()*9*ri];
 const s=i%2?1:-1;return[s*(1.35+r()*2.1)*ri,0,(-1.6-i*(innen?.35:1.15)-r()*.6)]}
function baue(i){const s=D.szenen[i],B={i,s,g:new THREE.Group(),leute:[],dinge:[],menge:[],fig:[],haupt:[],d:s.e-s.a};sc.add(B.g);if(s.karte){baueKarte(s,B);return B}const innen=drin(s.ort),r=rnd(D.seed*31+i*7+1);
 (s.figuren||[]).forEach((q,k)=>mache(q.wer,q,k,B.d,B));B.haupt=B.leute.slice();
 // ohne Angabe schauen sich zwei leicht an, Zeigen geht zum nächsten Ding
 (s.dinge||[]).forEach((q,k)=>{const g=ding(q,TEILE);if(q.bunt)bunt(g,1);const w=q.wo;if(typeof w==='string'&&/^(hand|arm|kopf|ruecken)/.test(w)){const [wo,wer]=w.split(':');const p=B.leute.find(p=>p.n===(wer||B.leute[0]?.n))||B.leute[0];if(p){anbauen(p,{...q,wo});return}}
  const p=Array.isArray(w)?w:[X[w]??(k?-1.2:1.2),0,0];const auto=q.was==='auto'&&q.dreh===undefined;stelle(g,p[0],p[2]||0,-(p[1]||0),(q.dreh??((q.bewegt==='faehrt'||q.bewegt==='fliegt')?(p[0]>.5?-80:80):auto?35:0))*RAD,q.mass||1,{spaeter:q.spaeter});B.g.add(g);
  g.updateMatrixWorld(true);const b=new THREE.Box3().setFromObject(g);B.dinge.push({g,q,i:k,b,n:q.name||q.was})});
 for(const p of B.leute){const andere=B.leute.filter(o=>o!==p),bett=B.dinge.find(d=>d.q.was==='bett');if(p.q.tut==='schlaeft'&&bett){p.bett=1;const w=bett.g.userData.w;stelle(p.g,w.x,w.y,w.z,w.ry,1,{});p.g.position.y=0}
  const zi=B.dinge.length?B.dinge.reduce((a,b)=>Math.abs(b.g.userData.w.x-p.g.userData.w.x)<Math.abs(a.g.userData.w.x-p.g.userData.w.x)?b:a).g.userData.w.x:andere.length?andere[0].g.userData.w.x:null;if(zi!==null){const e=zi-p.g.userData.w.x;p.zeig=Math.abs(e)<.35?0:Math.sign(e)}
  if(p.ohne&&!TEMPO[p.q.tut]&&andere.length&&p.q.tut!=='schlaeft'){const m=andere.reduce((a,b)=>a+b.g.userData.w.x,0)/andere.length;p.g.userData.w.ry=Math.max(-.62,Math.min(.62,(m-p.g.userData.w.x)*.5));p.g.rotation.y=p.g.userData.w.ry}}
 // Menge: viele Leute oder Dinge
 const ms=s.menge?(Array.isArray(s.menge)?s.menge:[s.menge]):[];let mi=0;
 for(const m of ms)for(let k=0;k<Math.min(m.n||6,innen?8:18);k++){const [x,y,z]=mengePlatz(m.form||'strasse',k,Math.min(m.n||6,innen?8:18),innen,r);mi++;
  if((m.was||'leute')==='leute'){const tuts=Array.isArray(m.tut)?m.tut:[m.tut||'steht'];const p=mache('m'+mi,{tut:tuts[k%tuts.length],gefuehl:m.gefuehl,bewegt:m.bewegt,wo:[x,-z,y],blick:m.form==='reihe'||m.form==='kreis'?(-x*14):undefined,traegt:m.traegt,aussehen:{...LEUTE[(k+D.seed)%LEUTE.length],...(m.aussehen||{})},bunt:m.bunt},k+3,B.d,B);p.g.userData.w.y=y;p.stat=1}
  else{const g=ding({...m,was:Array.isArray(m.was)?m.was[k%m.was.length]:m.was},TEILE);if(m.bunt)bunt(g,1);stelle(g,x,y,z,r()*1.6-.8,(m.mass||1)*(.85+r()*.3),{rz:m.form==='haufen'?(r()-.5)*.9:0});B.g.add(g);B.dinge.push({g,q:{bewegt:m.bewegt},i:k,stat:1})}}
 // ein paar Leute im Hintergrund, damit die Stadt lebt
 if(!innen&&!ms.length&&s.leute!==0&&!OHNE_LEUTE.includes(s.ort)){const h=D.leute||{};for(let k=0;k<(s.leute??3);k++){const x=(k%2?1:-1)*(1.9+r()*1.5),z=-4.5-k*2.6-r()*1.5;const p=mache('h'+k,{tut:h.tut||(k%3===2?'steht':'geht'),gefuehl:h.gefuehl,bewegt:h.bewegt,traegt:h.traegt,wo:[x,-z],blick:k%3===2?r()*60-30:(k%2?-70:70),aussehen:LEUTE[(k*2+i+D.seed)%LEUTE.length]},k+5,B.d,B);p.stat=1}}
 for(const p of B.leute)B.fig.push(p);
 const nah=B.haupt.length?B.haupt.map(p=>[p.g.userData.w.x,p.hoehe*(p.g.userData.w.s)+p.g.userData.w.y]):[];const dn=B.dinge.filter(d=>!d.stat&&d.g.userData.w.z>-2.6);
 B.xs=[...nah.map(a=>a[0]),...dn.flatMap(d=>[Math.max(-2.6,d.b.min.x+.2),Math.min(2.6,d.b.max.x-.2)])];if(!B.xs.length)B.xs=[0];B.oben=Math.max(1.0,...nah.map(a=>a[1]),...dn.map(d=>Math.min(4.2,d.b.max.y)));if(s.balken)baueBalken(s.balken,B);if(s.katze)setzeKatze(B);return B}
// Die Katze mit dem Eimer: sitzt neben den Figuren, wo am meisten Platz ist. Erst nach B.xs, damit die Kamera sie nicht beachtet.
function setzeKatze(B){const l=Math.min(...B.xs),r=Math.max(...B.xs),frei=x=>Math.min(9,...B.leute.map(p=>Math.hypot(p.g.userData.w.x-x,(p.g.userData.w.z+.75)*.6)),...B.dinge.map(d=>x<d.b.min.x-.3?d.b.min.x-x:x>d.b.max.x+.3?x-d.b.max.x:0));
 const wo=[r+.62,l-.62,r+.8,l-.8].reduce((a,b)=>frei(b)>frei(a)+.05?b:a),q={was:'eimerkatze'},g=ding(q,TEILE);stelle(g,wo,0,-.75,(wo>(l+r)/2?-22:22)*RAD,.82);B.g.add(g);g.updateMatrixWorld(true);B.dinge.push({g,q,i:0,stat:1,b:new THREE.Box3().setFromObject(g),n:'eimerkatze'})}
function weg(B){if(!B)return;sc.remove(B.g);B.g.traverse(m=>{if(m.isMesh){m.geometry.dispose();m.material.dispose?.()}})}
// ---------- Kamera: hh = halbe Bildhöhe in Metern am Motiv; Gesicht im oberen Drittel, darunter Platz für die Untertitel
const KAM={nah:{hh:.98,fov:40},halb:{hh:1.3,fov:48},ganz:{hh:1.62,fov:55},weit:{hh:3.5,fov:62},oben:{hh:2.7,fov:56},unten:{hh:1.75,fov:66},schraeg:{hh:1.55,fov:54}};
function kamera(sh,B,t,d,zeit){const s=B.s,k=KAM[sh.kamera]?sh.kamera:'ganz',q=KAM[k],z=zufall(D.seed*3+sh.nr,sh.nr+1),z2=zufall(D.seed+sh.nr*5,3),seite=(sh.nr%2?1:-1),u=cl(t/d);
 const held=B.haupt.find(p=>p.n===(s.fokus||s.sagt))||B.haupt[0],dg=B.dinge.find(x=>x.n===(s.fokus||s.sagt)&&!x.stat)||(!held?B.dinge.filter(x=>!x.stat).slice(sh.teil%2?-1:0)[0]:null)||null;
 let hh=q.hh,cx=(Math.min(...B.xs)+Math.max(...B.xs))/2,spann=Math.max(...B.xs)-Math.min(...B.xs),kopf=1.42;let ziel;
 const motiv=(k==='nah'||k==='halb')&&(sh.teil%2===1||k==='nah')&&(held||dg);
 if(motiv){if(dg&&(!held||dg.n===(s.fokus||s.sagt))){const b=dg.b;cx=(b.min.x+b.max.x)/2;kopf=b.min.y+(b.max.y-b.min.y)*.6;hh=Math.max(.6,(b.max.y-b.min.y)*.75,Math.max(b.max.x-b.min.x,dg.q.bewegt==='dreht'?b.max.z-b.min.z:0)*(dg.q.was==='vogel'?.42:QUER?.72:.95))}else{cx=held.g.position.x;kopf=held.hoehe*.78*held.g.userData.w.s+held.g.position.y+(held.f.userData.hub||0)*.6;hh*=.55+.45*held.g.userData.gr/.9*held.g.userData.w.s;if(held.f.userData.liegt){kopf=1.0}if(held.an.some(a=>['kopf','ruecken'].includes(a.q.wo||'ruecken')))hh*=1.35}
  spann=0}
 else if(k==='halb')hh=Math.max(hh,(spann/2+.55)/SV,B.oben*.62);else if(k!=='weit')hh=Math.max(hh,(spann/2+.6)/SV,B.oben*.66);else hh=Math.max(hh,B.oben*.95);if(!held&&dg&&!B.balken&&!motiv&&k!=='weit'){const l=B.dinge.filter(d=>!d.stat);hh=Math.max(.62,(spann/2+.6)/SV,Math.max(...l.map(d=>d.b.max.y+(d.q.bewegt==='huepft'?.45:0)))*.72)}if(QUER)hh*=k==='weit'?.9:1.07;
 const lauf=held&&TEMPO[held.q.tut]&&!held.q.bewegt?held.g.position.x-held.g.userData.w.x:0;if(!motiv)cx+=lauf*.85;
 const oben=held?(held.f.userData.liegt?.8:held.hoehe*held.g.userData.w.s+held.g.position.y+(held.f.userData.hub||0)*.8):0,aufDing=dg&&(!held||dg.n===(s.fokus||s.sagt)),mitte=motiv?Math.max(kopf-hh*.32,aufDing?-9:oben+(held.s.hut?.34:QUER?.2:.1)*held.g.userData.gr-hh*(QUER?.86:.92)):k==='halb'?Math.max(hh*.44,kopf-hh*.36,(QUER?Math.max(oben,...B.haupt.map(p=>p.hoehe*p.g.userData.w.s+p.g.position.y+(p.f.userData.hub||0)*.8)):oben)+(QUER?.3:.2)-hh*(QUER?.84:.92)):k==='weit'?hh*.52:hh*.46+(QUER?hh*.06:0);let fov=q.fov,dist=hh/Math.tan(fov*RAD/2);const innen=drin(s.ort),max=innen?4.7:s.ort==='dach'?7:30;
 // Fahrt: schnell hinein, dann ruhig weiter
 const zug=(1-raus(t/.45))*.16-u*.07,fahrt=['rein','seit','kreis','hoch'][(sh.nr*3+D.seed)%4];let yaw=seite*(.12+z*.34),py=.28+z2*.35;if(k==='unten'){py=-mitte+.32;}if(k==='schraeg')yaw=seite*.62;if(k==='weit')yaw*=.5;const hin=held?held.g.userData.w.ry:0,liegt=held&&held.f.userData.liegt;if(motiv&&held&&Math.abs(hin)>.15&&Math.abs(hin)<1.9)yaw=Math.sign(hin)*(Math.abs(yaw)*.5+Math.abs(hin)*.5);if(innen)yaw*=.8;
 if(fahrt==='kreis')yaw+=seite*(u-.5)*.22;if(fahrt==='seit')cx+=seite*(u-.5)*.35;if(fahrt==='hoch')py+=(u-.5)*.5;let roll=seite*(.02+z*.035)*(k==='unten'?2:1)+(fahrt==='rein'?seite*u*.03:0);
 dist*=1+zug;let pos;const vz=motiv&&held&&!(dg&&dg.n===(s.fokus||s.sagt))?held.g.position.z:0;if(k==='oben'||(motiv&&liegt)){if(liegt)dist=Math.min(dist,2.7)*(sh.teil?.72:1);pos=V(cx+Math.sin(yaw)*dist*.4,Math.min(innen?4.2:99,(liegt?1.1:.6)+dist*.86),dist*.62+(liegt?.3:0));ziel=V(cx,liegt?.7:.55,-.35)}
 else{const dd=Math.min(dist,max);pos=V(cx+Math.sin(yaw)*dd,Math.max(.22,mitte+py),Math.cos(yaw)*dd+vz);if(dd<dist)fov=2*Math.atan(hh*(1+zug)/dd)/RAD;ziel=V(cx,mitte,vz)}
 if(innen){pos.x=cl(pos.x,-3.7,3.7);pos.z=Math.min(pos.z,4.8)}
 if(s.ort==='strasse'||s.ort==='platz')pos.x=cl(pos.x,-4.6,4.6);
 // Wendung: Stoß
 if(s.wendung&&t<.5&&sh.teil===0){const w=Math.exp(-t*9)*.12;pos.x+=Math.sin(t*95)*w;pos.y+=Math.cos(t*83)*w;roll+=Math.sin(t*70)*w*.4}
 if(sh.eff.includes('wackeln')){pos.x+=Math.sin(zeit*61)*.035;pos.y+=Math.cos(zeit*53)*.035}if(sh.eff.includes('kopfueber'))roll+=Math.PI*(sh.teil?1:raus(t/.6));
 // Laternen und Leute zwischen Kamera und Figur schneidet die Nahgrenze weg
 cam.near=motiv&&held&&!aufDing&&!liegt&&k!=='oben'&&!(held&&held.q.tut==='niest')?Math.max(.1,pos.distanceTo(ziel)*.5):.1;cam.up.set(0,1,0);cam.fov=Math.min(88,fov);cam.updateProjectionMatrix();cam.position.copy(pos);cam.lookAt(ziel);cam.rotateZ(roll)}
// ---------- Licht, Himmel, Wetter
function wetter(s,zeit,eff){const li=LICHT[s.licht]||LICHT.tag,innen=drin(s.ort),traum=eff.includes('traum'),h=eff.includes('grau')?['#7d7d80','#b4b4b6','#e4e4e4']:traum?['#8a6fd0','#f3a3cf','#ffe6c8']:li.h,u=himmelG.material.uniforms;
 u.a.value.set(h[0]);u.b.value.set(h[1]);u.c.value.set(h[2]);U.licht.value.set(innen?(s.licht==='nacht'?'#b8b0e8':'#fff0d2'):traum?'#ffe0f0':li.l);U.schatt.value.set(innen?(s.licht==='nacht'?'#5a5090':'#a088a0'):traum?'#a080c8':li.s);U.nebel.value.set(innen?'#6a5a6a':traum?'#f3b3cf':li.n);U.nah.value=innen?60:26;U.fern.value=innen?200:s.licht==='regen'?80:118;U.grau.value=eff.includes('grau')?1:0;
 himmelG.position.copy(cam.position);sterne.visible=!innen&&s.licht==='nacht';sterne.position.copy(cam.position);sonneG.visible=!innen&&s.licht!=='regen';sonneG.position.set(s.licht==='tag'||!s.licht?-46:-20,s.licht==='tag'||!s.licht?58:s.licht==='nacht'?52:13,-120);sonneG.scale.setScalar(s.licht==='nacht'?.7:1);
 wolken.forEach((w,i)=>{w.visible=!innen&&s.ort!=='wolken'&&s.licht!=='nacht';w.position.set([-24,19,-36,34,3,-12][i]+zeit*(.5+i%3*.3),[33,38,44,30,50,58][i],[-45,-55,-72,-40,-85,-34][i])})}
function regnen(art,zeit){const r=rnd(77),n=art==='regen'?(QUER?84:44):34;for(let i=0;i<n;i++){const m=stueck(),x=(r()-.5)*7,z=1.6-r()*7,v=art==='regen'?9:art==='schnee'?1.1:1.7,ph=r()*7;m.visible=true;const y=7-((zeit*v*(.8+r()*.4)+ph)%7);m.position.set(x+(art==='regen'?0:Math.sin(zeit*2+i)*.3),y,z);
  if(art==='regen'){m.scale.set(QUER?.016:.025,.34,QUER?.016:.025);m.rotation.set(0,0,0)}else if(art==='schnee'){m.scale.setScalar(.07);m.rotation.set(i,zeit,0)}else{m.scale.set(.13,.08,.02);m.rotation.set(zeit*4+i,zeit*3+i,i)}m.material.uniforms.map.value=art==='konfetti'?m.userData.f:WEISS;m.material.uniforms.farbe.value.set(art==='regen'?'#9fc8ff':'#ffffff')}}
// ---------- ein Bild
function male(n){const t=n/FPS;let sh=D.schnitt[0];for(const q of D.schnitt)if(t>=q.a-1e-6)sh=q;laut=D.laut[n]||0;if(!akt||akt.i!==sh.i){weg(akt);akt=baue(sh.i)}const B=akt,s=B.s,st=t-s.a,lt=t-sh.a,d=sh.e-sh.a;sh.eff=[].concat(s.effekt||[]);
 for(const o of Object.values(orte))o.g.visible=false;if(B.karte)return maleKarteGanz(B,sh,st,t);const O=ort(s.ort,s.licht||'tag');O.g.visible=true;if(O.tick)O.tick(t,s,st);if(O.tafel)O.tafel(s.tafel||'0 : 0');if(B.balken)lebeBalken(B,st);if(O.stadt&&s.ort==='strasse')O.stadt.position.z=[-2.2,4.6,-2.2,11.4][(D.seed+s.i)%4];if(O.stadt)O.stadt.userData.turm.userData.uhr(s.uhr??{abend:6,nacht:12,morgen:8,regen:4}[s.licht]??11);
 flocken.forEach(m=>{m.visible=false;m.material.uniforms.map.value=m.userData.f;m.material.uniforms.farbe.value.set('#ffffff')});seile.forEach(m=>m.visible=false);fi=si=0;
 for(const p of B.leute){bewege(p.g,p.q.bewegt||'',st,B.d,p.i,t);spiele(p,st,t,s);p.an.forEach(a=>lebe(a.g,a.q,st,t,s,a))}
 for(const x of B.dinge){bewege(x.g,x.q.bewegt||'',st,B.d,x.i,t);lebe(x.g,x.q,st,t,s,x);const w=x.g.userData.w;if(x.q.bewegt==='faellt')puff(V(w.x,w.y+.1,w.z),st-.16*(x.i%6)-.85,6,2.6,.17,x.i+1);if(x.q.bewegt==='platzt')puff(V(w.x,w.y+.6,w.z),st-B.d*.55,22,4,.2,x.i+2);if(w.spaeter!==undefined)puff(V(w.x,w.y+.3,w.z+.2),st-w.spaeter,8,2.4,.13,x.i+3)}
 for(const p of B.haupt){const u=p.f.userData;if(u.nies!==undefined&&p.q.tut==='niest')puff(V(p.g.position.x+Math.sin(p.g.rotation.y)*.6,1.1,p.g.position.z+.6),u.nies,16,4.5,.12,p.i);if(p.q.tut==='faellt')puff(V(p.g.position.x,.1,p.g.position.z),st-.55,12,2.8,.15,p.i);if(p.q.tut==='rennt'&&st%.25<.12)puff(V(p.g.position.x-.4*Math.sin(p.g.rotation.y),.05,p.g.position.z),st%.25,3,1.4,.1,(st*4)|0)}
 sc.updateMatrixWorld(true);for(const [a,b] of s.faden||[]){const p=w=>{const f=B.leute.find(p=>p.n===w);if(f)return f.f.userData.hR.getWorldPosition(V(0,0,0));const x=B.dinge.find(x=>x.n===w);return x?x.g.getWorldPosition(V(0,0,0)).add(V(0,.4,0)):null},x=p(a),y=p(b);if(x&&y)faden(x,y)}
 for(const e of sh.eff){if(['regen','schnee','konfetti'].includes(e))regnen(e,t);if(e==='staub')puff(V(0,.1,.3),st-.1,18,3.4,.17,4);if(e==='traum')for(let i=0;i<7;i++){const m=stueck();m.visible=true;m.position.set(Math.sin(i*2.1)*2.4,((t*.6+i*.7)%5),-1-i%3);m.scale.setScalar(.16+i%3*.06);m.rotation.set(t+i,t,0)}}
 if(s.licht==='regen'&&!drin(s.ort)&&!sh.eff.includes('regen'))regnen('regen',t);
 kamera(sh,B,lt,d,t);wetter(s,t,sh.eff);
 let bl=lt<1/FPS&&n>0?.12:0;if(s.wendung&&sh.teil===0&&lt<4/FPS)bl=.5*(1-lt*FPS/4);if(sh.eff.includes('blitz')&&sh.teil===0&&(lt<.07||(lt>.16&&lt<.22)))bl=.75;bild.p.uniforms.blitz.value=bl;
 bild.zeichne(sc,cam);og.drawImage(cv3,0,0);if(D.pur)return sh.i;einblenden(og,B,st);untertitel(og,GR,t);return sh.i}
// Landkarte: kein Himmel, keine Leute, die Kamera fährt über die Karte (lang.js)
function maleKarteGanz(B,sh,st,t){flocken.forEach(m=>m.visible=false);seile.forEach(m=>m.visible=false);wolken.forEach(w=>w.visible=false);sterne.visible=sonneG.visible=false;maleKarte(B,st,t);himmelG.position.copy(cam.position);U.licht.value.set('#fff2d8');U.schatt.value.set('#8a86b8');U.grau.value=0;bild.p.uniforms.blitz.value=0;sc.updateMatrixWorld(true);bild.zeichne(sc,cam);og.drawImage(cv3,0,0);einblenden(og,B,st);untertitel(og,GR,t);return sh.i}
// kleine Eigenbewegung: Hund wedelt, Vogel flattert, Tür geht auf, Ding mit Gesicht blinzelt und spricht
function lebe(g,q,st,t,s,x){const k=g.userData.kern||(g.children[0]&&g.children[0].userData.kern);if(k){if(k.userData.rad)k.userData.rad.rotation.x=t*5;if(q.was==='hund')dackelAnim(k,t,q.bewegt==='schwebt'||q.bewegt==='steigt'?'zappel':'froh');if(q.was==='eimerkatze')katzeAnim(k,t,q.bewegt==='schwebt'||q.bewegt==='steigt'?'schwebt':'sitzt');if(q.was==='vogel'&&k.userData.l)k.userData.l.forEach((p,i)=>p.rotation.z=(i?1:-1)*Math.sin(t*24)*.8);if(q.was==='tuer'&&k.userData.blatt)k.userData.blatt.rotation.y=q.bewegt==='oeffnet'?-1.9*feder(Math.max(0,st-.25)/.7):q.offen?-1.9:0}
 if(g.userData.gesicht){let [au,mu]=GESICHT[q.gefuehl||'froh'];if((t+1)%2.9<.1)au='zu';if(s.sagt&&s.sagt===(x.n||q.name||q.was))mu=laut>.55?2:laut>.2?1:0;g.userData.gesicht.material.uniforms.map.value=dinggesicht(au,mu)}}
function plan(){TEILE=D.teile;let kap=0;D.szenen.forEach((s,i)=>{s.i=i;if(s.kapitel)s.kap=++kap});GR=gruppen(D.zeilen)}
