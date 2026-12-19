# Mountain Bike Brasília — site estático

Site estático (HTML/CSS/JS, sem WordPress) gerado a partir do banco do site antigo.
Mesma identidade visual (amarelo, logo, menu preto), mesmas URLs (`/AAAA/MM/DD/slug/`, `/category/...`, `/fotos/...`).

- Fotos, galerias e arquivos GPX **não estão no repositório**: ficam só no servidor, em `public_html/uploads` (inclui `uploads/gpx`) e `public_html/gallery`. Não versionar essas pastas.
- Busca: `assets/search.json` + `assets/search.js` (no navegador). Mapas das trilhas: Leaflet + `assets/gpx.js`.
- `tools/`: scripts que geraram o site (`extract.py` lê o dump `.sql`, `gen.py` escreve as páginas).

## Organização do conteúdo
- URLs: posts em `/noticias/<slug>/` e `/trilhas/<slug>/` (as antigas `/AAAA/MM/DD/<slug>/` redirecionam via .htaccess).
- **Notícias** reúne notícias, relatos, artigos e dicas (filtros por Tipo e por Assunto).
- **Mídia** reúne Fotos (álbuns) e Vídeos (abas). /fotos/ e /videos/ redirecionam para /midia/.
- Cada post tem um *Assunto* (ver `tools/classify.py`); páginas em /assunto/<slug>/.

## Notícias novas e calendário (desde dez/2026)
O arquivo antigo (2012–2013) não muda. Conteúdo novo fica em `conteudo/` e é aplicado por `python3 tools/novas.py` (só Python padrão, pode rodar várias vezes):
- **Notícia**: `conteudo/noticias/AAAA-MM-DD-slug.md` → página em `/noticias/slug/` (slug não pode repetir um post antigo), bloco "Notícias do ciclismo" no topo da Home, bloco "Mais recentes" em `/noticias/`, lista completa em `/noticias/atuais/`, busca e sitemap.
- **Imagem**: foto da própria matéria em `imagens/noticias/<mesmo nome>.jpg` (ou SVG se não houver foto); o crédito vira link para a matéria (servida em `/imagens/noticias/`).
- **Álbum de fotos**: `conteudo/fotos/slug.json` + imagens em `imagens/fotos/slug/` (`NN.jpg`, até 1600 px, e `thumbs/NN.jpg`, 480×360) → página em `/fotos/slug/` e cartão em "Novos álbuns" no topo de `/midia/#fotos`. JSON: `{"titulo": ..., "descricao": ..., "capa": "10.jpg", "fotos": [{"arquivo": "01.jpg", "legenda": ...}]}`. Diferente das galerias antigas (em `public_html/gallery`, fora do repositório), estas fotos ficam versionadas.
- **Classificados**: `conteudo/classificados/AAAA-MM-DD-slug.md` com cabeçalho `titulo`, `preco`, `publicado`, `anunciante`, `telefone` (e opcionais `categoria`, `imagem`, `imagem_alt`, `vendido: sim`) + texto do anúncio; imagem em `imagens/classificados/` e miniatura em `imagens/classificados/thumbs/` → página `/classificados/` (mais novo primeiro, botões de WhatsApp e ligar). Para tirar do ar, apague o .md e rode `novas.py`.
- **Calendário**: `conteudo/calendario.json` → `/calendario/` (eventos ficam só no Calendário, não na Home). Eventos com data (ou `fim`) já passada somem sozinhos.

Formato da notícia:
```
---
titulo: "Título curto"
publicado: 2026-12-10T07:20:00-03:00
assunto: equipamentos        # competicoes, equipamentos, mobilidade, seguranca, eventos, dicas, viagens, cultura, mercado
imagem: /imagens/noticias/2026-12-10-slug.svg   # opcional
imagem_alt: Descrição da imagem
credito: "Foto: Fulano, via Veículo"   # link vai para fonte_url
credito_url: https://...   # opcional: quando a foto vem de outro site/banco de imagens
fonte: Rebas
fonte_url: https://link-da-materia
fonte_data: 9/12/2026
---
Resumo próprio em 1 a 3 parágrafos (aceita **negrito**, *itálico*, [links](https://...) e listas com "- ").
```
Evento em `calendario.json` → `proximos`: `data` (AAAA-MM-DD), `fim` (null ou última data), `quando`, `nome`, `tipo`, `local`, `detalhe`, `link`, `fonte`, `df` (true se for no DF), `incluido` (data de inclusão).
Audax: `python3 tools/audax.py calendario-2027.md calendario-2026.md` (texto das páginas do Randonneurs Brasil) substitui os eventos `"grupo": "audax"`; eles entram em "Próximos eventos" junto com os demais, por data.
Rebas: `python3 tools/rebas.py agenda.md` (texto de https://www.rebas.com.br/agenda via Firecrawl) substitui os eventos `"grupo": "rebas"` (um cartão por evento, link para a página "Detalhes"; os já realizados e os que sumiram da agenda saem).
`gen.py` (que exige o dump antigo) preserva `conteudo/` e `imagens/` e chama `novas.py` no fim.


**Regra do dono do site:** nenhum link do site (calendário, notícias, fontes) pode apontar para `mtbbrasilia.com.br`. Não cite esse domínio como fonte nem como referência.

## Estatísticas de acesso (/stats/)
Painel **público** (sem senha, só leitura) em `/stats/` (PHP + SQLite, sem cookies de rastreamento).
- **Coleta**: `assets/site.js` envia para `stats/hit.php` cada página aberta (caminho, título, origem, tela, idioma) e, ao sair, o tempo que ela ficou visível. Robôs são descartados. As páginas seguintes de uma visita herdam a origem da primeira.
- **Indicadores**: visitantes (únicos por dia), visitas (até 30 min entre páginas), páginas vistas, páginas por visita, rejeição, duração média da visita e tempo médio por página, com variação contra o período anterior.
- **Gráficos e tabelas**: série por hora/dia/semana/mês/ano, mapa de calor dia×hora, mapa de cidades, páginas mais vistas (com tempo médio), canais (busca, redes sociais, direto, IA, outros sites), páginas de entrada e de saída, sites de origem, cidades/estados/países, aparelhos, navegadores, sistemas, tela, idioma e os acessos mais recentes. Clicar numa linha filtra o painel inteiro.
- **Localização**: base gratuita DB-IP City Lite (CC BY 4.0), baixada e atualizada sozinha (quando falta ou tem mais de 35 dias).
- Dados ficam em `../mtbb-stats/`, ao lado de `public_html` (ou em `stats/dados/`, bloqueada por .htaccess). O IP é guardado sem o último número e nunca é exibido.
- Para não contar os próprios acessos: em "Sobre estes dados", "Não contar os acessos deste navegador".
- **Outros sites**: o pacote é reutilizável; o que muda por site fica em `stats/config.php`. Passo a passo e prompt para o Claude em [stats/INSTALAR.md](stats/INSTALAR.md). Em outros sites, a coleta é `stats/beacon.js` (aqui ela está dentro de `assets/site.js`).
