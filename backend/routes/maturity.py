import psycopg2
import psycopg2.extras
from flask import Blueprint, request, jsonify
from database import get_connection
from auth import role_required, manager_scope

maturity_bp = Blueprint("maturity", __name__, url_prefix="/api/maturity")

# Çok Boyutlu Metodoloji (YGB 3.2.3) varsayılan ağırlıkları
DEFAULT_AWARENESS_WEIGHT = 0.6   # bireysel farkındalık skorunun ağırlığı
DEFAULT_RISK_WEIGHT = 0.4        # operasyonel risk göstergelerinin ağırlığı
RISK_PENALTY_PER_SEVERITY = 5    # her severity birimi 5 puan düşürür (cap 100)


def _compute_for_users(cur, awareness_w, risk_w):
    """Her kullanıcı için entegre skor hesaplar.
    Dönen liste: [{user_id, department_id, awareness, risk_score, integrated, weak_areas}]
    """
    # En son tamamlanan ölçümün skorları
    cur.execute(
        """
        SELECT DISTINCT ON (ua.user_id)
               ua.user_id, u.department_id,
               s.knowledge_score, s.behavior_score, s.total_score
        FROM user_assessments ua
        JOIN users u ON ua.user_id = u.user_id
        JOIN individual_scores s ON s.assessment_id = ua.assessment_id
        WHERE ua.status = 'Completed'
        ORDER BY ua.user_id, s.analysis_date DESC NULLS LAST, s.score_id DESC
        """
    )
    awareness_rows = {r["user_id"]: r for r in cur.fetchall()}

    # Risk severity toplamları (kullanıcı bazlı, son 90 gün)
    cur.execute(
        """
        SELECT user_id, COALESCE(SUM(severity), 0) AS total_sev, COUNT(*) AS event_count
        FROM risk_indicators
        WHERE occurence_date >= NOW() - INTERVAL '90 days'
        GROUP BY user_id
        """
    )
    risk_rows = {r["user_id"]: r for r in cur.fetchall()}

    results = []
    for uid, aw in awareness_rows.items():
        risk = risk_rows.get(uid, {"total_sev": 0, "event_count": 0})
        risk_score = max(0.0, 100.0 - float(risk["total_sev"]) * RISK_PENALTY_PER_SEVERITY)
        awareness_score = float(aw["total_score"] or 0)
        integrated = round(awareness_score * awareness_w + risk_score * risk_w, 2)

        weak = []
        if aw["knowledge_score"] is not None and float(aw["knowledge_score"]) < 70:
            weak.append("Bilgi")
        if aw["behavior_score"] is not None and float(aw["behavior_score"]) < 70:
            weak.append("Davranış")
        if risk_score < 70:
            weak.append("Operasyonel Risk")

        results.append({
            "user_id": uid,
            "department_id": aw["department_id"],
            "awareness_score": round(awareness_score, 2),
            "risk_score": round(risk_score, 2),
            "integrated_score": integrated,
            "event_count": int(risk["event_count"]),
            "weak_areas": weak,
        })
    return results


@maturity_bp.route("/calculate", methods=["POST"])
@role_required("admin", "manager")
def calculate():
    """YGB 3.2.3.3.2: Bütüncül değerlendirme — her kullanıcı ve departman için
    olgunluk skoru hesaplanır, maturity_scores tablosuna yazılır."""
    data = request.get_json(silent=True) or {}
    awareness_w = float(data.get("awareness_weight", DEFAULT_AWARENESS_WEIGHT))
    risk_w = float(data.get("risk_weight", DEFAULT_RISK_WEIGHT))
    total = awareness_w + risk_w
    if total <= 0:
        return jsonify({"error": "Ağırlıklar geçersiz"}), 400
    awareness_w /= total
    risk_w /= total

    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    user_results = _compute_for_users(cur, awareness_w, risk_w)

    method = f"awareness={awareness_w:.2f}+risk={risk_w:.2f}"
    # önceki snapshot'ı temizleyip yeniden yaz
    cur.execute("DELETE FROM maturity_scores")
    user_count = 0
    for r in user_results:
        cur.execute(
            """
            INSERT INTO maturity_scores (user_id, department_id, integrated_score,
                                         trend_direction, calculation_method)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (r["user_id"], r["department_id"], r["integrated_score"], None, method),
        )
        user_count += 1

    # Departman bazlı ortalama
    cur.execute(
        """
        SELECT d.department_id, d.department_name,
               AVG(ms.integrated_score)::numeric(6,2) AS dept_score,
               COUNT(ms.maturity_id) AS user_count
        FROM departments d
        LEFT JOIN maturity_scores ms ON ms.department_id = d.department_id
        GROUP BY d.department_id, d.department_name
        ORDER BY d.department_id
        """
    )
    dept_rows = cur.fetchall()

    if user_results:
        corp_score = round(sum(r["integrated_score"] for r in user_results) / len(user_results), 2)
    else:
        corp_score = 0.0

    conn.commit()
    cur.close(); conn.close()
    return jsonify({
        "corporate_score": corp_score,
        "user_count": user_count,
        "user_results": user_results,
        "departments": dept_rows,
        "method": method,
    })


@maturity_bp.route("/latest", methods=["GET"])
@role_required("admin", "manager")
def latest():
    """En son hesaplanmış kurumsal + departman + kullanıcı skorlarını döner."""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    dept_filter = manager_scope()

    if dept_filter is not None:
        cur.execute(
            "SELECT COUNT(*) AS c, AVG(integrated_score)::numeric(6,2) AS avg, MAX(updated_at) AS last_at FROM maturity_scores WHERE department_id = %s",
            (dept_filter,),
        )
    else:
        cur.execute("SELECT COUNT(*) AS c, AVG(integrated_score)::numeric(6,2) AS avg, MAX(updated_at) AS last_at FROM maturity_scores")
    summary = cur.fetchone()

    if dept_filter is not None:
        cur.execute(
            """
            SELECT d.department_id, d.department_name,
                   AVG(ms.integrated_score)::numeric(6,2) AS dept_score,
                   COUNT(ms.maturity_id) AS user_count
            FROM departments d
            LEFT JOIN maturity_scores ms ON ms.department_id = d.department_id
            WHERE d.department_id = %s
            GROUP BY d.department_id, d.department_name
            """,
            (dept_filter,),
        )
    else:
        cur.execute(
            """
            SELECT d.department_id, d.department_name,
                   AVG(ms.integrated_score)::numeric(6,2) AS dept_score,
                   COUNT(ms.maturity_id) AS user_count
            FROM departments d
            LEFT JOIN maturity_scores ms ON ms.department_id = d.department_id
            GROUP BY d.department_id, d.department_name
            ORDER BY d.department_id
            """
        )
    departments = cur.fetchall()

    if dept_filter is not None:
        cur.execute(
            """
            SELECT ms.maturity_id, ms.integrated_score, ms.calculation_method, ms.updated_at,
                   u.user_id, u.username, d.department_name
            FROM maturity_scores ms
            JOIN users u ON ms.user_id = u.user_id
            LEFT JOIN departments d ON ms.department_id = d.department_id
            WHERE ms.department_id = %s
            ORDER BY ms.integrated_score ASC
            """,
            (dept_filter,),
        )
    else:
        cur.execute(
            """
            SELECT ms.maturity_id, ms.integrated_score, ms.calculation_method, ms.updated_at,
                   u.user_id, u.username, d.department_name
            FROM maturity_scores ms
            JOIN users u ON ms.user_id = u.user_id
            LEFT JOIN departments d ON ms.department_id = d.department_id
            ORDER BY ms.integrated_score ASC
            """
        )
    users = cur.fetchall()

    if dept_filter is not None:
        cur.execute(
            """
            SELECT r.event_category, COUNT(*) AS cnt, COALESCE(SUM(r.severity),0) AS sev_total
            FROM risk_indicators r
            JOIN users u ON r.user_id = u.user_id
            WHERE r.occurence_date >= NOW() - INTERVAL '90 days' AND u.department_id = %s
            GROUP BY r.event_category
            ORDER BY sev_total DESC
            """,
            (dept_filter,),
        )
    else:
        cur.execute(
            """
            SELECT r.event_category, COUNT(*) AS cnt, COALESCE(SUM(r.severity),0) AS sev_total
            FROM risk_indicators r
            WHERE r.occurence_date >= NOW() - INTERVAL '90 days'
            GROUP BY r.event_category
            ORDER BY sev_total DESC
            """
        )
    risk_breakdown = cur.fetchall()

    cur.close(); conn.close()
    return jsonify({
        "corporate_score": float(summary["avg"]) if summary["avg"] is not None else 0,
        "user_count": int(summary["c"] or 0),
        "last_calculated": summary["last_at"],
        "departments": departments,
        "users": users,
        "risk_breakdown": risk_breakdown,
    })
