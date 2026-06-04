import os
import datetime
from functools import wraps
import jwt
import bcrypt
from flask import request, jsonify, g
from dotenv import load_dotenv

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret")
JWT_ALGO = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "30"))


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def generate_token(user_id: int, role_name: str, department_id=None) -> str:
    payload = {
        "user_id": user_id,
        "role": role_name,
        "department_id": department_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=JWT_EXPIRE_MINUTES),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_token(token: str):
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "Yetkilendirme başlığı eksik"}), 401
        token = auth.split(" ", 1)[1].strip()
        try:
            payload = decode_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Oturum süresi doldu"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Geçersiz token"}), 401
        g.user_id = payload["user_id"]
        g.role = payload.get("role")
        g.department_id = payload.get("department_id")
        return fn(*args, **kwargs)
    return wrapper


def manager_scope():
    """Manager rolündeki kullanıcılar için departman ID'si döner; admin için None.
    None = filtreleme yapma (tüm veri); int = sadece bu departman."""
    if g.role == "manager":
        return g.department_id
    return None


def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if g.role not in allowed_roles:
                return jsonify({"error": "Bu işlem için yetkiniz yok"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
