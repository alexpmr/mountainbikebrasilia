# Calendário de eventos — dados pesquisados em dezembro/2026 (fontes citadas em cada item).
# Edite esta lista para atualizar a página /calendario/ (depois rode gen.py).
import html
ATUALIZADO = '9 de dezembro de 2026'

# (data_iso, data_texto, nome, tipo, local, detalhe, link, fonte)
PROXIMOS = [
 ('2026-12-13', 'Dom, 13 de dezembro de 2026', 'Caminho das Águas', 'Passeio / cicloturismo', 'Estrela – RS',
  'Percurso de 77,7 km com cerca de 525 m de altimetria, ~80% em estrada de terra, passando por Bom Retiro do Sul, Venâncio Aires, Cruzeiro do Sul e Lajeado. Café da manhã incluso; inscrições online até 11/12.',
  'https://www.bikedosul.com.br/evento/340/caminho-das-aguas', 'Bike do Sul'),
 ('2026-12-13', 'Dom, 13 de dezembro de 2026', 'XCM Paredão 2026', 'Maratona MTB (XCM)', 'Cachoeira do Sul – RS (Campus UFSM)',
  'Largada às 8h30. Inscrições a partir de R$ 60.',
  'https://www.bikedosul.com.br/evento/335/xcm-paredao-2026', 'Bike do Sul'),
 ('2027-01-16', 'Sáb e dom, 16 e 17 de janeiro de 2027', '2º Desafio Solidário de XCM – Creche Menino Jesus', 'Maratona MTB (XCM)', 'Camapuã – MS (Chácara São Bento)',
  'Percursos Pró (~80 km), Sport (50 km) e Turismo (20 km); Pedal Kids no sábado às 16h e prova principal no domingo às 8h. Cada atleta leva 1 kg de alimento não perecível.',
  'https://acritica.net/eventos/2-desafio-solidario-de-xcm-creche-menino-jesus/', 'A Crítica'),
 ('2027-01-31', 'Dom, 31 de janeiro de 2027', 'Pico da Canastra MTB Fest', 'MTB (grupo)', 'Três Coroas – RS (Brasil Raft Park)',
  'Largada às 8h30.',
  'https://www.bikedosul.com.br/evento/338/pico-da-canastra-mtb-fest', 'Bike do Sul'),
 ('2027-10-17', 'Dom, 17 de outubro de 2027', '4 Bike Pádua', 'Passeio / MTB (grupo)', 'Nova Pádua – RS',
  'Largada às 6h.',
  'https://www.bikedosul.com.br/evento/343/4-bike-padua', 'Bike do Sul'),
]

BRASILIA = [
 ('Passeio Noturno DF', 'Pedal iniciante pelas noites de Brasília, com saída às 20h30 do estacionamento 4 do Parque da Cidade. Os dias da semana variam; confira a agenda.', 'https://www.mtbbrasilia.com.br/event-organizer/passeio-noturno-df/'),
 ('Agenda de Pedaladas DF', 'Programação dos principais grupos de pedal do Distrito Federal, com data, horário, percurso e nível de dificuldade.', 'https://mtbbrasilia.com.br/agenda/'),
]

ENCERRADOS = [
 ('CiMTB 2026 — Copa Internacional de MTB (30 anos)', 'Conceição do Mato Dentro (10–12/04), Araxá (29–31/05) e Congonhas (25–27/09), todas em MG.', 'https://autopapo.com.br/noticia/cimtb-2026-reformulacao-profunda/'),
 ('Copa Brasil de Paraciclismo de Estrada 2026', 'Terceira e última etapa em Salvador (BA), 5 e 6 de dezembro.', 'https://www.band.com.br/esportes/instituto-athlon-conquista-titulo-da-copa-brasil-de-paraciclismo-de-estrada'),
]

REFERENCIAS = [
 ('Confederação Brasileira de Ciclismo (CBC)', 'Calendário oficial de provas homologadas, rankings e regulamentos.', 'https://www.cbc.esp.br'),
 ('CiMTB', 'Copa Internacional de Mountain Bike — calendário e inscrições.', 'https://cimtb.com.br'),
 ('Bike do Sul', 'Pedais, provas de MTB e cicloturismo no Sul do Brasil.', 'https://www.bikedosul.com.br/eventos'),
 ('Brasil Ride', 'Ultramaratona de MTB por etapas.', 'https://brasilride.com.br'),
 ('Calendário Trail Run Brasil', 'Corridas de trilha e montanha, para quem também gosta de trilhas a pé.', 'https://www.calendariotrailrun.com.br/'),
]

def e(s): return html.escape(s, quote=True)

def card(ev):
    d, dt, nome, tipo, local, det, link, fonte = ev
    dia = d[8:10]; mes = ['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'][int(d[5:7]) - 1]
    return (f'<li class="ev"><div class="evd" aria-hidden="true"><b>{dia}</b><span>{mes}</span></div>'
            f'<div class="evb"><h3>{e(nome)}</h3><p class="evm"><span class="tag tipo">{e(tipo)}</span> <span>{e(dt)}</span> · <span>{e(local)}</span></p>'
            f'<p>{e(det)}</p><p class="evl"><a href="{e(link)}" rel="noopener" target="_blank">Mais informações e inscrição</a> <small>(fonte: {e(fonte)})</small></p></div></li>')

def pagina():
    por_mes = {}
    nomes = {'2026-12': 'Dezembro de 2026', '2027-01': 'Janeiro de 2027', '2027-10': 'Outubro de 2027'}
    for ev in sorted(PROXIMOS):
        por_mes.setdefault(ev[0][:7], []).append(ev)
    blocos = ''.join(f'<h2 class="mes">{nomes[m]}</h2><ul class="evs">{"".join(card(x) for x in evs)}</ul>' for m, evs in por_mes.items())
    br = ''.join(f'<li><a href="{e(u)}" rel="noopener" target="_blank"><b>{e(n)}</b></a><br><span>{e(t)}</span></li>' for n, t, u in BRASILIA)
    enc = ''.join(f'<li><a href="{e(u)}" rel="noopener" target="_blank"><b>{e(n)}</b></a><br><span>{e(t)}</span></li>' for n, t, u in ENCERRADOS)
    ref = ''.join(f'<li><a href="{e(u)}" rel="noopener" target="_blank"><b>{e(n)}</b></a><br><span>{e(t)}</span></li>' for n, t, u in REFERENCIAS)
    return ('<h1 class="ptitle">Calendário</h1>'
            f'<p class="lead">Eventos, passeios, provas e campeonatos de ciclismo e mountain bike. Atualizado em {ATUALIZADO}. '
            'Como 2026 está terminando, a lista segue até o início de 2027. Datas e inscrições podem mudar: confirme sempre no site do organizador.</p>'
            f'<div class="cal"><h2 class="sec">Próximos eventos</h2>{blocos}'
            f'<h2 class="sec">Em Brasília e no DF</h2><ul class="refs">{br}</ul>'
            f'<h2 class="sec">Onde acompanhar o calendário</h2><ul class="refs">{ref}</ul>'
            f'<h2 class="sec">Temporada 2026 encerrada</h2><ul class="refs">{enc}</ul></div>')
