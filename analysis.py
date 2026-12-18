LIKERT_OPTIONS = (
    "Strongly Agree",
    "Agree",
    "Neutral",
    "Disagree",
    "Strongly Disagree",
)


def build_analysis(db):
    """Aggregate submitted feedback into overall, per-question, and chart-ready metrics."""
    questions = db.execute(
        "SELECT question_id, question_text, question_order FROM questions WHERE is_active=1 ORDER BY question_order"
    ).fetchall()
    result = {
        "total_classified": 0,
        "positive": 0,
        "negative": 0,
        "neutral": 0,
        "questions": [],
        "training_topics": [],
        "yes_count": 0,
        "no_count": 0,
        "likert_breakdown": {opt: 0 for opt in LIKERT_OPTIONS},
    }
    for q in questions:
        if q["question_order"] == 5:
            rows = db.execute(
                """
                SELECT a.answer_text, a.additional_training_topic
                FROM feedback_answers a
                JOIN feedback_submissions s ON s.submission_id = a.submission_id
                WHERE a.question_id = ? AND s.submission_status = 'submitted'
                """,
                (q["question_id"],),
            ).fetchall()
            yes = sum(1 for r in rows if r["answer_text"] == "Yes")
            no = sum(1 for r in rows if r["answer_text"] == "No")
            topics = [
                r["additional_training_topic"]
                for r in rows
                if r["answer_text"] == "Yes" and r["additional_training_topic"]
            ]
            total_q5 = len(rows)
            result["yes_count"], result["no_count"] = yes, no
            result["training_topics"] = topics
            result["questions"].append({
                "order": 5,
                "text": q["question_text"],
                "yes": yes,
                "no": no,
                "yes_pct": round(yes * 100 / total_q5, 1) if total_q5 else 0,
                "no_pct": round(no * 100 / total_q5, 1) if total_q5 else 0,
                "total": total_q5,
            })
            continue

        counts = {"positive": 0, "negative": 0, "neutral": 0}
        choices = {opt: 0 for opt in LIKERT_OPTIONS}
        rows = db.execute(
            """
            SELECT a.answer_text, a.sentiment
            FROM feedback_answers a
            JOIN feedback_submissions s ON s.submission_id = a.submission_id
            WHERE a.question_id = ? AND s.submission_status = 'submitted'
            """,
            (q["question_id"],),
        ).fetchall()
        for row in rows:
            if row["sentiment"] in counts:
                counts[row["sentiment"]] += 1
            if row["answer_text"] in choices:
                choices[row["answer_text"]] += 1
                result["likert_breakdown"][row["answer_text"]] += 1
        total = sum(counts.values())
        result["total_classified"] += total
        for key in counts:
            result[key] += counts[key]
        result["questions"].append({
            "order": q["question_order"],
            "text": q["question_text"],
            "total": total,
            **counts,
            "choices": choices,
            "positive_pct": round(counts["positive"] * 100 / total, 1) if total else 0,
            "negative_pct": round(counts["negative"] * 100 / total, 1) if total else 0,
            "neutral_pct": round(counts["neutral"] * 100 / total, 1) if total else 0,
        })
    total = result["total_classified"]
    result["positive_pct"] = round(result["positive"] * 100 / total, 1) if total else 0
    result["negative_pct"] = round(result["negative"] * 100 / total, 1) if total else 0
    result["neutral_pct"] = round(result["neutral"] * 100 / total, 1) if total else 0
    return result
