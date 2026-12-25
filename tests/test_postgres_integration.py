"""Exercise the hosted persistence layer against a disposable PostgreSQL database."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app.application import Application
from backend.app.knowledge.curriculum import Curriculum
from backend.app.postgres import PostgresDatabase, initialize
from backend.app.services.ai.usage_tracker import UsageTracker


@unittest.skipUnless(os.getenv('RAISA_TEST_POSTGRES_URL'), 'requires a disposable PostgreSQL test database')
class PostgresIntegrationTests(unittest.TestCase):
    def test_hosted_answer_and_review_flows(self):
        env = {'DATABASE_URL': os.environ['RAISA_TEST_POSTGRES_URL'], 'OPENAI_API_KEY': '',
               'RAISA_ADMIN_PIN': 'test-only', 'RAISA_SESSION_SECRET': 'test-only-long-secret'}
        with patch.dict(os.environ, env), tempfile.TemporaryDirectory() as directory:
            db = PostgresDatabase()
            try:
                curriculum = Curriculum()
                initialize(db, curriculum)
                usage = UsageTracker(connect_factory=PostgresDatabase)
                app = Application(Path(directory) / 'unused.sqlite3', database=db, curriculum=curriculum,
                                  hosted=True, usage_tracker=usage)
                numeric = curriculum.questions['math.measurement.time_money.02']
                with patch.object(app, '_select', return_value=numeric):
                    practice = app.practice_start({'subject': 'math', 'competency': numeric['competency']})
                session = practice['session_id']
                wrong = app.practice_answer(session, {'question_id': numeric['id'], 'answer': '524', 'submission_id': 'pg-wrong'})
                self.assertIs(wrong['correct'], False)
                right = app.practice_answer(session, {'question_id': numeric['id'], 'answer': '5 lei și 25 de bani', 'submission_id': 'pg-right'})
                self.assertIs(right['correct'], True)
                self.assertEqual(app.practice_answer(session, {'question_id': numeric['id'], 'answer': '5 lei și 25 de bani', 'submission_id': 'pg-right'}), right)
                self.assertEqual([row[0] for row in db.execute('SELECT correct FROM attempts WHERE session_id=? ORDER BY id', (session,))], [0, 1])

                written = curriculum.questions['romanian.writing.functional.03']
                with patch.object(app, '_select', return_value=written):
                    practice = app.practice_start({'subject': 'romanian', 'competency': written['competency']})
                answer = 'Dragi colegi, vă mulțumesc pentru ajutor!'
                pending = app.practice_answer(practice['session_id'], {'question_id': written['id'], 'answer': answer})
                self.assertIsNone(pending['correct'])
                review = app.practice_reviews()['reviews'][0]
                app.grade_practice(review['id'], {'assessment': 'correct'})
                self.assertEqual(db.execute('SELECT correct FROM attempts WHERE id=?', (review['id'],)).fetchone()[0], 1)

                with patch.object(curriculum, 'candidates', return_value=[written]):
                    test = app.test_start({'subject': 'romanian', 'topics': ['romanian.writing'], 'count': 1})
                app.test_save(test['session_id'], {'question_id': written['id'], 'answer': answer})
                self.assertEqual(app.test_get(test['session_id'])['answers'][written['id']]['answer'], answer)
                result = app.test_submit(test['session_id'])
                item = next(item for item in result['review'] if item['question']['id'] == written['id'])
                self.assertIsNone(item['correct'])
                result = app.adult_grade(test['session_id'], {'question_id': written['id'], 'points': item['max_points']})
                item = next(item for item in result['review'] if item['question']['id'] == written['id'])
                self.assertIs(item['correct'], True)
                self.assertGreaterEqual(app.progress()['correct_attempts'], 3)
            finally:
                db.close()


if __name__ == '__main__':
    unittest.main()
