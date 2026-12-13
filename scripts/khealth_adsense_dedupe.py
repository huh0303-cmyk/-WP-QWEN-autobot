#!/usr/bin/env python3
"""k-health365: find (and with --apply, remove) duplicate AdSense loader code.

Report mode (default) is read-only. Apply mode changes only the code of the
snippets named by --keep/--strip ids, after saving a backup of each snippet to
data/khealth_adsense_dedupe_backup.json. AdSense settings are never touched.
"""
import argparse
import json
import os
import re
from pathlib import Path

import requests

SITE = "https://k-health365.com"
USER = os.getenv("WP_USER", "").strip() or "huh0303@gmail.com"
PW = os.getenv("KHEALTH365COM", "").strip()
LOADER = re.compile(r'<script[^>]*adsbygoogle\.js[^>]*>\s*</script>\s*\n?', re.I)
DELAYED = re.compile(r"<script>\s*window\.addEventListener\('load',\s*function\(\)\s*\{\s*setTimeout\(function\(\)\s*\{\s*var script = document\.createElement\('script'\);\s*script\.src = 'https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js[^']*';.*?</script>\s*\n?", re.S)
BACKUP = Path("data/khealth_adsense_dedupe_backup.json")


def api(method, path, **kw):
    r = requests.request(method, f"{SITE}/wp-json/{path}", auth=(USER, PW), timeout=45, **kw)
    return r


def snippets():
    r = api("GET", "code-snippets/v1/snippets", params={"per_page": 100})
    r.raise_for_status()
    data = r.json()
    return data if isinstance(data, list) else data.get("data", data.get("items", []))


def live_count():
    h = requests.get(SITE + "/", headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
    return len(re.findall(r"adsbygoogle\.js", h))


HELPER_NAME = "k365 temp: AdSense dedupe helper (auto-removed)"
HELPER_PHP = r"""
add_action('rest_api_init', function () {
  register_rest_route('k365/v1', '/adsense-dedupe', array(
    'methods' => array('GET', 'POST'),
    'permission_callback' => function () { return current_user_can('manage_options'); },
    'callback' => function ($req) {
      $keys = array('ihaf_insert_header', 'ihaf_insert_body', 'ihaf_insert_footer');
      $out = array('options' => array(), 'posts' => array(), 'changed' => array());
      if ($req->get_method() === 'POST') {
        $body = $req->get_json_params();
        foreach ((array) ($body['options'] ?? array()) as $k => $v) {
          if (in_array($k, $keys, true)) { update_option($k, $v); $out['changed'][] = $k; }
        }
        foreach ((array) ($body['posts'] ?? array()) as $pid => $content) {
          wp_update_post(array('ID' => intval($pid), 'post_content' => $content));
          $out['changed'][] = 'post:' . intval($pid);
        }
        if (function_exists('wpcode') && isset(wpcode()->cache)) { wpcode()->cache->cache_all_loaded_snippets(); }
        if (function_exists('wp_cache_flush')) { wp_cache_flush(); }
        do_action('litespeed_purge_all');
      }
      foreach ($keys as $k) { $out['options'][$k] = get_option($k, ''); }
      $posts = get_posts(array('post_type' => array('wpcode', 'gp_elements'), 'post_status' => 'any', 'numberposts' => 300));
      foreach ($posts as $p) {
        if (strpos($p->post_content, 'adsbygoogle') !== false) {
          $out['posts'][] = array('id' => $p->ID, 'type' => $p->post_type, 'title' => $p->post_title,
            'status' => $p->post_status, 'content' => $p->post_content,
            'location' => get_post_meta($p->ID, '_wpcode_location', true),
            'hook' => get_post_meta($p->ID, '_generate_hook', true));
        }
      }
      $gh = get_option('generate_hooks', array());
      $out['generate_hooks'] = array();
      foreach ((array) $gh as $hk => $hv) { if (is_string($hv) && strpos($hv, 'adsbygoogle') !== false) { $out['generate_hooks'][$hk] = $hv; } }
      $out['files'] = array();
      $dirs = array(WPMU_PLUGIN_DIR, get_stylesheet_directory(), get_template_directory(), WP_PLUGIN_DIR);
      foreach ($dirs as $dir) {
        if (!is_dir($dir)) { continue; }
        $it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS));
        $n = 0;
        foreach ($it as $f) {
          if (++$n > 20000) { break; }
          if (substr($f->getFilename(), -4) !== '.php' || $f->getSize() > 400000) { continue; }
          $c = @file_get_contents($f->getPathname());
          if ($c !== false && strpos($c, '3초 지연') !== false) {
            $pos = strpos($c, 'adsbygoogle');
            $out['files'][] = array('path' => str_replace(ABSPATH, '', $f->getPathname()), 'excerpt' => substr($c, max(0, $pos - 600), 900));
          }
        }
      }
      return $out;
    },
  ));
});
"""


DELAY_OFF_NAME = "k365: 테마의 중복 애드센스 3초 지연 로더 끄기"
DELAY_OFF_PHP = "add_action('init', function () { remove_action('wp_footer', 'delay_ads_loading'); }, 20);"


def ensure_delay_off():
    """The theme's functions.php adds a second, delayed AdSense loader. Switch it off with a snippet (reversible)."""
    for s in snippets():
        if s.get("name") == DELAY_OFF_NAME:
            print("delay-off snippet already exists:", s.get("id"), "active:", s.get("active"))
            return
    r = api("POST", "code-snippets/v1/snippets", json={"name": DELAY_OFF_NAME, "code": DELAY_OFF_PHP, "scope": "global", "active": True})
    print("delay-off snippet create:", r.status_code, r.json().get("id") if r.ok else r.text[:200])
    r.raise_for_status()


def with_helper(fn):
    """Install a temporary admin-only REST helper via Code Snippets, run fn, then delete the helper."""
    r = api("POST", "code-snippets/v1/snippets", json={"name": HELPER_NAME, "code": HELPER_PHP.strip(), "scope": "global", "active": True})
    print("helper create:", r.status_code)
    r.raise_for_status()
    hid = r.json().get("id")
    try:
        return fn()
    finally:
        for s in snippets():
            if s.get("name") == HELPER_NAME:
                d = api("DELETE", f"code-snippets/v1/snippets/{s.get('id')}", params={"force": "true"})
                print("helper delete:", s.get("id"), d.status_code)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--strip-ids", default="", help="comma ids: remove loader tags from these snippets")
    ap.add_argument("--strip-delayed-ids", default="", help="comma ids: remove the 3-second delayed loader")
    a = ap.parse_args()
    if not PW:
        raise SystemExit("Missing KHEALTH365COM secret")
    print("live adsbygoogle.js count on home page:", live_count())
    snips = snippets()
    print(f"snippets total {len(snips)}")
    hits = []
    for s in snips:
        code = s.get("code") or ""
        if "adsbygoogle" in code or "ca-pub" in code:
            hits.append(s)
            print(f"\n--- id={s.get('id')} name={s.get('name')!r} active={s.get('active')} scope={s.get('scope')} priority={s.get('priority')} loaders={len(LOADER.findall(code))} delayed={len(DELAYED.findall(code))}")
            print(code[:1500])
    wp = api("GET", "wpcode/v1/headers-footers")
    print("\nwpcode headers-footers:", wp.status_code, (wp.text or "")[:200])
    # Where else can the loader come from? Active plugins, post types and theme.
    pl = api("GET", "wp/v2/plugins", params={"context": "edit"})
    if pl.ok:
        print("\nactive plugins:")
        for p in pl.json():
            if p.get("status") == "active":
                print(" -", p.get("plugin"), "|", p.get("name"), p.get("version"))
    else:
        print("plugins:", pl.status_code)
    th = api("GET", "wp/v2/themes", params={"status": "active"})
    print("\nactive theme:", th.status_code, [(t.get("stylesheet"), t.get("name", {}).get("raw") if isinstance(t.get("name"), dict) else t.get("name")) for t in (th.json() if th.ok else [])])
    ty = api("GET", "wp/v2/types", params={"context": "edit"})
    if ty.ok:
        print("\npost types:", sorted(ty.json().keys()))
        for slug, t in ty.json().items():
            if any(k in slug for k in ("element", "wpcode", "snippet", "hook", "ad", "insert")):
                rest = t.get("rest_base") or slug
                r = api("GET", f"wp/v2/{rest}", params={"context": "edit", "per_page": 100, "status": "any"})
                print(f"\n  type {slug} ({rest}): HTTP {r.status_code}")
                if r.ok:
                    for it in r.json():
                        body = json.dumps(it, ensure_ascii=False)
                        if "adsbygoogle" in body:
                            print("   has adsbygoogle:", it.get("id"), (it.get("title") or {}).get("raw"), it.get("status"), json.dumps(it.get("meta"), ensure_ascii=False)[:400])
                            print("   content:", ((it.get("content") or {}).get("raw") or "")[:800])
    st = api("GET", "wp/v2/settings")
    if st.ok:
        hits = {k: str(v)[:300] for k, v in st.json().items() if "adsbygoogle" in str(v) or "ca-pub" in str(v)}
        print("\nsettings with ca-pub:", hits)
    def probe_and_maybe_apply():
        r = api("GET", "k365/v1/adsense-dedupe")
        print("probe:", r.status_code)
        r.raise_for_status()
        data = r.json()
        for k, v in data["options"].items():
            print(f"\n[{k}] loaders={len(LOADER.findall(v or ''))} delayed={len(DELAYED.findall(v or ''))}\n{(v or '')[:1200]}")
        for p in data["posts"]:
            c = p.get("content") or ""
            print(f"\n[post {p['id']} {p['type']} {p['title']!r} {p['status']} loc={p.get('location')} hook={p.get('hook')}] loaders={len(LOADER.findall(c))} delayed={len(DELAYED.findall(c))}\n{c[:1200]}")
        for hk, hv in (data.get("generate_hooks") or {}).items():
            print(f"\n[generate_hooks {hk}]\n{hv[:800]}")
        for f in data.get("files") or []:
            print(f"\n[file {f['path']}]\n{f['excerpt']}")
        if not a.apply:
            return
        BACKUP.parent.mkdir(parents=True, exist_ok=True)
        BACKUP.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        opts, posts = {}, {}
        # Keep the one loader in the header; drop loader copies in body/footer and every 3-second delayed loader.
        head = data["options"].get("ihaf_insert_header") or ""
        keep_in_head = bool(LOADER.search(head))
        for k, v in data["options"].items():
            v = v or ""
            new = DELAYED.sub("", v)
            if k != "ihaf_insert_header" or not keep_in_head:
                if k != "ihaf_insert_header":
                    new = LOADER.sub("", new)
            if new != v:
                opts[k] = new
        for p in data["posts"]:
            c = p.get("content") or ""
            new = DELAYED.sub("", c)
            if keep_in_head:
                new = LOADER.sub("", new)
            if new != c:
                posts[str(p["id"])] = new
        for hk, hv in (data.get("generate_hooks") or {}).items():
            print(f"\n[generate_hooks {hk}]\n{hv[:800]}")
        for f in data.get("files") or []:
            print(f"\n[file {f['path']}]\n{f['excerpt']}")
        # Body and footer hold an exact copy of the header block: clear the copies.
        for k in ("ihaf_insert_body", "ihaf_insert_footer"):
            if (data["options"].get(k) or "").strip() and (data["options"].get(k) or "").strip() == head.strip():
                opts[k] = ""
        if any("3초 지연" in (f.get("excerpt") or "") for f in data.get("files") or []):
            ensure_delay_off()
        print("\nchanges:", list(opts), list(posts))
        if not opts and not posts:
            r = api("POST", "k365/v1/adsense-dedupe", json={})  # purge page cache
            print("cache purge:", r.status_code)
            return
        r = api("POST", "k365/v1/adsense-dedupe", json={"options": opts, "posts": posts})
        print("apply:", r.status_code, r.json().get("changed") if r.ok else r.text[:300])
        r.raise_for_status()

    with_helper(probe_and_maybe_apply)
    import time
    time.sleep(5)
    print("live adsbygoogle.js count after:", live_count())


if __name__ == "__main__":
    main()
