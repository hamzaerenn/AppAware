import psycopg2.extras
from flask import Blueprint, request, jsonify
from database import get_connection
from auth import role_required

audit_bp = Blueprint("audit", __name__, url_prefix="/api/audit")


@audit_bp.route("/", methods=["GET"])
@role_required("admin")
def list_audit():
    limit = min(int(request.args.get("limit", 200)), 1000)
    event_type = request.args.get("event_type")

    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    if event_type:
        cur.execute(
            "SELECT * FROM audit_log WHERE event_type=%s ORDER BY created_at DESC LIMIT %s",
            (event_type, limit),
        )
    else:
        cur.execute(
            "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT %s",
            (limit,),
        )
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)
