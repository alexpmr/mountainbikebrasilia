#!/usr/bin/env python3
"""Importa os brevets de audax do Randonneurs Brasil para conteudo/calendario.json.

Uso:  python3 tools/audax.py calendario-2027.md [calendario-2026.md ...]
Cada arquivo é o texto (markdown) de uma página https://www.randonneursbrasil.org/calendario-AAAA/
(obtido com Firecrawl). O nome do arquivo precisa conter o ano da série (ex.: 2027).
Substitui todos os eventos com "grupo": "audax" pelos da página: só datas a partir de hoje,
um evento por clube e dia (distâncias juntas). Link = site do clube
(o link da prova na página); se o link da página estiver quebrado, usa o calendário do Randonneurs Brasil. Não guarda nome nem contato dos responsáveis.
"""
import re, sys, json, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendario

M = {a: i + 1 for i, a in enumerate(calendario.ABREV)}
DS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
RE = re.compile(r'\*\*([^*]+?)\s*[–-]\s*(\d\d?) (\w+)\.? (\d\d)\*\*\s*\n\s*\n\[([^\]]+)\]\(([^)]*)\)')

def link_ok(u):
    # corrige "http://http//site" e descarta links quebrados ("http:") ou que são e-mails
    u = re.sub(r'^https?://https?//', 'http://', (u or '').strip())
    m = re.match(r'^https?://([^/@\s]+\.[a-z]{2,})(/[^\s@]*)?$', u, re.I)
    return u if m else None

def main(arqs):
    hoje = calendario.hoje()
    grupos = {}
    sites = {}  # site de cada clube (o link de cada prova na página do Randonneurs Brasil)
    for fp in arqs:
        serie = re.search(r'(20\d\d)', os.path.basename(fp)).group(1)
        s = open(fp, encoding='utf-8').read()
        for tipo, d, m, y, clube, url in RE.findall(s):
            if link_ok(url): sites.setdefault(clube.strip(), link_ok(url))
            if m[:3] not in M: continue
            dt = datetime.date(2000 + int(y), M[m[:3]], int(d))
            if dt.isoformat() < hoje: continue
            g = grupos.setdefault((dt, clube.strip()), {'tipos': set(), 'serie': serie})
            g['tipos'].add(tipo.strip())
            g['serie'] = max(g['serie'], serie)
    evs = []
    for (dt, clube), v in sorted(grupos.items()):
        nome, _, uf = clube.rpartition(' – ')
        if not nome: nome, uf = clube, ''
        dist = sorted({int(x) for t in v['tipos'] for x in re.findall(r'(\d+)\s*km', t)})
        pref = '/'.join(sorted({t.split()[0] for t in v['tipos']}))
        ds = (', '.join(map(str, dist[:-1])) + ' e ' if len(dist) > 1 else '') + f'{dist[-1]} km' if dist else ''
        pl = 's' if len(dist) > 1 else ''
        evs.append({'data': dt.isoformat(), 'fim': None,
                    'quando': f'{DS[dt.weekday()]}, {dt.day} de {calendario.MESES[dt.month - 1]} de {dt.year}',
                    'nome': f'{pref} {ds} – {nome}', 'tipo': f'Audax ({pref})', 'local': uf,
                    'detalhe': f'Brevet{pl} de {ds} organizado{pl} pelo clube {nome}{f" ({uf})" if uf else ""}, homologado{pl} pelo Audax Club Parisien. Percurso, largada e inscrição com o clube organizador.',
                    'link': sites.get(clube) or f'https://www.randonneursbrasil.org/calendario-{v["serie"]}/#{calendario.ABREV[dt.month - 1]}{str(dt.year)[2:]}',
                    'fonte': 'Randonneurs Brasil', 'df': uf == 'DF', 'grupo': 'audax', 'incluido': hoje})
    d = calendario.dados()
    antigos = {(e['data'], e['nome']): e.get('incluido') for e in d['proximos'] if e.get('grupo') == 'audax'}
    for e in evs:  # mantém a data de inclusão de quem já estava
        e['incluido'] = antigos.get((e['data'], e['nome'])) or e['incluido']
    d['proximos'] = [e for e in d['proximos'] if e.get('grupo') != 'audax'] + evs
    d['atualizado'] = hoje
    json.dump(d, open(calendario.ARQ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    novos = sum(1 for e in evs if (e['data'], e['nome']) not in antigos)
    print(f'{len(evs)} eventos de audax ({novos} novos, {len(set(antigos) - {(e["data"], e["nome"]) for e in evs})} removidos)')

if __name__ == '__main__':
    main(sys.argv[1:])
