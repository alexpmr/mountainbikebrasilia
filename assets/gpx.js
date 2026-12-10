/* Tracklog GPX: mapa com rota e waypoints, perfil de elevação interativo e estatísticas (estilo Wikiloc).
   Usado na página de cada trilha (.gpxmap[data-gpx]) e no mapa de /tracklogs/ (window.MTBGPX). */
(function(){
var G=window.MTBGPX={};
var R=Math.PI/180;
function hav(a,b){var dl=(b[0]-a[0])*R,dn=(b[1]-a[1])*R,x=Math.sin(dl/2)*Math.sin(dl/2)+Math.cos(a[0]*R)*Math.cos(b[0]*R)*Math.sin(dn/2)*Math.sin(dn/2);return 12742000*Math.asin(Math.sqrt(x))}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function km(m){return (m/1000).toFixed(m<10000?2:1).replace('.',',')+' km'}
function mt(v){return Math.round(v).toLocaleString('pt-BR')+' m'}
function txt(n,tag){var e=n.getElementsByTagName(tag)[0];return e?e.textContent.trim():''}
var cache={};
G.load=function(url){if(!cache[url])cache[url]=fetch(url).then(function(r){if(!r.ok)throw 0;return r.text()}).then(G.parse);return cache[url]};
G.parse=function(t){
 var x=new DOMParser().parseFromString(t,'application/xml'),pts=[].slice.call(x.getElementsByTagName('trkpt'));
 if(!pts.length)pts=[].slice.call(x.getElementsByTagName('rtept'));
 var p=pts.map(function(q){var e=q.getElementsByTagName('ele')[0],v=e?parseFloat(e.textContent):NaN;return[+q.getAttribute('lat'),+q.getAttribute('lon'),isFinite(v)?v:null]});
 var st=Math.max(1,Math.floor(p.length/3000));p=p.filter(function(_,i){return i%st===0||i===p.length-1});
 var cum=[0],d=0;for(var i=1;i<p.length;i++){d+=hav(p[i-1],p[i]);cum.push(d)}
 var withE=p.filter(function(q){return q[2]!=null}).length>p.length*.5,up=0,dn=0,mn=Infinity,mx=-Infinity;
 if(withE){var last=null;for(i=0;i<p.length;i++){var e=p[i][2];if(e==null){p[i][2]=last;continue}mn=Math.min(mn,e);mx=Math.max(mx,e);if(last==null)last=e;var df=e-last;if(Math.abs(df)>=3){if(df>0)up+=df;else dn-=df;last=e}}
  for(i=0;i<p.length&&p[i][2]==null;i++);var f=p[i]?p[i][2]:0;for(var j=0;j<i;j++)p[j][2]=f}
 var w=[].slice.call(x.getElementsByTagName('wpt')).map(function(q){
  var n=txt(q,'name'),ds=txt(q,'desc')||txt(q,'cmt');if(ds===n||/^\d{1,2}[-\/]\w{2,3}[-\/]\d{2,4}/.test(ds))ds='';
  var o={lat:+q.getAttribute('lat'),lon:+q.getAttribute('lon'),name:n,desc:ds,sym:txt(q,'sym'),i:-1},best=1e9;
  for(var k=0;k<p.length;k++){var dd=Math.abs(p[k][0]-o.lat)+Math.abs(p[k][1]-o.lon);if(dd<best){best=dd;o.i=k}}
  if(o.i>=0&&hav(p[o.i],[o.lat,o.lon])>400)o.i=-1;return o});
 var tipo='';if(p.length>2){var se=hav(p[0],p[p.length-1]);
  if(se<300){var cell={},h=Math.floor(p.length/2),hit=0,n2=0;for(i=0;i<h;i++)cell[Math.round(p[i][0]/.0004)+','+Math.round(p[i][1]/.0004)]=1;
   for(i=h;i<p.length;i++){n2++;var a=Math.round(p[i][0]/.0004),b=Math.round(p[i][1]/.0004),ok=0;for(var u=-1;u<2&&!ok;u++)for(var v=-1;v<2;v++)if(cell[(a+u)+','+(b+v)]){ok=1;break}hit+=ok}
   tipo=hit/n2>.7?'Ida e volta':'Circular'}else tipo='Só ida'}
 return{p:p,cum:cum,dist:d,ele:withE,up:up,dn:dn,mn:mn,mx:mx,w:w,tipo:tipo}};
G.stats=function(d){
 var r=[['Distância',km(d.dist)],['Tipo de trilha',d.tipo||'–']];
 if(d.ele)r.push(['Ganho de elevação',mt(d.up)],['Perda de elevação',mt(d.dn)],['Altitude máxima',mt(d.mx)],['Altitude mínima',mt(d.mn)]);
 r.push(['Waypoints',d.w.length?String(d.w.length):'nenhum']);
 return '<h4>Estatísticas da trilha</h4><dl>'+r.map(function(x){return'<div><dt>'+x[0]+'</dt><dd>'+x[1]+'</dd></div>'}).join('')+'</dl>'+(d.ele?'':'<p class="noele">Este tracklog não tem dados de elevação.</p>')};
function wIcon(){return L.divIcon({className:'wpi',html:'<span></span>',iconSize:[18,24],iconAnchor:[9,23],popupAnchor:[0,-20]})}
/* desenha rota, início/fim e waypoints numa camada; devolve {layer, hover(i), bounds} */
G.draw=function(map,d,opt){opt=opt||{};var g=L.layerGroup().addTo(map),ll=d.p.map(function(q){return[q[0],q[1]]});
 var line=L.polyline(ll,{color:opt.color||'#e8590c',weight:5,opacity:.95}).addTo(g);
 L.polyline(ll,{color:'#000',weight:16,opacity:0}).addTo(g).on('mousemove',function(e){if(opt.onTrack){var b=0,bd=1e9;for(var i=0;i<ll.length;i++){var dd=Math.abs(ll[i][0]-e.latlng.lat)+Math.abs(ll[i][1]-e.latlng.lng);if(dd<bd){bd=dd;b=i}}opt.onTrack(b)}}).on('mouseout',function(){if(opt.onTrack)opt.onTrack(-1)});
 L.circleMarker(ll[0],{radius:7,color:'#fff',weight:2,fillColor:'#2b8a3e',fillOpacity:1}).addTo(g).bindTooltip('Início');
 L.circleMarker(ll[ll.length-1],{radius:7,color:'#fff',weight:2,fillColor:'#c92a2a',fillOpacity:1}).addTo(g).bindTooltip('Fim');
 var many=d.w.length>150,ren=many?L.canvas():null;
 d.w.forEach(function(w){var pop='<strong>'+esc(w.name||'Waypoint')+'</strong>'+(w.desc?'<br>'+esc(w.desc):'')+(w.i>=0?'<br><small>'+km(d.cum[w.i])+(d.ele?' · '+mt(d.p[w.i][2]):'')+'</small>':'');
  (many?L.circleMarker([w.lat,w.lon],{renderer:ren,radius:4,color:'#000',weight:1,fillColor:'#ffd43b',fillOpacity:1}):L.marker([w.lat,w.lon],{icon:wIcon(),title:w.name})).addTo(g).bindPopup(pop)});
 var hm=L.circleMarker(ll[0],{radius:7,color:'#000',weight:2,fillColor:'#fff',fillOpacity:1,interactive:false});
 return{layer:g,bounds:line.getBounds(),hover:function(i){if(i<0){if(map.hasLayer(hm))map.removeLayer(hm);return}hm.setLatLng(ll[i]);if(!map.hasLayer(hm))hm.addTo(map)},remove:function(){map.removeLayer(g);if(map.hasLayer(hm))map.removeLayer(hm)}}};
/* perfil de elevação em SVG, com waypoints e cursor ligado ao mapa */
G.chart=function(el,d,onHover){
 if(!d.ele){el.innerHTML='';el.hidden=true;return{show:function(){}}}el.hidden=false;
 el.innerHTML='<div class="ech"><svg></svg><span class="emax">'+mt(d.mx)+'</span><span class="emin">'+mt(d.mn)+'</span><span class="edist">'+km(d.dist)+'</span><div class="etip" hidden></div></div>';
 var box=el.querySelector('.ech'),svg=box.querySelector('svg'),tip=box.querySelector('.etip'),W,H=150,T=10,B=6,cur,ns='http://www.w3.org/2000/svg';
 function X(i){return d.cum[i]/d.dist*W}function Y(e){return T+(1-(e-d.mn)/Math.max(1,d.mx-d.mn))*(H-T-B)}
 function draw(){W=box.clientWidth||600;svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('width',W);svg.setAttribute('height',H);
  var s='',i;for(i=0;i<d.p.length;i++)s+=(i?' L':'M')+X(i).toFixed(1)+','+Y(d.p[i][2]).toFixed(1);
  var h='<defs><linearGradient id="eg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9b44a"/><stop offset="1" stop-color="#7a9a5a"/></linearGradient></defs>'+
   '<line x1="0" x2="'+W+'" y1="'+T+'" y2="'+T+'" class="eg"/><line x1="0" x2="'+W+'" y1="'+(H-B)+'" y2="'+(H-B)+'" class="eg"/>'+
   '<path d="'+s+' L'+W+','+H+' L0,'+H+' Z" fill="url(#eg)" opacity=".85"/><path d="'+s+'" fill="none" stroke="#e8590c" stroke-width="2"/>';
  if(d.w.length<=150)d.w.forEach(function(w){if(w.i<0)return;h+='<circle class="ewp" cx="'+X(w.i).toFixed(1)+'" cy="'+Y(d.p[w.i][2]).toFixed(1)+'" r="4"><title>'+esc(w.name)+'</title></circle>'});
  h+='<line class="ecur" y1="0" y2="'+H+'" x1="-9" x2="-9"/><circle class="edot" r="5" cx="-9" cy="-9"/>';svg.innerHTML=h;cur=svg.querySelector('.ecur')}
 function show(i){var dot=svg.querySelector('.edot');if(i<0){cur.setAttribute('x1',-9);cur.setAttribute('x2',-9);dot.setAttribute('cx',-9);tip.hidden=true;return}
  var x=X(i);cur.setAttribute('x1',x);cur.setAttribute('x2',x);dot.setAttribute('cx',x);dot.setAttribute('cy',Y(d.p[i][2]));
  tip.hidden=false;tip.textContent=km(d.cum[i])+' · '+mt(d.p[i][2]);tip.style.left=Math.min(Math.max(x,50),W-50)+'px'}
 function at(cx){var r=svg.getBoundingClientRect(),t=(cx-r.left)/r.width*d.dist,lo=0,hi=d.cum.length-1;while(lo<hi){var m=(lo+hi)>>1;if(d.cum[m]<t)lo=m+1;else hi=m}return lo}
 function mv(cx){var i=at(cx);show(i);if(onHover)onHover(i)}
 svg.addEventListener('mousemove',function(e){mv(e.clientX)});svg.addEventListener('mouseleave',function(){show(-1);if(onHover)onHover(-1)});
 svg.addEventListener('touchmove',function(e){mv(e.touches[0].clientX);e.preventDefault()},{passive:false});svg.addEventListener('touchend',function(){show(-1);if(onHover)onHover(-1)});
 draw();var rt;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(draw,150)});return{show:show}};
G.bases=function(){return{
 'Mapa':L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap',maxZoom:19}),
 'Satélite':L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{attribution:'Imagens © Esri, Maxar, Earthstar Geographics',maxZoom:18}),
 'Relevo':L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap · OpenTopoMap (CC-BY-SA)',maxZoom:17,subdomains:'abc'})}};
/* liga tudo: mapa + perfil + estatísticas */
G.mount=function(map,d,chartEl,statsEl,opt){var c,t=G.draw(map,d,{color:opt&&opt.color,onTrack:function(i){if(c)c.show(i);t.hover(i)}});
 c=G.chart(chartEl,d,function(i){t.hover(i)});if(statsEl)statsEl.innerHTML=G.stats(d);return t};
function page(el){var url=el.getAttribute('data-gpx');G.load(url).then(function(d){
 if(!d.p.length){el.style.display='none';return}
 var map=L.map(el.querySelector('.map'),{scrollWheelZoom:false}),b=G.bases();b['Mapa'].addTo(map);L.control.layers(b,null,{position:'topright'}).addTo(map);
 map.on('click',function(){map.scrollWheelZoom.enable()});map.on('mouseout',function(){map.scrollWheelZoom.disable()});
 var st=el.querySelector('.stats');if(st&&st.tagName==='P'){var nd=document.createElement('div');nd.className='stats';st.parentNode.replaceChild(nd,st);st=nd}
 var t=G.mount(map,d,el.querySelector('.elev'),st);map.fitBounds(t.bounds,{padding:[20,20]})}).catch(function(){el.style.display='none'})}
if(window.L)[].forEach.call(document.querySelectorAll('.gpxmap'),page);
})();
