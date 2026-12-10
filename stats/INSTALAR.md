# Instalar o /stats em outro site

O painel de estatísticas de acesso (`/stats/`) do Mountain Bike Brasília é um pacote independente. Tudo o que é próprio do
site fica em `stats/config.php`. Para levar para outro site, use o prompt abaixo numa sessão do Claude Code com o
repositório do site de destino (troque o que está entre `<…>`).

## O que o pacote precisa no servidor
- PHP 8 com PDO SQLite (`pdo_sqlite`), como na hospedagem compartilhada da Hostinger.
- Apache ou LiteSpeed lendo `.htaccess`.
- Saída de rede para `download.db-ip.com` (base de localização, baixada sozinha uma vez por mês).
- Não serve para sites só estáticos sem PHP (GitHub Pages, Netlify sem funções etc.).

## Prompt

```
Instale neste site o painel público de estatísticas de acesso /stats/, reaproveitando o pacote pronto do repositório
alexpmr/mountainbikebrasilia (pasta stats/, branch main). Site: <nome do site>, domínio <dominio.com.br>.

1. Leia stats/INSTALAR.md e stats/config.php no repositório alexpmr/mountainbikebrasilia. Leia também o CLAUDE.md e o
   README deste repositório e siga as regras dele.
2. Descubra como este site é publicado e gerado: HTML estático, gerador (scripts que escrevem as páginas), WordPress
   ou outro. Confirme que a hospedagem roda PHP com SQLite e .htaccess (Hostinger compartilhada roda). Se não rodar,
   pare e me diga o que encontrou, sem mudar nada.
3. Copie para stats/ deste repositório, sem alterar: .htaccess, dados/.htaccess, beacon.js, hit.php, index.php,
   lib.php, mmdb.php e stats.js. NÃO copie dados reais nem o config.php do Mountain Bike Brasília.
4. Crie stats/config.php para este site:
   - nome: o nome do site, exatamente como aparece no <title> das páginas (é tirado do começo/fim dos títulos);
   - dominio: o domínio sem www;
   - pasta_dados: um nome curto e único com sufixo -stats (ex.: siglas-stats), criado ao lado do public_html;
   - chave_local: "stats_nostats" (o mesmo nome usado em beacon.js);
   - cor, cor_borda, cor_link: a cor de destaque da identidade visual do site, um tom mais escuro dela e uma cor de
     link legível sobre branco (contraste de pelo menos 4,5:1).
   - icone: o caminho do favicon do site (ex.: /favicon.svg), ou '' se o site não tiver um.
5. Inclua <script src="/stats/beacon.js" defer></script> em TODAS as páginas públicas:
   - site gerado por script: no modelo (template) que o gerador usa e regenere as páginas (ou faça a mesma inserção
     em todos os .html já gerados, de forma idêntica à do modelo);
   - HTML estático: em todos os .html antes de </body>;
   - WordPress: no tema filho ou num plugin "must-use" (wp_footer), nunca editando o núcleo.
   Não inclua no próprio /stats/.
6. Acrescente "Disallow: /stats/" ao robots.txt (crie se não existir, mantendo o sitemap), adicione ao .gitignore
   "/stats/dados/*" e "!/stats/dados/.htaccess", e documente o /stats no README (o que coleta, onde ficam os dados,
   como não contar o próprio navegador).
7. Teste localmente: rode "php -S 127.0.0.1:8099 -t <raiz do site>", abra algumas páginas num navegador de verdade
   (Playwright com user agent comum; o beacon ignora navegadores automatizados e robôs) e confira em /stats/ que as
   visitas, os títulos das páginas e o tempo na tela aparecem, sem erros no console e sem rolagem lateral no celular.
   Apague os dados de teste depois.
8. Faça commit numa branch, abra um pull request e me diga o que mudou e o que não foi possível testar.
```

## Depois de publicar
- Abra `https://<domínio>/stats/`: o painel aparece sem senha; a base de localização é baixada sozinha nos primeiros
  acessos ao painel.
- No painel, em "Sobre estes dados", clique em "Não contar os acessos deste navegador" em cada navegador seu.
