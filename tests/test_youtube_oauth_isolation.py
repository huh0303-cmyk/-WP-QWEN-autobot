import ast
import json
from pathlib import Path
import tempfile
import unittest

source = (Path(__file__).resolve().parents[1] / 'scripts' / 'youtube_github_scheduler.py').read_text(encoding='utf-8')
node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'quarantined_channels')
namespace = {'Path': Path, 'json': json}
exec(compile(ast.Module(body=[node], type_ignores=[]), '<quarantine>', 'exec'), namespace)
quarantined = namespace['quarantined_channels']

class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'status.json'
        self.expected = {'nasa': 'UC_NASA', 'healing': 'UC_HEALING'}
    def tearDown(self):
        self.tmp.cleanup()
    def check(self, state):
        self.path.write_text(json.dumps(state), encoding='utf-8')
        return quarantined(self.path, self.expected)
    def row(self, channel='UC_NASA', status='blocked', error='invalid_grant'):
        return {'channel_id': channel, 'status': status, 'error_code': error}
    def test_only_failed_channel_isolated(self):
        self.assertEqual(self.check({'channels': {'nasa': self.row(), 'healing': self.row('UC_HEALING', 'verified', None)}}), {'nasa'})
    def test_wrong_id_cannot_isolate(self):
        self.assertEqual(self.check({'channels': {'nasa': self.row('UC_OTHER')}}), set())
    def test_recovered_channel_automatically_resumes(self):
        self.assertEqual(self.check({'channels': {'nasa': self.row(status='verified', error=None)}}), set())
    def test_editorial_error_is_not_oauth_quarantine(self):
        self.assertEqual(self.check({'channels': {'nasa': self.row(error='production_failed_review_run')}}), set())
    def test_missing_status_does_not_disable_everyone(self):
        self.assertEqual(quarantined(self.path, self.expected), set())
    def test_corrupt_status_does_not_disable_everyone(self):
        self.path.write_text('{bad', encoding='utf-8')
        self.assertEqual(quarantined(self.path, self.expected), set())
    def test_wrong_schema(self):
        for state in ([], {'channels': []}, {'channels': {'nasa': None}}):
            self.assertEqual(self.check(state), set())
    def test_quarantine_applied_before_calendar_seeding_and_selection(self):
        self.assertLess(source.index('enabled -= isolated'), source.index('seed(service'))
        self.assertLess(source.index('enabled -= isolated'), source.index('selected, _ = select_due'))

if __name__ == '__main__':
    unittest.main(verbosity=2)
