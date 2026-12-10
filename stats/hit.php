<?php
// Recebe o aviso de página vista enviado por /assets/site.js. Responde 204 sempre.
declare(strict_types=1);
define('MTBB_STATS', 1);
header('Cache-Control: no-store');
http_response_code(204);
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') exit;
require __DIR__ . '/lib.php';

try {
    $path = substr((string)($_POST['p'] ?? ''), 0, 300);
    if ($path === '' || $path[0] !== '/' || !is_page_path($path)) exit;
    $ua = substr((string)($_SERVER['HTTP_USER_AGENT'] ?? ''), 0, 400);
    $u = parse_ua($ua);
    $ip = client_ip();
    $t = date('Y-m-d H:i:s');
    $ref = substr((string)($_POST['r'] ?? ''), 0, 400);
    $rh = $ref !== '' ? ref_host($ref) : '';
    $vid = visitor_id($ip, $ua, substr($t, 0, 10));
    $lang = strtolower(substr(preg_replace('/[^A-Za-z-]/', '', (string)($_POST['l'] ?? '')), 0, 10));
    insert_hit([
        't' => $t, 'src' => 'js', 'page' => 1, 'path' => $path,
        'ref_host' => $rh ?: null, 'ref' => $rh ? $ref : null,
        'browser' => $u['browser'], 'os' => $u['os'], 'device' => $u['device'], 'bot' => $u['bot'],
        'lang' => $lang ?: null, 'screen' => (int)($_POST['w'] ?? 0) ?: null,
        'vid' => $vid, 'entry' => is_entry($vid, $t, 'js'), 'ip' => anon_ip($ip),
    ] + geo($ip));
} catch (Throwable $e) {
    error_log('mtbb stats: ' . $e->getMessage());
}
