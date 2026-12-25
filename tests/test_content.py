"""Check stable content IDs, referential integrity and answer representations."""
import unittest
from collections import Counter
from backend.app.knowledge.curriculum import Curriculum
from backend.app.learning.evaluation import evaluate


class ContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.curriculum = Curriculum()

    def test_curriculum_and_local_exercise_consistency(self):
        c = self.curriculum
        self.assertEqual(len(c.questions), len(c.exercises))
        self.assertGreaterEqual(len(c.exercises), 2500)
        self.assertGreaterEqual(sum(q['difficulty'] >= 4 for q in c.exercises), 600)
        self.assertEqual({s['id'] for s in c.data['subjects']}, {'math', 'romanian'})
        counts = Counter(q['competency'] for q in c.exercises)
        practice_counts = Counter(q['competency'] for q in c.exercises if not q.get('test_only'))
        for competency in c.competencies.values():
            with self.subTest(competency=competency['id']):
                self.assertGreaterEqual(counts[competency['id']], 2)
                self.assertGreaterEqual(practice_counts[competency['id']], 30)
                self.assertTrue(all(p in c.competencies and p != competency['id'] for p in competency['prerequisites']))
                for lesson in competency['lessons']:
                    for field in ('explanation', 'definitions', 'worked_examples', 'common_mistakes', 'strategies', 'comprehension', 'challenges'):
                        self.assertTrue(lesson[field], field)
        for q in c.exercises:
            with self.subTest(exercise=q['id']):
                self.assertIn(q['competency'], c.competencies)
                self.assertEqual(q['topic'], c.competencies[q['competency']]['topic'])
                self.assertEqual(q['subject'], c.competencies[q['competency']]['subject'])
                self.assertEqual(q['validation_status'], 'verified')
                self.assertTrue(q['solution'] and q['hints'] and q['explanation'])
                self.assertTrue(all(p in c.competencies for p in q['prerequisites']))
                self.assertIn(q['difficulty'], range(1, 6))
                if ('.extra.' in q['id'] or '.advanced.' in q['id']) and q['answer_type'] == 'multiple_choice':
                    self.assertIn(q['answer'], q['options'])
                    self.assertEqual(len(q['options']), len(set(q['options'])))
                if q['answer_type'] in ('composition', 'reasoning', 'open_ended', 'multi_step'):
                    self.assertTrue(q['rubric'])
                else:
                    correct, _ = evaluate(q, q['answer'])
                    self.assertIs(correct, True)

    def test_catalog_scoring_and_question_references(self):
        c = self.curriculum
        self.assertTrue(c.tests, 'Catalogul de simulări trebuie să existe.')
        self.assertEqual(len(c.tests), len({t['id'] for t in c.tests}))
        admission = [test for test in c.tests if test['id'].startswith('admission-grade5-')]
        self.assertGreaterEqual(len(admission), 6)
        self.assertTrue(all(test['max_points'] == 100 and test['original_simulation'] for test in admission))
        for test in c.tests:
            with self.subTest(test=test['id']):
                ids = test['question_ids']
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(all(qid in c.questions for qid in ids))
                if test['subject'] != 'mixed':
                    self.assertTrue(all(c.questions[qid]['subject'] == test['subject'] for qid in ids))
                if 'max_points' in test and test.get('scoring_method') != 'codes':
                    points = test.get('points', {})
                    total = test.get('base_points', 0) + sum(points.get(qid, c.questions[qid].get('points', 1)) for qid in ids)
                    self.assertAlmostEqual(total, test['max_points'])

    def test_geometry_diagrams_for_stored_and_generated_questions(self):
        from backend.app.knowledge.curriculum import public_question
        from backend.app.services.ai.question_generator import render_template

        questions = [q for q in self.curriculum.exercises if q['topic'] == 'math.geometry']
        self.assertTrue(questions)
        for q in questions:
            with self.subTest(question=q['id']):
                self.assertEqual(q['visual']['type'], 'geometry_diagram')
                snapshot = {key: value for key, value in q.items() if key != 'visual'}
                self.assertEqual(public_question(snapshot, self.curriculum.questions)['visual'], q['visual'])
        for template in ('perimeter', 'area'):
            params = {'a': 8, 'b': 5, 'c': 1}
            question = render_template(template, params)
            self.assertEqual(question['visual']['type'], 'geometry_diagram')
            old = {key: value for key, value in question.items() if key != 'visual'}
            old.update(topic='math.geometry', provenance={'template': template, 'parameters': params})
            self.assertEqual(public_question(old)['visual'], question['visual'])


if __name__ == '__main__':
    unittest.main()
