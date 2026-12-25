"""Application service. All state transitions and scoring are controlled here."""
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from random import shuffle
import threading
import uuid

from .database import connect, seed, dump, load, now, store_question
from .knowledge.curriculum import Curriculum, public_question
from .knowledge.retrieval import learning_context
from .knowledge.prerequisites import weakest_prerequisite
from .learning.evaluation import evaluate
from .learning.mastery import update_mastery, mastery_status
from .learning.remediation import fallback_feedback
from .learning.scheduler import rank_questions
from .services.ai.answer_normalizer import normalize_number
from .settings import AdultSettings


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def require(condition, message, status=400):
    if not condition:
        raise ApiError(status, message)


def new_id():
    return uuid.uuid4().hex


def integer(value, minimum, maximum, name):
    require(type(value) is int and minimum <= value <= maximum, f'Valoare nevalidă pentru {name}.')
    return value


def clean_answer(data):
    answer = data.get('answer')
    require(answer is None or isinstance(answer, (str, list, dict, int, float)), 'Format de răspuns nevalid.')
    require(len(dump(answer)) <= 22000, 'Răspunsul este prea lung.')
    reasoning = data.get('reasoning') or ''
    require(isinstance(reasoning, str) and len(reasoning) <= 10000, 'Explicația este prea lungă.')
    return answer, reasoning


def stored_correctness(correct):
    # Both database schemas store correctness as an integer, or NULL for a
    # response awaiting review. PostgreSQL requires the explicit conversion.
    return None if correct is None else int(correct)


class Application:
    def __init__(self, db_path, knowledge_path=None, *, database=None, curriculum=None, hosted=False, usage_tracker=None):
        self.curriculum = curriculum or (Curriculum(knowledge_path) if knowledge_path else Curriculum())
        self.db_path = Path(db_path)
        self.db = database if database is not None else connect(db_path)
        self.lock = threading.RLock()
        self.hosted = hosted
        if not hosted:
            seed(self.db, self.curriculum)
        self.admin = AdultSettings(self.db, self.db_path.parent, hosted=hosted)
        # A committed submission remains recoverable if the previous server stopped during an AI request.
        self.db.execute('UPDATE practice_sessions SET working=0 WHERE working=1')
        self.db.commit()
        try:
            from .services.ai.usage_tracker import UsageTracker
            self.usage = usage_tracker if hosted else UsageTracker(str(db_path))
            from .services.ai.prompts import PROMPT_VERSION
            with self.db:
                self.db.execute('INSERT INTO prompt_versions VALUES(?,?) ON CONFLICT(version) DO UPDATE SET last_used=excluded.last_used', (PROMPT_VERSION, now()))
        except ImportError:
            self.usage = None

    def subject(self, value):
        require(value in {s['id'] for s in self.curriculum.data['subjects']}, 'Alege o materie.')
        return value

    def subjects(self):
        return {'subjects': [{k: s[k] for k in ('id', 'name')} for s in self.curriculum.data['subjects']]}

    def lesson(self, lesson_id):
        lesson = self.curriculum.lessons.get(lesson_id)
        require(lesson is not None, 'Lecția nu a fost găsită.', 404)
        with self.lock, self.db:
            self.db.execute('INSERT INTO lesson_views VALUES(?,?,?) ON CONFLICT(lesson_id) DO UPDATE SET competency=excluded.competency, viewed_at=excluded.viewed_at', (lesson_id, lesson['competency'], now()))
        return lesson

    def _profile(self):
        return {r['competency']: dict(r) for r in self.db.execute('SELECT * FROM mastery')}

    def _seen(self):
        return {r[0]: r[1] for r in self.db.execute('''WITH seen AS (
            SELECT e.fingerprint,count(*) AS n FROM attempts a JOIN exercises e ON e.id=a.question_id GROUP BY e.fingerprint)
            SELECT e.id,seen.n FROM exercises e JOIN seen ON seen.fingerprint=e.fingerprint''')}

    def _unseen(self, question_id, before_attempt=None):
        query = '''SELECT 1 FROM attempts a JOIN exercises e ON e.id=a.question_id
            JOIN exercises target ON target.fingerprint=e.fingerprint WHERE target.id=?'''
        params = [question_id]
        if before_attempt is not None:
            query += ' AND a.id<?'
            params.append(before_attempt)
        return not bool(self.db.execute(query + ' LIMIT 1', params).fetchone())

    def _practice_session(self, session_id):
        row = self.db.execute('SELECT * FROM practice_sessions WHERE id=?', (session_id,)).fetchone()
        require(row is not None, 'Sesiunea nu a fost găsită.', 404)
        return dict(row)

    def _question(self, session):
        question = load(session['question'])
        if session['state'] == 'active' and not session['attempts']:
            current = self.curriculum.questions.get(question['id'])
            if current and current['question'] == question['question'] and current.get('rubric'):
                question['rubric'] = current['rubric']
        return question

    def _practice_response(self, session):
        question = self._question(session)
        started = self.db.execute('SELECT count(*) FROM attempts WHERE session_id=? AND attempt_number=1', (session['id'],)).fetchone()[0]
        result = {'session_id': session['id'], 'question': public_question(question, self.curriculum.questions),
                  'state': session['state'], 'question_number': max(1, started + (0 if session['attempts'] else 1))}
        last_attempt_at = None
        if session['attempts']:
            row = self.db.execute('SELECT answer,reasoning,submission_id,feedback,created_at FROM attempts WHERE session_id=? AND question_id=? ORDER BY id DESC LIMIT 1',
                                  (session['id'], question['id'])).fetchone()
            if row:
                last_attempt_at = row['created_at']
                result['last_attempt'] = {'answer': load(row['answer']), 'reasoning': row['reasoning'], 'submission_id': row['submission_id']}
                if row['feedback']:
                    result['last_feedback'] = load(row['feedback'])
        if session['hints'] and session['state'] == 'active':
            row = self.db.execute('SELECT hint,created_at FROM hint_history WHERE session_id=? AND question_id=? ORDER BY id DESC LIMIT 1', (session['id'], question['id'])).fetchone()
            if row and (not last_attempt_at or row['created_at'] > last_attempt_at):
                result['last_hint'] = {'hint': row['hint'], 'can_retry': True, 'question_id': question['id']}
        return result

    def _candidates(self, subject, topic, competency, mode):
        candidates = self.curriculum.candidates(subject, topic, competency)
        # Previously generated, validated exercises remain available after restarting.
        extra_ids = [row['id'] for row in self.db.execute('SELECT id FROM exercises') if row['id'] not in self.curriculum.questions]
        for offset in range(0, len(extra_ids), 250):
            batch = extra_ids[offset:offset+250]
            placeholders = ','.join('?' for _ in batch)
            for row in self.db.execute(f'SELECT data FROM exercises WHERE id IN ({placeholders})', batch):
                q = load(row['data'])
                if q.get('validation_status') == 'verified' and q['subject'] == subject and (not topic or q['topic'] == topic) and (not competency or q['competency'] == competency):
                    candidates.append(q)
        if mode and mode not in ('standard', 'auto', 'mixed', 'none'):
            school_ids = {qid for test in self.curriculum.tests if mode in (test['id'], test.get('school'), test.get('school_id'), test.get('type')) for qid in test.get('question_ids', [])}
            school_competencies = {self.curriculum.questions[qid]['competency'] for qid in school_ids if qid in self.curriculum.questions and self.curriculum.questions[qid]['subject'] == subject}
            candidates = [q for q in candidates if q['competency'] in school_competencies]
        return candidates

    def _select(self, subject, topic, competency, difficulty, mode, preferred=None, excluded=()):
        candidates = self._candidates(subject, topic, competency, mode)
        if preferred and not any(q['competency'] == preferred for q in candidates):
            candidates += self._candidates(subject, None, preferred, None)
        ranked = rank_questions(candidates, self._profile(), self._seen(), difficulty, preferred, excluded)
        require(bool(ranked), 'Nu există încă exerciții verificate pentru această selecție.', 404)
        return ranked[0]

    def practice_start(self, data):
        subject = self.subject(data.get('subject'))
        topic = data.get('topic') or None
        if topic in ('mixed', 'all', 'auto'):
            topic = None
        competency = data.get('competency') or None
        difficulty = data.get('difficulty', 'auto') or 'auto'
        if difficulty != 'auto':
            difficulty = integer(difficulty, 1, 5, 'dificultate')
        mode = data.get('mode') or None
        require(not topic or any(c['subject'] == subject and c['topic'] == topic for c in self.curriculum.competencies.values()), 'Tema nu este disponibilă.')
        require(not competency or (competency in self.curriculum.competencies and self.curriculum.competencies[competency]['subject'] == subject), 'Competență nevalidă.')
        require(mode is None or isinstance(mode, str), 'Mod nevalid.')
        if difficulty == 'auto' and (mode == 'admission' or any(t.get('id') == mode and t.get('type') == 'admission' for t in self.curriculum.tests)):
            difficulty = 4
        with self.lock, self.db:
            question = self._select(subject, topic, competency, difficulty, mode)
            session_id = new_id()
            self.db.execute('''INSERT INTO practice_sessions(id,subject,topic,competency,difficulty,mode,question,created_at)
                VALUES(?,?,?,?,?,?,?,?)''', (session_id, subject, topic, competency, str(difficulty), mode, dump(question), now()))
            return self._practice_response(self._practice_session(session_id))

    def practice_get(self, session_id):
        with self.lock:
            return self._practice_response(self._practice_session(session_id))

    def practice_next(self, session_id, *, retry=False):
        with self.lock, self.db:
            session = self._practice_session(session_id)
            if session['working']:
                raise ApiError(409, 'Răspunsul este în curs de evaluare.')
            if session['state'] == 'active' or retry:
                return self._practice_response(session)
            old = self._question(session)
            preferred = session['preferred']
            # After remediation, prefer an unseen equivalent or prerequisite exercise.
            target = '1' if session.get('return_competency') and preferred != session['return_competency'] else session['difficulty']
            question = self._select(session['subject'], session['topic'], session['competency'], target, session['mode'], preferred, (old['id'],))
            settings = self.admin.get(private=True)
            if settings['generation_enabled'] and ((preferred and question['competency'] != preferred) or self._seen().get(question['id'])):
                try:
                    from .services.ai.question_generator import generate_equivalent
                    seen = self._seen()
                    previous_questions = [load(row['data']) for row in self.db.execute('SELECT id,data FROM exercises') if row['id'] in seen]
                    template_question = dict(question if preferred == question['competency'] or not preferred else old)
                    template_question['practice_mode'] = session['mode'] or 'curriculum'
                    template_question['observed_misconceptions'] = [row['error_category'] for row in self.db.execute('SELECT error_category FROM misconceptions WHERE competency=? ORDER BY last_seen DESC LIMIT 5', (template_question['competency'],))]
                    generated = generate_equivalent(template_question, mode='remedial' if session.get('return_competency') and preferred != session['return_competency'] else 'equivalent',
                                                    previous_questions=previous_questions, settings=settings, usage_tracker=self.usage)
                    if generated and generated.get('validation_status') == 'verified' and generated['competency'] in self.curriculum.competencies and generated['id'] != old['id']:
                        question = generated
                        store_question(self.db, question)
                except Exception:
                    pass
            self.db.execute('''UPDATE practice_sessions SET question=?, state='active',attempts=0,hints=0,
                revealed=0,preferred=NULL WHERE id=?''', (dump(question), session_id))
            return self._practice_response(self._practice_session(session_id))

    def practice_hint(self, session_id):
        with self.lock, self.db:
            session = self._practice_session(session_id)
            require(session['state'] == 'active' and not session['working'], 'Începe un exercițiu nou.', 409)
            question = self._question(session)
            hints = question.get('hints') or ['Recitește cerința. Ce informații sunt importante?']
            hint = hints[min(session['hints'], len(hints) - 1)]
            self.db.execute('UPDATE practice_sessions SET hints=hints+1 WHERE id=?', (session_id,))
            self.db.execute('INSERT INTO hint_history(session_id,question_id,hint,created_at) VALUES(?,?,?,?)', (session_id, question['id'], hint, now()))
            return {'hint': hint, 'can_retry': True, 'question_id': question['id']}

    def _context(self, session, question, answer, reasoning, correct, attempt_number):
        relevant = self.curriculum.relevant(question['competency'])
        previous = self.db.execute('SELECT answer,reasoning,correct,attempt_number,feedback FROM attempts WHERE session_id=? AND question_id=? ORDER BY id DESC LIMIT 3', (session['id'], question['id'])).fetchall()
        hints = self.db.execute('SELECT hint FROM hint_history WHERE session_id=? AND question_id=? ORDER BY id DESC LIMIT 3', (session['id'], question['id'])).fetchall()
        previous_payload = [{'answer': load(row['answer']), 'reasoning': row['reasoning'], 'correct': row['correct'], 'attempt_number': row['attempt_number']} for row in previous]
        return {'exercise': question, 'attempt': {'answer': answer, 'reasoning': reasoning, 'local_correct': correct,
                'attempt_number': attempt_number, 'hints': [r['hint'] for r in hints], 'previous_attempts': previous_payload},
                'lesson': relevant['lesson'], 'prerequisites': relevant['prerequisites'],
                'learning': learning_context(self.db, question['competency'], question.get('prerequisites', []))}

    def _ocr_question(self, session_id, question_id, test):
        if test:
            session = self._test_session(session_id)
            require(not session['submitted_at'] and not self._expired(session), 'Testul s-a încheiat.', 409)
            question = next((q for q in load(session['questions']) if q['id'] == question_id), None)
            require(question is not None, 'Exercițiu nevalid.', 404)
        else:
            session = self._practice_session(session_id)
            require(session['state'] == 'active' and not session['working'], 'Exercițiul nu mai este disponibil.', 409)
            question = self._question(session)
            require(question['id'] == question_id, 'Exercițiul s-a schimbat.', 409)
        return question

    def ocr_answer(self, session_id, data, *, test=False):
        from .services.ai.ocr import extract_answer, OCRError
        question_id = data.get('question_id')
        require(isinstance(question_id, str), 'Alege exercițiul pentru atașament.')
        with self.lock:
            question = self._ocr_question(session_id, question_id, test)
            settings = self.admin.get(private=True)
        try:
            result = extract_answer(data.get('files'), question, settings, self.usage)
        except OCRError as exc:
            raise ApiError(exc.status, str(exc)) from exc
        # OCR only prepares an editable answer. The normal submission is still
        # responsible for recording and grading it, after the student checks it.
        with self.lock:
            self._ocr_question(session_id, question_id, test)
        return {'question_id': question_id, **result}

    def practice_answer(self, session_id, data):
        answer, reasoning = clean_answer(data)
        submission_id = data.get('submission_id') or new_id()
        require(isinstance(submission_id, str) and 1 <= len(submission_id) <= 100, 'Identificator de răspuns nevalid.')
        with self.lock, self.db:
            previous = self.db.execute('SELECT * FROM attempts WHERE submission_id=?', (submission_id,)).fetchone()
            if previous:
                require(previous['session_id'] == session_id and previous['question_id'] == data.get('question_id', previous['question_id'])
                        and load(previous['answer']) == answer and previous['reasoning'] == reasoning, 'Identificator deja utilizat.', 409)
                return load(previous['feedback']) if previous['feedback'] else {'pending': True}
            session = self._practice_session(session_id)
            question = self._question(session)
            require(session['state'] == 'active' and not session['working'], 'Exercițiul a fost încheiat sau răspunsul este în curs de evaluare.', 409)
            require(data.get('question_id') == question['id'], 'Exercițiul s-a schimbat.', 409)
            require(answer not in (None, '', [], {}), 'Scrie un răspuns înainte de a trimite.')
            number = session['attempts'] + 1
            settings = self.admin.get(private=True)
            normalizer = partial(normalize_number, settings=settings, usage_tracker=self.usage)
            correct, invalid_reasoning = evaluate(question, answer, reasoning, normalizer=normalizer)
            context = self._context(session, question, answer, reasoning, correct, number)
            unseen = self._unseen(question['id'])
            independent = number == 1 and session['hints'] == 0 and not session['revealed']
            mastery = update_mastery(self.db, question['competency'], correct=correct, attempts=number,
                                      hints=session['hints'], difficulty=question['difficulty'], independent=independent,
                                      unseen=unseen, intervals=settings['review_intervals'])
            if correct:
                response = {'feedback': 'Foarte bine!', 'explanation': question.get('explanation', ''),
                            'explanation_steps': [], 'recommended_next_action': 'next_question', 'reveal_solution': False}
            elif correct is None:
                response = {'feedback': 'Am salvat răspunsul. Un răspuns argumentat are nevoie de evaluare pe baza criteriilor.',
                            'explanation_steps': [], 'recommended_next_action': 'next_question', 'reveal_solution': False,
                            'score_kind': 'pending_review'}
            else:
                response = fallback_feedback(question, number, answer, reasoning_invalid=invalid_reasoning)
            reveal = bool(response.get('reveal_solution'))
            response.update(correct=correct, question_id=question['id'], mastery=mastery,
                            can_retry=correct is False and not reveal, attempt_number=number)
            if correct is False and reveal:
                response['lesson_id'] = self._lesson_id(question['competency'])
            needs_ai = bool(settings['enabled'] and settings['model'] and settings['api_key'] and (correct is False or (correct is None and settings['grading_enabled'])))
            self.db.execute('''INSERT INTO attempts(session_id,question_id,competency,answer,reasoning,correct,attempt_number,hints,submission_id,feedback,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)''', (session_id, question['id'], question['competency'], dump(answer), reasoning, stored_correctness(correct), number, session['hints'], submission_id, dump(response), now()))
            next_state = 'resolved' if correct is not False or reveal else 'active'
            preferred = question['competency'] if reveal or number > 1 else None
            return_competency = session.get('return_competency')
            if correct and return_competency:
                preferred, return_competency = return_competency, None
            elif reveal and not return_competency:
                profile = {key: state['score'] for key, state in self._profile().items()}
                prerequisite = weakest_prerequisite(self.curriculum, question['competency'], profile)
                if prerequisite and profile.get(prerequisite, 0) < .4 and self.curriculum.candidates(question['subject'], competency=prerequisite):
                    preferred, return_competency = prerequisite, question['competency']
                    response['prerequisite_lesson_id'] = self._lesson_id(prerequisite)
            self.db.execute('UPDATE practice_sessions SET attempts=?,state=?,revealed=?,preferred=?,return_competency=?,working=? WHERE id=?',
                            (number, next_state, int(reveal), preferred, return_competency, int(needs_ai), session_id))
            self.db.execute('UPDATE attempts SET feedback=? WHERE submission_id=?', (dump(response), submission_id))
            recorded_hint = None
            if response.get('hint'):
                cursor = self.db.execute('INSERT INTO hint_history(session_id,question_id,hint,created_at) VALUES(?,?,?,?) RETURNING id', (session_id, question['id'], response['hint'], now()))
                recorded_hint = cursor.fetchone()[0]
                self.db.execute('UPDATE practice_sessions SET hints=hints+1 WHERE id=?', (session_id,))
            if correct is False:
                self._mistake(question['competency'], 'invalid_reasoning' if invalid_reasoning else 'unclassified')
        # Persist local feedback first. Provider outages never erase the submission.
        if needs_ai:
            try:
                if correct is None:
                    from .services.ai.answer_evaluator import evaluate_answer
                    result = evaluate_answer(context, settings, self.usage)
                    if result:
                        response['ai_evaluation'] = result
                        response['score_kind'] = 'ai_estimated'
                        response['feedback'] = result.get('feedback', response['feedback'])
                        response['ai_used'] = True
                else:
                    from .services.ai.tutor import tutor_feedback
                    result = tutor_feedback(context, settings, self.usage)
                    if result:
                        # The backend keeps retry/reveal transitions and local correctness authoritative.
                        if not reveal and not result.get('reveal_solution'):
                            for key in ('feedback', 'hint', 'explanation_steps', 'clarifying_question', 'visual_aid'):
                                if result.get(key) and (key != 'feedback' or not invalid_reasoning):
                                    response[key] = result[key]
                        elif reveal:
                            response['explanation_steps'] = question.get('solution', [])
                        category = result.get('error_category')
                        with self.lock, self.db:
                            if isinstance(category, str) and category not in ('none', 'unknown', 'unclassified') and len(category) < 80:
                                self._mistake(question['competency'], category)
                            if result.get('question_issue_detected'):
                                self.db.execute('INSERT INTO question_flags(exercise_id,reason,created_at) VALUES(?,?,?)', (question['id'], 'Semnalat de tutor pentru revizuire', now()))
                        response['ai_used'] = True
            except Exception:
                response['ai_used'] = False
            finally:
                with self.lock, self.db:
                    self.db.execute('UPDATE attempts SET feedback=? WHERE submission_id=?', (dump(response), submission_id))
                    if recorded_hint and response.get('hint'):
                        self.db.execute('UPDATE hint_history SET hint=? WHERE id=?', (response['hint'], recorded_hint))
                    elif response.get('hint'):
                        self.db.execute('INSERT INTO hint_history(session_id,question_id,hint,created_at) VALUES(?,?,?,?)', (session_id, question['id'], response['hint'], now()))
                        self.db.execute('UPDATE practice_sessions SET hints=hints+1 WHERE id=?', (session_id,))
                    self.db.execute('UPDATE practice_sessions SET working=0 WHERE id=?', (session_id,))
        return response

    def _mistake(self, competency, category):
        self.db.execute('''INSERT INTO misconceptions VALUES(?,?,1,?) ON CONFLICT(competency,error_category)
            DO UPDATE SET count=misconceptions.count+1,last_seen=excluded.last_seen''', (competency, category, now()))

    def _lesson_id(self, competency):
        lessons = self.curriculum.competencies.get(competency, {}).get('lessons', [])
        return lessons[0]['id'] if lessons else None

    def tests(self):
        definitions = []
        for test in self.curriculum.tests:
            definitions.append({**{k: v for k, v in test.items() if k not in ('question_ids', 'answers', 'solutions')}, 'question_count': len(test.get('question_ids', []))})
        kinds = [('diagnostic', 'Evaluare inițială'), ('chapter', 'Test de capitol'), ('mixed', 'Test de recapitulare'),
                 ('revision', 'Recapitulare personalizată'), ('retention', 'Test de consolidare la distanță'),
                 ('national', 'Pregătire pentru evaluarea națională'), ('admission', 'Pregătire pentru admitere'),
                 ('olympiad', 'Pregătire pentru concursuri')]
        for subject in self.subjects()['subjects']:
            for kind, title in kinds:
                definitions.append({'id': f'{subject["id"]}-{kind}', 'subject': subject['id'], 'type': kind,
                                    'title': title, 'duration_minutes': 30, 'configurable': True})
        return {'tests': definitions}

    def _test_session(self, session_id):
        row = self.db.execute('SELECT * FROM test_sessions WHERE id=?', (session_id,)).fetchone()
        require(row is not None, 'Testul nu a fost găsit.', 404)
        return dict(row)

    def _test_public(self, session):
        definition = load(session['definition'])
        return {'session_id': session['id'], 'title': definition['title'], 'subject': definition['subject'],
                'questions': [public_question(q, self.curriculum.questions) for q in load(session['questions'])], 'answers': load(session['answers']),
                'started_at': session['started_at'], 'duration_minutes': session['duration_minutes'],
                'submitted': session['submitted_at'] is not None}

    def test_start(self, data):
        test_id = data.get('test_id')
        official = next((t for t in self.curriculum.tests if t['id'] == test_id), None)
        with self.lock, self.db:
            if official:
                definition = dict(official)
                questions = [self.curriculum.questions[qid] for qid in definition.get('question_ids', []) if qid in self.curriculum.questions]
                require(len(questions) == len(definition.get('question_ids', [])) and questions, 'Testul nu are toate exercițiile verificate.', 409)
                duration = integer(definition.get('duration_minutes', 60), 1, 240, 'durată')
            else:
                subject = self.subject(data.get('subject'))
                kind = data.get('type') or (test_id.removeprefix(subject + '-') if isinstance(test_id, str) else 'mixed')
                allowed = {t['type']: t for t in self.tests()['tests'] if t.get('configurable') and t['subject'] == subject}
                require(kind in allowed, 'Tip de test nevalid.')
                count = integer(data.get('count', 10), 1, 50, 'număr de exerciții')
                duration = integer(data.get('duration_minutes', 30), 0, 240, 'durată')
                difficulty = data.get('difficulty') or 'auto'
                if difficulty != 'auto':
                    difficulty = integer(difficulty, 1, 5, 'dificultate')
                elif kind == 'admission':
                    difficulty = 4
                topics = data.get('topics') or []
                require(isinstance(topics, list) and all(isinstance(t, str) for t in topics), 'Tematică nevalidă.')
                questions = [q for q in self.curriculum.candidates(subject) if not topics or q['topic'] in topics]
                if kind in ('national', 'admission', 'olympiad'):
                    aliases = {kind, 'national_assessment'} if kind == 'national' else {kind}
                    eligible = {question_id for test in self.curriculum.tests if test.get('type') in aliases for question_id in test.get('question_ids', [])}
                    eligible_competencies = {self.curriculum.questions[qid]['competency'] for qid in eligible if qid in self.curriculum.questions}
                    questions = [q for q in questions if q['competency'] in eligible_competencies]
                profile = self._profile()
                seen = self._seen()
                if kind in ('revision', 'retention'):
                    shuffle(questions)
                    questions = sorted(questions, key=lambda q: (profile.get(q['competency'], {}).get('due_at', '9999') > now() if kind == 'retention' else profile.get(q['competency'], {}).get('score', .25), seen.get(q['id'], 0), abs(q['difficulty'] - (int(difficulty) if difficulty != 'auto' else 2))))
                else:
                    questions = rank_questions(questions, profile, seen, difficulty)
                # Spread mixed and diagnostic tests over competencies.
                if kind in ('mixed', 'diagnostic'):
                    distinct, remaining, encountered = [], [], set()
                    for q in questions:
                        (remaining if q['competency'] in encountered else distinct).append(q)
                        encountered.add(q['competency'])
                    questions = distinct + remaining
                questions = questions[:count]
                require(bool(questions), 'Nu există exerciții pentru selecția aleasă.', 404)
                scoring = data.get('scoring_method', 'equal')
                require(scoring in ('equal', 'difficulty_weighted'), 'Metodă de notare nevalidă.')
                points = {q['id']: q['difficulty'] if scoring == 'difficulty_weighted' else 1 for q in questions}
                definition = {**allowed[kind], 'base_points': 0, 'points': points, 'scoring': 'Punctaj în funcție de dificultate' if scoring == 'difficulty_weighted' else 'Puncte egale'}
            # The shuffled order is persisted with the test so autosave,
            # reload and scoring all refer to the same question snapshot.
            shuffle(questions)
            session_id = new_id()
            self.db.execute('INSERT INTO test_sessions(id,definition,questions,started_at,duration_minutes) VALUES(?,?,?,?,?)',
                            (session_id, dump(definition), dump(questions), now(), duration))
            return self._test_public(self._test_session(session_id))

    def test_get(self, session_id):
        with self.lock:
            return self._test_public(self._test_session(session_id))

    def _expired(self, session):
        if session['duration_minutes'] == 0:
            return False
        start = datetime.fromisoformat(session['started_at'])
        return (datetime.now(timezone.utc) - start).total_seconds() >= session['duration_minutes'] * 60

    def test_save(self, session_id, data):
        answer, reasoning = clean_answer(data)
        with self.lock, self.db:
            session = self._test_session(session_id)
            require(not session['submitted_at'], 'Testul a fost deja trimis.', 409)
            require(not self._expired(session), 'Timpul de lucru a expirat.', 409)
            question_id = data.get('question_id')
            require(question_id in {q['id'] for q in load(session['questions'])}, 'Exercițiu nevalid.')
            answers = load(session['answers'])
            answers[question_id] = {'answer': answer, 'reasoning': reasoning}
            self.db.execute('UPDATE test_sessions SET answers=? WHERE id=?', (dump(answers), session_id))
            return {'ok': True}

    def test_submit(self, session_id, data=None):
        with self.lock, self.db:
            session = self._test_session(session_id)
            if session['submitted_at']:
                return self._stored_test_results(session)
            definition = load(session['definition'])
            questions = load(session['questions'])
            answers = load(session['answers'])
            # Autosaved responses are authoritative, including when time expires.
            points_map = definition.get('points', {})
            coded = definition.get('scoring_method') == 'codes'
            base = float(definition.get('base_points', 0))
            score = max_points = base
            review = []
            weak = set()
            pending = False
            settings = self.admin.get(private=True)
            normalizer = partial(normalize_number, settings=settings, usage_tracker=self.usage)
            grade_open = settings['enabled'] and settings['grading_enabled'] and settings['api_key'] and settings['model']
            # Normalize before writing any scores: AI usage reserves its quota
            # in a separate SQLite transaction on the same database.
            evaluated = []
            for question in questions:
                entry = answers.get(question['id'], {})
                answer = entry.get('answer')
                reasoning = entry.get('reasoning', '')
                correct, invalid = evaluate(question, answer, reasoning,
                                            normalizer=None if question.get('partial_credit') else normalizer)
                if question.get('partial_credit') and answer not in (None, '', [], {}):
                    correct = None
                grade = None
                if grade_open and correct is None and answer not in (None, '', [], {}):
                    try:
                        from .services.ai.answer_evaluator import evaluate_answer
                        context = self._context(session, question, answer, reasoning, correct, 1)
                        grade = evaluate_answer(context, settings, self.usage)
                    except Exception:
                        pass
                evaluated.append((question, answer, reasoning, correct, invalid, grade))
            for question, answer, reasoning, correct, invalid, grade in evaluated:
                maximum = float(points_map.get(question['id'], question.get('points', 1))) if isinstance(points_map, dict) else float(question.get('points', 1))
                points = maximum if correct else 0 if correct is False else None
                score += points or 0
                max_points += maximum
                if correct is not True:
                    weak.add(question['competency'])
                if correct is None:
                    pending = True
                feedback = question.get('explanation', '') if correct is not None else 'Necesită evaluare pe baza baremului.'
                if invalid:
                    feedback = 'Rezultatul este corect, dar există o egalitate greșită în raționament.'
                unseen = self._unseen(question['id'])
                update_mastery(self.db, question['competency'], correct=correct, attempts=1, hints=0, difficulty=question['difficulty'], independent=True, unseen=unseen, intervals=settings['review_intervals'])
                if correct is False:
                    self._mistake(question['competency'], 'unclassified')
                self.db.execute('''INSERT INTO attempts(session_id,question_id,competency,answer,reasoning,correct,attempt_number,hints,submission_id,created_at)
                    VALUES(?,?,?,?,?,?,1,0,?,?)''', (session_id, question['id'], question['competency'], dump(answer), reasoning, stored_correctness(correct), new_id(), now()))
                review.append({'question': public_question(question, self.curriculum.questions), 'answer': answer, 'reasoning': reasoning, 'correct': correct,
                               'expected_answer': question.get('answer'), 'feedback': feedback, 'solution': question.get('solution', []),
                               'rubric': question.get('rubric'), 'points': points, 'max_points': maximum,
                               'competency': question['competency'], 'lesson_id': self._lesson_id(question['competency'])})
                if grade:
                    review[-1]['personalised_feedback'] = {'ai_evaluation': grade, 'score_kind': 'ai_estimated',
                                                           'ai_used': True, 'feedback': grade['feedback'],
                                                           'explanation_steps': []}
                if coded:
                    mapping = question.get('codes') or definition.get('codes', {})
                    descriptions = question.get('code_descriptions') or definition.get('code_descriptions', {})
                    outcome = 'unanswered' if answer in (None, '', [], {}) else 'correct' if correct is True else 'incorrect' if correct is False else None
                    code = mapping.get(outcome) if outcome else None
                    item = review[-1]
                    item.pop('points', None)
                    item.pop('max_points', None)
                    item['assessment_code'] = code
                    item['allowed_codes'] = descriptions or {str(value): key for key, value in mapping.items()}
            result = {'session_id': session_id, 'title': definition['title'], 'subject': definition['subject'],
                      'score': round(score, 4), 'max_points': round(max_points, 4),
                      'base_points': base, 'score_kind': 'pending_review' if pending else 'local_verified',
                      'review': review, 'weak_competencies': sorted(weak), 'scoring': definition.get('scoring'),
                      'pending_count': sum(r['correct'] is None for r in review)}
            if coded:
                result.update(score=None, max_points=None, base_points=None, scoring_method='codes', score_kind='coded_assessment')
            elif definition['subject'] == 'mixed':
                result['subject_scores'] = self._subject_scores(review, definition)
            self.db.execute('UPDATE test_sessions SET submitted_at=?,results=? WHERE id=?', (now(), dump(result), session_id))
            return result

    @staticmethod
    def _subject_scores(review, definition):
        base_by_subject = definition.get('base_points_by_subject', {})
        totals = {}
        for item in review:
            subject = item['question']['subject']
            base = base_by_subject.get(subject, 0)
            subject_total = totals.setdefault(subject, {'score': base, 'max_points': base, 'pending_count': 0})
            subject_total['score'] += item.get('points') or 0
            subject_total['max_points'] += item.get('max_points') or 0
            subject_total['pending_count'] += int(item.get('points') is None)
        return totals

    def _stored_test_results(self, session):
        result = load(session['results'])
        questions = {q['id']: q for q in load(session['questions'])}
        for item in result['review']:
            question = item['question']
            if question.get('topic') == 'math.geometry' and not question.get('visual'):
                item['question'] = public_question(questions.get(question['id'], question), self.curriculum.questions)
        return result

    def test_results(self, session_id):
        with self.lock:
            session = self._test_session(session_id)
            require(session['submitted_at'], 'Trimite testul înainte de a vedea rezultatele.', 409)
            return self._stored_test_results(session)

    def progress(self):
        with self.lock:
            count, correct = self.db.execute('SELECT count(*),coalesce(sum(CASE WHEN correct=1 THEN 1 ELSE 0 END),0) FROM attempts').fetchone()
            completed = self.db.execute('SELECT count(*) FROM test_sessions WHERE submitted_at IS NOT NULL').fetchone()[0]
            lessons = self.db.execute('SELECT count(*) FROM lesson_views').fetchone()[0]
            due = self.db.execute('SELECT count(*) FROM mastery WHERE due_at<=?', (now(),)).fetchone()[0]
            recent = self.db.execute('SELECT question_id,competency,correct,created_at FROM attempts ORDER BY id DESC LIMIT 10').fetchall()
            return {'total_attempts': count, 'correct_attempts': correct, 'completed_tests': completed,
                    'studied_lessons': lessons, 'due_reviews': due, 'recent': [dict(row) for row in recent]}

    def progress_competencies(self):
        with self.lock:
            profile = self._profile()
            return {'competencies': [{'id': c['id'], 'title': c['title'], 'subject': c['subject'], 'topic': c['topic'],
                                      'mastery': profile[c['id']]['score'] if c['id'] in profile else None,
                                      'status': mastery_status(profile.get(c['id'])), 'due_at': profile.get(c['id'], {}).get('due_at'),
                                      'observations': profile.get(c['id'], {}).get('observations', 0), 'lesson_id': self._lesson_id(c['id'])}
                                     for c in self.curriculum.competencies.values()]}

    def export_progress(self):
        with self.lock:
            tables = ('attempts', 'practice_sessions', 'hint_history', 'misconceptions', 'mastery', 'lesson_views', 'test_sessions', 'question_flags')
            result = {table: [dict(row) for row in self.db.execute(f'SELECT * FROM {table}')] for table in tables}
            return {'exported_at': now(), 'progress': result}

    def delete_progress(self):
        with self.lock:
            with self.db:
                require(not self.db.execute('SELECT 1 FROM practice_sessions WHERE working=1').fetchone(), 'Așteaptă finalizarea evaluării.', 409)
                for table in ('attempts', 'practice_sessions', 'hint_history', 'misconceptions', 'mastery', 'lesson_views', 'test_sessions', 'question_flags'):
                    self.db.execute(f'DELETE FROM {table}')
                self.db.execute("DELETE FROM validation_records WHERE exercise_id LIKE 'gen-%'")
                self.db.execute("DELETE FROM exercises WHERE id LIKE 'gen-%'")
            if not self.hosted:
                self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            return {'ok': True}

    def test_analysis(self, session_id, data):
        question_id = data.get('question_id')
        with self.lock:
            session = self._test_session(session_id)
            require(session['submitted_at'], 'Trimite testul înainte de a cere explicații.', 409)
            question = next((q for q in load(session['questions']) if q['id'] == question_id), None)
            require(question is not None, 'Exercițiu nevalid.', 404)
            result = load(session['results'])
            item = next(r for r in result['review'] if r['question']['id'] == question_id)
            require(item['correct'] is not True, 'Răspunsul a fost corect.')
            if item.get('personalised_feedback'):
                return item['personalised_feedback']
            settings = self.admin.get(private=True)
            definition = load(session['definition'])
            contextual_question = {**question, 'marking_scheme': {'scoring': definition.get('scoring'), 'max_points': item.get('max_points'), 'assessment_code': item.get('assessment_code')}}
            context = self._context({'id': session_id}, contextual_question, item['answer'], item['reasoning'], item['correct'], 3)
        response = {'feedback': item['feedback'] or 'Recitește rezolvarea, pas cu pas.',
                    'explanation_steps': item['solution'], 'ai_used': False}
        if settings['api_key'] and settings['model'] and settings['enabled']:
            try:
                if item['correct'] is None and settings['grading_enabled']:
                    from .services.ai.answer_evaluator import evaluate_answer
                    evaluation = evaluate_answer(context, settings, self.usage)
                    if evaluation:
                        response.update(ai_evaluation=evaluation, score_kind='ai_estimated', ai_used=True,
                                        feedback=evaluation.get('feedback', response['feedback']))
                else:
                    from .services.ai.tutor import tutor_feedback
                    analysis = tutor_feedback(context, settings, self.usage)
                    if analysis:
                        response.update(ai_used=True, feedback=analysis.get('feedback') or response['feedback'],
                                        hint=analysis.get('hint'), clarifying_question=analysis.get('clarifying_question'))
            except Exception:
                pass
        if response['ai_used']:
            with self.lock, self.db:
                updated = self.test_results(session_id)
                for review_item in updated['review']:
                    if review_item['question']['id'] == question_id:
                        review_item['personalised_feedback'] = response
                self.db.execute('UPDATE test_sessions SET results=? WHERE id=?', (dump(updated), session_id))
        return response

    def adult_tests(self):
        with self.lock:
            results = []
            for row in self.db.execute('SELECT id,submitted_at,results FROM test_sessions WHERE submitted_at IS NOT NULL ORDER BY submitted_at DESC'):
                result = load(row['results'])
                results.append({**{k: result[k] for k in ('title', 'subject', 'score', 'max_points', 'score_kind', 'pending_count')},
                                'id': row['id'], 'submitted_at': row['submitted_at'], 'scoring_method': result.get('scoring_method')})
            return {'tests': results}

    def adult_grade(self, session_id, data):
        with self.lock, self.db:
            result = self.test_results(session_id)
            item = next((r for r in result['review'] if r['question']['id'] == data.get('question_id')), None)
            require(item is not None, 'Exercițiu nevalid.', 404)
            if result.get('scoring_method') == 'codes':
                require(data.get('assessment_code') in item.get('allowed_codes', {}), 'Cod de evaluare nevalid.')
                require(item['correct'] is None or item.get('human_verified'), 'Exercițiul a fost evaluat determinist.')
                session = self._test_session(session_id)
                definition = load(session['definition'])
                question = next(q for q in load(session['questions']) if q['id'] == item['question']['id'])
                mapping = question.get('codes') or definition.get('codes', {})
                code = data['assessment_code']
                item.update(assessment_code=code, human_verified=True, correct=code == mapping.get('correct'))
                feedback = data.get('feedback', '')
                require(isinstance(feedback, str) and len(feedback) <= 5000, 'Observația este prea lungă.')
                if feedback:
                    item['feedback'] = feedback
                result['pending_count'] = sum(r['correct'] is None for r in result['review'])
                result['weak_competencies'] = sorted({r['competency'] for r in result['review'] if r['correct'] is not True})
                row = self.db.execute('SELECT id,correct FROM attempts WHERE session_id=? AND question_id=?', (session_id, question['id'])).fetchone()
                if row and row['correct'] is None:
                    unseen = self._unseen(question['id'], row['id'])
                    update_mastery(self.db, question['competency'], correct=item['correct'], attempts=1, hints=0, difficulty=question['difficulty'], independent=True, unseen=unseen, intervals=self.admin.get()['review_intervals'])
                if row:
                    self.db.execute('UPDATE attempts SET correct=? WHERE id=?', (stored_correctness(item['correct']), row['id']))
                self.db.execute('UPDATE test_sessions SET results=? WHERE id=?', (dump(result), session_id))
                return result
            points = data.get('points')
            require(type(points) in (float, int) and 0 <= points <= item['max_points'], 'Punctajul nu se încadrează în barem.')
            require(item.get('rubric') or item['correct'] is None or 'human_verified' in item, 'Exercițiul are un punctaj determinat local.')
            feedback = data.get('feedback', '')
            require(isinstance(feedback, str) and len(feedback) <= 5000, 'Observația este prea lungă.')
            item.update(points=points, correct=points == item['max_points'], human_verified=True)
            if feedback:
                item['feedback'] = feedback
            result['score'] = round(result.get('base_points', 0) + sum(r['points'] or 0 for r in result['review']), 4)
            result['pending_count'] = sum(r['points'] is None for r in result['review'])
            result['score_kind'] = 'pending_review' if result['pending_count'] else 'human_verified'
            if result['subject'] == 'mixed':
                result['subject_scores'] = self._subject_scores(result['review'], load(self._test_session(session_id)['definition']))
            result['weak_competencies'] = sorted({r['competency'] for r in result['review'] if r['correct'] is not True})
            question = next(q for q in load(self._test_session(session_id)['questions']) if q['id'] == item['question']['id'])
            row = self.db.execute('SELECT id,correct FROM attempts WHERE session_id=? AND question_id=?', (session_id, question['id'])).fetchone()
            if row and row['correct'] is None:
                unseen = self._unseen(question['id'], row['id'])
                update_mastery(self.db, question['competency'], correct=item['correct'], attempts=1, hints=0, difficulty=question['difficulty'], independent=True, unseen=unseen, intervals=self.admin.get()['review_intervals'])
            if row:
                self.db.execute('UPDATE attempts SET correct=? WHERE id=?', (stored_correctness(item['correct']), row['id']))
            self.db.execute('UPDATE test_sessions SET results=? WHERE id=?', (dump(result), session_id))
            return result

    def practice_reviews(self):
        """List practice texts awaiting a local adult's educational judgement."""
        with self.lock:
            reviews = []
            rows = self.db.execute('''SELECT a.*,e.data FROM attempts a JOIN practice_sessions p ON p.id=a.session_id
                JOIN exercises e ON e.id=a.question_id WHERE a.correct IS NULL AND p.working=0 ORDER BY a.id DESC''')
            for row in rows:
                q = load(row['data'])
                feedback = load(row['feedback']) if row['feedback'] else {}
                reviews.append({'id': row['id'], 'question': public_question(q, self.curriculum.questions), 'answer': load(row['answer']),
                                'reasoning': row['reasoning'], 'rubric': q.get('rubric'), 'solution': q.get('solution'),
                                'ai_evaluation': feedback.get('ai_evaluation'), 'created_at': row['created_at']})
            return {'reviews': reviews}

    def grade_practice(self, attempt_id, data):
        with self.lock, self.db:
            assessment = data.get('assessment')
            require(assessment in ('correct', 'partial', 'incorrect'), 'Alege evaluarea răspunsului.')
            comment = data.get('feedback', '')
            require(isinstance(comment, str) and len(comment) <= 5000, 'Observația este prea lungă.')
            row = self.db.execute('''SELECT a.*,e.data FROM attempts a JOIN practice_sessions p ON p.id=a.session_id
                JOIN exercises e ON e.id=a.question_id WHERE a.id=? AND p.working=0''', (attempt_id,)).fetchone()
            require(row is not None, 'Încercarea nu a fost găsită.', 404)
            result = load(row['feedback']) if row['feedback'] else {}
            if row['correct'] is not None:
                require(result.get('human_assessment') == assessment, 'Răspunsul a fost deja evaluat.', 409)
                return {'ok': True}
            correct = assessment == 'correct'
            question = load(row['data'])
            unseen = self._unseen(question['id'], row['id'])
            score = update_mastery(self.db, question['competency'], correct=correct if assessment != 'partial' else None,
                                   attempts=row['attempt_number'], hints=row['hints'], difficulty=question['difficulty'],
                                   independent=row['attempt_number'] == 1 and not row['hints'], unseen=unseen,
                                   intervals=self.admin.get()['review_intervals'])
            result.update(correct=correct, human_assessment=assessment, score_kind='human_verified', mastery=score,
                          feedback=comment or 'Răspunsul a fost verificat de un adult.')
            self.db.execute('UPDATE attempts SET correct=?,feedback=? WHERE id=?', (stored_correctness(correct), dump(result), attempt_id))
            if not correct:
                self._mistake(question['competency'], 'incomplete_reasoning' if assessment == 'partial' else 'unclassified')
            return {'ok': True}
