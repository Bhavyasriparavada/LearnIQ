"""Personalized, explainable study paths derived from LearnIQ quiz history."""

from typing import Any

from analysis_engine import analyze_responses
from quiz_engine import TOPICS

TOPIC_GUIDES = {
    "Classes and Objects": {
        "concept": "Classes, objects, and instance state",
        "explanation": "A class describes a type; each object is an instance with its own non-static state and access to the class's behavior.",
        "activity": "Review a small class, then identify which values belong to each object.",
    },
    "Inheritance": {
        "concept": "Inheritance and method overriding",
        "explanation": "A subclass extends a superclass. An override supplies specialized behavior while keeping the parent contract usable.",
        "activity": "Trace a parent/subclass relationship and identify one inherited and one overridden method.",
    },
    "Polymorphism": {
        "concept": "Polymorphism and dynamic dispatch",
        "explanation": "A shared parent type or interface can refer to different objects; an overridden instance method runs according to the object's runtime type.",
        "activity": "Predict which implementation runs when a parent reference points to a subclass object.",
    },
    "Encapsulation": {
        "concept": "Encapsulation and protected state",
        "explanation": "Encapsulation keeps state and its operations together, then controls changes through methods that preserve valid object state.",
        "activity": "Review a private field and explain how a method can safely validate updates to it.",
    },
    "Abstraction": {
        "concept": "Abstraction and interfaces",
        "explanation": "An abstraction exposes the operations callers need while leaving implementation details inside interchangeable concrete classes.",
        "activity": "Compare an interface's contract with two possible implementations of that contract.",
    },
    "Constructors": {
        "concept": "Constructors and object initialization",
        "explanation": "A constructor runs when an object is created and establishes its initial state; a subclass can call a superclass constructor with `super(...)`.",
        "activity": "Trace the constructor arguments and the order in which a new object's fields are initialized.",
    },
}


def build_learning_path(
    history: list[dict[str, Any]],
    completed_task_ids: set[str] | None = None,
    practice_questions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return topic bands, personalized activities, and completion progress.

    Recent attempts are combined so recommendations respond to the learner's actual
    topic results. Topics with insufficient evidence are presented as check-ins rather
    than being labelled weak. Activity IDs are stable so completion survives refreshes.
    """
    recent_history = history[:3]
    records = [answer for result in recent_history for answer in result.get("answers", [])]
    analysis = analyze_responses(records)
    completed = set(completed_task_ids or ())
    cycle_id = "baseline"
    question_pool = practice_questions or []
    question_by_topic: dict[str, list[dict[str, Any]]] = {topic: [] for topic in TOPICS}
    for question in question_pool:
        if question.get("topic") in question_by_topic:
            question_by_topic[question["topic"]].append(question)

    reports = {item["topic"]: item for item in analysis["topics"]}
    ordered_topics = sorted(
        TOPICS,
        key=lambda topic: (
            {"weak": 0, "average": 1, "insufficient": 2, "strong": 3}[reports[topic]["band"]],
            reports[topic]["weighted_percent"] if reports[topic]["weighted_percent"] is not None else -1,
            TOPICS.index(topic),
        ),
    )
    # With no evidence, follow Java OOP prerequisites rather than claiming a weakness.
    if not records:
        ordered_topics = list(TOPICS)

    topic_cards = []
    for topic in ordered_topics:
        report = reports[topic]
        guide = TOPIC_GUIDES[topic]
        if report["band"] == "insufficient":
            status_label = "Baseline needed"
            recommendation = "Take a few questions to establish a reliable starting point."
        elif report["band"] == "weak":
            status_label = "Priority review"
            recommendation = "Start with the foundation, then practise applying the concept."
        elif report["band"] == "average":
            status_label = "Developing"
            recommendation = "Revisit the key idea and build fluency with targeted practice."
        else:
            status_label = "Strong"
            recommendation = "Keep this skill active with an occasional stretch question."
        topic_cards.append({
            **report,
            "status_label": status_label,
            "concept": guide["concept"],
            "explanation": guide["explanation"],
            "recommendation": recommendation,
        })

    focus_topics = [topic for topic in ordered_topics if reports[topic]["band"] in {"weak", "average"}]
    if not focus_topics:
        focus_topics = [topic for topic in ordered_topics if reports[topic]["band"] == "insufficient"]
    if not focus_topics:
        focus_topics = ordered_topics[:2]
    first_topic = focus_topics[0]
    second_topic = focus_topics[1] if len(focus_topics) > 1 else next(
        (topic for topic in ordered_topics if topic != first_topic), first_topic
    )

    steps: list[dict[str, Any]] = []
    if not history:
        steps.append(_activity(f"{cycle_id}:diagnostic:first-check", "Take your Java OOP diagnostic", "diagnostic", None,
                               "A balanced check-in gives the system evidence for your personal study path.", completed))
    steps.extend([
        _activity(f"{cycle_id}:review:{first_topic}", f"Revise {first_topic}", "review", first_topic,
                  TOPIC_GUIDES[first_topic]["activity"], completed),
        _activity(f"{cycle_id}:concept:{first_topic}", f"Study {TOPIC_GUIDES[first_topic]['concept']}", "concept", first_topic,
                  TOPIC_GUIDES[first_topic]["explanation"], completed),
        _activity(f"{cycle_id}:practice:{first_topic}", f"Practise {first_topic} questions", "practice", first_topic,
                  "Try these questions selected from your adaptive practice set.", completed,
                  question_by_topic[first_topic]),
    ])
    if second_topic != first_topic:
        steps.append(_activity(f"{cycle_id}:practice:{second_topic}", f"Build on {second_topic}", "practice", second_topic,
                               "Move to this next concept after the first review steps.", completed,
                               question_by_topic[second_topic]))
    steps.append(_activity(f"{cycle_id}:reassess:adaptive", "Attempt an adaptive quiz and reassess", "adaptive", None,
                           "Your next answers update topic priorities, difficulty, and this learning path.", completed))

    finished = sum(step["completed"] for step in steps)
    return {
        "has_history": bool(history),
        "attempts_used": len(recent_history),
        "topics": topic_cards,
        "weak_topics": analysis["weak_topics"],
        "average_topics": analysis["average_topics"],
        "strong_topics": analysis["strong_topics"],
        "insufficient_topics": analysis["insufficient_topics"],
        "recommended_topics": [card for card in topic_cards if card["band"] in {"weak", "average"}],
        "steps": steps,
        "completed_count": finished,
        "pending_count": len(steps) - finished,
        "progress_percent": round(finished * 100 / len(steps)) if steps else 0,
        "confidence_note": analysis["confidence_note"],
        "selection_summary": "Your path is based on your recent quiz answers." if history else "Start with the diagnostic; your results will personalize the next steps.",
    }


def _activity(
    task_id: str,
    title: str,
    kind: str,
    topic: str | None,
    description: str,
    completed: set[str],
    practice_questions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "id": task_id,
        "title": title,
        "kind": kind,
        "topic": topic,
        "description": description,
        "completed": task_id in completed,
        "practice_questions": [
            {"id": question["id"], "prompt": question["prompt"], "difficulty": question["difficulty"]}
            for question in (practice_questions or [])[:2]
        ],
    }
