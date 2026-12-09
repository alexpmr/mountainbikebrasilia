#!/usr/bin/env python3
"""Importa a agenda do grupo Rebas do Cerrado para conteudo/calendario.json.

Uso:  python3 tools/rebas.py agenda.md
agenda.md é o texto (markdown) de https://www.rebas.com.br/agenda, obtido com Firecrawl
(a página é montada por JavaScript; curl não traz os eventos).
Substitui todos os eventos com "grupo": "rebas" pelos da página: só datas a partir de hoje e
que não estejam marcados como "Realizado"; um cartão por evento. Link = página "Detalhes"
do evento; sem ela, a própria agenda. Evento que sumiu da agenda (cancelado) sai do calendário.
"""
import re, sys, json, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendario

MES = {m.lower(): i + 1 for i, m in enumerate(calendario.MESES)}
DS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
AGENDA = 'https://www.rebas.com.br/agenda'

def eventos(txt):
    mes = ano = None
    blocos = re.split(r'\n(?=\d\d?(?:dom|seg|ter|qua|qui|sex|sáb|sab)\.\s*\n)|\n(?=## )', txt)
    for b in blocos:
        b = b.strip()
        m = re.match(r'## (\w+) de (\d{4})', b)
        if m:
            mes, ano = MES.get(m.group(1).lower()), int(m.group(2)); continue
        m = re.match(r'(\d\d?)\w+\.\s*\n', b)
        if not m or not mes or '\n### ' not in b: continue
        cab, _, corpo = b.partition('\n### ')
        linhas = [l.strip() for l in cab.splitlines()[1:] if l.strip()]
        tipo = next((l for l in linhas if not re.match(r'\d\d:\d\d$', l) and l != 'Realizado'), 'Pedal')
        hora = next((l for l in linhas if re.match(r'\d\d:\d\d$', l)), '')
        nome, *resto = [l.strip() for l in corpo.splitlines() if l.strip()]
        local = resto[0] if resto and not resto[0].startswith('[') else ''
        enc = next((re.match(r'\[Encontro:\s*([^\]]+)\]', l).group(1) for l in resto if l.startswith('[Encontro:')), '')
        det = next((re.search(r'\((https://[^)]+)\)', l).group(1) for l in resto if l.startswith('[Detalhes]')), '')
        info = [l.replace('\\|', '|') for l in resto[1:] if not l.startswith('[') and not l.startswith('http')
                and l.upper() != 'FOTOS']
        yield {'dt': datetime.date(ano, mes, int(m.group(1))), 'tipo': tipo, 'hora': hora, 'nome': nome,
               'local': local, 'enc': enc, 'link': det or AGENDA, 'info': info[:2], 'feito': 'Realizado' in linhas}

def main(arq):
    hoje = calendario.hoje()
    evs = []
    for e in eventos(open(arq, encoding='utf-8').read()):
        if e['feito'] or e['dt'].isoformat() < hoje: continue
        dt = e['dt']
        h = e['hora'].replace(':00', 'h').replace(':', 'h').lstrip('0')
        partes = [f'{e["tipo"].capitalize()} do grupo Rebas do Cerrado' + (f', às {h}' if h else '') + '.']
        if e['enc'] and not e['enc'].startswith(e['local'].split(' (')[0]): partes.append(f'Encontro: {e["enc"]}.')
        partes += [i if i.endswith('.') else i + '.' for i in e['info']]
        evs.append({'data': dt.isoformat(), 'fim': None,
                    'quando': f'{DS[dt.weekday()]}, {dt.day} de {calendario.MESES[dt.month - 1]} de {dt.year}',
                    'nome': f'{e["nome"]} – Rebas', 'tipo': f'{e["tipo"]} (Rebas)',
                    'local': f'{e["local"]} – DF' if e['local'] else 'DF', 'detalhe': ' '.join(partes),
                    'link': e['link'], 'fonte': 'Rebas do Cerrado', 'df': True, 'grupo': 'rebas', 'incluido': hoje})
    d = calendario.dados()
    eh_rebas = lambda e: e.get('grupo') == 'rebas' or e.get('fonte') == 'Rebas do Cerrado'
    antigos = {(e['data'], e['nome']): e.get('incluido') for e in d['proximos'] if eh_rebas(e)}
    for e in evs:
        e['incluido'] = antigos.get((e['data'], e['nome'])) or e['incluido']
    d['proximos'] = [e for e in d['proximos'] if not eh_rebas(e)] + evs
    d['atualizado'] = hoje
    json.dump(d, open(calendario.ARQ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    novos = sum(1 for e in evs if (e['data'], e['nome']) not in antigos)
    print(f'{len(evs)} eventos do Rebas ({novos} novos, {len(set(antigos) - {(e["data"], e["nome"]) for e in evs})} removidos)')

if __name__ == '__main__':
    main(sys.argv[1])
