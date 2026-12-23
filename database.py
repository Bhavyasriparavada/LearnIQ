"""SQLite persistence for LearnIQ students, quiz attempts, topics, and learning progress."""

import json
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


DEFAULT_STUDENT = "Alex"


def connect(database_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection with useful defaults and guaranteed foreign keys."""
    connection = sqlite3.connect(str(database_path), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def init_database(database_path: str | Path) -> None:
    """Create normalized tables and migrate legacy quiz_results data when present."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as connection:
        with connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    level_name TEXT NOT NULL DEFAULT 'Curious Strategist',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS quiz_attempts (
                    id TEXT PRIMARY KEY,
                    student_id INTEGER NOT NULL,
                    mode TEXT NOT NULL DEFAULT 'diagnostic',
                    subject TEXT NOT NULL DEFAULT 'Java Object-Oriented Programming',
                    score INTEGER NOT NULL,
                    total INTEGER NOT NULL,
                    percent INTEGER NOT NULL,
                    selection_summary TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS quiz_answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attempt_id TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    selected_index INTEGER NOT NULL,
                    selected_answer TEXT NOT NULL,
                    correct_answer TEXT NOT NULL,
                    is_correct INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
                    explanation TEXT NOT NULL,
                    FOREIGN KEY (attempt_id) REFERENCES quiz_attempts(id) ON DELETE CASCADE,
                    UNIQUE (attempt_id, question_id)
                );

                CREATE TABLE IF NOT EXISTS topic_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attempt_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    correct INTEGER NOT NULL,
                    total INTEGER NOT NULL,
                    percent INTEGER,
                    band TEXT NOT NULL,
                    confidence TEXT NOT NULL DEFAULT 'insufficient',
                    FOREIGN KEY (attempt_id) REFERENCES quiz_attempts(id) ON DELETE CASCADE,
                    UNIQUE (attempt_id, topic)
                );

                CREATE TABLE IF NOT EXISTS learning_recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attempt_id TEXT NOT NULL,
                    student_id INTEGER NOT NULL,
                    topic TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    title TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (attempt_id) REFERENCES quiz_attempts(id) ON DELETE CASCADE,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS learning_activity_completions (
                    student_id INTEGER NOT NULL,
                    task_id TEXT NOT NULL,
                    completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (student_id, task_id),
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_attempts_student ON quiz_attempts(student_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_answers_attempt ON quiz_answers(attempt_id);
                CREATE INDEX IF NOT EXISTS idx_topic_attempt ON topic_performance(attempt_id, topic);
                CREATE INDEX IF NOT EXISTS idx_recommendations_student ON learning_recommendations(student_id, status);
            """)
            attempt_columns = {row[1] for row in connection.execute("PRAGMA table_info(quiz_attempts)")}
            if "subject" not in attempt_columns:
                connection.execute(
                    "ALTER TABLE quiz_attempts ADD COLUMN subject TEXT NOT NULL "
                    "DEFAULT 'Java Object-Oriented Programming'"
                )
            ensure_student(connection, DEFAULT_STUDENT)
            migrate_legacy_results(connection)


def ensure_student(connection: sqlite3.Connection, name: str) -> int:
    row = connection.execute("SELECT id FROM students WHERE name = ?", (name,)).fetchone()
    if row:
        return int(row["id"])
    cursor = connection.execute(
        "INSERT INTO students (name) VALUES (?)",
        (name,),
    )
    return int(cursor.lastrowid)


def migrate_legacy_results(connection: sqlite3.Connection) -> None:
    """Import old JSON-only quiz_results without deleting or overwriting existing data."""
    legacy_exists = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'quiz_results'"
    ).fetchone()
    if not legacy_exists:
        return
    columns = {row[1] for row in connection.execute("PRAGMA table_info(quiz_results)")}
    required = {"id", "student_name", "score", "total", "percent", "answers_json", "topic_results_json", "created_at"}
    if not required.issubset(columns):
        return
    rows = connection.execute("SELECT * FROM quiz_results").fetchall()
    for row in rows:
        attempt_id = str(row["id"])
        if connection.execute("SELECT 1 FROM quiz_attempts WHERE id = ?", (attempt_id,)).fetchone():
            continue
        student_id = ensure_student(connection, str(row["student_name"] or DEFAULT_STUDENT))
        mode = str(row["mode"] if "mode" in columns else "diagnostic")
        selection_summary = str(row["selection_summary"] if "selection_summary" in columns else "")
        connection.execute(
            "INSERT INTO quiz_attempts "
            "(id, student_id, mode, score, total, percent, selection_summary, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (attempt_id, student_id, mode, int(row["score"]), int(row["total"]), int(row["percent"]),
             selection_summary, str(row["created_at"])),
        )
        try:
            answers = json.loads(row["answers_json"])
            topic_results = json.loads(row["topic_results_json"])
        except (json.JSONDecodeError, TypeError):
            answers = []
            topic_results = []
        _save_answers(connection, attempt_id, answers)
        _save_topic_results(connection, attempt_id, topic_results)
        _save_recommendations(connection, attempt_id, student_id, topic_results, answers)


def save_quiz_attempt(
    database_path: str | Path,
    student_name: str,
    result: dict[str, Any],
    mode: str = "diagnostic",
    selection_summary: str = "",
    subject: str = "Java Object-Oriented Programming",
) -> str:
    """Persist a complete quiz attempt and its answers, topic data, and recommendations."""
    attempt_id = secrets.token_urlsafe(16)
    with closing(connect(database_path)) as connection:
        with connection:
            student_id = ensure_student(connection, student_name)
            connection.execute(
                "INSERT INTO quiz_attempts "
                "(id, student_id, mode, subject, score, total, percent, selection_summary) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (attempt_id, student_id, mode, subject, int(result["score"]), int(result["total"]),
                 int(result["percent"]), selection_summary),
            )
            _save_answers(connection, attempt_id, result.get("answers", []))
            topic_results = result.get("topics", [])
            _save_topic_results(connection, attempt_id, topic_results)
            _save_recommendations(connection, attempt_id, student_id, topic_results, result.get("answers", []))
    return attempt_id


def _save_answers(connection: sqlite3.Connection, attempt_id: str, answers: list[dict[str, Any]]) -> None:
    for answer in answers:
        connection.execute(
            "INSERT OR IGNORE INTO quiz_answers "
            "(attempt_id, question_id, topic, difficulty, prompt, selected_index, selected_answer, "
            "correct_answer, is_correct, explanation) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                attempt_id,
                str(answer["question_id"]),
                str(answer["topic"]),
                str(answer.get("difficulty", "Beginner")),
                str(answer["prompt"]),
                int(answer["selected_index"]),
                str(answer["selected_answer"]),
                str(answer["correct_answer"]),
                1 if answer["is_correct"] else 0,
                str(answer["explanation"]),
            ),
        )


def _band(percent: int | None) -> tuple[str, str]:
    if percent is None:
        return "insufficient", "insufficient"
    if percent >= 75:
        return "strong", "supported"
    if percent >= 50:
        return "average", "provisional"
    return "weak", "provisional"


def _save_topic_results(connection: sqlite3.Connection, attempt_id: str, topics: list[dict[str, Any]]) -> None:
    for topic in topics:
        percent = topic.get("percent")
        if percent is not None:
            percent = int(percent)
        band, confidence = _band(percent)
        connection.execute(
            "INSERT OR REPLACE INTO topic_performance "
            "(attempt_id, topic, correct, total, percent, band, confidence) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (attempt_id, str(topic["topic"]), int(topic["correct"]), int(topic["total"]),
             percent, band, confidence),
        )


def _save_recommendations(
    connection: sqlite3.Connection,
    attempt_id: str,
    student_id: int,
    topic_results: list[dict[str, Any]],
    answers: list[dict[str, Any]],
) -> None:
    missed_by_topic: dict[str, list[str]] = {}
    for answer in answers:
        if not answer["is_correct"]:
            missed_by_topic.setdefault(str(answer["topic"]), []).append(str(answer["explanation"]))

    for topic in topic_results:
        percent = topic.get("percent")
        name = str(topic["topic"])
        if percent is None:
            kind, title, detail = "more-evidence", f"Check in on {name}", "No quiz answers were recorded for this topic yet."
        elif percent < 50:
            kind, title = "review", f"Prioritise {name}"
            detail = missed_by_topic.get(name, ["Review the core idea and try a new beginner example."])[0]
        elif percent < 75:
            kind, title = "practice", f"Build on {name}"
            detail = missed_by_topic.get(name, ["Practise applying this concept to a similar example."])[0]
        else:
            kind, title, detail = "maintenance", f"Maintain {name}", "This topic is strong; use an occasional stretch question to keep it active."
        connection.execute(
            "INSERT INTO learning_recommendations "
            "(attempt_id, student_id, topic, kind, title, detail, status) VALUES (?, ?, ?, ?, ?, ?, 'pending')",
            (attempt_id, student_id, name, kind, title, detail),
        )


def load_quiz_attempt(database_path: str | Path, attempt_id: str) -> dict[str, Any] | None:
    with closing(connect(database_path)) as connection:
        row = connection.execute(
            "SELECT a.*, s.name AS student_name "
            "FROM quiz_attempts a "
            "JOIN students s ON s.id = a.student_id "
            "WHERE a.id = ?",
            (attempt_id,),
        ).fetchone()
        if not row:
            return None
        answer_rows = connection.execute(
            "SELECT question_id, topic, difficulty, prompt, selected_index, selected_answer, "
            "correct_answer, is_correct, explanation "
            "FROM quiz_answers WHERE attempt_id = ? ORDER BY id",
            (attempt_id,),
        ).fetchall()
        topic_rows = connection.execute(
            "SELECT topic, correct, total, percent, band, confidence "
            "FROM topic_performance WHERE attempt_id = ? ORDER BY id",
            (attempt_id,),
        ).fetchall()
    answers = [
        {
            "question_id": answer["question_id"], "topic": answer["topic"], "difficulty": answer["difficulty"],
            "prompt": answer["prompt"], "selected_index": answer["selected_index"],
            "selected_answer": answer["selected_answer"], "correct_answer": answer["correct_answer"],
            "is_correct": bool(answer["is_correct"]), "explanation": answer["explanation"],
        }
        for answer in answer_rows
    ]
    topics = [
        {
            "topic": topic["topic"], "correct": topic["correct"], "total": topic["total"],
            "percent": topic["percent"], "band": topic["band"], "confidence": topic["confidence"],
        }
        for topic in topic_rows
    ]
    return {
        "id": row["id"], "student_name": row["student_name"], "mode": row["mode"],
        "subject": row["subject"] if "subject" in row.keys() else "Java Object-Oriented Programming",
        "score": row["score"], "total": row["total"], "percent": row["percent"],
        "answers": answers, "topics": topics, "selection_summary": row["selection_summary"],
        "created_at": row["created_at"],
    }


def load_student_history(
    database_path: str | Path,
    student_name: str,
    limit: int = 50,
    subject: str | None = None,
) -> list[dict[str, Any]]:
    history: list[dict[str, Any]] = []
    with closing(connect(database_path)) as connection:
        query = (
            "SELECT a.id FROM quiz_attempts a "
            "JOIN students s ON s.id = a.student_id "
            "WHERE s.name = ?"
        )
        parameters: tuple[Any, ...] = (student_name,)
        if subject is not None:
            query += " AND a.subject = ?"
            parameters += (subject,)
        query += " ORDER BY a.created_at DESC, a.rowid DESC LIMIT ?"
        parameters += (limit,)
        rows = connection.execute(query, parameters).fetchall()
    for row in rows:
        attempt = load_quiz_attempt(database_path, row["id"])
        if attempt:
            history.append(attempt)
    return history


def get_dashboard_progress(
    database_path: str | Path,
    student_name: str,
    subject: str | None = None,
) -> dict[str, Any]:
    history = load_student_history(database_path, student_name, limit=50, subject=subject)
    if not history:
        with closing(connect(database_path)) as connection:
            completion_columns = {row[1] for row in connection.execute("PRAGMA table_info(learning_activity_completions)")}
            if "student_id" in completion_columns:
                student_row = connection.execute("SELECT id FROM students WHERE name = ?", (student_name,)).fetchone()
                if student_row:
                    completed_rows = connection.execute(
                        "SELECT task_id, completed_at FROM learning_activity_completions WHERE student_id = ? ORDER BY completed_at DESC LIMIT 5",
                        (int(student_row["id"]),),
                    ).fetchall()
                else:
                    completed_rows = []
            else:
                completed_rows = connection.execute(
                    "SELECT task_id, completed_at FROM learning_activity_completions WHERE student_name = ? ORDER BY completed_at DESC LIMIT 5",
                    (student_name,),
                ).fetchall()
        recent_completed = [{"task_id": row["task_id"], "completed_at": row["completed_at"]} for row in completed_rows]
        return {
            "level": "Level 01",
            "level_name": "New Agent",
            "level_progress": 0,
            "quizzes_completed": 0,
            "latest_score": 0,
            "average_performance": 0,
            "topic_progress": [],
            "weak_topics": [],
            "recent_activity": [],
            "recent_completed": recent_completed,
            "history": [],
        }

    latest = history[0]
    latest_topic_rows = latest["topics"]
    average = round(sum(attempt["percent"] for attempt in history) / len(history))
    topic_totals: dict[str, dict[str, int]] = {}
    for attempt in history:
        for topic in attempt["topics"]:
            totals = topic_totals.setdefault(topic["topic"], {"correct": 0, "total": 0})
            totals["correct"] += topic["correct"]
            totals["total"] += topic["total"]
    topic_progress = []
    for topic_name in sorted(topic_totals):
        totals = topic_totals[topic_name]
        percent = round(totals["correct"] * 100 / totals["total"]) if totals["total"] else 0
        if totals["total"] < 2:
            band = "insufficient"
            confidence = "insufficient"
        else:
            band = "strong" if percent >= 75 else "average" if percent >= 50 else "weak"
            confidence = "provisional" if totals["total"] < 4 else "supported"
        topic_progress.append({
            "topic": topic_name, "correct": totals["correct"], "total": totals["total"],
            "percent": percent, "band": band, "confidence": confidence,
        })

    weak_topics = [
        topic["topic"] for topic in topic_progress
        if topic["band"] == "weak" and topic["confidence"] == "supported"
    ]
    with closing(connect(database_path)) as connection:
        completion_columns = {row[1] for row in connection.execute("PRAGMA table_info(learning_activity_completions)")}
        if "student_id" in completion_columns:
            student_row = connection.execute("SELECT id FROM students WHERE name = ?", (student_name,)).fetchone()
            if student_row:
                completed_rows = connection.execute(
                    "SELECT task_id, completed_at FROM learning_activity_completions "
                    "WHERE student_id = ? ORDER BY completed_at DESC LIMIT 5",
                    (int(student_row["id"]),),
                ).fetchall()
            else:
                completed_rows = []
        else:
            completed_rows = connection.execute(
                "SELECT task_id, completed_at FROM learning_activity_completions "
                "WHERE student_name = ? ORDER BY completed_at DESC LIMIT 5",
                (student_name,),
            ).fetchall()
    recent_completed = [
        {"task_id": row["task_id"], "completed_at": row["completed_at"]}
        for row in completed_rows
    ]
    recent_activity = [
        {
            "id": attempt["id"], "mode": attempt["mode"], "score": attempt["score"],
            "total": attempt["total"], "percent": attempt["percent"], "subject": attempt["subject"],
            "created_at": attempt["created_at"],
        }
        for attempt in history[:5]
    ]
    student_level = "Curious Strategist"  # Default level
    if latest_topic_rows:
        scores = [topic["percent"] for topic in latest_topic_rows if topic["percent"] is not None]
        overall_percent = round(sum(scores) / len(scores)) if scores else 0
    else:
        overall_percent = latest["percent"]

    if overall_percent >= 75:
        level_name = "Confident Creator"
        level_number = min(5, 3 + len(history) // 3)
    elif overall_percent >= 50:
        level_name = "Curious Creator"
        level_number = 2
    else:
        level_name = "Aspiring Strategist"
        level_number = 1

    return {
        "level": f"Level {level_number:02d}",
        "level_name": level_name,
        "level_progress": min(100, overall_percent),
        "quizzes_completed": len(history),
        "latest_score": latest["percent"],
        "average_performance": average,
        "topic_progress": topic_progress,
        "weak_topics": weak_topics,
        "recent_activity": recent_activity,
        "recent_completed": recent_completed,
        "history": history,
    }


def load_completed_learning_tasks(database_path: str | Path, student_name: str) -> set[str]:
    with closing(connect(database_path)) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(learning_activity_completions)")}
        if "student_id" in columns:
            row = connection.execute("SELECT id FROM students WHERE name = ?", (student_name,)).fetchone()
            if not row:
                return set()
            rows = connection.execute(
                "SELECT task_id FROM learning_activity_completions WHERE student_id = ?",
                (int(row["id"]),),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT task_id FROM learning_activity_completions WHERE student_name = ?",
                (student_name,),
            ).fetchall()
    return {value["task_id"] for value in rows}


def mark_learning_task_complete(database_path: str | Path, student_name: str, task_id: str) -> None:
    with closing(connect(database_path)) as connection:
        with connection:
            ensure_student(connection, student_name)
            columns = {row[1] for row in connection.execute("PRAGMA table_info(learning_activity_completions)")}
            if "student_id" in columns:
                student_row = connection.execute("SELECT id FROM students WHERE name = ?", (student_name,)).fetchone()
                connection.execute(
                    "INSERT OR IGNORE INTO learning_activity_completions (student_id, task_id) VALUES (?, ?)",
                    (int(student_row["id"]), task_id),
                )
            else:
                connection.execute(
                    "INSERT OR IGNORE INTO learning_activity_completions (student_name, task_id) VALUES (?, ?)",
                    (student_name, task_id),
                )
