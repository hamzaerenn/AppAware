import psycopg2
import psycopg2.extras
from flask import Blueprint, request, jsonify, g
from database import get_connection
from auth import login_required, role_required, manager_scope

assessments_bp = Blueprint("assessments", __name__, url_prefix="/api/assessments")


# ---------- Yönetici işlemleri ----------

@assessments_bp.route("/assign", methods=["POST"])
@role_required("admin", "manager")
def assign():
    """Bir soru setini bir veya birden fazla kullanıcıya atar."""
    data = request.get_json(silent=True) or {}
    set_id = data.get("set_id")
    user_ids = data.get("user_ids") or []
    if not set_id or not user_ids:
        return jsonify({"error": "set_id ve user_ids gerekli"}), 400

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM question_sets WHERE set_id=%s AND is_active=TRUE", (set_id,))
    if cur.fetchone() is None:
        cur.close(); conn.close()
        return jsonify({"error": "Aktif soru seti bulunamadı"}), 404

    dept_filter = manager_scope()
    if dept_filter is not None:
        cur.execute(
            "SELECT user_id FROM users WHERE user_id = ANY(%s) AND department_id = %s",
            (user_ids, dept_filter),
        )
        allowed = {r[0] for r in cur.fetchall()}
        user_ids = [u for u in user_ids if u in allowed]
        if not user_ids:
            cur.close(); conn.close()
            return jsonify({"error": "Sadece kendi departmanınızdaki kullanıcılara atama yapabilirsiniz"}), 403

    created = []
    for uid in user_ids:
        # zaten devam eden ataması varsa atla
        cur.execute(
            """
            SELECT assessment_id FROM user_assessments
            WHERE user_id=%s AND set_id=%s AND status='InProgress'
            """,
            (uid, set_id),
        )
        if cur.fetchone():
            continue
        cur.execute(
            """
            INSERT INTO user_assessments (user_id, set_id, status, start_time)
            VALUES (%s, %s, 'InProgress', CURRENT_TIMESTAMP) RETURNING assessment_id
            """,
            (uid, set_id),
        )
        created.append(cur.fetchone()[0])
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"created": created}), 201


@assessments_bp.route("/", methods=["GET"])
@role_required("admin", "manager")
def list_all():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    dept_filter = manager_scope()
    base_sql = """
        SELECT ua.assessment_id, ua.status, ua.start_time, ua.end_time,
               u.user_id, u.username, qs.set_id, qs.set_name,
               s.knowledge_score, s.behavior_score, s.total_score
        FROM user_assessments ua
        JOIN users u ON ua.user_id = u.user_id
        JOIN question_sets qs ON ua.set_id = qs.set_id
        LEFT JOIN individual_scores s ON s.assessment_id = ua.assessment_id
    """
    if dept_filter is not None:
        cur.execute(base_sql + " WHERE u.department_id = %s ORDER BY ua.assessment_id DESC", (dept_filter,))
    else:
        cur.execute(base_sql + " ORDER BY ua.assessment_id DESC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


# ---------- Son Kullanıcı (KEM) işlemleri ----------

@assessments_bp.route("/my", methods=["GET"])
@login_required
def my_assessments():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT ua.assessment_id, ua.status, ua.start_time, ua.end_time,
               qs.set_id, qs.set_name, qs.description, qs.category,
               s.total_score
        FROM user_assessments ua
        JOIN question_sets qs ON ua.set_id = qs.set_id
        LEFT JOIN individual_scores s ON s.assessment_id = ua.assessment_id
        WHERE ua.user_id = %s
        ORDER BY ua.assessment_id DESC
        """,
        (g.user_id,),
    )
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


@assessments_bp.route("/<int:assessment_id>", methods=["GET"])
@login_required
def get_for_taking(assessment_id):
    """Kullanıcı anketi çözmek için açar — doğru cevaplar GİZLENİR."""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT ua.*, qs.set_name, qs.description, qs.category
        FROM user_assessments ua
        JOIN question_sets qs ON ua.set_id = qs.set_id
        WHERE ua.assessment_id = %s
        """,
        (assessment_id,),
    )
    a = cur.fetchone()
    if not a:
        cur.close(); conn.close()
        return jsonify({"error": "Atama bulunamadı"}), 404
    if a["user_id"] != g.user_id and g.role not in ("admin", "manager"):
        cur.close(); conn.close()
        return jsonify({"error": "Yetkisiz"}), 403

    cur.execute(
        "SELECT question_id, question_text, question_type, weight, difficulty_level FROM questions WHERE set_id=%s ORDER BY question_id",
        (a["set_id"],),
    )
    questions = cur.fetchall()
    if questions:
        ids = [q["question_id"] for q in questions]
        cur.execute(
            "SELECT answer_id, question_id, option_text FROM answers WHERE question_id = ANY(%s) ORDER BY answer_id",
            (ids,),
        )
        answers = cur.fetchall()
        by_q = {}
        for ans in answers:
            by_q.setdefault(ans["question_id"], []).append(ans)
        for q in questions:
            q["answers"] = by_q.get(q["question_id"], [])
    a["questions"] = questions

    cur.close(); conn.close()
    return jsonify(a)


@assessments_bp.route("/<int:assessment_id>/submit", methods=["POST"])
@login_required
def submit(assessment_id):
    """Cevapları kaydeder ve skor hesaplar."""
    data = request.get_json(silent=True) or {}
    answers = data.get("answers") or []  # [{question_id, answer_id, response_time?}]

    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM user_assessments WHERE assessment_id=%s", (assessment_id,))
    a = cur.fetchone()
    if not a:
        cur.close(); conn.close()
        return jsonify({"error": "Atama bulunamadı"}), 404
    if a["user_id"] != g.user_id:
        cur.close(); conn.close()
        return jsonify({"error": "Bu atama size ait değil"}), 403
    if a["status"] == "Completed":
        cur.close(); conn.close()
        return jsonify({"error": "Bu anket zaten tamamlanmış"}), 400

    # set'in tüm sorularını çek (tip bilgisi için)
    cur.execute(
        "SELECT question_id, question_type, weight FROM questions WHERE set_id=%s",
        (a["set_id"],),
    )
    qs = {q["question_id"]: q for q in cur.fetchall()}
    if not qs:
        cur.close(); conn.close()
        return jsonify({"error": "Soru seti boş"}), 400

    # YGB 3.2.2.5.1: tüm sorular cevaplanmadıysa skor hesaplama
    answered_qids = {a_["question_id"] for a_ in answers if a_.get("answer_id")}
    if not set(qs.keys()).issubset(answered_qids):
        # kısmi ilerleme kaydet ama skor üretme
        cur.execute("DELETE FROM user_answers WHERE assessment_id=%s", (assessment_id,))
        for ans in answers:
            if ans.get("answer_id"):
                cur.execute(
                    """
                    INSERT INTO user_answers (assessment_id, question_id, answer_id, response_time)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (assessment_id, ans["question_id"], ans["answer_id"], ans.get("response_time") or None),
                )
        conn.commit()
        cur.close(); conn.close()
        return jsonify({"error": "Tüm sorular cevaplanmadan tamamlanamaz", "saved_partial": True}), 400

    # tüm cevap puanlarını çek
    answer_ids = [a_["answer_id"] for a_ in answers]
    cur.execute(
        "SELECT answer_id, question_id, score_point FROM answers WHERE answer_id = ANY(%s)",
        (answer_ids,),
    )
    answer_map = {row["answer_id"]: row for row in cur.fetchall()}

    # skoru hesapla — her soru tipi için ayrı
    knowledge_max = behavior_max = 0
    knowledge_got = behavior_got = 0
    knowledge_weight_sum = behavior_weight_sum = 0.0

    # her sorunun max puanını bul
    cur.execute(
        "SELECT question_id, MAX(score_point) AS max_pt FROM answers WHERE question_id = ANY(%s) GROUP BY question_id",
        (list(qs.keys()),),
    )
    max_pts = {row["question_id"]: row["max_pt"] or 0 for row in cur.fetchall()}

    cur.execute("DELETE FROM user_answers WHERE assessment_id=%s", (assessment_id,))
    for ans in answers:
        qid = ans["question_id"]
        aid = ans["answer_id"]
        if qid not in qs or aid not in answer_map:
            continue
        cur.execute(
            """
            INSERT INTO user_answers (assessment_id, question_id, answer_id, response_time)
            VALUES (%s, %s, %s, %s)
            """,
            (assessment_id, qid, aid, ans.get("response_time") or None),
        )
        q = qs[qid]
        weight = float(q["weight"] or 1.0)
        got = float(answer_map[aid]["score_point"] or 0) * weight
        mx = float(max_pts.get(qid, 0) or 0) * weight
        if q["question_type"] == "behavior":
            behavior_got += got
            behavior_max += mx
            behavior_weight_sum += weight
        else:
            knowledge_got += got
            knowledge_max += mx
            knowledge_weight_sum += weight

    knowledge_score = round((knowledge_got / knowledge_max) * 100, 2) if knowledge_max else 0
    behavior_score = round((behavior_got / behavior_max) * 100, 2) if behavior_max else 0
    total_max = knowledge_max + behavior_max
    total_score = round(((knowledge_got + behavior_got) / total_max) * 100, 2) if total_max else 0

    # tamamla
    cur.execute(
        "UPDATE user_assessments SET status='Completed', end_time=CURRENT_TIMESTAMP WHERE assessment_id=%s",
        (assessment_id,),
    )
    cur.execute(
        """
        INSERT INTO individual_scores (assessment_id, knowledge_score, behavior_score, total_score)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT DO NOTHING
        """,
        (assessment_id, knowledge_score, behavior_score, total_score),
    )
    conn.commit()
    cur.close(); conn.close()
    return jsonify({
        "knowledge_score": knowledge_score,
        "behavior_score": behavior_score,
        "total_score": total_score,
    })


@assessments_bp.route("/<int:assessment_id>/result", methods=["GET"])
@login_required
def get_result(assessment_id):
    """Bireysel geri bildirim raporu (YGB 3.2.2.4.2)."""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT ua.*, qs.set_name, qs.description, qs.category,
               s.knowledge_score, s.behavior_score, s.total_score, s.analysis_date
        FROM user_assessments ua
        JOIN question_sets qs ON ua.set_id = qs.set_id
        LEFT JOIN individual_scores s ON s.assessment_id = ua.assessment_id
        WHERE ua.assessment_id = %s
        """,
        (assessment_id,),
    )
    a = cur.fetchone()
    if not a:
        cur.close(); conn.close()
        return jsonify({"error": "Atama bulunamadı"}), 404
    if a["user_id"] != g.user_id and g.role not in ("admin", "manager"):
        cur.close(); conn.close()
        return jsonify({"error": "Yetkisiz"}), 403

    # gelişim alanları analizi: hangi tipte/zayıf alanlar
    weaknesses = []
    if a["knowledge_score"] is not None and a["knowledge_score"] < 70:
        weaknesses.append("Bilgi (kavramsal güvenlik bilgisi)")
    if a["behavior_score"] is not None and a["behavior_score"] < 70:
        weaknesses.append("Davranış (güvenli davranış alışkanlıkları)")
    a["development_areas"] = weaknesses

    cur.close(); conn.close()
    return jsonify(a)
