import json
import sqlite3
from datetime import datetime
from typing import List, Dict, Any

DB_PATH = "adaptive_learning.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # 1. Uploaded documents and their chunks
    cur.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            doc_id TEXT PRIMARY KEY,
            chunks_json TEXT NOT NULL,
            uploaded_at TEXT NOT NULL
        )
    """)

    # 2. Student attempts (graded short-answer or MCQ results)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            doc_id TEXT,
            topic TEXT NOT NULL,
            bloom_level TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            question TEXT NOT NULL,
            student_answer TEXT NOT NULL,
            score_awarded REAL NOT NULL,
            score_max REAL NOT NULL,
            tier1_score REAL,
            tier2_score REAL,
            overall_feedback TEXT,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

# --- Document Persistence ---
def save_document(doc_id: str, chunks: List[str]):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO documents (doc_id, chunks_json, uploaded_at)
        VALUES (?, ?, ?)
        ON CONFLICT(doc_id) DO UPDATE SET
            chunks_json = excluded.chunks_json,
            uploaded_at = excluded.uploaded_at
    """, (doc_id, json.dumps(chunks), datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

def get_document_chunks(doc_id: str) -> List[str] | None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT chunks_json FROM documents WHERE doc_id = ?", (doc_id,))
    row = cur.fetchone()
    conn.close()
    return json.loads(row["chunks_json"]) if row else None

# --- Attempt Persistence ---
def save_attempt(
    student_id: str,
    doc_id: str,
    topic: str,
    bloom_level: str,
    difficulty: str,
    question: str,
    student_answer: str,
    score_awarded: float,
    score_max: float,
    tier1_score: float = None,
    tier2_score: float = None,
    overall_feedback: str = ""
):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO attempts (
            student_id, doc_id, topic, bloom_level, difficulty,
            question, student_answer, score_awarded, score_max,
            tier1_score, tier2_score, overall_feedback, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        student_id, doc_id, topic, bloom_level, difficulty,
        question, student_answer, score_awarded, score_max,
        tier1_score, tier2_score, overall_feedback,
        datetime.utcnow().isoformat()
    ))
    conn.commit()
    conn.close()

# --- Adaptive Engine & Student Profile ---
def get_student_profile(student_id: str) -> Dict[str, Any]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT topic, bloom_level, score_awarded, score_max
        FROM attempts
        WHERE student_id = ?
        ORDER BY created_at ASC
    """, (student_id,))
    rows = cur.fetchall()
    conn.close()

    if not rows:
        return {
            "student_id": student_id,
            "total_attempts": 0,
            "overall_accuracy": 0.0,
            "recommended_difficulty": "Medium",
            "weak_topics": [],
            "by_topic": {},
            "by_bloom": {}
        }

    total_awarded = sum(r["score_awarded"] for r in rows)
    total_max = sum(r["score_max"] for r in rows) or 1.0
    overall_acc = round((total_awarded / total_max) * 100, 2)

    by_topic: Dict[str, Dict[str, float]] = {}
    by_bloom: Dict[str, Dict[str, float]] = {}

    for r in rows:
        t = r["topic"]
        b = r["bloom_level"]

        by_topic.setdefault(t, {"awarded": 0.0, "max": 0.0, "attempts": 0})
        by_topic[t]["awarded"] += r["score_awarded"]
        by_topic[t]["max"] += r["score_max"]
        by_topic[t]["attempts"] += 1

        by_bloom.setdefault(b, {"awarded": 0.0, "max": 0.0, "attempts": 0})
        by_bloom[b]["awarded"] += r["score_awarded"]
        by_bloom[b]["max"] += r["score_max"]
        by_bloom[b]["attempts"] += 1

    topic_summary = {
        t: {
            "accuracy": round((v["awarded"] / (v["max"] or 1.0)) * 100, 2),
            "attempts": v["attempts"]
        }
        for t, v in by_topic.items()
    }
    bloom_summary = {
        b: {
            "accuracy": round((v["awarded"] / (v["max"] or 1.0)) * 100, 2),
            "attempts": v["attempts"]
        }
        for b, v in by_bloom.items()
    }

    # Adaptive difficulty rule: <50% -> Easy, >=80% -> Hard, else Medium
    if overall_acc < 50:
        rec_diff = "Easy"
    elif overall_acc >= 80:
        rec_diff = "Hard"
    else:
        rec_diff = "Medium"

    weak_topics = [t for t, v in topic_summary.items() if v["accuracy"] < 60]

    return {
        "student_id": student_id,
        "total_attempts": len(rows),
        "overall_accuracy": overall_acc,
        "recommended_difficulty": rec_diff,
        "weak_topics": weak_topics,
        "by_topic": topic_summary,
        "by_bloom": bloom_summary
    }