import psycopg2.extras
from flask import Blueprint, jsonify
from database import get_connection
from auth import role_required

roles_bp = Blueprint("roles", __name__, url_prefix="/api/roles")


@roles_bp.route("/", methods=["GET"])
@role_required("admin", "manager")
def list_roles():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT role_id, role_name, permissions FROM roles ORDER BY role_id")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)
