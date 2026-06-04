import psycopg2
import psycopg2.extras
from flask import Blueprint, request, jsonify, g
from database import get_connection
from auth import login_required, role_required, manager_scope

training_bp = Blueprint("training", __name__, url_prefix="/api")

VALID_TYPES = {"Video", "PDF", "SCORM", "Article", "Quiz"}


# ---------- Training Content (admin/manager CRUD) ----------

@training_bp.route("/training-content/", methods=["GET"])
@login_required
def list_content():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT tc.*, r.role_name AS target_role_name
        FROM training_content tc
        LEFT JOIN roles r ON tc.target_role_id = r.role_id
        ORDER BY tc.content_id DESC
        """
    )
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


@training_bp.route("/training-content/", methods=["POST"])
@role_required("admin", "manager")
def create_content():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    ctype = (data.get("content_type") or "Article").strip()
    if not title:
        return jsonify({"error": "Başlık gerekli"}), 400
    if ctype not in VALID_TYPES:
        return jsonify({"error": f"Tip {VALID_TYPES} olmalı"}), 400

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO training_content (title, content_type, url_path, duration, target_role_id)
        VALUES (%s, %s, %s, %s, %s) RETURNING content_id
        """,
        (title, ctype, data.get("url_path") or None,
         int(data.get("duration") or 0),
         data.get("target_role_id") or None),
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"content_id": new_id}), 201


@training_bp.route("/training-content/<int:cid>", methods=["PUT"])
@role_required("admin", "manager")
def update_content(cid):
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    ctype = (data.get("content_type") or "Article").strip()
    if not title:
        return jsonify({"error": "Başlık gerekli"}), 400
    if ctype not in VALID_TYPES:
        return jsonify({"error": f"Tip {VALID_TYPES} olmalı"}), 400

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE training_content
        SET title=%s, content_type=%s, url_path=%s, duration=%s, target_role_id=%s
        WHERE content_id=%s
        """,
        (title, ctype, data.get("url_path") or None,
         int(data.get("duration") or 0),
         data.get("target_role_id") or None, cid),
    )
    if cur.rowcount == 0:
        conn.rollback(); cur.close(); conn.close()
        return jsonify({"error": "İçerik bulunamadı"}), 404
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"content_id": cid})


@training_bp.route("/training-content/<int:cid>", methods=["DELETE"])
@role_required("admin", "manager")
def delete_content(cid):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM training_content WHERE content_id=%s", (cid,))
    if cur.rowcount == 0:
        conn.rollback(); cur.close(); conn.close()
        return jsonify({"error": "İçerik bulunamadı"}), 404
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"ok": True})


# ---------- Assignments ----------

@training_bp.route("/training-assignments/", methods=["GET"])
@role_required("admin", "manager")
def list_assignments():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    dept_filter = manager_scope()
    base_sql = """
        SELECT a.*, u.username, tc.title, tc.content_type, tc.duration
        FROM assignments a
        JOIN users u ON a.user_id = u.user_id
        JOIN training_content tc ON a.content_id = tc.content_id
    """
    if dept_filter is not None:
        cur.execute(base_sql + " WHERE u.department_id = %s ORDER BY a.assignment_id DESC", (dept_filter,))
    else:
        cur.execute(base_sql + " ORDER BY a.assignment_id DESC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


@training_bp.route("/training-assignments/", methods=["POST"])
@role_required("admin", "manager")
def create_assignment():
    data = request.get_json(silent=True) or {}
    content_id = data.get("content_id")
    user_ids = data.get("user_ids") or []
    reason = data.get("assigned_reason") or "Manuel"
    due_date = data.get("due_date") or None

    if not content_id or not user_ids:
        return jsonify({"error": "content_id ve user_ids gerekli"}), 400

    conn = get_connection()
    cur = conn.cursor()
    dept_filter = manager_scope()
    if dept_filter is not None:
        cur.execute("SELECT user_id FROM users WHERE user_id = ANY(%s) AND department_id = %s",
                    (user_ids, dept_filter))
        allowed = {r[0] for r in cur.fetchall()}
        user_ids = [u for u in user_ids if u in allowed]
        if not user_ids:
            cur.close(); conn.close()
            return jsonify({"error": "Sadece kendi departmanınızdaki kullanıcılara atama yapabilirsiniz"}), 403
    created = 0
    for uid in user_ids:
        # aynı içerik aynı kullanıcıya birden fazla atanmasın (tamamlanmamışsa)
        cur.execute(
            "SELECT 1 FROM assignments WHERE user_id=%s AND content_id=%s AND completion_status=FALSE",
            (uid, content_id),
        )
        if cur.fetchone():
            continue
        cur.execute(
            """
            INSERT INTO assignments (user_id, content_id, due_date, progress, completion_status, assigned_reason)
            VALUES (%s, %s, %s, 0, FALSE, %s)
            """,
            (uid, content_id, due_date, reason),
        )
        created += 1
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"created": created}), 201


@training_bp.route("/training-assignments/auto", methods=["POST"])
@role_required("admin", "manager")
def auto_assign():
    """YGB 3.2.3.4.3 + 3.2.4.3.1 — son anket sonuçlarındaki zayıf kullanıcılara
    rolüne uygun eğitim içeriği önerip atar."""
    THRESHOLD = 70.0
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    dept_filter = manager_scope()

    # her kullanıcının son skorları
    if dept_filter is not None:
        cur.execute(
            """
            SELECT DISTINCT ON (ua.user_id)
                   ua.user_id, u.role_id,
                   s.knowledge_score, s.behavior_score, s.total_score
            FROM user_assessments ua
            JOIN users u ON u.user_id = ua.user_id
            JOIN individual_scores s ON s.assessment_id = ua.assessment_id
            WHERE ua.status='Completed' AND u.department_id = %s
            ORDER BY ua.user_id, s.analysis_date DESC NULLS LAST, s.score_id DESC
            """,
            (dept_filter,),
        )
    else:
        cur.execute(
            """
            SELECT DISTINCT ON (ua.user_id)
                   ua.user_id, u.role_id,
                   s.knowledge_score, s.behavior_score, s.total_score
            FROM user_assessments ua
            JOIN users u ON u.user_id = ua.user_id
            JOIN individual_scores s ON s.assessment_id = ua.assessment_id
            WHERE ua.status='Completed'
            ORDER BY ua.user_id, s.analysis_date DESC NULLS LAST, s.score_id DESC
            """
        )
    weak_users = [r for r in cur.fetchall() if (r["total_score"] or 0) < THRESHOLD]

    # rol bazlı eğitim içerikleri
    cur.execute("SELECT * FROM training_content")
    contents = cur.fetchall()

    created = 0
    skipped = 0
    for u in weak_users:
        # önce rolüne uyan, yoksa generic (target_role_id NULL) içerik
        candidates = [c for c in contents if c["target_role_id"] == u["role_id"]] \
            or [c for c in contents if c["target_role_id"] is None]
        if not candidates:
            skipped += 1
            continue
        for c in candidates:
            cur.execute(
                "SELECT 1 FROM assignments WHERE user_id=%s AND content_id=%s AND completion_status=FALSE",
                (u["user_id"], c["content_id"]),
            )
            if cur.fetchone():
                continue
            reason = "Düşük toplam skor"
            if u["knowledge_score"] is not None and float(u["knowledge_score"]) < THRESHOLD:
                reason = "Bilgi alanında gelişim ihtiyacı"
            elif u["behavior_score"] is not None and float(u["behavior_score"]) < THRESHOLD:
                reason = "Davranış alanında gelişim ihtiyacı"
            cur.execute(
                """
                INSERT INTO assignments (user_id, content_id, progress, completion_status, assigned_reason)
                VALUES (%s, %s, 0, FALSE, %s)
                """,
                (u["user_id"], c["content_id"], reason),
            )
            created += 1
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"created": created, "skipped_users": skipped, "evaluated": len(weak_users)})


@training_bp.route("/training-assignments/my", methods=["GET"])
@login_required
def my_assignments():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT a.assignment_id, a.progress, a.completion_status, a.assigned_reason, a.due_date,
               tc.content_id, tc.title, tc.content_type, tc.url_path, tc.duration
        FROM assignments a
        JOIN training_content tc ON a.content_id = tc.content_id
        WHERE a.user_id = %s
        ORDER BY a.completion_status ASC, a.assignment_id DESC
        """,
        (g.user_id,),
    )
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


@training_bp.route("/training-assignments/<int:aid>/progress", methods=["PUT"])
@login_required
def update_progress(aid):
    data = request.get_json(silent=True) or {}
    progress = max(0, min(100, int(data.get("progress") or 0)))
    completed = progress >= 100

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM assignments WHERE assignment_id=%s", (aid,))
    row = cur.fetchone()
    if not row:
        cur.close(); conn.close()
        return jsonify({"error": "Atama bulunamadı"}), 404
    if row[0] != g.user_id:
        cur.close(); conn.close()
        return jsonify({"error": "Yetkisiz"}), 403

    cur.execute(
        "UPDATE assignments SET progress=%s, completion_status=%s WHERE assignment_id=%s",
        (progress, completed, aid),
    )
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"progress": progress, "completed": completed})


@training_bp.route("/training-assignments/<int:aid>", methods=["DELETE"])
@role_required("admin", "manager")
def delete_assignment(aid):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM assignments WHERE assignment_id=%s", (aid,))
    if cur.rowcount == 0:
        conn.rollback(); cur.close(); conn.close()
        return jsonify({"error": "Atama bulunamadı"}), 404
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"ok": True})
