# Calendário de eventos. Os dados ficam em conteudo/calendario.json (editados pelo agente diário).
# A página /calendario/ é gerada por tools/novas.py (e também por gen.py, que importa pagina()).
# A página lista todos os eventos de `proximos`, mas o navegador mostra um mês por vez, a partir de hoje
# (o mês corrente é dividido em "já realizados" e "de hoje em diante"); ‹ Anterior / Próximo › navegam no tempo.
import html, json, os, datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ = os.path.join(RAIZ, 'conteudo', 'calendario.json')
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
ABREV = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

def e(s): return html.escape(s or '', quote=True)

def hoje():
    # horário de Brasília (UTC-3, sem horário de verão)
    return (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).date().isoformat()

def dados():
    return json.load(open(ARQ, encoding='utf-8'))

def proximos(d=None, ate=None):
    """Eventos ainda não encerrados, em ordem de data."""
    d = d or dados()
    h = ate or hoje()
    return sorted((ev for ev in d['proximos'] if (ev.get('fim') or ev['data']) >= h), key=lambda ev: (ev['data'], ev['nome']))

def cartaz(ev):
    """Cartaz opcional do evento: `imagem` (/imagens/calendario/AAAA-MM-DD-slug.jpg), com miniatura em imagens/calendario/thumbs/; abre no lightbox."""
    im = ev.get('imagem')
    if not im: return ''
    th = im.replace('/imagens/calendario/', '/imagens/calendario/thumbs/', 1)
    return (f'<a class="lb" href="{e(im)}" data-g="ev-{e(ev["data"])}" title="Cartaz: {e(ev["nome"])}" style="display:block;max-width:260px;margin:8px 0 10px">'
            f'<img src="{e(th)}" alt="Cartaz do evento {e(ev["nome"])}" loading="lazy" style="width:100%;height:auto;display:block;border-radius:6px;border:1px solid #ddd"></a>')

def card(ev):
    dd = ev['data']
    dia, mes = dd[8:10], ABREV[int(dd[5:7]) - 1]
    df = ' <span class="tag df">DF</span>' if ev.get('df') else ''
    return (f'<li class="ev" data-e="{e(ev.get("fim") or dd)}" data-df="{1 if ev.get("df") else 0}" data-g="{e(ev.get("grupo") or "")}"><div class="evd" aria-hidden="true"><b>{dia}</b><span>{mes}</span></div>'
            f'<div class="evb"><h3>{e(ev["nome"])}</h3><p class="evm"><span class="tag tipo">{e(ev["tipo"])}</span>{df} <span>{e(ev["quando"])}</span> · <span>{e(ev["local"])}</span></p>'
            f'<p>{e(ev["detalhe"])}</p>' + cartaz(ev) + '<p class="evl">' + (f'<a href="{e(ev["link"])}" rel="noopener" target="_blank">Mais informações e inscrição</a> ' if ev.get("link") else '') + f'<small>(fonte: {e(ev["fonte"])})</small></p></div></li>')

def lista(itens):
    return ''.join(f'<li><a href="{e(x["link"])}" rel="noopener" target="_blank"><b>{e(x["nome"])}</b></a><br><span>{e(x["texto"])}</span></li>' for x in itens)

PAGER = ('<div class="pgr"><button type="button" data-d="-1">‹ Anterior</button><b class="pgl"></b><button type="button" data-d="1">Próximo ›</button>'
         '<button type="button" data-d="0" class="pgh">Hoje</button></div>')

FILTRO = ('<style>.cal.pg h2.mes{display:none}.pgr{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:14px 0}.pgr b{flex:1;min-width:180px;text-align:center;font-size:15px;text-transform:uppercase;letter-spacing:.6px}'
          '.pgr button{border:1px solid #ccc;border-radius:20px;padding:5px 14px;font:600 13px system-ui;background:#fff;color:#222;cursor:pointer}.pgr button:hover{border-color:#000}'
          '.pgr button:disabled{opacity:.35;cursor:default}.pgr .pgh{background:var(--y);border-color:var(--y)}.pgr .pgh[hidden]{display:none}</style>'
          '<div class="chips" id="evf"><span class="lab">Onde</span><a href="#" data-f="all" class="on">Todo o país</a><a href="#" data-f="df">Distrito Federal</a>'
          '<a href="#" id="evaud" class="on" role="switch" aria-checked="true">Incluir audax</a></div>' + PAGER + '<p class="count" id="evn" aria-live="polite"></p>'
          '<script>(function(){var f="all",box=document.getElementById("evf");if(!box)return;var au=document.getElementById("evaud");au.checked=true;var P=[],k=0,k0=0;'
          'var M=["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"];'
          'function ini(){var T=new Date(Date.now()-108e5).toISOString().slice(0,10),cm=T.slice(0,7),s={};document.querySelector(".cal").classList.add("pg");'
          '[].forEach.call(document.querySelectorAll(".ev"),function(l){var m=l.closest(".mb").dataset.m;l.dataset.p=m!==cm?m:m+(l.dataset.e<T?"a":"b");s[l.dataset.p]=1});'
          'P=Object.keys(s).sort();k0=P.length-1;for(var i=0;i<P.length;i++)if(P[i]>=cm+"b"){k0=i;break}k=k0;ap()}'
          'function lab(p){var t=M[+p.slice(5,7)-1]+" de "+p.slice(0,4);return p.length>7?t+(p[7]==="a"?" · já realizados":" · de hoje em diante"):t}'
          'function ap(){var n=0,p=P[k];[].forEach.call(document.querySelectorAll(".ev"),function(l){var d=l.dataset.df==="1",ok=l.dataset.p===p&&(f==="all"||d)&&(au.checked||l.dataset.g!=="audax");l.style.display=ok?"":"none";if(ok)n++});'
          '[].forEach.call(document.querySelectorAll(".mb"),function(m){var v=[].some.call(m.querySelectorAll(".ev"),function(l){return l.style.display!=="none"});m.style.display=v?"":"none"});'
          '[].forEach.call(document.querySelectorAll(".pgr"),function(g){g.querySelector(".pgl").textContent=p?lab(p):"";g.querySelector("[data-d=\\"-1\\"]").disabled=k<=0;g.querySelector("[data-d=\\"1\\"]").disabled=k>=P.length-1;g.querySelector(".pgh").hidden=k===k0});'
          'document.getElementById("evn").textContent=n+(n===1?" evento":" eventos")+(n?"":" — nenhum com esse filtro neste mês")}'
          'document.addEventListener("click",function(e){var b=e.target.closest(".pgr button");if(!b)return;var d=+b.dataset.d;k=d?Math.max(0,Math.min(P.length-1,k+d)):k0;ap();'
          'if(b.closest(".pgr")!==document.querySelector(".pgr"))document.getElementById("evf").scrollIntoView({behavior:"smooth"})});'
          'box.addEventListener("click",function(e){var t=e.target.closest("#evaud");if(t){e.preventDefault();au.checked=!au.checked;t.classList.toggle("on",au.checked);t.setAttribute("aria-checked",au.checked);ap();return}var a=e.target.closest("a[data-f]");if(!a)return;e.preventDefault();[].forEach.call(box.querySelectorAll("a[data-f]"),function(x){x.classList.remove("on")});a.classList.add("on");f=a.dataset.f;ap()});document.addEventListener("DOMContentLoaded",ini)})()</script>')

def pagina():
    d = dados()
    por_mes = {}
    for ev in sorted(d['proximos'], key=lambda ev: (ev['data'], ev['nome'])):
        por_mes.setdefault(ev['data'][:7], []).append(ev)
    blocos = ''.join(f'<section class="mb" data-m="{m}"><h2 class="mes">{MESES[int(m[5:7]) - 1].capitalize()} de {m[:4]}</h2><ul class="evs">{"".join(card(x) for x in evs)}</ul></section>' for m, evs in por_mes.items())
    blocos = (blocos + PAGER) if blocos else '<p>Nenhum evento cadastrado no momento.</p>'
    a = d['atualizado']
    atual = f'{int(a[8:10])} de {MESES[int(a[5:7]) - 1]} de {a[:4]}'
    enc = f'<h2 class="sec">Encerrados recentemente</h2><ul class="refs">{lista(d["encerrados"])}</ul>' if d.get('encerrados') else ''
    br_sec = f'<h2 class="sec">Em Brasília e no DF</h2><ul class="refs">{lista(d["brasilia"])}</ul>' if d.get('brasilia') else ''
    return ('<h1 class="ptitle">Calendário</h1>'
            f'<p class="lead">Eventos, passeios, provas e campeonatos de ciclismo e mountain bike. Atualizado em {atual}. '
            'Datas e inscrições podem mudar: confirme sempre no site do organizador.</p>'
            f'<div class="cal"><h2 class="sec">Agenda de eventos</h2>{FILTRO}{blocos}'
            f'{br_sec}'
            f'<h2 class="sec">Onde acompanhar o calendário</h2><ul class="refs">{lista(d["referencias"])}</ul>'
            f'{enc}</div>')
