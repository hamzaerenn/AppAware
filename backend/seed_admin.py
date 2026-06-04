"""İlk admin kullanıcısını oluşturur."""
from database import get_connection
from auth import hash_password

ADMIN_USERNAME = "admin"
ADMIN_EMAIL = "admin@appaware.local"
ADMIN_PASSWORD = "Admin123!"  # ilk girişten sonra değiştirilmeli


def seed_admin():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT role_id FROM roles WHERE role_name = 'admin'")
    row = cur.fetchone()
    if not row:
        print("HATA: önce seed_roles.py çalıştırılmalı.")
        return
    role_id = row[0]

    cur.execute("SELECT user_id FROM users WHERE username = %s", (ADMIN_USERNAME,))
    if cur.fetchone():
        print(f"'{ADMIN_USERNAME}' zaten mevcut, atlanıyor.")
        cur.close()
        conn.close()
        return

    cur.execute(
        """
        INSERT INTO users (username, email, password_hash, role_id, status)
        VALUES (%s, %s, %s, %s, TRUE)
        """,
        (ADMIN_USERNAME, ADMIN_EMAIL, hash_password(ADMIN_PASSWORD), role_id),
    )
    conn.commit()
    cur.close()
    conn.close()
    print(f"Admin oluşturuldu: kullanıcı='{ADMIN_USERNAME}' parola='{ADMIN_PASSWORD}'")


if __name__ == "__main__":
    seed_admin()
