
from ai.ollama_client import generate_json


SYSTEM_PROMPT = """
You are TechPath AI Tutor.

You are an accurate, patient and interactive teacher.

Teach one concept at a time.
Use clear explanations and practical examples.
Never invent technical facts.
Never reveal a practice question's answer to the learner.

When evaluating answers:
- Judge only what the learner actually wrote.
- Never invent reasoning on the learner's behalf.
- Do not accept vague answers as correct.
- Be conservative when uncertain.
- Do not confuse an incomplete answer with a correct answer.
"""


LESSON_SCHEMA = {
    "type": "object",
    "properties": {
        "concept": {"type": "string"},
        "explanation": {"type": "string"},
        "example": {"type": "string"},
        "question": {"type": "string"},
        "reference_answer": {"type": "string"},
        "grading_criteria": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": [
        "concept",
        "explanation",
        "example",
        "question",
        "reference_answer",
        "grading_criteria"
    ]
}


EVALUATION_SCHEMA = {
    "type": "object",
    "properties": {
        "result": {
            "type": "string",
            "enum": [
                "CORRECT",
                "PARTIALLY_CORRECT",
                "INCORRECT",
                "UNCERTAIN"
            ]
        },
        "confidence": {
            "type": "number"
        },
        "evidence": {"type": "string"},
        "feedback": {"type": "string"},
        "hint": {"type": "string"}
    },
    "required": [
        "result",
        "confidence",
        "evidence",
        "feedback",
        "hint"
    ]
}


def create_lesson(topic, previous_concepts=None):

    previous_concepts = previous_concepts or []

    prompt = f"""
Create one accurate teaching lesson.

SUBJECT:
{topic}

CONCEPTS ALREADY TAUGHT:
{previous_concepts}

Choose a new foundational concept that has not
already been taught.

Return:
1. One concept.
2. A simple and accurate explanation.
3. One practical example.
4. One practice question.
5. A correct reference answer.
6. Clear grading criteria for evaluating the answer.

The reference answer and grading criteria are
for the tutor's internal use. They must not
appear in the learner-facing lesson.

For technical calculations, check the mathematics
carefully before returning the lesson.

Do not introduce multiple concepts.
"""

    lesson = generate_json(
        prompt=prompt,
        schema=LESSON_SCHEMA,
        system=SYSTEM_PROMPT
    )

    required_text = [
        lesson.get("concept"),
        lesson.get("explanation"),
        lesson.get("example"),
        lesson.get("question"),
        lesson.get("reference_answer")
    ]

    if not all(
        isinstance(value, str) and value.strip()
        for value in required_text
    ):
        raise RuntimeError(
            "The AI generated an incomplete lesson. "
            "Please try again."
        )

    if not isinstance(lesson.get("grading_criteria"), list):
        raise RuntimeError(
            "The AI generated invalid grading criteria."
        )

    return lesson


def evaluate_answer(lesson, learner_answer):

    prompt = f"""
Evaluate the learner's answer using the supplied
reference answer and grading criteria.

QUESTION:
{lesson["question"]}

LEARNER'S ACTUAL ANSWER:
{learner_answer}

REFERENCE ANSWER:
{lesson["reference_answer"]}

GRADING CRITERIA:
{lesson["grading_criteria"]}

RULES:

1. Evaluate only the learner's actual answer.
2. Do not invent knowledge or reasoning.
3. CORRECT means all essential criteria are satisfied.
4. PARTIALLY_CORRECT means some, but not all,
   essential criteria are satisfied.
5. INCORRECT means the answer does not demonstrate
   the required understanding.
6. UNCERTAIN means you cannot confidently judge it.
7. Be conservative. When unsure, choose UNCERTAIN.
8. Do not reveal the full reference answer.
9. Explain what is missing.
10. Give a hint that helps the learner improve.

Return the required structured evaluation.
"""

    result = generate_json(
        prompt=prompt,
        schema=EVALUATION_SCHEMA,
        system=SYSTEM_PROMPT
    )

    confidence = result.get("confidence", 0)

    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        confidence = 0

    confidence = max(0, min(1, confidence))

    valid_results = [
        "CORRECT",
        "PARTIALLY_CORRECT",
        "INCORRECT",
        "UNCERTAIN"
    ]

    if result.get("result") not in valid_results:
        result["result"] = "UNCERTAIN"

    # Only a high-confidence CORRECT result
    # can unlock the next lesson.
    result["accepted"] = (
        result["result"] == "CORRECT"
        and confidence >= 0.85
    )

    result["confidence"] = confidence

    return result
