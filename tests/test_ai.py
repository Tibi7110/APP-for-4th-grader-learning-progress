"""Offline regression tests for AI boundaries and educational examples."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app.services.ai.context_builder import build_context
from backend.app.services.ai.prompts import DIRECTORY
from backend.app.services.ai.schemas import TutorResponse, GradeResponse, ExplanationResponse, NormalizedNumber
from backend.app.services.ai.safe_math import MathSyntaxError, evaluate_expression, verify_reasoning
from backend.app.services.ai.response_validator import validate_tutor_response
from backend.app.services.ai.question_generator import generate_equivalent, _TEMPLATE_MAP
from backend.app.services.ai.question_validator import validate_question
from backend.app.services.ai.romanian_templates import _ITEMS
from backend.app.services.ai.provider import ProviderResult
from backend.app.services.ai.tutor import tutor_feedback, generic_explanation, test_connection as connection_test
from backend.app.services.ai.answer_evaluator import evaluate_answer
from backend.app.services.ai.answer_normalizer import normalize_number
from backend.app.services.ai.usage_tracker import UsageTracker
from backend.app.services.ai.evaluation import case_context


class AITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tracker = UsageTracker(Path(self.temp.name) / "usage.sqlite")
        self.settings = {"enabled":True, "model":"configured-model", "api_key":"fake-test-key",
                         "daily_request_limit":4, "max_retries":0}
        self.exercise = {
            "id":"fraction-practice", "subject":"math", "competency":"math.fractions.fraction_of_quantity",
            "topic":"math.fractions", "difficulty":2, "question":"Cât este un sfert din 240?",
            "answer":"60","answer_type":"number","solution":["240 : 4 = 60"],
            "hints":["Împarte în patru părți egale."], "validation_status":"verified",
        }

    def context(self, **attempt):
        return {"exercise":self.exercise, "attempt":{"answer":"960", "local_correct":False,
                                                       "attempt_number":1, **attempt}}

    def sample_response(self):
        return {
            "assessment":"incorrect", "error_category":"fraction_misconception",
            "diagnosis_confidence":"medium", "diagnosis":"Este posibil să fi înmulțit cu 4.",
            "feedback":"Un sfert înseamnă o parte din patru părți egale.",
            "hint":"Ce obții dacă împarți 240 la 4?", "explanation_steps":[],
            "clarifying_question":None, "reveal_solution":False, "visual_aid":None,
            "affected_competencies":[self.exercise["competency"]],
            "recommended_next_action":"retry","question_issue_detected":False,
        }

    def test_examples_are_strict_and_heldout_separate(self):
        samples = json.loads((DIRECTORY / "examples.json").read_text(encoding="utf-8"))["examples"]
        heldout = json.loads((DIRECTORY / "evaluation.json").read_text(encoding="utf-8"))["cases"]
        self.assertGreaterEqual(len(samples), 60)
        self.assertTrue({sample["question"] for sample in samples}.isdisjoint(case["question"] for case in heldout))
        categories = set()
        for sample in samples:
            with self.subTest(sample=sample["id"]):
                result = TutorResponse.model_validate(sample["response"])
                categories.add(result.error_category)
                self.assertFalse(result.reveal_solution)
                self.assertTrue(result.feedback)
                if result.assessment == "correct":
                    self.assertEqual(result.recommended_next_action, "next_question")
        self.assertGreaterEqual(len(categories), 14)
        for case in heldout:
            self.assertIn("exercise", case_context(case))

    def test_exact_arithmetic(self):
        self.assertEqual(evaluate_expression("36 : 6 × 2"), 12)
        self.assertEqual(evaluate_expression("1/3 + 2/3"), 1)
        self.assertFalse(verify_reasoning("14+6=84"))
        self.assertTrue(verify_reasoning("10×6+4×6=84"))
        for bad in ["1/0", "2**4", "__import__('os')", "5(2)", "2+"]:
            with self.subTest(bad=bad), self.assertRaises(MathSyntaxError):
                evaluate_expression(bad)

    def test_privacy_and_minimal_context(self):
        context = self.context(answer="0712345678", reasoning="Numele meu este Ana, telefon 0712345678")
        context.update(student={"name":"Ana"}, learning={
            "mastery":{self.exercise["competency"]:0.3,"irrelevant":1},
            "mistakes":[{"category":"fraction_misconception","name":"Ana"}],
            "recent_exercises":[{"question_id":"abc","correct":0,"answer":"ANA_PERSONAL","created_at":"private_time"}],
            "studied_theory":[{"lesson_id":"lesson.test","viewed_at":"private_time"}],
        })
        payload = build_context(context)
        encoded = json.dumps(payload)
        for sensitive in ("Ana","0712345678","ANA_PERSONAL","private_time","irrelevant"):
            self.assertNotIn(sensitive, encoded)
        self.assertIsNone(payload["attempt"]["answer"])
        self.assertIn("abc", encoded)
        self.assertEqual(build_context(self.context())["attempt"]["answer"], "960")
        self.assertIsNone(build_context(self.context(answer="123456"))["attempt"]["answer"])

    def test_romanian_closed_answer_and_composition(self):
        context = {"exercise":{"subject":"romanian","question":"În grădină au înflorit trandafirii.",
                               "answer_type":"short_text","answer":"trandafirii"},
                   "attempt":{"answer":"grădină","local_correct":False}}
        self.assertEqual(build_context(context)["attempt"]["answer"],"grădină")
        context["exercise"]["answer_type"]="composition"
        context["exercise"]["rubric"]=[{"id":"text","max_points":2,"description":"Text coerent"}]
        context['attempt']['answer'] = 'Mă numesc Elev și telefonul meu este 0712345678.'
        with patch("backend.app.services.ai.answer_evaluator.invoke_task") as provider:
            self.assertIsNone(evaluate_answer(context, {**self.settings, "grading_enabled":True}, self.tracker))
            provider.assert_not_called()

        context['attempt']['answer'] = 'În grădină, florile au înflorit.'
        grade = GradeResponse.model_validate({'criteria': [{'criterion_id': 'text', 'awarded': 2,
            'evidence': 'Enunțul este coerent.'}], 'feedback': 'Ai redactat un enunț clar.',
            'assessment': 'correct', 'confidence': 'high', 'requires_adult_review': True})
        with patch('backend.app.services.ai.answer_evaluator.invoke_task', return_value=(grade, 'ok')) as provider:
            self.assertIsNone(evaluate_answer(context, {**self.settings, 'grading_enabled': False}, self.tracker))
            score = evaluate_answer(context, {**self.settings, 'grading_enabled': True}, self.tracker)
            self.assertEqual(score['score'], 2)
            self.assertEqual(score['criteria'][0]['description'], 'Text coerent')
            self.assertEqual(score['criteria'][0]['max_points'], 2)
            self.assertEqual(provider.call_args.args[1]['attempt']['answer'], context['attempt']['answer'])

    def test_numeric_normalizer_handles_typos_and_filters_unrelated_text(self):
        exercise = {**self.exercise, 'question': 'Ce rest primești, în bani?', 'answer': 525}
        with patch('backend.app.services.ai.answer_normalizer.invoke_task',
                   return_value=(NormalizedNumber(value='525'), 'ok')) as invoke:
            self.assertEqual(normalize_number(exercise, '5 leii si 25 de banii', self.settings, self.tracker), '525')
            payload = invoke.call_args.args[1]
            self.assertEqual(payload, {'answer': '5 lei si 25 de bani', 'target_unit': 'bani', 'answer_type': 'number'})
            invoke.reset_mock()
            self.assertIsNone(normalize_number(exercise, 'Ana 0712345678 525 bani', self.settings, self.tracker))
            self.assertIsNone(normalize_number(exercise, '525 kg', self.settings, self.tracker))
            invoke.assert_not_called()

    def test_math_open_solution_private_prose_stays_local(self):
        exercise={**self.exercise, "answer_type":"multi_step",
                  "rubric":[{"id":"calculation","points":2,"description":"Verifică împărțirea."}]}
        context={"exercise":exercise,"attempt":{"answer":"Ana, date private\n240:4=60",
                 "reasoning":"","local_correct":None}}
        payload=build_context(context)
        self.assertNotIn("Ana",json.dumps(payload))
        self.assertEqual(payload["attempt"]["reasoning"]["educational_equalities"],["240:4=60"])
        self.assertIsNone(payload["attempt"]["answer"])
        grade=GradeResponse.model_validate({"criteria":[{"criterion_id":"calculation","awarded":2,
                   "evidence":"Împărțirea este corectă."}],"feedback":"Ai calculat corect.",
                   "assessment":"correct","confidence":"high","requires_adult_review":True})
        with patch("backend.app.services.ai.answer_evaluator.invoke_task",return_value=(grade,"ok")):
            result=evaluate_answer(context,{**self.settings,"grading_enabled":True},self.tracker)
            self.assertEqual(result["score"],2)
            self.assertEqual(result["score_kind"],"ai_estimated")

    def test_generic_cache_excludes_student_data(self):
        response=ExplanationResponse.model_validate({"explanation":"Împarte întregul în părți egale.",
                     "steps":["Aflăm o parte."],"visual_aid":None})
        with patch("backend.app.services.ai.tutor.invoke_task",return_value=(response,"ok")) as invoke:
            first=generic_explanation(self.exercise,{},self.settings,self.tracker)
            second=generic_explanation(self.exercise,{},self.settings,self.tracker)
            self.assertEqual(first,second)
            invoke.assert_called_once()
            self.assertNotIn("attempt",invoke.call_args.args[1])
            self.assertNotIn("learning",invoke.call_args.args[1])

    def test_guardrails(self):
        payload = build_context(self.context())
        response = self.sample_response()
        self.assertIsNotNone(validate_tutor_response(response, payload))
        for modification in (
            {"hint":"Rezultatul este 60."}, {"reveal_solution":True},
            {"recommended_next_action":"next_question"}, {"assessment":"correct"},
            {"feedback":"Trimite numele și telefonul tău."},
            {"affected_competencies":["unknown.id"]}, {"feedback":"<script>alert(1)</script>"},
            {"unexpected": True},
        ):
            with self.subTest(modification=modification):
                self.assertIsNone(validate_tutor_response({**response, **modification}, payload))

    def test_mock_provider_tutor_and_local_skip(self):
        response = TutorResponse.model_validate(self.sample_response())
        class FakeProvider:
            def invoke(self, **kw):
                self.payload=kw["context_json"]
                return ProviderResult(response,100,50)
        fake=FakeProvider()
        with patch("backend.app.services.ai.service.select_provider", return_value=fake):
            feedback=tutor_feedback(self.context(), self.settings, self.tracker)
            self.assertEqual(feedback["hint"],response.hint)
            self.assertIn('"answer":"960"',fake.payload)
            self.assertEqual(self.tracker.summary()["requests"],1)
            self.assertIsNone(tutor_feedback(self.context(answer="60",local_correct=True),self.settings,self.tracker))
            self.assertEqual(self.tracker.summary()["requests"],1)

    def test_budget_and_retries(self):
        settings={**self.settings,"daily_request_limit":1}
        reserve=lambda: self.tracker.reserve(settings,"tutor",200,100,"test","v1")
        reservation=reserve()
        self.assertIsNotNone(reservation)
        self.assertIsNone(reserve())
        self.tracker.complete(reservation,120,40)
        self.assertEqual(self.tracker.summary()["input_tokens"],120)
        self.assertIsNone(self.tracker.reserve({**self.settings,"budget":1},
                                              "tutor",200,100,"test","v1"))

    def test_provider_outage(self):
        class Failing:
            def invoke(self,**kw):
                return ProviderResult(None,status="retryable")
        with patch("backend.app.services.ai.service.select_provider",return_value=Failing()):
            self.assertIsNone(tutor_feedback(self.context(), {**self.settings,"max_retries":1}, self.tracker))
        self.assertEqual(self.tracker.summary()["requests"],2)
        with patch.dict("os.environ",{"OPENAI_API_KEY":"","OPENAI_MODEL":""}):
            self.assertFalse(connection_test({"api_key":"","model":""},self.tracker)["ok"])

    def test_math_generators_independent_validation(self):
        for competency in _TEMPLATE_MAP:
            with self.subTest(competency=competency):
                ex={**self.exercise,"competency":competency}
                seen=[]
                for _ in range(3):
                    generated=generate_equivalent(ex,previous_questions=seen,settings={"enabled":False})
                    self.assertIsNotNone(generated)
                    self.assertTrue(validate_question(generated))
                    self.assertFalse(validate_question({**generated,"answer":"987654321"}))
                    self.assertNotIn(generated["question"],seen)
                    seen.append(generated["question"])

    def test_romanian_generators_independent_validation(self):
        for competency in _ITEMS:
            with self.subTest(competency=competency):
                exercise={"id":"original", "subject":"romanian","topic":competency.rsplit(".",1)[0],
                          "competency":competency,"question":"Original", "difficulty":3}
                first=generate_equivalent(exercise,mode="remedial",settings={"enabled":False})
                self.assertEqual(first["difficulty"],2)
                self.assertTrue(validate_question(first))
                second=generate_equivalent(exercise,previous_questions=[first],settings={"enabled":False})
                self.assertNotEqual(first["question"],second["question"])
                self.assertFalse(validate_question({**first,"solution":["Text inventat"]}))


if __name__ == "__main__":
    unittest.main()
