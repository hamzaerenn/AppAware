"""Zengin demo verisi: departmanlar, kullanıcılar, soru setleri, tamamlanmış
anketler + skorlar, çok sayıda risk olayı, eğitim içerikleri + atamalar +
ilerlemeler. Dashboard ve raporların dolu görünmesi için.

Kullanım:
    python seed_demo.py
    python seed_demo.py --reset      # önce demo verisini siler

Idempotent: yeniden çalıştırılabilir, var olan kayıtları çoğaltmaz.
"""
import sys
import random
import datetime
from database import get_connection
from auth import hash_password

random.seed(42)

DEPARTMENTS = [
    ("Bilgi Teknolojileri", None),
    ("İnsan Kaynakları", None),
    ("Pazarlama", None),
    ("Finans", None),
    ("Operasyon", None),
    ("Hukuk & Uyum", None),
]

# (username, ad-soyad, role, department, parola)
USERS = [
    # Yöneticiler
    ("manager1",  "Selin Yılmaz",     "manager", "İnsan Kaynakları"),
    ("manager2",  "Burak Demir",      "manager", "Bilgi Teknolojileri"),
    # BT
    ("ahmet",     "Ahmet Şahin",      "user",    "Bilgi Teknolojileri"),
    ("emre",      "Emre Yıldız",      "user",    "Bilgi Teknolojileri"),
    ("can",       "Can Aslan",        "user",    "Bilgi Teknolojileri"),
    # İK
    ("ayse",      "Ayşe Kaya",        "user",    "İnsan Kaynakları"),
    ("merve",     "Merve Polat",      "user",    "İnsan Kaynakları"),
    # Pazarlama
    ("mehmet",    "Mehmet Öz",        "user",    "Pazarlama"),
    ("hakan",     "Hakan Çetin",      "user",    "Pazarlama"),
    ("derya",     "Derya Aksoy",      "user",    "Pazarlama"),
    # Finans
    ("zeynep",    "Zeynep Acar",      "user",    "Finans"),
    ("oguz",      "Oğuz Erdem",       "user",    "Finans"),
    ("nazli",     "Nazlı Tunç",       "user",    "Finans"),
    # Operasyon
    ("baris",     "Barış Koç",        "user",    "Operasyon"),
    ("elif",      "Elif Gül",         "user",    "Operasyon"),
    ("kerem",     "Kerem Demirci",    "user",    "Operasyon"),
    # Hukuk
    ("seda",      "Seda Aydın",       "user",    "Hukuk & Uyum"),
    ("tolga",     "Tolga Bayrak",     "user",    "Hukuk & Uyum"),
]
DEFAULT_PASSWORD = "Demo1234"


# ----------- Soru Setleri -----------

QUESTION_SETS = [
    {
        "set_name": "Temel Bilgi Güvenliği Farkındalığı",
        "description": "Oltalama, parola güvenliği ve veri sızıntısı temel davranışları.",
        "category": "Genel",
        "questions": [
            {
                "text": "Aşağıdakilerden hangisi güçlü bir paroladır?", "type": "knowledge",
                "weight": 1.0, "difficulty": 1,
                "answers": [("123456", False, 0), ("Adınız + doğum yılınız", False, 0),
                           ("Tr#9!fK_2pLm", True, 5), ("password", False, 0)],
            },
            {
                "text": "Tanımadığınız bir kişiden gelen e-postadaki linke ne yaparsınız?", "type": "behavior",
                "weight": 1.5, "difficulty": 2,
                "answers": [("Hemen tıklarım", False, 0), ("Eki indiririm", False, 0),
                           ("Doğrulamadan tıklamam, BG ekibine bildiririm", True, 5),
                           ("Forward ederim", False, 0)],
            },
            {
                "text": "İki faktörlü kimlik doğrulamanın amacı nedir?", "type": "knowledge",
                "weight": 1.0, "difficulty": 1,
                "answers": [("Parolayı hatırlamayı kolaylaştırmak", False, 0),
                           ("Parola çalınsa bile hesabı korumak", True, 5),
                           ("Daha hızlı giriş", False, 0), ("Paylaşıma yardımcı olmak", False, 0)],
            },
            {
                "text": "USB bellek bulduğunuzda ne yaparsınız?", "type": "behavior",
                "weight": 1.5, "difficulty": 2,
                "answers": [("Bilgisayarıma takarım", False, 0), ("Sahibini bulmak için içeriğe bakarım", False, 1),
                           ("BG ekibine teslim ederim, takmam", True, 5), ("Eve götürür kullanırım", False, 0)],
            },
            {
                "text": "Şirket verilerini özel e-postaya göndermek...", "type": "behavior",
                "weight": 2.0, "difficulty": 3,
                "answers": [("Çalışmayı kolaylaştırır", False, 0),
                           ("Politika ihlalidir, yapılmaz", True, 5),
                           ("Patron izniyle olur", False, 1), ("Şifreliyse sorun değil", False, 1)],
            },
        ],
    },
    {
        "set_name": "Oltalama (Phishing) Saldırıları",
        "description": "Oltalama saldırılarını tanıma ve müdahale.",
        "category": "Phishing",
        "questions": [
            {
                "text": "Bir e-posta size 'hesabınız 24 saatte kapanacak, hemen tıklayın' diyor. Bu en muhtemel ne?",
                "type": "knowledge", "weight": 1.0, "difficulty": 1,
                "answers": [("Geçerli bir bildirim", False, 0),
                           ("Aciliyet hissi yaratan oltalama", True, 5),
                           ("Bayram tebriği", False, 0), ("Spam değil önemli", False, 0)],
            },
            {
                "text": "Tıklamadan önce link gerçek mi nasıl anlarsınız?", "type": "knowledge",
                "weight": 1.5, "difficulty": 2,
                "answers": [("URL'i hover ile incelemek", True, 5),
                           ("Mailin gönderenini sormak", False, 2),
                           ("Hemen tıklayıp dönüş yapmak", False, 0),
                           ("Anti-virüs zaten korur", False, 0)],
            },
            {
                "text": "Yöneticinizden gelen ve ödeme talep eden ani bir mail aldınız. Doğru tepki?",
                "type": "behavior", "weight": 2.0, "difficulty": 3,
                "answers": [("Hemen ödeme yaparım", False, 0),
                           ("Yöneticiyi farklı bir kanaldan arar, doğrularım", True, 5),
                           ("Ekibe forward ederim", False, 1),
                           ("Yok sayarım", False, 0)],
            },
            {
                "text": "Spear phishing nedir?", "type": "knowledge",
                "weight": 1.0, "difficulty": 2,
                "answers": [("Genel toplu spam", False, 0),
                           ("Kişiye/role özel hedefli oltalama", True, 5),
                           ("Mızrak ile balık tutma", False, 0),
                           ("Reklam maili", False, 0)],
            },
        ],
    },
    {
        "set_name": "KVKK & Veri Gizliliği",
        "description": "Kişisel veriler, KVKK temel ilkeleri ve günlük uygulamalar.",
        "category": "Uyumluluk",
        "questions": [
            {
                "text": "KVKK'da kişisel veri neyi ifade eder?", "type": "knowledge",
                "weight": 1.0, "difficulty": 1,
                "answers": [("Sadece TC kimlik no", False, 1),
                           ("Kimliği belirli/ belirlenebilir kişiye ait her bilgi", True, 5),
                           ("Sadece sağlık bilgisi", False, 0),
                           ("İnternet IP adresi değildir", False, 0)],
            },
            {
                "text": "Ekran kilidi alışkanlığı neden önemlidir?", "type": "behavior",
                "weight": 1.5, "difficulty": 1,
                "answers": [("Önemsiz", False, 0),
                           ("Yetkisiz erişimi engeller, KVKK uyumu sağlar", True, 5),
                           ("Sadece şık görünür", False, 0),
                           ("Sadece dizüstüde gerekir", False, 0)],
            },
            {
                "text": "Kişisel veri ihlali fark ettiğinizde nasıl davranırsınız?",
                "type": "behavior", "weight": 2.0, "difficulty": 3,
                "answers": [("Görmezden gelirim", False, 0),
                           ("BG ve KVKK irtibat ekibine derhal bildiririm", True, 5),
                           ("Sosyal medyada paylaşırım", False, 0),
                           ("Sadece arkadaşıma söylerim", False, 0)],
            },
        ],
    },
]


TRAINING_CONTENTS = [
    ("Parola Güvenliği 101",                "Article", "https://example.com/parola",       5,  "user"),
    ("Oltalama Saldırılarını Tanıma",       "Video",   "https://example.com/oltalama",     8,  "user"),
    ("KVKK ve Veri Gizliliği Temelleri",    "PDF",     "https://example.com/kvkk",         12, None),
    ("Yönetici için Olay Müdahalesi",       "Article", "https://example.com/incident",     15, "manager"),
    ("Sosyal Mühendislik Senaryoları",      "Video",   "https://example.com/socialeng",    10, "user"),
    ("Güvenli E-posta Kullanımı",           "SCORM",   "https://example.com/email",        7,  None),
    ("Mobil Cihaz Güvenliği",               "Article", "https://example.com/mobile",       6,  "user"),
    ("Şüpheli Olayı Raporlama",             "Quiz",    "https://example.com/report",       4,  None),
]


RISK_CATEGORIES = ["Phishing Click", "Unauthorized Access", "Data Leak", "Malware", "Policy Violation"]
RISK_SOURCES = ["SIEM", "DLP", "EDR"]


# ----------- DB yardımcıları -----------

def get_or_create_department(cur, name):
    cur.execute("SELECT department_id FROM departments WHERE department_name=%s", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO departments (department_name) VALUES (%s) RETURNING department_id",
        (name,),
    )
    return cur.fetchone()[0]


def get_role_id(cur, name):
    cur.execute("SELECT role_id FROM roles WHERE role_name=%s", (name,))
    row = cur.fetchone()
    if not row:
        raise RuntimeError(f"Rol bulunamadı: {name} — önce seed_roles.py çalıştırın.")
    return row[0]


def reset(cur):
    print("→ Demo verisi temizleniyor...")
    set_names = tuple(s["set_name"] for s in QUESTION_SETS)
    train_titles = tuple(t[0] for t in TRAINING_CONTENTS)
    usernames = tuple(u[0] for u in USERS)
    dept_names = tuple(d[0] for d in DEPARTMENTS)

    cur.execute("DELETE FROM assignments WHERE user_id IN (SELECT user_id FROM users WHERE username = ANY(%s))", (list(usernames),))
    cur.execute("DELETE FROM training_content WHERE title = ANY(%s)", (list(train_titles),))
    cur.execute("DELETE FROM maturity_scores")
    cur.execute("DELETE FROM risk_indicators WHERE user_id IN (SELECT user_id FROM users WHERE username = ANY(%s))", (list(usernames),))
    cur.execute("DELETE FROM individual_scores WHERE assessment_id IN (SELECT assessment_id FROM user_assessments WHERE user_id IN (SELECT user_id FROM users WHERE username = ANY(%s)))", (list(usernames),))
    cur.execute("DELETE FROM user_answers WHERE assessment_id IN (SELECT assessment_id FROM user_assessments WHERE user_id IN (SELECT user_id FROM users WHERE username = ANY(%s)))", (list(usernames),))
    cur.execute("DELETE FROM user_assessments WHERE user_id IN (SELECT user_id FROM users WHERE username = ANY(%s))", (list(usernames),))
    cur.execute("""DELETE FROM answers WHERE question_id IN (
        SELECT question_id FROM questions WHERE set_id IN (
        SELECT set_id FROM question_sets WHERE set_name = ANY(%s)))""", (list(set_names),))
    cur.execute("DELETE FROM questions WHERE set_id IN (SELECT set_id FROM question_sets WHERE set_name = ANY(%s))", (list(set_names),))
    cur.execute("DELETE FROM question_sets WHERE set_name = ANY(%s)", (list(set_names),))
    cur.execute("DELETE FROM users WHERE username = ANY(%s)", (list(usernames),))
    cur.execute("DELETE FROM departments WHERE department_name = ANY(%s)", (list(dept_names),))


def seed():
    conn = get_connection()
    cur = conn.cursor()

    if "--reset" in sys.argv:
        reset(cur)

    # 1) Departmanlar
    dept_map = {name: get_or_create_department(cur, name) for name, _ in DEPARTMENTS}
    print(f"✓ Departmanlar: {len(dept_map)}")

    # 2) Kullanıcılar
    role_ids = {r: get_role_id(cur, r) for r in ("user", "manager", "admin")}
    user_map = {}
    for username, fullname, role, dept in USERS:
        cur.execute("SELECT user_id FROM users WHERE username=%s", (username,))
        row = cur.fetchone()
        if row:
            user_map[username] = row[0]; continue
        cur.execute(
            """INSERT INTO users (username, email, password_hash, role_id, department_id, status)
               VALUES (%s, %s, %s, %s, %s, TRUE) RETURNING user_id""",
            (username, f"{username}@appaware.local",
             hash_password(DEFAULT_PASSWORD), role_ids[role], dept_map[dept]),
        )
        user_map[username] = cur.fetchone()[0]
    print(f"✓ Kullanıcılar: {len(user_map)} (parola: {DEFAULT_PASSWORD})")

    # 3) Soru Setleri + sorular + cevaplar
    set_map = {}      # set_name -> set_id
    set_questions = {}  # set_id -> list of (question_id, type, weight, [(answer_id, is_correct, score), ...])
    for qs in QUESTION_SETS:
        cur.execute("SELECT set_id FROM question_sets WHERE set_name=%s", (qs["set_name"],))
        row = cur.fetchone()
        if row:
            set_id = row[0]
            # mevcut soruları çek
            cur.execute("""SELECT q.question_id, q.question_type, q.weight,
                                  COALESCE(json_agg(json_build_object('answer_id', a.answer_id, 'is_correct', a.is_correct, 'score_point', a.score_point) ORDER BY a.answer_id) FILTER (WHERE a.answer_id IS NOT NULL), '[]'::json)
                           FROM questions q LEFT JOIN answers a ON a.question_id = q.question_id
                           WHERE q.set_id = %s GROUP BY q.question_id, q.question_type, q.weight ORDER BY q.question_id""",
                        (set_id,))
            rows = cur.fetchall()
            set_questions[set_id] = [(r[0], r[1], float(r[2] or 1), r[3]) for r in rows]
        else:
            cur.execute(
                """INSERT INTO question_sets (set_name, description, category, is_active)
                   VALUES (%s, %s, %s, TRUE) RETURNING set_id""",
                (qs["set_name"], qs["description"], qs["category"]),
            )
            set_id = cur.fetchone()[0]
            qs_questions = []
            for q in qs["questions"]:
                cur.execute(
                    """INSERT INTO questions (set_id, question_text, question_type, weight, difficulty_level)
                       VALUES (%s, %s, %s, %s, %s) RETURNING question_id""",
                    (set_id, q["text"], q["type"], q["weight"], q["difficulty"]),
                )
                qid = cur.fetchone()[0]
                ans_rows = []
                for option_text, is_correct, score in q["answers"]:
                    cur.execute(
                        """INSERT INTO answers (question_id, option_text, is_correct, score_point)
                           VALUES (%s, %s, %s, %s) RETURNING answer_id""",
                        (qid, option_text, is_correct, score),
                    )
                    ans_rows.append({"answer_id": cur.fetchone()[0], "is_correct": is_correct, "score_point": score})
                qs_questions.append((qid, q["type"], float(q["weight"]), ans_rows))
            set_questions[set_id] = qs_questions
        set_map[qs["set_name"]] = set_id
    print(f"✓ Soru setleri: {len(set_map)}")

    # 4) Eğitim İçerikleri
    train_count = 0
    train_ids = {}
    for title, ctype, url, duration, role in TRAINING_CONTENTS:
        cur.execute("SELECT content_id FROM training_content WHERE title=%s", (title,))
        row = cur.fetchone()
        if row:
            train_ids[title] = row[0]; continue
        target_role = role_ids.get(role) if role else None
        cur.execute(
            """INSERT INTO training_content (title, content_type, url_path, duration, target_role_id)
               VALUES (%s, %s, %s, %s, %s) RETURNING content_id""",
            (title, ctype, url, duration, target_role),
        )
        train_ids[title] = cur.fetchone()[0]
        train_count += 1
    print(f"✓ Eğitim içerikleri: {train_count} yeni / {len(train_ids)} toplam")

    # 5) Tamamlanmış anketler + skorlar
    # Her kullanıcıya 1-2 set ata, çoğunu tamamla, varied skorlar üret
    cur.execute("SELECT COUNT(*) FROM user_assessments WHERE user_id = ANY(%s)",
                (list(user_map.values()),))
    if cur.fetchone()[0] == 0:
        completed = 0
        for username, uid in user_map.items():
            chosen_sets = random.sample(list(set_map.values()), k=min(2, len(set_map)))
            for set_id in chosen_sets:
                start = datetime.datetime.utcnow() - datetime.timedelta(days=random.randint(5, 60))
                end = start + datetime.timedelta(minutes=random.randint(5, 25))
                cur.execute(
                    """INSERT INTO user_assessments (user_id, set_id, status, start_time, end_time)
                       VALUES (%s, %s, 'Completed', %s, %s) RETURNING assessment_id""",
                    (uid, set_id, start, end),
                )
                aid = cur.fetchone()[0]

                # Cevaplar: kullanıcı profiline göre doğru cevap olasılığı (ayse=iyi, ahmet=zayıf, vb)
                accuracy = {
                    "manager1": 0.85, "manager2": 0.85,
                    "ayse": 0.85, "merve": 0.80, "seda": 0.85, "tolga": 0.80,
                    "zeynep": 0.75, "oguz": 0.75, "nazli": 0.70,
                    "elif": 0.65, "baris": 0.55, "kerem": 0.50,
                    "derya": 0.45, "ahmet": 0.40, "emre": 0.55, "can": 0.60,
                    "mehmet": 0.35, "hakan": 0.30,
                }.get(username, 0.6)

                k_max = b_max = k_got = b_got = 0.0
                for qid, qtype, weight, answers in set_questions[set_id]:
                    correct = next((a for a in answers if a["is_correct"]), None)
                    # Doğru cevap mı, yanlış mı?
                    if random.random() < accuracy and correct:
                        chosen = correct
                    else:
                        chosen = random.choice(answers)
                    cur.execute(
                        """INSERT INTO user_answers (assessment_id, question_id, answer_id, response_time)
                           VALUES (%s, %s, %s, %s)""",
                        (aid, qid, chosen["answer_id"], random.randint(5, 45)),
                    )
                    max_pt = max((a["score_point"] for a in answers), default=0)
                    got = chosen["score_point"] * weight
                    mx = max_pt * weight
                    if qtype == "behavior":
                        b_got += got; b_max += mx
                    else:
                        k_got += got; k_max += mx

                k_score = round((k_got / k_max) * 100, 2) if k_max else 0
                b_score = round((b_got / b_max) * 100, 2) if b_max else 0
                total_max = k_max + b_max
                t_score = round(((k_got + b_got) / total_max) * 100, 2) if total_max else 0
                cur.execute(
                    """INSERT INTO individual_scores (assessment_id, knowledge_score, behavior_score, total_score, analysis_date)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (aid, k_score, b_score, t_score, end),
                )
                completed += 1
        print(f"✓ Anket sonuçları: {completed} tamamlanmış kayıt")
    else:
        print("✓ Anket sonuçları: zaten var, atlandı")

    # 6) Risk olayları (son 60 gün, varied)
    cur.execute("SELECT COUNT(*) FROM risk_indicators WHERE user_id = ANY(%s)",
                (list(user_map.values()),))
    if cur.fetchone()[0] == 0:
        risk_count = 0
        # bazı kullanıcılar daha riskli — birden fazla olayları olsun
        risky_users = ["ahmet", "hakan", "mehmet", "kerem", "baris", "derya", "emre"]
        for username in risky_users:
            uid = user_map[username]
            for _ in range(random.randint(2, 5)):
                day_offset = random.randint(1, 60)
                cur.execute(
                    """INSERT INTO risk_indicators (user_id, source_system, event_category, severity, occurence_date)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (uid, random.choice(RISK_SOURCES), random.choice(RISK_CATEGORIES),
                     random.randint(1, 5),
                     datetime.datetime.utcnow() - datetime.timedelta(days=day_offset, hours=random.randint(0,23))),
                )
                risk_count += 1
        # diğer kullanıcılarda 0-1 olay
        for username in user_map:
            if username in risky_users:
                continue
            if random.random() < 0.4:
                cur.execute(
                    """INSERT INTO risk_indicators (user_id, source_system, event_category, severity, occurence_date)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (user_map[username], random.choice(RISK_SOURCES),
                     random.choice(RISK_CATEGORIES), random.randint(1, 3),
                     datetime.datetime.utcnow() - datetime.timedelta(days=random.randint(1, 60))),
                )
                risk_count += 1
        print(f"✓ Risk olayları: {risk_count}")
    else:
        print("✓ Risk olayları: zaten var, atlandı")

    # 7) Eğitim atamaları (manuel + birkaç tamamlanmış)
    cur.execute("SELECT COUNT(*) FROM assignments WHERE user_id = ANY(%s)",
                (list(user_map.values()),))
    if cur.fetchone()[0] == 0:
        assigned = 0
        for username, uid in user_map.items():
            # Her kullanıcıya 2-3 eğitim atansın
            chosen = random.sample(list(train_ids.values()), k=min(3, len(train_ids)))
            for cid in chosen:
                progress = random.choices([0, 25, 50, 75, 100], weights=[1, 1, 2, 2, 3])[0]
                cur.execute(
                    """INSERT INTO assignments (user_id, content_id, progress, completion_status, assigned_reason)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (uid, cid, progress, progress >= 100,
                     random.choice(["Manuel atama", "Düşük skor", "Bilgi alanında gelişim",
                                    "Davranış alanında gelişim", "Yıllık zorunlu eğitim"])),
                )
                assigned += 1
        print(f"✓ Eğitim atamaları: {assigned}")
    else:
        print("✓ Eğitim atamaları: zaten var, atlandı")

    # 8) Olgunluk skorlarını hesapla
    print("→ Kurumsal olgunluk skorları hesaplanıyor...")
    try:
        from routes.maturity import _compute_for_users
        import psycopg2.extras
        cur2 = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        results = _compute_for_users(cur2, 0.6, 0.4)
        cur.execute("DELETE FROM maturity_scores")
        for r in results:
            cur.execute(
                """INSERT INTO maturity_scores (user_id, department_id, integrated_score,
                                                trend_direction, calculation_method)
                   VALUES (%s, %s, %s, NULL, %s)""",
                (r["user_id"], r["department_id"], r["integrated_score"],
                 "awareness=0.60+risk=0.40"),
            )
        cur2.close()
        print(f"✓ Olgunluk skorları: {len(results)} kullanıcı için hesaplandı")
    except Exception as e:
        print(f"  (olgunluk hesaplama atlandı: {e})")

    conn.commit()
    cur.close()
    conn.close()

    print("\n" + "=" * 60)
    print("✅ DEMO VERİ HAZIR")
    print("=" * 60)
    print(f"  Yönetici (Sistem): admin / Admin123!")
    print(f"  Yönetici (BG/İK):  manager1 veya manager2 / {DEFAULT_PASSWORD}")
    print(f"  Çalışanlar:        ahmet, ayse, mehmet, ... / {DEFAULT_PASSWORD}")
    print(f"  Toplam kullanıcı:  {len(user_map) + 1} (admin dahil)")


if __name__ == "__main__":
    seed()
