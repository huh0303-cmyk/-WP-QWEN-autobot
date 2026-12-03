import importlib.util
import json
import os
from pathlib import Path
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, Mock
import urllib.error

SPEC = importlib.util.spec_from_file_location('threads_health', Path(__file__).resolve().parents[1] / 'scripts/meta_threads_token_health.py')
h = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(h)
NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)
KEY = 'japanese_sos1'
PREFIX = 'META_THREADS_JAPANESE_SOS1'
ENV = {PREFIX + '_ACCESS_TOKEN': 'old-test-value', PREFIX + '_USER_ID': '123', 'THREADS_SECRET_MAINTENANCE_TOKEN': 'admin-test-value'}


class HealthTests(unittest.TestCase):
    def check(self, age=8, new_identity=None, save_error=None, changed=False):
        old = NOW - timedelta(days=age)
        with patch.dict(os.environ, ENV, clear=True), patch.object(h, 'identity', side_effect=new_identity or ['123', '123']), patch.object(h, 'secret_updated_at', side_effect=[old, NOW if changed else old]), patch.object(h, 'request_json', return_value={'access_token': 'new-test-value', 'expires_in': 5184000}) as api, patch.object(h, 'mask') as mask, patch.object(h, 'save_secret', side_effect=save_error) as save:
            row = h.check_account(KEY, NOW, True)
        return row, api, save, mask

    def test_valid_due_renews_rechecks_and_saves(self):
        row, api, save, mask = self.check()
        self.assertEqual(row['status'], 'REFRESHED_AND_SAVED')
        self.assertIn('expires_at', row)
        save.assert_called_once_with(PREFIX + '_ACCESS_TOKEN', 'new-test-value', 'admin-test-value')
        self.assertTrue(api.call_args.args[0].startswith('https://graph.threads.com/refresh_access_token?'))
        mask.assert_called_once_with('new-test-value')
        self.assertNotIn('test-value', json.dumps(row))

    def test_under_24_hours_never_refreshes(self):
        row, api, save, _ = self.check(age=0.5)
        self.assertEqual(row['renewal'], 'SKIP_YOUNGER_THAN_24H')
        api.assert_not_called()
        save.assert_not_called()

    def test_less_than_week_not_due(self):
        row, api, save, _ = self.check(age=3)
        self.assertEqual(row['renewal'], 'NOT_DUE')
        api.assert_not_called()
        save.assert_not_called()

    def test_new_identity_mismatch_cannot_overwrite(self):
        row, _, save, _ = self.check(new_identity=['123', h.HealthError('IDENTITY_MISMATCH')])
        self.assertEqual(row['status'], 'MAINTENANCE_FAILED')
        save.assert_not_called()

    def test_save_failure_not_success(self):
        row, _, _, _ = self.check(save_error=h.HealthError('ENCRYPTED_SECRET_SAVE_FAILED'))
        self.assertEqual(row['renewal'], 'NOT_CONFIRMED_SAVED')
        self.assertNotIn('expires_at', row)

    def test_concurrent_manual_change_not_overwritten(self):
        row, _, save, _ = self.check(changed=True)
        self.assertEqual(row['error'], 'CONCURRENT_SECRET_CHANGE')
        save.assert_not_called()

    def test_missing_admin_does_not_refresh(self):
        with patch.dict(os.environ, {PREFIX + '_ACCESS_TOKEN': 'test'}, clear=True), patch.object(h, 'identity', return_value='123'), patch.object(h, 'request_json') as api:
            row = h.check_account(KEY, NOW, True)
        self.assertEqual(row['renewal'], 'ADMIN_CREDENTIAL_REQUIRED')
        api.assert_not_called()

    def test_missing_token_does_not_request(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(h, 'request_json') as api:
            row = h.check_account(KEY, NOW, True)
        self.assertEqual(row['status'], 'MISSING_CREDENTIALS')
        api.assert_not_called()

    def test_initial_auth_failure_does_not_write(self):
        with patch.dict(os.environ, ENV, clear=True), patch.object(h, 'identity', side_effect=h.HealthError('HTTP_401')), patch.object(h, 'save_secret') as save:
            row = h.check_account(KEY, NOW, True)
        self.assertEqual(row['status'], 'AUTH_OR_IDENTITY_FAILED')
        save.assert_not_called()

    def test_http_error_redacts_secret_url(self):
        error = urllib.error.HTTPError('https://example/?access_token=do-not-leak', 401, 'do-not-leak', {}, None)
        with patch.object(h.urllib.request, 'urlopen', side_effect=error):
            with self.assertRaisesRegex(h.HealthError, '^HTTP_401$'):
                h.request_json('https://example/?access_token=do-not-leak', 'do-not-leak')

    def test_save_uses_stdin_and_captures_cli_errors(self):
        with patch.object(h.subprocess, 'run', return_value=Mock(returncode=0)) as run:
            h.save_secret('NAME', 'new-test-value', 'admin-test-value')
        self.assertNotIn('new-test-value', run.call_args.args[0])
        self.assertEqual(run.call_args.kwargs['input'], 'new-test-value')
        self.assertTrue(run.call_args.kwargs['capture_output'])

    def test_wrong_username_or_configured_id_rejected(self):
        with patch.object(h, 'request_json', return_value={'id': '123', 'username': 'wrong'}):
            with self.assertRaises(h.HealthError): h.identity('test', KEY, '123')
        with patch.object(h, 'request_json', return_value={'id': '456', 'username': KEY}):
            with self.assertRaises(h.HealthError): h.identity('test', KEY, '123')

    def test_unknown_secret_age_fails_without_refresh(self):
        with patch.dict(os.environ, ENV, clear=True), patch.object(h, 'identity', return_value='123'), patch.object(h, 'secret_updated_at', side_effect=h.HealthError('HTTP_403')), patch.object(h, 'save_secret') as save:
            row = h.check_account(KEY, NOW, True)
        self.assertEqual(row['status'], 'MAINTENANCE_FAILED')
        save.assert_not_called()


if __name__ == '__main__':
    unittest.main()
