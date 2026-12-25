import json
import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


SCHEMA = '''
CREATE TABLE IF NOT EXISTS competencies (id TEXT PRIMARY KEY, subject TEXT NOT NULL, topic TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS prerequisites (competency TEXT NOT NULL, prerequisite TEXT NOT NULL, PRIMARY KEY(competency, prerequisite));
CREATE TABLE IF NOT EXISTS lessons (id TEXT PRIMARY KEY, competency TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS exercises (id TEXT PRIMARY KEY, competency TEXT NOT NULL, data TEXT NOT NULL, fingerprint TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS test_definitions (id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS practice_sessions (id TEXT PRIMARY KEY, subject TEXT NOT NULL, topic TEXT, competency TEXT, difficulty TEXT NOT NULL, mode TEXT, question TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'active', attempts INTEGER NOT NULL DEFAULT 0, hints INTEGER NOT NULL DEFAULT 0, revealed INTEGER NOT NULL DEFAULT 0, preferred TEXT, return_competency TEXT, working INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, question_id TEXT NOT NULL, competency TEXT NOT NULL, answer TEXT NOT NULL, reasoning TEXT NOT NULL DEFAULT '', correct INTEGER, attempt_number INTEGER NOT NULL, hints INTEGER NOT NULL, submission_id TEXT UNIQUE NOT NULL, feedback TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS attempts_competency ON attempts(competency, created_at);
CREATE INDEX IF NOT EXISTS attempts_question ON attempts(question_id);
CREATE TABLE IF NOT EXISTS hint_history (id INTEGER PRIMARY KEY, session_id TEXT NOT NULL, question_id TEXT NOT NULL, hint TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS misconceptions (competency TEXT NOT NULL, error_category TEXT NOT NULL, count INTEGER NOT NULL, last_seen TEXT NOT NULL, PRIMARY KEY(competency,error_category));
CREATE TABLE IF NOT EXISTS mastery (competency TEXT PRIMARY KEY, score REAL NOT NULL, successes INTEGER NOT NULL, observations INTEGER NOT NULL, review_stage INTEGER NOT NULL, due_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lesson_views (lesson_id TEXT PRIMARY KEY, competency TEXT NOT NULL, viewed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS test_sessions (id TEXT PRIMARY KEY, definition TEXT NOT NULL, questions TEXT NOT NULL, answers TEXT NOT NULL DEFAULT '{}', started_at TEXT NOT NULL, duration_minutes INTEGER NOT NULL, submitted_at TEXT, results TEXT);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS validation_records (exercise_id TEXT PRIMARY KEY, status TEXT NOT NULL, provenance TEXT NOT NULL, validated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS prompt_versions (version TEXT PRIMARY KEY, last_used TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS question_flags (id INTEGER PRIMARY KEY, exercise_id TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL);
'''


def now():
    return datetime.now(timezone.utc).isoformat()


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def load(value):
    return json.loads(value)


def connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(path, timeout=15, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA secure_delete=ON')
    db.executescript(SCHEMA)
    if 'return_competency' not in {row[1] for row in db.execute('PRAGMA table_info(practice_sessions)')}:
        db.execute('ALTER TABLE practice_sessions ADD COLUMN return_competency TEXT')
    if 'fingerprint' not in {row[1] for row in db.execute('PRAGMA table_info(exercises)')}:
        db.execute("ALTER TABLE exercises ADD COLUMN fingerprint TEXT NOT NULL DEFAULT ''")
    for row in db.execute("SELECT id,data FROM exercises WHERE fingerprint=''").fetchall():
        db.execute('UPDATE exercises SET fingerprint=? WHERE id=?', (exercise_fingerprint(load(row['data'])), row['id']))
    db.execute('CREATE INDEX IF NOT EXISTS exercises_fingerprint ON exercises(fingerprint)')
    db.commit()
    os.chmod(path, 0o600)
    return db


def seed(db, curriculum):
    with db:
        for competency in curriculum.competencies.values():
            db.execute('INSERT INTO competencies VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET subject=excluded.subject, topic=excluded.topic, data=excluded.data',
                       (competency['id'], competency['subject'], competency['topic'], dump(competency)))
            db.execute('DELETE FROM prerequisites WHERE competency=?', (competency['id'],))
            for prerequisite in competency.get('prerequisites', []):
                db.execute('INSERT INTO prerequisites VALUES(?,?) ON CONFLICT DO NOTHING', (competency['id'], prerequisite))
        for lesson in curriculum.lessons.values():
            db.execute('INSERT INTO lessons VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET competency=excluded.competency, data=excluded.data', (lesson['id'], lesson['competency'], dump(lesson)))
        store_questions(db, curriculum.exercises)
        for test in curriculum.tests:
            db.execute('INSERT INTO test_definitions VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data', (test['id'], dump(test)))


def exercise_fingerprint(question):
    """The same item, including test copies, is never considered unseen twice."""
    options = question.get('options')
    if isinstance(options, list) and question.get('answer_type') in ('multiple_choice', 'multiple_select', 'ordering'):
        options = sorted(options, key=lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True))
    data = {'subject': question['subject'], 'question': ' '.join(question['question'].split()).casefold(),
            'passage': ' '.join((question.get('passage') or '').split()).casefold(), 'options': options,
            'matching_left': question.get('matching_left'), 'matching_right': question.get('matching_right'),
            'visual': question.get('visual')}
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def store_questions(db, questions):
    db.executemany('INSERT INTO exercises(id,competency,data,fingerprint) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET competency=excluded.competency, data=excluded.data, fingerprint=excluded.fingerprint',
                   [(q['id'], q['competency'], dump(q), exercise_fingerprint(q)) for q in questions])
    db.executemany('INSERT INTO validation_records VALUES(?,?,?,?) ON CONFLICT(exercise_id) DO UPDATE SET status=excluded.status, provenance=excluded.provenance, validated_at=excluded.validated_at',
                   [(q['id'], q.get('validation_status', 'unknown'), dump(q.get('provenance', 'local')), now()) for q in questions])


def store_question(db, question):
    store_questions(db, [question])
