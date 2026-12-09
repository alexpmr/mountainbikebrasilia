# Mountain Bike Brasília — site estático

Site estático (HTML/CSS/JS, sem WordPress) gerado a partir do banco do site antigo.
Mesma identidade visual (amarelo, logo, menu preto), mesmas URLs (`/AAAA/MM/DD/slug/`, `/category/...`, `/fotos/...`).

- Fotos, galerias e arquivos GPX **não estão no repositório**: continuam no servidor em `/wp-content/uploads`, `/wp-content/gallery` e `/wp-content/uploads/gpx`.
- Busca: `assets/search.json` + `assets/search.js` (no navegador). Mapas das trilhas: Leaflet + `assets/gpx.js`.
- `tools/`: scripts que geraram o site (`extract.py` lê o dump `.sql`, `gen.py` escreve as páginas).
