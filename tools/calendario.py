# Calendário de eventos. Os dados ficam em conteudo/calendario.json (editados pelo agente diário).
# A página /calendario/ é gerada por tools/novas.py (e também por gen.py, que importa pagina()).
# Eventos cuja data final já passou somem sozinhos de "Próximos eventos".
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

def card(ev):
    dd = ev['data']
    dia, mes = dd[8:10], ABREV[int(dd[5:7]) - 1]
    df = ' <span class="tag df">DF</span>' if ev.get('df') else ''
    return (f'<li class="ev" data-df="{1 if ev.get("df") else 0}" data-g="{e(ev.get("grupo") or "")}"><div class="evd" aria-hidden="true"><b>{dia}</b><span>{mes}</span></div>'
            f'<div class="evb"><h3>{e(ev["nome"])}</h3><p class="evm"><span class="tag tipo">{e(ev["tipo"])}</span>{df} <span>{e(ev["quando"])}</span> · <span>{e(ev["local"])}</span></p>'
            f'<p>{e(ev["detalhe"])}</p><p class="evl">' + (f'<a href="{e(ev["link"])}" rel="noopener" target="_blank">Mais informações e inscrição</a> ' if ev.get("link") else '') + f'<small>(fonte: {e(ev["fonte"])})</small></p></div></li>')

def lista(itens):
    return ''.join(f'<li><a href="{e(x["link"])}" rel="noopener" target="_blank"><b>{e(x["nome"])}</b></a><br><span>{e(x["texto"])}</span></li>' for x in itens)

FILTRO = ('<div class="chips" id="evf"><span class="lab">Onde</span><a href="#" data-f="all" class="on">Todo o país</a><a href="#" data-f="df">Distrito Federal</a>'
          '<a href="#" id="evaud" class="on" role="switch" aria-checked="true">Incluir audax</a></div><p class="count" id="evn" aria-live="polite"></p>'
          '<script>(function(){var f="all",box=document.getElementById("evf");if(!box)return;var au=document.getElementById("evaud");au.checked=true;'
          'function ap(){var n=0;[].forEach.call(document.querySelectorAll(".ev"),function(l){var d=l.dataset.df==="1",ok=(f==="all"||d)&&(au.checked||l.dataset.g!=="audax");l.style.display=ok?"":"none";if(ok)n++});'
          '[].forEach.call(document.querySelectorAll(".mb"),function(m){var v=[].some.call(m.querySelectorAll(".ev"),function(l){return l.style.display!=="none"});m.style.display=v?"":"none"});'
          'document.getElementById("evn").textContent=n+(n===1?" evento":" eventos")+(n?"":" — nenhum com esse filtro")}'
          'box.addEventListener("click",function(e){var t=e.target.closest("#evaud");if(t){e.preventDefault();au.checked=!au.checked;t.classList.toggle("on",au.checked);t.setAttribute("aria-checked",au.checked);ap();return}var a=e.target.closest("a[data-f]");if(!a)return;e.preventDefault();[].forEach.call(box.querySelectorAll("a[data-f]"),function(x){x.classList.remove("on")});a.classList.add("on");f=a.dataset.f;ap()});document.addEventListener("DOMContentLoaded",ap)})()</script>')

def pagina():
    d = dados()
    por_mes = {}
    for ev in proximos(d):
        por_mes.setdefault(ev['data'][:7], []).append(ev)
    blocos = ''.join(f'<section class="mb"><h2 class="mes">{MESES[int(m[5:7]) - 1].capitalize()} de {m[:4]}</h2><ul class="evs">{"".join(card(x) for x in evs)}</ul></section>' for m, evs in por_mes.items())
    if not blocos: blocos = '<p>Nenhum evento futuro cadastrado no momento.</p>'
    a = d['atualizado']
    atual = f'{int(a[8:10])} de {MESES[int(a[5:7]) - 1]} de {a[:4]}'
    enc = f'<h2 class="sec">Encerrados recentemente</h2><ul class="refs">{lista(d["encerrados"])}</ul>' if d.get('encerrados') else ''
    br_sec = f'<h2 class="sec">Em Brasília e no DF</h2><ul class="refs">{lista(d["brasilia"])}</ul>' if d.get('brasilia') else ''
    return ('<h1 class="ptitle">Calendário</h1>'
            f'<p class="lead">Eventos, passeios, provas e campeonatos de ciclismo e mountain bike. Atualizado em {atual}. '
            'Datas e inscrições podem mudar: confirme sempre no site do organizador.</p>'
            f'<div class="cal"><h2 class="sec">Próximos eventos</h2>{FILTRO}{blocos}'
            f'{br_sec}'
            f'<h2 class="sec">Onde acompanhar o calendário</h2><ul class="refs">{lista(d["referencias"])}</ul>'
            f'{enc}</div>')
