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
    return (f'<li class="ev"><div class="evd" aria-hidden="true"><b>{dia}</b><span>{mes}</span></div>'
            f'<div class="evb"><h3>{e(ev["nome"])}</h3><p class="evm"><span class="tag tipo">{e(ev["tipo"])}</span>{df} <span>{e(ev["quando"])}</span> · <span>{e(ev["local"])}</span></p>'
            f'<p>{e(ev["detalhe"])}</p><p class="evl"><a href="{e(ev["link"])}" rel="noopener" target="_blank">Mais informações e inscrição</a> <small>(fonte: {e(ev["fonte"])})</small></p></div></li>')

def lista(itens):
    return ''.join(f'<li><a href="{e(x["link"])}" rel="noopener" target="_blank"><b>{e(x["nome"])}</b></a><br><span>{e(x["texto"])}</span></li>' for x in itens)

def audax_html(evs):
    if not evs: return ''
    por_mes = {}
    for ev in evs: por_mes.setdefault(ev['data'][:7], []).append(ev)
    h = ('<h2 class="sec" id="audax">Audax: brevets homologados</h2><p class="lead">Provas de longa distância (BRM 200 a 1000 km e outras) homologadas pelo Audax Club Parisien, '
         'conforme o calendário do <a href="https://www.randonneursbrasil.org/calendario/" rel="noopener" target="_blank">Randonneurs Brasil</a>. '
         'Percurso, local de largada e inscrição: com o clube organizador.</p>')
    for m, xs in por_mes.items():
        li = ''.join(f'<li><span class="ad">{x["data"][8:10]}/{x["data"][5:7]}</span><span class="an"><a href="{e(x["link"])}" rel="noopener" target="_blank">{e(x["nome"])}</a></span><span class="au">{e(x["local"])}</span></li>' for x in xs)
        h += f'<h3 class="mes">{MESES[int(m[5:7]) - 1].capitalize()} de {m[:4]}</h3><ul class="audax">{li}</ul>'
    return h

def pagina():
    d = dados()
    por_mes = {}
    todos = proximos(d)
    aud = [ev for ev in todos if ev.get('grupo') == 'audax']
    for ev in todos:
        if ev.get('grupo') == 'audax': continue
        por_mes.setdefault(ev['data'][:7], []).append(ev)
    blocos = ''.join(f'<h2 class="mes">{MESES[int(m[5:7]) - 1].capitalize()} de {m[:4]}</h2><ul class="evs">{"".join(card(x) for x in evs)}</ul>' for m, evs in por_mes.items())
    if not blocos: blocos = '<p>Nenhum evento futuro cadastrado no momento.</p>'
    a = d['atualizado']
    atual = f'{int(a[8:10])} de {MESES[int(a[5:7]) - 1]} de {a[:4]}'
    enc = f'<h2 class="sec">Encerrados recentemente</h2><ul class="refs">{lista(d["encerrados"])}</ul>' if d.get('encerrados') else ''
    return ('<h1 class="ptitle">Calendário</h1>'
            f'<p class="lead">Eventos, passeios, provas e campeonatos de ciclismo e mountain bike. Atualizado em {atual}. '
            'Datas e inscrições podem mudar: confirme sempre no site do organizador. Brevets de audax: <a href="#audax">veja a lista abaixo</a>.</p>'
            f'<div class="cal"><h2 class="sec">Próximos eventos</h2>{blocos}'
            f'{audax_html(aud)}'
            f'<h2 class="sec">Em Brasília e no DF</h2><ul class="refs">{lista(d["brasilia"])}</ul>'
            f'<h2 class="sec">Onde acompanhar o calendário</h2><ul class="refs">{lista(d["referencias"])}</ul>'
            f'{enc}</div>')
