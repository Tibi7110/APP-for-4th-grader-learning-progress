"""Exercise the real HTTP handler without requiring a network socket."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend.app.application import Application
from backend.app.server import Handler


class MemoryRequest:
    def __init__(self, request):
        self.input = io.BytesIO(request)
        self.output = io.BytesIO()

    def makefile(self, mode, buffering=None):
        return self.input if 'r' in mode else self.output

    def sendall(self, value):
        self.output.write(value)


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'RAISA_ADMIN_PIN': 'http-test-pin', 'OPENAI_API_KEY': '', 'OPENAI_MODEL': ''})
        self.env.start()
        self.app = Application(Path(self.temp.name) / 'data.sqlite3')
        self.server = SimpleNamespace(application=self.app, server_address=('127.0.0.1', 8000))

    def tearDown(self):
        self.app.db.close()
        self.env.stop()
        self.temp.cleanup()

    def request(self, method, path, body=None, token=None, host='127.0.0.1:8000', origin=None):
        payload = json.dumps(body).encode() if body is not None else b''
        headers = [f'{method} {path} HTTP/1.1', f'Host: {host}', 'Connection: close', f'Content-Length: {len(payload)}', 'Content-Type: application/json']
        if token:
            headers.append(f'Authorization: Bearer {token}')
        if origin:
            headers.append(f'Origin: {origin}')
        req = MemoryRequest(('\r\n'.join(headers) + '\r\n\r\n').encode() + payload)
        Handler(req, ('127.0.0.1', 12345), self.server)
        head, data = req.output.getvalue().split(b'\r\n\r\n', 1)
        status = int(head.split(b' ')[1])
        return status, json.loads(data) if b'application/json' in head else data

    def test_api_security_and_two_subject_workflows(self):
        self.assertEqual(self.request('GET', '/')[0], 200)
        for path in ('/manifest.webmanifest', '/service-worker.js', '/icon-192.png', '/icon-512.png'):
            self.assertEqual(self.request('GET', path)[0], 200)
        self.assertEqual(self.request('GET', '/api/admin/settings')[0], 401)
        self.assertEqual(self.request('GET', '/api/subjects', host='external.example')[0], 403)
        self.assertEqual(self.request('GET', '/api/progress', origin='https://external.example')[0], 403)
        status, login = self.request('POST', '/api/admin/login', {'pin': 'http-test-pin'})
        self.assertEqual(status, 200)
        token = login['token']
        status, settings = self.request('GET', '/api/admin/settings', token=token)
        self.assertEqual(status, 200)
        self.assertNotIn('api_key', settings)
        for subject in ('math', 'romanian'):
            q = next(q for q in self.app.curriculum.candidates(subject) if q['answer_type'] in ('number', 'multiple_choice', 'short_text', 'fraction'))
            c = self.app.curriculum.competencies[q['competency']]
            self.assertEqual(self.request('GET', f"/api/lessons/{c['lessons'][0]['id']}")[0], 200)
            status, practice = self.request('POST', '/api/practice/start', {'subject': subject, 'competency': c['id'], 'difficulty': q['difficulty']})
            self.assertEqual(status, 200)
            qid = practice['question']['id']
            self.assertNotIn('answer', practice['question'])
            q = self.app.curriculum.questions[qid]
            path = f"/api/practice/{practice['session_id']}"
            status, feedback = self.request('POST', path + '/answer', {'question_id': qid, 'answer': q['answer'], 'submission_id': f'http-{subject}'})
            self.assertEqual(status, 200)
            self.assertTrue(feedback['correct'])
            self.assertEqual(self.request('GET', path + '/next')[0], 200)
            status, test = self.request('POST', '/api/tests/start', {'subject': subject, 'type': 'mixed', 'count': 2, 'duration_minutes': 0})
            self.assertEqual(status, 200)
            path = f"/api/tests/{test['session_id']}"
            self.assertEqual(self.request('GET', path + '/results')[0], 409)
            for question in test['questions']:
                self.assertNotIn('answer', question)
                q = self.app.curriculum.questions[question['id']]
                self.assertEqual(self.request('PUT', path + '/answers', {'question_id': q['id'], 'answer': q['answer']})[0], 200)
            self.assertEqual(self.request('POST', path + '/submit')[0], 200)
            self.assertEqual(self.request('GET', path + '/results')[0], 200)
        status, report = self.request('GET', '/api/admin/tests', token=token)
        self.assertEqual(status, 200)
        self.assertEqual(len(report['tests']), 2)
        self.assertEqual(self.request('GET', '/api/admin/export', token=token)[0], 200)
        self.assertEqual(self.request('DELETE', '/api/admin/progress', token=token)[0], 200)
        self.assertEqual(self.request('GET', '/api/progress')[1]['total_attempts'], 0)

    def test_attachment_ocr_then_existing_grading(self):
        import base64
        from PIL import Image
        from backend.app.services.ai.provider import ProviderResult
        from backend.app.services.ai.schemas import GradeResponse, OCRResponse

        q = self.app.curriculum.questions['romanian.writing.functional.03']
        written = 'Dragi colegi, vă mulțumesc pentru ajutorul la afiș!'
        calls = []

        class FakeProvider:
            def invoke(self, *, context_json, schema, content_parts=None, **kwargs):
                payload = json.loads(context_json)
                calls.append(schema)
                if schema is OCRResponse:
                    assert 'answer' not in payload and 'question' not in payload
                    assert len(content_parts) == 1 and content_parts[0]['type'] == 'input_image'
                    return ProviderResult(schema(text=written, final_answer=None, unclear=False), 300, 30)
                assert schema is GradeResponse and content_parts is None
                assert payload['attempt']['answer'] == written
                criteria = payload['exercise']['rubric']['criteria']
                return ProviderResult(schema(criteria=[{'criterion_id': item['id'], 'awarded': item['max_points'], 'evidence': 'Criteriu îndeplinit.'} for item in criteria],
                    feedback='Ai scris un mesaj potrivit.', assessment='correct', confidence='high', requires_adult_review=True), 120, 40)

        image = io.BytesIO()
        Image.effect_noise((512, 512), 100).save(image, format='PNG')
        encoded = base64.b64encode(image.getvalue()).decode('ascii')
        self.assertGreater(len(encoded), 100000)
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-placeholder'}), \
                patch('backend.app.services.ai.service.select_provider', return_value=FakeProvider()):
            self.app.admin.update({'grading_enabled': True})
            with patch.object(self.app, '_select', return_value=q):
                status, practice = self.request('POST', '/api/practice/start', {'subject': 'romanian', 'competency': q['competency']})
            self.assertEqual(status, 200)
            path = f"/api/practice/{practice['session_id']}"
            status, result = self.request('POST', path + '/ocr', {'question_id': q['id'], 'files': [{'name': 'raspuns.png', 'data': encoded}]})
            self.assertEqual(status, 200)
            self.assertEqual(result['answer'], written)
            self.assertTrue(result['ai_used'])
            self.assertEqual(self.app.progress()['total_attempts'], 0)
            status, grade = self.request('POST', path + '/answer', {'question_id': q['id'], 'answer': result['answer'], 'reasoning': result['reasoning']})
            self.assertEqual(status, 200)
            self.assertEqual(grade['ai_evaluation']['score'], 10)
            self.assertEqual(calls, [OCRResponse, GradeResponse])
            self.assertEqual(self.request('POST', path + '/ocr', {'question_id': q['id'], 'files': []})[0], 409)

            with patch.object(self.app.curriculum, 'candidates', return_value=[q]):
                status, test = self.request('POST', '/api/tests/start', {'subject': 'romanian', 'topics': ['romanian.writing'], 'count': 1})
            self.assertEqual(status, 200)
            path = f"/api/tests/{test['session_id']}"
            text = base64.b64encode(written.encode()).decode('ascii')
            status, extracted = self.request('POST', path + '/ocr', {'question_id': q['id'], 'files': [{'name': 'raspuns.txt', 'data': text}]})
            self.assertEqual(status, 200)
            self.assertFalse(extracted['ai_used'])
            self.assertEqual(self.request('PUT', path + '/answers', {'question_id': q['id'], 'answer': extracted['answer']})[0], 200)
            status, results = self.request('POST', path + '/submit')
            self.assertEqual(status, 200)
            item = next(item for item in results['review'] if item['question']['id'] == q['id'])
            self.assertEqual(item['personalised_feedback']['ai_evaluation']['score'], 10)
            self.assertEqual(calls, [OCRResponse, GradeResponse, GradeResponse])


if __name__ == '__main__':
    unittest.main()
