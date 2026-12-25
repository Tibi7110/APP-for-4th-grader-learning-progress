"""Strict, bounded schemas for provider outputs and local validation."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Assessment = Literal["correct", "incorrect", "partial", "ambiguous", "invalid_reasoning"]
ErrorCategory = Literal[
    "none", "calculation", "incorrect_operation", "order_of_operations",
    "fraction_misconception", "misread_question", "incorrect_method",
    "incomplete_reasoning", "invalid_reasoning", "ambiguous_answer",
    "vocabulary", "grammar", "subject_predicate", "orthography",
    "reading_comprehension", "partial_answer", "composition_requirements",
    "measurement_unit", "place_value", "unknown",
]
NextAction = Literal[
    "retry", "ask_clarifying_question", "show_hint",
    "show_alternative_explanation", "show_worked_solution",
    "easier_prerequisite", "equivalent_question", "next_question",
    "recommend_theory", "flag_question_for_review",
]
ShortText = Annotated[str, Field(min_length=1, max_length=400)]
LongText = Annotated[str, Field(min_length=1, max_length=1000)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class VisualAid(StrictModel):
    type: Literal["bar_model", "number_line", "fraction_diagram", "table"]
    total: Annotated[int, Field(ge=0, le=1_000_000)] | None
    parts: Annotated[int, Field(ge=1, le=24)] | None
    highlighted_parts: Annotated[int, Field(ge=0, le=24)] | None
    values: Annotated[list[Annotated[int, Field(ge=0, le=1_000_000)]], Field(max_length=16)]
    labels: Annotated[list[Annotated[str, Field(max_length=60)]], Field(max_length=16)]


class TutorResponse(StrictModel):
    assessment: Assessment
    error_category: ErrorCategory
    diagnosis_confidence: Literal["low", "medium", "high"]
    diagnosis: ShortText
    feedback: LongText
    hint: ShortText | None
    explanation_steps: Annotated[list[ShortText], Field(max_length=8)]
    clarifying_question: ShortText | None
    reveal_solution: bool
    visual_aid: VisualAid | None
    affected_competencies: Annotated[list[Annotated[str, Field(max_length=120)]], Field(max_length=8)]
    recommended_next_action: NextAction
    question_issue_detected: bool


class MistakeAnalysis(StrictModel):
    assessment: Assessment
    error_category: ErrorCategory
    confidence: Literal["low", "medium", "high"]
    evidence: ShortText
    clarification: ShortText | None


class ExplanationResponse(StrictModel):
    explanation: LongText
    steps: Annotated[list[ShortText], Field(max_length=8)]
    visual_aid: VisualAid | None


class HintResponse(StrictModel):
    hint: ShortText
    clarifying_question: ShortText | None


class CriterionScore(StrictModel):
    criterion_id: Annotated[str, Field(max_length=100)]
    awarded: Annotated[float, Field(ge=0, le=100)]
    evidence: ShortText


class GradeResponse(StrictModel):
    criteria: Annotated[list[CriterionScore], Field(min_length=1, max_length=12)]
    feedback: LongText
    assessment: Assessment
    confidence: Literal["low", "medium", "high"]
    requires_adult_review: bool


class NormalizedNumber(StrictModel):
    value: Annotated[str, Field(max_length=40)] | None


class OCRResponse(StrictModel):
    text: Annotated[str, Field(max_length=6000)]
    final_answer: Annotated[str, Field(max_length=6000)] | None
    unclear: bool


class QuestionParameters(StrictModel):
    # The model only proposes bounded parameters. The backend constructs and
    # verifies the actual statement, expected answer and solution.
    a: Annotated[int, Field(ge=1, le=10_000)]
    b: Annotated[int, Field(ge=1, le=1000)]
    c: Annotated[int, Field(ge=1, le=100)]
    context: Literal["books", "fruit", "pencils", "tiles", "plain"]


class QuestionReview(StrictModel):
    issue_detected: bool
    category: Literal["none", "calculation", "ambiguity", "method", "curriculum", "wording", "other"]
    explanation: ShortText


class ConnectionResponse(StrictModel):
    available: bool
    message: Annotated[str, Field(max_length=100)]
