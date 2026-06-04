"""YGB 3.2.1.3 — Audit log yardımcısı."""
from flask import request
from database import get_connection


def log_event(event_type, username=None, user_id=None, detail=None):
    try:
        ip = request.headers.get("X-Forwarded-For", request.remote_addr) or ""
        ua = request.headers.get("User-Agent", "")[:255]
    except RuntimeError:
        ip = ""
        ua = ""

    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO audit_log (event_type, username, user_id, ip_address, user_agent, detail)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (event_type, username, user_id, ip, ua, detail),
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        # audit log yazılamazsa ana akışı bozma
        pass
