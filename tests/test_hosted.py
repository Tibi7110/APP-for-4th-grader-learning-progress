"""Hosted access protection and reuse of the local API routes."""
import os
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import app as hosted
from backend.app.application import Application, stored_correctness
from backend.app.postgres import Row
from backend.app.settings import AdultSettings


class HostedTests(unittest.TestCase):
    def test_family_access_and_cloud_admin_token(self):
        env = {'RAISA_ACCESS_CODE': 'family-test-only', 'RAISA_ADMIN_PIN': 'admin-test-only',
               'RAISA_SESSION_SECRET': 'session-test-only-long-random-secret',
               'RAISA_REQUIRE_FAMILY_ACCESS': 'true',
               'DATABASE_URL': 'postgresql://test.invalid/test', 'OPENAI_API_KEY': 'test-placeholder'}
        with patch.dict(os.environ, env), tempfile.TemporaryDirectory() as directory:
            domain = Application(Path(directory) / 'test.sqlite3')
            try:
                hosted_admin = AdultSettings(domain.db, directory, hosted=True)
                token = hosted_admin.login(env['RAISA_ADMIN_PIN'])
                fresh = AdultSettings(domain.db, directory, hosted=True)
                self.assertTrue(fresh.authorized('Bearer ' + token))
                self.assertTrue(fresh.get()['key_managed_by_env'])
                self.assertNotIn('api_key', fresh.get())
                self.assertFalse(fresh.authorized('Bearer ' + token + 'bad'))
                with self.assertRaises(ValueError):
                    fresh.update({'api_key': 'test-key'})

                @contextmanager
                def fake_domain():
                    yield domain

                with patch.dict(hosted.app.config, {'SECRET_KEY': env['RAISA_SESSION_SECRET']}), patch.object(hosted, 'domain_app', fake_domain):
                    client = hosted.app.test_client()
                    base = 'https://raisa.example'
                    self.assertEqual(client.get('/', base_url=base).status_code, 302)
                    self.assertEqual(client.get('/api/progress', base_url=base).status_code, 401)
                    self.assertEqual(client.post('/access', data={'code': 'wrong'}, base_url=base).status_code, 401)
                    self.assertEqual(client.post('/access', data={'code': env['RAISA_ACCESS_CODE']}, base_url=base,
                                                 headers={'Origin': 'null', 'Sec-Fetch-Site': 'cross-site'}).status_code, 403)
                    login = client.post('/access', data={'code': env['RAISA_ACCESS_CODE']}, base_url=base,
                                        headers={'Origin': 'null', 'Sec-Fetch-Site': 'same-origin'})
                    self.assertEqual(login.status_code, 303)
                    self.assertIn('HttpOnly', login.headers['Set-Cookie'])
                    self.assertIn('Secure', login.headers['Set-Cookie'])
                    with client.get('/', base_url=base) as response:
                        self.assertEqual(response.status_code, 200)
                    self.assertEqual(client.get('/api/progress', base_url=base).status_code, 200)
                    self.assertEqual(client.post('/api/practice/start', json={}, headers={'Origin': 'https://other.example'}, base_url=base).status_code, 403)
                    with patch.dict(os.environ, {'RAISA_REQUIRE_FAMILY_ACCESS': 'false', 'RAISA_ACCESS_CODE': ''}):
                        public = hosted.app.test_client()
                        with public.get('/', base_url=base) as response:
                            self.assertEqual(response.status_code, 200)
                        for path in ('/manifest.webmanifest', '/service-worker.js', '/icon-192.png', '/icon-512.png'):
                            with public.get(path, base_url=base) as response:
                                self.assertEqual(response.status_code, 200)
                        self.assertEqual(public.get('/api/progress', base_url=base).status_code, 200)
                        self.assertFalse(public.get('/api/health', base_url=base).json['family_access_required'])
                        self.assertEqual(public.get('/access', base_url=base).status_code, 303)
                        self.assertEqual(public.get('/api/admin/settings', base_url=base).status_code, 401)
                        self.assertEqual(public.post('/api/practice/start', json={}, headers={'Origin': 'https://other.example'}, base_url=base).status_code, 403)
            finally:
                domain.db.close()

    def test_postgres_row_matches_local_row_access(self):
        row = Row(('id', 'value'), (7, 'text'))
        self.assertEqual(row[0], 7)
        self.assertEqual(row['value'], 'text')
        self.assertEqual(dict(row), {'id': 7, 'value': 'text'})

    def test_correctness_is_integer_or_null_at_database_boundary(self):
        self.assertIs(type(stored_correctness(True)), int)
        self.assertIs(type(stored_correctness(False)), int)
        self.assertEqual(stored_correctness(True), 1)
        self.assertEqual(stored_correctness(False), 0)
        self.assertIsNone(stored_correctness(None))


if __name__ == '__main__':
    unittest.main()
