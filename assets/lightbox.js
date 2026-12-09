(function(){
var cur=null;
function open(list,i){close();var d=document.createElement('div');d.className='lbox';
d.innerHTML='<button class="x" aria-label="Fechar">×</button><button class="p" aria-label="Anterior">‹</button><img alt=""><button class="n" aria-label="Próxima">›</button><div class="c"></div>';
document.body.appendChild(d);cur={d:d,l:list,i:i};show();
d.addEventListener('click',function(e){if(e.target===d||e.target.className==='x')close();else if(e.target.className==='p')go(-1);else if(e.target.className==='n')go(1)});}
function show(){var a=cur.l[cur.i];cur.d.querySelector('img').src=a.href;cur.d.querySelector('.c').textContent=a.title||'';}
function go(n){cur.i=(cur.i+n+cur.l.length)%cur.l.length;show();}
function close(){if(cur){cur.d.remove();cur=null;}}
document.addEventListener('keydown',function(e){if(!cur)return;if(e.key==='Escape')close();if(e.key==='ArrowLeft')go(-1);if(e.key==='ArrowRight')go(1);});
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a');if(!a)return;
if(!/\.(jpe?g|png|gif)(\?.*)?$/i.test(a.getAttribute('href')||'')||!a.querySelector('img'))return;
e.preventDefault();var g=a.getAttribute('data-g');var list=g?[].slice.call(document.querySelectorAll('a[data-g="'+g+'"]')):[a];open(list,list.indexOf(a));});
})();
