(function(){
var D=JSON.parse(document.getElementById('tdata').textContent);
var RN={df:'Distrito Federal',go:'Goiás e entorno',br:'Outras regiões',sem:'Sem mapa'};
var norm=function(s){return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'')};
var fmt=function(n){return String(n).replace('.',',')};
function esc(s){return s.replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
var map=L.map('tmap',{scrollWheelZoom:false,zoomControl:true}).setView([-15.78,-47.93],10);
var base={
 'Mapa':L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap',maxZoom:19}),
 'Satélite':L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{attribution:'Imagens © Esri, Maxar, Earthstar Geographics',maxZoom:18}),
 'Relevo':L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap · OpenTopoMap (CC-BY-SA)',maxZoom:17,subdomains:'abc'})};
base['Mapa'].addTo(map);L.control.layers(base,null,{position:'topright'}).addTo(map);
map.on('click',function(){map.scrollWheelZoom.enable()});map.on('mouseout',function(){map.scrollWheelZoom.disable()});
// espalha pontos que partem do mesmo lugar
var seen={};D.forEach(function(t){if(t.lat==null)return;var k=t.lat.toFixed(3)+','+t.lon.toFixed(3),n=seen[k]=(seen[k]||0)+1;t.pl=t.lat;t.pn=t.lon;if(n>1){var a=n*2.4,r=0.0009*Math.ceil(n/6);t.pl+=r*Math.sin(a);t.pn+=r*Math.cos(a)}});
var layer=L.layerGroup().addTo(map),track=null,M={},el=document.getElementById('tgrid');
function pop(t){var st=t.d!=null?'<div class="pst"><span><b>'+fmt(t.d)+'</b> km</span>'+(t.a?'<span><b>'+t.a+'</b> m de subida</span>':'')+'</div>':'';
 return '<div class="pp"><small>'+t.k+' · '+RN[t.r]+'</small><strong>'+esc(t.t)+'</strong>'+st+'<div class="pa"><a class="pb" href="'+t.u+'">Ler relato</a>'+(t.g?'<a class="pb o" href="'+t.g+'" download>Baixar GPX</a>':'')+'</div></div>'}
var pan=document.getElementById('tperfil');
function hidePanel(){if(track){track.remove();track=null}if(pan){pan.hidden=true;pan.innerHTML=''}}
function drawTrack(t){hidePanel();if(!t||!t.g||!window.MTBGPX)return;var cur=t;
 MTBGPX.load(t.g).then(function(d){if(cur!==t||!d.p.length)return;
  if(pan){pan.hidden=false;pan.innerHTML='<div class="tph"><div><small>'+t.k+' · '+RN[t.r]+'</small><h3><a href="'+t.u+'">'+esc(t.t)+'</a></h3></div><div class="tpa"><a class="pb" href="'+t.u+'">Ler relato</a><a class="pb o" href="'+t.g+'" download>Baixar GPX</a><button type="button" class="tpx" aria-label="Fechar">×</button></div></div><div class="tpb"><div class="elev"></div><div class="stats"></div></div>';
   pan.querySelector('.tpx').onclick=hidePanel}
  track=MTBGPX.mount(map,d,pan?pan.querySelector('.elev'):document.createElement('div'),pan?pan.querySelector('.stats'):null,{color:'#d4380d'});
  map.fitBounds(track.bounds,{padding:[30,30],maxZoom:14})}).catch(function(){})}
D.forEach(function(t){if(t.lat==null)return;var m=L.circleMarker([t.pl,t.pn],{radius:7,color:'#000',weight:2,fillColor:'#ffcc00',fillOpacity:1});
 m.bindTooltip(esc(t.t)+(t.d!=null?'<br><span class="tt">'+fmt(t.d)+' km'+(t.a?' · +'+t.a+' m':'')+'</span>':''),{direction:'top',offset:[0,-6]});
 m.bindPopup(pop(t),{minWidth:220,maxWidth:280});m.on('click',function(){drawTrack(t)});m.on('mouseover',function(){m.setStyle({radius:10,fillColor:'#fff'})});m.on('mouseout',function(){m.setStyle({radius:7,fillColor:'#ffcc00'})});
 M[t.id]=m});
var reg='all',q='',via=false;
function vis(t){return(reg==='all'||t.r===reg)&&(!via||t.k==='Cicloviagem')&&(!q||norm(t.t).indexOf(q)>=0)}
function render(){layer.clearLayers();var n=0,html='';
 D.forEach(function(t){if(!vis(t))return;n++;if(M[t.id])layer.addLayer(M[t.id]);
  html+='<article class="tc" data-id="'+t.id+'"><div class="tt1"><span class="ty '+(t.k==='Cicloviagem'?'v':'')+'">'+t.k+'</span><span class="rg">'+RN[t.r]+'</span></div><h3><a href="'+t.u+'">'+esc(t.t)+'</a></h3>'+
  '<div class="tm">'+(t.d!=null?'<span><b>'+fmt(t.d)+'</b> km</span>'+(t.a?'<span><b>+'+t.a+'</b> m</span>':''):'<span class="nm">sem tracklog</span>')+'</div>'+
  '<div class="ta">'+(M[t.id]?'<button type="button" class="vm" data-id="'+t.id+'">Ver no mapa</button>':'')+'<a href="'+t.u+'">Relato</a>'+(t.g?'<a href="'+t.g+'" download>GPX</a>':'')+'</div></article>'});
 el.innerHTML=html||'<p>Nenhuma trilha encontrada com esses filtros.</p>';
 document.getElementById('tcount').textContent=n+(n===1?' trilha':' trilhas')+(reg==='all'&&!q&&!via?'':' encontradas')}
function fitAll(){var ps=[];D.forEach(function(t){if(vis(t)&&t.lat!=null)ps.push([t.pl,t.pn])});if(ps.length)map.fitBounds(ps,{padding:[30,30],maxZoom:13})}
function fitDF(){map.fitBounds([[-16.05,-48.3],[-15.5,-47.3]])}
document.querySelector('.tfilt').addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;[].forEach.call(this.querySelectorAll('button'),function(x){x.classList.remove('on')});b.classList.add('on');reg=b.getAttribute('data-r');render();if(reg==='df')fitDF();else fitAll()});
document.getElementById('onlyviag').addEventListener('change',function(){via=this.checked;render();fitAll()});
document.getElementById('tf').addEventListener('input',function(){q=norm(this.value.trim());render()});
document.getElementById('tfit').onclick=fitDF;document.getElementById('tall').onclick=function(){reg='all';fitAll()};
el.addEventListener('click',function(e){var b=e.target.closest('.vm');if(!b)return;var id=b.getAttribute('data-id'),m=M[id];if(!m)return;document.getElementById('tmap').scrollIntoView({behavior:'smooth',block:'center'});map.flyTo(m.getLatLng(),13,{duration:.8});setTimeout(function(){m.openPopup();var t=D.filter(function(x){return String(x.id)===id})[0];drawTrack(t)},900)});
el.addEventListener('mouseover',function(e){var c=e.target.closest('.tc');if(!c)return;var m=M[c.getAttribute('data-id')];if(m)m.setStyle({radius:11,fillColor:'#fff'})});
el.addEventListener('mouseout',function(e){var c=e.target.closest('.tc');if(!c)return;var m=M[c.getAttribute('data-id')];if(m)m.setStyle({radius:7,fillColor:'#ffcc00'})});
render();fitDF();
})();
