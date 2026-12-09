(function(){
var q=new URLSearchParams(location.search).get('q')||'';var inp=document.getElementById('bq');inp.value=q;var res=document.getElementById('res');
function n(s){return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'')}
if(!q){return}
fetch('/assets/search.json').then(function(r){return r.json()}).then(function(all){
var terms=n(q).split(/\s+/).filter(Boolean);var out=[];
all.forEach(function(p){var t=n(p.t),x=n(p.x),s=0;for(var i=0;i<terms.length;i++){var a=t.indexOf(terms[i])>=0,b=x.indexOf(terms[i])>=0;if(!a&&!b){s=-1;break}s+=a?3:1}if(s>0)out.push([s,p])});
out.sort(function(a,b){return b[0]-a[0]});
res.innerHTML=out.length?out.slice(0,60).map(function(o){var p=o[1];return '<div class="r"><a href="'+p.u+'">'+p.t.replace(/</g,'&lt;')+'</a><small>'+p.d+'</small>'+p.x.slice(0,160).replace(/</g,'&lt;')+'…</div>'}).join(''):'<p>Nada encontrado para “'+q.replace(/</g,'&lt;')+'”.</p>';
});})();
