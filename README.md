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
Painel **público** (sem senha, só leitura) em `/stats/` (PHP + SQLite, sem cookies de rastreamento). Mostra páginas vistas, visitantes, visitas, por hora/dia/semana/mês/ano, mapa de calor dia×hora, mapa e tabelas de cidades/estados/países, origem, páginas, aparelhos, navegadores, sistemas, tela e idioma. Clicar numa linha filtra o painel inteiro. Não há nenhuma ação de escrita no painel.
- **Fonte "script do site"**: `assets/site.js` envia uma página vista para `stats/hit.php` a cada carregamento (só navegadores reais).
- **Fonte "log do servidor"**: a Hostinger guarda só 7 dias em hPanel → Analytics → Access logs. Baixe o CSV e coloque-o, pelo Gerenciador de Arquivos, em `mtbb-stats/importar/` (pasta ao lado de `public_html`). Ele é importado na próxima abertura do painel e movido para `importar/feitos/`; repetições são ignoradas. Horários são lidos como UTC; se o arquivo estiver em horário de Brasília, inclua `br` no nome.
- **Localização**: base gratuita DB-IP City Lite (CC BY 4.0), baixada e atualizada sozinha (quando falta ou tem mais de 35 dias).
- Dados ficam em `../mtbb-stats/`, ao lado de `public_html` (ou em `stats/dados/`, bloqueada por .htaccess). O IP é guardado sem o último número e nunca é exibido.
- Para não contar os próprios acessos: em "Sobre estes dados", "Não contar os acessos deste navegador".
