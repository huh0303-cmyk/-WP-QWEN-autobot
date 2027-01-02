"""Hardcoded JobKorea365 read-only snippet inventory; no writes or raw-body output."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

SITE = "https://jobkorea365.com"
URL = SITE + "/wp-json/code-snippets/v1/snippets"
NAME = "Block junk search-query URLs (robots.txt) v1"
SOURCE = Path(__file__).with_name("block_junk_search_urls_robots.php")

def canonical(source):
    return source.replace("\r\n", "\n").strip()

def summarize(payload, expected):
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = payload.get("data", payload.get("items"))
    else:
        rows = None
    if not isinstance(rows, list):
        return {"status": "unexpected_response"}
    rows = [r for r in rows if isinstance(r, dict) and r.get("name") == NAME]
    if len(rows) != 1:
        return {"status": "match_count_not_one", "matches": len(rows)}
    row = rows[0]
    if not isinstance(row.get("id"), int) or not isinstance(row.get("code"), str):
        return {"status": "missing_required_fields"}
    code = canonical(row["code"])
    hash_value = hashlib.sha256(code.encode("utf-8")).hexdigest()
    code_matches = code == canonical(expected)
    active = row.get("active") is True
    evidence = {
        "status": "exact_active_snippet" if code_matches and active else "mismatch_or_inactive",
        "snippet_id": row["id"], "active": active, "exact_repo_code": code_matches,
        "sha256_normalized_code": hash_value,
    }
    # Never output untrusted raw code, arbitrary title, or secret fields.
    return evidence

def inventory():
    import requests
    secret = os.environ.get("JOBKOREA365COM")
    wp_user = os.environ.get("WP_USER")
    if not secret or not wp_user:
        return {"status": "missing_existing_credentials"}
    try:
        response = requests.get(
            URL, auth=(wp_user,secret), timeout=20, allow_redirects=False,
            params={"search": NAME, "_fields": "id,name,active,code", "per_page": 100},
        )
    except requests.RequestException:
        return {"status":"request_failed"}
    if response.status_code != 200:
        return {"status": "auth_or_route_failed", "http": response.status_code}
    try:
        payload = response.json()
    except ValueError:
        return {"status": "not_json"}
    result = summarize(payload, SOURCE.read_text(encoding="utf-8"))
    result["http"] = response.status_code
    return result

class Tests(unittest.TestCase):
    def setUp(self):
        self.expected = "sample PHP\n"
        self.row = {"id": 123, "name": NAME, "active": True, "code": self.expected}
    def test_exact(self):
        s = summarize([self.row],self.expected)
        self.assertEqual(s["status"],"exact_active_snippet")
        self.assertEqual(s["snippet_id"],123)
        self.assertTrue(s["exact_repo_code"])
        self.assertNotIn(self.expected,json.dumps(s))
    def test_crlf(self):
        self.assertTrue(summarize([dict(self.row,code="sample PHP\r\n")],self.expected)["exact_repo_code"])
    def test_inactive(self):
        self.assertEqual(summarize([dict(self.row,active=False)],self.expected)["status"],"mismatch_or_inactive")
    def test_wrong_code(self):
        self.assertEqual(summarize([dict(self.row,code="different")],self.expected)["status"],"mismatch_or_inactive")
    def test_duplicate(self):
        self.assertEqual(summarize([self.row,self.row],self.expected)["matches"],2)
    def test_missing(self):
        self.assertEqual(summarize([],self.expected)["matches"],0)
    def test_other(self):
        self.assertEqual(summarize([dict(self.row,name="other")],self.expected)["matches"],0)
    def test_wrong_shape(self):
        self.assertEqual(summarize({"status":"unexpected"},self.expected)["status"],"unexpected_response")
    def test_no_id(self):
        self.assertEqual(summarize([dict(self.row,id=None)],self.expected)["status"],"missing_required_fields")
    def test_data_wrapper(self):
        self.assertEqual(summarize({"data":[self.row]},self.expected)["status"],"exact_active_snippet")

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        ok = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful()
        raise SystemExit(0 if ok else 1)
    if sys.argv[1:] != ["--inventory"]:
        raise SystemExit("explicit --inventory or --self-test required")
    result=inventory()
    print(json.dumps(result,sort_keys=True))
    raise SystemExit(0 if result["status"]=="exact_active_snippet" else 1)
