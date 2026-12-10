window.mtbbFb=function(i){var l=(i.getAttribute('data-fb')||'').split(' ').filter(Boolean);
 if(l.length){i.setAttribute('data-fb',l.slice(1).join(' '));i.src=l[0];return}
 var p=i.parentNode;if(p){var s=document.createElement('span');s.className='noimg';s.setAttribute('aria-hidden','true');s.textContent='MtBB';p.replaceChild(s,i)}};
(function(){
var bar=document.querySelector('.bar'),bg=document.querySelector('.burger');
if(bg)bg.addEventListener('click',function(){var o=bar.classList.toggle('open');bg.setAttribute('aria-expanded',o)});
var up=document.querySelector('.totop');
if(up){up.addEventListener('click',function(){window.scrollTo({top:0})});
 var t=function(){up.hidden=window.scrollY<600};window.addEventListener('scroll',t,{passive:true});t()}
// abas de Mídia
var tabs=document.querySelectorAll('.tabs a');
if(tabs.length){
 var show=function(n){if(n!=='fotos'&&n!=='videos')n='fotos';
  tabs.forEach(function(a){a.classList.toggle('on',a.dataset.tab===n)});
  document.querySelectorAll('.tab').forEach(function(s){s.classList.toggle('on',s.id===n)})};
 tabs.forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();history.replaceState(null,'','#'+a.dataset.tab);show(a.dataset.tab)})});
 show(location.hash.slice(1));window.addEventListener('hashchange',function(){show(location.hash.slice(1))});
}
// filtro das trilhas
var tf=document.getElementById('tf');
if(tf)tf.addEventListener('input',function(){var q=tf.value.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
 document.querySelectorAll('.tracks li').forEach(function(li){var s=li.textContent.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');li.style.display=s.indexOf(q)<0?'none':''})});
})();
// estatísticas de acesso (/stats): página vista e tempo visível na tela, sem cookies
(function(){try{if(localStorage.getItem('mtbb_nostats')==='1'||navigator.webdriver)return}catch(e){}
 var u='/stats/hit.php',id=Math.random().toString(36).slice(2,10)+Date.now().toString(36),vis=0,since=document.visibilityState==='visible'?Date.now():0;
 function send(d){if(navigator.sendBeacon&&navigator.sendBeacon(u,d))return;fetch(u,{method:'POST',body:d,keepalive:true}).catch(function(){})}
 var d=new FormData();d.append('p',location.pathname);d.append('r',document.referrer);d.append('w',screen.width||0);d.append('l',navigator.language||'');d.append('t',document.title);d.append('i',id);send(d);
 function fim(){if(since){vis+=Date.now()-since;since=0}if(vis<1000)return;var f=new FormData();f.append('i',id);f.append('d',Math.round(vis/1000));send(f)}
 document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden')fim();else since=Date.now()});
 addEventListener('pagehide',fim)})();
