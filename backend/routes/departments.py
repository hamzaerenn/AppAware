import psycopg2
import psycopg2.extras
from flask import Blueprint, request, jsonify
from database import get_connection
from auth import role_required

departments_bp = Blueprint("departments", __name__, url_prefix="/api/departments")


@departments_bp.route("/", methods=["GET"])
@role_required("admin", "manager")
def list_departments():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT d.department_id, d.department_name, d.parent_department_id,
               d.manager_id, p.department_name AS parent_name
        FROM departments d
        LEFT JOIN departments p ON d.parent_department_id = p.department_id
        ORDER BY d.department_id
        """
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)


@departments_bp.route("/", methods=["POST"])
@role_required("admin")
def create_department():
    data = request.get_json(silent=True) or {}
    name = (data.get("department_name") or "").strip()
    parent_id = data.get("parent_department_id") or None
    manager_id = data.get("manager_id") or None

    if not name:
        return jsonify({"error": "Departman adı gerekli"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO departments (department_name, parent_department_id, manager_id)
            VALUES (%s, %s, %s) RETURNING department_id
            """,
            (name, parent_id, manager_id),
        )
        new_id = cur.fetchone()[0]
        conn.commit()
        return jsonify({"department_id": new_id, "department_name": name}), 201
    except psycopg2.IntegrityError as e:
        conn.rollback()
        return jsonify({"error": f"Bütünlük hatası: {str(e)}"}), 409
    finally:
        cur.close()
        conn.close()


@departments_bp.route("/<int:dept_id>", methods=["PUT"])
@role_required("admin")
def update_department(dept_id):
    data = request.get_json(silent=True) or {}
    name = (data.get("department_name") or "").strip()
    parent_id = data.get("parent_department_id") or None
    manager_id = data.get("manager_id") or None

    if not name:
        return jsonify({"error": "Departman adı gerekli"}), 400
    if parent_id == dept_id:
        return jsonify({"error": "Bir departman kendisinin üst departmanı olamaz"}), 400

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE departments
        SET department_name = %s, parent_department_id = %s, manager_id = %s
        WHERE department_id = %s
        """,
        (name, parent_id, manager_id, dept_id),
    )
    if cur.rowcount == 0:
        conn.rollback()
        cur.close()
        conn.close()
        return jsonify({"error": "Departman bulunamadı"}), 404
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"department_id": dept_id, "department_name": name})


@departments_bp.route("/<int:dept_id>", methods=["DELETE"])
@role_required("admin")
def delete_department(dept_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM departments WHERE department_id = %s", (dept_id,))
    if cur.rowcount == 0:
        conn.rollback()
        cur.close()
        conn.close()
        return jsonify({"error": "Departman bulunamadı"}), 404
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"ok": True})
