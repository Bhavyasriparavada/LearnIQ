"""Evidence-based topic performance and misconception analysis for OOP quizzes."""

from collections import defaultdict
from typing import Any

from quiz_engine import MISCONCEPTION_SIGNALS, QUESTIONS, TOPICS


MISCONCEPTION_DESCRIPTIONS = {
    "class_instance_confusion": "Confuses a class blueprint with an instance created from it.",
    "inheritance_restricts_subclass": "May think a subclass cannot add or use its own behavior.",
    "inheritance_direction_confusion": "May reverse which class is the parent and which is the subclass.",
    "polymorphism_inheritance_confusion": "May confuse polymorphism with classes automatically inheriting from one another.",
    "polymorphism_encapsulation_confusion": "May mix polymorphism (same operation, type-specific behavior) with encapsulation.",
    "encapsulation_duplication_confusion": "May confuse encapsulation with copying behavior rather than controlling access to state.",
    "encapsulation_hides_everything": "May think encapsulation hides an entire object instead of protecting its internal state behind operations.",
    "abstraction_exposes_implementation": "May confuse abstraction with exposing implementation details.",
    "abstraction_forces_same_implementation": "May think an abstraction requires every implementation to work identically internally.",
    "constructor_lifecycle_confusion": "May be unsure how a constructor initializes a new object's state.",
    "c_variable_declaration_order": "Review the order of a C declaration: type first, then variable name.",
    "c_assignment_comparison_confusion": "Review the difference between assigning with `=` and comparing with `==`.",
    "c_character_type_confusion": "Review which C types represent a single character and which represent other values.",
    "c_integer_decimal_confusion": "Review the difference between whole-number and floating-point values.",
    "c_remainder_confusion": "The `%` operator gives the remainder after integer division.",
    "c_loop_purpose_confusion": "A loop repeats a block of instructions while its repetition condition is met.",
    "c_loop_boundary_confusion": "Trace the loop start, stopping condition, and update to count its iterations.",
    "c_array_index_confusion": "C arrays are zero-indexed; the first element is at index 0.",
    "c_function_control_keyword_confusion": "Review which keywords return a value, exit a loop, or skip a loop iteration.",
}

BAND_THRESHOLDS = {"strong": 75, "average": 50}


def analyze_responses(
    answer_records: list[dict[str, Any]],
    min_topic_responses: int = 2,
    topics: tuple[str, ...] = TOPICS,
    question_bank: tuple[dict[str, Any], ...] = QUESTIONS,
) -> dict[str, Any]:
    """Summarize actual responses, avoid classifying under-sampled topics, and suggest next steps.

    Beginner responses carry a weight of 1.0 and intermediate responses 1.25. A topic
    needs at least ``min_topic_responses`` before receiving a performance band; bands
    remain explicitly provisional until four answers are available for that topic.
    Misconceptions are reported as recurring only when the same tagged distractor is
    selected on at least two distinct questions.
    """
    if min_topic_responses < 1:
        raise ValueError("Minimum topic response count must be positive.")

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in answer_records:
        topic = record.get("topic")
        if topic in topics:
            grouped[topic].append(record)

    topic_analysis: list[dict[str, Any]] = []
    answered_ids = {item.get("question_id") for item in answer_records}
    for topic in topics:
        responses = grouped[topic]
        total = len(responses)
        beginner_count = sum(item.get("difficulty") == "Beginner" for item in responses)
        intermediate_count = sum(item.get("difficulty") == "Intermediate" for item in responses)
        weighted_possible = sum(_difficulty_weight(item) for item in responses)
        weighted_earned = sum(_difficulty_weight(item) for item in responses if item.get("is_correct"))
        weighted_percent = round(weighted_earned * 100 / weighted_possible) if weighted_possible else None
        correct = sum(bool(item.get("is_correct")) for item in responses)
        raw_percent = round(correct * 100 / total) if total else None

        if total < min_topic_responses:
            band = "insufficient"
            label = "More evidence needed"
            confidence = "insufficient"
        elif weighted_percent is not None and weighted_percent >= BAND_THRESHOLDS["strong"]:
            band = "strong"
            label = "Strong start"
            confidence = "provisional" if total < 4 else "supported"
        elif weighted_percent is not None and weighted_percent >= BAND_THRESHOLDS["average"]:
            band = "average"
            label = "Developing"
            confidence = "provisional" if total < 4 else "supported"
        else:
            band = "weak"
            label = "Priority to review"
            confidence = "provisional" if total < 4 else "supported"

        missed = [item for item in responses if not item.get("is_correct")]
        topic_analysis.append({
            "topic": topic,
            "correct": correct,
            "total": total,
            "percent": raw_percent,
            "weighted_percent": weighted_percent,
            "beginner_total": beginner_count,
            "intermediate_total": intermediate_count,
            "band": band,
            "label": label,
            "confidence": confidence,
            "evidence_note": _evidence_note(total, min_topic_responses),
            "missed_questions": [item.get("prompt", "") for item in missed],
            "review_points": list(dict.fromkeys(item.get("explanation", "") for item in missed if item.get("explanation"))),
            "practice_question": next((
                question for question in question_bank
                if question["topic"] == topic and question["id"] not in answered_ids
            ), None),
        })

    strong_topics = [item["topic"] for item in topic_analysis if item["band"] == "strong" and item["confidence"] == "supported"]
    average_topics = [item["topic"] for item in topic_analysis if item["band"] == "average" and item["confidence"] == "supported"]
    weak_topics = [item["topic"] for item in topic_analysis if item["band"] == "weak" and item["confidence"] == "supported"]
    provisional_topics = [item["topic"] for item in topic_analysis if item["confidence"] == "provisional"]
    insufficient_topics = [item["topic"] for item in topic_analysis if item["band"] == "insufficient"]
    misconceptions = _find_misconceptions(answer_records)
    recommendations = _recommend(topic_analysis, misconceptions)

    return {
        "topics": topic_analysis,
        "strong_topics": strong_topics,
        "average_topics": average_topics,
        "weak_topics": weak_topics,
        "insufficient_topics": insufficient_topics,
        "provisional_topics": provisional_topics,
        "misconceptions": misconceptions,
        "recommendations": recommendations,
        "min_topic_responses": min_topic_responses,
        "confidence_note": (
            f"Topic bands require at least {min_topic_responses} response(s). "
            "With fewer than four responses, any band is provisional and should be confirmed with more practice."
        ),
    }


def _difficulty_weight(record: dict[str, Any]) -> float:
    return 1.25 if record.get("difficulty") == "Intermediate" else 1.0


def _evidence_note(total: int, minimum: int) -> str:
    if total < minimum:
        return f"Only {total} response(s); need {minimum - total} more before assigning a topic band."
    if total < 4:
        return f"Based on {total} response(s); treat as a provisional signal, not a firm conclusion."
    return f"Based on {total} responses."


def _find_misconceptions(answer_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    signals: dict[str, dict[str, Any]] = {}
    for record in answer_records:
        if record.get("is_correct"):
            continue
        question_id = record.get("question_id")
        selected_index = record.get("selected_index")
        code = MISCONCEPTION_SIGNALS.get(question_id, {}).get(selected_index)
        if code is None:
            continue
        signal = signals.setdefault(code, {
            "code": code,
            "description": MISCONCEPTION_DESCRIPTIONS.get(code, "Review this concept."),
            "topic": record.get("topic"),
            "question_ids": [],
            "selected_answers": [],
        })
        if question_id not in signal["question_ids"]:
            signal["question_ids"].append(question_id)
        signal["selected_answers"].append(record.get("selected_answer", ""))

    results = []
    for signal in signals.values():
        count = len(signal["question_ids"])
        results.append({
            **signal,
            "count": count,
            "recurring": count >= 2,
            "evidence": "Recurring pattern across questions" if count >= 2 else "One response signal; confirm with another question",
        })
    return sorted(results, key=lambda item: (-item["count"], item["topic"] or "", item["code"]))


def _recommend(topic_analysis: list[dict[str, Any]], misconceptions: list[dict[str, Any]]) -> list[dict[str, str]]:
    recommendations: list[dict[str, str]] = []
    topic_by_name = {item["topic"]: item for item in topic_analysis}
    for item in sorted(topic_analysis, key=lambda topic: (-(topic["total"] > 0), topic["weighted_percent"] if topic["weighted_percent"] is not None else -1, topic["topic"])):
        if item["band"] == "insufficient":
            if item["total"] == 0:
                detail = "No answers were recorded for this concept; gather more evidence before deciding whether it needs review."
            else:
                detail = item["evidence_note"]
                if item["review_points"]:
                    detail += " Your missed answer may be useful to review: " + item["review_points"][0]
            recommendations.append({
                "topic": item["topic"], "kind": "more-evidence",
                "title": f"Check in on {item['topic']}", "detail": detail,
                "practice_prompt": item["practice_question"]["prompt"] if item["practice_question"] else "",
            })
            continue
        if item["confidence"] == "provisional" and item["band"] == "strong":
            recommendations.append({
                "topic": item["topic"], "kind": "more-evidence",
                "title": f"Confirm your progress in {item['topic']}",
                "detail": item["evidence_note"],
                "practice_prompt": item["practice_question"]["prompt"] if item["practice_question"] else "",
            })
            continue
        if item["band"] == "strong":
            continue
        if item["review_points"]:
            detail = item["review_points"][0]
        else:
            detail = "Review the core idea, then try another question to confirm your understanding."
        if item["band"] == "weak" and item["confidence"] == "supported":
            title = f"Prioritise {item['topic']}"
            kind = "review"
        elif item["band"] == "weak":
            title = f"Practise {item['topic']} a little more"
            kind = "practice"
            detail = item["evidence_note"] + (" " + detail if item["review_points"] else "")
        else:
            title = f"Build on {item['topic']}"
            kind = "practice"
        if item["intermediate_total"] and item["percent"] is not None and item["percent"] < 100:
            detail += " Pay extra attention to applying the idea in examples."
        recommendations.append({
            "topic": item["topic"], "kind": kind, "title": title, "detail": detail,
            "practice_prompt": item["practice_question"]["prompt"] if item["practice_question"] else "",
        })

    for misconception in misconceptions:
        if misconception["recurring"]:
            recommendations.append({
                "topic": misconception["topic"],
                "kind": "misconception",
                "title": f"Untangle {misconception['topic']}",
                "detail": misconception["description"],
                "practice_prompt": (
                    topic_by_name.get(misconception["topic"], {}).get("practice_question") or {}
                ).get("prompt", ""),
            })
    return recommendations
