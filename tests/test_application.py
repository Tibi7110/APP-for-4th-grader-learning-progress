"""End-to-end local learning, persistent data and state-machine regression tests."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app.application import Application, ApiError
from backend.app.learning.evaluation import evaluate, exact_expression, InvalidExpression


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'learning.sqlite3'
        self.patch = patch.dict(os.environ, {'RAISA_ADMIN_PIN': 'test-only-pin', 'OPENAI_API_KEY': '', 'OPENAI_MODEL': ''})
        self.patch.start()
        self.app = Application(self.path)

    def tearDown(self):
        self.app.db.close()
        self.patch.stop()
        self.temp.cleanup()

    def _question(self, subject):
        return next(q for q in self.app.curriculum.candidates(subject) if q['answer_type'] in ('number', 'short_text', 'multiple_choice', 'fraction'))

    def _start(self, subject):
        q = self._question(subject)
        competency = self.app.curriculum.competencies[q['competency']]
        lesson = self.app.lesson(competency['lessons'][0]['id'])
        self.assertTrue(lesson['worked_examples'])
        session = self.app.practice_start({'subject': subject, 'competency': q['competency'], 'difficulty': q['difficulty']})
        self.assertNotIn('answer', session['question'])
        question = self.app.curriculum.questions[session['question']['id']]
        return session['session_id'], question

    def test_both_subjects_learning_and_persistence(self):
        for subject in ('math', 'romanian'):
            with self.subTest(subject=subject):
                session, q = self._start(subject)
                data = {'question_id': q['id'], 'answer': q['answer'], 'submission_id': f'{subject}-unique'}
                result = self.app.practice_answer(session, data)
                self.assertIs(result['correct'], True)
                self.assertFalse(result['can_retry'])
                self.assertEqual(self.app.practice_answer(session, data), result)
                restored = self.app.practice_get(session)
                self.assertEqual(restored['question_number'], 1)
                self.assertEqual(restored['last_attempt']['answer'], q['answer'])
                self.assertEqual(restored['last_feedback'], result)
                following = self.app.practice_next(session)
                self.assertEqual(following['question_number'], 2)
                self.assertEqual(self.app.practice_get(session)['question_number'], 2)
                next_q = following['question']
                self.assertNotEqual(q['id'], next_q['id'])
                definition = self.app.test_start({'subject': subject, 'type': 'mixed', 'count': 5})
                tid = definition['session_id']
                for public in definition['questions']:
                    self.assertNotIn('solution', public)
                    q = self.app.curriculum.questions[public['id']]
                    answer = q['answer'] if q['answer_type'] not in ('composition', 'reasoning') else 'Răspuns de verificat.'
                    self.app.test_save(tid, {'question_id': q['id'], 'answer': answer})
                self.assertEqual(len(self.app.test_get(tid)['answers']), len(definition['questions']))
                with self.assertRaises(ApiError):
                    self.app.test_results(tid)
                result = self.app.test_submit(tid)
                self.assertEqual(len(result['review']), len(definition['questions']))
                self.assertEqual(self.app.test_submit(tid), result)
        before = self.app.progress()
        self.app.db.close()
        self.app = Application(self.path)
        self.assertEqual(before, self.app.progress())
        self.assertEqual(before['completed_tests'], 2)
        self.assertGreaterEqual(before['studied_lessons'], 2)
        self.assertTrue(self.app.admin.login('test-only-pin'))
        self.assertNotIn('api_key', self.app.admin.get())
        self.assertEqual(len(self.app.adult_tests()['tests']), 2)

    def test_remediation_hints_and_no_repeat_mastery(self):
        session, q = self._start('math')
        self.app.practice_hint(session)
        for n in range(1, 4):
            result = self.app.practice_answer(session, {'question_id': q['id'], 'answer': '-999999', 'submission_id': f'wrong-{n}'})
            self.assertFalse(result['correct'])
            self.assertEqual(result['reveal_solution'], n == 3)
            if n < 3:
                self.assertTrue(result['hint'])
                self.assertTrue(result['can_retry'])
        equivalent = self.app.practice_next(session)['question']
        self.assertNotEqual(equivalent['id'], q['id'])
        self.assertTrue(result['lesson_id'])
        mastery = next(c for c in self.app.progress_competencies()['competencies'] if c['id'] == q['competency'])
        self.assertLess(mastery['mastery'], .25)

    def test_contextual_ai_and_provider_failure(self):
        from backend.app.services.ai import tutor
        for subject in ('math', 'romanian'):
            session, q = self._start(subject)
            with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-placeholder'}):
                self.app.admin.update({'model': 'mocked-model', 'enabled': True})
                answer = '0' if subject == 'math' else 'răspuns greșit'
                if answer == str(q['answer']):
                    answer = '9999'
                def mock_tutor(context, settings, usage):
                    self.assertEqual(context['exercise']['id'], q['id'])
                    self.assertEqual(context['attempt']['answer'], answer)
                    self.assertIn('lesson', context)
                    return {'feedback': 'Verifică acest răspuns și încearcă din nou.', 'hint': 'Privește cerința.', 'reveal_solution': False, 'error_category': 'conceptual_error'}
                with patch.object(tutor, 'tutor_feedback', side_effect=mock_tutor) as call:
                    result = self.app.practice_answer(session, {'question_id': q['id'], 'answer': answer, 'submission_id': f'{subject}-ai'})
                    call.assert_called_once()
                    self.assertTrue(result['ai_used'])
                with patch.object(tutor, 'tutor_feedback', side_effect=TimeoutError):
                    result = self.app.practice_answer(session, {'question_id': q['id'], 'answer': answer, 'submission_id': f'{subject}-timeout'})
                    self.assertFalse(result['correct'])
                    self.assertTrue(result['feedback'])
                    self.assertTrue(result['can_retry'])

    def test_formal_catalog_preserves_scoring_and_adult_reviews(self):
        for definition in self.app.curriculum.tests:
            with self.subTest(test=definition['id']):
                session = self.app.test_start({'test_id': definition['id']})
                self.assertEqual(len(session['questions']), len(definition['question_ids']))
                self.assertEqual(session['duration_minutes'], definition['duration_minutes'])
                tid = session['session_id']
                for public in session['questions']:
                    q = self.app.curriculum.questions[public['id']]
                    self.app.test_save(tid, {'question_id': q['id'], 'answer': q.get('answer') or 'Răspuns de verificat.'})
                result = self.app.test_submit(tid)
                for item in result['review']:
                    if item['correct'] is None:
                        if result.get('scoring_method') == 'codes':
                            q = self.app.curriculum.questions[item['question']['id']]
                            code = (q.get('codes') or definition.get('codes', {})).get('correct')
                            if code:
                                result = self.app.adult_grade(tid, {'question_id': q['id'], 'assessment_code': code})
                        else:
                            result = self.app.adult_grade(tid, {'question_id': item['question']['id'], 'points': item['max_points']})
                if definition.get('scoring_method') == 'codes':
                    self.assertIsNone(result['score'])
                    self.assertEqual(result['score_kind'], 'coded_assessment')
                else:
                    self.assertAlmostEqual(result['max_points'], definition['max_points'])
                    self.assertAlmostEqual(result['score'], definition['max_points'])
                    self.assertEqual(result['pending_count'], 0)

    def test_open_response_review_is_local(self):
        questions = [q for q in self.app.curriculum.candidates('romanian') if q['answer_type'] == 'composition']
        self.assertTrue(questions, 'Banca trebuie să includă compuneri.')
        q = questions[0]
        with patch.object(self.app, '_select', return_value=q):
            session = self.app.practice_start({'subject': 'romanian', 'competency': q['competency'], 'difficulty': q['difficulty']})
        public = session['question']
        q = self.app.curriculum.questions[public['id']]
        result = self.app.practice_answer(session['session_id'], {'question_id': q['id'], 'answer': 'O povestire pentru verificare locală.', 'submission_id': 'composition-local'})
        self.assertIsNone(result['correct'])
        reviews = self.app.practice_reviews()['reviews']
        self.assertEqual(len(reviews), 1)
        self.assertTrue(reviews[0]['rubric'])
        self.app.grade_practice(reviews[0]['id'], {'assessment': 'correct', 'feedback': 'Criteriile sunt îndeplinite.'})
        self.assertFalse(self.app.practice_reviews()['reviews'])
        self.assertEqual(self.app.progress()['correct_attempts'], 1)

    def test_open_written_response_gets_ai_points_in_practice_and_test(self):
        import json
        from backend.app.services.ai.provider import ProviderResult
        from backend.app.services.ai.schemas import GradeResponse

        question = self.app.curriculum.questions['romanian.writing.functional.03']
        answer = 'Dragi colegi, va mulțumesc că m-ați ajutat la afiș!'

        class GradingProvider:
            def invoke(self, *, context_json, schema, **kwargs):
                payload = json.loads(context_json)
                assert schema is GradeResponse
                assert payload['attempt']['answer'] == answer
                criteria = payload['exercise']['rubric']['criteria']
                return ProviderResult(schema(criteria=[{'criterion_id': c['id'], 'awarded': c['max_points'] - (c['id'] == 'correctness'),
                    'evidence': 'Criteriul a fost analizat.'} for c in criteria], feedback='Ai scris un mesaj potrivit. Folosește diacritice.',
                    assessment='partial', confidence='high', requires_adult_review=True), 350, 80)

        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-placeholder'}), \
                patch('backend.app.services.ai.service.select_provider', return_value=GradingProvider()):
            self.app.admin.update({'grading_enabled': True})
            with patch.object(self.app, '_select', return_value=question):
                session = self.app.practice_start({'subject': 'romanian', 'competency': question['competency']})
            result = self.app.practice_answer(session['session_id'], {'question_id': question['id'], 'answer': answer})
            self.assertEqual(result['ai_evaluation']['score'], 9)
            self.assertEqual(result['ai_evaluation']['max_score'], 10)
            self.assertTrue(result['ai_used'])
            self.assertEqual(self.app.practice_reviews()['reviews'][0]['ai_evaluation'], result['ai_evaluation'])

            with patch.object(self.app.curriculum, 'candidates', return_value=[question]):
                test = self.app.test_start({'subject': 'romanian', 'topics': ['romanian.writing'], 'count': 1})
            self.app.test_save(test['session_id'], {'question_id': question['id'], 'answer': answer})
            result = self.app.test_submit(test['session_id'])
            review = next(item for item in result['review'] if item['question']['id'] == question['id'])
            self.assertEqual(review['personalised_feedback']['ai_evaluation']['score'], 9)
            self.assertEqual(self.app.test_analysis(test['session_id'], {'question_id': question['id']}), review['personalised_feedback'])
            self.assertEqual(self.app.usage.summary()['requests'], 2)

    def test_copied_question_is_not_unseen_evidence(self):
        from backend.app.database import store_question
        session, question = self._start('math')
        self.app.practice_answer(session, {'question_id': question['id'], 'answer': question['answer'], 'submission_id': 'seen-original'})
        copied = {**question, 'id': 'copy-of-original'}
        with self.app.db:
            store_question(self.app.db, copied)
        self.assertFalse(self.app._unseen(copied['id']))
        self.assertEqual(self.app._seen()[copied['id']], 1)

    def test_exact_arithmetic(self):
        self.assertEqual(exact_expression('1/3 + 1/6'), exact_expression('0,5'))
        self.assertEqual(exact_expression('40 000'), 40000)
        for invalid in ('1/0', '__import__("os")', '2**20', '1234567890123456789'):
            with self.assertRaises(InvalidExpression):
                exact_expression(invalid)
        q = {'answer_type': 'number', 'answer': 32, 'subject': 'math'}
        self.assertEqual(evaluate(q, '32', '8×4=30'), (False, True))
        self.assertEqual(evaluate(q, '32', '8×4=32'), (True, False))
        spelling = {'answer_type': 'short_text', 'answer': 'școală', 'subject': 'romanian'}
        self.assertEqual(evaluate(spelling, 'scoala'), (False, False))

    def test_equivalent_numeric_formats(self):
        q = self.app.curriculum.questions['math.measurement.time_money.02']
        for answer in ('5 lei si 25 de bani', '5,25 lei', '525 de bani', '5 lei, 25 bani', 'Răspuns: 525'):
            self.assertEqual(evaluate(q, answer), (True, False))
        for answer in ('5 lei si 24 de bani', '525 lei', '525 kg', '5,25'):
            self.assertEqual(evaluate(q, answer), (False, False))
        self.assertEqual(evaluate(q, '5 lei si 25 de bani', '20-14=5'), (False, True))
        mass = self.app.curriculum.questions['math.measurement.conversions.02']
        self.assertEqual(evaluate(mass, '2 kg și 350 g'), (True, False))
        self.assertEqual(evaluate(mass, '2 350 de grame'), (True, False))
        fraction = self.app.curriculum.questions['math.fractions.representation.01']
        self.assertEqual(evaluate(fraction, 'Răspuns: 2/5'), (True, False))

    def test_ai_numeric_normalization_before_scoring(self):
        import json
        from backend.app.services.ai.provider import ProviderResult
        from backend.app.services.ai.schemas import NormalizedNumber

        class NormalizingProvider:
            def invoke(self, *, context_json, schema, **kwargs):
                payload = json.loads(context_json)
                values = {'cinci lei si douazeci si cinci de bani': '525',
                          'doua mii trei sute cincizeci': '2350',
                          'o suta treizeci si cinci': '135'}
                assert schema is NormalizedNumber
                assert set(payload) == {'answer', 'target_unit', 'answer_type'}
                return ProviderResult(schema(value=values.get(payload['answer'])), 50, 10)

        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-placeholder'}), \
                patch('backend.app.services.ai.service.select_provider', return_value=NormalizingProvider()):
            question = self.app.curriculum.questions['math.measurement.time_money.02']
            with patch.object(self.app, '_select', return_value=question):
                session = self.app.practice_start({'subject': 'math', 'competency': 'math.measurement.time_money', 'difficulty': 3})
            qid = session['question']['id']
            self.assertEqual(qid, 'math.measurement.time_money.02')
            answer = 'cinci lei și douăzeci și cinci de bani'
            result = self.app.practice_answer(session['session_id'], {'question_id': qid, 'answer': answer})
            self.assertTrue(result['correct'])
            self.assertEqual(self.app.progress()['correct_attempts'], 1)

            written = {'math.measurement.conversions.02': 'două mii trei sute cincizeci',
                       'math.measurement.time_money.01': 'o sută treizeci și cinci'}
            with patch.object(self.app.curriculum, 'candidates', return_value=[self.app.curriculum.questions[qid] for qid in written]):
                test = self.app.test_start({'subject': 'math', 'topics': ['math.measurement'], 'count': 2})
            for public in test['questions']:
                q = self.app.curriculum.questions[public['id']]
                self.app.test_save(test['session_id'], {'question_id': q['id'], 'answer': written.get(q['id'], q['answer'])})
            result = self.app.test_submit(test['session_id'])
            normalized = {item['question']['id']: item for item in result['review'] if item['question']['id'] in written}
            self.assertEqual(normalized.keys(), written.keys())
            self.assertTrue(all(item['correct'] is True and item['points'] == item['max_points'] for item in normalized.values()))
            self.assertEqual(self.app.usage.summary()['requests'], 3)

    def test_random_order_preserves_priority_and_session_snapshot(self):
        from random import Random
        from backend.app.learning.scheduler import rank_questions

        candidates = [q for q in self.app.curriculum.candidates('math', competency='math.numbers.place_value') if q['difficulty'] == 2]
        self.assertGreaterEqual(len(candidates), 5)
        excluded, seen = candidates[0], candidates[1]
        orders = []
        for seed in (1, 2):
            with patch('backend.app.learning.scheduler.shuffle', side_effect=Random(seed).shuffle):
                ranked = rank_questions(candidates, {}, {seen['id']: 1}, 2, excluded=(excluded['id'],))
            self.assertEqual(ranked[-2:], [seen, excluded])
            orders.append([q['id'] for q in ranked])
        self.assertNotEqual(*orders)

        definition = self.app.curriculum.tests[0]
        with patch('backend.app.application.shuffle', side_effect=lambda items: items.reverse()):
            session = self.app.test_start({'test_id': definition['id']})
        self.assertEqual([q['id'] for q in session['questions']], list(reversed(definition['question_ids'])))
        self.assertEqual(self.app.test_get(session['session_id'])['questions'], session['questions'])

    def test_admission_defaults_to_difficult_exercises(self):
        practice = self.app.practice_start({'subject': 'math', 'mode': 'admission'})
        self.assertEqual(practice['question']['difficulty'], 4)
        easy = self.app.practice_start({'subject': 'math', 'mode': 'admission', 'difficulty': 1})
        self.assertEqual(easy['question']['difficulty'], 1)
        test = self.app.test_start({'subject': 'math', 'type': 'admission', 'count': 10})
        self.assertEqual(len(test['questions']), 10)
        self.assertTrue(all(q['difficulty'] == 4 for q in test['questions']))


if __name__ == '__main__':
    unittest.main()
