import os
import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "appware")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")


def get_connection(dbname=None):
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=dbname or DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )


def create_database_if_not_exists():
    conn = get_connection(dbname="postgres")
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (DB_NAME,))
    if cur.fetchone() is None:
        cur.execute(sql.SQL("CREATE DATABASE {};").format(sql.Identifier(DB_NAME)))
        print(f"Veritabanı oluşturuldu: {DB_NAME}")
    else:
        print(f"Veritabanı zaten mevcut: {DB_NAME}")
    cur.close()
    conn.close()


TABLE_STATEMENTS = [
    # 1. Departments
    """
    CREATE TABLE IF NOT EXISTS departments (
        department_id SERIAL PRIMARY KEY,
        department_name VARCHAR(150) NOT NULL,
        parent_department_id INTEGER REFERENCES departments(department_id) ON DELETE SET NULL,
        manager_id INTEGER
    );
    """,
    # 2. Roles
    """
    CREATE TABLE IF NOT EXISTS roles (
        role_id SERIAL PRIMARY KEY,
        role_name VARCHAR(100) NOT NULL UNIQUE,
        permissions JSONB
    );
    """,
    # 3. Users
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id SERIAL PRIMARY KEY,
        department_id INTEGER REFERENCES departments(department_id) ON DELETE SET NULL,
        role_id INTEGER REFERENCES roles(role_id) ON DELETE SET NULL,
        username VARCHAR(150) NOT NULL UNIQUE,
        email VARCHAR(255) NOT NULL UNIQUE,
        password_hash VARCHAR(255),
        last_login TIMESTAMP,
        status BOOLEAN DEFAULT TRUE
    );
    """,
    # 4. QuestionSets
    """
    CREATE TABLE IF NOT EXISTS question_sets (
        set_id SERIAL PRIMARY KEY,
        set_name VARCHAR(200) NOT NULL,
        description TEXT,
        category VARCHAR(100),
        is_active BOOLEAN DEFAULT TRUE
    );
    """,
    # 5. Questions
    """
    CREATE TABLE IF NOT EXISTS questions (
        question_id SERIAL PRIMARY KEY,
        set_id INTEGER NOT NULL REFERENCES question_sets(set_id) ON DELETE CASCADE,
        question_text TEXT NOT NULL,
        question_type VARCHAR(50),
        weight NUMERIC(5,2) DEFAULT 1.0,
        difficulty_level INTEGER
    );
    """,
    # 6. Answers
    """
    CREATE TABLE IF NOT EXISTS answers (
        answer_id SERIAL PRIMARY KEY,
        question_id INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
        option_text TEXT NOT NULL,
        is_correct BOOLEAN DEFAULT FALSE,
        score_point INTEGER DEFAULT 0
    );
    """,
    # 7. UserAssessments
    """
    CREATE TABLE IF NOT EXISTS user_assessments (
        assessment_id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        set_id INTEGER NOT NULL REFERENCES question_sets(set_id) ON DELETE CASCADE,
        start_time TIMESTAMP,
        end_time TIMESTAMP,
        status VARCHAR(30) DEFAULT 'InProgress'
    );
    """,
    # 8. UserAnswers
    """
    CREATE TABLE IF NOT EXISTS user_answers (
        user_answer_id BIGSERIAL PRIMARY KEY,
        assessment_id INTEGER NOT NULL REFERENCES user_assessments(assessment_id) ON DELETE CASCADE,
        question_id INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
        answer_id INTEGER REFERENCES answers(answer_id) ON DELETE SET NULL,
        response_time INTEGER
    );
    """,
    # 9. IndividualScores
    """
    CREATE TABLE IF NOT EXISTS individual_scores (
        score_id SERIAL PRIMARY KEY,
        assessment_id INTEGER NOT NULL REFERENCES user_assessments(assessment_id) ON DELETE CASCADE,
        knowledge_score NUMERIC(6,2),
        behavior_score NUMERIC(6,2),
        total_score NUMERIC(6,2),
        analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    # 10. RiskIndicators
    """
    CREATE TABLE IF NOT EXISTS risk_indicators (
        indicator_id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        source_system VARCHAR(100),
        event_category VARCHAR(100),
        severity INTEGER,
        occurence_date TIMESTAMP
    );
    """,
    # 11. MaturityScores
    """
    CREATE TABLE IF NOT EXISTS maturity_scores (
        maturity_id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
        department_id INTEGER REFERENCES departments(department_id) ON DELETE CASCADE,
        integrated_score NUMERIC(6,2),
        trend_direction VARCHAR(20),
        calculation_method VARCHAR(100),
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    # 12. TrainingContent
    """
    CREATE TABLE IF NOT EXISTS training_content (
        content_id SERIAL PRIMARY KEY,
        target_role_id INTEGER REFERENCES roles(role_id) ON DELETE SET NULL,
        title VARCHAR(255) NOT NULL,
        content_type VARCHAR(50),
        url_path VARCHAR(500),
        duration INTEGER
    );
    """,
    # 14. Audit Log (YGB 3.2.1.3)
    """
    CREATE TABLE IF NOT EXISTS audit_log (
        audit_id BIGSERIAL PRIMARY KEY,
        event_type VARCHAR(50) NOT NULL,
        username VARCHAR(150),
        user_id INTEGER,
        ip_address VARCHAR(64),
        user_agent VARCHAR(255),
        detail TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_audit_log_created ON audit_log(created_at DESC);
    """,
    # 13. Assignments
    """
    CREATE TABLE IF NOT EXISTS assignments (
        assignment_id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        content_id INTEGER NOT NULL REFERENCES training_content(content_id) ON DELETE CASCADE,
        due_date TIMESTAMP,
        progress INTEGER DEFAULT 0,
        completion_status BOOLEAN DEFAULT FALSE,
        assigned_reason VARCHAR(255)
    );
    """,
]


def create_tables():
    conn = get_connection()
    cur = conn.cursor()
    for stmt in TABLE_STATEMENTS:
        cur.execute(stmt)
    conn.commit()
    cur.close()
    conn.close()
    print(f"{len(TABLE_STATEMENTS)} tablo oluşturuldu / mevcut.")


if __name__ == "__main__":
    create_database_if_not_exists()
    create_tables()
    print("Veritabanı kurulumu tamamlandı.")
