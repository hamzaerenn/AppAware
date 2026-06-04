import re
import psycopg2
import psycopg2.extras
from flask import Blueprint, request, jsonify, g
from database import get_connection
from auth import role_required, hash_password, manager_scope

users_bp = Blueprint("users", __name__, url_prefix="/api/users")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_user_payload(data, require_password=True):
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    role_id = data.get("role_id")
    department_id = data.get("department_id") or None

    if not username:
        return None, "Kullanıcı adı gerekli"
    if not email or not EMAIL_RE.match(email):
        return None, "Geçerli e-posta gerekli"
    if require_password and (not password or len(password) < 8):
        return None, "Parola en az 8 karakter olmalı"
    if not role_id:
        return None, "Rol seçilmeli"

    return {
        "username": username,
        "email": email,
        "password": password,
        "role_id": role_id,
        "department_id": department_id,
    }, None


def _check_refs_exist(cur, role_id, department_id):
    cur.execute("SELECT 1 FROM roles WHERE role_id = %s", (role_id,))
    if cur.fetchone() is None:
        return "Rol bulunamadı"
    if department_id:
        cur.execute("SELECT 1 FROM departments WHERE department_id = %s", (department_id,))
        if cur.fetchone() is None:
            return "Departman bulunamadı"
    return None


@users_bp.route("/", methods=["GET"])
@role_required("admin", "manager")
def list_users():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    dept_filter = manager_scope()
    base_sql = """
        SELECT u.user_id, u.username, u.email, u.status, u.last_login,
               u.role_id, r.role_name,
               u.department_id, d.department_name
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.role_id
        LEFT JOIN departments d ON u.department_id = d.department_id
    """
    if dept_filter is not None:
        cur.execute(base_sql + " WHERE u.department_id = %s ORDER BY u.user_id", (dept_filter,))
    else:
        cur.execute(base_sql + " ORDER BY u.user_id")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)


@users_bp.route("/", methods=["POST"])
@role_required("admin")
def create_user():
    payload, err = _validate_user_payload(request.get_json(silent=True) or {}, require_password=True)
    if err:
        return jsonify({"error": err}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        ref_err = _check_refs_exist(cur, payload["role_id"], payload["department_id"])
        if ref_err:
            return jsonify({"error": ref_err}), 400

        cur.execute(
            """
            INSERT INTO users (username, email, password_hash, role_id, department_id, status)
            VALUES (%s, %s, %s, %s, %s, TRUE) RETURNING user_id
            """,
            (
                payload["username"],
                payload["email"],
                hash_password(payload["password"]),
                payload["role_id"],
                payload["department_id"],
            ),
        )
        new_id = cur.fetchone()[0]
        conn.commit()
        return jsonify({"user_id": new_id, "username": payload["username"]}), 201
    except psycopg2.IntegrityError as e:
        conn.rollback()
        return jsonify({"error": "Kullanıcı adı veya e-posta zaten kullanılıyor"}), 409
    finally:
        cur.close()
        conn.close()


@users_bp.route("/<int:user_id>", methods=["PUT"])
@role_required("admin")
def update_user(user_id):
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    role_id = data.get("role_id")
    department_id = data.get("department_id") or None
    status = data.get("status")
    new_password = data.get("password")

    if not username:
        return jsonify({"error": "Kullanıcı adı gerekli"}), 400
    if not email or not EMAIL_RE.match(email):
        return jsonify({"error": "Geçerli e-posta gerekli"}), 400
    if not role_id:
        return jsonify({"error": "Rol seçilmeli"}), 400
    if new_password and len(new_password) < 8:
        return jsonify({"error": "Parola en az 8 karakter olmalı"}), 400

    conn = get_connection()
    cur = conn.cursor()
    try:
        ref_err = _check_refs_exist(cur, role_id, department_id)
        if ref_err:
            return jsonify({"error": ref_err}), 400

        if new_password:
            cur.execute(
                """
                UPDATE users SET username=%s, email=%s, role_id=%s, department_id=%s,
                                 status=%s, password_hash=%s
                WHERE user_id=%s
                """,
                (username, email, role_id, department_id,
                 bool(status) if status is not None else True,
                 hash_password(new_password), user_id),
            )
        else:
            cur.execute(
                """
                UPDATE users SET username=%s, email=%s, role_id=%s, department_id=%s,
                                 status=%s
                WHERE user_id=%s
                """,
                (username, email, role_id, department_id,
                 bool(status) if status is not None else True, user_id),
            )
        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({"error": "Kullanıcı bulunamadı"}), 404
        conn.commit()
        return jsonify({"user_id": user_id, "username": username})
    except psycopg2.IntegrityError:
        conn.rollback()
        return jsonify({"error": "Kullanıcı adı veya e-posta zaten kullanılıyor"}), 409
    finally:
        cur.close()
        conn.close()


@users_bp.route("/<int:user_id>", methods=["DELETE"])
@role_required("admin")
def delete_user(user_id):
    if user_id == g.user_id:
        return jsonify({"error": "Kendi hesabınızı silemezsiniz"}), 400

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
    if cur.rowcount == 0:
        conn.rollback()
        cur.close()
        conn.close()
        return jsonify({"error": "Kullanıcı bulunamadı"}), 404
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"ok": True})
