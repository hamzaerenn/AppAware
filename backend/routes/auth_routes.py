import datetime
import psycopg2.extras
from flask import Blueprint, request, jsonify, g
from database import get_connection
from auth import verify_password, generate_token, login_required
from audit import log_event

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
_failed_attempts = {}  # username -> {"count": int, "locked_until": datetime}


def _is_locked(username):
    rec = _failed_attempts.get(username)
    if not rec:
        return False
    locked_until = rec.get("locked_until")
    if locked_until and datetime.datetime.utcnow() < locked_until:
        return True
    return False


def _register_failure(username):
    rec = _failed_attempts.setdefault(username, {"count": 0, "locked_until": None})
    rec["count"] += 1
    if rec["count"] >= MAX_FAILED_ATTEMPTS:
        rec["locked_until"] = datetime.datetime.utcnow() + datetime.timedelta(minutes=LOCKOUT_MINUTES)
        rec["count"] = 0


def _clear_failures(username):
    _failed_attempts.pop(username, None)


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Kullanıcı adı ve parola gerekli"}), 400

    if _is_locked(username):
        log_event("LOGIN_LOCKED", username=username, detail="Account temporarily locked")
        return jsonify({"error": f"Hesap geçici olarak kilitlendi. {LOCKOUT_MINUTES} dakika sonra tekrar deneyin."}), 423

    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT u.user_id, u.username, u.email, u.password_hash, u.status,
               u.department_id, r.role_id, r.role_name
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.role_id
        WHERE u.username = %s
        """,
        (username,),
    )
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user or not user["status"] or not verify_password(password, user["password_hash"]):
        _register_failure(username)
        log_event("LOGIN_FAILED", username=username,
                  detail="Invalid credentials" if user else "User not found")
        return jsonify({"error": "Geçersiz kullanıcı adı veya parola"}), 401

    _clear_failures(username)
    log_event("LOGIN_SUCCESS", username=username, user_id=user["user_id"])

    # last_login güncelle
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE user_id = %s", (user["user_id"],))
    conn.commit()
    cur.close()
    conn.close()

    token = generate_token(user["user_id"], user["role_name"] or "user",
                           department_id=user["department_id"])
    return jsonify({
        "token": token,
        "user": {
            "user_id": user["user_id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role_name"],
            "department_id": user["department_id"],
        },
    })


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT u.user_id, u.username, u.email, u.department_id, u.last_login,
               r.role_name, d.department_name
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.role_id
        LEFT JOIN departments d ON u.department_id = d.department_id
        WHERE u.user_id = %s
        """,
        (g.user_id,),
    )
    user = cur.fetchone()
    cur.close()
    conn.close()
    if not user:
        return jsonify({"error": "Kullanıcı bulunamadı"}), 404
    return jsonify(user)
