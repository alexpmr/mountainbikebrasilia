(function(){
function hav(a,b){var R=6371000,r=Math.PI/180,dl=(b[0]-a[0])*r,dn=(b[1]-a[1])*r,x=Math.sin(dl/2)*Math.sin(dl/2)+Math.cos(a[0]*r)*Math.cos(b[0]*r)*Math.sin(dn/2)*Math.sin(dn/2);return 2*R*Math.asin(Math.sqrt(x))}
function load(el){var url=el.getAttribute('data-gpx');
fetch(url).then(function(r){if(!r.ok)throw 0;return r.text()}).then(function(t){
var x=new DOMParser().parseFromString(t,'application/xml');var pts=[].slice.call(x.getElementsByTagName('trkpt'));if(!pts.length)pts=[].slice.call(x.getElementsByTagName('rtept'));
if(!pts.length){el.style.display='none';return}
var pp=pts.map(function(p){var e=p.getElementsByTagName('ele')[0];return[parseFloat(p.getAttribute('lat')),parseFloat(p.getAttribute('lon')),e?parseFloat(e.textContent):null]});
var step=Math.max(1,Math.floor(pp.length/2500));var s=pp.filter(function(_,i){return i%step===0||i===pp.length-1});
var map=L.map(el.querySelector('.map'));L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap',maxZoom:18}).addTo(map);
var line=L.polyline(s.map(function(p){return[p[0],p[1]]}),{color:'#e6a800',weight:4}).addTo(map);map.fitBounds(line.getBounds(),{padding:[20,20]});
L.circleMarker([s[0][0],s[0][1]],{radius:6,color:'#080',fillOpacity:1}).addTo(map).bindTooltip('Início');L.circleMarker([s[s.length-1][0],s[s.length-1][1]],{radius:6,color:'#c00',fillOpacity:1}).addTo(map).bindTooltip('Fim');
var dist=0,cum=[0];for(var i=1;i<s.length;i++){dist+=hav(s[i-1],s[i]);cum.push(dist)}
var el2=s.filter(function(p){return p[2]!=null}),st='Distância: '+(dist/1000).toFixed(1).replace('.',',')+' km';
if(el2.length>2){var up=0,dn=0,mn=1e9,mx=-1e9,last=el2[0][2];el2.forEach(function(p){var e=p[2];mn=Math.min(mn,e);mx=Math.max(mx,e);var df=e-last;if(Math.abs(df)>=3){if(df>0)up+=df;else dn-=df;last=e}});
st+=' · Subida: '+Math.round(up)+' m · Descida: '+Math.round(dn)+' m · Altitude: '+Math.round(mn)+'–'+Math.round(mx)+' m';
var W=800,H=160,rg=Math.max(1,mx-mn),path='M0,'+H;s.forEach(function(p,i){if(p[2]==null)return;path+=' L'+(cum[i]/dist*W).toFixed(1)+','+(H-(p[2]-mn)/rg*(H-14)-4).toFixed(1)});path+=' L'+W+','+H+' Z';
el.querySelector('.elev').innerHTML='<svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none"><path d="'+path+'" fill="#ffe680" stroke="#e6a800" stroke-width="1.5"/></svg>';}
el.querySelector('.stats').textContent=st;
}).catch(function(){el.style.display='none'});}
[].forEach.call(document.querySelectorAll('.gpxmap'),load);
})();
