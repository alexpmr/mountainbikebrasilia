<?php
// Painel de estatísticas de acesso — /stats/
declare(strict_types=1);
define('MTBB_STATS', 1);
require __DIR__ . '/lib.php';

header('Cache-Control: no-store');
header('X-Robots-Tag: noindex, nofollow');
header('X-Frame-Options: DENY');
session_name('mtbbstats');
session_set_cookie_params(['path' => '/stats/', 'httponly' => true, 'samesite' => 'Strict', 'secure' => !empty($_SERVER['HTTPS'])]);
session_start();

function h($s): string { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }

// ---------------- Acesso com senha ----------------
$senhaFile = data_dir() . '/senha.txt';
$hash = is_file($senhaFile) ? trim((string)file_get_contents($senhaFile)) : '';
$msg = '';

if (isset($_GET['sair'])) { $_SESSION = []; session_destroy(); header('Location: ./'); exit; }

if (empty($_SESSION['ok'])) {
    $gerado = '';
    if ($hash === '' && isset($_POST['nova']) && strlen((string)$_POST['nova']) >= 8) $gerado = password_hash((string)$_POST['nova'], PASSWORD_DEFAULT);
    if ($hash !== '' && isset($_POST['senha'])) {
        if (password_verify((string)$_POST['senha'], $hash)) {
            session_regenerate_id(true); $_SESSION['ok'] = 1; $_SESSION['csrf'] = bin2hex(random_bytes(16));
            header('Location: ./'); exit;
        }
        sleep(2); $msg = 'Senha incorreta.';
    }
    login_page($hash, $gerado, $senhaFile, $msg); exit;
}

function login_page(string $hash, string $gerado, string $senhaFile, string $msg): void { ?>
<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Estatísticas — Mountain Bike Brasília</title>
<style>body{font:16px/1.6 system-ui,sans-serif;background:#000;margin:0;color:#222}.box{max-width:520px;margin:8vh auto;background:#fff;padding:28px 30px;border-top:6px solid #ffcc00}
h1{margin:0 0 12px;font-size:22px}input,button{font:inherit;padding:9px 12px;border:1px solid #bbb;border-radius:6px}button{background:#ffcc00;border-color:#e6b800;font-weight:700;cursor:pointer}
code,textarea{font:13px ui-monospace,monospace;background:#f4f4f4;word-break:break-all}textarea{width:100%;height:70px}.err{color:#b00020}</style></head><body><div class="box">
<h1>Estatísticas de acesso</h1>
<?php if ($hash !== ''): ?>
  <form method="post"><p><label>Senha<br><input type="password" name="senha" autofocus required autocomplete="current-password"></label></p>
  <button>Entrar</button> <?php if ($msg) echo '<span class="err">' . h($msg) . '</span>'; ?></form>
<?php elseif ($gerado !== ''): ?>
  <p>Agora crie, pelo Gerenciador de Arquivos da Hostinger, o arquivo<br><code><?= h($senhaFile) ?></code><br>com este conteúdo (uma linha só):</p>
  <textarea readonly onclick="this.select()"><?= h($gerado) ?></textarea>
  <p>Depois <a href="./">recarregue esta página</a> e entre com a senha escolhida.</p>
<?php else: ?>
  <p>Primeiro acesso: escolha uma senha (mínimo 8 caracteres). Ela não é gravada daqui; esta página só gera o código que você vai colar num arquivo do servidor, para que ninguém além de você possa ativá-la.</p>
  <form method="post"><p><input type="password" name="nova" minlength="8" required autocomplete="new-password"></p><button>Gerar código</button></form>
<?php endif; ?>
</div></body></html>
<?php }

// ---------------- Ações (importar CSV, atualizar base de localização) ----------------
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!hash_equals($_SESSION['csrf'] ?? '', (string)($_POST['csrf'] ?? ''))) { http_response_code(400); exit('Sessão expirada.'); }
    $acao = $_POST['acao'] ?? '';
    if ($acao === 'geo') $_SESSION['msg'] = geo_update();
    if ($acao === 'csv' && !empty($_FILES['csv']['tmp_name'])) $_SESSION['msg'] = import_csv($_FILES['csv']['tmp_name'], (string)($_POST['tz'] ?? 'UTC'));
    header('Location: ./' . (isset($_POST['volta']) ? '?' . preg_replace('/[^\w=&%.\-\[\]]/', '', (string)$_POST['volta']) : '')); exit;
}
if (!empty($_SESSION['msg'])) { $msg = $_SESSION['msg']; unset($_SESSION['msg']); }

// Importa o CSV de "Logs de acesso" do hPanel (colunas detectadas pelo cabeçalho).
function import_csv(string $file, string $tz): string {
    @set_time_limit(600);
    $fh = fopen($file, 'rb');
    $first = (string)fgets($fh);
    $first = preg_replace('/^\xEF\xBB\xBF/', '', $first);
    $sep = substr_count($first, ';') > substr_count($first, ',') ? ';' : (substr_count($first, "\t") > substr_count($first, ',') ? "\t" : ',');
    $head = array_map(fn($x) => strtolower(trim((string)$x)), str_getcsv($first, $sep, '"', ''));
    $col = [];
    foreach ($head as $i => $name) {
        $k = null;
        if (preg_match('/time|date|data|hora|timestamp/', $name)) $k = 't';
        elseif (preg_match('/user.?agent|agente|navegador/', $name)) $k = 'ua';
        elseif (preg_match('/^ip|ip$|ip.?add|endere/', $name)) $k = 'ip';
        elseif (preg_match('/countr|pa[ií]s/', $name)) $k = 'country';
        elseif (preg_match('/status|c[oó]digo|code/', $name)) $k = 'status';
        elseif (preg_match('/refer/', $name)) $k = 'ref';
        elseif (preg_match('/url|request|path|caminho|requisi|uri|page|p[aá]gina/', $name)) $k = 'url';
        elseif (preg_match('/method|m[eé]todo/', $name)) $k = 'method';
        if ($k && !isset($col[$k])) $col[$k] = $i;
    }
    if (!isset($col['t'], $col['url'])) return 'Cabeçalho não reconhecido: ' . implode(' | ', $head) . '. É preciso ao menos data/hora e URL.';
    $rows = [];
    while (($r = fgetcsv($fh, 0, $sep, '"', '')) !== false) {
        if (count($r) < 2) continue;
        $raw = implode("\x1f", $r);
        $ts = trim((string)($r[$col['t']] ?? ''));
        if (ctype_digit($ts)) $u = (int)(strlen($ts) > 11 ? intdiv((int)$ts, 1000) : $ts);
        else {
            try { $d = new DateTime($ts, new DateTimeZone($tz === 'BR' ? 'America/Sao_Paulo' : 'UTC')); $u = $d->getTimestamp(); }
            catch (Throwable $e) { continue; }
        }
        $rows[] = [$u, $r, $raw];
    }
    fclose($fh);
    usort($rows, fn($a, $b) => $a[0] <=> $b[0]);
    $geoCache = []; $new = 0; $dup = 0;
    $pdo = db(); $pdo->beginTransaction();
    foreach ($rows as [$u, $r, $raw]) {
        $g = fn($k) => isset($col[$k]) ? trim((string)($r[$col[$k]] ?? '')) : '';
        $url = $g('url');
        if (preg_match('#^[A-Z]+\s+(\S+)#', $url, $m)) $url = $m[1];       // "GET /x HTTP/1.1"
        $path = (string)(parse_url($url, PHP_URL_PATH) ?? '/');
        if ($path === '' || $path[0] !== '/') $path = '/' . ltrim($path, '/');
        $path = substr(rawurldecode($path), 0, 300);
        $ip = $g('ip'); $ua = substr($g('ua'), 0, 400);
        $t = date('Y-m-d H:i:s', $u);
        $p = parse_ua($ua);
        if (!isset($geoCache[$ip])) $geoCache[$ip] = filter_var($ip, FILTER_VALIDATE_IP) ? geo($ip) : geo('0.0.0.0');
        $geoR = $geoCache[$ip];
        $cc = strtoupper($g('country'));
        if (!$geoR['country'] && preg_match('/^[A-Z]{2}$/', $cc)) $geoR['country'] = $cc;
        $ref = $g('ref'); $rh = ($ref !== '' && $ref !== '-') ? ref_host($ref) : '';
        $page = is_page_path($path) ? 1 : 0;
        if (strpos($path, '/stats/') === 0) continue;
        $vid = visitor_id($ip, $ua, substr($t, 0, 10));
        $ok = insert_hit([
            't' => $t, 'src' => 'log', 'page' => $page, 'path' => $path,
            'ref_host' => $rh ?: null, 'ref' => $rh ? $ref : null,
            'browser' => $p['browser'], 'os' => $p['os'], 'device' => $p['device'], 'bot' => $p['bot'],
            'status' => ($s = (int)$g('status')) ?: null,
            'vid' => $vid, 'entry' => $page ? is_entry($vid, $t, 'log') : 0, 'ip' => anon_ip($ip),
            'lh' => sha1($raw),
        ] + $geoR);
        $ok ? $new++ : $dup++;
    }
    $pdo->commit();
    return "CSV importado: $new registros novos" . ($dup ? ", $dup já existiam" : '') . '.';
}

// ---------------- Filtros ----------------
$hoje = date('Y-m-d');
$src = ($_GET['src'] ?? 'js') === 'log' ? 'log' : 'js';
$presets = [
    'hoje' => ['Hoje', $hoje, $hoje],
    'ontem' => ['Ontem', date('Y-m-d', strtotime('-1 day')), date('Y-m-d', strtotime('-1 day'))],
    '7d' => ['7 dias', date('Y-m-d', strtotime('-6 days')), $hoje],
    '30d' => ['30 dias', date('Y-m-d', strtotime('-29 days')), $hoje],
    'mes' => ['Este mês', date('Y-m-01'), $hoje],
    'mesant' => ['Mês passado', date('Y-m-01', strtotime('first day of last month')), date('Y-m-t', strtotime('first day of last month'))],
    '12m' => ['12 meses', date('Y-m-01', strtotime('-11 months', strtotime(date('Y-m-01')))), $hoje],
    'ano' => ['Este ano', date('Y-01-01'), $hoje],
    'tudo' => ['Tudo', null, $hoje],
];
$per = $_GET['per'] ?? (isset($_GET['de']) ? '' : '30d');
$valid = fn($d) => is_string($d) && preg_match('/^\d{4}-\d{2}-\d{2}$/', $d) ? $d : null;
if (isset($presets[$per])) { [, $de, $ate] = $presets[$per]; }
else { $per = ''; $de = $valid($_GET['de'] ?? null) ?? date('Y-m-d', strtotime('-29 days')); $ate = $valid($_GET['ate'] ?? null) ?? $hoje; }
if ($de === null) {
    $s = db()->prepare('SELECT MIN(t) FROM hits WHERE src=?'); $s->execute([$src]);
    $de = substr((string)($s->fetchColumn() ?: $hoje), 0, 10);
}
if ($de > $ate) [$de, $ate] = [$ate, $de];
$dias = (int)round((strtotime($ate) - strtotime($de)) / 86400) + 1;

$grans = ['hora' => 'Hora', 'dia' => 'Dia', 'semana' => 'Semana', 'mes' => 'Mês', 'ano' => 'Ano'];
$g = $_GET['g'] ?? 'auto';
if (!isset($grans[$g])) $g = $dias <= 2 ? 'hora' : ($dias <= 62 ? 'dia' : ($dias <= 1100 ? 'mes' : 'ano'));
$bots = $src === 'log' && !empty($_GET['bots']);
$arq = $src === 'log' && !empty($_GET['arq']);

$fkeys = ['path' => 'Página', 'ref_host' => 'Origem', 'country' => 'País', 'region' => 'Estado/região', 'city' => 'Cidade',
          'browser' => 'Navegador', 'os' => 'Sistema', 'device' => 'Aparelho', 'lang' => 'Idioma', 'status' => 'Status'];
$f = [];
foreach ((array)($_GET['f'] ?? []) as $k => $v) if (isset($fkeys[$k]) && is_string($v)) $f[$k] = $v;

function where(string $src, string $de, string $ate, bool $bots, bool $arq, array $f, array &$p): string {
    $w = 'src=? AND t>=? AND t<=?'; $p = [$src, $de . ' 00:00:00', $ate . ' 23:59:59'];
    if (!$arq) $w .= ' AND page=1';
    if (!$bots) $w .= ' AND bot=0';
    foreach ($f as $k => $v) {
        if ($v === '(vazio)') $w .= " AND ($k IS NULL OR $k='')";
        else { $w .= " AND $k=?"; $p[] = $v; }
    }
    return $w;
}
function q(string $sql, array $p): array { $s = db()->prepare($sql); $s->execute($p); return $s->fetchAll(); }

$p = []; $W = where($src, $de, $ate, $bots, $arq, $f, $p);
$kpi = q("SELECT COUNT(*) pv, COUNT(DISTINCT vid) v, SUM(entry) vis FROM hits WHERE $W", $p)[0];
// período anterior de mesmo tamanho, para comparação
$pde = date('Y-m-d', strtotime($de . " -$dias days")); $pate = date('Y-m-d', strtotime($de . ' -1 day'));
$pp = []; $PW = where($src, $pde, $pate, $bots, $arq, $f, $pp);
$prev = q("SELECT COUNT(*) pv, COUNT(DISTINCT vid) v, SUM(entry) vis FROM hits WHERE $PW", $pp)[0];
$agora = (int)q("SELECT COUNT(DISTINCT vid) n FROM hits WHERE src='js' AND bot=0 AND t>=?", [date('Y-m-d H:i:s', time() - 1800)])[0]['n'];

$bucket = ['hora' => "substr(t,1,13)", 'dia' => "substr(t,1,10)", 'semana' => "date(t,'-6 days','weekday 1')",
           'mes' => "substr(t,1,7)", 'ano' => "substr(t,1,4)"][$g];
$serie = [];
foreach (q("SELECT $bucket b, COUNT(*) pv, COUNT(DISTINCT vid) v, SUM(entry) vis FROM hits WHERE $W GROUP BY b ORDER BY b", $p) as $r) $serie[$r['b']] = $r;
// preenche os intervalos sem acesso
$keys = []; $c = strtotime($de); $end = strtotime($ate . ' 23:59:59');
if ($g === 'semana') $c = strtotime('monday this week', $c);
while ($c <= $end && count($keys) < 5000) {
    switch ($g) {
        case 'hora': $keys[] = date('Y-m-d H', $c); $c += 3600; break;
        case 'dia': $keys[] = date('Y-m-d', $c); $c = strtotime('+1 day', $c); break;
        case 'semana': $keys[] = date('Y-m-d', $c); $c = strtotime('+1 week', $c); break;
        case 'mes': $keys[] = date('Y-m', $c); $c = strtotime('first day of next month', $c); break;
        case 'ano': $keys[] = date('Y', $c); $c = strtotime((date('Y', $c) + 1) . '-01-01'); break;
    }
}
$serieOut = array_map(fn($k) => [$k, (int)($serie[$k]['pv'] ?? 0), (int)($serie[$k]['v'] ?? 0), (int)($serie[$k]['vis'] ?? 0)], array_unique($keys));

$heat = q("SELECT CAST(strftime('%w',t) AS INT) d, CAST(strftime('%H',t) AS INT) hr, COUNT(*) n FROM hits WHERE $W GROUP BY d, hr", $p);

$tabs = [];
foreach (['path', 'ref_host', 'country', 'region', 'city', 'browser', 'os', 'device', 'lang'] as $k)
    $tabs[$k] = q("SELECT COALESCE(NULLIF($k,''),'(vazio)') k, COUNT(*) pv, COUNT(DISTINCT vid) v FROM hits WHERE $W GROUP BY 1 ORDER BY pv DESC LIMIT 100", $p);
$tabs['entrada'] = q("SELECT path k, SUM(entry) pv, COUNT(DISTINCT vid) v FROM hits WHERE $W AND entry=1 GROUP BY 1 ORDER BY pv DESC LIMIT 100", $p);
$tabs['screen'] = q("SELECT CASE WHEN screen IS NULL THEN '(vazio)' WHEN screen<480 THEN 'até 479 px' WHEN screen<768 THEN '480–767 px' WHEN screen<1024 THEN '768–1023 px' WHEN screen<1440 THEN '1024–1439 px' ELSE '1440 px ou mais' END k, COUNT(*) pv, COUNT(DISTINCT vid) v FROM hits WHERE $W GROUP BY 1 ORDER BY pv DESC", $p);
if ($src === 'log') {
    $tabs['status'] = q("SELECT COALESCE(CAST(status AS TEXT),'(vazio)') k, COUNT(*) pv, COUNT(DISTINCT vid) v FROM hits WHERE $W GROUP BY 1 ORDER BY pv DESC", $p);
    $tabs['naoencontrado'] = q("SELECT path k, COUNT(*) pv, COUNT(DISTINCT vid) v FROM hits WHERE $W AND status=404 GROUP BY 1 ORDER BY pv DESC LIMIT 100", $p);
    $bp = []; $BW = where($src, $de, $ate, true, $arq, $f, $bp);
    $tabs['robos'] = q("SELECT browser k, COUNT(*) pv, COUNT(DISTINCT vid) v FROM hits WHERE $BW AND bot=1 GROUP BY 1 ORDER BY pv DESC LIMIT 100", $bp);
}
$mapa = q("SELECT city, region, country, lat, lon, COUNT(DISTINCT vid) v, COUNT(*) pv FROM hits WHERE $W AND lat IS NOT NULL GROUP BY lat, lon ORDER BY v DESC LIMIT 400", $p);

$total = q('SELECT src, COUNT(*) n, MIN(t) a, MAX(t) b FROM hits GROUP BY src', []);
$geoOk = is_file(geo_file());

$data = ['serie' => $serieOut, 'g' => $g, 'heat' => $heat, 'tabs' => $tabs, 'mapa' => $mapa, 'src' => $src];
$qs = function (array $over = []) use ($src, $per, $de, $ate, $g, $bots, $arq, $f) {
    $a = ['src' => $src, 'g' => $_GET['g'] ?? 'auto'];
    if ($per) $a['per'] = $per; else { $a['de'] = $de; $a['ate'] = $ate; }
    if ($bots) $a['bots'] = 1; if ($arq) $a['arq'] = 1;
    if ($f) $a['f'] = $f;
    $a = array_replace_recursive($a, $over);
    foreach ($a as $k => $v) if ($v === null) unset($a[$k]);
    if (isset($a['f'])) { foreach ($a['f'] as $k => $v) if ($v === null) unset($a['f'][$k]); if (!$a['f']) unset($a['f']); }
    return '?' . http_build_query($a);
};
$fmt = fn($n) => number_format((float)$n, 0, ',', '.');
$delta = function ($a, $b) { if (!$b) return ''; $d = ($a - $b) / $b * 100; return '<span class="d ' . ($d >= 0 ? 'up' : 'dn') . '">' . ($d >= 0 ? '▲' : '▼') . ' ' . number_format(abs($d), 0, ',', '.') . '%</span>'; };
$brd = fn($d) => date('d/m/Y', strtotime($d));
?>
<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Estatísticas de acesso — Mountain Bike Brasília</title>
<link rel="icon" href="/assets/favicon.ico?v=2">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<style>
.viz-root{--surface-1:#fff;--text-primary:#191919;--text-secondary:#666;--grid:#e6e6e6;--series-1:#257de0;--series-2:#f47230;--bar-bg:#cce3fd;
 --y:#ffcc00;--k:#111;color-scheme:light}
*{box-sizing:border-box}
body{margin:0;background:#f6f5f1;color:var(--text-primary);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:#7a5c00}
header.top{background:#000;border-bottom:4px solid var(--y);color:#fff;padding:12px 22px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header.top h1{margin:0;font-size:19px}header.top h1 a{color:var(--y);text-decoration:none}header.top .r{font-size:13px;color:#bbb}header.top .r a{color:#fff}
main{max-width:1240px;margin:0 auto;padding:18px 20px 60px}
.filters{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;background:#fff;border:1px solid #e4e4e4;border-radius:10px;padding:12px 14px;position:sticky;top:0;z-index:600}
.pills{display:flex;flex-wrap:wrap;gap:4px}.pills a{padding:5px 10px;border-radius:16px;border:1px solid #ddd;color:#222;text-decoration:none;font-size:13px;background:#fafafa}
.pills a.on{background:var(--y);border-color:#e6b800;font-weight:700}
.filters label{font-size:13px;color:var(--text-secondary);display:flex;gap:5px;align-items:center}
.filters input,.filters select,.filters button{font:inherit;font-size:13px;padding:5px 8px;border:1px solid #ccc;border-radius:6px;background:#fff}
.filters button{background:#111;color:#fff;border-color:#111;cursor:pointer}
.chips{margin:10px 0 0;display:flex;gap:6px;flex-wrap:wrap}.chip{background:#111;color:#fff;border-radius:14px;padding:3px 10px;font-size:13px;text-decoration:none}.chip:hover{background:#444;color:#fff}
.msg{background:#fff7d1;border:1px solid #e6b800;padding:10px 14px;border-radius:8px;margin:12px 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:16px 0}
.kpi{background:#fff;border:1px solid #e4e4e4;border-radius:10px;padding:12px 14px}.kpi b{display:block;font-size:28px;line-height:1.2;font-variant-numeric:tabular-nums}
.kpi span.l{color:var(--text-secondary);font-size:13px}.d{font-size:12px;margin-left:6px}.d.up{color:#00754a}.d.dn{color:#b42318}
.card{background:#fff;border:1px solid #e4e4e4;border-radius:10px;padding:14px 16px;margin:0 0 14px;min-width:0}
.card h2{font-size:15px;margin:0 0 2px}.card .sub{color:var(--text-secondary);font-size:12.5px;margin:0 0 10px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:14px}
.legend{display:flex;gap:16px;font-size:13px;color:var(--text-secondary);margin:0 0 6px}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:5px}
.legend i.ln{height:3px;border-radius:2px;vertical-align:3px}
svg text{fill:var(--text-secondary);font:11px system-ui,sans-serif}
.tip{position:fixed;pointer-events:none;background:#111;color:#fff;font-size:12.5px;padding:7px 10px;border-radius:6px;z-index:1000;display:none;white-space:nowrap;box-shadow:0 2px 8px rgba(0,0,0,.25)}
.tip b{color:var(--y)}
table.bk{width:100%;border-collapse:collapse;font-size:13.5px}table.bk th{font-size:12px;color:var(--text-secondary);text-align:right;font-weight:600;padding:2px 6px;border-bottom:1px solid #eee}
table.bk th:first-child{text-align:left}table.bk td{padding:4px 6px;border-bottom:1px solid #f2f2f2;text-align:right;font-variant-numeric:tabular-nums}
table.bk td:first-child{text-align:left;position:relative;max-width:0;width:70%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
table.bk td:first-child .bar{position:absolute;left:0;top:3px;bottom:3px;background:var(--bar-bg);border-radius:0 4px 4px 0;z-index:0}
table.bk td:first-child a,table.bk td:first-child span.t{position:relative;z-index:1;color:var(--text-primary);text-decoration:none}
table.bk td:first-child a:hover{text-decoration:underline}
.more{background:none;border:0;color:#7a5c00;cursor:pointer;font:inherit;font-size:13px;padding:6px 0}
#map{height:380px;border-radius:8px}
details.tbl summary,details.adm summary{cursor:pointer;color:#7a5c00;font-size:13px;margin-top:6px}
details.tbl table{font-size:12.5px;border-collapse:collapse;margin-top:6px}details.tbl td,details.tbl th{padding:2px 10px;border-bottom:1px solid #eee;text-align:right}
.adm form{margin:10px 0}.adm .note{font-size:13px;color:var(--text-secondary)}
.empty{color:var(--text-secondary);font-size:13px;padding:8px 0}
.heatwrap{overflow-x:auto}
@media (max-width:760px){.filters{position:static}.kpis{grid-template-columns:repeat(2,1fr)}.kpi b{font-size:22px}header.top h1{font-size:16px}}
footer{color:var(--text-secondary);font-size:12px;text-align:center;margin-top:24px}
</style></head>
<body class="viz-root">
<header class="top"><h1><a href="/">Mountain Bike Brasília</a> · Estatísticas de acesso</h1>
<div class="r">Agora: <b style="color:#fff"><?= $agora ?></b> visitante<?= $agora === 1 ? '' : 's' ?> (últimos 30 min) · <a href="?sair=1">Sair</a></div></header>
<main>
<?php if ($msg): ?><div class="msg"><?= h($msg) ?></div><?php endif; ?>
<?php if (!$geoOk): ?><div class="msg">A base de localização por IP ainda não foi instalada: países, estados e cidades ficarão vazios. Abra <b>Gerenciar dados</b>, no fim da página, e clique em <b>Baixar/atualizar base de localização</b>.</div><?php endif; ?>

<form class="filters" method="get">
  <div class="pills"><?php foreach ($presets as $k => [$lbl]) echo '<a class="' . ($per === $k ? 'on' : '') . '" href="' . h($qs(['per' => $k, 'de' => null, 'ate' => null])) . '">' . h($lbl) . '</a>'; ?></div>
  <label>De <input type="date" name="de" value="<?= h($de) ?>"></label>
  <label>até <input type="date" name="ate" value="<?= h($ate) ?>"></label>
  <label>Agrupar por <select name="g"><option value="auto">Automático</option><?php foreach ($grans as $k => $l) echo '<option value="' . $k . '"' . (($_GET['g'] ?? '') === $k ? ' selected' : '') . ">$l</option>"; ?></select></label>
  <label>Fonte <select name="src"><option value="js"<?= $src === 'js' ? ' selected' : '' ?>>Visitantes (script do site)</option><option value="log"<?= $src === 'log' ? ' selected' : '' ?>>Log do servidor (CSV importado)</option></select></label>
  <?php if ($src === 'log'): ?>
  <label><input type="checkbox" name="bots" value="1"<?= $bots ? ' checked' : '' ?>> incluir robôs</label>
  <label><input type="checkbox" name="arq" value="1"<?= $arq ? ' checked' : '' ?>> incluir arquivos (imagens, css…)</label>
  <?php endif; ?>
  <?php foreach ($f as $k => $v) echo '<input type="hidden" name="f[' . h($k) . ']" value="' . h($v) . '">'; ?>
  <button>Aplicar</button>
</form>
<?php if ($f): ?><div class="chips"><?php foreach ($f as $k => $v) echo '<a class="chip" title="Remover filtro" href="' . h($qs(['f' => [$k => null]])) . '">' . h($fkeys[$k]) . ': ' . h($v) . ' ✕</a>'; ?></div><?php endif; ?>

<p class="sub" style="margin:12px 0 0;color:#666;font-size:13px"><?= $brd($de) ?> a <?= $brd($ate) ?> (<?= $dias ?> dia<?= $dias > 1 ? 's' : '' ?>) · comparado com <?= $brd($pde) ?> a <?= $brd($pate) ?> · horários de Brasília</p>
<div class="kpis">
  <div class="kpi"><span class="l">Páginas vistas</span><b><?= $fmt($kpi['pv']) ?></b><?= $delta($kpi['pv'], $prev['pv']) ?></div>
  <div class="kpi"><span class="l">Visitantes (únicos por dia)</span><b><?= $fmt($kpi['v']) ?></b><?= $delta($kpi['v'], $prev['v']) ?></div>
  <div class="kpi"><span class="l">Visitas (sessões)</span><b><?= $fmt($kpi['vis']) ?></b><?= $delta((int)$kpi['vis'], (int)$prev['vis']) ?></div>
  <div class="kpi"><span class="l">Páginas por visita</span><b><?= $kpi['vis'] ? number_format($kpi['pv'] / $kpi['vis'], 1, ',', '.') : '–' ?></b></div>
  <div class="kpi"><span class="l">Média de páginas por dia</span><b><?= $fmt($kpi['pv'] / max(1, $dias)) ?></b></div>
</div>

<section class="card">
  <h2>Páginas vistas e visitantes por <?= h(strtolower($grans[$g])) ?></h2>
  <div class="legend"><span><i style="background:var(--series-1)"></i>Páginas vistas</span><span><i class="ln" style="background:var(--series-2)"></i>Visitantes</span></div>
  <div id="serie"></div>
  <details class="tbl"><summary>Ver em tabela</summary><div id="serieTbl"></div></details>
</section>

<div class="grid2">
  <section class="card"><h2>Dia da semana × hora do dia</h2><p class="sub">Páginas vistas; quanto mais escuro, mais acessos.</p><div class="heatwrap" id="heat"></div></section>
  <section class="card"><h2>De onde vêm os visitantes</h2><p class="sub">Cidades estimadas pelo IP; o tamanho do círculo é o número de visitantes.</p><div id="map"></div></section>
</div>

<div class="grid2" id="tabs"></div>

<details class="adm card"><summary><b>Gerenciar dados</b></summary>
  <form method="post" enctype="multipart/form-data">
    <input type="hidden" name="csrf" value="<?= h($_SESSION['csrf']) ?>"><input type="hidden" name="acao" value="csv"><input type="hidden" name="volta" value="<?= h(ltrim($qs(), '?')) ?>">
    <p><b>Importar logs de acesso do hPanel</b> (Hostinger → Analytics → Access logs → Download logs). A Hostinger guarda só 7 dias: importe toda semana. Linhas repetidas são ignoradas.</p>
    <input type="file" name="csv" accept=".csv,text/csv" required>
    <label>Horário do arquivo <select name="tz"><option value="UTC">UTC</option><option value="BR">Brasília</option></select></label>
    <button>Importar</button>
  </form>
  <form method="post">
    <input type="hidden" name="csrf" value="<?= h($_SESSION['csrf']) ?>"><input type="hidden" name="acao" value="geo">
    <p><b>Base de localização por IP</b>: <?= $geoOk ? 'instalada (' . h(kv('geo_version') ?? 'versão desconhecida') . ')' : 'não instalada' ?>. A DB-IP publica uma nova todo mês.</p>
    <button>Baixar/atualizar base de localização</button> <span class="note">(cerca de 60 MB; pode levar um minuto)</span>
  </form>
  <p><button type="button" id="eu" class="more"></button></p>
  <p class="note">Registros guardados:
  <?php foreach ($total as $t) echo h($t['src'] === 'js' ? 'script' : 'log') . ': ' . $fmt($t['n']) . ' (' . $brd($t['a']) . ' a ' . $brd($t['b']) . ') · '; ?>
  Pasta de dados: <code><?= h(data_dir()) ?></code></p>
  <p class="note">Privacidade: não há cookies de rastreamento. O IP é guardado sem o último número, e o visitante é identificado só por um código que muda a cada dia.</p>
</details>
<footer><a href="https://db-ip.com">IP Geolocation by DB-IP</a> (CC BY 4.0) · Mapa © OpenStreetMap</footer>
</main>
<div class="tip" id="tip"></div>
<script>window.STATS=<?= json_encode($data, JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP) ?>;window.FKEYS=<?= json_encode($fkeys, JSON_UNESCAPED_UNICODE) ?>;window.QS=<?= json_encode($qs()) ?>;</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script src="stats.js?v=1"></script>
</body></html>
