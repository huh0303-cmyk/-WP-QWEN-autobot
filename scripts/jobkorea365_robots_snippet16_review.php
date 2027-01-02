// JobKorea365-only candidate for existing snippet ID16. Review before activation.
// Keep original append behavior unless the exact observed ungrouped Daum-only upstream output matches.
add_filter('robots_txt', function ($output, $public) {
    if ((int) $public !== 1) {
        return $output;
    }
    $lines = preg_split('/\r\n|\n|\r/', (string) $output);
    $nonempty = array_values(array_filter($lines, function ($line) {
        return trim($line) !== '';
    }));
    $repair = rtrim(home_url('/'), '/') === 'https://jobkorea365.com'
        && count($nonempty) === 1
        && preg_match('/^#DaumWebMasterTool:[^\r\n]+$/D', $nonempty[0]) === 1;
    if ($repair) {
        $output = "User-agent: *\n" . $output;
    }
    $output .= "\n# Block internal search / search+feed combo URLs (crawl budget waste)\n";
    $output .= "Disallow: /*?s=\n";
    $output .= "Disallow: /*?*&s=\n";
    $output .= "\n# Block other low-value auto-generated URLs (crawl budget waste)\n";
    $output .= "Disallow: /*?attachment_id=\n";
    $output .= "Disallow: /*/trackback/\n";
    $output .= "Disallow: /*?replytocom=\n";
    if ($repair) {
        $output .= "\nSitemap: https://jobkorea365.com/sitemap_index.xml\n";
    }
    return $output;
}, 20, 2);
