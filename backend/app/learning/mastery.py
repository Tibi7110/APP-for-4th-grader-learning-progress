"""Interpretable mastery and spaced retrieval updates."""
from datetime import datetime, timedelta, timezone

DEFAULT_INTERVALS = [1, 3, 7, 14, 30]


def update_mastery(db, competency, *, correct, attempts, hints, difficulty, independent, unseen, intervals=None):
    if correct is None:
        return None
    old = db.execute('SELECT * FROM mastery WHERE competency = ?', (competency,)).fetchone()
    score = old['score'] if old else 0.25
    successes = old['successes'] if old else 0
    observations = old['observations'] if old else 0
    review_stage = old['review_stage'] if old else 0
    now = datetime.now(timezone.utc)
    retention = bool(old and old['due_at'] and old['due_at'] <= now.isoformat())
    if correct:
        if independent and unseen and attempts == 1 and not hints:
            gain = 0.22 + 0.025 * difficulty + (0.05 if retention else 0)
            score += gain * (1 - score)
            successes += 1
            review_stage = min(review_stage + int(retention), 4)
        elif independent and attempts == 1 and not hints and retention:
            # Delayed recall of a seen item is weaker evidence than an unseen equivalent.
            score += 0.08 * (1 - score)
            review_stage = min(review_stage + 1, 4)
        else:
            score += 0.035 * (1 - score) if unseen else 0
    else:
        score *= 0.78
        review_stage = max(0, review_stage - 1)
    score = round(max(0, min(1, score)), 4)
    intervals = intervals or DEFAULT_INTERVALS
    review_stage = min(review_stage, len(intervals) - 1)
    # Assisted success and errors should be revisited sooner.
    days = intervals[review_stage] if correct and independent and (unseen or retention) else intervals[0]
    due = (now + timedelta(days=days)).isoformat()
    db.execute('''INSERT INTO mastery(competency,score,successes,observations,review_stage,due_at,updated_at)
        VALUES(?,?,?,?,?,?,?) ON CONFLICT(competency) DO UPDATE SET score=excluded.score,
        successes=excluded.successes, observations=excluded.observations, review_stage=excluded.review_stage,
        due_at=excluded.due_at, updated_at=excluded.updated_at''',
        (competency, score, successes, observations + 1, review_stage, due, now.isoformat()))
    return score


def mastery_status(row):
    if not row:
        return 'Neevaluată'
    if row['due_at'] and row['due_at'] <= datetime.now(timezone.utc).isoformat():
        return 'De recapitulat'
    if row['score'] < 0.4:
        return 'Are nevoie de sprijin'
    if row['score'] < 0.65:
        return 'În dezvoltare'
    if row['score'] < 0.85 or row['successes'] < 4:
        return 'Aproape consolidată'
    return 'Consolidată'
