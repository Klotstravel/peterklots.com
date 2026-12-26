{
const $=i=>document.getElementById(i),esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const nf=n=>n.toLocaleString('ru-RU').replace(/\s/g,'\u00a0');
const pl=(n,a,b,c)=>n%10==1&&n%100!=11?a:n%10>1&&n%10<5&&(n%100<10||n%100>20)?b:c;
const MN='январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь'.split(' ');
const PART={eu:'Европа',as:'Азия',af:'Африка',na:'Северная Америка',sa:'Южная Америка',oc:'Австралия и Океания',an:'Антарктида'};
const BY={},IX={},NUM={};COUNTRIES.forEach((c,i)=>{BY[c[0]]=c;IX[c[0]]=i;if(c[4])NUM[c[4]]=c[0]});
// Маленькие территории, которых нет на карте: рисуем точкой
const DOT={bq:[-68.3,12.2],gp:[-61.5,16.2],gf:[-53.1,4],gi:[-5.35,36.14],cc:[96.8,-12.2],yt:[45.2,-12.8],mq:[-61,14.6],cx:[105.6,-10.5],re:[55.5,-21.1],tk:[-171.8,-9.2],tv:[179.2,-8.5],sj:[16,78.5]};
const flag=c=>{const i=IX[c];return `<span class="fl" style="background-position:${-(i%16)*32}px ${-(i>>4)*24}px"></span>`};
const VIEW=!!window.MARKS; // копия для сайта: отметки лежат в marks.js, менять их нельзя
let year='all',filt=VIEW?'yes':'all',edits=window.MARKS||{},db=null,sel=null,cur=null,mapReady=false;
const LS='flights-map-edits';

/* ---------- данные ---------- */
const status=c=>edits[c]?.status||(STAYS[c]?'yes':TRANSIT[c]?'transit':'no');
const cnt=(c,a,def)=>edits[c]?.vis?.[a]??def; // отметка «Был» у отдельной остановки
const trips=c=>[...(STAYS[c]||[]).map(t=>({a:t[0],b:t[1],how:t[2]||'',v:1,tr:!cnt(c,t[0],true)})),...(TRANSIT[c]||[]).map(t=>({a:t[0],b:t[1],v:1,tr:!cnt(c,t[0],false)})),
  ...(edits[c]?.trips||[]).map((t,i)=>({a:t.date,b:'',how:t.how||'',note:t.note||'',i}))].sort((x,y)=>x.a<y.a?-1:1);
const inYear=(t,y)=>+t.a.slice(0,4)<=y&&+(t.b||t.a).slice(0,4)>=y;
const been=(c,y=year)=>status(c)=='yes'&&(y=='all'||trips(c).some(t=>!t.tr&&inYear(t,+y)));
const fmt=(a,b,noY)=>{const[y,m,d]=a.split('-'),e=noY?'':'.'+y;if(!m)return y;if(!d)return m+'.'+y;if(!b||b==a)return d+'.'+m+e;
  const[Y,M,D]=b.split('-');return y!=Y?`${d}.${m}.${y}-${D}.${M}.${Y}`:m!=M?`${d}.${m}-${D}.${M}${e}`:`${d}-${D}.${m}${e}`};
const years=c=>{const s=new Set;trips(c).forEach(t=>{if(status(c)=='yes'&&t.tr)return;for(let y=+t.a.slice(0,4);y<=+(t.b||t.a).slice(0,4);y++)s.add(y)});
  const l=[...s].sort((a,b)=>a-b),o=[];l.forEach(y=>{const p=o[o.length-1];p&&p[1]==y-1?p[1]=y:o.push([y,y])});return o.map(p=>p[0]==p[1]?p[0]:p[0]+(p[1]-p[0]>1?'-':', ')+p[1]).join(', ')};
const first=c=>status(c)=='yes'?trips(c).filter(t=>!t.tr).map(t=>t.a.slice(0,4)).sort()[0]:null;
const fresh=y=>COUNTRIES.filter(c=>c[0]!='ru'&&first(c[0])==y).length; // новые страны года; Россия - дом, не считаем
const countries=y=>COUNTRIES.filter(c=>been(c[0],y)).length;
const FY=[...new Set(FLIGHTS.map(f=>f[0].slice(0,4)))];
const shown=()=>FLIGHTS.filter(f=>year=='all'||f[0].startsWith(year));

/* ---------- шапка и годы ---------- */
function allYears(){const s=new Set(FY);Object.values(edits).forEach(e=>(e.trips||[]).forEach(t=>s.add(t.date.slice(0,4))));return[...s].sort().reverse()}
function top_(){
  const f=shown(),km=f.reduce((s,x)=>s+x[3],0),n=COUNTRIES.filter(c=>been(c[0])).length;
  $('s1').textContent=f.length;$('l1').textContent=pl(f.length,'перелёт','перелёта','перелётов');$('s2').textContent=nf(km);$('s3').textContent=n;const nw=year=='all'?0:fresh(year);$('nw').hidden=year=='all';$('ea').hidden=year!='all';document.querySelectorAll('.st dd').forEach((d,i)=>d.dataset.w=year=='all'?'':['00','00\u00a0000','00','','+0'][i]);$('s5').textContent=nw?'+'+nw:'0';$('l5').textContent=pl(nw,'новая','новые','новых');$('l6').textContent='\u00a0'+pl(nw,'страна','страны','стран');$('l3').textContent=innerWidth<=760?pl(n,'страна','страны','стран'):'стран';$('s4').textContent=(km/40075).toFixed(1).replace('.',',');
  const box=$('years').firstElementChild,x=box.scrollLeft;
  box.innerHTML=['all',...allYears()].map(y=>`<button class="chip" id="y${esc(y)}" data-y="${esc(y)}" aria-pressed="${y==year}">${y=='all'?'Все годы':esc(y)}</button>`).join('');box.scrollLeft=x;yArr();
}
/* лента годов: стрелки, перетаскивание мышью, колесо */
const yb=$('years').firstElementChild;let yx=null,ys=0,ym=false;
function yArr(){
  const m=yb.scrollWidth-yb.clientWidth;$('yp').hidden=yb.scrollLeft<4;$('yn').hidden=yb.scrollLeft>m-4;
  $('yp').style.left=$('yn').style.right=yb.offsetLeft+'px'}
$('yp').onclick=()=>yb.scrollBy({left:-yb.clientWidth*.6,behavior:'smooth'});
$('yn').onclick=()=>yb.scrollBy({left:yb.clientWidth*.6,behavior:'smooth'});
yb.addEventListener('scroll',yArr,{passive:true});new ResizeObserver(yArr).observe(yb);document.fonts?.ready.then(yArr);
yb.addEventListener('wheel',e=>{const m=yb.scrollWidth-yb.clientWidth;if(m<4||Math.abs(e.deltaX)>Math.abs(e.deltaY))return;const d=e.deltaY*(e.deltaMode==1?16:1);if(d<0?yb.scrollLeft>0:yb.scrollLeft<m-1){e.preventDefault();yb.scrollLeft+=d}},{passive:false});
yb.addEventListener('pointerdown',e=>{ym=false;if(e.pointerType=='mouse'&&!e.button){yx=e.clientX;ys=yb.scrollLeft}});
addEventListener('pointermove',e=>{if(yx==null)return;const d=e.clientX-yx;if(Math.abs(d)>5){ym=true;yb.classList.add('dr')}if(ym)yb.scrollLeft=ys-d});
['pointerup','pointercancel'].forEach(n=>addEventListener(n,()=>{yx=null;yb.classList.remove('dr')}));
yb.addEventListener('dragstart',e=>e.preventDefault());
yb.onclick=e=>{if(ym){ym=false;return}const b=e.target.closest('[data-y]');if(b)setYear(b.dataset.y)};
function setYear(y){const was=sel!=null;year=y;sel=null;render();if(was)goHome()}

/* ---------- карта ---------- */
let W,H,proj,path,world,zoom,svg,g,k=1,k0=1,T0=null,km=1,B=null,full=false,pick=null,air=true; // k0 и T0 - начальный вид карты, km - весь мир на экране, B - края суши
const setHome=()=>{fit(false);T0=d3.zoomTransform($('svg'));k0=T0.k;$('svg').classList.remove('z')};
const goHome=()=>{if(mapReady&&T0)(matchMedia('(prefers-reduced-motion:reduce)').matches?svg:svg.transition().duration(500)).call(zoom.transform,T0)};
const miller=()=>d3.geoProjection((x,y)=>[x,1.25*Math.log(Math.tan(Math.PI/4+.4*y))]);
const xy=c=>proj([AIRPORTS[c][2],AIRPORTS[c][3]]);
function routes(){const m=new Map;shown().forEach(f=>{const r=[f[1],f[2]].sort(),id=r.join('-'),o=m.get(id)||{id,a:r[0],b:r[1],n:0};o.n++;m.set(id,o)});return[...m.values()]}
function arc(a,b){let p=xy(a),q=xy(b);if(p[0]>q[0])[p,q]=[q,p];const dx=q[0]-p[0],dy=q[1]-p[1],s=.2;return`M${p}Q${(p[0]+q[0])/2+dy*s},${(p[1]+q[1])/2-dx*s} ${q}`}
// карта не уезжает за край, а когда помещается целиком, стоит по центру
function hold(t){const ax=(p,i,V)=>{const a=B[0][i]*t.k,b=B[1][i]*t.k,o=b-a-V;if(o<=0)return V/2-(a+b)/2;const s=Math.min(60,o/2);return Math.max(V-b-s,Math.min(s-a,p))};
  return d3.zoomIdentity.translate(ax(t.x,0,W),ax(t.y,1,H)).scale(t.k)}
function initMap(){
  const el=$('svg');W=el.clientWidth;H=el.clientHeight;svg=d3.select(el).attr('viewBox',`0 0 ${W} ${H}`);svg.selectAll('*').remove();
  proj=miller().rotate([-11,0]).scale(W/(2*Math.PI)).translate([W/2,H*.62]);path=d3.geoPath(proj);
  g=svg.append('g');g.append('g').attr('class','L').selectAll('path').data(world).join('path').attr('d',path);
  g.append('path').attr('class','O');g.append('g').attr('class','D');g.append('g').attr('class','A');g.append('g').attr('class','P');svg.append('g').attr('class','T');
  B=path.bounds({type:'FeatureCollection',features:world});km=Math.max(.05,Math.min(1,(W-16)/(B[1][0]-B[0][0]),(H-16)/(B[1][1]-B[0][1])));
  zoom=d3.zoom().scaleExtent([km,60]).constrain(hold)
    .filter(e=>e.type=='wheel'?e.ctrlKey||e.metaKey:e.type.startsWith('touch')?full||e.touches.length>1||k>k0*1.05:!e.button)
    .on('zoom',e=>{k=e.transform.k;g.attr('transform',e.transform);el.classList.toggle('z',k>k0*1.05);scale(e.transform)});
  svg.call(zoom).on('dblclick.zoom',null);
}
function scale(t){
  g.selectAll('.P circle').attr('r',d=>d.r/k);g.selectAll('.D circle').attr('r',(W<600?2.6:5)/k);
  const used=[];const T=svg.select('.T').selectAll('text').data(k<2.2?[]:pts.filter(p=>{const x=p.x*t.k+t.x,y=p.y*t.k+t.y;if(x<0||x>W-30||y<14||y>H-8)return false;
    const w=p.name.length*7+12;if(used.some(u=>Math.abs(u[1]-y)<15&&x<u[0]+u[2]&&u[0]<x+w))return false;used.push([x,y,w]);return true}),d=>d.c);
  T.join('text').text(d=>d.name).attr('x',d=>d.x*t.k+t.x+8).attr('y',d=>d.y*t.k+t.y+4);
}
let pts=[];
function drawMap(){
  if(!mapReady)return;
  const cls=c=>'c'+(c&&been(c)?' v':'');
  g.select('.L').selectAll('path').attr('class',f=>cls(code(f))).style('--k',f=>{const c=code(f);return c?`var(--${BY[c][2]})`:null})
    .on('click',(e,f)=>choose(code(f))).on('pointerenter',(e,f)=>{if(e.pointerType!='mouse')return;hov=code(f);outline(f);tip()}).on('pointerleave',()=>{hov=null;outline();tip()});
  const small=[];world.forEach(f=>{const c=code(f);if(c&&been(c)&&path.area(f)<9)small.push([c,path.centroid(f)])});Object.keys(DOT).forEach(c=>been(c)&&small.push([c,proj(DOT[c])]));
  g.select('.D').selectAll('circle').data(small,d=>d[0]).join('circle').attr('class','c v').style('--k',d=>`var(--${BY[d[0]][2]})`).attr('cx',d=>d[1][0]).attr('cy',d=>d[1][1]).on('click',(e,d)=>choose(d[0])).on('pointerenter',(e,d)=>{if(e.pointerType!='mouse')return;hov=d[0];tip()}).on('pointerleave',()=>{hov=null;tip()});
  g.select('.A').selectAll('path').data(routes(),d=>d.id).join('path').attr('d',d=>arc(d.a,d.b)).attr('stroke-width',d=>1+Math.min(2.4,Math.log2(d.n)*.5));
  const cnt={};shown().forEach(f=>[f[1],f[2]].forEach(c=>cnt[c]=(cnt[c]||0)+1));
  pts=Object.keys(cnt).sort((a,b)=>cnt[b]-cnt[a]).map(c=>{const p=xy(c);return{c,x:p[0],y:p[1],r:(2.6+Math.min(3.4,Math.sqrt(cnt[c])*.45))*(W<600?.62:1),name:AIRPORTS[c][0].split(',')[0]}});
  g.select('.P').selectAll('circle').data(pts,d=>d.c).join('circle').attr('class','p').attr('cx',d=>d.x).attr('cy',d=>d.y);
  outline();mark();scale(d3.zoomTransform($('svg')));
}
function mark(){if(!mapReady)return;const id=sel!=null?[FLIGHTS[sel][1],FLIGHTS[sel][2]].sort().join('-'):'';
  g.select('.A').classed('dim',!!id).selectAll('path').attr('class',d=>'a'+(d.id==id?' on':''));g.select('.P').selectAll('circle').classed('on',d=>id.split('-').includes(d.c));}
const go=(x0,y0,x1,y1,max=14,an=true,min=km)=>{const s=Math.max(min,Math.min(max,.84/Math.max((x1-x0)/W,(y1-y0)/H))),t=hold(d3.zoomIdentity.translate(W/2-s*(x0+x1)/2,H/2-s*(y0+y1)/2).scale(s));(an&&!matchMedia('(prefers-reduced-motion:reduce)').matches?svg.transition().duration(600):svg).call(zoom.transform,t)};
function fit(an,cs){if(!mapReady)return;if(!cs)return go(B[0][0],B[0][1],B[1][0],B[1][1],km,an);const p=cs.map(xy);go(d3.min(p,d=>d[0]),d3.min(p,d=>d[1])-8,d3.max(p,d=>d[0]),d3.max(p,d=>d[1]),9,an)}
/* подпись на карте: выбранная страна остаётся, пока не нажать на неё ещё раз или на другую */
let hov=null;
const code=f=>f.id!=null?NUM[f.id]:f.properties.name=='Kosovo'?'xk':null;
const about=c=>BY[c][1]+(status(c)=='yes'&&years(c)?': '+years(c):'');
const tip=()=>{const c=pick||(sel==null?hov:null);$('tip').textContent=c?about(c):sel!=null?`${name(FLIGHTS[sel][1])} → ${name(FLIGHTS[sel][2])}, ${nf(FLIGHTS[sel][3])} км`:''};
const outline=f=>{f=pick?world.find(x=>code(x)==pick):f;g.select('.O').attr('d',f?path(f):null)};
const choose=c=>{if(!c)return;pick=pick==c?null:c;hov=null;outline();tip()};
$('tip').onclick=()=>pick&&open_(pick);
const flightsOn=on=>{air=on;$('map').classList.toggle('noair',!on);$('ar').setAttribute('aria-pressed',!on)};
$('ar').onclick=()=>flightsOn(!air);
const name=c=>AIRPORTS[c][0];
$('zi').onclick=()=>mapReady&&svg.transition().duration(250).call(zoom.scaleBy,1.7);$('zo').onclick=()=>mapReady&&svg.transition().duration(250).call(zoom.scaleBy,1/1.7);
/* карта на весь экран: годы сверху, карта под ними */
let fy_=0;const HB=VIEW&&top===self; // на сайте кнопка «Назад» телефона тоже сворачивает карту
function setFull(on){if(on==full)return;full=on;if(on)fy_=scrollY;document.documentElement.classList.toggle('full',on);
  $('fs').setAttribute('aria-expanded',on);$('fs').setAttribute('aria-label',on?'Свернуть карту':'Карта на весь экран');if(!on)scrollTo({top:fy_,behavior:'instant'});yArr()}
const unfull=()=>HB&&history.state?.full?history.back():setFull(false);
$('fs').onclick=()=>{if(full)return unfull();if(HB)history.pushState({full:1},'');setFull(true)};
addEventListener('popstate',()=>{if($('dlg').open)$('dlg').close();setFull(!!history.state?.full)});addEventListener('keydown',e=>{if(e.key=='Escape'&&full&&!$('dlg').open)unfull()});
if(HB&&history.state?.full)history.replaceState(null,'');
// Заморские территории Франции и Норвегии на карте отдельно от самих стран
function split(f){const O={250:['gf','gp','mq','re','yt'],578:['sj']}[f.id];if(!O)return[f];const m={},main=[];
  f.geometry.coordinates.forEach(p=>{const c=d3.geoCentroid({type:'Polygon',coordinates:p}),o=O.find(o=>d3.geoDistance(c,DOT[o])<(o=='sj'?.2:.05));o?(m[o]??=[]).push(p):main.push(p)});
  const mk=(id,c)=>({type:'Feature',id,properties:{},geometry:{type:'MultiPolygon',coordinates:c}});return[mk(f.id,main),...Object.keys(m).map(o=>mk(BY[o][4],m[o]))]}
(async()=>{try{
  const r=await fetch('world.json'),rd=r.body.getReader(),ch=[];let n=0;for(;;){const{done,value}=await rd.read();if(done)break;ch.push(value);n+=value.length;$('wait').textContent=`Загружаю карту: ${Math.round(n/1024)} КБ`}
  const t=JSON.parse(await new Blob(ch).text());world=topojson.feature(t,t.objects.countries).features.filter(f=>f.id!='010').flatMap(split);
  initMap();mapReady=true;$('wait').remove();drawMap();setHome();
  let w=W,h=H;const ro=new ResizeObserver(()=>{const el=$('svg');if(Math.abs(el.clientWidth-w)<2&&Math.abs(el.clientHeight-h)<2)return;w=el.clientWidth;h=el.clientHeight;initMap();drawMap();setHome();if(sel!=null)fit(false,[FLIGHTS[sel][1],FLIGHTS[sel][2]])});ro.observe($('svg'));
}catch(e){console.error(e);$('wait')&&($('wait').textContent='Карта не загрузилась. Обновите страницу.')}})();

/* ---------- где был ---------- */
function drawBeen(){
  const l=COUNTRIES.filter(c=>been(c[0]));
  $('h2v').textContent=year=='all'?'Где и когда я был':'Где я был в '+year+' году';
  const last=c=>trips(c).filter(t=>!t.tr&&(year=='all'||inYear(t,+year))).map(t=>t.b||t.a).sort().pop()||'';
  $('vl').innerHTML=l.sort((a,b)=>last(b[0])<last(a[0])?-1:1).map(c=>{const tt=trips(c[0]).filter(t=>!t.tr&&(year=='all'||inYear(t,+year)));
    const full=tt.every(t=>t.a.length>4),r=tt.slice().reverse(),cut=year=='all'?2:9;
    const s=!tt.length?'дата не указана':full&&tt.length<=cut?r.map((t,i)=>{const n=r[i+1];return fmt(t.a,t.b,i<r.length-1&&t.a.length==10&&r[i+1].a.length==10&&t.a.slice(0,4)==n.a.slice(0,4)&&(t.b||t.a).slice(0,4)==t.a.slice(0,4))}).join(', ')+(tt.length==1&&tt[0].how?', '+tt[0].how:''):years(c[0])+(full?` (${tt.length} ${pl(tt.length,'поездка','поездки','поездок')})`:'');
    return`<li><button data-c="${c[0]}">${flag(c[0])}<b>${c[1]}</b><small>${esc(s).replace(/ \(/,', (').split(', ').map((x,i,l)=>`<span>${x}${i<l.length-1&&!l[i+1].startsWith('(')?',':''}</span>`).join(' ')}</small></button></li>`}).join('')||'<li>В этом году поездок не отмечено.</li>';
}

/* сворачивание разделов и частей света: при открытии страницы всё свёрнуто */
const OP=new Set;
document.querySelectorAll('.fb').forEach(b=>b.onclick=()=>{const e=$(b.getAttribute('aria-controls'));e.hidden=!e.hidden;b.setAttribute('aria-expanded',!e.hidden)});
const CH='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 9l7 7 7-7"/></svg>';

/* ---------- самые длинные ---------- */
const hrs=km=>{const m=Math.round((km/850+.5)*12)*5;return`≈ ${Math.floor(m/60)}:${String(m%60).padStart(2,'0')} ч`}; // 850 км/ч + взлёт и посадка
function drawLong(){
  const m=new Map;FLIGHTS.forEach((f,i)=>{if(year!='all'&&!f[0].startsWith(year))return;const k=[f[1],f[2]].map(c=>AIRPORTS[c][0].split(',')[0]).sort().join('|');
    const o=m.get(k);o?o.d.push(f[0]):m.set(k,{i,f,d:[f[0]]})});
  const l=[...m.values()].sort((a,b)=>b.f[3]-a.f[3]).slice(0,10),mx=l[0]?.f[3]||1,c=k=>name(k).split(',')[0];
  $('long').hidden=!l.length;
  $('lg').innerHTML=l.map((o,n)=>{const f=o.f,ds=year=='all'?[...new Set(o.d.map(d=>d.slice(0,4)))].join(', '):o.d.map(d=>fmt(d,'',1)).join(', ');
    return`<li><button data-l="${o.i}"${sel===o.i?' class="on"':''}><span class="n">${n+1}</span><b>${c(f[1])} - ${c(f[2])}<small>${ds}${o.d.length>1?', '+o.d.length+' '+pl(o.d.length,'рейс','рейса','рейсов'):''}</small></b><i style="width:${f[3]/mx*100}%"></i><span class="k">${nf(f[3])} км</span><span class="t">${hrs(f[3])}</span></button></li>`}).join('');
}
$('lg').onclick=e=>{const b=e.target.closest('[data-l]');if(!b)return;const i=+b.dataset.l;sel=sel===i?null:i;$('lg').querySelectorAll('button').forEach(x=>x.classList.toggle('on',+x.dataset.l===sel));$('fl').querySelectorAll('.fr').forEach(x=>x.classList.toggle('on',+x.dataset.i===sel));if(sel!=null){pick=null;flightsOn(true)}if(mapReady)outline();mark();tip();if(sel!=null){fit(true,[FLIGHTS[i][1],FLIGHTS[i][2]]);$('map').scrollIntoView({behavior:'smooth',block:'nearest'})}else goHome()};

/* ---------- перелёты ---------- */
const openY=new Set;
// поездки без самолёта: автомобиль, автобус, паром или страна, куда в эти даты не было рейса
const cof=k=>AIRPORTS[k][1];
function slot(m){ // дата известна до месяца: ставим внутрь самой долгой зарубежной остановки этого месяца
  let best=null,len=-1;FLIGHTS.forEach((f,i)=>{const n=FLIGHTS[i+1];if(!n||['ru','il'].includes(cof(f[2]))||f[0].slice(0,7)>m||n[0].slice(0,7)<m)return;
    const d=new Date(n[0])-new Date(f[0]);if(d>len&&d<6e9){len=d;best=f[0]+'z'}});return best||m+'-99'}
function ground(){
  const o=[];COUNTRIES.forEach(([c,n])=>{if(status(c)!='yes')return;trips(c).forEach(t=>{if(t.tr)return;
    const pre=t.a.length==10?new Date(+new Date(t.a)-864e5).toISOString().slice(0,10):t.a,on=d=>t.b?d>=pre&&d<=t.b:d.startsWith(t.a)||d==pre,air=FLIGHTS.some(f=>on(f[0])&&(cof(f[1])==c||cof(f[2])==c));
    if(t.how?t.how=='самолёт'&&air:air)return;o.push({c,n,t,key:t.a.length==7?slot(t.a):t.a.length==4?t.a+'-00':t.a+'a'})})});
  return o.filter(x=>x.t.how||!o.some(z=>z!=x&&z.c==x.c&&z.t.how&&z.t.a.slice(0,7)==x.t.a.slice(0,7)))}
function drawFlights(){
  const q=$('q').value.trim().toLowerCase(),hit=f=>!q||[name(f[1]),name(f[2]),f[1],f[2],f[4],f[5],f[5].replace(' ',''),f[6],BY[AIRPORTS[f[1]][1]][1],BY[AIRPORTS[f[2]][1]][1]].join(' ').toLowerCase().includes(q);
  const G={},T={};FLIGHTS.forEach((f,i)=>{const y=f[0].slice(0,4);if((year=='all'||y==year)&&hit(f))(G[y]??=[]).push(i)});
  ground().forEach(x=>{const y=x.t.a.slice(0,4);if((year=='all'||y==year)&&(!q||[x.n,x.t.how,x.t.note].join(' ').toLowerCase().includes(q))){G[y]??=[];(T[y]??=[]).push(x)}});
  const sum=l=>l.reduce((s,i)=>s+FLIGHTS[i][3],0),mx=Math.max(1,...Object.values(G).map(sum));
  const fr=i=>{const f=FLIGHTS[i];return`<button class="fr${sel==i?' on':''}" data-i="${i}"><span class="d">${f[0].slice(8)}.${f[0].slice(5,7)}</span><span class="r">${name(f[1])} → ${name(f[2])}${f[7]?`<em>${esc(f[7])}</em>`:''}</span><span class="al">${esc([f[4],f[5],f[6]].filter(Boolean).join(', '))}</span><span class="k">${nf(f[3])} км</span></button>`};
  const gr=x=>`<button class="fr g" data-c="${x.c}"><span class="d">${x.t.a.length==4?'':x.t.a.length==7?x.t.a.slice(5)+'.'+x.t.a.slice(0,4):fmt(x.t.a,x.t.b,1)}</span><span class="r">${flag(x.c)}${x.n}${x.t.note?`<em>${esc(x.t.note)}</em>`:''}</span><span class="al">${esc(x.t.how||'без перелёта')}</span><span class="k"></span></button>`;
  const head=y=>{const n=G[y].length,c=countries(y),w=fresh(y);return`${n} ${pl(n,'рейс','рейса','рейсов')}, ${nf(sum(G[y]))} км`+(q?'':`<small>${c} ${pl(c,'страна','страны','стран')}${w?`, <b>+${w} ${pl(w,'новая','новые','новых')}</b>`:''}</small>`)};
  $('fl').innerHTML=Object.keys(G).sort().reverse().map(y=>`<details data-d="${y}" ${q||year!='all'||openY.has(y)?'open':''}><summary><strong>${y}</strong><i style="width:${Math.max(2,sum(G[y])/mx*100)}%"></i><span>${head(y)}</span></summary>`+
   [...G[y].map((i,n)=>[FLIGHTS[i][0],n,fr(i)]),...(T[y]||[]).map((x,n)=>[x.key,1e3+n,gr(x)])].sort((p,r)=>p[0]<r[0]?1:p[0]>r[0]?-1:r[1]-p[1]).map(x=>x[2]).join('')+'</details>').join('')||'<p>Ничего не нашлось.</p>';
}
$('q').oninput=drawFlights;
$('fl').addEventListener('toggle',e=>{const y=e.target.dataset?.d;if(y&&year=='all'&&!$('q').value)e.target.open?openY.add(y):openY.delete(y)},true);
$('fl').onclick=e=>{const g=e.target.closest('[data-c]');if(g)return open_(g.dataset.c);const b=e.target.closest('[data-i]');if(!b)return;sel=sel==b.dataset.i?null:+b.dataset.i;$('fl').querySelectorAll('.fr').forEach(x=>x.classList.toggle('on',+x.dataset.i===sel));if(sel!=null){pick=null;flightsOn(true)}if(mapReady)outline();mark();tip();if(sel!=null){fit(true,[FLIGHTS[sel][1],FLIGHTS[sel][2]]);$('map').scrollIntoView({behavior:'smooth',block:'nearest'})}else goHome()};

/* ---------- страны ---------- */
function drawList(){
  const Y=COUNTRIES.filter(c=>status(c[0])=='yes'),st1=Y.filter(c=>c[3]).length,st0=Y.length-st1;$('tot').textContent=Y.length;
  $('tos').textContent=`Из них стран:\u00a0${st1}, территорий:\u00a0${st0}`;
  const q=$('cq').value.trim().toLowerCase(),shut=p=>!q&&!OP.has(p); // при поиске всё открыто
  $('cl').style.minHeight=q?'100vh':''; // чтобы поле поиска не уезжало
  $('cl').innerHTML=Object.entries(PART).map(([p,n])=>{
    const all=COUNTRIES.filter(c=>c[2]==p),s=all.filter(c=>(!q||c[1].toLowerCase().includes(q))&&(filt=='all'||(filt=='yes')==(status(c[0])=='yes')));if(!s.length)return'';
    const it=l=>`<div class="cg">${l.map(c=>{const st=status(c[0]);const y0=st=='yes';if(VIEW)return`<div class="ci ${y0?'v':''}"><button class="x" ${y0?`data-c="${c[0]}"`:'disabled'}><span class="fw">${flag(c[0])}</span><span>${c[1]}${y0?`<small>${esc(years(c[0]))}</small>`:''}</span></button></div>`;const y=st=='yes';return`<div class="ci ${y?'v':''}"><button class="x" data-x="${c[0]}" role="checkbox" aria-checked="${y}"><span class="fw">${flag(c[0])}</span><span>${c[1]}${y?`<small>${esc(years(c[0]))}</small>`:''}</span></button>${y?`<button class="d" data-c="${c[0]}" aria-label="Даты: ${c[1]}" title="Даты поездок"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6.5h16V20H4zM4 10.5h16M8 4v4M16 4v4M12 13v4.5M9.75 15.25h4.5"/></svg></button>`:''}</div>`}).join('')}</div>`;
    const a=s.filter(c=>c[3]),b=s.filter(c=>!c[3]);
    return`<div class="co" style="--k:var(--${p})"><header data-p="${p}"><h3><button class="pb" aria-expanded="${!shut(p)}">${n}${CH}</button></h3><span>${all.filter(c=>status(c[0])=='yes').length} из ${all.length}</span></header>${shut(p)?'':(a.length?it(a):'')+(b.length?'<h4>Территории и особые регионы</h4>'+it(b):'')}</div>`}).join('')||'<p>Ничего не нашлось.</p>';
}
$('cq').oninput=drawList;
document.querySelector('.tb').onclick=e=>{const b=e.target.closest('[data-f]');if(!b)return;filt=b.dataset.f;document.querySelectorAll('[data-f]').forEach(x=>x.setAttribute('aria-pressed',x==b));drawList()};
$('cl').onclick=$('vl').onclick=e=>{const h=e.target.closest('[data-p]');if(h){const k=h.dataset.p;OP.delete(k)||OP.add(k);drawList();document.querySelector(`[data-p="${h.dataset.p}"] .pb`)?.focus({preventScroll:true});return}
  const x=e.target.closest('[data-x]'),c=e.target.closest('[data-c]');
  if(x){const id=x.dataset.x;change(id,{...edits[id],status:status(id)=='yes'?(TRANSIT[id]&&!STAYS[id]?'transit':'no'):'yes'});document.querySelector(`[data-x="${id}"]`)?.focus({preventScroll:true})}else if(c)open_(c.dataset.c)};

/* ---------- окно страны ---------- */
$('fy').innerHTML='<option value="">Год</option>'+Array.from({length:new Date().getFullYear()-1981},(_,i)=>`<option>${new Date().getFullYear()-i}</option>`).join('');
$('fm').innerHTML='<option value="">Месяц, если помню</option>'+MN.map((m,i)=>`<option value="${String(i+1).padStart(2,'0')}">${m}</option>`).join('');
function open_(c){if(VIEW&&matchMedia('(max-width:640px),(pointer:coarse) and (max-height:500px)').matches)return; // на телефоне карточка страны не открывается
  cur=c;drawDlg();if(!$('dlg').open)$('dlg').showModal()}
function drawDlg(){
  const c=cur,s=status(c),tt=trips(c).reverse(),left=FLIGHTS.map((f,i)=>i).filter(i=>AIRPORTS[FLIGHTS[i][1]][1]==c||AIRPORTS[FLIGHTS[i][2]][1]==c),all=left.length;
  $('dn').innerHTML=flag(c)+BY[c][1];$('ds').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.s=='yes')==(s=='yes')));
  const take=t=>{const pre=t.a.length==10?new Date(+new Date(t.a)-864e5).toISOString().slice(0,10):t.a,on=d=>t.b?d>=pre&&d<=t.b:d.startsWith(t.a)||d==pre,g=left.filter(i=>on(FLIGHTS[i][0]));g.forEach(i=>left.splice(left.indexOf(i),1));return g};
  const line=i=>{const f=FLIGHTS[i];return`<li><span>${f[0].slice(8)}.${f[0].slice(5,7)}</span><span>${name(f[1])} → ${name(f[2])}<small>${esc([f[4],f[5]].filter(Boolean).join(', '))}</small></span></li>`};
  const got=new Map;tt.filter(t=>t.v).forEach(t=>got.set(t,take(t)));tt.filter(t=>!t.v).forEach(t=>got.set(t,take(t)));
  const n=tt.filter(t=>!t.tr&&t.a.length>4).length,p=tt.filter(t=>t.tr).length;
  $('di').textContent=[n?n+' '+pl(n,'поездка','поездки','поездок'):'',p?p+' '+pl(p,'пересадка','пересадки','пересадок'):'',all?all+' '+pl(all,'рейс','рейса','рейсов'):''].filter(Boolean).join(', ')+(p&&!VIEW?'. Нажмите «Пересадка», чтобы засчитать остановку.':'');
  $('dt').innerHTML=tt.map(t=>{const g=got.get(t),yr=t.a.length==4&&t.v,fl=g.length?`<ul>${g.slice().reverse().map(line).join('')}</ul>`:'';
    if(yr)return`<li class="tp"><details><summary><b>${t.a}</b><span>${g.length} ${pl(g.length,'рейс','рейса','рейсов')}</span></summary>${fl}</details></li>`;
    return`<li class="tp${t.tr?' off':''}"><div><b>${esc(fmt(t.a,t.b))}</b><small>${esc([t.how,t.note].filter(Boolean).join(', '))}</small>${VIEW?(t.tr?'<small>пересадка</small>':''):t.v?`<button class="tg" data-v="${t.a}" role="switch" aria-checked="${!t.tr}">${t.tr?'Пересадка':'Был'}</button>`:`<button class="rm" data-r="${t.i}">Убрать</button>`}</div>${fl}</li>`}).join('')+
    (left.length?`<li class="tp"><div><b>Другие рейсы</b></div><ul>${left.slice().reverse().map(line).join('')}</ul></li>`:'')||'<li class="tp">Поездок пока не записано.</li>'}
$('dc').onclick=()=>$('dlg').close();$('dlg').onclick=e=>{if(e.target==$('dlg'))$('dlg').close()};
$('ds').onclick=e=>{const s=e.target.dataset.s;if(s)change(cur,{...edits[cur],status:s})};
$('dt').onclick=e=>{const v=e.target.dataset.v,r=e.target.dataset.r;
  if(v){const t=trips(cur).find(t=>t.v&&t.a==v),on=t.tr,o=edits[cur]||{},vis={...o.vis,[v]:on},any=on||trips(cur).some(x=>x!=t&&!x.tr&&!(x.v&&x.a==v));change(cur,{...o,vis,status:any?'yes':'transit'});document.querySelector(`[data-v="${v}"]`)?.focus({preventScroll:true});return}
  if(r!=null)change(cur,{...edits[cur],trips:edits[cur].trips.filter((_,i)=>i!=r)})};
$('df').onsubmit=e=>{e.preventDefault();const y=$('fy').value;if(!y){$('fy').focus();return}
  const t={date:y+($('fm').value?'-'+$('fm').value:''),how:$('fh').value,note:$('fn').value.trim()};change(cur,{...edits[cur],status:'yes',trips:[...(edits[cur]?.trips||[]),t]});$('df').reset()};

/* ---------- сохранение ---------- */
const say=s=>$('save').textContent=s;
const pend={};let ro_=false;
function change(c,v){
  if(VIEW)return;
  if(ro_)return say('Менять отметки может только владелец страницы.');
  const old=edits[c];edits[c]=JSON.parse(JSON.stringify({status:v.status||status(c),trips:v.trips||[],...(v.vis?{vis:v.vis}:{})}));render();if($('dlg').open)drawDlg();
  if(!db){try{localStorage.setItem(LS,JSON.stringify(edits));say(dbTried?'Сохранено только в этом браузере.':'')}catch{say('Не удалось сохранить.')}return}
  say('Сохраняю');pend[c]=(pend[c]||Promise.resolve()).then(()=>db.doc('countries/'+c).set(edits[c])).then(()=>say('Сохранено')).catch(()=>{if(old)edits[c]=old;else delete edits[c];render();if($('dlg').open)drawDlg();say('Не сохранилось. Проверьте связь и попробуйте ещё раз.')});
}
let dbTried=false;
(async()=>{
  if(VIEW)return;
  try{edits=JSON.parse(localStorage.getItem(LS))||{};if(Object.keys(edits).length)render()}catch{}
  const local=edits;
  try{const u=await window.claude?.use('user');if(u&&(await u.canEdit())===false)ro_=true;db=await window.claude?.use('db')||null}catch{db=null}
  dbTried=true;if(!db)return;
  if(!ro_)Object.keys(local).forEach(c=>db.doc('countries/'+c).set(local[c]).catch(()=>{}));try{localStorage.removeItem(LS)}catch{}
  db.collection('countries').onSnapshot(s=>{const n={};s.docs.forEach(d=>{if(BY[d.id]){const v=d.data();n[d.id]={status:v.status,trips:(v.trips||[]).filter(t=>/^\d{4}(-\d\d){0,2}$/.test(t.date)),...(v.vis&&typeof v.vis=='object'?{vis:v.vis}:{})}}});edits=n;render();if($('dlg').open)drawDlg()},()=>say('Не удалось загрузить отметки.'));
})();

function render(){top_();drawBeen();drawLong();drawFlights();drawList();drawMap();tip()}
const h=window.claude?.hot;h?.snapshot?.(()=>({year,filt,q:$('q').value,cq:$('cq').value,cur:$('dlg').open?cur:null,f:['fy','fm','fh','fn'].map(i=>$(i).value)}));
const boot=d=>{if(d?.year){year=d.year;filt=d.filt||'all';$('q').value=d.q||'';$('cq').value=d.cq||'';document.querySelectorAll('[data-f]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.f==filt));if(d.cur){open_(d.cur);d.f?.forEach((v,i)=>$(['fy','fm','fh','fn'][i]).value=v)}}render()};
h?.ready?h.ready(boot):boot(h?.data);
}
