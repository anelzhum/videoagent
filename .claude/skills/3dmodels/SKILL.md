---
name: "3dmodels"
description: "Пластилиновые 3D-ролики 9:16 в коде (Three.js): тёплый закатный свет, лепные персонажи с большими глазами и кудрями, покадровая анимация 12 fps. Используй для /3dmodels и роликов в этом стиле."
---

# 3dmodels: пластилиновые 3D-ролики в коде

Стиль: персонажи и декорации «вылеплены из пластилина» (матовый материал со следами пальцев и бархатным блеском), тёплый закатный свет с контровой подсветкой, мягкие тени и затенение в щелях (GTAO), размытый фон (Bokeh), покадровая анимация 12 кадров в секунду. Всё строится в Three.js и записывается через headless Chrome + ffmpeg. Никаких картинок со стока и ИИ-генерации.

## Канонический персонаж (утверждён пользователем)
- Круглая голова, большие белые глаза с чёрными зрачками и бликом, круглый нос-шарик (без переносицы), розовые щёки, улыбка-дуга, кудрявые волосы из шариков (#5E3E26).
- Руки цельные: плечо, локоть (шарик), предплечье, кисть с 4 пальцами и большим пальцем. Если держит мяч, пальцы обхватывают мяч спереди.
- Футболка с воротником-валиком, без шарфа.
- Лицо НЕ делать в «реалистичном» варианте (веки, губы-валики, выпуклый подбородок): пользователь от него отказался.
- Свет: закатный тёплый для улицы и комнат; для космоса нейтральный ключевой свет (иначе океан на Земле уходит в сиреневый).

## Порядок работы
1. По сценарию сначала стоп-кадр каждой сцены (`frames.js`), контакт-лист (PIL) и проверка: всё ли в кадре, не обрезаны ли персонажи, читается ли текст. Отправить кадры пользователю и дождаться правок. Видео не собирать, пока не попросят.
2. Потом анимация (`anim.js`, в фоне) и сборка MP4.
3. Длительность сцены оценивать по тексту озвучки (~2.6 слова в секунду); когда придёт озвучка, подгонять под неё.

## Установка
```
mkdir -p proj/fonts proj/frames && cd proj
npm init -y && npm i three puppeteer-core @fontsource/nunito
cp node_modules/@fontsource/nunito/files/nunito-{cyrillic,latin}-800-normal.woff2 fonts/
nohup python3 -m http.server 8765 >/dev/null 2>&1 &   # ES-модули не грузятся с file://
```
Сервер иногда падает между ходами: перед рендером проверять `curl -s -o /dev/null -w "%{http_code}" localhost:8765/frame.html` и перезапускать через nohup.
Chrome: `/usr/bin/google-chrome`, флаги `--use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist` (WebGL2 работает). Рендер около 5 с на кадр 1080x1920.

## Важные уроки
- FOV камеры 40. В вертикальном кадре горизонтальный обзор узкий (~23°): на расстоянии 4 м видно лишь ±0.8 м. Всё важное держать близко к центру, проверять стоп-кадром.
- Сидящего персонажа поднимать на ~0.1 над сиденьем, иначе бёдра тонут в подушках.
- Экран ТВ: плоскость `PlaneGeometry(.6,1.08)` с поворотом z=π/2 (текстура поля вертикальная).
- Текст на объектах: canvas-текстура со шрифтом Nunito 800 (ждать `document.fonts.load` до сборки сцены). Если пользователь пришлёт Druk Wide, подключить так же через @font-face.
- Полупрозрачные облачка пара делать маленькими и бледными, иначе выглядят как шарики.
- Портретного сходства с реальным человеком из простых форм не добиться: если просят «как на фото», честно предупредить заранее.
- Без брендов и логотипов клубов. Супергерой свой: синий костюм, красный плащ и маска, эмблема с клетчатым флажком.

## frame.html
```html
<!doctype html><html><head><meta charset="utf-8">
<style>@font-face{font-family:Nunito;font-weight:800;src:url(fonts/nunito-cyrillic-800-normal.woff2)}@font-face{font-family:Nunito;font-weight:800;src:url(fonts/nunito-latin-800-normal.woff2);unicode-range:U+0000-00FF}
html,body{margin:0;background:#000;overflow:hidden}canvas{display:block;filter:saturate(1.08) contrast(1.06)}
#v{position:fixed;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 45%,transparent 50%,rgba(50,18,0,.45) 100%)}</style>
<script type="importmap">{"imports":{"three":"./node_modules/three/build/three.module.js","three/addons/":"./node_modules/three/examples/jsm/"}}</script>
</head><body><div id="v"></div>
<script type="module">await document.fonts.load('800 40px Nunito');await document.fonts.load('800 40px Nunito','Привет');window.onerror=(m)=>console.error(m);await import('./scenes.js');</script>
</body></html>
```

## lib.js (весь общий код стиля)
```js
import * as THREE from 'three';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {BokehPass} from 'three/addons/postprocessing/BokehPass.js';
import {GTAOPass} from 'three/addons/postprocessing/GTAOPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
export {THREE};
export const W=1080,H=1920;
export const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
r.setSize(W,H);r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFSoftShadowMap;r.toneMapping=THREE.ACESFilmicToneMapping;
document.body.prepend(r.domElement);
export const scene=new THREE.Scene();
export const cam=new THREE.PerspectiveCamera(40,W/H,.05,400);
let sd=11;export const rnd=()=>{sd=(sd*16807)%2147483647;return sd/2147483647};
export const seed=v=>{sd=v};

function bumpTex(){const c=document.createElement('canvas');c.width=c.height=1024;const g=c.getContext('2d');g.fillStyle='#808080';g.fillRect(0,0,1024,1024);
 for(let i=0;i<5000;i++){const x=rnd()*1024,y=rnd()*1024,rr=2+rnd()*18;const v=105+rnd()*50|0;g.fillStyle=`rgba(${v},${v},${v},.16)`;g.beginPath();g.ellipse(x,y,rr,rr*(.35+rnd()*.6),rnd()*3,0,7);g.fill()}
 for(let i=0;i<70;i++){const x=rnd()*1024,y=rnd()*1024,a=rnd()*6;g.lineWidth=1.4;for(let k=0;k<9;k++){g.strokeStyle=k%2?'rgba(150,150,150,.28)':'rgba(70,70,70,.28)';g.beginPath();g.ellipse(x,y,5+k*3.4,4+k*2.6,a,rnd()*2,rnd()*2+3.4);g.stroke()}}
 const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;return t}
const BUMP=bumpTex();
export const clay=(col,o={})=>{const b=BUMP.clone();b.repeat.set(o.rep||2,o.rep||2);b.needsUpdate=true;
 return new THREE.MeshPhysicalMaterial({color:col,roughness:o.rough??.74,metalness:0,bumpMap:b,bumpScale:o.bump??2.4,sheen:.5,sheenRoughness:.7,sheenColor:new THREE.Color('#ffe2c4'),clearcoat:o.cc||0,clearcoatRoughness:.35,map:o.map||null,emissive:o.em||'#000',emissiveIntensity:o.ei||0,emissiveMap:o.emap||null,transparent:!!o.op,opacity:o.op??1})};
export const add=(geo,mat,p=[0,0,0],s=[1,1,1],rot=[0,0,0],parent=scene)=>{const m=new THREE.Mesh(geo,mat);m.position.set(...p);m.scale.set(...s);m.rotation.set(...rot);m.castShadow=m.receiveShadow=true;parent.add(m);return m};
export const S=(r=1,s=48)=>new THREE.SphereGeometry(r,s,s/2|0);
export const CAP=(r,l,s=24)=>new THREE.CapsuleGeometry(r,l,12,s);
export const BOX=(x,y,z)=>new THREE.BoxGeometry(x,y,z);
export function rbox(w,h,d,r=.04){const sh=new THREE.Shape();const x=-w/2,y=-h/2;sh.moveTo(x+r,y);sh.lineTo(x+w-r,y);sh.quadraticCurveTo(x+w,y,x+w,y+r);sh.lineTo(x+w,y+h-r);sh.quadraticCurveTo(x+w,y+h,x+w-r,y+h);sh.lineTo(x+r,y+h);sh.quadraticCurveTo(x,y+h,x,y+h-r);sh.lineTo(x,y+r);sh.quadraticCurveTo(x,y,x+r,y);
 const g=new THREE.ExtrudeGeometry(sh,{depth:d-2*r*.6,bevelEnabled:true,bevelThickness:r*.6,bevelSize:r*.6,bevelSegments:4,curveSegments:8});g.translate(0,0,-(d-2*r*.6)/2);return g}
export function lumpy(r,amt=.025,seg=64){const g=new THREE.SphereGeometry(r,seg,seg/2|0);const p=g.attributes.position,v=new THREE.Vector3();const a=rnd()*10,b=rnd()*10;
 for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i);const n=Math.sin(v.x*9/r*.1+a)*Math.sin(v.y*7/r*.1+b)*Math.sin(v.z*8/r*.1+a+b);v.multiplyScalar(1+n*amt);p.setXYZ(i,v.x,v.y,v.z)}g.computeVertexNormals();return g}
export function canvasTex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');draw(g,w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t}
export function limb(par,A,B,r,mat){const a=new THREE.Vector3(...A),b=new THREE.Vector3(...B),d=b.clone().sub(a),L=d.length();const m=add(CAP(r,Math.max(.001,L-r*.2),20),mat,[0,0,0],[1,1,1],[0,0,0],par);m.position.copy(a.clone().add(b).multiplyScalar(.5));m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());return m}

// ---------- backgrounds & light ----------
export function sunsetSky(z=-14,wid=18,hei=20,cy=6){const t=canvasTex(1024,2048,(g)=>{const gr=g.createLinearGradient(0,0,0,2048);gr.addColorStop(0,'#3E4384');gr.addColorStop(.35,'#8E5A8E');gr.addColorStop(.58,'#EE8458');gr.addColorStop(.72,'#FFB66E');gr.addColorStop(1,'#FFD39A');g.fillStyle=gr;g.fillRect(0,0,1024,2048);
 const sg=g.createRadialGradient(700,1450,10,700,1450,300);sg.addColorStop(0,'rgba(255,245,200,1)');sg.addColorStop(.15,'rgba(255,220,150,.9)');sg.addColorStop(1,'rgba(255,170,90,0)');g.fillStyle=sg;g.fillRect(0,0,1024,2048);
 for(let i=0;i<26;i++){const x=rnd()*1024,y=250+rnd()*1000;const col=y<700?'rgba(255,180,190,':'rgba(255,215,170,';for(let k=0;k<7;k++){g.fillStyle=col+(.18+rnd()*.25)+')';g.beginPath();g.ellipse(x+k*34-100,y+rnd()*24-12,50+rnd()*40,22+rnd()*14,0,0,7);g.fill()}}});
 add(new THREE.PlaneGeometry(wid,hei),new THREE.MeshBasicMaterial({map:t,toneMapped:false}),[0,cy,z])}
export function spaceSky(z=-60,wid=120,hei=200){const t=canvasTex(1024,2048,(g)=>{const gr=g.createLinearGradient(0,0,0,2048);gr.addColorStop(0,'#0B0A24');gr.addColorStop(.5,'#1C1640');gr.addColorStop(1,'#2A1A3A');g.fillStyle=gr;g.fillRect(0,0,1024,2048);
 for(let i=0;i<6;i++){const x=rnd()*1024,y=rnd()*2048,rr=200+rnd()*300;const ng=g.createRadialGradient(x,y,0,x,y,rr);const cs=['rgba(240,120,160,.18)','rgba(120,140,255,.16)','rgba(255,170,90,.12)'];ng.addColorStop(0,cs[i%3]);ng.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=ng;g.fillRect(0,0,1024,2048)}
 for(let i=0;i<900;i++){g.fillStyle=`rgba(255,${230+rnd()*25|0},${200+rnd()*55|0},${.3+rnd()*.7})`;const s=rnd()<.06?2.4:1.1;g.beginPath();g.arc(rnd()*1024,rnd()*2048,s*(.5+rnd()),0,7);g.fill()}});
 add(new THREE.PlaneGeometry(wid,hei),new THREE.MeshBasicMaterial({map:t,toneMapped:false}),[0,0,z])}
export function lights({warm=1,space=false}={}){
 scene.add(new THREE.HemisphereLight(space?'#C8C4F0':'#8A7FC8',space?'#3A2A3A':'#5A3A22',space?.7:.75));
 const key=new THREE.DirectionalLight(space?'#FFE6CC':'#FF9A4E',space?3.2:4.0*warm);key.position.set(3.5,2.2,3);key.castShadow=true;key.shadow.mapSize.set(4096,4096);
 Object.assign(key.shadow.camera,{left:-6,right:6,top:6,bottom:-6,near:.5,far:40});key.shadow.bias=-.0004;key.shadow.normalBias=.02;key.shadow.radius=4;scene.add(key);
 const rim=new THREE.DirectionalLight(space?'#9FB8FF':'#FFB36B',4.5);rim.position.set(-2.5,2.6,-3.5);scene.add(rim);
 const fill=new THREE.PointLight('#B9A4FF',2.2,12,1.5);fill.position.set(-1.6,1.8,2.6);scene.add(fill);
 return key}
export function finish({focus=3,aperture=.012,maxblur=.015}={}){
 const comp=new EffectComposer(r);comp.addPass(new RenderPass(scene,cam));
 try{const ao=new GTAOPass(scene,cam,W,H);ao.updateGtaoMaterial({radius:.12,distanceExponent:1.5,thickness:1,scale:1.2});comp.addPass(ao)}catch(e){}
 if(aperture>0)comp.addPass(new BokehPass(scene,cam,{focus,aperture,maxblur}));comp.addPass(new OutputPass());window.__render=()=>comp.render();if(window.__update)window.__update(0);comp.render();window.__ready=true}

// ---------- character ----------
const SKINS=['#E7AE84','#C98E66','#F0C6A2','#9C6A4A'];
export function hand(par,pos,s=1,mat){const g=new THREE.Group();g.position.set(...pos);par.add(g);
 add(lumpy(.05,.02),mat,[0,0,0],[1,1.15,.75],[0,0,0],g);
 for(let f=0;f<4;f++)add(CAP(.015,.045,10),mat,[-.03+f*.02,-.065,.01],[1,1,1],[0,0,0],g);
 add(CAP(.017,.04,10),mat,[s*.05,-.01,.02],[1,1,1],[0,0,s*-.8],g);return g}
export function person(o={}){
 const P=new THREE.Group();const skinC=o.skin||SKINS[0];const skin=clay(skinC,{rep:3});const shirt=clay(o.shirt||'#C8323A',{rep:2,bump:1.8});const pants=clay(o.pants||'#2B3150',{rep:2});
 const sit=o.pose==='sit';
 for(const s of [-1,1]){
  if(sit){limb(P,[s*.1,.55,0],[s*.1,.55,.36],.075,pants);limb(P,[s*.1,.55,.36],[s*.1,.12,.4],.068,pants);add(lumpy(.1),clay(o.shoe||'#F3EEE4'),[s*.1,.06,.46],[1,.55,1.5],[0,0,0],P)}
  else{add(CAP(.075,.5),pants,[s*.1,.4,0],[1,1,.95],[0,0,s*.03],P);add(lumpy(.1),clay(o.shoe||'#F3EEE4'),[s*.11,.07,.06],[1,.55,1.5],[0,0,0],P)}}
 add(lumpy(.22,.02),shirt,[0,1.0,0],[1.02,1.35,.78],[0,0,0],P);
 for(const s of [-1,1])add(lumpy(.09),shirt,[s*.22,1.2,0],[1,.9,1],[0,0,s*-.5],P);
 add(new THREE.TorusGeometry(.07,.022,16,40),clay(o.collar||o.shirt||'#C8323A',{rep:2}),[0,1.285,0],[1,1,.85],[Math.PI/2,0,0],P);
 if(o.tie){add(lumpy(.025),clay(o.tie),[0,1.24,.16],[1,1,.6],[0,0,0],P);add(rbox(.05,.26,.02,.008),clay(o.tie),[0,1.08,.165],[1,1,1],[.06,0,0],P)}
 if(o.whistle){add(new THREE.TorusGeometry(.12,.006,8,40),clay('#E8E2D8'),[0,1.2,.08],[1,1.2,1],[.3,0,0],P);add(CAP(.02,.05),clay('#D9DEE8',{cc:1,rough:.3}),[.03,1.07,.19],[1,1,1],[0,0,1.4],P)}
 const presets={type2:[[.3,.98,.2],[.16,.86,.42]],down:[[.29,.95,.04],[.27,.72,.08]],up:[[.36,1.42,.05],[.33,1.66,.08]],head:[[.36,1.45,.14],[.2,1.72,.12]],point:[[.38,1.2,.18],[.55,1.33,.32]],
  type:[[.3,.98,.16],[.16,.92,.38]],remote:[[.3,1.0,.16],[.16,1.02,.36]],clap:[[.3,1.0,.18],[.05,1.12,.34]],hip:[[.38,1.0,.0],[.22,.86,.08]]};
 for(const [k,s] of [['l',-1],['r',1]]){let a=o.arms?.[k]||presets[o.armL&&k==='l'?o.armL:o.armR&&k==='r'?o.armR:(o.arms_||'down')];if(typeof a==='string')a=presets[a];
  const sh=[s*.215,1.18,0],el=[s*a[0][0],a[0][1],a[0][2]],wr=[s*a[1][0],a[1][1],a[1][2]];
  limb(P,sh,el,.05,skin);add(S(.05,24),skin,el,[1,1,1],[0,0,0],P);limb(P,el,wr,.046,skin);
  const hd=hand(P,[wr[0],wr[1]-.02,wr[2]],s,skin);
  const dir=new THREE.Vector3(...wr).sub(new THREE.Vector3(...el)).normalize();hd.quaternion.setFromUnitVectors(new THREE.Vector3(0,-1,0),dir);P.userData['hand'+k]=hd}
 add(CAP(.055,.14),skin,[0,1.34,0],[1,1,1],[0,0,0],P);
 const head=new THREE.Group();head.position.set(0,1.62,0);P.add(head);P.userData.head=head;
 const hs=new THREE.Group();hs.scale.setScalar(.9);head.add(hs);
 add(lumpy(.27,.01,96),skin,[0,0,0],[1,1.08,.98],[0,0,0],hs);
 for(const s of [-1,1])add(lumpy(.06),skin,[s*.27,-.01,0],[.6,1,1],[0,0,0],hs);
 add(lumpy(.05,.02),skin,[0,-.02,.27],[1,1.1,1],[0,0,0],hs);
 const white=new THREE.MeshPhysicalMaterial({color:'#FFFDF6',roughness:.3,clearcoat:1,clearcoatRoughness:.1});
 const pup=new THREE.MeshPhysicalMaterial({color:'#15101A',roughness:.2,clearcoat:1});const hl=new THREE.MeshBasicMaterial({color:'#FFFFFF',toneMapped:false});
 const mood=o.mood||'smile';const browC=clay(o.browCol||'#4A3020',{rep:4});
 for(const s of [-1,1]){
  const big=mood==='shock'?1.25:1;
  if(mood==='blink'){add(new THREE.TorusGeometry(.045,.012,10,24,Math.PI),browC,[s*.1,.05,.245],[1,1,1],[0,0,Math.PI],hs)}
  else if(mood==='happy'){add(new THREE.TorusGeometry(.045,.012,10,24,Math.PI),browC,[s*.1,.04,.245],[1,1,1],[0,0,0],hs)}
  else{add(S(.062,40),white,[s*.1,.06,.22],[big,1.1*big,.6],[0,0,0],hs);const pr=mood==='shock'?.022:.032;const off=mood==='confused'?[s*.012,.02]:[.006,.005];
   add(S(pr,32),pup,[s*.1+off[0],.06+off[1],.258],[1,1,.6],[0,0,0],hs);add(S(.007,12),hl,[s*.1+off[0]+.01,.075+off[1],.274],[1,1,1],[0,0,0],hs).castShadow=false}
  let br=s*.18,by=.16;if(mood==='cry'){br=s*-.35;by=.17}if(mood==='shock'){by=.2}if(mood==='confused'){br=s===1?-.3:.25;by=s===1?.19:.16}
  add(CAP(.018,.08,14),browC,[s*.1,by,.23],[1,1,1],[0,0,Math.PI/2+br],hs);
  add(S(.04,20),clay('#F0948A'),[s*.15,-.05,.21],[1,.7,.4],[0,0,0],hs)}
 const lip=clay('#8E3B3B',{cc:.3});
 if(mood==='shock')add(new THREE.TorusGeometry(.035,.015,12,30),lip,[0,-.12,.245],[1,1.3,1],[0,0,0],hs);
 else if(mood==='cry'){add(new THREE.TorusGeometry(.05,.016,12,30,Math.PI),lip,[0,-.11,.245],[1,1,1],[0,0,Math.PI],hs);
  const tear=new THREE.MeshPhysicalMaterial({color:'#9FD3FF',roughness:.1,transmission:.3,clearcoat:1});for(const s of [-1,1]){add(S(.022,20),tear,[s*.13,-.03,.24],[1,1.4,1],[0,0,0],hs);add(S(.018,20),tear,[s*.15,-.12,.22],[1,1.4,1],[0,0,0],hs)}}
 else if(mood==='confused')add(CAP(.012,.07,10),lip,[0,-.12,.25],[1,1,1],[0,0,Math.PI/2+.25],hs);
 else if(mood==='calm')add(new THREE.TorusGeometry(.045,.014,12,30,Math.PI*.8),lip,[0,-.11,.25],[1,1,1],[0,0,Math.PI*1.1],hs);
 else add(new THREE.TorusGeometry(.06,.016,12,30,Math.PI),lip,[0,-.11,.245],[1,1,1],[0,0,Math.PI],hs);
 if(o.mustache)add(CAP(.025,.1,12),clay('#3A2416'),[0,-.075,.27],[1,1,.6],[0,0,Math.PI/2],hs);
 const hc=clay(o.hairCol||'#5E3E26',{rep:2,bump:2});let h2=o.seed||5;const hr=()=>{h2=(h2*16807)%2147483647;return h2/2147483647};
 const hair=o.hair||'curly';
 if(hair==='curly'){for(let i=0;i<46;i++){const th=hr()*Math.PI*2,ph=hr()*1.05;const rr=.27;const x=rr*Math.sin(ph)*Math.cos(th),y=rr*Math.cos(ph)*1.08,z=rr*Math.sin(ph)*Math.sin(th);if(z>.12&&y<.2)continue;add(lumpy(.07+hr()*.03,.03,32),hc,[x*1.05,y*1.02+.02,z*1.05],[1,1,1],[0,0,0],hs)}}
 if(hair==='short'){add(new THREE.SphereGeometry(.285,64,32,0,Math.PI*2,0,Math.PI*.42),hc,[0,.03,-.01],[1,1.06,1],[-.3,0,0],hs)}
 if(hair==='bald'){for(const s of [-1,1])add(lumpy(.08),hc,[s*.25,.05,-.06],[.5,.8,1],[0,0,0],hs)}
 if(hair==='ponytail'){add(new THREE.SphereGeometry(.29,64,32,0,Math.PI*2,0,Math.PI*.48),hc,[0,.03,-.01],[1,1.05,1],[-.3,0,0],hs);add(CAP(.07,.3,20),hc,[0,-.05,-.3],[1,1,1],[.4,0,0],hs)}
 if(o.cap)add(new THREE.SphereGeometry(.3,48,24,0,Math.PI*2,0,Math.PI*.45),clay(o.cap),[0,.06,0],[1,1,1],[-.2,0,0],hs);
 P.userData.hs=hs;
 return P}

// ---------- props ----------
export function globe(radius=1,par=scene){const t=canvasTex(2048,1024,(g,w,h)=>{g.fillStyle='#2F7FC0';g.fillRect(0,0,w,h);const blobs=[[420,330,190,140],[560,520,110,190],[1000,300,260,150],[1080,480,120,140],[1420,350,220,140],[1600,640,140,110],[300,720,70,90],[1150,850,320,60],[900,120,500,40]];
 for(const [x,y,a,b] of blobs){g.fillStyle='#4E9A4A';g.beginPath();for(let k=0;k<26;k++){const t=k/26*Math.PI*2,rr=1+.22*Math.sin(t*3+x)+.12*Math.sin(t*7+y);g.lineTo(x+Math.cos(t)*a*rr,y+Math.sin(t)*b*rr)}g.fill();
  g.fillStyle='#7DB85A';g.beginPath();g.ellipse(x-a*.2,y-b*.2,a*.45,b*.35,0,0,7);g.fill()}
 g.fillStyle='#F4F1E8';g.fillRect(0,0,w,40);g.fillRect(0,h-50,w,50)});
 return add(new THREE.SphereGeometry(radius,96,48),clay('#ffffff',{map:t,rep:4,bump:1.5}),[0,0,0],[1,1,1],[0,0,0],par)}
export function flag(par,pos,s=1){const g=new THREE.Group();g.position.set(...pos);g.scale.setScalar(s);par.add(g);
 add(CAP(.03,1.4),clay('#E8E2D8'),[0,.7,0],[1,1,1],[0,0,0],g);
 const t=canvasTex(256,192,(c,w,h)=>{for(let y=0;y<4;y++)for(let x=0;x<4;x++){c.fillStyle=(x+y)%2?'#F2C14E':'#E5544B';c.fillRect(x*64,y*48,64,48)}});
 const geo=new THREE.PlaneGeometry(.6,.42,24,8);const p=geo.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i);p.setZ(i,Math.sin((x+.3)*7)*.04)}geo.computeVertexNormals();
 const m=add(geo,clay('#fff',{map:t,rep:2,bump:1}),[.31,1.2,0],[1,1,1],[0,0,0],g);m.material.side=THREE.DoubleSide;return g}
export function heart(col='#F0627A'){const sh=new THREE.Shape();sh.moveTo(0,-.12);sh.bezierCurveTo(-.16,-.02,-.16,.12,-.06,.12);sh.bezierCurveTo(-.02,.12,0,.08,0,.06);sh.bezierCurveTo(0,.08,.02,.12,.06,.12);sh.bezierCurveTo(.16,.12,.16,-.02,0,-.12);
 const g=new THREE.ExtrudeGeometry(sh,{depth:.03,bevelEnabled:true,bevelThickness:.02,bevelSize:.02,bevelSegments:4});return new THREE.Mesh(g,clay(col,{cc:.3}))}
export function qmark(col='#E5303A'){const g=new THREE.Group();const m=clay(col,{cc:.3});
 add(new THREE.TorusGeometry(.12,.045,16,40,Math.PI*1.4),m,[0,.12,0],[1,1,1],[0,0,-Math.PI*.2],g);add(CAP(.045,.08),m,[.0,-.06,0],[1,1,1],[0,0,0],g);add(S(.05),m,[0,-.24,0],[1,1,1],[0,0,0],g);return g}
export function textPlane(txt,{w=2,h=.5,size=180,col='#FFFFFF',bg=null,stroke=null}={}){
 const t=canvasTex(2048,Math.round(2048*h/w),(g,W_,H_)=>{if(bg){g.fillStyle=bg;g.fillRect(0,0,W_,H_)}g.font=`800 ${size}px Nunito`;g.textAlign='center';g.textBaseline='middle';
  if(stroke){g.lineWidth=size*.12;g.strokeStyle=stroke;g.strokeText(txt,W_/2,H_/2)}g.fillStyle=col;g.fillText(txt,W_/2,H_/2)});
 return new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:t,transparent:true,toneMapped:false}))}
export function fieldTex(){return canvasTex(1024,1400,(g,w,h)=>{g.fillStyle='#4E9A57';g.fillRect(0,0,w,h);for(let i=0;i<7;i++){g.fillStyle=i%2?'#4E9A57':'#57A660';g.fillRect(0,i*h/7,w,h/7)}
 g.strokeStyle='#F4F1E8';g.lineWidth=10;g.strokeRect(60,60,w-120,h-120);g.beginPath();g.moveTo(60,h/2);g.lineTo(w-60,h/2);g.stroke();g.beginPath();g.arc(w/2,h/2,110,0,7);g.stroke();g.strokeRect(w/2-220,60,440,220);g.strokeRect(w/2-220,h-280,440,220)})}
```

## scenes.js: шаблон
```js
import {THREE,scene,cam,add,clay,S,CAP,BOX,rbox,lumpy,canvasTex,person,globe,flag,heart,qmark,textPlane,fieldTex,sunsetSky,spaceSky,lights,finish,rnd,seed,limb} from './lib.js';
const n=+(new URLSearchParams(location.search).get('s')||1);
const look=(p,t)=>{cam.position.set(...p);cam.lookAt(new THREE.Vector3(...t))};
const floor=(col='#6E8F4E',rep=10)=>add(new THREE.PlaneGeometry(60,60),clay(col,{rep,bump:1.2}),[0,0,0],[1,1,1],[-Math.PI/2,0,0]);
seed(7);
const DUR={1:3,2:4};window.__dur=DUR[n];
const UPD=[];window.__update=t=>{for(const f of UPD)f(t)};
const ease=k=>k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;
const camMove=(p,t,dp=[0,0,0],dt=[0,0,0])=>UPD.push(tt=>{const k=ease(Math.min(1,tt/DUR[n]));cam.position.set(p[0]+dp[0]*k,p[1]+dp[1]*k,p[2]+dp[2]*k);cam.lookAt(t[0]+dt[0]*k,t[1]+dt[1]*k,t[2]+dt[2]*k)});

if(n===1){ // пример: парень с мячом на закате
 sunsetSky();floor();lights();
 const p=person({shirt:'#C8323A',hair:'curly',mood:'smile',arms_:'down',seed:5});scene.add(p);
 camMove([0,1.5,3.2],[0,1.35,0],[0,0,-.4]);
 UPD.push(t=>{p.userData.head.rotation.z=Math.sin(t*2)*.05});
 look([0,1.5,3.2],[0,1.35,0]);finish({focus:3.2,aperture:.008})}
```
`person()` опции: shirt, pants, skin, shoe, collar, hair ('curly'|'short'|'bald'|'ponytail'), hairCol, mood ('smile'|'calm'|'shock'|'cry'|'confused'|'happy'|'blink'), pose ('stand'|'sit'), arms_ (общая поза рук) или armL/armR: 'down'|'up'|'head'|'point'|'type'|'type2'|'remote'|'clap'|'hip', tie, whistle, mustache, cap, seed. Возвращает группу (ноги в 0,0); в userData: head, hs (голова в масштабе), handl, handr.
Анимация: каждая сцена кладёт функции в UPD; движения синусами по t, появления через ease. Приёмы: наезд или отъезд камеры, покачивание головы, «печатающие» руки (подпрыгивание кистей), падающие капли, всплывающие сердечки, расширяющиеся кольца сигнала, трещина, появляющаяся по частям, тряска камеры, развевающийся плащ (пересчёт вершин плоскости по времени + computeVertexNormals), герой влетает снизу с ease.

## frames.js (стоп-кадры: `node frames.js 1 2 3`)
```js
const p=require('puppeteer-core');
(async()=>{const b=await p.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
for(const n of process.argv.slice(2)){const pg=await b.newPage();pg.on('pageerror',e=>console.log('ERR',n,e.message));
await pg.setViewport({width:1080,height:1920});await pg.goto('http://localhost:8765/frame.html?s='+n);
try{await pg.waitForFunction('window.__ready',{timeout:150000});await pg.screenshot({path:`frames/f${String(n).padStart(2,'0')}.jpg`,type:'jpeg',quality:90});console.log('ok',n)}catch(e){console.log('FAIL',n,e.message)}await pg.close()}
await b.close()})();
```

## anim.js (анимация 12 fps: `node anim.js 1 2 3 > anim.log 2>&1`, в фоне + Monitor на строки «scene»)
```js
const p=require('puppeteer-core');const fs=require('fs');
const FPS=12;
(async()=>{const b=await p.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
for(const n of process.argv.slice(2)){const pg=await b.newPage();pg.on('pageerror',e=>console.log('ERR',n,e.message));
 await pg.setViewport({width:1080,height:1920});await pg.goto('http://localhost:8765/frame.html?s='+n);await pg.waitForFunction('window.__ready',{timeout:150000});
 const D=await pg.evaluate('window.__dur');const N=Math.round(D*FPS);fs.mkdirSync(`anim/s${n}`,{recursive:true});const t0=Date.now();
 for(let i=0;i<N;i++){await pg.evaluate(t=>{window.__update(t);window.__render()},i/FPS);await pg.screenshot({path:`anim/s${n}/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:90})}
 console.log('scene',n,N,'frames',((Date.now()-t0)/1000|0)+'s');await pg.close()}
await b.close()})();
```

## Сборка
```
rm -f list.txt; for n in 1 2 3; do for f in anim/s$n/*.jpg; do echo "file '$PWD/$f'" >> list.txt; echo "duration 0.0833333" >> list.txt; done; done; echo "file '$PWD/$f'" >> list.txt
ffmpeg -y -f concat -safe 0 -i list.txt -vf "fps=24,format=yuv420p" -c:v libx264 -preset veryfast -crf 18 out.mp4
```
С озвучкой добавить `-i voice.mp3 -c:a aac -shortest`. Отправить файл через SendUserFile и сообщать пользователю прогресс по сценам.