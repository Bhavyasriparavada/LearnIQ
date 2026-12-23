import hmac
import json
import os
import secrets

from flask import Flask, abort, redirect, render_template, request, session, url_for

from adaptive_engine import choose_adaptive_questions
from analysis_engine import analyze_responses
from learning_path_engine import build_learning_path
from database import get_dashboard_progress
from quiz_engine import (
    C_DIAGNOSTIC_QUESTION_IDS,
    C_QUESTIONS,
    C_TOPICS,
    LEARNING_TIPS,
    DIAGNOSTIC_QUESTION_IDS,
    QUESTIONS,
    TOPICS,
    adapt_question_order,
    evaluate_submission,
    init_results_database,
    load_completed_learning_tasks,
    load_result,
    load_student_history,
    mark_learning_task_complete,
    new_quiz_order,
    public_question,
    resolve_question,
    save_result,
)
from resource_hub import (
    RESOURCE_COLLECTION,
    build_resource_recommendations,
    build_topic_practice_summary,
)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or "learniq-local-development-secret"
app.config["QUIZ_DATABASE"] = os.path.join(app.instance_path, "learniq.sqlite3")
init_results_database(app.config["QUIZ_DATABASE"])


def _learning_path_data(student_name: str):
    history = load_student_history(
        app.config["QUIZ_DATABASE"], student_name,
        subject="Java Object-Oriented Programming",
    )
    completed = load_completed_learning_tasks(app.config["QUIZ_DATABASE"], student_name)
    adaptive_set = choose_adaptive_questions(history)
    path = build_learning_path(history, completed, adaptive_set["questions"])
    path["continue_url"] = (
        url_for("continue_learning", result_id=history[0]["id"]) if history else url_for("quiz")
    )
    path["latest_result_id"] = history[0]["id"] if history else None
    return history, path

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/student-dashboard")
@app.route("/dashboard")
def dashboard():
    student_name = "Alex"
    progress = get_dashboard_progress(
        app.config["QUIZ_DATABASE"], student_name, "Java Object-Oriented Programming",
    )
    c_progress = get_dashboard_progress(
        app.config["QUIZ_DATABASE"], student_name, "C Programming Fundamentals",
    )
    java_resource_recommendations = build_resource_recommendations(progress, "java-oop")
    c_resource_recommendations = build_resource_recommendations(c_progress, "c-fundamentals")
    all_history = load_student_history(app.config["QUIZ_DATABASE"], student_name)
    java_history = progress["history"]
    completed = load_completed_learning_tasks(app.config["QUIZ_DATABASE"], student_name)
    adaptive_set = choose_adaptive_questions(java_history)
    learning_path = build_learning_path(java_history, completed, adaptive_set["questions"])

    learning_path["continue_url"] = (
        url_for("continue_learning", result_id=java_history[0]["id"]) if java_history else url_for("quiz")
    )
    learning_path["latest_result_id"] = java_history[0]["id"] if java_history else None

    mission_tones = ("blue", "cyan", "violet")
    missions = [
        {
            "subject": "JAVA OOP",
            "title": topic["concept"],
            "description": topic["recommendation"],
            "progress": topic["weighted_percent"] or 0,
            "tone": mission_tones[index],
            "label": topic["status_label"].upper(),
        }
        for index, topic in enumerate(learning_path["topics"][:3])
    ]

    activity = [
        {
            "icon": "✓" if item["percent"] >= 50 else "↗",
            "tone": "green" if item["percent"] >= 75 else "blue",
            "title": (
                "Adaptive practice completed" if item["mode"] == "adaptive"
                else f"{item.get('subject', 'Java Object-Oriented Programming')} diagnostic completed"
            ),
            "detail": f"{item['score']} of {item['total']} correct · {item['percent']}%",
            "time": item["created_at"],
            "score": f"{item['percent']}%",
        }
        for item in all_history[:3]
    ] if all_history else []

    student = {
        "name": student_name,
        "level": progress["level"],
        "level_name": progress["level_name"],
        "level_progress": progress["level_progress"],
        "quizzes_completed": progress["quizzes_completed"],
        "average_score": progress["average_performance"],
        "topics_mastered": len(analyze_responses(java_history[0]["answers"])["strong_topics"]) if java_history else 0,
        "overall_progress": progress["latest_score"],
        "weekly_goal": 4,
        "weekly_completed": 0,
    }

    return render_template(
        "dashboard.html", student=student, missions=missions, activity=activity,
        learning_path=learning_path, progress_summary=progress,
        c_progress=c_progress, resource_collection=RESOURCE_COLLECTION,
        java_resource_recommendations=java_resource_recommendations,
        c_resource_recommendations=c_resource_recommendations,
    )


@app.route("/learning-path")
def learning_path_dashboard():
    student_name = "Alex"
    history, learning_path = _learning_path_data(student_name)
    latest = history[0] if history else None
    return render_template(
        "learning_path.html",
        student_name=student_name,
        learning_path=learning_path,
        latest_result=latest,
        completion_token=session.setdefault("learning_path_token", secrets.token_urlsafe(24)),
    )


@app.route("/learning-path/complete/<task_id>", methods=["POST"])
def complete_learning_task(task_id: str):
    expected_token = session.get("learning_path_token", "")
    submitted_token = request.form.get("csrf_token", "")
    if not expected_token or not hmac.compare_digest(expected_token, submitted_token):
        abort(400, description="This learning-path action is no longer valid. Refresh and try again.")
    _, learning_path = _learning_path_data("Alex")
    valid_task_ids = {step["id"] for step in learning_path["steps"]}
    if task_id not in valid_task_ids:
        abort(404)
    mark_learning_task_complete(app.config["QUIZ_DATABASE"], "Alex", task_id)
    return redirect(url_for("learning_path_dashboard"))


@app.route("/subjects")
def subjects():
    available_subjects = [
        {"name": "Java Object-Oriented Programming", "short_name": "JAVA OOP", "code": "java-oop", "description": "Diagnose classes, inheritance, polymorphism, encapsulation, abstraction, and constructors.", "available": True},
        {"name": "C Programming Fundamentals", "short_name": "C PROGRAMMING", "code": "c-fundamentals", "description": "Build confidence with variables, data types, operators, loops, arrays, and functions.", "available": True},
        {"name": "Python Fundamentals", "short_name": "PYTHON", "description": "A future learning track for Python fundamentals.", "available": False},
        {"name": "Core Mathematics", "short_name": "MATHEMATICS", "description": "A future learning track for foundational mathematics.", "available": False},
    ]
    return render_template("subjects.html", subjects=available_subjects)


@app.route("/history")
def quiz_history():
    subject_code = request.args.get("subject", "java-oop")
    subjects_by_code = {
        "java-oop": "Java Object-Oriented Programming",
        "c-fundamentals": "C Programming Fundamentals",
    }
    if subject_code not in subjects_by_code:
        abort(404, description="This subject does not have a progress record.")
    subject_name = subjects_by_code[subject_code]
    progress = get_dashboard_progress(app.config["QUIZ_DATABASE"], "Alex", subject_name)
    return render_template(
        "history.html", student_name="Alex", history=progress["history"],
        all_history=load_student_history(app.config["QUIZ_DATABASE"], "Alex"),
        progress_summary=progress, selected_subject=subject_name, selected_subject_code=subject_code,
    )


@app.route("/start-quiz")
@app.route("/diagnostic")
@app.route("/quiz")
def quiz():
    subject = request.args.get("subject", "java-oop")
    if subject not in {"java-oop", "c-fundamentals"}:
        abort(404, description="This subject does not have a diagnostic quiz yet.")
    is_c_quiz = subject == "c-fundamentals"
    question_bank = C_QUESTIONS if is_c_quiz else QUESTIONS
    subject_topics = C_TOPICS if is_c_quiz else TOPICS
    requested_topic = request.args.get("topic")
    if requested_topic and requested_topic not in subject_topics:
        abort(404, description="This topic is not part of the selected subject.")
    if requested_topic:
        question_ids = tuple(question["id"] for question in question_bank if question["topic"] == requested_topic)
        quiz_mode = "focused"
        selection_summary = f"Focused practice on {requested_topic}. Questions will stay in this topic and respond to your answers."
    else:
        question_ids = C_DIAGNOSTIC_QUESTION_IDS if is_c_quiz else DIAGNOSTIC_QUESTION_IDS
        quiz_mode = "diagnostic"
        selection_summary = (
            "This beginner diagnostic covers variables, data types, operators, loops, arrays, and functions."
            if is_c_quiz else
            "This diagnostic uses a balanced set of beginner and intermediate questions across all six Java OOP topics."
        )
    question_order = new_quiz_order(question_ids, question_bank, subject_topics)
    session["quiz_order"] = question_order
    session["quiz_position"] = 0
    session["quiz_answers"] = {}
    session["quiz_token"] = secrets.token_urlsafe(24)
    session["quiz_mode"] = quiz_mode
    session["quiz_subject"] = "C Programming Fundamentals" if is_c_quiz else "Java Object-Oriented Programming"
    session["quiz_subject_code"] = subject
    session["quiz_topic"] = requested_topic
    session["quiz_consecutive_correct"] = 0
    session["selection_summary"] = selection_summary
    questions_by_id = {question["id"]: question for question in question_bank}
    questions = [
        public_question(questions_by_id[question_id], index)
        for index, question_id in enumerate(question_order, start=1)
    ]
    return render_template(
        "quiz.html",
        questions=questions,
        quiz_token=session["quiz_token"],
        total=len(questions),
        quiz_title=session["quiz_subject"],
        quiz_description=(
            f"Practise {requested_topic} with questions selected in response to your answers."
            if requested_topic else
            "Take this 10-question beginner check-in to review the foundations of C programming."
            if is_c_quiz else
            "Take your time. This check-in helps us understand what you know and what to focus on next."
        ),
        quiz_mode=quiz_mode,
        selection_summary=session["selection_summary"],
    )


@app.route("/learn/continue/<result_id>")
def continue_learning(result_id: str):
    source_result = load_result(app.config["QUIZ_DATABASE"], result_id)
    if source_result is None or source_result.get("subject", "Java Object-Oriented Programming") != "Java Object-Oriented Programming":
        abort(404)
    history = load_student_history(
        app.config["QUIZ_DATABASE"], source_result["student_name"],
        subject="Java Object-Oriented Programming",
    )
    adaptive_set = choose_adaptive_questions(history)
    if not adaptive_set["questions"]:
        abort(503, description="No practice questions are currently available.")

    question_order = [question["id"] for question in adaptive_set["questions"]]
    session["quiz_order"] = question_order
    session["quiz_position"] = 0
    session["quiz_answers"] = {}
    session["quiz_token"] = secrets.token_urlsafe(24)
    session["quiz_mode"] = "adaptive"
    session["quiz_subject"] = "Java Object-Oriented Programming"
    session["quiz_subject_code"] = "java-oop"
    session["quiz_topic"] = None
    session["quiz_consecutive_correct"] = 0
    session["selection_summary"] = adaptive_set["selection_summary"]
    questions = [
        public_question(question, index, question["selection_reason"])
        for index, question in enumerate(adaptive_set["questions"], start=1)
    ]
    return render_template(
        "quiz.html",
        questions=questions,
        quiz_token=session["quiz_token"],
        total=len(questions),
        quiz_title="Your personalised OOP practice",
        quiz_description="This set was chosen from your recent answers. You can review why each question was selected as you go.",
        quiz_mode="adaptive",
        selection_summary=adaptive_set["selection_summary"],
    )


@app.route("/quiz/submit", methods=["POST"])
def submit_quiz():
    question_order = session.get("quiz_order")
    expected_token = session.get("quiz_token")
    submitted_token = request.form.get("quiz_token", "")
    if not question_order or not expected_token or not hmac.compare_digest(expected_token, submitted_token):
        abort(400, description="This quiz session is no longer valid. Start a new diagnostic.")

    try:
        submitted_answers = json.loads(request.form.get("answers", ""))
        is_c_quiz = session.get("quiz_subject_code") == "c-fundamentals"
        saved_answers = session.get("quiz_answers", {})
        if not isinstance(submitted_answers, dict) or submitted_answers != saved_answers:
            raise ValueError("Answers do not match the checked quiz responses.")
        result = evaluate_submission(
            question_order,
            submitted_answers,
            C_QUESTIONS if is_c_quiz else QUESTIONS,
            C_TOPICS if is_c_quiz else TOPICS,
        )
    except (json.JSONDecodeError, ValueError):
        abort(400, description="Please answer every question, then submit the diagnostic again.")

    mode = session.get("quiz_mode", "diagnostic")
    selection_summary = session.get("selection_summary", "")
    result_id = save_result(
        app.config["QUIZ_DATABASE"], "Alex", result,
        mode=mode,
        selection_summary=selection_summary,
        subject=session.get("quiz_subject", "Java Object-Oriented Programming"),
    )
    session.pop("quiz_order", None)
    session.pop("quiz_token", None)
    session.pop("quiz_mode", None)
    session.pop("selection_summary", None)
    session.pop("quiz_subject", None)
    session.pop("quiz_subject_code", None)
    session.pop("quiz_answers", None)
    session.pop("quiz_position", None)
    session.pop("quiz_topic", None)
    session.pop("quiz_consecutive_correct", None)
    return redirect(url_for("quiz_results", result_id=result_id))


@app.route("/quiz/answer", methods=["POST"])
def submit_quiz_answer():
    """Check one selected answer, return feedback, and adapt the next question."""
    expected_token = session.get("quiz_token", "")
    submitted_token = request.form.get("quiz_token", "")
    if not expected_token or not hmac.compare_digest(expected_token, submitted_token):
        abort(400, description="This quiz session is no longer valid. Start a new diagnostic.")

    question_order = session.get("quiz_order", [])
    position = session.get("quiz_position", 0)
    try:
        question_id = request.form.get("question_id", "")
        selected_index = int(request.form.get("selected_index", ""))
        if not isinstance(position, int) or position >= len(question_order) or question_order[position] != question_id:
            raise ValueError("Answer the current question before continuing.")
        is_c_quiz = session.get("quiz_subject_code") == "c-fundamentals"
        question_bank = C_QUESTIONS if is_c_quiz else QUESTIONS
        question = resolve_question(question_id, question_bank)
        if question is None or selected_index < 0 or selected_index >= len(question["options"]):
            raise ValueError("The selected answer is invalid.")
    except (TypeError, ValueError):
        return {"error": "That answer could not be checked. Please select an option again."}, 400

    saved_answers = session.get("quiz_answers", {})
    if question_id in saved_answers:
        return {"error": "This answer has already been checked."}, 400

    saved_answers[question_id] = selected_index
    session["quiz_answers"] = saved_answers
    answered_question_ids = set(saved_answers)
    question_order, consecutive_correct = adapt_question_order(
        question_order,
        question_id,
        selected_index,
        question_bank,
        answered_question_ids,
        session.get("quiz_consecutive_correct", 0),
    )
    session["quiz_order"] = question_order
    session["quiz_consecutive_correct"] = consecutive_correct
    next_position = position + 1
    session["quiz_position"] = next_position

    next_question = None
    if next_position < len(question_order):
        next_question_id = question_order[next_position]
        next_question_data = resolve_question(next_question_id, question_bank)
        if next_question_data is None:
            abort(400, description="The next question could not be resolved.")
        next_question = public_question(next_question_data, next_position + 1)

    is_correct = selected_index == question["answer"]
    return {
        "is_correct": is_correct,
        "selected_index": selected_index,
        "correct_index": question["answer"],
        "correct_answer": question["options"][question["answer"]],
        "explanation": question["explanation"],
        "learning_tip": LEARNING_TIPS.get(question["topic"], "Review the example, then try another question on the same topic."),
        "next_question": next_question,
        "total": len(question_order),
    }


@app.route("/results/<result_id>")
def quiz_results(result_id: str):
    result = load_result(app.config["QUIZ_DATABASE"], result_id)
    if result is None:
        abort(404)
    subject_topics = C_TOPICS if result.get("subject") == "C Programming Fundamentals" else TOPICS
    question_bank = C_QUESTIONS if result.get("subject") == "C Programming Fundamentals" else QUESTIONS
    result["analysis"] = analyze_responses(
        result["answers"], topics=subject_topics, question_bank=question_bank,
    )
    subject_history = load_student_history(
        app.config["QUIZ_DATABASE"], result["student_name"],
        subject=result.get("subject", "Java Object-Oriented Programming"),
    )
    prior_same_mode = next((
        attempt for attempt in subject_history
        if attempt["id"] != result_id
        and attempt["mode"] == result["mode"]
        and attempt.get("subject", "Java Object-Oriented Programming") == result.get("subject", "Java Object-Oriented Programming")
    ), None)
    result["previous_attempt"] = prior_same_mode
    if prior_same_mode:
        result["score_change"] = result["percent"] - prior_same_mode["percent"]
        result["attempt_number"] = sum(
            attempt["mode"] == result["mode"]
            and attempt.get("subject", "Java Object-Oriented Programming") == result.get("subject", "Java Object-Oriented Programming")
            for attempt in subject_history
        )
    else:
        result["score_change"] = None
        result["attempt_number"] = 1
    result["total_attempts"] = len(subject_history)
    if result["mode"] == "focused" and result.get("topics"):
        focused_topics = [topic for topic in result["topics"] if topic.get("total", 0) > 0]
        if focused_topics:
            result["practice_summary"] = build_topic_practice_summary(
                subject_history, result, focused_topics[0]["topic"],
            )
    return render_template("quiz_results.html", result=result, analysis=result["analysis"])


if __name__ == "__main__":
    app.run(debug=True)