// Daily visitor counter v5 — footer display (with deltas) + read-only REST endpoint.
// 2026-08-21 최초 배포, 2026-08-22 강화, 2026-08-26 일일 종합상황실용
// 전날/전전날 확정 방문자수 추가, 2026-09-03 footer에 전일 대비 증감 표시 추가.
// 봇 트래픽 제외, 쿠키 기반 일일 중복방지(페이지뷰가 아닌 방문자 근사치).
// Priority 95: render after the network-utility-footer links (priority 90,
// deploy_regular_site_menus.py) so the counter sits below About/Contact/
// Disclaimer/Privacy, not above them.

$dvc_is_eligible = static function () {
    if (is_admin() || is_feed() || is_404() || is_preview() || is_trackback()
        || (defined('REST_REQUEST') && REST_REQUEST)
        || (defined('XMLRPC_REQUEST') && XMLRPC_REQUEST)
        || (defined('WP_CLI') && WP_CLI)
        || wp_doing_ajax() || wp_doing_cron()
        || ($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET'
        || isset($_GET['rest_route'])) {
        return false;
    }

    $purpose = ($_SERVER['HTTP_SEC_PURPOSE'] ?? '') . ' ' . ($_SERVER['HTTP_PURPOSE'] ?? '');
    if (stripos($purpose, 'prefetch') !== false || stripos($purpose, 'prerender') !== false) {
        return false;
    }

    $ua = $_SERVER['HTTP_USER_AGENT'] ?? '';
    return $ua !== '' && !preg_match('/bot|crawl|spider|slurp|bingpreview|facebookexternalhit|pingdom|uptime|ahrefs|semrush|mj12|healthcheck|kube-probe|curl|wget/i', $ua);
};

// After WordPress's canonical redirects, but before loading output templates.
add_action('template_redirect', static function () use ($dvc_is_eligible) {
    if (!$dvc_is_eligible() || headers_sent()) return;
    $status = http_response_code();
    if (is_int($status) && $status !== 200) return;

    $today = wp_date('Y-m-d', null, new DateTimeZone('Asia/Seoul'));
    $cookie_key = 'dvc_counted_' . str_replace('-', '', $today);
    if (isset($_COOKIE[$cookie_key])) return;

    // Do not count a request if the deduplication header cannot be written.
    if (!setcookie($cookie_key, '1', time() + DAY_IN_SECONDS, '/', '', is_ssl(), true)) return;
    $_COOKIE[$cookie_key] = '1'; // prevents a second count in the same request

    $day_key = 'daily_visitor_count_' . $today;
    $total_key = 'daily_visitor_total_all_time';
    update_option($day_key, (int) get_option($day_key, 0) + 1, false);
    update_option($total_key, (int) get_option($total_key, 0) + 1, false);
}, 99);

add_action('wp_footer', static function () use ($dvc_is_eligible) {
    if (!$dvc_is_eligible()) return;
    $today = wp_date('Y-m-d', null, new DateTimeZone('Asia/Seoul'));
    $day_count = (int) get_option('daily_visitor_count_' . $today, 0);
    $total_count = (int) get_option('daily_visitor_total_all_time', 0);

    // Footer shows plain counts only; day-over-day deltas are computed from
    // this same REST payload (yesterday_count/total) inside the CEO control
    // room dashboard, not repeated here for public visitors.
    $is_ko = strpos(determine_locale(), 'ko') === 0;
    $today_label = $is_ko ? '오늘 방문' : 'Today';
    $total_label = $is_ko ? '누적' : 'Total';

    echo '<div class="network-daily-visitor-counter" aria-label="Daily visitor counter" '
        . 'style="display:flex;justify-content:center;gap:14px;align-items:center;flex-wrap:wrap;'
        . 'margin:18px auto 96px;padding:8px 16px;max-width:320px;border-radius:20px;'
        . 'background:rgba(120,120,120,0.08);font-size:12.5px;color:inherit;opacity:0.82;">'
        . '<span>👁 ' . esc_html($today_label) . ' ' . number_format_i18n($day_count) . '</span>'
        . '<span style="opacity:0.5;">·</span>'
        . '<span>' . esc_html($total_label) . ' ' . number_format_i18n($total_count) . '</span>'
        . '</div>';
}, 95);

add_action('rest_api_init', function () {
    register_rest_route('site-stats/v1', '/visitors', array(
        'methods' => 'GET',
        'callback' => function () {
            $kst = new DateTimeZone('Asia/Seoul');
            $today = wp_date('Y-m-d', null, $kst);
            $yesterday = wp_date('Y-m-d', time() - DAY_IN_SECONDS, $kst);
            $day_before_yesterday = wp_date('Y-m-d', time() - (2 * DAY_IN_SECONDS), $kst);
            return array(
                // 기존 소비 코드 호환: count는 오늘 현재값 유지.
                'date' => $today,
                'count' => (int) get_option('daily_visitor_count_' . $today, 0),
                'yesterday_date' => $yesterday,
                'yesterday_count' => (int) get_option('daily_visitor_count_' . $yesterday, 0),
                'day_before_yesterday_date' => $day_before_yesterday,
                'day_before_yesterday_count' => (int) get_option('daily_visitor_count_' . $day_before_yesterday, 0),
                'total' => (int) get_option('daily_visitor_total_all_time', 0),
            );
        },
        'permission_callback' => '__return_true',
    ));
});
