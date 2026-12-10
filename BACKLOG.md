# Backlog — Mountain Bike Brasília

Itens registrados a partir de relatos do mantenedor. Não implementar até o pedido.

## Pendentes

### /stats abre sem pedir senha (10/12/2026)

- **Relato do mantenedor:** o painel de estatísticas não está restrito; qualquer pessoa consegue abrir.
- **Como o código deveria funcionar:** `stats/index.php` só mostra o painel com a sessão `mtbbstats` válida; sem ela
  mostra a tela de senha (ou, sem `senha.txt` na pasta de dados, a tela que só gera o código da senha).
  `stats/lib.php`, `stats/mmdb.php`, o banco e a senha são bloqueados por `stats/.htaccess`.
- **Primeiro, verificar no site publicado:**
  - abrir `/stats/` numa janela anônima ou em outro aparelho: se pedir senha, o acesso visto era a sessão do próprio
    mantenedor, que continua válida até o navegador fechar (não há expiração por tempo);
  - conferir se o deploy levou `stats/.htaccess` e `stats/dados/.htaccess` (arquivos que começam com ponto costumam
    ficar de fora no envio por FTP/Gerenciador de Arquivos);
  - conferir se o PHP roda em `/stats/` (se `index.php` for baixado ou mostrado como texto, o PHP não está ativo);
  - conferir se o endereço aberto foi `/stats/` (o relato cita `/stat`).
- **Correções prováveis, conforme o que for encontrado:**
  - expirar a sessão por inatividade (ex.: 2 h) e por tempo total (ex.: 12 h), e cookie de sessão só com HTTPS;
  - se o `.htaccess` não for enviado ou não valer, bloquear o acesso direto também pelo PHP (`lib.php` e `mmdb.php`
    já recusam chamada direta) e mover a pasta de dados para fora do `public_html`;
  - se o PHP não rodar, ativar o PHP no hPanel para o domínio.
- **Critérios de aceite:**
  - numa janela anônima, `/stats/` mostra só a tela de senha;
  - `/stats/lib.php`, `/stats/mmdb.php`, `/stats/dados/` e `senha.txt` respondem 403 ou 404;
  - depois do tempo de inatividade, o painel volta a pedir a senha;
  - `stats/hit.php` continua registrando as páginas vistas sem login.
