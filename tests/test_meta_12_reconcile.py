import sys, unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import meta_12_publisher as p


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 13, 12, 0, tzinfo=p.KST)
        self.calls = []

    def run_with(self, responses, row):
        def fake(url, token, method='GET', form=None):
            self.calls.append((method, url))
            for key, value in responses.items():
                if key in url:
                    return value
            return {}
        p.api, original = fake, p.api
        try:
            state = {'2026-12-13:threads:korean_sos1:1': row}
            creds = {('threads', 'korean_sos1'): ('tok', '')}
            p.reconcile(state, creds, self.now)
            return state['2026-12-13:threads:korean_sos1:1']
        finally:
            p.api = original

    def base_row(self):
        return {'status': 'NEEDS_RECONCILIATION', 'platform': 'threads', 'account_key': 'korean_sos1',
                'container_id': 'c1', 'account_id': '42', 'expected_handle': 'korean_sos1'}

    def test_already_published_container_is_not_posted_again(self):
        row = self.run_with({'c1?fields=status': {'status': 'PUBLISHED'}}, self.base_row())
        self.assertEqual(row['status'], 'PUBLISHED')
        self.assertFalse(any('threads_publish' in u for _, u in self.calls))

    def test_finished_container_published_once(self):
        row = self.run_with({'c1?fields=status': {'status': 'FINISHED'},
                             'threads_publish': {'id': '9'},
                             '/9?fields': {'id': '9', 'permalink': 'https://www.threads.com/@k/post/x'}},
                            self.base_row())
        self.assertEqual(row['status'], 'PUBLISHED')
        self.assertEqual(row['retries'], 1)

    def test_only_one_retry(self):
        r = self.base_row(); r['retries'] = 1
        row = self.run_with({'c1?fields=status': {'status': 'FINISHED'}}, r)
        self.assertEqual(row['status'], 'NEEDS_RECONCILIATION')
        self.assertEqual(self.calls, [])

    def test_expired_container_left_for_review(self):
        row = self.run_with({'c1?fields=status': {'status': 'EXPIRED'}}, self.base_row())
        self.assertEqual(row['status'], 'NEEDS_RECONCILIATION')
        self.assertFalse(any('threads_publish' in u for _, u in self.calls))


if __name__ == '__main__':
    unittest.main()
