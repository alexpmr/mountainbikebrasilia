#!/usr/bin/env python3
"""Notícias novas e calendário do Mountain Bike Brasília (sem depender do dump antigo).

Fonte dos dados:
  conteudo/noticias/AAAA-MM-DD-slug.md   uma notícia por arquivo (formato no README); página em /noticias/<slug>/
  conteudo/calendario.json               eventos da página /calendario/
  imagens/noticias/                      imagens das notícias (servidas em /imagens/noticias/)
  conteudo/fotos/slug.json               álbum novo (formato no README); página em /fotos/<slug>/, destaque em /midia/#fotos
  imagens/fotos/slug/                    fotos do álbum (NN.jpg) e miniaturas (thumbs/NN.jpg)

Rode na raiz do repositório:  python3 tools/novas.py
Gera/atualiza: página de cada notícia (/noticias/slug/), /noticias/atuais/ (com paginação),
bloco "jornal" no topo da Home e de /noticias/, /calendario/, assets/search.json e sitemap.xml.
Pode rodar quantas vezes quiser (idempotente). Só Python 3 padrão.
"""
import os, re, sys, json, html, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendario, escopo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://www.mountainbikebrasilia.com.br'
MESES = calendario.MESES
ASSUNTOS = {'competicoes': 'Competições e atletas', 'equipamentos': 'Equipamentos e tecnologia', 'mobilidade': 'Mobilidade urbana',
            'seguranca': 'Segurança e acidentes', 'eventos': 'Eventos e passeios', 'dicas': 'Dicas, treino e saúde',
            'viagens': 'Cicloturismo e viagens', 'cultura': 'Cultura e curiosidades', 'mercado': 'Mercado e negócios', 'trilhas': 'Trilhas e tracklogs'}
OBRIG = ('titulo', 'publicado', 'assunto', 'fonte', 'fonte_url')
POR_PAG = 12
INI, FIM = '<!--novas:ini-->', '<!--novas:fim-->'
MARCA = '<!--novas:pagina-->'  # marca as páginas geradas por este script

def esc(s): return html.escape(s or '', quote=True)
def fdate(s):
    y, m, d = map(int, s[:10].split('-'))
    return f'{d} de {MESES[m - 1]} de {y}'
def fdatetime(s): return fdate(s) + ' às ' + s[11:16].replace(':', 'h')

# ---------- leitura das notícias
def cabecalho(fp):
    t = open(fp, encoding='utf-8').read().replace('\r\n', '\n')
    m = re.match(r'---\n(.*?)\n---\n(.*)', t, re.S)
    if not m: raise SystemExit(f'{fp}: falta o cabeçalho entre linhas ---')
    meta = {}
    for ln in m.group(1).split('\n'):
        if not ln.strip(): continue
        k, _, v = ln.partition(':')
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in '"\'': v = v[1:-1]
        meta[k.strip()] = v
    return meta, m

def ler(fp):
    meta, m = cabecalho(fp)
    for k in OBRIG:
        if not meta.get(k): raise SystemExit(f'{fp}: campo obrigatório ausente: {k}')
    if meta['assunto'] not in ASSUNTOS: raise SystemExit(f'{fp}: assunto inválido "{meta["assunto"]}" (use: {", ".join(ASSUNTOS)})')
    if not re.match(r'\d{4}-\d\d-\d\dT\d\d:\d\d', meta['publicado']): raise SystemExit(f'{fp}: publicado deve ser AAAA-MM-DDTHH:MM:00-03:00')
    if not meta['fonte_url'].startswith('http'): raise SystemExit(f'{fp}: fonte_url deve ser link absoluto')
    nome = os.path.basename(fp)[:-3]
    mm = re.match(r'(\d{4})-(\d\d)-(\d\d)-([a-z0-9-]+)$', nome)
    if not mm: raise SystemExit(f'{fp}: nome deve ser AAAA-MM-DD-slug.md (slug minúsculo, sem acento)')
    if meta.get('imagem') and not os.path.exists(os.path.join(RAIZ, meta['imagem'].lstrip('/'))):
        raise SystemExit(f'{fp}: imagem não encontrada: {meta["imagem"]}')
    slug = mm.group(4)
    if slug in ('atuais', 'page'): raise SystemExit(f'{fp}: slug reservado: {slug}')
    pag = os.path.join(RAIZ, 'noticias', slug, 'index.html')
    if os.path.exists(pag) and MARCA not in open(pag, encoding='utf-8').read():
        raise SystemExit(f'{fp}: já existe uma postagem antiga em /noticias/{slug}/; escolha outro slug')
    meta['url'] = f'/noticias/{slug}/'
    meta['corpo'] = m.group(2).strip()
    meta['arquivo'] = nome
    return meta

def todas():
    pasta = os.path.join(RAIZ, 'conteudo', 'noticias')
    ns = [ler(os.path.join(pasta, f)) for f in sorted(os.listdir(pasta)) if f.endswith('.md')]
    urls = [n['url'] for n in ns]
    dup = {u for u in urls if urls.count(u) > 1}
    if dup: raise SystemExit(f'URLs repetidas: {dup}')
    return sorted(ns, key=lambda n: n['publicado'], reverse=True)

def inline(t):
    t = esc(t)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)', lambda m: f'<a href="{m.group(2)}"' + (' rel="noopener" target="_blank"' if m.group(2).startswith('http') else '') + f'>{m.group(1)}</a>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    return re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
def paragrafos(c):
    out = []
    for b in re.split(r'\n\s*\n', c):
        b = b.strip()
        if not b: continue
        if all(l.strip().startswith(('- ', '* ')) for l in b.split('\n')):
            out.append('<ul>' + ''.join(f'<li>{inline(l.strip()[2:])}</li>' for l in b.split('\n')) + '</ul>')
        else:
            out.append(f'<p>{inline(" ".join(l.strip() for l in b.split(chr(10))))}</p>')
    return ''.join(out)
def texto(c):
    c = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', c)
    return re.sub(r'\s+', ' ', c.replace('**', '').replace('*', '')).strip()
def resumo(n, k=30):
    w = texto(n['corpo']).split(' ')
    return ' '.join(w[:k]) + (' …' if len(w) > k else '')

# ---------- layout (igual ao de gen.py)
MENU = [('Home', '/', 'home'), ('Quem somos', '/quem-somos/', 'quem'), ('Notícias', '/noticias/', 'noticias'),
        ('Trilhas', '/tracklogs/', 'trilhas'), ('Calendário', '/calendario/', 'calendario'), ('Mídia', '/midia/', 'midia'), ('Classificados', '/classificados/', 'classificados'), ('Contato', '/contato/', 'contato')]
def recentes(ns, k=7):
    return ''.join(f'<li><a href="{n["url"]}">{esc(n["titulo"])}</a><small>{fdate(n["publicado"])}</small></li>' for n in ns[:k])
def sidebar(ns):
    return ('<aside class="side"><section><h3>Pesquisar</h3><form class="sf" action="/busca/" method="get" role="search"><input name="q" type="search" placeholder="Buscar no site" aria-label="Buscar no site"><button>Buscar</button></form></section>'
            '<section><h3>Explorar</h3><ul class="links"><li><a href="/noticias/">Notícias, relatos e artigos</a></li><li><a href="/tracklogs/">Trilhas e tracklogs (GPX)</a></li><li><a href="/calendario/">Calendário de eventos</a></li>'
            '<li><a href="/midia/#fotos">Álbuns de fotos</a></li><li><a href="/midia/#videos">Vídeos</a></li><li><a href="/quem-somos/">Quem somos</a></li></ul></section>'
            f'<section><h3>Mais recentes</h3><ul class="recent">{recentes(ns)}</ul></section></aside>')
def layout(title, body, path, ns, desc='', og_img=None, section='', og_type='website'):
    nav = ''.join(f'<a href="{u}"{" class=on aria-current=page" if k == section else ""}>{esc(n)}</a>' for n, u, k in MENU)
    full = f'{title} « Mountain Bike Brasília'
    desc = esc(desc or 'Mountain bike e cicloturismo em Brasília: trilhas, tracklogs, relatos, fotos e notícias.')
    canon = BASE + path
    img = f'<meta property="og:image" content="{BASE}{esc(og_img)}">' if og_img and og_img.startswith('/') else f'<meta property="og:image" content="{BASE}/assets/compartilhar.png?v=2"><meta property="og:image:width" content="600"><meta property="og:image:height" content="600">'
    return f'''<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full)}</title><meta name="description" content="{desc}"><meta name="theme-color" content="#ffcc00">
<link rel="canonical" href="{canon}"><link rel="icon" href="/assets/favicon.ico?v=2" sizes="any"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<meta property="og:title" content="{esc(full)}"><meta property="og:description" content="{desc}"><meta property="og:type" content="{og_type}"><meta property="og:url" content="{canon}">{img}
<script>document.documentElement.className="js"</script><link rel="stylesheet" href="/assets/site.css?v=20261210a"></head><body>
<a class="skip" href="#conteudo">Ir para o conteúdo</a>
<div class="wrap"><header><a href="/" class="logo"><img src="/assets/logo.png" alt="Mountain Bike Brasília — Mountain bike and beer…"></a></header>
<div class="bar"><button class="burger" aria-label="Abrir menu" aria-expanded="false">☰ Menu</button><nav id="menu">{nav}</nav>
<form class="nsf" action="/busca/" method="get" role="search"><input name="q" type="search" placeholder="Buscar…" aria-label="Buscar no site"></form></div>
<div class="cols"><main id="conteudo">{body}</main>{sidebar(ns)}</div>
<footer><div class="fcols"><div><strong>Mountain Bike Brasília</strong><br>Pedais, trilhas e cicloviagens desde 2001.</div>
<div><a href="/noticias/">Notícias</a> · <a href="/tracklogs/">Trilhas</a> · <a href="/calendario/">Calendário</a> · <a href="/midia/">Mídia</a> · <a href="/classificados/">Classificados</a> · <a href="/contato/">Contato</a></div></div>
<p>Por Alex Rodrigues, 2026</p></footer></div>
<button class="totop" aria-label="Voltar ao topo" hidden>↑</button>
<script src="/assets/lightbox.js?v=20261209b" defer></script><script src="/assets/site.js?v=20261210t" defer></script></body></html>'''

def escreve(path, conteudo):
    fp = os.path.join(RAIZ, path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(conteudo)

# ---------- peças
def thumb(n):
    if n.get('imagem'): return f'<img src="{esc(n["imagem"])}" alt="" loading="lazy">'
    return '<span class="noimg" aria-hidden="true">MtBB</span>'
def onde(n):
    """'df' (Brasília/Distrito Federal) ou 'br' (resto do país e do mundo). Campo opcional `abrangencia: df|brasil` no cabeçalho vence a regra automática."""
    a = (n.get('abrangencia') or '').lower()
    if a in ('df', 'brasil', 'br'): return 'df' if a == 'df' else 'br'
    import re as _re
    t = n['titulo'] + ' ' + texto(n['corpo'])
    return 'df' if len(_re.findall(escopo.CS, t)) + 2 * len(_re.findall(escopo.CS, n['titulo'])) >= 2 else 'br'
def tags(n):
    return (f'<a class="tag tipo" href="/noticias/atuais/">Notícias</a>'
            f'<span class="tag">{esc(ASSUNTOS[n["assunto"]])}</span>'
            + ('<a class="tag df" href="/noticias/df/">Distrito Federal</a>' if onde(n) == 'df' else ''))
def cartao(n, big=False, k=26):
    dt = n['publicado']
    return (f'<article class="item{" big" if big else ""}"><a class="th" href="{n["url"]}" tabindex="-1" aria-hidden="true">{thumb(n)}</a><div class="tx">'
            f'<p class="meta"><time datetime="{dt}">{fdatetime(dt)}</time></p>'
            f'<h2><a href="{n["url"]}">{esc(n["titulo"])}</a></h2>'
            f'<p class="ex">{esc(resumo(n, 38 if big else k))}</p><p class="tags">{tags(n)}</p></div></article>')
def evmini(evs):
    if not evs: return ''
    li = ''.join(f'<li><a href="/calendario/"><span class="evd" aria-hidden="true"><b>{ev["data"][8:10]}</b><span>{calendario.ABREV[int(ev["data"][5:7]) - 1]}</span></span>'
                 f'<span class="et"><b>{esc(ev["nome"])}</b><small>{esc(ev["local"])}</small></span></a></li>' for ev in evs)
    return f'<section class="agenda"><h2>Agenda <a href="/calendario/">ver calendário completo ›</a></h2><ul>{li}</ul></section>'

def bloco_home(ns, evs):
    if not ns: return ''
    top = ns[:13]
    h = '<section class="jornal"><h1 class="ptitle">Notícias do ciclismo</h1>'
    if top:
        h += '<div class="list">' + ''.join(cartao(n, big=(i == 0)) for i, n in enumerate(top)) + '</div>'
        h += '<p class="mais"><a href="/noticias/atuais/">Todas as notícias recentes ›</a></p>'
    h += '</section>'
    return h
def bloco_noticias(ns):
    if not ns: return ''
    return ('<section class="jornal"><h2 class="ptitle">Mais recentes</h2><div class="list">' + ''.join(cartao(n) for n in ns[:4]) +
            '</div><p class="mais"><a href="/noticias/atuais/">Todas as notícias recentes ›</a></p></section><h2 class="ptitle arq">Arquivo</h2>')

def injeta(path, bloco, ponto, ns, h1_arquivo=None, antes_de=False):
    """Põe `bloco` (entre marcadores) logo depois de <main id="conteudo"> e troca a lista "Mais recentes" da barra lateral."""
    fp = os.path.join(RAIZ, path.strip('/'), 'index.html')
    s = open(fp, encoding='utf-8').read()
    s = re.sub(re.escape(INI) + '.*?' + re.escape(FIM), '', s, flags=re.S)
    if h1_arquivo:  # título da lista antiga vira subtítulo quando há notícias novas em cima
        s = re.sub(r'<h1 class="ptitle">Últimas publicações</h1>|<h2 class="ptitle arq">[^<]*</h2>',
                   h1_arquivo if bloco else '<h1 class="ptitle">Últimas publicações</h1>', s, count=1)
    if bloco:
        s = s.replace(ponto, (INI + bloco + FIM + ponto) if antes_de else (ponto + INI + bloco + FIM), 1)
    if ns:
        s = re.sub(r'(<section><h3>Mais recentes</h3><ul class="recent">).*?(</ul>)', lambda m: m.group(1) + recentes(ns) + m.group(2), s, count=1, flags=re.S)
    open(fp, 'w', encoding='utf-8').write(s)

def pagina_noticia(n, ns, i):
    dt = n['publicado']
    fig = ''
    if n.get('imagem'):
        c = n.get('credito', '')
        cred = '' if not c else (f'<figcaption>{esc(c)}</figcaption>' if c.startswith('Ilustração') else
                                 f'<figcaption><a href="{esc(n.get("credito_url") or n["fonte_url"])}" rel="noopener" target="_blank">{esc(c)}</a></figcaption>')
        fig = f'<figure class="capa"><img src="{esc(n["imagem"])}" alt="{esc(n.get("imagem_alt", ""))}">{cred}</figure>'
    fdata = f', {esc(n["fonte_data"])}' if n.get('fonte_data') else ''
    fonte = f'<p class="fonte">Fonte: <a href="{esc(n["fonte_url"])}" rel="noopener" target="_blank">{esc(n["fonte"])}{fdata}</a></p>'
    tit = n['titulo']
    cr = f'<nav class="crumbs" aria-label="Você está em"><a href="/">Home</a> <span>›</span> <a href="/noticias/atuais/">Notícias</a> <span>›</span> <span>{esc(tit[:60] + ("…" if len(tit) > 60 else ""))}</span></nav>'
    outras = [x for x in ns if x is not n]
    mesmas = [x for x in outras if x['assunto'] == n['assunto']][:4]
    rel_ = (mesmas + [x for x in outras if x not in mesmas])[:4]
    rel_html = ''
    if rel_:
        rel_html = '<section class="related"><h2>Leia também</h2><div class="rel">' + ''.join(
            f'<a class="rc" href="{x["url"]}"><span class="rimg">{thumb(x)}</span><span class="rt">{esc(x["titulo"])}</span><small>{fdate(x["publicado"])}</small></a>' for x in rel_) + '</div></section>'
    older = ns[i + 1] if i + 1 < len(ns) else None
    newer = ns[i - 1] if i > 0 else None
    pn = '<div class="prevnext">' + (f'<a class="pv" href="{older["url"]}"><small>‹ Anterior</small>{esc(older["titulo"])}</a>' if older else '<span></span>') + \
         (f'<a class="nx" href="{newer["url"]}"><small>Próxima ›</small>{esc(newer["titulo"])}</a>' if newer else '<span></span>') + '</div>'
    body = (f'{cr}<article class="post"><h1>{esc(tit)}</h1><p class="meta"><time datetime="{dt}">{fdatetime(dt)}</time></p>'
            f'<p class="tags">{tags(n)}</p><div class="body">{fig}{paragrafos(n["corpo"])}{fonte}</div></article>{rel_html}{pn}')
    escreve(n['url'], layout(tit, body, n['url'], ns, resumo(n, 30), n.get('imagem'), 'noticias', 'article').replace('<html', MARCA + '<html', 1))

def pagina_lista(ns):
    total = max(1, -(-len(ns) // POR_PAG))
    base = '/noticias/atuais/'
    for i in range(total):
        parte = ns[i * POR_PAG:(i + 1) * POR_PAG]
        path = base if i == 0 else f'{base}page/{i + 1}/'
        href = lambda k: base if k == 1 else f'{base}page/{k}/'
        nav = ''
        if total > 1:
            nav = '<nav class="pager" aria-label="Paginação">' + (f'<a class="pn" href="{href(i)}" rel="prev">‹ Mais novas</a>' if i else '') + \
                  ''.join(f'<span class="cur" aria-current="page">{k}</span>' if k == i + 1 else f'<a href="{href(k)}">{k}</a>' for k in range(1, total + 1)) + \
                  (f'<a class="pn" href="{href(i + 2)}" rel="next">Mais antigas ›</a>' if i + 1 < total else '') + '</nav>'
        cards = ''.join(cartao(n) for n in parte) if parte else '<p>Ainda não há notícias novas.</p>'
        body = ('<h1 class="ptitle">Notícias recentes</h1><p class="lead">Notícias de ciclismo, mountain bike, bicicletas, equipamentos, tecnologia, produtos e acessórios, '
                'resumidas com link para a fonte original. O arquivo antigo do site continua em <a href="/noticias/">Notícias</a>.</p>'
                + f'<div class="list">{cards}</div>{nav}<p class="count">{len(ns)} notícias · página {i + 1} de {total}</p>')
        escreve(path, layout('Notícias recentes' + (f' — página {i + 1}' if i else ''), body, path, ns, 'Notícias recentes de ciclismo, bicicletas, equipamentos e acessórios.', section='noticias'))
    # remove páginas que sobraram de uma paginação maior
    k = total + 1
    while os.path.exists(os.path.join(RAIZ, 'noticias', 'atuais', 'page', str(k), 'index.html')):
        os.remove(os.path.join(RAIZ, 'noticias', 'atuais', 'page', str(k), 'index.html')); k += 1
    return [base]

def busca(ns):
    fp = os.path.join(RAIZ, 'assets', 'search.json')
    s = json.load(open(fp, encoding='utf-8'))
    urls = {n['url'] for n in ns}
    s = [x for x in s if x.get('novo') is None and x['u'] not in urls]
    s = [{'t': n['titulo'], 'u': n['url'], 'd': fdate(n['publicado']), 'x': texto(n['corpo'])[:500], 'novo': 1} for n in ns] + s
    open(fp, 'w', encoding='utf-8').write(json.dumps(s, ensure_ascii=False, separators=(',', ':')))

def sitemap(extra):
    fp = os.path.join(RAIZ, 'sitemap.xml')
    s = open(fp, encoding='utf-8').read()
    novos = ''.join(f'<url><loc>{esc(BASE + u)}</loc></url>' for u in extra if f'<loc>{esc(BASE + u)}</loc>' not in s)
    if novos: open(fp, 'w', encoding='utf-8').write(s.replace('</urlset>', novos + '</urlset>'))

# ---------- classificados (conteudo/classificados/AAAA-MM-DD-slug.md)
# Cabeçalho: titulo, preco, publicado, anunciante, telefone (obrigatórios); categoria, imagem, imagem_alt, vendido: sim (opcionais).
# Para tirar um anúncio do ar, apague o arquivo .md (e as imagens) e rode novas.py.
CL_OBRIG = ('titulo', 'preco', 'publicado', 'anunciante', 'telefone')
def classificados():
    pasta = os.path.join(RAIZ, 'conteudo', 'classificados')
    out = []
    if not os.path.isdir(pasta): return out
    for f in sorted(os.listdir(pasta)):
        if not f.endswith('.md'): continue
        fp = os.path.join(pasta, f)
        if not re.match(r'\d{4}-\d\d-\d\d-[a-z0-9-]+\.md$', f): raise SystemExit(f'{fp}: nome deve ser AAAA-MM-DD-slug.md')
        c, m = cabecalho(fp)
        for k in CL_OBRIG:
            if not c.get(k): raise SystemExit(f'{fp}: campo obrigatório ausente: {k}')
        if c.get('imagem'):
            for q in (c['imagem'], c['imagem'].replace('/imagens/classificados/', '/imagens/classificados/thumbs/', 1)):
                if not os.path.exists(os.path.join(RAIZ, q.lstrip('/'))): raise SystemExit(f'{fp}: imagem não encontrada: {q}')
        c.update(id=f[11:-3], corpo=m.group(2).strip())
        out.append(c)
    return sorted(out, key=lambda c: c['publicado'], reverse=True)

def anuncio(c):
    dig = re.sub(r'\D', '', c['telefone'])
    wa = 'https://wa.me/' + (dig if dig.startswith('55') else '55' + dig)
    th = c.get('imagem', '').replace('/imagens/classificados/', '/imagens/classificados/thumbs/', 1)
    img = (f'<a class="lb" href="{esc(c["imagem"])}" data-g="cl-{c["id"]}" title="{esc(c["titulo"])}" style="flex:0 0 240px;max-width:100%">'
           f'<img src="{esc(th)}" alt="{esc(c.get("imagem_alt", c["titulo"]))}" loading="lazy" style="width:100%;height:auto;display:block;border-radius:6px;border:1px solid #ddd"></a>') if c.get('imagem') else ''
    vend = c.get('vendido', '').lower() in ('sim', 's', 'true', '1')
    tag = f'<span class="tag tipo">{esc(c["categoria"])}</span> ' if c.get('categoria') else ''
    preco = f'<p style="font:800 24px system-ui;margin:6px 0">{esc(c["preco"])}' + (' <span class="tag" style="background:#c00;color:#fff">VENDIDO</span>' if vend else '') + '</p>'
    contato = ('' if vend else
               f'<p style="margin:12px 0 4px"><b>{esc(c["anunciante"])}</b> · {esc(c["telefone"])}</p>'
               f'<p style="display:flex;flex-wrap:wrap;gap:8px;margin:0"><a href="{wa}" rel="noopener" target="_blank" style="background:#25d366;color:#fff;font-weight:700;padding:7px 14px;border-radius:20px">WhatsApp</a>'
               f'<a href="tel:+{dig if dig.startswith("55") else "55" + dig}" style="border:1px solid #ccc;color:#222;font-weight:700;padding:6px 14px;border-radius:20px">Ligar</a></p>')
    return (f'<article id="{c["id"]}" style="display:flex;flex-wrap:wrap;gap:18px;border:1px solid #e3e3e3;border-radius:10px;padding:16px;margin:0 0 18px;background:#fff{";opacity:.6" if vend else ""}">{img}'
            f'<div style="flex:1 1 260px"><p class="evm" style="margin:0">{tag}<span>Publicado em {fdate(c["publicado"])}</span></p>'
            f'<h2 style="font-size:20px;margin:6px 0 2px">{esc(c["titulo"])}</h2>{preco}{paragrafos(c["corpo"])}{contato}</div></article>')

def pagina_classificados(cs, ns):
    lista = ''.join(anuncio(c) for c in cs) or '<p>Nenhum anúncio no momento.</p>'
    body = ('<h1 class="ptitle">Classificados</h1>'
            '<p class="lead">Bikes, peças, acessórios e equipamentos à venda. A negociação é feita direto com o anunciante; '
            'o Mountain Bike Brasília não intermedeia as vendas. Para anunciar, fale conosco na página de <a href="/contato/">Contato</a>.</p>' + lista)
    og = cs[0].get('imagem') if cs else None
    escreve('/classificados/', layout('Classificados', body, '/classificados/', ns, 'Classificados do Mountain Bike Brasília: bikes, peças, acessórios e equipamentos à venda.', og, 'classificados'))

# ---------- álbuns de fotos novos (conteudo/fotos/*.json)
def albuns():
    pasta = os.path.join(RAIZ, 'conteudo', 'fotos')
    out = []
    if not os.path.isdir(pasta): return out
    for f in sorted(os.listdir(pasta)):
        if not f.endswith('.json'): continue
        slug = f[:-5]
        if not re.match(r'[a-z0-9-]+$', slug): raise SystemExit(f'conteudo/fotos/{f}: nome deve ser slug minúsculo, sem acento')
        a = json.load(open(os.path.join(pasta, f), encoding='utf-8'))
        if not a.get('titulo') or not a.get('fotos'): raise SystemExit(f'conteudo/fotos/{f}: faltam titulo ou fotos')
        pag = os.path.join(RAIZ, 'fotos', slug, 'index.html')
        if os.path.exists(pag) and MARCA not in open(pag, encoding='utf-8').read():
            raise SystemExit(f'conteudo/fotos/{f}: já existe um álbum antigo em /fotos/{slug}/; escolha outro nome')
        base = f'/imagens/fotos/{slug}/'
        for x in a['fotos']:
            for q in (x['arquivo'], 'thumbs/' + x['arquivo']):
                if not os.path.exists(os.path.join(RAIZ, base.strip('/'), q)): raise SystemExit(f'conteudo/fotos/{f}: imagem não encontrada: {base}{q}')
        a.update(slug=slug, url=f'/fotos/{slug}/', base=base, capa=base + a.get('capa', a['fotos'][0]['arquivo']))
        out.append(a)
    return out

def pagina_album(a, ns):
    g = 'n-' + a['slug']
    fotos = ''.join(f'<a href="{a["base"]}{esc(x["arquivo"])}" class="lb" data-g="{g}" title="{esc(x.get("legenda", ""))}">'
                    f'<img src="{a["base"]}thumbs/{esc(x["arquivo"])}" alt="{esc(x.get("legenda", ""))}" loading="lazy"></a>' for x in a['fotos'])
    desc = f'<p>{esc(a["descricao"])}</p>' if a.get('descricao') else ''
    body = (f'<nav class="crumbs" aria-label="Você está em"><a href="/">Home</a> <span>›</span> <a href="/midia/#fotos">Mídia</a> <span>›</span> <span>{esc(a["titulo"])}</span></nav>'
            f'<article class="post"><h1>{esc(a["titulo"])}</h1><div class="body">{desc}<div class="gallery">{fotos}</div></div></article>')
    h = layout(a['titulo'], body, a['url'], ns, a.get('descricao', ''), a['capa'], 'midia')
    h = re.sub(r'<main id="conteudo">(.*)</main><aside class="side">.*?</aside>', lambda m: '<main id="conteudo" class="solo">' + m.group(1) + '</main>', h, count=1, flags=re.S)
    escreve(a['url'], h.replace('<html', MARCA + '<html', 1))

def bloco_midia(als):
    if not als: return ''
    n = sum(len(a['fotos']) for a in als)
    cards = ''.join(f'<a class="ac" href="{a["url"]}"><span class="im"><img src="{esc(a["capa"])}" alt="" loading="lazy"></span>'
                    f'<span class="ov"><b>{esc(a["titulo"])}</b><small>{len(a["fotos"])} fotos</small></span></a>' for a in als)
    return (f'<section class="yr" id="novos"><h2>Novos álbuns<small>{len(als)} {"álbum" if len(als) == 1 else "álbuns"} · {n} fotos</small></h2>'
            f'<div class="agrid">{cards}</div></section>')

def main():
    ns = todas()
    for i, n in enumerate(ns): pagina_noticia(n, ns, i)
    extra = pagina_lista(ns)
    evs = calendario.proximos()
    agenda = [x for x in evs if x.get('grupo') != 'audax'] or evs
    escreve('/calendario/', layout('Calendário de eventos de ciclismo', calendario.pagina(), '/calendario/', ns,
                                   'Calendário de eventos, passeios, provas e campeonatos de ciclismo e mountain bike.', section='calendario'))
    injeta('/', bloco_home(ns, agenda), '<main id="conteudo">', ns, h1_arquivo='<h2 class="ptitle arq">Do arquivo do site (2012–2013)</h2>')
    injeta('/noticias/', bloco_noticias(ns), '<div class="list">', ns, antes_de=True)
    for sl, alvo in (('df', 'df'),):
        if os.path.exists(os.path.join(RAIZ, 'noticias', sl, 'index.html')):
            sub = [n for n in ns if onde(n) == alvo]
            injeta(f'/noticias/{sl}/', bloco_noticias(sub), '<div class="list">', ns, antes_de=True)
    als = albuns()
    for a in als: pagina_album(a, ns)
    injeta('/midia/', bloco_midia(als), '<section class="yr" id="y', [], antes_de=True)
    cs = classificados()
    pagina_classificados(cs, ns)
    busca(ns)
    sitemap([n['url'] for n in reversed(ns)] + extra + [a['url'] for a in als] + ['/classificados/'])
    print(f'{len(ns)} notícias, {len(als)} álbuns novos, {len(evs)} eventos futuros, {len(cs)} classificados. OK')

if __name__ == '__main__':
    main()
