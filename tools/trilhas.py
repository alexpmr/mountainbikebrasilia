import json, html
def esc(s): return html.escape(s, quote=True)
REG = [('df', 'Distrito Federal'), ('go', 'Goiás e entorno'), ('br', 'Outras regiões')]
def regiao(lat, lon):
    if lat is None: return 'sem'
    if -16.1 <= lat <= -15.45 and -48.3 <= lon <= -47.25: return 'df'
    if -19.5 <= lat <= -12.5 and -51.5 <= lon <= -45.5: return 'go'
    return 'br'
def pagina(items):
    """items: lista de dicts {id,t,u,k('Trilha'|'Cicloviagem'),g(gpx|None),d,a,lat,lon}"""
    for it in items: it['r'] = regiao(it.get('lat'), it.get('lon'))
    n = len(items); nm = sum(1 for i in items if i['r'] != 'sem')
    ndf = sum(1 for i in items if i['r'] == 'df')
    km = sum(i['d'] for i in items if i.get('d') and i['d'] < 400)
    data = json.dumps([{k: v for k, v in i.items() if v is not None} for i in items], ensure_ascii=False, separators=(',', ':'))
    stats = (f'<div class="tstats"><div><b>{n}</b><span>trilhas e cicloviagens</span></div><div><b>{nm}</b><span>com mapa e tracklog (GPX)</span></div>'
             f'<div><b>{ndf}</b><span>no Distrito Federal</span></div><div><b>{int(km):,}'.replace(',', '.') + '</b><span>km de tracklogs (trilhas até 400 km)</span></div></div>')
    filt = ('<div class="tfilt" role="group" aria-label="Filtrar por região"><button class="on" data-r="all">Todas</button>' +
            ''.join(f'<button data-r="{k}">{esc(v)}</button>' for k, v in REG) + '<button data-r="sem">Sem mapa</button>'
            '<span class="sp"></span><label class="sw"><input type="checkbox" id="onlyviag"> só cicloviagens</label></div>')
    return (f'<h1 class="ptitle">Trilhas</h1><p class="lead">Mapa interativo com os tracklogs publicados aqui. Passe o mouse sobre um ponto para ver o resumo e clique para abrir o trajeto no mapa e ler o relato. Os arquivos GPX estão em cada postagem.</p>'
            + stats +
            '<div class="tmapwrap"><div id="tmap" role="region" aria-label="Mapa das trilhas"></div><div class="tmapbar"><button id="tfit" type="button">Ver todo o DF</button><button id="tall" type="button">Ver todas</button></div></div><section id="tperfil" class="tperfil" aria-live="polite" hidden></section>'
            + filt +
            '<p class="tcount" id="tcount" aria-live="polite"></p><input id="tf" class="tfilter" type="search" placeholder="Buscar trilha pelo nome…" aria-label="Buscar trilha">'
            '<div class="tgrid" id="tgrid"></div><noscript><p>Ative o JavaScript para ver o mapa e o filtro.</p></noscript>'
            f'<script id="tdata" type="application/json">{data}</script>')
