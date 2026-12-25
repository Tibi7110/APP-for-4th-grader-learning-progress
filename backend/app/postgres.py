"""Postgres connection for the hosted app, with the same row interface as SQLite."""
import hashlib
import os

from .database import SCHEMA, dump, seed


class Row:
    def __init__(self, names, values):
        self.names = names
        self.values = values
        self.positions = {name: index for index, name in enumerate(names)}

    def keys(self):
        return self.names

    def __getitem__(self, key):
        return self.values[key if isinstance(key, int) else self.positions[key]]

    def __iter__(self):
        return iter(self.values)

    def __len__(self):
        return len(self.values)


def _row_factory(cursor):
    names = tuple(column.name for column in (cursor.description or ()))
    return lambda values: Row(names, values)


class PostgresDatabase:
    hosted = True

    def __init__(self):
        import psycopg
        url = os.getenv('DATABASE_URL') or os.getenv('POSTGRES_URL')
        if not url:
            raise RuntimeError('Hosted database is not configured.')
        self.connection = psycopg.connect(url, connect_timeout=10, row_factory=_row_factory)

    def execute(self, query, parameters=None):
        return self.connection.execute(query.replace('?', '%s'), parameters)

    def executemany(self, query, parameters):
        with self.connection.cursor() as cursor:
            cursor.executemany(query.replace('?', '%s'), parameters)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, error_type, error, traceback):
        self.rollback() if error_type else self.commit()


def initialize(db, curriculum):
    schema = (SCHEMA.replace('INTEGER PRIMARY KEY AUTOINCREMENT', 'BIGSERIAL PRIMARY KEY')
              .replace('id INTEGER PRIMARY KEY', 'id BIGSERIAL PRIMARY KEY').replace(' REAL ', ' DOUBLE PRECISION '))
    with db:
        for statement in schema.split(';'):
            if statement.strip():
                db.execute(statement)
        db.execute('CREATE INDEX IF NOT EXISTS exercises_fingerprint ON exercises(fingerprint)')
    fingerprint = hashlib.sha256((dump(curriculum.data) + dump(curriculum.exercises)).encode()).hexdigest()
    previous = db.execute("SELECT value FROM settings WHERE key='cloud_content_fingerprint'").fetchone()
    if not previous or previous[0] != fingerprint:
        seed(db, curriculum)
        with db:
            db.execute("INSERT INTO settings VALUES('cloud_content_fingerprint',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (fingerprint,))
    else:
        db.commit()
