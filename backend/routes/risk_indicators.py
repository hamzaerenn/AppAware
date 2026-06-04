import datetime
import psycopg2
import psycopg2.extras
from flask import Blueprint, request, jsonify
from database import get_connection
from auth import role_required, manager_scope

risk_bp = Blueprint("risk_indicators", __name__, url_prefix="/api/risk-indicators")


@risk_bp.route("/", methods=["GET"])
@role_required("admin", "manager")
def list_indicators():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    dept_filter = manager_scope()
    base_sql = """
        SELECT r.indicator_id, r.user_id, u.username, u.department_id,
               d.department_name, r.source_system, r.event_category,
               r.severity, r.occurence_date
        FROM risk_indicators r
        JOIN users u ON r.user_id = u.user_id
        LEFT JOIN departments d ON u.department_id = d.department_id
    """
    if dept_filter is not None:
        cur.execute(base_sql + " WHERE u.department_id = %s ORDER BY r.occurence_date DESC NULLS LAST, r.indicator_id DESC", (dept_filter,))
    else:
        cur.execute(base_sql + " ORDER BY r.occurence_date DESC NULLS LAST, r.indicator_id DESC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


@risk_bp.route("/", methods=["POST"])
@role_required("admin", "manager")
def create_indicator():
    """Tekil veya toplu kayıt; data dict ya da liste olabilir (DSEA simülasyonu)."""
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "JSON gövdesi gerekli"}), 400
    items = payload if isinstance(payload, list) else [payload]

    conn = get_connection()
    cur = conn.cursor()
    created = 0
    try:
        for item in items:
            user_id = item.get("user_id")
            severity = item.get("severity")
            if not user_id or severity is None:
                continue
            occurence = item.get("occurence_date")
            if isinstance(occurence, str):
                try:
                    occurence = datetime.datetime.fromisoformat(occurence.replace("Z", "+00:00"))
                except Exception:
                    occurence = None
            cur.execute(
                """
                INSERT INTO risk_indicators (user_id, source_system, event_category, severity, occurence_date)
                VALUES (%s, %s, %s, %s, COALESCE(%s, CURRENT_TIMESTAMP))
                """,
                (user_id, item.get("source_system") or "MANUAL",
                 item.get("event_category") or "Other",
                 int(severity), occurence),
            )
            created += 1
        conn.commit()
        return jsonify({"created": created}), 201
    except psycopg2.IntegrityError as e:
        conn.rollback()
        return jsonify({"error": f"Veri eşleştirilemedi: {str(e)}"}), 400
    finally:
        cur.close(); conn.close()


@risk_bp.route("/<int:indicator_id>", methods=["DELETE"])
@role_required("admin", "manager")
def delete_indicator(indicator_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM risk_indicators WHERE indicator_id=%s", (indicator_id,))
    if cur.rowcount == 0:
        conn.rollback(); cur.close(); conn.close()
        return jsonify({"error": "Kayıt bulunamadı"}), 404
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"ok": True})
