from datetime import datetime, timezone
from random import shuffle
from .difficulty import target_difficulty


def rank_questions(questions, profile, seen, difficulty='auto', preferred=None, excluded=()):
    now = datetime.now(timezone.utc).isoformat()
    def ranking(q):
        state = profile.get(q['competency'], {})
        score = state.get('score', 0.25)
        target = target_difficulty(score) if difficulty == 'auto' else int(difficulty)
        due = state.get('due_at', '')
        return (q['id'] in excluded, q['competency'] != preferred if preferred else False,
                not bool(due and due <= now), seen.get(q['id'], 0) > 0,
                abs(q['difficulty'] - target), score, seen.get(q['id'], 0))
    # Python's stable sort preserves a random order within each priority tier.
    shuffled = list(questions)
    shuffle(shuffled)
    return sorted(shuffled, key=ranking)
