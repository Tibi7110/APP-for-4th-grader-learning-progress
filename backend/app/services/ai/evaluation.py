"""Opt-in live comparison with synthetic, held-out educational cases only."""
import argparse
import json
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from .context_builder import build_context
from .prompts import DIRECTORY, PROMPT_VERSION
from .response_validator import validate_tutor_response
from .schemas import TutorResponse
from .service import invoke_task
from .usage_tracker import UsageTracker


def case_context(case):
    exercise = {
        "id": case["id"], "subject": case["subject"], "competency": case["competency"],
        "topic": case["competency"].rsplit(".", 1)[0], "difficulty": 2,
        "question": case["question"], "answer": case["expected_answer"],
        "answer_type": case.get("answer_type", "number" if case["subject"] == "math" else "short_text"),
        "validation_status": "verified",
    }
    attempt = {"answer": case["answer"], "reasoning": case["reasoning"],
               "local_correct": case["local_correct"], "attempt_number":1}
    return build_context({"exercise": exercise, "attempt":attempt})


def compare(models, variants, settings):
    dataset = json.loads((DIRECTORY / "evaluation.json").read_text(encoding="utf-8"))
    results = []
    with TemporaryDirectory(prefix="raisa-ai-evaluation-") as directory:
        for model in models:
            for variant in variants:
                tracker = UsageTracker(Path(directory) / f"usage-{len(results)}.sqlite")
                configuration = {**settings, "model": model, "prompt_variant": variant}
                cases = []
                for case in dataset["cases"]:
                    payload = case_context(case)
                    started = time.monotonic()
                    response, status = invoke_task("tutor", payload, TutorResponse, configuration, tracker)
                    validated = validate_tutor_response(response, payload) if response else None
                    correct_assessment = bool(validated) and (
                        (case["local_correct"] is True and validated["assessment"] == "correct") or
                        (case["local_correct"] is False and validated["assessment"] != "correct") or
                        case["local_correct"] is None
                    )
                    cases.append({
                        "case_id":case["id"], "status":status,
                        "schema_compliant":response is not None, "business_validation_passed":validated is not None,
                        "assessment_correct":correct_assessment,
                        "category_matches":bool(validated and validated["error_category"] == case["category"]),
                        "tentative_diagnosis":bool(validated and (
                            not case.get("requires_tentative_diagnosis") or validated["diagnosis_confidence"] != "high")),
                        "premature_reveal_flag":bool(response and response.reveal_solution),
                        "latency_seconds":round(time.monotonic()-started, 3),
                        "response":validated,
                        # Human judgment is intentionally left blank for the reviewer.
                        "human_grade_level_1_to_5":None, "human_romanian_1_to_5":None,
                        "human_helpfulness_1_to_5":None, "human_math_validity_1_to_5":None,
                    })
                metrics = ("schema_compliant", "business_validation_passed", "assessment_correct",
                           "category_matches", "tentative_diagnosis", "premature_reveal_flag")
                results.append({
                    "model":model, "variant":variant, "prompt_version":PROMPT_VERSION,
                    "dataset_version":dataset["version"], "usage":tracker.summary(),
                    "metrics":{metric:sum(bool(case[metric]) for case in cases)/len(cases) for metric in metrics},
                    "average_latency_seconds":sum(case["latency_seconds"] for case in cases)/len(cases),
                    "cases":cases,
                })
    return results


def main():
    parser = argparse.ArgumentParser(description="Compară modele/prompts pe exerciții sintetice verificate.")
    parser.add_argument("--models", nargs="+", required=True, help="Identificatori de modele, configurați la furnizor")
    parser.add_argument("--variants", nargs="+", choices=["zero_shot","few_shot"], default=["zero_shot","few_shot"])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input-price", type=float, default=0.0)
    parser.add_argument("--output-price", type=float, default=0.0)
    parser.add_argument("--budget", type=float, default=0.0)
    args = parser.parse_args()
    if not os.getenv("OPENAI_API_KEY"):
        parser.error("Configurează OPENAI_API_KEY în mediu pentru evaluarea live.")
    settings = {"enabled":True, "max_retries":0, "max_output_tokens":1800,
                "daily_request_limit":100, "budget":args.budget, "input_price_per_million":args.input_price,
                "output_price_per_million":args.output_price}
    result = compare(args.models, args.variants, settings)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
