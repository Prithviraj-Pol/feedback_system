def build_analysis(db):
    questions = db.execute("SELECT question_id, question_text, question_order FROM questions WHERE is_active=1 ORDER BY question_order").fetchall()
    result = {"total_classified": 0, "positive": 0, "negative": 0, "neutral": 0, "questions": [], "training_topics": [], "yes_count": 0, "no_count": 0}
    for q in questions:
        if q["question_order"] == 5:
            rows = db.execute("SELECT answer_text, additional_training_topic FROM feedback_answers WHERE question_id=?", (q["question_id"],)).fetchall()
            yes = sum(1 for r in rows if r["answer_text"] == "Yes")
            no = sum(1 for r in rows if r["answer_text"] == "No")
            topics = [r["additional_training_topic"] for r in rows if r["answer_text"] == "Yes" and r["additional_training_topic"]]
            result["yes_count"], result["no_count"] = yes, no
            result["training_topics"] = topics
            result["questions"].append({"order": 5, "text": q["question_text"], "yes": yes, "no": no, "total": len(rows)})
            continue
        counts = {"positive": 0, "negative": 0, "neutral": 0}
        rows = db.execute("SELECT sentiment FROM feedback_answers WHERE question_id=?", (q["question_id"],)).fetchall()
        for row in rows:
            if row["sentiment"] in counts:
                counts[row["sentiment"]] += 1
        total = sum(counts.values())
        result["total_classified"] += total
        for key in counts:
            result[key] += counts[key]
        result["questions"].append({
            "order": q["question_order"], "text": q["question_text"], "total": total,
            **counts,
            "positive_pct": round(counts["positive"] * 100 / total, 1) if total else 0,
            "negative_pct": round(counts["negative"] * 100 / total, 1) if total else 0,
            "neutral_pct": round(counts["neutral"] * 100 / total, 1) if total else 0,
        })
    total = result["total_classified"]
    result["positive_pct"] = round(result["positive"] * 100 / total, 1) if total else 0
    result["negative_pct"] = round(result["negative"] * 100 / total, 1) if total else 0
    result["neutral_pct"] = round(result["neutral"] * 100 / total, 1) if total else 0
    return result
