<?php
namespace VisitorCounterTest;
// Run: php tests/daily_visitor_counter_test.php. No WordPress or network needed.
$GLOBALS['test_actions']=[];
$GLOBALS['test_options']=['daily_visitor_count_2026-12-23'=>100,'daily_visitor_total_all_time'=>800];
$GLOBALS['test_cookie_writes']=[];
$GLOBALS['test_headers']=false;
$GLOBALS['test_cookie_ok']=true;
$GLOBALS['test_http']=200;
function add_action($h,$fn,$p=10){$GLOBALS['test_actions'][$h][$p]=$fn;}
function is_admin(){return false;} function is_feed(){return $GLOBALS['feed']??false;} function is_404(){return $GLOBALS['notfound']??false;} function is_preview(){return false;} function is_trackback(){return false;} function wp_doing_ajax(){return false;} function wp_doing_cron(){return false;} function is_ssl(){return true;}
function headers_sent(){return $GLOBALS['test_headers'];} function http_response_code(){return $GLOBALS['test_http'];}
function wp_date($f,$t,$z){return $t===null?'2026-12-23':gmdate($f,$t);}
function get_option($k,$d){return $GLOBALS['test_options'][$k]??$d;} function update_option($k,$v,$a){$GLOBALS['test_options'][$k]=$v;}
function setcookie(...$a){$GLOBALS['test_cookie_writes'][]=$a;return $GLOBALS['test_cookie_ok'];}
function determine_locale(){return 'ko';} function esc_html($s){return $s;} function number_format_i18n($n){return (string)$n;}
function register_rest_route($ns,$p,$args){$GLOBALS['route']=$args;}
const DAY_IN_SECONDS=86400;
function check($b,$m){if(!$b)throw new \Exception($m);}
$snippet = file_get_contents(__DIR__ . '/../scripts/daily_visitor_counter.php');
eval('namespace VisitorCounterTest;' . str_replace('new DateTimeZone', 'new \\DateTimeZone', $snippet));
$track=$GLOBALS['test_actions']['template_redirect'][99];
$footer=$GLOBALS['test_actions']['wp_footer'][95];
$count=fn()=>get_option('daily_visitor_count_2026-12-23',0);
$_SERVER=['REQUEST_METHOD'=>'GET','HTTP_USER_AGENT'=>'Mozilla'];
$_COOKIE=[];$_GET=[];
$track();$track();check($count()===101,'new/dedup');
ob_start();$footer();$footer();$html=ob_get_clean();check($count()===101 && strpos($html,'101')!==false,'footer read only');
$_COOKIE=['dvc_counted_20261223'=>'1'];$track();check($count()===101,'returning');
$_COOKIE=[];$GLOBALS['test_headers']=true;$track();$GLOBALS['test_headers']=false;
$GLOBALS['test_cookie_ok']=false;$track();$GLOBALS['test_cookie_ok']=true;
check($count()===101,'headers/cookie unavailable');
foreach ([['REQUEST_METHOD','HEAD'],['HTTP_USER_AGENT','kube-probe'],['HTTP_SEC_PURPOSE','prefetch']] as [$k,$v]){ $old=$_SERVER;$_SERVER[$k]=$v;$track();$_SERVER=$old; }
$_GET['rest_route']='/site-stats/v1/visitors';$track();$_GET=[];
$GLOBALS['test_http']=301;$track();$GLOBALS['test_http']=200;
$GLOBALS['notfound']=true;$track();$GLOBALS['notfound']=false;
$GLOBALS['feed']=true;$track();$GLOBALS['feed']=false;
check($count()===101 && get_option('daily_visitor_total_all_time',0)===801,'excluded or unchanged');
($GLOBALS['test_actions']['rest_api_init'][10])();$stats=($GLOBALS['route']['callback'])();check($stats['count']===101&&$stats['total']===801,'read-only REST result');
echo "PASS: counting, repeat cookie, footer, late headers, cookie failure, HEAD, health probe, prefetch, REST, redirects, 404, feeds, persisted counters\n";