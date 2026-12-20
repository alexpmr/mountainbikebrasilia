#!/usr/bin/env python3
"""Gera o site estatico do Mountain Bike Brasilia a partir do dump do WordPress (dump.json)."""
import json, re, os, html, shutil, collections, datetime, php_unserialize, classify, calendario, escopo, trilhas

OUT = '/home/claude/mountainbikebrasilia'
BASE = 'https://www.mountainbikebrasilia.com.br'
PER_PAGE = 10
MESES = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']

d = json.load(open('/home/claude/build/dump.json'))
P = {p['ID']: p for p in d['mt_posts']}
for _p in P.values():  # correcao de autoria pedida pelo dono do site
    for _k in ('post_content', 'post_excerpt'):
        if _p.get(_k): _p[_k] = re.sub(r'(?i)(por\s+)Andr(?:é|e|&eacute;)\s+Ramos', lambda m: m.group(1) + 'Alex Rodrigues', _p[_k])
pub = lambda p: p['post_status'] == 'publish'
# trilhas cujo arquivo GPX não existe mais no servidor (404) foram descartadas a pedido do dono do site
DESCARTADAS = {'174', '178', '405', '432', '1507', '4806', '4812', '4833'}
posts = sorted([p for p in d['mt_posts'] if p['post_type'] == 'post' and pub(p) and p['ID'] not in DESCARTADAS], key=lambda p: p['post_date'], reverse=True)
pages = [p for p in d['mt_posts'] if p['post_type'] == 'page' and pub(p)]
meta = collections.defaultdict(dict)
for m in d['mt_postmeta']:
    meta[m['post_id']][m['meta_key']] = m['meta_value']

# ---- taxonomia
terms = {t['term_id']: t for t in d['mt_terms']}
tax = {t['term_taxonomy_id']: t for t in d['mt_term_taxonomy']}
post_cats = collections.defaultdict(list)
for r in d['mt_term_relationships']:
    t = tax.get(r['term_taxonomy_id'])
    if t and t['taxonomy'] == 'category':
        post_cats[r['object_id']].append(terms[t['term_id']])
ESCOPO = {p['ID']: escopo.escopo(p) for p in posts}
TOPIC = {p['ID']: classify.classify(p, {c['slug'] for c in post_cats.get(p['ID'], [])}) for p in posts}
CATS = {c['term_id']: c for c in d['mt_terms'] if any(t['term_id'] == c['term_id'] and t['taxonomy'] == 'category' for t in d['mt_term_taxonomy'])}

# ---- galerias
MISSING_GAL = {'couriers','giant_650b','tororo_03-08','renovo','bmc_absalon','renovatia'}  # nao existem no backup
GAL = {g['gid']: g for g in d['mt_ngg_gallery'] if g['path'].rstrip('/').split('/')[-1] not in MISSING_GAL}
PICS = collections.defaultdict(list)
PICBY = {}
for p in d['mt_ngg_pictures']:
    PICBY[p['pid']] = p
    if p['exclude'] != '1':
        PICS[p['galleryid']].append(p)
for k in PICS:
    PICS[k].sort(key=lambda p: (int(p['sortorder'] or 0), int(p['pid'])))

# ---- urls
def page_path(p):
    parts = [p['post_name']]
    par = p['post_parent']
    while par and par != '0' and par in P:
        parts.append(P[par]['post_name']); par = P[par]['post_parent']
    return '/' + '/'.join(reversed(parts)) + '/'
def old_post_path(p):
    y, m, dd = p['post_date'][:10].split('-')
    return f"/{y}/{m}/{dd}/{p['post_name']}/"
def post_path(p):
    # novo formato: /noticias/<slug>/ ou /trilhas/<slug>/ (sem data na URL)
    return f"/{post_section(p)}/{p['post_name']}/"
def cat_path(c): return f"/category/{c['slug']}/"
NEWS_SLUGS = ['noticias', 'trilhas-e-rumos', 'artigos', 'dicas-e-truques']   # tudo isso vira "Notícias"
CAT_LABEL = {'trilhas-e-rumos': 'Relatos', 'dicas-e-truques': 'Dicas'}
def catname(c): return CAT_LABEL.get(c['slug'], c['name'])
def post_section(p):
    sl = {c['slug'] for c in post_cats.get(p['ID'], [])}
    if sl & set(NEWS_SLUGS): return 'noticias'
    if sl & {'trilhas', 'cicloviagens'}: return 'trilhas'
    return 'noticias'
def yt_id(p):
    m = re.search(r'(?:youtube(?:-nocookie)?\.com/(?:embed/|v/|watch\?[^"\s]*?v=)|youtu\.be/)([A-Za-z0-9_-]{11})', p['post_content'])
    return m.group(1) if m else None
URL_BY_ID = {p['ID']: post_path(p) for p in posts}
OLD2NEW = {old_post_path(p): post_path(p) for p in posts}
assert len(set(OLD2NEW.values())) == len(OLD2NEW), 'slugs repetidos'
OLD2NEW.update({old_post_path(p): '/tracklogs/' for p in d['mt_posts'] if p['ID'] in DESCARTADAS})
URL_BY_ID.update({p['ID']: page_path(p) for p in pages})
GAL_URL = {}
for g in d['mt_ngg_gallery']:
    pid = g['pageid']
    if pid in URL_BY_ID: GAL_URL[g['gid']] = URL_BY_ID[pid]

MISSING_GPX = {'efgoyaz_2013_1_dia.gpx', 'efgoyaz_2013_2_dia.gpx', 'efgoyaz_2013_3_dia.gpx'}

def esc(s): return html.escape(s or '', quote=True)
def fdatetime(s):
    return fdate(s) + ' às ' + s[11:16].replace(':', 'h')
def fdate(s):
    y, m, dd = map(int, s[:10].split('-'))
    return f"{dd} de {MESES[m-1]} de {y}"
def rel(u):
    return re.sub(r'https?://(www\.)?mountainbikebrasilia\.com\.br', '', u or '')

# ---- anexos / miniaturas
FB = {}
def attachment_thumb(aid):
    # usa a imagem original; guarda um tamanho menor como alternativa caso o original falte no servidor
    a = P.get(aid)
    if not a: return None
    full = rel(a['guid'])
    mt = meta[aid].get('_wp_attachment_metadata') or ''
    m = re.search(r's:4:"file";s:\d+:"([^"]+)"', mt)
    if m:
        d = '/uploads/' + os.path.dirname(m.group(1)) + '/'
        sz = sorted((int(w), fl) for nm, fl, w in re.findall(r's:\d+:"([\w-]+)";a:\d+:\{s:4:"file";s:\d+:"([^"]+)";s:5:"width";i:(\d+);', mt))
        if sz: FB[full] = ' '.join(d + fl for w, fl in reversed(sz))
    return full
def thumb_img(th):
    if not th: return '<span class="noimg" aria-hidden="true">MtBB</span>'
    fb = FB.get(th)
    return f'<img src="{esc(th)}" alt="" loading="lazy"' + (f' data-fb="{esc(fb)}"' if fb else '') + ' onerror="mtbbFb(this)">'
def strip_tags(s):
    s = re.sub(r'\[/?[a-zA-Z_][^\]]*\]', ' ', s)
    s = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()
def excerpt(p, n=45):
    t = p['post_excerpt'] and strip_tags(p['post_excerpt']) or strip_tags(p['post_content'])
    w = t.split(' ')
    return ' '.join(w[:n]) + (' …' if len(w) > n else '')
MISSING_COVER = set(l.strip() for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'missing_cover.txt')) if l.strip())
def _missing_cover(u):
    return bool(u) and re.sub(r'^/?(?:wp-content/)?uploads/', '', u) in MISSING_COVER
def post_thumb(p):
    tid = meta[p['ID']].get('_thumbnail_id')
    if tid:
        t = attachment_thumb(tid)
        if t and not _missing_cover(t): return t
    # sem capa valida: usa a primeira imagem do texto que exista no servidor
    for m in re.finditer(r'<img[^>]+src="([^"]+)"', p['post_content']):
        u = rel(m.group(1)).replace('wp-content/uploads/', 'uploads/').replace('/wp-content/uploads/', '/uploads/')
        if u.startswith('/wp-content/'): u = u.replace('/wp-content/', '/', 1)
        if u.startswith('http') or _missing_cover(u) or any(x in u for x in MISSING_IMG): continue
        return u
    return None

# ---- conteudo
BLOCK = re.compile(r'^\s*<(p|div|h[1-6]|ul|ol|table|blockquote|figure|iframe|pre|script|hr|li|object|embed|form|section|!--)', re.I)
def autop(t):
    t = t.replace('\r\n', '\n').replace('\r', '\n').strip()
    chunks = re.split(r'\n\s*\n', t)
    out = []
    for c in chunks:
        c = c.strip()
        if not c: continue
        if BLOCK.match(c): out.append(c)
        else: out.append('<p>' + c.replace('\n', '<br>\n') + '</p>')
    return '\n'.join(out)

def gallery_html(gid):
    g = GAL.get(gid)
    if not g: return ''
    cells = []
    for p in PICS.get(gid, []):
        full = f"/{g['path']}/{p['filename']}"
        th = f"/{g['path']}/thumbs/thumbs_{p['filename']}"
        cap = esc(p['description'] or p['alttext'] or '')
        cells.append(f'<a href="{esc(full)}" class="lb" data-g="g{gid}" title="{cap}"><img src="{esc(th)}" alt="{cap}" loading="lazy"></a>')
    return f'<div class="gallery">{"".join(cells)}</div>'

def album_html(aid):
    al = next((a for a in d['mt_ngg_album'] if a['id'] == aid), None)
    if not al: return ''
    try: order = php_unserialize.loads(al['sortorder'])
    except Exception: order = []
    ids = [str(v) for v in (order.values() if isinstance(order, dict) else order)]
    cards = []
    for gid in ids:
        g = GAL.get(gid)
        if not g: continue
        pv = PICBY.get(g['previewpic'])
        fn = pv['filename'] if pv else (PICS[gid][0]['filename'] if PICS.get(gid) else None)
        img = f'<img src="/{esc(g["path"])}/{esc(fn)}" data-fb="/{esc(g["path"])}/thumbs/thumbs_{esc(fn)}" alt="" loading="lazy" onerror="mtbbFb(this)">' if fn else ''
        url = GAL_URL.get(gid)
        n = len(PICS.get(gid, []))
        inner = f'{img}<span class="t">{esc(g["title"] or g["name"])}</span><span class="n">{n} fotos</span>'
        cards.append(f'<a class="card" href="{url}">{inner}</a>' if url else f'<span class="card">{inner}</span>')
    return f'<div class="album">{"".join(cards)}</div>' if cards else ''

def gpx_html(url):
    url = rel(url)
    if os.path.basename(url).lower() in MISSING_GPX: return ''
    url = url.replace('tororo_new.gpx', 'tororo.gpx')
    return (f'<div class="gpxmap" data-gpx="{esc(url)}"><div class="map"></div><div class="elev"></div>'
            f'<p class="stats"></p><p class="dl"><a href="{esc(url)}" download>Baixar tracklog ({esc(os.path.basename(url))})</a></p></div>')

def caption_sub(m):
    attrs, inner = m.group(1), m.group(2)
    al = re.search(r'align="(\w+)"', attrs)
    img = re.search(r'(<a [^>]*>\s*)?<img[^>]*>(\s*</a>)?', inner, re.S)
    if not img: return inner
    tag = img.group(0)
    text = inner.replace(tag, '', 1).strip()
    cls = (al.group(1) if al else 'alignnone')
    cap = f'<figcaption>{text}</figcaption>' if text else ''
    return f'<figure class="wp-caption {cls}">{tag}{cap}</figure>'

def render(content):
    c = content
    c = re.sub(r'\[caption([^\]]*)\](.*?)\[/caption\]', caption_sub, c, flags=re.S)
    c = re.sub(r'\[nggallery id=["\']?(\d+)["\']?[^\]]*\]', lambda m: '\n\n' + gallery_html(m.group(1)) + '\n\n', c)
    c = re.sub(r'\[album id=["\']?(\d+)["\']?[^\]]*\]', lambda m: '\n\n' + album_html(m.group(1)) + '\n\n', c)
    c = re.sub(r'\[sgpx[^\]]*gpx=["\']([^"\']+)["\'][^\]]*\]', lambda m: '\n\n' + gpx_html(m.group(1)) + '\n\n', c)
    c = re.sub(r'\[/?(poll|tubepress|WP_CLASSIFIED|jazzy|wpgmza|gallery)[^\]]*\]', '', c)
    c = re.sub(r'<!--\s*ddpl \d+\s*-->', '', c)
    c = autop(c)
    # links internos
    c = re.sub(r'https?://(www\.)?mountainbikebrasilia\.com\.br/\?p=(\d+)', lambda m: URL_BY_ID.get(m.group(2), '/'), c)
    c = re.sub(r'https?://(www\.)?mountainbikebrasilia\.com\.br/\?page_id=(\d+)', lambda m: URL_BY_ID.get(m.group(2), '/'), c)
    c = re.sub(r'https?://(www\.)?mountainbikebrasilia\.com\.br/\?cat=(\d+)', lambda m: cat_path(CATS[m.group(2)]) if m.group(2) in CATS else '/', c)
    c = re.sub(r'(<iframe[^>]*\ssrc=["\'])http://', r'\1https://', c)
    c = rel_all(c)
    c = re.sub(r'(href=["\'])(/\d{4}/\d\d/\d\d/[^"\'/?#]+/?)', lambda m: m.group(1) + OLD2NEW.get(m.group(2) if m.group(2).endswith('/') else m.group(2) + '/', m.group(2)), c)
    c = re.sub(r'<a [^>]*href=["\']/\d{4}/\d\d/\d\d/[^"\'/?#]+/?["\'][^>]*>(.*?)</a>', lambda m: m.group(0) if False else m.group(1), c, flags=re.S)
    # galerias NextGEN "attach_to_post": o conteudo nao existe no backup -> remove o marcador e o titulo orfao
    c = re.sub(r'<img[^>]*nextgen-attach_to_post[^>]*>', '', c)
    c = re.sub(r'<(h[1-6]|p|strong|b)>\s*(?:<(?:strong|b)>)?\s*(?:Galeria|Fotos|Mais fotos)[^<]{0,30}:?\s*(?:</(?:strong|b)>)?\s*</\1>\s*(?:<br\s*/?>\s*)*(?=\s*(?:</p>)?\s*$)', '', c.rstrip()) if 'ngg_displayed' not in c else c
    c = re.sub(r'<a [^>]*href="(?:/nextgen-attach_to_post/|/wp-admin/)[^"]*"[^>]*>(.*?)</a>', r'\1', c, flags=re.S)
    c = re.sub(r'(<img\b)(?![^>]*\bloading=)', r'\1 loading="lazy"', c)
    c = re.sub(r'\s(width|height)="\d+"', '', c)  # CSS controla tamanho
    return c
def rel_all(c): return re.sub(r'https?://(www\.)?mountainbikebrasilia\.com\.br', '', c)

# ---- layout
QUEM_DESC = 'Quem somos: o Mountain Bike Brasília, grupo de pedais, trilhas e cicloviagens em Brasília desde 2001.'
QUEM_FIG = '<style>.qs{position:relative;line-height:0}.qs .qp{position:absolute;border-radius:8px;cursor:help;outline:none}.qs .qp b{position:absolute;left:50%;bottom:100%;transform:translate(-50%,-4px);background:#000;color:#ffcc00;font:700 13px/1.2 system-ui;padding:4px 9px;border-radius:5px;white-space:nowrap;opacity:0;pointer-events:none;transition:opacity .15s}.qs .qp:hover,.qs .qp:focus{box-shadow:0 0 0 2px #ffcc00}.qs .qp:hover b,.qs .qp:focus b{opacity:1}</style><figure class="wp-caption alignnone"><div class="qs"><a href="/imagens/quem-somos-2004.jpg?v=2"><img loading="lazy" alt="Integrantes do Mountain Bike Brasília, de camisa amarela, com as bicicletas numeradas numa estrada de terra no cerrado" src="/imagens/quem-somos-2004.jpg?v=2" width="1600" height="1200" style="width:100%;height:auto"></a><span class="qp" tabindex="0" title="Danilo" aria-label="Danilo" style="left:5.8%;top:26%;width:10%;height:20.6%"><b>Danilo</b></span><span class="qp" tabindex="0" title="Simone" aria-label="Simone" style="left:16.3%;top:32.2%;width:7.5%;height:14.4%"><b>Simone</b></span><span class="qp" tabindex="0" title="Paula" aria-label="Paula" style="left:23.8%;top:28.3%;width:7.5%;height:19.4%"><b>Paula</b></span><span class="qp" tabindex="0" title="Alex" aria-label="Alex" style="left:33.3%;top:25.6%;width:10%;height:22.2%"><b>Alex</b></span><span class="qp" tabindex="0" title="Henrique" aria-label="Henrique" style="left:51.3%;top:26.1%;width:10.8%;height:22.8%"><b>Henrique</b></span><span class="qp" tabindex="0" title="Alexandre Padilha" aria-label="Alexandre Padilha" style="left:61%;top:27.2%;width:6.9%;height:20.6%"><b>Alexandre Padilha</b></span><span class="qp" tabindex="0" title="Valéria" aria-label="Valéria" style="left:71.3%;top:31.7%;width:10.8%;height:13.9%"><b>Valéria</b></span><span class="qp" tabindex="0" title="Daniel" aria-label="Daniel" style="left:73.3%;top:45%;width:10%;height:21.7%"><b>Daniel</b></span></div><figcaption>A turma do Mountain Bike Brasília numa prova em 1º de maio de 2004. Passe o mouse (ou toque) sobre as pessoas para ver os nomes. Pelo número da placa: Danilo (64), Simone (entre o Danilo e a Paula), Paula (79), Alex (72), Henrique (66), Alexandre Padilha (45), Valéria (atrás do Daniel), Daniel (71).</figcaption></figure>'
MENU = [('Home', '/', 'home'), ('Quem somos', '/quem-somos/', 'quem'), ('Notícias', '/noticias/', 'noticias'),
        ('Trilhas', '/tracklogs/', 'trilhas'), ('Calendário', '/calendario/', 'calendario'), ('Mídia', '/midia/', 'midia'), ('Classificados', '/classificados/', 'classificados'), ('Contato', '/contato/', 'contato')]
def section_of(path):
    if path == '/': return 'home'
    if path.startswith('/noticias/') or any(path.startswith(f'/category/{x}/') for x in NEWS_SLUGS): return 'noticias'
    if path.startswith('/tracklogs/') or path.startswith('/category/trilhas/') or path.startswith('/category/cicloviagens/'): return 'trilhas'
    if path.startswith('/midia/') or path.startswith('/fotos/'): return 'midia'
    if path.startswith('/calendario/'): return 'calendario'
    if path.startswith('/quem-somos/'): return 'quem'
    if path.startswith('/contato/'): return 'contato'
    return ''
RECENT = posts[:7]
def sidebar():
    rec = ''.join(f'<li><a href="{post_path(p)}">{esc(p["post_title"])}</a><small>{fdate(p["post_date"])}</small></li>' for p in RECENT)
    return ('<aside class="side"><section><h3>Pesquisar</h3><form class="sf" action="/busca/" method="get" role="search"><input name="q" type="search" placeholder="Buscar no site" aria-label="Buscar no site"><button>Buscar</button></form></section>'
            '<section><h3>Explorar</h3><ul class="links"><li><a href="/noticias/">Notícias, relatos e artigos</a></li><li><a href="/tracklogs/">Trilhas e tracklogs (GPX)</a></li><li><a href="/calendario/">Calendário de eventos</a></li>'
            '<li><a href="/midia/#fotos">Álbuns de fotos</a></li><li><a href="/midia/#videos">Vídeos</a></li><li><a href="/quem-somos/">Quem somos</a></li></ul></section>'
            f'<section><h3>Mais recentes</h3><ul class="recent">{rec}</ul></section></aside>')
def crumbs(items):
    return '<nav class="crumbs" aria-label="Você está em">' + ' <span>›</span> '.join(f'<a href="{u}">{esc(n)}</a>' if u else f'<span>{esc(n)}</span>' for n, u in items) + '</nav>'
def layout(title, body, path, desc='', extra_head='', extra_body='', og_img=None, section=None, side=True):
    sec = section if section is not None else section_of(path)
    nav = ''.join(f'<a href="{u}"{" class=on aria-current=page" if k == sec else ""}>{esc(n)}</a>' for n, u, k in MENU)
    full_title = 'Mountain Bike Brasília' if path == '/' else f'{title} « Mountain Bike Brasília'
    desc = esc(desc or 'Mountain bike e cicloturismo em Brasília: trilhas, tracklogs, relatos, fotos e notícias.')
    canon = BASE + path
    img = f'<meta property="og:image" content="{BASE}{esc(og_img)}">' if og_img and og_img.startswith('/') else f'<meta property="og:image" content="{BASE}/assets/compartilhar.png?v=2"><meta property="og:image:width" content="600"><meta property="og:image:height" content="600">'
    main = f'<div class="cols"><main id="conteudo">{body}</main>{sidebar()}</div>' if side else f'<main id="conteudo" class="solo">{body}</main>'
    return f'''<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title><meta name="description" content="{desc}"><meta name="theme-color" content="#ffcc00">
<link rel="canonical" href="{canon}"><link rel="icon" href="/assets/favicon.ico?v=2" sizes="any"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<meta property="og:title" content="{esc(full_title)}"><meta property="og:description" content="{desc}"><meta property="og:type" content="website"><meta property="og:url" content="{canon}">{img}
<script>document.documentElement.className="js"</script><link rel="stylesheet" href="/assets/site.css?v=20261210a">{extra_head}</head><body>
<a class="skip" href="#conteudo">Ir para o conteúdo</a>
<div class="wrap"><header><a href="/" class="logo"><img src="/assets/logo.png" alt="Mountain Bike Brasília — Mountain bike and beer…"></a></header>
<div class="bar"><button class="burger" aria-label="Abrir menu" aria-expanded="false">☰ Menu</button><nav id="menu">{nav}</nav>
<form class="nsf" action="/busca/" method="get" role="search"><input name="q" type="search" placeholder="Buscar…" aria-label="Buscar no site"></form></div>
{main}
<footer><div class="fcols"><div><strong>Mountain Bike Brasília</strong><br>Pedais, trilhas e cicloviagens desde 2001.</div>
<div><a href="/noticias/">Notícias</a> · <a href="/tracklogs/">Trilhas</a> · <a href="/calendario/">Calendário</a> · <a href="/midia/">Mídia</a> · <a href="/classificados/">Classificados</a> · <a href="/contato/">Contato</a></div></div>
<p>Por Alex Rodrigues, 2026</p></footer></div>
<button class="totop" aria-label="Voltar ao topo" hidden>↑</button>
<script src="/assets/lightbox.js?v=20261209b" defer></script><script src="/assets/site.js?v=20261210t" defer></script>{extra_body}</body></html>'''

MISSING_IMG = ('logo-doe-bicicleta-rodas-da-paz-grande.jpg', 'Campanha-DoeBicicleta-Rodas-da-Paz-Sudoeste-Doadores-350x2251.jpg')
def fixmedia(t):
    for m in MISSING_IMG:
        t = re.sub(r'<a [^>]*' + re.escape(m) + r'[^>]*>\s*(<img[^>]*>)?\s*</a>', '', t)
        t = re.sub(r'<img[^>]*' + re.escape(m) + r'[^>]*>', '', t)
    return t.replace('wp-content/uploads/','uploads/').replace('wp-content/gallery/','gallery/')
def write(path, content):
    content = fixmedia(content)
    fp = os.path.join(OUT, path.strip('/'), 'index.html') if not path.endswith('.html') else os.path.join(OUT, path.strip('/'))
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(content)

GPX_ASSETS = ('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">',
              '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script><script src="/assets/gpx.js?v=3" defer></script>')

def topic_url(k): return '/tracklogs/' if k == 'trilhas' else f'/assunto/{k}/'
def tags_html(p):
    tipos = [c for c in post_cats.get(p['ID'], []) if c['slug'] != 'destaques']
    out = ''.join(f'<a class="tag tipo" href="{cat_path(c)}">{esc(catname(c))}</a>' for c in tipos)
    k = TOPIC.get(p['ID'])
    if k: out += f'<a class="tag" href="{topic_url(k)}">{esc(classify.NOME[k])}</a>'
    if post_section(p) == 'noticias' and ESCOPO.get(p['ID']) == 'df': out += '<a class="tag df" href="/noticias/df/">Distrito Federal</a>'
    return out
def meta_html(p):
    dt = p['post_date']
    return f'<p class="meta"><time datetime="{dt[:10]}T{dt[11:16]}">{fdatetime(dt)}</time></p><p class="tags">{tags_html(p)}</p>'
def item_html(p, big=False):
    th = post_thumb(p)
    img = thumb_img(th)
    dt = p['post_date']
    return (f'<article class="item{" big" if big else ""}"><a class="th" href="{post_path(p)}" tabindex="-1" aria-hidden="true">{img}</a><div class="tx">'
            f'<p class="meta"><time datetime="{dt[:10]}T{dt[11:16]}">{fdatetime(dt)}</time></p>'
            f'<h2><a href="{post_path(p)}">{esc(p["post_title"])}</a></h2>'
            f'<p class="ex">{esc(excerpt(p, 38 if big else 26))}</p><p class="tags">{tags_html(p)}</p></div></article>')

def pager_html(i, total, base):
    def href(n): return base if n == 1 else f'{base}page/{n}/'
    cur = i + 1
    nums = sorted({1, 2, total - 1, total} | set(range(cur - 2, cur + 3)))
    nums = [n for n in nums if 1 <= n <= total]
    parts, last = [], 0
    for n in nums:
        if n - last > 1: parts.append('<span class="gap">…</span>')
        parts.append(f'<span class="cur" aria-current="page">{n}</span>' if n == cur else f'<a href="{href(n)}">{n}</a>')
        last = n
    prev = f'<a class="pn" href="{href(cur-1)}" rel="prev">‹ Mais novas</a>' if cur > 1 else ''
    nxt = f'<a class="pn" href="{href(cur+1)}" rel="next">Mais antigas ›</a>' if cur < total else ''
    return f'<nav class="pager" aria-label="Paginação">{prev}{"".join(parts)}{nxt}</nav>'

def chips_html(active):
    tipos = [('/noticias/', 'Todas'), ('/category/noticias/', 'Notícias'), ('/category/trilhas-e-rumos/', 'Relatos'), ('/category/artigos/', 'Artigos'), ('/category/dicas-e-truques/', 'Dicas')]
    assuntos = [(topic_url(k), n) for k, n in classify.ASSUNTOS if k != 'trilhas']
    abr = [('/noticias/', 'Todo o país'), ('/noticias/df/', 'Distrito Federal')]
    row = lambda lab, items: f'<div class="chips"><span class="lab">{lab}</span>' + ''.join(f'<a href="{u}"{" class=on" if u == active else ""}>{esc(n)}</a>' for u, n in items) + '</div>'
    return row('Onde', abr) + row('Tipo', tipos) + row('Assunto', assuntos)

def paginate(title, items, base, desc='', intro='', chips='', hero=False, section=None):
    total = max(1, -(-len(items) // PER_PAGE))
    for i in range(total):
        chunk = items[i*PER_PAGE:(i+1)*PER_PAGE]
        path = base if i == 0 else f'{base}page/{i+1}/'
        nav = pager_html(i, total, base) if total > 1 else ''
        head = f'<h1 class="ptitle">{esc(title)}</h1>' if base != '/' else '<h1 class="ptitle">Últimas publicações</h1>'
        cards = ''.join(item_html(p, big=(hero and i == 0 and j == 0)) for j, p in enumerate(chunk))
        body = head + intro + chips + f'<div class="list">{cards}</div>' + nav + f'<p class="count">{len(items)} publicações · página {i+1} de {total}</p>'
        write(path, layout(title if i == 0 else f'{title} — página {i+1}', body, path, desc, section=section))

SEARCH = []
def add_search(title, url, p, kind):
    SEARCH.append({'t': title, 'u': url, 'd': kind, 'x': strip_tags(p['post_content'])[:500]})

def main():
    if os.path.exists(OUT):
        for n in os.listdir(OUT):
            if n in ('.git', 'tools', 'README.md', '.gitignore', 'conteudo', 'imagens'): continue
            shutil.rmtree(os.path.join(OUT, n)) if os.path.isdir(os.path.join(OUT, n)) else os.remove(os.path.join(OUT, n))
    os.makedirs(OUT + '/assets', exist_ok=True)
    src = '/home/claude/build/assets/'
    for f in os.listdir(src): shutil.copy(src + f, OUT + '/assets/' + f)

    # posts
    idx_by_topic = collections.defaultdict(list)
    for i, p in enumerate(posts): idx_by_topic[TOPIC[p['ID']]].append(i)
    for i, p in enumerate(posts):
        body_html = render(p['post_content'])
        has_gpx = 'class="gpxmap"' in body_html
        newer = posts[i-1] if i > 0 else None
        older = posts[i+1] if i + 1 < len(posts) else None
        pn = '<div class="prevnext">' + (f'<a class="pv" href="{post_path(older)}"><small>‹ Anterior</small>{esc(older["post_title"])}</a>' if older else '<span></span>') + \
             (f'<a class="nx" href="{post_path(newer)}"><small>Próxima ›</small>{esc(newer["post_title"])}</a>' if newer else '<span></span>') + '</div>'
        sec = post_section(p)
        sec_name, sec_url = ('Trilhas', '/tracklogs/') if sec == 'trilhas' else ('Notícias', '/noticias/')
        cr = crumbs([('Home', '/'), (sec_name, sec_url), (p['post_title'][:60] + ('…' if len(p['post_title']) > 60 else ''), None)])
        near = sorted((j for j in idx_by_topic[TOPIC[p['ID']]] if j != i), key=lambda j: abs(j - i))[:4]
        rel_html = ''
        if near:
            def rc(q):
                th = post_thumb(q)
                im = thumb_img(th)
                return f'<a class="rc" href="{post_path(q)}"><span class="rimg">{im}</span><span class="rt">{esc(q["post_title"])}</span><small>{fdate(q["post_date"])}</small></a>'
            rel_html = '<section class="related"><h2>Leia também</h2><div class="rel">' + ''.join(rc(posts[j]) for j in sorted(near)) + '</div></section>'
        body = f'{cr}<article class="post"><h1>{esc(p["post_title"])}</h1>{meta_html(p)}<div class="body">{body_html}</div></article>{rel_html}{pn}'
        ex, eb = GPX_ASSETS if has_gpx else ('', '')
        write(post_path(p), layout(p['post_title'], body, post_path(p), excerpt(p, 30), ex, eb, post_thumb(p), section=sec))
        add_search(p['post_title'], post_path(p), p, fdate(p['post_date']))

    # paginas
    for p in pages:
        if p['post_name'] in ('wpcareers', 'bicicletas-roubadas', 'busca', 'fotos', 'videos'): continue
        path = page_path(p)
        c = p['post_content']
        if p['post_name'] == 'tracklogs':
            write('/tracklogs/', layout('Trilhas e tracklogs', trilhas.pagina(track_items()), '/tracklogs/', 'Mapa interativo das trilhas e cicloviagens de Brasília, Goiás e outras regiões, com tracklogs GPX.', '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">', '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script><script src="/assets/gpx.js?v=3" defer></script><script src="/assets/trilhas.js?v=3" defer></script>', section='trilhas', side=False))
            continue
        elif p['post_name'] == 'contato':
            body_html = ('<p>Fale com o Mountain Bike Brasília pelo WhatsApp.</p><p><a href="https://wa.me/5561984023634" style="display:inline-flex;align-items:center;gap:10px;max-width:100%;box-sizing:border-box;padding:12px 16px;border-radius:10px;background:#25d366;color:#102819;font-weight:700;text-decoration:none"><img src="/assets/whatsapp.svg" width="24" height="24" alt="" style="width:24px;height:24px;flex:none;margin:0"><span>Enviar mensagem no WhatsApp</span></a></p><p>(61) 98402-3634</p>'
                         '<figure class="contato-foto" style="max-width:240px;margin:18px 0"><img style="width:100%;height:auto;display:block;border-radius:8px" src="/imagens/alex-rodrigues.jpg" alt="Alex Rodrigues de bike, com a camisa do Mountain Bike Brasília, à beira do Lago Paranoá" width="720" height="1280"><figcaption style="font-size:14px;color:#333">'
                         'Alex Rodrigues</figcaption></figure>')
        elif p['post_name'] == 'videos':
            body_html = '<p>Os vídeos do Mountain Bike Brasília estão no nosso canal do YouTube.</p>'
        else:
            body_html = render(c)
        if p['post_name'] == 'quem-somos':  # foto trocada em dez/2026 (imagens/quem-somos-2004.jpg)
            body_html = re.sub(r'<figure class="wp-caption alignnone">.*?</figure>', lambda m: QUEM_FIG, body_html, count=1, flags=re.S)
        if not strip_tags(body_html) and 'gallery' not in body_html and 'album' not in body_html: continue
        is_gal = 'class="gallery"' in body_html
        cr = crumbs([('Home', '/'), ('Mídia', '/midia/#fotos'), (p['post_title'], None)]) if is_gal else ''
        write(path, layout(p['post_title'], f'{cr}<article class="post"><h1>{esc(p["post_title"])}</h1><div class="body">{body_html}</div></article>', path, (QUEM_DESC if p['post_name'] == 'quem-somos' else excerpt(p, 30)), section=('midia' if is_gal else None), side=not is_gal))
        add_search(p['post_title'], path, p, 'Página')

    # home + categorias + noticias + assuntos
    paginate('Home', posts, '/', hero=True, section='home')
    news = [p for p in posts if post_section(p) == 'noticias']
    intro_n = '<p class="lead">Notícias, relatos de pedais, artigos e dicas — tudo em um só lugar. Use os filtros para navegar por tipo ou por assunto.</p>'
    paginate('Notícias', news, '/noticias/', 'Notícias, relatos, artigos e dicas sobre mountain bike e ciclismo.', intro_n, chips_html('/noticias/'), section='noticias')
    for sl, nome, alvo in (('df', 'Notícias do Distrito Federal', 'df'),):
        its = [p for p in news if ESCOPO[p['ID']] == alvo]
        ln = {'df': 'Só o que acontece em Brasília e no Distrito Federal: ciclovias, eventos, segurança e o dia a dia dos ciclistas locais.', 'brasil': 'Notícias, lançamentos, competições e mobilidade de outras cidades, do Brasil e do mundo.'}[sl]
        paginate(nome, its, f'/noticias/{sl}/', ln, f'<p class="lead">{ln}</p>', chips_html(f'/noticias/{sl}/'), section='noticias')
    for cid, c in CATS.items():
        items = [p for p in posts if any(x['term_id'] == cid for x in post_cats.get(p['ID'], []))]
        if not items: continue
        if c['slug'] in NEWS_SLUGS:
            paginate(catname(c), items, cat_path(c), '', intro_n, chips_html(cat_path(c)), section='noticias')
        else:
            paginate(catname(c), items, cat_path(c), section=section_of(cat_path(c)))
    ASSUNTO_DESC = {'competicoes': 'Resultados, campeonatos, Tour de France, Copa do Mundo, atletas e bastidores do esporte.',
        'equipamentos': 'Lançamentos, testes, componentes, acessórios e tecnologia para quem pedala.',
        'mobilidade': 'Ciclovias, políticas públicas, cidades e o uso da bicicleta como transporte.',
        'seguranca': 'Acidentes, atropelamentos, furtos e segurança de quem pedala.',
        'eventos': 'Passeios, bicicletadas, workshops, feiras e desafios.',
        'dicas': 'Treino, saúde, manutenção e orientações para pedalar melhor.',
        'viagens': 'Cicloturismo, travessias e relatos de viagem de bicicleta.',
        'cultura': 'Arte, livros, filmes, design e curiosidades do mundo das bikes.',
        'mercado': 'Empresas, lojas, impostos, vendas e negócios do setor.'}
    for k, nome in classify.ASSUNTOS:
        if k == 'trilhas': continue
        items = [p for p in posts if TOPIC[p['ID']] == k]
        if items: paginate(nome, items, topic_url(k), ASSUNTO_DESC[k], f'<p class="lead">{ASSUNTO_DESC[k]}</p>', chips_html(topic_url(k)), section='noticias')

    write('/calendario/', layout('Calendário de eventos de ciclismo', calendario.pagina(), '/calendario/', 'Calendário de eventos, passeios, provas e campeonatos de ciclismo e mountain bike.', section='calendario'))
    # midia (fotos + videos)
    fotos_pg = next(p for p in pages if p['post_name'] == 'fotos')
    vids = [(p, yt_id(p)) for p in posts if yt_id(p)]
    vcards = ''.join(f'<a class="vc" data-s="{esc(p["post_title"].lower())}" href="{post_path(p)}"><span class="vimg"><img src="https://i.ytimg.com/vi/{y}/hqdefault.jpg" alt="" loading="lazy"><span class="play" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22"><path d="M8 5v14l11-7z" fill="currentColor"/></svg></span></span><span class="vt">{esc(p["post_title"])}</span><small>{fdate(p["post_date"])}</small></a>' for p, y in vids)
    fr = render(fotos_pg["post_content"])
    yrs, nalb, nfot = [], 0, 0
    for m in re.finditer(r'<h3>([^<]+)</h3>\s*<div class="album">(.*?)</div>', fr, re.S):
        cs = re.findall(r'<a class="card" href="([^"]+)">(<img[^>]*>)<span class="t">(.*?)</span><span class="n">(\d+) fotos</span></a>', m.group(2), re.S)
        if not cs: continue
        yrs.append((m.group(1).strip(), cs)); nalb += len(cs); nfot += sum(int(c[3]) for c in cs)
    ychips = ''.join(f'<a href="#y{y}">{y}<small>{len(cs)}</small></a>' for y, cs in yrs)
    ysecs = ''.join(f'<section class="yr" id="y{y}"><h2>{y}<small>{len(cs)} álbuns · {sum(int(c[3]) for c in cs)} fotos</small></h2><div class="agrid">' +
        ''.join(f'<a class="ac" href="{h}"><span class="im">{im}</span><span class="ov"><b>{t}</b><small>{n} fotos</small></span></a>' for h, im, t, n in cs) + '</div></section>' for y, cs in yrs)
    mb = (f'<div class="mhero"><h1>Mídia</h1><p>Fotos e vídeos de pedais, trilhas e eventos do Mountain Bike Brasília.</p>'
          f'<div class="mst"><div><b>{nalb}</b><span>álbuns</span></div><div><b>{format(nfot,',d').replace(',', '.')}</b><span>fotos</span></div><div><b>{len(vids)}</b><span>vídeos</span></div></div></div>' +
          '<div class="tabs pills" role="tablist"><a href="#fotos" data-tab="fotos" class="on">Fotos</a><a href="#videos" data-tab="videos">Vídeos</a></div>'
          f'<section id="fotos" class="tab on"><nav class="ychips" aria-label="Ir para o ano"><span>Ano</span>{ychips}</nav>{ysecs}</section>'
          f'<section id="videos" class="tab"><div class="vbar"><input id="vq" type="search" placeholder="Buscar vídeo pelo título…" aria-label="Buscar vídeo"><span id="vn">{len(vids)} vídeos</span></div><div class="vgrid2">{vcards}</div></section>'
          '<script>(function(){var q=document.getElementById("vq");if(!q)return;q.addEventListener("input",function(){var v=q.value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,""),n=0;document.querySelectorAll(".vc").forEach(function(c){var s=c.dataset.s.normalize("NFD").replace(/[\u0300-\u036f]/g,""),ok=s.indexOf(v)>=0;c.style.display=ok?"":"none";if(ok)n++});document.getElementById("vn").textContent=n+" vídeos"})})()</script>')
    write('/midia/', layout('Mídia — fotos e vídeos', mb, '/midia/', 'Álbuns de fotos e vídeos do Mountain Bike Brasília.', section='midia', side=False))
    for old, tgt in (('/fotos/', '/midia/#fotos'), ('/videos/', '/midia/#videos')):
        write(old, f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Mídia « Mountain Bike Brasília</title><link rel="canonical" href="{BASE}/midia/"><meta http-equiv="refresh" content="0; url={tgt}"><script>location.replace("{tgt}")</script></head><body><p>Esta página mudou para <a href="{tgt}">Mídia</a>.</p></body></html>')

    # busca, 404
    write('/busca/', layout('Busca', '<h1 class="ptitle">Busca</h1><form class="sf big" action="/busca/" method="get"><input name="q" type="search" id="bq" placeholder="Buscar no site" autofocus><button>Buscar</button></form><div id="res"></div>', '/busca/', '', '', '<script src="/assets/search.js" defer></script>'))
    write('/404.html', layout('Página não encontrada', '<h1 class="ptitle">Página não encontrada</h1><p>O endereço não existe mais. Use o menu ou a <a href="/busca/">busca</a>.</p>', '/404/'))
    open(OUT + '/assets/search.json', 'w').write(fixmedia(json.dumps(SEARCH, ensure_ascii=False, separators=(',', ':'))))

    # sitemap, robots, htaccess
    urls = [BASE + '/', BASE + '/calendario/'] + [BASE + post_path(p) for p in posts]
    for root, _, files in os.walk(OUT):
        if '.git' in root or '/assets' in root: continue
        if 'index.html' in files:
            u = root[len(OUT):] + '/'
            if u not in ('/', '/fotos/', '/videos/') and BASE + u not in urls and '/page/' not in u: urls.append(BASE + u)
    open(OUT + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{esc(u)}</loc></url>' for u in urls) + '</urlset>')
    open(OUT + '/robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
    open(OUT + '/.htaccess', 'w').write('ErrorDocument 404 /404.html\nOptions -Indexes\nDirectoryIndex index.html\nRedirectMatch 301 ^/fotos/?$ /midia/#fotos\nRedirectMatch 301 ^/videos/?$ /midia/#videos\nRedirectMatch 301 ^/noticias/brasil/?$ /noticias/\n' + ''.join('RedirectMatch 301 ^%s/?$ %s' % (o.rstrip(chr(47)).replace('.', chr(92)+'.'), n) + chr(10) for o, n in sorted(OLD2NEW.items())) + '<FilesMatch "^(README\\.md|\\.gitignore)$">\nRequire all denied\n</FilesMatch>\n<IfModule mod_deflate.c>\nAddOutputFilterByType DEFLATE text/html text/css application/javascript application/json application/xml\n</IfModule>\n<IfModule mod_expires.c>\nExpiresActive On\nExpiresByType image/jpeg "access plus 1 year"\nExpiresByType image/png "access plus 1 year"\nExpiresByType text/css "access plus 1 month"\nExpiresByType application/javascript "access plus 1 month"\n</IfModule>\n')
    print('posts', len(posts), 'urls', len(urls))

PTS = {}
for _l in open('/home/claude/build/gpxpts.csv'):
    _i, _d, _a, _la, _lo = _l.strip().split(','); PTS[_i] = (float(_d), int(_a), float(_la), float(_lo))
def track_items():
    out = []
    for p in posts:
        sl = {c['slug'] for c in post_cats.get(p['ID'], [])}
        if not (sl & {'trilhas', 'cicloviagens'}): continue
        m = re.search(r'\[sgpx[^\]]*gpx=["\']([^"\']+)["\']', p['post_content'])
        g = m.group(1).replace('tororo_new.gpx', 'tororo.gpx').replace('/wp-content/uploads/', '/uploads/') if m else None
        if g and os.path.basename(g).lower() in MISSING_GPX: g = None
        it = {'id': p['ID'], 't': html.unescape(p['post_title']), 'u': post_path(p), 'k': 'Cicloviagem' if 'cicloviagens' in sl else 'Trilha', 'g': g}
        if p['ID'] in PTS:
            d, a, la, lo = PTS[p['ID']]; it.update(d=d, a=a, lat=la, lon=lo)
        out.append(it)
    out.sort(key=lambda i: i['t'].lower())
    return out

def tracklist():
    out = []
    for cname, cid in (('Trilhas', '5'), ('Cicloviagens', '8')):
        items = [p for p in posts if any(x['term_id'] == cid for x in post_cats.get(p['ID'], []))]
        items.sort(key=lambda p: p['post_title'].lower())
        out.append(f'<h2>{cname}</h2><ul class="tracks">' + ''.join(f'<li><a href="{post_path(p)}">{esc(p["post_title"])}</a></li>' for p in items) + '</ul>')
    return ''.join(out)

main()
import novas; novas.main()  # notícias novas (conteudo/noticias) e calendário por cima do arquivo antigo
