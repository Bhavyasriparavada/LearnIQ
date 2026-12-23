"""Explainable next-question selection for LearnIQ's OOP practice sessions."""

from collections import defaultdict
from typing import Any

from analysis_engine import analyze_responses
from quiz_engine import QUESTIONS, TOPICS

DEFAULT_SESSION_SIZE = 8
HISTORY_WINDOW = 3


def choose_adaptive_questions(
    history: list[dict[str, Any]],
    already_answered: set[str] | None = None,
    session_size: int = DEFAULT_SESSION_SIZE,
) -> dict[str, Any]:
    """Select unseen questions, prioritizing lower-performing topics and suitable difficulty.

    ``history`` is newest-first and contains completed quiz result dictionaries. Topic
    evidence is blended across the most recent three attempts; weak topics receive more
    slots, developing topics receive practice, and strong topics receive stretch items.
    Questions already seen in the supplied history are held back unless that topic has
    run out of unseen questions. A question can never repeat inside the returned set.
    """
    if session_size < 1:
        raise ValueError("Session size must be at least one question.")

    recent_history = history[:HISTORY_WINDOW]
    recent_records = [answer for result in recent_history for answer in result.get("answers", [])]
    analysis = analyze_responses(recent_records)
    answered_ids = set(already_answered or ())
    for result in history:
        answered_ids.update(answer.get("question_id") for answer in result.get("answers", []))
    answered_ids.discard(None)

    questions_by_topic: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for question in QUESTIONS:
        questions_by_topic[question["topic"]].append(question)

    topic_reports = {topic["topic"]: topic for topic in analysis["topics"]}
    difficulty_scores = _difficulty_scores(recent_records)
    available: dict[str, list[dict[str, Any]]] = {}
    reasons: dict[str, str] = {}
    topic_weights: dict[str, float] = {}
    for topic in TOPICS:
        report = topic_reports[topic]
        unseen = [question for question in questions_by_topic[topic] if question["id"] not in answered_ids]
        pool = unseen or list(questions_by_topic[topic])
        desired = _difficulty_targets(report, difficulty_scores.get(topic, {}))
        ranked = sorted(pool, key=lambda question: (desired.index(question["difficulty"]) if question["difficulty"] in desired else len(desired), question["id"]))
        available[topic] = ranked
        topic_weights[topic] = _topic_priority(report, analysis["misconceptions"])
        reasons[topic] = _selection_reason(report, desired, bool(unseen))

    selected: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    selected_by_topic: dict[str, int] = defaultdict(int)
    for _ in range(session_size):
        eligible_topics = [topic for topic in TOPICS if any(question["id"] not in selected_ids for question in available[topic])]
        if not eligible_topics:
            break
        topic = max(eligible_topics, key=lambda candidate: (topic_weights[candidate] / (1 + selected_by_topic[candidate]), -TOPICS.index(candidate)))
        question = next(question for question in available[topic] if question["id"] not in selected_ids)
        selected_ids.add(question["id"])
        selected_by_topic[topic] += 1
        selected.append({**question, "selection_reason": reasons[topic]})

    # If requested size exceeds unseen capacity, fill remaining places with questions
    # not repeated in this session. Reuse is permitted only after the unseen bank is exhausted.
    if len(selected) < session_size:
        remaining = [question for question in QUESTIONS if question["id"] not in selected_ids]
        for question in remaining:
            if len(selected) >= session_size:
                break
            selected_ids.add(question["id"])
            selected.append({**question, "selection_reason": "This concept is included to keep a balanced practice mix."})

    return {
        "questions": selected,
        "topic_counts": dict(selected_by_topic),
        "analysis": analysis,
        "history_attempts_used": len(recent_history),
        "history_attempt_count": len(history),
        "selection_summary": _selection_summary(analysis, selected_by_topic, len(recent_history)),
        "reused_question_ids": sorted(question["id"] for question in selected if question["id"] in answered_ids),
    }


def _difficulty_scores(records: list[dict[str, Any]]) -> dict[str, dict[str, tuple[int, int]]]:
    totals: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for record in records:
        topic = record.get("topic")
        difficulty = record.get("difficulty")
        if topic in TOPICS and difficulty in {"Beginner", "Intermediate", "Advanced"}:
            totals[topic][difficulty][1] += 1
            totals[topic][difficulty][0] += int(bool(record.get("is_correct")))
    return {
        topic: {difficulty: (scores[0], scores[1]) for difficulty, scores in levels.items()}
        for topic, levels in totals.items()
    }


def _difficulty_targets(report: dict[str, Any], scores: dict[str, tuple[int, int]]) -> list[str]:
    band = report["band"]
    weighted_percent = report["weighted_percent"]
    beginner = scores.get("Beginner", (0, 0))
    intermediate = scores.get("Intermediate", (0, 0))
    beginner_percent = beginner[0] * 100 / beginner[1] if beginner[1] else None
    intermediate_percent = intermediate[0] * 100 / intermediate[1] if intermediate[1] else None

    if band == "insufficient":
        return ["Beginner", "Intermediate", "Advanced"]
    if band == "weak":
        # If beginner responses show recovery, reintroduce intermediate examples.
        if beginner_percent is not None and beginner_percent >= 75:
            return ["Intermediate", "Beginner", "Advanced"]
        return ["Beginner", "Intermediate", "Advanced"]
    if band == "average":
        if intermediate_percent is not None and intermediate_percent < 50:
            return ["Beginner", "Intermediate", "Advanced"]
        return ["Intermediate", "Beginner", "Advanced"]
    if weighted_percent is not None and weighted_percent >= 90 and intermediate_percent is not None and intermediate_percent >= 75:
        return ["Advanced", "Intermediate", "Beginner"]
    return ["Intermediate", "Advanced", "Beginner"]


def _topic_priority(report: dict[str, Any], misconceptions: list[dict[str, Any]]) -> float:
    base = {"weak": 4.0, "average": 2.3, "strong": 1.0, "insufficient": 2.0}[report["band"]]
    recurring_for_topic = sum(1 for signal in misconceptions if signal["topic"] == report["topic"] and signal["recurring"])
    return base + min(recurring_for_topic * 1.25, 2.5)


def _selection_reason(report: dict[str, Any], desired: list[str], has_unseen: bool) -> str:
    if not has_unseen:
        return f"Previously seen questions are exhausted for {report['topic']}; this is a spaced review."
    if report["band"] == "insufficient":
        return f"We need a little more evidence for {report['topic']}, so this question starts with a foundational check."
    if report["band"] == "weak":
        return f"Your recent answers suggest {report['topic']} needs support, so we selected a {desired[0].lower()} practice question."
    if report["band"] == "average":
        return f"Your {report['topic']} results are developing, so this question adds practice at a steady challenge."
    return f"Your recent {report['topic']} results are strong, so this question helps extend your learning."


def _selection_summary(analysis: dict[str, Any], selected_by_topic: dict[str, int], attempts: int) -> str:
    if attempts == 0:
        return "This first practice set starts with a balanced mix of foundational and intermediate questions. Your answers will guide the next set."
    counts = [f"{topic} ({count})" for topic, count in selected_by_topic.items() if count and topic in analysis["weak_topics"]]
    if counts:
        return "More questions are directed to topics that need practice: " + ", ".join(counts) + ". Stronger areas still receive a smaller number of stretch or review questions."
    developing = [topic for topic in analysis["average_topics"]]
    if developing:
        return "Your recent answers are mostly developing or strong, so this set balances focused practice with a few harder stretch questions."
    return "The available topic history is limited, so this set uses a balanced foundation-first mix while gathering more evidence."
