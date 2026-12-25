"""Local-only adult access and server-side configuration."""
import hashlib
import hmac
import os
import secrets
import time
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from .database import dump, load


DEFAULT_MODEL = 'gpt-4.1-nano'


def load_env(path):
    if not Path(path).exists():
        return
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            name, value = line.split('=', 1)
            if name.strip().isidentifier():
                os.environ.setdefault(name.strip(), value.strip().strip('"\''))


def env_bool(name, default):
    return os.environ.get(name, str(default)).lower() in ('true', '1', 'yes')


class Settings(BaseModel):
    model_config = ConfigDict(extra='forbid')
    provider: str = Field('openai', pattern='^openai$')
    model: str = Field(DEFAULT_MODEL, max_length=160)
    enabled: bool = True
    generation_enabled: bool = True
    grading_enabled: bool = False
    reasoning_effort: str = Field('', pattern='^(|none|minimal|low|medium|high|xhigh)$')
    max_output_tokens: int = Field(1200, ge=128, le=16000)
    timeout: float = Field(20, ge=1, le=120)
    max_retries: int = Field(1, ge=0, le=3)
    daily_request_limit: int = Field(100, ge=0, le=10000)
    budget: float = Field(0, ge=0, le=10000)
    input_price_per_million: float = Field(0, ge=0, le=10000)
    output_price_per_million: float = Field(0, ge=0, le=10000)
    review_intervals: list[int] = Field(default_factory=lambda: [1, 3, 7, 14, 30], min_length=1, max_length=10)


class AdultSettings:
    def __init__(self, db, path, *, hosted=False):
        self.db = db
        self.path = Path(path)
        self.hosted = hosted
        self.tokens = {}
        self.failed = []
        self.secret_path = self.path / 'openai-key'
        self.default = Settings(model=os.getenv('OPENAI_MODEL') or DEFAULT_MODEL, enabled=env_bool('AI_TUTOR_ENABLED', True),
                                generation_enabled=env_bool('AI_GENERATION_ENABLED', True),
                                grading_enabled=env_bool('AI_GRADING_ENABLED', False),
                                daily_request_limit=int(os.getenv('AI_DAILY_REQUEST_LIMIT', '100'))).model_dump()
        if not hosted and (self._get('admin_pin_hash') is None or os.getenv('RAISA_ADMIN_PIN')):
            pin = os.getenv('RAISA_ADMIN_PIN') or secrets.token_urlsafe(12)
            salt = secrets.token_hex(16)
            self._set('admin_pin_hash', salt + ':' + self._hash(pin, salt))
            if not os.getenv('RAISA_ADMIN_PIN'):
                print(f'Cod de acces pentru adulți (păstrează-l în siguranță): {pin}', flush=True)
            db.commit()

    @staticmethod
    def _hash(pin, salt):
        return hashlib.pbkdf2_hmac('sha256', pin.encode(), bytes.fromhex(salt), 300000).hex()

    def _get(self, key):
        row = self.db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return load(row[0]) if row else None

    def _set(self, key, value):
        self.db.execute('INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, dump(value)))

    @staticmethod
    def _sign_token(value):
        return hmac.new(os.environ['RAISA_SESSION_SECRET'].encode(), value.encode(), hashlib.sha256).hexdigest()

    def _hosted_login(self, pin):
        now = time.time()
        failures = [stamp for stamp in (self._get('hosted_admin_failed') or []) if now - stamp < 300]
        if len(failures) >= 8 or not isinstance(pin, str) or len(pin) > 256:
            return None
        if not hmac.compare_digest(pin.encode(), os.environ['RAISA_ADMIN_PIN'].encode()):
            self._set('hosted_admin_failed', [*failures, now])
            self.db.commit()
            return None
        self._set('hosted_admin_failed', [])
        self.db.commit()
        value = f'{int(now + 3600)}.{secrets.token_urlsafe(24)}'
        return f'{value}.{self._sign_token(value)}'

    def login(self, pin):
        if self.hosted:
            return self._hosted_login(pin)
        now = time.monotonic()
        self.failed = [t for t in self.failed if now - t < 300]
        if len(self.failed) >= 8 or not isinstance(pin, str) or len(pin) > 256:
            return None
        salt, expected = self._get('admin_pin_hash').split(':')
        if not hmac.compare_digest(self._hash(pin, salt), expected):
            self.failed.append(now)
            return None
        self.failed.clear()
        self.tokens = {token: expiry for token, expiry in self.tokens.items() if expiry > now}
        token = secrets.token_urlsafe(32)
        self.tokens[token] = now + 3600
        return token

    def authorized(self, header):
        if not header or not header.startswith('Bearer '):
            return False
        token = header[7:]
        if self.hosted:
            try:
                expires, nonce, signature = token.split('.')
                return (len(token) <= 150 and int(expires) > time.time() and
                        hmac.compare_digest(signature, self._sign_token(f'{expires}.{nonce}')))
            except (ValueError, TypeError):
                return False
        return self.tokens.get(token, 0) > time.monotonic()

    def key(self):
        key = os.getenv('OPENAI_API_KEY', '')
        if not self.hosted and not key and self.secret_path.exists():
            key = self.secret_path.read_text(encoding='utf-8').strip()
        return key

    def get(self, private=False):
        result = {**self.default, **(self._get('ai') or {})}
        result = Settings.model_validate(result).model_dump()
        if private:
            result['api_key'] = self.key()
        else:
            result['key_configured'] = bool(self.key())
            if self.hosted:
                result['key_managed_by_env'] = True
        return result

    def update(self, payload):
        current = self.get(private=True)
        current.pop('api_key', None)
        values = dict(payload)
        key = values.pop('api_key', None)
        values.pop('key_configured', None)
        values.pop('key_managed_by_env', None)
        if 'reasoning_effort' in values and values['reasoning_effort'] is None:
            values['reasoning_effort'] = ''
        result = Settings.model_validate({**current, **values}).model_dump()
        if any(day < 1 or day > 365 for day in result['review_intervals']) or result['review_intervals'] != sorted(set(result['review_intervals'])):
            raise ValueError('Intervalele de recapitulare trebuie să fie zile distincte, în ordine crescătoare.')
        if key is not None:
            if not isinstance(key, str) or len(key) > 512 or '\n' in key or '\r' in key:
                raise ValueError('Cheia API are un format nevalid.')
            if self.hosted and key:
                raise ValueError('Configurează cheia API în variabilele de mediu din Vercel.')
            if key:
                temporary = self.path / 'openai-key.tmp'
                fd = os.open(temporary, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
                with os.fdopen(fd, 'w', encoding='utf-8') as file:
                    file.write(key.strip())
                os.chmod(temporary, 0o600)
                temporary.replace(self.secret_path)
        self._set('ai', result)
        self.db.commit()
        return self.get()
