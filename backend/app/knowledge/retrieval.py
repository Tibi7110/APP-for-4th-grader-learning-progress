"""Retrieve bounded competency-specific context from the local database."""


def learning_context(db, competency, prerequisites):
    ids = [competency, *prerequisites][:12]
    placeholders = ','.join('?' for _ in ids)
    mastery = db.execute(f'SELECT competency, score, successes, due_at FROM mastery WHERE competency IN ({placeholders})', ids).fetchall()
    mistakes = db.execute('''SELECT competency, error_category, count, last_seen FROM misconceptions
        WHERE competency = ? ORDER BY last_seen DESC LIMIT 5''', (competency,)).fetchall()
    recent = db.execute('''SELECT question_id, correct, attempt_number, hints, created_at FROM attempts
        WHERE competency = ? ORDER BY id DESC LIMIT 5''', (competency,)).fetchall()
    studied = db.execute('SELECT lesson_id, viewed_at FROM lesson_views WHERE competency = ? ORDER BY viewed_at DESC LIMIT 3', (competency,)).fetchall()
    return {'mastery': {row['competency']: row['score'] for row in mastery},
            'mistakes': [{'category': row['error_category'], 'count': row['count']} for row in mistakes],
            'recent_exercises': [dict(row) for row in recent], 'studied_theory': [dict(row) for row in studied]}
