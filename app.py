"""Hosted WSGI entry point. The local HTTP server remains available separately."""
import hmac
import os
from contextlib import closing, contextmanager
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, jsonify, redirect, render_template_string, request, send_from_directory, session
from psycopg.errors import LockNotAvailable
from pydantic import ValidationError

from backend.app.application import Application, ApiError
from backend.app.knowledge.curriculum import Curriculum
from backend.app.postgres import PostgresDatabase, initialize
from backend.app.server import dispatch_api
from backend.app.services.ai.usage_tracker import UsageTracker


ROOT = Path(__file__).parent
FRONTEND = ROOT / 'frontend'
MAX_BODY = 4_250_000
ACCESS_ENV = ('RAISA_ADMIN_PIN', 'RAISA_SESSION_SECRET')
app = Flask(__name__, static_folder=None)
app.secret_key = os.getenv('RAISA_SESSION_SECRET')
app.config.update(MAX_CONTENT_LENGTH=MAX_BODY, SESSION_COOKIE_SECURE=True,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                  PERMANENT_SESSION_LIFETIME=timedelta(days=7))
curriculum = Curriculum()
usage_tracker = None


def family_access_required():
    return os.getenv('RAISA_REQUIRE_FAMILY_ACCESS', 'true').strip().lower() not in ('false', '0', 'no')


def configured():
    return (all(os.getenv(name) for name in ACCESS_ENV)
            and (not family_access_required() or bool(os.getenv('RAISA_ACCESS_CODE')))
            and bool(os.getenv('DATABASE_URL') or os.getenv('POSTGRES_URL')))


def same_origin_write():
    fetch_site = request.headers.get('Sec-Fetch-Site')
    origin = request.headers.get('Origin')
    if fetch_site == 'cross-site':
        return False
    if not origin:
        return True
    if origin == 'null':
        # Browsers can send an opaque Origin on same-origin form submissions
        # when the originating response has a strict referrer policy.
        return fetch_site == 'same-origin'
    try:
        parsed = urlsplit(origin)
        return parsed.scheme in ('http', 'https') and parsed.netloc.casefold() == request.host.casefold()
    except ValueError:
        return False


@contextmanager
def domain_app():
    global usage_tracker
    # One family uses this installation. A transaction-scoped lock on a
    # separate connection serializes requests even across function instances.
    with closing(PostgresDatabase()) as guard, guard:
        guard.execute("SET LOCAL lock_timeout = '25s'")
        guard.execute('SELECT pg_advisory_xact_lock(?)', (84799162,))
        with closing(PostgresDatabase()) as db:
            if usage_tracker is None:
                initialize(db, curriculum)
                usage_tracker = UsageTracker(connect_factory=PostgresDatabase)
            yield Application('/tmp/raisa.sqlite3', database=db, curriculum=curriculum,
                              hosted=True, usage_tracker=usage_tracker)


@app.before_request
def protect_application():
    if request.path == '/api/health':
        return None
    if not configured():
        return (jsonify(error='Aplicația găzduită nu este configurată.'), 503) if request.path.startswith('/api/') else ('Aplicația este în curs de configurare.', 503)
    if request.method not in ('GET', 'HEAD', 'OPTIONS') and not same_origin_write():
        return jsonify(error='Acces extern nepermis.'), 403
    if request.path in ('/access', '/logout'):
        return None
    if family_access_required() and not session.get('family_access'):
        if request.path.startswith('/api/'):
            return jsonify(error='Autentifică-te pentru a continua.'), 401
        return redirect('/access')


@app.after_request
def secure_headers(response):
    response.headers.update({'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
                             'X-Frame-Options': 'DENY', 'Referrer-Policy': 'same-origin',
                             'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
    return response


@app.route('/access', methods=['GET', 'POST'])
def access():
    if not family_access_required():
        return redirect('/', code=303)
    invalid = False
    if request.method == 'POST':
        code = request.form.get('code', '')
        if len(code) <= 256 and hmac.compare_digest(code.encode(), os.environ['RAISA_ACCESS_CODE'].encode()):
            session.clear()
            session.permanent = True
            session['family_access'] = True
            return redirect('/', code=303)
        invalid = True
    return render_template_string('''<!doctype html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Raisa · Acces</title>
    <style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f5f6ef;color:#223a31;font:16px system-ui}main{box-sizing:border-box;width:min(420px,calc(100% - 32px));padding:32px;background:#fffefa;border:1px solid #dfe7dd;border-radius:20px;box-shadow:0 12px 40px #223a3110}h1{margin:0;color:#17665a}p{line-height:1.55}label{display:block;font-weight:650;margin-bottom:8px}input,button{box-sizing:border-box;width:100%;padding:13px;border-radius:9px;font:inherit}input{border:1px solid #bac9bd}button{margin-top:16px;background:#17665a;color:white;font-weight:700;border:0;cursor:pointer}.error{color:#a13431}</style></head>
    <body><main><h1>Raisa</h1><p>Introdu codul de acces al familiei pentru a începe.</p><form method="post"><label for="code">Cod de acces</label><input id="code" name="code" type="password" required autofocus autocomplete="current-password">{% if invalid %}<p class="error" role="alert">Cod incorect.</p>{% endif %}<button type="submit">Intră în aplicație</button></form></main></body></html>''', invalid=invalid), 401 if invalid else 200


@app.get('/logout')
def logout():
    session.clear()
    return redirect('/access')


@app.get('/api/health')
def health():
    return jsonify(ok=True, hosted=True, family_access_required=family_access_required())


@app.route('/api/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api(path):
    try:
        data = {}
        if request.method != 'GET':
            limit = MAX_BODY if path.endswith('/ocr') else 100000
            if (request.content_length or 0) > limit:
                raise ApiError(413, 'Cererea este prea mare.')
            if request.content_length:
                if not request.is_json:
                    raise ApiError(415, 'Format JSON necesar.')
                data = request.get_json(silent=True)
                if not isinstance(data, dict):
                    raise ApiError(400, 'Date JSON nevalide.')
        with domain_app() as domain:
            result = dispatch_api(domain, request.method, '/api/' + path, data, request.headers.get('Authorization'))
        return jsonify(result)
    except ApiError as error:
        return jsonify(error=str(error), detail=str(error)), error.status
    except LockNotAvailable:
        return jsonify(error='O evaluare este în curs. Încearcă din nou în câteva secunde.'), 503
    except (ValidationError, ValueError, TypeError, KeyError):
        return jsonify(error='Datele trimise sunt nevalide.'), 400
    except Exception as error:
        app.logger.error('Hosted request failed: %s', type(error).__name__)
        return jsonify(error='A apărut o problemă. Încearcă din nou.'), 500


@app.get('/')
@app.get('/index.html')
@app.get('/teorie')
@app.get('/teste')
@app.get('/practica')
@app.get('/adult')
@app.get('/admin')
def index():
    return send_from_directory(FRONTEND, 'index.html')


@app.get('/app.js')
@app.get('/styles.css')
@app.get('/manifest.webmanifest')
@app.get('/service-worker.js')
@app.get('/icon-192.png')
@app.get('/icon-512.png')
def assets():
    media_type = 'application/manifest+json' if request.path == '/manifest.webmanifest' else None
    return send_from_directory(FRONTEND, request.path[1:], mimetype=media_type)
