<?php
// PHP synthetic tests against the actual prior and proposed snippet code.
$target_home = 'https://jobkorea365.com/';
$filter = null;
function home_url($path) { global $target_home; return $target_home; }
function add_filter($name, $callback, $priority, $args) {
    global $filter;
    if ($name !== 'robots_txt' || $priority !== 20 || $args !== 2) throw new Exception('unexpected filter');
    $filter = $callback;
}
function load_callback($path) { global $filter; $filter=null; eval(file_get_contents($path)); return $filter; }
function check_equal($a,$b,$label) { if ($a !== $b) throw new Exception($label); echo "PASS $label\n"; }
$old=load_callback(__DIR__.'/../scripts/block_junk_search_urls_robots.php');
$new=load_callback(__DIR__.'/../scripts/jobkorea365_robots_snippet16_review.php');
$token="#DaumWebMasterTool:synthetic-token\n";
$legacy=$old($token,1);
check_equal($new($token,1),"User-agent: *\n".$legacy."\nSitemap: https://jobkorea365.com/sitemap_index.xml\n",'exact orphan');
check_equal($new($token,0),$token,'private site unchanged');
foreach (["User-agent: *\nDisallow: /admin/\n".$token, "Sitemap: https://jobkorea365.com/existing.xml\n".$token, "# unknown\n".$token, $token.$token, "", "Disallow: /\n".$token] as $i=>$input) {
    check_equal($new($input,1),$old($input,1),"preserve legacy mismatch ".$i);
}
$target_home='https://other.example/';
check_equal($new($token,1),$old($token,1),'other host unchanged');
echo "PHP synthetic tests 9/9 passed\n";
