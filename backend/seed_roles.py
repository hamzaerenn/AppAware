"""YGB 3.2.1.2: RBAC rollerini oluşturur."""
import json
from database import get_connection

ROLES = [
    ("admin", {"description": "Sistem Yöneticisi - tüm yetkiler", "all": True}),
    ("manager", {"description": "Yönetici (BG/İK) - departman raporları, eğitim atama"}),
    ("user", {"description": "Son Kullanıcı (Çalışan) - kendi profili ve atanan eğitimler"}),
]


def seed_roles():
    conn = get_connection()
    cur = conn.cursor()
    for name, perms in ROLES:
        cur.execute(
            """
            INSERT INTO roles (role_name, permissions)
            VALUES (%s, %s)
            ON CONFLICT (role_name) DO UPDATE SET permissions = EXCLUDED.permissions
            """,
            (name, json.dumps(perms)),
        )
    conn.commit()
    cur.close()
    conn.close()
    print(f"{len(ROLES)} rol eklendi/güncellendi.")


if __name__ == "__main__":
    seed_roles()
