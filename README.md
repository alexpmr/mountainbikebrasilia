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
