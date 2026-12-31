<?php
/*
 * 그누보드5 테마 미리보기 라우터. PHP 내장 서버(tools/preview.py)에서만 쓴다.
 *
 * common.php 를 읽는 순간에 메모리에서만 테마 이름을 바꾼다. 디스크의 파일과 DB 의 테마 설정은 그대로라서
 * 원래 사이트는 쓰던 테마로 계속 보인다. $config['cf_theme'] 자체를 바꿔야 theme/... 스킨의 경로까지 새 테마를 가리킨다.
 * 정보 수정 화면은 코어가 최고관리자에게 열지 않으므로, 그 화면을 그릴 때만 보통 회원으로 낮춘다. 저장하는 화면은 낮추지 않아 코어가 그대로 막는다.
 * 코어의 최신글·문서 캐시도 쓰지 않는다. 캐시에는 그 화면의 주소가 들어가는데, 포트와 테마가 다른 미리보기끼리 같은 파일을 쓴다.
 * 예시 게시판(samples.php)은 tools/preview.py 가 G5_PREVIEW_SAMPLES 를 줄 때만 얹는다.
 */
if (PHP_SAPI !== 'cli-server') {
    exit;
}

final class G5PreviewWrapper
{
    /** 테마 경로를 정하는 줄. 이 줄 앞에 새 테마 이름을 넣는다(줄 수는 바꾸지 않는다). */
    const ANCHOR = '/^if\s*\(\s*isset\(\$config\[\'cf_theme\'\]\)\s*&&\s*trim\(\$config\[\'cf_theme\'\]\)\s*\)/m';

    /** DB 에 이어진 뒤 처음 묻는 줄. 예시 게시판은 이 줄 끝에서 얹는다. 게시판을 읽기 전이어야 한다. */
    const CONNECTED = '/^\h*if\s*\(\s*defined\(\'G5_TIMEZONE\'\)\s*\)\s*sql_query\(.*\);/m';

    public static $target = '';
    public static $theme = '';
    public $context;
    private $handle;

    public static function on()
    {
        stream_wrapper_unregister('file');
        stream_wrapper_register('file', __CLASS__);
    }

    /** 원래 파일 처리기로 잠시 돌아가 일을 시키고, 아직 필요하면 다시 끼어든다. */
    private static function native($work)
    {
        stream_wrapper_restore('file');
        $result = $work();
        if (self::$target !== '') {
            self::on();
        }
        return $result;
    }

    public function stream_open($path, $mode, $options, &$opened)
    {
        $wanted = self::$target !== '' && strcasecmp(str_replace('\\', '/', $path), self::$target) === 0;
        $this->handle = self::native(function () use ($path, $mode, $wanted) {
            if (!$wanted) {
                return @fopen($path, $mode);
            }
            $patched = preg_replace_callback(self::ANCHOR, function ($found) {
                // 최고관리자가 열면 코어가 하루에 한 번 오래된 자료를 치운다. 예시를 얹은 동안은 DB 가 거절해 파일만 지워지므로 이미 한 것으로 둔다
                return (getenv('G5_PREVIEW_SAMPLES') ? '$config[\'cf_optimize_date\'] = G5_TIME_YMD; ' : '').'$config[\'cf_theme\'] = '.var_export(G5PreviewWrapper::$theme, true).'; g5_preview_leave_cache(); $is_admin = g5_preview_role(isset($is_admin) ? $is_admin : \'\'); '.$found[0];
            }, file_get_contents($path), 1, $count);
            if ($count !== 1) {
                http_response_code(500);
                exit('미리보기: common.php 에서 테마 경로를 정하는 줄을 찾지 못했습니다.');
            }
            if (getenv('G5_PREVIEW_SAMPLES')) {
                $patched = preg_replace(self::CONNECTED, '$0 g5_preview_samples();', $patched, 1, $count);
                if ($count !== 1) {
                    g5_preview_samples_stop('common.php 에서 DB 에 이어진 뒤의 줄을 찾지 못했습니다. 이 그누보드5 판에서는 --sample-boards 를 쓸 수 없습니다.');
                }
            }
            // common.php 를 바꿔 건넸으면 할 일이 끝났다. 뒤의 파일 작업은 모두 원래 처리기가 맡는다.
            G5PreviewWrapper::$target = '';
            $memory = fopen('php://memory', 'w+b');
            fwrite($memory, $patched);
            rewind($memory);
            return $memory;
        });
        return is_resource($this->handle);
    }

    public function stream_read($count) { return fread($this->handle, $count); }
    public function stream_write($data) { return fwrite($this->handle, $data); }
    public function stream_eof() { return feof($this->handle); }
    public function stream_stat() { return fstat($this->handle); }
    public function stream_tell() { return ftell($this->handle); }
    public function stream_seek($offset, $whence) { return fseek($this->handle, $offset, $whence) === 0; }
    public function stream_flush() { return fflush($this->handle); }
    public function stream_lock($operation) { return $operation ? flock($this->handle, $operation) : true; }
    public function stream_set_option($option, $arg1, $arg2) { return false; }
    public function stream_close() { fclose($this->handle); }

    // common.php 를 읽기 전에 폴더를 만지는 화면도 있다
    public function dir_opendir($path, $options)
    {
        $this->handle = self::native(function () use ($path) { return @opendir($path); });
        return is_resource($this->handle);
    }
    public function dir_readdir() { return readdir($this->handle); }
    public function dir_rewinddir() { rewinddir($this->handle); return true; }
    public function dir_closedir() { closedir($this->handle); return true; }
    public function mkdir($path, $mode, $options)
    {
        return self::native(function () use ($path, $mode, $options) { return mkdir($path, $mode, (bool) ($options & STREAM_MKDIR_RECURSIVE)); });
    }
    public function rmdir($path, $options) { return self::native(function () use ($path) { return rmdir($path); }); }
    public function unlink($path) { return self::native(function () use ($path) { return unlink($path); }); }
    public function rename($from, $to) { return self::native(function () use ($from, $to) { return rename($from, $to); }); }

    public function url_stat($path, $flags)
    {
        return self::native(function () use ($path) { return @stat($path); });
    }
}

/** 코어의 캐시 자리에 대신 앉는다. 코어는 FileCache 가 아닌 것에는 저장하지도 읽지도 않는다. */
final class G5PreviewNoCache
{
    public function get($key, $expired_time = 0) { return false; }
    public function save($key, $data, $ttl = 60, $raw = false) { return false; }
    public function delete($key) { return false; }
}

/** 정보 수정 화면과 그 앞의 비밀번호 확인에서만 최고관리자를 보통 회원으로 낮춘다. 권한을 올리는 일은 없다. */
function g5_preview_role($is_admin)
{
    $lowered = array('/bbs/member_confirm.php', '/bbs/register_form.php');
    return $is_admin === 'super' && in_array($_SERVER['SCRIPT_NAME'], $lowered, true) ? '' : $is_admin;
}

/** 코어의 hook 으로 캐시를 끊는다. 글을 썼을 때 그 게시판의 캐시를(실제 사이트의 것까지) 비우는 일만 대신 한다. */
function g5_preview_leave_cache()
{
    if (!function_exists('add_replace')) {
        return;
    }
    add_replace('get_cachemanage_instance', 'g5_preview_no_cache', 8, 1);
    add_replace('g5_delete_cache_by_prefix', 'g5_preview_drop_cache', 8, 2);
}

function g5_preview_no_cache($instance)
{
    return new G5PreviewNoCache();
}

function g5_preview_drop_cache($files, $key)
{
    $files = glob(G5_DATA_PATH.'/cache/'.$key.'*') ?: array();
    foreach ($files as $file) {
        unlink($file);
    }
    return $files;
}

/** 코어가 .htaccess 에 쓰는 짧은 주소 규칙(lib/uri.lib.php, lib/shop.uri.lib.php). 파일이 없을 때만 본다. */
const G5_PREVIEW_REWRITES = array(
    '#^shop/list-([0-9a-z]+)$#'        => 'shop/list.php?ca_id=$1&rewrite=1',
    '#^shop/type-([0-9a-z]+)$#'        => 'shop/listtype.php?type=$1&rewrite=1',
    '#^shop/([0-9a-zA-Z_\-]+)$#'       => 'shop/item.php?it_id=$1&rewrite=1',
    '#^shop/([^/]+)/$#'                => 'shop/item.php?it_seo_title=$1&rewrite=1',
    '#^content/([0-9a-zA-Z_]+)$#'      => 'bbs/content.php?co_id=$1&rewrite=1',
    '#^content/([^/]+)/$#'             => 'bbs/content.php?co_seo_title=$1&rewrite=1',
    '#^rss/([0-9a-zA-Z_]+)$#'          => 'bbs/rss.php?bo_table=$1',
    '#^([0-9a-zA-Z_]+)$#'              => 'bbs/board.php?bo_table=$1&rewrite=1',
    '#^([0-9a-zA-Z_]+)/([^/]+)/$#'     => 'bbs/board.php?bo_table=$1&wr_seo_title=$2&rewrite=1',
    '#^([0-9a-zA-Z_]+)/write$#'        => 'bbs/write.php?bo_table=$1&rewrite=1',
    '#^([0-9a-zA-Z_]+)/([0-9]+)$#'     => 'bbs/board.php?bo_table=$1&wr_id=$2&rewrite=1',
);
/** data 폴더에서 보내도 되는 종류. 세션, 로그, 설정의 사본은 여기에 없어 막힌다. */
const G5_PREVIEW_DATA_TYPES = '/\.(jpe?g|png|gif|webp|avif|svg|ico|bmp|css|js|mp4|webm|mp3|woff2?|ttf|pdf)$/i';

/** 관리자가 올린 배너·이벤트·문서 그림은 코어가 확장자 없이 번호나 이름으로 저장한다. */
const G5_PREVIEW_DATA_IMAGES = '#^/data/(banner|event|content)/[0-9a-zA-Z_]+$#i';

/** 짧은 주소를 [실제 경로, 더할 값] 으로 바꾼다. 해당하는 규칙이 없으면 null. */
function g5_preview_rewrite($path)
{
    foreach (G5_PREVIEW_REWRITES as $pattern => $to) {
        if (!preg_match($pattern, ltrim($path, '/'), $found)) {
            continue;
        }
        $query = preg_replace_callback('/\$(\d)/', function ($n) use ($found) { return rawurlencode($found[(int) $n[1]]); }, $to);
        list($file, $values) = explode('?', $query, 2);
        parse_str($values, $values);
        return array('/'.$file, $values);
    }
    return null;
}

/**
 * 주소를 보낼 파일로 바꾼다. 설치 폴더 밖, 점으로 시작하는 파일, data 안의 사사로운 파일이면 null.
 * 요청 글자가 아니라 realpath 가 푼 진짜 경로로 판단한다. Windows 의 짧은 이름(ENV~1)과 역슬래시도 거기서 풀린다.
 */
function g5_preview_target($root, $path)
{
    if (preg_match('#[\\\\:\x00]|^//|(^|/)\.\.?(/|$)#', $path)) {
        return null;
    }
    $file = realpath($root.$path);
    if ($file === false) {
        return null;
    }
    $file = str_replace('\\', '/', $file);
    if (is_dir($file)) {
        $file = rtrim($file, '/').'/index.php';
    }
    if (!is_file($file) || strpos($file, $root.'/') !== 0) {
        return null;
    }
    $inside = substr($file, strlen($root));
    if (strpos($inside, '/.') !== false || preg_match('/\.inc$/i', $inside)) {
        return null;
    }
    $is_php = (bool) preg_match('/\.(php\d?|phtml|phar)$/i', $file);
    if (stripos($inside, '/data/') === 0 && ($is_php || !preg_match(G5_PREVIEW_DATA_TYPES, $file) && !preg_match(G5_PREVIEW_DATA_IMAGES, $inside))) {
        return null;
    }
    return array($file, $is_php);
}

function g5_preview_stop($status)
{
    http_response_code($status);
    header('Content-Type: text/plain; charset=utf-8');
    echo $status;
}

// 다른 사이트가 제 이름을 이 컴퓨터로 돌려 미리보기를 읽지 못하게 한다
if (!preg_match('/^(127\.0\.0\.1|localhost)(:\d+)?$/i', isset($_SERVER['HTTP_HOST']) ? $_SERVER['HTTP_HOST'] : '')) {
    g5_preview_stop(403);
    return true;
}

$g5_preview_root = rtrim(str_replace('\\', '/', realpath($_SERVER['DOCUMENT_ROOT'])), '/');
// parse_url 은 //이름/ 을 다른 서버로 읽는다. 내장 서버가 보는 것과 같게 물음표 앞만 자른다
$g5_preview_path = rawurldecode(explode('?', $_SERVER['REQUEST_URI'], 2)[0]);
$g5_preview_found = g5_preview_target($g5_preview_root, $g5_preview_path);

if ($g5_preview_found === null && !file_exists($g5_preview_root.$g5_preview_path) && ($g5_preview_short = g5_preview_rewrite($g5_preview_path))) {
    $g5_preview_path = $g5_preview_short[0];
    $g5_preview_found = g5_preview_target($g5_preview_root, $g5_preview_path);
    $_GET += $g5_preview_short[1]; // 주소에 직접 적은 값이 이긴다(QSA)
    $_REQUEST += $g5_preview_short[1];
    $_SERVER['QUERY_STRING'] = http_build_query($_GET);
}
if ($g5_preview_found === null) {
    g5_preview_stop(404);
    return true;
}
if (!$g5_preview_found[1]) {
    return false; // 그림·CSS·JS 는 내장 서버가 그대로 보낸다
}
if (is_dir($g5_preview_root.$g5_preview_path) && substr($g5_preview_path, -1) !== '/') {
    header('Location: '.$g5_preview_path.'/', true, 301);
    return true;
}

$_SERVER['SCRIPT_FILENAME'] = $g5_preview_found[0];
$_SERVER['SCRIPT_NAME'] = $_SERVER['PHP_SELF'] = substr($g5_preview_found[0], strlen($g5_preview_root));
unset($_SERVER['PATH_INFO']);
if (getenv('G5_PREVIEW_SAMPLES')) {
    require __DIR__.'/samples.php';
    if (g5_preview_is_closed($_SERVER['SCRIPT_NAME'], $_SERVER['REQUEST_METHOD'])) {
        http_response_code(403);
        header('Content-Type: text/plain; charset=utf-8');
        echo '예시 게시판을 얹은 미리보기에서는 저장하거나 지우거나 보내지 않습니다. 저장까지 보려면 --sample-boards 없이 켜세요.';
        return true;
    }
}
G5PreviewWrapper::$theme = (string) getenv('G5_PREVIEW_THEME');
G5PreviewWrapper::$target = $g5_preview_root.'/common.php';
chdir(dirname($g5_preview_found[0]));
unset($g5_preview_root, $g5_preview_path, $g5_preview_found, $g5_preview_short);
header('X-G5-Preview: 1'); // 실제 사이트로 잘못 읽지 않게 한다(tools/live_theme.py)
G5PreviewWrapper::on();
require $_SERVER['SCRIPT_FILENAME'];
