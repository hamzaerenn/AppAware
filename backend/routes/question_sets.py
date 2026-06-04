import psycopg2
import psycopg2.extras
from flask import Blueprint, request, jsonify
from database import get_connection
from auth import role_required

qs_bp = Blueprint("question_sets", __name__, url_prefix="/api/question-sets")

VALID_QTYPES = {"knowledge", "behavior"}


@qs_bp.route("/", methods=["GET"])
@role_required("admin", "manager")
def list_sets():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT qs.set_id, qs.set_name, qs.description, qs.category, qs.is_active,
               COUNT(q.question_id) AS question_count
        FROM question_sets qs
        LEFT JOIN questions q ON q.set_id = qs.set_id
        GROUP BY qs.set_id
        ORDER BY qs.set_id DESC
        """
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)


@qs_bp.route("/<int:set_id>", methods=["GET"])
@role_required("admin", "manager")
def get_set(set_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM question_sets WHERE set_id = %s", (set_id,))
    qset = cur.fetchone()
    if not qset:
        cur.close(); conn.close()
        return jsonify({"error": "Soru seti bulunamadı"}), 404

    cur.execute(
        "SELECT * FROM questions WHERE set_id = %s ORDER BY question_id",
        (set_id,),
    )
    questions = cur.fetchall()

    if questions:
        ids = [q["question_id"] for q in questions]
        cur.execute(
            "SELECT * FROM answers WHERE question_id = ANY(%s) ORDER BY answer_id",
            (ids,),
        )
        answers = cur.fetchall()
        by_q = {}
        for a in answers:
            by_q.setdefault(a["question_id"], []).append(a)
        for q in questions:
            q["answers"] = by_q.get(q["question_id"], [])
    qset["questions"] = questions

    cur.close(); conn.close()
    return jsonify(qset)


@qs_bp.route("/", methods=["POST"])
@role_required("admin", "manager")
def create_set():
    data = request.get_json(silent=True) or {}
    name = (data.get("set_name") or "").strip()
    if not name:
        return jsonify({"error": "Set adı gerekli"}), 400

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO question_sets (set_name, description, category, is_active)
        VALUES (%s, %s, %s, %s) RETURNING set_id
        """,
        (name, data.get("description") or None, data.get("category") or None,
         bool(data.get("is_active", True))),
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"set_id": new_id, "set_name": name}), 201


@qs_bp.route("/<int:set_id>", methods=["PUT"])
@role_required("admin", "manager")
def update_set(set_id):
    data = request.get_json(silent=True) or {}
    name = (data.get("set_name") or "").strip()
    if not name:
        return jsonify({"error": "Set adı gerekli"}), 400

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE question_sets
        SET set_name=%s, description=%s, category=%s, is_active=%s
        WHERE set_id=%s
        """,
        (name, data.get("description") or None, data.get("category") or None,
         bool(data.get("is_active", True)), set_id),
    )
    if cur.rowcount == 0:
        conn.rollback(); cur.close(); conn.close()
        return jsonify({"error": "Soru seti bulunamadı"}), 404
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"set_id": set_id, "set_name": name})


@qs_bp.route("/<int:set_id>", methods=["DELETE"])
@role_required("admin", "manager")
def delete_set(set_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM question_sets WHERE set_id=%s", (set_id,))
    if cur.rowcount == 0:
        conn.rollback(); cur.close(); conn.close()
        return jsonify({"error": "Soru seti bulunamadı"}), 404
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"ok": True})


# --------- Questions (nested) ---------

@qs_bp.route("/<int:set_id>/questions", methods=["POST"])
@role_required("admin", "manager")
def create_question(set_id):
    data = request.get_json(silent=True) or {}
    text = (data.get("question_text") or "").strip()
    qtype = (data.get("question_type") or "knowledge").strip()
    weight = data.get("weight") or 1.0
    difficulty = data.get("difficulty_level") or 1
    answers = data.get("answers") or []

    if not text:
        return jsonify({"error": "Soru metni gerekli"}), 400
    if qtype not in VALID_QTYPES:
        return jsonify({"error": f"Soru tipi {VALID_QTYPES} olmalı"}), 400
    if len(answers) < 2:
        return jsonify({"error": "En az 2 cevap şıkkı gerekli"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM question_sets WHERE set_id=%s", (set_id,))
        if cur.fetchone() is None:
            return jsonify({"error": "Soru seti bulunamadı"}), 404

        cur.execute(
            """
            INSERT INTO questions (set_id, question_text, question_type, weight, difficulty_level)
            VALUES (%s, %s, %s, %s, %s) RETURNING question_id
            """,
            (set_id, text, qtype, weight, difficulty),
        )
        qid = cur.fetchone()[0]

        for a in answers:
            cur.execute(
                """
                INSERT INTO answers (question_id, option_text, is_correct, score_point)
                VALUES (%s, %s, %s, %s)
                """,
                (qid, (a.get("option_text") or "").strip(),
                 bool(a.get("is_correct", False)),
                 int(a.get("score_point") or 0)),
            )
        conn.commit()
        return jsonify({"question_id": qid}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close(); conn.close()


questions_bp = Blueprint("questions", __name__, url_prefix="/api/questions")


@questions_bp.route("/<int:question_id>", methods=["PUT"])
@role_required("admin", "manager")
def update_question(question_id):
    data = request.get_json(silent=True) or {}
    text = (data.get("question_text") or "").strip()
    qtype = (data.get("question_type") or "knowledge").strip()
    weight = data.get("weight") or 1.0
    difficulty = data.get("difficulty_level") or 1
    answers = data.get("answers")  # opsiyonel: tüm cevapları replace eder

    if not text:
        return jsonify({"error": "Soru metni gerekli"}), 400
    if qtype not in VALID_QTYPES:
        return jsonify({"error": f"Soru tipi {VALID_QTYPES} olmalı"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            UPDATE questions SET question_text=%s, question_type=%s,
                                 weight=%s, difficulty_level=%s
            WHERE question_id=%s
            """,
            (text, qtype, weight, difficulty, question_id),
        )
        if cur.rowcount == 0:
            return jsonify({"error": "Soru bulunamadı"}), 404

        if answers is not None:
            if len(answers) < 2:
                conn.rollback()
                return jsonify({"error": "En az 2 cevap şıkkı gerekli"}), 400
            cur.execute("DELETE FROM answers WHERE question_id=%s", (question_id,))
            for a in answers:
                cur.execute(
                    """
                    INSERT INTO answers (question_id, option_text, is_correct, score_point)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (question_id, (a.get("option_text") or "").strip(),
                     bool(a.get("is_correct", False)),
                     int(a.get("score_point") or 0)),
                )
        conn.commit()
        return jsonify({"question_id": question_id})
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close(); conn.close()


@questions_bp.route("/<int:question_id>", methods=["DELETE"])
@role_required("admin", "manager")
def delete_question(question_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM questions WHERE question_id=%s", (question_id,))
    if cur.rowcount == 0:
        conn.rollback(); cur.close(); conn.close()
        return jsonify({"error": "Soru bulunamadı"}), 404
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"ok": True})
