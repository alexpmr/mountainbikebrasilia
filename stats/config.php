<?php
// Configuração do painel /stats deste site. É o único arquivo que muda de um site para outro.
return [
    'nome'        => 'Mountain Bike Brasília',       // aparece no topo do painel; também é tirado do fim dos títulos das páginas
    'dominio'     => 'mountainbikebrasilia.com.br',  // sem www; visitas vindas do próprio site não contam como origem
    'pasta_dados' => 'mtbb-stats',                   // pasta criada ao lado do public_html para o banco e a base de localização
    'chave_local' => 'mtbb_nostats',                 // localStorage que marca "não contar este navegador" (igual ao do script de coleta)
    'cor'         => '#ffcc00',                      // cor de destaque (barra do topo, período escolhido)
    'cor_borda'   => '#e6b800',                      // tom mais escuro da cor de destaque
    'cor_link'    => '#7a5c00',                      // cor dos links (legível sobre branco)
    'icone'       => '/assets/favicon.ico?v=2',        // ícone da aba do painel (caminho no site; '' = nenhum)
];
