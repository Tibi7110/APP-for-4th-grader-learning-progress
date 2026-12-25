"""Loopback HTTP server with a JSON API and local static frontend."""
import argparse
import json
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pydantic import ValidationError
from .application import Application, ApiError, require
from .settings import load_env
from .database import dump

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / 'frontend'


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, application):
        self.application = application
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    server_version = 'Raisa/1.0'
    sys_version = ''

    def log_message(self, fmt, *args):
        # Avoid recording student answers, authorization tokens, or request parameters.
        pass

    def _headers(self, status, content_type, length):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(length))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()

    def _json(self, data, status=200):
        payload = dump(data).encode('utf-8')
        self._headers(status, 'application/json; charset=utf-8', len(payload))
        self.wfile.write(payload)

    def _body(self, limit=100000):
        length = self.headers.get('Content-Length', '0')
        require(length.isdigit() and int(length) <= limit, 'Cererea este prea mare.', 413)
        if int(length) == 0:
            return {}
        require(self.headers.get('Content-Type', '').split(';')[0] == 'application/json', 'Format JSON necesar.', 415)
        try:
            data = json.loads(self.rfile.read(int(length)))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ApiError(400, 'Date JSON nevalide.')
        require(isinstance(data, dict), 'Cererea trebuie să conțină un obiect JSON.')
        return data

    def _check_origin(self):
        host = self.headers.get('Host', '')
        allowed = {'localhost', '127.0.0.1', '[::1]'}
        bound = self.server.server_address[0]
        if bound not in ('0.0.0.0', '::'):
            allowed.add(bound)
        require(host.rsplit(':', 1)[0] in allowed or host in allowed, 'Adresă locală nevalidă.', 403)
        origin = self.headers.get('Origin')
        require(not origin or origin == f'http://{host}' or origin == f'https://{host}', 'Acces extern nepermis.', 403)
        require(self.headers.get('Sec-Fetch-Site') != 'cross-site', 'Acces extern nepermis.', 403)

    def do_GET(self):
        self._dispatch('GET')

    def do_POST(self):
        self._dispatch('POST')

    def do_PUT(self):
        self._dispatch('PUT')

    def do_DELETE(self):
        self._dispatch('DELETE')

    def _dispatch(self, method):
        try:
            self._check_origin()
            path = unquote(urlsplit(self.path).path)
            if not path.startswith('/api/'):
                require(method == 'GET', 'Metodă nepermisă.', 405)
                self._static(path)
                return
            if method == 'POST' and re.fullmatch(r'/api/(?:practice|tests)/[a-f0-9]+/ocr', path):
                from .services.ai.ocr import MAX_REQUEST_BYTES
                data = self._body(MAX_REQUEST_BYTES)
            else:
                data = self._body() if method in ('POST', 'PUT', 'DELETE') else {}
            result = self._api(method, path, data)
            self._json(result)
        except ApiError as error:
            self._json({'error': str(error), 'detail': str(error)}, error.status)
        except ValidationError:
            self._json({'error': 'Verifică valorile introduse.'}, 400)
        except (ValueError, TypeError, KeyError):
            self._json({'error': 'Datele trimise sunt nevalide.'}, 400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self._json({'error': 'A apărut o problemă. Încearcă din nou.'}, 500)

    def _static(self, path):
        if path in ('/', '/teorie', '/teste', '/practica', '/adult', '/admin'):
            path = '/index.html'
        require(path in ('/index.html', '/styles.css', '/app.js'), 'Pagina nu a fost găsită.', 404)
        file = (FRONTEND / path.lstrip('/')).resolve()
        require(file.is_relative_to(FRONTEND.resolve()) and file.is_file(), 'Pagina nu a fost găsită.', 404)
        data = file.read_bytes()
        content_type = mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
        if content_type.startswith('text/') or content_type == 'application/javascript':
            content_type += '; charset=utf-8'
        self._headers(200, content_type, len(data))
        self.wfile.write(data)

    def _api(self, method, path, data):
        app = self.server.application
        if path == '/api/health' and method == 'GET':
            return {'ok': True}
        if path == '/api/subjects' and method == 'GET':
            return app.subjects()
        if path == '/api/curriculum' and method == 'GET':
            return {k: v for k, v in app.curriculum.data.items() if k != 'tests'}
        if path.startswith('/api/lessons/') and method == 'GET':
            return app.lesson(path.removeprefix('/api/lessons/'))
        if path == '/api/practice/start' and method == 'POST':
            return app.practice_start(data)
        match_session = re.fullmatch(r'/api/practice/([a-f0-9]+)', path)
        if match_session and method == 'GET':
            return app.practice_get(match_session[1])
        ocr = re.fullmatch(r'/api/(practice|tests)/([a-f0-9]+)/ocr', path)
        if ocr and method == 'POST':
            return app.ocr_answer(ocr[2], data, test=ocr[1] == 'tests')
        match = re.fullmatch(r'/api/practice/([a-f0-9]+)/(?P<action>next|answer|hint|retry)', path)
        if match:
            session_id, action = match.groups()
            if action == 'next' and method == 'GET':
                return app.practice_next(session_id)
            if action == 'retry' and method == 'POST':
                return app.practice_next(session_id, retry=True)
            if action == 'answer' and method == 'POST':
                return app.practice_answer(session_id, data)
            if action == 'hint' and method == 'POST':
                return app.practice_hint(session_id)
        if path == '/api/tests' and method == 'GET':
            return app.tests()
        if path == '/api/tests/start' and method == 'POST':
            return app.test_start(data)
        match = re.fullmatch(r'/api/tests/([a-f0-9]+)(?:/(results|answers|submit|analysis))?', path)
        if match:
            session_id, action = match.groups()
            if not action and method == 'GET':
                return app.test_get(session_id)
            if action == 'answers' and method == 'PUT':
                return app.test_save(session_id, data)
            if action == 'submit' and method == 'POST':
                return app.test_submit(session_id, data)
            if action == 'results' and method == 'GET':
                return app.test_results(session_id)
            if action == 'analysis' and method == 'POST':
                return app.test_analysis(session_id, data)
        if path == '/api/progress' and method == 'GET':
            return app.progress()
        if path == '/api/progress/competencies' and method == 'GET':
            return app.progress_competencies()
        if path == '/api/admin/login' and method == 'POST':
            with app.lock:
                token = app.admin.login(data.get('pin'))
            require(token, 'Cod de acces nevalid. Încearcă din nou mai târziu dacă ai mai multe încercări.', 401)
            return {'token': token}
        if path.startswith('/api/admin/'):
            with app.lock:
                require(app.admin.authorized(self.headers.get('Authorization')), 'Este necesar accesul unui adult.', 401)
                if path == '/api/admin/settings' and method == 'GET':
                    return app.admin.get()
                if path == '/api/admin/settings' and method == 'PUT':
                    return app.admin.update(data)
                if path == '/api/admin/ai/usage' and method == 'GET':
                    return app.usage.summary() if app.usage else {'requests': 0, 'input_tokens': 0, 'output_tokens': 0, 'estimated_cost': 0}
                if path == '/api/admin/export' and method == 'GET':
                    return app.export_progress()
                if path == '/api/admin/progress' and method == 'DELETE':
                    return app.delete_progress()
                if path == '/api/admin/tests' and method == 'GET':
                    return app.adult_tests()
                if path == '/api/admin/practice-reviews' and method == 'GET':
                    return app.practice_reviews()
                match_review = re.fullmatch(r'/api/admin/practice-reviews/([0-9]+)', path)
                if match_review and method == 'PUT':
                    return app.grade_practice(int(match_review[1]), data)
                match = re.fullmatch(r'/api/admin/tests/([a-f0-9]+)(/grade)?', path)
                if match:
                    if not match[2] and method == 'GET':
                        return app.test_results(match[1])
                    if match[2] and method == 'PUT':
                        return app.adult_grade(match[1], data)
                if path == '/api/admin/ai/test-connection' and method == 'POST':
                    from .services.ai.tutor import test_connection
                    settings = app.admin.get(private=True)
                    return test_connection(settings, app.usage)
        raise ApiError(404, 'Resursa nu a fost găsită.')


def main():
    load_env(ROOT / '.env')
    parser = argparse.ArgumentParser(description='Raisa — aplicație educațională locală')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', '8000')))
    parser.add_argument('--db', type=Path, default=Path(os.environ.get('RAISA_DB', ROOT / '.data' / 'raisa.sqlite3')))
    args = parser.parse_args()
    if args.host not in ('localhost', '127.0.0.1'):
        parser.error('Aplicația conține date locale ale unui copil și trebuie legată la 127.0.0.1. Pentru acces la distanță, configurează un tunel autentificat.')
    app = Application(args.db)
    server = Server((args.host, args.port), app)
    print(f'Raisa este disponibilă la http://{args.host}:{server.server_port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        app.db.close()


if __name__ == '__main__':
    main()
