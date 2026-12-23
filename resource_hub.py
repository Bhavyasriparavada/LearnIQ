"""Curated learning resources and performance-based recommendations."""

from collections import defaultdict
from typing import Any

RESOURCE_COLLECTION = [
    {
        "id": "c-loops-for-loops",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Loops",
        "topic_key": "Loops",
        "type": "Interactive tutorial",
        "difficulty": "Beginner",
        "title": "For loops in C",
        "description": "Learn the loop structure, iteration, and how to process array values with runnable examples.",
        "source": "learn-c.org",
        "url": "https://www.learn-c.org/en/For_loops",
        "relevance_tags": ["loops", "iteration", "arrays"],
    },
    {
        "id": "c-loops-while-loops",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Loops",
        "topic_key": "Loops",
        "type": "Interactive tutorial",
        "difficulty": "Beginner",
        "title": "While loops in C",
        "description": "Practice condition-controlled loops, break, and continue with interactive exercises.",
        "source": "learn-c.org",
        "url": "https://www.learn-c.org/en/While_loops",
        "relevance_tags": ["loops", "while", "break", "continue"],
    },
    {
        "id": "c-arrays",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Arrays",
        "topic_key": "Arrays",
        "type": "Interactive tutorial",
        "difficulty": "Beginner",
        "title": "Arrays in C",
        "description": "Explore indexed, same-type collections and practise reading and updating array elements.",
        "source": "learn-c.org",
        "url": "https://www.learn-c.org/en/Arrays",
        "relevance_tags": ["arrays", "indexing", "iteration"],
    },
    {
        "id": "c-functions",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Functions",
        "topic_key": "Functions",
        "type": "Interactive tutorial",
        "difficulty": "Beginner",
        "title": "Functions in C",
        "description": "Study function definitions, parameters, return values, declarations, and calls.",
        "source": "learn-c.org",
        "url": "https://www.learn-c.org/en/Functions",
        "relevance_tags": ["functions", "parameters", "return values"],
    },
    {
        "id": "c-pointers",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Pointers",
        "topic_key": "Pointers",
        "type": "Interactive tutorial",
        "difficulty": "Intermediate",
        "title": "Pointers in C",
        "description": "Build a mental model of addresses, pointer variables, dereferencing, and pointer-based access.",
        "source": "learn-c.org",
        "url": "https://www.learn-c.org/en/Pointers",
        "relevance_tags": ["pointers", "memory", "dereferencing"],
    },
    {
        "id": "java-classes-objects",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "OOP · Classes and objects",
        "topic_key": "Classes and Objects",
        "type": "Official guide",
        "difficulty": "Beginner",
        "title": "Classes and Objects",
        "description": "Learn how Java classes define fields, methods, and constructors, then create and use objects.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/java/javaOO/",
        "relevance_tags": ["oop", "classes", "objects", "constructors"],
    },
    {
        "id": "java-inheritance",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "Inheritance",
        "topic_key": "Inheritance",
        "type": "Official guide",
        "difficulty": "Intermediate",
        "title": "Inheritance",
        "description": "Understand superclasses, subclasses, inherited members, overriding, and the Java class hierarchy.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/java/IandI/subclasses.html",
        "relevance_tags": ["oop", "inheritance", "subclasses", "overriding"],
    },
    {
        "id": "java-polymorphism",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "Polymorphism",
        "topic_key": "Polymorphism",
        "type": "Official guide",
        "difficulty": "Intermediate",
        "title": "Polymorphism",
        "description": "See how overridden methods let related object types provide specialized behavior at runtime.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/java/IandI/polymorphism.html",
        "relevance_tags": ["oop", "polymorphism", "inheritance", "overriding"],
    },
    {
        "id": "java-exceptions",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "Exception handling",
        "topic_key": "Exception handling",
        "type": "Official guide",
        "difficulty": "Intermediate",
        "title": "Exceptions",
        "description": "Review exception fundamentals, try/catch/finally, throwing exceptions, and try-with-resources.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/essential/exceptions/",
        "relevance_tags": ["exceptions", "error handling", "try", "catch", "finally"],
    },
    {
        "id": "c-loops-language-reference",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Loops",
        "topic_key": "Loops",
        "type": "Language reference",
        "difficulty": "Advanced",
        "title": "C loop statements reference",
        "description": "A deeper technical reference for loop conditions, control flow, block scope, and loop behavior.",
        "source": "cppreference.com",
        "url": "https://en.cppreference.com/w/c/language/for",
        "relevance_tags": ["loops", "for", "control flow", "scope"],
    },
    {
        "id": "c-arrays-multidimensional",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Arrays",
        "topic_key": "Arrays",
        "type": "Interactive tutorial",
        "difficulty": "Intermediate",
        "title": "Multidimensional arrays in C",
        "description": "Extend array fundamentals to rows, columns, initialization, and nested indexing.",
        "source": "learn-c.org",
        "url": "https://www.learn-c.org/en/Multidimensional_Arrays",
        "relevance_tags": ["arrays", "multidimensional", "indexing"],
    },
    {
        "id": "c-arrays-language-reference",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Arrays",
        "topic_key": "Arrays",
        "type": "Language reference",
        "difficulty": "Advanced",
        "title": "C array declarations reference",
        "description": "Explore array declarations, variable-length arrays, array-to-pointer conversion, and multidimensional types.",
        "source": "cppreference.com",
        "url": "https://en.cppreference.com/w/c/language/array",
        "relevance_tags": ["arrays", "pointers", "declarations", "variable-length arrays"],
    },
    {
        "id": "c-functions-static",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Functions",
        "topic_key": "Functions",
        "type": "Interactive tutorial",
        "difficulty": "Intermediate",
        "title": "Static variables and functions in C",
        "description": "Build on function basics by exploring retained local state and file-scoped functions.",
        "source": "learn-c.org",
        "url": "https://www.learn-c.org/en/Static",
        "relevance_tags": ["functions", "static", "scope", "storage duration"],
    },
    {
        "id": "c-functions-pointer-reference",
        "subject_code": "c-fundamentals",
        "subject": "C Programming",
        "topic": "Functions",
        "topic_key": "Functions",
        "type": "Language reference",
        "difficulty": "Advanced",
        "title": "Function pointers in C",
        "description": "Study function pointer declarations, callbacks, and invoking functions through pointers.",
        "source": "cppreference.com",
        "url": "https://en.cppreference.com/w/c/language/pointer",
        "relevance_tags": ["functions", "function pointers", "callbacks", "pointers"],
    },
    {
        "id": "java-classes-more",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "OOP · Classes and objects",
        "topic_key": "Classes and Objects",
        "type": "Official guide",
        "difficulty": "Intermediate",
        "title": "More on Java classes",
        "description": "Go beyond the basics with object references, this, class versus instance members, and access control.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/java/javaOO/more.html",
        "relevance_tags": ["oop", "classes", "objects", "this", "access control"],
    },
    {
        "id": "java-inheritance-default-methods",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "Inheritance",
        "topic_key": "Inheritance",
        "type": "Official guide",
        "difficulty": "Advanced",
        "title": "Default methods and interface inheritance",
        "description": "Explore inherited interface behavior, overrides, and resolving competing default methods.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/java/IandI/defaultmethods.html",
        "relevance_tags": ["inheritance", "interfaces", "default methods", "overriding"],
    },
    {
        "id": "java-polymorphism-overriding",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "Polymorphism",
        "topic_key": "Polymorphism",
        "type": "Official guide",
        "difficulty": "Intermediate",
        "title": "Overriding and polymorphic behavior",
        "description": "Connect method overriding to runtime dispatch and behavior specialized by an object's type.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/java/IandI/override.html",
        "relevance_tags": ["polymorphism", "overriding", "runtime dispatch"],
    },
    {
        "id": "java-exceptions-throwing",
        "subject_code": "java-oop",
        "subject": "Java OOP",
        "topic": "Exception handling",
        "topic_key": "Exception handling",
        "type": "Official guide",
        "difficulty": "Advanced",
        "title": "Throwing and chaining exceptions",
        "description": "Study the throw statement, exception types, and links between related exceptions.",
        "source": "The Java Tutorials · Oracle",
        "url": "https://docs.oracle.com/javase/tutorial/essential/exceptions/throwing.html",
        "relevance_tags": ["exceptions", "throw", "exception hierarchy", "chained exceptions"],
    },
]


MINIMUM_ATTEMPTS_FOR_RECOMMENDATION = 2
MINIMUM_PRIOR_ATTEMPTS_FOR_COMPARISON = 2
_DIFFICULTY_RANK = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}
_SUBJECT_LABELS = {
    "c-fundamentals": "C",
    "java-oop": "Java",
}


def build_resource_recommendations(
    progress: dict[str, Any],
    subject_code: str,
    resource_collection: list[dict[str, Any]] = RESOURCE_COLLECTION,
) -> dict[str, Any]:
    """Recommend curated resources only for topics evidenced across quiz attempts."""
    topic_attempts: dict[str, set[str]] = defaultdict(set)
    for attempt in progress.get("history", []):
        attempt_id = str(attempt.get("id", ""))
        for topic_result in attempt.get("topics", []):
            if topic_result.get("total", 0) > 0:
                topic_attempts[topic_result["topic"]].add(attempt_id)

    performance_by_topic = {
        topic["topic"]: topic
        for topic in progress.get("topic_progress", [])
    }
    subject_resources = [
        resource for resource in resource_collection
        if resource.get("subject_code") == subject_code
    ]
    recommendations: list[dict[str, Any]] = []

    for topic_name, performance in performance_by_topic.items():
        attempts = len(topic_attempts.get(topic_name, set()))
        if attempts < MINIMUM_ATTEMPTS_FOR_RECOMMENDATION:
            continue

        percent = int(performance.get("percent") or 0)
        subject_label = _SUBJECT_LABELS.get(subject_code, "")
        if percent < 50:
            allowed_difficulties = {"Beginner"}
            reason = f"Recommended because you need more practice with {subject_label} {topic_name}.".strip()
        elif percent < 75:
            allowed_difficulties = {"Intermediate"}
            reason = f"Recommended because your understanding of {topic_name} is developing; this resource builds on your progress."
        else:
            allowed_difficulties = {"Intermediate", "Advanced"}
            reason = f"Recommended because you have demonstrated strong understanding of {topic_name}; this resource offers a deeper challenge."

        matching = [
            resource for resource in subject_resources
            if resource.get("topic_key") == topic_name
        ]
        eligible = [
            resource for resource in matching
            if resource.get("difficulty") in allowed_difficulties
        ]
        if not eligible and percent < 50 and matching:
            closest_rank = min(_DIFFICULTY_RANK.get(resource.get("difficulty"), 99) for resource in matching)
            eligible = [
                resource for resource in matching
                if _DIFFICULTY_RANK.get(resource.get("difficulty"), 99) == closest_rank
            ]
            reason += " No beginner resource is curated for this topic, so this is the closest available level."
        elif not eligible and percent >= 50:
            fallback_difficulties = {"Intermediate", "Advanced"}
            eligible = [
                resource for resource in matching
                if resource.get("difficulty") in fallback_difficulties
            ]
        eligible.sort(key=lambda resource: (
            -_DIFFICULTY_RANK.get(resource.get("difficulty"), -1) if percent >= 75
            else _DIFFICULTY_RANK.get(resource.get("difficulty"), -1),
            resource.get("title", ""),
        ))

        for resource in eligible[:2]:
            recommendations.append({
                **resource,
                "reason": reason,
                "topic_percent": percent,
                "topic_attempts": attempts,
                "performance_band": performance.get("band", ""),
            })

    recommendations.sort(key=lambda item: (
        0 if item["topic_percent"] < 50 else 1 if item["topic_percent"] < 75 else 2,
        item["topic_percent"],
        item["topic"],
    ))

    has_sufficient_topic_data = any(
        len(topic_attempts.get(topic_name, set())) >= MINIMUM_ATTEMPTS_FOR_RECOMMENDATION
        for topic_name in performance_by_topic
    )
    return {
        "items": recommendations,
        "has_sufficient_data": has_sufficient_topic_data,
        "minimum_attempts": MINIMUM_ATTEMPTS_FOR_RECOMMENDATION,
    }


def build_topic_practice_summary(
    history: list[dict[str, Any]],
    current_attempt: dict[str, Any],
    topic_name: str,
) -> dict[str, Any]:
    """Compare a topic's cumulative accuracy before and after a focused attempt.

    A comparison is only emitted after the topic has evidence from at least two
    distinct prior attempts. Scores are based on recorded correct/total counts.
    """
    previous_attempt_ids: set[str] = set()
    previous_correct = 0
    previous_total = 0
    for attempt in history:
        if attempt.get("id") == current_attempt.get("id"):
            continue
        topic_result = next((
            item for item in attempt.get("topics", [])
            if item.get("topic") == topic_name and item.get("total", 0) > 0
        ), None)
        if topic_result is None:
            continue
        previous_attempt_ids.add(str(attempt.get("id", "")))
        previous_correct += int(topic_result.get("correct", 0))
        previous_total += int(topic_result.get("total", 0))

    current_topic = next((
        item for item in current_attempt.get("topics", [])
        if item.get("topic") == topic_name and item.get("total", 0) > 0
    ), None)
    if current_topic is None:
        return {"has_comparison": False, "topic": topic_name}

    current_correct = int(current_topic.get("correct", 0))
    current_total = int(current_topic.get("total", 0))
    enough_history = (
        len(previous_attempt_ids) >= MINIMUM_PRIOR_ATTEMPTS_FOR_COMPARISON
        and previous_total > 0
    )
    current_percent = round((previous_correct + current_correct) * 100 / (previous_total + current_total))
    summary: dict[str, Any] = {
        "has_comparison": enough_history,
        "topic": topic_name,
        "current_correct": previous_correct + current_correct,
        "current_total": previous_total + current_total,
        "current_percent": current_percent,
        "practice_correct": current_correct,
        "practice_total": current_total,
    }
    if not enough_history:
        return summary

    previous_percent = round(previous_correct * 100 / previous_total)
    change = current_percent - previous_percent
    summary.update({
        "previous_correct": previous_correct,
        "previous_total": previous_total,
        "previous_percent": previous_percent,
        "change": change,
        "status": "improved" if change > 0 else "lower" if change < 0 else "unchanged",
    })
    return summary